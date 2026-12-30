import { resolveAuthProvider } from '@/server/auth/resolveAuthProvider';
import {
  buildSessionCookieHeader,
  createSignedSessionToken,
  deriveCsrfToken,
  verifySameOrigin,
} from '@/server/auth/session';
import { readBoundedRequestJson } from '@/server/http/boundedBody';
import { veronicaPlatformRequest, veronicaTenantRequest } from '@/server/veronica/client';

export const dynamic = 'force-dynamic';

const MAX_LOGIN_BODY_BYTES = 16 * 1024; // 16 KiB hard cap (P1-09)

export async function POST(request: Request) {
  const originCheck = verifySameOrigin(request);
  if (!originCheck.ok) {
    return Response.json({ error: originCheck.error }, { status: 403 });
  }
  const contentType = (request.headers.get('content-type') ?? '').toLowerCase();
  if (!contentType.includes('application/json')) {
    return Response.json({ error: 'login-content-type-must-be-json' }, { status: 415 });
  }

  const readRes = await readBoundedRequestJson<Record<string, unknown>>(request, MAX_LOGIN_BODY_BYTES, {
    allowEmpty: false,
  });
  if (!readRes.ok) {
    return Response.json({ error: readRes.error }, { status: readRes.status });
  }
  if (!readRes.data || typeof readRes.data !== 'object' || Array.isArray(readRes.data)) {
    return Response.json({ error: 'invalid-json-body' }, { status: 400 });
  }
  const body = readRes.data;

  const provider = resolveAuthProvider();
  try {
    const identity = await provider.authenticate({
      personaId: typeof body.personaId === 'string' ? body.personaId : undefined,
      tenantId: typeof body.tenantId === 'string' ? body.tenantId : undefined,
      principalId: typeof body.principalId === 'string' ? body.principalId : undefined,
      password: typeof body.password === 'string' ? body.password : undefined,
    });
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
      // Upstream may still be starting; leave versions undefined so strict mode does not false-logout
    }
    const { token, session } = createSignedSessionToken({
      tenantId: identity.tenantId,
      principalId: identity.principalId,
      displayName: identity.displayName,
      email: identity.email,
      provider: identity.provider,
      policyVersion: (tenantPolicyVersion ?? 0) + (platformPolicyVersion ?? 0),
      tenantPolicyVersion,
      platformPolicyVersion,
    });
    const csrfToken = deriveCsrfToken(session);
    return Response.json(
      {
        authenticated: true,
        session: {
          tenantId: session.tenantId,
          principalId: session.principalId,
          displayName: session.displayName,
          email: session.email,
          provider: session.provider,
          expiresAt: session.expiresAt,
        },
        csrfToken,
      },
      {
        status: 200,
        headers: {
          'Set-Cookie': buildSessionCookieHeader(token),
          'Cache-Control': 'no-store, private',
        },
      },
    );
  } catch (err) {
    const msg = err instanceof Error ? err.message : 'authentication-failed';
    const status = msg.includes('disabled') ? 403 : 401;
    return Response.json({ error: msg }, { status, headers: { 'Cache-Control': 'no-store, private' } });
  }
}
