import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  StructuredStreamParser,
  parseStructuredStreamText,
  projectReadableProseForCopy,
  projectStructuredMessageSegments,
} from '../lib/workspace/structuredStream.ts';
import {
  beginLiveArtifactRun,
  evictLiveArtifactsBySession,
  evictLiveArtifactsOutsideIdentity,
  selectScopedLiveArtifacts,
  toLiveArtifactSnapshot,
  upsertLiveArtifactRunSnapshots,
  type LiveArtifactScopeIdentity,
} from '../lib/workspace/liveArtifacts.ts';
import { defineStudioConfig } from '../plugins/registry.ts';
import {
  WECHAT_ARTICLE_LANGUAGE,
  WECHAT_THEMES,
  cleanText,
  computeChartBarMetrics,
  parseSafeFiniteNumber,
  parseWeChatBlock,
} from '../plugins/wechat/articleSchema.ts';
import {
  computeWeChatArticleScopeKey,
  reduceWeChatSnapshots,
} from '../plugins/wechat/reducer.ts';
import {
  compileWeChatArticle,
  resolveStaticFlipBadge,
  resolveStaticPreservedHint,
} from '../plugins/wechat/compiler.ts';
import {
  computeBadgeLayout,
  isWellFormedUnicode,
  layoutSvgText,
  safeTruncateText,
  splitGraphemes,
} from '../plugins/wechat/svgTextLayout.ts';
import {
  findPlainTextMarkdownTriggers,
  hasTextInsideGradientContainer,
  validateWeChatCompilation,
  validateWeChatExportPayload,
  verifyCompiledSmilSafety,
} from '../plugins/wechat/validator.ts';

const LANGS = new Set<string>([WECHAT_ARTICLE_LANGUAGE]);

const SAMPLE_TURN_1 = [
  '先为你搭建封面与互动模块。',
  '',
  '```wechat-article',
  '{"op":"begin","schema":1,"articleId":"art_demo","baseRevision":0,"theme":"editorial-indigo"}',
  '{"op":"meta","title":"企业级智能体的安全护栏","author":"Veronica编辑部","digest":"用声明式架构构建合规又酷炫的公众号推文"}',
  '{"op":"insert","id":"blk_hero","type":"hero","kicker":"DEEP DIVE","headline":"告别脆弱排版","subtitle":"声明式编译 × 微信官方规范","badge":"互动版"}',
  '{"op":"insert","id":"blk_p1","type":"paragraph","text":"第一段正文内容。","lead":true}',
  '{"op":"appendText","id":"blk_p1","delta":"追加流式句尾。"}',
  '{"op":"insert","id":"blk_flip1","type":"flip_card","frontBadge":"点击翻卡","frontTitle":"为什么不能裸写 SVG？","backBadge":"揭晓","backTitle":"微信会清洗 id 与脚本","backBody":"自包含 SMIL 动画配合确定性编译才能稳定交付。"}',
  '{"op":"insert","id":"blk_exp1","type":"expand_drawer","prompt":"点击展开合规细节","expandedTitle":"官方规范要点","expandedBody":"禁用负外边距遮挡，确保双端 touchstart 与 click 触发。"}',
  '{"op":"insert","id":"blk_quiz1","type":"quiz_card","question":"微信图文支持以下哪项？","options":[{"label":"内联样式与白名单 SMIL","feedback":"完全正确","isCorrect":true},{"label":"外部 JS 脚本","feedback":"微信会直接清空脚本"}],"explanation":"公众号正文禁用 JS，仅支持白名单内联样式与受限 SVG 动画。"}',
  '{"op":"insert","id":"blk_deck1","type":"swipe_deck","cards":[{"tag":"01","title":"响应式优先","body":"避免固定像素宽度溢出"},{"tag":"02","title":"暗黑模式原生","body":"文字避免使用渐变背景"}]}',
  '{"op":"insert","id":"blk_chart1","type":"svg_chart","title":"完读率对比","kind":"bar","items":[{"label":"传统长图","value":34,"max":100,"unit":"%"},{"label":"互动推文","value":82,"max":100,"unit":"%","highlight":true}]}',
  '{"op":"commit","expectedBlocks":7}',
  '```',
  '',
  '已完成初稿！',
].join('\n');

describe('Generic Structured Stream Parser & Message Projection', () => {
  it('produces identical AST regardless of arbitrary SSE chunk splitting or CRLF', () => {
    const crlf = SAMPLE_TURN_1.replace(/\n/g, '\r\n');
    const baseline = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: false });
    assert.equal(baseline.length, 1);
    assert.equal(baseline[0].state, 'closed');
    assert.equal(baseline[0].hasCommit, true);
    assert.equal(baseline[0].records.length, 11);

    for (const chunkSize of [1, 3, 7, 29]) {
      const parser = new StructuredStreamParser(LANGS, { idPrefix: 'chunk' });
      for (let i = 0; i < crlf.length; i += chunkSize) {
        parser.push(crlf.slice(i, i + chunkSize));
      }
      parser.finalize('closed');
      const arts = parser.getArtifacts();
      assert.equal(arts.length, 1, `chunkSize=${chunkSize}`);
      assert.deepEqual(arts[0].records, baseline[0].records, `records parity chunkSize=${chunkSize}`);
      assert.equal(arts[0].state, 'closed');
      assert.equal(arts[0].diagnostics.length, 0);
    }
  });

  it('preserves valid blocks across malformed JSONL lines and interrupted unclosed fences without marking committed', () => {
    const broken = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_b","baseRevision":0}',
      '{"op":"meta","title":"断点测试","author":"作者"}',
      '{malformed json line',
      '{"op":"insert","id":"blk_p1","type":"paragraph","text":"后续合法段落依然保留"}',
    ].join('\n');

    const parser = new StructuredStreamParser(LANGS);
    parser.push(broken);
    parser.finalize('interrupted');
    const arts = parser.getArtifacts();
    assert.equal(arts.length, 1);
    assert.equal(arts[0].state, 'interrupted');
    assert.ok(arts[0].diagnostics.some((d) => d.code === 'invalid_json'));
    assert.ok(arts[0].diagnostics.some((d) => d.code === 'unclosed_fence'));

    const state = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(arts[0], { source: 'interrupted', runId: 'r1', branchLeafId: 'leaf-1' }),
    ]);
    assert.equal(state.status, 'interrupted');
    assert.equal(state.committed, null);
    assert.equal(state.working?.blocks.length, 1);
  });

  it('survives mid-turn tool-call boundaries via markSegmentBoundary()', () => {
    const parser = new StructuredStreamParser(LANGS);
    parser.push('```wechat-article\n{"op":"begin","schema":1,"articleId":"art_t","baseRevision":0}\n{"op":"insert","id":"b1","type":"paragraph","text":"before tool"}\n');
    parser.markSegmentBoundary();
    parser.push('{"op":"insert","id":"b2","type":"paragraph","text":"after tool"}\n{"op":"commit","expectedBlocks":2}\n```\n');
    parser.finalize('closed');
    const arts = parser.getArtifacts();
    assert.equal(arts.length, 1);
    assert.equal(arts[0].records.length, 4);
    assert.equal(arts[0].state, 'closed');
  });

  it('collapses registered structured blocks into progress cards and strips JSONL from copyable prose', () => {
    const segments = projectStructuredMessageSegments(SAMPLE_TURN_1, LANGS, { isStreaming: false });
    assert.equal(segments.length, 3);
    assert.equal(segments[0].kind, 'markdown');
    assert.equal(segments[1].kind, 'structured_card');
    assert.equal(segments[2].kind, 'markdown');

    // Buffers partial opening fence prefix while actively streaming
    const partialFence = '准备生成：\n```wechat';
    const streamingSegs = projectStructuredMessageSegments(partialFence, LANGS, { isStreaming: true });
    assert.equal(streamingSegs.length, 1);
    assert.equal(streamingSegs[0].kind, 'markdown');
    assert.equal(streamingSegs[0].content, '准备生成：');

    const copyText = projectReadableProseForCopy(SAMPLE_TURN_1, LANGS);
    assert.ok(copyText.includes('先为你搭建封面'));
    assert.ok(!copyText.includes('"op":"insert"'));
  });
});

describe('Scoped LiveArtifactStore Multi-Session, Branch & Run Isolation', () => {
  const scopeA: LiveArtifactScopeIdentity = {
    tenantId: 't1',
    principalId: 'u1',
    sessionId: 'sess-A',
    branchLeafId: 'leaf-1',
    bindingRev: 1,
    authGen: 1,
  };
  const scopeB: LiveArtifactScopeIdentity = { ...scopeA, sessionId: 'sess-B' };
  const scopeBranch2: LiveArtifactScopeIdentity = { ...scopeA, branchLeafId: 'leaf-2' };

  it('isolates sessions, branches, superseded runs, identity changes, and erased sessions', () => {
    const art1 = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: true });
    let store = beginLiveArtifactRun({}, scopeA, 'run-1');
    store = upsertLiveArtifactRunSnapshots(store, scopeA, 'run-1', art1, 'live_stream');

    assert.equal(selectScopedLiveArtifacts(store, scopeA, LANGS).length, 1);
    assert.equal(selectScopedLiveArtifacts(store, scopeB, LANGS).length, 0);
    assert.equal(selectScopedLiveArtifacts(store, scopeBranch2, LANGS).length, 0);

    // Supersede run-1 with run-2; late events from run-1 must be rejected
    store = beginLiveArtifactRun(store, scopeA, 'run-2');
    store = upsertLiveArtifactRunSnapshots(store, scopeA, 'run-1', art1, 'live_stream');
    assert.equal(selectScopedLiveArtifacts(store, scopeA, LANGS).length, 0);

    // Evict on session erasure and identity rotation
    store = upsertLiveArtifactRunSnapshots(store, scopeA, 'run-2', art1, 'live_stream');
    const afterErase = evictLiveArtifactsBySession(store, 'sess-A');
    assert.equal(selectScopedLiveArtifacts(afterErase, scopeA, LANGS).length, 0);

    const afterAuthChange = evictLiveArtifactsOutsideIdentity(store, {
      tenantId: 't1',
      principalId: 'u1',
      bindingRev: 1,
      authGen: 2,
    });
    assert.equal(selectScopedLiveArtifacts(afterAuthChange, scopeA, LANGS).length, 0);
  });
});

describe('WeChat Multi-Turn Reducer, Compiler, Static Degradation & Tier-1 Validator', () => {
  it('supports copy-on-write localized edits and rejects stale baseRevision conflicts without clobbering committed', () => {
    const turn1 = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: false })[0];
    const turn2Text = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_demo","baseRevision":1}',
      '{"op":"replace","id":"blk_flip1","type":"flip_card","frontBadge":"新版翻卡","frontTitle":"更新后的问题","backTitle":"新版结论","backBody":"局部修改生效且其他块保持不变。"}',
      '{"op":"commit","expectedBlocks":7}',
      '```',
    ].join('\n');
    const turn2 = parseStructuredStreamText(turn2Text, LANGS, { isStreaming: false })[0];

    const state2 = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(turn1, { source: 'history', runId: null, branchLeafId: 'leaf-1' }),
      toLiveArtifactSnapshot(turn2, { source: 'history', runId: null, branchLeafId: 'leaf-1' }),
    ]);
    assert.equal(state2.status, 'committed');
    assert.equal(state2.committed?.revision, 2);
    assert.equal(state2.committed?.blocks.length, 7);
    const updatedFlip = state2.committed?.blocks.find((b) => b.id === 'blk_flip1');
    assert.equal(updatedFlip?.type === 'flip_card' ? updatedFlip.frontTitle : '', '更新后的问题');

    // Turn 3 with stale baseRevision=1 (committed is 2) triggers conflict without losing committed v2
    const staleTurnText = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_demo","baseRevision":1}',
      '{"op":"remove","id":"blk_hero"}',
      '{"op":"commit","expectedBlocks":6}',
      '```',
    ].join('\n');
    const staleTurn = parseStructuredStreamText(staleTurnText, LANGS, { isStreaming: false })[0];
    const state3 = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(turn1, { source: 'history', runId: null, branchLeafId: 'leaf-1' }),
      toLiveArtifactSnapshot(turn2, { source: 'history', runId: null, branchLeafId: 'leaf-1' }),
      toLiveArtifactSnapshot(staleTurn, { source: 'live_stream', runId: 'r3', branchLeafId: 'leaf-1' }),
    ]);
    assert.equal(state3.status, 'conflict');
    assert.equal(state3.hasConflict, true);
    assert.equal(state3.committed?.revision, 2);
    assert.equal(state3.activeAst?.blocks.length, 7);
  });

  it('compiles WeChat-compliant HTML+SVG, passes Tier-1 & SMIL safety gate, and degrades losslessly for clipboard', () => {
    const turn1 = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: false })[0];
    const state = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(turn1, { source: 'history', runId: null, branchLeafId: 'leaf-1' }),
    ]);
    assert.ok(state.committed);
    const compiled = compileWeChatArticle(state.committed);
    const report = validateWeChatCompilation(state.committed, compiled);

    assert.equal(report.tier1Status, 'passed');
    assert.equal(report.tier2Status, 'unavailable');
    assert.equal(report.smilSafeForPreview, true);
    assert.ok(compiled.maxDomDepth <= 10);
    assert.ok(compiled.charCount < 20_000);

    // Must never contain WeChat-stripped / forbidden constructs or #1.3 line-height:0 hazards
    assert.ok(!/\sid\s*=/i.test(compiled.html));
    assert.ok(!/<script\b/i.test(compiled.html));
    assert.ok(!/<style\b/i.test(compiled.html));
    assert.ok(!/!important/i.test(compiled.html));
    assert.ok(!/font-family\s*:/i.test(compiled.html));
    assert.ok(!/<foreignobject\b/i.test(compiled.html));
    assert.ok(!/line-height\s*:\s*0(?:\.0+)?(?:\s*;|\s*"|$)/i.test(compiled.html));
    assert.ok(!/line-height\s*:\s*0(?:\.0+)?(?:\s*;|\s*"|$)/i.test(compiled.staticHtml));

    // Spec 1.4.4, 1.5.1, and 1.7 markers present, and <set visibility="hidden"> fires AFTER fade dur without reverting
    assert.ok(compiled.html.includes('data-ignore-width="1"'));
    assert.ok(compiled.html.includes('data-role="absolute-layout" data-mode="svg"'));
    assert.ok(compiled.html.includes('begin="touchstart; click"'));
    assert.ok(compiled.html.includes('begin="touchstart+0.45s; click+0.45s" fill="freeze"/>'));
    assert.ok(!compiled.html.includes('begin="touchstart; click" dur="0.45s"'));

    // Plain text fallback MUST NOT trigger WeChat ProseMirror Markdown paste detector (`- `, `---`, `A. `)
    assert.ok(!/^\s*-\s+/m.test(compiled.plainText));
    assert.ok(!/^\s*---/m.test(compiled.plainText));
    assert.ok(!/^\s*[A-Z]\.\s+/m.test(compiled.plainText));

    // Static degradation strips SMIL animations, rewrites misleading click-to-flip CTA badges, and preserves all copy
    assert.ok(!/<animate\b|<set\b/i.test(compiled.staticHtml));
    assert.ok(!compiled.staticHtml.includes('>点击翻卡<'));
    assert.ok(compiled.staticHtml.includes('自包含 SMIL 动画配合确定性编译才能稳定交付'));
    assert.ok(compiled.staticHtml.includes('禁用负外边距遮挡'));
    assert.ok(compiled.staticHtml.includes('公众号正文禁用 JS'));
  });

  it('blocks unsafe SMIL targets and catches draft/add field violations', () => {
    const evilHref = '<svg><a href="https://evil.test"><animate attributeName="href" to="javascript:alert(1)" begin="click"/></a></svg>';
    assert.equal(verifyCompiledSmilSafety(evilHref).safe, false);

    const touchOnly = '<svg><rect><animate attributeName="opacity" from="1" to="0" begin="touchstart"/></rect></svg>';
    const touchRes = verifyCompiledSmilSafety(touchOnly);
    assert.equal(touchRes.safe, false);
    assert.ok(touchRes.reasons.includes('spec-1.7-touchstart-without-click'));

    const touchOffsetOnly = '<svg><rect><set attributeName="visibility" to="hidden" begin="touchstart+0.45s" fill="freeze"/></rect></svg>';
    assert.equal(verifyCompiledSmilSafety(touchOffsetOnly).safe, false);

    const bothOffset = '<svg><rect><set attributeName="visibility" to="hidden" begin="touchstart+0.45s; click+0.45s" fill="freeze"/></rect></svg>';
    assert.equal(verifyCompiledSmilSafety(bothOffset).safe, true);

    // Tier-1 spec.1.3.line_height catches line-height:0 regressions
    const zeroLineHeightReport = validateWeChatCompilation(
      {
        articleId: 'a_lh',
        revision: 1,
        theme: 'editorial-indigo' as const,
        meta: { title: '行高测试', author: 'Veronica', digest: '' },
        blocks: [{ id: 'p1', type: 'paragraph' as const, text: '正文' }],
      },
      {
        ...compileWeChatArticle({
          articleId: 'a_lh',
          revision: 1,
          theme: 'editorial-indigo' as const,
          meta: { title: '行高测试', author: 'Veronica', digest: '' },
          blocks: [{ id: 'p1', type: 'paragraph' as const, text: '正文' }],
        }),
        staticHtml: '<section style="line-height:0;"><p>多行</p></section>',
      },
    );
    assert.equal(zeroLineHeightReport.tier1Status, 'failed');
    assert.ok(zeroLineHeightReport.issues.some((i) => i.ruleId === 'spec.1.3.line_height'));

    const longTitleArt = {
      articleId: 'a_over',
      revision: 1,
      theme: 'editorial-indigo' as const,
      meta: {
        title: '这是一个故意超过微信公众平台草稿箱三十二个汉字长度上限的非法标题示例文本',
        author: '超过十六个字的作者名称测试超过长度',
        digest: '摘要',
      },
      blocks: [{ id: 'p1', type: 'paragraph' as const, text: '正文' }],
    };
    const compiled = compileWeChatArticle(longTitleArt);
    const report = validateWeChatCompilation(longTitleArt, compiled);
    assert.equal(report.tier1Status, 'failed');
    assert.ok(report.issues.some((i) => i.ruleId === 'api.draft.title_length'));
    assert.ok(report.issues.some((i) => i.ruleId === 'api.draft.author_length'));
  });

  it('rejects duplicate or malformed structuredStreamLanguages in StudioPlugin registry', () => {
    assert.throws(
      () =>
        defineStudioConfig({
          branding: { productName: 'T', tagline: 'T', logoText: 'T', accentColor: '#000', accentMuted: '#111' },
          navigation: [],
          plugins: [
            { id: 'plugin.a', name: 'A', structuredStreamLanguages: ['wechat-article'] },
            { id: 'plugin.b', name: 'B', structuredStreamLanguages: ['wechat-article'] },
          ],
        }),
      /studio-structured-stream-duplicate-language:wechat-article/,
    );
  });

  it('enforces WeChat plugin v2 typography, Unicode safety, chart/quiz integrity, AA contrast, and export gates', () => {
    // 1. Unicode grapheme & surrogate safety across schema, truncation, and appendText
    assert.equal(isWellFormedUnicode(cleanText('中😀', 2)), true);
    assert.equal(cleanText('中😀', 2), '中');
    assert.equal(isWellFormedUnicode(safeTruncateText('👨‍👩‍👧‍👦👍🏽🇨🇳❤️e\u0301𠮷测试', 10)), true);
    assert.equal(isWellFormedUnicode(cleanText('坏\uD800高代理\uDC00低代理', 40)), true);
    // CJK Ext B (𠮷) MUST stay grapheme-intact and not split
    assert.equal(splitGraphemes('𠮷A')[0], '𠮷');
    // Incremental appendText across Emoji boundary MUST remain well-formed AND refuse silent truncation on commit
    const longBase = '字'.repeat(2999);
    const appendTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_uni","baseRevision":0}',
      '{"op":"meta","title":"Unicode测试","author":"Veronica"}',
      `{"op":"insert","id":"p1","type":"paragraph","text":"${longBase}"}`,
      '{"op":"appendText","id":"p1","delta":"😀额外"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const uniParsed = parseStructuredStreamText(appendTurn, LANGS, { isStreaming: false })[0];
    const uniState = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(uniParsed, { source: 'history', runId: null, branchLeafId: 'leaf-u' }),
    ]);
    assert.equal(uniState.status, 'invalid');
    assert.equal(uniState.committed, null);
    assert.ok(uniState.diagnostics.some((d) => d.code === 'append_text_truncated'));
    assert.ok(uniState.working);
    const p1 = uniState.working.blocks[0];
    assert.equal(p1.type, 'paragraph');
    if (p1.type === 'paragraph') {
      assert.equal(isWellFormedUnicode(p1.text), true);
      assert.ok(p1.text.length <= 3000);
    }

    // In-bounds Emoji appendText MUST commit cleanly with well-formed Unicode intact
    const inBoundsAppendTurn = appendTurn.replace(longBase, '字'.repeat(2995));
    const inBoundsParsed = parseStructuredStreamText(inBoundsAppendTurn, LANGS, { isStreaming: false })[0];
    const inBoundsState = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(inBoundsParsed, { source: 'history', runId: null, branchLeafId: 'leaf-u2' }),
    ]);
    assert.ok(inBoundsState.committed);
    const p1Ok = inBoundsState.committed.blocks[0];
    assert.equal(p1Ok.type, 'paragraph');
    if (p1Ok.type === 'paragraph') {
      assert.equal(isWellFormedUnicode(p1Ok.text), true);
      assert.ok(p1Ok.text.endsWith('😀额外'));
      assert.ok(p1Ok.text.length <= 3000);
    }

    // 2. CJK kinsoku (no leading comma/period), word protection, URL breaking, and guaranteed termination
    const realCase = layoutSvgText(
      '编译产物先经结构校验与浏览器 DOMParser 双重审查，再装入零权 iframe 与严格 CSP。',
      { maxLineUnits: 22, maxLines: 5, fontSize: 22 },
    );
    assert.equal(realCase.overflow, false);
    for (const ln of realCase.lines) {
      assert.ok(!/^[，。！？：；、）》】.,!?;:]/.test(ln), `Unexpected line-start punctuation: ${ln}`);
    }
    // Back title from live smoke article MUST NOT drop "sandbox"
    const titleLayout = layoutSvgText('结构校验 + 浏览器 DOMParser + 零权 sandbox', {
      maxLineUnits: 19,
      maxLines: 3,
      fontSize: 26,
    });
    assert.equal(titleLayout.overflow, false);
    assert.ok(titleLayout.lines.join(' ').includes('sandbox'));

    // Degenerate inputs MUST terminate cleanly without empty lines
    for (const bad of [
      '！'.repeat(60),
      '《'.repeat(40),
      'https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&very_long_segment=' + 'a'.repeat(120),
      '94.5% 与 1,024.00 及 DOMParser.parseFromString',
    ]) {
      const res = layoutSvgText(bad, { maxLineUnits: 10, maxLines: 6, fontSize: 22 });
      assert.ok(res.lines.length >= 1 && res.lines.length <= 6);
      for (const ln of res.lines) {
        assert.ok(ln.length > 0);
        assert.equal(isWellFormedUnicode(ln), true);
      }
    }
    const badge = computeBadgeLayout('超级长的徽章标签文本示例', { fontSize: 18, maxWidth: 200 });
    assert.ok(badge.width <= 200 && isWellFormedUnicode(badge.text));

    // 3. Chart numeric parser MUST NOT throw on exotic objects and MUST render true 0 width for 0 values
    assert.equal(parseSafeFiniteNumber({ toString: 1 }), null);
    assert.equal(parseSafeFiniteNumber(null), null);
    assert.equal(parseSafeFiniteNumber(''), null);
    assert.equal(parseSafeFiniteNumber(true), null);
    assert.equal(parseSafeFiniteNumber('94.5'), 94.5);
    const parsedChart = parseWeChatBlock(
      {
        id: 'ch_safe',
        type: 'svg_chart',
        title: '边界测试',
        kind: 'bar',
        items: [
          { label: '非法对象', value: { toString: 1 } },
          { label: '负数拒收', value: -10 },
          { label: '零值项', value: 0, max: 100, unit: '%' },
          { label: '正常项', value: 50, max: 100, unit: '%', highlight: true },
        ],
      },
      'ch_fb',
    );
    assert.ok(parsedChart && parsedChart.type === 'svg_chart');
    assert.equal(parsedChart.items.length, 2);
    const chartMetrics = computeChartBarMetrics(parsedChart);
    assert.equal(chartMetrics[0].ratio, 0);
    assert.equal(chartMetrics[0].percent, 0);
    assert.equal(chartMetrics[1].percent, 50);

    // 4. Quiz card: string "false" MUST NOT produce "回答正确", 5 options preserved A..E without renumbering,
    //    both 1st & 5th correct preserved, and 0-correct quizzes rejected (P1-03)
    const zeroCorrectQuiz = parseWeChatBlock(
      {
        id: 'q_none',
        type: 'quiz_card',
        question: '无正确答案题目',
        options: [
          { label: '项1', isCorrect: false },
          { label: '项2', isCorrect: 'false' },
        ],
      },
      'q_none_fb',
    );
    assert.equal(zeroCorrectQuiz, null);

    const parsedQuiz = parseWeChatBlock(
      {
        id: 'q_edge',
        type: 'quiz_card',
        question: '多选项边界测试',
        options: [
          { label: '项1正确', isCorrect: true, feedback: '第一项解析' },
          { label: '项2字符串false', isCorrect: 'false' },
          { label: '项3', isCorrect: false },
          { label: '项4', isCorrect: false },
          { label: '项5也是正确', isCorrect: true, feedback: '第五项解析' },
        ],
        explanation: '显式总解析内容（选项E见上）',
      },
      'q_fb',
    );
    assert.ok(parsedQuiz && parsedQuiz.type === 'quiz_card');
    assert.equal(parsedQuiz.options.length, 5);
    assert.equal(parsedQuiz.options[1].isCorrect, false);
    assert.equal(parsedQuiz.options[1].feedback, '再想想看');
    assert.equal(parsedQuiz.options[0].isCorrect, true);
    assert.equal(parsedQuiz.options[4].isCorrect, true);
    assert.equal(parsedQuiz.options[4].label, '项5也是正确');
    assert.equal(parsedQuiz.explanation, '显式总解析内容（选项E见上）');

    // Interactive quiz HTML MUST preserve E. label and explicit explanation without renumbering
    const compiledQuiz = compileWeChatArticle({
      articleId: 'art_q',
      revision: 1,
      theme: 'editorial-indigo',
      meta: { title: '测验测试', author: 'Veronica', digest: '' },
      blocks: [parsedQuiz],
    });
    assert.ok(compiledQuiz.html.includes('E. 项5也是正确'));
    assert.ok(compiledQuiz.html.includes('显式总解析内容（选项E见上）'));

    // 5. Graceful static overflow fallback: ultra-long flip_card & expand_drawer preserve ALL text
    //    AND accurately decrement interactiveBlockCount / populate degradedInteractiveBlockIds (P1-02 & P1-04)
    const longBody = '这是一段极长的深度技术原理解读，包含完整的架构说明与结尾标记END_MARKER。'.repeat(16);
    const overflowCompiled = compileWeChatArticle({
      articleId: 'art_long',
      revision: 1,
      theme: 'editorial-indigo',
      meta: { title: '长文溢出回退', author: 'Veronica', digest: '' },
      blocks: [
        {
          id: 'f_long',
          type: 'flip_card',
          frontBadge: '点击翻卡',
          frontTitle: '超长内容如何防止被 SVG 静默截断？',
          backTitle: '自动回退为完整可读静态 HTML 卡片',
          backBody: longBody,
        },
        {
          id: 'e_long',
          type: 'expand_drawer',
          prompt: '问题甲必须保留',
          expandedTitle: '答案乙也要保留',
          expandedBody: `${'长'.repeat(1490)}尾字`,
        },
      ],
    });
    assert.ok(overflowCompiled.html.includes('END_MARKER'));
    assert.equal(overflowCompiled.interactiveBlockCount, 0);
    assert.deepEqual(overflowCompiled.degradedInteractiveBlockIds, ['f_long', 'e_long']);
    for (const output of [overflowCompiled.html, overflowCompiled.staticHtml, overflowCompiled.plainText]) {
      assert.ok(output.includes('问题甲必须保留'));
      assert.ok(output.includes('答案乙也要保留'));
      assert.ok(output.includes('尾字'));
    }
    assert.equal(resolveStaticFlipBadge('点击翻卡'), '互动要点');
    assert.equal(resolveStaticFlipBadge('技术要点'), '技术要点');

    // P1-01: Ultra-wide chart values & twin 40-char labels differing only in last char MUST NEVER clip or collide
    const lblA = `${'对比维度说明文本'.repeat(4)}末尾甲`;
    const lblB = `${'对比维度说明文本'.repeat(4)}末尾乙`;
    const extremeChart = compileWeChatArticle({
      articleId: 'art_chart_edge',
      revision: 1,
      theme: 'editorial-indigo',
      meta: { title: '极端图表', author: 'Veronica', digest: '' },
      blocks: [
        {
          id: 'ch_ext',
          type: 'svg_chart',
          title: '超长数值与双胞胎标签测试',
          kind: 'bar',
          items: [
            { label: lblA, value: 8888888888888888, unit: '万'.repeat(16) },
            { label: lblB, value: 0.1, max: 100, unit: '%' },
          ],
        },
      ],
    });
    assert.ok(extremeChart.html.includes('末尾甲'));
    assert.ok(extremeChart.html.includes('末尾乙'));
    assert.equal(validateWeChatExportPayload('interactive_rich_copy', extremeChart, '极端图表').safe, true);

    // Tiny positive ratio draws visible minimum displayPercent while zero draws exact 0
    const tinyMetrics = computeChartBarMetrics({
      id: 'ch_tiny',
      type: 'svg_chart',
      kind: 'progress',
      items: [
        { label: '零值', value: 0, max: 100 },
        { label: '极小正数', value: 0.1, max: 100 },
      ],
    });
    assert.equal(tinyMetrics[0].displayPercent, 0);
    assert.ok(tinyMetrics[1].displayPercent >= 1);

    // Prototype-safe theme lookup: `constructor` / `__proto__` MUST NOT emit `undefined` styles
    for (const weirdTheme of ['constructor', '__proto__', 'toString']) {
      const safeThemeCompiled = compileWeChatArticle({
        articleId: 'art_proto',
        revision: 1,
        theme: weirdTheme as unknown as 'editorial-indigo',
        meta: { title: '主题原型安全', author: 'Veronica', digest: '' },
        blocks: [{ id: 'p1', type: 'paragraph', text: '- 5°C 是测试温度' }],
      });
      assert.equal(safeThemeCompiled.html.includes('undefined'), false);
      // User prose `- 5°C` stays verbatim in HTML while plainText neutralizes it cleanly for dual-MIME copy
      assert.ok(safeThemeCompiled.html.includes('- 5°C 是测试温度'));
      assert.equal(validateWeChatExportPayload('interactive_rich_copy', safeThemeCompiled, '主题原型安全').safe, true);
    }

    // P1-03: Raw options array length & per-item validity enforced strictly (no silent E->D renumbering or 7-item cap bypass)
    assert.equal(
      parseWeChatBlock(
        {
          id: 'q_bad_item',
          type: 'quiz_card',
          question: '含空选项题目',
          options: [
            { label: '项1', isCorrect: false },
            { label: '', isCorrect: false },
            { label: '项3', isCorrect: false },
            { label: '项4', isCorrect: false },
            { label: '项5', isCorrect: true },
          ],
          explanation: '总解析：选项E',
        },
        'q_bad_fb',
      ),
      null,
    );
    assert.equal(
      parseWeChatBlock(
        {
          id: 'q_over7',
          type: 'quiz_card',
          question: '七项混空题目',
          options: [
            { label: '项1', isCorrect: true },
            null,
            { label: '项3', isCorrect: false },
            { label: '项4', isCorrect: false },
            { label: '项5', isCorrect: false },
            { label: '项6', isCorrect: false },
            { label: '项7', isCorrect: false },
          ],
        },
        'q_over7_fb',
      ),
      null,
    );

    // P1-02: Custom 3-line frontHint / hint triggers lossless fallback and preserves all 3 lines across html/staticHtml/plainText
    assert.equal(resolveStaticPreservedHint('轻触卡片揭晓答案 →'), null);
    assert.equal(resolveStaticPreservedHint('线索甲\n线索乙\n线索丙'), '线索甲\n线索乙\n线索丙');
    const customHintCompiled = compileWeChatArticle({
      articleId: 'art_hints',
      revision: 1,
      theme: 'editorial-indigo',
      meta: { title: '多行提示保留', author: 'Veronica', digest: '' },
      blocks: [
        {
          id: 'f_hint',
          type: 'flip_card',
          frontTitle: '翻卡问题',
          frontHint: '线索甲\n线索乙\n线索丙',
          backTitle: '翻卡结论',
          backBody: '翻卡正文',
        },
        {
          id: 'e_hint',
          type: 'expand_drawer',
          prompt: '抽屉问题',
          hint: '提示一\n提示二\n提示三',
          expandedTitle: '抽屉结论',
          expandedBody: '抽屉正文',
        },
      ],
    });
    for (const out of [customHintCompiled.html, customHintCompiled.staticHtml, customHintCompiled.plainText]) {
      for (const token of ['线索甲', '线索乙', '线索丙', '提示一', '提示二', '提示三']) {
        assert.ok(out.includes(token), `Missing custom hint token ${token}`);
      }
    }

    // P1-04: Exact SMIL/click/swipe capability flags distinguish swipe-only, chart-only, hero-only, and click-SMIL
    const swipeOnly = compileWeChatArticle({
      articleId: 'art_swipe',
      revision: 1,
      theme: 'editorial-indigo',
      meta: { title: '仅滑动', author: 'Veronica', digest: '' },
      blocks: [{ id: 'd1', type: 'swipe_deck', cards: [{ title: '卡1', body: '内容1' }] }],
    });
    assert.equal(swipeOnly.hasSwipeInteraction, true);
    assert.equal(swipeOnly.hasSmilAnimation, false);
    assert.equal(swipeOnly.hasClickSmil, false);

    const chartOnly = compileWeChatArticle({
      articleId: 'art_chart_only',
      revision: 1,
      theme: 'editorial-indigo',
      meta: { title: '仅图表', author: 'Veronica', digest: '' },
      blocks: [{ id: 'c1', type: 'svg_chart', kind: 'bar', items: [{ label: 'A', value: 50, max: 100 }] }],
    });
    assert.equal(chartOnly.hasSmilAnimation, true);
    assert.equal(chartOnly.hasClickSmil, false);
    assert.equal(chartOnly.hasSwipeInteraction, false);

    const heroOnly = compileWeChatArticle({
      articleId: 'art_hero_only',
      revision: 1,
      theme: 'editorial-indigo',
      meta: { title: '仅头图', author: 'Veronica', digest: '' },
      blocks: [{ id: 'h1', type: 'hero', headline: '主标题' }],
    });
    assert.equal(heroOnly.hasSmilAnimation, true);
    assert.equal(heroOnly.hasClickSmil, false);

    assert.equal(overflowCompiled.hasSmilAnimation, false);
    assert.equal(overflowCompiled.hasClickSmil, false);

    // 6. WCAG AA >= 4.5:1 contrast check on all 4 themes for SVG chart value text (`inkPrimary` on `surfaceBg`)
    const hexToRelLum = (hex: string): number => {
      const clean = hex.replace('#', '');
      const rgb = [0, 2, 4].map((i) => Number.parseInt(clean.slice(i, i + 2), 16) / 255);
      const lin = rgb.map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
      return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
    };
    const contrastRatio = (a: string, b: string): number => {
      const l1 = Math.max(hexToRelLum(a), hexToRelLum(b));
      const l2 = Math.min(hexToRelLum(a), hexToRelLum(b));
      return (l1 + 0.05) / (l2 + 0.05);
    };
    for (const theme of Object.values(WECHAT_THEMES)) {
      const ratio = contrastRatio(theme.inkPrimary, theme.surfaceBg);
      assert.ok(ratio >= 4.5, `Theme ${theme.id} inkPrimary/surfaceBg contrast ${ratio.toFixed(2)} < 4.5`);
    }

    // 7. Validator: gradient-text tag-stack check (double/single quotes & SVG explicit closing tags),
    //    Markdown plainText triggers, and `interactive_rich_copy` gate (P1-05)
    assert.equal(
      hasTextInsideGradientContainer('<section style="height:4px;background-image:linear-gradient(90deg,#111,#222);"><svg><rect/></svg></section><p>后续正文</p>'),
      false,
    );
    assert.equal(
      hasTextInsideGradientContainer('<section style="background-image:linear-gradient(90deg,#111,#222);"><p>渐变上的文字</p></section>'),
      true,
    );
    assert.equal(
      hasTextInsideGradientContainer("<section style='background-image:linear-gradient(90deg,#111,#222)'><p>单引号渐变文字</p></section>"),
      true,
    );
    assert.equal(
      hasTextInsideGradientContainer('<section style="background-image:linear-gradient(90deg,#111,#222)"><svg><rect></rect></svg><p>SVG闭合后的正文</p></section>'),
      true,
    );
    assert.deepEqual(findPlainTextMarkdownTriggers('正常正文\n平台复用率\n重复自研：18%'), []);
    assert.ok(findPlainTextMarkdownTriggers('标题\n- 列表项').includes('plain-text-markdown-bullet'));
    assert.ok(findPlainTextMarkdownTriggers('标题\n---').includes('plain-text-markdown-hr'));
    assert.ok(findPlainTextMarkdownTriggers('# 标题').includes('plain-text-markdown-heading'));
    assert.ok(findPlainTextMarkdownTriggers('1. 有序列表').includes('plain-text-markdown-ordered'));
    assert.ok(findPlainTextMarkdownTriggers('~~~js').includes('plain-text-markdown-fence'));

    const richGateOk = validateWeChatExportPayload('interactive_rich_copy', compiledQuiz, '测验测试');
    assert.equal(richGateOk.safe, true);
    const richGateMdFail = validateWeChatExportPayload(
      'interactive_rich_copy',
      { ...compiledQuiz, plainText: '标题\n- 列表触发' },
      '测验测试',
    );
    assert.equal(richGateMdFail.safe, false);
    const richGateSurrogateFail = validateWeChatExportPayload(
      'interactive_rich_copy',
      { ...compiledQuiz, plainText: '坏代理\uD800文本' },
      '测验测试',
    );
    assert.equal(richGateSurrogateFail.safe, false);

    // 8. Article scope key stability across revisions (including real WorkspaceClient history rebuilds
    //    that stamp every historical snapshot with the newly advanced `activeBranchLeafId`)
    //    + isolation across distinct no-host multi-article histories and same-prefix articles (P2-1 & P2-2)
    const makeScopedSnap = (
      title: string,
      opts: {
        articleId?: string;
        baseRevision?: number;
        branchLeafId?: string;
        idPrefix?: string;
        text?: string;
        secondParagraph?: string;
      } = {},
    ) => {
      const aid = opts.articleId ?? 'art_1';
      const baseRevision = opts.baseRevision ?? 0;
      const branchLeafId = opts.branchLeafId ?? 'leaf-1';
      const lines = [
        '```wechat-article',
        JSON.stringify({ op: 'begin', schema: 1, articleId: aid, baseRevision, theme: 'editorial-indigo' }),
        JSON.stringify({ op: 'meta', title }),
      ];
      let expectedBlocks = 1;
      if (baseRevision === 0) {
        lines.push(JSON.stringify({ op: 'insert', id: 'p1', type: 'paragraph', text: opts.text ?? `${title}正文` }));
        if (opts.secondParagraph) {
          lines.push(JSON.stringify({ op: 'insert', id: 'p2', type: 'paragraph', text: opts.secondParagraph }));
          expectedBlocks = 2;
        }
      } else {
        lines.push(JSON.stringify({ op: 'replace', id: 'p1', type: 'paragraph', text: opts.text ?? `${title}修订正文` }));
      }
      lines.push(JSON.stringify({ op: 'commit', expectedBlocks }));
      lines.push('```');
      const parsed = parseStructuredStreamText(lines.join('\n'), LANGS, {
        isStreaming: false,
        ...(opts.idPrefix ? { idPrefix: opts.idPrefix } : {}),
      })[0];
      return toLiveArtifactSnapshot(parsed, { source: 'history', runId: null, branchLeafId });
    };

    const snapPrev = makeScopedSnap('前序文章', { articleId: 'art_prev', baseRevision: 0, branchLeafId: 'leaf-0' });
    const snapArtA = makeScopedSnap('文章甲', { articleId: 'art_1', baseRevision: 0, branchLeafId: 'leaf-1' });
    const snapArtARev = makeScopedSnap('文章甲修订', { articleId: 'art_1', baseRevision: 1, branchLeafId: 'leaf-2' });
    const snapArtB = makeScopedSnap('文章乙', { articleId: 'art_1', baseRevision: 0, branchLeafId: 'leaf-1' });

    // Confirm all fixtures produce genuine committed ASTs (no empty-block invalid commits)
    assert.equal(reduceWeChatSnapshots([snapArtA]).status, 'committed');
    assert.equal(reduceWeChatSnapshots([snapArtA, snapArtARev]).status, 'committed');
    assert.equal(reduceWeChatSnapshots([snapPrev, snapArtA]).status, 'committed');
    assert.equal(reduceWeChatSnapshots([snapPrev, snapArtB]).status, 'committed');
    assert.equal(reduceWeChatSnapshots([snapPrev, snapArtA, snapArtARev]).status, 'committed');

    // No-host single-article revision stability + distinct article isolation
    const keyA = computeWeChatArticleScopeKey(undefined, 'art_1', [snapArtA]);
    const keyARev = computeWeChatArticleScopeKey(undefined, 'art_1', [snapArtA, snapArtARev]);
    const keyB = computeWeChatArticleScopeKey(undefined, 'art_1', [snapArtB]);
    assert.equal(keyA, keyARev, 'Appending revisions to the same article must not reset scope key');
    assert.notEqual(keyA, keyB, 'Distinct no-host articles reusing articleId/snapshot id must have distinct scope keys');

    // P2-2a: No-host multi-article history (`[前序文章, 文章甲]` vs `[前序文章, 文章乙]`) MUST stay isolated
    const keyPrevA = computeWeChatArticleScopeKey(undefined, 'art_1', [snapPrev, snapArtA]);
    const keyPrevARev = computeWeChatArticleScopeKey(undefined, 'art_1', [snapPrev, snapArtA, snapArtARev]);
    const keyPrevB = computeWeChatArticleScopeKey(undefined, 'art_1', [snapPrev, snapArtB]);
    assert.notEqual(keyPrevA, keyPrevB, 'Shared preceding article history must not collide distinct subsequent articles');
    assert.equal(keyPrevA, keyPrevARev, 'Revision appended after preceding history must keep active article scope key');

    // P2-2b: Two distinct articles sharing identical first 3 lines (begin/meta/p1) and differing ONLY in p2 MUST stay isolated
    const snapSamePrefixA = makeScopedSnap('同标题', {
      articleId: 'art_1',
      baseRevision: 0,
      text: '相同首段',
      secondParagraph: '第二段甲',
    });
    const snapSamePrefixB = makeScopedSnap('同标题', {
      articleId: 'art_1',
      baseRevision: 0,
      text: '相同首段',
      secondParagraph: '第二段乙',
    });
    assert.equal(reduceWeChatSnapshots([snapSamePrefixA]).status, 'committed');
    assert.equal(reduceWeChatSnapshots([snapSamePrefixB]).status, 'committed');
    assert.notEqual(
      computeWeChatArticleScopeKey(undefined, 'art_1', [snapSamePrefixA]),
      computeWeChatArticleScopeKey(undefined, 'art_1', [snapSamePrefixB]),
      'Articles sharing identical first 3 lines but differing in later blocks must stay isolated',
    );

    // P2-1: Real WorkspaceClient history rebuild stamps ALL historical snapshots with current `activeBranchLeafId`
    //       (`leaf-1` -> `leaf-2`) while keeping turn-1 snapshot id (`hist-leaf-1-1`). Scope key MUST remain identical!
    const histTurn1AtLeaf1 = makeScopedSnap('甲', {
      articleId: 'art_1',
      baseRevision: 0,
      branchLeafId: 'leaf-1',
      idPrefix: 'hist-leaf-1',
    });
    const histTurn1RebuiltAtLeaf2 = makeScopedSnap('甲', {
      articleId: 'art_1',
      baseRevision: 0,
      branchLeafId: 'leaf-2',
      idPrefix: 'hist-leaf-1',
    });
    const histTurn2AtLeaf2 = makeScopedSnap('甲', {
      articleId: 'art_1',
      baseRevision: 1,
      branchLeafId: 'leaf-2',
      idPrefix: 'hist-leaf-2',
    });
    const histSiblingBranch = makeScopedSnap('甲', {
      articleId: 'art_1',
      baseRevision: 0,
      branchLeafId: 'leaf-1b',
      idPrefix: 'hist-leaf-1b',
    });
    assert.equal(reduceWeChatSnapshots([histTurn1RebuiltAtLeaf2, histTurn2AtLeaf2]).status, 'committed');

    const hostKey1 = computeWeChatArticleScopeKey(
      { sessionId: 'sess-1', activeBranchLeafId: 'leaf-1' },
      'art_1',
      [histTurn1AtLeaf1],
    );
    const hostKey1RebuiltAtLeaf2 = computeWeChatArticleScopeKey(
      { sessionId: 'sess-1', activeBranchLeafId: 'leaf-2' },
      'art_1',
      [histTurn1RebuiltAtLeaf2, histTurn2AtLeaf2],
    );
    const hostKeySiblingBranch = computeWeChatArticleScopeKey(
      { sessionId: 'sess-1', activeBranchLeafId: 'leaf-1b' },
      'art_1',
      [histSiblingBranch],
    );
    const hostKeySession2 = computeWeChatArticleScopeKey(
      { sessionId: 'sess-2', activeBranchLeafId: 'leaf-1' },
      'art_1',
      [histTurn1AtLeaf1],
    );
    assert.equal(
      hostKey1,
      hostKey1RebuiltAtLeaf2,
      'Rebuilding historical snapshots with advanced activeBranchLeafId must preserve Host scope key',
    );
    assert.notEqual(hostKey1, hostKeySiblingBranch, 'Switching to a sibling branch genesis must isolate Host scope key');
    assert.notEqual(hostKey1, hostKeySession2, 'Switching sessions must isolate Host scope key');

    // P2-3: Revision omitting `baseRevision` (committed v2) AND stale `baseRevision: 0` conflict
    //       (conflict retaining v1) MUST both keep the original genesis scope key!
    const omittedBaseRevSnap = toLiveArtifactSnapshot(
      parseStructuredStreamText(
        [
          '```wechat-article',
          JSON.stringify({ op: 'begin', schema: 1, articleId: 'art_1', theme: 'editorial-indigo' }),
          JSON.stringify({ op: 'meta', title: '甲-省略baseRev' }),
          JSON.stringify({ op: 'replace', id: 'p1', type: 'paragraph', text: '省略修订正文' }),
          JSON.stringify({ op: 'commit', expectedBlocks: 1 }),
          '```',
        ].join('\n'),
        LANGS,
        { isStreaming: false, idPrefix: 'hist-leaf-2' },
      )[0],
      { source: 'history', runId: null, branchLeafId: 'leaf-2' },
    );
    const omittedRevState = reduceWeChatSnapshots([histTurn1RebuiltAtLeaf2, omittedBaseRevSnap]);
    assert.equal(omittedRevState.status, 'committed');
    assert.equal(omittedRevState.committed?.revision, 2);
    assert.equal(
      computeWeChatArticleScopeKey(
        { sessionId: 'sess-1', activeBranchLeafId: 'leaf-2' },
        omittedRevState.activeAst?.articleId,
        [histTurn1RebuiltAtLeaf2, omittedBaseRevSnap],
      ),
      hostKey1,
      'Revision omitting baseRevision must preserve genesis scope key',
    );

    const staleBaseZeroSnap = makeScopedSnap('过期重开', {
      articleId: 'art_1',
      baseRevision: 0,
      branchLeafId: 'leaf-2',
      idPrefix: 'hist-leaf-2',
      text: '冲突正文',
    });
    const staleZeroState = reduceWeChatSnapshots([histTurn1RebuiltAtLeaf2, staleBaseZeroSnap]);
    assert.equal(staleZeroState.status, 'conflict');
    assert.equal(staleZeroState.committed?.revision, 1);
    assert.equal(
      computeWeChatArticleScopeKey(
        { sessionId: 'sess-1', activeBranchLeafId: 'leaf-2' },
        staleZeroState.activeAst?.articleId,
        [histTurn1RebuiltAtLeaf2, staleBaseZeroSnap],
      ),
      hostKey1,
      'Stale baseRevision: 0 conflict keeping v1 must preserve genesis scope key',
    );

    // P2-4 & prototype-key safety: Preceding invalid/uncommitted snapshots (missing commit or
    // invalid string `baseRevision: "0"`) AND preceding other articles MUST NOT hijack the genesis
    // anchor of subsequent valid articles — including prototype property names (`constructor`, `toString`)!
    for (const specialId of ['art_1', 'constructor', 'toString']) {
      const validA = makeScopedSnap('文章甲', { articleId: specialId, baseRevision: 0, branchLeafId: 'leaf-1' });
      const validB = makeScopedSnap('文章乙', { articleId: specialId, baseRevision: 0, branchLeafId: 'leaf-1' });
      const invalidMissingCommitSnap = toLiveArtifactSnapshot(
        parseStructuredStreamText(
          [
            '```wechat-article',
            JSON.stringify({ op: 'begin', schema: 1, articleId: specialId, baseRevision: 0 }),
            JSON.stringify({ op: 'meta', title: '未提交前序' }),
            JSON.stringify({ op: 'insert', id: 'p1', type: 'paragraph', text: '草稿' }),
            '```',
          ].join('\n'),
          LANGS,
          { isStreaming: false, idPrefix: 'hist-leaf-0' },
        )[0],
        { source: 'history', runId: null, branchLeafId: 'leaf-0' },
      );
      const invalidStrBaseRevSnap = toLiveArtifactSnapshot(
        parseStructuredStreamText(
          [
            '```wechat-article',
            JSON.stringify({ op: 'begin', schema: 1, articleId: specialId, baseRevision: '0' }),
            JSON.stringify({ op: 'meta', title: '非法baseRev前序' }),
            JSON.stringify({ op: 'insert', id: 'p1', type: 'paragraph', text: '草稿' }),
            JSON.stringify({ op: 'commit', expectedBlocks: 1 }),
            '```',
          ].join('\n'),
          LANGS,
          { isStreaming: false, idPrefix: 'hist-leaf-0' },
        )[0],
        { source: 'history', runId: null, branchLeafId: 'leaf-0' },
      );
      for (const badPrefix of [invalidMissingCommitSnap, invalidStrBaseRevSnap]) {
        assert.equal(reduceWeChatSnapshots([badPrefix]).status, 'invalid');
        const stBadA = reduceWeChatSnapshots([badPrefix, validA]);
        const stBadB = reduceWeChatSnapshots([badPrefix, validB]);
        assert.equal(stBadA.status, 'committed');
        assert.equal(stBadB.status, 'committed');
        assert.notEqual(
          computeWeChatArticleScopeKey(undefined, stBadA.activeAst?.articleId, [badPrefix, validA]),
          computeWeChatArticleScopeKey(undefined, stBadB.activeAst?.articleId, [badPrefix, validB]),
          `Invalid preceding snapshot must not hijack genesis anchor for ${specialId}`,
        );
      }
      assert.notEqual(
        computeWeChatArticleScopeKey(undefined, specialId, [snapPrev, validA]),
        computeWeChatArticleScopeKey(undefined, specialId, [snapPrev, validB]),
        `Preceding other article must not hijack genesis anchor for ${specialId}`,
      );
    }
  });
});
