'use client';

import React, { useEffect, useState } from 'react';
import { Copy, Check, Download, Eye, Code2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import type { WorkspaceArtifact } from './MarkdownMessage';

const SANDBOX_CSP_META =
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:;">';

function buildSandboxedPreviewDoc(content: string): string {
  return `<!doctype html><html><head><meta charset="utf-8">${SANDBOX_CSP_META}<style>html,body{margin:0;padding:12px;display:flex;justify-content:center;align-items:center;min-height:100%;box-sizing:border-box;background:#ffffff;font-family:system-ui,sans-serif;}svg{max-width:100%;height:auto;display:block;}</style></head><body>${content}</body></html>`;
}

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
};

export function ArtifactsPanel({
  artifacts,
  selectedId,
  onSelect,
}: {
  artifacts: WorkspaceArtifact[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const { t } = useI18n();
  const [previewMode, setPreviewMode] = useState<'code' | 'preview'>('code');
  const [copied, setCopied] = useState(false);

  const active = artifacts.find((a) => a.id === selectedId) ?? artifacts[0] ?? null;

  useEffect(() => {
    setPreviewMode('code');
  }, [active?.id]);

  if (!active) {
    return (
      <div className="rounded-lg border border-dashed p-5 text-center text-xs text-muted-foreground">
        {t('artifacts.empty')}
      </div>
    );
  }

  const canVisualPreview = active.language === 'html' || active.language === 'svg';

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
    <div className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {artifacts.map((art) => (
          <button
            key={art.id}
            type="button"
            onClick={() => onSelect(art.id)}
            className={cn(
              'rounded-md border px-2 py-1 font-mono text-[11px] transition-colors cursor-pointer',
              art.id === active.id
                ? 'border-foreground/30 bg-secondary font-medium text-foreground shadow-2xs'
                : 'border-border bg-background text-muted-foreground hover:bg-accent hover:text-accent-foreground',
            )}
          >
            {art.title}
          </button>
        ))}
      </div>

      <div className="overflow-hidden rounded-lg border bg-card">
        <div className="flex items-center justify-between border-b bg-muted/50 px-2.5 py-1.5">
          <span className="font-mono text-[11px] font-medium uppercase text-muted-foreground">{active.language}</span>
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

        {canVisualPreview && previewMode === 'preview' ? (
          <iframe
            title={active.title}
            sandbox=""
            referrerPolicy="no-referrer"
            srcDoc={buildSandboxedPreviewDoc(active.content)}
            className="h-56 w-full bg-white"
          />
        ) : (
          <pre className="max-h-72 overflow-auto p-3 font-mono text-[11px] leading-relaxed text-foreground">
            {active.content}
          </pre>
        )}
      </div>
    </div>
  );
}
