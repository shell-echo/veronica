/**
 * Thin WeChat Article AST reducer adapter built on Veronica's generic Copy-on-Write
 * `reduceStructuredDocumentSnapshots` platform primitive.
 */

import type { LiveArtifactSnapshot } from '../../lib/workspace/liveArtifacts.ts';
import type {
  StructuredDeliveryEvaluation,
  StructuredDeliveryLocale,
} from '../../lib/workspace/deliveryAutoRepair.ts';
import {
  computeStructuredDocumentScopeKey,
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
import { compileWeChatArticle } from './compiler.ts';
import { validateWeChatCompilation, type WeChatComplianceIssue } from './validator.ts';
import { safeTruncateText, toWellFormedUnicode } from '../../lib/workspace/svgTextLayout.ts';
import type { StudioLocale } from '../registry.ts';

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
  canExportCommitted: boolean;
  onlyCommitCountMismatch: boolean;
  hasPendingReconcileDraft: boolean;
  pendingReconcileDraft: WeChatArticleAst | null;
  commitExpectedCount: number | null;
  pendingReconcileDigest: string | null;
  pendingReconcileOps: readonly Record<string, unknown>[];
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
  appendTextToEntity(entity, delta, _record, ctx) {
    const safeDelta = toWellFormedUnicode(delta);
    if (entity.type === 'paragraph') {
      const combined = entity.text + safeDelta;
      const maxLen = WECHAT_LIMITS.maxParagraphChars;
      const nextText = safeTruncateText(combined, maxLen);
      if (nextText !== combined) {
        ctx?.reportDiagnostic(
          'append_text_truncated',
          `Paragraph "${entity.id}" reached ${maxLen}-char ceiling during appendText.`,
        );
      }
      return { ...entity, text: nextText };
    }
    if (entity.type === 'callout') {
      const combined = entity.body + safeDelta;
      const maxLen = WECHAT_LIMITS.maxCalloutBodyChars;
      const nextBody = safeTruncateText(combined, maxLen);
      if (nextBody !== combined) {
        ctx?.reportDiagnostic(
          'append_text_truncated',
          `Callout "${entity.id}" reached ${maxLen}-char ceiling during appendText.`,
        );
      }
      return { ...entity, body: nextBody };
    }
    if (entity.type === 'expand_drawer') {
      const combined = entity.expandedBody + safeDelta;
      const maxLen = WECHAT_LIMITS.maxExpandDrawerBodyChars;
      const nextBody = safeTruncateText(combined, maxLen);
      if (nextBody !== combined) {
        ctx?.reportDiagnostic(
          'append_text_truncated',
          `Expand drawer "${entity.id}" reached ${maxLen}-char ceiling during appendText.`,
        );
      }
      return { ...entity, expandedBody: nextBody };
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
  const pendingReconcileDraft = toWeChatAst(reduced.pendingReconcileDraft);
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
const MAX_WECHAT_RECONCILE_PROMPT_OPS_CHARS = 64_000;

export type WeChatReconcilePromptResult =
  | { ok: true; prompt: string }
  | { ok: false; reason: 'unavailable' | 'exceeds_limit' };

/**
 * Build a lossless, digest-verified reconciliation prompt with explicit failure reason so UI
 * callers never confuse an unavailable pending draft with single-prompt capacity overflow.
 */
export function buildWeChatReconcileCommitPromptResult(
  state: Pick<
    WeChatArticleState,
    'committed' | 'working' | 'commitExpectedCount' | 'pendingReconcileDigest' | 'pendingReconcileOps'
  > & { pendingReconcileDraft?: WeChatArticleAst | null },
  locale: StudioLocale,
): WeChatReconcilePromptResult {
  const draft = state.pendingReconcileDraft ?? state.working;
  if (!draft || draft.blocks.length === 0 || state.pendingReconcileOps.length === 0) {
    return { ok: false, reason: 'unavailable' };
  }
  const zh = locale === 'zh-CN';
  const actualCount = draft.blocks.length;
  const declaredCount = state.commitExpectedCount;
  const baseRevision = state.committed ? state.committed.revision : 0;
  const commitObj: Record<string, unknown> = {
    op: 'commit',
    expectedBlocks: actualCount,
    ...(state.pendingReconcileDigest ? { reconcileDigest: state.pendingReconcileDigest } : {}),
  };
  const commitLine = JSON.stringify(commitObj);
  const preservedLines = state.pendingReconcileOps.map((rec) => JSON.stringify(rec)).join('\n');
  if (preservedLines.length > MAX_WECHAT_RECONCILE_PROMPT_OPS_CHARS) {
    return { ok: false, reason: 'exceeds_limit' };
  }
  const replayFence = `\n\`\`\`wechat-article\n${preservedLines}\n${commitLine}\n\`\`\``;

  if (!state.committed) {
    return {
      ok: true,
      prompt: zh
        ? `上一轮生成的公众号推文（articleId="${draft.articleId}"，theme="${draft.theme}"）实际包含 ${actualCount} 个合法模块，但 commit 声明了 ${declaredCount ?? '不一致的'} 个，导致未能完成提交。请不要改写、删减或重排任何内容，直接逐字原样输出下方完整 wechat-article 代码块（从 baseRevision=0 完整重放，确保末行精确保留 ${commitLine} 并正确闭合围栏）：${replayFence}`
        : `The previous WeChat article turn (articleId="${draft.articleId}", theme="${draft.theme}") produced ${actualCount} valid blocks but declared ${declaredCount ?? 'a mismatched count'} in commit. Do not modify, omit, or reorder any field—replay the exact fenced wechat-article block below verbatim from baseRevision=0, ending with ${commitLine} and closing the fence:${replayFence}`,
    };
  }

  return {
    ok: true,
    prompt: zh
      ? `上一轮基于 articleId="${state.committed.articleId}"（baseRevision=${baseRevision}）的增量修改实际得到 ${actualCount} 个模块，但 commit 声明了 ${declaredCount ?? '不一致的'} 个，导致未能提交。请不要改写任何字段或退回旧版本，直接逐字原样输出下方完整 wechat-article 代码块（确保末行精确保留 ${commitLine} 并正确闭合围栏）：${replayFence}`
      : `The previous incremental edit on articleId="${state.committed.articleId}" (baseRevision=${baseRevision}) resulted in ${actualCount} blocks while commit declared ${declaredCount ?? 'a mismatched count'}. Do not alter any field or revert prior edits—replay the exact fenced wechat-article block below verbatim onto baseRevision=${baseRevision}, ending with ${commitLine} and closing the fence:${replayFence}`,
  };
}

/**
 * Build a lossless, digest-verified reconciliation prompt when a closed turn failed commit
 * solely due to `block_count_mismatch`. Never slices JSONL mid-line: returns `null` if the
 * preserved operations are unavailable or cannot fit completely within the single-prompt ceiling.
 */
export function buildWeChatReconcileCommitPrompt(
  state: Pick<
    WeChatArticleState,
    'committed' | 'working' | 'commitExpectedCount' | 'pendingReconcileDigest' | 'pendingReconcileOps'
  > & { pendingReconcileDraft?: WeChatArticleAst | null },
  locale: StudioLocale,
): string | null {
  const result = buildWeChatReconcileCommitPromptResult(state, locale);
  return result.ok ? result.prompt : null;
}

/**
 * Post-generation WeChat delivery quality gate for CAP-04 bounded auto-repair.
 *
 * Strictly preserves `CAP-04` fail-closed reducer invariants: never unlocks export on invalid or
 * mismatched drafts; instead produces a targeted, actionable repair prompt so the model commits
 * a genuinely compliant revision.
 */
export function evaluateWeChatDelivery(
  snapshots: readonly LiveArtifactSnapshot[],
  locale: StructuredDeliveryLocale,
): StructuredDeliveryEvaluation | null {
  const state = reduceWeChatSnapshots(snapshots);
  if (state.snapshotCount === 0 || state.status === 'idle') {
    return null;
  }

  const zh = locale === 'zh-CN';
  const diagCodes = Array.from(new Set(state.diagnostics.map((d) => d.code))).sort();

  // 1. Pending count-mismatch reconciliation (sole mismatch OR unresolved pending reconcile draft)
  if (state.onlyCommitCountMismatch || state.hasPendingReconcileDraft) {
    const rec = buildWeChatReconcileCommitPromptResult(state, locale);
    const draft = state.pendingReconcileDraft ?? state.working;
    const actualCount = draft?.blocks.length ?? 0;
    const declaredCount = state.commitExpectedCount;
    const reasonCode = state.onlyCommitCountMismatch ? 'block_count_mismatch' : 'reconcile_replay_failed';

    if (!rec.ok) {
      return {
        status: 'unrepairable',
        language: WECHAT_ARTICLE_LANGUAGE,
        reasonCode: rec.reason === 'exceeds_limit' ? 'reconcile_exceeds_limit' : 'reconcile_unavailable',
        summary: zh
          ? '待校准草稿体积超出单次自动重放上限，请精简模块后重新生成。'
          : 'Pending reconciliation draft exceeds single-prompt replay limit.',
        diagnosticFingerprint: `wechat-article:${rec.reason}:${draft?.articleId ?? 'none'}:${state.pendingReconcileDigest ?? 'none'}`,
      };
    }

    return {
      status: 'repairable',
      language: WECHAT_ARTICLE_LANGUAGE,
      reasonCode,
      summary: zh
        ? reasonCode === 'block_count_mismatch'
          ? `模块计数偏差（声明 ${declaredCount ?? '?'} / 实际 ${actualCount}），自动校准提交`
          : `待校准草稿重放未通过（声明 ${declaredCount ?? '?'} / 实际 ${actualCount}），需原样校准提交`
        : reasonCode === 'block_count_mismatch'
          ? `Block count mismatch (declared ${declaredCount ?? '?'} / parsed ${actualCount}); reconciling commit`
          : `Pending reconciliation replay failed (declared ${declaredCount ?? '?'} / parsed ${actualCount})`,
      repairPrompt: rec.prompt,
      // Canonical pending-reconcile fingerprint independent of `block_count_mismatch` vs
      // `reconcile_replay_failed` so an identical failed replay triggers `repeated_diagnostic`.
      diagnosticFingerprint: [
        WECHAT_ARTICLE_LANGUAGE,
        'pending_reconcile',
        draft?.articleId ?? 'none',
        state.pendingReconcileDigest ?? 'nodigest',
        `exp=${declaredCount ?? 'none'}`,
        `act=${actualCount}`,
      ].join(':'),
    };
  }

  // 2. Revision conflict or uncommitted / invalid / interrupted draft
  if (!state.canExportCommitted || !state.committed) {
    const docId = state.committed?.articleId ?? state.working?.articleId ?? 'art_1';
    const baseRev = state.committed ? state.committed.revision : 0;

    if (state.status === 'conflict' || state.hasConflict) {
      const detail = state.conflictDetail?.trim() || 'baseRevision conflict';
      return {
        status: 'repairable',
        language: WECHAT_ARTICLE_LANGUAGE,
        reasonCode: 'revision_conflict',
        summary: zh ? '版本号冲突，按最新基线重新提交' : 'Revision conflict; replaying onto latest baseRevision',
        repairPrompt: zh
          ? `上一轮公众号推文修改出现版本冲突（${detail}）。请基于当前权威版本 articleId="${docId}" 与 baseRevision=${baseRev} 重新输出一个 \`\`\`wechat-article 增量操作流，最后直接以 {"op":"commit"}（省略 expectedBlocks）并闭合 \`\`\` 围栏提交。`
          : `The previous WeChat article edit hit a revision conflict (${detail}). Please re-emit a \`\`\`wechat-article JSONL patch based on authoritative articleId="${docId}" and baseRevision=${baseRev}, finishing with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`,
        diagnosticFingerprint: [
          WECHAT_ARTICLE_LANGUAGE,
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
        ? `上一轮公众号推文增量修改未能通过格式校验，诊断如下：\n${diagText}\n请基于 articleId="${state.committed.articleId}" 与 baseRevision=${state.committed.revision} 输出一个严格合法的 \`\`\`wechat-article JSONL 增量操作流（每行单个合法 JSON 对象，禁止裸 HTML/脚本），末行直接输出 {"op":"commit"}（不要输出 expectedBlocks）并正确闭合 \`\`\` 围栏。`
        : `The previous WeChat article incremental edit failed structural validation:\n${diagText}\nPlease emit a strictly valid \`\`\`wechat-article JSONL patch on articleId="${state.committed.articleId}" with baseRevision=${state.committed.revision} (one valid JSON object per line, no raw HTML/script), finishing with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`
      : zh
        ? `上一轮生成的公众号推文草稿未能完成提交，诊断如下：\n${diagText}\n请基于 articleId="${docId}" 与 baseRevision=0 重新输出一个完整且严格合法的 \`\`\`wechat-article JSONL 操作流（规划 6–10 个模块，总字符控制在 8,000–15,000 以内，每行单个合法 JSON 对象），末行直接输出 {"op":"commit"}（不要输出 expectedBlocks）并正确闭合 \`\`\` 围栏。`
        : `The previous WeChat article draft failed to commit:\n${diagText}\nPlease emit a complete, strictly valid \`\`\`wechat-article JSONL stream using articleId="${docId}" and baseRevision=0 (6–10 blocks, compiled HTML under 15,000 chars, one valid JSON object per line), ending with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`;

    return {
      status: 'repairable',
      language: WECHAT_ARTICLE_LANGUAGE,
      reasonCode: 'invalid_draft',
      summary: zh ? '草稿未完整提交，自动修复 JSONL 结构' : 'Incomplete/invalid draft; repairing JSONL structure',
      repairPrompt,
      diagnosticFingerprint: [
        WECHAT_ARTICLE_LANGUAGE,
        'invalid_draft',
        docId,
        `status=${state.status}`,
        `rev=${baseRev}`,
        `blocks=${state.working?.blocks.length ?? 0}`,
        `diag=${diagCodes.join(',')}`,
      ].join(':'),
    };
  }

  // 3. Committed AST exists: run deterministic compiler + Tier-1 compliance validation
  const ast = state.committed;
  const compiled = compileWeChatArticle(ast);
  const report = validateWeChatCompilation(ast, compiled);
  const blockingIssues: WeChatComplianceIssue[] = report.issues.filter((i) => i.severity === 'error');

  if (
    compiled.maxDomDepth > WECHAT_LIMITS.maxNestingDepth &&
    !blockingIssues.some((i) => i.ruleId === 'spec.2.1.nesting_depth')
  ) {
    blockingIssues.push({
      ruleId: 'spec.2.1.nesting_depth',
      severity: 'error',
      message: `DOM nesting depth (${compiled.maxDomDepth}) exceeds ${WECHAT_LIMITS.maxNestingDepth}-layer WeChat ceiling.`,
      messageZh: `DOM 嵌套深度为 ${compiled.maxDomDepth} 层，超过微信 ${WECHAT_LIMITS.maxNestingDepth} 层安全上限。`,
    });
  }

  if (ast.blocks.length === 0 || !compiled.plainText.trim()) {
    blockingIssues.push({
      ruleId: 'content.empty',
      severity: 'error',
      message: 'Committed article has no renderable content.',
      messageZh: '已提交文章缺少可渲染正文内容。',
    });
  }

  if (!report.smilSafeForPreview && !blockingIssues.some((i) => i.ruleId.startsWith('smil.safety.'))) {
    blockingIssues.push({
      ruleId: 'smil.safety.blocked',
      severity: 'error',
      message: 'Compiled interactive markup failed SMIL safety gate.',
      messageZh: '编译产物的互动标记未通过 SMIL 安全校验。',
    });
  }

  if (blockingIssues.length > 0) {
    const ruleIds = Array.from(new Set(blockingIssues.map((i) => i.ruleId))).sort();
    const issueLines = blockingIssues
      .slice(0, 6)
      .map((i) => `- [${i.ruleId}] ${zh ? i.messageZh : i.message}`)
      .join('\n');

    const targetedHints: string[] = [];
    if (
      ruleIds.includes('api.draft.content_chars') ||
      ruleIds.includes('api.draft.content_bytes')
    ) {
      targetedHints.push(
        zh
          ? `当前编译产物 ${compiled.charCount.toLocaleString()} 字符超过微信 ${WECHAT_LIMITS.maxContentChars.toLocaleString()} 字符红线，请用 remove/replace 精简冗余模块与段落，使编译后总字符控制在 15,000 以内。`
          : `Compiled HTML is ${compiled.charCount.toLocaleString()} chars (exceeds WeChat's ${WECHAT_LIMITS.maxContentChars.toLocaleString()}-char limit); use remove/replace to tighten copy so compiled HTML stays under 15,000 chars.`,
      );
    }
    if (ruleIds.includes('api.draft.title_length')) {
      targetedHints.push(
        zh
          ? `请用 {"op":"meta","title":"..."} 将标题精简至 ${WECHAT_LIMITS.maxTitleChars} 字以内。`
          : `Shorten title via {"op":"meta","title":"..."} to <= ${WECHAT_LIMITS.maxTitleChars} chars.`,
      );
    }
    if (ruleIds.includes('api.draft.author_length')) {
      targetedHints.push(
        zh
          ? `请用 {"op":"meta","author":"..."} 将作者名精简至 ${WECHAT_LIMITS.maxAuthorChars} 字以内。`
          : `Shorten author via {"op":"meta","author":"..."} to <= ${WECHAT_LIMITS.maxAuthorChars} chars.`,
      );
    }
    if (ruleIds.includes('spec.2.1.nesting_depth')) {
      targetedHints.push(
        zh
          ? `请简化高嵌套结构使 DOM 嵌套深度 <= ${WECHAT_LIMITS.maxNestingDepth} 层。`
          : `Simplify deeply nested blocks so DOM depth stays <= ${WECHAT_LIMITS.maxNestingDepth}.`,
      );
    }
    if (ruleIds.some((r) => r.startsWith('smil.safety.') || r.startsWith('mp.sanitizer.') || r.startsWith('api.draft.unicode_escape'))) {
      targetedHints.push(
        zh
          ? '请移除所有禁用标记、裸 HTML/脚本、id 属性或 \\uXXXX 转义字符，仅使用声明式白名单模块字段。'
          : 'Remove all disallowed markup, raw HTML/script, id attributes, or \\uXXXX escapes and use only declarative schema fields.',
      );
    }

    const hintBlock = targetedHints.length > 0 ? `\n${targetedHints.join('\n')}` : '';
    const repairPrompt = zh
      ? `当前已提交的公众号推文（articleId="${ast.articleId}"，baseRevision=${ast.revision}）未通过微信规范校验，存在以下阻塞项：\n${issueLines}${hintBlock}\n请基于 articleId="${ast.articleId}" 与 baseRevision=${ast.revision} 输出一个 \`\`\`wechat-article 增量修复流，完成修正后直接以 {"op":"commit"}（不要输出 expectedBlocks）并闭合 \`\`\` 围栏提交。`
      : `The committed WeChat article (articleId="${ast.articleId}", baseRevision=${ast.revision}) failed Tier-1 compliance validation:\n${issueLines}${hintBlock}\nPlease emit a \`\`\`wechat-article incremental repair stream using articleId="${ast.articleId}" and baseRevision=${ast.revision}, finishing with {"op":"commit"} (omit expectedBlocks) and closing \`\`\`.`;

    return {
      status: 'repairable',
      language: WECHAT_ARTICLE_LANGUAGE,
      reasonCode: 'compliance_violation',
      summary: zh
        ? `检测到 ${blockingIssues.length} 项微信规范阻塞问题，自动修复中`
        : `${blockingIssues.length} blocking WeChat compliance defect(s) detected`,
      repairPrompt,
      diagnosticFingerprint: [
        WECHAT_ARTICLE_LANGUAGE,
        'compliance_violation',
        ast.articleId,
        `rules=${ruleIds.join(',')}`,
        `chars=${compiled.charCount}`,
        `depth=${compiled.maxDomDepth}`,
        `title=${ast.meta.title.length}`,
        `author=${ast.meta.author.length}`,
      ].join(':'),
    };
  }

  return {
    status: 'ready',
    language: WECHAT_ARTICLE_LANGUAGE,
    summary: zh ? '公众号推文已通过交付校验' : 'WeChat article passed delivery checks',
  };
}

/**
 * Authoritative single-pass O(N) UI scope key delegated to `computeStructuredDocumentScopeKey` (CAP-04).
 */
export function computeWeChatArticleScopeKey(
  hostView: { sessionId?: string | null; activeBranchLeafId?: string | null } | undefined,
  articleId: string | undefined,
  snapshots: readonly LiveArtifactSnapshot[],
): string {
  return computeStructuredDocumentScopeKey(hostView, articleId, snapshots, WECHAT_DOCUMENT_ADAPTER);
}
