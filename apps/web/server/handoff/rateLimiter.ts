import { createHash } from 'node:crypto';
import { resolveShareClientIp } from '../share/params.ts';
import { ShareRateLimiter } from '../share/rateLimiter.ts';

export const HANDOFF_TOKEN_RE = /^vhnd_[A-Za-z0-9_-]{32,96}$/;
export const HANDOFF_MEDIA_CAP_RE = /^vmcp_[A-Za-z0-9_-]{32,96}$/;
export const HANDOFF_MEDIA_FILENAME_RE = /^[0-9]{2}\.(?:png|jpg)$/;
export const ALLOWED_HANDOFF_MEDIA_MIMES = new Set(['image/png', 'image/jpeg']);

export const BASE_HANDOFF_JSON_HEADERS: Record<string, string> = {
  'Cache-Control': 'no-store, private',
  'X-Content-Type-Options': 'nosniff',
  'Cross-Origin-Resource-Policy': 'same-origin',
  'Referrer-Policy': 'no-referrer',
  'X-Robots-Tag': 'noindex, nofollow',
};

export const defaultHandoffRateLimiter = new ShareRateLimiter({
  windowMs: 60_000,
  visitorMaxRequests: 120,
  tokenMaxRequests: 360,
  visitorMaxUnlocks: 15,
  tokenMaxUnlocks: 40,
  processMaxRequests: 2400,
  processMaxUnlocks: 240,
  maxVisitorBuckets: 4000,
  maxTokenBuckets: 2000,
});

export function handoffTokenPrefix(secret: string): string {
  return createHash('sha256').update(secret, 'utf8').digest('hex').slice(0, 16);
}

export function handoffActorKey(request: Request): string {
  const ip = resolveShareClientIp(request, process.env);
  if (ip && ip !== 'unverified') return `ip:${ip}`;
  const ua = (request.headers.get('user-agent') || 'unknown').slice(0, 64);
  return `anon:${createHash('sha256').update(ua, 'utf8').digest('hex').slice(0, 16)}`;
}
