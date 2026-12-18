'use client';

import React, { useState } from 'react';
import { Check, Copy, FileCode2 } from 'lucide-react';

export interface WorkspaceArtifact {
  id: string;
  title: string;
  language: string;
  content: string;
  sourceIndex: number;
}

const FENCE_RE = /```([A-Za-z0-9._+-]*)\n([\s\S]*?)```/g;

export function extractArtifactsFromMessages(
  messages: Array<{ role: string; content: string }>,
): WorkspaceArtifact[] {
  const artifacts: WorkspaceArtifact[] = [];
  let seq = 1;
  messages.forEach((msg, idx) => {
    if (msg.role === 'user') return;
    FENCE_RE.lastIndex = 0;
    let match: RegExpExecArray | null;
    while ((match = FENCE_RE.exec(msg.content)) !== null) {
      const lang = (match[1] || 'text').toLowerCase();
      const code = match[2].replace(/\n$/, '');
      if (code.trim().length === 0) continue;
      artifacts.push({
        id: `art-${idx}-${seq}`,
        title: `Artifact #${seq} (${lang})`,
        language: lang,
        content: code,
        sourceIndex: idx,
      });
      seq += 1;
    }
  });
  return artifacts;
}

function renderInlineMarkdown(text: string): React.ReactNode[] {
  const tokens: React.ReactNode[] = [];
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let k = 0;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIdx) {
      tokens.push(text.slice(lastIdx, match.index));
    }
    const seg = match[0];
    if (seg.startsWith('`') && seg.endsWith('`')) {
      tokens.push(
        <code
          key={k++}
          className="rounded bg-slate-800/90 px-1.5 py-0.5 font-mono text-[12px] text-emerald-200"
        >
          {seg.slice(1, -1)}
        </code>,
      );
    } else if (seg.startsWith('**') && seg.endsWith('**')) {
      tokens.push(
        <strong key={k++} className="font-semibold text-white">
          {seg.slice(2, -2)}
        </strong>,
      );
    } else if (seg.startsWith('*') && seg.endsWith('*')) {
      tokens.push(
        <em key={k++} className="italic text-slate-200">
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
    return <span className="text-slate-500">{line}</span>;
  }
  const parts: React.ReactNode[] = [];
  let last = 0;
  let m: RegExpExecArray | null;
  let key = 0;
  KEYWORD_RE.lastIndex = 0;
  while ((m = KEYWORD_RE.exec(line)) !== null) {
    if (m.index > last) parts.push(line.slice(last, m.index));
    parts.push(
      <span key={key++} className="text-sky-300">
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
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // clipboard unavailable
    }
  };

  return (
    <div className="my-2 overflow-hidden rounded-lg border border-slate-700/80 bg-slate-950">
      <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900/90 px-3 py-1.5 font-mono text-[10px] text-slate-400">
        <span className="uppercase">{language || 'text'}</span>
        <div className="flex items-center gap-1.5">
          {onOpenArtifact && (
            <button
              type="button"
              onClick={() =>
                onOpenArtifact({
                  id: `inline-${Date.now()}`,
                  title: `Code Snippet (${language || 'text'})`,
                  language: language || 'text',
                  content: code,
                  sourceIndex: -1,
                })
              }
              className="inline-flex items-center gap-1 rounded border border-slate-700 px-1.5 py-0.5 text-emerald-300 hover:border-emerald-500/50"
            >
              <FileCode2 className="h-3 w-3" />
              Artifact
            </button>
          )}
          <button
            type="button"
            onClick={() => void handleCopy()}
            className="inline-flex items-center gap-1 rounded border border-slate-700 px-1.5 py-0.5 text-slate-300 hover:border-slate-500"
          >
            {copied ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
            {copied ? 'Copied' : 'Copy'}
          </button>
        </div>
      </div>
      <pre className="overflow-x-auto p-3 font-mono text-xs leading-relaxed text-slate-200">
        {code.split('\n').map((line, i) => (
          <div key={i}>{highlightLine(line)}</div>
        ))}
      </pre>
    </div>
  );
}

function renderProseBlock(text: string, blockKey: number): React.ReactNode {
  const lines = text.split('\n');
  const elements: React.ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i += 1;
      continue;
    }
    if (line.startsWith('### ')) {
      elements.push(
        <h4 key={`${blockKey}-${i}`} className="mt-2 text-xs font-semibold uppercase tracking-wide text-emerald-300">
          {renderInlineMarkdown(line.slice(4))}
        </h4>,
      );
      i += 1;
      continue;
    }
    if (line.startsWith('## ')) {
      elements.push(
        <h3 key={`${blockKey}-${i}`} className="mt-2 text-sm font-semibold text-white">
          {renderInlineMarkdown(line.slice(3))}
        </h3>,
      );
      i += 1;
      continue;
    }
    if (line.startsWith('# ')) {
      elements.push(
        <h2 key={`${blockKey}-${i}`} className="mt-2 text-base font-bold text-white">
          {renderInlineMarkdown(line.slice(2))}
        </h2>,
      );
      i += 1;
      continue;
    }
    if (line.startsWith('> ')) {
      elements.push(
        <blockquote
          key={`${blockKey}-${i}`}
          className="my-1.5 border-l-2 border-emerald-500/60 pl-3 text-xs italic text-slate-300"
        >
          {renderInlineMarkdown(line.slice(2))}
        </blockquote>,
      );
      i += 1;
      continue;
    }
    // Pipe table detection
    if (line.includes('|') && i + 1 < lines.length && /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])) {
      const parseCells = (row: string) =>
        row
          .trim()
          .replace(/^\|/, '')
          .replace(/\|$/, '')
          .split('|')
          .map((c) => c.trim());
      const headers = parseCells(line);
      const rows: string[][] = [];
      i += 2;
      while (i < lines.length && lines[i].includes('|') && lines[i].trim()) {
        rows.push(parseCells(lines[i]));
        i += 1;
      }
      elements.push(
        <div key={`${blockKey}-tbl-${i}`} className="my-2 overflow-x-auto rounded-lg border border-slate-800">
          <table className="w-full border-collapse text-left text-xs">
            <thead className="bg-slate-900/90 font-mono text-[11px] text-slate-300">
              <tr>
                {headers.map((h, hi) => (
                  <th key={hi} className="border-b border-slate-800 px-2.5 py-1.5">
                    {renderInlineMarkdown(h)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri} className="border-b border-slate-800/60 last:border-0">
                  {r.map((c, ci) => (
                    <td key={ci} className="px-2.5 py-1.5 text-slate-200">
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
    // Bullet list
    if (/^\s*[-*]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*]\s+/, ''));
        i += 1;
      }
      elements.push(
        <ul key={`${blockKey}-ul-${i}`} className="my-1.5 list-disc space-y-1 pl-5 text-sm">
          {items.map((item, li) => (
            <li key={li}>{renderInlineMarkdown(item)}</li>
          ))}
        </ul>,
      );
      continue;
    }
    // Numbered list
    if (/^\s*\d+\.\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ''));
        i += 1;
      }
      elements.push(
        <ol key={`${blockKey}-ol-${i}`} className="my-1.5 list-decimal space-y-1 pl-5 text-sm">
          {items.map((item, li) => (
            <li key={li}>{renderInlineMarkdown(item)}</li>
          ))}
        </ol>,
      );
      continue;
    }
    elements.push(
      <p key={`${blockKey}-${i}`} className="my-1 whitespace-pre-wrap break-words leading-relaxed">
        {renderInlineMarkdown(line)}
      </p>,
    );
    i += 1;
  }
  return <div key={blockKey}>{elements}</div>;
}

export function MarkdownMessage({
  content,
  onOpenArtifact,
}: {
  content: string;
  onOpenArtifact?: (artifact: WorkspaceArtifact) => void;
}) {
  const blocks: React.ReactNode[] = [];
  FENCE_RE.lastIndex = 0;
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = FENCE_RE.exec(content)) !== null) {
    if (match.index > lastIdx) {
      blocks.push(renderProseBlock(content.slice(lastIdx, match.index), key++));
    }
    blocks.push(
      <CodeBlock
        key={key++}
        language={match[1] || 'text'}
        code={match[2].replace(/\n$/, '')}
        onOpenArtifact={onOpenArtifact}
      />,
    );
    lastIdx = match.index + match[0].length;
  }
  if (lastIdx < content.length) {
    blocks.push(renderProseBlock(content.slice(lastIdx), key++));
  }
  return <div className="space-y-1">{blocks}</div>;
}
