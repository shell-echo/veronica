import { createOidcTransaction } from '@/server/auth/oidcTransaction';
import { resolveAuthProvider } from '@/server/auth/resolveAuthProvider';

export const dynamic = 'force-dynamic';

export async function GET() {
  const provider = resolveAuthProvider();
  if (provider.id !== 'oidc' || !provider.getAuthorizationUrl) {
    return Response.json({ error: 'oidc-auth-mode-not-enabled' }, { status: 400 });
  }
  try {
    const { tx, codeChallenge, cookieHeader } = createOidcTransaction();
    const authUrl = await provider.getAuthorizationUrl(tx.state, tx.nonce, codeChallenge);
    return new Response(null, {
      status: 302,
      headers: {
        Location: authUrl,
        'Set-Cookie': cookieHeader,
        'Cache-Control': 'no-store, private',
      },
    });
  } catch {
    return Response.json({ error: 'oidc-start-failed' }, { status: 502 });
  }
}
