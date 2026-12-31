'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  CircleHelp,
  PlugZap,
  RefreshCw,
  RotateCcw,
  Save,
  ShieldAlert,
} from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  OFFICE_ENGINE_PROVIDERS,
  OFFICE_FALLBACK_POLICIES,
  PREVIEW_FORMATS,
  WRITABLE_OFFICE_FORMATS,
  type FormatPolicyRule,
  type OfficeEngineConfigData,
  type OfficeEngineProvider,
  type OfficeFallbackPolicy,
  type PreviewFormat,
  type TenantPreviewPolicyData,
  type WatermarkPolicyConfigData,
} from '@/lib/preview/contract';
import { probeOfficeEngine, type PreviewPolicyResponse } from '@/lib/preview/api';
import { DynamicWatermarkOverlay } from '@/components/preview/DynamicWatermarkOverlay';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';

const EDITABLE_FORMATS = new Set<PreviewFormat>([
  'code',
  'text',
  'markdown',
  'html',
  'svg',
  'json',
  'yaml',
  'csv',
  'tsv',
]);

const WRITABLE_OFFICE_FORMAT_SET = new Set<PreviewFormat>(WRITABLE_OFFICE_FORMATS);

type ReadonlyPreviewFormat = 'image' | 'pdf' | 'video' | 'audio' | 'binary';

const READONLY_FORMAT_REASONS: Record<ReadonlyPreviewFormat, { zh: string; en: string }> = {
  image: {
    zh: '位图图片暂未内置像素级编辑器；支持高清缩放预览、加密批注与受控下载。',
    en: 'Raster images have no built-in pixel editor; supports zoom preview, encrypted annotations, and governed download.',
  },
  pdf: {
    zh: 'PDF 为固定版式文档，暂不支持直接改写原 PDF 文件流；支持隔离分页预览、加密批注与受控下载。',
    en: 'PDF is a fixed-layout format and cannot be rewritten in place; supports isolated page preview, encrypted annotations, and governed download.',
  },
  video: {
    zh: '视频文件暂未内置在线剪辑器；支持分段流式播放与受控下载。',
    en: 'Video files have no built-in online editor; supports range streaming playback and governed download.',
  },
  audio: {
    zh: '音频文件暂未内置在线剪辑器；支持分段流式播放与受控下载。',
    en: 'Audio files have no built-in online editor; supports range streaming playback and governed download.',
  },
  binary: {
    zh: '通用二进制文件结构不透明，无法安全进行在线文本或文档编辑；支持受控下载。',
    en: 'Opaque binary files have no editable text or document structure; governed download only.',
  },
};

const DEFAULT_OFFICE_ENGINE: OfficeEngineConfigData = {
  provider: 'minimal_local',
  endpoint_url: null,
  public_frame_origin: null,
  wopi_host_base_url: null,
  logical_secret_id: null,
  fallback_policy: 'fallback_to_minimal',
  allow_office_edit: false,
  allow_office_present: true,
  session_ttl_seconds: 1800,
};

const DEFAULT_WATERMARK_POLICY: WatermarkPolicyConfigData = {
  enabled: false,
  apply_to_workspace: false,
  apply_to_share: true,
  enforced: false,
  text_template: '{tenant_id} · {viewer} · {timestamp}',
  opacity: 0.14,
  angle_deg: -28,
  include_timestamp: true,
  include_viewer_id: true,
  include_share_id: true,
};

interface TenantAppLite {
  app_id: string;
  display_name?: string;
  state?: string;
}

export function PreviewPolicyCard({ csrf, canManage }: { csrf: string; canManage: boolean }) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  const [apps, setApps] = useState<TenantAppLite[]>([]);
  const [selectedAppId, setSelectedAppId] = useState('');
  const [serverData, setServerData] = useState<PreviewPolicyResponse | null>(null);
  const [draft, setDraft] = useState<TenantPreviewPolicyData | null>(null);
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const activeScopeRef = useRef<string>(selectedAppId);
  activeScopeRef.current = selectedAppId;
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const [probingEngine, setProbingEngine] = useState(false);
  const [probeResult, setProbeResult] = useState<{ ok: boolean; detail: string } | null>(null);
  const reqSeqRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const loadApps = useCallback(async () => {
    const res = await apiJson<{ applications?: TenantAppLite[] }>('/api/tenant/applications');
    if (res.ok && Array.isArray(res.data.applications)) {
      setApps(res.data.applications.filter((a) => a.state !== 'archived'));
    }
  }, []);

  const loadPolicy = useCallback(
    async (appId: string) => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      const mySeq = ++reqSeqRef.current;
      setLoading(true);
      setError(null);
      setServerData(null);
      setDraft(null);
      const qs = appId ? `?app_id=${encodeURIComponent(appId)}` : '';
      const res = await apiJson<PreviewPolicyResponse>(`/api/tenant/preview/policy${qs}`, {
        signal: ctrl.signal,
      });
      if (ctrl.signal.aborted || mySeq !== reqSeqRef.current) return;
      setLoading(false);
      if (!res.ok || !res.data?.effective) {
        setError(res.error || (zh ? '加载预览策略失败' : 'Failed to load preview policy'));
        return;
      }
      setServerData(res.data);
      setDraft(structuredClone(res.data.effective));
    },
    [zh],
  );

  useEffect(() => {
    void loadApps();
    return () => abortRef.current?.abort();
  }, [loadApps]);

  useEffect(() => {
    setReason('');
    setSaving(false);
    void loadPolicy(selectedAppId);
  }, [selectedAppId, loadPolicy]);

  const effectiveCanManage = Boolean(canManage && (serverData?.can_manage ?? true));

  const officeEngine: OfficeEngineConfigData = {
    ...DEFAULT_OFFICE_ENGINE,
    ...(draft?.office_engine ?? {}),
  };

  const watermarkPolicy: WatermarkPolicyConfigData = {
    ...DEFAULT_WATERMARK_POLICY,
    ...(draft?.watermark ?? {}),
  };

  const updateWatermarkPolicy = (patch: Partial<WatermarkPolicyConfigData>) => {
    setDraft((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        watermark: {
          ...DEFAULT_WATERMARK_POLICY,
          ...(prev.watermark ?? {}),
          ...patch,
        },
      };
    });
  };

  const updateOfficeEngine = (patch: Partial<OfficeEngineConfigData>) => {
    setDraft((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        office_engine: {
          ...DEFAULT_OFFICE_ENGINE,
          ...(prev.office_engine ?? {}),
          ...patch,
        },
      };
    });
    setProbeResult(null);
  };

  const handleProbeEngine = async () => {
    if (!effectiveCanManage || !draft || probingEngine) return;
    setProbingEngine(true);
    setProbeResult(null);
    const res = await probeOfficeEngine(
      {
        ...(selectedAppId ? { app_id: selectedAppId } : {}),
        office_engine: officeEngine,
      },
      { csrfToken: csrf },
    );
    setProbingEngine(false);
    if (!res.ok) {
      setProbeResult({ ok: false, detail: res.error || `HTTP ${res.status}` });
      return;
    }
    setProbeResult({
      ok: Boolean(res.data.ok),
      detail: res.data.ok
        ? `${res.data.provider} (${res.data.detail || res.data.worker_capability_mode || 'ok'})`
        : res.data.error || res.data.detail || 'probe-failed',
    });
  };

  const updateFormatRule = (fmt: PreviewFormat, key: keyof FormatPolicyRule, val: boolean) => {
    setDraft((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        formats: {
          ...prev.formats,
          [fmt]: {
            ...prev.formats[fmt],
            [key]: val,
          },
        },
      };
    });
  };

  const handleSave = async () => {
    if (!effectiveCanManage || !draft || !serverData || saving) return;
    const submitScope = selectedAppId;
    // P1-14: Ensure loaded scope matches currently selected scope before submitting
    if ((serverData.app_id ?? '') !== submitScope) return;
    setSaving(true);
    setError(null);
    const body: Record<string, unknown> = {
      expected_version: serverData?.scope_version ?? 0,
      policy: draft,
      reason: reason.trim(),
    };
    if (submitScope) body.app_id = submitScope;

    const res = await apiJson<PreviewPolicyResponse>('/api/tenant/preview/policy', {
      method: 'PUT',
      csrfToken: csrf,
      body,
    });
    // NEW-P1-08: Discard stale save response if user switched scopes while PUT was in flight
    if (activeScopeRef.current !== submitScope) return;
    setSaving(false);
    if (!res.ok) {
      if (res.status === 409) {
        setError(
          zh
            ? '策略版本冲突（409）：已重新拉取最新配置，请确认后重试。'
            : 'Policy version conflict (409): reloaded latest configuration, please review and retry.',
        );
        void loadPolicy(submitScope);
        return;
      }
      setError(`${zh ? '保存失败' : 'Save failed'} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    setServerData(res.data);
    setDraft(structuredClone(res.data.effective));
    setReason('');
    toast.success(zh ? '预览与编辑策略已保存并立即生效。' : 'Preview & edit policy saved and applied.');
  };

  const handleResetInherit = async () => {
    if (!effectiveCanManage || !selectedAppId || saving) return;
    const submitScope = selectedAppId;
    if (serverData && (serverData.app_id ?? '') !== submitScope) return;
    setSaving(true);
    setError(null);
    const res = await apiJson<PreviewPolicyResponse>('/api/tenant/preview/policy', {
      method: 'PUT',
      csrfToken: csrf,
      body: {
        app_id: submitScope,
        inherit: true,
        expected_version: serverData?.scope_version ?? 0,
        reason: reason.trim() || 'inherit-tenant-default',
      },
    });
    if (activeScopeRef.current !== submitScope) return;
    setSaving(false);
    if (!res.ok) {
      setError(`${zh ? '恢复继承失败' : 'Revert failed'} (${res.status}): ${res.error ?? ''}`);
      if (res.status === 409) void loadPolicy(selectedAppId);
      return;
    }
    setServerData(res.data);
    setDraft(structuredClone(res.data.effective));
    setReason('');
    toast.success(zh ? '已恢复继承租户默认预览策略。' : 'Reverted application to inherit tenant default policy.');
  };

  return (
    <Card data-testid="preview-policy-card">
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0 space-y-1">
            <CardTitle className="flex flex-wrap items-center gap-2 text-sm">
              <span>{zh ? '预览与在线编辑策略配置' : 'Preview & Online Edit Policy'}</span>
              {serverData && (
                <Badge variant={serverData.source === 'app_override' ? 'default' : 'secondary'} className="text-[10px]">
                  {serverData.source === 'app_override'
                    ? zh
                      ? '应用覆盖'
                      : 'App Override'
                    : serverData.source === 'tenant_default'
                      ? zh
                        ? '租户默认'
                        : 'Tenant Default'
                      : zh
                        ? '系统默认'
                        : 'System Default'}
                </Badge>
              )}
              {serverData && (
                <span className="font-mono text-[10px] font-normal text-muted-foreground tabular-nums">
                  v{serverData.scope_version}
                </span>
              )}
            </CardTitle>
            <CardDescription className="text-xs leading-relaxed">
              {zh
                ? '按租户默认与应用级（app_id）覆盖控制各格式的预览、在线编辑与下载开关、文件体积与页数预算、独立跨站交互 HTML 及外部存储另存开关。'
                : 'Configure tenant defaults and app-level overrides for per-format preview/edit/download permissions, size/page ceilings, interactive HTML, and external save-as.'}
            </CardDescription>
          </div>

          <div className="flex shrink-0 items-center gap-1.5">
            <NativeSelect
              aria-label={zh ? '策略作用域' : 'Policy scope'}
              value={selectedAppId}
              onChange={(e) => setSelectedAppId(e.target.value)}
              className="h-7 w-44 text-xs"
            >
              <option value="">{zh ? '租户默认策略' : 'Tenant Default'}</option>
              {apps.map((app) => (
                <option key={app.app_id} value={app.app_id}>
                  {zh ? `应用：${app.display_name || app.app_id}` : `App: ${app.display_name || app.app_id}`}
                </option>
              ))}
            </NativeSelect>
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-7"
              disabled={loading}
              onClick={() => void loadPolicy(selectedAppId)}
            >
              <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {draft && (
          <>
            {/* Budgets & High-Risk Governance Toggles */}
            <div className="grid gap-3 rounded-xl border border-border/70 bg-muted/20 p-3.5 sm:grid-cols-3">
              <div className="space-y-1">
                <Label className="text-[11.5px]">{zh ? '单文件预览上限 (MiB)' : 'Max Preview File (MiB)'}</Label>
                <Input
                  type="number"
                  min={1}
                  max={4096}
                  disabled={!effectiveCanManage}
                  value={Math.max(1, Math.round(draft.max_file_bytes / (1024 * 1024)))}
                  onChange={(e) =>
                    setDraft((p) =>
                      p ? { ...p, max_file_bytes: Math.max(1, Math.min(4096, Number(e.target.value) || 1)) * 1024 * 1024 } : p,
                    )
                  }
                  className="h-8 font-mono text-xs"
                />
              </div>

              <div className="space-y-1">
                <Label className="text-[11.5px]">{zh ? '在线编辑上限 (KiB)' : 'Max Edit Payload (KiB)'}</Label>
                <Input
                  type="number"
                  min={4}
                  max={4096}
                  disabled={!effectiveCanManage}
                  value={Math.max(4, Math.round(draft.max_edit_bytes / 1024))}
                  onChange={(e) =>
                    setDraft((p) =>
                      p ? { ...p, max_edit_bytes: Math.max(4, Math.min(4096, Number(e.target.value) || 4)) * 1024 } : p,
                    )
                  }
                  className="h-8 font-mono text-xs"
                />
              </div>

              <div className="space-y-1">
                <Label className="text-[11.5px]">{zh ? '文档/PDF 最大渲染页数' : 'Max Rendered Pages'}</Label>
                <Input
                  type="number"
                  min={1}
                  max={5000}
                  disabled={!effectiveCanManage}
                  value={draft.max_pages}
                  onChange={(e) =>
                    setDraft((p) =>
                      p ? { ...p, max_pages: Math.max(1, Math.min(5000, Number(e.target.value) || 1)) } : p,
                    )
                  }
                  className="h-8 font-mono text-xs"
                />
              </div>

              <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-1 text-[11.5px] font-medium">
                    <ShieldAlert className="size-3 text-amber-500" />
                    {zh ? '受控交互 HTML' : 'Interactive HTML'}
                  </div>
                  <div className="text-[10px] text-muted-foreground">
                    {zh ? '需独立跨站 HTTPS Frame 站点' : 'Requires dedicated cross-site HTTPS origin'}
                  </div>
                </div>
                <Switch
                  disabled={!effectiveCanManage}
                  checked={draft.allow_interactive_html}
                  onCheckedChange={(v) => setDraft((p) => (p ? { ...p, allow_interactive_html: Boolean(v) } : p))}
                />
              </div>

              <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                <div className="min-w-0">
                  <div className="text-[11.5px] font-medium">{zh ? '允许另存至外部存储' : 'Allow External Save-As'}</div>
                  <div className="text-[10px] text-muted-foreground">
                    {zh ? '另存副本至对象存储 / 云盘（支持安全擦除与隐私隔离）' : 'Copy to Object Storage / Cloud FS (Verified Erasure)'}
                  </div>
                </div>
                <Switch
                  disabled={!effectiveCanManage}
                  checked={draft.allow_external_save_as}
                  onCheckedChange={(v) => setDraft((p) => (p ? { ...p, allow_external_save_as: Boolean(v) } : p))}
                />
              </div>

              <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                <div className="min-w-0">
                  <div className="text-[11.5px] font-medium">{zh ? 'PDF 原始直读开关' : 'Allow Raw PDF Inline'}</div>
                  <div className="text-[10px] text-muted-foreground">
                    {zh ? '默认关闭，优先隔离分页图渲染' : 'Default off; isolated page raster preferred'}
                  </div>
                </div>
                <Switch
                  disabled={!effectiveCanManage}
                  checked={draft.allow_raw_pdf_inline}
                  onCheckedChange={(v) => setDraft((p) => (p ? { ...p, allow_raw_pdf_inline: Boolean(v) } : p))}
                />
              </div>
            </div>

            {/* External Task & Artifact Sharing Governance */}
            <div className="space-y-2.5 rounded-xl border border-border/70 bg-muted/15 p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0 text-xs font-medium">
                  {zh ? '任务与产物对外分享治理（默认关闭）' : 'Task & Artifact External Sharing Governance (Fail-Closed)'}
                </div>
                <div className="flex items-center gap-1.5">
                  <Badge variant={draft.allow_external_share ? 'success' : 'outline'} className="text-[10px]">
                    {draft.allow_external_share ? (zh ? '已启用' : 'Enabled') : zh ? '已关闭' : 'Disabled'}
                  </Badge>
                  <Badge variant="outline" className="text-[10px]">
                    {zh ? '隐私隔离 · 内容安全审查' : 'Privacy Isolation · Content Safety'}
                  </Badge>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '允许创建分享' : 'Allow Document Sharing'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '总开关：开启租户内成员与受邀人分享' : 'Master toggle for tenant & invited shares'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage}
                    checked={Boolean(draft.allow_external_share)}
                    onCheckedChange={(v) =>
                      setDraft((p) =>
                        p
                          ? {
                              ...p,
                              allow_external_share: Boolean(v),
                              allow_public_link_share: Boolean(v) ? Boolean(p.allow_public_link_share) : false,
                            }
                          : p,
                      )
                    }
                  />
                </div>

                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '允许外部只读链接' : 'Allow External Read-Only Links'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '受控高熵链接只读预览（受动态水印保护）' : 'Governed high-entropy read-only link with dynamic watermark'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage || !draft.allow_external_share}
                    checked={Boolean(draft.allow_external_share && draft.allow_public_link_share)}
                    onCheckedChange={(v) =>
                      setDraft((p) => (p ? { ...p, allow_public_link_share: Boolean(v) } : p))
                    }
                  />
                </div>

                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '允许分享访客下载' : 'Allow Share Download'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '默认仅在线只读预览' : 'Read-only preview only by default'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage || !draft.allow_external_share}
                    checked={Boolean(draft.allow_share_download)}
                    onCheckedChange={(v) =>
                      setDraft((p) => (p ? { ...p, allow_share_download: Boolean(v) } : p))
                    }
                  />
                </div>

                <div className="space-y-1 rounded-lg border bg-background/70 px-3 py-2">
                  <Label className="text-[11px]">{zh ? '分享最长有效期（小时）' : 'Max Share TTL (hours)'}</Label>
                  <Input
                    type="number"
                    min={1}
                    max={720}
                    disabled={!effectiveCanManage}
                    value={Math.max(1, Math.round((draft.max_share_ttl_seconds ?? 7 * 86400) / 3600))}
                    onChange={(e) =>
                      setDraft((p) =>
                        p
                          ? {
                              ...p,
                              max_share_ttl_seconds:
                                Math.max(1, Math.min(720, Number(e.target.value) || 1)) * 3600,
                            }
                          : p,
                      )
                    }
                    className="h-7 font-mono text-xs"
                  />
                </div>
              </div>
            </div>

            {/* Dynamic Anti-Leak Watermark Governance */}
            <div data-testid="watermark-policy-section" className="space-y-3 rounded-xl border border-border/70 bg-muted/15 p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0 text-xs font-medium">
                  {zh ? '防泄密动态水印（每次请求实时签发）' : 'Dynamic Anti-Leak Watermark (Per-Request)'}
                </div>
                <Badge variant={watermarkPolicy.enabled ? 'success' : 'outline'} className="text-[10px]">
                  {watermarkPolicy.enabled ? (zh ? '已启用' : 'Enabled') : zh ? '已关闭' : 'Disabled'}
                </Badge>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '启用动态水印' : 'Enable Watermark'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '服务端按访问者身份动态渲染' : 'Computed per viewer after auth'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage}
                    checked={Boolean(watermarkPolicy.enabled)}
                    onCheckedChange={(v) => updateWatermarkPolicy({ enabled: Boolean(v) })}
                  />
                </div>

                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '工作台预览生效' : 'Apply to Workspace'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '租户内部工作区预览叠加水印' : 'Overlay on workspace previews'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage || !watermarkPolicy.enabled}
                    checked={Boolean(watermarkPolicy.apply_to_workspace)}
                    onCheckedChange={(v) => updateWatermarkPolicy({ apply_to_workspace: Boolean(v) })}
                  />
                </div>

                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '外部分享生效' : 'Apply to Shares'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '只读外链与受邀分享叠加水印' : 'Overlay on shared snapshots'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage || !watermarkPolicy.enabled}
                    checked={Boolean(watermarkPolicy.apply_to_share)}
                    onCheckedChange={(v) => updateWatermarkPolicy({ apply_to_share: Boolean(v) })}
                  />
                </div>

                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '强约束与防篡改' : 'Enforced Containment'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '限制视频画中画/内层全屏绕过' : 'Contain fullscreen & resist DOM removal'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage || !watermarkPolicy.enabled}
                    checked={Boolean(watermarkPolicy.enforced)}
                    onCheckedChange={(v) => updateWatermarkPolicy({ enforced: Boolean(v) })}
                  />
                </div>
              </div>

              <div className="grid gap-3 lg:grid-cols-[1fr_240px]">
                <div className="space-y-2.5">
                  <div className="space-y-1">
                    <Label className="text-[11px]">
                      {zh
                        ? '水印文本模板（支持 {tenant_id}、{viewer}、{timestamp}、{share_id}）'
                        : 'Text Template ({tenant_id}, {viewer}, {timestamp}, {share_id})'}
                    </Label>
                    <Input
                      disabled={!effectiveCanManage || !watermarkPolicy.enabled}
                      maxLength={160}
                      value={watermarkPolicy.text_template}
                      onChange={(e) => updateWatermarkPolicy({ text_template: e.target.value })}
                      placeholder="{tenant_id} · {viewer} · {timestamp}"
                      className="h-8 font-mono text-xs"
                    />
                  </div>

                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="space-y-1">
                      <div className="flex items-center justify-between text-[11px]">
                        <Label className="text-[11px]">{zh ? '不透明度' : 'Opacity'}</Label>
                        <span className="font-mono text-[10.5px] text-muted-foreground tabular-nums">
                          {Math.round(watermarkPolicy.opacity * 100)}%
                        </span>
                      </div>
                      <input
                        type="range"
                        min={0.04}
                        max={0.35}
                        step={0.01}
                        disabled={!effectiveCanManage || !watermarkPolicy.enabled}
                        value={watermarkPolicy.opacity}
                        onChange={(e) =>
                          updateWatermarkPolicy({
                            opacity: Math.max(0.04, Math.min(0.35, Number(e.target.value) || 0.14)),
                          })
                        }
                        className="h-2 w-full cursor-pointer accent-primary"
                      />
                    </div>

                    <div className="space-y-1">
                      <div className="flex items-center justify-between text-[11px]">
                        <Label className="text-[11px]">{zh ? '倾斜角度' : 'Angle'}</Label>
                        <span className="font-mono text-[10.5px] text-muted-foreground tabular-nums">
                          {watermarkPolicy.angle_deg}°
                        </span>
                      </div>
                      <input
                        type="range"
                        min={-60}
                        max={60}
                        step={1}
                        disabled={!effectiveCanManage || !watermarkPolicy.enabled}
                        value={watermarkPolicy.angle_deg}
                        onChange={(e) =>
                          updateWatermarkPolicy({
                            angle_deg: Math.max(-60, Math.min(60, Math.round(Number(e.target.value) || -28))),
                          })
                        }
                        className="h-2 w-full cursor-pointer accent-primary"
                      />
                    </div>
                  </div>

                  <p className="text-[10.5px] leading-relaxed text-muted-foreground">
                    {zh
                      ? '安全边界说明：浏览器端动态水印用于视觉震慑与截屏溯源，不构成操作系统或硬件级 DRM；所有水印文本均按单次请求实时生成且响应携带 private, no-store。'
                      : 'Honest security boundary: browser watermarks provide visual deterrence and forensic attribution rather than OS/hardware DRM. Watermarks are computed dynamically per request with private, no-store headers.'}
                  </p>
                </div>

                {/* Live Mini Preview Swatch */}
                <div className="relative flex min-h-28 flex-col justify-between overflow-hidden rounded-lg border bg-background p-3">
                  <div className="space-y-1.5 opacity-75">
                    <div className="h-2 w-2/3 rounded bg-muted-foreground/25" />
                    <div className="h-2 w-full rounded bg-muted-foreground/15" />
                    <div className="h-2 w-5/6 rounded bg-muted-foreground/15" />
                    <div className="h-2 w-3/4 rounded bg-muted-foreground/15" />
                  </div>
                  <div className="font-mono text-[9.5px] text-muted-foreground">
                    {zh ? '实时效果预览' : 'Live Swatch'}
                  </div>
                  <DynamicWatermarkOverlay
                    compact
                    watermark={
                      watermarkPolicy.enabled
                        ? {
                            enabled: true,
                            enforced: false,
                            primary_text: watermarkPolicy.text_template
                              .replace('{tenant_id}', 'acme')
                              .replace('{viewer}', 'alice@acme')
                              .replace('{timestamp}', '2026-12-26 13:00 UTC')
                              .replace('{share_id}', 'shr_a1b2c3'),
                            secondary_text: '',
                            opacity: watermarkPolicy.opacity,
                            angle_deg: watermarkPolicy.angle_deg,
                            issued_at: '2026-12-26T13:00:00Z',
                          }
                        : null
                    }
                  />
                </div>
              </div>
            </div>

            {/* Pluggable Office Engine Governance */}
            <div data-testid="office-engine-governance" className="space-y-3 rounded-xl border border-border/70 bg-muted/15 p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0 text-xs font-medium">
                  {zh ? '专业 Office 引擎治理（WOPI / ONLYOFFICE / WPS）' : 'Office Engine Governance (WOPI / ONLYOFFICE / WPS)'}
                </div>
                <div className="flex items-center gap-2">
                  {probeResult && (
                    <Badge
                      variant={probeResult.ok ? 'success' : 'destructive'}
                      className="max-w-[240px] truncate text-[10px]"
                      title={probeResult.detail}
                    >
                      <span className="truncate">
                        {probeResult.ok ? 'OK: ' : 'ERR: '}
                        {probeResult.detail}
                      </span>
                    </Badge>
                  )}
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    className="h-6 gap-1 text-[10px]"
                    disabled={!effectiveCanManage || probingEngine}
                    onClick={() => void handleProbeEngine()}
                  >
                    <PlugZap className="size-3" />
                    {probingEngine ? (zh ? '探测中…' : 'Probing…') : zh ? '测试引擎连通性' : 'Probe Engine'}
                  </Button>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <div className="space-y-1">
                  <Label className="text-[11px]">{zh ? '引擎提供者' : 'Office Engine Provider'}</Label>
                  <NativeSelect
                    disabled={!effectiveCanManage}
                    value={officeEngine.provider}
                    onChange={(e) => updateOfficeEngine({ provider: e.target.value as OfficeEngineProvider })}
                    className="h-8 text-xs"
                  >
                    {OFFICE_ENGINE_PROVIDERS.map((p) => (
                      <option key={p} value={p}>
                        {p === 'minimal_local'
                          ? zh
                            ? 'minimal_local（纯 Python 安全解析）'
                            : 'minimal_local (Pure Python safe extract)'
                          : p === 'raster_worker'
                            ? zh
                              ? 'raster_worker（隔离 LibreOffice + Poppler 分页图）'
                              : 'raster_worker (Isolated LibreOffice + Poppler)'
                            : p === 'collabora_wopi'
                              ? zh
                                ? 'collabora_wopi（Collabora Online MPL-2.0 / M365 WOPI）'
                                : 'collabora_wopi (Collabora Online / M365 WOPI)'
                              : p === 'onlyoffice'
                                ? zh
                                  ? 'onlyoffice（ONLYOFFICE Docs JWT 集成）'
                                  : 'onlyoffice (ONLYOFFICE Docs JWT)'
                                : zh
                                  ? 'wps_weboffice（WPS WebOffice 启动契约只读原型）'
                                  : 'wps_weboffice (WPS WebOffice Read-only Prototype)'}
                      </option>
                    ))}
                  </NativeSelect>
                </div>

                <div className="space-y-1">
                  <Label className="text-[11px]">{zh ? '引擎不可用降级策略' : 'Fallback Policy'}</Label>
                  <NativeSelect
                    disabled={!effectiveCanManage}
                    value={officeEngine.fallback_policy}
                    onChange={(e) => updateOfficeEngine({ fallback_policy: e.target.value as OfficeFallbackPolicy })}
                    className="h-8 text-xs"
                  >
                    {OFFICE_FALLBACK_POLICIES.map((fp) => (
                      <option key={fp} value={fp}>
                        {fp === 'fallback_to_raster'
                          ? zh
                            ? '降级至隔离分页图（fallback_to_raster）'
                            : 'Fallback to Raster Worker'
                          : fp === 'fallback_to_minimal'
                            ? zh
                              ? '降级至安全文本大纲（fallback_to_minimal）'
                              : 'Fallback to Safe Outline'
                            : zh
                              ? '严格失败关闭拒绝预览（fail_closed）'
                              : 'Fail Closed (Deny Preview)'}
                      </option>
                    ))}
                  </NativeSelect>
                </div>

                <div className="space-y-1">
                  <Label className="text-[11px]">{zh ? '会话 Token 有效期（秒）' : 'Session TTL (seconds)'}</Label>
                  <Input
                    type="number"
                    min={60}
                    max={14400}
                    disabled={!effectiveCanManage}
                    value={officeEngine.session_ttl_seconds}
                    onChange={(e) =>
                      updateOfficeEngine({
                        session_ttl_seconds: Math.max(60, Math.min(14400, Number(e.target.value) || 1800)),
                      })
                    }
                    className="h-8 font-mono text-xs"
                  />
                </div>

                {officeEngine.provider !== 'minimal_local' && officeEngine.provider !== 'raster_worker' && (
                  <>
                    <div className="space-y-1">
                      <Label className="text-[11px]">{zh ? '后端引擎内部端点 URL' : 'Engine Internal Endpoint URL'}</Label>
                      <Input
                        disabled={!effectiveCanManage}
                        value={officeEngine.endpoint_url ?? ''}
                        onChange={(e) => updateOfficeEngine({ endpoint_url: e.target.value.trim() || null })}
                        placeholder="https://collabora.internal:9980"
                        className="h-8 font-mono text-xs"
                      />
                    </div>

                    <div className="space-y-1">
                      <Label className="text-[11px]">{zh ? '浏览器访问 Origin（可选）' : 'Public Frame Origin (optional)'}</Label>
                      <Input
                        disabled={!effectiveCanManage}
                        value={officeEngine.public_frame_origin ?? ''}
                        onChange={(e) => updateOfficeEngine({ public_frame_origin: e.target.value.trim() || null })}
                        placeholder="https://office.example.com"
                        className="h-8 font-mono text-xs"
                      />
                    </div>

                    <div className="space-y-1">
                      <Label className="text-[11px]">{zh ? '逻辑凭据 ID（JWT / AppSecret）' : 'Logical Secret ID (JWT / AppSecret)'}</Label>
                      <Input
                        disabled={!effectiveCanManage}
                        value={officeEngine.logical_secret_id ?? ''}
                        onChange={(e) => updateOfficeEngine({ logical_secret_id: e.target.value.trim() || null })}
                        placeholder="sec_onlyoffice_jwt"
                        className="h-8 font-mono text-xs"
                      />
                    </div>

                    <div className="space-y-1 sm:col-span-2 lg:col-span-3">
                      <Label className="text-[11px]">{zh ? 'WOPI / Callback 宿主回连基地址（可选）' : 'WOPI / Callback Host Base URL (optional)'}</Label>
                      <Input
                        disabled={!effectiveCanManage}
                        value={officeEngine.wopi_host_base_url ?? ''}
                        onChange={(e) => updateOfficeEngine({ wopi_host_base_url: e.target.value.trim() || null })}
                        placeholder="http://veronica-control:8080"
                        className="h-8 font-mono text-xs"
                      />
                    </div>
                  </>
                )}

                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">
                      {zh ? '允许外部 Office 引擎在线编辑' : 'Allow External Office Engine Edit'}
                    </div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh
                        ? '用于 Collabora / ONLYOFFICE 对 DOCX/PPTX/XLSX/ODT/ODP/ODS 的在线会话编辑（受 WOPI Lock + CAS 保护）；内置原生本地结构化编辑适用于 DOCX/PPTX/XLSX，并由下方格式表独立控制'
                        : 'Enables Collabora / ONLYOFFICE online edit sessions for DOCX/PPTX/XLSX/ODT/ODP/ODS (WOPI Lock + CAS); native local structured editing applies to DOCX/PPTX/XLSX and is controlled per format below'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage}
                    checked={Boolean(officeEngine.allow_office_edit)}
                    onCheckedChange={(v) => updateOfficeEngine({ allow_office_edit: Boolean(v) })}
                  />
                </div>

                <div className="flex items-center justify-between gap-2 rounded-lg border bg-background/70 px-3 py-2">
                  <div className="min-w-0">
                    <div className="text-[11.5px] font-medium">{zh ? '允许 PPT/ODP 全屏放映' : 'Allow Slide Presentation'}</div>
                    <div className="text-[10px] text-muted-foreground">
                      {zh ? '开启演示文稿全屏放映与演讲者备注' : 'Enable fullscreen slideshow & speaker notes'}
                    </div>
                  </div>
                  <Switch
                    disabled={!effectiveCanManage}
                    checked={Boolean(officeEngine.allow_office_present)}
                    onCheckedChange={(v) => updateOfficeEngine({ allow_office_present: Boolean(v) })}
                  />
                </div>
              </div>
            </div>

            {/* Per-Format Matrix */}
            <TooltipProvider delayDuration={150}>
              <div className="overflow-x-auto rounded-xl border">
                <table className="w-full text-left text-xs">
                  <thead className="border-b bg-muted/40 text-[11px] text-muted-foreground">
                    <tr>
                      <th className="px-3 py-2 font-medium">{zh ? '格式' : 'Format'}</th>
                      <th className="px-3 py-2 text-center font-medium">{zh ? '允许预览' : 'Preview'}</th>
                      <th className="px-3 py-2 text-center font-medium">{zh ? '允许在线编辑' : 'Online Edit'}</th>
                      <th className="px-3 py-2 text-center font-medium">{zh ? '允许下载' : 'Download'}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {PREVIEW_FORMATS.map((fmt) => {
                      const rule = draft.formats[fmt] ?? { allow_preview: true, allow_edit: false, allow_download: true };
                      const isWritableOfficeFmt = WRITABLE_OFFICE_FORMAT_SET.has(fmt);
                      const supportsEdit = EDITABLE_FORMATS.has(fmt) || isWritableOfficeFmt;
                      const readonlyReasonEntry =
                        fmt in READONLY_FORMAT_REASONS
                          ? READONLY_FORMAT_REASONS[fmt as ReadonlyPreviewFormat]
                          : null;
                      const readonlyReason = readonlyReasonEntry
                        ? zh
                          ? readonlyReasonEntry.zh
                          : readonlyReasonEntry.en
                        : zh
                          ? '该格式暂不支持在线编辑。'
                          : 'Online editing is not supported for this format.';
                      return (
                        <tr key={fmt} className="hover:bg-muted/25">
                          <td className="px-3 py-1.5 font-mono text-[11px] font-medium uppercase">
                            <div className="flex items-center gap-2">
                              <FileTypeIcon format={fmt} className="size-4 shrink-0" />
                              <span>{fmt}</span>
                            </div>
                          </td>
                          <td className="px-3 py-1.5 text-center">
                            <Switch
                              disabled={!effectiveCanManage}
                              checked={rule.allow_preview}
                              onCheckedChange={(v) => updateFormatRule(fmt, 'allow_preview', Boolean(v))}
                            />
                          </td>
                          <td className="px-3 py-1.5 text-center">
                            {supportsEdit ? (
                              <Switch
                                disabled={!effectiveCanManage}
                                checked={rule.allow_edit}
                                onCheckedChange={(v) => updateFormatRule(fmt, 'allow_edit', Boolean(v))}
                              />
                            ) : (
                              <span className="inline-flex items-center justify-center gap-1 text-[10px] text-muted-foreground">
                                <span>{zh ? '只读' : 'Read-only'}</span>
                                <Tooltip>
                                  <TooltipTrigger asChild>
                                    <button
                                      type="button"
                                      data-testid={`readonly-reason-${fmt}`}
                                      aria-label={
                                        zh
                                          ? `${fmt.toUpperCase()} 只读原因说明：${readonlyReason}`
                                          : `${fmt.toUpperCase()} read-only explanation: ${readonlyReason}`
                                      }
                                      className="inline-flex size-4 shrink-0 cursor-help items-center justify-center rounded-full text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-1"
                                    >
                                      <CircleHelp className="size-3.5" aria-hidden="true" />
                                    </button>
                                  </TooltipTrigger>
                                  <TooltipContent
                                    side="top"
                                    sideOffset={6}
                                    className="max-w-xs text-left leading-relaxed"
                                  >
                                    {readonlyReason}
                                  </TooltipContent>
                                </Tooltip>
                              </span>
                            )}
                          </td>
                          <td className="px-3 py-1.5 text-center">
                            <Switch
                              disabled={!effectiveCanManage}
                              checked={rule.allow_download}
                              onCheckedChange={(v) => updateFormatRule(fmt, 'allow_download', Boolean(v))}
                            />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </TooltipProvider>

            {effectiveCanManage && (
              <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3">
                <Input
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder={zh ? '审计原因（可选）' : 'Audit reason (optional)'}
                  className="h-8 max-w-sm flex-1 text-xs"
                />
                <div className="flex items-center gap-2">
                  {selectedAppId && serverData?.source === 'app_override' && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="h-8 gap-1.5 text-xs"
                      disabled={saving}
                      onClick={() => void handleResetInherit()}
                    >
                      <RotateCcw className="size-3.5" />
                      {zh ? '恢复继承租户默认' : 'Inherit Tenant Default'}
                    </Button>
                  )}
                  <Button
                    type="button"
                    size="sm"
                    className="h-8 gap-1.5 text-xs"
                    disabled={saving}
                    onClick={() => void handleSave()}
                  >
                    <Save className="size-3.5" />
                    {saving ? (zh ? '保存中…' : 'Saving…') : zh ? '保存策略' : 'Save Policy'}
                  </Button>
                </div>
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
