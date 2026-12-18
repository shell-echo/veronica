'use client';

import React, { useEffect, useState } from 'react';
import { Copy, Check, Download, Eye, Code2 } from 'lucide-react';
import type { WorkspaceArtifact } from './MarkdownMessage';

const SANDBOX_CSP_META =
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:;">';

function buildSandboxedPreviewDoc(content: string): string {
  return `<!doctype html><html><head><meta charset="utf-8">${SANDBOX_CSP_META}</head><body>${content}</body></html>`;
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
  const [previewMode, setPreviewMode] = useState<'code' | 'preview'>('code');
  const [copied, setCopied] = useState(false);

  const active = artifacts.find((a) => a.id === selectedId) ?? artifacts[0] ?? null;

  useEffect(() => {
    setPreviewMode('code');
  }, [active?.id]);

  if (!active) {
    return (
      <div className="rounded-lg border border-dashed border-slate-800 p-4 text-center text-xs text-slate-500">
        Fenced code blocks, JSON outputs, HTML/SVG snippets, and generated reports appear here as downloadable artifacts.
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
    <div className="space-y-2.5">
      <div className="flex flex-wrap gap-1">
        {artifacts.map((art) => (
          <button
            key={art.id}
            type="button"
            onClick={() => onSelect(art.id)}
            className={`rounded-md border px-2 py-1 font-mono text-[10px] transition ${
              art.id === active.id
                ? 'border-emerald-500/60 bg-emerald-500/15 text-emerald-200'
                : 'border-slate-800 bg-slate-950 text-slate-400 hover:border-slate-700'
            }`}
          >
            {art.title}
          </button>
        ))}
      </div>

      <div className="overflow-hidden rounded-lg border border-slate-800 bg-slate-950">
        <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/80 px-2.5 py-1.5">
          <span className="font-mono text-[10px] uppercase text-slate-300">{active.language}</span>
          <div className="flex items-center gap-1">
            {canVisualPreview && (
              <button
                type="button"
                onClick={() => setPreviewMode((m) => (m === 'code' ? 'preview' : 'code'))}
                className="inline-flex items-center gap-1 rounded border border-slate-700 px-1.5 py-0.5 font-mono text-[10px] text-sky-300"
              >
                {previewMode === 'code' ? <Eye className="h-3 w-3" /> : <Code2 className="h-3 w-3" />}
                {previewMode === 'code' ? 'Preview' : 'Source'}
              </button>
            )}
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="inline-flex items-center gap-1 rounded border border-slate-700 px-1.5 py-0.5 font-mono text-[10px] text-slate-300"
            >
              {copied ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
            </button>
            <button
              type="button"
              onClick={handleDownload}
              className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] text-emerald-200"
            >
              <Download className="h-3 w-3" />
              Save
            </button>
          </div>
        </div>

        {canVisualPreview && previewMode === 'preview' ? (
          <iframe
            title={active.title}
            sandbox=""
            referrerPolicy="no-referrer"
            srcDoc={buildSandboxedPreviewDoc(active.content)}
            className="h-64 w-full bg-white"
          />
        ) : (
          <pre className="max-h-72 overflow-auto p-3 font-mono text-[11px] leading-relaxed text-slate-200">
            {active.content}
          </pre>
        )}
      </div>
    </div>
  );
}
