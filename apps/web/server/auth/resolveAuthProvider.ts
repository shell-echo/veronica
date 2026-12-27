import type { AuthProvider } from './AuthProvider.ts';
import { createLocalDevAuthProvider } from './LocalDevAuthProvider.ts';
import { createOidcAuthProvider } from './OidcAuthProvider.ts';

const cachedOidcProviders = new Map<string, AuthProvider>();
const MAX_CACHED_PROVIDERS = 16;

export function resetAuthProviderCacheForTests(): void {
  cachedOidcProviders.clear();
}

/**
 * Resolve the active BFF AuthProvider.
 *
 * - Default in development: `createLocalDevAuthProvider()` (preset demo personas).
 * - Production / SSO: set `STUDIO_AUTH_MODE=oidc` plus `OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`,
 *   `OIDC_CLIENT_SECRET`, and `OIDC_REDIRECT_URI` (or swap in a custom `AuthProvider` here).
 * - OIDC providers are cached at process level keyed by normalized config so discovery and
 *   `(issuer, jwksUri)` JWKS singletons persist across requests (P1-23).
 */
export function resolveAuthProvider(): AuthProvider {
  const rawMode = process.env.STUDIO_AUTH_MODE?.trim().toLowerCase();
  const mode = rawMode || (process.env.NODE_ENV === 'production' ? '' : 'local-dev');
  if (mode === 'oidc') {
    const issuerUrl = process.env.OIDC_ISSUER_URL?.trim() ?? '';
    const clientId = process.env.OIDC_CLIENT_ID?.trim() ?? '';
    const clientSecret = process.env.OIDC_CLIENT_SECRET?.trim() ?? '';
    const redirectUri = process.env.OIDC_REDIRECT_URI?.trim() ?? '';
    if (!issuerUrl || !clientId || !clientSecret || !redirectUri) {
      throw new Error('oidc-env-incomplete');
    }
    const tenantClaim = process.env.OIDC_TENANT_CLAIM?.trim() || 'tenant_id';
    const principalClaim = process.env.OIDC_PRINCIPAL_CLAIM?.trim() || 'sub';
    const defaultTenantId = process.env.OIDC_DEFAULT_TENANT_ID?.trim() || undefined;
    const cacheKey = JSON.stringify([
      issuerUrl.replace(/\/+$/, ''),
      clientId,
      clientSecret,
      redirectUri,
      tenantClaim,
      principalClaim,
      defaultTenantId ?? '',
    ]);
    const existing = cachedOidcProviders.get(cacheKey);
    if (existing) {
      cachedOidcProviders.delete(cacheKey);
      cachedOidcProviders.set(cacheKey, existing);
      return existing;
    }
    const provider = createOidcAuthProvider({
      issuerUrl,
      clientId,
      clientSecret,
      redirectUri,
      tenantClaim,
      principalClaim,
      defaultTenantId,
    });
    while (cachedOidcProviders.size >= MAX_CACHED_PROVIDERS) {
      const oldest = cachedOidcProviders.keys().next().value;
      if (oldest === undefined) break;
      cachedOidcProviders.delete(oldest);
    }
    cachedOidcProviders.set(cacheKey, provider);
    return provider;
  }
  if (mode === 'local-dev') {
    return createLocalDevAuthProvider();
  }
  throw new Error(`studio-auth-mode-unsupported:${mode || 'unset'}`);
}
