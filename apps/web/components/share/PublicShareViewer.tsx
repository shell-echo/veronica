'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  Clock,
  FileText,
  KeyRound,
  Loader2,
  Lock,
  LogIn,
  MessageSquareText,
  Share2,
  ShieldCheck,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { PreviewHost } from '@/components/preview/PreviewHost';
import { DynamicWatermarkOverlay } from '@/components/preview/DynamicWatermarkOverlay';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import {
  fetchPublicShareView,
  fetchSharedItemDescriptor,
  unlockPublicShare,
} from '@/lib/preview/api';
import type { PreviewDescriptor } from '@/lib/preview/contract';
import type { PublicShareView } from '@/lib/preview/shareContract';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';

function formatByteSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatExpiry(epochSeconds: number, zh: boolean): string {
  const ms = epochSeconds * 1000;
  if (!Number.isFinite(ms)) return '';
  try {
    return new Date(ms).toLocaleString(zh ? 'zh-CN' : 'en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return '';
  }
}

export function PublicShareViewer({ token }: { token: string }) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  const [loading, setLoading] = useState(true);
  const [view, setView] = useState<PublicShareView | null>(null);
  const [errorStatus, setErrorStatus] = useState<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [passcode, setPasscode] = useState('');
  const [unlocking, setUnlocking] = useState(false);
  const [unlockError, setUnlockError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<'items' | 'transcript'>('items');
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [descriptor, setDescriptor] = useState<PreviewDescriptor | null>(null);
  const [itemLoading, setItemLoading] = useState(false);
  const [itemError, setItemError] = useState<string | null>(null);

  const loadView = useCallback(async () => {
    setLoading(true);
    setErrorStatus(null);
    setErrorMsg(null);
    const res = await fetchPublicShareView(token);
    setLoading(false);
    if (!res.ok) {
      setView(null);
      setErrorStatus(res.status);
      setErrorMsg(res.error);
      return;
    }
    setView(res.view);
    if (res.view.unlocked && res.view.items.length > 0) {
      setSelectedItemId((prev) =>
        prev && res.view.items.some((i) => i.item_id === prev) ? prev : res.view.items[0].item_id,
      );
    } else {
      setSelectedItemId(null);
      setDescriptor(null);
    }
  }, [token]);

  useEffect(() => {
    void loadView();
  }, [loadView]);

  useEffect(() => {
    if (!view?.unlocked || !selectedItemId) {
      setDescriptor(null);
      return;
    }
    const ctrl = new AbortController();
    setItemLoading(true);
    setItemError(null);
    void fetchSharedItemDescriptor(token, selectedItemId, { signal: ctrl.signal }).then((res) => {
      if (ctrl.signal.aborted) return;
      setItemLoading(false);
      if (res.ok) {
        setDescriptor(res.descriptor);
      } else {
        setDescriptor(null);
        setItemError(res.error);
      }
    });
    return () => ctrl.abort();
  }, [token, view?.unlocked, selectedItemId]);

  const handleUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!passcode.trim() || unlocking) return;
    setUnlocking(true);
    setUnlockError(null);
    const res = await unlockPublicShare(token, passcode.trim());
    setUnlocking(false);
    if (!res.ok) {
      if (res.status === 429) {
        setUnlockError(
          zh ? '密码错误次数过多，分享已临时锁定，请稍后再试。' : 'Too many failed passcode attempts. Please try again later.',
        );
      } else {
        setUnlockError(zh ? '访问密码不正确，请重试。' : 'Incorrect passcode. Please try again.');
      }
      return;
    }
    setPasscode('');
    await loadView();
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background p-6">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          <span>{zh ? '正在加载受控只读分享…' : 'Loading read-only shared snapshot…'}</span>
        </div>
      </div>
    );
  }

  // 401: tenant_internal or invited_principals requires Studio sign-in
  if (errorStatus === 401) {
    const nextPath = `/share/${encodeURIComponent(token)}`;
    return (
      <div className="flex min-h-screen items-center justify-center bg-background p-6">
        <div className="w-full max-w-md space-y-4 rounded-2xl border bg-card p-6 shadow-sm">
          <div className="flex items-center gap-2.5">
            <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
              <Lock className="size-5" />
            </div>
            <div>
              <h1 className="text-base font-semibold">
                {zh ? '需要登录后查看此分享' : 'Sign in required to view this share'}
              </h1>
              <p className="text-xs text-muted-foreground">
                {zh
                  ? '该分享仅限所属租户成员或受邀主体访问。'
                  : 'This share is restricted to tenant members or invited principals.'}
              </p>
            </div>
          </div>
          <Button asChild className="w-full gap-1.5">
            <a href={`/?next=${encodeURIComponent(nextPath)}`}>
              <LogIn className="size-4" />
              {zh ? '前往登录' : 'Sign in to Veronica'}
            </a>
          </Button>
        </div>
      </div>
    );
  }

  // Uniform unavailable/expired/revoked screen (404/429/etc.)
  if (!view || errorStatus !== null) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background p-6">
        <div className="w-full max-w-md space-y-3 rounded-2xl border bg-card p-6 text-center shadow-sm">
          <div className="mx-auto flex size-11 items-center justify-center rounded-full bg-muted text-muted-foreground">
            <AlertTriangle className="size-5" />
          </div>
          <h1 className="text-base font-semibold">
            {errorStatus === 429
              ? zh
                ? '访问过于频繁'
                : 'Too many requests'
              : zh
                ? '该分享不可用或已失效'
                : 'This share is unavailable or expired'}
          </h1>
          <p className="text-xs leading-relaxed text-muted-foreground">
            {errorStatus === 429
              ? zh
                ? '请稍后再试。'
                : 'Please wait a moment and try again.'
              : zh
                ? '链接可能已被撤回、已过期、达到访问次数上限，或您没有访问权限。'
                : 'The link may have been revoked, expired, reached its view limit, or you may not have access.'}
          </p>
          {errorMsg && errorStatus === 502 && (
            <p className="font-mono text-[11px] text-muted-foreground">{errorMsg}</p>
          )}
        </div>
      </div>
    );
  }

  // Passcode gate
  if (view.requires_passcode && !view.unlocked) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background p-6">
        <form
          onSubmit={(e) => void handleUnlock(e)}
          className="w-full max-w-md space-y-4 rounded-2xl border bg-card p-6 shadow-sm"
        >
          <div className="flex items-center gap-2.5">
            <div className="flex size-10 items-center justify-center rounded-xl bg-violet-500/10 text-violet-600 dark:text-violet-400">
              <KeyRound className="size-5" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-base font-semibold">{view.title}</h1>
              <p className="text-xs text-muted-foreground">
                {zh ? '此受控只读分享需要访问密码解锁。' : 'Enter the passcode to unlock this read-only share.'}
              </p>
            </div>
          </div>

          {unlockError && (
            <Alert variant="destructive" className="py-2">
              <AlertDescription className="text-xs">{unlockError}</AlertDescription>
            </Alert>
          )}

          <div className="space-y-2">
            <Input
              type="password"
              autoFocus
              value={passcode}
              onChange={(e) => setPasscode(e.target.value)}
              placeholder={zh ? '输入访问密码' : 'Enter passcode'}
              className="h-9"
            />
            <Button type="submit" className="w-full" disabled={unlocking || !passcode.trim()}>
              {unlocking ? <Loader2 className="mr-1.5 size-4 animate-spin" /> : <Lock className="mr-1.5 size-4" />}
              {zh ? '解锁查看' : 'Unlock Share'}
            </Button>
          </div>
        </form>
      </div>
    );
  }

  const hasTranscript = Boolean(view.transcript && view.transcript.length > 0);

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-background">
      {/* Standalone Zero-Tenant-Chrome Header */}
      <header className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-card/80 px-4 py-2.5">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-violet-500/10 text-violet-600 dark:text-violet-400">
            <Share2 className="size-4" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="truncate text-sm font-semibold">{view.title}</h1>
              <Badge variant="outline" className="h-4 gap-1 border-violet-500/40 bg-violet-500/10 px-1.5 text-[10px] font-normal text-violet-700 dark:text-violet-300">
                <ShieldCheck className="size-2.5" />
                {zh ? '受控只读快照' : 'Read-Only Snapshot'}
              </Badge>
            </div>
            {view.description && (
              <p className="truncate text-[11px] text-muted-foreground">{view.description}</p>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
          {hasTranscript && (
            <div className="inline-flex items-center rounded-lg border bg-muted/40 p-0.5">
              <button
                type="button"
                onClick={() => setActiveTab('items')}
                className={cn(
                  'cursor-pointer rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors',
                  activeTab === 'items' ? 'bg-background text-foreground shadow-2xs' : 'hover:text-foreground',
                )}
              >
                <FileText className="mr-1 inline size-3" />
                {zh ? `产物 (${view.items.length})` : `Artifacts (${view.items.length})`}
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('transcript')}
                className={cn(
                  'cursor-pointer rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors',
                  activeTab === 'transcript' ? 'bg-background text-foreground shadow-2xs' : 'hover:text-foreground',
                )}
              >
                <MessageSquareText className="mr-1 inline size-3" />
                {zh ? '脱敏对话摘要' : 'Sanitized Transcript'}
              </button>
            </div>
          )}
          <span className="inline-flex items-center gap-1 rounded-md border px-2 py-0.5 font-mono text-[10.5px]">
            <Clock className="size-3" />
            {zh ? `有效期至 ${formatExpiry(view.expires_at, zh)}` : `Expires ${formatExpiry(view.expires_at, zh)}`}
          </span>
        </div>
      </header>

      {/* Main Content */}
      {activeTab === 'transcript' && hasTranscript ? (
        <div className="relative flex min-h-0 flex-1 overflow-hidden">
          <DynamicWatermarkOverlay watermark={view.watermark} />
          <main className="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
            <div className="mx-auto max-w-3xl space-y-3">
              <Alert className="py-2 text-xs">
                <ShieldCheck className="size-3.5" />
                <AlertDescription className="text-xs">
                  {zh
                    ? '以下为服务端生成的只读脱敏任务对话快照，已自动移除密钥、凭据、系统路径及内部调用细节。'
                    : 'Server-sanitized read-only task transcript snapshot with secrets, paths, and internal tool calls removed.'}
                </AlertDescription>
              </Alert>
              {view.transcript!.map((msg, idx) => (
                <div
                  key={idx}
                  className={cn(
                    'rounded-xl border p-3.5 text-sm',
                    msg.role === 'user' ? 'bg-muted/35' : 'bg-card',
                  )}
                >
                  <div className="mb-1.5 flex items-center justify-between text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
                    <span>{msg.role === 'user' ? (zh ? '任务指令' : 'Prompt') : (zh ? '助手输出' : 'Assistant')}</span>
                    {msg.truncated && (
                      <Badge variant="outline" className="h-4 px-1 text-[9.5px]">
                        {zh ? '已截断' : 'Truncated'}
                      </Badge>
                    )}
                  </div>
                  <pre className="whitespace-pre-wrap break-words font-sans text-xs leading-relaxed text-foreground">
                    {msg.content}
                  </pre>
                </div>
              ))}
            </div>
          </main>
        </div>
      ) : (
        <div className="flex min-h-0 flex-1 overflow-hidden">
          {/* Artifact List Sidebar */}
          {view.items.length > 1 && (
            <aside className="w-60 shrink-0 overflow-y-auto border-r bg-muted/20 p-2.5">
              <div className="mb-2 px-1.5 text-[11px] font-medium text-muted-foreground">
                {zh ? `分享产物 (${view.items.length})` : `Shared Items (${view.items.length})`}
              </div>
              <div className="space-y-1">
                {view.items.map((item) => {
                  const active = item.item_id === selectedItemId;
                  return (
                    <button
                      key={item.item_id}
                      type="button"
                      onClick={() => setSelectedItemId(item.item_id)}
                      className={cn(
                        'flex w-full cursor-pointer flex-col gap-0.5 rounded-lg border px-2.5 py-2 text-left transition-colors',
                        active
                          ? 'border-primary/40 bg-background text-foreground shadow-2xs'
                          : 'border-transparent text-muted-foreground hover:bg-accent hover:text-foreground',
                      )}
                    >
                      <div className="flex items-center gap-1.5">
                        <FileTypeIcon filename={item.filename} format={item.format} className="size-3.5 shrink-0" />
                        <span className="truncate text-xs font-medium">{item.filename}</span>
                      </div>
                      <div className="flex items-center gap-1.5 font-mono text-[10px] text-muted-foreground">
                        <span className="uppercase">{item.format}</span>
                        <span>·</span>
                        <span>{formatByteSize(item.byte_length)}</span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </aside>
          )}

          {/* Unified PreviewHost (strictly read-only because server sets edit_mode=none, save_modes=[]) */}
          <main className="flex min-h-0 flex-1 flex-col overflow-hidden p-3">
            {itemLoading ? (
              <div className="flex flex-1 items-center justify-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-4 animate-spin" />
                <span>{zh ? '正在加载只读预览…' : 'Loading preview…'}</span>
              </div>
            ) : itemError ? (
              <div className="flex flex-1 items-center justify-center p-6">
                <Alert variant="destructive" className="max-w-md">
                  <AlertTriangle className="size-4" />
                  <AlertDescription className="text-xs">
                    {zh ? `预览暂不可用（${itemError}）` : `Preview unavailable (${itemError})`}
                  </AlertDescription>
                </Alert>
              </div>
            ) : descriptor ? (
              <PreviewHost descriptor={descriptor} className="min-h-0 flex-1" />
            ) : (
              <div className="flex flex-1 items-center justify-center text-xs text-muted-foreground">
                {zh ? '请选择左侧产物进行预览。' : 'Select an item to preview.'}
              </div>
            )}
          </main>
        </div>
      )}
    </div>
  );
}
