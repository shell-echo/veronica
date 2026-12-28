/**
 * Safe CSV export utilities (P2-09 Web).
 *
 * Neutralizes spreadsheet formula injection (`=`, `+`, `-`, `@`) and leading
 * ASCII control characters (`\x00-\x1f`, `\x7f`, including `\t`, `\r`, `\n`)
 * across both headers and data cells while preserving valid negative numbers
 * (e.g. `-42`, `-3.14`, `-0.5`).
 */

const SAFE_NEGATIVE_NUMBER_RE = /^-(?:0|[1-9]\d*)(?:\.\d+)?$/;
const LEADING_CONTROL_CHAR_RE = /^[\u0000-\u001f\u007f]/;
const FORMULA_PREFIX_AFTER_WS_RE = /^[\s\u0000-\u001f\u007f]*[=+\-@]/;

export function neutralizeCsvValue(raw: string): string {
  const s = String(raw ?? '');
  if (!s) return '';
  if (SAFE_NEGATIVE_NUMBER_RE.test(s)) {
    return s;
  }
  if (LEADING_CONTROL_CHAR_RE.test(s) || FORMULA_PREFIX_AFTER_WS_RE.test(s)) {
    return `'${s}`;
  }
  return s;
}

export function escapeCsvCell(raw: string): string {
  const safe = neutralizeCsvValue(raw);
  if (/[",\n\r]/.test(safe)) {
    return `"${safe.replace(/"/g, '""')}"`;
  }
  return safe;
}

export function buildSafeCsvContent(headers: readonly string[], rows: ReadonlyArray<readonly string[]>): string {
  const lines: string[] = [headers.map(escapeCsvCell).join(',')];
  for (const row of rows) {
    lines.push(row.map(escapeCsvCell).join(','));
  }
  return lines.join('\n');
}
