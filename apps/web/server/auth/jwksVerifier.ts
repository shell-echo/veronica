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
}

const ALLOWED_ALGS = new Set(['RS256', 'ES256', 'EdDSA']);
const MIN_FORCE_REFRESH_INTERVAL_MS = 10_000;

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

export function createJwksIdTokenVerifier(jwksUri: string, cacheTtlMs = 5 * 60 * 1000) {
  let cachedKeys: JwksKeyEntry[] = [];
  let cacheExpiresAt = 0;
  let lastFetchAt = 0;

  async function fetchKeys(forceRefresh = false): Promise<JwksKeyEntry[]> {
    const nowMs = Date.now();
    if (!forceRefresh && cachedKeys.length > 0 && nowMs < cacheExpiresAt) {
      return cachedKeys;
    }
    if (forceRefresh && cachedKeys.length > 0 && nowMs - lastFetchAt < MIN_FORCE_REFRESH_INTERVAL_MS) {
      return cachedKeys;
    }
    const res = await fetch(jwksUri, { cache: 'no-store' });
    if (!res.ok) {
      throw new Error(`oidc-jwks-fetch-failed:${res.status}`);
    }
    const body = (await res.json()) as { keys?: unknown };
    if (!body || !Array.isArray(body.keys)) {
      throw new Error('oidc-jwks-invalid-payload');
    }
    cachedKeys = body.keys.filter(
      (k): k is JwksKeyEntry =>
        Boolean(k && typeof k === 'object') && (!('use' in k) || !k.use || k.use === 'sig'),
    );
    lastFetchAt = nowMs;
    cacheExpiresAt = nowMs + cacheTtlMs;
    return cachedKeys;
  }

  return async function verifyIdToken(idToken: string, ctx: VerifyIdTokenContext): Promise<Record<string, unknown>> {
    const parts = idToken.split('.');
    if (parts.length !== 3 || !parts[0]) {
      throw new Error('oidc-id-token-malformed');
    }
    const header = decodeB64UrlJson(parts[0]);
    const kid = typeof header.kid === 'string' ? header.kid : undefined;

    let keys = await fetchKeys(false);
    let candidate = kid ? keys.find((k) => k.kid === kid) : keys[0];
    if (!candidate && kid) {
      keys = await fetchKeys(true);
      candidate = keys.find((k) => k.kid === kid);
    }
    if (!candidate) {
      throw new Error('oidc-jwks-key-not-found');
    }
    return verifyJwtWithJwk(idToken, candidate, ctx);
  };
}
