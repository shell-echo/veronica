/**
 * Thin Xiaohongshu Interactive Note AST reducer adapter built on Veronica's generic
 * Copy-on-Write `reduceStructuredDocumentSnapshots` platform primitive (CAP-04).
 */

import type { LiveArtifactSnapshot } from '../../lib/workspace/liveArtifacts.ts';
import {
  reduceStructuredDocumentSnapshots,
  type StructuredDocumentAdapter,
  type StructuredDocumentDiagnostic,
  type StructuredDocumentModel,
  type StructuredDocumentStatus,
} from '../../lib/workspace/structuredDocumentReducer.ts';
import {
  XIAOHONGSHU_LIMITS,
  XIAOHONGSHU_NOTE_LANGUAGE,
  cleanCardId,
  cleanNoteText,
  normalizeHashtags,
  normalizeXiaohongshuThemeId,
  parseXiaohongshuCard,
  safeTruncateText,
  toWellFormedUnicode,
  type XiaohongshuCard,
  type XiaohongshuNoteAst,
  type XiaohongshuThemeId,
} from './noteSchema.ts';

export type XiaohongshuReducerDiagnostic = StructuredDocumentDiagnostic;
export type XiaohongshuNoteStatus = StructuredDocumentStatus;

export interface XiaohongshuNoteState {
  committed: XiaohongshuNoteAst | null;
  working: XiaohongshuNoteAst | null;
  /** Active view model (`working` while streaming/valid draft, falling back to `committed`). */
  activeAst: XiaohongshuNoteAst | null;
  status: XiaohongshuNoteStatus;
  diagnostics: readonly XiaohongshuReducerDiagnostic[];
  hasConflict: boolean;
  conflictDetail: string | null;
  lastUpdatedCardId: string | null;
  partialLinePreview: string;
  snapshotCount: number;
}

interface XiaohongshuDocMeta {
  theme: XiaohongshuThemeId;
  title: string;
  body: string;
  hashtags: string[];
  author: string;
  location?: string;
  publishDate?: string;
  likesLabel?: string;
  collectsLabel?: string;
  commentsLabel?: string;
}

const XIAOHONGSHU_DOCUMENT_ADAPTER: StructuredDocumentAdapter<XiaohongshuDocMeta, XiaohongshuCard> = {
  language: XIAOHONGSHU_NOTE_LANGUAGE,
  maxEntities: XIAOHONGSHU_LIMITS.maxCards,
  requireCommitOp: true,
  resolveDocumentId(beginRecord, fallbackId) {
    return cleanCardId(beginRecord.noteId ?? beginRecord.documentId, fallbackId);
  },
  createInitialMeta(beginRecord) {
    return {
      theme: normalizeXiaohongshuThemeId(beginRecord?.theme),
      title: '',
      body: '',
      hashtags: [],
      author: '',
    };
  },
  cloneMeta(meta) {
    return {
      ...meta,
      hashtags: meta.hashtags.slice(),
    };
  },
  applyBeginToMeta(meta, beginRecord) {
    if (beginRecord.theme === undefined) return meta;
    return { ...meta, theme: normalizeXiaohongshuThemeId(beginRecord.theme) };
  },
  applyMetaRecord(meta, rec) {
    const next: XiaohongshuDocMeta = {
      ...meta,
      hashtags: meta.hashtags.slice(),
    };
    // Preserve above-limit lengths (bounded safely against DoS) so validator.ts surfaces exact compliance errors
    if (rec.title !== undefined) next.title = cleanNoteText(rec.title, 120);
    if (rec.body !== undefined || rec.caption !== undefined) {
      next.body = cleanNoteText(rec.body ?? rec.caption, 4000);
    }
    if (rec.hashtags !== undefined || rec.tags !== undefined) {
      next.hashtags = normalizeHashtags(rec.hashtags ?? rec.tags);
    }
    if (rec.author !== undefined) next.author = cleanNoteText(rec.author, 60);
    if (rec.location !== undefined) next.location = cleanNoteText(rec.location, 48) || undefined;
    if (rec.publishDate !== undefined) next.publishDate = cleanNoteText(rec.publishDate, 40) || undefined;
    if (rec.likesLabel !== undefined) next.likesLabel = cleanNoteText(rec.likesLabel, 16) || undefined;
    if (rec.collectsLabel !== undefined) next.collectsLabel = cleanNoteText(rec.collectsLabel, 16) || undefined;
    if (rec.commentsLabel !== undefined) next.commentsLabel = cleanNoteText(rec.commentsLabel, 16) || undefined;
    if (rec.theme !== undefined) next.theme = normalizeXiaohongshuThemeId(rec.theme);
    return next;
  },
  parseEntity(record, fallbackId) {
    return parseXiaohongshuCard(record, fallbackId);
  },
  appendTextToEntity(entity, delta) {
    const safeDelta = toWellFormedUnicode(delta);
    if (entity.type === 'cover_poster') {
      return {
        ...entity,
        subtitle: safeTruncateText((entity.subtitle ?? '') + safeDelta, 200),
      };
    }
    if (entity.type === 'quote_card') {
      return {
        ...entity,
        quote: safeTruncateText(entity.quote + safeDelta, 320),
      };
    }
    return null;
  },
};

function toXiaohongshuAst(
  doc: StructuredDocumentModel<XiaohongshuDocMeta, XiaohongshuCard> | null,
): XiaohongshuNoteAst | null {
  if (!doc) return null;
  return {
    noteId: doc.documentId,
    revision: doc.revision,
    theme: doc.meta.theme,
    meta: {
      title: doc.meta.title,
      body: doc.meta.body,
      hashtags: doc.meta.hashtags.slice(),
      author: doc.meta.author,
      ...(doc.meta.location ? { location: doc.meta.location } : {}),
      ...(doc.meta.publishDate ? { publishDate: doc.meta.publishDate } : {}),
      ...(doc.meta.likesLabel ? { likesLabel: doc.meta.likesLabel } : {}),
      ...(doc.meta.collectsLabel ? { collectsLabel: doc.meta.collectsLabel } : {}),
      ...(doc.meta.commentsLabel ? { commentsLabel: doc.meta.commentsLabel } : {}),
    },
    cards: doc.entities,
  };
}

export function reduceXiaohongshuSnapshots(
  snapshots: readonly LiveArtifactSnapshot[],
): XiaohongshuNoteState {
  const reduced = reduceStructuredDocumentSnapshots(snapshots, XIAOHONGSHU_DOCUMENT_ADAPTER);
  const committed = toXiaohongshuAst(reduced.committed);
  const working = toXiaohongshuAst(reduced.working);
  return {
    committed,
    working,
    activeAst: working ?? committed,
    status: reduced.status,
    diagnostics: reduced.diagnostics,
    hasConflict: reduced.hasConflict,
    conflictDetail: reduced.conflictDetail,
    lastUpdatedCardId: reduced.lastUpdatedEntityId,
    partialLinePreview: reduced.partialLinePreview,
    snapshotCount: reduced.snapshotCount,
  };
}

function hashStringFnv1a(input: string): string {
  let hash = 0x811c9dc5;
  for (let i = 0; i < input.length; i += 1) {
    hash ^= input.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193);
  }
  return (hash >>> 0).toString(36);
}

function resolveActiveNoteGenesisSnapshot(
  snapshots: readonly LiveArtifactSnapshot[],
  noteId: string | undefined,
): LiveArtifactSnapshot | null {
  const matching = snapshots.filter((s) => s.language === XIAOHONGSHU_NOTE_LANGUAGE);
  if (matching.length === 0) return null;
  const targetId = noteId?.trim() || '';

  if (targetId) {
    for (let i = 0; i < matching.length; i += 1) {
      const reduced = reduceStructuredDocumentSnapshots(
        matching.slice(0, i + 1),
        XIAOHONGSHU_DOCUMENT_ADAPTER,
      );
      if (Object.prototype.hasOwnProperty.call(reduced.committedByDocumentId, targetId)) {
        return matching[i];
      }
    }
    for (let i = matching.length - 1; i >= 0; i -= 1) {
      const reduced = reduceStructuredDocumentSnapshots(
        matching.slice(0, i + 1),
        XIAOHONGSHU_DOCUMENT_ADAPTER,
      );
      if ((reduced.working ?? reduced.committed)?.documentId === targetId) {
        return matching[i];
      }
    }
  }

  return matching[matching.length - 1];
}

/**
 * Authoritative reducer-backed scope key fencing per-note UI state (`themeOverride`,
 * active carousel slide, handoff modal state) across note or session switches while
 * preserving UI state across incremental multi-turn revisions of the same note lineage.
 */
export function computeXiaohongshuNoteScopeKey(
  hostView: { sessionId?: string | null; activeBranchLeafId?: string | null } | undefined,
  noteId: string | undefined,
  snapshots: readonly LiveArtifactSnapshot[],
): string {
  const genesis = resolveActiveNoteGenesisSnapshot(snapshots, noteId);
  const genesisSig = genesis ? `${genesis.id}#${hashStringFnv1a(genesis.rawContent)}` : '';
  return [hostView?.sessionId || '', noteId || '', genesisSig].join('::');
}
