/**
 * Shared streaming bounded request-body reader for all Studio BFF write routes (P1-09).
 *
 * Enforces per-route byte limits even when `Content-Length` is omitted (chunked transfer encoding),
 * aborting and cancelling the underlying stream immediately upon exceeding `maxBytes`.
 */

export type BoundedTextResult =
  | { ok: true; text: string; byteLength: number }
  | { ok: false; status: 413; error: 'request-body-too-large' };

export type BoundedJsonResult<T = unknown> =
  | { ok: true; data: T | undefined; rawText: string; byteLength: number }
  | { ok: false; status: 400 | 413; error: 'request-body-too-large' | 'invalid-json-body' };

export async function readBoundedRequestText(
  request: Request,
  maxBytes: number,
): Promise<BoundedTextResult> {
  const limit = Math.max(0, Math.floor(maxBytes));
  const clHeader = request.headers.get('content-length');
  if (clHeader && /^\d+$/.test(clHeader.trim()) && Number(clHeader.trim()) > limit) {
    try {
      await request.body?.cancel();
    } catch {
      // ignore cancel errors
    }
    return { ok: false, status: 413, error: 'request-body-too-large' };
  }
  if (!request.body) {
    return { ok: true, text: '', byteLength: 0 };
  }
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      if (!value || value.byteLength === 0) continue;
      total += value.byteLength;
      if (total > limit) {
        try {
          await reader.cancel();
        } catch {
          // ignore cancel errors
        }
        return { ok: false, status: 413, error: 'request-body-too-large' };
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const text = total === 0 ? '' : Buffer.concat(chunks, total).toString('utf8');
  return { ok: true, text, byteLength: total };
}

export async function readBoundedRequestJson<T = unknown>(
  request: Request,
  maxBytes: number,
  options?: { allowEmpty?: boolean },
): Promise<BoundedJsonResult<T>> {
  const readRes = await readBoundedRequestText(request, maxBytes);
  if (!readRes.ok) {
    return readRes;
  }
  const trimmed = readRes.text.trim();
  if (!trimmed) {
    if (options?.allowEmpty) {
      return { ok: true, data: undefined, rawText: readRes.text, byteLength: readRes.byteLength };
    }
    return { ok: false, status: 400, error: 'invalid-json-body' };
  }
  try {
    const parsed = JSON.parse(readRes.text) as T;
    return { ok: true, data: parsed, rawText: readRes.text, byteLength: readRes.byteLength };
  } catch {
    return { ok: false, status: 400, error: 'invalid-json-body' };
  }
}
