'use client';

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  Check,
  CheckCircle2,
  Gauge,
  MousePointerClick,
  RefreshCw,
  RotateCcw,
  Save,
  Sparkles,
  Zap,
} from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';

export type InteractionPreset = 'instant' | 'balanced' | 'humanized' | 'custom';
export type CursorVisibility = 'hidden' | 'page' | 'desktop_preferred';
export type CursorMotion = 'instant' | 'smooth' | 'bezier';
export type TypingCadence = 'instant' | 'chunked' | 'human';
export type ScrollMotion = 'instant' | 'smooth';

export interface SandboxInteractionPolicyData {
  schema_version: number;
  preset: InteractionPreset;
  cursor_visibility: CursorVisibility;
  cursor_motion: CursorMotion;
  click_feedback: boolean;
  typing_cadence: TypingCadence;
  scroll_motion: ScrollMotion;
  pre_action_pause_ms: number;
}

interface PolicyResponse {
  tenant_id: string;
  app_id: string | null;
  can_manage: boolean;
  source: 'app_override' | 'tenant_default' | 'system_default';
  scope_version: number;
  inherited: boolean;
  effective: SandboxInteractionPolicyData;
  tenant_policy?: {
    version: number;
    updated_by?: string;
    updated_at?: number;
    reason?: string;
  } | null;
  app_policy?: {
    version: number;
    inherited: boolean;
    updated_by?: string;
    updated_at?: number;
    reason?: string;
  } | null;
  presets?: Record<string, SandboxInteractionPolicyData>;
}

interface TenantAppLite {
  app_id: string;
  display_name?: string;
  state?: string;
}

const DEFAULT_PRESETS: Record<'instant' | 'balanced' | 'humanized', SandboxInteractionPolicyData> = {
  instant: {
    schema_version: 1,
    preset: 'instant',
    cursor_visibility: 'hidden',
    cursor_motion: 'instant',
    click_feedback: false,
    typing_cadence: 'instant',
    scroll_motion: 'instant',
    pre_action_pause_ms: 0,
  },
  balanced: {
    schema_version: 1,
    preset: 'balanced',
    cursor_visibility: 'page',
    cursor_motion: 'smooth',
    click_feedback: true,
    typing_cadence: 'chunked',
    scroll_motion: 'smooth',
    pre_action_pause_ms: 0,
  },
  humanized: {
    schema_version: 1,
    preset: 'humanized',
    cursor_visibility: 'desktop_preferred',
    cursor_motion: 'bezier',
    click_feedback: true,
    typing_cadence: 'human',
    scroll_motion: 'smooth',
    pre_action_pause_ms: 120,
  },
};

function inferPreset(p: SandboxInteractionPolicyData): InteractionPreset {
  for (const key of ['instant', 'balanced', 'humanized'] as const) {
    const spec = DEFAULT_PRESETS[key];
    if (
      p.cursor_visibility === spec.cursor_visibility &&
      p.cursor_motion === spec.cursor_motion &&
      p.click_feedback === spec.click_feedback &&
      p.typing_cadence === spec.typing_cadence &&
      p.scroll_motion === spec.scroll_motion &&
      p.pre_action_pause_ms === spec.pre_action_pause_ms
    ) {
      return key;
    }
  }
  return 'custom';
}

function policiesEqual(a: SandboxInteractionPolicyData, b: SandboxInteractionPolicyData): boolean {
  return (
    a.cursor_visibility === b.cursor_visibility &&
    a.cursor_motion === b.cursor_motion &&
    a.click_feedback === b.click_feedback &&
    a.typing_cadence === b.typing_cadence &&
    a.scroll_motion === b.scroll_motion &&
    a.pre_action_pause_ms === b.pre_action_pause_ms
  );
}

export function SandboxInteractionPolicyCard({
  csrf,
  canManage,
}: {
  csrf: string;
  canManage: boolean;
}) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  const [selectedAppId, setSelectedAppId] = useState<string>('');
  const [apps, setApps] = useState<TenantAppLite[]>([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [serverData, setServerData] = useState<PolicyResponse | null>(null);
  const [draft, setDraft] = useState<SandboxInteractionPolicyData>(DEFAULT_PRESETS.balanced);
  const [reason, setReason] = useState('');

  const loadApps = useCallback(async () => {
    const res = await apiJson<{ applications?: TenantAppLite[] }>('/api/tenant/applications');
    if (res.ok && Array.isArray(res.data.applications)) {
      setApps(res.data.applications.filter((a) => a.state !== 'archived'));
    }
  }, []);

  const loadPolicy = useCallback(async (appId: string) => {
    setLoading(true);
    setError(null);
    const qs = appId ? `?app_id=${encodeURIComponent(appId)}` : '';
    const res = await apiJson<PolicyResponse>(`/api/tenant/sandbox/interaction-policy${qs}`);
    setLoading(false);
    if (!res.ok || !res.data?.effective) {
      setError(res.error || (zh ? '加载沙箱交互策略失败' : 'Failed to load sandbox interaction policy'));
      return;
    }
    setServerData(res.data);
    setDraft(res.data.effective);
  }, [zh]);

  useEffect(() => {
    void loadApps();
  }, [loadApps]);

  useEffect(() => {
    setNotice(null);
    setReason('');
    void loadPolicy(selectedAppId);
  }, [selectedAppId, loadPolicy]);

  const effectiveCanManage = Boolean(canManage && (serverData?.can_manage ?? true));
  const isDirty = useMemo(() => {
    if (!serverData) return false;
    return !policiesEqual(draft, serverData.effective);
  }, [draft, serverData]);

  const activePreset = useMemo(() => inferPreset(draft), [draft]);

  const handleSelectPreset = (presetKey: 'instant' | 'balanced' | 'humanized') => {
    if (!effectiveCanManage) return;
    const base = serverData?.presets?.[presetKey] ?? DEFAULT_PRESETS[presetKey];
    setDraft({ ...base, preset: presetKey });
    setNotice(null);
  };

  const updateDraftField = <K extends keyof SandboxInteractionPolicyData>(
    key: K,
    val: SandboxInteractionPolicyData[K],
  ) => {
    setDraft((prev) => {
      const next: SandboxInteractionPolicyData = { ...prev, [key]: val };
      if (key === 'cursor_visibility' && val === 'hidden') {
        next.cursor_motion = 'instant';
      }
      next.preset = inferPreset(next);
      return next;
    });
    setNotice(null);
  };

  const handleSave = async () => {
    if (!effectiveCanManage || saving) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    const body: Record<string, unknown> = {
      expected_version: serverData?.scope_version ?? 0,
      policy: {
        schema_version: 1,
        preset: activePreset,
        cursor_visibility: draft.cursor_visibility,
        cursor_motion: draft.cursor_motion,
        click_feedback: draft.click_feedback,
        typing_cadence: draft.typing_cadence,
        scroll_motion: draft.scroll_motion,
        pre_action_pause_ms: draft.pre_action_pause_ms,
      },
      reason: reason.trim(),
    };
    if (selectedAppId) {
      body.app_id = selectedAppId;
    }
    const res = await apiJson<PolicyResponse>('/api/tenant/sandbox/interaction-policy', {
      method: 'PUT',
      csrfToken: csrf,
      body,
    });
    setSaving(false);
    if (!res.ok) {
      if (res.status === 409) {
        setError(
          zh
            ? '策略版本已变更（并发冲突），已重新拉取最新配置，请确认后再保存。'
            : 'Policy version conflict detected. Reloaded latest configuration — please review and retry.',
        );
        void loadPolicy(selectedAppId);
        return;
      }
      setError(`${zh ? '保存策略失败' : 'Failed to save policy'} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    setServerData(res.data);
    setDraft(res.data.effective);
    setReason('');
    toast.success(
      zh
        ? '沙箱交互策略已保存，下一次浏览器操作立即生效。'
        : 'Sandbox interaction policy saved. Takes effect immediately on the next browser action.',
    );
  };

  const handleResetToInherit = async () => {
    if (!effectiveCanManage || !selectedAppId || saving) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    const res = await apiJson<PolicyResponse>('/api/tenant/sandbox/interaction-policy', {
      method: 'PUT',
      csrfToken: csrf,
      body: {
        app_id: selectedAppId,
        inherit: true,
        expected_version: serverData?.scope_version ?? 0,
        reason: reason.trim() || 'inherit-tenant-default',
      },
    });
    setSaving(false);
    if (!res.ok) {
      setError(`${zh ? '恢复继承失败' : 'Failed to revert to tenant default'} (${res.status}): ${res.error ?? ''}`);
      if (res.status === 409) void loadPolicy(selectedAppId);
      return;
    }
    setServerData(res.data);
    setDraft(res.data.effective);
    setReason('');
    toast.success(zh ? '已恢复继承租户默认交互策略。' : 'Reverted application to inherit tenant default policy.');
  };

  const sourceBadge = (() => {
    if (!serverData) return null;
    if (serverData.source === 'app_override') {
      return (
        <Badge variant="outline" className="border-sky-500/40 bg-sky-500/10 text-[10px] text-sky-600 dark:text-sky-300">
          {zh ? '应用独立覆盖' : 'App Override'}
        </Badge>
      );
    }
    if (serverData.source === 'tenant_default') {
      return (
        <Badge variant="secondary" className="text-[10px]">
          {selectedAppId
            ? zh
              ? '继承租户默认'
              : 'Inherited from Tenant'
            : zh
              ? '租户默认'
              : 'Tenant Default'}
        </Badge>
      );
    }
    return (
      <Badge variant="outline" className="text-[10px] text-muted-foreground">
        {zh ? '系统默认' : 'System Default'}
      </Badge>
    );
  })();

  const presetCards = [
    {
      id: 'instant' as const,
      icon: Zap,
      title: zh ? '极速模式' : 'Instant',
      badge: zh ? '0 动画延迟' : '0ms Overhead',
      desc: zh
        ? '隐藏光标动画、即时输入与瞬间滚动，适合批处理与高吞吐自动化。'
        : 'No cursor animation, instant typing & scroll. Best for batch & high-throughput runs.',
    },
    {
      id: 'balanced' as const,
      icon: Gauge,
      title: zh ? '标准模式' : 'Balanced',
      badge: zh ? '推荐默认' : 'Default',
      desc: zh
        ? '页面内可见 AI 光标平滑跟随、点击涟漪、分段输入与平滑滚动，兼顾观感与速度。'
        : 'Visible smooth in-page AI cursor, click ripple, chunked typing & smooth scroll.',
    },
    {
      id: 'humanized' as const,
      icon: Sparkles,
      title: zh ? '拟人演示' : 'Humanized',
      badge: zh ? '贝塞尔光标' : 'Bezier Cursor',
      desc: zh
        ? '贝塞尔曲线滑行（优先同步桌面光标）、操作前短暂停顿与自然打字节奏，最像真人操作。'
        : 'Curved Bezier cursor glide (desktop pointer preferred), brief hover pause & natural typing.',
    },
  ];

  return (
    <Card data-testid="sandbox-interaction-policy-card">
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0 space-y-1">
            <CardTitle className="flex flex-wrap items-center gap-2 text-sm">
              <MousePointerClick className="size-4 text-primary" />
              <span>{zh ? '沙箱交互与拟人策略' : 'Sandbox Interaction Policy'}</span>
              {sourceBadge}
              {serverData && (
                <span className="font-mono text-[10px] font-normal text-muted-foreground">
                  v{serverData.scope_version}
                </span>
              )}
              {activePreset === 'custom' && (
                <Badge variant="outline" className="text-[10px]">
                  {zh ? '自定义' : 'Custom'}
                </Badge>
              )}
            </CardTitle>
            <CardDescription className="text-xs leading-relaxed">
              {zh
                ? '配置 AI 在沙箱浏览器与桌面中的可见鼠标轨迹、点击反馈、打字节奏与滚动方式。策略配置在执行层生效，不额外占用模型上下文。'
                : 'Configure visible AI cursor motion, click feedback, typing cadence, and scroll smoothness at the sandbox execution boundary without consuming extra model context.'}
            </CardDescription>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            {apps.length > 0 && (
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
            )}
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-7"
              disabled={loading}
              onClick={() => void loadPolicy(selectedAppId)}
              title={zh ? '刷新策略' : 'Refresh policy'}
            >
              <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {error && (
          <Alert variant="destructive" className="py-2">
            <AlertCircle className="size-3.5" />
            <AlertDescription className="text-xs">{error}</AlertDescription>
          </Alert>
        )}
        {notice && (
          <Alert className="border-emerald-500/30 bg-emerald-500/10 py-2 text-emerald-700 dark:text-emerald-300">
            <CheckCircle2 className="size-3.5" />
            <AlertDescription className="text-xs">{notice}</AlertDescription>
          </Alert>
        )}

        {/* Preset Cards */}
        <div className="grid gap-2.5 md:grid-cols-3">
          {presetCards.map((item) => {
            const Icon = item.icon;
            const selected = activePreset === item.id;
            return (
              <button
                key={item.id}
                type="button"
                disabled={!effectiveCanManage}
                onClick={() => handleSelectPreset(item.id)}
                className={cn(
                  'group flex flex-col gap-1.5 rounded-xl border p-3 text-left transition-all',
                  effectiveCanManage ? 'cursor-pointer' : 'cursor-default opacity-80',
                  selected
                    ? 'border-primary bg-primary/[0.06] ring-1 ring-primary/30'
                    : 'border-border/80 bg-card hover:border-foreground/25 hover:bg-accent/40',
                )}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
                    <Icon className={cn('size-3.5', selected ? 'text-primary' : 'text-muted-foreground')} />
                    {item.title}
                  </span>
                  <div className="flex items-center gap-1">
                    <Badge variant={selected ? 'default' : 'secondary'} className="h-4 px-1.5 text-[9.5px] font-normal">
                      {item.badge}
                    </Badge>
                    {selected && <Check className="size-3.5 text-primary" />}
                  </div>
                </div>
                <p className="text-[11px] leading-relaxed text-muted-foreground">{item.desc}</p>
              </button>
            );
          })}
        </div>

        {/* Fine-Grained Extensible Parameters */}
        <div className="grid gap-3 rounded-xl border border-border/70 bg-muted/20 p-3.5 sm:grid-cols-2 lg:grid-cols-3">
          <div className="space-y-1.5">
            <Label className="text-[11.5px]">{zh ? 'AI 光标可见模式' : 'AI Cursor Visibility'}</Label>
            <NativeSelect
              disabled={!effectiveCanManage}
              value={draft.cursor_visibility}
              onChange={(e) => updateDraftField('cursor_visibility', e.target.value as CursorVisibility)}
              className="h-8 w-full text-xs"
            >
              <option value="hidden">{zh ? '关闭光标（hidden）' : 'Hidden'}</option>
              <option value="page">{zh ? '页面内可见 AI 光标（page）' : 'In-Page AI Cursor'}</option>
              <option value="desktop_preferred">
                {zh ? '页面 + 桌面系统光标同步（desktop_preferred）' : 'Page + Desktop Pointer (Preferred)'}
              </option>
            </NativeSelect>
          </div>

          <div className="space-y-1.5">
            <Label className="text-[11.5px]">{zh ? '鼠标移动轨迹' : 'Cursor Trajectory'}</Label>
            <NativeSelect
              disabled={!effectiveCanManage || draft.cursor_visibility === 'hidden'}
              value={draft.cursor_motion}
              onChange={(e) => updateDraftField('cursor_motion', e.target.value as CursorMotion)}
              className="h-8 w-full text-xs"
            >
              <option value="instant">{zh ? '瞬间定位（instant）' : 'Instant'}</option>
              <option value="smooth">{zh ? '平滑缓动（smooth）' : 'Smooth Ease-Out'}</option>
              <option value="bezier">{zh ? '贝塞尔自然曲线（bezier）' : 'Curved Bezier Arc'}</option>
            </NativeSelect>
          </div>

          <div className="space-y-1.5">
            <Label className="text-[11.5px]">{zh ? '打字节奏' : 'Typing Cadence'}</Label>
            <NativeSelect
              disabled={!effectiveCanManage}
              value={draft.typing_cadence}
              onChange={(e) => updateDraftField('typing_cadence', e.target.value as TypingCadence)}
              className="h-8 w-full text-xs"
            >
              <option value="instant">{zh ? '即时写入（instant）' : 'Instant'}</option>
              <option value="chunked">{zh ? '平滑分段（chunked）' : 'Smooth Chunked'}</option>
              <option value="human">{zh ? '拟人自然节奏（human）' : 'Natural Human Cadence'}</option>
            </NativeSelect>
          </div>

          <div className="space-y-1.5">
            <Label className="text-[11.5px]">{zh ? '页面滚动方式' : 'Scroll Motion'}</Label>
            <NativeSelect
              disabled={!effectiveCanManage}
              value={draft.scroll_motion}
              onChange={(e) => updateDraftField('scroll_motion', e.target.value as ScrollMotion)}
              className="h-8 w-full text-xs"
            >
              <option value="instant">{zh ? '瞬间滚动（instant）' : 'Instant'}</option>
              <option value="smooth">{zh ? '缓动分段滚动（smooth）' : 'Smooth Eased'}</option>
            </NativeSelect>
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <Label className="text-[11.5px]">{zh ? '点击前悬停停顿' : 'Pre-Click Hover Pause'}</Label>
              <span className="font-mono text-[11px] text-muted-foreground tabular-nums">
                {draft.pre_action_pause_ms} ms
              </span>
            </div>
            <input
              type="range"
              min={0}
              max={500}
              step={20}
              disabled={!effectiveCanManage}
              value={draft.pre_action_pause_ms}
              onChange={(e) => updateDraftField('pre_action_pause_ms', Number(e.target.value))}
              className="h-8 w-full cursor-pointer accent-primary disabled:cursor-not-allowed"
            />
          </div>

          <div className="flex items-center justify-between gap-3 rounded-lg border border-border/60 bg-background/60 px-3 py-2">
            <div className="min-w-0">
              <div className="text-[11.5px] font-medium text-foreground">
                {zh ? '点击涟漪与动作标签' : 'Click Ripple & Action Tag'}
              </div>
              <div className="text-[10.5px] text-muted-foreground">
                {zh ? '点击时显示光圈反馈与简短动作提示' : 'Show pulse ring and non-sensitive label on click'}
              </div>
            </div>
            <Switch
              disabled={!effectiveCanManage}
              checked={draft.click_feedback}
              onCheckedChange={(checked) => updateDraftField('click_feedback', Boolean(checked))}
              aria-label={zh ? '点击涟漪与动作标签' : 'Click ripple and action tag'}
            />
          </div>
        </div>

        {/* Save & Audit Bar */}
        {effectiveCanManage && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/60 pt-3">
            <Input
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder={zh ? '变更说明（可选，记入控制平面审计日志）' : 'Change reason (optional, recorded in audit log)'}
              className="h-8 max-w-sm flex-1 text-xs"
            />
            <div className="flex shrink-0 items-center gap-2">
              {selectedAppId && serverData?.source === 'app_override' && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="h-8 gap-1.5 text-xs"
                  disabled={saving}
                  onClick={() => void handleResetToInherit()}
                >
                  <RotateCcw className="size-3.5" />
                  {zh ? '恢复继承租户默认' : 'Inherit Tenant Default'}
                </Button>
              )}
              <Button
                type="button"
                size="sm"
                className="h-8 gap-1.5 text-xs"
                disabled={saving || (!isDirty && !(selectedAppId && serverData?.inherited))}
                onClick={() => void handleSave()}
              >
                <Save className="size-3.5" />
                {saving
                  ? zh
                    ? '保存中…'
                    : 'Saving…'
                  : selectedAppId && serverData?.inherited
                    ? zh
                      ? '保存为应用覆盖'
                      : 'Save App Override'
                    : zh
                      ? '保存交互策略'
                      : 'Save Policy'}
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
