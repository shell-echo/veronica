import { createPublicKey, verify as cryptoVerify, type JsonWebKeyInput } from 'node:crypto';

export type JwksKeyEntry = JsonWebKeyInput['key'] & {
  kid?: string;
  use?: string;
  alg?: string;
  kty?: string;
  crv?: string;
};

export interface VerifyIdTokenContext {
  issuer: string;
  clientId: string;
  expectedNonce: string;
  nowSeconds?: number;
  clockSkewSeconds?: number;
  signal?: AbortSignal;
}

export interface JwksVerifierOptions {
  issuer?: string;
  fetchTimeoutMs?: number;
  forceRefreshCooldownMs?: number;
  negativeKidTtlMs?: number;
  nowFn?: () => number;
}

const ALLOWED_ALGS = new Set(['RS256', 'ES256', 'EdDSA']);
export const OIDC_FETCH_TIMEOUT_MS = 10_000;
const MIN_FORCE_REFRESH_INTERVAL_MS = 10_000;
const DEFAULT_NEGATIVE_KID_TTL_MS = 30_000;
const MAX_NEGATIVE_KIDS_PER_ISSUER = 256;
const MAX_JWKS_CACHE_ENTRIES = 64;

function sanitizeDurationMs(value: number | undefined, fallback: number, min: number): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return Math.max(min, fallback);
  }
  return Math.max(min, Math.floor(value));
}

export function composeTimeoutSignal(timeoutMs: number, parentSignal?: AbortSignal): AbortSignal {
  const safeTimeout = sanitizeDurationMs(timeoutMs, OIDC_FETCH_TIMEOUT_MS, 1);
  const timerSignal = AbortSignal.timeout(safeTimeout);
  if (!parentSignal) return timerSignal;
  if (typeof AbortSignal.any === 'function') {
    return AbortSignal.any([timerSignal, parentSignal]);
  }
  return parentSignal.aborted ? parentSignal : timerSignal;
}

interface JwksCacheState {
  cachedKeys: JwksKeyEntry[];
  cacheExpiresAt: number;
  lastForceRefreshAt: number;
  inflightFetch: Promise<JwksKeyEntry[]> | null;
  negativeKids: Map<string, number>;
}

const processJwksCache = new Map<string, JwksCacheState>();

function getOrCreateJwksCacheState(issuer: string, jwksUri: string): JwksCacheState {
  const normIssuer = issuer.trim().replace(/\/+$/, '');
  const cacheKey = `${normIssuer}\0${jwksUri.trim()}`;
  const existing = processJwksCache.get(cacheKey);
  if (existing) {
    processJwksCache.delete(cacheKey);
    processJwksCache.set(cacheKey, existing);
    return existing;
  }
  while (processJwksCache.size >= MAX_JWKS_CACHE_ENTRIES) {
    const oldest = processJwksCache.keys().next().value;
    if (oldest === undefined) break;
    processJwksCache.delete(oldest);
  }
  const fresh: JwksCacheState = {
    cachedKeys: [],
    cacheExpiresAt: 0,
    lastForceRefreshAt: 0,
    inflightFetch: null,
    negativeKids: new Map(),
  };
  processJwksCache.set(cacheKey, fresh);
  return fresh;
}

export function resetJwksCacheForTests(): void {
  processJwksCache.clear();
}

function decodeB64UrlJson(segment: string): Record<string, unknown> {
  const raw = Buffer.from(segment, 'base64url').toString('utf8');
  const parsed = JSON.parse(raw);
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('oidc-jwt-segment-not-object');
  }
  return parsed as Record<string, unknown>;
}

function assertJwkCompatibleWithAlg(alg: string, jwk: JwksKeyEntry, asymmetricKeyType: string | undefined): void {
  if (jwk.use && jwk.use !== 'sig') {
    throw new Error('oidc-jwk-not-for-signing');
  }
  if (jwk.alg && jwk.alg !== alg) {
    throw new Error('oidc-jwk-alg-mismatch');
  }
  if (alg === 'RS256') {
    if (jwk.kty !== 'RSA' || asymmetricKeyType !== 'rsa') {
      throw new Error('oidc-jwk-key-type-mismatch');
    }
    return;
  }
  if (alg === 'ES256') {
    if (jwk.kty !== 'EC' || jwk.crv !== 'P-256' || asymmetricKeyType !== 'ec') {
      throw new Error('oidc-jwk-key-type-mismatch');
    }
    return;
  }
  if (alg === 'EdDSA') {
    if (
      jwk.kty !== 'OKP' ||
      (jwk.crv !== 'Ed25519' && jwk.crv !== 'Ed448') ||
      (asymmetricKeyType !== 'ed25519' && asymmetricKeyType !== 'ed448')
    ) {
      throw new Error('oidc-jwk-key-type-mismatch');
    }
    return;
  }
  throw new Error(`oidc-id-token-unsupported-alg:${alg}`);
}

/**
 * Pure-Node (`node:crypto`) OIDC ID token verifier supporting RS256, ES256, and EdDSA.
 *
 * Strictly binds JWT `alg` to JWK `kty`/`crv`/`alg`/`asymmetricKeyType` and rejects `alg=none`,
 * HMAC algorithm confusion (`HS*`), expired tokens, `iss`/`aud`/`azp` mismatches, and nonce
 * mismatches fail-closed with zero third-party JWT dependencies.
 */
export function verifyJwtWithJwk(
  idToken: string,
  jwk: JwksKeyEntry,
  ctx: VerifyIdTokenContext,
): Record<string, unknown> {
  if (!ctx.expectedNonce || !ctx.expectedNonce.trim()) {
    throw new Error('oidc-expected-nonce-required');
  }
  const parts = idToken.split('.');
  if (parts.length !== 3 || !parts[0] || !parts[1] || !parts[2]) {
    throw new Error('oidc-id-token-malformed');
  }
  const [headerB64, payloadB64, sigB64] = parts;
  const header = decodeB64UrlJson(headerB64);
  const alg = typeof header.alg === 'string' ? header.alg : '';
  if (!ALLOWED_ALGS.has(alg)) {
    throw new Error(`oidc-id-token-unsupported-alg:${alg || 'missing'}`);
  }

  const pubKey = createPublicKey({ key: jwk, format: 'jwk' });
  assertJwkCompatibleWithAlg(alg, jwk, pubKey.asymmetricKeyType);

  const signingInput = Buffer.from(`${headerB64}.${payloadB64}`, 'utf8');
  const sigBuf = Buffer.from(sigB64, 'base64url');

  let verified = false;
  if (alg === 'RS256') {
    verified = cryptoVerify('sha256', signingInput, pubKey, sigBuf);
  } else if (alg === 'ES256') {
    verified = cryptoVerify('sha256', signingInput, { key: pubKey, dsaEncoding: 'ieee-p1363' }, sigBuf);
  } else if (alg === 'EdDSA') {
    verified = cryptoVerify(null, signingInput, pubKey, sigBuf);
  }
  if (!verified) {
    throw new Error('oidc-id-token-signature-invalid');
  }

  const claims = decodeB64UrlJson(payloadB64);
  const now = ctx.nowSeconds ?? Math.floor(Date.now() / 1000);
  const skew = ctx.clockSkewSeconds ?? 60;

  const iss = typeof claims.iss === 'string' ? claims.iss.replace(/\/+$/, '') : '';
  const expectedIss = ctx.issuer.replace(/\/+$/, '');
  if (!iss || iss !== expectedIss) {
    throw new Error('oidc-id-token-issuer-mismatch');
  }

  const aud = claims.aud;
  const audIsMulti = Array.isArray(aud) && aud.length > 1;
  const audOk =
    (typeof aud === 'string' && aud === ctx.clientId) ||
    (Array.isArray(aud) && aud.some((a) => a === ctx.clientId));
  if (!audOk) {
    throw new Error('oidc-id-token-audience-mismatch');
  }
  // OIDC Core 1.0 §3.1.3.7: azp is required if aud has multiple values, and if present must equal client_id.
  if (audIsMulti && claims.azp !== ctx.clientId) {
    throw new Error('oidc-id-token-azp-mismatch');
  }
  if (claims.azp !== undefined && claims.azp !== ctx.clientId) {
    throw new Error('oidc-id-token-azp-mismatch');
  }

  if (typeof claims.exp !== 'number' || !Number.isFinite(claims.exp) || claims.exp <= now - skew) {
    throw new Error('oidc-id-token-expired');
  }
  if (claims.nbf !== undefined) {
    if (typeof claims.nbf !== 'number' || !Number.isFinite(claims.nbf) || claims.nbf > now + skew) {
      throw new Error('oidc-id-token-not-yet-valid');
    }
  }
  if (typeof claims.nonce !== 'string' || claims.nonce !== ctx.expectedNonce) {
    throw new Error('oidc-id-token-nonce-mismatch');
  }

  return claims;
}

function awaitWithSignal<T>(promise: Promise<T>, signal?: AbortSignal): Promise<T> {
  if (!signal) return promise;
  if (signal.aborted) {
    return Promise.reject(signal.reason ?? new Error('oidc-jwks-fetch-aborted'));
  }
  return new Promise<T>((resolve, reject) => {
    const onAbort = () => {
      reject(signal.reason ?? new Error('oidc-jwks-fetch-aborted'));
    };
    signal.addEventListener('abort', onAbort, { once: true });
    promise.then(
      (val) => {
        signal.removeEventListener('abort', onAbort);
        resolve(val);
      },
      (err) => {
        signal.removeEventListener('abort', onAbort);
        reject(err);
      },
    );
  });
}

export function createJwksIdTokenVerifier(
  jwksUri: string,
  cacheTtlMs = 5 * 60 * 1000,
  options: JwksVerifierOptions = {},
) {
  const fetchTimeoutMs = sanitizeDurationMs(options.fetchTimeoutMs, OIDC_FETCH_TIMEOUT_MS, 50);
  const forceRefreshCooldownMs = sanitizeDurationMs(
    options.forceRefreshCooldownMs,
    MIN_FORCE_REFRESH_INTERVAL_MS,
    0,
  );
  const negativeKidTtlMs = sanitizeDurationMs(options.negativeKidTtlMs, DEFAULT_NEGATIVE_KID_TTL_MS, 0);
  const nowFn = options.nowFn ?? (() => Date.now());

  async function fetchKeys(
    state: JwksCacheState,
    forceRefresh: boolean,
    parentSignal?: AbortSignal,
  ): Promise<{ keys: JwksKeyEntry[]; fetchedFresh: boolean }> {
    const nowMs = nowFn();
    if (!forceRefresh && state.cachedKeys.length > 0 && nowMs < state.cacheExpiresAt) {
      return { keys: state.cachedKeys, fetchedFresh: false };
    }
    if (
      forceRefresh &&
      state.cachedKeys.length > 0 &&
      state.lastForceRefreshAt > 0 &&
      nowMs - state.lastForceRefreshAt < forceRefreshCooldownMs
    ) {
      return { keys: state.cachedKeys, fetchedFresh: false };
    }
    if (state.inflightFetch) {
      const keys = await awaitWithSignal(state.inflightFetch, parentSignal);
      return { keys, fetchedFresh: true };
    }
    if (parentSignal?.aborted) {
      throw new Error('oidc-jwks-fetch-timeout');
    }

    const fetchPromise = (async (): Promise<JwksKeyEntry[]> => {
      const signal = composeTimeoutSignal(fetchTimeoutMs);
      let body: { keys?: unknown };
      try {
        const res = await fetch(jwksUri, { cache: 'no-store', signal });
        if (!res.ok) {
          throw new Error(`oidc-jwks-fetch-failed:${res.status}`);
        }
        body = (await res.json()) as { keys?: unknown };
      } catch (err) {
        if (
          signal.aborted ||
          (err instanceof Error && (err.name === 'TimeoutError' || err.name === 'AbortError'))
        ) {
          throw new Error('oidc-jwks-fetch-timeout');
        }
        throw err;
      }
      if (!body || !Array.isArray(body.keys)) {
        throw new Error('oidc-jwks-invalid-payload');
      }
      const validKeys = body.keys.filter(
        (k): k is JwksKeyEntry =>
          Boolean(k && typeof k === 'object') && (!('use' in k) || !k.use || k.use === 'sig'),
      );
      const completedAt = nowFn();
      state.cachedKeys = validKeys;
      state.cacheExpiresAt = completedAt + cacheTtlMs;
      if (forceRefresh) {
        state.lastForceRefreshAt = completedAt;
      }
      // Clear any previously negative-cached kid that has now appeared in a fresh JWKS response
      for (const k of validKeys) {
        if (typeof k.kid === 'string' && k.kid) {
          state.negativeKids.delete(k.kid);
        }
      }
      return validKeys;
    })();

    state.inflightFetch = fetchPromise;
    const clearInflight = () => {
      if (state.inflightFetch === fetchPromise) {
        state.inflightFetch = null;
      }
    };
    void fetchPromise.then(clearInflight, clearInflight);
    const keys = await awaitWithSignal(fetchPromise, parentSignal);
    return { keys, fetchedFresh: true };
  }

  return async function verifyIdToken(idToken: string, ctx: VerifyIdTokenContext): Promise<Record<string, unknown>> {
    const parts = idToken.split('.');
    if (parts.length !== 3 || !parts[0]) {
      throw new Error('oidc-id-token-malformed');
    }
    const header = decodeB64UrlJson(parts[0]);
    const kid = typeof header.kid === 'string' && header.kid.trim() ? header.kid.trim() : undefined;
    const issuerKey = ctx.issuer || options.issuer || '';
    const state = getOrCreateJwksCacheState(issuerKey, jwksUri);

    const nowMs = nowFn();
    if (kid) {
      const negExp = state.negativeKids.get(kid);
      if (negExp !== undefined) {
        if (negExp > nowMs) {
          throw new Error('oidc-jwks-key-not-found');
        }
        state.negativeKids.delete(kid);
      }
    }

    let { keys, fetchedFresh } = await fetchKeys(state, false, ctx.signal);
    let candidate = kid ? keys.find((k) => k.kid === kid) : keys[0];
    if (!candidate && kid) {
      if (!fetchedFresh) {
        const refreshed = await fetchKeys(state, true, ctx.signal);
        keys = refreshed.keys;
        fetchedFresh = refreshed.fetchedFresh;
        candidate = keys.find((k) => k.kid === kid);
      }
      // P1-23: Negative-cache unknown `kid` ONLY after a successful fresh JWKS response confirms absence
      if (!candidate && fetchedFresh && negativeKidTtlMs > 0) {
        const recordNow = nowFn();
        for (const [k, exp] of state.negativeKids.entries()) {
          if (exp <= recordNow) state.negativeKids.delete(k);
        }
        while (state.negativeKids.size >= MAX_NEGATIVE_KIDS_PER_ISSUER) {
          const oldestKid = state.negativeKids.keys().next().value;
          if (oldestKid === undefined) break;
          state.negativeKids.delete(oldestKid);
        }
        state.negativeKids.set(kid, recordNow + negativeKidTtlMs);
      }
    }
    if (!candidate) {
      throw new Error('oidc-jwks-key-not-found');
    }
    return verifyJwtWithJwk(idToken, candidate, ctx);
  };
}
