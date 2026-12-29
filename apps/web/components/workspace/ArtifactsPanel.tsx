'use client';

import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowLeft,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Code2,
  Copy,
  CornerUpLeft,
  Download,
  Eye,
  FileCheck2,
  Share2,
  Sparkles,
} from 'lucide-react';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import { Button } from '@/components/ui/button';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import studioConfig from '@/studio.config';
import { resolveArtifactRenderer, resolveLocalizedText, type StudioConfig } from '@/plugins/registry';
import type { StudioPluginHost } from '@/lib/workspace/studioPluginHost';
import { MarkdownMessage, type WorkspaceArtifact } from './MarkdownMessage';
import { buildSandboxedPreviewDoc } from '@/lib/workspace/filePreview';

import { IsolatedPreview } from './IsolatedPreview';
import { PreviewHost } from '@/components/preview/PreviewHost';
import { TaskShareDialog } from '@/components/share/TaskShareDialog';
import {
  getCachedPreviewDescriptor,
  invalidatePreviewDescriptorCache,
  isSamePreviewContent,
  resolvePreviewDescriptor,
  setCachedPreviewDescriptor,
} from '@/lib/preview/api';
import type { PreviewDescriptor } from '@/lib/preview/contract';
import { closedDocument } from '@/lib/workspace/closedPreview';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { deliveryPath, type Delivery } from '@/lib/workspace/artifacts';
import type { TurnDeliveryGroup } from '@/lib/workspace/turnScope';

const EXT_MAP: Record<string, string> = {
  python: 'py',
  py: 'py',
  typescript: 'ts',
  ts: 'ts',
  tsx: 'tsx',
  javascript: 'js',
  js: 'js',
  json: 'json',
  html: 'html',
  svg: 'svg',
  markdown: 'md',
  md: 'md',
  sql: 'sql',
  yaml: 'yaml',
  yml: 'yaml',
  bash: 'sh',
  sh: 'sh',
  'structured-doc': 'json',
  'research-report': 'json',
  'slide-deck': 'json',
  'workflow-spec': 'json',
};

class ArtifactRenderErrorBoundary extends React.Component<
  { fallback: React.ReactNode; children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { fallback: React.ReactNode; children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): { hasError: boolean } {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

function SnippetsPanel({
  artifacts,
  selectedId,
  onSelect,
  rendererConfig = studioConfig,
  pluginHost,
}: {
  artifacts: WorkspaceArtifact[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  /** Capability-filtered StudioConfig (P0 fail-closed authorization parity with InspectorPanelHost). */
  rendererConfig?: StudioConfig;
  pluginHost?: StudioPluginHost;
}) {
  const { t, locale } = useI18n();
  const active = artifacts.find((a) => a.id === selectedId) ?? artifacts[0] ?? null;
  const pluginRenderer = active ? resolveArtifactRenderer(rendererConfig, active) : null;
  const canSandboxedHtmlPreview = active ? active.language === 'html' || active.language === 'svg' : false;
  const canMarkdownPreview = active ? active.language === 'markdown' || active.language === 'md' : false;
  const canVisualPreview = Boolean(pluginRenderer) || canSandboxedHtmlPreview || canMarkdownPreview;

  const [previewMode, setPreviewMode] = useState<'code' | 'preview'>(
    pluginRenderer || canMarkdownPreview ? 'preview' : 'code',
  );
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setPreviewMode(pluginRenderer || canMarkdownPreview ? 'preview' : 'code');
  }, [active?.id, pluginRenderer, canMarkdownPreview]);

  if (!active) {
    return (
      <div className="flex min-h-0 flex-1 items-center justify-center rounded-lg border border-dashed p-6 text-center text-xs text-muted-foreground">
        {t('artifacts.empty')}
      </div>
    );
  }

  const handleDownload = () => {
    const ext = EXT_MAP[active.language] ?? 'txt';
    const blob = new Blob([active.content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `veronica-${active.id}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(active.content);
      setCopied(true);
      toast.success(t('common.copied'));
      setTimeout(() => setCopied(false), 1500);
    } catch {
      toast.error(locale === 'zh-CN' ? '无法访问剪贴板' : 'Clipboard unavailable');
    }
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3">
      <div className="flex shrink-0 flex-wrap gap-1.5">
        {artifacts.map((art) => (
          <button
            key={art.id}
            type="button"
            onClick={() => onSelect(art.id)}
            className={cn(
              'cursor-pointer rounded-md border px-2 py-1 font-mono text-[11px] transition-colors',
              art.id === active.id
                ? 'border-foreground/30 bg-secondary font-medium text-foreground shadow-2xs'
                : 'border-border bg-background text-muted-foreground hover:bg-accent hover:text-accent-foreground',
            )}
          >
            {art.title}
          </button>
        ))}
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-lg border bg-card">
        {!(previewMode === 'preview' && pluginRenderer?.hideDefaultToolbar) && (
          <div className="flex shrink-0 items-center justify-between gap-2 border-b bg-muted/50 px-2.5 py-1.5">
            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium text-muted-foreground">
              {pluginRenderer && <Sparkles className="size-3 text-primary" />}
              {pluginRenderer?.label ? resolveLocalizedText(pluginRenderer.label, locale) : active.language.toUpperCase()}
              {active.isStreaming && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-1.5 py-0.5 text-[9.5px] font-semibold text-emerald-600 dark:text-emerald-400">
                  <span className="size-1.5 animate-pulse rounded-full bg-emerald-500" />
                  LIVE
                </span>
              )}
            </span>
            <div className="flex items-center gap-1">
              {pluginRenderer?.headerActions &&
                pluginRenderer.headerActions({ artifact: active, locale, host: pluginHost })}
              {canVisualPreview && (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  onClick={() => setPreviewMode((m) => (m === 'code' ? 'preview' : 'code'))}
                >
                  {previewMode === 'code' ? <Eye className="size-3" /> : <Code2 className="size-3" />}
                  {previewMode === 'code' ? t('artifacts.preview') : t('artifacts.source')}
                </Button>
              )}
              <Button type="button" variant="ghost" size="xs" onClick={() => void handleCopy()}>
                {copied ? <Check className="size-3 text-emerald-600" /> : <Copy className="size-3" />}
              </Button>
              <Button type="button" variant="secondary" size="xs" onClick={handleDownload}>
                <Download className="size-3" />
                {t('common.save')}
              </Button>
            </div>
          </div>
        )}

        {previewMode === 'preview' && pluginRenderer ? (
          <ArtifactRenderErrorBoundary
            key={active.id}
            fallback={
              <pre className="min-h-0 flex-1 overflow-auto p-3 font-mono text-[11px] leading-relaxed text-foreground">
                {active.content}
              </pre>
            }
          >
            <div className="min-h-0 flex-1 overflow-auto bg-background">
              {pluginRenderer.render({
                artifact: active,
                locale,
                liveSnapshot: active.liveSnapshot,
                host: pluginHost,
              })}
            </div>
          </ArtifactRenderErrorBoundary>
        ) : canMarkdownPreview && previewMode === 'preview' ? (
          <div className="min-h-0 flex-1 overflow-auto bg-background p-4">
            <MarkdownMessage content={active.content} />
          </div>
        ) : canSandboxedHtmlPreview && previewMode === 'preview' ? (
          <iframe
            title={active.title}
            sandbox=""
            referrerPolicy="no-referrer"
            srcDoc={buildSandboxedPreviewDoc(active.content)}
            className="min-h-0 flex-1 w-full bg-white"
          />
        ) : (
          <pre className="min-h-0 flex-1 overflow-auto p-3 font-mono text-[11px] leading-relaxed text-foreground">
            {active.content}
          </pre>
        )}
      </div>
    </div>
  );
}

function DeliveryPreview({
  session,
  tenantId,
  file,
  csrfToken,
  leadingSlot,
}: {
  session: string;
  tenantId?: string;
  file: Delivery;
  csrfToken?: string;
  leadingSlot?: React.ReactNode;
}) {
  const zh = useI18n().locale === 'zh-CN';
  const source = useMemo(
    () => ({ kind: 'delivery_revision' as const, session_id: session, revision_id: file.revision_id }),
    [session, file.revision_id],
  );
  const [descriptor, setDescriptor] = useState<PreviewDescriptor | null>(() => getCachedPreviewDescriptor(source));
  const [deniedError, setDeniedError] = useState<string | null>(null);
  const [page, setPage] = useState<{ content: string; interactive_permitted?: boolean; truncated: boolean; kind: string } | null>();
  useEffect(() => {
    const controller = new AbortController();
    const cached = getCachedPreviewDescriptor(source);
    setDescriptor(cached);
    setDeniedError(null);
    setPage(undefined);

    void resolvePreviewDescriptor(
      source,
      { csrfToken, signal: controller.signal },
    ).then(async (unifiedRes) => {
      if (controller.signal.aborted) return;
      if (unifiedRes.ok) {
        // Keep existing cached descriptor reference when content/policy/version is unchanged to prevent iframe remount
        setDescriptor((prev) => (isSamePreviewContent(prev, unifiedRes.descriptor) ? prev : unifiedRes.descriptor));
        return;
      }
      invalidatePreviewDescriptorCache(source);
      // P1-02 / NEW-P1-07: Only fall back when unified preview endpoint is explicitly unimplemented (501); never bypass 404/auth/policy/server errors
      if (unifiedRes.status !== 501) {
        setDescriptor(null);
        setDeniedError(unifiedRes.error || `preview-denied-${unifiedRes.status}`);
        return;
      }
      // Graceful fallback ONLY when unified preview endpoint is unavailable (e.g. legacy backend)
      try {
        const res = await apiJson<{ content: string; interactive_permitted?: boolean; truncated: boolean; kind: string; metadata: Delivery }>(
          deliveryPath(session, file.revision_id, 'preview'),
          { signal: controller.signal },
        );
        if (controller.signal.aborted) return;
        if (!res.ok || res.data.metadata?.revision_id !== file.revision_id || res.data.metadata.status !== 'available') {
          setPage(null);
          return;
        }
        const content =
          ['utf8-html', 'utf8-htm'].includes(file.representation) && !res.data.truncated
            ? await closedDocument(session, res.data.metadata, res.data.content, controller.signal)
            : res.data.content;
        if (!controller.signal.aborted) setPage({ ...res.data, content });
      } catch {
        if (!controller.signal.aborted) setPage(null);
      }
    });

    return () => safeAbort(controller);
  }, [source, session, file.revision_id, file.representation, csrfToken]);

  if (descriptor) {
    return (
      <PreviewHost
        descriptor={descriptor}
        csrfToken={csrfToken}
        tenantId={tenantId}
        sessionId={session}
        onDescriptorUpdated={(nextDesc) => {
          setCachedPreviewDescriptor(source, nextDesc);
          setDescriptor(nextDesc);
        }}
        leadingSlot={leadingSlot}
        borderless
        embedded
        className="min-h-[260px]"
      />
    );
  }
  const fallbackBar = leadingSlot ? (
    <div className="flex shrink-0 items-center justify-between gap-2 border-b border-border/60 bg-muted/30 px-2.5 py-1">
      <div className="flex min-w-0 items-center gap-1.5">
        {leadingSlot}
        <span className="truncate text-xs font-medium text-foreground" title={file.filename}>
          {file.filename}
        </span>
      </div>
      <Button asChild variant="secondary" size="xs" className="h-6 gap-1 px-2 text-[11px]">
        <a href={deliveryPath(session, file.revision_id, 'content')} download={file.filename}>
          <Download className="size-3" />
          <span>{zh ? '下载' : 'Download'}</span>
        </a>
      </Button>
    </div>
  ) : null;
  if (deniedError) {
    return (
      <>
        {fallbackBar}
        <p role="alert" className="p-2 text-xs text-destructive">
          {zh ? `预览被策略拒绝：${deniedError}` : `Preview denied: ${deniedError}`}
        </p>
      </>
    );
  }
  if (page === undefined) {
    return (
      <>
        {fallbackBar}
        <p role="status" className="p-3 text-xs text-muted-foreground">{zh ? '加载预览中…' : 'Loading preview…'}</p>
      </>
    );
  }
  if (!page) {
    return (
      <>
        {fallbackBar}
        <p role="alert" className="p-3 text-xs text-muted-foreground">{zh ? '预览不可用，请刷新交付目录。' : 'Preview unavailable. Refresh the catalog.'}</p>
      </>
    );
  }
  if (page.kind !== 'text') {
    return (
      <>
        {fallbackBar}
        <p className="p-3 text-xs text-muted-foreground">{zh ? '此格式仅支持完整下载。' : 'Download this format to view it.'}</p>
      </>
    );
  }
  const html = ['utf8-html', 'utf8-htm', 'utf8-svg'].includes(file.representation);
  return <>
    {fallbackBar}
    {page.truncated && <p className="px-3 py-1 text-xs">{zh ? '预览已截断，请使用完整下载通道' : 'Preview truncated. Use the full download.'}</p>}
    {html ? (
      <IsolatedPreview
        html={page.content}
        title={file.filename}
        permitted={page.interactive_permitted === true}
        scopeKey={`${session}:${file.revision_id}:${file.sha256}`}
      />
    ) : (
      <pre className="min-h-0 flex-1 overflow-auto whitespace-pre-wrap break-words p-2 text-xs">{page.content}</pre>
    )}
  </>;
}

const SAFE_THUMB_IMAGE_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp', 'image/gif']);
const MAX_THUMB_BYTES = 8 * 1024 * 1024;
const inflightPanelThumbs = new Map<string, Promise<Blob | null>>();

function formatCompactBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function fetchPanelThumbBlob(url: string, mediaType: string, cacheKey: string): Promise<Blob | null> {
  const existing = inflightPanelThumbs.get(cacheKey);
  if (existing) return existing;
  const pending = fetch(url, {
    credentials: 'same-origin',
    redirect: 'error',
    cache: 'no-store',
  })
    .then((res) => (res.ok ? res.arrayBuffer() : null))
    .then((buf) => (buf && buf.byteLength > 0 ? new Blob([buf], { type: mediaType }) : null))
    .catch(() => null)
    .finally(() => {
      if (inflightPanelThumbs.get(cacheKey) === pending) {
        inflightPanelThumbs.delete(cacheKey);
      }
    });
  inflightPanelThumbs.set(cacheKey, pending);
  return pending;
}

function DeliveryTypeIcon({ mediaType, filename }: { mediaType: string; filename: string }) {
  return <FileTypeIcon filename={filename} mediaType={mediaType} className="size-4.5 shrink-0" />;
}

function OrderedArtifactRow({
  orderIndex,
  file,
  session,
  selected,
  onOpenPreview,
  onLocateMessage,
}: {
  orderIndex: number;
  file: Delivery;
  session: string;
  selected: boolean;
  onOpenPreview: () => void;
  onLocateMessage?: () => void;
}) {
  const zh = useI18n().locale === 'zh-CN';
  const available = file.status === 'available';
  const isImage =
    available &&
    SAFE_THUMB_IMAGE_TYPES.has((file.media_type || '').toLowerCase()) &&
    file.byte_length > 0 &&
    file.byte_length <= MAX_THUMB_BYTES;
  const downloadHref = deliveryPath(session, file.revision_id, 'content');
  const [thumbUrl, setThumbUrl] = useState<string | null>(null);
  const [dims, setDims] = useState<{ w: number; h: number } | null>(null);

  useEffect(() => {
    setDims(null);
    if (!isImage || !session || !file.revision_id) {
      setThumbUrl(null);
      return;
    }
    let cancelled = false;
    let objectUrl: string | null = null;
    const key = `${session}:${file.revision_id}:${file.sha256 || ''}`;
    void fetchPanelThumbBlob(downloadHref, file.media_type, key).then((blob) => {
      if (cancelled || !blob) return;
      objectUrl = URL.createObjectURL(blob);
      setThumbUrl(objectUrl);
    });
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [isImage, session, file.revision_id, file.media_type, file.sha256, downloadHref]);

  return (
    <div
      data-testid="artifact-ordered-row"
      className={cn(
        'group flex items-center gap-2.5 rounded-xl border px-2.5 py-2 transition-colors',
        selected
          ? 'border-foreground/30 bg-secondary/70 shadow-2xs'
          : 'border-border/70 bg-card/75 hover:border-border hover:bg-accent/40',
      )}
    >
      <button
        type="button"
        disabled={!available}
        onClick={onOpenPreview}
        className={cn(
          'flex min-w-0 flex-1 items-center gap-2.5 text-left',
          available ? 'cursor-pointer' : 'cursor-default opacity-75',
        )}
        title={
          available
            ? (zh ? `预览 ${file.filename}` : `Preview ${file.filename}`)
            : (zh ? '该产物已过期或不可预览' : 'This output has expired or is unavailable')
        }
      >
        <div className="relative flex size-11 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-border/70 bg-muted/50">
          {thumbUrl ? (
            /* eslint-disable-next-line @next/next/no-img-element */
            <img
              src={thumbUrl}
              alt={file.filename}
              loading="lazy"
              onLoad={(e) => {
                const el = e.currentTarget;
                if (el.naturalWidth > 0 && el.naturalHeight > 0) {
                  setDims({ w: el.naturalWidth, h: el.naturalHeight });
                }
              }}
              className="size-full object-cover object-top"
            />
          ) : (
            <DeliveryTypeIcon mediaType={file.media_type} filename={file.filename} />
          )}
          <span className="absolute top-0.5 left-0.5 rounded bg-zinc-950/80 px-1 font-mono text-[9px] leading-tight font-medium text-zinc-100">
            #{orderIndex}
          </span>
        </div>

        <div className="min-w-0 flex-1 space-y-0.5">
          <div className="flex items-center gap-1.5">
            <span className="truncate text-xs font-medium text-foreground">{file.filename}</span>
            {file.acceptance === 'passed' && available && (
              <CheckCircle2
                className="size-3 shrink-0 text-emerald-500"
                aria-label={zh ? '结构验收通过' : 'Structure verified'}
              />
            )}
            {!available && (
              <span className="shrink-0 rounded bg-amber-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-amber-500">
                {zh ? (file.status === 'revoked' ? '已过期' : '不可用') : (file.status === 'revoked' ? 'Expired' : 'Unavailable')}
              </span>
            )}
          </div>
          {file.description && (
            <p className="truncate text-[11px] text-muted-foreground">{file.description}</p>
          )}
          <p className="truncate font-mono text-[10px] text-muted-foreground/85">
            {formatCompactBytes(file.byte_length)}
            {dims ? ` · ${dims.w}×${dims.h}` : ''}
            {file.media_type ? ` · ${file.media_type}` : ''}
          </p>
        </div>
      </button>

      <div className="flex shrink-0 items-center gap-1">
        {onLocateMessage && (
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            className="size-7 text-muted-foreground hover:text-foreground"
            title={zh ? '定位到对应消息' : 'Locate originating message'}
            aria-label={zh ? '定位到对应消息' : 'Locate originating message'}
            onClick={onLocateMessage}
          >
            <CornerUpLeft className="size-3.5" />
          </Button>
        )}
        {available && (
          <Button
            asChild
            variant="ghost"
            size="icon-sm"
            className="size-7 text-muted-foreground hover:text-foreground"
            title={zh ? '下载文件' : 'Download file'}
          >
            <a href={downloadHref} download={file.filename} aria-label={zh ? '下载文件' : 'Download file'}>
              <Download className="size-3.5" />
            </a>
          </Button>
        )}
      </div>
    </div>
  );
}

export function ArtifactsPanel({
  files,
  session,
  tenantId,
  csrfToken,
  turnGroups = [],
  onLocateMessage,
  ...snippets
}: React.ComponentProps<typeof SnippetsPanel> & {
  files: Delivery[];
  session: string;
  tenantId?: string;
  csrfToken?: string;
  turnGroups?: TurnDeliveryGroup[];
  onLocateMessage?: (anchorKey: string) => void;
}) {
  const zh = useI18n().locale === 'zh-CN';
  const [selectedTurnKey, setSelectedTurnKey] = useState<string>('all');
  const [viewKind, setViewKind] = useState<'files' | 'snippets'>('files');
  const [shareOpen, setShareOpen] = useState(false);

  const activeFile = files.find((f) => f.revision_id === snippets.selectedId) ?? null;
  const snippetSelected = snippets.artifacts.some((a) => a.id === snippets.selectedId);
  const showSnippets = snippets.artifacts.length > 0 && (snippetSelected || (viewKind === 'snippets' && !activeFile));
  const showKindToggle = snippets.artifacts.length > 0 && files.length > 0;

  // Build ordered groups even for a single turn so every deliverable stays bound to its message in chronological order
  const orderedGroups = useMemo<TurnDeliveryGroup[]>(() => {
    if (turnGroups.length > 0) return turnGroups;
    if (files.length === 0) return [];
    return [
      {
        key: 'turn-all',
        turnNumber: 1,
        label: zh ? '当前会话产物' : 'Session outputs',
        files,
      },
    ];
  }, [turnGroups, files, zh]);

  // Flat chronological list of deliverables paired with their originating turn metadata
  const orderedEntries = useMemo(() => {
    const list: Array<{ orderIndex: number; file: Delivery; group: TurnDeliveryGroup }> = [];
    let seq = 0;
    for (const group of orderedGroups) {
      for (const file of group.files) {
        seq += 1;
        list.push({ orderIndex: seq, file, group });
      }
    }
    return list;
  }, [orderedGroups]);

  const orderIndexByDeliveryId = useMemo(() => {
    const map = new Map<string, number>();
    for (const entry of orderedEntries) {
      map.set(entry.file.delivery_id, entry.orderIndex);
    }
    return map;
  }, [orderedEntries]);

  const hasMultipleTurns = orderedGroups.length >= 2;
  const effectiveTurnKey =
    selectedTurnKey !== 'all' && orderedGroups.some((g) => g.key === selectedTurnKey)
      ? selectedTurnKey
      : 'all';
  const visibleGroups =
    hasMultipleTurns && effectiveTurnKey !== 'all'
      ? orderedGroups.filter((g) => g.key === effectiveTurnKey)
      : orderedGroups;

  const activeEntryIdx = activeFile
    ? orderedEntries.findIndex((e) => e.file.revision_id === activeFile.revision_id)
    : -1;
  const activeEntry = activeEntryIdx >= 0 ? orderedEntries[activeEntryIdx] : null;
  const prevEntry = activeEntryIdx > 0 ? orderedEntries[activeEntryIdx - 1] : null;
  const nextEntry = activeEntryIdx >= 0 && activeEntryIdx < orderedEntries.length - 1
    ? orderedEntries[activeEntryIdx + 1]
    : null;

  const isPreviewingDelivery = Boolean(!showSnippets && activeFile && activeFile.status === 'available');

  return (
    <div className={cn('flex min-h-0 flex-1 flex-col', isPreviewingDelivery ? 'gap-0' : 'gap-2.5')}>
      {!isPreviewingDelivery && (
        <div className="flex shrink-0 items-center justify-between gap-2">
          {showKindToggle ? (
            <div className="inline-flex w-fit shrink-0 items-center rounded-lg border border-border/70 bg-muted/45 p-0.5 text-[11px]">
              <button
                type="button"
                onClick={() => {
                  setViewKind('files');
                  if (snippetSelected) snippets.onSelect('');
                }}
                className={cn(
                  'cursor-pointer rounded-md px-2.5 py-1 font-medium transition-colors',
                  !showSnippets
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {zh ? `产物文件 (${files.length})` : `Files (${files.length})`}
              </button>
              <button
                type="button"
                onClick={() => {
                  setViewKind('snippets');
                  snippets.onSelect(snippets.artifacts[0]?.id ?? '');
                }}
                className={cn(
                  'cursor-pointer rounded-md px-2.5 py-1 font-medium transition-colors',
                  showSnippets
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {zh ? `代码片段 (${snippets.artifacts.length})` : `Snippets (${snippets.artifacts.length})`}
              </button>
            </div>
          ) : (
            <div />
          )}

          {files.some((f) => f.status === 'available') && (
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-6 gap-1 px-2 text-[11px]"
              onClick={() => setShareOpen(true)}
            >
              <Share2 className="size-3" />
              <span>{zh ? '对外分享' : 'Share'}</span>
            </Button>
          )}
        </div>
      )}

      <TaskShareDialog
        open={shareOpen}
        onClose={() => setShareOpen(false)}
        sessionId={session}
        files={files}
        csrfToken={csrfToken}
      />

      {showSnippets ? (
        <SnippetsPanel {...snippets} />
      ) : activeFile && activeFile.status === 'available' ? (
        <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-border/70 bg-card/50">
          <DeliveryPreview
            key={activeFile.delivery_id}
            session={session}
            tenantId={tenantId}
            file={activeFile}
            csrfToken={csrfToken}
            leadingSlot={
              <div className="flex shrink-0 items-center gap-0.5">
                <Button
                  type="button"
                  variant="ghost"
                  size="xs"
                  className="h-6 gap-1 px-1.5 text-[11px] text-muted-foreground hover:text-foreground"
                  title={zh ? '返回产物列表' : 'Back to outputs list'}
                  onClick={() => snippets.onSelect('')}
                >
                  <ArrowLeft className="size-3" />
                  <span className="hidden sm:inline">{zh ? '列表' : 'List'}</span>
                </Button>
                {orderedEntries.length > 1 && (
                  <div className="flex items-center">
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      className="size-6 text-muted-foreground hover:text-foreground"
                      disabled={!prevEntry}
                      title={zh ? '上一个产物' : 'Previous output'}
                      onClick={() => prevEntry && snippets.onSelect(prevEntry.file.revision_id)}
                    >
                      <ChevronLeft className="size-3.5" />
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      className="size-6 text-muted-foreground hover:text-foreground"
                      disabled={!nextEntry}
                      title={zh ? '下一个产物' : 'Next output'}
                      onClick={() => nextEntry && snippets.onSelect(nextEntry.file.revision_id)}
                    >
                      <ChevronRight className="size-3.5" />
                    </Button>
                  </div>
                )}
                {activeEntry?.group.anchorKey && onLocateMessage && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    className="size-6 text-muted-foreground hover:text-foreground"
                    title={zh ? '定位到对应消息' : 'Locate originating message'}
                    onClick={() => onLocateMessage(activeEntry.group.anchorKey!)}
                  >
                    <CornerUpLeft className="size-3" />
                  </Button>
                )}
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-6 text-muted-foreground hover:text-foreground"
                  title={zh ? '对外分享' : 'Share'}
                  onClick={() => setShareOpen(true)}
                >
                  <Share2 className="size-3" />
                </Button>
                <span className="mx-0.5 h-3.5 w-px bg-border/80" />
              </div>
            }
          />
        </div>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col gap-2.5 overflow-hidden">
          {hasMultipleTurns && (
            <div className="flex shrink-0 items-center gap-1 overflow-x-auto pb-0.5">
              <button
                type="button"
                onClick={() => setSelectedTurnKey('all')}
                className={cn(
                  'shrink-0 cursor-pointer rounded-md border px-2 py-0.5 text-[10.5px] transition-colors',
                  effectiveTurnKey === 'all'
                    ? 'border-foreground/30 bg-secondary font-medium text-foreground'
                    : 'border-border/70 bg-background text-muted-foreground hover:bg-accent hover:text-foreground',
                )}
              >
                {zh ? `全部 (${files.length})` : `All (${files.length})`}
              </button>
              {orderedGroups.map((g) => (
                <button
                  key={g.key}
                  type="button"
                  onClick={() => setSelectedTurnKey(g.key)}
                  className={cn(
                    'max-w-[160px] shrink-0 cursor-pointer truncate rounded-md border px-2 py-0.5 text-[10.5px] transition-colors',
                    effectiveTurnKey === g.key
                      ? 'border-foreground/30 bg-secondary font-medium text-foreground'
                      : 'border-border/70 bg-background text-muted-foreground hover:bg-accent hover:text-foreground',
                  )}
                  title={g.label}
                >
                  {g.label} ({g.files.length})
                </button>
              ))}
            </div>
          )}

          {!files.length ? (
            <div className="flex min-h-0 flex-1 items-center justify-center rounded-xl border border-dashed border-border/70 p-6 text-center text-xs text-muted-foreground">
              {zh ? '当前分支暂无产物文件。' : 'No outputs delivered on this branch yet.'}
            </div>
          ) : (
            <div className="min-h-0 flex-1 space-y-3.5 overflow-y-auto pr-0.5">
              {visibleGroups.map((group) => (
                <section key={group.key} className="space-y-1.5">
                  <div className="flex items-center justify-between gap-2 px-0.5">
                    <div className="flex min-w-0 items-center gap-1.5">
                      <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] font-medium text-muted-foreground">
                        {zh ? `第 ${group.turnNumber} 轮` : `Turn ${group.turnNumber}`}
                      </span>
                      <span
                        className="truncate text-[11px] font-medium text-muted-foreground"
                        title={group.promptPreview || group.label}
                      >
                        {group.promptPreview || group.label}
                      </span>
                    </div>
                    {group.anchorKey && onLocateMessage && (
                      <button
                        type="button"
                        onClick={() => onLocateMessage(group.anchorKey!)}
                        className="inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 text-[10.5px] text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                        title={zh ? '定位到对应消息' : 'Scroll to originating message'}
                      >
                        <CornerUpLeft className="size-3" />
                        <span>{zh ? '定位消息' : 'Locate'}</span>
                      </button>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    {group.files.map((file) => (
                      <OrderedArtifactRow
                        key={file.delivery_id}
                        orderIndex={orderIndexByDeliveryId.get(file.delivery_id) ?? 1}
                        file={file}
                        session={session}
                        selected={snippets.selectedId === file.revision_id}
                        onOpenPreview={() => snippets.onSelect(file.revision_id)}
                        onLocateMessage={
                          group.anchorKey && onLocateMessage
                            ? () => onLocateMessage(group.anchorKey!)
                            : undefined
                        }
                      />
                    ))}
                  </div>
                </section>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
