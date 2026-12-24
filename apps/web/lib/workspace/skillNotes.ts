/**
 * Client-local per-(tenant, principal, skill) custom prompt notes for Workspace Prompt Templates.
 *
 * Security boundary:
 *  - Strictly scoped by `(tenantId, principalId, skillId)` so switching accounts/tenants never leaks notes.
 *  - Purely advisory user prompt suffix — never alters backend RBAC, entitlements, or tool permissions.
 */

const MAX_NOTE_LEN = 1200;

function storageKey(tenantId: string, principalId: string, skillId: string): string {
  return `veronica.skillNote.v1:${tenantId || 'anon'}:${principalId || 'anon'}:${skillId}`;
}

export function loadSkillCustomNote(tenantId: string, principalId: string, skillId: string): string {
  if (typeof window === 'undefined' || !skillId) return '';
  try {
    const raw = window.localStorage.getItem(storageKey(tenantId, principalId, skillId));
    return typeof raw === 'string' ? raw.slice(0, MAX_NOTE_LEN) : '';
  } catch {
    return '';
  }
}

export function saveSkillCustomNote(
  tenantId: string,
  principalId: string,
  skillId: string,
  note: string,
): void {
  if (typeof window === 'undefined' || !skillId) return;
  const key = storageKey(tenantId, principalId, skillId);
  const trimmed = note.trim().slice(0, MAX_NOTE_LEN);
  try {
    if (!trimmed) {
      window.localStorage.removeItem(key);
    } else {
      window.localStorage.setItem(key, trimmed);
    }
  } catch {
    // ignore storage quota/privacy errors
  }
}
