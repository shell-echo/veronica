import type { AuthProvider } from './AuthProvider';
import { createLocalDevAuthProvider } from './LocalDevAuthProvider';
import { createOidcAuthProvider } from './OidcAuthProvider';

/**
 * Resolve the active BFF AuthProvider.
 *
 * - Default in development: `createLocalDevAuthProvider()` (preset demo personas).
 * - Production / SSO: set `STUDIO_AUTH_MODE=oidc` plus `OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`,
 *   `OIDC_CLIENT_SECRET`, and `OIDC_REDIRECT_URI` (or swap in a custom `AuthProvider` here).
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
    return createOidcAuthProvider({
      issuerUrl,
      clientId,
      clientSecret,
      redirectUri,
      tenantClaim: process.env.OIDC_TENANT_CLAIM?.trim() || 'tenant_id',
      principalClaim: process.env.OIDC_PRINCIPAL_CLAIM?.trim() || 'sub',
      defaultTenantId: process.env.OIDC_DEFAULT_TENANT_ID?.trim() || undefined,
    });
  }
  if (mode === 'local-dev') {
    return createLocalDevAuthProvider();
  }
  throw new Error(`studio-auth-mode-unsupported:${mode || 'unset'}`);
}
