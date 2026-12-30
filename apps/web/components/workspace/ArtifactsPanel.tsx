'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Code2,
  Columns2,
  Copy,
  CornerUpLeft,
  Download,
  Eye,
  FileCheck2,
  Share2,
  ShieldCheck,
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
import {
  buildLivePreviewHtmlDocument,
  countLines,
  formatCompactCharCount,
  isPreviewableHtmlOrSvgLanguage,
} from '@/lib/workspace/streamingArtifacts';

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

const LIVE_PREVIEW_THROTTLE_MS = 350;

const CODE_TOKEN_RE =
  /(\/\/[^\n]*|\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|<\/?[A-Za-z][A-Za-z0-9:-]*|\b(?:const|let|var|function|return|async|await|import|export|from|default|class|interface|type|extends|implements|def|if|elif|else|for|while|switch|case|break|continue|try|catch|except|finally|with|as|raise|throw|new|true|false|True|False|None|null|undefined|SELECT|FROM|WHERE|INSERT|UPDATE|DELETE|CREATE|TABLE)\b|\b\d+(?:\.\d+)?\b)/g;

function highlightCodeLine(line: string, language: string): React.ReactNode {
  const trimmed = line.trimStart();
  if (
    trimmed.startsWith('//') ||
    trimmed.startsWith('<!--') ||
    ((language === 'py' || language === 'python' || language === 'sh' || language === 'bash' || language === 'yaml' || language === 'yml') &&
      trimmed.startsWith('#'))
  ) {
    return <span className="text-muted-foreground/85 italic">{line}</span>;
  }
  const nodes: React.ReactNode[] = [];
  let last = 0;
  let key = 0;
  CODE_TOKEN_RE.lastIndex = 0;
  let m: RegExpExecArray | null;
  while ((m = CODE_TOKEN_RE.exec(line)) !== null) {
    if (m.index > last) {
      nodes.push(line.slice(last, m.index));
    }
    const tok = m[0];
    let cls = 'font-medium text-blue-600 dark:text-sky-400';
    if (tok.startsWith('//') || tok.startsWith('/*') || tok.startsWith('<!--')) {
      cls = 'text-muted-foreground/85 italic';
    } else if (tok.startsWith('"') || tok.startsWith("'") || tok.startsWith('`')) {
      cls = 'text-emerald-700 dark:text-emerald-400';
    } else if (tok.startsWith('<')) {
      cls = 'font-medium text-rose-600 dark:text-rose-400';
    } else if (/^\d/.test(tok)) {
      cls = 'text-amber-600 dark:text-amber-400';
    }
    nodes.push(
      <span key={key++} className={cls}>
        {tok}
      </span>,
    );
    last = m.index + tok.length;
  }
  if (last < line.length) nodes.push(line.slice(last));
  return nodes;
}

function LiveCodeViewer({
  code,
  language,
  isStreaming = false,
  className,
}: {
  code: string;
  language: string;
  isStreaming?: boolean;
  className?: string;
}) {
  const { t } = useI18n();
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const pinnedRef = useRef<boolean>(true);
  const [showFollowBtn, setShowFollowBtn] = useState(false);

  const lines = useMemo(() => (code ? code.split(/\r?\n/) : ['']), [code]);

  useEffect(() => {
    if (!isStreaming) {
      setShowFollowBtn(false);
      return;
    }
    const el = scrollRef.current;
    if (el && pinnedRef.current) {
      el.scrollTop = el.scrollHeight;
    }
  }, [code, isStreaming]);

  const handleScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const distance = el.scrollHeight - el.scrollTop - el.clientHeight;
    const nextPinned = distance <= 36;
    pinnedRef.current = nextPinned;
    setShowFollowBtn(Boolean(isStreaming && !nextPinned));
  };

  const handleFollowLive = () => {
    pinnedRef.current = true;
    setShowFollowBtn(false);
    const el = scrollRef.current;
    if (el) {
      el.scrollTop = el.scrollHeight;
    }
  };

  return (
    <div className={cn('relative flex min-h-0 flex-1 flex-col overflow-hidden bg-background/95', className)}>
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        data-testid="artifact-live-code-viewer"
        className="min-h-0 flex-1 overflow-auto font-mono text-[11px] leading-[1.65] text-foreground [overflow-anchor:none]"
      >
        <div className="min-w-max py-2">
          {lines.map((line, idx) => {
            const isActiveLine = isStreaming && idx === lines.length - 1;
            return (
              <div
                key={idx}
                className={cn(
                  'flex px-2.5',
                  isActiveLine && 'bg-emerald-500/[0.09]',
                )}
              >
                <span className="mr-3 inline-block w-8 shrink-0 select-none text-right text-[10px] tabular-nums text-muted-foreground/60">
                  {idx + 1}
                </span>
                <span className="whitespace-pre">
                  {highlightCodeLine(line, language)}
                  {isActiveLine && (
                    <span
                      aria-hidden="true"
                      className="ml-0.5 inline-block h-3 w-1.5 animate-pulse bg-emerald-500 align-middle"
                    />
                  )}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {showFollowBtn && (
        <Button
          type="button"
          size="xs"
          variant="secondary"
          data-testid="artifact-follow-live-btn"
          onClick={handleFollowLive}
          className="absolute right-3 bottom-3 h-6 gap-1 rounded-full border border-emerald-500/35 bg-background/95 px-2.5 text-[10.5px] text-emerald-700 shadow-sm backdrop-blur-xs hover:bg-emerald-500/10 dark:text-emerald-300"
        >
          <ArrowDown className="size-3" />
          <span>{t('artifacts.followLive')}</span>
        </Button>
      )}
    </div>
  );
}

function ThrottledZeroScriptPreview({
  title,
  language,
  content,
  isStreaming = false,
  className,
}: {
  title: string;
  language: string;
  content: string;
  isStreaming?: boolean;
  className?: string;
}) {
  const [renderedContent, setRenderedContent] = useState(content);
  const lastFlushAtRef = useRef<number>(0);

  useEffect(() => {
    if (!isStreaming) {
      lastFlushAtRef.current = Date.now();
      setRenderedContent(content);
      return;
    }
    const now = Date.now();
    const elapsed = now - lastFlushAtRef.current;
    if (elapsed >= LIVE_PREVIEW_THROTTLE_MS) {
      lastFlushAtRef.current = now;
      setRenderedContent(content);
      return;
    }
    const remaining = Math.max(24, LIVE_PREVIEW_THROTTLE_MS - elapsed);
    const timer = window.setTimeout(() => {
      lastFlushAtRef.current = Date.now();
      setRenderedContent(content);
    }, remaining);
    return () => window.clearTimeout(timer);
  }, [content, isStreaming]);

  const srcDoc = useMemo(
    () => buildSandboxedPreviewDoc(buildLivePreviewHtmlDocument(language, renderedContent)),
    [language, renderedContent],
  );

  return (
    <iframe
      data-testid="live-zero-script-preview-frame"
      title={title}
      sandbox=""
      referrerPolicy="no-referrer"
      srcDoc={srcDoc}
      className={cn('min-h-0 flex-1 w-full bg-white', className)}
    />
  );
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
  const canSandboxedHtmlPreview = active ? isPreviewableHtmlOrSvgLanguage(active.language) : false;
  const canMarkdownPreview = active ? active.language === 'markdown' || active.language === 'md' : false;
  const canSplitPreview = !pluginRenderer && (canSandboxedHtmlPreview || canMarkdownPreview);
  const canVisualPreview = Boolean(pluginRenderer) || canSandboxedHtmlPreview || canMarkdownPreview;

  const manualModeByIdRef = useRef<Map<string, 'code' | 'preview' | 'split'>>(new Map());
  const defaultModeFor = (
    art: WorkspaceArtifact | null,
    hasPlugin: boolean,
    isHtml: boolean,
    isMd: boolean,
  ): 'code' | 'preview' | 'split' => {
    if (!art) return 'code';
    if (hasPlugin) return 'preview';
    if (isHtml) return art.isStreaming ? 'split' : 'preview';
    if (isMd) return 'preview';
    return 'code';
  };

  const [previewMode, setPreviewMode] = useState<'code' | 'preview' | 'split'>(() =>
    defaultModeFor(active, Boolean(pluginRenderer), canSandboxedHtmlPreview, canMarkdownPreview),
  );
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!active) return;
    const saved = manualModeByIdRef.current.get(active.id);
    if (saved) {
      setPreviewMode(saved);
      return;
    }
    setPreviewMode(defaultModeFor(active, Boolean(pluginRenderer), canSandboxedHtmlPreview, canMarkdownPreview));
  }, [active?.id, active?.isStreaming, pluginRenderer, canSandboxedHtmlPreview, canMarkdownPreview]);

  const selectViewMode = (mode: 'code' | 'preview' | 'split') => {
    if (active) {
      manualModeByIdRef.current.set(active.id, mode);
    }
    setPreviewMode(mode);
  };

  if (!active) {
    return (
      <div className="flex min-h-0 flex-1 items-center justify-center rounded-lg border border-dashed p-6 text-center text-xs text-muted-foreground">
        {t('artifacts.empty')}
      </div>
    );
  }

  const lineCount = active.lineCount ?? countLines(active.content);
  const charCount = active.charCount ?? active.content.length;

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
    <div className="flex min-h-0 flex-1 flex-col gap-2.5">
      <div className="flex shrink-0 flex-wrap gap-1.5">
        {artifacts.map((art) => (
          <button
            key={art.id}
            type="button"
            onClick={() => onSelect(art.id)}
            className={cn(
              'inline-flex max-w-[220px] cursor-pointer items-center gap-1.5 rounded-md border px-2 py-1 font-mono text-[11px] transition-colors',
              art.id === active.id
                ? 'border-foreground/30 bg-secondary font-medium text-foreground shadow-2xs'
                : 'border-border bg-background text-muted-foreground hover:bg-accent hover:text-accent-foreground',
            )}
            title={art.title}
          >
            {art.isStreaming && (
              <span className="size-1.5 shrink-0 animate-pulse rounded-full bg-emerald-500" />
            )}
            {!art.isStreaming && art.isTruncated && (
              <AlertTriangle className="size-3 shrink-0 text-amber-500" />
            )}
            <span className="truncate">{art.title}</span>
          </button>
        ))}
      </div>

      <div className="@container flex min-h-0 flex-1 flex-col overflow-hidden rounded-lg border bg-card">
        {!(previewMode === 'preview' && pluginRenderer?.hideDefaultToolbar) && (
          <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/50 px-2.5 py-1.5">
            <span className="inline-flex min-w-0 items-center gap-1.5 font-mono text-[11px] font-medium text-muted-foreground">
              {pluginRenderer && <Sparkles className="size-3 shrink-0 text-primary" />}
              <span className="truncate">
                {pluginRenderer?.label ? resolveLocalizedText(pluginRenderer.label, locale) : active.language.toUpperCase()}
              </span>
              {active.isStreaming && (
                <span
                  data-testid="artifact-live-badge"
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold tabular-nums text-emerald-600 dark:text-emerald-400"
                >
                  <span className="relative flex size-2">
                    <span className="absolute inline-flex size-full animate-ping rounded-full bg-emerald-400 opacity-75" />
                    <span className="relative inline-flex size-2 rounded-full bg-emerald-500" />
                  </span>
                  {t('artifacts.liveLinesBadge', { lines: lineCount })}
                </span>
              )}
              {!active.isStreaming && active.isTruncated && (
                <span
                  data-testid="artifact-truncated-badge"
                  className="inline-flex shrink-0 items-center gap-1 rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] font-medium tabular-nums text-amber-600 dark:text-amber-400"
                >
                  <AlertTriangle className="size-2.5" />
                  {t('artifacts.truncatedDraftBadge', { lines: lineCount })}
                </span>
              )}
            </span>
            <div className="flex flex-wrap items-center gap-1">
              {pluginRenderer?.headerActions &&
                pluginRenderer.headerActions({ artifact: active, locale, host: pluginHost })}
              {canSplitPreview ? (
                <div
                  role="tablist"
                  aria-label="Artifact view mode"
                  className="inline-flex items-center rounded-md border border-border/70 bg-background/80 p-0.5 text-[10.5px]"
                >
                  <button
                    type="button"
                    role="tab"
                    aria-selected={previewMode === 'preview'}
                    onClick={() => selectViewMode('preview')}
                    className={cn(
                      'inline-flex cursor-pointer items-center gap-1 rounded px-2 py-0.5 font-medium transition-colors',
                      previewMode === 'preview'
                        ? 'bg-secondary text-foreground shadow-2xs'
                        : 'text-muted-foreground hover:text-foreground',
                    )}
                  >
                    <Eye className="size-3" />
                    <span>{t('artifacts.livePreviewTab')}</span>
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={previewMode === 'code'}
                    onClick={() => selectViewMode('code')}
                    className={cn(
                      'inline-flex cursor-pointer items-center gap-1 rounded px-2 py-0.5 font-medium transition-colors',
                      previewMode === 'code'
                        ? 'bg-secondary text-foreground shadow-2xs'
                        : 'text-muted-foreground hover:text-foreground',
                    )}
                  >
                    <Code2 className="size-3" />
                    <span>{t('artifacts.liveCodeTab')}</span>
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={previewMode === 'split'}
                    onClick={() => selectViewMode('split')}
                    className={cn(
                      'inline-flex cursor-pointer items-center gap-1 rounded px-2 py-0.5 font-medium transition-colors',
                      previewMode === 'split'
                        ? 'bg-secondary text-foreground shadow-2xs'
                        : 'text-muted-foreground hover:text-foreground',
                    )}
                  >
                    <Columns2 className="size-3" />
                    <span>{t('artifacts.splitTab')}</span>
                  </button>
                </div>
              ) : (
                canVisualPreview && (
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    onClick={() => selectViewMode(previewMode === 'code' ? 'preview' : 'code')}
                  >
                    {previewMode === 'code' ? <Eye className="size-3" /> : <Code2 className="size-3" />}
                    {previewMode === 'code' ? t('artifacts.preview') : t('artifacts.source')}
                  </Button>
                )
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
              <LiveCodeViewer code={active.content} language={active.language} isStreaming={active.isStreaming} />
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
        ) : canMarkdownPreview && previewMode === 'split' ? (
          <div className="grid min-h-0 flex-1 grid-cols-1 grid-rows-[minmax(140px,0.45fr)_minmax(0,0.55fr)] divide-y @[520px]:grid-cols-2 @[520px]:grid-rows-1 @[520px]:divide-x @[520px]:divide-y-0">
            <LiveCodeViewer key={active.id} code={active.content} language={active.language} isStreaming={active.isStreaming} className="min-w-0" />
            <div className="min-h-0 min-w-0 overflow-auto bg-background p-4">
              <MarkdownMessage content={active.content} />
            </div>
          </div>
        ) : canSandboxedHtmlPreview && previewMode === 'preview' ? (
          <ThrottledZeroScriptPreview
            key={active.id}
            title={active.title}
            language={active.language}
            content={active.content}
            isStreaming={active.isStreaming}
          />
        ) : canSandboxedHtmlPreview && previewMode === 'split' ? (
          <div className="grid min-h-0 flex-1 grid-cols-1 grid-rows-[minmax(140px,0.42fr)_minmax(0,0.58fr)] divide-y @[520px]:grid-cols-2 @[520px]:grid-rows-1 @[520px]:divide-x @[520px]:divide-y-0">
            <LiveCodeViewer key={active.id} code={active.content} language={active.language} isStreaming={active.isStreaming} className="min-w-0" />
            <ThrottledZeroScriptPreview
              key={active.id}
              title={active.title}
              language={active.language}
              content={active.content}
              isStreaming={active.isStreaming}
              className="min-w-0"
            />
          </div>
        ) : (
          <LiveCodeViewer key={active.id} code={active.content} language={active.language} isStreaming={active.isStreaming} />
        )}

        {(active.isStreaming || active.latestSymbol || canSandboxedHtmlPreview) && (
          <div className="flex shrink-0 items-center justify-between gap-2 border-t bg-muted/30 px-2.5 py-1 text-[10px] text-muted-foreground">
            <div className="flex min-w-0 items-center gap-2 font-mono tabular-nums">
              <span className="shrink-0">{t('artifacts.liveCodeCardLines', { lines: lineCount })}</span>
              <span className="opacity-45">·</span>
              <span className="shrink-0">{formatCompactCharCount(charCount)}</span>
              {active.latestSymbol && (
                <>
                  <span className="opacity-45">·</span>
                  <span className="min-w-0 truncate text-foreground/80">{active.latestSymbol}</span>
                </>
              )}
            </div>
            {canSandboxedHtmlPreview && (
              <span className="inline-flex shrink-0 items-center gap-1 text-emerald-600/90 dark:text-emerald-400/90">
                <ShieldCheck className="size-3" />
                <span>{t('artifacts.sandboxZeroScript')}</span>
              </span>
            )}
          </div>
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
  const hasStreamingSnippet = snippets.artifacts.some((a) => a.isStreaming);
  const showSnippets =
    snippets.artifacts.length > 0 &&
    (snippetSelected || files.length === 0 || (viewKind === 'snippets' && !activeFile));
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
                  'inline-flex cursor-pointer items-center gap-1.5 rounded-md px-2.5 py-1 font-medium transition-colors',
                  showSnippets
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {hasStreamingSnippet && (
                  <span className="size-1.5 animate-pulse rounded-full bg-emerald-500" />
                )}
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
