import { requireAuthenticatedRequest } from '@/server/auth/guard';
import { readBoundedRequestJson } from '@/server/http/boundedBody';
import { veronicaPlatformRequest } from '@/server/veronica/client';
import { sanitizeUpstreamSegments } from '@/server/veronica/identityBinding';

export const dynamic = 'force-dynamic';

type RouteContext = { params: Promise<{ path: string[] }> };

const MAX_PROXY_BODY_BYTES = 1024 * 1024;

async function handle(request: Request, context: RouteContext) {
  const guard = requireAuthenticatedRequest(request);
  if (!guard.ok) return guard.response;

  const { path } = await context.params;
  let segments: string[];
  try {
    segments = sanitizeUpstreamSegments(path);
  } catch (err) {
    return Response.json({ error: err instanceof Error ? err.message : 'invalid-path' }, { status: 400 });
  }

  const url = new URL(request.url);
  const subPathWithQuery = `/${segments.map(encodeURIComponent).join('/')}${url.search}`;

  const method = request.method.toUpperCase();
  let body: unknown = undefined;
  if (!['GET', 'HEAD'].includes(method)) {
    const readRes = await readBoundedRequestJson(request, MAX_PROXY_BODY_BYTES, { allowEmpty: true });
    if (!readRes.ok) {
      return Response.json({ error: readRes.error }, { status: readRes.status });
    }
    body = readRes.data;
  }

  try {
    const upstream = await veronicaPlatformRequest(guard.session.principalId, method, subPathWithQuery, body, {
      signal: request.signal,
    });
    return Response.json(upstream.data, {
      status: upstream.status,
      headers: { 'Cache-Control': 'no-store, private' },
    });
  } catch {
    return Response.json({ error: 'veronica-platform-upstream-unavailable' }, { status: 502 });
  }
}

export const GET = handle;
export const POST = handle;
export const PATCH = handle;
export const PUT = handle;
export const DELETE = handle;
