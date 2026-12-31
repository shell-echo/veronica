/**
 * Pure TypeScript (zero-React, zero-vertical) non-secret `sessionStorage` bootstrap snapshot
 * for instantaneous zero-skeleton cross-SPA plane switching (`/chat` <-> `/tenant` <-> `/admin`).
 *
 * Security invariants:
 * - NEVER persists `csrfToken` (explicitly stripped/omitted via strict allowlist on both write & read).
 * - NEVER persists unauthenticated responses (`!info.authenticated` clears any stored snapshot).
 * - Strictly bounded TTL (5 minutes) + session `expiresAt` validation + fail-closed schema parsing.
 * - Safe in SSR, Node test runtimes, private browsing, and restricted storage environments.
 */

import type { AuthPersonaHint } from '@/server/auth/AuthProvider';
import type { SessionInfoResponse } from '@/lib/studioApi';

export const SHELL_SESSION_SNAPSHOT_KEY = 'veronica_shell_session_snapshot_v1';
export const SHELL_SESSION_SNAPSHOT_TTL_MS = 5 * 60 * 1000;
const MAX_FUTURE_SKEW_MS = 60 * 1000;

interface ShellSessionSnapshotEnvelope {
  v: 1;
  savedAt: number;
  data: Omit<SessionInfoResponse, 'csrfToken'>;
}

type ReadableStorage = Pick<Storage, 'getItem' | 'removeItem'>;
type WritableStorage = Pick<Storage, 'setItem' | 'removeItem'>;
type RemovableStorage = Pick<Storage, 'removeItem'>;

function resolveDefaultSessionStorage(): Storage | null {
  try {
    if (typeof window === 'undefined' || !window) return null;
    const storage = window.sessionStorage;
    if (!storage || typeof storage.getItem !== 'function') return null;
    return storage;
  } catch {
    return null;
  }
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

function sanitizeStringArray(raw: unknown): string[] | undefined {
  if (!Array.isArray(raw)) return undefined;
  const out: string[] = [];
  for (const item of raw) {
    if (typeof item === 'string') {
      out.push(item);
    }
  }
  return out;
}

function sanitizeAuthPersonas(raw: unknown): AuthPersonaHint[] {
  if (!Array.isArray(raw)) return [];
  const out: AuthPersonaHint[] = [];
  for (const item of raw) {
    if (!isPlainRecord(item)) continue;
    if (
      typeof item.id === 'string' &&
      typeof item.label === 'string' &&
      typeof item.description === 'string' &&
      typeof item.tenantId === 'string' &&
      typeof item.principalId === 'string' &&
      typeof item.badge === 'string'
    ) {
      out.push({
        id: item.id,
        label: item.label,
        description: item.description,
        tenantId: item.tenantId,
        principalId: item.principalId,
        badge: item.badge,
      });
    }
  }
  return out;
}

function sanitizeNullableRecord(raw: unknown): Record<string, unknown> | null {
  if (!isPlainRecord(raw)) return null;
  // Shallow-clone through JSON round-trip? Input is already parsed JSON or plain API DTO.
  // Explicitly strip any accidental secret-like top-level key if ever attached.
  const out: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(raw)) {
    if (key === 'csrfToken' || key === 'token' || key === 'secret') continue;
    out[key] = value;
  }
  return out;
}

function isSessionExpired(expiresAt: number, nowMs: number): boolean {
  if (!Number.isFinite(expiresAt) || expiresAt <= 0) return true;
  // Backend session `expiresAt` is epoch seconds (~1e9); support epoch ms (>= 1e12) defensively.
  const expiresAtMs = expiresAt < 1e12 ? expiresAt * 1000 : expiresAt;
  return expiresAtMs <= nowMs;
}

/**
 * Strictly validate and project a `SessionInfoResponse` into a non-secret allowlisted DTO
 * with `csrfToken` completely absent (`'csrfToken' in result === false`).
 */
function sanitizeAuthenticatedSessionInfo(
  raw: unknown,
  nowMs: number,
): Omit<SessionInfoResponse, 'csrfToken'> | null {
  if (!isPlainRecord(raw)) return null;
  if (raw.authenticated !== true) return null;

  const rawSession = raw.session;
  if (!isPlainRecord(rawSession)) return null;
  if (
    typeof rawSession.tenantId !== 'string' ||
    !rawSession.tenantId.trim() ||
    typeof rawSession.principalId !== 'string' ||
    !rawSession.principalId.trim() ||
    typeof rawSession.displayName !== 'string' ||
    typeof rawSession.email !== 'string' ||
    (rawSession.provider !== 'local-dev' && rawSession.provider !== 'oidc') ||
    typeof rawSession.expiresAt !== 'number' ||
    isSessionExpired(rawSession.expiresAt, nowMs)
  ) {
    return null;
  }

  const rawProvider = raw.authProvider;
  if (!isPlainRecord(rawProvider)) return null;
  if (
    (rawProvider.id !== 'local-dev' && rawProvider.id !== 'oidc') ||
    typeof rawProvider.displayName !== 'string' ||
    typeof rawProvider.isDevelopmentMode !== 'boolean'
  ) {
    return null;
  }

  const sanitized: Omit<SessionInfoResponse, 'csrfToken'> = {
    authenticated: true,
    session: {
      tenantId: rawSession.tenantId,
      principalId: rawSession.principalId,
      displayName: rawSession.displayName,
      email: rawSession.email,
      provider: rawSession.provider,
      expiresAt: rawSession.expiresAt,
    },
    authProvider: {
      id: rawProvider.id,
      displayName: rawProvider.displayName,
      isDevelopmentMode: rawProvider.isDevelopmentMode,
      personas: sanitizeAuthPersonas(rawProvider.personas),
    },
    health: sanitizeNullableRecord(raw.health),
    ready: sanitizeNullableRecord(raw.ready),
  };

  const tenantPermissions = sanitizeStringArray(raw.tenantPermissions);
  if (tenantPermissions !== undefined) sanitized.tenantPermissions = tenantPermissions;
  const tenantRoles = sanitizeStringArray(raw.tenantRoles);
  if (tenantRoles !== undefined) sanitized.tenantRoles = tenantRoles;
  if (typeof raw.tenantState === 'string') sanitized.tenantState = raw.tenantState;
  if (typeof raw.rbacEnabled === 'boolean') sanitized.rbacEnabled = raw.rbacEnabled;
  const platformPermissions = sanitizeStringArray(raw.platformPermissions);
  if (platformPermissions !== undefined) sanitized.platformPermissions = platformPermissions;
  const platformRoles = sanitizeStringArray(raw.platformRoles);
  if (platformRoles !== undefined) sanitized.platformRoles = platformRoles;
  if (typeof raw.platformRbacConfigured === 'boolean') {
    sanitized.platformRbacConfigured = raw.platformRbacConfigured;
  }
  const hitlApprovalTools = sanitizeStringArray(raw.hitlApprovalTools);
  if (hitlApprovalTools !== undefined) sanitized.hitlApprovalTools = hitlApprovalTools;

  return sanitized;
}

export function clearShellSessionSnapshot(options?: { storage?: RemovableStorage }): void {
  try {
    const storage = options?.storage ?? resolveDefaultSessionStorage();
    if (!storage || typeof storage.removeItem !== 'function') return;
    storage.removeItem(SHELL_SESSION_SNAPSHOT_KEY);
  } catch {
    // Fail closed on storage access restrictions (e.g. private browsing).
  }
}

export function writeShellSessionSnapshot(
  info: SessionInfoResponse,
  options?: { storage?: WritableStorage; now?: number },
): void {
  try {
    const storage = options?.storage ?? resolveDefaultSessionStorage();
    if (!storage) return;
    const now = typeof options?.now === 'number' && Number.isFinite(options.now) ? options.now : Date.now();
    const sanitized = sanitizeAuthenticatedSessionInfo(info, now);
    if (!sanitized) {
      clearShellSessionSnapshot({ storage });
      return;
    }
    const envelope: ShellSessionSnapshotEnvelope = {
      v: 1,
      savedAt: now,
      data: sanitized,
    };
    storage.setItem(SHELL_SESSION_SNAPSHOT_KEY, JSON.stringify(envelope));
  } catch {
    // Ignore quota or storage restriction errors cleanly.
  }
}

export function readShellSessionSnapshot(options?: {
  storage?: ReadableStorage;
  now?: number;
}): SessionInfoResponse | null {
  try {
    const storage = options?.storage ?? resolveDefaultSessionStorage();
    if (!storage || typeof storage.getItem !== 'function') return null;
    const rawText = storage.getItem(SHELL_SESSION_SNAPSHOT_KEY);
    if (!rawText) return null;

    const parsed: unknown = JSON.parse(rawText);
    if (!isPlainRecord(parsed) || parsed.v !== 1) {
      clearShellSessionSnapshot({ storage });
      return null;
    }
    const savedAt = parsed.savedAt;
    const now = typeof options?.now === 'number' && Number.isFinite(options.now) ? options.now : Date.now();
    if (
      typeof savedAt !== 'number' ||
      !Number.isFinite(savedAt) ||
      now - savedAt > SHELL_SESSION_SNAPSHOT_TTL_MS ||
      savedAt - now > MAX_FUTURE_SKEW_MS
    ) {
      clearShellSessionSnapshot({ storage });
      return null;
    }

    const sanitized = sanitizeAuthenticatedSessionInfo(parsed.data, now);
    if (!sanitized) {
      clearShellSessionSnapshot({ storage });
      return null;
    }
    return sanitized;
  } catch {
    clearShellSessionSnapshot({ storage: options?.storage });
    return null;
  }
}
