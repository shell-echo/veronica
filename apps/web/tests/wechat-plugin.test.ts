import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { utf8ByteLength } from '../lib/workspace/htmlCompileUtils.ts';
import { encodeQrMatrix } from '../lib/workspace/qrSvg.ts';
import { parseStructuredStreamText } from '../lib/workspace/structuredStream.ts';
import { toLiveArtifactSnapshot } from '../lib/workspace/liveArtifacts.ts';
import {
  WECHAT_ARTICLE_LANGUAGE,
  WECHAT_LIMITS,
  WECHAT_THEMES,
} from '../plugins/wechat/articleSchema.ts';
import { compileWeChatArticle } from '../plugins/wechat/compiler.ts';
import {
  WECHAT_AUTHENTIC_FONT_STACK,
  WECHAT_PREVIEW_INTERACTION_COUNTS,
  WECHAT_VIEWPORT_WIDTHS,
  buildWeChatBudgetMeter,
  buildWeChatPreviewQrPayload,
  extractActiveWeChatJsonlSource,
  formatWeChatPublishMeta,
  resolveWeChatArticleDisplayPalette,
  resolveWeChatChromePalette,
} from '../plugins/wechat/previewChromeModel.ts';
import { reduceWeChatSnapshots } from '../plugins/wechat/reducer.ts';
import {
  WECHAT_OUTPUT_HINT,
  WECHAT_RECOMMENDED_BLOCK_RANGE,
  WECHAT_SKILL_ROUTING_HINT,
  WECHAT_TARGET_CHAR_RANGE,
} from '../plugins/wechat/skillConfig.ts';
import { isWellFormedUnicode } from '../plugins/wechat/svgTextLayout.ts';
import {
  validateWeChatCompilation,
  validateWeChatExportPayload,
} from '../plugins/wechat/validator.ts';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WECHAT_DIR = path.resolve(__dirname, '../plugins/wechat');
const LANGS = new Set<string>([WECHAT_ARTICLE_LANGUAGE]);

describe('WeChat Skill Prompt Rules & Model Routing Contract', () => {
  it('enforces preferAutoRoute: false without fast_triage hijacking so live selected models are respected', () => {
    assert.equal(WECHAT_SKILL_ROUTING_HINT.preferAutoRoute, false);
    assert.equal(WECHAT_SKILL_ROUTING_HINT.taskTag, undefined);

    const pluginSrc = fs.readFileSync(path.join(WECHAT_DIR, 'plugin.tsx'), 'utf-8');
    assert.ok(pluginSrc.includes('routingHint: WECHAT_SKILL_ROUTING_HINT'));
    assert.ok(pluginSrc.includes('outputHint: WECHAT_OUTPUT_HINT'));
    assert.ok(!/preferAutoRoute\s*:\s*true/.test(pluginSrc));
  });

  it('reinforces zero <script>/on*/CDN, 6–10 block budget under 20,000 chars, and continuation rules', () => {
    assert.equal(WECHAT_RECOMMENDED_BLOCK_RANGE.min, 6);
    assert.equal(WECHAT_RECOMMENDED_BLOCK_RANGE.max, 10);
    assert.equal(WECHAT_TARGET_CHAR_RANGE.min, 8_000);
    assert.equal(WECHAT_TARGET_CHAR_RANGE.max, 15_000);
    assert.equal(WECHAT_TARGET_CHAR_RANGE.hardCeiling, 20_000);

    assert.ok(WECHAT_OUTPUT_HINT.includes('```wechat-article'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('<script>'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('on*'));
    assert.ok(/CDN|外链 CSS/i.test(WECHAT_OUTPUT_HINT));
    assert.ok(WECHAT_OUTPUT_HINT.includes('6–10'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('20,000'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('8,000–15,000'));

    for (const blockType of ['flip_card', 'expand_drawer', 'swipe_deck', 'quiz_card', 'svg_chart']) {
      assert.ok(WECHAT_OUTPUT_HINT.includes(blockType), `Missing block guidance: ${blockType}`);
    }

    // Continuation rules for interrupted partial turns
    assert.ok(WECHAT_OUTPUT_HINT.includes('articleId'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('expectedBlocks'));
    assert.ok(WECHAT_OUTPUT_HINT.includes('断点续写'));
  });
});

describe('WeChat Authentic Mobile (375px) & PC (677px) Layout Chrome Model', () => {
  it('defines authentic Mobile 375px and PC 677px viewport widths and light/dark palettes', () => {
    assert.equal(WECHAT_VIEWPORT_WIDTHS.mobile, 375);
    assert.equal(WECHAT_VIEWPORT_WIDTHS.pc, 677);
    assert.ok(WECHAT_AUTHENTIC_FONT_STACK.includes('PingFang SC'));

    const light = resolveWeChatChromePalette(false);
    assert.equal(light.mode, 'light');
    assert.equal(light.pcCanvasBg, '#f5f5f5');
    assert.equal(light.sheetBg, '#ffffff');
    assert.equal(light.bodyColor, '#191919');
    assert.equal(light.accountLinkColor, '#576b95');

    const dark = resolveWeChatChromePalette(true);
    assert.equal(dark.mode, 'dark');
    assert.equal(dark.pcCanvasBg, '#111111');
    assert.equal(dark.sheetBg, '#191919');
    assert.equal(dark.bodyColor, '#d6d6d6');
    assert.equal(dark.accountLinkColor, '#7d90a9');
    assert.equal(dark.qrFg, '#191919');
    assert.equal(dark.qrBg, '#ffffff');

    // Every theme aligns cleanly to WeChat authentic Light (#ffffff/#191919) and Dark (#191919/#d6d6d6)
    for (const theme of Object.values(WECHAT_THEMES)) {
      const dispLight = resolveWeChatArticleDisplayPalette(theme, false);
      assert.equal(dispLight.pageBg, '#ffffff');
      assert.equal(dispLight.inkPrimary, '#191919');
      assert.equal(dispLight.inkSecondary, '#191919');
      assert.equal(dispLight.accent, theme.accent);

      const dispDark = resolveWeChatArticleDisplayPalette(theme, true);
      assert.equal(dispDark.pageBg, '#191919');
      assert.equal(dispDark.inkSecondary, '#d6d6d6');
      assert.equal(dispDark.accent, theme.accent);
    }
  });

  it('formats authentic bilingual WeChat article publish date, IP region, and footer metadata', () => {
    const zhDefault = formatWeChatPublishMeta('zh-CN');
    assert.equal(zhDefault.originalBadge, '原创');
    assert.equal(zhDefault.publishDateIp, '2026年12月30日 · 上海');
    assert.equal(zhDefault.modifiedLabel, '修改于 2026年12月30日');
    assert.equal(zhDefault.readCountLabel, '阅读 10万+');
    assert.equal(zhDefault.pcQrHeading, '微信扫一扫');
    assert.equal(zhDefault.pcQrSubheading, '关注该公众号');

    const enDefault = formatWeChatPublishMeta('en');
    assert.equal(enDefault.originalBadge, 'Original');
    assert.equal(enDefault.publishDateIp, 'Dec 30, 2026 · Shanghai');
    assert.equal(enDefault.modifiedLabel, 'Modified Dec 30, 2026');
    assert.equal(enDefault.readCountLabel, 'Reads 100k+');

    const customZh = formatWeChatPublishMeta('zh-CN', new Date(2027, 4, 8));
    assert.equal(customZh.publishDateIp, '2027年5月8日 · 上海');
    assert.equal(customZh.modifiedLabel, '修改于 2027年5月8日');

    assert.ok(WECHAT_PREVIEW_INTERACTION_COUNTS.like > 0);
    assert.ok(WECHAT_PREVIEW_INTERACTION_COUNTS.wow > 0);
  });

  it('computes live 0 / 20,000 character budget meter thresholds accurately', () => {
    const empty = buildWeChatBudgetMeter(0);
    assert.equal(empty.ratioPercent, 0);
    assert.equal(empty.tone, 'safe');
    assert.equal(empty.label, '0 / 20,000');

    const healthy = buildWeChatBudgetMeter(11_420);
    assert.equal(healthy.ratioPercent, 57);
    assert.equal(healthy.tone, 'safe');
    assert.equal(healthy.label, '11,420 / 20,000');

    const warn = buildWeChatBudgetMeter(16_500);
    assert.equal(warn.ratioPercent, 83);
    assert.equal(warn.tone, 'warning');

    const over = buildWeChatBudgetMeter(22_500);
    assert.equal(over.ratioPercent, 100);
    assert.equal(over.tone, 'danger');
  });

  it('projects live JSONL stream lines and partial line preview cleanly without duplication', () => {
    const streamingText = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_live","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"实时施工测试","author":"Veronica"}',
      '{"op":"insert","id":"blk_hero","type":"hero","headline":"主标题"}',
      '{"op":"insert","id":"blk_p1","type":"paragraph","text":"正在输入',
    ].join('\n');
    const parsed = parseStructuredStreamText(streamingText, LANGS, { isStreaming: true });
    const snap = toLiveArtifactSnapshot(parsed[0], {
      source: 'live_stream',
      runId: 'run-live',
      branchLeafId: 'leaf-1',
    });
    const state = reduceWeChatSnapshots([snap]);
    const liveSrc = extractActiveWeChatJsonlSource([snap], state.partialLinePreview);

    assert.equal(liveSrc.totalLines, 4);
    assert.equal(liveSrc.lines[0].op, 'begin');
    assert.equal(liveSrc.lines[1].op, 'meta');
    assert.equal(liveSrc.lines[2].op, 'insert');
    assert.equal(liveSrc.lines[2].blockType, 'hero');
    assert.equal(liveSrc.lines[2].blockId, 'blk_hero');
    assert.equal(liveSrc.lines[3].isPartial, true);
    assert.equal(liveSrc.lines[3].op, 'insert');
    assert.equal(liveSrc.lines[3].blockType, 'paragraph');
  });

  it('builds Unicode-safe non-URL local QR preview payloads within 200 UTF-8 bytes even for ZWJ emojis', () => {
    const cases = [
      'Veronica编辑部',
      '极客前端😀🚀'.repeat(8),
      '👨‍👩‍👧‍👦'.repeat(24),
      '🏴󠁧󠁢󠁥󠁮󠁧󠁿'.repeat(30),
      '👩🏽‍💻'.repeat(24),
      '',
      '  \n\t  ',
    ];
    for (const name of cases) {
      const payload = buildWeChatPreviewQrPayload(name);
      assert.equal(isWellFormedUnicode(payload), true);
      assert.ok(
        utf8ByteLength(payload) <= 200,
        `QR preview payload exceeded 200 UTF-8 bytes: ${utf8ByteLength(payload)}`,
      );
      assert.ok(!/^https?:\/\//i.test(payload), 'Preview QR payload must not emit external URLs');
      const matrix = encodeQrMatrix(payload);
      assert.ok(matrix.size >= 21);
      assert.equal(matrix.modules.length, matrix.size);
    }
  });
});

describe('WeChat 6–10 Block Budget Compliance & Partial-Turn Continuation', () => {
  it('compiles a full 8-block interactive article safely within 8,000–15,000 chars and passes all export gates', () => {
    const turnText = [
      '先为你规划一篇 8 模块高互动推文。',
      '',
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_budget8","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"为什么企业级智能体需要安全护栏","author":"Veronica编辑部","digest":"一文读懂声明式架构、可观测性与零脚本隔离如何护航生产级智能体。","issueLabel":"Vol.12"}',
      '{"op":"insert","id":"blk_hero","type":"hero","kicker":"DEEP DIVE","headline":"给智能体装上工程级护栏","subtitle":"用可验证契约替代脆弱提示词约束","badge":"互动长文"}',
      '{"op":"insert","id":"blk_p1","type":"paragraph","text":"在企业真实场景中，大模型能力本身很少是上线瓶颈，真正的风险来自不可控的工具调用、越权数据访问与难以复现的线上故障。","lead":true}',
      '{"op":"insert","id":"blk_s1","type":"stat_grid","items":[{"value":"99.4%","label":"策略拦截准确率","note":"基于离线回归"},{"value":"3 层","label":"纵深隔离边界","note":"契约/沙箱/审计"},{"value":"<15k","label":"合规字符预算","note":"稳定低于草稿红线"}]}',
      '{"op":"insert","id":"blk_f1","type":"flip_card","frontBadge":"点击翻卡","frontTitle":"为什么纯提示词无法兜底生产安全？","frontHint":"轻触揭晓 →","backBadge":"核心结论","backTitle":"权限与校验必须前移到确定性代码层","backBody":"模型输出天然具有概率性，只有将参数校验、作用域隔离与审批状态机沉淀为确定性契约，才能实现 fail-closed 保障。"}',
      '{"op":"insert","id":"blk_ch1","type":"svg_chart","title":"引入治理护栏前后指标对比","kind":"bar","items":[{"label":"一次通过率","value":94,"max":100,"unit":"%","highlight":true},{"label":"人工返工率","value":12,"max":100,"unit":"%"},{"label":"高危误触发","value":1,"max":100,"unit":"%"}]}',
      '{"op":"insert","id":"blk_d1","type":"swipe_deck","hint":"← 左右滑动查看三道护栏 →","cards":[{"tag":"01","title":"声明式结构化协议","body":"用封闭 Schema 替代自由拼接 HTML，杜绝脚本注入与排版漂移。","footer":"契约先行"},{"tag":"02","title":"零脚本预览沙箱","body":"编译产物经结构与 DOM 双校验后再装入零权限 iframe。","footer":"安全隔离"},{"tag":"03","title":"可回放审计链路","body":"每次工具调用与产物发布都绑定会话分支与摘要证据。","footer":"全程可溯"}]}',
      '{"op":"insert","id":"blk_q1","type":"quiz_card","question":"在微信公众号推文中，哪类交互最稳定兼容？","options":[{"label":"白名单内联样式 + 自包含 SVG SMIL","feedback":"正确，粘贴保存草稿后仍保留原生触发效果。","isCorrect":true},{"label":"外链 JavaScript 事件脚本","feedback":"微信后台会直接清洗 script 与 on* 事件处理器。"}],"explanation":"公众号正文禁用脚本，声明式编译为白名单内联样式与受限 SMIL 是最稳妥路径。"}',
      '{"op":"insert","id":"blk_cta","type":"cta","headline":"你的团队最关心哪一环智能体治理？","body":"欢迎在评论区留言交流，点击在看把这篇架构笔记分享给研发伙伴。","actionLabel":"点个在看"}',
      '{"op":"commit","expectedBlocks":8}',
      '```',
      '',
      '如需切换主题或增补抽屉模块，直接告诉我即可。',
    ].join('\n');

    const parsed = parseStructuredStreamText(turnText, LANGS, { isStreaming: false });
    assert.equal(parsed.length, 1);
    const snap = toLiveArtifactSnapshot(parsed[0], {
      source: 'history',
      runId: null,
      branchLeafId: 'leaf-budget',
    });
    const state = reduceWeChatSnapshots([snap]);
    assert.equal(state.status, 'committed');
    assert.ok(state.committed);
    assert.equal(state.committed.blocks.length, 8);
    assert.ok(
      state.committed.blocks.length >= WECHAT_RECOMMENDED_BLOCK_RANGE.min &&
        state.committed.blocks.length <= WECHAT_RECOMMENDED_BLOCK_RANGE.max,
    );

    const compiled = compileWeChatArticle(state.committed);
    const report = validateWeChatCompilation(state.committed, compiled);

    assert.equal(report.tier1Status, 'passed');
    assert.equal(report.smilSafeForPreview, true);
    assert.ok(compiled.maxDomDepth <= WECHAT_LIMITS.maxNestingDepth);
    assert.ok(
      compiled.charCount >= WECHAT_TARGET_CHAR_RANGE.min &&
        compiled.charCount <= WECHAT_TARGET_CHAR_RANGE.max,
      `Expected compiled charCount in [8000, 15000], got ${compiled.charCount}`,
    );
    assert.ok(compiled.charCount < WECHAT_LIMITS.maxContentChars);
    assert.ok(!/<script\b/i.test(compiled.html));
    assert.ok(!/\son[a-z]+\s*=/i.test(compiled.html));
    assert.equal(compiled.hasClickSmil, true);
    assert.equal(compiled.hasSwipeInteraction, true);

    for (const kind of ['interactive_rich_copy', 'static_copy', 'interactive_copy', 'download_html'] as const) {
      const gate = validateWeChatExportPayload(kind, compiled, state.committed.meta.title);
      assert.equal(gate.safe, true, `Export gate ${kind} failed: ${gate.reasons.join(', ')}`);
    }
  });

  it('supports partial-turn interrupted draft followed by clean continuation commit', () => {
    const partialText = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_cont","baseRevision":0,"theme":"minimal-paper"}',
      '{"op":"meta","title":"断点续写验证","author":"Veronica"}',
      '{"op":"insert","id":"blk_1","type":"hero","headline":"第一阶段"}',
      '{"op":"insert","id":"blk_2","type":"paragraph","text":"已生成首段内容。"}',
    ].join('\n');

    const partialParsed = parseStructuredStreamText(partialText, LANGS, { isStreaming: false })[0];
    const partialSnap = toLiveArtifactSnapshot(partialParsed, {
      source: 'interrupted',
      runId: 'run-1',
      branchLeafId: 'leaf-1',
    });
    const interruptedState = reduceWeChatSnapshots([partialSnap]);
    assert.equal(interruptedState.status, 'interrupted');
    assert.equal(interruptedState.committed, null);
    assert.equal(interruptedState.working?.blocks.length, 2);

    const mergedFullText = [
      partialText,
      '{"op":"insert","id":"blk_3","type":"cta","headline":"续写完成","body":"全部模块已补齐。"}',
      '{"op":"commit","expectedBlocks":3}',
      '```',
    ].join('\n');
    const finalParsed = parseStructuredStreamText(mergedFullText, LANGS, { isStreaming: false })[0];
    const finalSnap = toLiveArtifactSnapshot(finalParsed, {
      source: 'history',
      runId: 'run-2',
      branchLeafId: 'leaf-2',
    });
    const committedState = reduceWeChatSnapshots([partialSnap, finalSnap]);
    assert.equal(committedState.status, 'committed');
    assert.equal(committedState.committed?.blocks.length, 3);
    assert.equal(committedState.committed?.articleId, 'art_cont');
  });
});

describe('WeChat Plugin UI Security, Zero-External-URL & Platform Primitive Reuse Hygiene', () => {
  it('reuses CAP-04/CAP-05 primitives with zero scripts, zero dangerouslySetInnerHTML, and zero external image URLs', () => {
    const uiFiles = [
      'WeChatArticleChrome.tsx',
      'WeChatArticleStudio.tsx',
      'WeChatSmilPreview.tsx',
      'plugin.tsx',
    ];

    for (const file of uiFiles) {
      const src = fs.readFileSync(path.join(WECHAT_DIR, file), 'utf-8');
      assert.ok(!/<script\b/i.test(src), `Forbidden <script> found in ${file}`);
      assert.ok(!/allow-scripts/i.test(src), `Forbidden allow-scripts found in ${file}`);
      assert.ok(!/unsafe-inline/i.test(src), `Forbidden unsafe-inline found in ${file}`);
      assert.ok(!/dangerouslySetInnerHTML/i.test(src), `Forbidden dangerouslySetInnerHTML found in ${file}`);
      assert.ok(!/\beval\s*\(/.test(src), `Forbidden eval() found in ${file}`);
      assert.ok(!/<img\b/i.test(src), `Unexpected external <img> tag in ${file}`);

      // Strip only the standard XML SVG namespace before asserting zero external HTTP(S) URLs
      const withoutSvgNs = src.replaceAll('http://www.w3.org/2000/svg', '');
      assert.ok(!/https?:\/\//i.test(withoutSvgNs), `External URL found in ${file}`);
    }

    const chromeSrc = fs.readFileSync(path.join(WECHAT_DIR, 'WeChatArticleChrome.tsx'), 'utf-8');
    assert.ok(chromeSrc.includes("from '@/lib/workspace/qrSvg'"));
    assert.ok(chromeSrc.includes("from '@/lib/workspace/useStickyScroll'"));
    assert.ok(chromeSrc.includes('wechat-mobile-frame'));
    assert.ok(chromeSrc.includes('wechat-pc-frame'));
    assert.ok(chromeSrc.includes('wechat-pc-qr-widget'));
    assert.ok(chromeSrc.includes('@[880px]:flex'));
    assert.ok(!chromeSrc.includes('@[845px]:flex'));
    assert.ok(chromeSrc.includes('mp.weixin.qq.com'));

    const studioSrc = fs.readFileSync(path.join(WECHAT_DIR, 'WeChatArticleStudio.tsx'), 'utf-8');
    // Rules of Hooks regression guard: no React hook call may appear after the empty-state early return in WeChatArticleStudio
    const emptyReturnIdx = studioSrc.indexOf('if (!effectiveAst || !compiled || !report)');
    assert.ok(emptyReturnIdx > 0, 'Expected empty-state early return in WeChatArticleStudio');
    const afterEarlyReturn = studioSrc.slice(emptyReturnIdx);
    assert.ok(
      !/\buse(?:State|Memo|Effect|Ref|Callback|LayoutEffect|Reducer|Context|StickyScroll)\s*\(/.test(
        afterEarlyReturn,
      ),
      'React hook called after conditional early return in WeChatArticleStudio.tsx',
    );
    assert.ok(studioSrc.includes('LiveCanvasShell'));
    assert.ok(studioSrc.includes('copyDualMimeHtmlToClipboard'));
    for (const tabId of ['live_react', 'smil_iframe', 'static_copy', 'source', 'split_live']) {
      assert.ok(studioSrc.includes(`'${tabId}'`), `Missing studio mode ${tabId}`);
    }

    const smilSrc = fs.readFileSync(path.join(WECHAT_DIR, 'WeChatSmilPreview.tsx'), 'utf-8');
    assert.ok(smilSrc.includes('CompilerOnlyScriptlessFrame'));
    assert.ok(smilSrc.includes('WECHAT_TRACK2_POLICY'));

    // Forward-compatibility guardrails: zero `next/*` imports across all wechat plugin files,
    // zero React/DOM imports in pure TS helpers, zero `transition-all`, and `tabular-nums` + `scrollbar-gutter:stable`.
    const allWeChatTsFiles = fs
      .readdirSync(WECHAT_DIR)
      .filter((f) => f.endsWith('.ts') || f.endsWith('.tsx'));
    for (const file of allWeChatTsFiles) {
      const src = fs.readFileSync(path.join(WECHAT_DIR, file), 'utf-8');
      assert.ok(!/from\s+['"]next\//.test(src), `Forbidden next/* import in ${file}`);
      if (file.endsWith('.tsx')) {
        assert.ok(!/\btransition-all\b/.test(src), `Avoid transition-all in ${file}`);
      }
    }
    for (const pureHelper of ['skillConfig.ts', 'previewChromeModel.ts']) {
      const src = fs.readFileSync(path.join(WECHAT_DIR, pureHelper), 'utf-8');
      assert.ok(!/from\s+['"]react['"]/.test(src), `Pure helper ${pureHelper} must not import react`);
    }
    assert.ok(chromeSrc.includes('tabular-nums'));
    assert.ok(chromeSrc.includes('[scrollbar-gutter:stable]'));
    assert.ok(studioSrc.includes('tabular-nums'));
    assert.ok(studioSrc.includes('[scrollbar-gutter:stable]'));
  });
});
