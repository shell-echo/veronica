import { requireAuthenticatedRequest } from '@/server/auth/guard';
import { buildClearSessionCookieHeader, revokeSession } from '@/server/auth/session';

export const dynamic = 'force-dynamic';

export async function POST(request: Request) {
  const guard = requireAuthenticatedRequest(request, { requireCsrf: true });
  if (!guard.ok) return guard.response;
  revokeSession(guard.session.sessionId, guard.session.expiresAt);
  return Response.json(
    { authenticated: false },
    {
      status: 200,
      headers: {
        'Set-Cookie': buildClearSessionCookieHeader(),
        'Cache-Control': 'no-store',
      },
    },
  );
}
