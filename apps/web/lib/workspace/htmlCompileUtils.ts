/**
 * Shared HTML compilation, UTF-8 byte accounting, dual-MIME clipboard copy,
 * and HTML-escaped standalone download helpers for creative Studio plugins.
 *
 * Security invariants:
 * - Always HTML-escapes document titles, language attributes, and text nodes.
 * - Zero third-party dependencies; runs identically in Node (`node --test`) and browsers.
 */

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
