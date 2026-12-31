export function normalizeCspOrigin(raw: string): string | null {
  const trimmed = raw.trim();
  if (!trimmed || /[\s;,'"]/.test(trimmed)) return null;
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return null;
    if (parsed.username || parsed.password) return null;
    return parsed.origin;
  } catch {
    return null;
  }
}

/**
 * Normalize an exact origin-only URL (`scheme://host[:port]` with no path/query/hash/userinfo).
 */
export function normalizeStrictOrigin(raw: string | undefined | null): string {
  if (typeof raw !== 'string') return '';
  const trimmed = raw.trim();
  if (!trimmed || /[\s;,'"\u0000-\u001f\u007f]/.test(trimmed)) return '';
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return '';
    if (parsed.username || parsed.password) return '';
    if (parsed.pathname !== '/' || parsed.search || parsed.hash) return '';
    return parsed.origin;
  } catch {
    return '';
  }
}

/**
 * Resolve the configured isolated preview origin from environment variables.
 *
 * Precedence:
 * 1. `VERONICA_ISOLATED_PREVIEW_ORIGIN` (canonical runtime env var served via `/api/config`)
 * 2. `NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN` (legacy fallback)
 * 3. `NEXT_PUBLIC_PREVIEW_ORIGIN` (legacy backward-compatible fallback)
 */
export function resolveConfiguredIsolatedPreviewOrigin(
  env: Record<string, string | undefined> = process.env,
): string {
  const candidates = [
    env.VERONICA_ISOLATED_PREVIEW_ORIGIN,
    env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN,
    env.NEXT_PUBLIC_PREVIEW_ORIGIN,
  ];
  for (const candidate of candidates) {
    const normalized = normalizeStrictOrigin(candidate);
    if (normalized) return normalized;
  }
  return '';
}

function collectDefaultExtraOrigins(env: Record<string, string | undefined> = process.env): string[] {
  const rawList: string[] = [];
  const csv = env.STUDIO_CSP_EXTRA_ORIGINS ?? '';
  if (csv) {
    rawList.push(...csv.split(','));
  }
  if (env.VERONICA_OFFICE_PUBLIC_ORIGIN) {
    rawList.push(env.VERONICA_OFFICE_PUBLIC_ORIGIN);
  }
  if (env.VERONICA_ISOLATED_PREVIEW_ORIGIN) {
    rawList.push(env.VERONICA_ISOLATED_PREVIEW_ORIGIN);
  }
  if (env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN) {
    rawList.push(env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN);
  }
  if (env.NEXT_PUBLIC_PREVIEW_ORIGIN) {
    rawList.push(env.NEXT_PUBLIC_PREVIEW_ORIGIN);
  }
  return rawList;
}

/**
 * Host Content-Security-Policy (Report-Only) builder for Veronica Studio (P2-05).
 *
 * Compatible with:
 * - Vite 8 SPA pre-paint inline theme/locale bootstrap scripts & Tailwind v4 styles
 * - Collabora WOPI cross-origin form POST (`form-action`) & iframe (`frame-src`)
 * - ONLYOFFICE `srcDoc` iframe (parent CSP inherited by `about:srcdoc`, supporting configured Office origins)
 * - Monaco Web Workers (`worker-src blob:`)
 * - Local ObjectURL media/page caches (`img-src blob:`, `media-src blob:`)
 * - Strict anti-clickjacking & plugin blocking (`frame-ancestors 'none'`, `object-src 'none'`, `base-uri 'self'`)
 */
export function buildStudioCspReportOnly(options?: {
  isDev?: boolean;
  extraOrigins?: string[];
  env?: Record<string, string | undefined>;
}): string {
  const env = options?.env ?? process.env;
  const isDev = options?.isDev ?? env.NODE_ENV !== 'production';
  const candidateOrigins = options?.extraOrigins ?? collectDefaultExtraOrigins(env);
  const extra = Array.from(
    new Set(
      candidateOrigins
        .map((o) => normalizeCspOrigin(o))
        .filter((o): o is string => Boolean(o)),
    ),
  );

  const scriptTokens = ["'self'", "'unsafe-inline'", 'blob:', ...extra];
  if (isDev) {
    scriptTokens.push("'unsafe-eval'");
  }
  const styleTokens = ["'self'", "'unsafe-inline'", ...extra];
  const imgTokens = ["'self'", 'data:', 'blob:', ...extra];
  const frameTokens = ["'self'", 'https:', 'http:', 'blob:', 'data:', ...extra];
  const formActionTokens = ["'self'", 'https:', 'http:', ...extra];
  const connectTokens = ["'self'", ...(isDev ? ['ws:', 'wss:'] : []), ...extra];

  return [
    "default-src 'self'",
    `script-src ${scriptTokens.join(' ')}`,
    `style-src ${styleTokens.join(' ')}`,
    `img-src ${imgTokens.join(' ')}`,
    "font-src 'self' data:",
    "media-src 'self' blob:",
    `connect-src ${connectTokens.join(' ')}`,
    "worker-src 'self' blob:",
    `frame-src ${frameTokens.join(' ')}`,
    `form-action ${formActionTokens.join(' ')}`,
    "object-src 'none'",
    "base-uri 'self'",
    "frame-ancestors 'none'",
  ].join('; ');
}
