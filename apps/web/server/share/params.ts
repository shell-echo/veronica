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

/**
 * Resolve visitor client IP for public share routes.
 * Only trusts proxy forwarding headers when `VERONICA_TRUST_PROXY_HEADERS === '1'`;
 * otherwise always returns `'unverified'` so callers cannot spoof audit logs or rate limits.
 */
export function resolveShareClientIp(
  request: Request,
  env: Record<string, string | undefined> = process.env,
): string {
  if (env.VERONICA_TRUST_PROXY_HEADERS !== '1') {
    return 'unverified';
  }
  const xff = request.headers.get('x-forwarded-for');
  if (xff) return xff.split(',')[0].trim() || 'unverified';
  return request.headers.get('x-real-ip')?.trim() || 'unverified';
}

export type ShareItemRouteMatch =
  | { kind: 'descriptor'; itemId: string }
  | { kind: 'presentation-scene'; itemId: string }
  | { kind: 'sheets'; itemId: string; sheetIdx: string }
  | { kind: 'text-window'; itemId: string }
  | { kind: 'search'; itemId: string }
  | { kind: 'content'; itemId: string }
  | { kind: 'poster'; itemId: string }
  | { kind: 'pages'; itemId: string; pageNum: string };

const SAFE_ITEM_SEG_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/;

/**
 * Strict allowlist router for `/api/share/<token>/items/<item_id>/...` subpaths.
 * Explicitly allows `presentation-scene` and denies unlisted/unsafe subpaths fail-closed.
 */
export function resolveShareItemRoute(path: readonly string[]): ShareItemRouteMatch | null {
  if (path.length < 3 || path[0] !== 'items') return null;
  const itemId = path[1];
  const sub = path[2];
  if (!SAFE_ITEM_SEG_RE.test(itemId)) return null;

  if (path.length === 3) {
    if (sub === 'descriptor') return { kind: 'descriptor', itemId };
    if (sub === 'presentation-scene') return { kind: 'presentation-scene', itemId };
    if (sub === 'text-window') return { kind: 'text-window', itemId };
    if (sub === 'search') return { kind: 'search', itemId };
    if (sub === 'content') return { kind: 'content', itemId };
    if (sub === 'poster') return { kind: 'poster', itemId };
    return null;
  }
  if (path.length === 4) {
    if (sub === 'sheets' && /^\d+$/.test(path[3])) {
      return { kind: 'sheets', itemId, sheetIdx: path[3] };
    }
    if (sub === 'pages' && /^\d+$/.test(path[3])) {
      return { kind: 'pages', itemId, pageNum: path[3] };
    }
  }
  return null;
}
