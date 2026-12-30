import {
  ALLOWED_HANDOFF_MEDIA_MIMES,
  HANDOFF_MEDIA_CAP_RE,
  HANDOFF_MEDIA_FILENAME_RE,
  defaultHandoffRateLimiter,
  handoffActorKey,
  handoffTokenPrefix,
} from '@/server/handoff/rateLimiter';
import { veronicaPublicHandoffMediaStream } from '@/server/veronica/client';

export const dynamic = 'force-dynamic';

type RouteContext = { params: Promise<{ cap: string; filename: string }> };

const MEDIA_BASE_HEADERS: Record<string, string> = {
  'Cache-Control': 'private, no-store',
  'X-Content-Type-Options': 'nosniff',
  'Cross-Origin-Resource-Policy': 'cross-origin',
  'Referrer-Policy': 'no-referrer',
  'X-Robots-Tag': 'noindex, nofollow',
};

async function handle(request: Request, context: RouteContext): Promise<Response> {
  const method = request.method.toUpperCase() === 'HEAD' ? 'HEAD' : 'GET';
  const { cap, filename } = await context.params;
  if (!HANDOFF_MEDIA_CAP_RE.test(cap) || !HANDOFF_MEDIA_FILENAME_RE.test(filename)) {
    return method === 'HEAD'
      ? new Response(null, { status: 404, headers: MEDIA_BASE_HEADERS })
      : Response.json({ error: 'handoff-media-not-found' }, { status: 404, headers: MEDIA_BASE_HEADERS });
  }

  const rl = defaultHandoffRateLimiter.checkAndConsume({
    actorKey: handoffActorKey(request),
    tokenKey: handoffTokenPrefix(cap),
    isUnlock: false,
  });
  if (!rl.ok) {
    return method === 'HEAD'
      ? new Response(null, { status: 429, headers: MEDIA_BASE_HEADERS })
      : Response.json({ error: 'handoff-rate-limited' }, { status: 429, headers: MEDIA_BASE_HEADERS });
  }

  try {
    const upstreamRes = await veronicaPublicHandoffMediaStream(method, cap, filename, {
      signal: request.signal,
      range: request.headers.get('range'),
    });
    if (upstreamRes.status >= 400 && upstreamRes.status !== 416) {
      try {
        await upstreamRes.body?.cancel();
      } catch {
        // ignore cancel error
      }
      return method === 'HEAD'
        ? new Response(null, { status: upstreamRes.status, headers: MEDIA_BASE_HEADERS })
        : Response.json({ error: 'handoff-media-unavailable' }, { status: upstreamRes.status, headers: MEDIA_BASE_HEADERS });
    }
    const upMime = (upstreamRes.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
    if ((upstreamRes.status === 200 || upstreamRes.status === 206) && !ALLOWED_HANDOFF_MEDIA_MIMES.has(upMime)) {
      try {
        await upstreamRes.body?.cancel();
      } catch {
        // ignore
      }
      return method === 'HEAD'
        ? new Response(null, { status: 502, headers: MEDIA_BASE_HEADERS })
        : Response.json({ error: 'handoff-invalid-media-type' }, { status: 502, headers: MEDIA_BASE_HEADERS });
    }
    const outHeaders = new Headers(MEDIA_BASE_HEADERS);
    for (const hName of ['content-type', 'content-length', 'content-range', 'accept-ranges', 'etag', 'content-disposition']) {
      const val = upstreamRes.headers.get(hName);
      if (val && !/[\r\n]/.test(val)) outHeaders.set(hName, val);
    }
    return new Response(
      method === 'HEAD' || upstreamRes.status === 416 ? null : upstreamRes.body,
      { status: upstreamRes.status, headers: outHeaders },
    );
  } catch {
    return method === 'HEAD'
      ? new Response(null, { status: 502, headers: MEDIA_BASE_HEADERS })
      : Response.json({ error: 'handoff-upstream-unavailable' }, { status: 502, headers: MEDIA_BASE_HEADERS });
  }
}

export const GET = handle;
export const HEAD = handle;
