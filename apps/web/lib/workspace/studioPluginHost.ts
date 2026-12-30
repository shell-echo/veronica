/**
 * Scope-fenced Workspace Host SDK contracts for authorized Studio plugins (CAP-02 / CAP-03).
 *
 * Security & honesty invariants:
 * - Exposes sanitized read-only views (`StudioPluginView`), safe navigation/prefill actions,
 *   and strictly scoped CAS document (`StudioWorkspaceClient`) + requester-only action requests
 *   (`listActions`, `requestAction`, `cancelAction`).
 * - NEVER exposes `csrfToken`, `tenantId`, `approval_token`, raw SSE frames, unredacted `toolCards`,
 *   or approval/consumption privileges (`approveAction`/`consumeAction` stay strictly inside
 *   trusted Studio host chrome and server routes).
 * - Guards against stale `keepAlive` closures by verifying active `sessionId` before issuing
 *   and before delivering responses.
 */

import type { Delivery } from './artifacts.ts';
import type { LiveArtifactSnapshot } from './liveArtifacts.ts';
import type { LivePendingDelivery } from './liveDeliveries.ts';
import type { StudioLocale, WorkspaceInspectorPanel, WorkspaceSkill } from '../../plugins/registry.ts';

export type ProviderStreamMode = 'incremental' | 'buffered_fallback' | 'unknown';

/** Sanitized read-only projection of an authoritative confirmed delivery. */
export interface StudioPluginDeliveryView {
  deliveryId: string;
  revisionId: string;
  filename: string;
  title: string;
  mediaType: string;
  representation: string;
  byteLength: number;
  status: Delivery['status'];
  acceptance: Delivery['acceptance'];
  visualPassed: boolean | null;
}

/** Sanitized read-only projection of a provisional mid-turn pending delivery. */
export interface StudioPluginPendingDeliveryView {
  revisionId: string;
  filename: string;
  title: string;
  mediaType: string;
  byteLength: number | null;
  state: LivePendingDelivery['state'];
}

/** Sanitized read-only projection of a session plan step. */
export interface StudioPluginPlanStepView {
  id: string;
  title: string;
  status: string;
}

/** Dedicated sanitized DTO for a persisted session structured document (CAP-03). */
export interface StudioDocumentView {
  docId: string;
  documentType: string;
  revision: number;
  etag: string;
  lastBranchLeafId: string | null;
  payload: Readonly<Record<string, unknown>>;
  payloadDigest: string;
  updatedAt: number;
}

export interface StudioDocumentSaveInput {
  documentType: string;
  expectedRevision: number;
  idempotencyKey: string;
  payload: Readonly<Record<string, unknown>>;
  expectedBranchLeafId?: string | null;
  ifMatch?: string | null;
}

export type StudioDocumentSaveResult =
  | { ok: true; document: StudioDocumentView; idempotentReplay: boolean }
  | { ok: false; status: number; error: string; currentRevision?: number; currentDigest?: string };

/** Dedicated sanitized DTO for a session action (NEVER contains approval_token). */
export interface StudioActionView {
  actionId: string;
  actionType: string;
  targetId: string | null;
  docId: string | null;
  expectedRevision: number | null;
  status: 'awaiting_approval' | 'approved' | 'consumed' | 'rejected' | 'cancelled' | 'expired' | string;
  requiresApproval: boolean;
  enforceSod: boolean;
  payloadDigest: string;
  expiresAt: number;
  createdAt: number;
  updatedAt: number;
}

export interface StudioActionRequestInput {
  actionType: string;
  idempotencyKey: string;
  payload?: Readonly<Record<string, unknown>>;
  targetId?: string;
  docId?: string;
  expectedRevision?: number;
  expectedBranchLeafId?: string | null;
  requiresApproval?: boolean;
  enforceSod?: boolean;
  ttlSeconds?: number;
}

export type StudioActionMutationResult =
  | { ok: true; action: StudioActionView; idempotentReplay?: boolean }
  | { ok: false; status: number; error: string };

/** Scoped CAS document persistence client injected by WorkspaceClient (zero CSRF exposure). */
export interface StudioWorkspaceClient {
  listDocuments: () => Promise<readonly StudioDocumentView[]>;
  getDocument: (docId: string) => Promise<StudioDocumentView | null>;
  saveDocument: (docId: string, input: StudioDocumentSaveInput) => Promise<StudioDocumentSaveResult>;
}

/** Read-only workspace projection passed into authorized plugins. */
export interface StudioPluginView {
  sessionId: string;
  activeBranchLeafId: string | null;
  isStreaming: boolean;
  streamMode: ProviderStreamMode;
  activeSkill: WorkspaceSkill | null;
  planSteps: readonly StudioPluginPlanStepView[];
  deliveries: readonly StudioPluginDeliveryView[];
  pendingDeliveries: readonly StudioPluginPendingDeliveryView[];
}

/** Safe navigation, composer prefill, and requester-only action requests (NO approve/consume). */
export interface StudioPluginActions {
  prefillComposer: (text: string) => void;
  openInspectorTab: (tabId: string) => void;
  selectArtifact: (artifactId: string) => void;
  openExtensionPage: (slug: string, params?: Readonly<Record<string, string>>) => void;
  listActions?: () => Promise<readonly StudioActionView[]>;
  requestAction?: (input: StudioActionRequestInput) => Promise<StudioActionMutationResult>;
  cancelAction?: (actionId: string, reason?: string) => Promise<StudioActionMutationResult>;
}

export interface StudioPluginHost {
  view: StudioPluginView;
  actions: StudioPluginActions;
  workspace?: StudioWorkspaceClient;
}

/** Sanitized session summary for `/ext/<slug>` pages (explicitly strips `csrfToken`). */
export interface StudioPageSessionSummary {
  authenticated: boolean;
  principalId: string;
  roles: readonly string[];
  tenantPermissions: readonly string[];
  platformPermissions: readonly string[];
  rbacEnabled: boolean;
  appId: string;
}

export interface ExtensionPageSearchParams {
  sessionId?: string;
  branchLeafId?: string;
  artifactId?: string;
  raw: Readonly<Record<string, string>>;
}

const SAFE_DOC_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
const SAFE_ACTION_ID_RE = /^act_[0-9a-f]{32}$/;

export function projectDocumentForPlugin(raw: unknown): StudioDocumentView | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const r = raw as Record<string, unknown>;
  if (typeof r.doc_id !== 'string' || typeof r.document_type !== 'string' || typeof r.revision !== 'number') {
    return null;
  }
  const payload =
    r.payload && typeof r.payload === 'object' && !Array.isArray(r.payload)
      ? (r.payload as Record<string, unknown>)
      : {};
  return {
    docId: r.doc_id,
    documentType: r.document_type,
    revision: r.revision,
    etag: typeof r.etag === 'string' ? r.etag : `"${r.revision}"`,
    lastBranchLeafId: typeof r.last_branch_leaf_id === 'string' ? r.last_branch_leaf_id : null,
    payload,
    payloadDigest: typeof r.payload_digest === 'string' ? r.payload_digest : '',
    updatedAt: typeof r.updated_at === 'number' ? r.updated_at : 0,
  };
}

export function projectActionForPlugin(raw: unknown): StudioActionView | null {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const r = raw as Record<string, unknown>;
  if (typeof r.action_id !== 'string' || typeof r.action_type !== 'string' || typeof r.status !== 'string') {
    return null;
  }
  return {
    actionId: r.action_id,
    actionType: r.action_type,
    targetId: typeof r.target_id === 'string' ? r.target_id : null,
    docId: typeof r.doc_id === 'string' ? r.doc_id : null,
    expectedRevision: typeof r.expected_revision === 'number' ? r.expected_revision : null,
    status: r.status,
    requiresApproval: r.requires_approval === true,
    enforceSod: r.enforce_sod === true,
    payloadDigest: typeof r.payload_digest === 'string' ? r.payload_digest : '',
    expiresAt: typeof r.expires_at === 'number' ? r.expires_at : 0,
    createdAt: typeof r.created_at === 'number' ? r.created_at : 0,
    updatedAt: typeof r.updated_at === 'number' ? r.updated_at : 0,
  };
}

export type ScopedTenantFetchFn = (
  path: string,
  init: { method: 'GET' | 'PUT' | 'POST'; body?: unknown; headers?: Record<string, string> },
) => Promise<{ ok: boolean; status: number; data: Record<string, unknown> }>;

/**
 * Construct session-scoped, ABA-safe staleness-guarded `workspace` & requester-only `actions` methods.
 * Compares both active `sessionId` AND monotonic `scopeEpoch` (advancing on every session, app,
 * or auth transition) before and after every async call so keepAlive A->B->A races fail closed.
 */
export function createScopedStudioMutationClients(params: {
  boundSessionId: string;
  getCurrentSessionId: () => string;
  boundScopeEpoch?: number;
  getCurrentScopeEpoch?: () => number;
  request: ScopedTenantFetchFn;
}): {
  workspace: StudioWorkspaceClient;
  listActions: () => Promise<readonly StudioActionView[]>;
  requestAction: (input: StudioActionRequestInput) => Promise<StudioActionMutationResult>;
  cancelAction: (actionId: string, reason?: string) => Promise<StudioActionMutationResult>;
} {
  const { boundSessionId, getCurrentSessionId, boundScopeEpoch, getCurrentScopeEpoch, request } = params;
  const isStale = () => {
    if (!boundSessionId || getCurrentSessionId() !== boundSessionId) return true;
    if (typeof boundScopeEpoch === 'number' && typeof getCurrentScopeEpoch === 'function') {
      if (getCurrentScopeEpoch() !== boundScopeEpoch) return true;
    }
    return false;
  };
  const basePath = `/api/tenant/agent/sessions/${encodeURIComponent(boundSessionId)}`;

  const workspace: StudioWorkspaceClient = {
    listDocuments: async () => {
      if (isStale()) return [];
      const res = await request(`${basePath}/documents`, { method: 'GET' });
      if (!res.ok || isStale()) return [];
      const rawDocs = Array.isArray(res.data.documents) ? res.data.documents : [];
      return rawDocs
        .map((d) => projectDocumentForPlugin(d))
        .filter((d): d is StudioDocumentView => d !== null);
    },
    getDocument: async (docId: string) => {
      const cleanId = (docId || '').trim();
      if (isStale() || !SAFE_DOC_ID_RE.test(cleanId) || cleanId.includes('..')) return null;
      const res = await request(`${basePath}/documents/${encodeURIComponent(cleanId)}`, { method: 'GET' });
      if (!res.ok || isStale()) return null;
      return projectDocumentForPlugin(res.data);
    },
    saveDocument: async (docId: string, input: StudioDocumentSaveInput) => {
      const cleanId = (docId || '').trim();
      if (!SAFE_DOC_ID_RE.test(cleanId) || cleanId.includes('..')) {
        return { ok: false, status: 400, error: 'document-invalid-doc-id' };
      }
      if (isStale()) {
        return { ok: false, status: 409, error: 'session-switched-mid-flight' };
      }
      const headers: Record<string, string> = {
        'X-Veronica-Idempotency-Key': input.idempotencyKey,
      };
      if (input.ifMatch) {
        headers['If-Match'] = input.ifMatch;
      }
      const res = await request(`${basePath}/documents/${encodeURIComponent(cleanId)}`, {
        method: 'PUT',
        headers,
        body: {
          document_type: input.documentType,
          expected_revision: input.expectedRevision,
          idempotency_key: input.idempotencyKey,
          expected_branch_leaf_id: input.expectedBranchLeafId ?? undefined,
          payload: input.payload,
        },
      });
      if (isStale()) {
        return { ok: false, status: 409, error: 'session-switched-mid-flight' };
      }
      if (!res.ok) {
        return {
          ok: false,
          status: res.status,
          error: typeof res.data.error === 'string' ? res.data.error : `http-${res.status}`,
          currentRevision: typeof res.data.current_revision === 'number' ? res.data.current_revision : undefined,
          currentDigest: typeof res.data.current_digest === 'string' ? res.data.current_digest : undefined,
        };
      }
      const projected = projectDocumentForPlugin(res.data);
      if (!projected) {
        return { ok: false, status: 502, error: 'invalid-document-response' };
      }
      return {
        ok: true,
        document: projected,
        idempotentReplay: res.data.idempotent_replay === true,
      };
    },
  };

  const listActions = async (): Promise<readonly StudioActionView[]> => {
    if (isStale()) return [];
    const res = await request(`${basePath}/actions`, { method: 'GET' });
    if (!res.ok || isStale()) return [];
    const rawList = Array.isArray(res.data.actions) ? res.data.actions : [];
    return rawList
      .map((a) => projectActionForPlugin(a))
      .filter((a): a is StudioActionView => a !== null);
  };

  const requestAction = async (input: StudioActionRequestInput): Promise<StudioActionMutationResult> => {
    if (isStale()) {
      return { ok: false, status: 409, error: 'session-switched-mid-flight' };
    }
    const res = await request(`${basePath}/actions`, {
      method: 'POST',
      headers: {
        'X-Veronica-Idempotency-Key': input.idempotencyKey,
      },
      body: {
        action_type: input.actionType,
        idempotency_key: input.idempotencyKey,
        payload: input.payload ?? {},
        target_id: input.targetId,
        doc_id: input.docId,
        expected_revision: input.expectedRevision,
        expected_branch_leaf_id: input.expectedBranchLeafId ?? undefined,
        requires_approval: input.requiresApproval ?? false,
        enforce_sod: input.enforceSod ?? false,
        ttl_seconds: input.ttlSeconds,
      },
    });
    if (isStale()) {
      return { ok: false, status: 409, error: 'session-switched-mid-flight' };
    }
    if (!res.ok) {
      return {
        ok: false,
        status: res.status,
        error: typeof res.data.error === 'string' ? res.data.error : `http-${res.status}`,
      };
    }
    const projected = projectActionForPlugin(res.data);
    if (!projected) {
      return { ok: false, status: 502, error: 'invalid-action-response' };
    }
    return { ok: true, action: projected, idempotentReplay: res.data.idempotent_replay === true };
  };

  const cancelAction = async (actionId: string, reason?: string): Promise<StudioActionMutationResult> => {
    const cleanId = (actionId || '').trim();
    if (!SAFE_ACTION_ID_RE.test(cleanId)) {
      return { ok: false, status: 400, error: 'action-invalid-id' };
    }
    if (isStale()) {
      return { ok: false, status: 409, error: 'session-switched-mid-flight' };
    }
    const res = await request(`${basePath}/actions/${encodeURIComponent(cleanId)}/cancel`, {
      method: 'POST',
      body: reason ? { reason } : {},
    });
    if (isStale()) {
      return { ok: false, status: 409, error: 'session-switched-mid-flight' };
    }
    if (!res.ok) {
      return {
        ok: false,
        status: res.status,
        error: typeof res.data.error === 'string' ? res.data.error : `http-${res.status}`,
      };
    }
    const projected = projectActionForPlugin(res.data);
    if (!projected) {
      return { ok: false, status: 502, error: 'invalid-action-response' };
    }
    return { ok: true, action: projected };
  };

  return { workspace, listActions, requestAction, cancelAction };
}

export function projectDeliveriesForPlugin(
  deliveries: readonly Delivery[],
): readonly StudioPluginDeliveryView[] {
  return deliveries.map((d) => ({
    deliveryId: d.delivery_id,
    revisionId: d.revision_id,
    filename: d.filename,
    title: d.title || d.filename,
    mediaType: d.media_type,
    representation: d.representation,
    byteLength: d.byte_length,
    status: d.status,
    acceptance: d.acceptance,
    visualPassed: d.visual_passed ?? null,
  }));
}

export function projectPendingDeliveriesForPlugin(
  pending: readonly LivePendingDelivery[],
): readonly StudioPluginPendingDeliveryView[] {
  return pending.map((p) => ({
    revisionId: p.revisionId,
    filename: p.filename,
    title: p.title,
    mediaType: p.mediaType,
    byteLength: p.byteLength,
    state: p.state,
  }));
}

export function projectSessionSummaryForExtensionPage(
  sessionInfo: unknown,
  options?: { appId?: string },
): StudioPageSessionSummary {
  const rec =
    sessionInfo && typeof sessionInfo === 'object' && !Array.isArray(sessionInfo)
      ? (sessionInfo as Record<string, unknown>)
      : {};
  const session =
    rec.session && typeof rec.session === 'object' && !Array.isArray(rec.session)
      ? (rec.session as Record<string, unknown>)
      : {};
  const strArr = (v: unknown): string[] =>
    Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string' && x.length > 0) : [];
  // Align with real `/api/auth/session` response fields (`tenantRoles` / `platformRoles`)
  // while preserving compatibility with callers passing a pre-merged `roles` array.
  const mergedRoles = Array.from(
    new Set([...strArr(rec.tenantRoles), ...strArr(rec.platformRoles), ...strArr(rec.roles)]),
  );
  const resolvedAppId =
    typeof options?.appId === 'string' && options.appId.trim()
      ? options.appId.trim()
      : typeof rec.activeAppId === 'string'
        ? rec.activeAppId.trim()
        : '';
  return {
    authenticated: rec.authenticated === true,
    principalId: typeof session.principalId === 'string' ? session.principalId : '',
    roles: mergedRoles,
    tenantPermissions: strArr(rec.tenantPermissions),
    platformPermissions: strArr(rec.platformPermissions),
    rbacEnabled: rec.rbacEnabled === true,
    appId: resolvedAppId,
  };
}

export function filterLiveArtifactsForPanel(
  panel: WorkspaceInspectorPanel,
  liveArtifacts: readonly LiveArtifactSnapshot[],
): readonly LiveArtifactSnapshot[] | undefined {
  const subs = panel.subscribedArtifactLanguages;
  if (!subs || subs.length === 0) return undefined;
  const allowed = new Set(subs.map((l) => l.trim().toLowerCase()));
  return liveArtifacts.filter((art) => allowed.has(art.language));
}

export interface PluginPanelRenderInput {
  sessionId: string;
  activeSkill: WorkspaceSkill | null;
  locale: StudioLocale;
  liveArtifacts?: readonly LiveArtifactSnapshot[];
  host?: StudioPluginHost;
}

/**
 * Shared input builder used by BOTH `keepAlive` and ephemeral panel branches
 * in `InspectorPanelHost` so panel contexts remain 100% consistent.
 */
export function buildPluginPanelRenderInput(params: {
  panel: WorkspaceInspectorPanel;
  sessionId: string;
  activeSkill: WorkspaceSkill | null;
  locale: StudioLocale;
  liveArtifacts: readonly LiveArtifactSnapshot[];
  host?: StudioPluginHost;
}): PluginPanelRenderInput {
  return {
    sessionId: params.sessionId,
    activeSkill: params.activeSkill,
    locale: params.locale,
    liveArtifacts: filterLiveArtifactsForPanel(params.panel, params.liveArtifacts),
    host: params.host,
  };
}
