import { createHmac, randomBytes, timingSafeEqual } from 'node:crypto';

export const CONNECTOR_PORT_REF = 'veronica.client.browser_connector@1.0.0/mv3-agent-v1';
export const CONNECTOR_EPOCH_HEADER = 'x-veronica-connector-epoch';
export const CONNECTOR_ALLOW_METHODS = 'GET, POST, DELETE, OPTIONS';
export const CONNECTOR_ALLOW_HEADERS = 'Authorization, Content-Type, X-Veronica-Connector-Epoch';
export const DEFAULT_CONNECTOR_TOKEN_TTL_SECONDS = 15 * 60; // 15 minutes
export const MAX_CONNECTOR_TOKEN_TTL_SECONDS = 60 * 60; // 1 hour hard cap

const TOKEN_VERSION = 'v1';
const TOKEN_KEY_DOMAIN = 'veronica-browser-connector-token-v1';
const MIN_SECRET_BYTES = 16;
const MAX_CLOCK_SKEW_SECONDS = 60;

// Chromium MV3 extension IDs are strictly 32 lowercase characters in [a-p] (base-16 shifted by 'a').
const EXTENSION_ID_RE = /^[a-p]{32}$/;
const EXTENSION_ORIGIN_RE = /^chrome-extension:\/\/([a-p]{32})$/;
const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
const SAFE_JTI_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{7,127}$/;
const BASE64URL_RE = /^[A-Za-z0-9_-]+$/;
const NON_NEG_INT_STR_RE = /^(?:0|[1-9][0-9]{0,14})$/;
const CONTROL_CHAR_RE = /[\u0000-\u001f\u007f]/;
const EXPECTED_CLAIM_KEYS = new Set([
  'tenantId',
  'principalId',
  'extensionId',
  'policyVersion',
  'connectorEpoch',
  'iat',
  'exp',
  'jti',
]);

export interface ParsedAllowedExtensionIds {
  allowedIds: readonly string[];
  invalidTokens: readonly string[];
}

export interface ConnectorChannelConfig {
  enabled: boolean;
  flagEnabled: boolean;
  allowedExtensionIds: ReadonlySet<string>;
  invalidExtensionIds: readonly string[];
}

export interface ConnectorTokenClaims {
  tenantId: string;
  principalId: string;
  extensionId: string;
  policyVersion: number;
  connectorEpoch: number;
  iat: number;
  exp: number;
  jti: string;
}

export interface ConnectorTokenIssueInput {
  tenantId: string;
  principalId: string;
  extensionId: string;
  policyVersion: number;
  connectorEpoch: number;
  jti?: string;
  nowSeconds?: number;
}

export interface IssuedConnectorToken {
  token: string;
  claims: ConnectorTokenClaims;
}

export type ConnectorRevocationReason =
  | 'connector-token-revoked'
  | 'connector-principal-revoked'
  | 'connector-extension-revoked'
  | 'connector-policy-version-mismatch';

export type ConnectorRevocationCheckResult =
  | { revoked: false }
  | { revoked: true; reason: ConnectorRevocationReason; status: 401 | 403 };

export interface VerifyConnectorTokenOptions {
  nowSeconds?: number;
  expectedPolicyVersion?: number;
  minPolicyVersion?: number;
}

export type VerifyConnectorTokenResult =
  | { ok: true; claims: ConnectorTokenClaims }
  | { ok: false; status: 401 | 403; error: string };

export interface ConnectorChannelOptions {
  /** Override environment lookup (defaults to `process.env`). */
  env?: Record<string, string | undefined>;
  /** Explicit opt-in flag override (defaults to `BFF_ENABLE_BROWSER_CONNECTOR`). */
  enabled?: boolean;
  /** Explicit allowlist of 32-char lowercase [a-p] extension IDs (defaults to `BFF_ALLOWED_EXTENSION_IDS`). */
  allowedExtensionIds?: readonly string[];
  /** Explicit HMAC secret override (defaults to `BFF_CONNECTOR_TOKEN_SECRET`, then `STUDIO_SESSION_SECRET`, then `VERONICA_INTERSERVICE_SECRET`). */
  tokenSecret?: string | Buffer;
  /** Revocation registry shared with BFF erasure / policy eviction hooks (defaults to a fresh isolated store). */
  revocationStore?: ConnectorRevocationStore;
  /** Injectable clock in epoch seconds for deterministic verification. */
  nowSeconds?: () => number;
}

export type ConnectorFetchHandler = (request: Request) => Promise<Response>;

/**
 * Validate a strict 32-character lowercase `[a-p]` Chromium extension ID.
 */
export function isValidExtensionId(value: unknown): value is string {
  return typeof value === 'string' && EXTENSION_ID_RE.test(value);
}

/**
 * Parse a comma-separated `BFF_ALLOWED_EXTENSION_IDS` string into validated IDs and rejected tokens.
 * Case-sensitive: uppercase characters, wildcards (`*`), URLs, or malformed lengths are rejected.
 */
export function parseAllowedExtensionIds(raw: string | undefined | null): ParsedAllowedExtensionIds {
  if (typeof raw !== 'string' || !raw.trim()) {
    return { allowedIds: [], invalidTokens: [] };
  }
  const allowed: string[] = [];
  const invalid: string[] = [];
  const seenAllowed = new Set<string>();
  const seenInvalid = new Set<string>();

  for (const part of raw.split(',')) {
    const token = part.trim();
    if (!token) continue;
    if (!isValidExtensionId(token)) {
      if (!seenInvalid.has(token)) {
        seenInvalid.add(token);
        invalid.push(token);
      }
      continue;
    }
    if (!seenAllowed.has(token)) {
      seenAllowed.add(token);
      allowed.push(token);
    }
  }

  return { allowedIds: allowed, invalidTokens: invalid };
}

/**
 * Parse an `Origin` header strictly matching `chrome-extension://<32-char-lowercase-a-p>`.
 * Rejects `http(s)://`, `null`, `*`, trailing slashes, paths, ports, or malformed IDs.
 */
export function parseExtensionOrigin(rawOrigin: string | null | undefined): string | null {
  if (typeof rawOrigin !== 'string' || !rawOrigin) return null;
  if (CONTROL_CHAR_RE.test(rawOrigin)) return null;
  const match = EXTENSION_ORIGIN_RE.exec(rawOrigin);
  return match ? match[1] : null;
}

function isExplicitlyEnabledFlag(raw: string | undefined): boolean {
  if (typeof raw !== 'string') return false;
  const normalized = raw.trim().toLowerCase();
  return normalized === '1' || normalized === 'true';
}

/**
 * Resolve opt-in browser connector channel configuration strictly fail-closed:
 * - `BFF_ENABLE_BROWSER_CONNECTOR` must be explicitly `'1'` or `'true'` (default-OFF).
 * - `BFF_ALLOWED_EXTENSION_IDS` must contain at least one valid 32-char lowercase `[a-p]` ID
 *   and zero invalid tokens (rejecting wildcards or malformed IDs fail-closed).
 */
export function resolveConnectorChannelConfig(options?: {
  env?: Record<string, string | undefined>;
  enabled?: boolean;
  allowedExtensionIds?: readonly string[];
}): ConnectorChannelConfig {
  const env = options?.env ?? process.env;
  const flagEnabled =
    options?.enabled !== undefined
      ? Boolean(options.enabled)
      : isExplicitlyEnabledFlag(env.BFF_ENABLE_BROWSER_CONNECTOR);

  let allowedIds: readonly string[];
  let invalidTokens: readonly string[];

  if (options?.allowedExtensionIds !== undefined) {
    const valid: string[] = [];
    const invalid: string[] = [];
    const seenValid = new Set<string>();
    const seenInvalid = new Set<string>();
    for (const rawId of options.allowedExtensionIds) {
      if (isValidExtensionId(rawId)) {
        if (!seenValid.has(rawId)) {
          seenValid.add(rawId);
          valid.push(rawId);
        }
      } else {
        const label = String(rawId);
        if (!seenInvalid.has(label)) {
          seenInvalid.add(label);
          invalid.push(label);
        }
      }
    }
    allowedIds = valid;
    invalidTokens = invalid;
  } else {
    const parsed = parseAllowedExtensionIds(env.BFF_ALLOWED_EXTENSION_IDS);
    allowedIds = parsed.allowedIds;
    invalidTokens = parsed.invalidTokens;
  }

  const allowedSet = new Set<string>(allowedIds);
  const enabled = flagEnabled && allowedSet.size > 0 && invalidTokens.length === 0;

  return {
    enabled,
    flagEnabled,
    allowedExtensionIds: enabled ? allowedSet : new Set<string>(),
    invalidExtensionIds: invalidTokens,
  };
}

export function isConnectorChannelPath(pathname: string): boolean {
  return pathname === '/api/connector' || pathname.startsWith('/api/connector/');
}

function isSafeId(value: unknown): value is string {
  return typeof value === 'string' && SAFE_ID_RE.test(value) && !value.includes('..');
}

function isNonNegativeSafeInteger(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0;
}

function deriveConnectorSigningKey(secret: string | Buffer | undefined): Buffer | null {
  if (secret === undefined || secret === null) return null;
  const rawBuf = typeof secret === 'string' ? Buffer.from(secret.trim(), 'utf8') : Buffer.from(secret);
  if (rawBuf.byteLength < MIN_SECRET_BYTES) {
    return null;
  }
  return createHmac('sha256', Buffer.from(TOKEN_KEY_DOMAIN, 'utf8')).update(rawBuf).digest();
}

function resolveConnectorSecret(
  override: string | Buffer | undefined,
  env: Record<string, string | undefined>,
): string | Buffer | undefined {
  if (override !== undefined) return override;
  const raw =
    env.BFF_CONNECTOR_TOKEN_SECRET?.trim() ||
    env.STUDIO_SESSION_SECRET?.trim() ||
    env.VERONICA_INTERSERVICE_SECRET?.trim();
  return raw || undefined;
}

function signConnectorPayload(versionedPayload: string, key: Buffer): string {
  return createHmac('sha256', key).update(versionedPayload, 'utf8').digest('base64url');
}

function principalScopeKey(tenantId: string, principalId: string): string {
  return `${tenantId}\u0000${principalId}`;
}

function principalExtensionScopeKey(tenantId: string, principalId: string, extensionId: string): string {
  return `${tenantId}\u0000${principalId}\u0000${extensionId}`;
}

/**
 * In-memory revocation registry for short-lived browser connector tokens.
 * Supports instant revocation by `jti`, `(tenantId, principalId)`, `(tenantId, principalId, extensionId)`,
 * global `extensionId` kill-switch, and monotonic `policyVersion` bump (tenant-wide or principal-scoped).
 */
export class ConnectorRevocationStore {
  private readonly revokedJtis = new Map<string, number>();
  private readonly revokedPrincipals = new Map<string, number>();
  private readonly revokedPrincipalExtensions = new Map<string, number>();
  private readonly revokedExtensions = new Map<string, number>();
  private readonly tenantMinPolicyVersions = new Map<string, number>();
  private readonly principalMinPolicyVersions = new Map<string, number>();

  private purgeExpiredJtis(nowSeconds: number): void {
    for (const [jti, exp] of this.revokedJtis.entries()) {
      if (exp <= nowSeconds) {
        this.revokedJtis.delete(jti);
      }
    }
  }

  /** Revoke a single token ID (`jti`) until its original `exp` (no premature LRU eviction). */
  revokeJti(jti: string, expiresAtSeconds: number, nowSeconds?: number): void {
    if (!jti || typeof jti !== 'string') return;
    const now = nowSeconds ?? Math.floor(Date.now() / 1000);
    this.purgeExpiredJtis(now);
    if (typeof expiresAtSeconds === 'number' && Number.isFinite(expiresAtSeconds) && expiresAtSeconds > now) {
      const prev = this.revokedJtis.get(jti) ?? 0;
      this.revokedJtis.set(jti, Math.max(prev, Math.ceil(expiresAtSeconds)));
    }
  }

  isJtiRevoked(jti: string, nowSeconds?: number): boolean {
    if (!jti) return false;
    const now = nowSeconds ?? Math.floor(Date.now() / 1000);
    const exp = this.revokedJtis.get(jti);
    if (exp === undefined) return false;
    if (exp <= now) {
      this.revokedJtis.delete(jti);
      return false;
    }
    return true;
  }

  /**
   * Instantly revoke all tokens for `(tenantId, principalId)` issued at or before `nowSeconds`.
   * Ready for BP03R2 erasure, logout, and `control.revokeAll`.
   */
  revokePrincipal(tenantId: string, principalId: string, nowSeconds?: number): void {
    if (!tenantId || !principalId) return;
    const now = nowSeconds ?? Math.floor(Date.now() / 1000);
    const key = principalScopeKey(tenantId, principalId);
    const prev = this.revokedPrincipals.get(key) ?? -1;
    this.revokedPrincipals.set(key, Math.max(prev, now));
  }

  /**
   * Instantly revoke all tokens for a specific `(tenantId, principalId, extensionId)` tuple
   * issued at or before `nowSeconds`.
   */
  revokePrincipalExtension(
    tenantId: string,
    principalId: string,
    extensionId: string,
    nowSeconds?: number,
  ): void {
    if (!tenantId || !principalId || !extensionId) return;
    const now = nowSeconds ?? Math.floor(Date.now() / 1000);
    const key = principalExtensionScopeKey(tenantId, principalId, extensionId);
    const prev = this.revokedPrincipalExtensions.get(key) ?? -1;
    this.revokedPrincipalExtensions.set(key, Math.max(prev, now));
  }

  /**
   * Instantly revoke all tokens issued for `extensionId` at or before `nowSeconds`
   * (operator extension kill-switch).
   */
  revokeExtension(extensionId: string, nowSeconds?: number): void {
    if (!extensionId) return;
    const now = nowSeconds ?? Math.floor(Date.now() / 1000);
    const prev = this.revokedExtensions.get(extensionId) ?? -1;
    this.revokedExtensions.set(extensionId, Math.max(prev, now));
  }

  /**
   * Monotonically raise the minimum required `policyVersion` for a tenant (or specific principal).
   * Tokens with `claims.policyVersion < minPolicyVersion` are immediately evicted fail-closed.
   */
  bumpPolicyVersion(tenantId: string, newMinPolicyVersion: number, principalId?: string): void {
    if (!tenantId || !isNonNegativeSafeInteger(newMinPolicyVersion)) return;
    if (principalId) {
      const key = principalScopeKey(tenantId, principalId);
      const prev = this.principalMinPolicyVersions.get(key) ?? 0;
      this.principalMinPolicyVersions.set(key, Math.max(prev, newMinPolicyVersion));
      return;
    }
    const prev = this.tenantMinPolicyVersions.get(tenantId) ?? 0;
    this.tenantMinPolicyVersions.set(tenantId, Math.max(prev, newMinPolicyVersion));
  }

  getMinPolicyVersion(tenantId: string, principalId?: string): number | undefined {
    const tenantMin = this.tenantMinPolicyVersions.get(tenantId);
    const principalMin = principalId
      ? this.principalMinPolicyVersions.get(principalScopeKey(tenantId, principalId))
      : undefined;
    if (tenantMin === undefined && principalMin === undefined) return undefined;
    return Math.max(tenantMin ?? 0, principalMin ?? 0);
  }

  checkRevocation(claims: ConnectorTokenClaims, nowSeconds?: number): ConnectorRevocationCheckResult {
    const now = nowSeconds ?? Math.floor(Date.now() / 1000);
    if (this.isJtiRevoked(claims.jti, now)) {
      return { revoked: true, reason: 'connector-token-revoked', status: 401 };
    }
    const extRevokedAt = this.revokedExtensions.get(claims.extensionId);
    if (extRevokedAt !== undefined && claims.iat <= extRevokedAt) {
      return { revoked: true, reason: 'connector-extension-revoked', status: 403 };
    }
    const principalRevokedAt = this.revokedPrincipals.get(
      principalScopeKey(claims.tenantId, claims.principalId),
    );
    if (principalRevokedAt !== undefined && claims.iat <= principalRevokedAt) {
      return { revoked: true, reason: 'connector-principal-revoked', status: 401 };
    }
    const principalExtRevokedAt = this.revokedPrincipalExtensions.get(
      principalExtensionScopeKey(claims.tenantId, claims.principalId, claims.extensionId),
    );
    if (principalExtRevokedAt !== undefined && claims.iat <= principalExtRevokedAt) {
      return { revoked: true, reason: 'connector-principal-revoked', status: 401 };
    }
    const minPolicy = this.getMinPolicyVersion(claims.tenantId, claims.principalId);
    if (minPolicy !== undefined && claims.policyVersion < minPolicy) {
      return { revoked: true, reason: 'connector-policy-version-mismatch', status: 401 };
    }
    return { revoked: false };
  }

  clear(): void {
    this.revokedJtis.clear();
    this.revokedPrincipals.clear();
    this.revokedPrincipalExtensions.clear();
    this.revokedExtensions.clear();
    this.tenantMinPolicyVersions.clear();
    this.principalMinPolicyVersions.clear();
  }
}

export function createConnectorRevocationStore(): ConnectorRevocationStore {
  return new ConnectorRevocationStore();
}

/**
 * Issue a short-lived, domain-separated HMAC-SHA256 signed Connector Bearer token bound to
 * `(tenantId, principalId, extensionId, policyVersion, connectorEpoch, iat, exp, jti)`.
 */
export function issueConnectorToken(
  input: ConnectorTokenIssueInput,
  secret: string | Buffer,
  ttlSec: number = DEFAULT_CONNECTOR_TOKEN_TTL_SECONDS,
): IssuedConnectorToken {
  const key = deriveConnectorSigningKey(secret);
  if (!key) {
    throw new Error('connector-secret-unconfigured');
  }
  if (!isSafeId(input.tenantId)) {
    throw new Error('connector-invalid-tenant-id');
  }
  if (!isSafeId(input.principalId)) {
    throw new Error('connector-invalid-principal-id');
  }
  if (!isValidExtensionId(input.extensionId)) {
    throw new Error('connector-invalid-extension-id');
  }
  if (!isNonNegativeSafeInteger(input.policyVersion)) {
    throw new Error('connector-invalid-policy-version');
  }
  if (!isNonNegativeSafeInteger(input.connectorEpoch)) {
    throw new Error('connector-invalid-connector-epoch');
  }
  if (
    typeof ttlSec !== 'number' ||
    !Number.isInteger(ttlSec) ||
    ttlSec < 1 ||
    ttlSec > MAX_CONNECTOR_TOKEN_TTL_SECONDS
  ) {
    throw new Error('connector-invalid-ttl');
  }

  const iat =
    input.nowSeconds !== undefined
      ? Math.floor(input.nowSeconds)
      : Math.floor(Date.now() / 1000);
  if (!isNonNegativeSafeInteger(iat)) {
    throw new Error('connector-invalid-timestamp');
  }

  const jti = input.jti ?? `ct_${randomBytes(16).toString('hex')}`;
  if (!SAFE_JTI_RE.test(jti)) {
    throw new Error('connector-invalid-jti');
  }

  const claims: ConnectorTokenClaims = {
    tenantId: input.tenantId,
    principalId: input.principalId,
    extensionId: input.extensionId,
    policyVersion: input.policyVersion,
    connectorEpoch: input.connectorEpoch,
    iat,
    exp: iat + ttlSec,
    jti,
  };

  const payloadB64 = Buffer.from(JSON.stringify(claims), 'utf8').toString('base64url');
  const versionedPayload = `${TOKEN_VERSION}.${payloadB64}`;
  const sig = signConnectorPayload(versionedPayload, key);
  return {
    token: `${versionedPayload}.${sig}`,
    claims,
  };
}

function extractBearerToken(authHeader: string | null | undefined):
  | { ok: true; token: string }
  | { ok: false; error: 'connector-token-missing' | 'connector-token-malformed' } {
  if (typeof authHeader !== 'string' || !authHeader.trim()) {
    return { ok: false, error: 'connector-token-missing' };
  }
  if (CONTROL_CHAR_RE.test(authHeader)) {
    return { ok: false, error: 'connector-token-malformed' };
  }
  const trimmed = authHeader.trim();
  const spaceIdx = trimmed.indexOf(' ');
  if (spaceIdx <= 0) {
    return { ok: false, error: 'connector-token-malformed' };
  }
  const scheme = trimmed.slice(0, spaceIdx);
  if (scheme.toLowerCase() !== 'bearer') {
    return { ok: false, error: 'connector-token-malformed' };
  }
  const token = trimmed.slice(spaceIdx + 1).trim();
  if (!token || /\s/.test(token)) {
    return { ok: false, error: 'connector-token-malformed' };
  }
  return { ok: true, token };
}

/**
 * Verify a Connector `Authorization: Bearer <token>` header strictly fail-closed:
 * - Timing-safe HMAC-SHA256 verification (`crypto.timingSafeEqual`).
 * - Enforces expiry, bounded TTL, clock-skew guard, strict claim schema, `extensionId` binding,
 *   optional `policyVersion` bounds, and instant revocation checks.
 */
export function verifyConnectorToken(
  authHeader: string | null | undefined,
  secret: string | Buffer | undefined,
  expectedExtId: string,
  revocationStore?: ConnectorRevocationStore,
  options?: VerifyConnectorTokenOptions,
): VerifyConnectorTokenResult {
  const bearer = extractBearerToken(authHeader);
  if (!bearer.ok) {
    return { ok: false, status: 401, error: bearer.error };
  }

  const key = deriveConnectorSigningKey(secret);
  if (!key) {
    return { ok: false, status: 401, error: 'connector-secret-unconfigured' };
  }
  if (!isValidExtensionId(expectedExtId)) {
    return { ok: false, status: 403, error: 'connector-extension-mismatch' };
  }

  const parts = bearer.token.split('.');
  if (parts.length !== 3) {
    return { ok: false, status: 401, error: 'connector-token-malformed' };
  }
  const [version, payloadB64, sig] = parts;
  if (
    version !== TOKEN_VERSION ||
    !payloadB64 ||
    !sig ||
    !BASE64URL_RE.test(payloadB64) ||
    !BASE64URL_RE.test(sig)
  ) {
    return { ok: false, status: 401, error: 'connector-token-malformed' };
  }

  const expectedSig = signConnectorPayload(`${version}.${payloadB64}`, key);
  const providedBuf = Buffer.from(sig, 'utf8');
  const expectedBuf = Buffer.from(expectedSig, 'utf8');
  if (providedBuf.byteLength !== expectedBuf.byteLength || !timingSafeEqual(providedBuf, expectedBuf)) {
    return { ok: false, status: 401, error: 'connector-token-invalid' };
  }

  let parsedRaw: unknown;
  try {
    parsedRaw = JSON.parse(Buffer.from(payloadB64, 'base64url').toString('utf8'));
  } catch {
    return { ok: false, status: 401, error: 'connector-token-malformed' };
  }
  if (!parsedRaw || typeof parsedRaw !== 'object' || Array.isArray(parsedRaw)) {
    return { ok: false, status: 401, error: 'connector-token-malformed' };
  }
  const obj = parsedRaw as Record<string, unknown>;
  const keys = Object.keys(obj);
  if (keys.length !== EXPECTED_CLAIM_KEYS.size || keys.some((k) => !EXPECTED_CLAIM_KEYS.has(k))) {
    return { ok: false, status: 401, error: 'connector-token-malformed' };
  }
  if (
    !isSafeId(obj.tenantId) ||
    !isSafeId(obj.principalId) ||
    !isValidExtensionId(obj.extensionId) ||
    !isNonNegativeSafeInteger(obj.policyVersion) ||
    !isNonNegativeSafeInteger(obj.connectorEpoch) ||
    !isNonNegativeSafeInteger(obj.iat) ||
    !isNonNegativeSafeInteger(obj.exp) ||
    typeof obj.jti !== 'string' ||
    !SAFE_JTI_RE.test(obj.jti)
  ) {
    return { ok: false, status: 401, error: 'connector-token-malformed' };
  }

  const claims: ConnectorTokenClaims = {
    tenantId: obj.tenantId,
    principalId: obj.principalId,
    extensionId: obj.extensionId,
    policyVersion: obj.policyVersion,
    connectorEpoch: obj.connectorEpoch,
    iat: obj.iat,
    exp: obj.exp,
    jti: obj.jti,
  };

  if (claims.exp <= claims.iat || claims.exp - claims.iat > MAX_CONNECTOR_TOKEN_TTL_SECONDS) {
    return { ok: false, status: 401, error: 'connector-token-malformed' };
  }

  const now = options?.nowSeconds ?? Math.floor(Date.now() / 1000);
  if (claims.iat > now + MAX_CLOCK_SKEW_SECONDS) {
    return { ok: false, status: 401, error: 'connector-token-not-yet-valid' };
  }
  if (claims.exp <= now) {
    return { ok: false, status: 401, error: 'connector-token-expired' };
  }

  if (claims.extensionId !== expectedExtId) {
    return { ok: false, status: 403, error: 'connector-extension-mismatch' };
  }

  if (
    options?.expectedPolicyVersion !== undefined &&
    claims.policyVersion !== options.expectedPolicyVersion
  ) {
    return { ok: false, status: 401, error: 'connector-policy-version-mismatch' };
  }
  if (
    options?.minPolicyVersion !== undefined &&
    claims.policyVersion < options.minPolicyVersion
  ) {
    return { ok: false, status: 401, error: 'connector-policy-version-mismatch' };
  }

  if (revocationStore) {
    const rev = revocationStore.checkRevocation(claims, now);
    if (rev.revoked) {
      return { ok: false, status: rev.status, error: rev.reason };
    }
  }

  return { ok: true, claims };
}

function hasUnsafeConnectorPath(rawPath: string): boolean {
  if (
    !rawPath ||
    rawPath.startsWith('//') ||
    rawPath.includes('//') ||
    rawPath.includes('\\') ||
    rawPath.includes('\0') ||
    CONTROL_CHAR_RE.test(rawPath) ||
    /%00|%2f|%5c/i.test(rawPath)
  ) {
    return true;
  }
  for (const seg of rawPath.split('/')) {
    if (seg === '.' || seg === '..') return true;
    let decoded = seg;
    for (let pass = 0; pass < 2; pass += 1) {
      let next: string;
      try {
        next = decodeURIComponent(decoded);
      } catch {
        return true;
      }
      if (
        next === '.' ||
        next === '..' ||
        next.includes('/') ||
        next.includes('\\') ||
        next.includes('\0') ||
        CONTROL_CHAR_RE.test(next)
      ) {
        return true;
      }
      if (next === decoded) break;
      decoded = next;
    }
  }
  return false;
}

function buildConnectorHeaders(
  allowedExtensionOrigin: string | null,
  extra?: Record<string, string>,
): Headers {
  const headers = new Headers({
    Vary: 'Origin',
    'Cache-Control': 'no-store',
    'X-Frame-Options': 'DENY',
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'no-referrer',
  });
  if (allowedExtensionOrigin) {
    headers.set('Access-Control-Allow-Origin', allowedExtensionOrigin);
  }
  if (extra) {
    for (const [k, v] of Object.entries(extra)) {
      headers.set(k, v);
    }
  }
  return headers;
}

function connectorJsonResponse(
  body: Record<string, unknown>,
  status: number,
  allowedExtensionOrigin: string | null,
  extraHeaders?: Record<string, string>,
): Response {
  const headers = buildConnectorHeaders(allowedExtensionOrigin, extraHeaders);
  headers.set('Content-Type', 'application/json; charset=utf-8');
  return new Response(JSON.stringify(body), { status, headers });
}

function validateOptionalEpochHeader(
  request: Request,
  claims: ConnectorTokenClaims,
): { ok: true } | { ok: false; status: 400 | 403; error: string } {
  const raw = request.headers.get(CONNECTOR_EPOCH_HEADER);
  if (raw === null) return { ok: true };
  const trimmed = raw.trim();
  if (!NON_NEG_INT_STR_RE.test(trimmed)) {
    return { ok: false, status: 400, error: 'connector-epoch-invalid' };
  }
  if (Number(trimmed) !== claims.connectorEpoch) {
    return { ok: false, status: 403, error: 'connector-epoch-mismatch' };
  }
  return { ok: true };
}

const KNOWN_CONNECTOR_SUBPATHS = new Set([
  '/health',
  '/session',
  '/revoke-all',
  '/events',
  '/actions',
]);

/**
 * Create an opt-in, fail-closed Web Fetch handler for the isolated `/api/connector/*` channel.
 *
 * Security invariants:
 * - Default-OFF unless `BFF_ENABLE_BROWSER_CONNECTOR` is `'1'`/`'true'` AND `BFF_ALLOWED_EXTENSION_IDS`
 *   contains valid 32-char lowercase `[a-p]` Chromium extension IDs with zero invalid tokens.
 * - Strict extension-origin isolation: only `Origin: chrome-extension://<allowlisted-id>` is accepted;
 *   never emits wildcard `*` or `Access-Control-Allow-Credentials`, never reads ambient cookies,
 *   and never weakens Studio `SameSite=Lax`, `verifySameOrigin`, or `X-Frame-Options: DENY`.
 * - Short-lived HMAC-signed Bearer token authentication with timing-safe verification and instant
 *   in-memory revocation (`jti`, `tenantId+principalId`, `extensionId`, `policyVersion` bump).
 */
export function createConnectorChannelHandler(
  options?: ConnectorChannelOptions,
): ConnectorFetchHandler {
  const revocationStore = options?.revocationStore ?? new ConnectorRevocationStore();

  return async function handleConnectorRequest(request: Request): Promise<Response> {
    const env = options?.env ?? process.env;
    const config = resolveConnectorChannelConfig({
      env,
      enabled: options?.enabled,
      allowedExtensionIds: options?.allowedExtensionIds,
    });

    // 1. Default-OFF fail-closed gate (before any CORS, origin, or route disclosure)
    if (!config.enabled) {
      return connectorJsonResponse({ error: 'connector-disabled' }, 404, null);
    }

    let url: URL;
    try {
      url = new URL(request.url);
    } catch {
      return connectorJsonResponse({ error: 'invalid-request-url' }, 400, null);
    }

    const pathname = url.pathname;
    if (hasUnsafeConnectorPath(pathname)) {
      return connectorJsonResponse({ error: 'invalid-path' }, 400, null);
    }

    // 2. Strict extension-origin pinning (never '*', never http(s)://, never unpinned extension)
    const rawOrigin = request.headers.get('origin');
    const extId = parseExtensionOrigin(rawOrigin);
    if (!extId || !config.allowedExtensionIds.has(extId)) {
      return connectorJsonResponse({ error: 'connector-origin-forbidden' }, 403, null);
    }
    const pinnedOrigin = `chrome-extension://${extId}`;

    if (!isConnectorChannelPath(pathname)) {
      return connectorJsonResponse({ error: 'connector-route-not-found' }, 404, pinnedOrigin);
    }

    const rawSubpath = pathname.slice('/api/connector'.length);
    const subpath = rawSubpath.length > 1 && rawSubpath.endsWith('/') ? rawSubpath.slice(0, -1) : rawSubpath;
    const method = request.method.toUpperCase();

    // 3. Strict CORS OPTIONS preflight for allowlisted extension origins only
    if (method === 'OPTIONS') {
      if (!KNOWN_CONNECTOR_SUBPATHS.has(subpath)) {
        return connectorJsonResponse({ error: 'connector-route-not-found' }, 404, pinnedOrigin);
      }
      const headers = buildConnectorHeaders(pinnedOrigin, {
        'Access-Control-Allow-Methods': CONNECTOR_ALLOW_METHODS,
        'Access-Control-Allow-Headers': CONNECTOR_ALLOW_HEADERS,
        'Access-Control-Max-Age': '600',
      });
      return new Response(null, { status: 204, headers });
    }

    // 4. GET / HEAD /api/connector/health (origin-pinned liveness & capability classification)
    if (subpath === '/health') {
      if (method !== 'GET' && method !== 'HEAD') {
        return connectorJsonResponse(
          { error: 'method-not-allowed' },
          405,
          pinnedOrigin,
          { Allow: 'GET, HEAD, OPTIONS' },
        );
      }
      if (method === 'HEAD') {
        const headers = buildConnectorHeaders(pinnedOrigin, {
          'Content-Type': 'application/json; charset=utf-8',
        });
        return new Response(null, { status: 200, headers });
      }
      return connectorJsonResponse(
        {
          ok: true,
          channel: 'browser-connector',
          status: 'ready',
          portRef: CONNECTOR_PORT_REF,
          classification: 'experimental',
          upstreamConfigured: false,
          extensionId: extId,
        },
        200,
        pinnedOrigin,
      );
    }

    // 5. All remaining routes require a valid short-lived Connector Bearer token (zero ambient cookies)
    const secret = resolveConnectorSecret(options?.tokenSecret, env);
    const now = options?.nowSeconds ? options.nowSeconds() : Math.floor(Date.now() / 1000);

    const authenticate = ():
      | { ok: true; claims: ConnectorTokenClaims }
      | { ok: false; response: Response } => {
      const verified = verifyConnectorToken(
        request.headers.get('authorization'),
        secret,
        extId,
        revocationStore,
        { nowSeconds: now },
      );
      if (!verified.ok) {
        return {
          ok: false,
          response: connectorJsonResponse(
            { error: verified.error },
            verified.status,
            pinnedOrigin,
            verified.status === 401 ? { 'WWW-Authenticate': 'Bearer realm="veronica-connector"' } : undefined,
          ),
        };
      }
      const epochCheck = validateOptionalEpochHeader(request, verified.claims);
      if (!epochCheck.ok) {
        return {
          ok: false,
          response: connectorJsonResponse(
            { error: epochCheck.error },
            epochCheck.status,
            pinnedOrigin,
          ),
        };
      }
      return { ok: true, claims: verified.claims };
    };

    // 6. GET / DELETE /api/connector/session
    if (subpath === '/session') {
      if (method !== 'GET' && method !== 'DELETE') {
        return connectorJsonResponse(
          { error: 'method-not-allowed' },
          405,
          pinnedOrigin,
          { Allow: 'GET, DELETE, OPTIONS' },
        );
      }
      const auth = authenticate();
      if (!auth.ok) return auth.response;

      if (method === 'GET') {
        return connectorJsonResponse(
          {
            authenticated: true,
            claims: auth.claims,
          },
          200,
          pinnedOrigin,
        );
      }

      // DELETE revokes current token by jti immediately
      revocationStore.revokeJti(auth.claims.jti, auth.claims.exp, now);
      return connectorJsonResponse(
        {
          revoked: true,
          scope: 'token',
          jti: auth.claims.jti,
        },
        200,
        pinnedOrigin,
      );
    }

    // 7. POST /api/connector/revoke-all (control.revokeAll / principal session wipe)
    if (subpath === '/revoke-all') {
      if (method !== 'POST') {
        return connectorJsonResponse(
          { error: 'method-not-allowed' },
          405,
          pinnedOrigin,
          { Allow: 'POST, OPTIONS' },
        );
      }
      const auth = authenticate();
      if (!auth.ok) return auth.response;

      revocationStore.revokeJti(auth.claims.jti, auth.claims.exp, now);
      revocationStore.revokePrincipal(auth.claims.tenantId, auth.claims.principalId, now);
      revocationStore.revokePrincipalExtension(
        auth.claims.tenantId,
        auth.claims.principalId,
        auth.claims.extensionId,
        now,
      );
      return connectorJsonResponse(
        {
          revoked: true,
          scope: 'principal',
          tenantId: auth.claims.tenantId,
          principalId: auth.claims.principalId,
          extensionId: auth.claims.extensionId,
          revokedAt: now,
        },
        200,
        pinnedOrigin,
      );
    }

    // 8. Fail-closed placeholders until BP02 port `veronica.client.browser_connector@1.0.0/mv3-agent-v1` is ratified
    if (subpath === '/events' || subpath === '/actions') {
      const allowedMethods = subpath === '/events' ? ['GET', 'POST'] : ['POST'];
      if (!allowedMethods.includes(method)) {
        return connectorJsonResponse(
          { error: 'method-not-allowed' },
          405,
          pinnedOrigin,
          { Allow: `${allowedMethods.join(', ')}, OPTIONS` },
        );
      }
      const auth = authenticate();
      if (!auth.ok) return auth.response;

      return connectorJsonResponse(
        {
          error: 'connector-upstream-not-configured',
          portRef: CONNECTOR_PORT_REF,
          classification: 'experimental',
          endpoint: `/api/connector${subpath}`,
        },
        501,
        pinnedOrigin,
      );
    }

    return connectorJsonResponse({ error: 'connector-route-not-found' }, 404, pinnedOrigin);
  };
}
