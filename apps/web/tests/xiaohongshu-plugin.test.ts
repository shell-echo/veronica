import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {
  StructuredStreamParser,
  parseStructuredStreamText,
} from '../lib/workspace/structuredStream.ts';
import { toLiveArtifactSnapshot } from '../lib/workspace/liveArtifacts.ts';
import {
  encodeQrMatrix,
  isPrivateOrLocalHandoffHost,
} from '../lib/workspace/qrSvg.ts';
import {
  OFFICIAL_PLUGIN_PACK_IDS,
  parseOfficialPluginPackSelection,
  resolveEnabledOfficialPluginPackIds,
} from '../plugins/packs/selection.ts';
import {
  XIAOHONGSHU_CARD_TYPES,
  XIAOHONGSHU_LIMITS,
  XIAOHONGSHU_NOTE_LANGUAGE,
  XIAOHONGSHU_THEME_IDS,
  countDisplayChars,
  formatXiaohongshuPlainText,
  normalizeHashtags,
  parseXiaohongshuCard,
  type XiaohongshuNoteAst,
} from '../plugins/xiaohongshu/noteSchema.ts';
import {
  computeXiaohongshuNoteScopeKey,
  reduceXiaohongshuSnapshots,
  resolveExplicitBoundDeliveryRevisionIds,
} from '../plugins/xiaohongshu/reducer.ts';
import {
  buildXiaohongshuOfflineBundleHtml,
  renderAllXiaohongshuSlideSvgs,
  renderXiaohongshuSlideSvg,
} from '../plugins/xiaohongshu/svgCardExporter.ts';
import {
  containsBannedMarkupOrScript,
  validateXiaohongshuExport,
  validateXiaohongshuNote,
  validateXiaohongshuSingleSlideExport,
  verifyXiaohongshuSlideSvg,
} from '../plugins/xiaohongshu/validator.ts';

const LANGS = new Set<string>([XIAOHONGSHU_NOTE_LANGUAGE]);

const SAMPLE_TURN_1 = [
  '先为你规划 7 张 3:4 小红书干货图文卡片与爆款文案。',
  '',
  '```xiaohongshu-note',
  '{"op":"begin","schema":1,"noteId":"xhs_demo","baseRevision":0,"theme":"cream-editorial"}',
  '{"op":"meta","title":"打工人早起深度工作法✨","body":"坚持了 30 天早上 2 小时深度工作，效率真的翻倍！\\n\\n核心不是早起吃苦，而是把手机隔离在另一个房间，只聚焦最重要的一件事。","hashtags":["效率提升","深度工作","职场干货","早起打卡"],"author":"效率实验室","location":"上海","publishDate":"2026-12-30"}',
  '{"op":"insert","id":"card_1","type":"cover_poster","badge":"必看干货","kicker":"DEEP WORK GUIDE","headline":"早起2小时深度工作法","subtitle":"告别碎片忙碌，30天实测产出翻倍","highlights":["90分钟无打扰心流","3步极简任务清单","附发布前核对表"]}',
  '{"op":"insert","id":"card_2","type":"list_card","badge":"核心清单","title":"高效晨间 3 个黄金动作","subtitle":"照着做立刻见效","items":[{"index":"01","heading":"前晚写好唯一重点","detail":"睡前花 3 分钟明确明早第一件事","tag":"关键"},{"index":"02","heading":"手机放客厅充电","detail":"起床前 90 分钟彻底断绝信息流"}]}',
  '{"op":"insert","id":"card_3","type":"comparison_card","badge":"避坑对比","title":"低效早起 vs 高效深工","leftTitle":"踩坑做法","leftItems":["醒来先刷 30 分钟短视频","列 15 项待办导致焦虑"],"rightTitle":"推荐做法","rightItems":["先完成 1 件高价值产出","90 分钟后统一回复消息"],"verdict":"少即是多：每天赢下前 2 小时就够了"}',
  '{"op":"insert","id":"card_4","type":"quote_card","badge":"核心金句","quote":"真正拉开差距的，不是你每天工作了多久，而是有多少小时处于不被打断的深度思考。","author":"效率实验室","context":"深度工作复盘","takeaway":"把最重要的创作留给精力最满的晨间"}',
  '{"op":"insert","id":"card_5","type":"steps_card","badge":"实操步骤","title":"3 步落地你的早起心流","steps":[{"step":"STEP 1","title":"22:30 固定收尾","detail":"清空桌面并写下明早首项任务"},{"step":"STEP 2","title":"06:30 直接启动","detail":"喝一杯温水后立刻进入 90 分钟计时"},{"step":"STEP 3","title":"08:00 复盘奖励","detail":"勾掉核心产出再享用咖啡与消息"}]}',
  '{"op":"insert","id":"card_6","type":"stat_card","badge":"实测数据","title":"30 天深度工作复盘","stats":[{"value":"2.4x","label":"核心产出提升","note":"周均深度文档","highlight":true},{"value":"-65%","label":"无效加班时长","note":"18:30 准点下班"}],"takeaway":"专注质量远比堆砌时长更重要"}',
  '{"op":"insert","id":"card_7","type":"checklist_card","badge":"收藏自查","title":"晨间深度工作打卡清单","items":[{"text":"昨晚已确定今日唯一重点","checked":true,"note":"不超过 1 项核心产出"},{"text":"手机开启勿扰放客厅","checked":true},{"text":"准备水杯与倒计时器","checked":false,"note":"建议 90 分钟番茄钟"}],"tip":"建议先收藏，明早按清单直接打卡！"}',
  '{"op":"commit","expectedBlocks":7}',
  '```',
  '',
  '已完成全部 7 张卡片与文案！',
].join('\n');

const SAMPLE_TURN_2_PATCH = [
  '已按你的要求替换第 2 张清单卡并切换主题为小红书红刊。',
  '',
  '```xiaohongshu-note',
  '{"op":"begin","schema":1,"noteId":"xhs_demo","baseRevision":1,"theme":"red-magazine"}',
  '{"op":"replace","id":"card_2","type":"list_card","badge":"升级版清单","title":"高效晨间 2 个铁律","items":[{"index":"01","heading":"先产出后消费","detail":"写完首稿前不打开社交软件","tag":"置顶"},{"index":"02","heading":"单任务计时 90 分钟","detail":"只保留当前窗口"}]}',
  '{"op":"move","id":"card_4","beforeId":"card_3"}',
  '{"op":"remove","id":"card_7"}',
  '{"op":"commit","expectedBlocks":6}',
  '```',
].join('\n');

describe('Xiaohongshu Official Plugin Pack Registration & Metadata', () => {
  it('registers xiaohongshu-note in official optional pack selection fail-closed', () => {
    assert.ok(OFFICIAL_PLUGIN_PACK_IDS.includes('xiaohongshu-note'));
    assert.deepEqual(
      resolveEnabledOfficialPluginPackIds('wechat-article, xiaohongshu-note, XIAOHONGSHU-NOTE'),
      ['wechat-article', 'xiaohongshu-note'],
    );
    const parsed = parseOfficialPluginPackSelection('xiaohongshu-note,bad-pack');
    assert.deepEqual(parsed.enabledPackIds, ['xiaohongshu-note']);
    assert.deepEqual(parsed.invalidTokens, ['bad-pack']);
    assert.throws(
      () => resolveEnabledOfficialPluginPackIds('xiaohongshu-note,unknown-pack'),
      /studio-plugin-pack-unknown:unknown-pack/,
    );
  });

  it('declares required plugin metadata, /xhs skill, preferAutoRoute=false, and catalog entry', () => {
    const pluginSrc = fs.readFileSync(
      new URL('../plugins/xiaohongshu/plugin.tsx', import.meta.url),
      'utf8',
    );
    assert.ok(pluginSrc.includes("id: 'plugin.xiaohongshu-note'"));
    assert.ok(pluginSrc.includes("id: 'skill.xiaohongshu.note'"));
    assert.ok(pluginSrc.includes("slashCommand: '/xhs'"));
    assert.ok(pluginSrc.includes("routingHint: { preferAutoRoute: false }"));
    assert.ok(pluginSrc.includes("id: 'xiaohongshu.live-studio'"));
    assert.ok(pluginSrc.includes("id: 'xiaohongshu.note-renderer'"));
    for (const kw of ['小红书', 'xhs', '红书', '图文笔记', '种草笔记', '小红书推文']) {
      assert.ok(pluginSrc.includes(`'${kw}'`), `Missing intent keyword ${kw}`);
    }

    const catalogSrc = fs.readFileSync(
      new URL('../plugins/packs/catalog.ts', import.meta.url),
      'utf8',
    );
    assert.ok(catalogSrc.includes("'xiaohongshu-note': xiaohongshuNotePlugin"));
  });

  it('obeys forward-compatibility guardrails: zero next/* imports, pure pack selection, and zero transition-all', () => {
    const pluginFiles = [
      '../plugins/packs/selection.ts',
      '../plugins/packs/catalog.ts',
      '../plugins/xiaohongshu/noteSchema.ts',
      '../plugins/xiaohongshu/reducer.ts',
      '../plugins/xiaohongshu/svgCardExporter.ts',
      '../plugins/xiaohongshu/validator.ts',
      '../plugins/xiaohongshu/cardRenderer.tsx',
      '../plugins/xiaohongshu/XiaohongshuNoteStudio.tsx',
      '../plugins/xiaohongshu/plugin.tsx',
    ];
    for (const rel of pluginFiles) {
      const src = fs.readFileSync(new URL(rel, import.meta.url), 'utf8');
      assert.equal(/from\s+['"]next\//.test(src), false, `Forbidden next/* import in ${rel}`);
      assert.equal(src.includes('transition-all'), false, `Forbidden transition-all in ${rel}`);
    }
    const selectionSrc = fs.readFileSync(new URL('../plugins/packs/selection.ts', import.meta.url), 'utf8');
    assert.equal(/from\s+['"]react['"]/.test(selectionSrc), false);

    // Shared platform primitives delegation, PNG/ZIP export guard, and Rules-of-Hooks placement guard
    const studioSrc = fs.readFileSync(
      new URL('../plugins/xiaohongshu/XiaohongshuNoteStudio.tsx', import.meta.url),
      'utf8',
    );
    assert.equal(studioSrc.includes('lg:grid-cols-2'), false, 'Split mode must use @container, not lg:grid-cols-2');
    assert.ok(studioSrc.includes('LiveStudioSplitPane'), 'Split mode must reuse CAP-05 LiveStudioSplitPane');
    assert.ok(studioSrc.includes('LiveCodeStreamPane'), 'Source/split JSONL view must reuse CAP-05 LiveCodeStreamPane');
    assert.ok(studioSrc.includes('projectActiveJsonlSource'), 'Must project JSONL + partial line via shared liveJsonlView');
    assert.ok(studioSrc.includes('useAsyncExportGuard'), 'Async PNG/ZIP exports must use monotonic export generation guard');
    assert.ok(studioSrc.includes('rasterizeScriptlessSvgToPngBlob'), 'Must support 1080x1440 single-slide PNG export');
    assert.ok(studioSrc.includes('buildStoreZipBytes'), 'Must support local validated PNG+caption ZIP export');
    assert.ok(studioSrc.includes('noteScopeKey,'), 'Export fingerprint must bind noteScopeKey lineage');
    assert.ok(studioSrc.includes('signal: task.signal'), 'Governed ZIP fetch must bind exportGuard AbortSignal');
    assert.equal(studioSrc.includes('.includes(noteSlug)'), false, 'Must not infer CAP-14 ownership from filename substrings');

    // Issue #2 & #4 regression guards: AutoFitDeviceViewport on both Mobile & PC, React.memo + stable keys,
    // zero animate-pulse, gated mid-stream SVG/validation/alert thrashing, and preserved lightbox focus ref
    assert.ok(studioSrc.includes('AutoFitDeviceViewport'), 'XiaohongshuNoteStudio must reuse CAP-05 AutoFitDeviceViewport');
    assert.ok(studioSrc.includes('xhs-mobile-autofit'), 'Mobile note/feed frame must auto-fit cleanly');
    assert.ok(studioSrc.includes('xhs-pc-autofit'), 'PC explore modal frame must auto-fit cleanly');
    assert.equal(studioSrc.includes('min(72vh, 670px)'), false, 'Phone frame must use AutoFitDeviceViewport instead of clipping 72vh height');
    assert.ok(studioSrc.includes('useStageScrollWrapper={false}'), 'Bounded stage height must flow directly to AutoFitDeviceViewport');
    assert.ok(studioSrc.includes('React.memo(XiaohongshuCardLiveView)'), 'XiaohongshuCardLiveView must be memoized');
    assert.ok(studioSrc.includes('key="active-slide"'), 'Active slide must preserve stable key across streaming updates');
    assert.equal(studioSrc.includes('animate-pulse'), false, 'XiaohongshuNoteStudio must not flash animate-pulse while streaming');
    assert.ok(studioSrc.includes('needsSlideSvgs'), 'Full SVG batch serialization must be gated during live streaming preview');
    assert.ok(studioSrc.includes('实时渲染中'), 'Streaming compliance bar must render calm steady progress copy');
    assert.ok(studioSrc.includes('restoreFocusRef={carouselLightboxTriggerRef}'), 'Lightbox focus restoration ref must remain intact');

    const earlyReturnIdx = studioSrc.indexOf('if (!effectiveAst) {\n    return (\n      <LiveCanvasEmptyState');
    assert.ok(earlyReturnIdx > 0);
    const afterEarlyReturn = studioSrc.slice(earlyReturnIdx);
    assert.equal(
      /\buse(?:State|Memo|Effect|Ref|Callback|LayoutEffect|Reducer|Context|StickyScroll|ScopedResetState|ScopedTransientFeedback|AsyncExportGuard)\s*\(/.test(
        afterEarlyReturn,
      ),
      false,
      'No React hooks may be called after conditional early return',
    );
  });
});

describe('Xiaohongshu Streaming Parser & CoW Reducer (CAP-04)', () => {
  it('parses identically across arbitrary SSE chunk sizes and CRLF', () => {
    const baseline = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: false });
    assert.equal(baseline.length, 1);
    assert.equal(baseline[0].state, 'closed');
    assert.equal(baseline[0].hasCommit, true);
    assert.equal(baseline[0].records.length, 10);

    const crlf = SAMPLE_TURN_1.replace(/\n/g, '\r\n');
    for (const chunkSize of [1, 4, 13, 37]) {
      const parser = new StructuredStreamParser(LANGS, { idPrefix: 'xhs' });
      for (let i = 0; i < crlf.length; i += chunkSize) {
        parser.push(crlf.slice(i, i + chunkSize));
      }
      parser.finalize('closed');
      const arts = parser.getArtifacts();
      assert.equal(arts.length, 1);
      assert.deepEqual(arts[0].records, baseline[0].records);
    }
  });

  it('reduces turn 1 & multi-turn replace/move/remove patches and maintains scope-key lineage', () => {
    const [art1] = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: false, idPrefix: 't1' });
    const [art2] = parseStructuredStreamText(SAMPLE_TURN_2_PATCH, LANGS, { isStreaming: false, idPrefix: 't2' });
    const snap1 = toLiveArtifactSnapshot(art1, { source: 'history', runId: 'r1', branchLeafId: 'leaf-1' });
    const snap2 = toLiveArtifactSnapshot(art2, { source: 'history', runId: 'r2', branchLeafId: 'leaf-2' });

    const s1 = reduceXiaohongshuSnapshots([snap1]);
    assert.equal(s1.status, 'committed');
    assert.equal(s1.committed?.revision, 1);
    assert.equal(s1.committed?.theme, 'cream-editorial');
    assert.equal(s1.committed?.cards.length, 7);
    assert.deepEqual(
      s1.committed?.cards.map((c) => c.type),
      Array.from(XIAOHONGSHU_CARD_TYPES),
    );

    const s2 = reduceXiaohongshuSnapshots([snap1, snap2]);
    assert.equal(s2.status, 'committed');
    assert.equal(s2.committed?.revision, 2);
    assert.equal(s2.committed?.theme, 'red-magazine');
    assert.equal(s2.committed?.cards.length, 6);
    assert.deepEqual(
      s2.committed?.cards.map((c) => c.id),
      ['card_1', 'card_2', 'card_4', 'card_3', 'card_5', 'card_6'],
    );
    const updatedCard2 = s2.committed?.cards[1];
    assert.equal(updatedCard2?.type, 'list_card');
    if (updatedCard2?.type === 'list_card') {
      assert.equal(updatedCard2.title, '高效晨间 2 个铁律');
    }

    // Scope key stays identical across multi-turn revisions of the same note despite branchLeafId advance
    const key1 = computeXiaohongshuNoteScopeKey(
      { sessionId: 'sess_1', activeBranchLeafId: 'leaf-1' },
      'xhs_demo',
      [snap1],
    );
    const key2 = computeXiaohongshuNoteScopeKey(
      { sessionId: 'sess_1', activeBranchLeafId: 'leaf-2' },
      'xhs_demo',
      [snap1, snap2],
    );
    const keyOtherSession = computeXiaohongshuNoteScopeKey(
      { sessionId: 'sess_2', activeBranchLeafId: 'leaf-2' },
      'xhs_demo',
      [snap1, snap2],
    );
    assert.equal(key1, key2);
    assert.notEqual(key1, keyOtherSession);
  });

  it('rejects revision conflicts, missing commit ops, and interrupted fences without clobbering committed revision', () => {
    const [art1] = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: false, idPrefix: 't1' });
    const snap1 = toLiveArtifactSnapshot(art1, { source: 'history', runId: 'r1', branchLeafId: 'leaf-1' });

    const staleConflict = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_demo","baseRevision":0,"theme":"dark-aesthetic"}',
      '{"op":"insert","id":"card_x","type":"quote_card","quote":"stale"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [artConflict] = parseStructuredStreamText(staleConflict, LANGS, { isStreaming: false, idPrefix: 't2' });
    const conflictState = reduceXiaohongshuSnapshots([
      snap1,
      toLiveArtifactSnapshot(artConflict, { source: 'history', runId: 'r2', branchLeafId: 'leaf-2' }),
    ]);
    assert.equal(conflictState.status, 'conflict');
    assert.equal(conflictState.hasConflict, true);
    assert.equal(conflictState.committed?.revision, 1);

    const missingCommit = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_nocommit","baseRevision":0}',
      '{"op":"meta","title":"未提交草稿"}',
      '{"op":"insert","id":"card_1","type":"quote_card","quote":"未提交"}',
      '```',
    ].join('\n');
    const [artMissing] = parseStructuredStreamText(missingCommit, LANGS, { isStreaming: false, idPrefix: 't3' });
    const missingState = reduceXiaohongshuSnapshots([
      toLiveArtifactSnapshot(artMissing, { source: 'history', runId: 'r3', branchLeafId: 'leaf-3' }),
    ]);
    assert.equal(missingState.status, 'invalid');
    assert.equal(missingState.committed, null);
    assert.ok(missingState.diagnostics.some((d) => d.code === 'missing_commit_op'));
  });
});

describe('Xiaohongshu 3:4 Standalone SVG Exporter & Scriptless Security (CAP-05)', () => {
  it('renders crisp 900x1200 zero-script standalone SVGs for all 7 card types and all 4 themes', () => {
    const [art] = parseStructuredStreamText(SAMPLE_TURN_1, LANGS, { isStreaming: false });
    const state = reduceXiaohongshuSnapshots([
      toLiveArtifactSnapshot(art, { source: 'history', runId: 'r1', branchLeafId: 'leaf-1' }),
    ]);
    assert.ok(state.committed);

    for (const theme of XIAOHONGSHU_THEME_IDS) {
      const themedAst: XiaohongshuNoteAst = { ...state.committed, theme };
      const svgs = renderAllXiaohongshuSlideSvgs(themedAst);
      assert.equal(svgs.length, 7);
      for (const [idx, svg] of svgs.entries()) {
        assert.ok(svg.startsWith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 1200"'));
        assert.ok(svg.endsWith('</svg>'));
        assert.ok(!/<script/i.test(svg));
        assert.ok(!/\bon[a-z]+\s*=/i.test(svg));
        const guard = verifyXiaohongshuSlideSvg(svg);
        assert.equal(
          guard.safe,
          true,
          `Theme ${theme} slide ${idx + 1} failed scriptless guard: ${guard.reasons.join(', ')}`,
        );
      }

      const gate = validateXiaohongshuExport(themedAst, svgs);
      assert.equal(gate.safe, true, `Export gate failed for theme ${theme}: ${gate.reasons.join(', ')}`);
      assert.ok(gate.bundleHtml && gate.bundleHtml.startsWith('<!doctype html>'));
      assert.ok(!/<script/i.test(gate.bundleHtml));
    }
  });

  it('escapes HTML special characters safely inside standalone SVG and offline HTML bundle', () => {
    const card = parseXiaohongshuCard(
      {
        id: 'card_esc',
        type: 'quote_card',
        quote: '效率 > 蛮干 & 坚持 "每天 30 分钟"',
        author: 'A & B',
      },
      'card_1',
    );
    assert.ok(card);
    const svg = renderXiaohongshuSlideSvg(card, 'minimal-clean', 0, 1, {
      title: '效率 & 复盘',
      author: 'A & B',
    });
    assert.ok(svg.includes('&amp;'));
    assert.ok(svg.includes('&gt;'));
    assert.equal(verifyXiaohongshuSlideSvg(svg).safe, true);
  });
});

describe('Xiaohongshu Compliance Validator & Banned Script Rejection', () => {
  const makeBaseAst = (overrides?: Partial<XiaohongshuNoteAst>): XiaohongshuNoteAst => ({
    noteId: 'xhs_val',
    revision: 1,
    theme: 'cream-editorial',
    meta: {
      title: '十个字以内的爆款标题',
      body: '一段干净合规的小红书种草正文。',
      hashtags: ['效率提升', '干货分享'],
      author: '创作者',
      location: '上海',
      publishDate: '2026-12-30',
    },
    cards: [
      {
        id: 'card_1',
        type: 'cover_poster',
        headline: '封面主标题',
        subtitle: '副标题',
      },
    ],
    ...overrides,
  });

  it('enforces exact Xiaohongshu title (<=20), body (<=1000), card (1..18), and hashtag (<=10) boundaries', () => {
    // Exact 20-char title passes; 21-char title fails
    const title20 = '一二三四五六七八九十一二三四五六七八九十';
    assert.equal(countDisplayChars(title20), XIAOHONGSHU_LIMITS.maxTitleChars);
    assert.equal(
      validateXiaohongshuNote(makeBaseAst({ meta: { ...makeBaseAst().meta, title: title20 } })).status,
      'passed',
    );

    const title21 = `${title20}超`;
    const rTitle = validateXiaohongshuNote(makeBaseAst({ meta: { ...makeBaseAst().meta, title: title21 } }));
    assert.equal(rTitle.status, 'failed');
    assert.ok(rTitle.issues.some((i) => i.ruleId === 'xhs.title.max_length' && i.severity === 'error'));

    // Exact 1000-char body passes; 1001-char body fails
    const body1000 = '字'.repeat(1000);
    const rBody1000 = validateXiaohongshuNote(makeBaseAst({ meta: { ...makeBaseAst().meta, body: body1000 } }));
    assert.notEqual(rBody1000.status, 'failed');

    const rBody1001 = validateXiaohongshuNote(
      makeBaseAst({ meta: { ...makeBaseAst().meta, body: `${body1000}超` } }),
    );
    assert.equal(rBody1001.status, 'failed');
    assert.ok(rBody1001.issues.some((i) => i.ruleId === 'xhs.body.max_length'));

    // Cards 0 and 19 fail; 1 and 18 pass
    assert.equal(validateXiaohongshuNote(makeBaseAst({ cards: [] })).status, 'failed');
    const cards18 = Array.from({ length: 18 }, (_, i) => ({
      id: `card_${i + 1}`,
      type: 'quote_card' as const,
      quote: `金句 ${i + 1}`,
    }));
    assert.equal(validateXiaohongshuNote(makeBaseAst({ cards: cards18 })).status, 'passed');
    const cards19 = [...cards18, { id: 'card_19', type: 'quote_card' as const, quote: '超出' }];
    const rCards19 = validateXiaohongshuNote(makeBaseAst({ cards: cards19 }));
    assert.equal(rCards19.status, 'failed');
    assert.ok(rCards19.issues.some((i) => i.ruleId === 'xhs.cards.range'));

    // Hashtags 10 pass; 11 fail; spaces fail format
    const tags10 = Array.from({ length: 10 }, (_, i) => `话题${i + 1}`);
    assert.equal(
      validateXiaohongshuNote(makeBaseAst({ meta: { ...makeBaseAst().meta, hashtags: tags10 } })).status,
      'passed',
    );
    const rTags11 = validateXiaohongshuNote(
      makeBaseAst({ meta: { ...makeBaseAst().meta, hashtags: [...tags10, '话题11'] } }),
    );
    assert.equal(rTags11.status, 'failed');
    assert.ok(rTags11.issues.some((i) => i.ruleId === 'xhs.hashtags.max_count'));

    const rBadTag = validateXiaohongshuNote(
      makeBaseAst({ meta: { ...makeBaseAst().meta, hashtags: ['包含 空格'] } }),
    );
    assert.equal(rBadTag.status, 'failed');
    assert.ok(rBadTag.issues.some((i) => i.ruleId === 'xhs.hashtags.format'));
  });

  it('rejects banned <script>, inline event handlers, javascript: URIs, and raw HTML tags fail-closed', () => {
    assert.equal(containsBannedMarkupOrScript('<script>alert(1)</script>'), true);
    assert.equal(containsBannedMarkupOrScript('<img src=x onerror=alert(1)>'), true);
    assert.equal(containsBannedMarkupOrScript('javascript:alert(1)'), true);
    assert.equal(containsBannedMarkupOrScript('<div>raw html</div>'), true);
    assert.equal(containsBannedMarkupOrScript('正常中文文案 3 < 5 且 10 > 2 ✨'), false);

    const maliciousAst = makeBaseAst({
      meta: {
        ...makeBaseAst().meta,
        body: '正常开头 <script>alert(1)</script>',
      },
    });
    const svgs = renderAllXiaohongshuSlideSvgs(maliciousAst);
    const gate = validateXiaohongshuExport(maliciousAst, svgs);
    assert.equal(gate.safe, false);
    assert.ok(gate.reasons.includes('xhs.safety.no_raw_html_or_script'));

    // Single-slide SVG export MUST ALSO fail closed when note or card contains banned markup,
    // even though the SVG renderer HTML-escapes `<script>` into `&lt;script&gt;`
    const singleBodyGate = validateXiaohongshuSingleSlideExport(maliciousAst, svgs[0]);
    assert.equal(singleBodyGate.safe, false);
    assert.ok(singleBodyGate.reasons.includes('xhs.safety.no_raw_html_or_script'));

    const maliciousCardAst = makeBaseAst({
      cards: [
        {
          id: 'card_bad',
          type: 'quote_card',
          quote: 'click <iframe src="evil"></iframe>',
        },
      ],
    });
    const rCard = validateXiaohongshuNote(maliciousCardAst);
    assert.equal(rCard.status, 'failed');
    assert.ok(rCard.issues.some((i) => i.ruleId === 'xhs.safety.no_raw_html_or_script'));
    const maliciousCardSvg = renderAllXiaohongshuSlideSvgs(maliciousCardAst)[0];
    const singleCardGate = validateXiaohongshuSingleSlideExport(maliciousCardAst, maliciousCardSvg);
    assert.equal(singleCardGate.safe, false);
    assert.ok(singleCardGate.reasons.includes('xhs.safety.no_raw_html_or_script'));
  });

  it('formats Xiaohongshu paste plain text and normalizes hashtags cleanly', () => {
    assert.deepEqual(normalizeHashtags('#干货 #效率提升, 职场'), ['干货', '效率提升', '职场']);
    const ast = makeBaseAst();
    const formatted = formatXiaohongshuPlainText(ast);
    assert.equal(
      formatted,
      '十个字以内的爆款标题\n\n一段干净合规的小红书种草正文。\n\n#效率提升 #干货分享',
    );
  });

  it('reuses CAP-05 local offline QR encoding, detects private hosts honestly, and requires explicit CAP-14 delivery bindings (P0-3)', () => {
    const localUrl = 'http://localhost:3000/workspace?session=sess_xhs_01';
    assert.equal(isPrivateOrLocalHandoffHost(localUrl), true);
    assert.equal(isPrivateOrLocalHandoffHost('https://studio.example.com/p/tok_abc'), false);
    const qr = encodeQrMatrix(localUrl);
    assert.ok(qr.version >= 1 && qr.version <= 10);
    assert.equal(qr.modules.length, qr.size);

    // Unbound session deliveries (even with similar filenames like note-10.png) MUST NOT be swept
    const deliveries = [
      { revisionId: 'rev_10', filename: 'note-10.png', status: 'available' as const, acceptance: 'passed' as const },
      { revisionId: 'rev_1', filename: 'note-1.png', status: 'available' as const, acceptance: 'passed' as const },
      { revisionId: 'rev_bad', filename: 'note-1-failed.png', status: 'available' as const, acceptance: 'failed' as const },
      { revisionId: 'rev_pending', filename: 'note-1-pending.png', status: 'pending_scan' as const, acceptance: 'passed' as const },
    ];
    assert.deepEqual(resolveExplicitBoundDeliveryRevisionIds(undefined, deliveries), []);
    assert.deepEqual(resolveExplicitBoundDeliveryRevisionIds([], deliveries), []);
    assert.deepEqual(
      resolveExplicitBoundDeliveryRevisionIds(['rev_1', 'rev_1', 'rev_bad', 'rev_pending', 'rev_unknown'], deliveries),
      ['rev_1'],
    );
  });
});
