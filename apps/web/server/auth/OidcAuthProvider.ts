import type { AuthProvider, VerifiedIdentity } from './AuthProvider.ts';
import {
  OIDC_FETCH_TIMEOUT_MS,
  composeTimeoutSignal,
  createJwksIdTokenVerifier,
} from './jwksVerifier.ts';

const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
const DEFAULT_DISCOVERY_TTL_MS = 5 * 60 * 1000;
const DEFAULT_CALLBACK_BUDGET_MS = 20_000;
const MAX_DISCOVERY_CACHE_ENTRIES = 64;

export interface OidcProviderOptions {
  issuerUrl: string;
  clientId: string;
  clientSecret: string;
  redirectUri: string;
  tenantClaim?: string;
  principalClaim?: string;
  defaultTenantId?: string;
  scopes?: string[];
  fetchTimeoutMs?: number;
  callbackBudgetMs?: number;
  discoveryTtlMs?: number;
  /**
   * Required cryptographic ID token verifier (e.g. JWKS verification via `jose`).
   * Must validate signature, `iss`, `aud`, `exp`, and `nonce === expectedNonce` and return verified claims.
   */
  verifyIdToken?: (
    idToken: string,
    ctx: { issuer: string; clientId: string; expectedNonce: string; signal?: AbortSignal },
  ) => Promise<Record<string, unknown>>;
}

interface OidcDiscoveryDoc {
  issuer: string;
  authorization_endpoint: string;
  token_endpoint: string;
  userinfo_endpoint: string;
  jwks_uri?: string;
}

interface DiscoveryCacheEntry {
  doc: OidcDiscoveryDoc;
  expiresAt: number;
}

// Process-level singleton discovery cache & single-flight map keyed by normalized issuer URL (P1-23)
const processDiscoveryCache = new Map<string, DiscoveryCacheEntry>();
const processDiscoveryInflight = new Map<string, Promise<OidcDiscoveryDoc>>();

export function resetOidcDiscoveryCacheForTests(): void {
  processDiscoveryCache.clear();
  processDiscoveryInflight.clear();
}

function sanitizeDurationMs(value: number | undefined, fallback: number, min: number): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return Math.max(min, fallback);
  }
  return Math.max(min, Math.floor(value));
}

function isAbortOrTimeoutError(err: unknown): boolean {
  return (
    err instanceof Error &&
    (err.name === 'TimeoutError' ||
      err.name === 'AbortError' ||
      err.message.includes('timeout') ||
      err.message.includes('aborted'))
  );
}

function awaitWithBudget<T>(promise: Promise<T>, budgetSignal: AbortSignal): Promise<T> {
  if (budgetSignal.aborted) {
    void promise.catch(() => {});
    return Promise.reject(new Error('oidc-callback-timeout'));
  }
  return new Promise<T>((resolve, reject) => {
    const onAbort = () => {
      void promise.catch(() => {});
      reject(new Error('oidc-callback-timeout'));
    };
    budgetSignal.addEventListener('abort', onAbort, { once: true });
    promise.then(
      (value) => {
        budgetSignal.removeEventListener('abort', onAbort);
        resolve(value);
      },
      (err) => {
        budgetSignal.removeEventListener('abort', onAbort);
        if (budgetSignal.aborted) {
          reject(new Error('oidc-callback-timeout'));
        } else {
          reject(err);
        }
      },
    );
  });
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
  const tenantClaim = options.tenantClaim ?? 'tenant_id';
  const principalClaim = options.principalClaim ?? 'sub';
  const scopes = options.scopes ?? ['openid', 'profile', 'email'];
  const fetchTimeoutMs = sanitizeDurationMs(options.fetchTimeoutMs, OIDC_FETCH_TIMEOUT_MS, 50);
  const callbackBudgetMs = sanitizeDurationMs(options.callbackBudgetMs, DEFAULT_CALLBACK_BUDGET_MS, 50);
  const discoveryTtlMs = sanitizeDurationMs(options.discoveryTtlMs, DEFAULT_DISCOVERY_TTL_MS, 1000);

  async function discover(parentSignal?: AbortSignal): Promise<OidcDiscoveryDoc> {
    if (parentSignal?.aborted) {
      throw new Error('oidc-callback-timeout');
    }
    const expectedIssuer = validateOidcEndpointUrl(options.issuerUrl, 'issuer').replace(/\/+$/, '');
    const nowMs = Date.now();
    const cached = processDiscoveryCache.get(expectedIssuer);
    if (cached && cached.expiresAt > nowMs) {
      processDiscoveryCache.delete(expectedIssuer);
      processDiscoveryCache.set(expectedIssuer, cached);
      return cached.doc;
    }

    let inflight = processDiscoveryInflight.get(expectedIssuer);
    if (!inflight) {
      const wellKnown = `${expectedIssuer}/.well-known/openid-configuration`;
      inflight = (async (): Promise<OidcDiscoveryDoc> => {
        const discoverySignal = composeTimeoutSignal(fetchTimeoutMs);
        let raw: Partial<OidcDiscoveryDoc>;
        try {
          const res = await fetch(wellKnown, {
            cache: 'no-store',
            signal: discoverySignal,
          });
          if (!res.ok) {
            throw new Error(`oidc-discovery-failed:${res.status}`);
          }
          raw = (await res.json()) as Partial<OidcDiscoveryDoc>;
        } catch (err) {
          if (discoverySignal.aborted || isAbortOrTimeoutError(err)) {
            throw new Error('oidc-discovery-timeout');
          }
          throw err;
        }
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
        while (processDiscoveryCache.size >= MAX_DISCOVERY_CACHE_ENTRIES) {
          const oldest = processDiscoveryCache.keys().next().value;
          if (oldest === undefined) break;
          processDiscoveryCache.delete(oldest);
        }
        processDiscoveryCache.set(expectedIssuer, {
          doc: validated,
          expiresAt: Date.now() + discoveryTtlMs,
        });
        return validated;
      })();
      processDiscoveryInflight.set(expectedIssuer, inflight);
      const clearInflight = () => {
        if (processDiscoveryInflight.get(expectedIssuer) === inflight) {
          processDiscoveryInflight.delete(expectedIssuer);
        }
      };
      void inflight.then(clearInflight, clearInflight);
    }

    if (!parentSignal) return inflight;
    return awaitWithBudget(inflight, parentSignal);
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
      // P1-23: Enforce total callback wall-clock budget across discovery + token + JWKS + userinfo
      const deadlineAt = performance.now() + callbackBudgetMs;
      const budgetController = new AbortController();
      const budgetTimer = setTimeout(() => {
        budgetController.abort(new Error('oidc-callback-timeout'));
      }, callbackBudgetMs);
      budgetTimer.unref?.();
      const budgetSignal = budgetController.signal;

      const checkBudget = (): number => {
        const remainingMs = deadlineAt - performance.now();
        if (budgetSignal.aborted || remainingMs <= 0) {
          if (!budgetSignal.aborted) {
            budgetController.abort(new Error('oidc-callback-timeout'));
          }
          throw new Error('oidc-callback-timeout');
        }
        return remainingMs;
      };

      const fetchJsonWithinBudget = async <T>(
        url: string,
        init: Omit<RequestInit, 'signal'>,
        stepTimeoutCode: string,
        httpErrorPrefix: string,
      ): Promise<T> => {
        const remainingMs = checkBudget();
        const useStepTimer = fetchTimeoutMs < remainingMs;
        let stepController: AbortController | undefined;
        let stepTimer: ReturnType<typeof setTimeout> | undefined;
        let removeBudgetListener: (() => void) | undefined;
        let signal: AbortSignal;

        if (useStepTimer) {
          stepController = new AbortController();
          stepTimer = setTimeout(() => {
            stepController!.abort(new Error(stepTimeoutCode));
          }, fetchTimeoutMs);
          stepTimer.unref?.();
          if (typeof AbortSignal.any === 'function') {
            signal = AbortSignal.any([stepController.signal, budgetSignal]);
          } else {
            const onBudgetAbort = () => stepController!.abort(budgetSignal.reason);
            budgetSignal.addEventListener('abort', onBudgetAbort, { once: true });
            removeBudgetListener = () => budgetSignal.removeEventListener('abort', onBudgetAbort);
            signal = stepController.signal;
          }
        } else {
          // Per-step timeout cannot fire before total callback budget expires;
          // bind directly to budgetSignal so no twin timer races at the same deadline.
          signal = budgetSignal;
        }

        try {
          const res = await fetch(url, { ...init, signal });
          if (!res.ok) {
            throw new Error(`${httpErrorPrefix}:${res.status}`);
          }
          return (await res.json()) as T;
        } catch (err) {
          if (budgetSignal.aborted) {
            throw new Error('oidc-callback-timeout');
          }
          if (stepController?.signal.aborted) {
            throw new Error(performance.now() >= deadlineAt ? 'oidc-callback-timeout' : stepTimeoutCode);
          }
          if (isAbortOrTimeoutError(err)) {
            throw new Error(performance.now() >= deadlineAt ? 'oidc-callback-timeout' : stepTimeoutCode);
          }
          throw err;
        } finally {
          if (stepTimer !== undefined) {
            clearTimeout(stepTimer);
          }
          removeBudgetListener?.();
        }
      };

      try {
        checkBudget();
        let doc: OidcDiscoveryDoc;
        try {
          doc = await discover(budgetSignal);
        } catch (err) {
          if (budgetSignal.aborted || (isAbortOrTimeoutError(err) && performance.now() >= deadlineAt)) {
            throw new Error('oidc-callback-timeout');
          }
          throw err;
        }

        let verifier = options.verifyIdToken;
        if (!verifier) {
          if (!doc.jwks_uri) {
            throw new Error('oidc-jwks-uri-missing');
          }
          verifier = createJwksIdTokenVerifier(doc.jwks_uri, 5 * 60 * 1000, {
            issuer: doc.issuer || options.issuerUrl,
            fetchTimeoutMs,
          });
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

        const tokenBody = await fetchJsonWithinBudget<{ access_token?: string; id_token?: string }>(
          doc.token_endpoint,
          {
            method: 'POST',
            headers: { 'content-type': 'application/x-www-form-urlencoded' },
            body: tokenParams,
          },
          'oidc-token-exchange-timeout',
          'oidc-token-exchange-failed',
        );
        if (!tokenBody.access_token || !tokenBody.id_token) {
          throw new Error('oidc-tokens-missing');
        }

        checkBudget();
        let verifiedIdClaims: Record<string, unknown>;
        try {
          verifiedIdClaims = await awaitWithBudget(
            verifier(tokenBody.id_token, {
              issuer: doc.issuer || options.issuerUrl,
              clientId: options.clientId,
              expectedNonce,
              signal: budgetSignal,
            }),
            budgetSignal,
          );
        } catch (err) {
          if (budgetSignal.aborted || (isAbortOrTimeoutError(err) && performance.now() >= deadlineAt)) {
            throw new Error('oidc-callback-timeout');
          }
          throw err;
        }
        if (verifiedIdClaims.nonce !== expectedNonce) {
          throw new Error('oidc-id-token-nonce-mismatch');
        }

        const userinfo = await fetchJsonWithinBudget<Record<string, unknown>>(
          doc.userinfo_endpoint,
          {
            headers: { authorization: `Bearer ${tokenBody.access_token}` },
          },
          'oidc-userinfo-timeout',
          'oidc-userinfo-failed',
        );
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
      } finally {
        clearTimeout(budgetTimer);
      }
    },
  };
}
