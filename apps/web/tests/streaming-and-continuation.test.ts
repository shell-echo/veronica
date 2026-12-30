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

  // Pure injected storage works with zero DOM globals
  const mem = new Map<string, string>();
  const storage = {
    getItem: (k: string) => mem.get(k) ?? null,
    setItem: (k: string, v: string) => {
      mem.set(k, v);
    },
  };
  assert.equal(loadSmartAutoBindPref('t1:u1', storage), false);
  saveSmartAutoBindPref('t1:u1', true, storage);
  assert.equal(loadSmartAutoBindPref('t1:u1', storage), true);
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
