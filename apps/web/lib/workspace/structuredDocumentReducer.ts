/**
 * Generic Copy-on-Write Multi-Turn Keyed-Entity Document Reducer.
 *
 * Domain-neutral platform primitive for structured JSONL incremental streams.
 * Enforces strict separation between:
 *  - `committed`: last cleanly closed & explicitly committed revision (never clobbered by
 *    interrupted, invalid, count-mismatched, missing-commit, or revision-conflicting turns).
 *  - `working`: active incremental streaming / unverified draft.
 *
 * Invariants:
 *  1. Fence closure (`state === 'closed'`) is NOT identical to document commit: advancing
 *     `committed.revision` requires a valid `commit` op (unless `requireCommitOp === false`),
 *     exact `expectedBlocks` parity when declared, non-empty entities, and zero fatal parse/truncation errors.
 *  2. Idempotent snapshot replay: re-consuming identical snapshot IDs/payloads does NOT double-bump revisions.
 *  3. Multi-document isolation: documents are tracked independently by `documentId`, so editing
 *     document B never corrupts document A's revision history.
 */

import type { LiveArtifactSnapshot } from './liveArtifacts.ts';

function formatSafeDiagnosticValue(value: unknown): string {
  if (value === null) return 'null';
  if (value === undefined) return 'undefined';
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return JSON.stringify(value);
  }
  try {
    const serialized = JSON.stringify(value);
    if (typeof serialized === 'string') {
      return serialized.length > 80 ? `${serialized.slice(0, 77)}...` : serialized;
    }
  } catch {
    // Circular or non-serializable value
  }
  return `[${typeof value}]`;
}

export interface StructuredDocumentEntity {
  id: string;
}

export interface StructuredDocumentDiagnostic {
  code: string;
  message: string;
}

export type StructuredDocumentStatus =
  | 'idle'
  | 'streaming'
  | 'commit_received'
  | 'committed'
  | 'interrupted'
  | 'conflict'
  | 'invalid';

export interface StructuredDocumentModel<TMeta, TEntity extends StructuredDocumentEntity> {
  documentId: string;
  revision: number;
  meta: TMeta;
  entities: readonly TEntity[];
}

export interface StructuredDocumentAdapter<TMeta, TEntity extends StructuredDocumentEntity> {
  language: string;
  maxEntities: number;
  /** Require an explicit `{"op":"commit"}` record before promoting a closed fence to `committed` (default: true). */
  requireCommitOp?: boolean;
  /** Extract normalized document ID from a `begin` record, falling back to `fallbackId`. */
  resolveDocumentId: (beginRecord: Record<string, unknown>, fallbackId: string) => string;
  /** Create a fresh initial meta object for a new document. */
  createInitialMeta: (beginRecord?: Record<string, unknown>) => TMeta;
  /** Clone meta safely for copy-on-write mutation. */
  cloneMeta: (meta: TMeta) => TMeta;
  /** Apply `begin` metadata overrides (e.g. theme) onto an existing document's meta. */
  applyBeginToMeta?: (meta: TMeta, beginRecord: Record<string, unknown>) => TMeta;
  /** Apply a `meta` record onto the draft meta. */
  applyMetaRecord: (meta: TMeta, record: Record<string, unknown>) => TMeta;
  /** Parse and validate an `insert` or `replace` entity record; return `null` if invalid. */
  parseEntity: (record: Record<string, unknown>, fallbackId: string) => TEntity | null;
  /** Apply an incremental `appendText` delta onto an existing entity; return updated entity or `null` if unsupported. */
  appendTextToEntity?: (
    entity: TEntity,
    delta: string,
    record: Record<string, unknown>,
    ctx?: { reportDiagnostic: (code: string, message: string) => void },
  ) => TEntity | null;
}

export interface StructuredDocumentState<TMeta, TEntity extends StructuredDocumentEntity> {
  committed: StructuredDocumentModel<TMeta, TEntity> | null;
  working: StructuredDocumentModel<TMeta, TEntity> | null;
  /** Active view model (`working` while streaming/valid draft, falling back to `committed`). */
  activeDocument: StructuredDocumentModel<TMeta, TEntity> | null;
  /** Latest committed revisions keyed by `documentId` for multi-document isolation. */
  committedByDocumentId: Readonly<Record<string, StructuredDocumentModel<TMeta, TEntity>>>;
  status: StructuredDocumentStatus;
  diagnostics: readonly StructuredDocumentDiagnostic[];
  hasConflict: boolean;
  conflictDetail: string | null;
  lastUpdatedEntityId: string | null;
  partialLinePreview: string;
  snapshotCount: number;
  /** Strict committed-only export eligibility (`status === 'committed' && !hasConflict && committed !== null`). */
  canExportCommitted: boolean;
  /**
   * True ONLY when the latest closed turn failed commit solely due to `block_count_mismatch`
   * (non-empty working entities, zero conflict, zero truncation, zero parser/record/missing-commit
   * errors, and zero silently ignored or truncated mutations). Does NOT advance `committed.revision`
   * or unlock draft export.
   */
  onlyCommitCountMismatch: boolean;
  /**
   * True whenever this document still has a preserved count-mismatch working draft awaiting
   * lossless reconciliation (remains true across failed retries including conflict, interrupted,
   * invalid, missing commit, partial replay, or no-op until the pending digest is committed).
   */
  hasPendingReconcileDraft: boolean;
  /**
   * Authoritative preserved working document for an unresolved count-mismatch draft.
   * Matches `pendingReconcileOps` and `pendingReconcileDigest` even after failed retries.
   */
  pendingReconcileDraft: StructuredDocumentModel<TMeta, TEntity> | null;
  /** Declared expected entity count for the pending count-mismatch draft, else `null`. */
  commitExpectedCount: number | null;
  /**
   * Deterministic 16-hex content digest of the preserved working draft when awaiting count-mismatch
   * reconciliation. Passed back on `{"op":"commit","reconcileDigest":"..."}` to verify that a
   * full-replay reconciliation turn preserved every pending edit bit-for-bit.
   */
  pendingReconcileDigest: string | null;
  /**
   * Exact non-commit JSONL operation records from the pending count-mismatch turn so reconciliation
   * prompts preserve every pending edit verbatim without relying on natural-language summaries.
   */
  pendingReconcileOps: readonly Record<string, unknown>[];
}

function canonicalizeForDigest(value: unknown): string {
  if (value === null) return 'null';
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => (item === undefined ? 'null' : canonicalizeForDigest(item))).join(',')}]`;
  }
  if (typeof value === 'object') {
    const rec = value as Record<string, unknown>;
    const keys = Object.keys(rec)
      .filter((k) => rec[k] !== undefined)
      .sort();
    return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalizeForDigest(rec[k])}`).join(',')}}`;
  }
  return 'null';
}

function hashStringDualHex(input: string): string {
  let h1 = 0x811c9dc5;
  let h2 = 0x9e3779b1;
  for (let i = 0; i < input.length; i += 1) {
    const ch = input.charCodeAt(i);
    h1 ^= ch;
    h1 = Math.imul(h1, 0x01000193);
    h2 ^= ch ^ ((i + 1) & 0xff);
    h2 = Math.imul(h2, 0x85ebca6b);
  }
  return `${(h1 >>> 0).toString(16).padStart(8, '0')}${(h2 >>> 0).toString(16).padStart(8, '0')}`;
}

/**
 * Deterministic 16-hex content digest over a document's `documentId`, `meta`, and `entities`
 * (excluding mutable `revision`), used to verify lossless replay during count-mismatch reconciliation.
 */
export function computeDocumentContentDigest<TMeta, TEntity extends StructuredDocumentEntity>(
  doc: Pick<StructuredDocumentModel<TMeta, TEntity>, 'documentId' | 'meta' | 'entities'>,
): string {
  return hashStringDualHex(
    canonicalizeForDigest({
      documentId: doc.documentId,
      meta: doc.meta,
      entities: doc.entities,
    }),
  );
}

/**
 * Pure read-only predicate for strict committed-only export eligibility.
 */
export function isCommittedDocumentExportable(state: {
  status: StructuredDocumentStatus;
  hasConflict: boolean;
  committed: unknown | null;
}): boolean {
  return state.status === 'committed' && !state.hasConflict && state.committed !== null;
}

/**
 * Pure read-only predicate indicating whether a reduced document state failed commit
 * solely because the declared `expectedBlocks`/`expectedEntities` count differed from
 * the parsed valid entity count (never weakens commit integrity).
 */
export function isOnlyCommitCountMismatch(state: {
  onlyCommitCountMismatch?: boolean;
  status: StructuredDocumentStatus;
  hasConflict: boolean;
  diagnostics: readonly StructuredDocumentDiagnostic[];
}): boolean {
  if (typeof state.onlyCommitCountMismatch === 'boolean') {
    return state.onlyCommitCountMismatch;
  }
  return (
    state.status === 'invalid' &&
    !state.hasConflict &&
    state.diagnostics.length > 0 &&
    state.diagnostics.every((d) => d.code === 'block_count_mismatch')
  );
}

function hashStringFnv1a(input: string): string {
  let hash = 0x811c9dc5;
  for (let i = 0; i < input.length; i += 1) {
    hash ^= input.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193);
  }
  return (hash >>> 0).toString(36);
}

function cloneDoc<TMeta, TEntity extends StructuredDocumentEntity>(
  doc: StructuredDocumentModel<TMeta, TEntity>,
  cloneMeta: (m: TMeta) => TMeta,
): StructuredDocumentModel<TMeta, TEntity> {
  return {
    documentId: doc.documentId,
    revision: doc.revision,
    meta: cloneMeta(doc.meta),
    entities: doc.entities.slice(),
  };
}

function snapshotFingerprint(snap: LiveArtifactSnapshot): string {
  return `${snap.id}::${snap.source}::${snap.state}::${snap.fenceClosed ? 1 : 0}::${snap.rawContent}`;
}

interface ReducedInternalResult<TMeta, TEntity extends StructuredDocumentEntity> {
  state: StructuredDocumentState<TMeta, TEntity>;
  firstCommittedSnapshotByDoc: Map<string, LiveArtifactSnapshot>;
  lastActiveSnapshotByDoc: Map<string, LiveArtifactSnapshot>;
  lastMatchingSnapshot: LiveArtifactSnapshot | null;
}

function reduceStructuredDocumentSnapshotsInternal<TMeta, TEntity extends StructuredDocumentEntity>(
  snapshots: readonly LiveArtifactSnapshot[],
  adapter: StructuredDocumentAdapter<TMeta, TEntity>,
): ReducedInternalResult<TMeta, TEntity> {
  const targetLang = adapter.language.trim().toLowerCase();
  const requireCommitOp = adapter.requireCommitOp !== false;
  const matching = snapshots.filter((s) => s.language === targetLang);

  // Deduplicate exact repeated snapshot deliveries for idempotency
  const deduped: LiveArtifactSnapshot[] = [];
  const seenFingerprints = new Set<string>();
  for (const snap of matching) {
    const fp = snapshotFingerprint(snap);
    if (seenFingerprints.has(fp)) continue;
    seenFingerprints.add(fp);
    deduped.push(snap);
  }

  const firstCommittedSnapshotByDoc = new Map<string, LiveArtifactSnapshot>();
  const lastActiveSnapshotByDoc = new Map<string, LiveArtifactSnapshot>();
  const lastMatchingSnapshot = matching.length > 0 ? matching[matching.length - 1] : null;

  if (deduped.length === 0) {
    return {
      state: {
        committed: null,
        working: null,
        activeDocument: null,
        committedByDocumentId: {},
        status: 'idle',
        diagnostics: [],
        hasConflict: false,
        conflictDetail: null,
        lastUpdatedEntityId: null,
        partialLinePreview: '',
        snapshotCount: 0,
        canExportCommitted: false,
        onlyCommitCountMismatch: false,
        hasPendingReconcileDraft: false,
        pendingReconcileDraft: null,
        commitExpectedCount: null,
        pendingReconcileDigest: null,
        pendingReconcileOps: [],
      },
      firstCommittedSnapshotByDoc,
      lastActiveSnapshotByDoc,
      lastMatchingSnapshot,
    };
  }

  const committedByDoc = new Map<string, StructuredDocumentModel<TMeta, TEntity>>();
  const pendingCountMismatchByDoc = new Map<
    string,
    {
      workingDoc: StructuredDocumentModel<TMeta, TEntity>;
      workingDigest: string;
      expectedCount: number;
      nonCommitOps: readonly Record<string, unknown>[];
    }
  >();
  let activeDocId: string | null = null;
  let working: StructuredDocumentModel<TMeta, TEntity> | null = null;
  let status: StructuredDocumentStatus = 'idle';
  let lastDiagnostics: StructuredDocumentDiagnostic[] = [];
  let hasConflict = false;
  let conflictDetail: string | null = null;
  let lastUpdatedEntityId: string | null = null;
  let partialLinePreview = '';
  let onlyCommitCountMismatch = false;
  let hasPendingReconcileDraft = false;
  let pendingReconcileDraft: StructuredDocumentModel<TMeta, TEntity> | null = null;
  let commitExpectedCount: number | null = null;
  let pendingReconcileDigest: string | null = null;
  let pendingReconcileOps: readonly Record<string, unknown>[] = [];

  const projectPendingForDoc = (docId: string | null) => {
    const preserved = docId ? pendingCountMismatchByDoc.get(docId) ?? null : null;
    hasPendingReconcileDraft = preserved !== null;
    pendingReconcileDraft = preserved ? cloneDoc(preserved.workingDoc, adapter.cloneMeta) : null;
    commitExpectedCount = preserved ? preserved.expectedCount : null;
    pendingReconcileDigest = preserved ? preserved.workingDigest : null;
    pendingReconcileOps = preserved ? preserved.nonCommitOps : [];
    return preserved;
  };

  for (let sIdx = 0; sIdx < deduped.length; sIdx += 1) {
    const snap = deduped[sIdx];
    const turnDiagnostics: StructuredDocumentDiagnostic[] = snap.diagnostics.map((d) => ({
      code: d.code,
      message: d.message,
    }));

    const currentCommitted = activeDocId ? committedByDoc.get(activeDocId) ?? null : null;
    let draft: StructuredDocumentModel<TMeta, TEntity> = currentCommitted
      ? cloneDoc(currentCommitted, adapter.cloneMeta)
      : {
          documentId: `doc-${sIdx + 1}`,
          revision: 0,
          meta: adapter.createInitialMeta(),
          entities: [],
        };

    let turnConflict = false;
    let turnConflictMsg: string | null = null;
    let hasFatalReducerError = false;
    let expectedEntities: number | null = null;
    let expectedReconcileDigest: string | null = null;
    let sawCommitOp = false;
    let mutated = false;
    let entitySeq = draft.entities.length;

    const entitiesMut: TEntity[] = draft.entities.slice();
    const nonCommitOpsForTurn: Record<string, unknown>[] = [];

    for (const rec of snap.records) {
      const op = typeof rec.op === 'string' ? rec.op.trim() : '';

      if (sawCommitOp) {
        hasFatalReducerError = true;
        turnDiagnostics.push({
          code: op === 'commit' ? 'duplicate_commit_op' : 'post_commit_mutation',
          message:
            op === 'commit'
              ? 'Duplicate commit operation is forbidden within one document turn.'
              : `Operation "${op || 'unknown'}" after commit is forbidden.`,
        });
        continue;
      }

      if (op === 'begin') {
        const reqDocId = adapter.resolveDocumentId(rec, draft.documentId);
        const targetCommitted = committedByDoc.get(reqDocId) ?? null;
        let reqBaseRev: number | null = null;
        if (rec.baseRevision !== undefined) {
          if (typeof rec.baseRevision !== 'number' || !Number.isInteger(rec.baseRevision) || rec.baseRevision < 0) {
            hasFatalReducerError = true;
            turnDiagnostics.push({
              code: 'invalid_base_revision',
              message: `baseRevision must be a non-negative integer, received ${formatSafeDiagnosticValue(rec.baseRevision)}.`,
            });
            draft = { ...draft, documentId: reqDocId };
            activeDocId = reqDocId;
            break;
          }
          reqBaseRev = rec.baseRevision;
        }

        if (!targetCommitted && reqBaseRev !== null && reqBaseRev !== 0) {
          turnConflict = true;
          turnConflictMsg = `Revision conflict: new document "${reqDocId}" requires baseRevision 0, received ${reqBaseRev}.`;
          turnDiagnostics.push({ code: 'revision_conflict', message: turnConflictMsg });
          activeDocId = reqDocId;
          break;
        }

        if (targetCommitted && reqBaseRev !== null && reqBaseRev !== targetCommitted.revision) {
          turnConflict = true;
          turnConflictMsg = `Revision conflict: expected baseRevision ${targetCommitted.revision}, received ${reqBaseRev}.`;
          turnDiagnostics.push({ code: 'revision_conflict', message: turnConflictMsg });
          activeDocId = reqDocId;
          break;
        }

        if (!targetCommitted || reqBaseRev === 0) {
          draft = {
            documentId: reqDocId,
            revision: 0,
            meta: adapter.createInitialMeta(rec),
            entities: [],
          };
          entitiesMut.length = 0;
          entitySeq = 0;
        } else {
          draft = cloneDoc(targetCommitted, adapter.cloneMeta);
          if (adapter.applyBeginToMeta) {
            draft.meta = adapter.applyBeginToMeta(draft.meta, rec);
          }
          entitiesMut.length = 0;
          entitiesMut.push(...draft.entities);
          entitySeq = entitiesMut.length;
        }
        activeDocId = reqDocId;
        mutated = true;
        nonCommitOpsForTurn.push(rec);
        continue;
      }

      if (op === 'meta') {
        draft = { ...draft, meta: adapter.applyMetaRecord(draft.meta, rec) };
        mutated = true;
        nonCommitOpsForTurn.push(rec);
        continue;
      }

      if (op === 'insert') {
        if (entitiesMut.length >= adapter.maxEntities) {
          turnDiagnostics.push({
            code: 'block_limit_exceeded',
            message: `Document exceeded maximum ${adapter.maxEntities} entities.`,
          });
          continue;
        }
        if (
          (rec.afterId !== undefined && typeof rec.afterId !== 'string') ||
          (rec.beforeId !== undefined && typeof rec.beforeId !== 'string') ||
          (rec.afterId !== undefined && rec.beforeId !== undefined)
        ) {
          turnDiagnostics.push({
            code: 'invalid_insert_anchor',
            message: 'Insert afterId/beforeId anchor must be a single string identifier.',
          });
          continue;
        }
        entitySeq += 1;
        const parsed = adapter.parseEntity(rec, `blk_${entitySeq}`);
        if (!parsed) {
          turnDiagnostics.push({
            code: 'invalid_block',
            message: `Skipped invalid insert entity (type=${formatSafeDiagnosticValue(rec.type ?? 'unknown')}).`,
          });
          continue;
        }
        let resolvedAfterIdx = -1;
        let resolvedBeforeIdx = -1;
        if (typeof rec.afterId === 'string') {
          if (rec.afterId === parsed.id) {
            turnDiagnostics.push({
              code: 'invalid_insert_anchor',
              message: `Cannot insert entity "${parsed.id}" relative to itself.`,
            });
            continue;
          }
          resolvedAfterIdx = entitiesMut.findIndex((e) => e.id === rec.afterId);
          if (resolvedAfterIdx < 0) {
            turnDiagnostics.push({
              code: 'missing_insert_anchor',
              message: `Cannot insert entity "${parsed.id}" after unknown entity "${rec.afterId}".`,
            });
            continue;
          }
        } else if (typeof rec.beforeId === 'string') {
          if (rec.beforeId === parsed.id) {
            turnDiagnostics.push({
              code: 'invalid_insert_anchor',
              message: `Cannot insert entity "${parsed.id}" relative to itself.`,
            });
            continue;
          }
          resolvedBeforeIdx = entitiesMut.findIndex((e) => e.id === rec.beforeId);
          if (resolvedBeforeIdx < 0) {
            turnDiagnostics.push({
              code: 'missing_insert_anchor',
              message: `Cannot insert entity "${parsed.id}" before unknown entity "${rec.beforeId}".`,
            });
            continue;
          }
        }
        const existingIdx = entitiesMut.findIndex((e) => e.id === parsed.id);
        if (existingIdx >= 0) {
          if (resolvedAfterIdx >= 0 || resolvedBeforeIdx >= 0) {
            entitiesMut.splice(existingIdx, 1);
            if (typeof rec.afterId === 'string') {
              const nextAfterIdx = entitiesMut.findIndex((e) => e.id === rec.afterId);
              entitiesMut.splice(nextAfterIdx + 1, 0, parsed);
            } else {
              const nextBeforeIdx = entitiesMut.findIndex((e) => e.id === rec.beforeId);
              entitiesMut.splice(nextBeforeIdx, 0, parsed);
            }
          } else {
            entitiesMut[existingIdx] = parsed;
          }
        } else if (resolvedAfterIdx >= 0) {
          entitiesMut.splice(resolvedAfterIdx + 1, 0, parsed);
        } else if (resolvedBeforeIdx >= 0) {
          entitiesMut.splice(resolvedBeforeIdx, 0, parsed);
        } else {
          entitiesMut.push(parsed);
        }
        lastUpdatedEntityId = parsed.id;
        mutated = true;
        nonCommitOpsForTurn.push(rec);
        continue;
      }

      if (op === 'appendText') {
        const targetId = typeof rec.id === 'string' ? rec.id.trim() : '';
        const delta = typeof rec.delta === 'string' ? rec.delta.replace(/\u0000/g, '') : '';
        const idx = entitiesMut.findIndex((e) => e.id === targetId);
        if (idx < 0) {
          turnDiagnostics.push({
            code: 'missing_append_target',
            message: `Cannot appendText to unknown entity "${targetId}".`,
          });
          continue;
        }
        if (!delta) {
          turnDiagnostics.push({
            code: 'empty_append_delta',
            message: `Ignored empty appendText delta for entity "${targetId}".`,
          });
          continue;
        }
        if (!adapter.appendTextToEntity) {
          turnDiagnostics.push({
            code: 'unsupported_append_target',
            message: `Adapter does not support appendText for entity "${targetId}".`,
          });
          continue;
        }
        const beforeDigest = canonicalizeForDigest(entitiesMut[idx]);
        let reportedAppendDiagnostic = false;
        const updated = adapter.appendTextToEntity(entitiesMut[idx], delta, rec, {
          reportDiagnostic(code, message) {
            reportedAppendDiagnostic = true;
            turnDiagnostics.push({ code, message });
          },
        });
        if (!updated) {
          turnDiagnostics.push({
            code: 'unsupported_append_target',
            message: `Entity "${targetId}" does not support appendText.`,
          });
          continue;
        }
        if (!reportedAppendDiagnostic && canonicalizeForDigest(updated) === beforeDigest) {
          turnDiagnostics.push({
            code: 'append_text_truncated',
            message: `appendText delta for entity "${targetId}" produced no change (likely truncated at entity max length).`,
          });
        }
        entitiesMut[idx] = updated;
        lastUpdatedEntityId = updated.id;
        mutated = true;
        nonCommitOpsForTurn.push(rec);
        continue;
      }

      if (op === 'replace') {
        const targetId = typeof rec.id === 'string' ? rec.id.trim() : '';
        const idx = entitiesMut.findIndex((e) => e.id === targetId);
        if (idx < 0) {
          turnDiagnostics.push({
            code: 'missing_block_target',
            message: `Cannot replace unknown entity "${targetId}".`,
          });
          continue;
        }
        const parsed = adapter.parseEntity({ ...rec, id: targetId }, targetId);
        if (!parsed) {
          turnDiagnostics.push({
            code: 'invalid_block',
            message: `Invalid replace payload for entity "${targetId}".`,
          });
          continue;
        }
        entitiesMut[idx] = parsed;
        lastUpdatedEntityId = parsed.id;
        mutated = true;
        nonCommitOpsForTurn.push(rec);
        continue;
      }

      if (op === 'remove') {
        const targetId = typeof rec.id === 'string' ? rec.id.trim() : '';
        const idx = entitiesMut.findIndex((e) => e.id === targetId);
        if (idx < 0) {
          turnDiagnostics.push({
            code: 'missing_remove_target',
            message: `Cannot remove unknown entity "${targetId}".`,
          });
          continue;
        }
        entitiesMut.splice(idx, 1);
        mutated = true;
        nonCommitOpsForTurn.push(rec);
        continue;
      }

      if (op === 'move') {
        const targetId = typeof rec.id === 'string' ? rec.id.trim() : '';
        const idx = entitiesMut.findIndex((e) => e.id === targetId);
        if (idx < 0) {
          turnDiagnostics.push({
            code: 'missing_move_target',
            message: `Cannot move unknown entity "${targetId}".`,
          });
          continue;
        }
        const hasAfter = rec.afterId !== undefined;
        const hasBefore = rec.beforeId !== undefined;
        if (
          (hasAfter && hasBefore) ||
          (hasAfter && typeof rec.afterId !== 'string') ||
          (hasBefore && typeof rec.beforeId !== 'string')
        ) {
          turnDiagnostics.push({
            code: 'invalid_move_anchor',
            message: `Invalid move anchor for entity "${targetId}".`,
          });
          continue;
        }
        const [moved] = entitiesMut.splice(idx, 1);
        if (typeof rec.afterId === 'string') {
          const afterIdx = entitiesMut.findIndex((e) => e.id === rec.afterId);
          if (afterIdx >= 0) {
            entitiesMut.splice(afterIdx + 1, 0, moved);
          } else {
            entitiesMut.splice(idx, 0, moved);
            turnDiagnostics.push({
              code: 'missing_move_anchor',
              message: `Cannot move entity "${targetId}" after unknown entity "${rec.afterId}".`,
            });
            continue;
          }
        } else if (typeof rec.beforeId === 'string') {
          const beforeIdx = entitiesMut.findIndex((e) => e.id === rec.beforeId);
          if (beforeIdx >= 0) {
            entitiesMut.splice(beforeIdx, 0, moved);
          } else {
            entitiesMut.splice(idx, 0, moved);
            turnDiagnostics.push({
              code: 'missing_move_anchor',
              message: `Cannot move entity "${targetId}" before unknown entity "${rec.beforeId}".`,
            });
            continue;
          }
        } else {
          entitiesMut.push(moved);
        }
        lastUpdatedEntityId = moved.id;
        mutated = true;
        nonCommitOpsForTurn.push(rec);
        continue;
      }

      if (op === 'commit') {
        sawCommitOp = true;
        if (rec.reconcileDigest !== undefined) {
          if (
            typeof rec.reconcileDigest !== 'string' ||
            !/^[0-9a-f]{16}$/i.test(rec.reconcileDigest.trim())
          ) {
            hasFatalReducerError = true;
            turnDiagnostics.push({
              code: 'invalid_reconcile_digest',
              message: `Commit reconcileDigest must be a 16-hex digest, received ${formatSafeDiagnosticValue(rec.reconcileDigest)}.`,
            });
          } else {
            expectedReconcileDigest = rec.reconcileDigest.trim().toLowerCase();
          }
        }
        const hasExpectedBlocks = rec.expectedBlocks !== undefined;
        const hasExpectedEntities = rec.expectedEntities !== undefined;
        let parsedBlocks: number | null = null;
        let parsedEntities: number | null = null;
        if (hasExpectedBlocks) {
          const v = rec.expectedBlocks;
          if (typeof v !== 'number' || !Number.isInteger(v) || v < 0) {
            hasFatalReducerError = true;
            turnDiagnostics.push({
              code: 'invalid_expected_count',
              message: `Commit expectedBlocks must be a non-negative integer, received ${formatSafeDiagnosticValue(v)}.`,
            });
          } else {
            parsedBlocks = v;
          }
        }
        if (hasExpectedEntities) {
          const v = rec.expectedEntities;
          if (typeof v !== 'number' || !Number.isInteger(v) || v < 0) {
            hasFatalReducerError = true;
            turnDiagnostics.push({
              code: 'invalid_expected_count',
              message: `Commit expectedEntities must be a non-negative integer, received ${formatSafeDiagnosticValue(v)}.`,
            });
          } else {
            parsedEntities = v;
          }
        }
        if (parsedBlocks !== null && parsedEntities !== null && parsedBlocks !== parsedEntities) {
          hasFatalReducerError = true;
          turnDiagnostics.push({
            code: 'conflicting_expected_count',
            message: `Commit expectedBlocks (${parsedBlocks}) conflicts with expectedEntities (${parsedEntities}).`,
          });
        } else if (parsedBlocks !== null) {
          expectedEntities = parsedBlocks;
        } else if (parsedEntities !== null) {
          expectedEntities = parsedEntities;
        }
        continue;
      }

      turnDiagnostics.push({
        code: 'unknown_op',
        message: op
          ? `Ignored unsupported op "${op}".`
          : `Ignored record with missing or non-string op (${formatSafeDiagnosticValue(rec.op)}).`,
      });
    }

    draft = {
      ...draft,
      entities: entitiesMut,
    };
    activeDocId = activeDocId ?? draft.documentId;
    partialLinePreview = snap.partialLine;
    lastDiagnostics = turnDiagnostics;

    if (turnConflict) {
      hasConflict = true;
      conflictDetail = turnConflictMsg;
      const preserved = projectPendingForDoc(activeDocId);
      working = preserved ? cloneDoc(preserved.workingDoc, adapter.cloneMeta) : null;
      status = 'conflict';
      onlyCommitCountMismatch = false;
      const activeForTurn = working ?? (activeDocId ? committedByDoc.get(activeDocId) ?? null : null);
      if (activeForTurn) {
        lastActiveSnapshotByDoc.set(activeForTurn.documentId, snap);
      }
      continue;
    }

    hasConflict = false;
    conflictDetail = null;
    onlyCommitCountMismatch = false;
    hasPendingReconcileDraft = false;
    pendingReconcileDraft = null;
    commitExpectedCount = null;
    pendingReconcileDigest = null;
    pendingReconcileOps = [];

    if (snap.state === 'streaming' || snap.state === 'commit_received') {
      working = draft;
      status = snap.state === 'commit_received' ? 'commit_received' : 'streaming';
      projectPendingForDoc(draft.documentId);
      lastActiveSnapshotByDoc.set(draft.documentId, snap);
      continue;
    }

    if (snap.state === 'interrupted' || snap.source === 'interrupted') {
      const preserved = projectPendingForDoc(activeDocId);
      working = preserved
        ? cloneDoc(preserved.workingDoc, adapter.cloneMeta)
        : mutated
          ? draft
          : working;
      status = 'interrupted';
      const activeForTurn = working ?? (activeDocId ? committedByDoc.get(activeDocId) ?? null : null);
      if (activeForTurn) {
        lastActiveSnapshotByDoc.set(activeForTurn.documentId, snap);
      }
      continue;
    }

    if (snap.state === 'invalid') {
      const preserved = projectPendingForDoc(activeDocId);
      working = preserved
        ? cloneDoc(preserved.workingDoc, adapter.cloneMeta)
        : mutated
          ? draft
          : working;
      status = 'invalid';
      const activeForTurn = working ?? (activeDocId ? committedByDoc.get(activeDocId) ?? null : null);
      if (activeForTurn) {
        lastActiveSnapshotByDoc.set(activeForTurn.documentId, snap);
      }
      continue;
    }

    // snap.state === 'closed': fence closure is NOT sufficient to advance official revision!
    const prevCommittedForDoc = committedByDoc.get(draft.documentId) ?? null;
    const prevCommittedDigest = prevCommittedForDoc
      ? computeDocumentContentDigest(prevCommittedForDoc)
      : null;
    const draftDigest = computeDocumentContentDigest(draft);
    const countMismatch = expectedEntities !== null && expectedEntities !== draft.entities.length;
    if (countMismatch) {
      turnDiagnostics.push({
        code: 'block_count_mismatch',
        message: `Commit declared ${expectedEntities} entities, parsed ${draft.entities.length}.`,
      });
    }
    const missingRequiredCommit = requireCommitOp && !sawCommitOp;
    if (missingRequiredCommit) {
      turnDiagnostics.push({
        code: 'missing_commit_op',
        message: 'Structured fence closed without a valid commit operation.',
      });
    }
    const pendingForDoc = pendingCountMismatchByDoc.get(draft.documentId) ?? null;
    // Prevent ANY equivalent-no-op commit (bare commit, unchanged meta, single-block move,
    // or replace back to old text) from silently re-committing stale `prevCommitted` while a
    // distinct pending count-mismatch draft awaits lossless reconciliation.
    const emptyReconcileNoop =
      pendingForDoc !== null &&
      prevCommittedDigest !== null &&
      draftDigest === prevCommittedDigest &&
      draftDigest !== pendingForDoc.workingDigest;
    if (emptyReconcileNoop) {
      turnDiagnostics.push({
        code: 'empty_reconcile_noop',
        message:
          'Commit produced no content change relative to prior committed revision while a distinct count-mismatch draft is pending; refusing to commit stale content silently.',
      });
    }
    // Whenever a pending count-mismatch draft exists (even if caller omitted reconcileDigest),
    // partial replay or divergent edits MUST NOT silently drop preserved uncommitted edits.
    const reconcileDigestMismatch =
      (expectedReconcileDigest !== null &&
        (draftDigest !== expectedReconcileDigest ||
          (pendingForDoc !== null && expectedReconcileDigest !== pendingForDoc.workingDigest))) ||
      (pendingForDoc !== null && !emptyReconcileNoop && draftDigest !== pendingForDoc.workingDigest);
    if (reconcileDigestMismatch) {
      turnDiagnostics.push({
        code: 'reconcile_digest_mismatch',
        message:
          pendingForDoc && expectedReconcileDigest !== null && expectedReconcileDigest !== pendingForDoc.workingDigest
            ? `Commit reconcileDigest (${expectedReconcileDigest}) does not match preserved working draft digest (${pendingForDoc.workingDigest}).`
            : pendingForDoc && draftDigest !== pendingForDoc.workingDigest
              ? `Replayed document content digest (${draftDigest}) diverged from preserved pending draft digest (${pendingForDoc.workingDigest}); refusing to drop uncommitted edits.`
              : `Replayed document content digest (${draftDigest}) did not match expected reconcileDigest (${expectedReconcileDigest}).`,
      });
    }
    const fatalParserCodes = new Set([
      'invalid_json',
      'non_object_record',
      'unclosed_fence',
      'max_bytes_exceeded',
      'max_records_exceeded',
    ]);
    const fatalReducerCodes = new Set([
      'invalid_base_revision',
      'invalid_expected_count',
      'conflicting_expected_count',
      'invalid_reconcile_digest',
      'reconcile_digest_mismatch',
      'empty_reconcile_noop',
      'duplicate_commit_op',
      'post_commit_mutation',
      'block_count_mismatch',
      'missing_commit_op',
      'invalid_block',
      'block_limit_exceeded',
      'invalid_insert_anchor',
      'missing_insert_anchor',
      'missing_append_target',
      'empty_append_delta',
      'unsupported_append_target',
      'append_text_truncated',
      'missing_block_target',
      'missing_remove_target',
      'missing_move_target',
      'invalid_move_anchor',
      'missing_move_anchor',
      'unknown_op',
    ]);
    const hasFatalParserError = snap.diagnostics.some((d) => fatalParserCodes.has(d.code));
    const hasOtherFatalReducerError = turnDiagnostics.some(
      (d) => d.code !== 'block_count_mismatch' && fatalReducerCodes.has(d.code),
    );
    const hasFatalErrors =
      draft.entities.length === 0 ||
      snap.truncated ||
      hasFatalReducerError ||
      countMismatch ||
      missingRequiredCommit ||
      reconcileDigestMismatch ||
      emptyReconcileNoop ||
      hasFatalParserError ||
      hasOtherFatalReducerError;

    if (hasFatalErrors) {
      // Preserve last valid committed revision intact; if a pending count-mismatch draft already
      // exists for this document, NEVER overwrite or discard its working doc, ops, digest, or count.
      status = 'invalid';
      lastActiveSnapshotByDoc.set(draft.documentId, snap);
      onlyCommitCountMismatch =
        !pendingForDoc &&
        countMismatch &&
        draft.entities.length > 0 &&
        !snap.truncated &&
        !hasFatalReducerError &&
        !missingRequiredCommit &&
        !reconcileDigestMismatch &&
        !emptyReconcileNoop &&
        !hasFatalParserError &&
        !hasOtherFatalReducerError &&
        turnDiagnostics.length > 0 &&
        turnDiagnostics.every((d) => d.code === 'block_count_mismatch');
      if (onlyCommitCountMismatch && expectedEntities !== null) {
        const preservedDraft = cloneDoc(draft, adapter.cloneMeta);
        const preservedOps = nonCommitOpsForTurn.slice();
        pendingCountMismatchByDoc.set(draft.documentId, {
          workingDoc: preservedDraft,
          workingDigest: draftDigest,
          expectedCount: expectedEntities,
          nonCommitOps: preservedOps,
        });
        working = preservedDraft;
        projectPendingForDoc(draft.documentId);
      } else if (pendingForDoc) {
        working = cloneDoc(pendingForDoc.workingDoc, adapter.cloneMeta);
        projectPendingForDoc(draft.documentId);
      } else {
        working = draft;
        projectPendingForDoc(draft.documentId);
      }
      continue;
    }

    // Active `live_stream` and un-rebound/unflagged `settling` snapshots remain provisional
    // (non-exportable) until rebound onto the committed branch leaf or persisted into history,
    // keeping rendered preview stable without unlocking export early or flickering across handoff.
    if (
      snap.source === 'live_stream' ||
      (snap.source === 'settling' && snap.reboundToCommittedLeaf !== true)
    ) {
      working = draft;
      status = 'commit_received';
      projectPendingForDoc(draft.documentId);
      lastActiveSnapshotByDoc.set(draft.documentId, snap);
      continue;
    }

    const prevCommitted = prevCommittedForDoc;
    const nextRevision = (prevCommitted ? prevCommitted.revision : 0) + 1;
    const committedDoc: StructuredDocumentModel<TMeta, TEntity> = {
      ...draft,
      revision: nextRevision,
    };
    committedByDoc.set(draft.documentId, committedDoc);
    pendingCountMismatchByDoc.delete(draft.documentId);
    if (!firstCommittedSnapshotByDoc.has(draft.documentId)) {
      firstCommittedSnapshotByDoc.set(draft.documentId, snap);
    }
    lastActiveSnapshotByDoc.set(draft.documentId, snap);
    activeDocId = draft.documentId;
    working = null;
    status = 'committed';
  }

  const finalCommitted = activeDocId ? committedByDoc.get(activeDocId) ?? null : null;
  const committedRecord: Record<string, StructuredDocumentModel<TMeta, TEntity>> = {};
  for (const [k, v] of committedByDoc.entries()) {
    committedRecord[k] = v;
  }

  return {
    state: {
      committed: finalCommitted,
      working,
      activeDocument: working ?? finalCommitted,
      committedByDocumentId: committedRecord,
      status,
      diagnostics: lastDiagnostics,
      hasConflict,
      conflictDetail,
      lastUpdatedEntityId,
      partialLinePreview,
      snapshotCount: deduped.length,
      canExportCommitted: status === 'committed' && !hasConflict && finalCommitted !== null,
      onlyCommitCountMismatch,
      hasPendingReconcileDraft,
      pendingReconcileDraft,
      commitExpectedCount,
      pendingReconcileDigest,
      pendingReconcileOps,
    },
    firstCommittedSnapshotByDoc,
    lastActiveSnapshotByDoc,
    lastMatchingSnapshot,
  };
}

export function reduceStructuredDocumentSnapshots<TMeta, TEntity extends StructuredDocumentEntity>(
  snapshots: readonly LiveArtifactSnapshot[],
  adapter: StructuredDocumentAdapter<TMeta, TEntity>,
): StructuredDocumentState<TMeta, TEntity> {
  return reduceStructuredDocumentSnapshotsInternal(snapshots, adapter).state;
}

/**
 * Single-pass O(N) authoritative reducer-backed scope key fencing per-document UI panel state
 * (e.g. theme overrides, carousel selection, transient copy state) across document/session switches
 * while remaining stable across incremental multi-turn revisions of the same document lineage.
 *
 * NOTE: Do NOT use this scope key alone as an async export cancellation token; async exports
 * must also bind `revision`, `theme`, and a monotonic export generation counter.
 */
export function computeStructuredDocumentScopeKey<TMeta, TEntity extends StructuredDocumentEntity>(
  hostView: { sessionId?: string | null; activeBranchLeafId?: string | null } | undefined,
  documentId: string | undefined,
  snapshots: readonly LiveArtifactSnapshot[],
  adapter: StructuredDocumentAdapter<TMeta, TEntity>,
): string {
  const { firstCommittedSnapshotByDoc, lastActiveSnapshotByDoc, lastMatchingSnapshot } =
    reduceStructuredDocumentSnapshotsInternal(snapshots, adapter);
  const targetId = documentId?.trim() || '';
  const genesis = targetId
    ? firstCommittedSnapshotByDoc.get(targetId) ??
      lastActiveSnapshotByDoc.get(targetId) ??
      lastMatchingSnapshot
    : lastMatchingSnapshot;
  const genesisSig = genesis ? `${genesis.id}#${hashStringFnv1a(genesis.rawContent)}` : '';
  return [hostView?.sessionId || '', documentId || '', genesisSig].join('::');
}
