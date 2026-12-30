import {
  BASE_HANDOFF_JSON_HEADERS,
  HANDOFF_TOKEN_RE,
  defaultHandoffRateLimiter,
  handoffActorKey,
  handoffTokenPrefix,
} from '@/server/handoff/rateLimiter';
import { veronicaPublicHandoffRequest } from '@/server/veronica/client';

export const dynamic = 'force-dynamic';

type RouteContext = { params: Promise<{ token: string }> };

export async function POST(request: Request, context: RouteContext): Promise<Response> {
  const { token } = await context.params;
  if (!HANDOFF_TOKEN_RE.test(token)) {
    return Response.json({ error: 'handoff-not-found' }, { status: 404, headers: BASE_HANDOFF_JSON_HEADERS });
  }
  const rl = defaultHandoffRateLimiter.checkAndConsume({
    actorKey: handoffActorKey(request),
    tokenKey: handoffTokenPrefix(token),
    isUnlock: true,
  });
  if (!rl.ok) {
    return Response.json({ error: 'handoff-rate-limited' }, { status: 429, headers: BASE_HANDOFF_JSON_HEADERS });
  }
  try {
    const upstream = await veronicaPublicHandoffRequest('POST', token, '/prepare', { signal: request.signal });
    return Response.json(upstream.data, { status: upstream.status, headers: BASE_HANDOFF_JSON_HEADERS });
  } catch {
    return Response.json({ error: 'handoff-upstream-unavailable' }, { status: 502, headers: BASE_HANDOFF_JSON_HEADERS });
  }
}
