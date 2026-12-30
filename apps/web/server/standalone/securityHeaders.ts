import { buildStudioCspReportOnly } from '../../lib/security/csp.ts';

export interface SecurityHeaderOptions {
  isDev?: boolean;
  extraOrigins?: string[];
  env?: Record<string, string | undefined>;
}

export function isPublicHandoffPagePath(pathname: string): boolean {
  return pathname === '/p' || pathname.startsWith('/p/');
}

/**
 * Compute security headers matching `apps/web/next.config.ts` and `lib/security/csp.ts`.
 *
 * - All routes receive `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
 *   `Referrer-Policy`, and `Content-Security-Policy-Report-Only`.
 * - `/p` and `/p/*` (isolated public mobile media handoff pages) additionally enforce
 *   strict `Referrer-Policy: no-referrer`, `Cache-Control: no-store, private`,
 *   and `X-Robots-Tag: noindex, nofollow`.
 */
export function buildSecurityHeadersForPath(
  pathname: string,
  options?: SecurityHeaderOptions,
): Record<string, string> {
  const csp = buildStudioCspReportOnly({
    isDev: options?.isDev,
    extraOrigins: options?.extraOrigins,
    env: options?.env,
  });

  if (isPublicHandoffPagePath(pathname)) {
    return {
      'X-Content-Type-Options': 'nosniff',
      'X-Frame-Options': 'DENY',
      'Referrer-Policy': 'no-referrer',
      'Cache-Control': 'no-store, private',
      'X-Robots-Tag': 'noindex, nofollow',
      'Content-Security-Policy-Report-Only': csp,
    };
  }

  return {
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Content-Security-Policy-Report-Only': csp,
  };
}

/**
 * Attach baseline security headers onto a Web Fetch `Response` without buffering streaming bodies.
 *
 * Preserves stricter route-specific headers (such as `Referrer-Policy: no-referrer` on `/api/share/*`
 * or `Cache-Control` set by API/SSE handlers), while forcing strict `/p/*` headers unconditionally
 * and stripping `X-Powered-By`.
 */
export function applySecurityHeaders(
  response: Response,
  pathname: string,
  options?: SecurityHeaderOptions,
): Response {
  const headers = new Headers(response.headers);
  headers.delete('x-powered-by');

  const computed = buildSecurityHeadersForPath(pathname, options);
  const strictHandoff = isPublicHandoffPagePath(pathname);

  for (const [key, value] of Object.entries(computed)) {
    if (strictHandoff) {
      headers.set(key, value);
      continue;
    }
    const lower = key.toLowerCase();
    if (lower === 'referrer-policy' && headers.has('referrer-policy')) {
      continue;
    }
    if (lower === 'cache-control' && headers.has('cache-control')) {
      continue;
    }
    if (lower === 'content-security-policy-report-only' && headers.has(lower)) {
      continue;
    }
    headers.set(key, value);
  }

  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}
