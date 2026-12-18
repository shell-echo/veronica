import type { AuthProvider, VerifiedIdentity } from './AuthProvider';
import { createJwksIdTokenVerifier } from './jwksVerifier';

const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

export interface OidcProviderOptions {
  issuerUrl: string;
  clientId: string;
  clientSecret: string;
  redirectUri: string;
  tenantClaim?: string;
  principalClaim?: string;
  defaultTenantId?: string;
  scopes?: string[];
  /**
   * Required cryptographic ID token verifier (e.g. JWKS verification via `jose`).
   * Must validate signature, `iss`, `aud`, `exp`, and `nonce === expectedNonce` and return verified claims.
   */
  verifyIdToken?: (
    idToken: string,
    ctx: { issuer: string; clientId: string; expectedNonce: string },
  ) => Promise<Record<string, unknown>>;
}

interface OidcDiscoveryDoc {
  issuer: string;
  authorization_endpoint: string;
  token_endpoint: string;
  userinfo_endpoint: string;
  jwks_uri?: string;
}

function validateSafeIdentity(value: string, field: string): string {
  const cleaned = value.trim();
  if (!SAFE_ID_RE.test(cleaned) || cleaned.includes('..')) {
    throw new Error(`oidc-invalid-${field}`);
  }
  return cleaned;
}

function validateOidcEndpointUrl(rawUrl: unknown, field: string): string {
  if (typeof rawUrl !== 'string' || !rawUrl.trim()) {
    throw new Error(`oidc-discovery-invalid-${field}`);
  }
  let parsed: URL;
  try {
    parsed = new URL(rawUrl.trim());
  } catch {
    throw new Error(`oidc-discovery-invalid-${field}`);
  }
  const isLoopback =
    parsed.hostname === '127.0.0.1' || parsed.hostname === 'localhost' || parsed.hostname === '[::1]';
  const allowHttp = process.env.NODE_ENV !== 'production' && isLoopback;
  if (parsed.protocol !== 'https:' && !(parsed.protocol === 'http:' && allowHttp)) {
    throw new Error(`oidc-discovery-insecure-${field}`);
  }
  return parsed.toString();
}

/**
 * Standard OpenID Connect AuthProvider template (Okta, Entra ID, Keycloak, Google Workspace).
 *
 * Maps verified OIDC claims (`tenant_id` / `sub`) into a BFF `StudioSession`.
 * Veronica signing keys remain strictly server-side; the browser only receives an HttpOnly cookie.
 */
export function createOidcAuthProvider(options: OidcProviderOptions): AuthProvider {
  let cachedDiscovery: OidcDiscoveryDoc | null = null;
  let cachedJwksVerifier: ReturnType<typeof createJwksIdTokenVerifier> | null = null;
  const tenantClaim = options.tenantClaim ?? 'tenant_id';
  const principalClaim = options.principalClaim ?? 'sub';
  const scopes = options.scopes ?? ['openid', 'profile', 'email'];

  async function discover(): Promise<OidcDiscoveryDoc> {
    if (cachedDiscovery) return cachedDiscovery;
    const expectedIssuer = validateOidcEndpointUrl(options.issuerUrl, 'issuer').replace(/\/+$/, '');
    const wellKnown = `${expectedIssuer}/.well-known/openid-configuration`;
    const res = await fetch(wellKnown, { cache: 'no-store' });
    if (!res.ok) {
      throw new Error(`oidc-discovery-failed:${res.status}`);
    }
    const raw = (await res.json()) as Partial<OidcDiscoveryDoc>;
    const docIssuer = typeof raw.issuer === 'string' ? raw.issuer.trim().replace(/\/+$/, '') : '';
    if (!docIssuer || docIssuer !== expectedIssuer) {
      throw new Error('oidc-discovery-issuer-mismatch');
    }
    const validated: OidcDiscoveryDoc = {
      issuer: docIssuer,
      authorization_endpoint: validateOidcEndpointUrl(raw.authorization_endpoint, 'authorization-endpoint'),
      token_endpoint: validateOidcEndpointUrl(raw.token_endpoint, 'token-endpoint'),
      userinfo_endpoint: validateOidcEndpointUrl(raw.userinfo_endpoint, 'userinfo-endpoint'),
      jwks_uri: raw.jwks_uri ? validateOidcEndpointUrl(raw.jwks_uri, 'jwks-uri') : undefined,
    };
    cachedDiscovery = validated;
    return cachedDiscovery;
  }

  return {
    id: 'oidc',
    displayName: 'Enterprise OIDC / SSO',
    isDevelopmentMode: false,

    async authenticate(): Promise<VerifiedIdentity> {
      throw new Error('oidc-use-authorization-code-flow');
    },

    async getAuthorizationUrl(state: string, nonce: string, codeChallenge?: string): Promise<string> {
      const doc = await discover();
      const url = new URL(doc.authorization_endpoint);
      url.searchParams.set('response_type', 'code');
      url.searchParams.set('client_id', options.clientId);
      url.searchParams.set('redirect_uri', options.redirectUri);
      url.searchParams.set('scope', scopes.join(' '));
      url.searchParams.set('state', state);
      url.searchParams.set('nonce', nonce);
      if (codeChallenge) {
        url.searchParams.set('code_challenge', codeChallenge);
        url.searchParams.set('code_challenge_method', 'S256');
      }
      return url.toString();
    },

    async handleOidcCallback(code: string, expectedNonce: string, codeVerifier?: string): Promise<VerifiedIdentity> {
      if (!expectedNonce || !expectedNonce.trim()) {
        throw new Error('oidc-expected-nonce-required');
      }
      const doc = await discover();
      let verifier = options.verifyIdToken;
      if (!verifier) {
        if (!doc.jwks_uri) {
          throw new Error('oidc-jwks-uri-missing');
        }
        if (!cachedJwksVerifier) {
          cachedJwksVerifier = createJwksIdTokenVerifier(doc.jwks_uri);
        }
        verifier = cachedJwksVerifier;
      }
      const tokenParams = new URLSearchParams({
        grant_type: 'authorization_code',
        code,
        redirect_uri: options.redirectUri,
        client_id: options.clientId,
        client_secret: options.clientSecret,
      });
      if (codeVerifier) {
        tokenParams.set('code_verifier', codeVerifier);
      }
      const tokenRes = await fetch(doc.token_endpoint, {
        method: 'POST',
        headers: { 'content-type': 'application/x-www-form-urlencoded' },
        body: tokenParams,
      });
      if (!tokenRes.ok) {
        throw new Error(`oidc-token-exchange-failed:${tokenRes.status}`);
      }
      const tokenBody = (await tokenRes.json()) as { access_token?: string; id_token?: string };
      if (!tokenBody.access_token || !tokenBody.id_token) {
        throw new Error('oidc-tokens-missing');
      }
      const verifiedIdClaims = await verifier(tokenBody.id_token, {
        issuer: doc.issuer || options.issuerUrl,
        clientId: options.clientId,
        expectedNonce,
      });
      if (verifiedIdClaims.nonce !== expectedNonce) {
        throw new Error('oidc-id-token-nonce-mismatch');
      }
      const infoRes = await fetch(doc.userinfo_endpoint, {
        headers: { authorization: `Bearer ${tokenBody.access_token}` },
      });
      if (!infoRes.ok) {
        throw new Error(`oidc-userinfo-failed:${infoRes.status}`);
      }
      const userinfo = (await infoRes.json()) as Record<string, unknown>;
      const idSub = typeof verifiedIdClaims.sub === 'string' ? verifiedIdClaims.sub.trim() : '';
      const infoSub = typeof userinfo.sub === 'string' ? userinfo.sub.trim() : '';
      if (!idSub || !infoSub || infoSub !== idSub) {
        throw new Error('oidc-userinfo-sub-mismatch');
      }
      const claims: Record<string, unknown> = { ...userinfo, ...verifiedIdClaims };
      const rawTenant = String(claims[tenantClaim] ?? options.defaultTenantId ?? '').trim();
      const rawPrincipal = String(claims[principalClaim] ?? '').trim();
      if (!rawTenant || !rawPrincipal) {
        throw new Error('oidc-identity-claims-missing');
      }
      const tenantId = validateSafeIdentity(rawTenant, 'tenant-id');
      const principalId = validateSafeIdentity(rawPrincipal, 'principal-id');
      return {
        tenantId,
        principalId,
        displayName: String(claims.name ?? principalId),
        email: String(claims.email ?? `${principalId}@${tenantId}`),
        provider: 'oidc',
      };
    },
  };
}
