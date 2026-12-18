import { getVeronicaBaseUrl } from './client';
import { resolveSignerFromEnv, signVeronicaV2Headers } from './signer';
import type { BoundTenantIdentity } from './identityBinding';

export interface SseProxyInput {
  identity: BoundTenantIdentity;
  subPathWithQuery: string;
  body: unknown;
  clientSignal: AbortSignal;
  extraHeaders?: Record<string, string>;
}

/**
 * Zero-buffer SSE streaming proxy from Veronica upstream to the browser.
 *
 * - Signs upstream request with `X-Veronica-Sig-Version: 2` using server-held credentials.
 * - Forwards chunks immediately via `ReadableStream` (never buffers full response).
 * - Propagates browser disconnects via `AbortController` so Veronica triggers cooperative
 *   stream cancellation and BP03R1 budget reconciliation.
 */
export async function proxyVeronicaSseStream(input: SseProxyInput): Promise<Response> {
  const normalizedSub = input.subPathWithQuery.startsWith('/')
    ? input.subPathWithQuery
    : `/${input.subPathWithQuery}`;
  const upstreamPath = `/v1/tenants/${encodeURIComponent(input.identity.tenantId)}${normalizedSub}`;
  const rawBody = JSON.stringify(input.body ?? {});
  const bodyBuf = Buffer.from(rawBody, 'utf8');

  const safeExtra: Record<string, string> = {};
  for (const [k, v] of Object.entries(input.extraHeaders ?? {})) {
    const lk = k.trim().toLowerCase();
    if (lk === 'x-veronica-tenant-id' || lk === 'x-veronica-principal-id') continue;
    safeExtra[k] = String(v).trim();
  }
  const boundHeaders: Record<string, string> = {
    ...safeExtra,
    'X-Veronica-Tenant-Id': input.identity.tenantId,
    'X-Veronica-Principal-Id': input.identity.principalId,
  };

  const signedHeaders = signVeronicaV2Headers(resolveSignerFromEnv(), {
    method: 'POST',
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });

  const upstreamAbort = new AbortController();
  const onClientAbort = () => upstreamAbort.abort();
  input.clientSignal.addEventListener('abort', onClientAbort, { once: true });

  let upstreamRes: Response;
  try {
    upstreamRes = await fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
      method: 'POST',
      headers: {
        ...signedHeaders,
        'Content-Type': 'application/json; charset=utf-8',
        Accept: 'text/event-stream',
      },
      body: rawBody,
      cache: 'no-store',
      signal: upstreamAbort.signal,
    });
  } catch (err) {
    input.clientSignal.removeEventListener('abort', onClientAbort);
    const msg = err instanceof Error ? err.message : 'upstream-stream-connect-failed';
    return Response.json({ error: msg, source: 'bff-sse-proxy' }, { status: 502 });
  }

  if (!upstreamRes.ok || !upstreamRes.body) {
    input.clientSignal.removeEventListener('abort', onClientAbort);
    const text = await upstreamRes.text().catch(() => '');
    let parsed: unknown = { error: text || `upstream-http-${upstreamRes.status}` };
    try {
      if (text) parsed = JSON.parse(text);
    } catch {
      // keep raw error wrapper
    }
    return Response.json(parsed, { status: upstreamRes.status || 502 });
  }

  const reader = upstreamRes.body.getReader();
  const stream = new ReadableStream<Uint8Array>({
    async pull(controller) {
      try {
        const { done, value } = await reader.read();
        if (done) {
          input.clientSignal.removeEventListener('abort', onClientAbort);
          controller.close();
          return;
        }
        if (value && value.byteLength > 0) {
          controller.enqueue(value);
        }
      } catch (err) {
        input.clientSignal.removeEventListener('abort', onClientAbort);
        const msg = err instanceof Error ? err.message : 'upstream-stream-interrupted';
        const frame = `event: error\ndata: ${JSON.stringify({ error: msg, source: 'bff-sse-proxy' })}\n\n`;
        controller.enqueue(new TextEncoder().encode(frame));
        controller.close();
      }
    },
    async cancel() {
      input.clientSignal.removeEventListener('abort', onClientAbort);
      upstreamAbort.abort();
      try {
        await reader.cancel();
      } catch {
        // ignore cancel errors
      }
    },
  });

  return new Response(stream, {
    status: 200,
    headers: {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform',
      'X-Accel-Buffering': 'no',
      Connection: 'keep-alive',
    },
  });
}
