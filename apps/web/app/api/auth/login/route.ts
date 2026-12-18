import { resolveAuthProvider } from '@/server/auth/resolveAuthProvider';
import {
  buildSessionCookieHeader,
  createSignedSessionToken,
  deriveCsrfToken,
  verifySameOrigin,
} from '@/server/auth/session';

export const dynamic = 'force-dynamic';

export async function POST(request: Request) {
  const originCheck = verifySameOrigin(request);
  if (!originCheck.ok) {
    return Response.json({ error: originCheck.error }, { status: 403 });
  }
  const contentType = (request.headers.get('content-type') ?? '').toLowerCase();
  if (!contentType.includes('application/json')) {
    return Response.json({ error: 'login-content-type-must-be-json' }, { status: 415 });
  }

  let body: Record<string, unknown> = {};
  try {
    body = (await request.json()) as Record<string, unknown>;
  } catch {
    return Response.json({ error: 'invalid-json-body' }, { status: 400 });
  }

  const provider = resolveAuthProvider();
  try {
    const identity = await provider.authenticate({
      personaId: typeof body.personaId === 'string' ? body.personaId : undefined,
      tenantId: typeof body.tenantId === 'string' ? body.tenantId : undefined,
      principalId: typeof body.principalId === 'string' ? body.principalId : undefined,
      password: typeof body.password === 'string' ? body.password : undefined,
    });
    const { token, session } = createSignedSessionToken({
      tenantId: identity.tenantId,
      principalId: identity.principalId,
      displayName: identity.displayName,
      email: identity.email,
      provider: identity.provider,
      policyVersion: 1,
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
