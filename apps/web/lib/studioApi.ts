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

export interface ApiResult<T = Record<string, unknown>> {
  ok: boolean;
  status: number;
  data: T;
  error?: string;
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
      };
    }
    throw err;
  }
  if (options?.signal?.aborted) {
    return {
      ok: false,
      status: 0,
      data: {} as T,
      error: 'aborted',
    };
  }
  let parsed: unknown = {};
  try {
    parsed = await res.json();
  } catch (err) {
    if (isAbortLikeError(err, options?.signal)) {
      return {
        ok: false,
        status: 0,
        data: {} as T,
        error: 'aborted',
      };
    }
    parsed = {};
  }
  if (options?.signal?.aborted) {
    return {
      ok: false,
      status: 0,
      data: {} as T,
      error: 'aborted',
    };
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
    error: errMsg,
  };
}

export interface ParsedSseEvent {
  event: string;
  data: string;
  json?: Record<string, unknown>;
}

/**
 * Incrementally parse `text/event-stream` chunks from BFF `/api/stream/...` without buffering.
 */
export async function consumeSseStream(
  response: Response,
  onEvent: (ev: ParsedSseEvent) => void,
): Promise<void> {
  if (!response.body) {
    throw new Error('empty-sse-stream');
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';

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

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let splitIdx = buffer.search(/\r?\n\r?\n/);
    while (splitIdx !== -1) {
      const block = buffer.slice(0, splitIdx);
      const sepLen = buffer.slice(splitIdx).startsWith('\r\n\r\n') ? 4 : 2;
      buffer = buffer.slice(splitIdx + sepLen);
      flushBlock(block);
      splitIdx = buffer.search(/\r?\n\r?\n/);
    }
  }
  if (buffer.trim()) {
    flushBlock(buffer);
  }
}
