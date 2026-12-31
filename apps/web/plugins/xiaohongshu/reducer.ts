/**
 * Thin Xiaohongshu Interactive Note AST reducer adapter built on Veronica's generic
 * Copy-on-Write `reduceStructuredDocumentSnapshots` platform primitive (CAP-04).
 */

import type { LiveArtifactSnapshot } from '../../lib/workspace/liveArtifacts.ts';
import type {
  StructuredDeliveryEvaluation,
  StructuredDeliveryLocale,
} from '../../lib/workspace/deliveryAutoRepair.ts';
import type { StudioPluginDeliveryView } from '../../lib/workspace/studioPluginHost.ts';
import {
  computeStructuredDocumentScopeKey,
  reduceStructuredDocumentSnapshots,
  type StructuredDocumentAdapter,
  type StructuredDocumentDiagnostic,
  type StructuredDocumentModel,
  type StructuredDocumentStatus,
} from '../../lib/workspace/structuredDocumentReducer.ts';
import type { StudioLocale } from '../registry.ts';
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
import { renderAllXiaohongshuSlideSvgs } from './svgCardExporter.ts';
import { validateXiaohongshuNote } from './validator.ts';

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
  canExportCommitted: boolean;
  onlyCommitCountMismatch: boolean;
  hasPendingReconcileDraft: boolean;
  pendingReconcileDraft: XiaohongshuNoteAst | null;
  commitExpectedCount: number | null;
  pendingReconcileDigest: string | null;
  pendingReconcileOps: readonly Record<string, unknown>[];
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
  appendTextToEntity(entity, delta, _record, ctx) {
    const safeDelta = toWellFormedUnicode(delta);
    if (entity.type === 'cover_poster') {
      const combined = (entity.subtitle ?? '') + safeDelta;
      const maxLen = XIAOHONGSHU_LIMITS.maxCoverSubtitleChars;
      const nextSub = safeTruncateText(combined, maxLen);
      if (nextSub !== combined) {
        ctx?.reportDiagnostic(
          'append_text_truncated',
          `Cover card "${entity.id}" reached ${maxLen}-char subtitle ceiling during appendText.`,
        );
      }
      return {
        ...entity,
        subtitle: nextSub,
      };
    }
    if (entity.type === 'quote_card') {
      const combined = entity.quote + safeDelta;
      const maxLen = XIAOHONGSHU_LIMITS.maxQuoteChars;
      const nextQuote = safeTruncateText(combined, maxLen);
      if (nextQuote !== combined) {
        ctx?.reportDiagnostic(
          'append_text_truncated',
          `Quote card "${entity.id}" reached ${maxLen}-char ceiling during appendText.`,
        );
      }
      return {
        ...entity,
        quote: nextQuote,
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
  const pendingReconcileDraft = toXiaohongshuAst(reduced.pendingReconcileDraft);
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
    canExportCommitted: reduced.canExportCommitted,
    onlyCommitCountMismatch: reduced.onlyCommitCountMismatch,
    hasPendingReconcileDraft: reduced.hasPendingReconcileDraft,
    pendingReconcileDraft,
    commitExpectedCount: reduced.commitExpectedCount,
    pendingReconcileDigest: reduced.pendingReconcileDigest,
    pendingReconcileOps: reduced.pendingReconcileOps,
  };
}

/** Maximum serialized ops length embedded into a single lossless reconciliation prompt. */
const MAX_XIAOHONGSHU_RECONCILE_PROMPT_OPS_CHARS = 64_000;

export type XiaohongshuReconcilePromptResult =
  | { ok: true; prompt: string }
  | { ok: false; reason: 'unavailable' | 'exceeds_limit' };

/**
 * Build a lossless, digest-verified reconciliation prompt with explicit failure reason so UI
 * callers never confuse an unavailable pending draft with single-prompt capacity overflow.
 */
export function buildXiaohongshuReconcileCommitPromptResult(
  state: Pick<
    XiaohongshuNoteState,
    'committed' | 'working' | 'commitExpectedCount' | 'pendingReconcileDigest' | 'pendingReconcileOps'
  > & { pendingReconcileDraft?: XiaohongshuNoteAst | null },
  locale: StudioLocale,
): XiaohongshuReconcilePromptResult {
  const draft = state.pendingReconcileDraft ?? state.working;
  if (!draft || draft.cards.length === 0 || state.pendingReconcileOps.length === 0) {
    return { ok: false, reason: 'unavailable' };
  }
  const zh = locale === 'zh-CN';
  const actualCount = draft.cards.length;
  const declaredCount = state.commitExpectedCount;
  const baseRevision = state.committed ? state.committed.revision : 0;
  const commitObj: Record<string, unknown> = {
    op: 'commit',
    expectedBlocks: actualCount,
    ...(state.pendingReconcileDigest ? { reconcileDigest: state.pendingReconcileDigest } : {}),
  };
  const commitLine = JSON.stringify(commitObj);
  const preservedLines = state.pendingReconcileOps.map((rec) => JSON.stringify(rec)).join('\n');
  if (preservedLines.length > MAX_XIAOHONGSHU_RECONCILE_PROMPT_OPS_CHARS) {
    return { ok: false, reason: 'exceeds_limit' };
  }
  const replayFence = `\n\`\`\`xiaohongshu-note\n${preservedLines}\n${commitLine}\n\`\`\``;

  if (!state.committed) {
    return {
      ok: true,
      prompt: zh
        ? `上一轮生成的小红书笔记（noteId="${draft.noteId}"，theme="${draft.theme}"）实际包含 ${actualCount} 张合法卡片，但 commit 声明了 ${declaredCount ?? '不一致的'} 张，导致未能完成提交。请不要改写、删减或重排任何内容，直接逐字原样输出下方完整 xiaohongshu-note 代码块（从 baseRevision=0 完整重放，确保末行精确保留 ${commitLine} 并正确闭合围栏）：${replayFence}`
        : `The previous Xiaohongshu note turn (noteId="${draft.noteId}", theme="${draft.theme}") produced ${actualCount} valid cards but declared ${declaredCount ?? 'a mismatched count'} in commit. Do not modify, omit, or reorder any field—replay the exact fenced xiaohongshu-note block below verbatim from baseRevision=0, ending with ${commitLine} and closing the fence:${replayFence}`,
    };
  }

  return {
    ok: true,
    prompt: zh
      ? `上一轮基于 noteId="${state.committed.noteId}"（baseRevision=${baseRevision}）的增量修改实际得到 ${actualCount} 张卡片，但 commit 声明了 ${declaredCount ?? '不一致的'} 张，导致未能提交。请不要改写任何字段或退回旧版本，直接逐字原样输出下方完整 xiaohongshu-note 代码块（确保末行精确保留 ${commitLine} 并正确闭合围栏）：${replayFence}`
      : `The previous incremental edit on noteId="${state.committed.noteId}" (baseRevision=${baseRevision}) resulted in ${actualCount} cards while commit declared ${declaredCount ?? 'a mismatched count'}. Do not alter any field or revert prior edits—replay the exact fenced xiaohongshu-note block below verbatim onto baseRevision=${baseRevision}, ending with ${commitLine} and closing the fence:${replayFence}`,
  };
}

/**
 * Build a lossless, digest-verified reconciliation prompt when a closed turn failed commit
 * solely due to `block_count_mismatch`. Never slices JSONL mid-line: returns `null` if the
 * preserved operations are unavailable or cannot fit completely within the single-prompt ceiling.
 */
export function buildXiaohongshuReconcileCommitPrompt(
  state: Pick<
    XiaohongshuNoteState,
    'committed' | 'working' | 'commitExpectedCount' | 'pendingReconcileDigest' | 'pendingReconcileOps'
  > & { pendingReconcileDraft?: XiaohongshuNoteAst | null },
  locale: StudioLocale,
): string | null {
  const result = buildXiaohongshuReconcileCommitPromptResult(state, locale);
  return result.ok ? result.prompt : null;
}

/**
 * Post-generation Xiaohongshu delivery quality gate for CAP-04 bounded auto-repair.
 *
 * Checks count-mismatch reconciliation, invalid/uncommitted drafts, and all Xiaohongshu hard
 * platform constraints (title <= 20 chars, body <= 1,000 chars, 1–18 cards, <= 10 clean hashtags,
 * zero banned HTML/script, and strict static SVG policy).
 */
export function evaluateXiaohongshuDelivery(
  snapshots: readonly LiveArtifactSnapshot[],
  locale: StructuredDeliveryLocale,
): StructuredDeliveryEvaluation | null {
  const state = reduceXiaohongshuSnapshots(snapshots);
  if (state.snapshotCount === 0 || state.status === 'idle') {
    return null;
  }

  const zh = locale === 'zh-CN';
  const diagCodes = Array.from(new Set(state.diagnostics.map((d) => d.code))).sort();

  // 1. Pending count-mismatch reconciliation
  if (state.onlyCommitCountMismatch || state.hasPendingReconcileDraft) {
    const rec = buildXiaohongshuReconcileCommitPromptResult(state, locale);
    const draft = state.pendingReconcileDraft ?? state.working;
    const actualCount = draft?.cards.length ?? 0;
    const declaredCount = state.commitExpectedCount;
    const reasonCode = state.onlyCommitCountMismatch ? 'block_count_mismatch' : 'reconcile_replay_failed';

    if (!rec.ok) {
      return {
        status: 'unrepairable',
        language: XIAOHONGSHU_NOTE_LANGUAGE,
        reasonCode: rec.reason === 'exceeds_limit' ? 'reconcile_exceeds_limit' : 'reconcile_unavailable',
        summary: zh
          ? '待校准笔记草稿体积超出单次自动重放上限，请精简卡片后重试。'
          : 'Pending reconciliation note draft exceeds single-prompt replay limit.',
        diagnosticFingerprint: `xiaohongshu-note:${rec.reason}:${draft?.noteId ?? 'none'}:${state.pendingReconcileDigest ?? 'none'}`,
      };
    }

    return {
      status: 'repairable',
      language: XIAOHONGSHU_NOTE_LANGUAGE,
      reasonCode,
      summary: zh
        ? reasonCode === 'block_count_mismatch'
          ? `卡片计数偏差（声明 ${declaredCount ?? '?'} / 实际 ${actualCount}），自动校准提交`
          : `待校准笔记重放未通过（声明 ${declaredCount ?? '?'} / 实际 ${actualCount}），需原样校准提交`
        : reasonCode === 'block_count_mismatch'
          ? `Card count mismatch (declared ${declaredCount ?? '?'} / parsed ${actualCount}); reconciling commit`
          : `Pending reconciliation replay failed (declared ${declaredCount ?? '?'} / parsed ${actualCount})`,
      repairPrompt: rec.prompt,
      // Canonical pending-reconcile fingerprint independent of `block_count_mismatch` vs
      // `reconcile_replay_failed` so an identical failed replay triggers `repeated_diagnostic`.
      diagnosticFingerprint: [
        XIAOHONGSHU_NOTE_LANGUAGE,
        'pending_reconcile',
        draft?.noteId ?? 'none',
        state.pendingReconcileDigest ?? 'nodigest',
        `exp=${declaredCount ?? 'none'}`,
        `act=${actualCount}`,
      ].join(':'),
    };
  }

  // 2. Revision conflict or uncommitted / invalid / interrupted draft
  if (!state.canExportCommitted || !state.committed) {
    const docId = state.committed?.noteId ?? state.working?.noteId ?? 'xhs_1';
    const baseRev = state.committed ? state.committed.revision : 0;

    if (state.status === 'conflict' || state.hasConflict) {
      const detail = state.conflictDetail?.trim() || 'baseRevision conflict';
      return {
        status: 'repairable',
        language: XIAOHONGSHU_NOTE_LANGUAGE,
        reasonCode: 'revision_conflict',
        summary: zh ? '笔记版本冲突，按最新基线重新提交' : 'Revision conflict; replaying onto latest baseRevision',
        repairPrompt: zh
          ? `上一轮小红书笔记修改出现版本冲突（${detail}）。请基于当前权威版本 noteId="${docId}" 与 baseRevision=${baseRev} 重新输出一个 \`\`\`xiaohongshu-note 增量操作流，最后直接以 {"op":"commit"}（省略 expectedBlocks）并闭合 \`\`\` 围栏提交。`
          : `The previous Xiaohongshu note edit hit a revision conflict (${detail}). Please re-emit a \`\`\`xiaohongshu-note JSONL patch on authoritative noteId="${docId}" and baseRevision=${baseRev}, finishing with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`,
        diagnosticFingerprint: [
          XIAOHONGSHU_NOTE_LANGUAGE,
          'revision_conflict',
          docId,
          `base=${baseRev}`,
          detail,
        ].join(':'),
      };
    }

    const diagSummaryLines = state.diagnostics
      .slice(0, 6)
      .map((d) => `- [${d.code}] ${d.message}`);
    const diagText =
      diagSummaryLines.length > 0
        ? diagSummaryLines.join('\n')
        : zh
          ? `- [${state.status}] 围栏未闭合或缺少有效 commit 操作。`
          : `- [${state.status}] Fence was unclosed or missing a valid commit operation.`;

    const repairPrompt = state.committed
      ? zh
        ? `上一轮小红书笔记增量修改未能通过格式校验，诊断如下：\n${diagText}\n请基于 noteId="${state.committed.noteId}" 与 baseRevision=${state.committed.revision} 输出一个严格合法的 \`\`\`xiaohongshu-note JSONL 增量操作流（每行单个合法 JSON 对象，禁止裸 HTML/脚本），末行直接输出 {"op":"commit"}（不要输出 expectedBlocks）并正确闭合 \`\`\` 围栏。`
        : `The previous Xiaohongshu note incremental edit failed structural validation:\n${diagText}\nPlease emit a strictly valid \`\`\`xiaohongshu-note JSONL patch on noteId="${state.committed.noteId}" with baseRevision=${state.committed.revision}, finishing with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`
      : zh
        ? `上一轮生成的小红书笔记草稿未能完成提交，诊断如下：\n${diagText}\n请基于 noteId="${docId}" 与 baseRevision=0 重新输出一个完整且严格合法的 \`\`\`xiaohongshu-note JSONL 操作流（标题 <=20 字、正文 <=1000 字、4–8 张合法卡片、<=10 个话题标签），末行直接输出 {"op":"commit"}（不要输出 expectedBlocks）并正确闭合 \`\`\` 围栏。`
        : `The previous Xiaohongshu note draft failed to commit:\n${diagText}\nPlease emit a complete, strictly valid \`\`\`xiaohongshu-note JSONL stream using noteId="${docId}" and baseRevision=0 (title <=20 chars, body <=1000 chars, 4–8 cards, <=10 hashtags), finishing with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`;

    return {
      status: 'repairable',
      language: XIAOHONGSHU_NOTE_LANGUAGE,
      reasonCode: 'invalid_draft',
      summary: zh ? '笔记草稿未完整提交，自动修复 JSONL 结构' : 'Incomplete/invalid note draft; repairing JSONL structure',
      repairPrompt,
      diagnosticFingerprint: [
        XIAOHONGSHU_NOTE_LANGUAGE,
        'invalid_draft',
        docId,
        `status=${state.status}`,
        `rev=${baseRev}`,
        `cards=${state.working?.cards.length ?? 0}`,
        `diag=${diagCodes.join(',')}`,
      ].join(':'),
    };
  }

  // 3. Committed AST exists: validate hard Xiaohongshu spec limits & static SVG policy
  const ast = state.committed;
  const slideSvgs = renderAllXiaohongshuSlideSvgs(ast);
  const report = validateXiaohongshuNote(ast, { slideSvgs, requireTitle: true });
  const blockingIssues = report.issues.filter((i) => i.severity === 'error');

  if (blockingIssues.length > 0) {
    const ruleIds = Array.from(new Set(blockingIssues.map((i) => i.ruleId))).sort();
    const issueLines = blockingIssues
      .slice(0, 6)
      .map((i) => `- [${i.ruleId}] ${zh ? i.messageZh : i.message}`)
      .join('\n');

    const targetedHints: string[] = [];
    if (ruleIds.includes('xhs.title.required') || ruleIds.includes('xhs.title.max_length')) {
      targetedHints.push(
        zh
          ? `请通过 {"op":"meta","title":"..."} 将标题严格控制在 1–${XIAOHONGSHU_LIMITS.maxTitleChars} 字以内（当前 ${report.metrics.titleChars} 字）。`
          : `Update title via {"op":"meta","title":"..."} to 1–${XIAOHONGSHU_LIMITS.maxTitleChars} chars (currently ${report.metrics.titleChars}).`,
      );
    }
    if (ruleIds.includes('xhs.body.max_length')) {
      targetedHints.push(
        zh
          ? `请通过 {"op":"meta","body":"..."} 将正文文案精简至 ${XIAOHONGSHU_LIMITS.maxBodyChars} 字以内（当前 ${report.metrics.bodyChars} 字）。`
          : `Shorten body via {"op":"meta","body":"..."} to <= ${XIAOHONGSHU_LIMITS.maxBodyChars} chars (currently ${report.metrics.bodyChars}).`,
      );
    }
    if (ruleIds.includes('xhs.cards.range')) {
      targetedHints.push(
        zh
          ? `请调整卡片数量至 ${XIAOHONGSHU_LIMITS.minCards}–${XIAOHONGSHU_LIMITS.maxCards} 张（建议 4–8 张，当前 ${report.metrics.cardCount} 张）。`
          : `Adjust slide card count to ${XIAOHONGSHU_LIMITS.minCards}–${XIAOHONGSHU_LIMITS.maxCards} cards (recommended 4–8, currently ${report.metrics.cardCount}).`,
      );
    }
    if (ruleIds.includes('xhs.hashtags.max_count') || ruleIds.includes('xhs.hashtags.format')) {
      targetedHints.push(
        zh
          ? `请通过 {"op":"meta","hashtags":[...]} 将话题标签控制在 <= ${XIAOHONGSHU_LIMITS.maxHashtags} 个且不含空格、# 或尖括号。`
          : `Fix hashtags via {"op":"meta","hashtags":[...]} to <= ${XIAOHONGSHU_LIMITS.maxHashtags} clean tags with no spaces, #, or angle brackets.`,
      );
    }
    if (
      ruleIds.includes('xhs.safety.no_raw_html_or_script') ||
      ruleIds.includes('xhs.safety.unicode_well_formed') ||
      ruleIds.includes('xhs.svg.scriptless_guard')
    ) {
      targetedHints.push(
        zh
          ? '请移除所有裸 HTML 标签、脚本、javascript: 链接、内联事件或异常字符，确保静态 SVG 安全校验通过。'
          : 'Remove all raw HTML tags, scripts, javascript: URIs, inline event handlers, or malformed characters so static SVG verification passes.',
      );
    }

    const hintBlock = targetedHints.length > 0 ? `\n${targetedHints.join('\n')}` : '';
    const repairPrompt = zh
      ? `当前已提交的小红书笔记（noteId="${ast.noteId}"，baseRevision=${ast.revision}）未通过平台硬性规范校验：\n${issueLines}${hintBlock}\n请基于 noteId="${ast.noteId}" 与 baseRevision=${ast.revision} 输出一个 \`\`\`xiaohongshu-note 增量修复流，修正全部违规项后直接以 {"op":"commit"}（不要输出 expectedBlocks）并闭合 \`\`\` 围栏提交。`
      : `The committed Xiaohongshu note (noteId="${ast.noteId}", baseRevision=${ast.revision}) failed platform compliance checks:\n${issueLines}${hintBlock}\nPlease emit a \`\`\`xiaohongshu-note incremental repair stream using noteId="${ast.noteId}" and baseRevision=${ast.revision}, finishing with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`;

    return {
      status: 'repairable',
      language: XIAOHONGSHU_NOTE_LANGUAGE,
      reasonCode: 'compliance_violation',
      summary: zh
        ? `检测到 ${blockingIssues.length} 项小红书规范阻塞问题，自动修复中`
        : `${blockingIssues.length} blocking Xiaohongshu compliance defect(s) detected`,
      repairPrompt,
      diagnosticFingerprint: [
        XIAOHONGSHU_NOTE_LANGUAGE,
        'compliance_violation',
        ast.noteId,
        `rules=${ruleIds.join(',')}`,
        `t=${report.metrics.titleChars}`,
        `b=${report.metrics.bodyChars}`,
        `c=${report.metrics.cardCount}`,
        `h=${report.metrics.hashtagCount}`,
      ].join(':'),
    };
  }

  return {
    status: 'ready',
    language: XIAOHONGSHU_NOTE_LANGUAGE,
    summary: zh ? '小红书笔记已通过交付校验' : 'Xiaohongshu note passed delivery checks',
  };
}

/**
 * Authoritative single-pass O(N) UI scope key delegated to `computeStructuredDocumentScopeKey` (CAP-04).
 */
export function computeXiaohongshuNoteScopeKey(
  hostView: { sessionId?: string | null; activeBranchLeafId?: string | null } | undefined,
  noteId: string | undefined,
  snapshots: readonly LiveArtifactSnapshot[],
): string {
  return computeStructuredDocumentScopeKey(hostView, noteId, snapshots, XIAOHONGSHU_DOCUMENT_ADAPTER);
}

/**
 * Resolve strictly explicit server delivery bindings against available, passed session deliveries.
 * Never infers ownership from filename substrings (preventing `note-1` from matching `note-10.png`).
 */
export function resolveExplicitBoundDeliveryRevisionIds(
  boundIds: readonly string[] | undefined,
  deliveries: readonly Pick<StudioPluginDeliveryView, 'revisionId' | 'status' | 'acceptance'>[] | undefined,
): string[] {
  if (!boundIds || boundIds.length === 0 || !deliveries || deliveries.length === 0) {
    return [];
  }
  const availableSet = new Set(
    deliveries
      .filter((d) => d.status === 'available' && d.acceptance === 'passed' && Boolean(d.revisionId))
      .map((d) => d.revisionId),
  );
  const resolved: string[] = [];
  const seen = new Set<string>();
  for (const rawId of boundIds) {
    const id = rawId.trim();
    if (!id || seen.has(id) || !availableSet.has(id)) continue;
    seen.add(id);
    resolved.push(id);
    if (resolved.length >= 18) break;
  }
  return resolved;
}
