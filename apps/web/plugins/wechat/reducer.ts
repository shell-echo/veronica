/**
 * Thin WeChat Article AST reducer adapter built on Veronica's generic Copy-on-Write
 * `reduceStructuredDocumentSnapshots` platform primitive.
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
  WECHAT_ARTICLE_LANGUAGE,
  WECHAT_LIMITS,
  cleanBlockId,
  cleanText,
  normalizeThemeId,
  parseWeChatBlock,
  type WeChatArticleAst,
  type WeChatBlock,
  type WeChatThemeId,
} from './articleSchema.ts';
import { safeTruncateText, toWellFormedUnicode } from './svgTextLayout.ts';

export type WeChatReducerDiagnostic = StructuredDocumentDiagnostic;
export type WeChatArticleStatus = StructuredDocumentStatus;

export interface WeChatArticleState {
  committed: WeChatArticleAst | null;
  working: WeChatArticleAst | null;
  /** The AST that should be rendered right now (`working` while streaming/valid, falling back to `committed`). */
  activeAst: WeChatArticleAst | null;
  status: WeChatArticleStatus;
  diagnostics: readonly WeChatReducerDiagnostic[];
  hasConflict: boolean;
  conflictDetail: string | null;
  lastUpdatedBlockId: string | null;
  partialLinePreview: string;
  snapshotCount: number;
}

interface WeChatDocMeta {
  theme: WeChatThemeId;
  title: string;
  author: string;
  digest: string;
  issueLabel?: string;
}

const WECHAT_DOCUMENT_ADAPTER: StructuredDocumentAdapter<WeChatDocMeta, WeChatBlock> = {
  language: WECHAT_ARTICLE_LANGUAGE,
  maxEntities: WECHAT_LIMITS.maxBlocks,
  requireCommitOp: true,
  resolveDocumentId(beginRecord, fallbackId) {
    return cleanBlockId(beginRecord.articleId, fallbackId);
  },
  createInitialMeta(beginRecord) {
    return {
      theme: normalizeThemeId(beginRecord?.theme),
      title: '',
      author: '',
      digest: '',
    };
  },
  cloneMeta(meta) {
    return { ...meta };
  },
  applyBeginToMeta(meta, beginRecord) {
    if (beginRecord.theme === undefined) return meta;
    return { ...meta, theme: normalizeThemeId(beginRecord.theme) };
  },
  applyMetaRecord(meta, rec) {
    const next: WeChatDocMeta = { ...meta };
    if (rec.title !== undefined) next.title = cleanText(rec.title, 120);
    if (rec.author !== undefined) next.author = cleanText(rec.author, 60);
    if (rec.digest !== undefined) next.digest = cleanText(rec.digest, 240);
    if (rec.issueLabel !== undefined) next.issueLabel = cleanText(rec.issueLabel, 40) || undefined;
    if (rec.theme !== undefined) next.theme = normalizeThemeId(rec.theme);
    return next;
  },
  parseEntity(record, fallbackId) {
    return parseWeChatBlock(record, fallbackId);
  },
  appendTextToEntity(entity, delta) {
    const safeDelta = toWellFormedUnicode(delta);
    if (entity.type === 'paragraph') {
      return { ...entity, text: safeTruncateText(entity.text + safeDelta, 3000) };
    }
    if (entity.type === 'callout') {
      return { ...entity, body: safeTruncateText(entity.body + safeDelta, 1500) };
    }
    if (entity.type === 'expand_drawer') {
      return { ...entity, expandedBody: safeTruncateText(entity.expandedBody + safeDelta, 1500) };
    }
    return null;
  },
};

function toWeChatAst(
  doc: StructuredDocumentModel<WeChatDocMeta, WeChatBlock> | null,
): WeChatArticleAst | null {
  if (!doc) return null;
  return {
    articleId: doc.documentId,
    revision: doc.revision,
    theme: doc.meta.theme,
    meta: {
      title: doc.meta.title,
      author: doc.meta.author,
      digest: doc.meta.digest,
      ...(doc.meta.issueLabel ? { issueLabel: doc.meta.issueLabel } : {}),
    },
    blocks: doc.entities,
  };
}

export function reduceWeChatSnapshots(
  snapshots: readonly LiveArtifactSnapshot[],
): WeChatArticleState {
  const reduced = reduceStructuredDocumentSnapshots(snapshots, WECHAT_DOCUMENT_ADAPTER);
  const committed = toWeChatAst(reduced.committed);
  const working = toWeChatAst(reduced.working);
  return {
    committed,
    working,
    activeAst: working ?? committed,
    status: reduced.status,
    diagnostics: reduced.diagnostics,
    hasConflict: reduced.hasConflict,
    conflictDetail: reduced.conflictDetail,
    lastUpdatedBlockId: reduced.lastUpdatedEntityId,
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

function resolveActiveArticleGenesisSnapshot(
  snapshots: readonly LiveArtifactSnapshot[],
  articleId: string | undefined,
): LiveArtifactSnapshot | null {
  const matching = snapshots.filter((s) => s.language === WECHAT_ARTICLE_LANGUAGE);
  if (matching.length === 0) return null;
  const targetId = articleId?.trim() || '';

  // Determine the genesis snapshot directly via the authoritative reducer so lineage
  // identification is 100% identical to `reduceStructuredDocumentSnapshots`:
  // the exact snapshot that first commits `targetId` owns the lineage. Preceding invalid or
  // uncommitted turns (missing commit, invalid baseRevision, etc.) can never hijack the
  // genesis anchor, and once committed, subsequent revisions (explicit or omitted
  // `baseRevision`) and stale `baseRevision: 0` conflicts never displace it.
  if (targetId) {
    for (let i = 0; i < matching.length; i += 1) {
      const reduced = reduceStructuredDocumentSnapshots(
        matching.slice(0, i + 1),
        WECHAT_DOCUMENT_ADAPTER,
      );
      if (Object.prototype.hasOwnProperty.call(reduced.committedByDocumentId, targetId)) {
        return matching[i];
      }
    }
    for (let i = matching.length - 1; i >= 0; i -= 1) {
      const reduced = reduceStructuredDocumentSnapshots(
        matching.slice(0, i + 1),
        WECHAT_DOCUMENT_ADAPTER,
      );
      if ((reduced.working ?? reduced.committed)?.documentId === targetId) {
        return matching[i];
      }
    }
  }

  return matching[matching.length - 1];
}

/**
 * Computes a stable UI scope key for resetting per-article state (`themeOverride` / `copiedMode`)
 * when switching articles or branches while preserving UI state across incremental revisions of
 * the same article lineage (including omitted `baseRevision`, stale `baseRevision: 0` conflicts,
 * and Workspace history rebuilds that advance `activeBranchLeafId`), both with a Workspace host
 * and in standalone/no-host multi-article histories.
 */
export function computeWeChatArticleScopeKey(
  hostView: { sessionId?: string | null; activeBranchLeafId?: string | null } | undefined,
  articleId: string | undefined,
  snapshots: readonly LiveArtifactSnapshot[],
): string {
  const genesis = resolveActiveArticleGenesisSnapshot(snapshots, articleId);
  // Deliberately exclude mutable `branchLeafId` (which WorkspaceClient rewrites on every turn
  // when rebuilding history snapshots) and hash the full genesis `rawContent` so articles that
  // share identical opening lines but differ in later blocks stay strictly isolated.
  const genesisSig = genesis ? `${genesis.id}#${hashStringFnv1a(genesis.rawContent)}` : '';
  return [
    hostView?.sessionId || '',
    articleId || '',
    genesisSig,
  ].join('::');
}
