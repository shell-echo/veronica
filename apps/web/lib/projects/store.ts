/**
 * Multi-tenant Projects client store.
 *
 * - Strictly validates every record against `(tenantId, principalId)` and schema invariants.
 * - Separates remote read caching (`notify: false`) from business mutations (`notify: true`)
 *   so `listProjects()` can never trigger a self-amplifying GET feedback loop.
 * - Falls back to local tenant+principal-scoped storage ONLY when `/api/tenant/projects` is
 *   not mounted (HTTP 404/405/501); real 401/403/409/422/500 responses always fail honestly.
 */

import { apiJson } from '../studioApi.ts';

export type ProjectAccent = 'slate' | 'blue' | 'emerald' | 'amber' | 'violet' | 'rose';
export type ProjectState = 'active' | 'archived';

export interface ProjectKnowledgeNote {
  note_id: string;
  title: string;
  content: string;
  updated_at: number;
}

export interface ProjectRecord {
  project_id: string;
  tenant_id: string;
  owner_principal_id: string;
  name: string;
  description: string;
  accent: ProjectAccent;
  state: ProjectState;
  instructions: string;
  capability_ids: string[];
  knowledge_notes: ProjectKnowledgeNote[];
  session_ids: string[];
  version: number;
  created_at: number;
  updated_at: number;
}

export type ProjectOpResult<T> =
  | { ok: true; data: T; mode: 'remote' | 'local' }
  | { ok: false; status: number; error: string; conflict?: boolean };

export const PROJECTS_CHANGED_EVENT = 'veronica:projects-changed';
const STORAGE_PREFIX = 'veronica.projects.v1:';
const VALID_ACCENTS = new Set<ProjectAccent>(['slate', 'blue', 'emerald', 'amber', 'violet', 'rose']);
const VALID_STATES = new Set<ProjectState>(['active', 'archived']);
const inflightListRequests = new Map<string, Promise<ProjectOpResult<ProjectRecord[]>>>();

export function buildProjectsScope(tenantId?: string | null, principalId?: string | null): string {
  const t = (tenantId ?? '').trim();
  const p = (principalId ?? '').trim();
  if (!t || !p) return '';
  return `${STORAGE_PREFIX}${encodeURIComponent(t)}:${encodeURIComponent(p)}`;
}

function isRouteUnavailable(status: number): boolean {
  return status === 404 || status === 405 || status === 501;
}

export function normalizeProjectRecord(
  raw: unknown,
  expectedTenantId?: string,
  expectedPrincipalId?: string,
): ProjectRecord | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const r = raw as Record<string, unknown>;
  if (typeof r.project_id !== 'string' || !r.project_id.trim()) return null;
  if (typeof r.tenant_id !== 'string' || !r.tenant_id.trim()) return null;
  if (typeof r.owner_principal_id !== 'string' || !r.owner_principal_id.trim()) return null;
  if (expectedTenantId && r.tenant_id !== expectedTenantId) return null;
  if (expectedPrincipalId && r.owner_principal_id !== expectedPrincipalId) return null;
  if (typeof r.name !== 'string' || !r.name.trim()) return null;

  const accentRaw = typeof r.accent === 'string' ? (r.accent as ProjectAccent) : 'slate';
  const accent: ProjectAccent = VALID_ACCENTS.has(accentRaw) ? accentRaw : 'slate';
  const stateRaw = typeof r.state === 'string' ? (r.state as ProjectState) : 'active';
  const state: ProjectState = VALID_STATES.has(stateRaw) ? stateRaw : 'active';

  const version = typeof r.version === 'number' && Number.isInteger(r.version) && r.version >= 1 ? r.version : 1;
  const createdAt = typeof r.created_at === 'number' && Number.isFinite(r.created_at) ? r.created_at : 0;
  const updatedAt = typeof r.updated_at === 'number' && Number.isFinite(r.updated_at) ? r.updated_at : createdAt;

  const capabilityIds = Array.isArray(r.capability_ids)
    ? r.capability_ids.filter((c): c is string => typeof c === 'string' && Boolean(c.trim()))
    : [];
  const sessionIds = Array.isArray(r.session_ids)
    ? Array.from(new Set(r.session_ids.filter((s): s is string => typeof s === 'string' && Boolean(s.trim()))))
    : [];
  const knowledgeNotes: ProjectKnowledgeNote[] = Array.isArray(r.knowledge_notes)
    ? r.knowledge_notes
        .map((n): ProjectKnowledgeNote | null => {
          if (!n || typeof n !== 'object' || Array.isArray(n)) return null;
          const nr = n as Record<string, unknown>;
          if (typeof nr.note_id !== 'string' || !nr.note_id.trim()) return null;
          if (typeof nr.title !== 'string' || !nr.title.trim()) return null;
          return {
            note_id: nr.note_id.trim(),
            title: nr.title.trim(),
            content: typeof nr.content === 'string' ? nr.content : '',
            updated_at: typeof nr.updated_at === 'number' && Number.isFinite(nr.updated_at) ? nr.updated_at : updatedAt,
          };
        })
        .filter((x): x is ProjectKnowledgeNote => x !== null)
    : [];

  return {
    project_id: r.project_id.trim(),
    tenant_id: r.tenant_id.trim(),
    owner_principal_id: r.owner_principal_id.trim(),
    name: r.name.trim(),
    description: typeof r.description === 'string' ? r.description : '',
    accent,
    state,
    instructions: typeof r.instructions === 'string' ? r.instructions : '',
    capability_ids: capabilityIds,
    knowledge_notes: knowledgeNotes,
    session_ids: sessionIds,
    version,
    created_at: createdAt,
    updated_at: updatedAt,
  };
}

export function loadLocalProjects(
  scopeKey: string,
  expectedTenantId?: string,
  expectedPrincipalId?: string,
): ProjectRecord[] {
  if (!scopeKey || typeof window === 'undefined') return [];
  try {
    const raw = window.localStorage.getItem(scopeKey);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .map((item) => normalizeProjectRecord(item, expectedTenantId, expectedPrincipalId))
      .filter((p): p is ProjectRecord => p !== null);
  } catch {
    return [];
  }
}

export function writeLocalProjectsCache(
  scopeKey: string,
  items: ProjectRecord[],
  options?: { notify?: boolean },
): boolean {
  if (!scopeKey || typeof window === 'undefined') return false;
  try {
    window.localStorage.setItem(scopeKey, JSON.stringify(items));
    if (options?.notify) {
      window.dispatchEvent(new CustomEvent(PROJECTS_CHANGED_EVENT, { detail: { scopeKey, items } }));
    }
    return true;
  } catch {
    return false;
  }
}

function generateProjectId(): string {
  const rand =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID().replace(/-/g, '').slice(0, 16)
      : `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
  return `proj_${rand}`;
}

export function generateNoteId(): string {
  const rand =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID().replace(/-/g, '').slice(0, 10)
      : Math.random().toString(36).slice(2, 12);
  return `note_${rand}`;
}

export async function listProjects(params: {
  tenantId: string;
  principalId: string;
  includeArchived?: boolean;
}): Promise<ProjectOpResult<ProjectRecord[]>> {
  const tid = params.tenantId.trim();
  const pid = params.principalId.trim();
  const scope = buildProjectsScope(tid, pid);
  if (!scope) {
    return { ok: false, status: 400, error: 'project-invalid-identity' };
  }
  const dedupKey = `${scope}:${params.includeArchived ? 'all' : 'active'}`;
  const existing = inflightListRequests.get(dedupKey);
  if (existing) return existing;

  const task = (async (): Promise<ProjectOpResult<ProjectRecord[]>> => {
    const qs = params.includeArchived ? '?include_archived=1' : '';
    let res;
    try {
      res = await apiJson<{ items?: unknown[] }>(`/api/tenant/projects${qs}`);
    } catch {
      return { ok: false, status: 0, error: 'project-network-error' };
    }
    if (res.ok && Array.isArray(res.data?.items)) {
      const validated = res.data.items
        .map((item) => normalizeProjectRecord(item, tid, pid))
        .filter((p): p is ProjectRecord => p !== null);
      // Cache silently (notify: false) — NEVER dispatch PROJECTS_CHANGED_EVENT on a read!
      writeLocalProjectsCache(scope, validated, { notify: false });
      return { ok: true, data: validated, mode: 'remote' };
    }
    if (isRouteUnavailable(res.status)) {
      const local = loadLocalProjects(scope, tid, pid);
      const filtered = params.includeArchived ? local : local.filter((p) => p.state !== 'archived');
      return { ok: true, data: filtered, mode: 'local' };
    }
    return { ok: false, status: res.status, error: res.error || `project-list-http-${res.status}` };
  })().finally(() => {
    if (inflightListRequests.get(dedupKey) === task) {
      inflightListRequests.delete(dedupKey);
    }
  });

  inflightListRequests.set(dedupKey, task);
  return task;
}

export async function createProject(params: {
  tenantId: string;
  principalId: string;
  csrfToken?: string;
  name: string;
  description?: string;
  accent?: ProjectAccent;
  instructions?: string;
  capability_ids?: string[];
}): Promise<ProjectOpResult<ProjectRecord>> {
  const tid = params.tenantId.trim();
  const pid = params.principalId.trim();
  const scope = buildProjectsScope(tid, pid);
  if (!scope) return { ok: false, status: 400, error: 'project-invalid-identity' };
  const cleanName = params.name.trim();
  if (!cleanName) return { ok: false, status: 400, error: 'project-invalid-name' };

  const payload = {
    name: cleanName,
    description: (params.description ?? '').trim(),
    accent: params.accent ?? 'slate',
    instructions: (params.instructions ?? '').trim(),
    capability_ids: params.capability_ids ?? [],
  };

  let res;
  try {
    res = await apiJson<unknown>('/api/tenant/projects', {
      method: 'POST',
      csrfToken: params.csrfToken,
      body: payload,
    });
  } catch {
    return { ok: false, status: 0, error: 'project-network-error' };
  }

  if (res.ok) {
    const validated = normalizeProjectRecord(res.data, tid, pid);
    if (!validated) {
      return { ok: false, status: 502, error: 'project-invalid-response' };
    }
    const existing = loadLocalProjects(scope, tid, pid).filter((p) => p.project_id !== validated.project_id);
    writeLocalProjectsCache(scope, [validated, ...existing], { notify: true });
    return { ok: true, data: validated, mode: 'remote' };
  }

  if (!isRouteUnavailable(res.status)) {
    return {
      ok: false,
      status: res.status,
      error: res.error || `project-create-http-${res.status}`,
      conflict: res.status === 409,
    };
  }

  // Local fallback ONLY when backend /api/tenant/projects route is not yet mounted
  const now = Math.floor(Date.now() / 1000);
  const rec: ProjectRecord = {
    project_id: generateProjectId(),
    tenant_id: tid,
    owner_principal_id: pid,
    name: payload.name,
    description: payload.description,
    accent: payload.accent,
    state: 'active',
    instructions: payload.instructions,
    capability_ids: payload.capability_ids,
    knowledge_notes: [],
    session_ids: [],
    version: 1,
    created_at: now,
    updated_at: now,
  };
  const saved = writeLocalProjectsCache(scope, [rec, ...loadLocalProjects(scope, tid, pid)], { notify: true });
  if (!saved) {
    return { ok: false, status: 500, error: 'storage-write-failed' };
  }
  return { ok: true, data: rec, mode: 'local' };
}

export async function updateProject(params: {
  tenantId: string;
  principalId: string;
  csrfToken?: string;
  project: ProjectRecord;
  patch: Partial<
    Pick<
      ProjectRecord,
      'name' | 'description' | 'accent' | 'state' | 'instructions' | 'capability_ids' | 'knowledge_notes'
    >
  >;
}): Promise<ProjectOpResult<ProjectRecord>> {
  const tid = params.tenantId.trim();
  const pid = params.principalId.trim();
  const scope = buildProjectsScope(tid, pid);
  if (!scope) return { ok: false, status: 400, error: 'project-invalid-identity' };

  let res;
  try {
    res = await apiJson<unknown>(
      `/api/tenant/projects/${encodeURIComponent(params.project.project_id)}`,
      {
        method: 'PATCH',
        csrfToken: params.csrfToken,
        body: {
          expected_version: params.project.version,
          ...params.patch,
        },
      },
    );
  } catch {
    return { ok: false, status: 0, error: 'project-network-error' };
  }

  if (res.ok) {
    const validated = normalizeProjectRecord(res.data, tid, pid);
    if (!validated) return { ok: false, status: 502, error: 'project-invalid-response' };
    const list = loadLocalProjects(scope, tid, pid);
    const exists = list.some((p) => p.project_id === validated.project_id);
    const next = exists ? list.map((p) => (p.project_id === validated.project_id ? validated : p)) : [validated, ...list];
    writeLocalProjectsCache(scope, next, { notify: true });
    return { ok: true, data: validated, mode: 'remote' };
  }

  if (!isRouteUnavailable(res.status)) {
    return {
      ok: false,
      status: res.status,
      error: res.error || `project-update-http-${res.status}`,
      conflict: res.status === 409,
    };
  }

  // Local fallback with CAS + no resurrection of deleted projects (P2-06)
  const list = loadLocalProjects(scope, tid, pid);
  const current = list.find((p) => p.project_id === params.project.project_id);
  if (!current) {
    return { ok: false, status: 404, error: 'project-not-found' };
  }
  if (current.version !== params.project.version) {
    return { ok: false, status: 409, error: 'project-version-conflict', conflict: true };
  }
  const updated: ProjectRecord = {
    ...current,
    ...params.patch,
    version: current.version + 1,
    updated_at: Math.floor(Date.now() / 1000),
  };
  const next = list.map((p) => (p.project_id === updated.project_id ? updated : p));
  const saved = writeLocalProjectsCache(scope, next, { notify: true });
  if (!saved) return { ok: false, status: 500, error: 'storage-write-failed' };
  return { ok: true, data: updated, mode: 'local' };
}

export async function deleteProject(params: {
  tenantId: string;
  principalId: string;
  csrfToken?: string;
  projectId: string;
  expectedVersion?: number;
}): Promise<ProjectOpResult<{ project_id: string }>> {
  const tid = params.tenantId.trim();
  const pid = params.principalId.trim();
  const scope = buildProjectsScope(tid, pid);
  if (!scope) return { ok: false, status: 400, error: 'project-invalid-identity' };

  const qs =
    typeof params.expectedVersion === 'number' && params.expectedVersion >= 1
      ? `?expected_version=${params.expectedVersion}`
      : '';
  let res;
  try {
    res = await apiJson(`/api/tenant/projects/${encodeURIComponent(params.projectId)}${qs}`, {
      method: 'DELETE',
      csrfToken: params.csrfToken,
    });
  } catch {
    return { ok: false, status: 0, error: 'project-network-error' };
  }

  if (res.ok) {
    const next = loadLocalProjects(scope, tid, pid).filter((p) => p.project_id !== params.projectId);
    writeLocalProjectsCache(scope, next, { notify: true });
    return { ok: true, data: { project_id: params.projectId }, mode: 'remote' };
  }

  if (!isRouteUnavailable(res.status)) {
    return {
      ok: false,
      status: res.status,
      error: res.error || `project-delete-http-${res.status}`,
      conflict: res.status === 409,
    };
  }

  const list = loadLocalProjects(scope, tid, pid);
  const current = list.find((p) => p.project_id === params.projectId);
  if (current && params.expectedVersion && current.version !== params.expectedVersion) {
    return { ok: false, status: 409, error: 'project-version-conflict', conflict: true };
  }
  const next = list.filter((p) => p.project_id !== params.projectId);
  const saved = writeLocalProjectsCache(scope, next, { notify: true });
  if (!saved) return { ok: false, status: 500, error: 'storage-write-failed' };
  return { ok: true, data: { project_id: params.projectId }, mode: 'local' };
}

export async function bindSessionToProject(params: {
  tenantId: string;
  principalId: string;
  csrfToken?: string;
  projectId: string;
  sessionId: string;
}): Promise<ProjectOpResult<ProjectRecord[]>> {
  const tid = params.tenantId.trim();
  const pid = params.principalId.trim();
  const scope = buildProjectsScope(tid, pid);
  if (!scope) return { ok: false, status: 400, error: 'project-invalid-identity' };

  let res;
  try {
    res = await apiJson<unknown>(`/api/tenant/projects/${encodeURIComponent(params.projectId)}/sessions`, {
      method: 'POST',
      csrfToken: params.csrfToken,
      body: { session_id: params.sessionId },
    });
  } catch {
    return { ok: false, status: 0, error: 'project-network-error' };
  }

  if (!res.ok && !isRouteUnavailable(res.status)) {
    return {
      ok: false,
      status: res.status,
      error: res.error || `project-bind-http-${res.status}`,
      conflict: res.status === 409,
    };
  }

  const now = Math.floor(Date.now() / 1000);
  const next = loadLocalProjects(scope, tid, pid).map((p) => {
    const hadSession = p.session_ids.includes(params.sessionId);
    const cleaned = p.session_ids.filter((id) => id !== params.sessionId);
    if (p.project_id === params.projectId) {
      return {
        ...p,
        session_ids: [params.sessionId, ...cleaned],
        version: hadSession ? p.version : p.version + 1,
        updated_at: now,
      };
    }
    if (hadSession) {
      return { ...p, session_ids: cleaned, version: p.version + 1, updated_at: now };
    }
    return p;
  });
  const saved = writeLocalProjectsCache(scope, next, { notify: true });
  if (!saved && isRouteUnavailable(res.status)) {
    return { ok: false, status: 500, error: 'storage-write-failed' };
  }
  return { ok: true, data: next, mode: res.ok ? 'remote' : 'local' };
}

export async function unbindSessionFromProject(params: {
  tenantId: string;
  principalId: string;
  csrfToken?: string;
  projectId: string;
  sessionId: string;
}): Promise<ProjectOpResult<ProjectRecord[]>> {
  const tid = params.tenantId.trim();
  const pid = params.principalId.trim();
  const scope = buildProjectsScope(tid, pid);
  if (!scope) return { ok: false, status: 400, error: 'project-invalid-identity' };

  let res;
  try {
    res = await apiJson(
      `/api/tenant/projects/${encodeURIComponent(params.projectId)}/sessions/${encodeURIComponent(params.sessionId)}`,
      {
        method: 'DELETE',
        csrfToken: params.csrfToken,
      },
    );
  } catch {
    return { ok: false, status: 0, error: 'project-network-error' };
  }

  if (!res.ok && !isRouteUnavailable(res.status)) {
    return {
      ok: false,
      status: res.status,
      error: res.error || `project-unbind-http-${res.status}`,
      conflict: res.status === 409,
    };
  }

  const now = Math.floor(Date.now() / 1000);
  const next = loadLocalProjects(scope, tid, pid).map((p) => {
    if (p.project_id !== params.projectId || !p.session_ids.includes(params.sessionId)) return p;
    return {
      ...p,
      session_ids: p.session_ids.filter((id) => id !== params.sessionId),
      version: p.version + 1,
      updated_at: now,
    };
  });
  const saved = writeLocalProjectsCache(scope, next, { notify: true });
  if (!saved && isRouteUnavailable(res.status)) {
    return { ok: false, status: 500, error: 'storage-write-failed' };
  }
  return { ok: true, data: next, mode: res.ok ? 'remote' : 'local' };
}

export async function purgeSessionFromAllProjects(params: {
  tenantId: string;
  principalId: string;
  csrfToken?: string;
  sessionId: string;
}): Promise<void> {
  const tid = params.tenantId.trim();
  const pid = params.principalId.trim();
  const scope = buildProjectsScope(tid, pid);
  if (!scope) return;
  const affected = loadLocalProjects(scope, tid, pid).filter((p) => p.session_ids.includes(params.sessionId));
  for (const proj of affected) {
    await unbindSessionFromProject({
      tenantId: tid,
      principalId: pid,
      csrfToken: params.csrfToken,
      projectId: proj.project_id,
      sessionId: params.sessionId,
    });
  }
}

export function buildProjectPromptContext(project: ProjectRecord): string {
  const parts: string[] = [`[项目上下文：${project.name}]`];
  if (project.instructions.trim()) {
    parts.push(`项目指令：\n${project.instructions.trim()}`);
  }
  if (project.knowledge_notes.length > 0) {
    const noteLines = project.knowledge_notes.map((n) =>
      n.content.trim() ? `- ${n.title}：${n.content.trim()}` : `- ${n.title}`,
    );
    parts.push(`项目参考资料：\n${noteLines.join('\n')}`);
  }
  return parts.join('\n\n');
}
