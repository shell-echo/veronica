/**
 * Tenant- and principal-scoped workspace session preferences:
 * custom title (rename), pin, archive, and project assignment.
 *
 * Stored in `localStorage` under a tenant+principal namespaced key and synchronized
 * across embedded views (`/chat`, `/library`, `/projects`, ⌘K) via a custom window event.
 */

export interface SessionPreferenceEntry {
  title?: string;
  pinned?: boolean;
  pinnedAt?: number;
  archived?: boolean;
  archivedAt?: number;
  projectId?: string;
}

export type SessionPreferenceMap = Record<string, SessionPreferenceEntry>;

export const SESSION_PREFS_EVENT = 'veronica:session-prefs-changed';
const STORAGE_PREFIX = 'veronica.sessionPrefs.v1:';
const MAX_TITLE_LEN = 120;

export function buildSessionPrefsScope(tenantId?: string | null, principalId?: string | null): string {
  const t = (tenantId ?? '').trim();
  const p = (principalId ?? '').trim();
  if (!t || !p) return '';
  return `${STORAGE_PREFIX}${encodeURIComponent(t)}:${encodeURIComponent(p)}`;
}

export function sanitizeSessionTitle(raw: string): string {
  return raw.replace(/[\r\n\t]+/g, ' ').replace(/\s{2,}/g, ' ').trim().slice(0, MAX_TITLE_LEN);
}

export function loadSessionPreferences(scopeKey: string): SessionPreferenceMap {
  if (!scopeKey || typeof window === 'undefined') return {};
  try {
    const raw = window.localStorage.getItem(scopeKey);
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {};
    const out: SessionPreferenceMap = {};
    for (const [sid, val] of Object.entries(parsed as Record<string, unknown>)) {
      if (!sid || !val || typeof val !== 'object' || Array.isArray(val)) continue;
      const rec = val as Record<string, unknown>;
      const entry: SessionPreferenceEntry = {};
      if (typeof rec.title === 'string' && rec.title.trim()) {
        entry.title = sanitizeSessionTitle(rec.title);
      }
      if (rec.pinned === true) {
        entry.pinned = true;
        if (typeof rec.pinnedAt === 'number' && Number.isFinite(rec.pinnedAt)) {
          entry.pinnedAt = rec.pinnedAt;
        }
      }
      if (rec.archived === true) {
        entry.archived = true;
        if (typeof rec.archivedAt === 'number' && Number.isFinite(rec.archivedAt)) {
          entry.archivedAt = rec.archivedAt;
        }
      }
      if (typeof rec.projectId === 'string' && rec.projectId.trim()) {
        entry.projectId = rec.projectId.trim();
      }
      if (Object.keys(entry).length > 0) {
        out[sid] = entry;
      }
    }
    return out;
  } catch {
    return {};
  }
}

export function saveSessionPreferences(scopeKey: string, map: SessionPreferenceMap): boolean {
  if (!scopeKey || typeof window === 'undefined') return false;
  try {
    window.localStorage.setItem(scopeKey, JSON.stringify(map));
    window.dispatchEvent(new CustomEvent(SESSION_PREFS_EVENT, { detail: { scopeKey } }));
    return true;
  } catch {
    return false;
  }
}

export function updateSessionPreference(
  scopeKey: string,
  sessionId: string,
  updater: (prev: SessionPreferenceEntry) => SessionPreferenceEntry,
): SessionPreferenceMap {
  const current = loadSessionPreferences(scopeKey);
  const nextEntry = updater(current[sessionId] ?? {});
  const cleaned: SessionPreferenceEntry = {};
  if (nextEntry.title && sanitizeSessionTitle(nextEntry.title)) {
    cleaned.title = sanitizeSessionTitle(nextEntry.title);
  }
  if (nextEntry.pinned) {
    cleaned.pinned = true;
    cleaned.pinnedAt = nextEntry.pinnedAt ?? Date.now();
  }
  if (nextEntry.archived) {
    cleaned.archived = true;
    cleaned.archivedAt = nextEntry.archivedAt ?? Date.now();
    // Archived sessions are unpinned automatically so they never appear in both sections.
    delete cleaned.pinned;
    delete cleaned.pinnedAt;
  }
  if (nextEntry.projectId && nextEntry.projectId.trim()) {
    cleaned.projectId = nextEntry.projectId.trim();
  }
  const nextMap = { ...current };
  if (Object.keys(cleaned).length === 0) {
    delete nextMap[sessionId];
  } else {
    nextMap[sessionId] = cleaned;
  }
  saveSessionPreferences(scopeKey, nextMap);
  return nextMap;
}

export function setSessionCustomTitle(scopeKey: string, sessionId: string, title: string): SessionPreferenceMap {
  return updateSessionPreference(scopeKey, sessionId, (prev) => ({
    ...prev,
    title: sanitizeSessionTitle(title) || undefined,
  }));
}

export function toggleSessionPinned(scopeKey: string, sessionId: string): SessionPreferenceMap {
  return updateSessionPreference(scopeKey, sessionId, (prev) => {
    const willPin = !prev.pinned;
    return {
      ...prev,
      pinned: willPin || undefined,
      pinnedAt: willPin ? Date.now() : undefined,
      archived: willPin ? undefined : prev.archived,
      archivedAt: willPin ? undefined : prev.archivedAt,
    };
  });
}

export function toggleSessionArchived(scopeKey: string, sessionId: string): SessionPreferenceMap {
  return updateSessionPreference(scopeKey, sessionId, (prev) => {
    const willArchive = !prev.archived;
    return {
      ...prev,
      archived: willArchive || undefined,
      archivedAt: willArchive ? Date.now() : undefined,
      pinned: willArchive ? undefined : prev.pinned,
      pinnedAt: willArchive ? undefined : prev.pinnedAt,
    };
  });
}

export function assignSessionToProject(
  scopeKey: string,
  sessionId: string,
  projectId: string | null,
): SessionPreferenceMap {
  return updateSessionPreference(scopeKey, sessionId, (prev) => ({
    ...prev,
    projectId: projectId?.trim() || undefined,
  }));
}

export function removeSessionPreference(scopeKey: string, sessionId: string): SessionPreferenceMap {
  const current = loadSessionPreferences(scopeKey);
  if (!(sessionId in current)) return current;
  const next = { ...current };
  delete next[sessionId];
  saveSessionPreferences(scopeKey, next);
  return next;
}

export function clearProjectFromAllSessions(scopeKey: string, projectId: string): SessionPreferenceMap {
  const target = projectId.trim();
  if (!target) return loadSessionPreferences(scopeKey);
  const current = loadSessionPreferences(scopeKey);
  let mutated = false;
  const next: SessionPreferenceMap = {};
  for (const [sid, entry] of Object.entries(current)) {
    if (entry.projectId === target) {
      mutated = true;
      const copy = { ...entry };
      delete copy.projectId;
      if (Object.keys(copy).length > 0) {
        next[sid] = copy;
      }
    } else {
      next[sid] = entry;
    }
  }
  if (mutated) {
    saveSessionPreferences(scopeKey, next);
  }
  return mutated ? next : current;
}

export function partitionSessionsByPreference<T extends { session_id: string }>(
  sessions: T[],
  prefs: SessionPreferenceMap,
): { pinned: T[]; active: T[]; archived: T[] } {
  const pinned: T[] = [];
  const active: T[] = [];
  const archived: T[] = [];
  for (const s of sessions) {
    const p = prefs[s.session_id];
    if (p?.archived) {
      archived.push(s);
    } else if (p?.pinned) {
      pinned.push(s);
    } else {
      active.push(s);
    }
  }
  pinned.sort((a, b) => (prefs[b.session_id]?.pinnedAt ?? 0) - (prefs[a.session_id]?.pinnedAt ?? 0));
  return { pinned, active, archived };
}
