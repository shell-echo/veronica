'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  Check,
  Copy,
  ExternalLink,
  Link2,
  Loader2,
  Lock,
  RefreshCw,
  Share2,
  ShieldCheck,
  Trash2,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import { NativeSelect } from '@/components/ui/select';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { toast } from '@/lib/toast';
import {
  createPreviewShare,
  fetchShareAccessLogs,
  listPreviewShares,
  revokePreviewShare,
  type ShareAccessLogsResponse,
} from '@/lib/preview/api';
import type { PreviewSource } from '@/lib/preview/contract';
import type { ShareGrantSummary, ShareVisibility } from '@/lib/preview/shareContract';
import type { Delivery } from '@/lib/workspace/artifacts';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';

export interface CustomShareSource {
  id: string;
  source: PreviewSource;
  filename: string;
  subtitle?: string;
}

export interface TaskShareDialogProps {
  open: boolean;
  onClose: () => void;
  sessionId: string;
  files?: Delivery[];
  customSources?: CustomShareSource[];
  csrfToken?: string;
}

export function TaskShareDialog({
  open,
  onClose,
  sessionId,
  files = [],
  customSources,
  csrfToken,
}: TaskShareDialogProps) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  const shareableItems: CustomShareSource[] =
    customSources && customSources.length > 0
      ? customSources
      : files
          .filter((f) => f.status === 'available')
          .map((f) => ({
            id: f.revision_id,
            source: {
              kind: 'delivery_revision' as const,
              session_id: sessionId,
              revision_id: f.revision_id,
            },
            filename: f.filename,
            subtitle: f.revision_id.slice(0, 12),
          }));

  const defaultShareTitle =
    customSources && customSources.length === 1
      ? zh
        ? `只读分享 · ${customSources[0].filename}`
        : `Read-Only Share · ${customSources[0].filename}`
      : zh
        ? '任务产物只读分享'
        : 'Task Artifacts Read-Only Share';

  // Least-privilege initial state: no pre-selected artifacts, download & transcript off, passcode empty
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [title, setTitle] = useState(defaultShareTitle);
  const [description, setDescription] = useState('');
  const [visibility, setVisibility] = useState<ShareVisibility>('tenant_internal');
  const [invitedText, setInvitedText] = useState('');
  const [ttlHours, setTtlHours] = useState(24);
  const [passcode, setPasscode] = useState('');
  const [maxViews, setMaxViews] = useState('');
  const [allowDownload, setAllowDownload] = useState(false);
  const [includeTranscript, setIncludeTranscript] = useState(false);

  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdUrl, setCreatedUrl] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const [shares, setShares] = useState<ShareGrantSummary[]>([]);
  const [loadingShares, setLoadingShares] = useState(false);
  const [revokingId, setRevokingId] = useState<string | null>(null);
  const [auditShareId, setAuditShareId] = useState<string | null>(null);
  const [auditLoading, setAuditLoading] = useState(false);
  const [auditError, setAuditError] = useState<string | null>(null);
  const [auditData, setAuditData] = useState<ShareAccessLogsResponse | null>(null);

  // Dialog generation + independent per-action sequence counters (P1-16)
  const dialogGenRef = useRef(0);
  const listSeqRef = useRef(0);
  const createSeqRef = useRef(0);
  const revokeSeqRef = useRef(0);
  const auditSeqRef = useRef(0);
  const copyTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadExistingShares = useCallback(async (expectedGen?: number) => {
    if (!sessionId) return;
    const myGen = expectedGen ?? dialogGenRef.current;
    const mySeq = ++listSeqRef.current;
    setLoadingShares(true);
    try {
      const res = await listPreviewShares({ sessionId });
      if (dialogGenRef.current !== myGen || listSeqRef.current !== mySeq) return;
      if (res.ok && Array.isArray(res.data.items)) {
        setShares(res.data.items);
      }
    } finally {
      if (dialogGenRef.current === myGen && listSeqRef.current === mySeq) {
        setLoadingShares(false);
      }
    }
  }, [sessionId]);

  const loadShareAudit = useCallback(async (shareId: string) => {
    const myGen = dialogGenRef.current;
    const mySeq = ++auditSeqRef.current;
    setAuditLoading(true);
    setAuditError(null);
    try {
      const res = await fetchShareAccessLogs(shareId, { limit: 50, offset: 0 });
      if (dialogGenRef.current !== myGen || auditSeqRef.current !== mySeq) return;
      if (!res.ok) {
        setAuditData(null);
        setAuditError(res.error || `HTTP ${res.status}`);
        return;
      }
      setAuditData(res.data);
    } finally {
      if (dialogGenRef.current === myGen && auditSeqRef.current === mySeq) {
        setAuditLoading(false);
      }
    }
  }, []);

  const toggleAuditForShare = (shareId: string) => {
    auditSeqRef.current += 1;
    if (auditShareId === shareId) {
      setAuditShareId(null);
      setAuditData(null);
      setAuditError(null);
      setAuditLoading(false);
      return;
    }
    setAuditShareId(shareId);
    setAuditData(null);
    setAuditError(null);
    void loadShareAudit(shareId);
  };

  useEffect(() => {
    const nextGen = ++dialogGenRef.current;
    listSeqRef.current += 1;
    createSeqRef.current += 1;
    revokeSeqRef.current += 1;
    auditSeqRef.current += 1;
    if (copyTimerRef.current) {
      clearTimeout(copyTimerRef.current);
      copyTimerRef.current = null;
    }

    // Always reset to least-privilege defaults on open, close, or session switch
    setSelectedIds([]);
    setTitle(defaultShareTitle);
    setDescription('');
    setVisibility('tenant_internal');
    setInvitedText('');
    setTtlHours(24);
    setPasscode('');
    setMaxViews('');
    setAllowDownload(false);
    setIncludeTranscript(false);
    setCreating(false);
    setError(null);
    setCreatedUrl(null);
    setCopied(false);
    setRevokingId(null);
    setAuditShareId(null);
    setAuditLoading(false);
    setAuditError(null);
    setAuditData(null);

    if (open && sessionId) {
      setShares([]);
      void loadExistingShares(nextGen);
    } else {
      setLoadingShares(false);
    }

    return () => {
      dialogGenRef.current += 1;
      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
        copyTimerRef.current = null;
      }
    };
  }, [open, sessionId, defaultShareTitle, loadExistingShares]);

  if (!open) return null;

  const toggleItem = (itemId: string) => {
    setSelectedIds((prev) =>
      prev.includes(itemId) ? prev.filter((id) => id !== itemId) : [...prev, itemId],
    );
  };

  const handleCreate = async () => {
    if (creating) return;
    const sources: PreviewSource[] = shareableItems
      .filter((item) => selectedIds.includes(item.id))
      .map((item) => item.source);
    if (sources.length === 0) {
      setError(zh ? '请至少选择一个可分享的文件或产物。' : 'Select at least one file or artifact to share.');
      return;
    }

    const invited =
      visibility === 'invited_principals'
        ? invitedText
            .split(/[\n,;]+/)
            .map((s) => s.trim())
            .filter(Boolean)
        : [];
    if (visibility === 'invited_principals' && invited.length === 0) {
      setError(
        zh
          ? '受邀人模式至少需要一个主体标识（格式：tenant_id:principal_id）。'
          : 'Invited mode requires at least one principal (format: tenant_id:principal_id).',
      );
      return;
    }

    const parsedMaxViews = maxViews.trim() ? Number.parseInt(maxViews.trim(), 10) : null;
    if (parsedMaxViews !== null && (!Number.isFinite(parsedMaxViews) || parsedMaxViews < 1)) {
      setError(zh ? '最大访问次数必须为正整数。' : 'Max views must be a positive integer.');
      return;
    }

    const myGen = dialogGenRef.current;
    const mySeq = ++createSeqRef.current;
    setCreating(true);
    setError(null);
    setCreatedUrl(null);
    try {
      const res = await createPreviewShare(
        {
          session_id: sessionId,
          title: title.trim() || (zh ? '任务产物只读分享' : 'Shared Task Output'),
          description: description.trim(),
          visibility,
          items: sources,
          expires_in_seconds: Math.max(300, Math.min(30 * 86400, Math.round(ttlHours * 3600))),
          allow_download: allowDownload,
          include_sanitized_transcript: includeTranscript,
          ...(passcode.trim() ? { passcode: passcode.trim() } : {}),
          ...(invited.length > 0 ? { allowed_principals: invited } : {}),
          ...(parsedMaxViews !== null ? { max_views: parsedMaxViews } : {}),
        },
        { csrfToken },
      );
      if (dialogGenRef.current !== myGen || createSeqRef.current !== mySeq) return;

      if (!res.ok) {
        const errCode = res.error || '';
        setError(
          errCode.includes('disabled')
            ? zh
              ? `租户策略未开启此分享模式（${errCode}），请联系管理员在“策略与治理 -> 预览策略”中开启。`
              : `Sharing is disabled by tenant policy (${errCode}). Ask an admin to enable it in Preview Policy.`
            : errCode.includes('share-item-bp03r3-blocked')
              ? zh
                ? `该文件含压缩流或暂未展开的容器结构（${errCode.split(':')[1] || 'BP03R3'}），按安全策略仅支持「租户内可见」分享；请将可见性切换为「租户内可见」后重试。`
                : `This file contains compressed or uninspected streams (${errCode.split(':')[1] || 'BP03R3'}) and cannot be shared via public link. Switch visibility to "Tenant Internal" and try again.`
              : `${zh ? '创建分享失败' : 'Failed to create share'}: ${errCode || res.status}`,
        );
        return;
      }

      const sharePath = res.data.share_url || (res.data.share_token ? `/share/${encodeURIComponent(res.data.share_token)}` : '');
      const absUrl =
        typeof window !== 'undefined' && sharePath
          ? `${window.location.origin}${sharePath}`
          : sharePath;
      setCreatedUrl(absUrl);
      setPasscode('');
      toast.success(zh ? '已创建只读分享链接' : 'Read-only share link created');
      await loadExistingShares(myGen);
    } finally {
      if (dialogGenRef.current === myGen && createSeqRef.current === mySeq) {
        setCreating(false);
      }
    }
  };

  const handleCopy = async (text: string) => {
    const myGen = dialogGenRef.current;
    try {
      await navigator.clipboard.writeText(text);
      if (dialogGenRef.current !== myGen) return;
      setCopied(true);
      toast.success(zh ? '分享链接已复制' : 'Share link copied');
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current);
      copyTimerRef.current = setTimeout(() => {
        if (dialogGenRef.current === myGen) {
          setCopied(false);
        }
      }, 1800);
    } catch {
      toast.error(zh ? '无法访问剪贴板' : 'Clipboard unavailable');
    }
  };

  const handleRevoke = async (shareId: string) => {
    const myGen = dialogGenRef.current;
    const mySeq = ++revokeSeqRef.current;
    setRevokingId(shareId);
    try {
      const res = await revokePreviewShare(shareId, { csrfToken, reason: 'owner-revoked-from-ui' });
      if (dialogGenRef.current !== myGen || revokeSeqRef.current !== mySeq) return;
      if (!res.ok) {
        const msg = `${zh ? '撤销分享失败' : 'Failed to revoke share'}: ${res.error || res.status}`;
        setError(msg);
        toast.error(msg);
        return;
      }
      toast.success(zh ? '已撤销该分享链接' : 'Share link revoked');
      await loadExistingShares(myGen);
    } finally {
      if (dialogGenRef.current === myGen && revokeSeqRef.current === mySeq) {
        setRevokingId(null);
      }
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
      aria-label={zh ? '分享任务与产物' : 'Share Task & Artifacts'}
    >
      <div className="flex max-h-[88vh] w-full max-w-xl flex-col overflow-hidden rounded-2xl border bg-background shadow-xl">
        <div className="flex items-center justify-between border-b px-4 py-3">
          <div className="flex items-center gap-2">
            <Share2 className="size-4 text-primary" />
            <h2 className="text-sm font-semibold">
              {zh ? '受控对外分享（只读隔离快照）' : 'Governed Task & Artifact Share'}
            </h2>
          </div>
          <Button type="button" variant="ghost" size="icon-sm" onClick={onClose}>
            <X className="size-4" />
          </Button>
        </div>

        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 text-xs">
          <Alert className="border-violet-500/30 bg-violet-500/5 py-2">
            <ShieldCheck className="size-3.5 text-violet-600 dark:text-violet-400" />
            <AlertDescription className="text-[11.5px] leading-relaxed">
              {zh
                ? '每次分享会创建独立只读快照与独立加密密钥，不暴露原始会话 ID、沙箱路径或存储凭据；撤销或擦除原会话后外链立即失效。'
                : 'Each share creates an isolated read-only snapshot with its own key—never exposing session IDs, sandbox paths, or credentials. Revocation or session erasure invalidates access immediately.'}
            </AlertDescription>
          </Alert>

          {error && (
            <Alert variant="destructive" className="py-2">
              <AlertCircle className="size-3.5" />
              <AlertDescription className="text-xs">{error}</AlertDescription>
            </Alert>
          )}

          {createdUrl && (
            <div className="space-y-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3">
              <div className="flex items-center justify-between text-[11.5px] font-medium text-emerald-700 dark:text-emerald-300">
                <span className="inline-flex items-center gap-1">
                  <Link2 className="size-3.5" />
                  {zh ? '分享链接已创建（仅展示一次，请立即复制保存）' : 'Share link created (shown ONCE — copy now)'}
                </span>
              </div>
              <div className="flex items-center gap-1.5">
                <Input readOnly value={createdUrl} className="h-8 bg-background font-mono text-[11px]" />
                <Button type="button" size="sm" variant="secondary" className="h-8 gap-1" onClick={() => void handleCopy(createdUrl)}>
                  {copied ? <Check className="size-3.5 text-emerald-600" /> : <Copy className="size-3.5" />}
                  {copied ? (zh ? '已复制' : 'Copied') : zh ? '复制' : 'Copy'}
                </Button>
                <Button asChild size="icon-sm" variant="outline" className="size-8">
                  <a href={createdUrl} target="_blank" rel="noreferrer noopener" title={zh ? '新标签打开' : 'Open'}>
                    <ExternalLink className="size-3.5" />
                  </a>
                </Button>
              </div>
            </div>
          )}

          {/* Create Share Form */}
          <div className="space-y-3 rounded-xl border p-3.5">
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '分享标题' : 'Share Title'}</Label>
                <Input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  maxLength={120}
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '访问范围' : 'Visibility'}</Label>
                <NativeSelect
                  value={visibility}
                  onChange={(e) => setVisibility(e.target.value as ShareVisibility)}
                  className="h-8 text-xs"
                >
                  <option value="tenant_internal">{zh ? '同租户成员登录可见' : 'Tenant Internal (Auth Required)'}</option>
                  <option value="invited_principals">{zh ? '指定受邀人可见' : 'Invited Principals Only'}</option>
                  <option value="public_link">{zh ? '公开只读链接（匿名可访问）' : 'Public Read-Only Link'}</option>
                </NativeSelect>
              </div>
            </div>

            {visibility === 'invited_principals' && (
              <div className="space-y-1">
                <Label className="text-[11px]">
                  {zh ? '受邀主体列表（每行或逗号分隔：tenant_id:principal_id）' : 'Invited Principals (tenant_id:principal_id)'}
                </Label>
                <Input
                  value={invitedText}
                  onChange={(e) => setInvitedText(e.target.value)}
                  placeholder="tenant-a:alice@example.com, tenant-b:bob@example.com"
                  className="h-8 font-mono text-xs"
                />
              </div>
            )}

            <div className="space-y-1">
              <Label className="text-[11px]">{zh ? '分享说明（可选）' : 'Description (optional)'}</Label>
              <Input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                maxLength={500}
                placeholder={zh ? '简要描述本次交付成果…' : 'Brief summary for recipients…'}
                className="h-8 text-xs"
              />
            </div>

            <div className="space-y-1.5">
              <Label className="text-[11px]">
                {zh ? `选择要分享的文件（已选 ${selectedIds.length}/${shareableItems.length}）` : `Select Files (${selectedIds.length}/${shareableItems.length})`}
              </Label>
              <div className="max-h-32 space-y-1 overflow-y-auto rounded-lg border bg-muted/20 p-2">
                {shareableItems.length === 0 ? (
                  <div className="py-2 text-center text-[11px] text-muted-foreground">
                    {zh ? '当前会话暂无可分享的文件或已交付产物。' : 'No shareable files or delivered artifacts available in this session.'}
                  </div>
                ) : (
                  shareableItems.map((item) => {
                    const checked = selectedIds.includes(item.id);
                    return (
                      <label
                        key={item.id}
                        className="flex cursor-pointer items-center justify-between gap-2 rounded px-1.5 py-1 hover:bg-accent/60"
                      >
                        <span className="flex min-w-0 items-center gap-2">
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() => toggleItem(item.id)}
                            className="size-3.5 accent-primary"
                          />
                          <FileTypeIcon filename={item.filename} className="size-3.5 shrink-0" />
                          <span className="truncate font-medium">{item.filename}</span>
                        </span>
                        {item.subtitle && (
                          <span className="max-w-[180px] shrink-0 truncate font-mono text-[10px] text-muted-foreground" title={item.subtitle}>
                            {item.subtitle}
                          </span>
                        )}
                      </label>
                    );
                  })
                )}
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '有效期（小时）' : 'TTL (hours)'}</Label>
                <Input
                  type="number"
                  min={1}
                  max={720}
                  value={ttlHours}
                  onChange={(e) => setTtlHours(Math.max(1, Number(e.target.value) || 1))}
                  className="h-8 font-mono text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '访问密码（可选，4-64位）' : 'Passcode (optional)'}</Label>
                <Input
                  type="password"
                  value={passcode}
                  onChange={(e) => setPasscode(e.target.value)}
                  placeholder={zh ? '留空则无需密码' : 'Optional passcode'}
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '最大访问次数（可选）' : 'Max Views (optional)'}</Label>
                <Input
                  type="number"
                  min={1}
                  max={100000}
                  value={maxViews}
                  onChange={(e) => setMaxViews(e.target.value)}
                  placeholder={zh ? '不限制' : 'Unlimited'}
                  className="h-8 font-mono text-xs"
                />
              </div>
            </div>

            <div className="grid gap-2 sm:grid-cols-2">
              <div className="flex items-center justify-between rounded-lg border bg-muted/15 px-2.5 py-2">
                <span className="text-[11px]">{zh ? '允许访客下载原件' : 'Allow Download'}</span>
                <Switch checked={allowDownload} onCheckedChange={(v) => setAllowDownload(Boolean(v))} />
              </div>
              <div className="flex items-center justify-between rounded-lg border bg-muted/15 px-2.5 py-2">
                <span className="text-[11px]">{zh ? '附带脱敏任务对话摘要' : 'Include Sanitized Transcript'}</span>
                <Switch checked={includeTranscript} onCheckedChange={(v) => setIncludeTranscript(Boolean(v))} />
              </div>
            </div>

            <div className="flex justify-end">
              <Button
                type="button"
                size="sm"
                className="h-8 gap-1.5 text-xs"
                disabled={creating || selectedIds.length === 0}
                onClick={() => void handleCreate()}
              >
                {creating ? <Loader2 className="size-3.5 animate-spin" /> : <Share2 className="size-3.5" />}
                {creating ? (zh ? '正在创建快照…' : 'Creating Snapshot…') : zh ? '生成只读分享链接' : 'Create Read-Only Share'}
              </Button>
            </div>
          </div>

          {/* Existing Shares for This Session */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-medium text-muted-foreground">
                {zh ? '当前会话的分享记录' : 'Existing Shares for This Session'}
              </span>
              {loadingShares && <Loader2 className="size-3.5 animate-spin text-muted-foreground" />}
            </div>
            {shares.length === 0 ? (
              <div className="rounded-lg border border-dashed p-3 text-center text-[11px] text-muted-foreground">
                {zh ? '暂无分享记录。' : 'No shares created for this session yet.'}
              </div>
            ) : (
              <div className="space-y-1.5">
                {shares.map((s) => {
                  const isAuditOpen = auditShareId === s.share_id;
                  return (
                    <div key={s.share_id} className="overflow-hidden rounded-lg border">
                      <div className="flex items-center justify-between gap-2 px-3 py-2">
                        <div className="min-w-0 space-y-0.5">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="truncate font-medium">{s.title}</span>
                            <Badge
                              variant={s.state === 'active' ? 'default' : 'secondary'}
                              className="h-4 px-1.5 text-[9.5px]"
                            >
                              {s.state}
                            </Badge>
                            <Badge variant="outline" className="h-4 px-1.5 text-[9.5px]">
                              {s.visibility}
                            </Badge>
                            {s.has_passcode && <Lock className="size-3 text-muted-foreground" />}
                          </div>
                          <div className="font-mono text-[10px] text-muted-foreground">
                            {zh
                              ? `产物 ${s.item_count} · 浏览 ${s.view_count}${s.max_views ? `/${s.max_views}` : ''}`
                              : `Items ${s.item_count} · Views ${s.view_count}${s.max_views ? `/${s.max_views}` : ''}`}
                          </div>
                        </div>
                        <div className="flex shrink-0 items-center gap-1.5">
                          <Button
                            type="button"
                            variant={isAuditOpen ? 'secondary' : 'outline'}
                            size="xs"
                            data-testid="share-audit-toggle"
                            className="h-7 gap-1 text-[11px]"
                            onClick={() => toggleAuditForShare(s.share_id)}
                          >
                            <Activity className="size-3" />
                            {zh ? '访问审计' : 'Audit'}
                          </Button>
                          {s.state === 'active' && (
                            <Button
                              type="button"
                              variant="destructive"
                              size="xs"
                              className="h-7 gap-1 text-[11px]"
                              disabled={revokingId === s.share_id}
                              onClick={() => void handleRevoke(s.share_id)}
                            >
                              <Trash2 className="size-3" />
                              {zh ? '撤销' : 'Revoke'}
                            </Button>
                          )}
                        </div>
                      </div>

                      {isAuditOpen && (
                        <div
                          data-testid="share-access-audit-panel"
                          className="space-y-2.5 border-t bg-muted/15 px-3 py-2.5 text-[11px]"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-medium text-foreground">
                              {zh ? '访问审计日志与异常检测' : 'Share Access Audit & Anomaly Detection'}
                            </span>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              className="size-6"
                              disabled={auditLoading}
                              onClick={() => void loadShareAudit(s.share_id)}
                            >
                              <RefreshCw className={`size-3 ${auditLoading ? 'animate-spin' : ''}`} />
                            </Button>
                          </div>

                          {auditLoading && !auditData ? (
                            <div className="flex items-center gap-1.5 py-2 text-muted-foreground">
                              <Loader2 className="size-3.5 animate-spin" />
                              <span>{zh ? '正在加载访问日志…' : 'Loading access logs…'}</span>
                            </div>
                          ) : auditError ? (
                            <div className="text-destructive">{auditError}</div>
                          ) : auditData && auditData.share_id === s.share_id ? (
                            <>
                              <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                                <div className="rounded border bg-background px-2 py-1">
                                  <div className="text-[9.5px] text-muted-foreground">{zh ? '清单/产物浏览' : 'Views'}</div>
                                  <div className="font-mono font-semibold">
                                    {auditData.summary.view_manifest_count + auditData.summary.view_item_count}
                                  </div>
                                </div>
                                <div className="rounded border bg-background px-2 py-1">
                                  <div className="text-[9.5px] text-muted-foreground">{zh ? '下载次数' : 'Downloads'}</div>
                                  <div className="font-mono font-semibold">{auditData.summary.download_item_count}</div>
                                </div>
                                <div className="rounded border bg-background px-2 py-1">
                                  <div className="text-[9.5px] text-muted-foreground">{zh ? '拒绝/限流' : 'Denied'}</div>
                                  <div className="font-mono font-semibold">
                                    {auditData.summary.denied_count + auditData.summary.rate_limited_count}
                                  </div>
                                </div>
                                <div className="rounded border bg-background px-2 py-1">
                                  <div className="text-[9.5px] text-muted-foreground">{zh ? '独立访客/撤回命中' : 'Clients / Revoked'}</div>
                                  <div className="font-mono font-semibold">
                                    {auditData.summary.distinct_clients} / {auditData.summary.revoked_hit_count}
                                  </div>
                                </div>
                              </div>

                              {auditData.summary.active_anomalies.length > 0 && (
                                <div className="flex flex-wrap items-center gap-1.5 rounded-md border border-amber-500/40 bg-amber-500/10 px-2.5 py-1.5 text-amber-800 dark:text-amber-200">
                                  <AlertTriangle className="size-3.5 shrink-0" />
                                  <span className="font-medium">{zh ? '检测到异常行为：' : 'Anomalies detected:'}</span>
                                  {auditData.summary.active_anomalies.map((flag) => (
                                    <Badge
                                      key={flag}
                                      variant="destructive"
                                      className="h-4 px-1.5 font-mono text-[9.5px]"
                                    >
                                      {flag}
                                    </Badge>
                                  ))}
                                </div>
                              )}

                              {auditData.items.length === 0 ? (
                                <div className="rounded border border-dashed py-2 text-center text-[10.5px] text-muted-foreground">
                                  {s.state !== 'active' && auditData.summary.revoked_hit_count > 0
                                    ? zh
                                      ? `该分享已撤销并按 BP03R2 擦除可识别访客日志（撤回后命中计数：${auditData.summary.revoked_hit_count}）。`
                                      : `Share revoked; identifiable visitor logs purged per BP03R2 (post-revoke hits: ${auditData.summary.revoked_hit_count}).`
                                    : zh
                                      ? '暂无访问日志记录。'
                                      : 'No access log entries yet.'}
                                </div>
                              ) : (
                                <div className="max-h-40 space-y-1 overflow-y-auto">
                                  {auditData.items.map((entry) => (
                                    <div
                                      key={entry.log_id}
                                      className="flex flex-wrap items-center justify-between gap-1.5 rounded border bg-background/80 px-2 py-1 font-mono text-[10px]"
                                    >
                                      <div className="flex min-w-0 flex-wrap items-center gap-1.5">
                                        <Badge
                                          variant={entry.outcome === 'allowed' ? 'outline' : 'destructive'}
                                          className="h-4 px-1 text-[9px]"
                                        >
                                          {entry.event_kind}
                                        </Badge>
                                        <span className="truncate text-foreground">
                                          {entry.viewer_principal_id || `ip:${entry.client_ip_hash.slice(0, 8)}`}
                                        </span>
                                        {entry.reason_code && entry.reason_code !== 'ok' && (
                                          <span className="text-destructive">{entry.reason_code}</span>
                                        )}
                                        {entry.anomaly_flags.map((af) => (
                                          <Badge key={af} variant="destructive" className="h-4 px-1 text-[8.5px]">
                                            {af}
                                          </Badge>
                                        ))}
                                      </div>
                                      <span className="shrink-0 text-muted-foreground">
                                        {new Date(entry.created_at * 1000).toLocaleTimeString(zh ? 'zh-CN' : 'en-US', {
                                          hour: '2-digit',
                                          minute: '2-digit',
                                          second: '2-digit',
                                        })}
                                      </span>
                                    </div>
                                  ))}
                                </div>
                              )}
                            </>
                          ) : null}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
