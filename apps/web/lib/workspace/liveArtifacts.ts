/**
 * Scoped, read-only Live Artifact snapshot store for Workspace streaming & multi-session isolation.
 *
 * Isolation invariants:
 * - Every live snapshot bucket is scoped to structured identity
 *   `(tenantId, principalId, sessionId, appId, branchLeafId, bindingRev, authGen)`.
 * - Active run ownership is fenced by `runId`: late SSE events from a superseded or foreign run
 *   are silently rejected and can never overwrite current state.
 * - Switching sessions, switching apps, changing branches, revoking permissions, or erasing a
 *   session never leaks drafts across boundaries.
 */

import type {
  StructuredStreamArtifact,
  StructuredStreamDiagnostic,
  StructuredStreamLifecycleState,
} from './structuredStream.ts';

export type LiveArtifactSource = 'live_stream' | 'settling' | 'interrupted' | 'history';

export interface LiveArtifactScopeIdentity {
  tenantId: string;
  principalId: string;
  sessionId: string;
  /** Active application profile ID (defaults to `'__tenant__'` for tenant-scoped sessions). */
  appId?: string;
  branchLeafId: string;
  bindingRev: number;
  authGen: number;
}

export interface NormalizedLiveArtifactScope {
  tenantId: string;
  principalId: string;
  sessionId: string;
  appId: string;
  branchLeafId: string;
  bindingRev: number;
  authGen: number;
}

export interface LiveArtifactSnapshot {
  id: string;
  language: string;
  state: StructuredStreamLifecycleState;
  source: LiveArtifactSource;
  runId: string | null;
  branchLeafId: string;
  rawContent: string;
  records: readonly Record<string, unknown>[];
  partialLine: string;
  diagnostics: readonly StructuredStreamDiagnostic[];
  hasCommit: boolean;
  fenceClosed: boolean;
  truncated: boolean;
  updatedAt: number;
}

export type LiveRunPhase = 'running' | 'settling' | 'terminated';

export interface ScopedLiveArtifactBucket {
  scopeKey: string;
  scope: NormalizedLiveArtifactScope;
  sessionId: string;
  branchLeafId: string;
  activeRunId: string | null;
  phase: LiveRunPhase;
  artifacts: readonly LiveArtifactSnapshot[];
}

export type LiveArtifactStore = Readonly<Record<string, ScopedLiveArtifactBucket>>;

const MAX_SCOPED_BUCKETS = 32;

export function normalizeLiveArtifactScope(scope: LiveArtifactScopeIdentity): NormalizedLiveArtifactScope {
  return {
    tenantId: scope.tenantId || 'anon',
    principalId: scope.principalId || 'anon',
    sessionId: scope.sessionId || '__draft__',
    appId: scope.appId || '__tenant__',
    branchLeafId: scope.branchLeafId || '__root__',
    bindingRev: scope.bindingRev,
    authGen: scope.authGen,
  };
}

export function buildLiveArtifactScopeKey(scope: LiveArtifactScopeIdentity): string {
  const n = normalizeLiveArtifactScope(scope);
  return [
    n.tenantId,
    n.principalId,
    n.sessionId,
    n.appId,
    n.branchLeafId,
    String(n.bindingRev),
    String(n.authGen),
  ].join('::');
}

export function toLiveArtifactSnapshot(
  artifact: StructuredStreamArtifact,
  meta: {
    source: LiveArtifactSource;
    runId: string | null;
    branchLeafId: string;
  },
): LiveArtifactSnapshot {
  return {
    id: artifact.id,
    language: artifact.language,
    state: artifact.state,
    source: meta.source,
    runId: meta.runId,
    branchLeafId: meta.branchLeafId,
    rawContent: artifact.rawContent,
    records: artifact.records,
    partialLine: artifact.partialLine,
    diagnostics: artifact.diagnostics,
    hasCommit: artifact.hasCommit,
    fenceClosed: artifact.fenceClosed,
    truncated: artifact.truncated,
    updatedAt: artifact.updatedAt,
  };
}

function pruneBoundedStore(store: Record<string, ScopedLiveArtifactBucket>): LiveArtifactStore {
  const keys = Object.keys(store);
  if (keys.length <= MAX_SCOPED_BUCKETS) return store;
  const keep = keys.slice(keys.length - MAX_SCOPED_BUCKETS);
  const next: Record<string, ScopedLiveArtifactBucket> = {};
  for (const k of keep) {
    next[k] = store[k];
  }
  return next;
}

/**
 * Begin a new live run in a scope bucket. Supersedes any older run in the exact same scope
 * so late events from the older run are rejected fail-closed.
 */
export function beginLiveArtifactRun(
  store: LiveArtifactStore,
  scope: LiveArtifactScopeIdentity,
  runId: string,
): LiveArtifactStore {
  const norm = normalizeLiveArtifactScope(scope);
  const scopeKey = buildLiveArtifactScopeKey(norm);
  const next: Record<string, ScopedLiveArtifactBucket> = {
    ...store,
    [scopeKey]: {
      scopeKey,
      scope: norm,
      sessionId: norm.sessionId,
      branchLeafId: norm.branchLeafId,
      activeRunId: runId,
      phase: 'running',
      artifacts: [],
    },
  };
  return pruneBoundedStore(next);
}

/**
 * Update live artifacts for an active run. Rejects stale/foreign `runId` writes fail-closed.
 */
export function upsertLiveArtifactRunSnapshots(
  store: LiveArtifactStore,
  scope: LiveArtifactScopeIdentity,
  runId: string,
  artifacts: readonly StructuredStreamArtifact[],
  source: LiveArtifactSource = 'live_stream',
): LiveArtifactStore {
  const norm = normalizeLiveArtifactScope(scope);
  const scopeKey = buildLiveArtifactScopeKey(norm);
  const existing = store[scopeKey];
  // Strict run lifecycle fencing: ONLY `beginLiveArtifactRun()` may allocate a run bucket,
  // and ONLY an actively `running` bucket accepts further live/terminal snapshot writes.
  if (!existing || existing.activeRunId !== runId || existing.phase !== 'running') {
    return store;
  }
  const snapshots = artifacts.map((art) =>
    toLiveArtifactSnapshot(art, {
      source,
      runId,
      branchLeafId: norm.branchLeafId,
    }),
  );
  const nextPhase: LiveRunPhase =
    source === 'settling' ? 'settling' : source === 'interrupted' ? 'terminated' : 'running';
  const next: Record<string, ScopedLiveArtifactBucket> = {
    ...store,
    [scopeKey]: {
      scopeKey,
      scope: norm,
      sessionId: norm.sessionId,
      branchLeafId: norm.branchLeafId,
      activeRunId: runId,
      phase: nextPhase,
      artifacts: snapshots,
    },
  };
  return pruneBoundedStore(next);
}

/**
 * Transition an active `running` artifact bucket to its terminal phase (`settling` on
 * clean completion, `terminated` on cancellation or error) regardless of whether any
 * structured snapshots were emitted. Rejects stale/foreign runs fail-closed.
 */
export function markLiveArtifactRunSettling(
  store: LiveArtifactStore,
  scope: LiveArtifactScopeIdentity,
  runId: string,
  outcome: 'completed' | 'cancelled' | 'error' = 'completed',
): LiveArtifactStore {
  const norm = normalizeLiveArtifactScope(scope);
  const scopeKey = buildLiveArtifactScopeKey(norm);
  const existing = store[scopeKey];
  if (!existing || existing.activeRunId !== runId || existing.phase !== 'running') {
    return store;
  }
  const nextPhase: LiveRunPhase = outcome === 'completed' ? 'settling' : 'terminated';
  const nextSource: LiveArtifactSource = outcome === 'completed' ? 'settling' : 'interrupted';
  return {
    ...store,
    [scopeKey]: {
      ...existing,
      phase: nextPhase,
      artifacts: existing.artifacts.map((a) => ({
        ...a,
        source: a.source === 'live_stream' ? nextSource : a.source,
      })),
    },
  };
}

/**
 * Re-key a settling run's bucket from its pre-turn branch leaf to the newly committed
 * assistant leaf so the live canvas never flickers during turn settlement.
 */
export function rebindSettlingLiveArtifactBranch(
  store: LiveArtifactStore,
  fromScope: LiveArtifactScopeIdentity,
  toBranchLeafId: string,
  runId: string,
): LiveArtifactStore {
  const fromNorm = normalizeLiveArtifactScope(fromScope);
  const nextLeaf = toBranchLeafId || '__root__';
  if (fromNorm.branchLeafId === nextLeaf) return store;

  const fromKey = buildLiveArtifactScopeKey(fromNorm);
  const bucket = store[fromKey];
  // Only a bucket explicitly in `settling` phase for `runId` may migrate branches
  if (!bucket || bucket.activeRunId !== runId || bucket.phase !== 'settling') return store;

  const toNorm: NormalizedLiveArtifactScope = { ...fromNorm, branchLeafId: nextLeaf };
  const toKey = buildLiveArtifactScopeKey(toNorm);
  const existingTarget = store[toKey];
  // Never overwrite a target branch bucket owned by a different active run
  if (existingTarget && existingTarget.activeRunId !== null && existingTarget.activeRunId !== runId) {
    return store;
  }
  const next: Record<string, ScopedLiveArtifactBucket> = { ...store };
  delete next[fromKey];
  next[toKey] = {
    scopeKey: toKey,
    scope: toNorm,
    sessionId: toNorm.sessionId,
    branchLeafId: nextLeaf,
    activeRunId: bucket.activeRunId,
    phase: 'terminated',
    artifacts: bucket.artifacts.map((a) => ({ ...a, branchLeafId: nextLeaf })),
  };
  return pruneBoundedStore(next);
}

/**
 * Evict all cached live artifacts belonging to a session (e.g. on BP03R2 erasure).
 */
export function evictLiveArtifactsBySession(
  store: LiveArtifactStore,
  sessionId: string,
): LiveArtifactStore {
  let changed = false;
  const next: Record<string, ScopedLiveArtifactBucket> = {};
  for (const [k, bucket] of Object.entries(store)) {
    if (bucket.scope.sessionId === sessionId) {
      changed = true;
      continue;
    }
    next[k] = bucket;
  }
  return changed ? next : store;
}

/**
 * Evict cached live artifacts outside the current structured identity.
 * - Always evicts buckets from another `(tenantId, principalId, authGen)`.
 * - When `bindingRev` is `null` (transient session-switch/loading window), skips
 *   app-binding eviction so background runs are not prematurely wiped.
 * - When `scopeAppOnly` is true, enforces `bindingRev` only against buckets belonging
 *   to `identity.appId`, preserving valid background runs in sibling apps under the same
 *   authenticated `(tenantId, principalId, authGen)`.
 */
export function evictLiveArtifactsOutsideIdentity(
  store: LiveArtifactStore,
  identity: {
    tenantId: string;
    principalId: string;
    appId?: string;
    bindingRev: number | null;
    authGen: number;
    scopeAppOnly?: boolean;
  },
): LiveArtifactStore {
  const expectedTenant = identity.tenantId || 'anon';
  const expectedPrincipal = identity.principalId || 'anon';
  const expectedApp = identity.appId || '__tenant__';
  let changed = false;
  const next: Record<string, ScopedLiveArtifactBucket> = {};
  for (const [k, bucket] of Object.entries(store)) {
    const s = bucket.scope;
    const samePrincipal =
      s.tenantId === expectedTenant &&
      s.principalId === expectedPrincipal &&
      s.authGen === identity.authGen;
    if (!samePrincipal) {
      changed = true;
      continue;
    }
    if (identity.bindingRev !== null) {
      if (identity.scopeAppOnly) {
        if (s.appId === expectedApp && s.bindingRev !== identity.bindingRev) {
          changed = true;
          continue;
        }
      } else if (s.appId !== expectedApp || s.bindingRev !== identity.bindingRev) {
        changed = true;
        continue;
      }
    }
    next[k] = bucket;
  }
  return changed ? next : store;
}

export function selectScopedLiveArtifacts(
  store: LiveArtifactStore,
  scope: LiveArtifactScopeIdentity,
  allowedLanguages?: ReadonlySet<string>,
): readonly LiveArtifactSnapshot[] {
  const scopeKey = buildLiveArtifactScopeKey(scope);
  const bucket = store[scopeKey];
  if (!bucket || bucket.artifacts.length === 0) return [];
  if (!allowedLanguages) return bucket.artifacts;
  return bucket.artifacts.filter((a) => allowedLanguages.has(a.language));
}

/**
 * Collect distinct authorized structured stream languages present for the exact scoped identity.
 */
export function collectScopedLiveArtifactLanguages(
  store: LiveArtifactStore,
  scope: LiveArtifactScopeIdentity,
  allowedLanguages: ReadonlySet<string>,
): readonly string[] {
  const artifacts = selectScopedLiveArtifacts(store, scope, allowedLanguages);
  const langs = new Set<string>();
  for (const art of artifacts) {
    langs.add(art.language);
  }
  return Array.from(langs);
}
