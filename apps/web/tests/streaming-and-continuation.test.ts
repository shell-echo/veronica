import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

import {
  DEFAULT_MAX_AUTO_CONTINUES,
  buildConciseRegeneratePrompt,
  buildSeamlessContinuationPrompt,
  coalesceContinuedMessages,
  detectUnclosedFenceContext,
  excludeContinuedLeafFromMessages,
  extractContinuationAnchor,
  hasTrailingUnclosedFence,
  isSeamlessContinuationPrompt,
  shouldAutoContinue,
  stitchContinuationChunk,
} from '../lib/workspace/autoContinue.ts';
import {
  buildLivePreviewHtmlDocument,
  extractArtifactTitle,
  extractLatestActiveSymbol,
  parseStreamingCodeArtifacts,
  shouldCollapseCodeBlockToCard,
} from '../lib/workspace/streamingArtifacts.ts';
import {
  evaluateSkillIntentMatches,
  isAutoRoutePreviewDegraded,
  isStubOrFallbackModel,
  loadSmartAutoBindPref,
  resolveEffectiveTurnModel,
  resolveSubmitSkillIntent,
  saveSmartAutoBindPref,
  shouldApplySkillAutoRouteOnActivate,
} from '../lib/workspace/skillIntentRouting.ts';
import {
  DEFAULT_LIVE_ARTIFACT_PARTIAL_THROTTLE_MS,
  beginLiveArtifactRun,
  markLiveArtifactRunSettling,
  mergeScopedLiveAndHistoryArtifacts,
  rebindSettlingLiveArtifactBranch,
  selectScopedLiveArtifacts,
  shouldEmitLiveArtifactFlush,
  toLiveArtifactSnapshot,
  upsertLiveArtifactRunSnapshots,
} from '../lib/workspace/liveArtifacts.ts';
import {
  reduceStructuredDocumentSnapshots,
  type StructuredDocumentAdapter,
} from '../lib/workspace/structuredDocumentReducer.ts';
import { StructuredStreamParser } from '../lib/workspace/structuredStream.ts';
import { distillSemanticSessionTitle } from '../lib/workspace/sessionTitle.ts';
import { formatSkillTurnEnvelope } from '../lib/workspace/skillPromptDisplay.ts';
import {
  DEFAULT_MAX_AUTO_REPAIRS,
  formatAutoRepairTurnPrompt,
  parseAutoRepairTurnPrompt,
  shouldAutoRepairDelivery,
} from '../lib/workspace/deliveryAutoRepair.ts';
import {
  BUILTIN_MEMORY_TOOL_NAMES,
  findGatedToolsInPayload,
} from '../studio.policy.ts';
import { enMessages } from '../lib/i18n/en.ts';
import { zhCnMessages } from '../lib/i18n/zh-CN.ts';
import type { WorkspaceSkill } from '../plugins/registry.ts';

const WEB_ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');

function makeSkill(overrides: Partial<WorkspaceSkill> & { id: string; slashCommand: string }): WorkspaceSkill {
  return {
    name: { en: overrides.id, 'zh-CN': overrides.id },
    description: { en: 'Test skill', 'zh-CN': '测试技能' },
    category: 'document',
    intentKeywords: [],
    ...overrides,
  };
}

// ---------------------------------------------------------------------------
// 1. Bounded Auto-Continue & Overlap-Safe Stitching
// ---------------------------------------------------------------------------

test('shouldAutoContinue enforces bounded max attempts and fail-closed guards', () => {
  assert.equal(DEFAULT_MAX_AUTO_CONTINUES, 2);

  const first = shouldAutoContinue({
    status: 'partial',
    attemptsUsed: 0,
    cancelled: false,
    errored: false,
    hasContent: true,
  });
  assert.deepEqual(first, {
    shouldContinue: true,
    nextAttempt: 1,
    maxAttempts: 2,
    reason: 'eligible',
  });

  const second = shouldAutoContinue({
    status: 'partial',
    attemptsUsed: 1,
    cancelled: false,
    errored: false,
    hasContent: true,
  });
  assert.deepEqual(second, {
    shouldContinue: true,
    nextAttempt: 2,
    maxAttempts: 2,
    reason: 'eligible',
  });

  const capped = shouldAutoContinue({
    status: 'partial',
    attemptsUsed: 2,
    cancelled: false,
    errored: false,
    hasContent: true,
  });
  assert.equal(capped.shouldContinue, false);
  assert.equal(capped.reason, 'cap_reached');

  assert.equal(
    shouldAutoContinue({
      status: 'completed',
      attemptsUsed: 0,
      cancelled: false,
      errored: false,
      hasContent: true,
    }).reason,
    'not_partial',
  );
  assert.equal(
    shouldAutoContinue({
      status: 'partial',
      attemptsUsed: 0,
      enabled: false,
      cancelled: false,
      errored: false,
      hasContent: true,
    }).reason,
    'disabled',
  );
  assert.equal(
    shouldAutoContinue({
      status: 'partial',
      attemptsUsed: 0,
      cancelled: true,
      errored: false,
      hasContent: true,
    }).reason,
    'cancelled',
  );
  assert.equal(
    shouldAutoContinue({
      status: 'partial',
      attemptsUsed: 0,
      cancelled: false,
      errored: true,
      hasContent: true,
    }).reason,
    'errored',
  );
  assert.equal(
    shouldAutoContinue({
      status: 'partial',
      attemptsUsed: 0,
      cancelled: false,
      errored: false,
      hasContent: false,
    }).reason,
    'empty_output',
  );
});

test('detectUnclosedFenceContext and structured JSONL continuation prompts capture resume hints', () => {
  assert.equal(detectUnclosedFenceContext('Plain prose without fences.'), null);
  assert.equal(detectUnclosedFenceContext('```html\n<h1>Done</h1>\n```\nAll set.'), null);

  const truncatedStructured = [
    'Here is your structured layout:',
    '```structured-doc',
    '{"op":"begin","docId":"doc-42","title":"Quarterly Review"}',
    '{"op":"insert","id":"blk-1","text":"Summary block"}',
    '{"op":"insert","id":"blk-2","text":"Half cut',
  ].join('\n');

  const ctx = detectUnclosedFenceContext(truncatedStructured, new Set(['structured-doc']));
  assert.ok(ctx);
  assert.equal(ctx.language, 'structured-doc');
  assert.equal(ctx.isStructuredJsonl, true);
  assert.equal(ctx.completeRecordCount, 2);
  assert.equal(ctx.streamIdentifierKey, 'docId');
  assert.equal(ctx.streamIdentifierValue, 'doc-42');
  assert.equal(ctx.trailingFragment, '{"op":"insert","id":"blk-2","text":"Half cut');
  assert.equal(hasTrailingUnclosedFence(truncatedStructured), true);

  const promptZh = buildSeamlessContinuationPrompt({
    accumulatedText: truncatedStructured,
    locale: 'zh-CN',
    attempt: 1,
    maxAttempts: 2,
    structuredLanguages: new Set(['structured-doc']),
  });
  assert.ok(isSeamlessContinuationPrompt(promptZh));
  assert.match(promptZh, /^继续（无缝续写 1\/2）/);
  assert.match(promptZh, /docId="doc-42"/);
  assert.match(promptZh, /structured-doc/);
  assert.match(promptZh, /Half cut/);

  const promptEn = buildSeamlessContinuationPrompt({
    accumulatedText: truncatedStructured,
    locale: 'en',
    attempt: 2,
    maxAttempts: 2,
    structuredLanguages: new Set(['structured-doc']),
  });
  assert.ok(isSeamlessContinuationPrompt(promptEn));
  assert.match(promptEn, /^Continue \(seamless continuation 2\/2\):/);
  assert.match(promptEn, /docId="doc-42"/);

  const concise = buildConciseRegeneratePrompt({
    originalUserPrompt: 'Create a comprehensive dashboard layout',
    locale: 'en',
    unclosedFence: ctx,
  });
  assert.match(concise, /Create a comprehensive dashboard layout/);
  assert.match(concise, /structured-doc/);
});

test('extractContinuationAnchor preserves ~300-char tail cleanly at line boundaries', () => {
  const lines = Array.from({ length: 30 }, (_, i) => `Line ${String(i + 1).padStart(2, '0')}: payload segment ${i + 1}`);
  const full = lines.join('\n');
  const anchor = extractContinuationAnchor(full, 300);
  assert.ok(anchor.length <= 300 && anchor.length >= 180);
  assert.ok(full.endsWith(anchor));
  assert.ok(anchor.endsWith('Line 30: payload segment 30'));
});

test('stitchContinuationChunk deduplicates overlap, strips reopened fences, and heals truncated JSONL', () => {
  // 1. Exact overlap dedupe
  const part1 = 'function renderReport(items) {\n  const total = items.reduce((a, b) => a + b.value, 0);\n  return `Total: ';
  const part2 = 'const total = items.reduce((a, b) => a + b.value, 0);\n  return `Total: ${total}`;\n}';
  const res1 = stitchContinuationChunk(part1, part2);
  assert.equal(res1.matchedOverlap, true);
  assert.ok(res1.overlapChars >= 50);
  assert.equal(
    res1.stitched,
    'function renderReport(items) {\n  const total = items.reduce((a, b) => a + b.value, 0);\n  return `Total: ${total}`;\n}',
  );

  // 2. Duplicate opening fence header stripped when continuing inside open HTML fence
  const htmlPart1 = '```html\n<section class="hero">\n  <h1>Architecture Overview</h1>\n';
  const htmlPart2 = '```html\n  <h1>Architecture Overview</h1>\n  <p>Zero-script preview</p>\n</section>\n```';
  const res2 = stitchContinuationChunk(htmlPart1, htmlPart2);
  assert.equal(res2.removedDuplicateFenceHeader, true);
  assert.equal(res2.matchedOverlap, true);
  assert.equal((res2.stitched.match(/```html/g) ?? []).length, 1);
  assert.equal((res2.stitched.match(/<h1>Architecture Overview<\/h1>/g) ?? []).length, 1);
  assert.ok(res2.stitched.endsWith('</section>\n```'));

  // 3. Truncated JSONL partial trailing line healed seamlessly
  const jsonlPart1 =
    '```structured-doc\n{"op":"begin","docId":"d1"}\n{"op":"insert","id":"b2","text":"Incomp';
  const jsonlPart2 =
    '{"op":"insert","id":"b2","text":"Incomplete line completed"}\n{"op":"commit","expectedBlocks":1}\n```';
  const res3 = stitchContinuationChunk(jsonlPart1, jsonlPart2, {
    structuredLanguages: new Set(['structured-doc']),
  });
  assert.equal(res3.repairedPartialJsonLine, true);
  assert.equal(
    res3.stitched,
    '```structured-doc\n{"op":"begin","docId":"d1"}\n{"op":"insert","id":"b2","text":"Incomplete line completed"}\n{"op":"commit","expectedBlocks":1}\n```',
  );

  // 4. Adjacent JSONL records without separating newline get clean newline boundary
  const jsonlNoNl1 = '```structured-doc\n{"op":"begin","docId":"d2"}';
  const jsonlNoNl2 = '{"op":"commit","expectedBlocks":0}\n```';
  const res4 = stitchContinuationChunk(jsonlNoNl1, jsonlNoNl2, {
    structuredLanguages: new Set(['structured-doc']),
  });
  assert.equal(
    res4.stitched,
    '```structured-doc\n{"op":"begin","docId":"d2"}\n{"op":"commit","expectedBlocks":0}\n```',
  );

  // 5. Trailing-newline seam preserved when incoming repeats anchor without newline before next record/line
  const seamExisting = '```structured-doc\n{"op":"begin","docId":"d3"}\n{"op":"insert","id":"blk-1"}\n';
  const seamIncoming = '{"op":"insert","id":"blk-1"}{"op":"commit","expectedBlocks":1}\n```';
  const res5 = stitchContinuationChunk(seamExisting, seamIncoming, {
    structuredLanguages: new Set(['structured-doc']),
  });
  assert.equal(res5.matchedOverlap, true);
  assert.equal(
    res5.stitched,
    '```structured-doc\n{"op":"begin","docId":"d3"}\n{"op":"insert","id":"blk-1"}\n{"op":"commit","expectedBlocks":1}\n```',
  );

  // 6. Exact duplicate tail without new content preserves original trailing newline cleanly
  const dupRes = stitchContinuationChunk('const alphaBetaGamma = 42;\n', 'const alphaBetaGamma = 42;');
  assert.equal(dupRes.matchedOverlap, true);
  assert.equal(dupRes.stitched, 'const alphaBetaGamma = 42;\n');
});

test('coalesceContinuedMessages stitches seamless continuation turns into the same assistant message', () => {
  const contPrompt1 = buildSeamlessContinuationPrompt({
    accumulatedText: '```html\n<main>\n  <h1>Hello World Banner</h1>\n',
    locale: 'zh-CN',
    attempt: 1,
    maxAttempts: 2,
  });
  const contPrompt2 = buildSeamlessContinuationPrompt({
    accumulatedText: '```html\n<main>\n  <h1>Hello World Banner</h1>\n  <p>Middle paragraph text</p>\n',
    locale: 'zh-CN',
    attempt: 2,
    maxAttempts: 2,
  });

  const coalesced = coalesceContinuedMessages([
    { role: 'user', content: 'Generate an HTML landing page', entry_id: 'u1' },
    { role: 'assistant', content: '```html\n<main>\n  <h1>Hello World Banner</h1>\n', entry_id: 'a1', parent_entry_id: 'u1' },
    { role: 'user', content: contPrompt1, entry_id: 'u2' },
    { role: 'assistant', content: '  <h1>Hello World Banner</h1>\n  <p>Middle paragraph text</p>\n', entry_id: 'a2' },
    { role: 'user', content: contPrompt2, entry_id: 'u3' },
    { role: 'assistant', content: '  <p>Middle paragraph text</p>\n</main>\n```', entry_id: 'a3' },
    { role: 'user', content: 'Now add a footer section', entry_id: 'u4' },
  ]);

  assert.equal(coalesced.length, 3);
  assert.equal(coalesced[0].entry_id, 'u1');
  assert.equal(coalesced[1].role, 'assistant');
  assert.equal(coalesced[1].entry_id, 'a3');
  assert.equal(coalesced[1].parent_entry_id, 'u1');
  assert.equal(coalesced[1].continuationCount, 2);
  assert.deepEqual(coalesced[1].mergedEntryIds, ['a1', 'u2', 'a2', 'u3', 'a3']);
  assert.equal(
    coalesced[1].content,
    '```html\n<main>\n  <h1>Hello World Banner</h1>\n  <p>Middle paragraph text</p>\n</main>\n```',
  );
  assert.equal(coalesced[2].entry_id, 'u4');
});

// ---------------------------------------------------------------------------
// 2. Universal Real-Time Streaming Code Artifacts & Zero-Script Preview
// ---------------------------------------------------------------------------

test('parseStreamingCodeArtifacts tracks open fences before closing ticks arrive and preserves truncated drafts', () => {
  // Partial opening line without newline should not emit a half-classified language while streaming
  assert.deepEqual(parseStreamingCodeArtifacts('Intro\n```ht', { isStreaming: true }), []);

  const inFlightHtml = [
    'Building your layout now:',
    '```html',
    '<!doctype html>',
    '<html><head><title>Metrics Console</title></head>',
    '<body>',
    '  <section class="hero">',
    '    <h1>Live System Overview</h1>',
    '    <p>Streaming in progress',
  ].join('\n');

  const liveArts = parseStreamingCodeArtifacts(inFlightHtml, {
    isStreaming: true,
    idPrefix: 'live-code-r1',
  });
  assert.equal(liveArts.length, 1);
  assert.equal(liveArts[0].id, 'live-code-r1-1');
  assert.equal(liveArts[0].language, 'html');
  assert.equal(liveArts[0].title, 'Metrics Console');
  assert.equal(liveArts[0].lineCount, 6);
  assert.equal(liveArts[0].isStreaming, true);
  assert.equal(liveArts[0].fenceClosed, false);
  assert.equal(liveArts[0].isTruncated, false);
  assert.equal(liveArts[0].latestSymbol, '<h1> Live System Overview');
  assert.equal(shouldCollapseCodeBlockToCard(liveArts[0]), true);

  // Same unclosed fence once stream stops becomes a preserved truncated draft (never disappears!)
  const truncatedArts = parseStreamingCodeArtifacts(inFlightHtml, {
    isStreaming: false,
    isTruncated: true,
    idPrefix: 'art-0',
  });
  assert.equal(truncatedArts.length, 1);
  assert.equal(truncatedArts[0].isStreaming, false);
  assert.equal(truncatedArts[0].fenceClosed, false);
  assert.equal(truncatedArts[0].isTruncated, true);
  assert.equal(shouldCollapseCodeBlockToCard(truncatedArts[0]), true);
});

test('parseStreamingCodeArtifacts handles multiple languages, info titles, symbols, and skips internal followup fences', () => {
  const multi = [
    '```tsx title="DashboardCard.tsx"',
    'export function DashboardCard() {',
    '  return <div>Metric</div>;',
    '}',
    '```',
    '',
    '```py',
    'def compute_budget(rows):',
    '    return sum(rows)',
    '```',
    '',
    '```veronica-followup',
    '{"question":"Next?","options":["A","B"]}',
    '```',
    '',
    '```structured-doc',
    '{"op":"begin","docId":"doc-9"}',
  ].join('\n');

  const arts = parseStreamingCodeArtifacts(multi, {
    isStreaming: true,
    structuredLanguages: new Set(['structured-doc']),
  });
  assert.equal(arts.length, 3);
  assert.equal(arts[0].language, 'tsx');
  assert.equal(arts[0].title, 'DashboardCard.tsx');
  assert.equal(arts[0].latestSymbol, 'function DashboardCard');
  assert.equal(arts[0].fenceClosed, true);
  assert.equal(arts[0].isStructuredPluginLanguage, false);
  assert.equal(shouldCollapseCodeBlockToCard(arts[0]), false);

  assert.equal(arts[1].language, 'py');
  assert.equal(arts[1].title, 'compute_budget.py');
  assert.equal(arts[1].latestSymbol, 'def compute_budget');

  assert.equal(arts[2].language, 'structured-doc');
  assert.equal(arts[2].isStructuredPluginLanguage, true);
  assert.equal(arts[2].isStreaming, true);
  assert.equal(arts[2].latestSymbol, 'begin · doc-9');

  assert.equal(extractArtifactTitle('md', '# Release Notes\nBody', 0), 'Release Notes');
  assert.equal(extractLatestActiveSymbol('css', '.card {\n  color: red;\n}\n@keyframes fadeIn {\n  from { opacity: 0; }'), '@keyframes fadeIn');
});

test('buildLivePreviewHtmlDocument strips scripts/event handlers defensively and closes partial SVG cleanly', () => {
  const hostileHtml =
    '<div onclick="alert(1)"><a href="javascript:alert(2)">x</a><script>evil()</script><h1>Safe</h1></div>';
  const safeHtml = buildLivePreviewHtmlDocument('html', hostileHtml);
  assert.doesNotMatch(safeHtml, /<script/i);
  assert.doesNotMatch(safeHtml, /\bonclick\s*=/i);
  assert.doesNotMatch(safeHtml, /javascript:/i);
  assert.match(safeHtml, /<h1>Safe<\/h1>/);

  const partialSvg = '<svg viewBox="0 0 200 100"><rect x="0" y="0" width="80" height="40" /><circle cx="50';
  const safeSvg = buildLivePreviewHtmlDocument('svg', partialSvg);
  assert.ok(safeSvg.trim().endsWith('</svg>'));
  assert.doesNotMatch(safeSvg, /<circle cx="50$/);
  assert.match(safeSvg, /<rect x="0" y="0" width="80" height="40" \/>/);
});

// ---------------------------------------------------------------------------
// 3. Skill Intent Scoring, Smart Auto-Bind / Nudge, and Model Routing Protection
// ---------------------------------------------------------------------------

test('evaluateSkillIntentMatches and resolveSubmitSkillIntent distinguish strong matches, auto-bind, and explicit nudge', () => {
  const layoutSkill = makeSkill({
    id: 'skill.layout.studio',
    slashCommand: '/layout',
    intentKeywords: ['排版画布', '交互推文', 'layout'],
  });
  const deckSkill = makeSkill({
    id: 'skill.slide.deck',
    slashCommand: '/deck',
    intentKeywords: ['ppt', '幻灯片', 'slide deck'],
  });

  const strongMatches = evaluateSkillIntentMatches([layoutSkill, deckSkill], '帮我写一篇交互推文并生成排版画布');
  assert.equal(strongMatches.length, 1);
  assert.equal(strongMatches[0].skill.id, 'skill.layout.studio');
  assert.equal(strongMatches[0].strength, 'strong');
  assert.ok(strongMatches[0].matchedKeywords.includes('交互推文'));
  assert.ok(strongMatches[0].matchedKeywords.includes('排版画布'));

  // With autoBindEnabled=false -> explicit nudge before falling back to plain chat
  const nudgeRes = resolveSubmitSkillIntent({
    activeSkill: null,
    skills: [layoutSkill, deckSkill],
    rawInput: '帮我写一篇交互推文',
    autoBindEnabled: false,
  });
  assert.equal(nudgeRes.action, 'nudge');
  assert.equal(nudgeRes.skill?.id, 'skill.layout.studio');

  // With autoBindEnabled=true -> seamless smart auto-bind
  const autoRes = resolveSubmitSkillIntent({
    activeSkill: null,
    skills: [layoutSkill, deckSkill],
    rawInput: '帮我写一篇交互推文',
    autoBindEnabled: true,
  });
  assert.equal(autoRes.action, 'auto_bind');
  assert.equal(autoRes.skill?.id, 'skill.layout.studio');

  // Once user explicitly chooses plain chat bypass for that prompt -> plain_chat
  const bypassRes = resolveSubmitSkillIntent({
    activeSkill: null,
    skills: [layoutSkill, deckSkill],
    rawInput: '帮我写一篇交互推文',
    autoBindEnabled: false,
    nudgeBypassedForPrompt: '帮我写一篇交互推文',
  });
  assert.equal(bypassRes.action, 'plain_chat');

  // Pure injected storage works with zero DOM globals (defaults to smart auto-bind ON, opt-out via '0')
  const mem = new Map<string, string>();
  const storage = {
    getItem: (k: string) => mem.get(k) ?? null,
    setItem: (k: string, v: string) => {
      mem.set(k, v);
    },
  };
  assert.equal(loadSmartAutoBindPref('t1:u1', storage), true);
  saveSmartAutoBindPref('t1:u1', false, storage);
  assert.equal(loadSmartAutoBindPref('t1:u1', storage), false);
  saveSmartAutoBindPref('t1:u1', true, storage);
  assert.equal(loadSmartAutoBindPref('t1:u1', storage), true);

  // Seamless cross-skill switching when a different skill is explicitly targeted (creation/conversion)
  const switchRes = resolveSubmitSkillIntent({
    activeSkill: layoutSkill,
    skills: [layoutSkill, deckSkill],
    rawInput: '再帮我做一个幻灯片 slide deck',
    autoBindEnabled: true,
  });
  assert.equal(switchRes.action, 'auto_bind');
  assert.equal(switchRes.skill?.id, 'skill.slide.deck');

  // Overlapping dictionary keywords, negations, quoted deletions, and explicit cross-skill conversions
  const articleSkill = makeSkill({
    id: 'skill.article.pub',
    slashCommand: '/pub',
    intentKeywords: ['公众号', '微信公众号', '公众号文章', '公众号推文', '微信文章'],
  });
  const cardNoteSkill = makeSkill({
    id: 'skill.card.note',
    slashCommand: '/note',
    intentKeywords: ['小红书', '小红书笔记', '小红书图文', '红书', '图文笔记'],
  });
  const pair = [articleSkill, cardNoteSkill];

  // Quoted deletion must NOT falsely switch skills
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: articleSkill,
      skills: pair,
      rawInput: '删掉最后一段里的“小红书”三个字',
      autoBindEnabled: true,
    }).skill?.id,
    'skill.article.pub',
  );
  // Negated style preference must NOT falsely switch skills
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: cardNoteSkill,
      skills: pair,
      rawInput: '不要公众号风格，标题再短一点',
      autoBindEnabled: true,
    }).skill?.id,
    'skill.card.note',
  );
  // Explicit conversion A -> B MUST switch to B despite overlapping substring keywords in A
  const convToB = resolveSubmitSkillIntent({
    activeSkill: articleSkill,
    skills: pair,
    rawInput: '把这篇微信公众号文章改成小红书笔记',
    autoBindEnabled: true,
  });
  assert.equal(convToB.action, 'auto_bind');
  assert.equal(convToB.skill?.id, 'skill.card.note');

  // Explicit conversion A -> B with adjective modifier MUST switch to B
  const convToBMod = resolveSubmitSkillIntent({
    activeSkill: articleSkill,
    skills: pair,
    rawInput: '把这篇微信公众号文章改成极简风的小红书笔记',
    autoBindEnabled: true,
  });
  assert.equal(convToBMod.action, 'auto_bind');
  assert.equal(convToBMod.skill?.id, 'skill.card.note');

  // Natural phrasing with topic between creation verb and skill keyword MUST switch cleanly
  const createWithTopic = resolveSubmitSkillIntent({
    activeSkill: articleSkill,
    skills: pair,
    rawInput: '帮我写一篇关于 AI 的小红书笔记',
    autoBindEnabled: true,
  });
  assert.equal(createWithTopic.action, 'auto_bind');
  assert.equal(createWithTopic.skill?.id, 'skill.card.note');

  // Topic vs format disambiguation: "关于小红书的公众号文章" targets article format whether
  // starting from null, active=article, OR active=cardNote (even with overlapping substring '红书'!).
  const topicVsFormatNull = resolveSubmitSkillIntent({
    activeSkill: null,
    skills: pair,
    rawInput: '帮我写一篇关于小红书的公众号文章',
    autoBindEnabled: true,
  });
  assert.equal(topicVsFormatNull.action, 'auto_bind');
  assert.equal(topicVsFormatNull.skill?.id, 'skill.article.pub');

  const topicVsFormatFromCard = resolveSubmitSkillIntent({
    activeSkill: cardNoteSkill,
    skills: pair,
    rawInput: '帮我写一篇关于小红书的公众号文章',
    autoBindEnabled: true,
  });
  assert.equal(topicVsFormatFromCard.action, 'auto_bind');
  assert.equal(topicVsFormatFromCard.skill?.id, 'skill.article.pub');

  // Round 2 adversarial regressions: multi-word quoted title edit, negated conversion verb,
  // negated overlapping compound keyword, and unquoted field edit must NEVER falsely bind/switch
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: articleSkill,
      skills: pair,
      rawInput: '把标题改成“小红书运营指南”',
      autoBindEnabled: true,
    }).skill?.id,
    'skill.article.pub',
  );
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: articleSkill,
      skills: pair,
      rawInput: '把标题改成小红书运营指南',
      autoBindEnabled: true,
    }).skill?.id,
    'skill.article.pub',
  );
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: articleSkill,
      skills: pair,
      rawInput: '不要改成小红书笔记',
      autoBindEnabled: true,
    }).skill?.id,
    'skill.article.pub',
  );
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: articleSkill,
      skills: pair,
      rawInput: '不要改成极简风的小红书笔记',
      autoBindEnabled: true,
    }).skill?.id,
    'skill.article.pub',
  );
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: null,
      skills: pair,
      rawInput: '不要微信公众号风格',
      autoBindEnabled: true,
    }).action,
    'plain_chat',
  );
  // Negated adjective inside a positive creation request MUST still auto-bind cleanly
  const negAdjPositiveTarget = resolveSubmitSkillIntent({
    activeSkill: null,
    skills: pair,
    rawInput: '写一篇不要太啰嗦的公众号文章',
    autoBindEnabled: true,
  });
  assert.equal(negAdjPositiveTarget.action, 'auto_bind');
  assert.equal(negAdjPositiveTarget.skill?.id, 'skill.article.pub');
  // Book-title quote mentioning another skill must not override the outer target format
  const quotedTitleOuterTarget = resolveSubmitSkillIntent({
    activeSkill: cardNoteSkill,
    skills: pair,
    rawInput: '写一篇《小红书爆款复盘》的公众号推文',
    autoBindEnabled: true,
  });
  assert.equal(quotedTitleOuterTarget.action, 'auto_bind');
  assert.equal(quotedTitleOuterTarget.skill?.id, 'skill.article.pub');

  // Explicit conversion B -> A MUST switch to A
  const convToA = resolveSubmitSkillIntent({
    activeSkill: cardNoteSkill,
    skills: pair,
    rawInput: '把这篇小红书笔记改成公众号文章',
    autoBindEnabled: true,
  });
  assert.equal(convToA.action, 'auto_bind');
  assert.equal(convToA.skill?.id, 'skill.article.pub');

  // Targeted current-doc edit referencing another keyword must stay pinned on activeSkill
  assert.equal(
    resolveSubmitSkillIntent({
      activeSkill: articleSkill,
      skills: pair,
      rawInput: '请基于 articleId="art_1"（当前 baseRevision=1），仅使用 replace 局部修改块 blk_1：补充一个小红书运营案例',
      autoBindEnabled: true,
    }).skill?.id,
    'skill.article.pub',
  );

  // Ordinary follow-up refinements stay locked onto the currently active skill
  const followUpRes = resolveSubmitSkillIntent({
    activeSkill: layoutSkill,
    skills: [layoutSkill, deckSkill],
    rawInput: '把第三段改短一点并切换成暖色调',
    autoBindEnabled: true,
  });
  assert.equal(followUpRes.action, 'use_active');
  assert.equal(followUpRes.skill?.id, 'skill.layout.studio');

  // Verify WorkspaceClient clears dismissedIntentForPrompt on New Chat & session switches
  const wsSrc = fs.readFileSync(
    path.join(WEB_ROOT, 'components/workspace/WorkspaceClient.tsx'),
    'utf8',
  );
  const newChatBlock = wsSrc.slice(
    wsSrc.indexOf('const handleStartNewChat = useCallback'),
    wsSrc.indexOf('const handleStartNewChat = useCallback') + 1400,
  );
  assert.ok(
    newChatBlock.includes("setDismissedIntentForPrompt('')") &&
      newChatBlock.includes('setPendingSkillNudge(null)') &&
      newChatBlock.includes("setNudgeBypassedForPrompt('')"),
    'handleStartNewChat must clear dismissedIntentForPrompt, pendingSkillNudge, and nudgeBypassedForPrompt',
  );
  assert.ok(
    wsSrc.includes('[selectedSessionId]'),
    'WorkspaceClient must reset transient intent dismissal on selectedSessionId change',
  );
  assert.match(
    wsSrc,
    /setPendingSkillNudge\(null\);\s*setDismissedIntentForPrompt\(''\);\s*setNudgeBypassedForPrompt\(''\);/,
    'dispatchTurn must reset pendingSkillNudge, dismissedIntentForPrompt, and nudgeBypassedForPrompt',
  );
});

test('routingHint.preferAutoRoute NEVER silently overrides an explicitly selected or live model with a stub fallback', () => {
  const AUTO = '__auto__';
  const offerings = [
    { model_id: 'deepseek-chat', provider_id: 'deepseek-live', tier: 'balanced', display_name: 'DeepSeek Chat' },
    { model_id: 'stub-echo', provider_id: 'local-stub', tier: 'stub', display_name: 'Stub Echo' },
  ];

  assert.equal(isStubOrFallbackModel('stub-echo', offerings), true);
  assert.equal(isStubOrFallbackModel('deepseek-chat', offerings), false);
  assert.equal(
    isAutoRoutePreviewDegraded({ matched: true, resolved_model: 'stub-echo' }, offerings),
    true,
  );
  assert.equal(
    isAutoRoutePreviewDegraded({ matched: false }, offerings),
    true,
  );

  // 1. User explicitly selected live model -> preferAutoRoute MUST NOT override on activate OR dispatch
  assert.equal(
    shouldApplySkillAutoRouteOnActivate({
      selectedModel: 'deepseek-chat',
      autoRouteSentinel: AUTO,
      userExplicitlySelectedModel: true,
      skillRoutingHint: { preferAutoRoute: true, taskTag: 'fast_triage' },
      offerings,
    }),
    false,
  );
  const explicitRes = resolveEffectiveTurnModel({
    selectedModel: 'deepseek-chat',
    autoRouteSentinel: AUTO,
    userExplicitlySelectedModel: true,
    skillRoutingHint: { preferAutoRoute: true, taskTag: 'fast_triage' },
    allowedModels: ['deepseek-chat', 'stub-echo'],
    offerings,
  });
  assert.equal(explicitRes.model, 'deepseek-chat');
  assert.equal(explicitRes.source, 'user_explicit');
  assert.equal(explicitRes.overrodeAutoRouteHint, true);

  // 2. Even without explicit click, a live selected model is preserved rather than hijacked by preferAutoRoute
  const preservedLive = resolveEffectiveTurnModel({
    selectedModel: 'deepseek-chat',
    autoRouteSentinel: AUTO,
    userExplicitlySelectedModel: false,
    skillRoutingHint: { preferAutoRoute: true },
    allowedModels: ['deepseek-chat', 'stub-echo'],
    offerings,
    routePreview: { matched: true, resolved_model: 'stub-echo' },
  });
  assert.equal(preservedLive.model, 'deepseek-chat');
  assert.equal(preservedLive.source, 'selected_live_preserved');

  // 3. When currently on a stub model AND auto-route resolves to a healthy live model -> auto-route applies cleanly
  assert.equal(
    shouldApplySkillAutoRouteOnActivate({
      selectedModel: 'stub-echo',
      autoRouteSentinel: AUTO,
      userExplicitlySelectedModel: false,
      skillRoutingHint: { preferAutoRoute: true },
      offerings,
      routePreview: { matched: true, resolved_model: 'deepseek-chat' },
    }),
    true,
  );
  const upgraded = resolveEffectiveTurnModel({
    selectedModel: 'stub-echo',
    autoRouteSentinel: AUTO,
    userExplicitlySelectedModel: false,
    skillRoutingHint: { preferAutoRoute: true },
    allowedModels: ['stub-echo', 'deepseek-chat'],
    offerings,
    routePreview: { matched: true, resolved_model: 'deepseek-chat' },
  });
  assert.equal(upgraded.model, AUTO);
  assert.equal(upgraded.source, 'skill_auto_route');
});

// ---------------------------------------------------------------------------
// 4. Security, Domain-Neutrality, Pure-TS SDK Guardrails & Component Wiring
// ---------------------------------------------------------------------------

test('platform helpers and workspace components obey domain-neutrality, pure-TS SDK rules, and zero-script preview invariants', () => {
  const pureHelpers = [
    'lib/workspace/streamingArtifacts.ts',
    'lib/workspace/autoContinue.ts',
    'lib/workspace/skillIntentRouting.ts',
  ];
  const workspaceComponents = [
    'components/workspace/WorkspaceClient.tsx',
    'components/workspace/ArtifactsPanel.tsx',
    'components/workspace/MarkdownMessage.tsx',
  ];
  const domainLeakRe = /\bwechat\b|\bxiaohongshu\b|\bredbook\b|DEFAULT_WECHAT_|requireClickWithTouchstart|spec-1\.7/i;

  for (const rel of pureHelpers) {
    const src = fs.readFileSync(path.join(WEB_ROOT, rel), 'utf8');
    assert.doesNotMatch(src, domainLeakRe, `Domain term leaked into ${rel}`);
    assert.doesNotMatch(src, /from\s+['"]next\//, `next/* import forbidden in pure helper ${rel}`);
    assert.doesNotMatch(src, /from\s+['"]react(?:-dom)?['"]/, `React import forbidden in pure helper ${rel}`);
    assert.doesNotMatch(src, /\bwindow\.|\bdocument\./, `Direct DOM global access forbidden in pure helper ${rel}`);
  }

  for (const rel of workspaceComponents) {
    const src = fs.readFileSync(path.join(WEB_ROOT, rel), 'utf8');
    assert.doesNotMatch(src, domainLeakRe, `Domain term leaked into ${rel}`);
  }

  // ArtifactsPanel strict zero-script live preview guard
  const artifactsSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/ArtifactsPanel.tsx'), 'utf8');
  assert.match(artifactsSrc, /data-testid="live-zero-script-preview-frame"/);
  assert.match(artifactsSrc, /sandbox=""/);
  assert.match(artifactsSrc, /referrerPolicy="no-referrer"/);
  assert.doesNotMatch(artifactsSrc, /allow-scripts/);
  assert.doesNotMatch(artifactsSrc, /allow-same-origin/);
  assert.match(artifactsSrc, /LIVE_PREVIEW_THROTTLE_MS\s*=\s*350/);
  assert.match(artifactsSrc, /data-testid="artifact-live-badge"/);
  assert.match(artifactsSrc, /data-testid="artifact-live-code-viewer"/);
  assert.match(artifactsSrc, /t\('artifacts\.splitTab'\)/);

  // MarkdownMessage draft extraction + live build progress card wiring
  const mdSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/MarkdownMessage.tsx'), 'utf8');
  assert.match(mdSrc, /parseStreamingCodeArtifacts/);
  assert.match(mdSrc, /LiveCodeProgressCard/);
  assert.match(mdSrc, /isTruncated\?:/);

  // WorkspaceClient bounded auto-continue, inline action bar, universal live code arbitration, and skill intent/routing wiring
  const wcSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/WorkspaceClient.tsx'), 'utf8');
  assert.match(wcSrc, /shouldAutoContinue\(/);
  assert.match(wcSrc, /stitchContinuationChunk\(/);
  assert.match(wcSrc, /coalesceContinuedMessages\(/);
  assert.match(wcSrc, /data-testid="truncated-turn-action-bar"/);
  assert.match(wcSrc, /data-testid="truncated-continue-btn"/);
  assert.match(wcSrc, /data-testid="truncated-concise-regen-btn"/);
  assert.match(wcSrc, /data-testid="auto-continue-stop-btn"/);
  assert.match(wcSrc, /data-testid="skill-intent-activation-bar"/);
  assert.match(wcSrc, /data-testid="skill-intent-nudge-bar"/);
  assert.match(wcSrc, /resolveEffectiveTurnModel\(/);
  assert.match(wcSrc, /shouldApplySkillAutoRouteOnActivate\(/);
  assert.match(wcSrc, /live-code::/);
  // Regression guards for continuation retry bar durability & stale work-order cleanup
  assert.match(
    wcSrc,
    /const stillTruncatedAfterRun =\s*accepted &&\s*\(lastStatusWasPartial \|\| \(!completedCleanly && Boolean\(stitchedBaseText\.trim\(\)\)\)\);/,
  );
  assert.match(wcSrc, /else if \(completedCleanly\) \{\s*delete continuationsRef\.current\[targetSessionId\];/);
});

// ---------------------------------------------------------------------------
// 5. Anti-Flicker Streaming Coalescing, Stable Live-to-History Handoff,
//    Clean User Bubble Display & Bounded Auto-Repair Wiring
// ---------------------------------------------------------------------------

test('liveArtifacts flush gate, reference-stable upsert, and live-to-history handoff avoid empty frames & duplicate replays', () => {
  // 1. Structural change (new record or state transition) flushes immediately
  assert.equal(
    shouldEmitLiveArtifactFlush({
      force: false,
      recordCount: 2,
      prevRecordCount: 1,
      stateSignature: 'a1:streaming:0',
      prevStateSignature: 'a1:streaming:0',
      partialLineSignature: 'a1:0:',
      prevPartialLineSignature: 'a1:0:',
      nowMs: 1005,
      lastFlushAtMs: 1000,
    }),
    true,
  );
  assert.equal(
    shouldEmitLiveArtifactFlush({
      force: false,
      recordCount: 2,
      prevRecordCount: 2,
      stateSignature: 'a1:closed:1',
      prevStateSignature: 'a1:streaming:0',
      partialLineSignature: 'a1:0:',
      prevPartialLineSignature: 'a1:0:',
      nowMs: 1005,
      lastFlushAtMs: 1000,
    }),
    true,
  );

  // 2. Identical artifact & partial line (e.g., post-fence prose streaming) NEVER flushes
  assert.equal(
    shouldEmitLiveArtifactFlush({
      force: false,
      recordCount: 2,
      prevRecordCount: 2,
      stateSignature: 'a1:closed:1',
      prevStateSignature: 'a1:closed:1',
      partialLineSignature: 'a1:0:',
      prevPartialLineSignature: 'a1:0:',
      nowMs: 9999,
      lastFlushAtMs: 1000,
    }),
    false,
  );

  // 3. Pure partialLine token growth is throttled cleanly to DEFAULT_LIVE_ARTIFACT_PARTIAL_THROTTLE_MS
  assert.equal(
    shouldEmitLiveArtifactFlush({
      force: false,
      recordCount: 2,
      prevRecordCount: 2,
      stateSignature: 'a1:streaming:0',
      prevStateSignature: 'a1:streaming:0',
      partialLineSignature: 'a1:18:{"op":"insert"',
      prevPartialLineSignature: 'a1:12:{"op":"ins',
      nowMs: 1050,
      lastFlushAtMs: 1000,
    }),
    false,
  );
  assert.equal(
    shouldEmitLiveArtifactFlush({
      force: false,
      recordCount: 2,
      prevRecordCount: 2,
      stateSignature: 'a1:streaming:0',
      prevStateSignature: 'a1:streaming:0',
      partialLineSignature: 'a1:18:{"op":"insert"',
      prevPartialLineSignature: 'a1:12:{"op":"ins',
      nowMs: 1000 + DEFAULT_LIVE_ARTIFACT_PARTIAL_THROTTLE_MS,
      lastFlushAtMs: 1000,
    }),
    true,
  );

  // 4. upsertLiveArtifactRunSnapshots preserves exact store reference on structurally equivalent snapshots
  const scope = {
    tenantId: 't1',
    principalId: 'u1',
    sessionId: 's1',
    appId: '__tenant__',
    branchLeafId: 'leaf-1',
    bindingRev: 1,
    authGen: 1,
  };
  const langs = new Set(['structured-doc']);
  const parser = new StructuredStreamParser(langs, { idPrefix: 'live-r1' });
  parser.push('```structured-doc\n{"op":"begin","docId":"d1","baseRevision":0}\n{"op":"insert","id":"b1","text":"hi"}\n');
  const arts1 = parser.getArtifacts();
  let store = beginLiveArtifactRun({}, scope, 'r1');
  store = upsertLiveArtifactRunSnapshots(store, scope, 'r1', arts1, 'live_stream');
  const storeAfterNoOp = upsertLiveArtifactRunSnapshots(store, scope, 'r1', parser.getArtifacts(), 'live_stream');
  assert.equal(storeAfterNoOp, store, 'No-op upsert must preserve LiveArtifactStore reference');

  // 5. Live -> settling -> history handoff never drops to empty [] and deduplicates normalized CRLF/whitespace
  parser.push('{"op":"commit"}\n```\n');
  parser.finalize('closed');
  const closedArts = parser.getArtifacts();
  store = upsertLiveArtifactRunSnapshots(store, scope, 'r1', closedArts, 'settling');
  store = markLiveArtifactRunSettling(store, scope, 'r1', 'completed');
  const settlingLive = selectScopedLiveArtifacts(store, scope, langs);
  assert.equal(settlingLive.length, 1);

  // Before history finishes loading: settling live snapshot stays visible (no empty-frame flash!)
  const preHistoryMerged = mergeScopedLiveAndHistoryArtifacts([], settlingLive);
  assert.equal(preHistoryMerged.length, 1);
  assert.equal(preHistoryMerged, settlingLive);

  // Once history hydrates (even with CRLF/trailing whitespace differences) AND settling bucket
  // has been rebound onto the committed leaf: deduped cleanly via trailing-suffix match
  const reboundStore = rebindSettlingLiveArtifactBranch(store, scope, 'leaf-2', 'r1');
  const reboundLive = selectScopedLiveArtifacts(
    reboundStore,
    { ...scope, branchLeafId: 'leaf-2' },
    langs,
  );
  assert.equal(reboundLive.length, 1);
  assert.equal(reboundLive[0].reboundToCommittedLeaf, true);

  const historySnap = toLiveArtifactSnapshot(
    {
      ...closedArts[0],
      id: 'hist-entry-1-1',
      rawContent: closedArts[0].rawContent.replace(/\n/g, '\r\n') + '\r\n',
    },
    { source: 'history', runId: null, branchLeafId: 'leaf-2' },
  );
  const historyArr = [historySnap];
  const postHistoryMerged = mergeScopedLiveAndHistoryArtifacts(historyArr, reboundLive);
  assert.equal(postHistoryMerged, historyArr, 'Settled rebound handoff must reuse history array without duplicating live snapshot');
  assert.equal(postHistoryMerged.length, 1);

  // 6. CAP-04 fail-closed counterexample (P1-04): Turn 1 committed doc with rawContent X,
  //    followed by a NEW Turn 2 with IDENTICAL rawContent X that is interrupted OR pre-rebind
  //    conflict MUST NEVER be elided against Turn 1's history (canExportCommitted MUST stay false!).
  const minimalAdapter: StructuredDocumentAdapter<{ title: string }, { id: string; text: string }> = {
    language: 'structured-doc',
    maxEntities: 32,
    resolveDocumentId: (rec, fallback) =>
      typeof rec.docId === 'string' && rec.docId ? rec.docId : fallback,
    createInitialMeta: () => ({ title: '' }),
    cloneMeta: (m) => ({ ...m }),
    applyMetaRecord: (m, rec) => ({
      title: typeof rec.title === 'string' ? rec.title : m.title,
    }),
    parseEntity: (rec, fallback) =>
      typeof rec.text === 'string'
        ? { id: typeof rec.id === 'string' ? rec.id : fallback, text: rec.text }
        : null,
  };
  const committedState = reduceStructuredDocumentSnapshots(historyArr, minimalAdapter);
  assert.equal(committedState.status, 'committed');
  assert.equal(committedState.canExportCommitted, true);

  // 6a. Interrupted Turn 2 with identical rawContent MUST NOT be masked by Turn 1 history
  const interruptedTurn2 = toLiveArtifactSnapshot(
    {
      ...closedArts[0],
      id: 'live-r2-1',
      state: 'interrupted',
      fenceClosed: false,
    },
    { source: 'interrupted', runId: 'r2', branchLeafId: 'leaf-2' },
  );
  const mergedWithInterrupted = mergeScopedLiveAndHistoryArtifacts(historyArr, [interruptedTurn2]);
  assert.equal(mergedWithInterrupted.length, 2, 'Interrupted live snapshot must never be elided against prior history');
  const interruptedState = reduceStructuredDocumentSnapshots(mergedWithInterrupted, minimalAdapter);
  assert.equal(interruptedState.canExportCommitted, false, 'CAP-04 fail-closed: interrupted Turn 2 must block export');

  // 6b. Pre-rebind settling Turn 2 with identical rawContent (baseRevision=0 conflict against rev 1!)
  //     MUST NOT be elided against Turn 1 history before Turn 2 is persisted
  let conflictStore = beginLiveArtifactRun({}, { ...scope, branchLeafId: 'leaf-2' }, 'r2-conflict');
  conflictStore = upsertLiveArtifactRunSnapshots(
    conflictStore,
    { ...scope, branchLeafId: 'leaf-2' },
    'r2-conflict',
    closedArts,
    'settling',
  );
  const preRebindConflictLive = selectScopedLiveArtifacts(
    conflictStore,
    { ...scope, branchLeafId: 'leaf-2' },
    langs,
  );
  assert.equal(preRebindConflictLive[0].reboundToCommittedLeaf, false);
  const mergedWithPreRebindConflict = mergeScopedLiveAndHistoryArtifacts(
    historyArr,
    preRebindConflictLive,
  );
  assert.equal(
    mergedWithPreRebindConflict.length,
    2,
    'Pre-rebind settling Turn 2 with identical rawContent must not be elided against Turn 1 history',
  );
  const conflictState = reduceStructuredDocumentSnapshots(mergedWithPreRebindConflict, minimalAdapter);
  assert.equal(conflictState.status, 'conflict');
  assert.equal(conflictState.canExportCommitted, false);

  // 6c. Closed-fence `interrupted` Turn 2 WITHOUT explicit baseRevision (identical content to Turn 1)
  //     MUST stay `interrupted` and `canExportCommitted === false` (P1-04 Round 2 counterexample!)
  const parserNoRev = new StructuredStreamParser(langs, { idPrefix: 'live-norev' });
  parserNoRev.push('```structured-doc\n{"op":"begin","docId":"d-norev"}\n{"op":"insert","id":"b1","text":"hello"}\n{"op":"commit"}\n```\n');
  parserNoRev.finalize('closed');
  const closedNoRev = parserNoRev.getArtifacts()[0];
  const histNoRev = [
    toLiveArtifactSnapshot(
      { ...closedNoRev, id: 'hist-norev-1' },
      { source: 'history', runId: null, branchLeafId: 'leaf-10' },
    ),
  ];
  assert.equal(reduceStructuredDocumentSnapshots(histNoRev, minimalAdapter).canExportCommitted, true);

  const closedFenceInterrupted = toLiveArtifactSnapshot(
    { ...closedNoRev, id: 'live-norev-2', state: 'closed', fenceClosed: true },
    { source: 'interrupted', runId: 'r-int', branchLeafId: 'leaf-10' },
  );
  const mergedClosedInterrupted = mergeScopedLiveAndHistoryArtifacts(histNoRev, [closedFenceInterrupted]);
  assert.equal(mergedClosedInterrupted.length, 2, 'Closed-fence interrupted snapshot must never be elided');
  const closedInterruptedState = reduceStructuredDocumentSnapshots(mergedClosedInterrupted, minimalAdapter);
  assert.equal(closedInterruptedState.status, 'interrupted');
  assert.equal(closedInterruptedState.canExportCommitted, false);

  // 6d. Pre-rebind settling snapshot WITHOUT explicit baseRevision MUST stay provisional non-exportable
  let preRebindNoRevStore = beginLiveArtifactRun({}, { ...scope, branchLeafId: 'leaf-10' }, 'r-set');
  preRebindNoRevStore = upsertLiveArtifactRunSnapshots(
    preRebindNoRevStore,
    { ...scope, branchLeafId: 'leaf-10' },
    'r-set',
    [closedNoRev],
    'settling',
  );
  const preRebindNoRevLive = selectScopedLiveArtifacts(
    preRebindNoRevStore,
    { ...scope, branchLeafId: 'leaf-10' },
    langs,
  );
  const mergedPreRebindNoRev = mergeScopedLiveAndHistoryArtifacts(histNoRev, preRebindNoRevLive);
  assert.equal(mergedPreRebindNoRev.length, 2, 'Pre-rebind settling snapshot must not be elided');
  const preRebindNoRevState = reduceStructuredDocumentSnapshots(mergedPreRebindNoRev, minimalAdapter);
  assert.equal(preRebindNoRevState.status, 'commit_received');
  assert.equal(preRebindNoRevState.canExportCommitted, false);

  // 6e. Settling snapshot with omitted/undefined `reboundToCommittedLeaf` flag MUST NOT be elided
  //     AND MUST stay provisional non-exportable (`commit_received`, `canExportCommitted === false`,
  //     committed revision unchanged) rather than committing early!
  const unflaggedSettling = toLiveArtifactSnapshot(
    { ...closedNoRev, id: 'live-unflagged-1', state: 'closed', fenceClosed: true },
    { source: 'settling', runId: 'r-unflagged', branchLeafId: 'leaf-10' },
  );
  assert.equal(unflaggedSettling.reboundToCommittedLeaf, undefined);
  const mergedUnflagged = mergeScopedLiveAndHistoryArtifacts(histNoRev, [unflaggedSettling]);
  assert.equal(
    mergedUnflagged.length,
    2,
    'Settling snapshot without explicit reboundToCommittedLeaf === true must never be elided',
  );
  const unflaggedState = reduceStructuredDocumentSnapshots(mergedUnflagged, minimalAdapter);
  assert.equal(unflaggedState.status, 'commit_received');
  assert.equal(unflaggedState.canExportCommitted, false);
  assert.equal(unflaggedState.committed?.revision, 1);

  // 6f. Closed-fence `live_stream` snapshot (before turn end/rebind) MUST stay provisional non-exportable
  //     until rebound/history hydrates (eliminates true -> false -> true export flicker & early commit!)
  const closedLiveStream = toLiveArtifactSnapshot(
    { ...closedNoRev, id: 'live-closed-stream-1', state: 'closed', fenceClosed: true },
    { source: 'live_stream', runId: 'r-live-closed', branchLeafId: 'leaf-10' },
  );
  const mergedClosedLive = mergeScopedLiveAndHistoryArtifacts(histNoRev, [closedLiveStream]);
  assert.equal(mergedClosedLive.length, 2);
  const closedLiveState = reduceStructuredDocumentSnapshots(mergedClosedLive, minimalAdapter);
  assert.equal(closedLiveState.status, 'commit_received');
  assert.equal(closedLiveState.canExportCommitted, false);
  assert.equal(closedLiveState.committed?.revision, 1);

  // 7. R4-P1-01: Continuing a truncated turn whose structured fence ALREADY closed before trailing
  //    prose truncated MUST exclude the continued leaf from priorBranchSnapshots so candidate
  //    evaluation sees revision === 1 (matching persisted coalesced history, zero revision drift!).
  const truncatedClosedTurn = [
    '```structured-doc',
    '{"op":"begin","docId":"doc-prose-cut"}',
    '{"op":"insert","id":"b1","text":"Complete block"}',
    '{"op":"commit"}',
    '```',
    'Here is a summary that got cut mid-sent',
  ].join('\n');
  const continuationProse = 'ence and finishes cleanly now.';
  const persistedMessagesBeforeContinue = [
    { role: 'user', content: 'Draft doc', entry_id: 'u-cut' },
    { role: 'assistant', content: truncatedClosedTurn, entry_id: 'a-cut', parent_entry_id: 'u-cut' },
  ];
  const filteredPrior = excludeContinuedLeafFromMessages(persistedMessagesBeforeContinue, 'a-cut');
  assert.equal(filteredPrior.length, 1);
  assert.equal(filteredPrior[0].entry_id, 'u-cut');

  // Re-parse stitched continuation pass cleanly with empty prior (since 'a-cut' was excluded)
  const stitchedTurn = stitchContinuationChunk(truncatedClosedTurn, continuationProse, {
    structuredLanguages: langs,
  }).stitched;
  const stitchedParser = new StructuredStreamParser(langs, { idPrefix: 'live-cont' });
  stitchedParser.push(stitchedTurn);
  stitchedParser.finalize('closed');
  const candidateSnaps = stitchedParser.getArtifacts().map((art) =>
    toLiveArtifactSnapshot(art, { source: 'history', runId: 'r-cont', branchLeafId: 'a-cut' }),
  );
  const candidateState = reduceStructuredDocumentSnapshots(candidateSnaps, minimalAdapter);
  assert.equal(candidateState.status, 'committed');
  assert.equal(candidateState.committed?.revision, 1, 'Candidate revision must stay 1 without double-counting continued leaf');
});

test('Workspace host wires anti-flicker memoization, clean user bubbles, session titles, and bounded auto-repair', () => {
  const wcSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/WorkspaceClient.tsx'), 'utf8');
  const hostSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/InspectorPanelHost.tsx'), 'utf8');
  const panelHostSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/PluginPanelHost.tsx'), 'utf8');
  const mdSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/MarkdownMessage.tsx'), 'utf8');
  const treeSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/BranchTreeGraph.tsx'), 'utf8');

  // Host-side streaming anti-flicker invariants
  assert.match(panelHostSrc, /export const PluginPanelRenderer = React\.memo\(/);
  assert.match(hostSrc, /export const InspectorPanelHost = React\.memo\(/);
  assert.match(hostSrc, /stabilizePanelArtifacts\(/);
  assert.match(mdSrc, /export const MarkdownMessage = React\.memo\(/);
  assert.match(wcSrc, /const EMPTY_DELIVERIES: Delivery\[\] = \[\];/);
  assert.match(wcSrc, /scheduleDeltaUiFlush\(/);
  assert.match(wcSrc, /shouldEmitLiveArtifactFlush\(/);
  assert.match(wcSrc, /mergeScopedLiveAndHistoryArtifacts\(/);

  // Clean user bubble + secondary leak closures (copy/reuse/edit/regenerate/HITL/BranchTree/sessionTitle)
  assert.match(wcSrc, /parseSkillTurnPromptForDisplay\(/);
  assert.match(wcSrc, /data-testid="user-bubble-skill-badge"/);
  assert.match(wcSrc, /data-testid="auto-repair-turn-pill"/);
  assert.match(wcSrc, /copyText=\{cleanUserText\}/);
  assert.match(wcSrc, /buildSkillTurnPrompt\(resolvedSkill, userBody, effectiveIntake, locale, \{\s*customNote: customSkillNote,/);
  assert.match(treeSrc, /parseSkillTurnPromptForDisplay\(/);

  // Session title extraction cleanly unwraps both new envelopes and legacy [Skill: ...] + outputHint prompts
  const envelopePrompt = formatSkillTurnEnvelope({
    skillName: 'Editorial Brief',
    slashCommand: '/brief',
    userInput: '帮我写一篇关于 AI 智能体架构演进的深度长文',
    locale: 'zh-CN',
    outputHint: 'Output strictly ```structured-doc JSONL with {"op":"begin"} and {"op":"commit"}.',
  });
  const titleFromEnvelope = distillSemanticSessionTitle(envelopePrompt);
  assert.match(titleFromEnvelope, /AI 智能体架构演进/);
  assert.doesNotMatch(titleFromEnvelope, /structured-doc|Skill:|veronica_skill/i);

  const legacyPrompt = [
    '[Skill: 交互文档创作 (/doc)]',
    '',
    '输出协议：请严格输出 ```structured-doc JSONL 代码块，包含 {"op":"begin"}、{"op":"insert"} 与 {"op":"commit"}。严禁输出 script 标签。',
    '',
    'User request:',
    '总结 2026 年企业级多智能体治理落地路线',
  ].join('\n');
  const titleFromLegacy = distillSemanticSessionTitle(legacyPrompt);
  assert.match(titleFromLegacy, /2026 年企业级多智能体治理落地路线/);
  assert.doesNotMatch(titleFromLegacy, /输出协议|structured-doc|Skill:/i);

  // Bounded auto-repair loop & UI wiring in WorkspaceClient (including P1-01..P1-06 & P2-02..P2-03 security/state guards)
  assert.match(wcSrc, /evaluateStructuredDeliveries\(/);
  assert.match(wcSrc, /shouldAutoRepairDelivery\(/);
  assert.match(wcSrc, /formatAutoRepairTurnPrompt\(/);
  assert.match(wcSrc, /data-testid="auto-repair-status-bar"/);
  assert.match(wcSrc, /data-testid="auto-repair-stop-btn"/);
  assert.match(wcSrc, /isAutoRepairTurnPrompt\(/);
  assert.match(wcSrc, /if \(hitlApproved && !isRepairPass\)/, 'P1-01: repair pass must never inherit HITL approval header');
  assert.match(wcSrc, /isRepairPass\s*\?\s*\{\s*allowed_tools: \[\],/, 'P1-01: repair pass must send empty allowed_tools and omit tools/autonomous');
  assert.match(wcSrc, /const STANDALONE_CONTINUATION_RE =/, 'R5-P2-01: standalone continuation regex avoids swallowing extra instructions');
  assert.match(wcSrc, /const executeTruncatedContinuation = useCallback\(/, 'R3-P1-02: unified continuation executor shared by inline button and composer continue');
  assert.match(wcSrc, /if \(activeTruncated\?\.isRepairPass\) \{\s*if \(hasAttachments\)/, 'R3-P1-02: repair lineage & attachment rejection runs before normal attachment path');
  assert.match(wcSrc, /parseAutoRepairTurnPrompt\(/, 'R5-P1-02: persisted repair continuation recovers actual attempt & caps further auto-repairs');
  assert.match(wcSrc, /BUILTIN_MEMORY_TOOL_NAMES,\s*BUILTIN_PLANNER_TOOL_NAMES,/, 'R7-P1: WorkspaceClient imports shared BUILTIN_MEMORY_TOOL_NAMES from studio.policy');
  assert.match(
    wcSrc,
    /const persistedCap = Math\.max\(\s*DEFAULT_MAX_AUTO_REPAIRS,\s*parsedPersistedRepair\.maxAttempts \?\? DEFAULT_MAX_AUTO_REPAIRS,\s*\);/,
    'R7-P2: composer persisted repair continuation enforces >= DEFAULT_MAX_AUTO_REPAIRS cap',
  );
  assert.match(
    wcSrc,
    /const persistedCap = parsedImmediateRepair\s*\?\s*Math\.max\(\s*DEFAULT_MAX_AUTO_REPAIRS,\s*parsedImmediateRepair\.maxAttempts \?\? DEFAULT_MAX_AUTO_REPAIRS,\s*\)\s*:\s*undefined;/,
    'R7-P2: inline Continue button persisted repair continuation enforces >= DEFAULT_MAX_AUTO_REPAIRS cap',
  );

  // Server-side HITL expansion for enable_memory (R7-P1)
  assert.deepEqual(BUILTIN_MEMORY_TOOL_NAMES, ['memory_search', 'memory_save', 'memory_delete']);
  assert.deepEqual(
    findGatedToolsInPayload({ enable_memory: true }, ['memory_delete']),
    ['memory_delete'],
    'R7-P1: findGatedToolsInPayload must detect gated memory tools when enable_memory === true',
  );
  assert.deepEqual(
    findGatedToolsInPayload({ enable_memory: false }, ['memory_delete']),
    [],
    'R7-P1: findGatedToolsInPayload must not trigger when enable_memory is false',
  );

  // Persisted 1/1 repair envelope conservative cap (R7-P2)
  const persistedSingleRepairPrompt = formatAutoRepairTurnPrompt({
    repairPrompt: 'Fix missing cover section and commit valid JSONL.',
    locale: 'zh-CN',
    attempt: 1,
    maxAttempts: 1,
    reasonCode: 'missing_cover',
    language: 'structured-doc',
  });
  const parsedSingleRepair = parseAutoRepairTurnPrompt(persistedSingleRepairPrompt);
  assert.ok(parsedSingleRepair, 'persisted 1/1 repair prompt must parse cleanly');
  assert.equal(parsedSingleRepair.attempt, 1);
  assert.equal(parsedSingleRepair.maxAttempts, 1);
  const persistedSingleCap = Math.max(
    DEFAULT_MAX_AUTO_REPAIRS,
    parsedSingleRepair.maxAttempts ?? DEFAULT_MAX_AUTO_REPAIRS,
  );
  assert.ok(persistedSingleCap >= DEFAULT_MAX_AUTO_REPAIRS);
  const capDecision = shouldAutoRepairDelivery({
    turnCompletedCleanly: true,
    cancelled: false,
    errored: false,
    evaluation: {
      status: 'repairable',
      language: 'structured-doc',
      reasonCode: 'missing_cover',
      summary: 'still missing cover',
      repairPrompt: 'Fix missing cover section and commit valid JSONL.',
    },
    attemptsUsed: persistedSingleCap,
    maxAttempts: DEFAULT_MAX_AUTO_REPAIRS,
  });
  assert.equal(capDecision.shouldRepair, false);
  assert.equal(capDecision.reason, 'cap_reached');
  const recoverySrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/useTurnRecovery.ts'), 'utf8');
  assert.match(recoverySrc, /req\.continuationOpts/, 'R5-P1-01: HITL approval forwards continuationOpts into executeStreamingTurn');
  assert.match(wcSrc, /excludeContinuedLeafFromMessages\(/, 'R4-P1-01: continued truncated leaf excluded from priorBranchSnapshots');
  assert.match(wcSrc, /initialAutoRepairAttempts:/, 'NEW-P1-01: manual repair continuation inherits monotonic attempt count & fingerprint');
  assert.match(wcSrc, /const turnTrulyClean =\s*taskOutcome === 'completed' &&\s*gatePassedExplicit &&\s*!executionWarning/, 'P1-02: auto-repair requires positive completed outcome + completion_gate.passed === true');
  assert.match(wcSrc, /Number\.isInteger\(detRes\.data\.version\) &&\s*Number\.isInteger\(treeRes\.data\.version\)/, 'P1-03: authoritative history cache must validate integer versions');
  assert.match(wcSrc, /capabilityPolicyStatus === 'ready' &&\s*latestLoadedHistoryRef\.current\?\.authoritative === true/, 'P1-03: authoritative prior history requires ready capability policy + validated cache');
  assert.match(wcSrc, /if \(evaluated && evaluated\.evaluation\.status !== 'ready'\) \{\s*repairFailed = true;\s*executionWarning = true;\s*\}/, 'R3-P2-01: unready/exhausted auto-repair marks repairFailed + executionWarning');
  assert.match(wcSrc, /const backgroundSucceeded =\s*completedCleanly &&\s*!repairFailed &&\s*!stillTruncatedAfterRun &&\s*finalStage !== 'warning';/, 'R3-P2-01: background truncation, warning, or repair failure must not report done');
  assert.match(wcSrc, /data-testid="hitl-full-payload-details"/, 'P1-05: HITL dialog must expose full inspectable wire prompt');
  assert.match(wcSrc, /pendingHitl\.skillInvocation &&/, 'P1-05: HITL dialog must also inspect tenant skill_invocation metadata');
  assert.match(wcSrc, /reconstructSkillIntakeAnswers\(/, 'P1-05: regenerate/retry must reconstruct original intake answers');
  assert.match(wcSrc, /formatPreservedAttachmentsBlock\(/, 'P1-05: regenerate/retry must preserve attachment references');
  assert.match(wcSrc, /overrideBranchLeafId: postSwitchLeafId/, 'P1-06: regenerate must pass post-switch branch leaf explicitly');
  assert.match(wcSrc, /skipSlashCommandMatch: true/, 'NEW-P2-01: regenerate/retry must skip slash command re-parsing');
  assert.match(wcSrc, /let currentParserPrefix = isRepairPass/, 'NEW-P1-01: repair pass parser prefix must stay distinct from Turn 1');
  assert.match(wcSrc, /if \(\(isContinuationPass \|\| isRepairContinuationPass\) && accepted\)/, 'NEW-P2-02: repair continuation HTTP failure must preserve partial repair draft');
  assert.match(wcSrc, /workOrderId: currentWorkOrderId/, 'P2-03: truncation tracking must save currentWorkOrderId');
  const treeHookSrc = fs.readFileSync(path.join(WEB_ROOT, 'components/workspace/useSessionTree.ts'), 'utf8');
  assert.match(treeHookSrc, /reloadResult\.consistent !== false &&/, 'P1-06: handleSwitchBranch must fail closed when reload is inconsistent or leaf mismatches');

  // Zero residual transition-all or @next/next comments across workspace components (P2-07)
  for (const rel of [
    'components/workspace/LiveActionHUD.tsx',
    'components/workspace/ReplayScrubberBar.tsx',
    'components/workspace/FilePreviewPane.tsx',
    'components/workspace/ArtifactDeliveryCard.tsx',
    'components/workspace/ModelIcon.tsx',
    'components/workspace/ArtifactsPanel.tsx',
  ]) {
    const src = fs.readFileSync(path.join(WEB_ROOT, rel), 'utf8');
    assert.doesNotMatch(src, /transition-all/, `Forbidden transition-all in ${rel}`);
    assert.doesNotMatch(src, /@next\/next/, `Obsolete @next/next comment in ${rel}`);
  }

  // i18n parity for new auto-repair keys & zero internal version jargon
  const enKeys = Object.keys(enMessages).sort();
  const zhKeys = Object.keys(zhCnMessages).sort();
  assert.deepEqual(enKeys, zhKeys, 'en.ts and zh-CN.ts must maintain 100% key parity');
  for (const key of [
    'workspace.autoRepair.running',
    'workspace.autoRepair.runningWithReason',
    'workspace.autoRepair.stop',
    'workspace.autoRepair.completedPill',
    'workspace.autoRepair.completedPillSimple',
  ] as const) {
    assert.ok(enMessages[key], `Missing en i18n key ${key}`);
    assert.ok(zhCnMessages[key], `Missing zh-CN i18n key ${key}`);
  }
});
