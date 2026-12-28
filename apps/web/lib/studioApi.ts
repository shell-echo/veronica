import type { AuthPersonaHint } from '@/server/auth/AuthProvider';

export interface SessionInfoResponse {
  authenticated: boolean;
  session?: {
    tenantId: string;
    principalId: string;
    displayName: string;
    email: string;
    provider: 'local-dev' | 'oidc';
    expiresAt: number;
  };
  csrfToken?: string;
  tenantPermissions?: string[];
  tenantRoles?: string[];
  tenantState?: string;
  rbacEnabled?: boolean;
  platformPermissions?: string[];
  platformRoles?: string[];
  platformRbacConfigured?: boolean;
  hitlApprovalTools?: string[];
  authProvider: {
    id: 'local-dev' | 'oidc';
    displayName: string;
    isDevelopmentMode: boolean;
    personas: AuthPersonaHint[];
  };
  health: Record<string, unknown> | null;
  ready: Record<string, unknown> | null;
}

export type ApiErrorKind = 'network' | 'abort' | 'http' | 'invalid-json';

export interface ApiResult<T = Record<string, unknown>> {
  ok: boolean;
  status: number;
  data: T;
  error?: string;
  errorKind?: ApiErrorKind;
}

/**
 * Abort an `AbortController` safely with an explicit non-Error string reason so
 * Chromium / Next.js dev overlays never synthesize an uncaught `AbortError: signal is aborted without reason`.
 */
export function safeAbort(ctrl: AbortController | null | undefined): void {
  if (!ctrl || ctrl.signal.aborted) return;
  try {
    ctrl.abort('cancelled');
  } catch {
    // ignore abort errors
  }
}

function isAbortLikeError(err: unknown, signal?: AbortSignal): boolean {
  if (signal?.aborted) return true;
  if (err === 'cancelled') return true;
  if (err && typeof err === 'object' && 'name' in err && (err as { name?: unknown }).name === 'AbortError') {
    return true;
  }
  return false;
}

export async function apiJson<T = Record<string, unknown>>(
  url: string,
  options?: {
    method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
    body?: unknown;
    csrfToken?: string;
    headers?: Record<string, string>;
    signal?: AbortSignal;
  },
): Promise<ApiResult<T>> {
  if (options?.signal?.aborted) {
    return {
      ok: false,
      status: 0,
      data: {} as T,
      error: 'aborted',
      errorKind: 'abort',
    };
  }
  const method = options?.method ?? 'GET';
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(options?.headers ?? {}),
  };
  if (options?.csrfToken && method !== 'GET') {
    headers['X-Studio-Csrf-Token'] = options.csrfToken;
  }
  let bodyStr: string | undefined;
  if (options?.body !== undefined) {
    headers['Content-Type'] = 'application/json; charset=utf-8';
    bodyStr = JSON.stringify(options.body);
  }
  let res: Response;
  try {
    // Do NOT forward `options.signal` to `window.fetch` for short JSON RPCs:
    // Next.js 16 dev-mode fetch instrumentation surfaces aborted fetch reasons
    // into the Runtime Error Overlay on React 19 StrictMode unmount/remount even
    // when caught. Logical cancellation via `options.signal.aborted` + caller
    // sequence guards discards stale responses cleanly without triggering overlays.
    res = await fetch(url, {
      method,
      headers,
      body: bodyStr,
      credentials: 'same-origin',
    });
  } catch (err) {
    if (isAbortLikeError(err, options?.signal)) {
      return {
        ok: false,
        status: 0,
        data: {} as T,
        error: 'aborted',
        errorKind: 'abort',
      };
    }
    const msg = err instanceof Error && err.message ? err.message : 'network-error';
    return {
      ok: false,
      status: 0,
      data: {} as T,
      error: msg,
      errorKind: 'network',
    };
  }
  if (options?.signal?.aborted) {
    return {
      ok: false,
      status: 0,
      data: {} as T,
      error: 'aborted',
      errorKind: 'abort',
    };
  }

  // Distinguish valid empty responses (204/205/empty body) from malformed JSON payloads
  let rawText = '';
  if (res.status !== 204 && res.status !== 205) {
    try {
      rawText = await res.text();
    } catch (err) {
      if (isAbortLikeError(err, options?.signal)) {
        return {
          ok: false,
          status: 0,
          data: {} as T,
          error: 'aborted',
          errorKind: 'abort',
        };
      }
      const msg = err instanceof Error && err.message ? err.message : 'network-read-error';
      return {
        ok: false,
        status: res.status,
        data: {} as T,
        error: msg,
        errorKind: 'network',
      };
    }
  }

  if (options?.signal?.aborted) {
    return {
      ok: false,
      status: 0,
      data: {} as T,
      error: 'aborted',
      errorKind: 'abort',
    };
  }

  let parsed: unknown = {};
  if (rawText.trim().length > 0) {
    try {
      parsed = JSON.parse(rawText);
    } catch {
      return {
        ok: false,
        status: res.status,
        data: {} as T,
        error: res.ok ? 'invalid-json-response' : `http-${res.status}`,
        errorKind: res.ok ? 'invalid-json' : 'http',
      };
    }
  }

  const errMsg =
    !res.ok && parsed && typeof parsed === 'object' && 'error' in parsed
      ? String((parsed as { error: unknown }).error)
      : !res.ok
        ? `http-${res.status}`
        : undefined;
  return {
    ok: res.ok,
    status: res.status,
    data: parsed as T,
    ...(errMsg ? { error: errMsg, errorKind: 'http' as const } : {}),
  };
}

export interface ParsedSseEvent {
  event: string;
  data: string;
  json?: Record<string, unknown>;
}

export interface ConsumeSseOptions {
  /** Maximum buffered bytes allowed for a single pending SSE event/line before aborting (default 4 MiB). */
  maxEventBytes?: number;
  /** Optional abort signal to cancel the stream cleanly. */
  signal?: AbortSignal;
}

const DEFAULT_MAX_SSE_EVENT_BYTES = 4 * 1024 * 1024;

/**
 * Incrementally parse `text/event-stream` chunks from BFF `/api/stream/...` without unbounded buffering.
 * Always cancels the reader before releasing its lock in `finally` and flushes decoder tails on EOF.
 */
export async function consumeSseStream(
  response: Response,
  onEvent: (ev: ParsedSseEvent) => void,
  options?: ConsumeSseOptions,
): Promise<void> {
  if (!response.body) {
    throw new Error('empty-sse-stream');
  }
  const maxEventBytes = Math.max(1024, options?.maxEventBytes ?? DEFAULT_MAX_SSE_EVENT_BYTES);
  const signal = options?.signal;
  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  const encoder = new TextEncoder();
  let buffer = '';
  let bufferedBytes = 0;

  const flushBlock = (block: string) => {
    const lines = block.split(/\r?\n/);
    let eventName = 'message';
    const dataLines: string[] = [];
    for (const line of lines) {
      if (!line || line.startsWith(':')) continue;
      if (line.startsWith('event:')) {
        eventName = line.slice(6).trim() || 'message';
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trimStart());
      }
    }
    if (dataLines.length === 0) return;
    const raw = dataLines.join('\n');
    let parsed: Record<string, unknown> | undefined;
    if (raw !== '[DONE]') {
      try {
        const obj = JSON.parse(raw);
        if (obj && typeof obj === 'object' && !Array.isArray(obj)) {
          parsed = obj as Record<string, unknown>;
        }
      } catch {
        // non-JSON frame
      }
    }
    onEvent({ event: eventName, data: raw, json: parsed });
  };

  const drainBlocks = () => {
    let splitIdx = buffer.search(/\r?\n\r?\n/);
    while (splitIdx !== -1) {
      const block = buffer.slice(0, splitIdx);
      if (encoder.encode(block).byteLength > maxEventBytes) {
        throw new Error('sse-event-buffer-exceeded');
      }
      const sepLen = buffer.slice(splitIdx).startsWith('\r\n\r\n') ? 4 : 2;
      buffer = buffer.slice(splitIdx + sepLen);
      bufferedBytes = encoder.encode(buffer).byteLength;
      flushBlock(block);
      splitIdx = buffer.search(/\r?\n\r?\n/);
    }
  };

  const onAbort = () => {
    void reader.cancel().catch(() => {
      // ignore cancel errors triggered during abort
    });
  };
  if (signal) {
    if (signal.aborted) {
      onAbort();
    } else {
      signal.addEventListener('abort', onAbort, { once: true });
    }
  }

  try {
    while (true) {
      if (signal?.aborted) break;
      let chunk: ReadableStreamReadResult<Uint8Array>;
      try {
        chunk = await reader.read();
      } catch (err) {
        if (signal?.aborted) break;
        throw err;
      }
      const { done, value } = chunk;
      if (done) break;
      if (value && value.byteLength > 0) {
        if (bufferedBytes + value.byteLength > maxEventBytes && !value.includes(10) && !value.includes(13)) {
          throw new Error('sse-event-buffer-exceeded');
        }
        bufferedBytes += value.byteLength;
        buffer += decoder.decode(value, { stream: true });
        drainBlocks();
        if (bufferedBytes > maxEventBytes) {
          throw new Error('sse-event-buffer-exceeded');
        }
      }
    }
    if (!signal?.aborted) {
      // Flush any multi-byte UTF-8 tail retained by TextDecoder
      const tail = decoder.decode();
      if (tail) {
        buffer += tail;
        bufferedBytes = encoder.encode(buffer).byteLength;
        drainBlocks();
        if (bufferedBytes > maxEventBytes) {
          throw new Error('sse-event-buffer-exceeded');
        }
      }
      if (buffer.trim()) {
        if (encoder.encode(buffer).byteLength > maxEventBytes) {
          throw new Error('sse-event-buffer-exceeded');
        }
        flushBlock(buffer);
      }
    }
  } finally {
    if (signal) {
      signal.removeEventListener('abort', onAbort);
    }
    try {
      await reader.cancel();
    } catch {
      // ignore cancel errors on already-closed or errored streams
    }
    try {
      reader.releaseLock();
    } catch {
      // ignore release errors
    }
  }
}
