function normalizeCspOrigin(raw: string): string | null {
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

function collectDefaultExtraOrigins(): string[] {
  const rawList: string[] = [];
  const csv = process.env.STUDIO_CSP_EXTRA_ORIGINS ?? '';
  if (csv) {
    rawList.push(...csv.split(','));
  }
  if (process.env.VERONICA_OFFICE_PUBLIC_ORIGIN) {
    rawList.push(process.env.VERONICA_OFFICE_PUBLIC_ORIGIN);
  }
  if (process.env.NEXT_PUBLIC_PREVIEW_ORIGIN) {
    rawList.push(process.env.NEXT_PUBLIC_PREVIEW_ORIGIN);
  }
  return rawList;
}

/**
 * Host Content-Security-Policy (Report-Only) builder for Veronica Studio (P2-05).
 *
 * Compatible with:
 * - Next.js hydration inline scripts & styles
 * - Collabora WOPI cross-origin form POST (`form-action`) & iframe (`frame-src`)
 * - ONLYOFFICE `srcDoc` iframe (parent CSP inherited by `about:srcdoc`, supporting configured Office origins)
 * - Monaco Web Workers (`worker-src blob:`)
 * - Local ObjectURL media/page caches (`img-src blob:`, `media-src blob:`)
 * - Strict anti-clickjacking & plugin blocking (`frame-ancestors 'none'`, `object-src 'none'`, `base-uri 'self'`)
 */
export function buildStudioCspReportOnly(options?: { isDev?: boolean; extraOrigins?: string[] }): string {
  const isDev = options?.isDev ?? process.env.NODE_ENV !== 'production';
  const candidateOrigins = options?.extraOrigins ?? collectDefaultExtraOrigins();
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
