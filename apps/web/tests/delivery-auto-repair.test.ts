import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {
  AUTO_REPAIR_ENVELOPE_PREFIX,
  DEFAULT_MAX_AUTO_REPAIRS,
  MAX_ALLOWED_AUTO_REPAIRS,
  clampAutoRepairMaxAttempts,
  createAutoRepairRunState,
  evaluateStructuredDeliveries,
  finishAutoRepairRun,
  formatAutoRepairTurnPrompt,
  isAutoRepairTurnPrompt,
  parseAutoRepairTurnPrompt,
  recordAutoRepairAttempt,
  resolveEvaluationDiagnosticFingerprint,
  resolveStructuredDeliveryEvaluator,
  shouldAutoRepairDelivery,
  type DeliveryEvaluatorPluginLike,
  type StructuredDeliveryEvaluation,
} from '../lib/workspace/deliveryAutoRepair.ts';
import { parseStructuredStreamText } from '../lib/workspace/structuredStream.ts';
import { toLiveArtifactSnapshot, type LiveArtifactSnapshot } from '../lib/workspace/liveArtifacts.ts';
import * as sdk from '../sdk/index.ts';
import { WECHAT_ARTICLE_LANGUAGE } from '../plugins/wechat/articleSchema.ts';
import {
  evaluateWeChatDelivery,
  reduceWeChatSnapshots,
} from '../plugins/wechat/reducer.ts';
import { WECHAT_OUTPUT_HINT } from '../plugins/wechat/skillConfig.ts';
import { XIAOHONGSHU_NOTE_LANGUAGE } from '../plugins/xiaohongshu/noteSchema.ts';
import {
  evaluateXiaohongshuDelivery,
  reduceXiaohongshuSnapshots,
} from '../plugins/xiaohongshu/reducer.ts';

function toSnapshots(
  markdown: string,
  language: string,
  options: { idPrefix?: string; isStreaming?: boolean; source?: 'history' | 'live_stream' | 'interrupted' } = {},
): LiveArtifactSnapshot[] {
  const langs = new Set<string>([language]);
  const parsed = parseStructuredStreamText(markdown, langs, {
    isStreaming: options.isStreaming ?? false,
    idPrefix: options.idPrefix ?? 'snap',
  });
  return parsed.map((art) =>
    toLiveArtifactSnapshot(art, {
      source: options.source ?? 'history',
      runId: options.idPrefix ?? 'run-1',
      branchLeafId: 'leaf-1',
    }),
  );
}

describe('CAP-04 deliveryAutoRepair: bounded policy, duplicate fingerprint & state transitions', () => {
  const sampleRepairable: StructuredDeliveryEvaluation = {
    status: 'repairable',
    language: 'structured-doc',
    reasonCode: 'block_count_mismatch',
    summary: 'Count mismatch',
    repairPrompt: 'Replay verbatim with corrected commit count.',
    diagnosticFingerprint: 'structured-doc:block_count_mismatch:doc_1:exp=15:act=16',
  };

  it('enforces default maxAttempts=2, clamps custom caps to <= 3, and stops at cap_reached', () => {
    assert.equal(DEFAULT_MAX_AUTO_REPAIRS, 2);
    assert.equal(MAX_ALLOWED_AUTO_REPAIRS, 3);
    assert.equal(clampAutoRepairMaxAttempts(undefined), 2);
    assert.equal(clampAutoRepairMaxAttempts(10), 3);
    assert.equal(clampAutoRepairMaxAttempts(-2), 0);
    assert.equal(clampAutoRepairMaxAttempts(Number.NaN), 2);

    const first = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: sampleRepairable,
      attemptsUsed: 0,
    });
    assert.equal(first.shouldRepair, true);
    assert.equal(first.nextAttempt, 1);
    assert.equal(first.maxAttempts, 2);
    assert.equal(first.reason, 'eligible');
    assert.equal(first.diagnosticFingerprint, sampleRepairable.diagnosticFingerprint);
    assert.equal(first.repairPrompt, sampleRepairable.repairPrompt);

    const second = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: {
        ...sampleRepairable,
        reasonCode: 'compliance_violation',
        diagnosticFingerprint: 'structured-doc:compliance_violation:doc_1:chars=21000',
      },
      attemptsUsed: 1,
      previousDiagnosticFingerprint: first.diagnosticFingerprint,
    });
    assert.equal(second.shouldRepair, true);
    assert.equal(second.nextAttempt, 2);

    const capped = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: {
        ...sampleRepairable,
        diagnosticFingerprint: 'structured-doc:other:doc_1',
      },
      attemptsUsed: 2,
      previousDiagnosticFingerprint: second.diagnosticFingerprint,
    });
    assert.equal(capped.shouldRepair, false);
    assert.equal(capped.reason, 'cap_reached');
    assert.equal(capped.repairPrompt, null);
  });

  it('stops immediately on identical diagnosticFingerprint to prevent futile infinite loops', () => {
    const repeated = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: sampleRepairable,
      attemptsUsed: 1,
      maxAttempts: 3,
      previousDiagnosticFingerprint: sampleRepairable.diagnosticFingerprint,
    });
    assert.equal(repeated.shouldRepair, false);
    assert.equal(repeated.reason, 'repeated_diagnostic');

    // Fallback fingerprint protection when diagnosticFingerprint is omitted
    const minimalEval: StructuredDeliveryEvaluation = {
      status: 'repairable',
      language: 'structured-doc',
      reasonCode: 'invalid_draft',
      summary: 'Missing commit',
      repairPrompt: 'Add commit.',
    };
    const derivedFp = resolveEvaluationDiagnosticFingerprint(minimalEval);
    assert.ok(derivedFp);
    const repeatedFallback = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: minimalEval,
      attemptsUsed: 1,
      previousDiagnosticFingerprint: derivedFp,
    });
    assert.equal(repeatedFallback.shouldRepair, false);
    assert.equal(repeatedFallback.reason, 'repeated_diagnostic');
  });

  it('defers to auto-continue on truncated turns and refuses cancelled, errored, paused, or non-repairable turns', () => {
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: true,
        needsContinuation: true,
        cancelled: false,
        errored: false,
        evaluation: sampleRepairable,
        attemptsUsed: 0,
      }).reason,
      'needs_continuation',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: true,
        cancelled: true,
        errored: false,
        evaluation: sampleRepairable,
        attemptsUsed: 0,
      }).reason,
      'cancelled',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: true,
        cancelled: false,
        errored: true,
        evaluation: sampleRepairable,
        attemptsUsed: 0,
      }).reason,
      'errored',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        enabled: false,
        turnCompletedCleanly: true,
        cancelled: false,
        errored: false,
        evaluation: sampleRepairable,
        attemptsUsed: 0,
      }).reason,
      'disabled',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: false,
        cancelled: false,
        errored: false,
        evaluation: sampleRepairable,
        attemptsUsed: 0,
      }).reason,
      'turn_not_clean',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: true,
        cancelled: false,
        errored: false,
        evaluation: null,
        attemptsUsed: 0,
      }).reason,
      'no_evaluation',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: true,
        cancelled: false,
        errored: false,
        evaluation: { status: 'ready' },
        attemptsUsed: 0,
      }).reason,
      'already_ready',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: true,
        cancelled: false,
        errored: false,
        evaluation: { status: 'unrepairable', reasonCode: 'too_large' },
        attemptsUsed: 0,
      }).reason,
      'unrepairable',
    );
    assert.equal(
      shouldAutoRepairDelivery({
        turnCompletedCleanly: true,
        cancelled: false,
        errored: false,
        evaluation: { status: 'repairable', repairPrompt: '   ' },
        attemptsUsed: 0,
      }).reason,
      'missing_repair_prompt',
    );
  });

  it('tracks pure run state transitions and formats/parses internal auto-repair envelopes safely', () => {
    const s0 = createAutoRepairRunState('sess_1', 'run_1');
    assert.equal(s0.attemptsUsed, 0);
    assert.equal(s0.inFlight, false);

    const decision = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: sampleRepairable,
      attemptsUsed: s0.attemptsUsed,
      previousDiagnosticFingerprint: s0.lastDiagnosticFingerprint,
    });
    const s1 = recordAutoRepairAttempt(s0, decision, sampleRepairable);
    assert.equal(s1.attemptsUsed, 1);
    assert.equal(s1.inFlight, true);
    assert.equal(s1.lastDiagnosticFingerprint, sampleRepairable.diagnosticFingerprint);
    assert.equal(s1.lastReasonCode, 'block_count_mismatch');

    const s2 = finishAutoRepairRun(s1);
    assert.equal(s2.inFlight, false);
    assert.equal(s2.attemptsUsed, 1);

    const formatted = formatAutoRepairTurnPrompt({
      repairPrompt: 'Replay the JSONL block.\n```structured-doc\n{"op":"commit"}\n```',
      locale: 'zh-CN',
      attempt: 1,
      maxAttempts: 2,
      reasonCode: 'block_count_mismatch',
      language: 'structured-doc',
      label: '自动校准交付 · 模块计数校准',
    });
    assert.ok(formatted.startsWith(AUTO_REPAIR_ENVELOPE_PREFIX));
    assert.equal(isAutoRepairTurnPrompt(formatted), true);

    const parsed = parseAutoRepairTurnPrompt(formatted);
    assert.ok(parsed);
    assert.equal(parsed.attempt, 1);
    assert.equal(parsed.maxAttempts, 2);
    assert.equal(parsed.reasonCode, 'block_count_mismatch');
    assert.equal(parsed.language, 'structured-doc');
    assert.equal(parsed.label, '自动校准交付 · 模块计数校准');
    assert.ok(parsed.body.includes('{"op":"commit"}'));

    // Ordinary user messages must never be misclassified as internal auto-repair turns
    assert.equal(parseAutoRepairTurnPrompt('请帮我写一篇技术总结'), null);
    assert.equal(parseAutoRepairTurnPrompt('解释一下 [veronica:auto-repair attempt=1/2] 的含义'), null);
    assert.equal(parseAutoRepairTurnPrompt('[veronica:auto-repair attempt=1/2]'), null);
    assert.equal(isAutoRepairTurnPrompt('[veronica:auto-repair]\n\nhello'), false);
  });

  it('resolves and executes plugin evaluators fail-closed against authorizedLanguages and isolates throws', () => {
    const mockSnap: LiveArtifactSnapshot = {
      id: 'snap-1',
      language: 'demo-doc',
      state: 'closed',
      source: 'history',
      runId: 'r1',
      branchLeafId: 'l1',
      rawContent: '{"op":"commit"}',
      records: [{ op: 'commit' }],
      partialLine: '',
      diagnostics: [],
      hasCommit: true,
      fenceClosed: true,
      truncated: false,
      updatedAt: 1,
    };

    const plugins: DeliveryEvaluatorPluginLike[] = [
      {
        id: 'plugin.demo',
        structuredStreamLanguages: ['demo-doc'],
        evaluateDelivery: () => ({
          status: 'repairable',
          reasonCode: 'test_defect',
          repairPrompt: 'Fix it.',
          diagnosticFingerprint: 'demo:1',
        }),
      },
      {
        id: 'plugin.throwing',
        structuredStreamLanguages: ['broken-doc'],
        evaluateDelivery: () => {
          throw new Error('boom');
        },
      },
    ];

    // Unauthorized language resolves null (fail-closed)
    assert.equal(resolveStructuredDeliveryEvaluator(plugins, 'demo-doc', new Set(['other'])), null);
    assert.equal(
      evaluateStructuredDeliveries({
        plugins,
        snapshots: [mockSnap],
        locale: 'zh-CN',
        authorizedLanguages: new Set(['other']),
      }),
      null,
    );

    // Empty languages array (prose-only turn) skips evaluation
    assert.equal(
      evaluateStructuredDeliveries({
        plugins,
        snapshots: [mockSnap],
        locale: 'zh-CN',
        languages: [],
      }),
      null,
    );

    // Authorized language evaluates and returns normalized result
    const hit = evaluateStructuredDeliveries({
      plugins,
      snapshots: [mockSnap],
      locale: 'zh-CN',
      authorizedLanguages: new Set(['demo-doc']),
      languages: ['demo-doc'],
    });
    assert.ok(hit);
    assert.equal(hit.pluginId, 'plugin.demo');
    assert.equal(hit.evaluation.status, 'repairable');
    assert.equal(hit.evaluation.language, 'demo-doc');

    // Throwing evaluator degrades safely to unrepairable without crashing
    const errHit = evaluateStructuredDeliveries({
      plugins,
      snapshots: [{ ...mockSnap, language: 'broken-doc' }],
      locale: 'en',
    });
    assert.ok(errHit);
    assert.equal(errHit.evaluation.status, 'unrepairable');
    assert.equal(errHit.evaluation.reasonCode, 'evaluator_error');
  });
});

describe('WeChat Delivery Evaluator & Root-Cause Prompt Prevention', () => {
  it('heals exact screenshot scenario: 16 valid blocks with expectedBlocks: 15 while keeping CAP-04 fail-closed', () => {
    const blocks = [
      '{"op":"insert","id":"blk_hero","type":"hero","kicker":"深度专题","headline":"漫威宇宙：一张时间线的野心上限","subtitle":"从钢铁侠到多元宇宙，叙事机器的三次迭代","badge":"互动特辑"}',
      ...Array.from({ length: 15 }, (_, idx) =>
        JSON.stringify({
          op: 'insert',
          id: `blk_p_${idx + 1}`,
          type: 'paragraph',
          text: `第 ${idx + 1} 节深度拆解：把续集做成基础设施，彩蛋是接口，角色是节点。`,
        }),
      ),
    ];
    const mismatchTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_marvel","baseRevision":0,"theme":"tech-obsidian"}',
      '{"op":"meta","title":"漫威宇宙：一张时间线的野心上限","author":"深度影评","digest":"从钢铁侠到多元宇宙的叙事演进"}',
      ...blocks,
      '{"op":"commit","expectedBlocks":15}',
      '```',
    ].join('\n');

    const turn1Snaps = toSnapshots(mismatchTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'marvel-t1' });
    // CAP-04 fail-closed invariant MUST remain unbroken!
    const reducedBefore = reduceWeChatSnapshots(turn1Snaps);
    assert.equal(reducedBefore.canExportCommitted, false);
    assert.equal(reducedBefore.onlyCommitCountMismatch, true);
    assert.equal(reducedBefore.working?.blocks.length, 16);
    assert.equal(reducedBefore.commitExpectedCount, 15);

    const evaluation = evaluateWeChatDelivery(turn1Snaps, 'zh-CN');
    assert.ok(evaluation);
    assert.equal(evaluation.status, 'repairable');
    assert.equal(evaluation.reasonCode, 'block_count_mismatch');
    assert.ok(evaluation.diagnosticFingerprint?.includes('art_marvel'));
    assert.ok(evaluation.repairPrompt);
    assert.ok(evaluation.repairPrompt.includes('"expectedBlocks":16'));
    assert.ok(reducedBefore.pendingReconcileDigest && evaluation.repairPrompt.includes(reducedBefore.pendingReconcileDigest));

    // Simulating the model replaying the repair prompt verbatim commits revision 1 cleanly!
    const replaySnaps = toSnapshots(evaluation.repairPrompt, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'marvel-t2' });
    const combined = [...turn1Snaps, ...replaySnaps];
    const reducedAfter = reduceWeChatSnapshots(combined);
    assert.equal(reducedAfter.status, 'committed');
    assert.equal(reducedAfter.canExportCommitted, true);
    assert.equal(reducedAfter.committed?.blocks.length, 16);

    const postEval = evaluateWeChatDelivery(combined, 'zh-CN');
    assert.ok(postEval);
    assert.equal(postEval.status, 'ready');
  });

  it('catches >20,000-char Tier-1 failure with concise trim repairPrompt and succeeds after incremental trim', () => {
    const oversizedBlocks = Array.from({ length: 12 }, (_, idx) =>
      JSON.stringify({
        op: 'insert',
        id: `blk_big_${idx + 1}`,
        type: 'paragraph',
        text: `第${idx + 1}段超长分析：${'企业级智能体需要声明式编译与严格规范校验以保障稳定性。'.repeat(75)}`,
      }),
    );
    const oversizedTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_big","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"超长推文自动精简测试","author":"Veronica编辑部","digest":"校验超限自动修复"}',
      ...oversizedBlocks,
      '{"op":"commit"}',
      '```',
    ].join('\n');

    const snaps1 = toSnapshots(oversizedTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'big-1' });
    const eval1 = evaluateWeChatDelivery(snaps1, 'zh-CN');
    assert.ok(eval1);
    assert.equal(eval1.status, 'repairable');
    assert.equal(eval1.reasonCode, 'compliance_violation');
    assert.ok(eval1.repairPrompt?.includes('articleId="art_big"'));
    assert.ok(eval1.repairPrompt?.includes('baseRevision=1'));
    assert.ok(eval1.repairPrompt?.includes('20,000'));
    assert.ok(eval1.repairPrompt?.includes('15,000'));

    // Incremental trim removing blocks 3..12 and committing with bare {"op":"commit"}
    const trimTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_big","baseRevision":1}',
      ...Array.from({ length: 10 }, (_, idx) => JSON.stringify({ op: 'remove', id: `blk_big_${idx + 3}` })),
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const snaps2 = toSnapshots(trimTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'big-2' });
    const eval2 = evaluateWeChatDelivery([...snaps1, ...snaps2], 'zh-CN');
    assert.ok(eval2);
    assert.equal(eval2.status, 'ready');
  });

  it('flags invalid/uncommitted drafts as repairable and returns ready for valid bare-commit articles', () => {
    const missingCommitTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_nocommit","baseRevision":0}',
      '{"op":"meta","title":"缺少提交测试","author":"作者"}',
      '{"op":"insert","id":"blk_1","type":"paragraph","text":"正文段落内容。"}',
      '```',
    ].join('\n');
    const badSnaps = toSnapshots(missingCommitTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'nc-1' });
    const badEval = evaluateWeChatDelivery(badSnaps, 'en');
    assert.ok(badEval);
    assert.equal(badEval.status, 'repairable');
    assert.equal(badEval.reasonCode, 'invalid_draft');
    assert.ok(badEval.repairPrompt?.includes('missing_commit_op'));
    assert.ok(badEval.repairPrompt?.includes('{"op":"commit"}'));

    const cleanTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_clean","baseRevision":0,"theme":"minimal-paper"}',
      '{"op":"meta","title":"精炼高质量公众号推文","author":"Veronica","digest":"合法合规"}',
      '{"op":"insert","id":"blk_hero","type":"hero","headline":"主标题","subtitle":"副标题"}',
      '{"op":"insert","id":"blk_p1","type":"paragraph","text":"简明清晰的正文段落。"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const okSnaps = toSnapshots(cleanTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'ok-1' });
    const okEval = evaluateWeChatDelivery(okSnaps, 'zh-CN');
    assert.ok(okEval);
    assert.equal(okEval.status, 'ready');

    // Root-cause prevention in WECHAT_OUTPUT_HINT: default to {"op":"commit"} without forcing manual counting,
    // and explicitly distinguish seamless same-fence continuation from fresh baseRevision:0 full replay (P1-07).
    assert.ok(WECHAT_OUTPUT_HINT.includes('直接输出 {"op":"commit"}'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('默认省略 expectedBlocks'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('不新开 ```wechat-article 围栏'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('必须完整重放 meta 与此前已生成的所有合法模块'));
  });

  it('produces identical canonical diagnosticFingerprint on repeated count-mismatch replay and stops via repeated_diagnostic (P2-01)', () => {
    const mismatchTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_dup","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"重复失败校准指纹测试","author":"Veronica"}',
      '{"op":"insert","id":"blk_1","type":"paragraph","text":"段落一。"}',
      '{"op":"insert","id":"blk_2","type":"paragraph","text":"段落二。"}',
      '{"op":"commit","expectedBlocks":99}',
      '```',
    ].join('\n');

    const turn1Snaps = toSnapshots(mismatchTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'wc-dup-1' });
    const eval1 = evaluateWeChatDelivery(turn1Snaps, 'zh-CN');
    assert.ok(eval1);
    assert.equal(eval1.status, 'repairable');
    assert.equal(eval1.reasonCode, 'block_count_mismatch');
    assert.ok(eval1.diagnosticFingerprint?.includes(':pending_reconcile:'));

    const d1 = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: eval1,
      attemptsUsed: 0,
    });
    assert.equal(d1.shouldRepair, true);
    assert.equal(d1.nextAttempt, 1);

    // Identical failed replay on Attempt 1 changes reasonCode -> reconcile_replay_failed,
    // but MUST retain the exact same canonical diagnosticFingerprint so Attempt 2 stops immediately.
    const turn2Snaps = toSnapshots(mismatchTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'wc-dup-2' });
    const eval2 = evaluateWeChatDelivery([...turn1Snaps, ...turn2Snaps], 'zh-CN');
    assert.ok(eval2);
    assert.equal(eval2.status, 'repairable');
    assert.equal(eval2.reasonCode, 'reconcile_replay_failed');
    assert.equal(eval2.diagnosticFingerprint, eval1.diagnosticFingerprint);

    const d2 = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: eval2,
      attemptsUsed: 1,
      maxAttempts: 2,
      previousDiagnosticFingerprint: d1.diagnosticFingerprint,
    });
    assert.equal(d2.shouldRepair, false);
    assert.equal(d2.reason, 'repeated_diagnostic');
  });
});

describe('Xiaohongshu Delivery Evaluator & Root-Cause Prompt Prevention', () => {
  it('detects block_count_mismatch, replays verbatim to commit, and returns ready', () => {
    const mismatchTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_fix","baseRevision":0,"theme":"cream-editorial"}',
      '{"op":"meta","title":"早起深度工作法✨","body":"坚持30天晨间专注，产出翻倍！","hashtags":["效率提升","深度工作"],"author":"效率君"}',
      '{"op":"insert","id":"card_1","type":"cover_poster","headline":"早起2小时深度工作法","subtitle":"告别碎片忙碌"}',
      '{"op":"insert","id":"card_2","type":"quote_card","quote":"专注质量远比堆砌时长更重要","author":"效率君"}',
      '{"op":"insert","id":"card_3","type":"checklist_card","title":"晨间打卡","items":[{"text":"写下今日唯一重点","checked":true}]}',
      '{"op":"commit","expectedBlocks":2}',
      '```',
    ].join('\n');

    const snaps1 = toSnapshots(mismatchTurn, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-t1' });
    const reducedBefore = reduceXiaohongshuSnapshots(snaps1);
    assert.equal(reducedBefore.canExportCommitted, false);
    assert.equal(reducedBefore.onlyCommitCountMismatch, true);

    const eval1 = evaluateXiaohongshuDelivery(snaps1, 'zh-CN');
    assert.ok(eval1);
    assert.equal(eval1.status, 'repairable');
    assert.equal(eval1.reasonCode, 'block_count_mismatch');
    assert.ok(eval1.repairPrompt?.includes('"expectedBlocks":3'));
    assert.ok(reducedBefore.pendingReconcileDigest && eval1.repairPrompt?.includes(reducedBefore.pendingReconcileDigest));

    const replaySnaps = toSnapshots(eval1.repairPrompt!, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-t2' });
    const eval2 = evaluateXiaohongshuDelivery([...snaps1, ...replaySnaps], 'zh-CN');
    assert.ok(eval2);
    assert.equal(eval2.status, 'ready');
  });

  it('catches Xiaohongshu hard spec violations (title > 20 chars) and becomes ready after incremental fix', () => {
    const longTitleTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_title","baseRevision":0,"theme":"minimal-clean"}',
      '{"op":"meta","title":"这是一个明显超过小红书二十字标题上限的超长种草笔记标题","body":"简明干货正文。","hashtags":["干货","效率"],"author":"博主"}',
      '{"op":"insert","id":"card_1","type":"cover_poster","headline":"高效工作法","subtitle":"实战复盘"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');

    const snaps1 = toSnapshots(longTitleTurn, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-title-1' });
    const eval1 = evaluateXiaohongshuDelivery(snaps1, 'zh-CN');
    assert.ok(eval1);
    assert.equal(eval1.status, 'repairable');
    assert.equal(eval1.reasonCode, 'compliance_violation');
    assert.ok(eval1.repairPrompt?.includes('xhs.title.max_length'));
    assert.ok(eval1.repairPrompt?.includes('noteId="xhs_title"'));
    assert.ok(eval1.repairPrompt?.includes('baseRevision=1'));

    const fixTitleTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_title","baseRevision":1}',
      '{"op":"meta","title":"20字内爆款干货标题✨"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const snaps2 = toSnapshots(fixTitleTurn, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-title-2' });
    const eval2 = evaluateXiaohongshuDelivery([...snaps1, ...snaps2], 'zh-CN');
    assert.ok(eval2);
    assert.equal(eval2.status, 'ready');
  });

  it('returns ready for a valid bare-commit note and prefers bare commit in plugin prompt guidance', () => {
    const validTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_ok","baseRevision":0,"theme":"red-magazine"}',
      '{"op":"meta","title":"咖啡机避坑指南☕","body":"实测 5 款热门家用咖啡机，帮你省下冤枉钱！","hashtags":["咖啡机推荐","家电避坑"],"author":"家居测控"}',
      '{"op":"insert","id":"card_1","type":"cover_poster","headline":"家用咖啡机避坑指南","subtitle":"实测5款真实结论"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const snaps = toSnapshots(validTurn, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-ok' });
    const res = evaluateXiaohongshuDelivery(snaps, 'en');
    assert.ok(res);
    assert.equal(res.status, 'ready');

    const pluginSrc = fs.readFileSync(
      new URL('../plugins/xiaohongshu/plugin.tsx', import.meta.url),
      'utf8',
    );
    assert.ok(pluginSrc.includes('直接输出 {"op":"commit"}'));
    assert.ok(pluginSrc.includes('默认省略 expectedBlocks'));
    assert.ok(pluginSrc.includes('不新开 ```xiaohongshu-note 围栏'));
    assert.ok(pluginSrc.includes('必须完整重放 meta 与此前已生成的所有合法卡片'));
    assert.ok(pluginSrc.includes('evaluateDelivery: evaluateXiaohongshuDelivery'));
  });

  it('produces identical canonical diagnosticFingerprint on repeated Xiaohongshu count-mismatch replay and stops via repeated_diagnostic (P2-01)', () => {
    const mismatchTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_dup","baseRevision":0,"theme":"cream-editorial"}',
      '{"op":"meta","title":"重复校准指纹测试","body":"正文内容","hashtags":["效率"],"author":"作者"}',
      '{"op":"insert","id":"card_1","type":"cover_poster","headline":"封面标题"}',
      '{"op":"insert","id":"card_2","type":"quote_card","quote":"金句内容"}',
      '{"op":"commit","expectedBlocks":9}',
      '```',
    ].join('\n');

    const snaps1 = toSnapshots(mismatchTurn, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-dup-1' });
    const eval1 = evaluateXiaohongshuDelivery(snaps1, 'zh-CN');
    assert.ok(eval1);
    assert.equal(eval1.status, 'repairable');
    assert.equal(eval1.reasonCode, 'block_count_mismatch');
    assert.ok(eval1.diagnosticFingerprint?.includes(':pending_reconcile:'));

    const d1 = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: eval1,
      attemptsUsed: 0,
    });
    assert.equal(d1.shouldRepair, true);

    const snaps2 = toSnapshots(mismatchTurn, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-dup-2' });
    const eval2 = evaluateXiaohongshuDelivery([...snaps1, ...snaps2], 'zh-CN');
    assert.ok(eval2);
    assert.equal(eval2.status, 'repairable');
    assert.equal(eval2.reasonCode, 'reconcile_replay_failed');
    assert.equal(eval2.diagnosticFingerprint, eval1.diagnosticFingerprint);

    const d2 = shouldAutoRepairDelivery({
      turnCompletedCleanly: true,
      cancelled: false,
      errored: false,
      evaluation: eval2,
      attemptsUsed: 1,
      maxAttempts: 2,
      previousDiagnosticFingerprint: d1.diagnosticFingerprint,
    });
    assert.equal(d2.shouldRepair, false);
    assert.equal(d2.reason, 'repeated_diagnostic');
  });

  it('catches Xiaohongshu body > 1000 chars, > 10 hashtags, and banned HTML markup violations', () => {
    const violationsTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_multi","baseRevision":0,"theme":"cream-editorial"}',
      JSON.stringify({
        op: 'meta',
        title: '合规检查测试',
        body: '这是一段很长的种草文案。'.repeat(100),
        hashtags: ['t1', 't2', 't3', 't4', 't5', 't6', 't7', 't8', 't9', 't10', 't11'],
        author: '测试作者',
      }),
      '{"op":"insert","id":"card_1","type":"quote_card","quote":"禁止写入 <script>alert(1)</script> 标签"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const snaps = toSnapshots(violationsTurn, XIAOHONGSHU_NOTE_LANGUAGE, { idPrefix: 'xhs-viol' });
    const res = evaluateXiaohongshuDelivery(snaps, 'zh-CN');
    assert.ok(res);
    assert.equal(res.status, 'repairable');
    assert.equal(res.reasonCode, 'compliance_violation');
    assert.ok(res.repairPrompt?.includes('xhs.body.max_length'));
    assert.ok(res.repairPrompt?.includes('xhs.hashtags.max_count'));
    assert.ok(res.repairPrompt?.includes('xhs.safety.no_raw_html_or_script'));
  });
});

describe('WeChat plugin registration wiring & conflict/title-limit checks', () => {
  it('wires evaluateWeChatDelivery on plugin and catches title > 32 chars and revision conflicts', () => {
    const wechatPluginSrc = fs.readFileSync(
      new URL('../plugins/wechat/plugin.tsx', import.meta.url),
      'utf8',
    );
    assert.ok(wechatPluginSrc.includes('evaluateDelivery: evaluateWeChatDelivery'));

    const longTitleTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_tlen","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"这是一个长度明显超过微信公众号草稿箱三十二字标题上限的测试文章主标题文案","author":"Veronica"}',
      '{"op":"insert","id":"blk_1","type":"paragraph","text":"合规正文内容。"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const titleSnaps = toSnapshots(longTitleTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'wc-tlen' });
    const titleEval = evaluateWeChatDelivery(titleSnaps, 'zh-CN');
    assert.ok(titleEval);
    assert.equal(titleEval.status, 'repairable');
    assert.equal(titleEval.reasonCode, 'compliance_violation');
    assert.ok(titleEval.repairPrompt?.includes('api.draft.title_length'));

    // Conflict scenario: editing baseRevision=99 when committed revision is 1
    const baseTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_conf","baseRevision":0}',
      '{"op":"meta","title":"基线标题","author":"Veronica"}',
      '{"op":"insert","id":"blk_1","type":"paragraph","text":"基线正文。"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const conflictTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_conf","baseRevision":99}',
      '{"op":"replace","id":"blk_1","type":"paragraph","text":"冲突修改。"}',
      '{"op":"commit"}',
      '```',
    ].join('\n');
    const conflictSnaps = [
      ...toSnapshots(baseTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'wc-c1' }),
      ...toSnapshots(conflictTurn, WECHAT_ARTICLE_LANGUAGE, { idPrefix: 'wc-c2' }),
    ];
    const confEval = evaluateWeChatDelivery(conflictSnaps, 'zh-CN');
    assert.ok(confEval);
    assert.equal(confEval.status, 'repairable');
    assert.equal(confEval.reasonCode, 'revision_conflict');
    assert.ok(confEval.repairPrompt?.includes('baseRevision=1'));
  });
});

describe('Domain-neutrality & SDK boundary guardrails for deliveryAutoRepair.ts', () => {
  it('keeps deliveryAutoRepair.ts strictly domain-neutral, pure TS, and exported through sdk/index.ts', () => {
    const src = fs.readFileSync(
      new URL('../lib/workspace/deliveryAutoRepair.ts', import.meta.url),
      'utf8',
    );
    assert.ok(!/\b(?:wechat|xiaohongshu|redbook|xhs)\b/i.test(src), 'Vertical domain English term leaked into deliveryAutoRepair.ts');
    assert.ok(!/公众号|小红书/.test(src), 'Vertical domain Chinese term leaked into deliveryAutoRepair.ts');
    assert.ok(!/['"]use client['"]/.test(src), 'Forbidden use client directive');
    assert.ok(!/['"]next(?:\/|['"])/.test(src), 'Forbidden next/* import');
    assert.ok(!/['"]react(?:-dom|-router)?(?:\/|['"])/.test(src), 'Forbidden React import in pure TS module');
    assert.ok(!/\btransition-all\b/.test(src), 'Forbidden transition-all');

    // Verify clean re-export from apps/web/sdk/index.ts
    assert.equal(typeof sdk.shouldAutoRepairDelivery, 'function');
    assert.equal(typeof sdk.evaluateStructuredDeliveries, 'function');
    assert.equal(typeof sdk.resolveStructuredDeliveryEvaluator, 'function');
    assert.equal(typeof sdk.formatAutoRepairTurnPrompt, 'function');
    assert.equal(typeof sdk.parseAutoRepairTurnPrompt, 'function');
    assert.equal(typeof sdk.isAutoRepairTurnPrompt, 'function');
    assert.equal(typeof sdk.createAutoRepairRunState, 'function');
    assert.equal(typeof sdk.recordAutoRepairAttempt, 'function');
    assert.equal(typeof sdk.finishAutoRepairRun, 'function');
    assert.equal(sdk.DEFAULT_MAX_AUTO_REPAIRS, 2);
    assert.equal(sdk.MAX_ALLOWED_AUTO_REPAIRS, 3);
  });
});
