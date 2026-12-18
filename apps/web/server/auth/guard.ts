import { readSessionFromRequest, verifyCsrfRequest, type StudioSession } from './session';

export interface GuardResult {
  session: StudioSession;
}

/**
 * Enforce authenticated BFF session + Origin/CSRF verification on state-changing requests.
 */
export function requireAuthenticatedRequest(
  request: Request,
  options?: { requireCsrf?: boolean },
): { ok: true; session: StudioSession } | { ok: false; response: Response } {
  const session = readSessionFromRequest(request);
  if (!session) {
    return {
      ok: false,
      response: Response.json({ error: 'studio-unauthenticated' }, { status: 401 }),
    };
  }
  const method = request.method.toUpperCase();
  const needCsrf = options?.requireCsrf ?? !['GET', 'HEAD', 'OPTIONS'].includes(method);
  if (needCsrf) {
    const csrf = verifyCsrfRequest(request, session);
    if (!csrf.ok) {
      return {
        ok: false,
        response: Response.json({ error: csrf.error }, { status: 403 }),
      };
    }
  }
  return { ok: true, session };
}
