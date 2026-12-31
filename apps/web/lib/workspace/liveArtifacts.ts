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
  /**
   * True once `rebindSettlingLiveArtifactBranch` has bound this settling snapshot onto the
   * committed branch leaf returned by `loadSelectedSession`; false while still pre-rebind.
   */
  reboundToCommittedLeaf?: boolean;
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
const EMPTY_LIVE_ARTIFACTS: readonly LiveArtifactSnapshot[] = [];

export const DEFAULT_LIVE_ARTIFACT_PARTIAL_THROTTLE_MS = 180;

export interface LiveArtifactFlushGateInput {
  force: boolean;
  recordCount: number;
  prevRecordCount: number;
  stateSignature: string;
  prevStateSignature: string;
  partialLineSignature: string;
  prevPartialLineSignature: string;
  nowMs: number;
  lastFlushAtMs: number;
  partialThrottleMs?: number;
}

/**
 * Pure coalescing gate for live structured artifact emission during SSE streaming:
 * - Always flushes immediately on `force` (fence close, segment boundary, settle, interrupt)
 *   or when complete record/diagnostic count or lifecycle state changes.
 * - Never flushes when nothing in the structured artifact changed (e.g. post-fence prose streaming).
 * - Throttles pure trailing `partialLine` character growth to a calm cadence (~180ms) so the
 *   right preview pane updates smoothly without 50Hz token flicker.
 */
export function shouldEmitLiveArtifactFlush(input: LiveArtifactFlushGateInput): boolean {
  if (input.force) return true;
  if (
    input.recordCount !== input.prevRecordCount ||
    input.stateSignature !== input.prevStateSignature
  ) {
    return true;
  }
  if (input.partialLineSignature === input.prevPartialLineSignature) {
    return false;
  }
  const throttleMs = Math.max(0, input.partialThrottleMs ?? DEFAULT_LIVE_ARTIFACT_PARTIAL_THROTTLE_MS);
  return input.nowMs - input.lastFlushAtMs >= throttleMs;
}

function areLiveSnapshotsEquivalent(
  prev: readonly LiveArtifactSnapshot[],
  next: readonly LiveArtifactSnapshot[],
): boolean {
  if (prev.length !== next.length) return false;
  for (let i = 0; i < prev.length; i += 1) {
    const a = prev[i];
    const b = next[i];
    if (
      a.id !== b.id ||
      a.language !== b.language ||
      a.state !== b.state ||
      a.source !== b.source ||
      a.runId !== b.runId ||
      a.branchLeafId !== b.branchLeafId ||
      a.rawContent !== b.rawContent ||
      a.records.length !== b.records.length ||
      a.partialLine !== b.partialLine ||
      a.diagnostics.length !== b.diagnostics.length ||
      a.hasCommit !== b.hasCommit ||
      a.fenceClosed !== b.fenceClosed ||
      a.truncated !== b.truncated
    ) {
      return false;
    }
  }
  return true;
}

export function normalizeLiveArtifactRawContent(raw: string): string {
  return (raw || '').replace(/\r\n/g, '\n').trim();
}

/**
 * Merge persisted history structured artifacts with scoped in-flight/settling live snapshots
 * without empty-frame gaps, duplicate replay, or fail-closed masking.
 *
 * Fail-closed invariants (CAP-04):
 * - Active (`live_stream`), interrupted (`interrupted`), unclosed (`!fenceClosed`), non-closed
 *   (`state !== 'closed'`), or pre-rebind (`reboundToCommittedLeaf === false`) live snapshots are
 *   NEVER elided against prior history — even if an earlier committed turn had identical rawContent.
 * - Cleanly closed settling snapshots that have been rebound onto the committed branch leaf are
 *   elided ONLY when they match a contiguous trailing suffix of `historyArtifacts` by
 *   `(language, normalizedRawContent, fenceClosed, state)`.
 */
export function mergeScopedLiveAndHistoryArtifacts(
  historyArtifacts: readonly LiveArtifactSnapshot[],
  liveRunSnapshots: readonly LiveArtifactSnapshot[],
): readonly LiveArtifactSnapshot[] {
  if (liveRunSnapshots.length === 0) return historyArtifacts;
  if (historyArtifacts.length === 0) return liveRunSnapshots;

  const isEligibleSettledTail = (a: LiveArtifactSnapshot): boolean =>
    a.source === 'settling' &&
    a.fenceClosed === true &&
    a.state === 'closed' &&
    a.reboundToCommittedLeaf === true;

  const snapshotsMatchPersisted = (
    hist: LiveArtifactSnapshot,
    live: LiveArtifactSnapshot,
  ): boolean =>
    hist.language === live.language &&
    hist.fenceClosed === live.fenceClosed &&
    hist.state === live.state &&
    normalizeLiveArtifactRawContent(hist.rawContent) ===
      normalizeLiveArtifactRawContent(live.rawContent);

  // Match the longest prefix of eligible settled live snapshots against a trailing suffix of history
  let maxEligiblePrefix = 0;
  while (
    maxEligiblePrefix < liveRunSnapshots.length &&
    isEligibleSettledTail(liveRunSnapshots[maxEligiblePrefix])
  ) {
    maxEligiblePrefix += 1;
  }

  let matchedCount = 0;
  const maxCheck = Math.min(maxEligiblePrefix, historyArtifacts.length);
  for (let k = maxCheck; k >= 1; k -= 1) {
    let allMatch = true;
    for (let i = 0; i < k; i += 1) {
      const histSnap = historyArtifacts[historyArtifacts.length - k + i];
      const liveSnap = liveRunSnapshots[i];
      if (!snapshotsMatchPersisted(histSnap, liveSnap)) {
        allMatch = false;
        break;
      }
    }
    if (allMatch) {
      matchedCount = k;
      break;
    }
  }

  if (matchedCount === liveRunSnapshots.length) {
    return historyArtifacts;
  }
  const remainingLive = matchedCount > 0 ? liveRunSnapshots.slice(matchedCount) : liveRunSnapshots;
  return [...historyArtifacts, ...remainingLive];
}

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
  const snapshots = artifacts.map((art) => ({
    ...toLiveArtifactSnapshot(art, {
      source,
      runId,
      branchLeafId: norm.branchLeafId,
    }),
    ...(source === 'settling' ? { reboundToCommittedLeaf: false } : {}),
  }));
  const nextPhase: LiveRunPhase =
    source === 'settling' ? 'settling' : source === 'interrupted' ? 'terminated' : 'running';
  if (existing.phase === nextPhase && areLiveSnapshotsEquivalent(existing.artifacts, snapshots)) {
    return store;
  }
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
        ...(outcome === 'completed' ? { reboundToCommittedLeaf: false } : {}),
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
    artifacts: bucket.artifacts.map((a) => ({
      ...a,
      branchLeafId: nextLeaf,
      reboundToCommittedLeaf: true,
    })),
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
  if (!bucket || bucket.artifacts.length === 0) return EMPTY_LIVE_ARTIFACTS;
  if (!allowedLanguages) return bucket.artifacts;
  let allMatch = true;
  for (let i = 0; i < bucket.artifacts.length; i += 1) {
    if (!allowedLanguages.has(bucket.artifacts[i].language)) {
      allMatch = false;
      break;
    }
  }
  if (allMatch) return bucket.artifacts;
  const filtered = bucket.artifacts.filter((a) => allowedLanguages.has(a.language));
  return filtered.length === 0 ? EMPTY_LIVE_ARTIFACTS : filtered;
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
