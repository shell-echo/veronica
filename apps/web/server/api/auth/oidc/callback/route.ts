import { timingSafeEqual } from 'node:crypto';
import {
  buildClearOidcTransactionCookieHeader,
  verifyOidcTransactionFromRequest,
} from '@/server/auth/oidcTransaction';
import { resolveAuthProvider } from '@/server/auth/resolveAuthProvider';
import { buildSessionCookieHeader, createSignedSessionToken } from '@/server/auth/session';
import { veronicaPlatformRequest, veronicaTenantRequest } from '@/server/veronica/client';

export const dynamic = 'force-dynamic';

export async function GET(request: Request) {
  const provider = resolveAuthProvider();
  if (provider.id !== 'oidc' || !provider.handleOidcCallback) {
    return Response.json({ error: 'oidc-auth-mode-not-enabled' }, { status: 400 });
  }

  const url = new URL(request.url);
  const code = url.searchParams.get('code')?.trim() ?? '';
  const state = url.searchParams.get('state')?.trim() ?? '';
  const tx = verifyOidcTransactionFromRequest(request);
  const clearTx = buildClearOidcTransactionCookieHeader();

  if (!tx || !code || !state) {
    return Response.json(
      { error: 'oidc-callback-invalid-transaction' },
      { status: 400, headers: { 'Set-Cookie': clearTx, 'Cache-Control': 'no-store, private' } },
    );
  }
  const a = Buffer.from(state, 'utf8');
  const b = Buffer.from(tx.state, 'utf8');
  if (a.length !== b.length || !timingSafeEqual(a, b)) {
    return Response.json(
      { error: 'oidc-callback-state-mismatch' },
      { status: 403, headers: { 'Set-Cookie': clearTx, 'Cache-Control': 'no-store, private' } },
    );
  }

  try {
    const identity = await provider.handleOidcCallback(code, tx.nonce, tx.codeVerifier);
    let tenantPolicyVersion: number | undefined;
    let platformPolicyVersion: number | undefined;
    try {
      const [tRes, pRes] = await Promise.all([
        veronicaTenantRequest<{ policy_version?: number }>(
          { tenantId: identity.tenantId, principalId: identity.principalId },
          'GET',
          '/rbac/whoami',
        ),
        veronicaPlatformRequest<{ policy_version?: number }>(identity.principalId, 'GET', '/whoami'),
      ]);
      if (tRes.ok && typeof tRes.data.policy_version === 'number') {
        tenantPolicyVersion = tRes.data.policy_version;
      }
      if (pRes.ok && typeof pRes.data.policy_version === 'number') {
        platformPolicyVersion = pRes.data.policy_version;
      }
    } catch {
      // Upstream unreachable during callback; leave undefined so strict mode does not false-logout
    }

    const { token } = createSignedSessionToken({
      tenantId: identity.tenantId,
      principalId: identity.principalId,
      displayName: identity.displayName,
      email: identity.email,
      provider: 'oidc',
      policyVersion: (tenantPolicyVersion ?? 0) + (platformPolicyVersion ?? 0),
      tenantPolicyVersion,
      platformPolicyVersion,
    });

    const headers = new Headers({
      Location: '/workspace',
      'Cache-Control': 'no-store, private',
    });
    headers.append('Set-Cookie', clearTx);
    headers.append('Set-Cookie', buildSessionCookieHeader(token));
    return new Response(null, { status: 302, headers });
  } catch (err) {
    const rawMsg = err instanceof Error ? err.message : '';
    const safeMsg = rawMsg.startsWith('oidc-') ? rawMsg : 'oidc-callback-failed';
    return Response.json(
      { error: safeMsg },
      { status: 401, headers: { 'Set-Cookie': clearTx, 'Cache-Control': 'no-store, private' } },
    );
  }
}
