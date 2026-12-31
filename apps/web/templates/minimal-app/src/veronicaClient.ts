export interface RuntimeConfig {
  isolatedPreviewOrigin: string;
  allowSandboxedHtmlInteraction: boolean;
  tenantConsoleUrl?: string;
  controlPlaneUrl: string;
  platformApiEnabled: boolean;
}

export interface DevPersona {
  id: string;
  label: string;
  tenantId: string;
  principalId: string;
  badge?: string;
}

export interface AuthSessionInfo {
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
  tenantState?: string;
  authProvider?: {
    id: 'local-dev' | 'oidc';
    displayName: string;
    isDevelopmentMode: boolean;
    personas: DevPersona[];
  };
  health?: Record<string, unknown> | null;
}

export interface AgentSessionSummary {
  session_id: string;
  grant_id?: string;
  state?: string;
  message_count?: number;
}

export interface AgentGrantSummary {
  grant_id: string;
  state?: string;
}

export interface ApiResult<T> {
  ok: boolean;
  status: number;
  data: T;
  error?: string;
}

export interface TurnStreamEvent {
  event: string;
  payload: Record<string, unknown>;
  raw: string;
}

const MAX_SSE_EVENT_BYTES = 4 * 1024 * 1024;

export async function apiJson<T>(
  url: string,
  options?: {
    method?: 'GET' | 'POST' | 'DELETE';
    body?: unknown;
    csrfToken?: string;
    signal?: AbortSignal;
  },
): Promise<ApiResult<T>> {
  const method = options?.method ?? 'GET';
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (options?.csrfToken && method !== 'GET') {
    headers['X-Studio-Csrf-Token'] = options.csrfToken;
  }
  let body: string | undefined;
  if (options?.body !== undefined) {
    headers['Content-Type'] = 'application/json; charset=utf-8';
    body = JSON.stringify(options.body);
  }
  try {
    const res = await fetch(url, {
      method,
      headers,
      body,
      credentials: 'same-origin',
      signal: options?.signal,
    });
    const text = res.status === 204 ? '' : await res.text();
    const parsed = text.trim() ? (JSON.parse(text) as Record<string, unknown>) : {};
    const error = !res.ok
      ? typeof parsed.error === 'string'
        ? parsed.error
        : `http-${res.status}`
      : undefined;
    return { ok: res.ok, status: res.status, data: parsed as T, error };
  } catch (err) {
    return {
      ok: false,
      status: 0,
      data: {} as T,
      error: err instanceof Error ? err.message : 'network-error',
    };
  }
}

export const fetchRuntimeConfig = () => apiJson<RuntimeConfig>('/api/config');

export const fetchAuthSession = () => apiJson<AuthSessionInfo>('/api/auth/session');

export const loginWithPersona = (personaId: string) =>
  apiJson<AuthSessionInfo>('/api/auth/login', { method: 'POST', body: { personaId } });

export const logoutSession = (csrfToken: string) =>
  apiJson<{ authenticated: boolean }>('/api/auth/logout', { method: 'POST', csrfToken });

export const listAgentGrants = () =>
  apiJson<{ grants?: AgentGrantSummary[] }>('/api/tenant/agent/grants');

export const listAgentSessions = () =>
  apiJson<{ sessions?: AgentSessionSummary[] }>('/api/tenant/agent/sessions');

export const createAgentSession = (csrfToken: string, grantId?: string) => {
  const sessionId = `sess-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;
  return apiJson<{ session_id?: string }>('/api/tenant/agent/sessions', {
    method: 'POST',
    csrfToken,
    body: {
      session_id: sessionId,
      ...(grantId ? { grant_id: grantId } : {}),
      system_prompt: 'You are a concise, helpful assistant governed by Veronica.',
    },
  });
};

export async function streamAgentTurn(
  sessionId: string,
  message: string,
  csrfToken: string,
  onEvent: (event: TurnStreamEvent) => void,
  signal: AbortSignal,
): Promise<{ ok: boolean; error?: string }> {
  const res = await fetch(
    `/api/stream/agent/sessions/${encodeURIComponent(sessionId)}/turns/stream`,
    {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        Accept: 'text/event-stream',
        'Content-Type': 'application/json; charset=utf-8',
        'X-Studio-Csrf-Token': csrfToken,
      },
      body: JSON.stringify({
        auto_route: true,
        message,
        work_order_id: `wo-${Date.now().toString(36)}`,
        max_tokens: 2048,
      }),
      signal,
    },
  );
  if (!res.ok) {
    let errCode = `http-${res.status}`;
    try {
      const parsed = (await res.json()) as { error?: unknown };
      if (typeof parsed.error === 'string') errCode = parsed.error;
    } catch {
      // keep status code
    }
    return { ok: false, error: errCode };
  }
  if (!res.body) return { ok: false, error: 'empty-sse-stream' };

  const reader = res.body.getReader();
  const decoder = new TextDecoder('utf-8');
  const encoder = new TextEncoder();
  let buffer = '';

  const emitBlock = (block: string) => {
    let eventName = 'message';
    const dataLines: string[] = [];
    for (const line of block.split(/\r?\n/)) {
      if (!line || line.startsWith(':')) continue;
      if (line.startsWith('event:')) eventName = line.slice(6).trim() || 'message';
      else if (line.startsWith('data:')) dataLines.push(line.slice(5).trimStart());
    }
    if (dataLines.length === 0) return;
    const raw = dataLines.join('\n');
    let json: Record<string, unknown> = {};
    if (raw !== '[DONE]') {
      try {
        const obj = JSON.parse(raw);
        if (obj && typeof obj === 'object' && !Array.isArray(obj)) {
          json = obj as Record<string, unknown>;
        }
      } catch {
        // non-JSON frame
      }
    }
    const payload =
      json.payload && typeof json.payload === 'object' && !Array.isArray(json.payload)
        ? (json.payload as Record<string, unknown>)
        : json;
    const resolvedEvent = String(json.event_type ?? json.type ?? eventName);
    onEvent({ event: resolvedEvent, payload, raw });
  };

  const drain = () => {
    let idx = buffer.search(/\r?\n\r?\n/);
    while (idx !== -1) {
      const block = buffer.slice(0, idx);
      if (encoder.encode(block).byteLength > MAX_SSE_EVENT_BYTES) {
        throw new Error('sse-event-buffer-exceeded');
      }
      const sepLen = buffer.slice(idx).startsWith('\r\n\r\n') ? 4 : 2;
      buffer = buffer.slice(idx + sepLen);
      emitBlock(block);
      idx = buffer.search(/\r?\n\r?\n/);
    }
  };

  try {
    while (!signal.aborted) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      drain();
      if (encoder.encode(buffer).byteLength > MAX_SSE_EVENT_BYTES) {
        throw new Error('sse-event-buffer-exceeded');
      }
    }
    if (!signal.aborted) {
      buffer += decoder.decode();
      drain();
      if (buffer.trim()) emitBlock(buffer);
    }
    return { ok: true };
  } catch (err) {
    if (signal.aborted) return { ok: true };
    return { ok: false, error: err instanceof Error ? err.message : 'stream-failed' };
  } finally {
    try {
      await reader.cancel();
    } catch {
      // ignore cancel errors
    }
    reader.releaseLock();
  }
}
