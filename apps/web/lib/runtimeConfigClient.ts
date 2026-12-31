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

export const RUNTIME_CONFIG_SNAPSHOT_KEY = 'veronica_runtime_config_snapshot_v1';
export const RUNTIME_CONFIG_SNAPSHOT_TTL_MS = 5 * 60 * 1000;
const MAX_FUTURE_SKEW_MS = 60 * 1000;

interface RuntimeConfigSnapshotEnvelope {
  v: 1;
  savedAt: number;
  data: ClientRuntimeConfig;
}

function resolveSessionStorage(): Storage | null {
  try {
    if (typeof window === 'undefined' || !window) return null;
    const storage = window.sessionStorage;
    if (!storage || typeof storage.getItem !== 'function') return null;
    return storage;
  } catch {
    return null;
  }
}

function clearRuntimeConfigSnapshot(storageOverride?: Pick<Storage, 'removeItem'>): void {
  try {
    const storage = storageOverride ?? resolveSessionStorage();
    if (!storage || typeof storage.removeItem !== 'function') return;
    storage.removeItem(RUNTIME_CONFIG_SNAPSHOT_KEY);
  } catch {
    // ignore storage access errors
  }
}

function writeRuntimeConfigSnapshot(
  config: ClientRuntimeConfig,
  options?: { storage?: Pick<Storage, 'setItem'>; now?: number },
): void {
  try {
    const storage = options?.storage ?? resolveSessionStorage();
    if (!storage || typeof storage.setItem !== 'function') return;
    const now = typeof options?.now === 'number' && Number.isFinite(options.now) ? options.now : Date.now();
    const envelope: RuntimeConfigSnapshotEnvelope = {
      v: 1,
      savedAt: now,
      data: {
        isolatedPreviewOrigin: config.isolatedPreviewOrigin.trim(),
        allowSandboxedHtmlInteraction: config.allowSandboxedHtmlInteraction === true,
        controlPlaneUrl: sanitizeClientControlPlaneUrl(config.controlPlaneUrl, '/admin'),
        platformApiEnabled: config.platformApiEnabled !== false,
      },
    };
    storage.setItem(RUNTIME_CONFIG_SNAPSHOT_KEY, JSON.stringify(envelope));
  } catch {
    // ignore storage quota or privacy mode errors
  }
}

export function readRuntimeConfigSnapshot(options?: {
  storage?: Pick<Storage, 'getItem' | 'removeItem'>;
  now?: number;
}): ClientRuntimeConfig | null {
  try {
    const storage = options?.storage ?? resolveSessionStorage();
    if (!storage || typeof storage.getItem !== 'function') return null;
    const rawText = storage.getItem(RUNTIME_CONFIG_SNAPSHOT_KEY);
    if (!rawText) return null;

    const parsed: unknown = JSON.parse(rawText);
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      clearRuntimeConfigSnapshot(storage);
      return null;
    }
    const env = parsed as Record<string, unknown>;
    const now = typeof options?.now === 'number' && Number.isFinite(options.now) ? options.now : Date.now();
    if (
      env.v !== 1 ||
      typeof env.savedAt !== 'number' ||
      !Number.isFinite(env.savedAt) ||
      now - env.savedAt > RUNTIME_CONFIG_SNAPSHOT_TTL_MS ||
      env.savedAt - now > MAX_FUTURE_SKEW_MS
    ) {
      clearRuntimeConfigSnapshot(storage);
      return null;
    }
    const rawData = env.data;
    if (!rawData || typeof rawData !== 'object' || Array.isArray(rawData)) {
      clearRuntimeConfigSnapshot(storage);
      return null;
    }
    const data = rawData as Record<string, unknown>;
    if (
      typeof data.isolatedPreviewOrigin !== 'string' ||
      typeof data.allowSandboxedHtmlInteraction !== 'boolean' ||
      typeof data.controlPlaneUrl !== 'string' ||
      typeof data.platformApiEnabled !== 'boolean'
    ) {
      clearRuntimeConfigSnapshot(storage);
      return null;
    }
    return {
      isolatedPreviewOrigin: data.isolatedPreviewOrigin.trim(),
      allowSandboxedHtmlInteraction: data.allowSandboxedHtmlInteraction,
      controlPlaneUrl: sanitizeClientControlPlaneUrl(data.controlPlaneUrl, '/admin'),
      platformApiEnabled: data.platformApiEnabled,
    };
  } catch {
    clearRuntimeConfigSnapshot(options?.storage);
    return null;
  }
}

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
let cacheEpoch = 0;

export function getCachedRuntimeConfig(): ClientRuntimeConfig {
  return cachedConfig ?? readRuntimeConfigSnapshot() ?? DEFAULT_CLIENT_RUNTIME_CONFIG;
}

export function hasCachedRuntimeConfig(): boolean {
  return cachedConfig !== null;
}

/**
 * Override or reset the cached `isolatedPreviewOrigin` in the unified runtime config cache.
 * Passing `null` clears the cached runtime config so the next `fetchRuntimeConfig()` reloads `/api/config`.
 */
export function setCachedRuntimeIsolatedPreviewOrigin(origin: string | null): void {
  cacheEpoch += 1;
  inflightPromise = null;
  if (origin === null) {
    cachedConfig = null;
    clearRuntimeConfigSnapshot();
    return;
  }
  cachedConfig = {
    ...(cachedConfig ?? readRuntimeConfigSnapshot() ?? DEFAULT_CLIENT_RUNTIME_CONFIG),
    isolatedPreviewOrigin: origin.trim(),
  };
  writeRuntimeConfigSnapshot(cachedConfig);
}

export function resetRuntimeConfigCacheForTests(): void {
  cacheEpoch += 1;
  cachedConfig = null;
  inflightPromise = null;
  clearRuntimeConfigSnapshot();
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
    return getCachedRuntimeConfig();
  }

  const reqEpoch = cacheEpoch;
  const pending = (async (): Promise<ClientRuntimeConfig> => {
    try {
      const res = await fetchFn('/api/config', {
        method: 'GET',
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
        signal: options?.signal,
      });
      if (!res.ok) {
        return getCachedRuntimeConfig();
      }
      const raw = (await res.json()) as Record<string, unknown> | null;
      if (!raw || typeof raw !== 'object') {
        return getCachedRuntimeConfig();
      }
      const next: ClientRuntimeConfig = {
        isolatedPreviewOrigin:
          typeof raw.isolatedPreviewOrigin === 'string' ? raw.isolatedPreviewOrigin.trim() : '',
        allowSandboxedHtmlInteraction: raw.allowSandboxedHtmlInteraction === true,
        controlPlaneUrl: sanitizeClientControlPlaneUrl(raw.controlPlaneUrl, '/admin'),
        platformApiEnabled: raw.platformApiEnabled !== false,
      };
      if (reqEpoch === cacheEpoch) {
        cachedConfig = next;
        writeRuntimeConfigSnapshot(next);
      }
      return reqEpoch === cacheEpoch ? next : getCachedRuntimeConfig();
    } catch {
      return getCachedRuntimeConfig();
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
