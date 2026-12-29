'use client';

import { Diagram, InlineImage, MathText } from './RichContent';
import type { Delivery } from '@/lib/workspace/artifacts';
import type { Source } from '@/lib/workspace/sources';

import React, { useState } from 'react';
import { AlertTriangle, Check, CheckCircle2, Code2, Copy, Eye, FileCode2, Loader2, PanelRightOpen, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import {
  projectStructuredMessageSegments,
  type StructuredStreamArtifact,
} from '@/lib/workspace/structuredStream';
import type { LiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import type { StudioConfig } from '@/plugins/registry';

export interface WorkspaceArtifact {
  id: string;
  title: string;
  language: string;
  content: string;
  sourceIndex: number;
  isStreaming?: boolean;
  liveSnapshot?: LiveArtifactSnapshot;
}

const FENCE_RE = /```([A-Za-z0-9._+-]*)[ \t]*\r?\n([\s\S]*?)```/g;

function isSafeExternalHref(raw: string): boolean {
  try {
    const u = new URL(raw.trim());
    return u.protocol === 'https:' || u.protocol === 'http:';
  } catch {
    return false;
  }
}

export function extractArtifactsFromMessages(
  messages: Array<{ role: string; content: string }>,
): WorkspaceArtifact[] {
  const artifacts: WorkspaceArtifact[] = [];
  let seq = 1;
  messages.forEach((msg, idx) => {
    if (msg.role !== 'assistant') return;
    FENCE_RE.lastIndex = 0;
    let match: RegExpExecArray | null;
    while ((match = FENCE_RE.exec(msg.content)) !== null) {
      const lang = (match[1] || 'text').toLowerCase();
      if (lang === 'veronica-followup') continue;
      const code = match[2].replace(/\r?\n$/, '');
      if (code.trim().length === 0) continue;
      artifacts.push({
        id: `art-${idx}-${seq}`,
        title: `Snippet #${seq} (${lang})`,
        language: lang,
        content: code,
        sourceIndex: idx,
      });
      seq += 1;
    }
  });
  return artifacts;
}

type InlineFiles = { session: string; files: Delivery[] };
function inline(text: string, sources?: Map<string, Source>, files?: InlineFiles): React.ReactNode[] {
  const tokens: React.ReactNode[] = [];
  const pattern =
    /(!\[[^\]]*\]\(\/mnt\/user-data\/outputs\/[^)\n]+\)|\$\$[^$\n]+\$\$|\$[^$\n]+\$|\[src_[a-f0-9]{20}\](?:\([^\s)]*\))?|`[^`]+`|\[[^\]]+\]\([^)\s]+\)|https?:\/\/[^\s<>()]+|\*\*\*[^*\n]+\*\*\*|\*\*[^*]+\*\*|~~[^~]+~~|\*[^*\n]+\*)/g;
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let k = 0;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIdx) {
      tokens.push(text.slice(lastIdx, match.index));
    }
    const seg = match[0];
    if (seg.startsWith('![')) {
      const split = seg.indexOf('](');
      const alt = seg.slice(2, split);
      const path = seg.slice(split + 2, -1);
      const file = files?.files.findLast(f => f.path === path);
      if (file && files && file.status === 'available' && ['image/jpeg', 'image/png'].includes(file.media_type)) {
        tokens.push(<InlineImage key={file.revision_id + k++} session={files.session} file={file} alt={alt} />);
      } else tokens.push(alt);
    } else if (seg.startsWith('$')) {
      const n = seg.startsWith('$$') ? 2 : 1;
      tokens.push(<MathText key={k++} code={seg.slice(n, -n)} display={n === 2} />);
    } else if (seg.startsWith('[src_')) {
      const id = seg.slice(1, seg.indexOf(']'));
      const source = sources?.get(id);
      tokens.push(source ? <sup key={k++}><a href={source.url} title={source.title} rel="noreferrer noopener"
        target="_blank" className="text-primary underline">[{id}]</a></sup> : '[' + id + ']');
    } else if (seg.startsWith('`') && seg.endsWith('`')) {
      tokens.push(
        <code
          key={k++}
          className="break-all rounded-sm border bg-muted px-1.5 py-0.5 font-mono text-[12px] text-foreground"
        >
          {seg.slice(1, -1)}
        </code>,
      );
    } else if (seg.startsWith('[') && seg.includes('](') && seg.endsWith(')')) {
      const splitIdx = seg.indexOf('](');
      const label = seg.slice(1, splitIdx);
      const href = seg.slice(splitIdx + 2, -1);
      if (isSafeExternalHref(href)) {
        tokens.push(
          <a
            key={k++}
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="font-medium text-primary underline underline-offset-2 hover:opacity-80"
          >
            {label}
          </a>,
        );
      } else {
        tokens.push(seg);
      }
    } else if (/^https?:\/\//.test(seg)) {
      const cleaned = seg.replace(/[.,;:!?。，；：！？）\]]+$/, '');
      const trailing = seg.slice(cleaned.length);
      if (isSafeExternalHref(cleaned)) {
        tokens.push(
          <a
            key={k++}
            href={cleaned}
            target="_blank"
            rel="noopener noreferrer"
            className="break-all font-medium text-primary underline underline-offset-2 hover:opacity-80"
          >
            {cleaned}
          </a>,
        );
        if (trailing) tokens.push(trailing);
      } else {
        tokens.push(seg);
      }
    } else if (seg.startsWith('***') && seg.endsWith('***')) {
      tokens.push(
        <strong key={k++} className="font-semibold italic text-foreground">
          {seg.slice(3, -3)}
        </strong>,
      );
    } else if (seg.startsWith('**') && seg.endsWith('**')) {
      tokens.push(
        <strong key={k++} className="font-semibold text-foreground">
          {seg.slice(2, -2)}
        </strong>,
      );
    } else if (seg.startsWith('~~') && seg.endsWith('~~')) {
      tokens.push(
        <del key={k++} className="text-muted-foreground line-through">
          {seg.slice(2, -2)}
        </del>,
      );
    } else if (seg.startsWith('*') && seg.endsWith('*')) {
      tokens.push(
        <em key={k++} className="italic">
          {seg.slice(1, -1)}
        </em>,
      );
    }
    lastIdx = match.index + seg.length;
  }
  if (lastIdx < text.length) {
    tokens.push(text.slice(lastIdx));
  }
  return tokens;
}

const KEYWORD_RE =
  /\b(const|let|var|function|return|async|await|import|export|from|class|interface|type|def|if|elif|else|for|while|try|except|finally|with|as|raise|True|False|None|null|undefined|SELECT|FROM|WHERE|INSERT|UPDATE|DELETE|CREATE|TABLE)\b/g;

function highlightLine(line: string): React.ReactNode {
  const trimmed = line.trimStart();
  if (trimmed.startsWith('//') || trimmed.startsWith('#')) {
    return <span className="text-muted-foreground">{line}</span>;
  }
  const parts: React.ReactNode[] = [];
  let last = 0;
  let m: RegExpExecArray | null;
  let key = 0;
  KEYWORD_RE.lastIndex = 0;
  while ((m = KEYWORD_RE.exec(line)) !== null) {
    if (m.index > last) parts.push(line.slice(last, m.index));
    parts.push(
      <span key={key++} className="font-medium text-blue-600 dark:text-sky-400">
        {m[0]}
      </span>,
    );
    last = m.index + m[0].length;
  }
  if (last < line.length) parts.push(line.slice(last));
  return parts;
}

function CodeBlock({
  language,
  code,
  onOpenArtifact,
}: {
  language: string;
  code: string;
  onOpenArtifact?: (artifact: WorkspaceArtifact) => void;
}) {
  const { t } = useI18n();
  const normalizedLang = (language || 'text').trim().toLowerCase();
  const isMarkdownFence = normalizedLang === 'markdown' || normalizedLang === 'md';
  const [viewMode, setViewMode] = useState<'preview' | 'source'>(isMarkdownFence ? 'preview' : 'source');
  const [copied, setCopied] = useState(false);

  if (normalizedLang === 'mermaid') return <Diagram key={code} code={code} />;
  if (normalizedLang === 'math' || normalizedLang === 'latex') return <MathText code={code} display />;
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      toast.success(t('common.copied'));
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // clipboard unavailable
    }
  };

  return (
    <div className="my-3 overflow-hidden rounded-lg border bg-muted/40">
      <div className="flex items-center justify-between border-b bg-muted/60 px-3 py-1.5">
        <span className="font-mono text-[11px] font-medium uppercase text-muted-foreground">
          {language || 'text'}
        </span>
        <div className="flex items-center gap-1">
          {isMarkdownFence && (
            <Button
              type="button"
              variant="ghost"
              size="xs"
              onClick={() => setViewMode((m) => (m === 'preview' ? 'source' : 'preview'))}
            >
              {viewMode === 'preview' ? <Code2 className="size-3" /> : <Eye className="size-3" />}
              {viewMode === 'preview' ? t('artifacts.source') : t('artifacts.preview')}
            </Button>
          )}
          {onOpenArtifact && (
            <Button
              type="button"
              variant="ghost"
              size="xs"
              onClick={() =>
                onOpenArtifact({
                  id: `inline-${Date.now()}`,
                  title: `Code Snippet (${language || 'text'})`,
                  language: normalizedLang,
                  content: code,
                  sourceIndex: -1,
                })
              }
            >
              <FileCode2 className="size-3" />
              {t('markdown.artifact')}
            </Button>
          )}
          <Button type="button" variant="ghost" size="xs" onClick={() => void handleCopy()}>
            {copied ? <Check className="size-3 text-emerald-600" /> : <Copy className="size-3" />}
            {copied ? t('common.copied') : t('common.copy')}
          </Button>
        </div>
      </div>
      {isMarkdownFence && viewMode === 'preview' ? (
        <div className="bg-background px-4 py-3">{renderProseBlock(code, 0)}</div>
      ) : (
        <pre className="overflow-x-auto p-3.5 font-mono text-xs leading-relaxed text-foreground">
          {code.split('\n').map((line, i) => (
            <div key={i}>{highlightLine(line)}</div>
          ))}
        </pre>
      )}
    </div>
  );
}

function renderProseBlock(text: string, blockKey: number, sources?: Map<string, Source>, files?: InlineFiles): React.ReactNode {
  const renderInlineMarkdown = (line: string) => inline(line, sources, files);
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  const elements: React.ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i += 1;
      continue;
    }
    if (/^\s*([-*_])\1{2,}\s*$/.test(line)) {
      elements.push(<hr key={`${blockKey}-hr-${i}`} className="my-3 border-border" />);
      i += 1;
      continue;
    }
    if (line.trim() === '$$') {
      const end = lines.indexOf('$$', i + 1);
      if (end > i) {
        elements.push(<MathText key={i} code={lines.slice(i + 1, end).join('\n')} display />);
        i = end + 1;
        continue;
      }
    }
    if (line.startsWith('#### ')) {
      elements.push(
        <h5 key={`${blockKey}-${i}`} className="mt-2.5 mb-1 text-xs font-semibold uppercase tracking-wide text-foreground">
          {renderInlineMarkdown(line.slice(5))}
        </h5>,
      );
      i += 1;
      continue;
    }
    if (line.startsWith('### ')) {
      elements.push(
        <h4 key={`${blockKey}-${i}`} className="mt-3 mb-1 text-sm font-semibold tracking-tight text-foreground">
          {renderInlineMarkdown(line.slice(4))}
        </h4>,
      );
      i += 1;
      continue;
    }
    if (line.startsWith('## ')) {
      elements.push(
        <h3 key={`${blockKey}-${i}`} className="mt-3 mb-1 text-base font-semibold tracking-tight text-foreground">
          {renderInlineMarkdown(line.slice(3))}
        </h3>,
      );
      i += 1;
      continue;
    }
    if (line.startsWith('# ')) {
      elements.push(
        <h2 key={`${blockKey}-${i}`} className="mt-3 mb-1.5 text-lg font-semibold tracking-tight text-foreground">
          {renderInlineMarkdown(line.slice(2))}
        </h2>,
      );
      i += 1;
      continue;
    }
    if (line.startsWith('> ')) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].startsWith('> ')) {
        quoteLines.push(lines[i].slice(2));
        i += 1;
      }
      elements.push(
        <blockquote
          key={`${blockKey}-bq-${i}`}
          className="my-2 space-y-1 border-l-2 border-border pl-3.5 text-sm italic text-muted-foreground"
        >
          {quoteLines.map((ql, qi) => (
            <div key={qi}>{renderInlineMarkdown(ql)}</div>
          ))}
        </blockquote>,
      );
      continue;
    }
    if (line.includes('|') && i + 1 < lines.length && /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])) {
      const parseCells = (row: string) => {
        const trimmed = row.trim().replace(/^\|/, '').replace(/(?<!\\)\|$/, '');
        const cells: string[] = [];
        let current = '';
        let inCode = false;
        for (let idx = 0; idx < trimmed.length; idx += 1) {
          const ch = trimmed[idx];
          if (ch === '\\' && idx + 1 < trimmed.length && trimmed[idx + 1] === '|') {
            current += '|';
            idx += 1;
            continue;
          }
          if (ch === '`') {
            inCode = !inCode;
            current += ch;
            continue;
          }
          if (ch === '|' && !inCode) {
            cells.push(current.trim());
            current = '';
            continue;
          }
          current += ch;
        }
        cells.push(current.trim());
        return cells;
      };
      const headers = parseCells(line);
      const rows: string[][] = [];
      i += 2;
      while (i < lines.length && lines[i].includes('|') && lines[i].trim()) {
        rows.push(parseCells(lines[i]));
        i += 1;
      }
      elements.push(
        <div key={`${blockKey}-tbl-${i}`} className="my-3 max-w-full overflow-x-auto rounded-lg border bg-card">
          <table className="w-max min-w-full border-collapse text-left text-xs">
            <thead className="border-b bg-muted/50 text-muted-foreground">
              <tr>
                {headers.map((h, hi) => (
                  <th key={hi} className="whitespace-nowrap px-3 py-2 align-top font-medium">
                    {renderInlineMarkdown(h)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y">
              {rows.map((r, ri) => (
                <tr key={ri} className="hover:bg-muted/30">
                  {r.map((c, ci) => (
                    <td key={ci} className="max-w-[260px] break-words px-3 py-2 align-top leading-relaxed text-foreground">
                      {renderInlineMarkdown(c)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      );
      continue;
    }
    if (/^\s*[-*•]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*•]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*•]\s+/, ''));
        i += 1;
      }
      elements.push(
        <ul key={`${blockKey}-ul-${i}`} className="my-2 list-disc space-y-1 pl-5 text-sm">
          {items.map((item, li) => (
            <li key={li}>{renderInlineMarkdown(item)}</li>
          ))}
        </ul>,
      );
      continue;
    }
    if (/^\s*\d+\.\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ''));
        i += 1;
      }
      elements.push(
        <ol key={`${blockKey}-ol-${i}`} className="my-2 list-decimal space-y-1 pl-5 text-sm">
          {items.map((item, li) => (
            <li key={li}>{renderInlineMarkdown(item)}</li>
          ))}
        </ol>,
      );
      continue;
    }
    elements.push(
      <p key={`${blockKey}-${i}`} className="my-1.5 whitespace-pre-wrap break-words text-sm leading-relaxed">
        {renderInlineMarkdown(line)}
      </p>,
    );
    i += 1;
  }
  return <div key={blockKey} className="min-w-0 max-w-full">{elements}</div>;
}

function StructuredStreamProgressCard({
  artifact,
  rendererConfig,
  onOpen,
}: {
  artifact: StructuredStreamArtifact;
  rendererConfig?: StudioConfig;
  onOpen?: (artifact: StructuredStreamArtifact) => void;
}) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';
  const isLive = artifact.state === 'streaming' || artifact.state === 'commit_received';
  const isBroken = artifact.state === 'invalid' || artifact.state === 'interrupted';

  // Delegate custom card rendering or domain summary to the authorized owning plugin (zero hardcoded domain ops)
  const ownerPlugin = rendererConfig?.plugins.find((pl) =>
    (pl.structuredStreamLanguages ?? []).some((l) => l.trim().toLowerCase() === artifact.language),
  );
  if (ownerPlugin?.renderInlineCard) {
    try {
      const customCard = ownerPlugin.renderInlineCard({
        artifact,
        locale,
        onOpen: onOpen ? () => onOpen(artifact) : undefined,
      });
      if (customCard) return <>{customCard}</>;
    } catch {
      // Fail-safe fallback to domain-neutral summary card
    }
  }

  let pluginSummary = null;
  if (ownerPlugin?.summarizeStructuredArtifact) {
    try {
      pluginSummary = ownerPlugin.summarizeStructuredArtifact(artifact, locale);
    } catch {
      pluginSummary = null;
    }
  }

  const title = pluginSummary?.title?.trim() || artifact.language;
  const itemCount =
    typeof pluginSummary?.itemCount === 'number' ? pluginSummary.itemCount : artifact.records.length;
  const itemLabel = pluginSummary?.itemLabel || (zh ? '条记录' : 'record(s)');

  return (
    <div
      data-testid={`structured-stream-card-${artifact.language}`}
      className="my-2.5 flex items-center justify-between gap-3 rounded-xl border border-border/80 bg-card/90 px-3.5 py-2.5 shadow-2xs"
    >
      <div className="flex min-w-0 items-center gap-2.5">
        <div className="flex size-8 shrink-0 items-center justify-center rounded-lg border border-border/70 bg-muted/50">
          {isLive ? (
            <Loader2 className="size-4 animate-spin text-emerald-500" />
          ) : isBroken ? (
            <AlertTriangle className="size-4 text-amber-500" />
          ) : (
            <CheckCircle2 className="size-4 text-emerald-500" />
          )}
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <Sparkles className="size-3 shrink-0 text-primary" />
            <span className="truncate text-xs font-semibold text-foreground">{title}</span>
            {isLive && (
              <span className="shrink-0 rounded-full bg-emerald-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-emerald-600 dark:text-emerald-400">
                {zh ? '右侧实时生成中' : 'Live in sidebar'}
              </span>
            )}
          </div>
          <p className="mt-0.5 truncate text-[11px] text-muted-foreground">
            {pluginSummary?.subtitle
              ? pluginSummary.subtitle
              : isLive
                ? zh
                  ? `已同步 ${itemCount} ${itemLabel}，正在流式编排…`
                  : `Synced ${itemCount} ${itemLabel}, streaming live…`
                : isBroken
                  ? zh
                    ? `生成未完整闭合（已保留 ${itemCount} ${itemLabel}，${artifact.diagnostics.length} 条诊断）`
                    : `Incomplete stream (${itemCount} ${itemLabel} preserved, ${artifact.diagnostics.length} diagnostic(s))`
                  : zh
                    ? `已完成编排（共 ${itemCount} ${itemLabel}）`
                    : `Composed ${itemCount} ${itemLabel}`}
          </p>
        </div>
      </div>
      {onOpen && (
        <Button
          type="button"
          variant="outline"
          size="xs"
          className="h-7 shrink-0 gap-1 px-2.5 text-[11px]"
          onClick={() => onOpen(artifact)}
        >
          <PanelRightOpen className="size-3" />
          <span>{zh ? '查看预览' : 'Preview'}</span>
        </Button>
      )}
    </div>
  );
}

function renderMarkdownChunk(
  content: string,
  keyPrefix: string,
  sources?: Map<string, Source>,
  files?: InlineFiles,
  onOpenArtifact?: (artifact: WorkspaceArtifact) => void,
): React.ReactNode[] {
  const blocks: React.ReactNode[] = [];
  FENCE_RE.lastIndex = 0;
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = FENCE_RE.exec(content)) !== null) {
    if (match.index > lastIdx) {
      blocks.push(renderProseBlock(content.slice(lastIdx, match.index), `${keyPrefix}-${key++}` as unknown as number, sources, files));
    }
    blocks.push(
      <CodeBlock
        key={`${keyPrefix}-cb-${key++}`}
        language={match[1] || 'text'}
        code={match[2].replace(/\r?\n$/, '')}
        onOpenArtifact={onOpenArtifact}
      />,
    );
    lastIdx = match.index + match[0].length;
  }
  if (lastIdx < content.length) {
    const tail = content.slice(lastIdx);
    const openFence = tail.match(/^([\s\S]*?)```([A-Za-z0-9._+-]*)[ \t]*\r?\n([\s\S]*)$/);
    if (openFence) {
      if (openFence[1]) {
        blocks.push(renderProseBlock(openFence[1], `${keyPrefix}-${key++}` as unknown as number, sources, files));
      }
      blocks.push(
        <CodeBlock
          key={`${keyPrefix}-cb-${key++}`}
          language={openFence[2] || 'text'}
          code={openFence[3]}
          onOpenArtifact={onOpenArtifact}
        />,
      );
    } else {
      blocks.push(renderProseBlock(tail, `${keyPrefix}-${key++}` as unknown as number, sources, files));
    }
  }
  return blocks;
}

export function MarkdownMessage({
  files,
  sources,
  content,
  onOpenArtifact,
  structuredStreamLanguages,
  preParsedStructuredArtifacts,
  rendererConfig,
  isStreaming = false,
  onOpenStructuredArtifact,
}: {
  files?: InlineFiles;
  sources?: Map<string, Source>;
  content: string;
  onOpenArtifact?: (artifact: WorkspaceArtifact) => void;
  structuredStreamLanguages?: ReadonlySet<string>;
  preParsedStructuredArtifacts?: readonly StructuredStreamArtifact[];
  rendererConfig?: StudioConfig;
  isStreaming?: boolean;
  onOpenStructuredArtifact?: (artifact: StructuredStreamArtifact) => void;
}) {
  const blocks: React.ReactNode[] = [];
  if (preParsedStructuredArtifacts && preParsedStructuredArtifacts.length > 0) {
    preParsedStructuredArtifacts.forEach((artifact, aIdx) => {
      blocks.push(
        <StructuredStreamProgressCard
          key={`pre-card-${artifact.id}-${aIdx}`}
          artifact={artifact}
          rendererConfig={rendererConfig}
          onOpen={onOpenStructuredArtifact}
        />,
      );
    });
    if (content.trim()) {
      blocks.push(...renderMarkdownChunk(content, 'pre-prose', sources, files, onOpenArtifact));
    }
  } else if (structuredStreamLanguages && structuredStreamLanguages.size > 0) {
    const segments = projectStructuredMessageSegments(content, structuredStreamLanguages, { isStreaming });
    segments.forEach((seg, sIdx) => {
      if (seg.kind === 'structured_card') {
        blocks.push(
          <StructuredStreamProgressCard
            key={`s-card-${seg.artifact.id}-${sIdx}`}
            artifact={seg.artifact}
            rendererConfig={rendererConfig}
            onOpen={onOpenStructuredArtifact}
          />,
        );
      } else {
        blocks.push(...renderMarkdownChunk(seg.content, `seg-${sIdx}`, sources, files, onOpenArtifact));
      }
    });
  } else {
    blocks.push(...renderMarkdownChunk(content, 'root', sources, files, onOpenArtifact));
  }
  const cited = Array.from(sources?.values() ?? []).filter(s => content.includes('[' + s.source_id + ']'));
  return <div className="min-w-0 max-w-full space-y-1">{blocks}
    {!!cited.length && <section className="mt-4 border-t pt-2 text-xs"><h3 className="font-medium">Sources</h3>
      <ol>{cited.map(s => <li key={s.source_id} className="break-words">
        <a href={s.url} target="_blank" rel="noopener noreferrer" className="underline">{s.title}</a>
        <span className="ml-2 text-muted-foreground">{s.retrieved_at}</span>
      </li>)}</ol>
    </section>}
  </div>;
}
