'use client';

import React, { useEffect, useState } from 'react';
import { Copy, Check, Download, Eye, Code2, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import studioConfig from '@/studio.config';
import { resolveArtifactRenderer, resolveLocalizedText } from '@/plugins/registry';
import { MarkdownMessage, type WorkspaceArtifact } from './MarkdownMessage';
import { buildSandboxedPreviewDoc } from '@/lib/workspace/filePreview';

import { IsolatedPreview } from './IsolatedPreview';
import { closedDocument } from '@/lib/workspace/closedPreview';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { deliveryPath, type Delivery } from '@/lib/workspace/artifacts';
import { ArtifactDeliveryCard } from './ArtifactDeliveryCard';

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
}: {
  artifacts: WorkspaceArtifact[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const { t, locale } = useI18n();
  const active = artifacts.find((a) => a.id === selectedId) ?? artifacts[0] ?? null;
  const pluginRenderer = active ? resolveArtifactRenderer(studioConfig, active) : null;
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
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore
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
        <div className="flex shrink-0 items-center justify-between gap-2 border-b bg-muted/50 px-2.5 py-1.5">
          <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium text-muted-foreground">
            {pluginRenderer && <Sparkles className="size-3 text-primary" />}
            {pluginRenderer?.label ? resolveLocalizedText(pluginRenderer.label, locale) : active.language.toUpperCase()}
          </span>
          <div className="flex items-center gap-1">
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
              {pluginRenderer.render({ artifact: active, locale })}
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

function DeliveryPreview({ session, file }: { session: string; file: Delivery }) {
  const zh = useI18n().locale === 'zh-CN';
  const [page, setPage] = useState<{ content: string; interactive_permitted?: boolean; truncated: boolean; kind: string } | null>();
  useEffect(() => {
    const controller = new AbortController();
    apiJson<{ content: string; interactive_permitted?: boolean; truncated: boolean; kind: string; metadata: Delivery }>(
      deliveryPath(session, file.revision_id, 'preview'), { signal: controller.signal },
    ).then(async res => {
      if (controller.signal.aborted) return;
      if (!res.ok || res.data.metadata?.revision_id !== file.revision_id || res.data.metadata.status !== 'available') {
        setPage(null);
        return;
      }
      const content = ['utf8-html', 'utf8-htm'].includes(file.representation) && !res.data.truncated
        ? await closedDocument(session, res.data.metadata, res.data.content, controller.signal) : res.data.content;
      if (!controller.signal.aborted) setPage({ ...res.data, content });
    }).catch(() => { if (!controller.signal.aborted) setPage(null); });
    return () => safeAbort(controller);
  }, [session, file.revision_id]);
  if (page === undefined) return <p role="status">{zh ? '加载预览中…' : 'Loading preview…'}</p>;
  if (!page) return <p role="alert">{zh ? '预览不可用，请刷新交付目录。' : 'Preview unavailable. Refresh the catalog.'}</p>;
  if (page.kind !== 'text') return <p>{zh ? '此格式仅支持完整下载。' : 'Download this format to view it.'}</p>;
  const html = ['utf8-html', 'utf8-htm', 'utf8-svg'].includes(file.representation);
  return <>
    {page.truncated && <p className="text-xs">{zh ? '预览已截断，请使用完整下载通道' : 'Preview truncated. Use the full download.'}</p>}
    {html ? <IsolatedPreview html={page.content} title={file.filename} permitted={page.interactive_permitted === true} />
    : <pre className="min-h-0 flex-1 overflow-auto whitespace-pre-wrap break-words p-2 text-xs">{page.content}</pre>}
  </>;
}

export function ArtifactsPanel({ files, session, ...snippets }: React.ComponentProps<typeof SnippetsPanel> & {
  files: Delivery[]; session: string;
}) {
  const zh = useI18n().locale === 'zh-CN';
  const active = files.find(f => f.revision_id === snippets.selectedId);
  const showSnippets = snippets.artifacts.some(a => a.id === snippets.selectedId);
  return <div className="flex min-h-0 flex-1 flex-col gap-2">
    <div className="flex gap-3 text-xs">
      <button className={!showSnippets ? 'font-semibold underline' : ''} onClick={() => snippets.onSelect(files[0]?.revision_id ?? '')}>
        {zh ? '交付文件' : 'Delivered files'} ({files.length})
      </button>
      {!!snippets.artifacts.length && <button className={showSnippets ? 'font-semibold underline' : ''}
        onClick={() => snippets.onSelect(snippets.artifacts[0].id)}>
        {zh ? '代码片段' : 'Code snippets'} ({snippets.artifacts.length})
      </button>}
    </div>
    {showSnippets ? <SnippetsPanel {...snippets} /> : <>
      <div className="max-h-[40%] space-y-2 overflow-auto">
        {files.map(file => <ArtifactDeliveryCard file={file} session={session} key={file.delivery_id}
          onPreview={() => snippets.onSelect(file.revision_id)} />)}
      </div>
      {!files.length && <p className="p-4 text-xs text-muted-foreground">{zh ? '当前分支暂无交付文件。' : 'No files delivered on this branch.'}</p>}
      {active?.status === 'available' && <DeliveryPreview key={active.delivery_id} session={session} file={active} />}
    </>}
  </div>;
}
