import { createHmac, randomBytes, timingSafeEqual } from 'node:crypto';

export const SESSION_COOKIE_NAME = 'veronica_studio_session';
export const CSRF_HEADER_NAME = 'x-studio-csrf-token';
const SESSION_TTL_SECONDS = 8 * 60 * 60;

// Process-level logout/eviction revocation map: sessionId -> original expiresAt (epoch seconds).
// Kept until original session TTL without premature LRU eviction; only expired entries are swept.
const REVOKED_SESSIONS_KEY = '__veronica_revoked_sessions_v1__';
function getRevokedSessionsMap(): Map<string, number> {
  const g = globalThis as Record<string, unknown>;
  let map = g[REVOKED_SESSIONS_KEY] as Map<string, number> | undefined;
  if (!(map instanceof Map)) {
    map = new Map<string, number>();
    g[REVOKED_SESSIONS_KEY] = map;
  }
  return map;
}

function purgeExpiredRevocations(map: Map<string, number>, nowSeconds: number): void {
  for (const [sid, expiresAt] of map.entries()) {
    if (expiresAt <= nowSeconds) {
      map.delete(sid);
    }
  }
}

export function revokeSession(sessionId: string, expiresAtSeconds: number, nowSeconds?: number): void {
  if (!sessionId || typeof sessionId !== 'string') return;
  const now = nowSeconds ?? Math.floor(Date.now() / 1000);
  const map = getRevokedSessionsMap();
  purgeExpiredRevocations(map, now);
  if (typeof expiresAtSeconds === 'number' && Number.isFinite(expiresAtSeconds) && expiresAtSeconds > now) {
    const prev = map.get(sessionId) ?? 0;
    map.set(sessionId, Math.max(prev, Math.ceil(expiresAtSeconds)));
  }
}

export function isSessionRevoked(sessionId: string, nowSeconds?: number): boolean {
  if (!sessionId) return false;
  const now = nowSeconds ?? Math.floor(Date.now() / 1000);
  const map = getRevokedSessionsMap();
  const exp = map.get(sessionId);
  if (exp === undefined) return false;
  if (exp <= now) {
    map.delete(sessionId);
    return false;
  }
  return true;
}

export function clearRevokedSessionsForTest(): void {
  getRevokedSessionsMap().clear();
}

export function getRevokedSessionCountForTest(): number {
  return getRevokedSessionsMap().size;
}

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
  options?: {
    secretOverride?: Buffer;
    nowSeconds?: number;
    minPolicyVersion?: number;
    minTenantPolicyVersion?: number;
    minPlatformPolicyVersion?: number;
  },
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
    if (isSessionRevoked(parsed.sessionId, now)) return null;
    if (options?.minPolicyVersion !== undefined && parsed.policyVersion < options.minPolicyVersion) {
      return null;
    }
    if (options?.minTenantPolicyVersion !== undefined) {
      const effectiveTenantPolicyVersion =
        typeof parsed.tenantPolicyVersion === 'number' ? parsed.tenantPolicyVersion : parsed.policyVersion;
      if (effectiveTenantPolicyVersion < options.minTenantPolicyVersion) {
        return null;
      }
    }
    if (options?.minPlatformPolicyVersion !== undefined) {
      const effectivePlatformPolicyVersion =
        typeof parsed.platformPolicyVersion === 'number' ? parsed.platformPolicyVersion : parsed.policyVersion;
      if (effectivePlatformPolicyVersion < options.minPlatformPolicyVersion) {
        return null;
      }
    }
    return parsed;
  } catch {
    return null;
  }
}

export interface PolicyEvictionEvaluation {
  shouldEvict: boolean;
  reason: 'tenant-archived' | 'rbac-policy-rotated' | null;
  livePolicyVersion: number;
  liveTenantPolicyVersion: number | undefined;
  livePlatformPolicyVersion: number | undefined;
}

/**
 * Dual tenant/platform `policyVersion` check shared by `/api/auth/session` and `/ext/[slug]`.
 */
export function evaluateSessionPolicyEviction(
  session: StudioSession,
  tenantWhoami: Record<string, unknown> | null,
  platformWhoami: Record<string, unknown> | null,
  options?: { tenantArchived?: boolean; strictPolicyVersionLogout?: boolean },
): PolicyEvictionEvaluation {
  const tenantArchived = Boolean(options?.tenantArchived);
  const strictLogout =
    options?.strictPolicyVersionLogout ?? process.env.STUDIO_STRICT_POLICY_VERSION_LOGOUT === '1';

  const tenantPermissions = Array.isArray(tenantWhoami?.permissions) ? tenantWhoami.permissions : [];
  const platformPermissions = Array.isArray(platformWhoami?.permissions) ? platformWhoami.permissions : [];
  const liveTenantPolicyVersion =
    typeof tenantWhoami?.policy_version === 'number' ? tenantWhoami.policy_version : undefined;
  const livePlatformPolicyVersion =
    typeof platformWhoami?.policy_version === 'number' ? platformWhoami.policy_version : undefined;
  const livePolicyVersion = (liveTenantPolicyVersion ?? 0) + (livePlatformPolicyVersion ?? 0);

  const hasSplitVersions =
    typeof session.tenantPolicyVersion === 'number' || typeof session.platformPolicyVersion === 'number';
  const tenantPolicyRotated =
    typeof session.tenantPolicyVersion === 'number' &&
    typeof liveTenantPolicyVersion === 'number' &&
    liveTenantPolicyVersion > session.tenantPolicyVersion;
  const platformPolicyRotated =
    typeof session.platformPolicyVersion === 'number' &&
    typeof livePlatformPolicyVersion === 'number' &&
    livePlatformPolicyVersion > session.platformPolicyVersion;
  const legacyPolicyRotated =
    !hasSplitVersions &&
    (liveTenantPolicyVersion !== undefined || livePlatformPolicyVersion !== undefined) &&
    livePolicyVersion > session.policyVersion;

  const anyPolicyRotated = tenantPolicyRotated || platformPolicyRotated || legacyPolicyRotated;
  const tenantRevoked =
    Boolean(tenantWhoami?.rbac_enabled) && tenantPermissions.length === 0 && platformPermissions.length === 0;
  const platformRevoked =
    Boolean(platformWhoami?.platform_rbac_configured) &&
    platformPermissions.length === 0 &&
    (!tenantWhoami?.rbac_enabled || tenantPermissions.length === 0);

  const shouldEvict =
    tenantArchived ||
    (anyPolicyRotated && strictLogout) ||
    ((tenantPolicyRotated || legacyPolicyRotated) && tenantRevoked) ||
    ((platformPolicyRotated || legacyPolicyRotated) && platformRevoked);

  return {
    shouldEvict,
    reason: shouldEvict ? (tenantArchived ? 'tenant-archived' : 'rbac-policy-rotated') : null,
    livePolicyVersion,
    liveTenantPolicyVersion,
    livePlatformPolicyVersion,
  };
}

export function deriveCsrfToken(session: StudioSession, secretOverride?: Buffer): string {
  const secret = secretOverride ?? getSessionSecret();
  return createHmac('sha256', secret)
    .update(`csrf:v1:${session.sessionId}:${session.tenantId}:${session.principalId}`)
    .digest('base64url');
}

export function verifySameOrigin(request: Request): { ok: true } | { ok: false; error: string } {
  const rawOrigin = request.headers.get('origin');
  if (!rawOrigin || !rawOrigin.trim()) {
    return { ok: false, error: 'csrf-origin-missing' };
  }
  const trimmedOrigin = rawOrigin.trim();
  if (trimmedOrigin.toLowerCase() === 'null') {
    return { ok: false, error: 'csrf-origin-null' };
  }

  let originUrl: URL;
  try {
    originUrl = new URL(trimmedOrigin);
  } catch {
    return { ok: false, error: 'csrf-origin-invalid' };
  }
  if (
    (originUrl.protocol !== 'http:' && originUrl.protocol !== 'https:') ||
    originUrl.origin !== trimmedOrigin ||
    originUrl.username ||
    originUrl.password ||
    originUrl.pathname !== '/' ||
    originUrl.search ||
    originUrl.hash
  ) {
    return { ok: false, error: 'csrf-origin-invalid' };
  }

  let reqUrl: URL | null = null;
  try {
    reqUrl = new URL(request.url);
  } catch {
    reqUrl = null;
  }

  const trustProxy = process.env.VERONICA_TRUST_PROXY_HEADERS === '1';
  const fwdProtoRaw = trustProxy ? request.headers.get('x-forwarded-proto')?.split(',')[0]?.trim().toLowerCase() : undefined;
  const fwdHostRaw = trustProxy ? request.headers.get('x-forwarded-host')?.split(',')[0]?.trim() : undefined;

  let expectedProto = '';
  if (fwdProtoRaw === 'http' || fwdProtoRaw === 'https') {
    expectedProto = `${fwdProtoRaw}:`;
  } else if (reqUrl && (reqUrl.protocol === 'http:' || reqUrl.protocol === 'https:')) {
    expectedProto = reqUrl.protocol;
  }

  const expectedHost = (fwdHostRaw || request.headers.get('host')?.trim() || reqUrl?.host || '').trim();
  if (!expectedProto || !expectedHost) {
    return { ok: false, error: 'csrf-expected-origin-unavailable' };
  }

  let expectedUrl: URL;
  try {
    expectedUrl = new URL(`${expectedProto}//${expectedHost}`);
  } catch {
    return { ok: false, error: 'csrf-expected-origin-invalid' };
  }
  if (expectedUrl.username || expectedUrl.password || expectedUrl.pathname !== '/' || expectedUrl.search || expectedUrl.hash) {
    return { ok: false, error: 'csrf-expected-origin-invalid' };
  }

  if (originUrl.origin !== expectedUrl.origin) {
    return { ok: false, error: 'csrf-origin-mismatch' };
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
