import { requireAuthenticatedRequest } from '@/server/auth/guard';
import { readBoundedRequestText } from '@/server/http/boundedBody';
import {
  veronicaTenantBinaryPostRequest,
  veronicaTenantRawRequest,
  veronicaTenantRequest,
  veronicaTenantStreamRequest,
} from '@/server/veronica/client';
import { bindTenantIdentityFromSession, sanitizeUpstreamSegments } from '@/server/veronica/identityBinding';
import {
  findGatedToolsForTenantRoute,
  HITL_APPROVED_HEADER,
  resolveHitlApprovalTools,
} from '@/studio.policy';

export const dynamic = 'force-dynamic';

type RouteContext = { params: Promise<{ path: string[] }> };

const MAX_PROXY_BODY_BYTES = 1024 * 1024;
const MAX_PREVIEW_EDIT_BODY_BYTES = 6 * 1024 * 1024;
const MAX_PREVIEW_EDIT_PLAIN_BYTES = 4 * 1024 * 1024;
const MAX_PREVIEW_SEARCH_BODY_BYTES = 8 * 1024;
const SAFE_HEADER_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
const SAFE_IDEMPOTENCY_RE = /^[A-Za-z0-9._:-]{8,128}$/;
const SAFE_IF_MATCH_RE = /^(?:\*|(?:(?:W\/)?"[A-Za-z0-9._:~+=-]{4,256}"(?:\s*,\s*(?:W\/)?"[A-Za-z0-9._:~+=-]{4,256}")*)|[A-Za-z0-9._:~+=-]{4,256})$/;
const SAFE_STRONG_CAS_IF_MATCH_RE = /^"(?:0|[1-9][0-9]{0,18}|sha256:[0-9a-f]{64})"$/;
const SAFE_INLINE_PREVIEW_MIMES = new Set([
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

  const identity = bindTenantIdentityFromSession(guard.session);
  const url = new URL(request.url);
  const subPathWithQuery = `/${segments.map(encodeURIComponent).join('/')}${url.search}`;

  const method = request.method.toUpperCase();
  const isPreviewEditRoute =
    segments.length === 4 &&
    segments[0] === 'preview' &&
    segments[1] === 'descriptors' &&
    (segments[3] === 'edit' || segments[3] === 'save-as');
  const isPreviewSearchRoute =
    method === 'POST' &&
    segments.length === 4 &&
    segments[0] === 'preview' &&
    segments[1] === 'descriptors' &&
    segments[3] === 'search';
  const maxBodyBytes = isPreviewEditRoute
    ? MAX_PREVIEW_EDIT_BODY_BYTES
    : isPreviewSearchRoute
      ? MAX_PREVIEW_SEARCH_BODY_BYTES
      : MAX_PROXY_BODY_BYTES;
  let body: unknown = undefined;
  let rawJsonTextForPassthrough: string | undefined = undefined;
  const preserveStrictRawJson =
    segments.length >= 4 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    (segments[3] === 'documents' ||
      segments[3] === 'actions' ||
      segments[3] === 'handoffs' ||
      (segments.length === 5 && segments[3] === 'artifacts' && segments[4] === 'bundle.zip'));
  const reqCt = (request.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
  if (!['GET', 'HEAD'].includes(method)) {
    const readRes = await readBoundedRequestText(request, reqCt === 'text/plain' && isPreviewEditRoute ? MAX_PREVIEW_EDIT_PLAIN_BYTES : maxBodyBytes);
    if (!readRes.ok) {
      return Response.json({ error: 'request-body-too-large' }, { status: 413 });
    }
    const rawText = readRes.text;
    if (reqCt === 'text/plain' && isPreviewEditRoute && segments[3] === 'edit') {
      body = {
        save_mode: request.headers.get('x-veronica-save-mode')?.trim() || 'in_place_overwrite',
        content_utf8: rawText,
      };
    } else if (rawText.trim()) {
      if (preserveStrictRawJson) {
        // Forward exact bounded bytes under Sig v2 so upstream strict JSON validation
        // catches duplicate object keys / non-finite literals without BFF JSON.parse normalization.
        rawJsonTextForPassthrough = rawText;
      } else {
        try {
          body = JSON.parse(rawText);
        } catch {
          return Response.json({ error: 'invalid-json-body' }, { status: 400 });
        }
      }
    }
  }

  const gatedTools = findGatedToolsForTenantRoute(
    method,
    segments,
    body,
    resolveHitlApprovalTools(process.env.STUDIO_HITL_APPROVAL_TOOLS),
  );
  if (gatedTools.length > 0 && request.headers.get(HITL_APPROVED_HEADER) !== '1') {
    return Response.json(
      {
        error: 'hitl-approval-required',
        gated_tools: gatedTools,
      },
      { status: 403 },
    );
  }

  const extraHeaders: Record<string, string> = {};
  const grantHeader = request.headers.get('x-veronica-grant-id')?.trim();
  if (grantHeader) {
    if (!SAFE_HEADER_ID_RE.test(grantHeader) || grantHeader.includes('..')) {
      return Response.json({ error: 'invalid-grant-id-header' }, { status: 400 });
    }
    extraHeaders['X-Veronica-Grant-Id'] = grantHeader;
  }
  const woHeader = request.headers.get('x-veronica-work-order-id')?.trim();
  if (woHeader) {
    if (!SAFE_HEADER_ID_RE.test(woHeader) || woHeader.includes('..')) {
      return Response.json({ error: 'invalid-work-order-id-header' }, { status: 400 });
    }
    extraHeaders['X-Veronica-Work-Order-Id'] = woHeader;
  }
  const idemHeader = request.headers.get('x-veronica-idempotency-key')?.trim();
  if (idemHeader) {
    if (!SAFE_IDEMPOTENCY_RE.test(idemHeader)) {
      return Response.json({ error: 'invalid-idempotency-key-header' }, { status: 400 });
    }
    extraHeaders['X-Veronica-Idempotency-Key'] = idemHeader;
  }
  const ifMatchHeader = request.headers.get('if-match')?.trim();
  const isSessionDocOrActionRoute =
    segments.length >= 4 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    (segments[3] === 'documents' || segments[3] === 'actions');
  if (ifMatchHeader && segments[0] === 'preview') {
    if (!SAFE_IF_MATCH_RE.test(ifMatchHeader)) {
      return Response.json({ error: 'invalid-if-match-header' }, { status: 400 });
    }
    extraHeaders['If-Match'] = ifMatchHeader;
  } else if (ifMatchHeader && isSessionDocOrActionRoute) {
    if (!SAFE_STRONG_CAS_IF_MATCH_RE.test(ifMatchHeader)) {
      return Response.json({ error: 'invalid-if-match-header' }, { status: 400 });
    }
    extraHeaders['If-Match'] = ifMatchHeader;
  }

  const isArtifactBundleRoute =
    method === 'POST' &&
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'artifacts' &&
    segments[4] === 'bundle.zip';

  const isPreviewStreamRoute =
    (method === 'GET' || method === 'HEAD') &&
    segments[0] === 'preview' &&
    segments[1] === 'descriptors' &&
    ((segments.length === 4 && (segments[3] === 'content' || segments[3] === 'poster' || segments[3] === 'edit-source')) ||
      (segments.length === 5 && segments[3] === 'pages'));

  const isBinaryComputerAsset =
    method === 'GET' &&
    segments.length === 6 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'computer' &&
    segments[4] === 'assets';

  const isStreamingRecordingVideo =
    (method === 'GET' || method === 'HEAD') &&
    segments.length === 7 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'computer' &&
    segments[4] === 'recordings' &&
    segments[6] === 'video';

  try {
    if (isArtifactBundleRoute) {
      const upstreamRes = await veronicaTenantBinaryPostRequest(identity, subPathWithQuery, body ?? {}, {
        signal: request.signal,
        extraHeaders,
        rawBodyText: rawJsonTextForPassthrough,
      });
      const disposition = upstreamRes.headers.get('content-disposition') ?? '';
      const upCt = (upstreamRes.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
      if (upstreamRes.status !== 200 || upCt !== 'application/zip' || !disposition.startsWith('attachment;')) {
        let errJson: unknown = { error: 'artifact-bundle-unavailable' };
        try {
          const text = await upstreamRes.text();
          if (text.trim()) errJson = JSON.parse(text);
        } catch {
          // keep generic error
        }
        return Response.json(errJson, {
          status: upstreamRes.ok ? 502 : upstreamRes.status,
          headers: {
            'Cache-Control': 'private, no-store',
            'X-Content-Type-Options': 'nosniff',
            'Cross-Origin-Resource-Policy': 'same-origin',
          },
        });
      }
      const outHeaders = new Headers({
        'Content-Type': 'application/zip',
        'Content-Disposition': disposition,
        'Cache-Control': 'private, no-store',
        'X-Content-Type-Options': 'nosniff',
        'Cross-Origin-Resource-Policy': 'same-origin',
      });
      for (const k of ['content-length', 'etag']) {
        const val = upstreamRes.headers.get(k);
        if (val && !/[\r\n]/.test(val)) outHeaders.set(k, val);
      }
      return new Response(upstreamRes.body, { status: 200, headers: outHeaders });
    }
    if (isPreviewStreamRoute) {
      const upstreamRes = await veronicaTenantStreamRequest(
        identity,
        method as 'GET' | 'HEAD',
        subPathWithQuery,
        {
          signal: request.signal,
          range: request.headers.get('range'),
          ifRange: request.headers.get('if-range'),
          ifMatch: request.headers.get('if-match'),
          ifNoneMatch: request.headers.get('if-none-match'),
          accept: '*/*',
          extraHeaders,
        },
      );
      if (upstreamRes.status >= 400 && upstreamRes.status !== 416) {
        try {
          await upstreamRes.body?.cancel();
        } catch {
          // ignore body cancel error
        }
        const safeErrHeaders = {
          'Cache-Control': 'no-store, private',
          'X-Content-Type-Options': 'nosniff',
          'Cross-Origin-Resource-Policy': 'same-origin',
        };
        return method === 'HEAD'
          ? new Response(null, { status: upstreamRes.status, headers: safeErrHeaders })
          : Response.json({ error: 'preview-stream-unavailable' }, { status: upstreamRes.status, headers: safeErrHeaders });
      }
      // P0-01 Defense-in-Depth: NEVER forward untrusted HTML/SVG/XHTML/Office inline on Studio same-origin
      const upDisp = (upstreamRes.headers.get('content-disposition') ?? '').trim().toLowerCase();
      const upMime = (upstreamRes.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
      if (
        (upstreamRes.status === 200 || upstreamRes.status === 206) &&
        !upDisp.startsWith('attachment;') &&
        upMime &&
        !SAFE_INLINE_PREVIEW_MIMES.has(upMime)
      ) {
        try {
          await upstreamRes.body?.cancel();
        } catch {
          // ignore
        }
        return Response.json(
          { error: 'preview-inline-media-type-blocked' },
          {
            status: 502,
            headers: {
              'Cache-Control': 'no-store, private',
              'X-Content-Type-Options': 'nosniff',
              'Cross-Origin-Resource-Policy': 'same-origin',
            },
          },
        );
      }
      const outHeaders = new Headers();
      for (const hName of [
        'content-type',
        'content-length',
        'content-range',
        'accept-ranges',
        'etag',
        'content-disposition',
        'x-veronica-version-token',
      ]) {
        const val = upstreamRes.headers.get(hName);
        if (val && !/[\r\n]/.test(val)) outHeaders.set(hName, val);
      }
      outHeaders.set('Cache-Control', 'no-store, private');
      outHeaders.set('X-Content-Type-Options', 'nosniff');
      outHeaders.set('Cross-Origin-Resource-Policy', 'same-origin');
      return new Response(
        method === 'HEAD' || upstreamRes.status === 416 || upstreamRes.status === 304 ? null : upstreamRes.body,
        {
          status: upstreamRes.status,
          headers: outHeaders,
        },
      );
    }
    if (method === 'GET' && segments[0] === 'agent' && segments[1] === 'sessions' && segments[3] === 'artifacts' &&
        ((segments.length === 6 && segments[5] === 'content') || (segments.length === 7 && segments[5] === 'assets'))) {
      const res = await veronicaTenantStreamRequest(identity, 'GET', subPathWithQuery, {
        signal: request.signal, extraHeaders,
      });
      const disposition = res.headers.get('content-disposition') ?? '';
      if (res.status !== 200 || !disposition.startsWith('attachment;') ||
          res.headers.get('content-type') !== 'application/octet-stream') {
        await res.body?.cancel();
        return Response.json({ error: 'artifact-unavailable' }, { status: res.ok ? 502 : res.status,
          headers: { 'Cache-Control': 'private, no-store' } });
      }
      const headers = new Headers({ 'Content-Type': 'application/octet-stream',
        'Content-Disposition': disposition, 'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff' });
      for (const k of ['content-length', 'etag']) {
        const value = res.headers.get(k);
        if (value) headers.set(k, value);
      }
      return new Response(res.body, { headers });
    }
    if (isStreamingRecordingVideo) {
      const upstreamRes = await veronicaTenantStreamRequest(
        identity,
        method as 'GET' | 'HEAD',
        subPathWithQuery,
        {
          signal: request.signal,
          range: request.headers.get('range'),
          ifRange: request.headers.get('if-range'),
          extraHeaders,
        },
      );
      const upstreamCt = (upstreamRes.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
      if ((upstreamRes.status === 200 || upstreamRes.status === 206) && upstreamCt !== 'video/webm') {
        try {
          await upstreamRes.body?.cancel();
        } catch {
          // ignore body cancel errors
        }
        return Response.json(
          { error: 'recording-invalid-media-type' },
          { status: 502, headers: { 'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff' } },
        );
      }
      const outHeaders = new Headers();
      if (upstreamRes.status === 200 || upstreamRes.status === 206) {
        outHeaders.set('Content-Type', 'video/webm');
        outHeaders.set('Content-Disposition', 'inline');
      } else if (upstreamCt) {
        outHeaders.set('Content-Type', upstreamCt);
      }
      for (const hName of ['content-length', 'content-range', 'accept-ranges', 'etag']) {
        const val = upstreamRes.headers.get(hName);
        if (val && !/[\r\n]/.test(val)) outHeaders.set(hName, val);
      }
      outHeaders.set('Cache-Control', 'private, no-store');
      outHeaders.set('X-Content-Type-Options', 'nosniff');
      return new Response(method === 'HEAD' ? null : upstreamRes.body, {
        status: upstreamRes.status,
        headers: outHeaders,
      });
    }

    if (isBinaryComputerAsset) {
      const rawUpstream = await veronicaTenantRawRequest(identity, method, subPathWithQuery, {
        signal: request.signal,
        extraHeaders,
      });
      if (rawUpstream.ok && (rawUpstream.contentType === 'image/png' || rawUpstream.contentType === 'image/webp')) {
        return new Response(rawUpstream.body, {
          status: rawUpstream.status,
          headers: {
            'Content-Type': rawUpstream.contentType,
            'Cache-Control': 'no-store, private',
            'X-Content-Type-Options': 'nosniff',
          },
        });
      }
      const errText = new TextDecoder('utf-8', { fatal: false }).decode(rawUpstream.body);
      let errJson: unknown = { error: `asset-upstream-${rawUpstream.status}` };
      try {
        if (errText.trim()) errJson = JSON.parse(errText);
      } catch {
        // fallback error object
      }
      return Response.json(errJson, {
        status: rawUpstream.ok ? 502 : rawUpstream.status,
        headers: { 'Cache-Control': 'no-store, private' },
      });
    }

    const upstream = await veronicaTenantRequest(identity, method, subPathWithQuery, body, {
      signal: request.signal,
      extraHeaders,
      rawBodyText: rawJsonTextForPassthrough,
    });
    return Response.json(upstream.data, {
      status: upstream.status,
      headers: { 'Cache-Control': 'no-store, private' },
    });
  } catch {
    return Response.json({ error: 'veronica-upstream-unavailable' }, { status: 502 });
  }
}

export const GET = handle;
export const HEAD = handle;
export const POST = handle;
export const PUT = handle;
export const PATCH = handle;
export const DELETE = handle;
