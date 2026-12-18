import { createHmac, randomBytes, timingSafeEqual } from 'node:crypto';

export const SESSION_COOKIE_NAME = 'veronica_studio_session';
export const CSRF_HEADER_NAME = 'x-studio-csrf-token';
const SESSION_TTL_SECONDS = 8 * 60 * 60;

export interface StudioSession {
  sessionId: string;
  tenantId: string;
  principalId: string;
  displayName: string;
  email: string;
  provider: 'local-dev' | 'oidc';
  policyVersion: number;
  tenantPolicyVersion?: number;
  platformPolicyVersion?: number;
  issuedAt: number;
  expiresAt: number;
}

function getSessionSecret(): Buffer {
  const raw = process.env.STUDIO_SESSION_SECRET?.trim() || process.env.VERONICA_INTERSERVICE_SECRET?.trim();
  if (!raw || raw.length < 16) {
    throw new Error('studio-session-secret-unconfigured');
  }
  return createHmac('sha256', Buffer.from('veronica-studio-session-key-v1', 'utf8'))
    .update(Buffer.from(raw, 'utf8'))
    .digest();
}

function signPayload(payloadB64: string, secret: Buffer): string {
  return createHmac('sha256', secret).update(payloadB64).digest('base64url');
}

export function createSignedSessionToken(
  input: Omit<StudioSession, 'sessionId' | 'issuedAt' | 'expiresAt'> & {
    sessionId?: string;
    ttlSeconds?: number;
  },
  secretOverride?: Buffer,
): { token: string; session: StudioSession } {
  const now = Math.floor(Date.now() / 1000);
  const ttl = input.ttlSeconds ?? SESSION_TTL_SECONDS;
  const session: StudioSession = {
    sessionId: input.sessionId ?? `st_${randomBytes(16).toString('hex')}`,
    tenantId: input.tenantId,
    principalId: input.principalId,
    displayName: input.displayName,
    email: input.email,
    provider: input.provider,
    policyVersion: input.policyVersion,
    ...(typeof input.tenantPolicyVersion === 'number' ? { tenantPolicyVersion: input.tenantPolicyVersion } : {}),
    ...(typeof input.platformPolicyVersion === 'number' ? { platformPolicyVersion: input.platformPolicyVersion } : {}),
    issuedAt: now,
    expiresAt: now + ttl,
  };
  const payloadB64 = Buffer.from(JSON.stringify(session), 'utf8').toString('base64url');
  const secret = secretOverride ?? getSessionSecret();
  const sig = signPayload(payloadB64, secret);
  return { token: `${payloadB64}.${sig}`, session };
}

export function verifySignedSessionToken(
  token: string | undefined | null,
  options?: { secretOverride?: Buffer; nowSeconds?: number; minPolicyVersion?: number },
): StudioSession | null {
  if (!token || typeof token !== 'string') return null;
  const dot = token.indexOf('.');
  if (dot <= 0 || dot !== token.lastIndexOf('.')) return null;
  const payloadB64 = token.slice(0, dot);
  const sig = token.slice(dot + 1);
  if (!payloadB64 || !sig) return null;

  let secret: Buffer;
  try {
    secret = options?.secretOverride ?? getSessionSecret();
  } catch {
    return null;
  }
  const expected = signPayload(payloadB64, secret);
  const sigBuf = Buffer.from(sig, 'utf8');
  const expBuf = Buffer.from(expected, 'utf8');
  if (sigBuf.length !== expBuf.length || !timingSafeEqual(sigBuf, expBuf)) {
    return null;
  }
  try {
    const parsed = JSON.parse(Buffer.from(payloadB64, 'base64url').toString('utf8')) as StudioSession;
    if (
      !parsed ||
      typeof parsed.sessionId !== 'string' ||
      typeof parsed.tenantId !== 'string' ||
      typeof parsed.principalId !== 'string' ||
      typeof parsed.expiresAt !== 'number'
    ) {
      return null;
    }
    const now = options?.nowSeconds ?? Math.floor(Date.now() / 1000);
    if (parsed.expiresAt <= now) return null;
    if (options?.minPolicyVersion !== undefined && parsed.policyVersion < options.minPolicyVersion) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function deriveCsrfToken(session: StudioSession, secretOverride?: Buffer): string {
  const secret = secretOverride ?? getSessionSecret();
  return createHmac('sha256', secret)
    .update(`csrf:v1:${session.sessionId}:${session.tenantId}:${session.principalId}`)
    .digest('base64url');
}

export function verifySameOrigin(request: Request): { ok: true } | { ok: false; error: string } {
  const origin = request.headers.get('origin');
  const host = request.headers.get('host');
  if (origin && host) {
    try {
      const originHost = new URL(origin).host;
      if (originHost !== host) {
        return { ok: false, error: 'csrf-origin-mismatch' };
      }
    } catch {
      return { ok: false, error: 'csrf-origin-invalid' };
    }
  }
  return { ok: true };
}

export function verifyCsrfRequest(
  request: Request,
  session: StudioSession,
  secretOverride?: Buffer,
): { ok: true } | { ok: false; error: string } {
  const originCheck = verifySameOrigin(request);
  if (!originCheck.ok) {
    return originCheck;
  }
  const provided = request.headers.get(CSRF_HEADER_NAME) ?? '';
  const expected = deriveCsrfToken(session, secretOverride);
  const a = Buffer.from(provided, 'utf8');
  const b = Buffer.from(expected, 'utf8');
  if (a.length === 0 || a.length !== b.length || !timingSafeEqual(a, b)) {
    return { ok: false, error: 'csrf-token-invalid' };
  }
  return { ok: true };
}

export function parseCookieHeader(cookieHeader: string | null): Record<string, string> {
  const out: Record<string, string> = {};
  if (!cookieHeader) return out;
  for (const part of cookieHeader.split(';')) {
    const idx = part.indexOf('=');
    if (idx <= 0) continue;
    const k = part.slice(0, idx).trim();
    const v = part.slice(idx + 1).trim();
    if (!k) continue;
    try {
      out[k] = decodeURIComponent(v);
    } catch {
      // ignore malformed percent-encoded cookie values instead of throwing URIError
    }
  }
  return out;
}

export function readSessionFromRequest(request: Request, secretOverride?: Buffer): StudioSession | null {
  const cookies = parseCookieHeader(request.headers.get('cookie'));
  return verifySignedSessionToken(cookies[SESSION_COOKIE_NAME], { secretOverride });
}

function shouldUseSecureCookie(): boolean {
  return process.env.NODE_ENV === 'production' && process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE !== '1';
}

export function buildSessionCookieHeader(token: string): string {
  const parts = [
    `${SESSION_COOKIE_NAME}=${encodeURIComponent(token)}`,
    'Path=/',
    'HttpOnly',
    'SameSite=Lax',
    `Max-Age=${SESSION_TTL_SECONDS}`,
  ];
  if (shouldUseSecureCookie()) parts.push('Secure');
  return parts.join('; ');
}

export function buildClearSessionCookieHeader(): string {
  const parts = [`${SESSION_COOKIE_NAME}=`, 'Path=/', 'HttpOnly', 'SameSite=Lax', 'Max-Age=0'];
  if (shouldUseSecureCookie()) parts.push('Secure');
  return parts.join('; ');
}
