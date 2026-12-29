/**
 * Scoped mid-turn pending delivery state machine for incremental `present_files` events.
 *
 * Design invariants:
 * - Strictly separates provisional in-turn display state (`published_pending` -> `awaiting_catalog`
 *   -> `confirmed` | `unavailable` -> `removed`) from authoritative server catalog deliveries
 *   (`currentDeliveries()` in `artifacts.ts`).
 * - Provisional items NEVER grant premature download, preview, share, or edit eligibility;
 *   they surface safe progress metadata only until reconciled with the server catalog.
 * - Scoped to `(tenantId, principalId, sessionId, appId, bindingRev, authGen)` + `runId` so
 *   superseded runs, session switches, revocations, or BP03R2 erasures evict stale items immediately.
 */

import type { Delivery } from './artifacts.ts';

export type PendingDeliveryState =
  | 'published_pending'
  | 'awaiting_catalog'
  | 'confirmed'
  | 'unavailable'
  | 'removed';

export interface LiveDeliveryScopeIdentity {
  tenantId: string;
  principalId: string;
  sessionId: string;
  appId: string;
  branchLeafId?: string;
  bindingRev: number;
  authGen: number;
}

export interface LivePendingDelivery {
  revisionId: string;
  deliveryId: string | null;
  filename: string;
  title: string;
  mediaType: string;
  byteLength: number | null;
  runId: string;
  state: PendingDeliveryState;
  serverStatus: string;
  updatedAt: number;
}

export type LiveDeliveryRunPhase = 'running' | 'settling' | 'terminated';

export interface ScopedLiveDeliveryBucket {
  scope: LiveDeliveryScopeIdentity;
  activeRunId: string | null;
  phase: LiveDeliveryRunPhase;
  items: readonly LivePendingDelivery[];
}

export type LiveDeliveryStore = Readonly<Record<string, ScopedLiveDeliveryBucket>>;

const MAX_DELIVERY_BUCKETS = 32;

export function buildLiveDeliveryScopeKey(scope: LiveDeliveryScopeIdentity): string {
  return [
    scope.tenantId || 'anon',
    scope.principalId || 'anon',
    scope.sessionId || '__draft__',
    scope.appId || '__tenant__',
    scope.branchLeafId || '__root__',
    String(scope.bindingRev),
    String(scope.authGen),
  ].join('::');
}

function pruneStore(store: Record<string, ScopedLiveDeliveryBucket>): LiveDeliveryStore {
  const keys = Object.keys(store);
  if (keys.length <= MAX_DELIVERY_BUCKETS) return store;
  const keep = keys.slice(keys.length - MAX_DELIVERY_BUCKETS);
  const next: Record<string, ScopedLiveDeliveryBucket> = {};
  for (const k of keep) next[k] = store[k];
  return next;
}

export function beginLiveDeliveryRun(
  store: LiveDeliveryStore,
  scope: LiveDeliveryScopeIdentity,
  runId: string,
): LiveDeliveryStore {
  const key = buildLiveDeliveryScopeKey(scope);
  return pruneStore({
    ...store,
    [key]: {
      scope: { ...scope },
      activeRunId: runId,
      phase: 'running',
      items: [],
    },
  });
}

export function recordPublishedPendingDelivery(
  store: LiveDeliveryStore,
  scope: LiveDeliveryScopeIdentity,
  runId: string,
  payload: Record<string, unknown>,
  now = Date.now(),
): LiveDeliveryStore {
  const revisionId = typeof payload.revision_id === 'string' ? payload.revision_id.trim() : '';
  if (!revisionId) return store;

  const key = buildLiveDeliveryScopeKey(scope);
  const existing = store[key];
  // Strict run lifecycle fencing: ONLY `beginLiveDeliveryRun()` may allocate a bucket,
  // and ONLY an actively `running` bucket accepts new delivery publication events.
  if (!existing || existing.activeRunId !== runId || existing.phase !== 'running') {
    return store;
  }

  const filename =
    typeof payload.filename === 'string' && payload.filename.trim()
      ? payload.filename.trim()
      : revisionId;
  const title =
    typeof payload.title === 'string' && payload.title.trim() ? payload.title.trim() : filename;
  const deliveryId =
    typeof payload.delivery_id === 'string' && payload.delivery_id.trim()
      ? payload.delivery_id.trim()
      : null;
  const mediaType =
    typeof payload.media_type === 'string' && payload.media_type.trim()
      ? payload.media_type.trim()
      : 'application/octet-stream';
  const byteLength =
    typeof payload.byte_length === 'number' && Number.isFinite(payload.byte_length) && payload.byte_length >= 0
      ? payload.byte_length
      : null;
  const serverStatus = typeof payload.status === 'string' && payload.status.trim() ? payload.status.trim() : 'pending';
  const nextState: PendingDeliveryState =
    serverStatus === 'rejected' || serverStatus === 'revoked' || serverStatus === 'source_changed'
      ? 'unavailable'
      : 'published_pending';

  const prevItems = existing?.items ?? [];
  const nextItem: LivePendingDelivery = {
    revisionId,
    deliveryId,
    filename,
    title,
    mediaType,
    byteLength,
    runId,
    state: nextState,
    serverStatus,
    updatedAt: now,
  };

  const idx = prevItems.findIndex((item) => item.revisionId === revisionId);
  const items =
    idx >= 0
      ? prevItems.map((item, i) => (i === idx ? nextItem : item))
      : [...prevItems, nextItem];

  return pruneStore({
    ...store,
    [key]: {
      scope: { ...scope },
      activeRunId: runId,
      phase: existing.phase,
      items,
    },
  });
}

export function applyArtifactStatusChanged(
  store: LiveDeliveryStore,
  scope: LiveDeliveryScopeIdentity,
  runId: string,
  payload: Record<string, unknown>,
  now = Date.now(),
): LiveDeliveryStore {
  const key = buildLiveDeliveryScopeKey(scope);
  const existing = store[key];
  if (!existing || existing.activeRunId !== runId || existing.phase !== 'running') {
    return store;
  }

  const revisionId = typeof payload.revision_id === 'string' ? payload.revision_id.trim() : '';
  const serverStatus = typeof payload.status === 'string' ? payload.status.trim() : '';
  if (!revisionId || !serverStatus) return store;

  let changed = false;
  const nextItems = existing.items.map((item) => {
    if (item.revisionId !== revisionId) return item;
    changed = true;
    const state: PendingDeliveryState =
      serverStatus === 'available'
        ? 'awaiting_catalog'
        : serverStatus === 'rejected' || serverStatus === 'revoked' || serverStatus === 'source_changed'
          ? 'unavailable'
          : item.state;
    return {
      ...item,
      state,
      serverStatus,
      updatedAt: now,
    };
  });

  if (!changed) return store;
  return {
    ...store,
    [key]: {
      ...existing,
      items: nextItems,
    },
  };
}

export function markLiveDeliveryRunSettling(
  store: LiveDeliveryStore,
  scope: LiveDeliveryScopeIdentity,
  runId: string,
  outcome: 'completed' | 'cancelled' | 'error',
  now = Date.now(),
): LiveDeliveryStore {
  const key = buildLiveDeliveryScopeKey(scope);
  const existing = store[key];
  if (!existing || existing.activeRunId !== runId || existing.phase !== 'running') {
    return store;
  }
  const nextItems = existing.items.map((item) => {
    if (item.state === 'unavailable' || item.state === 'confirmed' || item.state === 'removed') {
      return item;
    }
    return {
      ...item,
      state: (outcome === 'completed' ? 'awaiting_catalog' : 'unavailable') as PendingDeliveryState,
      updatedAt: now,
    };
  });
  return {
    ...store,
    [key]: {
      ...existing,
      phase: outcome === 'completed' ? 'settling' : 'terminated',
      items: nextItems,
    },
  };
}

/**
 * Safely migrate a settling run's provisional deliveries from its pre-turn branch leaf
 * to the newly committed leaf without overwriting a different active run on the target branch.
 */
export function rebindSettlingLiveDeliveryBranch(
  store: LiveDeliveryStore,
  fromScope: LiveDeliveryScopeIdentity,
  toBranchLeafId: string,
  runId: string,
): LiveDeliveryStore {
  const fromLeaf = fromScope.branchLeafId || '__root__';
  const nextLeaf = toBranchLeafId || '__root__';
  if (fromLeaf === nextLeaf) return store;

  const fromKey = buildLiveDeliveryScopeKey(fromScope);
  const bucket = store[fromKey];
  if (!bucket || bucket.activeRunId !== runId || bucket.phase !== 'settling') return store;

  const toScope: LiveDeliveryScopeIdentity = { ...fromScope, branchLeafId: nextLeaf };
  const toKey = buildLiveDeliveryScopeKey(toScope);
  const existingTarget = store[toKey];
  if (existingTarget && existingTarget.activeRunId !== null && existingTarget.activeRunId !== runId) {
    return store;
  }

  const next: Record<string, ScopedLiveDeliveryBucket> = { ...store };
  delete next[fromKey];
  next[toKey] = {
    scope: toScope,
    activeRunId: bucket.activeRunId,
    phase: 'terminated',
    items: bucket.items,
  };
  return pruneStore(next);
}

/**
 * Reconcile provisional live deliveries against the authoritative server catalog.
 * - Revisions present in `confirmedDeliveries` are cleared from the provisional queue.
 * - When `authoritativeCatalog` is true (i.e. server catalog loaded cleanly for this session/branch,
 *   even if empty), any `awaiting_catalog` revision absent from the server catalog transitions to
 *   `unavailable` so missing/rolled-back deliveries never hang indefinitely.
 */
export function reconcileLiveDeliveriesWithCatalog(
  store: LiveDeliveryStore,
  scope: LiveDeliveryScopeIdentity,
  confirmedDeliveries: readonly Delivery[],
  options?: { authoritativeCatalog?: boolean; now?: number },
): LiveDeliveryStore {
  const key = buildLiveDeliveryScopeKey(scope);
  const existing = store[key];
  if (!existing || existing.items.length === 0) return store;

  const confirmedRevisions = new Set(confirmedDeliveries.map((d) => d.revision_id));
  const now = options?.now ?? Date.now();
  let changed = false;
  const remaining: LivePendingDelivery[] = [];

  for (const item of existing.items) {
    if (confirmedRevisions.has(item.revisionId)) {
      changed = true;
      continue;
    }
    if (options?.authoritativeCatalog && item.state === 'awaiting_catalog') {
      changed = true;
      remaining.push({
        ...item,
        state: 'unavailable',
        updatedAt: now,
      });
      continue;
    }
    remaining.push(item);
  }

  if (!changed) return store;

  return {
    ...store,
    [key]: {
      ...existing,
      items: remaining,
    },
  };
}

export function selectScopedPendingDeliveries(
  store: LiveDeliveryStore,
  scope: LiveDeliveryScopeIdentity,
): readonly LivePendingDelivery[] {
  const bucket = store[buildLiveDeliveryScopeKey(scope)];
  if (!bucket) return [];
  return bucket.items.filter((item) => item.state !== 'removed' && item.state !== 'confirmed');
}

export function evictLiveDeliveriesBySession(
  store: LiveDeliveryStore,
  sessionId: string,
): LiveDeliveryStore {
  let changed = false;
  const next: Record<string, ScopedLiveDeliveryBucket> = {};
  for (const [k, bucket] of Object.entries(store)) {
    if (bucket.scope.sessionId === sessionId) {
      changed = true;
      continue;
    }
    next[k] = bucket;
  }
  return changed ? next : store;
}

export function evictLiveDeliveriesOutsideIdentity(
  store: LiveDeliveryStore,
  identity: {
    tenantId: string;
    principalId: string;
    appId: string;
    bindingRev: number | null;
    authGen: number;
    scopeAppOnly?: boolean;
  },
): LiveDeliveryStore {
  let changed = false;
  const next: Record<string, ScopedLiveDeliveryBucket> = {};
  for (const [k, bucket] of Object.entries(store)) {
    const s = bucket.scope;
    const samePrincipal =
      s.tenantId === identity.tenantId &&
      s.principalId === identity.principalId &&
      s.authGen === identity.authGen;
    if (!samePrincipal) {
      changed = true;
      continue;
    }
    if (identity.bindingRev !== null) {
      if (identity.scopeAppOnly) {
        if (s.appId === identity.appId && s.bindingRev !== identity.bindingRev) {
          changed = true;
          continue;
        }
      } else if (s.appId !== identity.appId || s.bindingRev !== identity.bindingRev) {
        changed = true;
        continue;
      }
    }
    next[k] = bucket;
  }
  return changed ? next : store;
}

export interface BranchTreeNodeRef {
  entry_id?: string;
  parent_entry_id?: string | null;
}

/**
 * Extract the server-committed active leaf ID from an SSE `agent_end` payload.
 * The canonical Veronica orchestrator emits `payload.session.active_leaf_id`;
 * top-level / `turn_result` fallbacks are checked only when `session.active_leaf_id` is absent.
 */
export function extractCommittedLeafFromAgentEnd(payload: Record<string, unknown>): string | null {
  const sessionObj =
    payload.session && typeof payload.session === 'object' && !Array.isArray(payload.session)
      ? (payload.session as Record<string, unknown>)
      : null;
  const turnResultObj =
    payload.turn_result && typeof payload.turn_result === 'object' && !Array.isArray(payload.turn_result)
      ? (payload.turn_result as Record<string, unknown>)
      : null;
  const candidates = [
    sessionObj?.active_leaf_id,
    payload.active_leaf_id,
    payload.leaf_entry_id,
    payload.entry_id,
    turnResultObj?.active_leaf_id,
    turnResultObj?.leaf_entry_id,
    turnResultObj?.entry_id,
  ];
  for (const cand of candidates) {
    if (typeof cand === 'string' && cand.trim()) {
      return cand.trim();
    }
  }
  return null;
}

/**
 * Check whether `candidateLeafId` lies on or descends from `ancestorLeafId` inside
 * a session's branch tree.
 */
export function isBranchDescendant(
  entries: ReadonlyArray<BranchTreeNodeRef>,
  candidateLeafId: string | null,
  ancestorLeafId: string,
): boolean {
  if (!candidateLeafId) return false;
  const normalizedAncestor = ancestorLeafId || '__root__';
  if (normalizedAncestor === '__root__' || candidateLeafId === normalizedAncestor) {
    return true;
  }
  const parentById = new Map<string, string | null>();
  for (const e of entries) {
    if (typeof e.entry_id === 'string' && e.entry_id) {
      parentById.set(e.entry_id, typeof e.parent_entry_id === 'string' ? e.parent_entry_id : null);
    }
  }
  if (!parentById.has(candidateLeafId)) return false;
  const visited = new Set<string>();
  let cur: string | null | undefined = candidateLeafId;
  while (cur && !visited.has(cur)) {
    if (cur === normalizedAncestor) return true;
    visited.add(cur);
    cur = parentById.get(cur) ?? null;
  }
  return false;
}

/**
 * Strict fail-closed check deciding whether a loaded delivery catalog is authoritative
 * enough to reconcile (and remove/confirm) provisional deliveries for the active view.
 * Requires matching session, leaf, catalog version, tree version, AND loaded `sessionDetail`
 * matching the exact same `selectedSessionId` and `version`.
 */
export function isCatalogAuthoritativeForReconcile(params: {
  selectedSessionId: string;
  activeLeafId: string | null;
  treeVersion: number;
  sessionDetail: { session_id: string; version?: number } | null | undefined;
  catalog: { session: string; leafId: string | null; version: number; authoritative: boolean } | null | undefined;
}): boolean {
  const { selectedSessionId, activeLeafId, treeVersion, sessionDetail, catalog } = params;
  if (!selectedSessionId || !catalog || !catalog.authoritative) return false;
  if (!sessionDetail || sessionDetail.session_id !== selectedSessionId) return false;
  if (typeof sessionDetail.version !== 'number' || catalog.version !== sessionDetail.version) return false;
  if (catalog.session !== selectedSessionId) return false;
  if (catalog.version !== treeVersion) return false;
  return (catalog.leafId || '__root__') === (activeLeafId || '__root__');
}

export interface PendingBackgroundRebindEntry<TArtScope = unknown, TDelScope = LiveDeliveryScopeIdentity> {
  runId: string;
  artScope: TArtScope;
  delScope: TDelScope;
  /** Exact server-committed leaf ID from SSE `agent_end` (`payload.session.active_leaf_id`). */
  targetLeafId: string | null;
}

/**
 * Partition queued background rebinds for a session on reload:
 * - When `catalogAuthoritative` is false (e.g., delivery catalog returned 403/500 or version mismatch),
 *   NO entries are applied or discarded — all remain safely queued.
 * - When `catalogAuthoritative` is true and `loadedLeafId` is present, ONLY entries whose
 *   explicit `targetLeafId === loadedLeafId` are eligible to migrate onto `loadedLeafId`.
 *   Entries lacking a verified `targetLeafId` or targeting a sibling branch remain safely queued
 *   and are NEVER inferred solely from a shared ancestor.
 */
export function partitionEligibleBackgroundRebinds<TArtScope, TDelScope extends LiveDeliveryScopeIdentity>(
  queue: ReadonlyArray<PendingBackgroundRebindEntry<TArtScope, TDelScope>>,
  params: {
    catalogAuthoritative: boolean;
    loadedLeafId: string | null;
    treeEntries?: ReadonlyArray<BranchTreeNodeRef>;
  },
): {
  eligible: PendingBackgroundRebindEntry<TArtScope, TDelScope>[];
  remaining: PendingBackgroundRebindEntry<TArtScope, TDelScope>[];
} {
  if (!params.catalogAuthoritative || !params.loadedLeafId || queue.length === 0) {
    return { eligible: [], remaining: [...queue] };
  }
  const eligible: PendingBackgroundRebindEntry<TArtScope, TDelScope>[] = [];
  const remaining: PendingBackgroundRebindEntry<TArtScope, TDelScope>[] = [];
  for (const item of queue) {
    if (item.targetLeafId !== null && item.targetLeafId === params.loadedLeafId) {
      eligible.push(item);
    } else {
      remaining.push(item);
    }
  }
  return { eligible, remaining };
}
