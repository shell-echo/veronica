import { requireAuthenticatedRequest } from '@/server/auth/guard';
import { bindTenantIdentityFromSession, sanitizeUpstreamSegments } from '@/server/veronica/identityBinding';
import { proxyVeronicaSseStream } from '@/server/veronica/sseProxy';
import {
  findGatedToolsInPayload,
  HITL_APPROVED_HEADER,
  resolveHitlApprovalTools,
} from '@/studio.policy';

export const dynamic = 'force-dynamic';

type RouteContext = { params: Promise<{ path: string[] }> };

function isAllowedStreamPath(segments: string[]): boolean {
  // /agent/sessions/{session_id}/turns/stream
  if (
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'turns' &&
    segments[4] === 'stream'
  ) {
    return true;
  }
  // /openai/v1/chat/completions
  if (
    segments.length === 4 &&
    segments[0] === 'openai' &&
    segments[1] === 'v1' &&
    segments[2] === 'chat' &&
    segments[3] === 'completions'
  ) {
    return true;
  }
  // /openai/v1/responses
  if (segments.length === 3 && segments[0] === 'openai' && segments[1] === 'v1' && segments[2] === 'responses') {
    return true;
  }
  return false;
}

const MAX_STREAM_BODY_BYTES = 1024 * 1024;
const SAFE_HEADER_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

export async function POST(request: Request, context: RouteContext) {
  const guard = requireAuthenticatedRequest(request, { requireCsrf: true });
  if (!guard.ok) return guard.response;

  const { path } = await context.params;
  let segments: string[];
  try {
    segments = sanitizeUpstreamSegments(path);
  } catch (err) {
    return Response.json({ error: err instanceof Error ? err.message : 'invalid-stream-path' }, { status: 400 });
  }
  if (!isAllowedStreamPath(segments)) {
    return Response.json({ error: 'stream-route-not-allowed' }, { status: 404 });
  }

  let body: Record<string, unknown>;
  try {
    const rawText = await request.text();
    if (Buffer.byteLength(rawText, 'utf8') > MAX_STREAM_BODY_BYTES) {
      return Response.json({ error: 'request-body-too-large' }, { status: 413 });
    }
    body = JSON.parse(rawText) as Record<string, unknown>;
  } catch {
    return Response.json({ error: 'invalid-json-body' }, { status: 400 });
  }

  const gatedTools = findGatedToolsInPayload(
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

  const identity = bindTenantIdentityFromSession(guard.session);
  const subPath = `/${segments.map(encodeURIComponent).join('/')}`;
  const extraHeaders: Record<string, string> = {};
  const grantHeader = request.headers.get('x-veronica-grant-id')?.trim();
  if (grantHeader) {
    if (!SAFE_HEADER_ID_RE.test(grantHeader) || grantHeader.includes('..')) {
      return Response.json({ error: 'invalid-grant-id-header' }, { status: 400 });
    }
    extraHeaders['X-Veronica-Grant-Id'] = grantHeader;
  }

  return proxyVeronicaSseStream({
    identity,
    subPathWithQuery: subPath,
    body,
    clientSignal: request.signal,
    extraHeaders,
  });
}
