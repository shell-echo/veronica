export type FilePreviewKind = 'code' | 'markdown' | 'html' | 'csv' | 'image' | 'svg' | 'pdf' | 'binary';

/** Matches Veronica backend MAX_FILE_WRITE_BYTES (44 KiB) for legacy single-request HTTP upload. */
export const MAX_EDITABLE_FILE_BYTES = 44 * 1024;
/** Matches Veronica backend MAX_CHUNKED_FILE_WRITE_BYTES (4 MiB) for transactional chunked preview edits. */
export const MAX_CHUNKED_EDITABLE_FILE_BYTES = 4 * 1024 * 1024;
/** Matches Veronica backend MAX_PREVIEW_FILE_READ_BYTES (1 MiB) for single-call preview read. */
export const MAX_BINARY_PREVIEW_BYTES = 1024 * 1024;

const RASTER_IMAGE_EXTS = new Set(['png', 'jpg', 'jpeg', 'webp', 'gif', 'avif', 'bmp', 'ico']);
const MARKDOWN_EXTS = new Set(['md', 'markdown', 'mdx']);
const HTML_EXTS = new Set(['html', 'htm']);
const CSV_EXTS = new Set(['csv', 'tsv']);

const EXT_TO_MONACO_LANG: Record<string, string> = {
  py: 'python',
  pyi: 'python',
  ts: 'typescript',
  mts: 'typescript',
  cts: 'typescript',
  tsx: 'typescript',
  js: 'javascript',
  mjs: 'javascript',
  cjs: 'javascript',
  jsx: 'javascript',
  json: 'json',
  jsonc: 'json',
  jsonl: 'json',
  md: 'markdown',
  markdown: 'markdown',
  mdx: 'markdown',
  html: 'html',
  htm: 'html',
  css: 'css',
  scss: 'scss',
  less: 'less',
  xml: 'xml',
  svg: 'xml',
  yaml: 'yaml',
  yml: 'yaml',
  toml: 'ini',
  ini: 'ini',
  cfg: 'ini',
  conf: 'ini',
  env: 'ini',
  sh: 'shell',
  bash: 'shell',
  zsh: 'shell',
  fish: 'shell',
  sql: 'sql',
  go: 'go',
  rs: 'rust',
  java: 'java',
  kt: 'kotlin',
  kts: 'kotlin',
  c: 'c',
  h: 'c',
  cpp: 'cpp',
  cc: 'cpp',
  cxx: 'cpp',
  hpp: 'cpp',
  cs: 'csharp',
  rb: 'ruby',
  php: 'php',
  swift: 'swift',
  lua: 'lua',
  r: 'r',
  dockerfile: 'dockerfile',
  graphql: 'graphql',
  gql: 'graphql',
  proto: 'protobuf',
  ps1: 'powershell',
  bat: 'bat',
  cmd: 'bat',
  csv: 'plaintext',
  tsv: 'plaintext',
  txt: 'plaintext',
  log: 'plaintext',
};

const MIME_BY_EXT: Record<string, string> = {
  png: 'image/png',
  jpg: 'image/jpeg',
  jpeg: 'image/jpeg',
  webp: 'image/webp',
  gif: 'image/gif',
  avif: 'image/avif',
  bmp: 'image/bmp',
  ico: 'image/x-icon',
  svg: 'image/svg+xml',
  pdf: 'application/pdf',
};

export function getFileBasename(filePath: string): string {
  const clean = (filePath || '').replace(/\/+$/, '');
  const idx = clean.lastIndexOf('/');
  return idx >= 0 ? clean.slice(idx + 1) : clean;
}

export function getFileExtension(filePath: string): string {
  const base = getFileBasename(filePath);
  if (!base) return '';
  const dot = base.lastIndexOf('.');
  if (dot <= 0 || dot === base.length - 1) return '';
  return base.slice(dot + 1).toLowerCase();
}

export function detectFilePreviewKind(filePath: string, isText: boolean): FilePreviewKind {
  const ext = getFileExtension(filePath);
  if (RASTER_IMAGE_EXTS.has(ext)) return 'image';
  if (ext === 'svg') return 'svg';
  if (ext === 'pdf') return 'pdf';
  if (!isText) return 'binary';
  if (MARKDOWN_EXTS.has(ext)) return 'markdown';
  if (HTML_EXTS.has(ext)) return 'html';
  if (CSV_EXTS.has(ext)) return 'csv';
  return 'code';
}

export function shouldRequestLargePreview(filePath: string): boolean {
  const ext = getFileExtension(filePath);
  return RASTER_IMAGE_EXTS.has(ext) || ext === 'svg' || ext === 'pdf';
}

export function detectMonacoLanguage(filePath: string): string {
  const base = getFileBasename(filePath).toLowerCase();
  if (base === 'dockerfile' || base.startsWith('dockerfile.')) return 'dockerfile';
  if (base === 'makefile' || base === 'gnumakefile') return 'shell';
  if (base === '.env' || base.startsWith('.env.')) return 'ini';
  if (base === '.gitignore' || base === '.dockerignore') return 'plaintext';
  const ext = getFileExtension(filePath);
  return (ext && EXT_TO_MONACO_LANG[ext]) || 'plaintext';
}

export function getPreviewMimeType(filePath: string): string {
  const ext = getFileExtension(filePath);
  return (ext && MIME_BY_EXT[ext]) || 'application/octet-stream';
}

export interface CsvPreviewData {
  headers: string[];
  rows: string[][];
  totalRows: number;
  truncatedRows: boolean;
}

/**
 * RFC-4180 compliant CSV/TSV parser for safe in-browser tabular preview.
 * Handles quoted fields, escaped quotes (""), embedded delimiters/newlines, and CRLF.
 */
export function parseCsvPreview(
  rawText: string,
  delimiter: ',' | '\t' = ',',
  maxRows = 500,
): CsvPreviewData {
  const text = rawText.startsWith('\uFEFF') ? rawText.slice(1) : rawText;
  if (!text.trim()) {
    return { headers: [], rows: [], totalRows: 0, truncatedRows: false };
  }

  const records: string[][] = [];
  let row: string[] = [];
  let field = '';
  let inQuotes = false;

  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
      continue;
    }

    if (ch === '"' && field.length === 0) {
      inQuotes = true;
    } else if (ch === delimiter) {
      row.push(field);
      field = '';
    } else if (ch === '\r') {
      if (text[i + 1] === '\n') i += 1;
      row.push(field);
      records.push(row);
      row = [];
      field = '';
    } else if (ch === '\n') {
      row.push(field);
      records.push(row);
      row = [];
      field = '';
    } else {
      field += ch;
    }
  }

  if (field.length > 0 || row.length > 0) {
    row.push(field);
    records.push(row);
  }

  // Drop trailing blank lines
  while (records.length > 0 && records[records.length - 1].every((cell) => cell.trim() === '')) {
    records.pop();
  }

  if (records.length === 0) {
    return { headers: [], rows: [], totalRows: 0, truncatedRows: false };
  }

  const colCount = records.reduce((max, r) => Math.max(max, r.length), 0);
  const pad = (r: string[]) => (r.length < colCount ? [...r, ...Array(colCount - r.length).fill('')] : r);

  const headers = pad(records[0]);
  const body = records.slice(1).map(pad);
  const truncatedRows = body.length > maxRows;
  return {
    headers,
    rows: truncatedRows ? body.slice(0, maxRows) : body,
    totalRows: body.length,
    truncatedRows,
  };
}

export function utf8ByteLength(text: string): number {
  return new TextEncoder().encode(text).length;
}

export function utf8ToBase64(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let bin = '';
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    const slice = bytes.subarray(i, Math.min(i + chunkSize, bytes.length));
    bin += String.fromCharCode(...slice);
  }
  return btoa(bin);
}

export function base64ToUint8Array(b64: string): Uint8Array {
  const bin = atob(b64 || '');
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i += 1) {
    bytes[i] = bin.charCodeAt(i);
  }
  return bytes;
}

export function canDownloadPreview(file: { truncated: boolean } | null): boolean {
  return file?.truncated === false;
}

const STATIC_POLICY = "default-src 'none'; script-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'; style-src 'unsafe-inline'; img-src data:";

export function buildSandboxedPreviewDoc(content: string): string {
  const prefix = `<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="${STATIC_POLICY}">`;
  // A sandbox alone still permits navigation of the frame itself. Parse without a
  // browsing context so the source cannot load resources during sanitization.
  if (typeof document !== 'undefined') {
    const inert = document.implementation.createHTMLDocument('');
    inert.open();
    inert.write(prefix + content);
    inert.close();
    for (const node of inert.querySelectorAll('a, area, base, link, meta[http-equiv], animate, set')) {
      if (node.localName === 'a' || node.localName === 'area') {
        node.removeAttribute('href');
        node.removeAttributeNS('http://www.w3.org/1999/xlink', 'href');
        node.removeAttribute('ping');
      } else {
        node.remove();
      }
    }
    if (/^\s*<svg(?:\s|>)/i.test(content) && inert.body.childElementCount === 1) {
      content = inert.body.innerHTML;
    } else {
      content = inert.documentElement.outerHTML;
    }
  }
  if (/^\s*<svg(?:\s|>)/i.test(content) && /<\/svg>\s*$/i.test(content)) {
    return prefix + '<style>body{margin:0;display:grid;place-items:center;min-height:100vh}body>svg{max-width:100%;height:auto}</style>' + content;
  }
  return prefix + content.replace(/^\s*<!doctype html\s*>/i, '');
}

const INTERACTIVE_SANDBOX_POLICY =
  "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; frame-src 'none'; object-src 'none'; media-src 'none'; base-uri 'none'; form-action 'none'; worker-src 'none'";

const SAFE_STORAGE_SHIM =
  '<script>(function(){function makeStore(){var m=Object.create(null);return{get length(){return Object.keys(m).length;},key:function(i){var k=Object.keys(m);return i>=0&&i<k.length?k[i]:null;},getItem:function(k){k=String(k);return Object.prototype.hasOwnProperty.call(m,k)?m[k]:null;},setItem:function(k,v){m[String(k)]=String(v);},removeItem:function(k){delete m[String(k)];},clear:function(){m=Object.create(null);}};}["localStorage","sessionStorage"].forEach(function(n){try{var t=window[n];t.getItem("__v__");}catch(_e){try{Object.defineProperty(window,n,{value:makeStore(),configurable:true});}catch(_e2){}}});})();</script>';

/**
 * Build a self-contained HTML document for an opaque-origin `<iframe sandbox="allow-scripts">`
 * preview (NO `allow-same-origin`, zero network via `connect-src 'none'`, zero parent access).
 * Strips `<base>` / competing CSP meta tags and installs a memory fallback for Web Storage so
 * interactive apps & animated decks run smoothly without SecurityError.
 */
export function buildInteractiveSandboxedHtmlDoc(content: string): string {
  const withoutDoctype = (content || '').replace(/^\s*<!doctype html\s*>/i, '');
  const stripped = withoutDoctype
    .replace(/<base\b[^>]*>/gi, '')
    .replace(/<meta\b[^>]*http-equiv\s*=\s*["']?content-security-policy["']?[^>]*>/gi, '');
  const guardHead =
    `<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="${INTERACTIVE_SANDBOX_POLICY}">` +
    SAFE_STORAGE_SHIM;
  if (/<head\b[^>]*>/i.test(stripped)) {
    return '<!doctype html>' + stripped.replace(/<head\b[^>]*>/i, (m) => m + guardHead);
  }
  if (/<html\b[^>]*>/i.test(stripped)) {
    return '<!doctype html>' + stripped.replace(/<html\b[^>]*>/i, (m) => m + `<head>${guardHead}</head>`);
  }
  return `<!doctype html><html><head>${guardHead}</head><body>${stripped}</body></html>`;
}
