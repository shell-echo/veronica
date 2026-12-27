/**
 * Safe parameter allowlist and unlock secret resolution for public share BFF routes (P1-13).
 */

import { createHmac } from 'node:crypto';

const SAFE_PAGE_FORMATS = new Set(['text', 'image', 'png']);
const SAFE_TEXT_WINDOW_MODES = new Set(['window', 'head', 'tail']);

export type SharePageQueryResult =
  | { ok: true; queryString: string }
  | { ok: false; status: 400; error: 'preview-page-format-invalid' | 'preview-page-variant-ambiguous' };

export function parseSafeSharePageQuery(searchParams: URLSearchParams): SharePageQueryResult {
  const rawThumb = (searchParams.get('thumb') ?? '').trim().toLowerCase();
  const rawFormat = (searchParams.get('format') ?? '').trim().toLowerCase();
  const thumbRequested = rawThumb === '1' || rawThumb === 'true' || rawThumb === 'yes';
  if (rawFormat && !SAFE_PAGE_FORMATS.has(rawFormat)) {
    return { ok: false, status: 400, error: 'preview-page-format-invalid' };
  }
  const textRequested = rawFormat === 'text';
  if (thumbRequested && textRequested) {
    return { ok: false, status: 400, error: 'preview-page-variant-ambiguous' };
  }
  if (textRequested) {
    return { ok: true, queryString: '?format=text' };
  }
  if (thumbRequested) {
    return { ok: true, queryString: '?thumb=1' };
  }
  return { ok: true, queryString: '' };
}

export function parseSafeShareContentQuery(searchParams: URLSearchParams): string {
  return searchParams.get('download') === '1' ? '?download=1' : '';
}

export function parseSafeShareTextWindowQuery(searchParams: URLSearchParams): {
  mode: string;
  offset: string;
  limit: string;
} {
  const rawMode = (searchParams.get('mode') ?? 'window').trim().toLowerCase();
  const rawOff = (searchParams.get('offset') ?? '0').trim();
  const rawLim = (searchParams.get('limit') ?? '65536').trim();
  return {
    mode: SAFE_TEXT_WINDOW_MODES.has(rawMode) ? rawMode : 'window',
    offset: /^\d+$/.test(rawOff) ? rawOff : '0',
    limit: /^\d+$/.test(rawLim) ? rawLim : '65536',
  };
}

export function resolveShareUnlockSecret(env: Record<string, string | undefined> = process.env): Buffer | null {
  const raw = env.STUDIO_SESSION_SECRET?.trim() || env.VERONICA_INTERSERVICE_SECRET?.trim();
  if (!raw || raw.length < 16) return null;
  return createHmac('sha256', Buffer.from('veronica-share-unlock-cookie-v1', 'utf8'))
    .update(Buffer.from(raw, 'utf8'))
    .digest();
}
