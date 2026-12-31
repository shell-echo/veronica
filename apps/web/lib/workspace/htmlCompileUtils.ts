/**
 * Shared HTML compilation, Unicode/grapheme safety, UTF-8 byte accounting, dual-MIME clipboard copy,
 * and HTML-escaped standalone download helpers for creative Studio plugins (CAP-05).
 *
 * Security invariants:
 * - Always HTML-escapes document titles, language attributes, and text nodes.
 * - Never splits UTF-16 surrogate pairs, ZWJ emoji sequences, skin-tone modifiers,
 *   regional indicator flags, or combining diacritics.
 * - Zero third-party dependencies; runs identically in Node (`node --test`) and browsers.
 */

const GRAPHEME_SEGMENTER: Intl.Segmenter | null =
  typeof Intl !== 'undefined' && typeof Intl.Segmenter === 'function'
    ? new Intl.Segmenter('und', { granularity: 'grapheme' })
    : null;

/**
 * Check whether a JS string contains zero unpaired UTF-16 surrogates.
 * Valid surrogate pairs (such as Emoji or CJK Extension B ideographs) return `true`.
 */
export function isWellFormedUnicode(text: string): boolean {
  const s = text as string & { isWellFormed?: () => boolean };
  if (typeof s.isWellFormed === 'function') {
    return s.isWellFormed();
  }
  for (let i = 0; i < text.length; i += 1) {
    const code = text.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff) {
      const next = i + 1 < text.length ? text.charCodeAt(i + 1) : 0;
      if (next >= 0xdc00 && next <= 0xdfff) {
        i += 1;
      } else {
        return false;
      }
    } else if (code >= 0xdc00 && code <= 0xdfff) {
      return false;
    }
  }
  return true;
}

/**
 * Strip NUL bytes and repair any lone UTF-16 surrogates into U+FFFD without harming
 * valid surrogate pairs. Always yields `isWellFormedUnicode(out) === true`.
 */
export function toWellFormedUnicode(text: string): string {
  const noNul = text.replace(/\u0000/g, '');
  const s = noNul as string & { toWellFormed?: () => string };
  if (typeof s.toWellFormed === 'function') {
    return s.toWellFormed();
  }
  let out = '';
  for (let i = 0; i < noNul.length; i += 1) {
    const code = noNul.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff) {
      const next = i + 1 < noNul.length ? noNul.charCodeAt(i + 1) : 0;
      if (next >= 0xdc00 && next <= 0xdfff) {
        out += noNul[i] + noNul[i + 1];
        i += 1;
      } else {
        out += '\uFFFD';
      }
    } else if (code >= 0xdc00 && code <= 0xdfff) {
      out += '\uFFFD';
    } else {
      out += noNul[i];
    }
  }
  return out;
}

function isCombiningOrModifierCodePoint(cp: number): boolean {
  return (
    cp === 0x200d || // ZWJ
    cp === 0xfe0e || // text presentation selector
    cp === 0xfe0f || // emoji presentation selector
    cp === 0x20e3 || // combining enclosing keycap
    cp === 0x3099 || // combining katakana-hiragana voiced sound mark
    cp === 0x309a || // combining katakana-hiragana semi-voiced sound mark
    (cp >= 0x0300 && cp <= 0x036f) || // combining diacritics
    (cp >= 0x1ab0 && cp <= 0x1aff) ||
    (cp >= 0x1dc0 && cp <= 0x1dff) ||
    (cp >= 0x1f3fb && cp <= 0x1f3ff) || // Fitzpatrick skin tone modifiers
    (cp >= 0xe0100 && cp <= 0xe01ef) // Variation Selectors Supplement
  );
}

function isRegionalIndicator(cp: number): boolean {
  return cp >= 0x1f1e6 && cp <= 0x1f1ff;
}

/**
 * Split text into user-perceived grapheme clusters without splitting ZWJ emoji,
 * flags, skin-tone modifiers, variation selectors, or combining diacritics.
 */
export function splitGraphemes(text: string): string[] {
  const safe = toWellFormedUnicode(text);
  if (!safe) return [];
  if (GRAPHEME_SEGMENTER) {
    const out: string[] = [];
    for (const seg of GRAPHEME_SEGMENTER.segment(safe)) {
      out.push(seg.segment);
    }
    return out;
  }
  // Fallback grapheme grouper when Intl.Segmenter is unavailable
  const cps = Array.from(safe);
  const clusters: string[] = [];
  let i = 0;
  while (i < cps.length) {
    let cluster = cps[i];
    const firstCp = cps[i].codePointAt(0) ?? 0;
    i += 1;
    if (isRegionalIndicator(firstCp) && i < cps.length) {
      const nextCp = cps[i].codePointAt(0) ?? 0;
      if (isRegionalIndicator(nextCp)) {
        cluster += cps[i];
        i += 1;
      }
    }
    while (i < cps.length) {
      const nextCp = cps[i].codePointAt(0) ?? 0;
      if (nextCp === 0x200d && i + 1 < cps.length) {
        cluster += cps[i] + cps[i + 1];
        i += 2;
        continue;
      }
      if (isCombiningOrModifierCodePoint(nextCp)) {
        cluster += cps[i];
        i += 1;
        continue;
      }
      break;
    }
    clusters.push(cluster);
  }
  return clusters;
}

/**
 * Truncate text safely at grapheme cluster boundaries so `result.length <= maxCodeUnits`
 * and `isWellFormedUnicode(result) === true` always hold.
 */
export function safeTruncateGraphemes(
  text: string,
  maxCodeUnits: number,
  options: { ellipsis?: boolean } = {},
): string {
  const safe = toWellFormedUnicode(text);
  const cap = Math.max(0, Math.floor(maxCodeUnits));
  if (cap === 0 || !safe) return '';
  if (safe.length <= cap) return safe;

  const useEllipsis = options.ellipsis === true && cap >= 2;
  const budget = useEllipsis ? cap - 1 : cap;
  const graphemes = splitGraphemes(safe);
  let out = '';
  for (const g of graphemes) {
    if (out.length + g.length > budget) break;
    out += g;
  }
  return useEllipsis ? `${out}…` : out;
}

/** Alias preserving signature compatibility with `safeTruncateGraphemes`. */
export const safeTruncateText = safeTruncateGraphemes;

export function escHtml(text: string): string {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function escMultiline(text: string): string {
  return escHtml(text).replace(/\r?\n/g, '<br/>');
}

const UTF8_ENCODER = typeof TextEncoder !== 'undefined' ? new TextEncoder() : null;

export function utf8ByteLength(text: string): number {
  if (UTF8_ENCODER) {
    return UTF8_ENCODER.encode(text).length;
  }
  let bytes = 0;
  for (let i = 0; i < text.length; i += 1) {
    const code = text.charCodeAt(i);
    if (code <= 0x7f) {
      bytes += 1;
    } else if (code <= 0x7ff) {
      bytes += 2;
    } else if (code >= 0xd800 && code <= 0xdbff) {
      const next = i + 1 < text.length ? text.charCodeAt(i + 1) : 0;
      if (next >= 0xdc00 && next <= 0xdfff) {
        bytes += 4;
        i += 1;
      } else {
        // Unpaired lone high surrogate encodes as U+FFFD (3 UTF-8 bytes) without skipping next char
        bytes += 3;
      }
    } else {
      bytes += 3;
    }
  }
  return bytes;
}

const VOID_HTML_TAGS = new Set(['br', 'hr', 'img', 'input', 'meta', 'link', 'path', 'rect', 'circle', 'line', 'polygon', 'polyline', 'ellipse', 'animate', 'animatetransform', 'set']);

export function estimateHtmlMaxDepth(html: string): number {
  let depth = 0;
  let maxDepth = 0;
  const tagRe = /<\/?([a-zA-Z][a-zA-Z0-9:-]*)\b[^>]*?(\/?)>/g;
  let match: RegExpExecArray | null;
  while ((match = tagRe.exec(html)) !== null) {
    const full = match[0];
    const tag = match[1].toLowerCase();
    const selfClosing = match[2] === '/' || VOID_HTML_TAGS.has(tag);
    if (full.startsWith('</')) {
      depth = Math.max(0, depth - 1);
    } else if (!selfClosing) {
      depth += 1;
      if (depth > maxDepth) maxDepth = depth;
    }
  }
  return maxDepth;
}

export function sanitizeDownloadSlug(raw: string, fallback = 'document'): string {
  const cleaned = String(raw || '')
    .replace(/[^\w\u4e00-\u9fa5-]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 48);
  return cleaned || fallback;
}

export function buildSafeDownloadableHtmlDocument(options: {
  title: string;
  bodyHtml: string;
  lang?: string;
  maxWidthPx?: number;
  outerBg?: string;
  innerBg?: string;
}): string {
  const safeLang = /^[A-Za-z]{2,8}(?:-[A-Za-z0-9]{2,8})*$/.test(options.lang ?? '')
    ? (options.lang as string)
    : 'zh-CN';
  const safeTitle = escHtml(options.title || 'Document');
  const maxWidth =
    typeof options.maxWidthPx === 'number' && Number.isFinite(options.maxWidthPx)
      ? Math.max(320, Math.min(1920, Math.round(options.maxWidthPx)))
      : 677;
  const outerBg = /^#[0-9a-fA-F]{3,8}$/.test(options.outerBg ?? '') ? options.outerBg : '#f5f5f5';
  const innerBg = /^#[0-9a-fA-F]{3,8}$/.test(options.innerBg ?? '') ? options.innerBg : '#ffffff';
  return [
    '<!doctype html>',
    `<html lang="${safeLang}">`,
    '<head>',
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width,initial-scale=1">',
    `<title>${safeTitle}</title>`,
    '</head>',
    `<body style="margin:0;background:${outerBg};padding:16px 0;">`,
    `<div style="max-width:${maxWidth}px;margin:0 auto;background:${innerBg};">${options.bodyHtml}</div>`,
    '</body>',
    '</html>',
  ].join('');
}

export async function copyDualMimeHtmlToClipboard(html: string, plainText: string): Promise<boolean> {
  if (typeof navigator === 'undefined' || !navigator.clipboard) return false;
  try {
    if (typeof ClipboardItem !== 'undefined' && typeof navigator.clipboard.write === 'function') {
      await navigator.clipboard.write([
        new ClipboardItem({
          'text/html': new Blob([html], { type: 'text/html' }),
          'text/plain': new Blob([plainText], { type: 'text/plain' }),
        }),
      ]);
      return true;
    }
    if (typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(html);
      return true;
    }
    return false;
  } catch {
    return false;
  }
}

export async function copyPlainTextToClipboard(text: string): Promise<boolean> {
  if (typeof navigator === 'undefined' || !navigator.clipboard?.writeText) return false;
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

export function triggerTextFileDownload(filename: string, content: string, mimeType = 'text/html;charset=utf-8'): void {
  if (typeof document === 'undefined' || typeof URL === 'undefined') return;
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  try {
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
  } finally {
    URL.revokeObjectURL(url);
  }
}

export function triggerBinaryFileDownload(
  filename: string,
  data: Blob | Uint8Array,
  mimeType = 'application/octet-stream',
): void {
  if (typeof document === 'undefined' || typeof URL === 'undefined') return;
  const blob =
    data instanceof Blob
      ? data
      : new Blob(
          [
            data.buffer.slice(
              data.byteOffset,
              data.byteOffset + data.byteLength,
            ) as ArrayBuffer,
          ],
          { type: mimeType },
        );
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  // Defer revocation slightly so Safari/Chrome finish initiating large binary downloads cleanly
  if (typeof setTimeout === 'function') {
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  } else {
    URL.revokeObjectURL(url);
  }
}
