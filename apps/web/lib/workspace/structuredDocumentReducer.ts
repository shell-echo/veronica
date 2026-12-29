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
  appendTextToEntity?: (entity: TEntity, delta: string, record: Record<string, unknown>) => TEntity | null;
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

export function reduceStructuredDocumentSnapshots<TMeta, TEntity extends StructuredDocumentEntity>(
  snapshots: readonly LiveArtifactSnapshot[],
  adapter: StructuredDocumentAdapter<TMeta, TEntity>,
): StructuredDocumentState<TMeta, TEntity> {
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

  if (deduped.length === 0) {
    return {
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
    };
  }

  const committedByDoc = new Map<string, StructuredDocumentModel<TMeta, TEntity>>();
  let activeDocId: string | null = null;
  let working: StructuredDocumentModel<TMeta, TEntity> | null = null;
  let status: StructuredDocumentStatus = 'idle';
  let lastDiagnostics: StructuredDocumentDiagnostic[] = [];
  let hasConflict = false;
  let conflictDetail: string | null = null;
  let lastUpdatedEntityId: string | null = null;
  let partialLinePreview = '';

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
    let sawCommitOp = false;
    let mutated = false;
    let entitySeq = draft.entities.length;

    const entitiesMut: TEntity[] = draft.entities.slice();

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
        continue;
      }

      if (op === 'meta') {
        draft = { ...draft, meta: adapter.applyMetaRecord(draft.meta, rec) };
        mutated = true;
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
        entitySeq += 1;
        const parsed = adapter.parseEntity(rec, `blk_${entitySeq}`);
        if (!parsed) {
          turnDiagnostics.push({
            code: 'invalid_block',
            message: `Skipped invalid insert entity (type=${formatSafeDiagnosticValue(rec.type ?? 'unknown')}).`,
          });
          continue;
        }
        const existingIdx = entitiesMut.findIndex((e) => e.id === parsed.id);
        if (existingIdx >= 0) {
          entitiesMut[existingIdx] = parsed;
        } else if (typeof rec.afterId === 'string') {
          const afterIdx = entitiesMut.findIndex((e) => e.id === rec.afterId);
          if (afterIdx >= 0) entitiesMut.splice(afterIdx + 1, 0, parsed);
          else entitiesMut.push(parsed);
        } else if (typeof rec.beforeId === 'string') {
          const beforeIdx = entitiesMut.findIndex((e) => e.id === rec.beforeId);
          if (beforeIdx >= 0) entitiesMut.splice(beforeIdx, 0, parsed);
          else entitiesMut.push(parsed);
        } else {
          entitiesMut.push(parsed);
        }
        lastUpdatedEntityId = parsed.id;
        mutated = true;
        continue;
      }

      if (op === 'appendText') {
        const targetId = typeof rec.id === 'string' ? rec.id.trim() : '';
        const delta = typeof rec.delta === 'string' ? rec.delta.replace(/\u0000/g, '') : '';
        const idx = entitiesMut.findIndex((e) => e.id === targetId);
        if (idx >= 0 && delta && adapter.appendTextToEntity) {
          const updated = adapter.appendTextToEntity(entitiesMut[idx], delta, rec);
          if (updated) {
            entitiesMut[idx] = updated;
            lastUpdatedEntityId = updated.id;
            mutated = true;
          }
        }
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
        continue;
      }

      if (op === 'remove') {
        const targetId = typeof rec.id === 'string' ? rec.id.trim() : '';
        const idx = entitiesMut.findIndex((e) => e.id === targetId);
        if (idx >= 0) {
          entitiesMut.splice(idx, 1);
          mutated = true;
        }
        continue;
      }

      if (op === 'move') {
        const targetId = typeof rec.id === 'string' ? rec.id.trim() : '';
        const idx = entitiesMut.findIndex((e) => e.id === targetId);
        if (idx >= 0) {
          const [moved] = entitiesMut.splice(idx, 1);
          if (typeof rec.afterId === 'string') {
            const afterIdx = entitiesMut.findIndex((e) => e.id === rec.afterId);
            if (afterIdx >= 0) entitiesMut.splice(afterIdx + 1, 0, moved);
            else entitiesMut.push(moved);
          } else if (typeof rec.beforeId === 'string') {
            const beforeIdx = entitiesMut.findIndex((e) => e.id === rec.beforeId);
            if (beforeIdx >= 0) entitiesMut.splice(beforeIdx, 0, moved);
            else entitiesMut.unshift(moved);
          } else {
            entitiesMut.push(moved);
          }
          lastUpdatedEntityId = moved.id;
          mutated = true;
        }
        continue;
      }

      if (op === 'commit') {
        sawCommitOp = true;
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

      if (op) {
        turnDiagnostics.push({
          code: 'unknown_op',
          message: `Ignored unsupported op "${op}".`,
        });
      }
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
      working = null;
      status = 'conflict';
      continue;
    }

    hasConflict = false;
    conflictDetail = null;

    if (snap.state === 'streaming' || snap.state === 'commit_received') {
      working = draft;
      status = snap.state === 'commit_received' ? 'commit_received' : 'streaming';
      continue;
    }

    if (snap.state === 'interrupted') {
      working = mutated ? draft : working;
      status = 'interrupted';
      continue;
    }

    if (snap.state === 'invalid') {
      working = mutated ? draft : working;
      status = 'invalid';
      continue;
    }

    // snap.state === 'closed': fence closure is NOT sufficient to advance official revision!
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
      'duplicate_commit_op',
      'post_commit_mutation',
      'block_count_mismatch',
      'missing_commit_op',
      'invalid_block',
      'block_limit_exceeded',
    ]);
    const hasFatalErrors =
      draft.entities.length === 0 ||
      snap.truncated ||
      hasFatalReducerError ||
      countMismatch ||
      missingRequiredCommit ||
      snap.diagnostics.some((d) => fatalParserCodes.has(d.code)) ||
      turnDiagnostics.some((d) => fatalReducerCodes.has(d.code));

    if (hasFatalErrors) {
      // Preserve last valid committed revision intact; surface draft as invalid working view
      working = draft;
      status = 'invalid';
      continue;
    }

    const prevCommitted = committedByDoc.get(draft.documentId) ?? null;
    const nextRevision = (prevCommitted ? prevCommitted.revision : 0) + 1;
    const committedDoc: StructuredDocumentModel<TMeta, TEntity> = {
      ...draft,
      revision: nextRevision,
    };
    committedByDoc.set(draft.documentId, committedDoc);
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
  };
}
