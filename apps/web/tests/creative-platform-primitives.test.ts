import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';

import { AsyncExportGenerationController } from '../lib/workspace/asyncExportGuard.ts';
import {
  extractFollowUpsFromContent,
  stripFollowUpFences,
} from '../lib/workspace/followups.ts';
import { toLiveArtifactSnapshot } from '../lib/workspace/liveArtifacts.ts';
import { projectActiveJsonlSource } from '../lib/workspace/liveJsonlView.ts';
import {
  STRICT_STATIC_SVG_RASTER_POLICY,
  prepareSafeSvgForRasterization,
} from '../lib/workspace/staticSvgPolicy.ts';
import {
  buildStoreZipBytes,
  crc32,
  sanitizeZipEntryName,
} from '../lib/workspace/storeZip.ts';
import {
  formatCrossSegmentCopyText,
  parseStructuredStreamText,
  projectLiveTurnTail,
  projectReadableProseForCopy,
} from '../lib/workspace/structuredStream.ts';
import {
  computeDocumentContentDigest,
  computeStructuredDocumentScopeKey,
  isCommittedDocumentExportable,
  isOnlyCommitCountMismatch,
} from '../lib/workspace/structuredDocumentReducer.ts';
import {
  rasterizeScriptlessSvgBatchToPngs,
  rasterizeScriptlessSvgToPngBlob,
} from '../lib/workspace/svgRasterize.browser.ts';
import {
  computeBadgeLayout,
  layoutSvgText,
  measureTextUnits,
} from '../lib/workspace/svgTextLayout.ts';
import * as sdk from '../sdk/index.ts';
import {
  buildWeChatReconcileCommitPrompt,
  buildWeChatReconcileCommitPromptResult,
  reduceWeChatSnapshots,
} from '../plugins/wechat/reducer.ts';
import { WECHAT_ARTICLE_LANGUAGE } from '../plugins/wechat/articleSchema.ts';
import {
  XIAOHONGSHU_NOTE_LANGUAGE,
  type XiaohongshuNoteAst,
} from '../plugins/xiaohongshu/noteSchema.ts';
import {
  buildXiaohongshuReconcileCommitPrompt,
  buildXiaohongshuReconcileCommitPromptResult,
  reduceXiaohongshuSnapshots,
} from '../plugins/xiaohongshu/reducer.ts';
import {
  XIAOHONGSHU_PNG_EXPORT_SIZE,
  buildXiaohongshuSlideFilename,
  renderXiaohongshuSlideSvg,
} from '../plugins/xiaohongshu/svgCardExporter.ts';
import { XIAOHONGSHU_SVG_POLICY } from '../plugins/xiaohongshu/validator.ts';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB_ROOT = path.resolve(__dirname, '..');

describe('Follow-Up Control Fence Scanner (CAP-04)', () => {
  it('extracts valid follow-up blocks and always strips malformed or unclosed internal fences', () => {
    const valid = [
      '已完成初稿！',
      '```veronica-followup',
      JSON.stringify({
        question: '下一步想怎么优化？',
        options: ['强化标题钩子', '补充案例卡片'],
      }),
      '```',
    ].join('\n');
    const parsedValid = extractFollowUpsFromContent(valid);
    assert.equal(parsedValid.hadFollowUpFence, true);
    assert.equal(parsedValid.cleanedContent, '已完成初稿！');
    assert.equal(parsedValid.followUps.length, 1);
    assert.deepEqual(parsedValid.followUps[0].options, ['强化标题钩子', '补充案例卡片']);

    // Malformed unescaped quotes inside veronica-followup: never leaks raw JSON into prose
    const malformed = [
      '已按你的要求完成推文。',
      '```veronica-followup',
      '{"question":"接下来想优化哪一块？","options":["优化"开头"钩子","切换主题"]}',
      '```',
      '欢迎随时告诉我修改建议。',
    ].join('\n');
    const parsedMalformed = extractFollowUpsFromContent(malformed);
    assert.equal(parsedMalformed.hadFollowUpFence, true);
    assert.equal(parsedMalformed.followUps.length, 0);
    assert.ok(!parsedMalformed.cleanedContent.includes('veronica-followup'));
    assert.ok(!parsedMalformed.cleanedContent.includes('"options"'));
    assert.ok(parsedMalformed.cleanedContent.includes('已按你的要求完成推文。'));
    assert.ok(parsedMalformed.cleanedContent.includes('欢迎随时告诉我修改建议。'));

    // Unclosed trailing veronica-followup during streaming or cutoff: stripped cleanly, zero partial chips
    const unclosed = '总结说明如下。\n```veronica-followup\n{"question":"未闭合","options":["选项1"';
    const parsedUnclosed = extractFollowUpsFromContent(unclosed);
    assert.equal(parsedUnclosed.hadFollowUpFence, true);
    assert.equal(parsedUnclosed.followUps.length, 0);
    assert.equal(parsedUnclosed.cleanedContent, '总结说明如下。');

    // Message containing ONLY a veronica-followup block yields empty cleanedContent with hadFollowUpFence=true
    const onlyFence = '```veronica-followup\n{broken\n```';
    const parsedOnly = extractFollowUpsFromContent(onlyFence);
    assert.equal(parsedOnly.hadFollowUpFence, true);
    assert.equal(parsedOnly.cleanedContent, '');
    assert.equal(parsedOnly.followUps.length, 0);
  });

  it('preserves nested veronica-followup examples inside outer & list-indented markdown fences and handles standalone CR endings', () => {
    const docExample = [
      '示例文档：',
      '````markdown',
      '```veronica-followup',
      '{"question":"Demo","options":["A"]}',
      '```',
      '````',
      '正文继续。',
    ].join('\n');
    const parsed = extractFollowUpsFromContent(docExample);
    assert.equal(parsed.hadFollowUpFence, false);
    assert.equal(parsed.followUps.length, 0);
    assert.equal(parsed.cleanedContent, docExample);
    assert.equal(stripFollowUpFences(docExample), docExample);

    // List-indented 4-backtick outer fence containing a veronica-followup example MUST stay intact
    const listNestedExample = [
      '- 示例列表：',
      '  ````markdown',
      '  ```veronica-followup',
      '  {"question":"List Demo","options":["Opt A"]}',
      '  ```',
      '  ````',
      '- 后续说明。',
    ].join('\n');
    const parsedList = extractFollowUpsFromContent(listNestedExample);
    assert.equal(parsedList.hadFollowUpFence, false);
    assert.equal(parsedList.followUps.length, 0);
    assert.equal(parsedList.cleanedContent, listNestedExample);

    // Standalone CR (\r) line endings MUST still strip standalone veronica-followup fences
    const crOnly = '正文开篇\r```veronica-followup\r{"question":"CR","options":["继续"]}\r```\r正文结尾';
    const parsedCr = extractFollowUpsFromContent(crOnly);
    assert.equal(parsedCr.hadFollowUpFence, true);
    assert.equal(parsedCr.followUps.length, 1);
    assert.equal(parsedCr.cleanedContent, '正文开篇\n正文结尾');

    // Copy & interrupted tail projection paths MUST also strip veronica-followup even when no structured languages are registered
    const interruptedWithFollowUp = '已生成部分结论\n```veronica-followup\n{"options":["重试"';
    const tailNoLangs = projectLiveTurnTail([], interruptedWithFollowUp, new Set());
    assert.equal(tailNoLangs.displayText, '已生成部分结论');
    assert.equal(tailNoLangs.copyText, '已生成部分结论');
    assert.equal(projectReadableProseForCopy(interruptedWithFollowUp, new Set(['wechat-article'])), '已生成部分结论');
    assert.equal(formatCrossSegmentCopyText(interruptedWithFollowUp, []), '已生成部分结论');

    // CommonMark container termination (P1-C): unclosed fence inside blockquote / list / 4-space code
    // MUST implicitly close when exiting container so trailing top-level veronica-followup is stripped
    const unclosedBlockquote = [
      '> ```js',
      '> example',
      '',
      '```veronica-followup',
      '{"options":["yes"]}',
      '```',
    ].join('\n');
    const parsedBq = extractFollowUpsFromContent(unclosedBlockquote);
    assert.equal(parsedBq.hadFollowUpFence, true);
    assert.deepEqual(parsedBq.followUps, [{ question: undefined, options: ['yes'] }]);
    assert.ok(!parsedBq.cleanedContent.includes('veronica-followup'));
    assert.ok(!projectLiveTurnTail([], unclosedBlockquote, new Set()).copyText.includes('veronica-followup'));

    const unclosedListFence = [
      '- item',
      '  ```js',
      '  const x = 1;',
      '',
      '```veronica-followup',
      '{"options":["next"]}',
      '```',
    ].join('\n');
    const parsedUnclosedList = extractFollowUpsFromContent(unclosedListFence);
    assert.equal(parsedUnclosedList.hadFollowUpFence, true);
    assert.equal(parsedUnclosedList.followUps.length, 1);
    assert.ok(!parsedUnclosedList.cleanedContent.includes('veronica-followup'));

    const indentedCodeBeforeFollowup = [
      '    ```js',
      '    const a = 1;',
      '',
      '',
      '    const b = 2;',
      '',
      '```veronica-followup',
      '{"options":["go"]}',
      '```',
    ].join('\n');
    const parsedIndented = extractFollowUpsFromContent(indentedCodeBeforeFollowup);
    assert.equal(parsedIndented.hadFollowUpFence, true);
    assert.equal(parsedIndented.followUps.length, 1);
    assert.ok(!parsedIndented.cleanedContent.includes('veronica-followup'));
    assert.equal(
      parsedIndented.cleanedContent,
      '    ```js\n    const a = 1;\n\n\n    const b = 2;',
      'Leading 4-space indentation AND internal blank lines inside indented code MUST stay intact',
    );

    // CommonMark marker width checks:
    // 1) 1-space indent does NOT continue `- outer` (content col = 2) -> top-level control fence!
    const oneSpaceAfterDash = [
      '- outer',
      '',
      ' ~~~veronica-followup',
      ' {"options":["go"]}',
      ' ~~~',
    ].join('\n');
    const parsedOneSpace = extractFollowUpsFromContent(oneSpaceAfterDash);
    assert.equal(parsedOneSpace.hadFollowUpFence, true);
    assert.deepEqual(parsedOneSpace.followUps, [{ question: undefined, options: ['go'] }]);
    assert.equal(parsedOneSpace.cleanedContent, '- outer');

    // 2) 2-space indent does NOT continue `10. outer` (content col = 4) -> top-level control fence!
    const twoSpaceAfterOrdered10 = [
      '10. outer',
      '',
      '  ~~~veronica-followup',
      '  {"options":["go10"]}',
      '  ~~~',
    ].join('\n');
    const parsedOrdered10 = extractFollowUpsFromContent(twoSpaceAfterOrdered10);
    assert.equal(parsedOrdered10.hadFollowUpFence, true);
    assert.deepEqual(parsedOrdered10.followUps, [{ question: undefined, options: ['go10'] }]);
    assert.equal(parsedOrdered10.cleanedContent, '10. outer');

    // 3) Empty bare list marker `-` (content col = 2) followed IMMEDIATELY by 2-space indented fence stays INSIDE list!
    const bareDashList = [
      '-',
      '  ~~~veronica-followup',
      '  {"options":["must-stay-inside-list"]}',
      '  ~~~',
    ].join('\n');
    const parsedBareDash = extractFollowUpsFromContent(bareDashList);
    assert.equal(parsedBareDash.hadFollowUpFence, false);
    assert.equal(parsedBareDash.followUps.length, 0);
    assert.equal(parsedBareDash.cleanedContent, bareDashList);

    // 4) Empty bare list marker `-` followed by a BLANK line terminates the empty list item (CommonMark §5.2)
    //    so a subsequent 2-space indented fence IS a top-level control fence!
    const bareDashThenBlank = [
      '-',
      '',
      '  ~~~veronica-followup',
      '  {"options":["after-empty-list"]}',
      '  ~~~',
    ].join('\n');
    const parsedBareBlank = extractFollowUpsFromContent(bareDashThenBlank);
    assert.equal(parsedBareBlank.hadFollowUpFence, true);
    assert.deepEqual(parsedBareBlank.followUps, [{ question: undefined, options: ['after-empty-list'] }]);
    assert.equal(parsedBareBlank.cleanedContent, '-');

    // 5) Setext heading underline (`Title\n-`) is NOT an empty list item (CommonMark §4.3)
    //    so a subsequent 2-space indented fence IS a top-level control fence!
    const setextHeadingThenFollowup = [
      'Title',
      '-',
      '',
      '  ```veronica-followup',
      '  {"options":["after-setext"]}',
      '  ```',
    ].join('\n');
    const parsedSetext = extractFollowUpsFromContent(setextHeadingThenFollowup);
    assert.equal(parsedSetext.hadFollowUpFence, true);
    assert.deepEqual(parsedSetext.followUps, [{ question: undefined, options: ['after-setext'] }]);
    assert.equal(parsedSetext.cleanedContent, 'Title\n-');

    // 6) Paragraph interruption rules (CommonMark §5.2): empty `*` after paragraph or blockquote does NOT open a list,
    //    whereas sibling `2. second` after `1. first` continues the ordered list!
    const paraStarFollowup = 'foo\n*\n  ~~~veronica-followup\n  {"options":["after-para-star"]}\n  ~~~';
    assert.equal(extractFollowUpsFromContent(paraStarFollowup).hadFollowUpFence, true);
    const bqDashFollowup = '> q\n-\n  ~~~veronica-followup\n  {"options":["after-bq-dash"]}\n  ~~~';
    assert.equal(extractFollowUpsFromContent(bqDashFollowup).hadFollowUpFence, true);
    const orderedSiblingFence = '1. first\n2. second\n   ~~~veronica-followup\n   {"options":["stay-in-ordered"]}\n   ~~~';
    assert.equal(extractFollowUpsFromContent(orderedSiblingFence).hadFollowUpFence, false);

    // 7) Lazy list continuation (`- first\ncontinued\n  ```...`) stays inside the list item,
    //    while 4-space paragraph continuation (`foo\n    continued\n2. second`) keeps paragraph state active!
    const lazyListFence = '- first\ncontinued\n  ```veronica-followup\n  {"options":["stay"]}\n  ```';
    assert.equal(extractFollowUpsFromContent(lazyListFence).hadFollowUpFence, false);
    const lazyOrderedFence = '1. first\ncontinued\n   ~~~veronica-followup\n   {"options":["stay"]}\n   ~~~';
    assert.equal(extractFollowUpsFromContent(lazyOrderedFence).hadFollowUpFence, false);
    const fourSpaceParaCont = 'foo\n    continued\n2. second\n   ```veronica-followup\n   {"options":["go"]}\n   ```';
    const parsedFourSpace = extractFollowUpsFromContent(fourSpaceParaCont);
    assert.equal(parsedFourSpace.hadFollowUpFence, true);
    assert.equal(parsedFourSpace.cleanedContent, 'foo\n    continued\n2. second');

    // 8) 4-space `# continued` inside a paragraph is NOT an ATX heading (CommonMark §4.2/§4.4),
    //    and `===` under `- first` stays inside the list item rather than popping the list!
    const fourSpaceHashCont = 'foo\n    # continued\n2. second\n   ~~~veronica-followup\n   {"options":["go"]}\n   ~~~';
    const parsedFourSpaceHash = extractFollowUpsFromContent(fourSpaceHashCont);
    assert.equal(parsedFourSpaceHash.hadFollowUpFence, true);
    assert.equal(parsedFourSpaceHash.cleanedContent, 'foo\n    # continued\n2. second');
    const listEqFence = '- first\n===\n  ~~~veronica-followup\n  {"options":["stay"]}\n  ~~~';
    assert.equal(extractFollowUpsFromContent(listEqFence).hadFollowUpFence, false);

    // Nested list container stack: exiting inner list back to outer list indent MUST still treat
    // outer-list-indented fences as inside the outer list item (never extract as control chip)
    const nestedListOuterFence = [
      '- outer',
      '  - inner',
      '',
      '  ~~~veronica-followup',
      '  {"options":["go"]}',
      '  ~~~',
    ].join('\n');
    const parsedNestedOuter = extractFollowUpsFromContent(nestedListOuterFence);
    assert.equal(parsedNestedOuter.hadFollowUpFence, false);
    assert.equal(parsedNestedOuter.followUps.length, 0);
    assert.equal(parsedNestedOuter.cleanedContent, nestedListOuterFence);

    // 3-level nested list with unclosed fence inside outer list followed by top-level followup
    const deepNestedUnclosedThenTop = [
      '- l1',
      '  - l2',
      '    - l3',
      '',
      '  ```js',
      '  const kept = true;',
      '',
      '```veronica-followup',
      '{"options":["after-list"]}',
      '```',
    ].join('\n');
    const parsedDeepNested = extractFollowUpsFromContent(deepNestedUnclosedThenTop);
    assert.equal(parsedDeepNested.hadFollowUpFence, true);
    assert.deepEqual(parsedDeepNested.followUps, [{ question: undefined, options: ['after-list'] }]);
    assert.ok(!parsedDeepNested.cleanedContent.includes('veronica-followup'));
    assert.ok(parsedDeepNested.cleanedContent.includes('  const kept = true;'));

    // Opposite direction: `> ````` inside a top-level ````markdown fence MUST NOT prematurely close it
    const quoteLineInsideTopFence = [
      '````markdown',
      '> ````',
      '```veronica-followup',
      '{"options":["must-not-extract"]}',
      '```',
      '````',
    ].join('\n');
    const parsedQuoteInside = extractFollowUpsFromContent(quoteLineInsideTopFence);
    assert.equal(parsedQuoteInside.hadFollowUpFence, false);
    assert.equal(parsedQuoteInside.followUps.length, 0);
    assert.equal(parsedQuoteInside.cleanedContent, quoteLineInsideTopFence);
  });
});

describe('Strict Static SVG Rasterization Contract (CAP-05)', () => {
  const sampleCard: XiaohongshuNoteAst['cards'][number] = {
    id: 'card_1',
    type: 'cover_poster',
    badge: '必看干货',
    kicker: 'DESIGN GUIDE',
    headline: '高效深度工作法',
    subtitle: '每天两小时高质量产出',
    highlights: ['90 分钟心流', '极简清单'],
  };

  it('validates and normalizes legitimate 900x1200 slide SVGs to 1080x1440 pixels', () => {
    const svg = renderXiaohongshuSlideSvg(sampleCard, 'cream-editorial', 0, 4, {
      title: '测试笔记',
      author: '创作者',
    });
    const res = prepareSafeSvgForRasterization(svg, {
      width: XIAOHONGSHU_PNG_EXPORT_SIZE.width,
      height: XIAOHONGSHU_PNG_EXPORT_SIZE.height,
      narrowPolicy: XIAOHONGSHU_SVG_POLICY,
    });
    assert.equal(res.safe, true, `Unexpected rejection: ${res.reasons.join(', ')}`);
    assert.ok(res.svg);
    assert.ok(res.svg.includes('viewBox="0 0 900 1200"'));
    assert.ok(res.svg.includes('width="1080" height="1440"'));
    assert.deepEqual(res.viewBox, { minX: 0, minY: 0, width: 900, height: 1200 });
  });

  it('rejects XML directives, scripts, external assets, bad viewBox/dimensions, and non-narrowable caller policies fail-closed', () => {
    const validSvg =
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect x="0" y="0" width="100" height="100" fill="#ffffff"/></svg>';

    const adversarialCases: Array<[string, string]> = [
      ['DOCTYPE XXE', `<!DOCTYPE svg [<!ENTITY x "a">]>${validSvg}`],
      ['XML PI', `<?xml-stylesheet href="evil.css"?>${validSvg}`],
      ['CDATA', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><![CDATA[x]]></svg>'],
      ['Comment', '<!-- hi --><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>'],
      ['Script tag', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script>alert(1)</script></svg>'],
      ['ForeignObject', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><foreignObject></foreignObject></svg>'],
      ['External image', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><image href="https://evil.test/x.png"/></svg>'],
      ['Style tag', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><style>rect{fill:red}</style></svg>'],
      ['SMIL animate', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10"><animate attributeName="opacity" from="0" to="1" dur="1s"/></rect></svg>'],
      ['Paint url()', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="url(#g)"/></svg>'],
      ['Missing xmlns', '<svg viewBox="0 0 10 10"><rect width="10" height="10"/></svg>'],
      ['Missing viewBox', '<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/></svg>'],
      ['Multiple svg roots', `${validSvg}${validSvg}`],
    ];

    for (const [label, badSvg] of adversarialCases) {
      const res = prepareSafeSvgForRasterization(badSvg, { width: 1080, height: 1440 });
      assert.equal(res.safe, false, `Adversarial SVG unexpectedly passed: ${label}`);
    }

    // Out-of-bounds target dimensions or pixel budget
    assert.equal(
      prepareSafeSvgForRasterization(validSvg, { width: 5000, height: 100 }).safe,
      false,
    );
    assert.equal(
      prepareSafeSvgForRasterization(validSvg, { width: 4096, height: 4097 }).safe,
      false,
    );
    assert.equal(
      prepareSafeSvgForRasterization(validSvg, { width: 100, height: 100, backgroundColor: 'url(x)' }).safe,
      false,
    );

    // Caller narrowPolicy may NEVER widen STRICT_STATIC_SVG_RASTER_POLICY
    const widenedAttempt = prepareSafeSvgForRasterization(
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><image href="data:image/png;base64,AA=="/></svg>',
      {
        width: 100,
        height: 100,
        narrowPolicy: {
          allowedTags: new Set([...STRICT_STATIC_SVG_RASTER_POLICY.allowedTags, 'image', 'script']),
          maxLengthBytes: 999_999_999,
        },
      },
    );
    assert.equal(widenedAttempt.safe, false);
  });
});

describe('Pure-TS PKZIP Store Archive Builder (CAP-05)', () => {
  it('computes standard IEEE 802.3 CRC-32 and neutralizes unsafe filenames & Windows reserved names', () => {
    const checkBytes = new TextEncoder().encode('123456789');
    assert.equal(crc32(checkBytes), 0xcbf43926);

    assert.equal(sanitizeZipEntryName('../../etc/passwd'), 'passwd');
    assert.equal(sanitizeZipEntryName('C:\\Windows\\CON.txt'), '_CON.txt');
    assert.equal(sanitizeZipEntryName('CON .txt'), '_CON.txt');
    assert.equal(sanitizeZipEntryName('LPT¹.tar.png'), '_LPT¹.tar.png');
    assert.equal(sanitizeZipEntryName('COM².png'), '_COM².png');
    assert.equal(sanitizeZipEntryName('nul.tar.png'), '_nul.tar.png');
    assert.equal(sanitizeZipEntryName('  ..leading.. .  '), 'leading');
    assert.equal(sanitizeZipEntryName('...'), 'file.bin');
    assert.equal(sanitizeZipEntryName('folder/01-cover.png'), '01-cover.png');
  });

  it('builds deterministic UTF-8 PKZIP Store archives with case-insensitive dedupe and strict archive byte limits', () => {
    const pngStub = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x01, 0x02]);
    const zip = buildStoreZipBytes([
      { filename: buildXiaohongshuSlideFilename(0, 'cover_poster', 'png'), data: pngStub },
      { filename: '01-COVER.png', data: pngStub },
      { filename: '文案-caption.txt', data: '小红书标题\n\n正文内容 #效率提升' },
    ]);

    assert.equal(zip.entries.length, 3);
    assert.deepEqual(
      zip.entries.map((e) => e.filename),
      ['01-cover.png', '01-COVER-2.png', '文案-caption.txt'],
    );

    const view = new DataView(zip.bytes.buffer, zip.bytes.byteOffset, zip.bytes.byteLength);
    // Local file header signature + UTF-8 flag bit 11 + Store method 0
    assert.equal(view.getUint32(0, true), 0x04034b50);
    assert.equal(view.getUint16(6, true), 0x0800);
    assert.equal(view.getUint16(8, true), 0);
    // EOCD signature at end of archive
    const eocdOffset = zip.bytes.byteLength - 22;
    assert.equal(view.getUint32(eocdOffset, true), 0x06054b50);
    assert.equal(view.getUint16(eocdOffset + 8, true), 3);
    assert.equal(view.getUint16(eocdOffset + 10, true), 3);

    // Archive byte limit includes ZIP overhead (headers + CD + EOCD) and enforces arbitrary tight caps (no 128B floor)
    assert.throws(
      () =>
        buildStoreZipBytes(
          [{ filename: 'a.bin', data: new Uint8Array(120) }],
          { maxArchiveBytes: 150 },
        ),
      /store-zip-archive-size-exceeded/,
    );
    assert.throws(
      () =>
        buildStoreZipBytes(
          [{ filename: 'a.txt', data: new Uint8Array([1]) }],
          { maxArchiveBytes: 100 },
        ),
      /store-zip-archive-size-exceeded/,
    );
    assert.throws(() => buildStoreZipBytes([]), /store-zip-empty-entries/);
  });

  it('unconditionally passes Python stdlib zipfile CRC32 & UTF-8 round-trip verification (P2)', async () => {
    const png = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 1, 2, 3, 4]);
    const sub = png.subarray(2, 10);
    const zip = buildStoreZipBytes([
      { filename: '01-cover.png', data: png },
      { filename: '01-COVER.png', data: sub },
      { filename: 'CON .txt', data: 'reserved-space' },
      { filename: 'LPT\u00b9.tar.png', data: 'reserved-superscript' },
      { filename: '中文-caption.txt', data: '小红书标题\n\n正文内容 #干货' },
    ]);
    const pyCheck = [
      'import io, json, sys, zipfile',
      'zf = zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read()), "r")',
      'assert zf.testzip() is None, "CRC32 integrity failed"',
      'out = {"names": zf.namelist(), "cover": list(zf.read("01-cover.png")), "sub": list(zf.read("01-COVER-2.png")), "con": zf.read("_CON.txt").decode("utf-8"), "lpt": zf.read("_LPT\\u00b9.tar.png").decode("utf-8"), "zh": zf.read("中文-caption.txt").decode("utf-8")}',
      'sys.stdout.write(json.dumps(out, ensure_ascii=False))',
    ].join('\n');
    const rawOut = await new Promise<string>((resolve, reject) => {
      const child = spawn('python3', ['-B', '-c', pyCheck], { stdio: ['pipe', 'pipe', 'pipe'] });
      const stdoutChunks: Buffer[] = [];
      const stderrChunks: Buffer[] = [];
      child.stdout.on('data', (chunk: Buffer) => stdoutChunks.push(chunk));
      child.stderr.on('data', (chunk: Buffer) => stderrChunks.push(chunk));
      child.on('error', reject);
      child.on('close', (code) => {
        if (code !== 0) {
          reject(new Error(`python3 zipfile check failed (${code}): ${Buffer.concat(stderrChunks).toString('utf-8')}`));
          return;
        }
        resolve(Buffer.concat(stdoutChunks).toString('utf-8'));
      });
      child.stdin.end(Buffer.from(zip.bytes));
    });
    const parsed = JSON.parse(rawOut) as {
      names: string[];
      cover: number[];
      sub: number[];
      con: string;
      lpt: string;
      zh: string;
    };
    assert.deepEqual(parsed.names, [
      '01-cover.png',
      '01-COVER-2.png',
      '_CON.txt',
      '_LPT\u00b9.tar.png',
      '中文-caption.txt',
    ]);
    assert.deepEqual(parsed.cover, Array.from(png));
    assert.deepEqual(parsed.sub, Array.from(sub));
    assert.equal(parsed.con, 'reserved-space');
    assert.equal(parsed.lpt, 'reserved-superscript');
    assert.equal(parsed.zh, '小红书标题\n\n正文内容 #干货');
  });
});

describe('Browser SVG Rasterizer Lifecycle & Abort Cleanup (CAP-05)', () => {
  const validSvg =
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 1200"><rect x="0" y="0" width="900" height="1200" fill="#ffffff"/></svg>';

  it('decodes, draws at target pixels, emits PNG blob, zeroes canvas, and revokes ObjectURL on success & abort', async () => {
    const g = globalThis as Record<string, unknown>;
    const origDoc = g.document;
    const origImg = g.Image;
    const origDomParser = g.DOMParser;
    const origCreateObjectURL = URL.createObjectURL;
    const origRevokeObjectURL = URL.revokeObjectURL;

    let createdUrls = 0;
    let revokedUrls = 0;
    let drawnSizes: Array<{ w: number; h: number }> = [];
    let lastCanvasRef: { current: { width: number; height: number } | null } = { current: null };
    let imageLoadDelayMs = 5;
    let injectParserError = false;
    let hangToBlob = false;

    const fakePngBytes = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

    g.DOMParser = class MockDOMParser {
      parseFromString(input: string) {
        // Parse actual root & child tag/attr shapes dynamically rather than returning a static stub
        const rootMatch = /^<([a-zA-Z0-9:_-]+)([^>]*)>/.exec(input.trim());
        const rootAttrs: Array<{ name: string; value: string }> = [];
        if (rootMatch) {
          const attrRe = /([A-Za-z_][A-Za-z0-9_:-]*)\s*=\s*"([^"]*)"/g;
          let m: RegExpExecArray | null;
          while ((m = attrRe.exec(rootMatch[2])) !== null) {
            rootAttrs.push({ name: m[1], value: m[2] });
          }
        }
        const xmlns = rootAttrs.find((a) => a.name === 'xmlns')?.value ?? null;
        return {
          getElementsByTagName(name: string) {
            return injectParserError && name === 'parsererror' ? [{}] : [];
          },
          documentElement: {
            localName: rootMatch?.[1] ?? 'unknown',
            namespaceURI: xmlns,
            attributes: rootAttrs,
            children: [],
          },
        };
      }
    };

    g.document = {
      createElement(tag: string) {
        assert.equal(tag, 'canvas');
        const c = {
          width: 0,
          height: 0,
          getContext() {
            return {
              fillStyle: '',
              fillRect() {},
              drawImage(_img: unknown, _x: number, _y: number, w: number, h: number) {
                drawnSizes.push({ w, h });
              },
            };
          },
          toBlob(cb: (blob: Blob | null) => void, mime: string) {
            assert.equal(mime, 'image/png');
            if (hangToBlob) return;
            cb(new Blob([fakePngBytes], { type: 'image/png' }));
          },
        };
        lastCanvasRef.current = c;
        return c;
      },
    };

    g.Image = class MockImage {
      decoding = '';
      crossOrigin = '';
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;
      set src(val: string) {
        if (!val) return;
        setTimeout(() => {
          this.onload?.();
        }, imageLoadDelayMs);
      }
    };

    URL.createObjectURL = () => {
      createdUrls += 1;
      return `blob:mock-${createdUrls}`;
    };
    URL.revokeObjectURL = () => {
      revokedUrls += 1;
    };

    try {
      // 1. Happy path single slide 1080x1440
      const blob = await rasterizeScriptlessSvgToPngBlob(validSvg, {
        width: 1080,
        height: 1440,
      });
      assert.equal(blob.type, 'image/png');
      assert.equal(blob.size, fakePngBytes.byteLength);
      assert.deepEqual(drawnSizes, [{ w: 1080, h: 1440 }]);
      assert.deepEqual(
        lastCanvasRef.current && { w: lastCanvasRef.current.width, h: lastCanvasRef.current.height },
        { w: 0, h: 0 },
      );
      assert.equal(createdUrls, 1);
      assert.equal(revokedUrls, 1);

      // 2. Abort mid-decode still revokes ObjectURL and rejects cleanly
      imageLoadDelayMs = 40;
      const ac = new AbortController();
      const pending = rasterizeScriptlessSvgToPngBlob(validSvg, {
        width: 1080,
        height: 1440,
        signal: ac.signal,
      });
      setTimeout(() => ac.abort(), 5);
      await assert.rejects(() => pending, /svg-rasterize-aborted/);
      assert.equal(createdUrls, 2);
      assert.equal(revokedUrls, 2);

      // 3. XML parsererror rejects BEFORE creating any ObjectURL
      injectParserError = true;
      await assert.rejects(
        () => rasterizeScriptlessSvgToPngBlob(validSvg, { width: 1080, height: 1440 }),
        /svg-rasterize-xml-rejected/,
      );
      assert.equal(createdUrls, 2);

      // 4. Sequential batch rasterizer fails atomically when slide 2 is invalid
      injectParserError = false;
      imageLoadDelayMs = 2;
      await assert.rejects(
        () =>
          rasterizeScriptlessSvgBatchToPngs([
            { filename: '01-cover.png', svg: validSvg, width: 1080, height: 1440 },
            { filename: '02-bad.png', svg: '<svg><script>x</script></svg>', width: 1080, height: 1440 },
          ]),
        /svg-rasterize-rejected/,
      );
      assert.equal(createdUrls, 3);
      assert.equal(revokedUrls, 3);

      // 5. Hung canvas.toBlob() MUST enforce timeout and still zero canvas & revoke ObjectURL
      hangToBlob = true;
      await assert.rejects(
        () =>
          rasterizeScriptlessSvgToPngBlob(validSvg, {
            width: 1080,
            height: 1440,
            timeoutMs: 60,
          }),
        /svg-rasterize-encode-timeout/,
      );
      assert.deepEqual(
        lastCanvasRef.current && { w: lastCanvasRef.current.width, h: lastCanvasRef.current.height },
        { w: 0, h: 0 },
      );
      assert.equal(createdUrls, 4);
      assert.equal(revokedUrls, 4);
    } finally {
      g.document = origDoc;
      g.Image = origImg;
      g.DOMParser = origDomParser;
      URL.createObjectURL = origCreateObjectURL;
      URL.revokeObjectURL = origRevokeObjectURL;
    }
  });
});

describe('Strict Committed-Only Integrity & Full-Replay Count Reconciliation (P0-1)', () => {
  it('keeps export locked on block_count_mismatch and proves full-replay reconciliation commits cleanly', () => {
    const langs = new Set<string>([WECHAT_ARTICLE_LANGUAGE]);
    const mismatchTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"校准测试","author":"Veronica"}',
      '{"op":"insert","id":"blk_1","type":"paragraph","text":"第一段。"}',
      '{"op":"insert","id":"blk_2","type":"paragraph","text":"第二段。"}',
      '{"op":"commit","expectedBlocks":3}',
      '```',
    ].join('\n');
    const [art1] = parseStructuredStreamText(mismatchTurn, langs, { isStreaming: false, idPrefix: 't1' });
    const snap1 = toLiveArtifactSnapshot(art1, { source: 'history', runId: 'r1', branchLeafId: 'l1' });

    const s1 = reduceWeChatSnapshots([snap1]);
    assert.equal(s1.status, 'invalid');
    assert.equal(s1.committed, null);
    assert.equal(s1.canExportCommitted, false);
    assert.equal(isCommittedDocumentExportable(s1), false);
    assert.equal(s1.onlyCommitCountMismatch, true);
    assert.equal(isOnlyCommitCountMismatch(s1), true);
    assert.equal(s1.commitExpectedCount, 3);

    // Sending ONLY a commit op in a new turn cannot rescue uncommitted draft (confirms P0-1!)
    const commitOnlyTurn = '```wechat-article\n{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":0}\n{"op":"commit","expectedBlocks":2}\n```';
    const [artBad] = parseStructuredStreamText(commitOnlyTurn, langs, { isStreaming: false, idPrefix: 't2bad' });
    const sBad = reduceWeChatSnapshots([
      snap1,
      toLiveArtifactSnapshot(artBad, { source: 'history', runId: 'r2', branchLeafId: 'l2' }),
    ]);
    assert.equal(sBad.status, 'invalid');
    assert.equal(sBad.committed, null);

    // Reconcile prompt embeds exact preserved JSONL ops from baseRevision:0 + reconcileDigest
    const promptZh = buildWeChatReconcileCommitPrompt(s1, 'zh-CN');
    assert.ok(
      promptZh &&
        promptZh.includes('"baseRevision":0') &&
        promptZh.includes('"expectedBlocks":2') &&
        s1.pendingReconcileDigest &&
        promptZh.includes(s1.pendingReconcileDigest),
    );
    assert.ok(promptZh.includes('"blk_1"') && promptZh.includes('"blk_2"'));

    // Full replay turn commits cleanly
    const fullReplayTurn = mismatchTurn.replace('"expectedBlocks":3', '"expectedBlocks":2');
    const [art2] = parseStructuredStreamText(fullReplayTurn, langs, { isStreaming: false, idPrefix: 't2' });
    const snap2 = toLiveArtifactSnapshot(art2, { source: 'history', runId: 'r2', branchLeafId: 'l2' });
    const s2 = reduceWeChatSnapshots([snap1, snap2]);
    assert.equal(s2.status, 'committed');
    assert.equal(s2.committed?.revision, 1);
    assert.equal(s2.canExportCommitted, true);
    assert.equal(s2.onlyCommitCountMismatch, false);

    // Incremental edit (replace old -> new) with count mismatch on revision 1 preserves committed v1
    // AND prevents silent no-op commit or mismatched digest replay from dropping "new"!
    const replaceMismatch = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":1}',
      '{"op":"replace","id":"blk_1","type":"paragraph","text":"更新后的第一段（NEW）"}',
      '{"op":"commit","expectedBlocks":99}',
      '```',
    ].join('\n');
    const [art3] = parseStructuredStreamText(replaceMismatch, langs, { isStreaming: false, idPrefix: 't3' });
    const snap3 = toLiveArtifactSnapshot(art3, { source: 'history', runId: 'r3', branchLeafId: 'l3' });
    const s3 = reduceWeChatSnapshots([snap1, snap2, snap3]);
    assert.equal(s3.status, 'invalid');
    assert.equal(s3.committed?.revision, 1);
    assert.equal(s3.canExportCommitted, false);
    assert.equal(s3.onlyCommitCountMismatch, true);
    assert.ok(s3.pendingReconcileDigest && /^[0-9a-f]{16}$/.test(s3.pendingReconcileDigest));
    assert.equal(s3.pendingReconcileOps.length, 2);

    // 1) ALL equivalent no-op / stale-commit variants MUST be rejected while preserving the pending NEW draft & ops!
    const oldDigest = computeDocumentContentDigest({
      documentId: s2.committed!.articleId,
      meta: {
        theme: s2.committed!.theme,
        title: s2.committed!.meta.title,
        author: s2.committed!.meta.author,
        digest: s2.committed!.meta.digest,
      },
      entities: s2.committed!.blocks,
    });
    const staleBypassAttempts: Array<[string, string]> = [
      [
        'bare commit(2)',
        '```wechat-article\n{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":1}\n{"op":"commit","expectedBlocks":2}\n```',
      ],
      [
        'unchanged meta + commit(2)',
        '```wechat-article\n{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":1}\n{"op":"meta","title":"校准测试","author":"Veronica"}\n{"op":"commit","expectedBlocks":2}\n```',
      ],
      [
        'move blk_2 to end (no-op order) + commit(2)',
        '```wechat-article\n{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":1}\n{"op":"move","id":"blk_2"}\n{"op":"commit","expectedBlocks":2}\n```',
      ],
      [
        'replace back to old text + commit(2)',
        '```wechat-article\n{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":1}\n{"op":"replace","id":"blk_1","type":"paragraph","text":"第一段。"}\n{"op":"commit","expectedBlocks":2}\n```',
      ],
      [
        'unchanged meta + stale oldDigest + commit(2)',
        `\`\`\`wechat-article\n{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":1}\n{"op":"meta","title":"校准测试"}\n${JSON.stringify({ op: 'commit', expectedBlocks: 2, reconcileDigest: oldDigest })}\n\`\`\``,
      ],
    ];
    for (const [label, rawTurn] of staleBypassAttempts) {
      const [artAttempt] = parseStructuredStreamText(rawTurn, langs, { isStreaming: false, idPrefix: `t-${label}` });
      const sAttempt = reduceWeChatSnapshots([
        snap1,
        snap2,
        snap3,
        toLiveArtifactSnapshot(artAttempt, { source: 'history', runId: `r-${label}`, branchLeafId: `l-${label}` }),
      ]);
      assert.equal(sAttempt.status, 'invalid', `${label} must stay invalid`);
      assert.equal(sAttempt.canExportCommitted, false, `${label} must not unlock export`);
      assert.equal(sAttempt.committed?.revision, 1, `${label} must not bump revision`);
      assert.equal(sAttempt.hasPendingReconcileDraft, true, `${label} must preserve pending recovery state`);
      assert.equal(sAttempt.pendingReconcileDigest, s3.pendingReconcileDigest);
      assert.equal(sAttempt.pendingReconcileOps.length, 2);
      assert.equal(
        sAttempt.working?.blocks[0].type === 'paragraph' && sAttempt.working.blocks[0].text,
        '更新后的第一段（NEW）',
        `${label} must preserve NEW working draft text for retry`,
      );
    }

    // 2) Replaying altered/wrong content with the prompt's reconcileDigest MUST be rejected (`reconcile_digest_mismatch`)
    const wrongContentWithDigest = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_rec","baseRevision":1}',
      '{"op":"replace","id":"blk_1","type":"paragraph","text":"被篡改的错误内容"}',
      JSON.stringify({ op: 'commit', expectedBlocks: 2, reconcileDigest: s3.pendingReconcileDigest }),
      '```',
    ].join('\n');
    const [artWrongDigest] = parseStructuredStreamText(wrongContentWithDigest, langs, {
      isStreaming: false,
      idPrefix: 't-wrong',
    });
    const sWrongDigest = reduceWeChatSnapshots([
      snap1,
      snap2,
      snap3,
      toLiveArtifactSnapshot(artWrongDigest, { source: 'history', runId: 'r-wrong', branchLeafId: 'l-wrong' }),
    ]);
    assert.equal(sWrongDigest.status, 'invalid');
    assert.equal(sWrongDigest.canExportCommitted, false);
    assert.ok(sWrongDigest.diagnostics.some((d) => d.code === 'reconcile_digest_mismatch'));
    assert.equal(sWrongDigest.hasPendingReconcileDraft, true);

    // 3) Long (>14k chars) multi-paragraph draft MUST NOT slice JSONL mid-string (P1-A)
    const longParagraphs = Array.from({ length: 7 }, (_, i) =>
      JSON.stringify({
        op: 'insert',
        id: `blk_long_${i + 1}`,
        type: 'paragraph',
        text: `第${i + 1}段长文内容：${'深度技术拆解与合规工程实践案例。'.repeat(120)}`,
      }),
    );
    const longTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_long","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"长文完整重放测试","author":"Veronica"}',
      ...longParagraphs,
      '{"op":"commit","expectedBlocks":99}',
      '```',
    ].join('\n');
    const [artLong] = parseStructuredStreamText(longTurn, langs, { isStreaming: false, idPrefix: 't-long' });
    const sLong = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(artLong, { source: 'history', runId: 'r-long', branchLeafId: 'l-long' }),
    ]);
    assert.equal(sLong.onlyCommitCountMismatch, true);
    const longPrompt = buildWeChatReconcileCommitPrompt(sLong, 'zh-CN');
    assert.ok(longPrompt && longPrompt.length > 14_000, 'Expected full >14k replay prompt without truncation');
    const [artLongReplay] = parseStructuredStreamText(longPrompt, langs, { isStreaming: false, idPrefix: 't-long-ok' });
    const sLongCommitted = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(artLong, { source: 'history', runId: 'r-long', branchLeafId: 'l-long' }),
      toLiveArtifactSnapshot(artLongReplay, { source: 'history', runId: 'r-long-ok', branchLeafId: 'l-long-ok' }),
    ]);
    assert.equal(sLongCommitted.status, 'committed');
    assert.equal(sLongCommitted.committed?.blocks.length, 7);

    // Oversized (>64k) draft returns exceeds_limit; unavailable draft returns unavailable (P1-A)
    assert.deepEqual(
      buildWeChatReconcileCommitPromptResult(
        {
          ...sLong,
          pendingReconcileOps: [{ op: 'insert', id: 'huge', type: 'paragraph', text: 'x'.repeat(70_000) }],
        },
        'zh-CN',
      ),
      { ok: false, reason: 'exceeds_limit' },
    );
    assert.deepEqual(
      buildWeChatReconcileCommitPromptResult(
        {
          committed: s2.committed,
          working: null,
          pendingReconcileDraft: null,
          commitExpectedCount: null,
          pendingReconcileDigest: null,
          pendingReconcileOps: [],
        },
        'zh-CN',
      ),
      { ok: false, reason: 'unavailable' },
    );

    // 4) Reconcile prompt embeds exact preserved ops + reconcileDigest; executing it verbatim commits revision 2 with NEW text!
    const incPrompt = buildWeChatReconcileCommitPrompt(s3, 'zh-CN');
    assert.ok(incPrompt && incPrompt.includes('更新后的第一段（NEW）') && incPrompt.includes(s3.pendingReconcileDigest));
    const [art4] = parseStructuredStreamText(incPrompt, langs, { isStreaming: false, idPrefix: 't4' });
    const s4 = reduceWeChatSnapshots([
      snap1,
      snap2,
      snap3,
      toLiveArtifactSnapshot(art4, { source: 'history', runId: 'r4', branchLeafId: 'l4' }),
    ]);
    assert.equal(s4.status, 'committed');
    assert.equal(s4.committed?.revision, 2);
    assert.equal(s4.canExportCommitted, true);
    assert.equal(s4.committed?.blocks[0].type === 'paragraph' && s4.committed.blocks[0].text, '更新后的第一段（NEW）');
    assert.equal(
      computeDocumentContentDigest({
        documentId: 'art_rec',
        meta: { title: 'a' },
        entities: [{ id: '1' }],
      }).length,
      16,
    );
  });

  it('rejects partial replays omitting digest and preserves pending draft across failed retries on both plugins (P0-1, P1-A)', () => {
    // --- WeChat ---
    const wcLangs = new Set<string>([WECHAT_ARTICLE_LANGUAGE]);
    const wcBase = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_p01","baseRevision":0,"theme":"editorial-indigo"}',
      '{"op":"meta","title":"原稿","author":"Veronica"}',
      '{"op":"insert","id":"p","type":"paragraph","text":"old"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const wcMismatch = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_p01","baseRevision":1}',
      '{"op":"replace","id":"p","type":"paragraph","text":"NEW"}',
      '{"op":"insert","id":"q","type":"paragraph","text":"extra"}',
      '{"op":"commit","expectedBlocks":9}',
      '```',
    ].join('\n');
    const [wcA1] = parseStructuredStreamText(wcBase, wcLangs, { isStreaming: false, idPrefix: 'wc1' });
    const [wcA2] = parseStructuredStreamText(wcMismatch, wcLangs, { isStreaming: false, idPrefix: 'wc2' });
    const wcS1 = toLiveArtifactSnapshot(wcA1, { source: 'history', runId: 'wc1', branchLeafId: 'l1' });
    const wcS2 = toLiveArtifactSnapshot(wcA2, { source: 'history', runId: 'wc2', branchLeafId: 'l2' });
    const wcPending = reduceWeChatSnapshots([wcS1, wcS2]);
    assert.equal(wcPending.hasPendingReconcileDraft, true);
    assert.equal(wcPending.pendingReconcileDraft?.blocks.length, 2);
    const origWcDigest = wcPending.pendingReconcileDigest!;

    // 1) Partial replay dropping `q=extra` and omitting reconcileDigest MUST be rejected!
    const wcPartialNoDigest = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_p01","baseRevision":1}',
      '{"op":"replace","id":"p","type":"paragraph","text":"NEW"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [wcAPartial] = parseStructuredStreamText(wcPartialNoDigest, wcLangs, { isStreaming: false, idPrefix: 'wc-p' });
    const wcResPartial = reduceWeChatSnapshots([
      wcS1,
      wcS2,
      toLiveArtifactSnapshot(wcAPartial, { source: 'history', runId: 'wc-p', branchLeafId: 'lp' }),
    ]);
    assert.equal(wcResPartial.status, 'invalid');
    assert.equal(wcResPartial.canExportCommitted, false);
    assert.equal(wcResPartial.committed?.revision, 1);
    assert.ok(wcResPartial.diagnostics.some((d) => d.code === 'reconcile_digest_mismatch'));
    assert.equal(wcResPartial.hasPendingReconcileDraft, true);
    assert.equal(wcResPartial.pendingReconcileDigest, origWcDigest);
    assert.equal(wcResPartial.pendingReconcileDraft?.blocks.length, 2);

    // 2) Second count-mismatch on partial draft MUST NOT overwrite original pending draft!
    const wcSecondMismatch = wcPartialNoDigest.replace('"expectedBlocks":1', '"expectedBlocks":88');
    const [wcA2nd] = parseStructuredStreamText(wcSecondMismatch, wcLangs, { isStreaming: false, idPrefix: 'wc-2nd' });
    const wcRes2nd = reduceWeChatSnapshots([
      wcS1,
      wcS2,
      toLiveArtifactSnapshot(wcA2nd, { source: 'history', runId: 'wc-2nd', branchLeafId: 'l2nd' }),
    ]);
    assert.equal(wcRes2nd.pendingReconcileDigest, origWcDigest);
    assert.equal(wcRes2nd.pendingReconcileDraft?.blocks.length, 2);
    assert.equal(wcRes2nd.commitExpectedCount, 9);

    // 3) Missing-commit retry MUST retain 2-block draft & prompt MUST declare expectedBlocks=2 (P1-A)
    const wcMissingCommit = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_p01","baseRevision":1}',
      '{"op":"replace","id":"p","type":"paragraph","text":"NEW"}',
      '```',
    ].join('\n');
    const [wcAMiss] = parseStructuredStreamText(wcMissingCommit, wcLangs, { isStreaming: false, idPrefix: 'wc-miss' });
    const wcResMiss = reduceWeChatSnapshots([
      wcS1,
      wcS2,
      toLiveArtifactSnapshot(wcAMiss, { source: 'history', runId: 'wc-miss', branchLeafId: 'lmiss' }),
    ]);
    assert.equal(wcResMiss.hasPendingReconcileDraft, true);
    assert.equal(wcResMiss.pendingReconcileDraft?.blocks.length, 2);
    const wcMissPrompt = buildWeChatReconcileCommitPromptResult(wcResMiss, 'zh-CN');
    assert.equal(wcMissPrompt.ok, true);
    assert.ok(wcMissPrompt.ok && wcMissPrompt.prompt.includes('"expectedBlocks":2'));

    // 4) Revision-conflict retry MUST still produce a valid reconcile prompt from pendingReconcileDraft (P1-A)
    const wcConflictTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_p01","baseRevision":7}',
      '{"op":"replace","id":"p","type":"paragraph","text":"NEW"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [wcAConflict] = parseStructuredStreamText(wcConflictTurn, wcLangs, { isStreaming: false, idPrefix: 'wc-conf' });
    const wcResConf = reduceWeChatSnapshots([
      wcS1,
      wcS2,
      toLiveArtifactSnapshot(wcAConflict, { source: 'history', runId: 'wc-conf', branchLeafId: 'lconf' }),
    ]);
    assert.equal(wcResConf.status, 'conflict');
    assert.equal(wcResConf.working?.blocks.length, 2, 'Conflict retry must uniformly retain preserved pending working doc');
    assert.equal(wcResConf.hasPendingReconcileDraft, true);
    assert.equal(wcResConf.pendingReconcileDraft?.blocks.length, 2);
    const wcConfPrompt = buildWeChatReconcileCommitPromptResult(wcResConf, 'zh-CN');
    assert.equal(wcConfPrompt.ok, true);
    assert.ok(wcConfPrompt.ok && wcConfPrompt.prompt.includes('"expectedBlocks":2') && wcConfPrompt.prompt.includes(origWcDigest));

    // 5) Interrupted retry MUST preserve pending recovery draft & button availability
    const [wcAInt] = parseStructuredStreamText(
      '```wechat-article\n{"op":"begin","schema":1,"articleId":"art_p01","baseRevision":1}\n{"op":"replace","id":"p"',
      wcLangs,
      { isStreaming: false, idPrefix: 'wc-int' },
    );
    const wcResInt = reduceWeChatSnapshots([
      wcS1,
      wcS2,
      toLiveArtifactSnapshot(wcAInt, { source: 'history', runId: 'wc-int', branchLeafId: 'lint' }),
    ]);
    assert.equal(wcResInt.status, 'interrupted');
    assert.equal(wcResInt.hasPendingReconcileDraft, true);
    assert.equal(wcResInt.pendingReconcileDigest, origWcDigest);
    assert.equal(wcResInt.pendingReconcileDraft?.blocks.length, 2);

    // Executing the prompt recovered after conflict commits revision 2 cleanly with BOTH blocks!
    assert.equal(wcConfPrompt.ok, true);
    const [wcAFinal] = parseStructuredStreamText(wcConfPrompt.ok ? wcConfPrompt.prompt : '', wcLangs, {
      isStreaming: false,
      idPrefix: 'wc-ok',
    });
    const wcFinal = reduceWeChatSnapshots([
      wcS1,
      wcS2,
      toLiveArtifactSnapshot(wcAConflict, { source: 'history', runId: 'wc-conf', branchLeafId: 'lconf' }),
      toLiveArtifactSnapshot(wcAFinal, { source: 'history', runId: 'wc-ok', branchLeafId: 'lok' }),
    ]);
    assert.equal(wcFinal.status, 'committed');
    assert.equal(wcFinal.committed?.revision, 2);
    assert.equal(wcFinal.committed?.blocks.length, 2);
    assert.equal(wcFinal.hasPendingReconcileDraft, false);

    // --- Xiaohongshu ---
    const xhsLangs = new Set<string>([XIAOHONGSHU_NOTE_LANGUAGE]);
    const xhsBase = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_p01","baseRevision":0,"theme":"cream-editorial"}',
      '{"op":"meta","title":"原笔记","body":"正文","hashtags":["干货"]}',
      '{"op":"insert","id":"c1","type":"cover_poster","headline":"old"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const xhsMismatch = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_p01","baseRevision":1}',
      '{"op":"replace","id":"c1","type":"cover_poster","headline":"NEW"}',
      '{"op":"insert","id":"c2","type":"quote_card","quote":"extra"}',
      '{"op":"commit","expectedBlocks":9}',
      '```',
    ].join('\n');
    const [xhsA1] = parseStructuredStreamText(xhsBase, xhsLangs, { isStreaming: false, idPrefix: 'x1' });
    const [xhsA2] = parseStructuredStreamText(xhsMismatch, xhsLangs, { isStreaming: false, idPrefix: 'x2' });
    const xhsS1 = toLiveArtifactSnapshot(xhsA1, { source: 'history', runId: 'x1', branchLeafId: 'xl1' });
    const xhsS2 = toLiveArtifactSnapshot(xhsA2, { source: 'history', runId: 'x2', branchLeafId: 'xl2' });
    const xhsPending = reduceXiaohongshuSnapshots([xhsS1, xhsS2]);
    assert.equal(xhsPending.hasPendingReconcileDraft, true);
    assert.equal(xhsPending.pendingReconcileDraft?.cards.length, 2);

    const xhsPartial = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_p01","baseRevision":1}',
      '{"op":"replace","id":"c1","type":"cover_poster","headline":"NEW"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [xhsAPartial] = parseStructuredStreamText(xhsPartial, xhsLangs, { isStreaming: false, idPrefix: 'xp' });
    const xhsResPartial = reduceXiaohongshuSnapshots([
      xhsS1,
      xhsS2,
      toLiveArtifactSnapshot(xhsAPartial, { source: 'history', runId: 'xp', branchLeafId: 'xlp' }),
    ]);
    assert.equal(xhsResPartial.status, 'invalid');
    assert.equal(xhsResPartial.canExportCommitted, false);
    assert.equal(xhsResPartial.committed?.revision, 1);
    assert.equal(xhsResPartial.hasPendingReconcileDraft, true);
    assert.equal(xhsResPartial.pendingReconcileDraft?.cards.length, 2);
    const xhsPromptAfterPartial = buildXiaohongshuReconcileCommitPromptResult(xhsResPartial, 'zh-CN');
    assert.equal(xhsPromptAfterPartial.ok, true);
    assert.ok(xhsPromptAfterPartial.ok && xhsPromptAfterPartial.prompt.includes('"expectedBlocks":2'));
  });

  it('blocks commit & export on truncation, invalid/missing anchors, and missing targets even when expectedBlocks matches (P0-2)', () => {
    const langs = new Set<string>([WECHAT_ARTICLE_LANGUAGE]);
    const cases: Array<[string, string, string]> = [
      [
        'missing appendText target',
        '{"op":"appendText","id":"blk_missing","delta":"lost text"}',
        'missing_append_target',
      ],
      [
        'missing remove target',
        '{"op":"remove","id":"blk_missing"}',
        'missing_remove_target',
      ],
      [
        'missing move target',
        '{"op":"move","id":"blk_missing","afterId":"blk_1"}',
        'missing_move_target',
      ],
      [
        'missing move anchor',
        '{"op":"move","id":"blk_1","afterId":"blk_missing"}',
        'missing_move_anchor',
      ],
      [
        'non-string move anchor (afterId: 42)',
        '{"op":"move","id":"blk_1","afterId":42}',
        'invalid_move_anchor',
      ],
      [
        'non-string insert anchor (beforeId: 99)',
        '{"op":"insert","id":"blk_2","type":"paragraph","text":"hi","beforeId":99}',
        'invalid_insert_anchor',
      ],
      [
        'unknown string insert anchor (afterId: blk_ghost)',
        '{"op":"insert","id":"blk_2","type":"paragraph","text":"hi","afterId":"blk_ghost"}',
        'missing_insert_anchor',
      ],
      [
        'unknown string insert anchor (beforeId: blk_ghost)',
        '{"op":"insert","id":"blk_2","type":"paragraph","text":"hi","beforeId":"blk_ghost"}',
        'missing_insert_anchor',
      ],
      [
        'duplicate ID insert with unknown afterId anchor',
        '{"op":"insert","id":"blk_1","type":"paragraph","text":"OVERWRITE","afterId":"blk_ghost"}',
        'missing_insert_anchor',
      ],
      [
        'duplicate ID insert with unknown beforeId anchor',
        '{"op":"insert","id":"blk_1","type":"paragraph","text":"OVERWRITE","beforeId":"blk_ghost"}',
        'missing_insert_anchor',
      ],
      [
        'unknown typo op (replce)',
        '{"op":"replce","id":"blk_1"}',
        'unknown_op',
      ],
      [
        'missing op field',
        '{"id":"blk_1","text":"no-op"}',
        'unknown_op',
      ],
    ];
    for (const [label, badOpLine, expectedCode] of cases) {
      // Test BOTH exact expectedBlocks (1) AND mismatched expectedBlocks (9): BOTH MUST fail commit!
      for (const expectedBlocks of [1, 9]) {
        const turn = [
          '```wechat-article',
          '{"op":"begin","schema":1,"articleId":"art_p02","baseRevision":0}',
          '{"op":"insert","id":"blk_1","type":"paragraph","text":"ok"}',
          badOpLine,
          `{"op":"commit","expectedBlocks":${expectedBlocks}}`,
          '```',
        ].join('\n');
        const [art] = parseStructuredStreamText(turn, langs, { isStreaming: false });
        const state = reduceWeChatSnapshots([
          toLiveArtifactSnapshot(art, { source: 'history', runId: `r-${expectedBlocks}`, branchLeafId: 'l1' }),
        ]);
        assert.equal(state.status, 'invalid', `${label} (expectedBlocks=${expectedBlocks})`);
        assert.equal(state.canExportCommitted, false, `${label} must NOT unlock export`);
        assert.equal(state.committed, null, `${label} must NOT commit`);
        assert.equal(state.onlyCommitCountMismatch, false, `must not classify ${label} as count-only`);
        assert.ok(
          state.diagnostics.some((d) => d.code === expectedCode),
          `${label} missing diagnostic ${expectedCode}`,
        );
      }
    }

    // Truncated appendText at 3000-char WeChat ceiling MUST fail commit even with matching expectedBlocks=1!
    const capTurn = [
      '```wechat-article',
      '{"op":"begin","schema":1,"articleId":"art_cap","baseRevision":0}',
      JSON.stringify({ op: 'insert', id: 'blk_full', type: 'paragraph', text: '字'.repeat(3000) }),
      '{"op":"appendText","id":"blk_full","delta":"x"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [artCap] = parseStructuredStreamText(capTurn, langs, { isStreaming: false });
    const sCap = reduceWeChatSnapshots([
      toLiveArtifactSnapshot(artCap, { source: 'history', runId: 'r-cap', branchLeafId: 'l-cap' }),
    ]);
    assert.equal(sCap.status, 'invalid');
    assert.equal(sCap.canExportCommitted, false);
    assert.equal(sCap.committed, null);
    assert.equal(sCap.onlyCommitCountMismatch, false);
    assert.ok(sCap.diagnostics.some((d) => d.code === 'append_text_truncated'));

    // Same for Xiaohongshu cover subtitle (160-char), quote (280-char), invalid/missing anchors with matching expectedBlocks=1
    const xhsLangs = new Set<string>([XIAOHONGSHU_NOTE_LANGUAGE]);
    const xhsCapTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_cap","baseRevision":0}',
      JSON.stringify({ op: 'insert', id: 'card_1', type: 'cover_poster', headline: '封面', subtitle: '字'.repeat(160) }),
      '{"op":"appendText","id":"card_1","delta":"超"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [artXhsCap] = parseStructuredStreamText(xhsCapTurn, xhsLangs, { isStreaming: false });
    const sXhsCap = reduceXiaohongshuSnapshots([
      toLiveArtifactSnapshot(artXhsCap, { source: 'history', runId: 'r-xcap', branchLeafId: 'l-xcap' }),
    ]);
    assert.equal(sXhsCap.status, 'invalid');
    assert.equal(sXhsCap.canExportCommitted, false);
    assert.equal(sXhsCap.committed, null);
    assert.equal(sXhsCap.onlyCommitCountMismatch, false);
    assert.ok(sXhsCap.diagnostics.some((d) => d.code === 'append_text_truncated'));

    const xhsQuoteCapTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_qcap","baseRevision":0}',
      JSON.stringify({ op: 'insert', id: 'card_q', type: 'quote_card', quote: '句'.repeat(280) }),
      '{"op":"appendText","id":"card_q","delta":"溢"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [artXhsQCap] = parseStructuredStreamText(xhsQuoteCapTurn, xhsLangs, { isStreaming: false });
    const sXhsQCap = reduceXiaohongshuSnapshots([
      toLiveArtifactSnapshot(artXhsQCap, { source: 'history', runId: 'r-xqcap', branchLeafId: 'l-xqcap' }),
    ]);
    assert.equal(sXhsQCap.status, 'invalid');
    assert.equal(sXhsQCap.canExportCommitted, false);
    assert.equal(sXhsQCap.committed, null);
    assert.equal(sXhsQCap.onlyCommitCountMismatch, false);
    assert.ok(sXhsQCap.diagnostics.some((d) => d.code === 'append_text_truncated'));

    const xhsBadAnchorTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_anch","baseRevision":0}',
      '{"op":"insert","id":"card_1","type":"cover_poster","headline":"封面"}',
      '{"op":"insert","id":"card_2","type":"quote_card","quote":"金句","beforeId":"missing_card"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [artXhsAnch] = parseStructuredStreamText(xhsBadAnchorTurn, xhsLangs, { isStreaming: false });
    const sXhsAnch = reduceXiaohongshuSnapshots([
      toLiveArtifactSnapshot(artXhsAnch, { source: 'history', runId: 'r-xanch', branchLeafId: 'l-xanch' }),
    ]);
    assert.equal(sXhsAnch.status, 'invalid');
    assert.equal(sXhsAnch.canExportCommitted, false);
    assert.ok(sXhsAnch.diagnostics.some((d) => d.code === 'missing_insert_anchor'));

    // Duplicate ID with unknown anchor AND typo op MUST also fail commit on Xiaohongshu!
    for (const [label, extraLine, code] of [
      ['dup id + afterId ghost', '{"op":"insert","id":"card_1","type":"cover_poster","headline":"OVERWRITE","afterId":"ghost"}', 'missing_insert_anchor'],
      ['dup id + beforeId ghost', '{"op":"insert","id":"card_1","type":"cover_poster","headline":"OVERWRITE","beforeId":"ghost"}', 'missing_insert_anchor'],
      ['typo op replce', '{"op":"replce","id":"card_1"}', 'unknown_op'],
    ] as const) {
      const turn = [
        '```xiaohongshu-note',
        '{"op":"begin","schema":1,"noteId":"xhs_r4","baseRevision":0}',
        '{"op":"insert","id":"card_1","type":"cover_poster","headline":"原封面"}',
        extraLine,
        '{"op":"commit","expectedBlocks":1}',
        '```',
      ].join('\n');
      const [art] = parseStructuredStreamText(turn, xhsLangs, { isStreaming: false });
      const s = reduceXiaohongshuSnapshots([
        toLiveArtifactSnapshot(art, { source: 'history', runId: `r-${label}`, branchLeafId: 'l-r4' }),
      ]);
      assert.equal(s.status, 'invalid', label);
      assert.equal(s.canExportCommitted, false, label);
      assert.equal(s.committed, null, label);
      assert.ok(s.diagnostics.some((d) => d.code === code), `${label} missing ${code}`);
    }
  });

  it('distinguishes sibling branches sharing genesis revision 1 via contentDigest and survives StrictMode remount (P0-4, P1-B)', () => {
    const xhsLangs = new Set<string>([XIAOHONGSHU_NOTE_LANGUAGE]);
    const baseTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"note_branch","baseRevision":0,"theme":"cream-editorial"}',
      '{"op":"meta","title":"分支测试","body":"正文","hashtags":["干货"]}',
      '{"op":"insert","id":"card_1","type":"cover_poster","headline":"初始封面"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const branchATurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"note_branch","baseRevision":1,"theme":"cream-editorial"}',
      '{"op":"replace","id":"card_1","type":"cover_poster","headline":"分支 A 封面"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const branchBTurn = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"note_branch","baseRevision":1,"theme":"cream-editorial"}',
      '{"op":"replace","id":"card_1","type":"cover_poster","headline":"分支 B 封面"}',
      '{"op":"commit","expectedBlocks":1}',
      '```',
    ].join('\n');
    const [a0] = parseStructuredStreamText(baseTurn, xhsLangs, { isStreaming: false, idPrefix: 'b0' });
    const [aA] = parseStructuredStreamText(branchATurn, xhsLangs, { isStreaming: false, idPrefix: 'bA' });
    const [aB] = parseStructuredStreamText(branchBTurn, xhsLangs, { isStreaming: false, idPrefix: 'bB' });
    const snap0 = toLiveArtifactSnapshot(a0, { source: 'history', runId: 'r0', branchLeafId: 'leaf-0' });
    const stateA = reduceXiaohongshuSnapshots([
      snap0,
      toLiveArtifactSnapshot(aA, { source: 'history', runId: 'rA', branchLeafId: 'leaf-A' }),
    ]);
    const stateB = reduceXiaohongshuSnapshots([
      snap0,
      toLiveArtifactSnapshot(aB, { source: 'history', runId: 'rB', branchLeafId: 'leaf-B' }),
    ]);
    assert.equal(stateA.committed?.revision, 2);
    assert.equal(stateB.committed?.revision, 2);
    const digestA = computeDocumentContentDigest({
      documentId: stateA.committed!.noteId,
      meta: stateA.committed!.meta,
      entities: stateA.committed!.cards,
    });
    const digestB = computeDocumentContentDigest({
      documentId: stateB.committed!.noteId,
      meta: stateB.committed!.meta,
      entities: stateB.committed!.cards,
    });
    assert.notEqual(digestA, digestB, 'Sibling branches with identical genesis/revision/theme/count must have distinct content digests');

    // Simulate React 19 <StrictMode> double-mount lifecycle: mount -> dispose -> mount -> begin
    const busyEvents: boolean[] = [];
    const strictCtrl = new AsyncExportGenerationController(`scope::s::leaf-A::note::2::${digestA}`, (b) => {
      busyEvents.push(b);
    });
    strictCtrl.mount();
    const preStrictTask = strictCtrl.begin();
    strictCtrl.dispose(); // StrictMode simulated cleanup
    assert.equal(preStrictTask.signal.aborted, true);
    assert.equal(preStrictTask.isCurrent(), false);

    strictCtrl.mount(); // StrictMode simulated remount
    const postStrictTask = strictCtrl.begin();
    assert.ok(postStrictTask.generation > preStrictTask.generation);
    assert.equal(postStrictTask.signal.aborted, false);
    assert.equal(postStrictTask.isCurrent(), true);
    assert.equal(strictCtrl.isBusy, true);
    assert.equal(preStrictTask.isCurrent(), false, 'Pre-cleanup handle must stay permanently invalid after remount');

    // Switching to sibling branch B aborts postStrictTask immediately
    strictCtrl.updateFingerprint(`scope::s::leaf-B::note::2::${digestB}`);
    assert.equal(postStrictTask.signal.aborted, true);
    assert.equal(postStrictTask.isCurrent(), false);
    assert.equal(strictCtrl.isBusy, false);
    assert.ok(busyEvents.includes(true));
  });

  it('mounts real React 19 <StrictMode> useAsyncExportGuard hook cleanly without permanent disposal (P1-B)', async () => {
    const [React, ReactDOMClient, hookMod] = await Promise.all([
      import('react'),
      import('react-dom/client'),
      import('../components/workspace/useStudioTransientState.ts'),
    ]);

    // Minimal DOM shim sufficient for React 19 createRoot + <StrictMode> effect double-invocation
    class MiniNode {
      nodeType: number;
      nodeName: string;
      tagName: string;
      ownerDocument: MiniDoc;
      parentNode: MiniNode | null = null;
      childNodes: MiniNode[] = [];
      children: MiniNode[] = [];
      style: Record<string, string> = {};
      textContent = '';
      constructor(nodeType: number, name: string, doc: MiniDoc) {
        this.nodeType = nodeType;
        this.nodeName = name;
        this.tagName = name;
        this.ownerDocument = doc;
      }
      get firstChild() {
        return this.childNodes[0] ?? null;
      }
      appendChild(child: MiniNode) {
        child.parentNode = this;
        this.childNodes.push(child);
        if (child.nodeType === 1) this.children.push(child);
        return child;
      }
      removeChild(child: MiniNode) {
        const i = this.childNodes.indexOf(child);
        if (i >= 0) this.childNodes.splice(i, 1);
        const j = this.children.indexOf(child);
        if (j >= 0) this.children.splice(j, 1);
        child.parentNode = null;
        return child;
      }
      insertBefore(child: MiniNode, ref: MiniNode | null) {
        if (!ref) return this.appendChild(child);
        child.parentNode = this;
        const i = this.childNodes.indexOf(ref);
        if (i >= 0) this.childNodes.splice(i, 0, child);
        else this.childNodes.push(child);
        return child;
      }
      addEventListener() {}
      removeEventListener() {}
      setAttribute() {}
      removeAttribute() {}
    }
    class MiniIFrameElement extends MiniNode {}
    class MiniDoc {
      nodeType = 9;
      documentElement: MiniNode;
      body: MiniNode;
      activeElement: MiniNode | null = null;
      defaultView: unknown;
      constructor() {
        this.documentElement = new MiniNode(1, 'HTML', this);
        this.body = new MiniNode(1, 'BODY', this);
        this.defaultView = null;
      }
      createElement(tag: string) {
        return new MiniNode(1, tag.toUpperCase(), this);
      }
      createTextNode(text: string) {
        const n = new MiniNode(3, '#text', this);
        n.textContent = text;
        return n;
      }
      createComment(text: string) {
        const n = new MiniNode(8, '#comment', this);
        n.textContent = text;
        return n;
      }
      addEventListener() {}
      removeEventListener() {}
    }

    const g = globalThis as Record<string, unknown>;
    const origWindow = g.window;
    const origDocument = g.document;
    const origActEnv = g.IS_REACT_ACT_ENVIRONMENT;

    const doc = new MiniDoc();
    const fakeWindow = {
      document: doc,
      navigator: globalThis.navigator,
      Node: MiniNode,
      Element: MiniNode,
      HTMLElement: MiniNode,
      HTMLIFrameElement: MiniIFrameElement,
      addEventListener() {},
      removeEventListener() {},
      event: undefined,
    };
    doc.defaultView = fakeWindow;
    g.document = doc;
    g.window = fakeWindow;
    g.IS_REACT_ACT_ENVIRONMENT = true;

    try {
      const latestApiRef: { current: ReturnType<typeof hookMod.useAsyncExportGuard> | null } = {
        current: null,
      };
      function Harness({ fp }: { fp: string }) {
        const api = hookMod.useAsyncExportGuard(fp);
        latestApiRef.current = api;
        return React.createElement('div', null, api.busy ? 'busy' : 'idle');
      }

      const container = doc.createElement('div');
      const root = ReactDOMClient.createRoot(container as unknown as Element);

      await React.act(async () => {
        root.render(
          React.createElement(
            React.StrictMode,
            null,
            React.createElement(Harness, { fp: 'scope1::sess1::leaf1::note1::1::digestA::cream::1::1' }),
          ),
        );
      });

      assert.ok(latestApiRef.current, 'Harness must have mounted under React.StrictMode');
      let task!: { generation: number; signal: AbortSignal; isCurrent: () => boolean };
      await React.act(async () => {
        task = latestApiRef.current!.begin();
      });
      assert.ok(task.generation >= 1, `StrictMode mount must yield valid generation, got ${task.generation}`);
      assert.equal(task.signal.aborted, false, 'StrictMode remount must NOT leave controller aborted');
      assert.equal(task.isCurrent(), true, 'StrictMode remount must allow active export task');
      assert.equal(latestApiRef.current!.busy, true, 'StrictMode remount must transition busy to true');

      // Unmounting MUST abort active task cleanly
      await React.act(async () => {
        root.unmount();
      });
      assert.equal(task.signal.aborted, true, 'Real unmount must abort active export task');
      assert.equal(task.isCurrent(), false, 'Real unmount must invalidate active export handle');
    } finally {
      g.window = origWindow;
      g.document = origDocument;
      g.IS_REACT_ACT_ENVIRONMENT = origActEnv;
    }
  });

  it('enforces monotonic export cancellation across A->B->A toggles, lineage switches, disposal, and stale finish() (P0-4)', () => {
    const busyTrace: boolean[] = [];
    const ctrl = new AsyncExportGenerationController('scopeA::sess1::note1::1::cream::4::1', (b) => {
      busyTrace.push(b);
    });

    // 1. Theme A -> B -> A toggle permanently invalidates task1 even after returning to fingerprint A
    const task1 = ctrl.begin();
    assert.equal(ctrl.isBusy, true);
    assert.equal(task1.isCurrent(), true);
    assert.equal(task1.signal.aborted, false);

    ctrl.updateFingerprint('scopeA::sess1::note1::1::red::4::1');
    assert.equal(task1.signal.aborted, true);
    assert.equal(task1.isCurrent(), false);
    assert.equal(ctrl.isBusy, false);

    ctrl.updateFingerprint('scopeA::sess1::note1::1::cream::4::1');
    assert.equal(task1.isCurrent(), false, 'A->B->A must never resurrect stale task1');

    // 2. Starting task3 aborts task2, and stale task2.finish() MUST NOT clear task3 busy state
    const task2 = ctrl.begin();
    const task3 = ctrl.begin();
    assert.equal(task2.signal.aborted, true);
    assert.equal(task2.isCurrent(), false);
    assert.equal(task3.isCurrent(), true);
    assert.equal(ctrl.isBusy, true);

    ctrl.finish(task2.generation);
    assert.equal(ctrl.isBusy, true, 'stale finally finish() must not clear newer task busy state');
    assert.equal(task3.isCurrent(), true);

    // 3. Lineage scopeKey change (same session/noteId/rev/theme/count) aborts task3 immediately
    ctrl.updateFingerprint('scopeB::sess1::note1::1::cream::4::1');
    assert.equal(task3.signal.aborted, true);
    assert.equal(task3.isCurrent(), false);
    assert.equal(ctrl.isBusy, false);

    // 4. Component unmount dispose() aborts active task and permanently invalidates future handles
    const task4 = ctrl.begin();
    ctrl.dispose();
    assert.equal(task4.signal.aborted, true);
    assert.equal(task4.isCurrent(), false);
    assert.equal(ctrl.isBusy, false);
    const deadTask = ctrl.begin();
    assert.equal(deadTask.signal.aborted, true);
    assert.equal(deadTask.isCurrent(), false);
    assert.ok(busyTrace.length > 0);
  });

  it('produces full-replay reconcile prompt for Xiaohongshu notes and clears onlyCommitCountMismatch on fatal parse errors', () => {
    const langs = new Set<string>([XIAOHONGSHU_NOTE_LANGUAGE]);
    const xhsMismatch = [
      '```xiaohongshu-note',
      '{"op":"begin","schema":1,"noteId":"xhs_rec","baseRevision":0,"theme":"minimal-clean"}',
      '{"op":"meta","title":"校准小红书","body":"正文","hashtags":["干货"]}',
      '{"op":"insert","id":"card_1","type":"cover_poster","headline":"封面"}',
      '{"op":"commit","expectedBlocks":2}',
      '```',
    ].join('\n');
    const [art] = parseStructuredStreamText(xhsMismatch, langs, { isStreaming: false });
    const state = reduceXiaohongshuSnapshots([
      toLiveArtifactSnapshot(art, { source: 'history', runId: 'r1', branchLeafId: 'l1' }),
    ]);
    assert.equal(state.onlyCommitCountMismatch, true);
    assert.equal(state.canExportCommitted, false);
    const prompt = buildXiaohongshuReconcileCommitPrompt(state, 'en');
    assert.ok(prompt && prompt.includes('baseRevision=0') && prompt.includes('"expectedBlocks":1'));

    // Combined with invalid JSON line -> NOT onlyCommitCountMismatch
    const xhsBroken = xhsMismatch.replace(
      '{"op":"meta"',
      '{invalid json\n{"op":"meta"',
    );
    const [artBroken] = parseStructuredStreamText(xhsBroken, langs, { isStreaming: false });
    const stateBroken = reduceXiaohongshuSnapshots([
      toLiveArtifactSnapshot(artBroken, { source: 'history', runId: 'r2', branchLeafId: 'l2' }),
    ]);
    assert.equal(stateBroken.onlyCommitCountMismatch, false);
  });
});

describe('Platform SDK Boundary, Shared Typography & Component Guardrails', () => {
  it('exports pure-TS primitives from sdk/index.ts without browser rasterizer or React imports', () => {
    assert.equal(typeof sdk.layoutSvgText, 'function');
    assert.equal(typeof sdk.computeBadgeLayout, 'function');
    assert.equal(typeof sdk.projectActiveJsonlSource, 'function');
    assert.equal(typeof sdk.prepareSafeSvgForRasterization, 'function');
    assert.equal(typeof sdk.buildStoreZipBytes, 'function');
    assert.equal(typeof sdk.computeStructuredDocumentScopeKey, 'function');
    assert.equal(typeof sdk.extractFollowUpsFromContent, 'function');
    assert.equal(typeof sdk.stripFollowUpFences, 'function');
    assert.equal('rasterizeScriptlessSvgToPngBlob' in sdk, false);

    const sdkSrc = fs.readFileSync(path.join(WEB_ROOT, 'sdk/index.ts'), 'utf8');
    assert.equal(sdkSrc.includes('svgRasterize.browser'), false);
    assert.equal(/from\s+['"]react['"]/.test(sdkSrc), false);

    // Quick sanity on shared typography & JSONL projector
    const layout = layoutSvgText('高效深度工作法：拒绝碎片化忙碌。', {
      maxLineUnits: 8,
      maxLines: 3,
      fontSize: 24,
    });
    assert.ok(layout.lines.length >= 2);
    assert.ok(measureTextUnits('深度工作') > 4);
    assert.ok(computeBadgeLayout('必看干货', { fontSize: 22 }).width >= 88);

    const projected = projectActiveJsonlSource([], 'demo-lang', '{"op":"insert","type":"card"}');
    assert.equal(projected.totalLines, 1);
    assert.equal(projected.lines[0].isPartial, true);
    assert.equal(projected.lines[0].op, 'insert');
    assert.equal(projected.lines[0].entityType, 'card');
  });

  it('enforces domain neutrality, zero next/*, zero use client, and zero transition-all across shared creative primitives', () => {
    const sharedFiles = [
      'lib/workspace/svgTextLayout.ts',
      'lib/workspace/liveJsonlView.ts',
      'lib/workspace/staticSvgPolicy.ts',
      'lib/workspace/storeZip.ts',
      'lib/workspace/asyncExportGuard.ts',
      'lib/workspace/svgRasterize.browser.ts',
      'lib/workspace/followups.ts',
      'components/workspace/LiveCanvasShell.tsx',
      'components/workspace/LiveCodeStreamPane.tsx',
      'components/workspace/LiveStudioSplitPane.tsx',
      'components/workspace/PreviewDeviceFrames.tsx',
      'components/workspace/useStudioTransientState.ts',
    ];
    for (const rel of sharedFiles) {
      const src = fs.readFileSync(path.join(WEB_ROOT, rel), 'utf8');
      assert.equal(
        /\b(?:wechat|xiaohongshu|redbook)\b/i.test(src),
        false,
        `Vertical domain term leaked into ${rel}`,
      );
      assert.equal(/['"]use client['"]/.test(src), false, `Forbidden 'use client' in ${rel}`);
      assert.equal(/from\s+['"]next(?:\/[^'"]*)?['"]/.test(src), false, `Forbidden next/* import in ${rel}`);
      assert.equal(/\btransition-all\b/.test(src), false, `Forbidden transition-all in ${rel}`);
    }

    // Both WeChat and Xiaohongshu studios must reuse shared CAP-05 PreviewDeviceFrames primitives
    const wechatChromeSrc = fs.readFileSync(path.join(WEB_ROOT, 'plugins/wechat/WeChatArticleChrome.tsx'), 'utf8');
    const wechatSmilSrc = fs.readFileSync(path.join(WEB_ROOT, 'plugins/wechat/WeChatSmilPreview.tsx'), 'utf8');
    const xhsStudioSrc = fs.readFileSync(path.join(WEB_ROOT, 'plugins/xiaohongshu/XiaohongshuNoteStudio.tsx'), 'utf8');
    assert.ok(wechatChromeSrc.includes('PreviewDeviceFrames'));
    assert.ok(wechatSmilSrc.includes('PreviewDeviceFrames'));
    assert.equal(wechatSmilSrc.includes('无脚本隔离沙箱'), false, 'Avoid confusing sandbox terminology in user-facing SMIL copy');
    assert.ok(xhsStudioSrc.includes('PreviewDeviceFrames'));
    assert.ok(xhsStudioSrc.includes('PreviewLightboxModal'));
    assert.ok(xhsStudioSrc.includes('xhs-mobile-feed-tab'));
    assert.ok(xhsStudioSrc.includes('xhs-pc-detail-modal'));

    // PreviewDeviceFrames must expose AutoFitDeviceViewport + computeAutoFitScale alongside PreviewLightboxModal invariants
    const deviceFramesSrc = fs.readFileSync(
      path.join(WEB_ROOT, 'components/workspace/PreviewDeviceFrames.tsx'),
      'utf8',
    );
    assert.ok(deviceFramesSrc.includes('export function computeAutoFitScale'));
    assert.ok(deviceFramesSrc.includes('export function AutoFitDeviceViewport'));
    assert.ok(deviceFramesSrc.includes('ResizeObserver'));
    assert.ok(deviceFramesSrc.includes('device-viewport-zoom-toggle'));
    assert.ok(deviceFramesSrc.includes('previousFocusRef'));
    assert.ok(deviceFramesSrc.includes('restoreFocusRef'));
    assert.ok(deviceFramesSrc.includes('e.ctrlKey || e.metaKey || e.altKey'));
    assert.ok(deviceFramesSrc.includes("e.key === 'Tab'"));
    assert.ok(deviceFramesSrc.includes('m-auto'));
    assert.ok(deviceFramesSrc.includes('calc(min(82vw, 460px)'));
    assert.ok(xhsStudioSrc.includes('restoreFocusRef={carouselLightboxTriggerRef}'));

    const codePaneSrc = fs.readFileSync(
      path.join(WEB_ROOT, 'components/workspace/LiveCodeStreamPane.tsx'),
      'utf8',
    );
    assert.ok(codePaneSrc.includes('useStickyScroll'));
    assert.ok(codePaneSrc.includes('tabular-nums'));
    assert.ok(codePaneSrc.includes('[scrollbar-gutter:stable]'));

    const splitPaneSrc = fs.readFileSync(
      path.join(WEB_ROOT, 'components/workspace/LiveStudioSplitPane.tsx'),
      'utf8',
    );
    assert.ok(splitPaneSrc.includes('@container'));
    assert.ok(splitPaneSrc.includes('@[720px]:grid-cols-'));
    assert.ok(splitPaneSrc.includes('useStickyScroll'));
    assert.ok(splitPaneSrc.includes('[scrollbar-gutter:stable]'));
    assert.equal(splitPaneSrc.includes('lg:grid-cols-2'), false);
  });

  it('exercises real React 19 PreviewLightboxModal focus entry, Tab trap, modifier-key preservation, slide change, and focus fallback restoration', async () => {
    const [{ createServer }, reactPluginMod, React, ReactDOMClient] = await Promise.all([
      import('vite'),
      import('@vitejs/plugin-react'),
      import('react'),
      import('react-dom/client'),
    ]);
    const reactPlugin = reactPluginMod.default;
    const server = await createServer({
      root: WEB_ROOT,
      configFile: false,
      logLevel: 'silent',
      plugins: [reactPlugin()],
      resolve: { alias: { '@': WEB_ROOT } },
      server: { middlewareMode: true, hmr: false },
      appType: 'custom',
    });

    class FakeEl {
      nodeType: number;
      nodeName: string;
      tagName: string;
      ownerDocument: FakeDoc;
      parentNode: FakeEl | null = null;
      childNodes: FakeEl[] = [];
      children: FakeEl[] = [];
      style: Record<string, string> = {};
      attributes = new Map<string, string>();
      textContent = '';
      disabled = false;
      tabIndex = 0;
      constructor(nodeType: number, name: string, doc: FakeDoc) {
        this.nodeType = nodeType;
        this.nodeName = name;
        this.tagName = name;
        this.ownerDocument = doc;
      }
      get nodeValue(): string {
        return this.textContent;
      }
      set nodeValue(val: string) {
        this.textContent = String(val ?? '');
      }
      get firstChild() {
        return this.childNodes[0] ?? null;
      }
      get isConnected(): boolean {
        let cur: FakeEl | null = this;
        while (cur) {
          if (cur === this.ownerDocument.documentElement || cur === this.ownerDocument.body) return true;
          cur = cur.parentNode;
        }
        return false;
      }
      focus() {
        this.ownerDocument.activeElement = this;
      }
      contains(target: FakeEl | null): boolean {
        let cur = target;
        while (cur) {
          if (cur === this) return true;
          cur = cur.parentNode;
        }
        return false;
      }
      getTextDeep(): string {
        if (this.nodeType === 3 || this.childNodes.length === 0) return this.textContent;
        return this.childNodes.map((c) => c.getTextDeep()).join('');
      }
      querySelectorAll(selector: string): FakeEl[] {
        const out: FakeEl[] = [];
        const walk = (node: FakeEl) => {
          for (const child of node.children) {
            if (selector.includes('button:not([disabled])')) {
              const isDisabled = child.disabled || child.attributes.has('disabled');
              const hasTab = child.attributes.has('tabindex') && child.attributes.get('tabindex') !== '-1';
              if ((child.tagName === 'BUTTON' && !isDisabled) || hasTab) {
                out.push(child);
              }
            } else if (selector === '[data-testid="preview-lightbox-modal"]') {
              if (child.attributes.get('data-testid') === 'preview-lightbox-modal') out.push(child);
            }
            walk(child);
          }
        };
        walk(this);
        return out;
      }
      appendChild(child: FakeEl) {
        child.parentNode = this;
        this.childNodes.push(child);
        if (child.nodeType === 1) this.children.push(child);
        return child;
      }
      removeChild(child: FakeEl) {
        const i = this.childNodes.indexOf(child);
        if (i >= 0) this.childNodes.splice(i, 1);
        const j = this.children.indexOf(child);
        if (j >= 0) this.children.splice(j, 1);
        child.parentNode = null;
        return child;
      }
      insertBefore(child: FakeEl, ref: FakeEl | null) {
        if (!ref) return this.appendChild(child);
        child.parentNode = this;
        const i = this.childNodes.indexOf(ref);
        if (i >= 0) this.childNodes.splice(i, 0, child);
        else this.childNodes.push(child);
        if (child.nodeType === 1) {
          const j = this.children.indexOf(ref);
          if (j >= 0) this.children.splice(j, 0, child);
          else this.children.push(child);
        }
        return child;
      }
      setAttribute(name: string, val: string) {
        this.attributes.set(name, String(val));
        if (name === 'disabled') this.disabled = true;
      }
      removeAttribute(name: string) {
        this.attributes.delete(name);
        if (name === 'disabled') this.disabled = false;
      }
      addEventListener() {}
      removeEventListener() {}
    }
    class FakeIFrame extends FakeEl {}
    class FakeDoc {
      nodeType = 9;
      documentElement: FakeEl;
      body: FakeEl;
      activeElement: FakeEl | null = null;
      defaultView: unknown = null;
      constructor() {
        this.documentElement = new FakeEl(1, 'HTML', this);
        this.body = new FakeEl(1, 'BODY', this);
        this.documentElement.appendChild(this.body);
      }
      createElement(tag: string) {
        return new FakeEl(1, tag.toUpperCase(), this);
      }
      createElementNS(_ns: string, tag: string) {
        return new FakeEl(1, tag.toUpperCase(), this);
      }
      createTextNode(text: string) {
        const n = new FakeEl(3, '#text', this);
        n.textContent = text;
        return n;
      }
      createComment(text: string) {
        const n = new FakeEl(8, '#comment', this);
        n.textContent = text;
        return n;
      }
      addEventListener() {}
      removeEventListener() {}
    }

    const g = globalThis as Record<string, unknown>;
    const origWindow = g.window;
    const origDocument = g.document;
    const origHTMLElement = g.HTMLElement;
    const origActEnv = g.IS_REACT_ACT_ENVIRONMENT;

    const doc = new FakeDoc();
    const keyListeners = new Set<(e: Record<string, unknown>) => void>();
    const fakeWindow = {
      document: doc,
      navigator: globalThis.navigator,
      Node: FakeEl,
      Element: FakeEl,
      HTMLElement: FakeEl,
      HTMLIFrameElement: FakeIFrame,
      addEventListener(type: string, fn: (e: Record<string, unknown>) => void) {
        if (type === 'keydown') keyListeners.add(fn);
      },
      removeEventListener(type: string, fn: (e: Record<string, unknown>) => void) {
        if (type === 'keydown') keyListeners.delete(fn);
      },
      event: undefined,
    };
    doc.defaultView = fakeWindow;
    g.document = doc;
    g.window = fakeWindow;
    g.HTMLElement = FakeEl;
    g.IS_REACT_ACT_ENVIRONMENT = true;

    const dispatchKey = (opts: {
      key: string;
      shiftKey?: boolean;
      ctrlKey?: boolean;
      metaKey?: boolean;
      altKey?: boolean;
    }) => {
      let prevented = false;
      const ev = {
        key: opts.key,
        shiftKey: Boolean(opts.shiftKey),
        ctrlKey: Boolean(opts.ctrlKey),
        metaKey: Boolean(opts.metaKey),
        altKey: Boolean(opts.altKey),
        preventDefault() {
          prevented = true;
        },
      };
      for (const fn of Array.from(keyListeners)) {
        fn(ev);
      }
      return prevented;
    };

    try {
      const mod = (await server.ssrLoadModule('/components/workspace/PreviewDeviceFrames.tsx')) as {
        PreviewLightboxModal: React.ComponentType<{
          open: boolean;
          title: string;
          currentIndex: number;
          totalCount: number;
          restoreFocusRef?: React.RefObject<HTMLElement | null>;
          onClose: () => void;
          onSelectIndex: (nextIndex: number) => void;
          renderCurrent: () => React.ReactNode;
        }>;
      };

      const triggerRef: { current: FakeEl | null } = { current: null };
      const fallbackRef: { current: FakeEl | null } = { current: null };
      let setStateApi!: {
        setOpen: (v: boolean) => void;
        setShowTrigger: (v: boolean) => void;
        getIndex: () => number;
      };

      function Harness() {
        const [open, setOpen] = React.useState(false);
        const [idx, setIdx] = React.useState(0);
        const [showTrigger, setShowTrigger] = React.useState(true);
        setStateApi = { setOpen, setShowTrigger, getIndex: () => idx };
        return React.createElement(
          'div',
          null,
          showTrigger
            ? React.createElement(
                'button',
                {
                  type: 'button',
                  ref: (el: unknown) => {
                    triggerRef.current = el as FakeEl | null;
                  },
                },
                'Trigger',
              )
            : null,
          React.createElement(
            'button',
            {
              type: 'button',
              ref: (el: unknown) => {
                fallbackRef.current = el as FakeEl | null;
              },
            },
            'Fallback',
          ),
          React.createElement(mod.PreviewLightboxModal, {
            open,
            title: 'Slide Lightbox',
            currentIndex: idx,
            totalCount: 3,
            restoreFocusRef: fallbackRef as unknown as React.RefObject<HTMLElement | null>,
            onClose: () => setOpen(false),
            onSelectIndex: (next) => setIdx(next),
            renderCurrent: () => React.createElement('div', null, `Slide ${idx + 1}`),
          }),
        );
      }

      const mountRootEl = doc.createElement('div');
      doc.body.appendChild(mountRootEl);
      const root = ReactDOMClient.createRoot(mountRootEl as unknown as Element);

      await React.act(async () => {
        root.render(React.createElement(Harness));
      });

      assert.ok(triggerRef.current && fallbackRef.current);
      // 1. Focus trigger and open lightbox -> focus moves into dialog close button
      triggerRef.current.focus();
      assert.equal(doc.activeElement, triggerRef.current);
      await React.act(async () => {
        setStateApi.setOpen(true);
      });

      const dialog = mountRootEl.querySelectorAll('[data-testid="preview-lightbox-modal"]')[0];
      assert.ok(dialog, 'PreviewLightboxModal dialog must render when open');
      assert.equal(dialog.contains(doc.activeElement), true, 'Initial focus must enter dialog');

      // 2. Tab & Shift+Tab trap focus strictly inside dialog
      const focusables = dialog.querySelectorAll('button:not([disabled])');
      assert.ok(focusables.length >= 4);
      const firstFocusable = focusables[0];
      const lastFocusable = focusables[focusables.length - 1];

      lastFocusable.focus();
      assert.equal(dispatchKey({ key: 'Tab' }), true);
      assert.equal(doc.activeElement, firstFocusable);

      firstFocusable.focus();
      assert.equal(dispatchKey({ key: 'Tab', shiftKey: true }), true);
      assert.equal(doc.activeElement, lastFocusable);

      // 3. Cmd/Ctrl/Alt + zoom keys MUST NOT be hijacked (browser zoom preserved)
      assert.equal(dispatchKey({ key: '=', ctrlKey: true }), false);
      assert.equal(dispatchKey({ key: '+', metaKey: true }), false);
      assert.equal(dispatchKey({ key: '-', ctrlKey: true }), false);
      assert.equal(dispatchKey({ key: '0', metaKey: true }), false);
      assert.equal(dispatchKey({ key: '=', altKey: true }), false);
      assert.ok(dialog.getTextDeep().includes('100%'));

      // 4. Plain '+', '-', 'ArrowRight' work cleanly
      await React.act(async () => {
        assert.equal(dispatchKey({ key: '+' }), true);
      });
      assert.ok(dialog.getTextDeep().includes('120%'));
      await React.act(async () => {
        assert.equal(dispatchKey({ key: 'ArrowRight' }), true);
      });
      assert.equal(setStateApi.getIndex(), 1);

      // 5. Escape restores focus to connected original trigger
      await React.act(async () => {
        assert.equal(dispatchKey({ key: 'Escape' }), true);
      });
      assert.equal(doc.activeElement, triggerRef.current, 'Escape must restore focus to original trigger');

      // 6. When original trigger unmounts while lightbox is open, Escape restores focus to restoreFocusRef fallback
      triggerRef.current.focus();
      await React.act(async () => {
        setStateApi.setOpen(true);
      });
      await React.act(async () => {
        setStateApi.setShowTrigger(false);
      });
      await React.act(async () => {
        assert.equal(dispatchKey({ key: 'Escape' }), true);
      });
      assert.equal(
        doc.activeElement,
        fallbackRef.current,
        'Escape must fall back to restoreFocusRef when original trigger unmounted',
      );

      await React.act(async () => {
        root.unmount();
      });
    } finally {
      await server.close();
      g.window = origWindow;
      g.document = origDocument;
      g.HTMLElement = origHTMLElement;
      g.IS_REACT_ACT_ENVIRONMENT = origActEnv;
    }
  });

  it('computes AutoFitDeviceViewport scaling accurately and responds to ResizeObserver, hidden-tab 0x0, 1:1 zoom toggle, and device switch', async () => {
    const [{ createServer }, reactPluginMod, React, ReactDOMClient] = await Promise.all([
      import('vite'),
      import('@vitejs/plugin-react'),
      import('react'),
      import('react-dom/client'),
    ]);
    const reactPlugin = reactPluginMod.default;
    const server = await createServer({
      root: WEB_ROOT,
      configFile: false,
      logLevel: 'silent',
      plugins: [reactPlugin()],
      resolve: { alias: { '@': WEB_ROOT } },
      server: { middlewareMode: true, hmr: false },
      appType: 'custom',
    });

    class FakeEl {
      nodeType: number;
      nodeName: string;
      tagName: string;
      ownerDocument: FakeDoc;
      parentNode: FakeEl | null = null;
      childNodes: FakeEl[] = [];
      children: FakeEl[] = [];
      style: Record<string, string> = {};
      attributes = new Map<string, string>();
      listeners = new Map<string, Set<(e: unknown) => void>>();
      textContent = '';
      rectWidth = 520;
      rectHeight = 460;
      constructor(nodeType: number, name: string, doc: FakeDoc) {
        this.nodeType = nodeType;
        this.nodeName = name;
        this.tagName = name;
        this.ownerDocument = doc;
      }
      get nodeValue(): string {
        return this.textContent;
      }
      set nodeValue(val: string) {
        this.textContent = String(val ?? '');
      }
      get firstChild() {
        return this.childNodes[0] ?? null;
      }
      getBoundingClientRect() {
        return {
          width: this.rectWidth,
          height: this.rectHeight,
          top: 0,
          left: 0,
          right: this.rectWidth,
          bottom: this.rectHeight,
        };
      }
      getTextDeep(): string {
        if (this.nodeType === 3 || this.childNodes.length === 0) return this.textContent;
        return this.childNodes.map((c) => c.getTextDeep()).join('');
      }
      findByTestId(id: string): FakeEl | null {
        if (this.attributes.get('data-testid') === id) return this;
        for (const c of this.children) {
          const hit = c.findByTestId(id);
          if (hit) return hit;
        }
        return null;
      }
      appendChild(child: FakeEl) {
        child.parentNode = this;
        this.childNodes.push(child);
        if (child.nodeType === 1) this.children.push(child);
        return child;
      }
      removeChild(child: FakeEl) {
        const i = this.childNodes.indexOf(child);
        if (i >= 0) this.childNodes.splice(i, 1);
        const j = this.children.indexOf(child);
        if (j >= 0) this.children.splice(j, 1);
        child.parentNode = null;
        return child;
      }
      insertBefore(child: FakeEl, ref: FakeEl | null) {
        if (!ref) return this.appendChild(child);
        child.parentNode = this;
        const i = this.childNodes.indexOf(ref);
        if (i >= 0) this.childNodes.splice(i, 0, child);
        else this.childNodes.push(child);
        if (child.nodeType === 1) {
          const j = this.children.indexOf(ref);
          if (j >= 0) this.children.splice(j, 0, child);
          else this.children.push(child);
        }
        return child;
      }
      setAttribute(name: string, val: string) {
        this.attributes.set(name, String(val));
      }
      removeAttribute(name: string) {
        this.attributes.delete(name);
      }
      addEventListener(type: string, fn: (e: unknown) => void) {
        let set = this.listeners.get(type);
        if (!set) {
          set = new Set();
          this.listeners.set(type, set);
        }
        set.add(fn);
      }
      removeEventListener(type: string, fn: (e: unknown) => void) {
        this.listeners.get(type)?.delete(fn);
      }
      dispatchEvent(ev: { type: string; target?: unknown; currentTarget?: unknown; bubbles?: boolean }) {
        ev.target = ev.target ?? this;
        let cur: FakeEl | null = this;
        while (cur) {
          ev.currentTarget = cur;
          for (const fn of Array.from(cur.listeners.get(ev.type) ?? [])) {
            fn(ev);
          }
          if (!ev.bubbles) break;
          cur = cur.parentNode;
        }
        return true;
      }
    }
    class FakeIFrame extends FakeEl {}
    class FakeDoc {
      nodeType = 9;
      documentElement: FakeEl;
      body: FakeEl;
      defaultView: unknown = null;
      listeners = new Map<string, Set<(e: unknown) => void>>();
      constructor() {
        this.documentElement = new FakeEl(1, 'HTML', this);
        this.body = new FakeEl(1, 'BODY', this);
        this.documentElement.appendChild(this.body);
      }
      createElement(tag: string) {
        return new FakeEl(1, tag.toUpperCase(), this);
      }
      createElementNS(_ns: string, tag: string) {
        return new FakeEl(1, tag.toUpperCase(), this);
      }
      createTextNode(text: string) {
        const n = new FakeEl(3, '#text', this);
        n.textContent = text;
        return n;
      }
      createComment(text: string) {
        const n = new FakeEl(8, '#comment', this);
        n.textContent = text;
        return n;
      }
      addEventListener(type: string, fn: (e: unknown) => void) {
        let set = this.listeners.get(type);
        if (!set) {
          set = new Set();
          this.listeners.set(type, set);
        }
        set.add(fn);
      }
      removeEventListener(type: string, fn: (e: unknown) => void) {
        this.listeners.get(type)?.delete(fn);
      }
    }

    const g = globalThis as Record<string, unknown>;
    const origWindow = g.window;
    const origDocument = g.document;
    const origHTMLElement = g.HTMLElement;
    const origResizeObserver = g.ResizeObserver;
    const origActEnv = g.IS_REACT_ACT_ENVIRONMENT;

    let roCallback: ((entries: Array<{ contentRect: { width: number; height: number } }>) => void) | null = null;
    let observedTarget: FakeEl | null = null;
    let roDisconnected = false;

    class MockResizeObserver {
      constructor(cb: (entries: Array<{ contentRect: { width: number; height: number } }>) => void) {
        roCallback = cb;
        roDisconnected = false;
      }
      observe(target: FakeEl) {
        observedTarget = target;
      }
      disconnect() {
        roDisconnected = true;
      }
    }

    const doc = new FakeDoc();
    const fakeWindow = {
      document: doc,
      navigator: globalThis.navigator,
      Node: FakeEl,
      Element: FakeEl,
      HTMLElement: FakeEl,
      HTMLIFrameElement: FakeIFrame,
      ResizeObserver: MockResizeObserver,
      addEventListener() {},
      removeEventListener() {},
      event: undefined,
    };
    doc.defaultView = fakeWindow;
    g.document = doc;
    g.window = fakeWindow;
    g.HTMLElement = FakeEl;
    g.ResizeObserver = MockResizeObserver;
    g.IS_REACT_ACT_ENVIRONMENT = true;

    try {
      const mod = (await server.ssrLoadModule('/components/workspace/PreviewDeviceFrames.tsx')) as {
        computeAutoFitScale: (opts: {
          availableWidth: number;
          availableHeight: number;
          naturalWidth: number;
          naturalHeight: number;
          minScale?: number;
          maxScale?: number;
          paddingX?: number;
          paddingY?: number;
          fitAxis?: 'both' | 'width';
        }) => {
          scale: number;
          scaledWidth: number;
          scaledHeight: number;
          isScaledDown: boolean;
          percent: number;
        };
        AutoFitDeviceViewport: React.ComponentType<{
          naturalWidth: number;
          naturalHeight: number;
          minScale?: number;
          fitAxis?: 'both' | 'width';
          locale?: 'zh-CN' | 'en';
          children?: React.ReactNode;
        }>;
        PhoneDeviceFrame: React.ComponentType<{
          fillContainer?: boolean;
          contentRef?: React.Ref<HTMLDivElement>;
          children?: React.ReactNode;
        }>;
        DesktopBrowserFrame: React.ComponentType<{
          urlLabel: string;
          fillContainer?: boolean;
          scrollableBody?: boolean;
          contentRef?: React.Ref<HTMLDivElement>;
          children?: React.ReactNode;
        }>;
      };

      // 1. Pure scaling math across tall, short, narrow, extreme-tiny, width-only, and unmeasured cases
      const roomyPhone = mod.computeAutoFitScale({
        availableWidth: 1200,
        availableHeight: 900,
        naturalWidth: 395,
        naturalHeight: 760,
        paddingX: 16,
        paddingY: 16,
      });
      assert.equal(roomyPhone.scale, 1);
      assert.equal(roomyPhone.isScaledDown, false);
      assert.equal(roomyPhone.percent, 100);
      assert.equal(roomyPhone.scaledWidth, 395);
      assert.equal(roomyPhone.scaledHeight, 760);

      const shortPanePhone = mod.computeAutoFitScale({
        availableWidth: 540,
        availableHeight: 460,
        naturalWidth: 395,
        naturalHeight: 760,
        paddingX: 16,
        paddingY: 16,
      });
      assert.equal(shortPanePhone.scale, 0.584);
      assert.equal(shortPanePhone.isScaledDown, true);
      assert.equal(shortPanePhone.percent, 58);
      assert.ok(shortPanePhone.scaledHeight <= 444);

      const narrowPanePc = mod.computeAutoFitScale({
        availableWidth: 540,
        availableHeight: 620,
        naturalWidth: 980,
        naturalHeight: 660,
        minScale: 0.38,
        paddingX: 16,
        paddingY: 16,
      });
      assert.equal(narrowPanePc.scale, 0.535);
      assert.ok(narrowPanePc.scaledWidth <= 524);
      assert.ok(narrowPanePc.scaledHeight <= 604);

      const tinyClamped = mod.computeAutoFitScale({
        availableWidth: 200,
        availableHeight: 200,
        naturalWidth: 395,
        naturalHeight: 760,
        minScale: 0.42,
        paddingX: 16,
        paddingY: 16,
      });
      assert.equal(tinyClamped.scale, 0.42);
      assert.equal(tinyClamped.percent, 42);

      const widthOnlySplit = mod.computeAutoFitScale({
        availableWidth: 380,
        availableHeight: 0,
        naturalWidth: 980,
        naturalHeight: 660,
        minScale: 0.38,
        paddingX: 16,
        fitAxis: 'width',
      });
      assert.equal(widthOnlySplit.scale, 0.38);

      const unmeasuredSsr = mod.computeAutoFitScale({
        availableWidth: 0,
        availableHeight: 0,
        naturalWidth: 395,
        naturalHeight: 760,
      });
      assert.equal(unmeasuredSsr.scale, 1);

      // 2. Real React 19 AutoFitDeviceViewport mount, ResizeObserver, hidden-tab 0x0 guard, 1:1 toggle & device switch
      let setDims!: (dims: { w: number; h: number }) => void;
      function Harness() {
        const [dims, _setDims] = React.useState({ w: 395, h: 760 });
        setDims = _setDims;
        return React.createElement(
          mod.AutoFitDeviceViewport,
          { naturalWidth: dims.w, naturalHeight: dims.h, locale: 'zh-CN' },
          React.createElement('div', { 'data-testid': 'inner-device' }, 'Screen'),
        );
      }

      const mountEl = doc.createElement('div');
      doc.body.appendChild(mountEl);
      const root = ReactDOMClient.createRoot(mountEl as unknown as Element);

      await React.act(async () => {
        root.render(React.createElement(Harness));
      });

      const viewport = mountEl.findByTestId('auto-fit-device-viewport');
      const box = mountEl.findByTestId('auto-fit-device-box');
      const surface = mountEl.findByTestId('auto-fit-device-surface');
      const toggleBtn = mountEl.findByTestId('device-viewport-zoom-toggle');
      assert.ok(viewport && box && surface && toggleBtn);
      assert.equal(observedTarget, viewport, 'ResizeObserver must observe outer viewport container, not inner surface');
      // Initial synchronous getBoundingClientRect() (520x460) -> (460-16)/760 = 0.584
      assert.equal(viewport.attributes.get('data-fit-scale'), '0.584');
      assert.equal(viewport.attributes.get('data-zoom-mode'), 'fit');
      assert.equal(box.style.width, `${Math.round(395 * 0.584)}px`);
      assert.equal(box.style.height, `${Math.round(760 * 0.584)}px`);
      assert.equal(surface.style.transform, 'scale(0.584)');
      assert.equal(surface.style.transformOrigin, 'top left');
      assert.ok(toggleBtn.getTextDeep().includes('适配 58%'));

      // ResizeObserver shrinks pane -> scale recalculates cleanly
      await React.act(async () => {
        roCallback?.([{ contentRect: { width: 420, height: 396 } }]);
      });
      assert.equal(viewport.attributes.get('data-fit-scale'), '0.5');
      assert.ok(toggleBtn.getTextDeep().includes('适配 50%'));

      // Hidden tab reports 0x0 -> ignored cleanly without trashing scale
      await React.act(async () => {
        roCallback?.([{ contentRect: { width: 0, height: 0 } }]);
      });
      assert.equal(viewport.attributes.get('data-fit-scale'), '0.5');

      // Click monochrome zoom pill -> switches to 100% (1:1) inspection and back
      await React.act(async () => {
        toggleBtn.dispatchEvent({
          type: 'click',
          bubbles: true,
          cancelable: true,
          preventDefault() {},
          stopPropagation() {},
        } as unknown as { type: string; target?: unknown; currentTarget?: unknown; bubbles?: boolean });
      });
      assert.equal(viewport.attributes.get('data-zoom-mode'), 'actual');
      assert.equal(viewport.attributes.get('data-fit-scale'), '1');
      assert.equal(box.style.width, '395px');
      assert.equal(box.style.height, '760px');
      assert.equal(toggleBtn.getTextDeep(), '100%');

      // Click again -> switches cleanly back to auto-fit mode
      await React.act(async () => {
        toggleBtn.dispatchEvent({
          type: 'click',
          bubbles: true,
          cancelable: true,
          preventDefault() {},
          stopPropagation() {},
        } as unknown as { type: string; target?: unknown; currentTarget?: unknown; bubbles?: boolean });
      });
      assert.equal(viewport.attributes.get('data-zoom-mode'), 'fit');
      assert.equal(viewport.attributes.get('data-fit-scale'), '0.5');

      // Switch to 100% then switch Phone -> PC -> resets zoomMode back to 'fit' automatically
      await React.act(async () => {
        toggleBtn.dispatchEvent({
          type: 'click',
          bubbles: true,
          cancelable: true,
          preventDefault() {},
          stopPropagation() {},
        } as unknown as { type: string; target?: unknown; currentTarget?: unknown; bubbles?: boolean });
      });
      assert.equal(viewport.attributes.get('data-zoom-mode'), 'actual');
      await React.act(async () => {
        setDims({ w: 980, h: 660 });
      });
      assert.equal(viewport.attributes.get('data-zoom-mode'), 'fit');
      assert.equal(viewport.attributes.get('data-fit-scale'), '0.42');

      await React.act(async () => {
        root.unmount();
      });
      assert.equal(roDisconnected, true, 'ResizeObserver must disconnect on unmount');

      // 3. P2-06 regression guard: toggling contentRef between callback ref and undefined
      //    in PhoneDeviceFrame and DesktopBrowserFrame MUST NOT unmount/remount child subtrees
      let phoneMounts = 0;
      let pcMounts = 0;
      function MountProbe({ onMount }: { onMount: () => void }) {
        React.useEffect(() => {
          onMount();
        }, [onMount]);
        return React.createElement('span', null, 'probe');
      }
      let setStreamingRef!: (active: boolean) => void;
      function FrameStabilityHarness() {
        const [streaming, _setStreaming] = React.useState(true);
        setStreamingRef = _setStreaming;
        const phoneCallbackRef = React.useCallback((_n: HTMLDivElement | null) => {}, []);
        const pcCallbackRef = React.useCallback((_n: HTMLDivElement | null) => {}, []);
        const countPhone = React.useCallback(() => {
          phoneMounts += 1;
        }, []);
        const countPc = React.useCallback(() => {
          pcMounts += 1;
        }, []);
        return React.createElement(
          'div',
          null,
          React.createElement(
            mod.PhoneDeviceFrame,
            { fillContainer: true, contentRef: streaming ? phoneCallbackRef : undefined },
            React.createElement(MountProbe, { onMount: countPhone }),
          ),
          React.createElement(
            mod.DesktopBrowserFrame,
            {
              urlLabel: 'example.test',
              fillContainer: true,
              scrollableBody: true,
              contentRef: streaming ? pcCallbackRef : undefined,
            },
            React.createElement(MountProbe, { onMount: countPc }),
          ),
        );
      }

      const stabilityEl = doc.createElement('div');
      doc.body.appendChild(stabilityEl);
      const stabilityRoot = ReactDOMClient.createRoot(stabilityEl as unknown as Element);
      await React.act(async () => {
        stabilityRoot.render(React.createElement(FrameStabilityHarness));
      });
      assert.equal(phoneMounts, 1);
      assert.equal(pcMounts, 1);

      await React.act(async () => {
        setStreamingRef(false);
      });
      assert.equal(phoneMounts, 1, 'PhoneDeviceFrame must not remount children when contentRef clears');
      assert.equal(pcMounts, 1, 'DesktopBrowserFrame must not remount children when contentRef clears');

      await React.act(async () => {
        setStreamingRef(true);
      });
      assert.equal(phoneMounts, 1);
      assert.equal(pcMounts, 1);

      await React.act(async () => {
        stabilityRoot.unmount();
      });
    } finally {
      await server.close();
      g.window = origWindow;
      g.document = origDocument;
      g.HTMLElement = origHTMLElement;
      g.ResizeObserver = origResizeObserver;
      g.IS_REACT_ACT_ENVIRONMENT = origActEnv;
    }
  });
});
