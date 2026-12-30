/**
 * Pure TypeScript (zero-React, zero-Next) client for non-secret runtime BFF config (`GET /api/config`).
 */

export interface ClientRuntimeConfig {
  isolatedPreviewOrigin: string;
  allowSandboxedHtmlInteraction: boolean;
  controlPlaneUrl: string;
  platformApiEnabled: boolean;
}

export const DEFAULT_CLIENT_RUNTIME_CONFIG: ClientRuntimeConfig = {
  isolatedPreviewOrigin: '',
  allowSandboxedHtmlInteraction: false,
  controlPlaneUrl: '/admin',
  platformApiEnabled: true,
};

const CONTROL_CHAR_RE = /[\u0000-\u001f\u007f]/;

function sanitizeClientControlPlaneUrl(raw: unknown, fallback = '/admin'): string {
  if (typeof raw !== 'string') return fallback;
  const trimmed = raw.trim();
  if (!trimmed || CONTROL_CHAR_RE.test(trimmed) || /\s/.test(trimmed)) return fallback;
  if (trimmed.startsWith('/')) {
    if (trimmed.startsWith('//') || trimmed.includes('\\')) return fallback;
    return trimmed;
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return fallback;
    if (parsed.username || parsed.password) return fallback;
    return parsed.toString().replace(/\/+$/, '');
  } catch {
    return fallback;
  }
}

let cachedConfig: ClientRuntimeConfig | null = null;
let inflightPromise: Promise<ClientRuntimeConfig> | null = null;

export function getCachedRuntimeConfig(): ClientRuntimeConfig {
  return cachedConfig ?? DEFAULT_CLIENT_RUNTIME_CONFIG;
}

export function resetRuntimeConfigCacheForTests(): void {
  cachedConfig = null;
  inflightPromise = null;
}

export async function fetchRuntimeConfig(options?: {
  force?: boolean;
  fetchImpl?: typeof fetch;
  signal?: AbortSignal;
}): Promise<ClientRuntimeConfig> {
  if (!options?.force && cachedConfig !== null) {
    return cachedConfig;
  }
  if (!options?.force && inflightPromise) {
    return inflightPromise;
  }
  const fetchFn = options?.fetchImpl ?? globalThis.fetch;
  if (typeof fetchFn !== 'function') {
    return DEFAULT_CLIENT_RUNTIME_CONFIG;
  }

  const pending = (async (): Promise<ClientRuntimeConfig> => {
    try {
      const res = await fetchFn('/api/config', {
        method: 'GET',
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
        signal: options?.signal,
      });
      if (!res.ok) {
        return cachedConfig ?? DEFAULT_CLIENT_RUNTIME_CONFIG;
      }
      const raw = (await res.json()) as Record<string, unknown> | null;
      if (!raw || typeof raw !== 'object') {
        return cachedConfig ?? DEFAULT_CLIENT_RUNTIME_CONFIG;
      }
      const next: ClientRuntimeConfig = {
        isolatedPreviewOrigin:
          typeof raw.isolatedPreviewOrigin === 'string' ? raw.isolatedPreviewOrigin.trim() : '',
        allowSandboxedHtmlInteraction: raw.allowSandboxedHtmlInteraction === true,
        controlPlaneUrl: sanitizeClientControlPlaneUrl(raw.controlPlaneUrl, '/admin'),
        platformApiEnabled: raw.platformApiEnabled !== false,
      };
      cachedConfig = next;
      return next;
    } catch {
      return cachedConfig ?? DEFAULT_CLIENT_RUNTIME_CONFIG;
    }
  })();

  if (!options?.force) {
    inflightPromise = pending;
    void pending.finally(() => {
      if (inflightPromise === pending) {
        inflightPromise = null;
      }
    });
  }
  return pending;
}
