import { requireAuthenticatedRequest } from '@/server/auth/guard';
import { veronicaTenantRequest } from '@/server/veronica/client';
import { bindTenantIdentityFromSession, sanitizeUpstreamSegments } from '@/server/veronica/identityBinding';
import {
  findGatedToolsForTenantRoute,
  HITL_APPROVED_HEADER,
  resolveHitlApprovalTools,
} from '@/studio.policy';

export const dynamic = 'force-dynamic';

type RouteContext = { params: Promise<{ path: string[] }> };

const MAX_PROXY_BODY_BYTES = 1024 * 1024;
const SAFE_HEADER_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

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
  let body: unknown = undefined;
  if (!['GET', 'HEAD'].includes(method)) {
    const rawText = await request.text();
    if (Buffer.byteLength(rawText, 'utf8') > MAX_PROXY_BODY_BYTES) {
      return Response.json({ error: 'request-body-too-large' }, { status: 413 });
    }
    if (rawText.trim()) {
      try {
        body = JSON.parse(rawText);
      } catch {
        return Response.json({ error: 'invalid-json-body' }, { status: 400 });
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

  try {
    const upstream = await veronicaTenantRequest(identity, method, subPathWithQuery, body, {
      signal: request.signal,
      extraHeaders,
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
export const POST = handle;
export const DELETE = handle;
