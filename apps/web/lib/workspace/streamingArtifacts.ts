/**
 * Domain-neutral real-time parser for in-flight fenced code/markup/structured blocks.
 *
 * Extracts ANY opening code fence (`html`, `svg`, `tsx`, `ts`, `js`, `css`, `py`, `json`, `md`,
 * plus plugin-registered structured languages) BEFORE the closing fence arrives so the right
 * sidebar can render live writing progress, line counts, active symbols, and zero-script live
 * HTML/SVG previews while keeping the conversation thread clean.
 */

export interface StreamingCodeArtifact {
  id: string;
  index: number;
  language: string;
  title: string;
  content: string;
  lineCount: number;
  charCount: number;
  latestSymbol: string | null;
  fenceClosed: boolean;
  isStreaming: boolean;
  isTruncated: boolean;
  isStructuredPluginLanguage: boolean;
  startOffset: number;
  endOffset: number;
}

export interface ParseStreamingCodeArtifactsOptions {
  isStreaming?: boolean;
  /** Marks trailing unclosed fences as truncated drafts when `isStreaming` is false. */
  isTruncated?: boolean;
  idPrefix?: string;
  structuredLanguages?: ReadonlySet<string>;
  /** Skip empty completed fences (default: true). Active streaming fences are kept immediately upon open. */
  omitEmptyClosed?: boolean;
}

const IGNORED_INTERNAL_LANGUAGES = new Set(['veronica-followup']);
const INLINE_RICH_LANGUAGES = new Set(['mermaid', 'math', 'latex']);
const PREVIEWABLE_HTML_SVG_LANGUAGES = new Set(['html', 'htm', 'svg']);

const OPEN_FENCE_RE = /^ {0,3}(`{3,}|~{3,})([^\n]*)$/;

function isClosingFenceLine(line: string, fenceChar: string, fenceLen: number): boolean {
  const m = /^ {0,3}(`{3,}|~{3,})[ \t]*$/.exec(line);
  if (!m) return false;
  const marker = m[1];
  return marker[0] === fenceChar && marker.length >= fenceLen;
}

function parseFenceInfo(rawInfo: string): { language: string; titleHint: string | null } {
  const trimmed = rawInfo.trim();
  if (!trimmed) {
    return { language: 'text', titleHint: null };
  }
  const tokens = trimmed.split(/\s+/);
  const rawLang = tokens[0].toLowerCase();
  const language = /^[a-z0-9._+-]+$/.test(rawLang) ? rawLang : 'text';
  const metaRest = trimmed.slice(tokens[0].length).trim();
  let titleHint: string | null = null;
  if (metaRest) {
    const kvMatch = /(?:title|file|filename|path)\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s]+))/i.exec(metaRest);
    const candidate = kvMatch?.[1] || kvMatch?.[2] || kvMatch?.[3] || '';
    if (candidate.trim()) {
      titleHint = candidate.trim().slice(0, 64);
    } else if (/^[A-Za-z0-9._/-]+\.[A-Za-z0-9]{1,8}$/.test(metaRest)) {
      titleHint = metaRest.slice(0, 64);
    }
  }
  return { language, titleHint };
}

function cleanSnippetText(raw: string, maxLen = 48): string {
  const normalized = raw.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
  if (!normalized) return '';
  return normalized.length > maxLen ? `${normalized.slice(0, maxLen - 1)}…` : normalized;
}

export function extractArtifactTitle(
  language: string,
  content: string,
  index: number,
  titleHint?: string | null,
): string {
  if (titleHint && titleHint.trim()) {
    return titleHint.trim().slice(0, 64);
  }
  const lang = (language || 'text').toLowerCase();
  const sample = content.slice(0, 4000);

  if (lang === 'html' || lang === 'htm') {
    const titleTag = /<title[^>]*>([\s\S]*?)<\/title>/i.exec(sample);
    if (titleTag) {
      const clean = cleanSnippetText(titleTag[1]);
      if (clean) return clean;
    }
    const h1Tag = /<h1[^>]*>([\s\S]*?)<\/h1>/i.exec(sample);
    if (h1Tag) {
      const clean = cleanSnippetText(h1Tag[1]);
      if (clean) return clean;
    }
  } else if (lang === 'svg') {
    const titleTag = /<title[^>]*>([\s\S]*?)<\/title>/i.exec(sample);
    if (titleTag) {
      const clean = cleanSnippetText(titleTag[1]);
      if (clean) return clean;
    }
    const aria = /aria-label\s*=\s*["']([^"']+)["']/i.exec(sample);
    if (aria) {
      const clean = cleanSnippetText(aria[1]);
      if (clean) return clean;
    }
  } else if (lang === 'md' || lang === 'markdown') {
    const heading = /^\s*#{1,3}\s+(.+)$/m.exec(sample);
    if (heading) {
      const clean = cleanSnippetText(heading[1]);
      if (clean) return clean;
    }
  } else if (lang === 'ts' || lang === 'tsx' || lang === 'typescript' || lang === 'js' || lang === 'jsx' || lang === 'javascript') {
    const decl =
      /(?:export\s+(?:default\s+)?)?(?:async\s+)?(?:function|class|interface|type)\s+([A-Za-z_$][A-Za-z0-9_$]*)/.exec(
        sample,
      ) ||
      /(?:export\s+)?const\s+([A-Z][A-Za-z0-9_$]*)\s*=/.exec(sample);
    if (decl?.[1]) {
      return `${decl[1]}.${lang === 'typescript' ? 'ts' : lang === 'javascript' ? 'js' : lang}`;
    }
  } else if (lang === 'py' || lang === 'python') {
    const decl = /^\s*(?:async\s+def|def|class)\s+([A-Za-z_][A-Za-z0-9_]*)/m.exec(sample);
    if (decl?.[1]) {
      return `${decl[1]}.py`;
    }
  } else if (lang === 'json' || lang === 'jsonl') {
    const named = /"(?:title|name)"\s*:\s*"([^"]{2,48})"/.exec(sample);
    if (named?.[1]) {
      const clean = cleanSnippetText(named[1]);
      if (clean) return clean;
    }
  }

  return `Snippet #${index + 1} (${lang})`;
}

export function extractLatestActiveSymbol(language: string, content: string): string | null {
  if (!content.trim()) return null;
  const lang = (language || 'text').toLowerCase();
  const lines = content.split(/\r?\n/);
  const scanStart = Math.max(0, lines.length - 140);

  for (let i = lines.length - 1; i >= scanStart; i -= 1) {
    const raw = lines[i].trim();
    if (!raw) continue;

    if (lang === 'html' || lang === 'htm') {
      const heading = /<(h[1-4])[^>]*>([^<]{2,64})<\/\1>/i.exec(raw);
      if (heading) {
        const clean = cleanSnippetText(heading[2], 44);
        if (clean) return `<${heading[1].toLowerCase()}> ${clean}`;
      }
      const section = /<(section|header|main|article|nav|footer|style|svg|table|form)(?:\s+[^>]*(?:id|class)\s*=\s*["']([^"']{1,36})["'])?/i.exec(raw);
      if (section) {
        return section[2]
          ? `<${section[1].toLowerCase()} .${section[2].split(/\s+/)[0]}>`
          : `<${section[1].toLowerCase()}>`;
      }
      continue;
    }

    if (lang === 'svg') {
      const txt = /<text[^>]*>([^<]{1,48})<\/text>/i.exec(raw);
      if (txt) {
        const clean = cleanSnippetText(txt[1], 44);
        if (clean) return `<text> ${clean}`;
      }
      const el = /<(g|defs|linearGradient|radialGradient|symbol|rect|circle|path|polygon)(?:\s+[^>]*id\s*=\s*["']([^"']{1,32})["'])?/i.exec(raw);
      if (el) {
        return el[2] ? `<${el[1]} #${el[2]}>` : `<${el[1]}>`;
      }
      continue;
    }

    if (lang === 'md' || lang === 'markdown') {
      const hd = /^(#{1,4})\s+(.+)$/.exec(raw);
      if (hd) {
        const clean = cleanSnippetText(hd[2], 44);
        if (clean) return `${hd[1]} ${clean}`;
      }
      continue;
    }

    if (lang === 'css' || lang === 'scss' || lang === 'less') {
      const rule = /^(@(?:keyframes|media|layer)\s+[^{]+|[.#]?[A-Za-z0-9_-][^{]{0,44})\s*\{/.exec(raw);
      if (rule?.[1]) {
        const sym = cleanSnippetText(rule[1], 44);
        if (sym && !/^(?:from|to|\d+(?:\.\d+)?%)$/i.test(sym)) {
          return sym;
        }
      }
      continue;
    }

    if (lang === 'py' || lang === 'python') {
      const fn = /^(async\s+def|def|class)\s+([A-Za-z_][A-Za-z0-9_]*)/.exec(raw);
      if (fn) {
        return `${fn[1]} ${fn[2]}`;
      }
      continue;
    }

    if (lang === 'ts' || lang === 'tsx' || lang === 'typescript' || lang === 'js' || lang === 'jsx' || lang === 'javascript') {
      const fn =
        /^(?:export\s+(?:default\s+)?)?(?:async\s+)?(function|class|interface|type)\s+([A-Za-z_$][A-Za-z0-9_$]*)/.exec(
          raw,
        ) || /^(?:export\s+)?(const|let)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*(?:async\s*)?(?:\(|[A-Za-z_$]|function)/.exec(raw);
      if (fn) {
        return `${fn[1]} ${fn[2]}`;
      }
      continue;
    }

    if (lang === 'json' || lang === 'jsonl' || raw.startsWith('{')) {
      if (raw.startsWith('{') && raw.endsWith('}')) {
        try {
          const parsed = JSON.parse(raw) as Record<string, unknown>;
          if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
            const op = typeof parsed.op === 'string' ? parsed.op : '';
            const dynamicIdEntry = Object.entries(parsed).find(
              ([k, v]) =>
                typeof v === 'string' &&
                v.trim() &&
                (k === 'id' || (k.endsWith('Id') && k.length > 2) || (k.endsWith('_id') && k.length > 3)),
            );
            const label =
              (typeof parsed.type === 'string' && parsed.type) ||
              (typeof parsed.title === 'string' && parsed.title) ||
              (dynamicIdEntry ? String(dynamicIdEntry[1]) : '') ||
              '';
            if (op || label) {
              return cleanSnippetText([op, label].filter(Boolean).join(' · '), 44);
            }
          }
        } catch {
          // ignore partial/non-JSON line
        }
      }
      const keyMatch = /^"([A-Za-z0-9_.-]{1,32})"\s*:/.exec(raw);
      if (keyMatch) {
        return `"${keyMatch[1]}"`;
      }
      continue;
    }

    const genericFn = /^(?:pub\s+)?(?:async\s+)?(?:func|fn|def|class|struct|interface)\s+([A-Za-z_][A-Za-z0-9_]*)/.exec(raw);
    if (genericFn) {
      return cleanSnippetText(genericFn[0], 44);
    }
  }

  return null;
}

export function countLines(content: string): number {
  if (!content) return 0;
  return content.split(/\r?\n/).length;
}

export function formatCompactCharCount(chars: number): string {
  if (!Number.isFinite(chars) || chars <= 0) return '0 B';
  if (chars < 1000) return `${chars} chars`;
  return `${(chars / 1000).toFixed(1)}k`;
}

export function parseStreamingCodeArtifacts(
  text: string,
  options: ParseStreamingCodeArtifactsOptions = {},
): StreamingCodeArtifact[] {
  if (!text) return [];
  const isStreaming = Boolean(options.isStreaming);
  const omitEmptyClosed = options.omitEmptyClosed !== false;
  const idPrefix = options.idPrefix || 'stream-art';
  const structuredSet = new Set(
    Array.from(options.structuredLanguages ?? [])
      .map((l) => l.trim().toLowerCase())
      .filter(Boolean),
  );

  const artifacts: StreamingCodeArtifact[] = [];
  const lineStarts: number[] = [];
  const rawLines: string[] = [];

  let cursor = 0;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (ch === '\n' || ch === '\r') {
      lineStarts.push(cursor);
      rawLines.push(text.slice(cursor, i));
      if (ch === '\r' && text[i + 1] === '\n') {
        i += 1;
      }
      cursor = i + 1;
    }
  }
  if (cursor <= text.length) {
    lineStarts.push(cursor);
    rawLines.push(text.slice(cursor));
  }

  let openFence: {
    fenceChar: string;
    fenceLen: number;
    language: string;
    titleHint: string | null;
    startOffset: number;
    bodyLines: string[];
  } | null = null;

  const pushArtifact = (
    fence: NonNullable<typeof openFence>,
    closed: boolean,
    endOffset: number,
  ) => {
    if (IGNORED_INTERNAL_LANGUAGES.has(fence.language)) return;
    // Drop a trailing empty element caused only by a terminating newline before closing fence
    const content = fence.bodyLines.join('\n').replace(/\r?\n$/, '');
    if (closed && omitEmptyClosed && content.trim().length === 0) return;

    const index = artifacts.length;
    const seq = index + 1;
    const artifactIsStreaming = !closed && isStreaming;
    const artifactIsTruncated = !closed && !isStreaming && (options.isTruncated ?? true);
    const title = extractArtifactTitle(fence.language, content, index, fence.titleHint);

    artifacts.push({
      id: `${idPrefix}-${seq}`,
      index,
      language: fence.language,
      title,
      content,
      lineCount: countLines(content),
      charCount: content.length,
      latestSymbol: extractLatestActiveSymbol(fence.language, content),
      fenceClosed: closed,
      isStreaming: artifactIsStreaming,
      isTruncated: artifactIsTruncated,
      isStructuredPluginLanguage: structuredSet.has(fence.language),
      startOffset: fence.startOffset,
      endOffset,
    });
  };

  for (let i = 0; i < rawLines.length; i += 1) {
    const line = rawLines[i];
    const lineStart = lineStarts[i];
    const lineEnd = i + 1 < lineStarts.length ? lineStarts[i + 1] : text.length;

    if (openFence) {
      if (isClosingFenceLine(line, openFence.fenceChar, openFence.fenceLen)) {
        pushArtifact(openFence, true, lineEnd);
        openFence = null;
      } else {
        openFence.bodyLines.push(line);
      }
      continue;
    }

    const openMatch = OPEN_FENCE_RE.exec(line);
    if (openMatch) {
      const marker = openMatch[1];
      const info = openMatch[2];
      // Per CommonMark, backtick fence info strings may not contain backticks
      if (marker[0] === '`' && info.includes('`')) {
        continue;
      }
      // Wait for at least the newline after an opening fence line while streaming so partial
      // info strings like "```ht" don't misclassify language as "ht" before "html\n" arrives
      const isLastLineWithoutNewline = i === rawLines.length - 1 && !/\r?\n$/.test(text);
      if (isStreaming && isLastLineWithoutNewline) {
        continue;
      }
      const { language, titleHint } = parseFenceInfo(info);
      openFence = {
        fenceChar: marker[0],
        fenceLen: marker.length,
        language,
        titleHint,
        startOffset: lineStart,
        bodyLines: [],
      };
    }
  }

  if (openFence) {
    pushArtifact(openFence, false, text.length);
  }

  return artifacts;
}

export function isPreviewableHtmlOrSvgLanguage(language: string): boolean {
  return PREVIEWABLE_HTML_SVG_LANGUAGES.has((language || '').trim().toLowerCase());
}

export function isInlineRichLanguage(language: string): boolean {
  return INLINE_RICH_LANGUAGES.has((language || '').trim().toLowerCase());
}

/**
 * Decide whether a code fence in a chat message should collapse into a compact live build
 * progress card routed to the right sidebar (keeping chat readable while the sidebar acts
 * as the live stage).
 */
export function shouldCollapseCodeBlockToCard(
  artifact: Pick<StreamingCodeArtifact, 'language' | 'lineCount' | 'charCount' | 'isStreaming' | 'isTruncated' | 'fenceClosed'>,
  options: { minLinesWhenClosed?: number; minCharsWhenClosed?: number } = {},
): boolean {
  const lang = (artifact.language || 'text').trim().toLowerCase();
  if (IGNORED_INTERNAL_LANGUAGES.has(lang)) return false;

  // Actively streaming open fences always show the live progress card in chat
  if (artifact.isStreaming && !artifact.fenceClosed) {
    return true;
  }

  // Completed mermaid/math render inline as rich diagrams/equations
  if (INLINE_RICH_LANGUAGES.has(lang) && artifact.fenceClosed) {
    return false;
  }

  // Truncated unclosed drafts with content collapse to a clear draft card linked to the sidebar
  if (artifact.isTruncated && artifact.charCount > 0) {
    return true;
  }

  if (PREVIEWABLE_HTML_SVG_LANGUAGES.has(lang)) {
    return artifact.lineCount >= 8 || artifact.charCount >= 320;
  }

  const minLines = options.minLinesWhenClosed ?? 18;
  const minChars = options.minCharsWhenClosed ?? 900;
  return artifact.lineCount >= minLines || artifact.charCount >= minChars;
}

/**
 * Defensively prepare partial or complete HTML/SVG markup for zero-script sandboxed preview.
 * Strips `<script>` blocks and inline `on*` event attributes as defense-in-depth alongside
 * `<iframe sandbox="" referrerPolicy="no-referrer">` and CSP `script-src 'none'`, and closes
 * dangling `<svg>` root tags during live streaming so progressive vector shapes render smoothly.
 */
export function buildLivePreviewHtmlDocument(language: string, content: string): string {
  const lang = (language || '').trim().toLowerCase();
  let safe = (content || '')
    .replace(/<script\b[^>]*>[\s\S]*?(?:<\/script>|$)/gi, '')
    .replace(/\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '')
    .replace(/javascript\s*:/gi, 'blocked:');

  if (lang === 'svg' || /^\s*<svg(?:\s|>)/i.test(safe)) {
    const trimmed = safe.trim();
    if (/^<svg(?:\s|>)/i.test(trimmed) && !/<\/svg>\s*$/i.test(trimmed)) {
      // Strip a half-typed trailing open tag like `<rect x="10` before appending `</svg>`
      const withoutHalfTag = trimmed.replace(/<[^>]*$/, '');
      safe = `${withoutHalfTag}\n</svg>`;
    }
  }

  return safe;
}
