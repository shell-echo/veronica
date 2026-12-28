import { createHash, createHmac, randomBytes, timingSafeEqual } from 'node:crypto';
import {
  parseCookieHeader,
  readSessionFromRequest,
  verifySameOrigin,
} from '@/server/auth/session';
import { readBoundedRequestJson } from '@/server/http/boundedBody';
import {
  parseSafeShareContentQuery,
  parseSafeSharePageQuery,
  parseSafeShareTextWindowQuery,
  resolveShareClientIp,
  resolveShareItemRoute,
  resolveShareUnlockSecret,
} from '@/server/share/params';
import { defaultShareRateLimiter } from '@/server/share/rateLimiter';
import {
  veronicaPublicShareRequest,
  veronicaPublicShareStreamRequest,
  type PublicShareVisitorContext,
} from '@/server/veronica/client';

export const dynamic = 'force-dynamic';

type RouteContext = { params: Promise<{ token: string; path?: string[] }> };

const SHARE_TOKEN_RE = /^vshr_[A-Za-z0-9_-]{32,96}$/;
const SAFE_SEGMENT_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/;
const UNLOCK_COOKIE_TTL_SECONDS = 15 * 60; // 15 minutes
const MAX_UNLOCK_BODY_BYTES = 4096;
const MAX_SEARCH_BODY_BYTES = 8192;

// Defense-in-depth: never serve untrusted HTML/SVG/XHTML/Office inline on Studio same-origin
const SAFE_INLINE_SHARE_MIMES = new Set([
  'image/png',
  'image/jpeg',
  'image/webp',
  'image/gif',
  'image/bmp',
  'image/x-icon',
  'video/mp4',
  'video/webm',
  'video/ogg',
  'video/quicktime',
  'audio/mpeg',
  'audio/wav',
  'audio/ogg',
  'audio/flac',
  'audio/mp4',
  'audio/webm',
  'text/plain',
  'text/markdown',
  'text/csv',
  'text/tab-separated-values',
  'application/json',
  'application/yaml',
]);

const BASE_SHARE_HEADERS: Record<string, string> = {
  'Cache-Control': 'no-store, private',
  'X-Content-Type-Options': 'nosniff',
  'Cross-Origin-Resource-Policy': 'same-origin',
  'Referrer-Policy': 'no-referrer',
  'X-Robots-Tag': 'noindex, nofollow',
};

// Split visitor/token/unlock/process hard-capped LRU rate limiter (P1-08)
function checkShareRateLimit(actorKey: string, tokenKey: string, isUnlock: boolean): boolean {
  return defaultShareRateLimiter.checkAndConsume({ actorKey, tokenKey, isUnlock }).ok;
}

function clientIpFromRequest(request: Request): string {
  return resolveShareClientIp(request, process.env);
}

function getUnlockSecret(): Buffer | null {
  return resolveShareUnlockSecret(process.env);
}

function tokenHashHex(token: string): string {
  return createHash('sha256').update(token, 'utf8').digest('hex');
}

function unlockCookieName(token: string): string {
  return `veronica_share_unlock_${tokenHashHex(token).slice(0, 16)}`;
}

const VISITOR_SID_TTL_SECONDS = 24 * 60 * 60;
const SAFE_VISITOR_SID_RE = /^[a-f0-9]{32}$/;

function visitorSidCookieName(token: string): string {
  return `veronica_share_sid_${tokenHashHex(token).slice(0, 16)}`;
}

function resolveOrMintVisitorSession(
  request: Request,
  token: string,
  session: ReturnType<typeof readSessionFromRequest>,
): { visitorSessionId: string; setCookieHeader: string | null } {
  if (session) {
    return {
      visitorSessionId: `${session.tenantId}:${session.principalId}:${session.sessionId}`,
      setCookieHeader: null,
    };
  }
  const cookies = parseCookieHeader(request.headers.get('cookie'));
  const existing = cookies[visitorSidCookieName(token)];
  if (existing && SAFE_VISITOR_SID_RE.test(existing)) {
    return { visitorSessionId: `anon:${existing}`, setCookieHeader: null };
  }
  const minted = randomBytes(16).toString('hex');
  const secure = process.env.NODE_ENV === 'production' && process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE !== '1';
  const parts = [
    `${visitorSidCookieName(token)}=${minted}`,
    `Path=/api/share/${encodeURIComponent(token)}`,
    'HttpOnly',
    'SameSite=Strict',
    `Max-Age=${VISITOR_SID_TTL_SECONDS}`,
  ];
  if (secure) parts.push('Secure');
  return { visitorSessionId: `anon:${minted}`, setCookieHeader: parts.join('; ') };
}

function issueUnlockCookieHeader(
  token: string,
  visitorSessionId: string,
): string | null {
  const secret = getUnlockSecret();
  if (!secret) return null;
  const exp = Math.floor(Date.now() / 1000) + UNLOCK_COOKIE_TTL_SECONDS;
  const th = tokenHashHex(token);
  const payload = `${th}.${visitorSessionId}.${exp}`;
  const sig = createHmac('sha256', secret).update(payload).digest('base64url');
  const val = `${exp}.${sig}`;
  const secure = process.env.NODE_ENV === 'production' && process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE !== '1';
  const parts = [
    `${unlockCookieName(token)}=${encodeURIComponent(val)}`,
    `Path=/api/share/${encodeURIComponent(token)}`,
    'HttpOnly',
    'SameSite=Strict',
    `Max-Age=${UNLOCK_COOKIE_TTL_SECONDS}`,
  ];
  if (secure) parts.push('Secure');
  return parts.join('; ');
}

function hasValidUnlockCookie(
  request: Request,
  token: string,
  visitorSessionId: string,
): boolean {
  const secret = getUnlockSecret();
  if (!secret) return false;
  const cookies = parseCookieHeader(request.headers.get('cookie'));
  const raw = cookies[unlockCookieName(token)];
  if (!raw) return false;
  const dot = raw.indexOf('.');
  if (dot <= 0 || dot !== raw.lastIndexOf('.')) return false;
  const expStr = raw.slice(0, dot);
  const sig = raw.slice(dot + 1);
  const exp = Number.parseInt(expStr, 10);
  if (!Number.isFinite(exp) || exp <= Math.floor(Date.now() / 1000)) return false;
  const th = tokenHashHex(token);
  const expected = createHmac('sha256', secret).update(`${th}.${visitorSessionId}.${exp}`).digest('base64url');
  const a = Buffer.from(sig, 'utf8');
  const b = Buffer.from(expected, 'utf8');
  return a.length > 0 && a.length === b.length && timingSafeEqual(a, b);
}

function extractOptionalVisitor(
  request: Request,
  token: string,
  clientIp: string,
): {
  visitor: PublicShareVisitorContext;
  visitorSessionId: string;
  sidSetCookie: string | null;
} {
  const session = readSessionFromRequest(request);
  const { visitorSessionId, setCookieHeader } = resolveOrMintVisitorSession(request, token, session);
  const rawUa = (request.headers.get('user-agent') || '').replace(/[\r\n\x00-\x1f\x7f]+/g, ' ').trim().slice(0, 120);
  return {
    visitorSessionId,
    sidSetCookie: setCookieHeader,
    visitor: {
      visitorTenantId: session?.tenantId ?? null,
      visitorPrincipalId: session?.principalId ?? null,
      visitorSessionId,
      passcodeVerified: hasValidUnlockCookie(request, token, visitorSessionId),
      clientIp,
      userAgent: rawUa || null,
    },
  };
}

function jsonShareResponse(
  body: unknown,
  status: number,
  setCookies?: string[],
): Response {
  const headers = new Headers(BASE_SHARE_HEADERS);
  for (const c of setCookies ?? []) {
    if (c) headers.append('Set-Cookie', c);
  }
  return Response.json(body, { status, headers });
}

async function handle(request: Request, context: RouteContext): Promise<Response> {
  const { token, path = [] } = await context.params;
  const method = request.method.toUpperCase();

  if (!SHARE_TOKEN_RE.test(token)) {
    return method === 'HEAD'
      ? new Response(null, { status: 404, headers: BASE_SHARE_HEADERS })
      : jsonShareResponse({ error: 'share-not-found' }, 404);
  }

  for (const seg of path) {
    if (!SAFE_SEGMENT_RE.test(seg) || seg.includes('..')) {
      return jsonShareResponse({ error: 'invalid-share-path' }, 400);
    }
  }

  const clientIp = clientIpFromRequest(request);
  const url = new URL(request.url);
  const { visitor, visitorSessionId, sidSetCookie } = extractOptionalVisitor(request, token, clientIp);
  const baseCookies = sidSetCookie ? [sidSetCookie] : [];

  const thPrefix = tokenHashHex(token).slice(0, 16);
  const isUnlockRoute = path.length === 1 && path[0] === 'unlock';
  // Split visitor / token / unlock / process rate limits with explicit LRU refresh (P1-08)
  const rateActor = clientIp === 'unverified' ? `sid:${visitorSessionId}` : `ip:${clientIp}`;
  if (!checkShareRateLimit(rateActor, thPrefix, isUnlockRoute)) {
    return jsonShareResponse({ error: 'share-rate-limited' }, 429, baseCookies);
  }

  try {
    // GET /api/share/<token> -> public share overview & sanitized transcript (P1-02: never accept caller count_view=0)
    if (path.length === 0) {
      if (method !== 'GET') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
      const upstream = await veronicaPublicShareRequest('GET', token, '', undefined, {
        signal: request.signal,
        visitor,
      });
      return jsonShareResponse(upstream.data, upstream.status, baseCookies);
    }

    // POST /api/share/<token>/unlock -> verify passcode & issue visitor-session-bound HttpOnly unlock cookie
    if (isUnlockRoute) {
      if (method !== 'POST') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
      const sameOrigin = verifySameOrigin(request);
      if (!sameOrigin.ok) {
        return jsonShareResponse({ error: sameOrigin.error }, 403);
      }
      const readRes = await readBoundedRequestJson<Record<string, unknown>>(request, MAX_UNLOCK_BODY_BYTES, {
        allowEmpty: true,
      });
      if (!readRes.ok) {
        return jsonShareResponse({ error: readRes.error }, readRes.status);
      }
      const parsed = (readRes.data && typeof readRes.data === 'object' && !Array.isArray(readRes.data))
        ? readRes.data
        : {};
      const passcode = typeof parsed.passcode === 'string' ? parsed.passcode : '';
      // P1-13: Fail closed with HTTP 500 if unlock signing secret is missing instead of returning 200 without cookie
      if (!getUnlockSecret()) {
        return jsonShareResponse({ error: 'share-unlock-signing-secret-missing' }, 500, baseCookies);
      }
      const upstream = await veronicaPublicShareRequest(
        'POST',
        token,
        '/unlock',
        { passcode },
        { signal: request.signal, visitor },
      );
      if (upstream.ok) {
        const cookieHdr = issueUnlockCookieHeader(token, visitorSessionId);
        if (!cookieHdr) {
          return jsonShareResponse({ error: 'share-unlock-signing-secret-missing' }, 500, baseCookies);
        }
        return jsonShareResponse(
          upstream.data,
          200,
          [...baseCookies, cookieHdr],
        );
      }
      return jsonShareResponse(upstream.data, upstream.status, baseCookies);
    }

    // /api/share/<token>/items/<item_id>/...
    if (path.length >= 3 && path[0] === 'items') {
      const itemId = path[1];
      const sub = path[2];
      // Preserve explicit 400 for malformed sheet index before generic 404
      if (path.length === 4 && sub === 'sheets' && !/^\d+$/.test(path[3])) {
        if (method !== 'GET') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
        return jsonShareResponse({ error: 'invalid-sheet-index' }, 400);
      }
      const matchedItemRoute = resolveShareItemRoute(path);
      if (!matchedItemRoute) {
        return jsonShareResponse({ error: 'share-not-found' }, 404);
      }

      // GET /items/<item_id>/descriptor
      if (matchedItemRoute.kind === 'descriptor') {
        if (method !== 'GET') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
        const upstream = await veronicaPublicShareRequest(
          'GET',
          token,
          `/items/${encodeURIComponent(itemId)}/descriptor`,
          undefined,
          { signal: request.signal, visitor },
        );
        return jsonShareResponse(upstream.data, upstream.status);
      }

      // GET /items/<item_id>/presentation-scene
      if (matchedItemRoute.kind === 'presentation-scene') {
        if (method !== 'GET') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
        const upstream = await veronicaPublicShareRequest(
          'GET',
          token,
          `/items/${encodeURIComponent(itemId)}/presentation-scene`,
          undefined,
          { signal: request.signal, visitor },
        );
        return jsonShareResponse(upstream.data, upstream.status);
      }

      // GET /items/<item_id>/sheets/<sheet>
      if (matchedItemRoute.kind === 'sheets') {
        if (method !== 'GET') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
        const sheetIdx = matchedItemRoute.sheetIdx;
        const rawOffset = (url.searchParams.get('offset') ?? '0').trim();
        const rawLimit = (url.searchParams.get('limit') ?? '200').trim();
        const offset = /^\d+$/.test(rawOffset) ? rawOffset : '0';
        const limit = /^\d+$/.test(rawLimit) ? rawLimit : '200';
        const upstream = await veronicaPublicShareRequest(
          'GET',
          token,
          `/items/${encodeURIComponent(itemId)}/sheets/${sheetIdx}?offset=${encodeURIComponent(offset)}&limit=${encodeURIComponent(limit)}`,
          undefined,
          { signal: request.signal, visitor },
        );
        return jsonShareResponse(upstream.data, upstream.status);
      }

      // GET /items/<item_id>/text-window
      if (matchedItemRoute.kind === 'text-window') {
        if (method !== 'GET') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
        const { mode: wMode, offset: wOff, limit: wLim } = parseSafeShareTextWindowQuery(url.searchParams);
        const upstream = await veronicaPublicShareRequest(
          'GET',
          token,
          `/items/${encodeURIComponent(itemId)}/text-window?mode=${encodeURIComponent(wMode)}&offset=${encodeURIComponent(wOff)}&limit=${encodeURIComponent(wLim)}`,
          undefined,
          { signal: request.signal, visitor },
        );
        return jsonShareResponse(upstream.data, upstream.status);
      }

      // POST /items/<item_id>/search
      if (matchedItemRoute.kind === 'search') {
        if (method !== 'POST') return jsonShareResponse({ error: 'method-not-allowed' }, 405);
        const sameOrigin = verifySameOrigin(request);
        if (!sameOrigin.ok) {
          return jsonShareResponse({ error: sameOrigin.error }, 403);
        }
        const readRes = await readBoundedRequestJson<Record<string, unknown>>(request, MAX_SEARCH_BODY_BYTES, {
          allowEmpty: true,
        });
        if (!readRes.ok) {
          return jsonShareResponse({ error: readRes.error }, readRes.status);
        }
        const sBody = (readRes.data && typeof readRes.data === 'object' && !Array.isArray(readRes.data))
          ? readRes.data
          : {};
        const upstream = await veronicaPublicShareRequest(
          'POST',
          token,
          `/items/${encodeURIComponent(itemId)}/search`,
          sBody,
          { signal: request.signal, visitor },
        );
        return jsonShareResponse(upstream.data, upstream.status);
      }

      // Streamed binary/media/page/poster endpoints: GET / HEAD
      const isContent = matchedItemRoute.kind === 'content';
      const isPoster = matchedItemRoute.kind === 'poster';
      const isPage = matchedItemRoute.kind === 'pages';

      if (isContent || isPoster || isPage) {
        if (method !== 'GET' && method !== 'HEAD') {
          return jsonShareResponse({ error: 'method-not-allowed' }, 405);
        }
        // P1-13: Strict safe-parameter allowlist on public share stream/page endpoints
        let pageQuery = '';
        if (isPage) {
          const parsedPage = parseSafeSharePageQuery(url.searchParams);
          if (!parsedPage.ok) {
            return jsonShareResponse({ error: parsedPage.error }, parsedPage.status);
          }
          pageQuery = parsedPage.queryString;
        }
        const dlParam = isContent ? parseSafeShareContentQuery(url.searchParams) : '';
        const subPath = isContent
          ? `/items/${encodeURIComponent(itemId)}/content${dlParam}`
          : isPoster
            ? `/items/${encodeURIComponent(itemId)}/poster`
            : `/items/${encodeURIComponent(itemId)}/pages/${path[3]}${pageQuery}`;

        const upstreamRes = await veronicaPublicShareStreamRequest(
          method as 'GET' | 'HEAD',
          token,
          subPath,
          {
            signal: request.signal,
            visitor,
            range: request.headers.get('range'),
            ifRange: request.headers.get('if-range'),
            ifMatch: request.headers.get('if-match'),
            ifNoneMatch: request.headers.get('if-none-match'),
            accept: '*/*',
          },
        );

        if (upstreamRes.status >= 400 && upstreamRes.status !== 416) {
          try {
            await upstreamRes.body?.cancel();
          } catch {
            // ignore
          }
          if (method === 'HEAD') {
            return new Response(null, { status: upstreamRes.status, headers: BASE_SHARE_HEADERS });
          }
          const errCode =
            upstreamRes.status === 401
              ? 'share-auth-required'
              : upstreamRes.status === 403
                ? 'share-forbidden'
                : upstreamRes.status === 412
                  ? 'share-precondition-failed'
                  : 'share-not-found';
          return jsonShareResponse({ error: errCode }, upstreamRes.status);
        }

        // Defense-in-depth: block inline HTML/SVG/Office on Studio origin
        const upDisp = (upstreamRes.headers.get('content-disposition') ?? '').trim().toLowerCase();
        const upMime = (upstreamRes.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
        if (
          (upstreamRes.status === 200 || upstreamRes.status === 206) &&
          !upDisp.startsWith('attachment;') &&
          upMime &&
          !SAFE_INLINE_SHARE_MIMES.has(upMime)
        ) {
          try {
            await upstreamRes.body?.cancel();
          } catch {
            // ignore
          }
          return jsonShareResponse({ error: 'share-inline-media-type-blocked' }, 502);
        }

        const outHeaders = new Headers(BASE_SHARE_HEADERS);
        for (const hName of [
          'content-type',
          'content-length',
          'content-range',
          'accept-ranges',
          'etag',
          'content-disposition',
        ]) {
          const v = upstreamRes.headers.get(hName);
          if (v) outHeaders.set(hName, v);
        }

        if (method === 'HEAD' || upstreamRes.status === 304 || upstreamRes.status === 416) {
          try {
            await upstreamRes.body?.cancel();
          } catch {
            // ignore
          }
          return new Response(null, { status: upstreamRes.status, headers: outHeaders });
        }

        return new Response(upstreamRes.body, {
          status: upstreamRes.status,
          headers: outHeaders,
        });
      }
    }

    return jsonShareResponse({ error: 'share-not-found' }, 404);
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      return new Response(null, { status: 499 });
    }
    return jsonShareResponse({ error: 'share-upstream-unreachable' }, 502);
  }
}

export const GET = handle;
export const HEAD = handle;
export const POST = handle;
