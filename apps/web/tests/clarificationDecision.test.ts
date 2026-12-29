import assert from 'node:assert/strict';
import test from 'node:test';

import {
  extractMarkdownDecisionBlock,
  formatClarificationAnswerMessage,
  hasValidClarificationAnswers,
  isClarificationQuestionAnswered,
  normalizeClarificationPrompt,
} from '../lib/workspace/clarification.ts';
import {
  extractClarificationFromSteps,
  formatToolResultHuman,
  summarizeToolArgsFromJson,
  type ExecutionStepItem,
} from '../lib/workspace/toolPresentation.ts';
import { enMessages } from '../lib/i18n/en.ts';
import { zhCnMessages } from '../lib/i18n/zh-CN.ts';

test('normalizeClarificationPrompt normalizes v1 payloads into 3 localized text questions', () => {
  const v1Raw = {
    status: 'waiting_for_clarification',
    request_id: 'clar_t1_c1',
    work_order_id: 'wo-1',
    turn_id: 't1',
    questions: {
      goal: '您希望报告重点分析哪些指标？',
      audience: '这份报告面向哪类读者？',
      format: '偏好 HTML 还是 PPTX？',
    },
  };
  const zh = normalizeClarificationPrompt(v1Raw, 'zh-CN');
  assert.ok(zh);
  assert.equal(zh.version, 1);
  assert.equal(zh.requestId, 'clar_t1_c1');
  assert.equal(zh.workOrderId, 'wo-1');
  assert.equal(zh.questions.length, 3);
  assert.equal(zh.questions[0].selection, 'text');
  assert.match(zh.questions[0].prompt, /^任务目标：/);
  assert.match(zh.questions[1].prompt, /^受众与侧重点：/);
  assert.match(zh.questions[2].prompt, /^输出格式：/);

  const en = normalizeClarificationPrompt(
    { goal: 'What scope?', audience: 'Who is reading?', format: 'Preferred format?' },
    'en',
  );
  assert.ok(en);
  assert.equal(en.version, 1);
  assert.match(en.questions[0].prompt, /^Goal: /);
  assert.match(en.questions[2].prompt, /^Format: /);
});

test('normalizeClarificationPrompt normalizes v2 envelopes and direct payloads cleanly', () => {
  const v2Envelope = {
    request_id: 'clar_v2_99',
    work_order_id: 'wo-99',
    turn_id: 'turn-99',
    questions: {
      schema_version: 2,
      questions: [
        {
          id: 'direction',
          prompt: '你更想要哪个方向？',
          selection: 'single',
          options: [
            { id: 'html', label: '继续打磨 HTML 单页版', description: '补充交互细节' },
            { id: 'pptx', label: '用 pptx-morph 做 Morph 版 PPTX', description: '适合高管演示' },
            { id: 'both', label: '两者都要', description: '同时交付交互版本与演示文稿' },
          ],
          recommended_option_id: 'both',
          allow_custom: true,
        },
        {
          id: 'modules',
          prompt: '覆盖哪些模块？',
          selection: 'multiple',
          options: [
            { id: 'rev', label: '营收趋势' },
            { id: 'cost', label: '成本结构' },
          ],
          allow_custom: false,
        },
      ],
    },
  };

  const normalized = normalizeClarificationPrompt(v2Envelope, 'zh-CN');
  assert.ok(normalized);
  assert.equal(normalized.version, 2);
  assert.equal(normalized.requestId, 'clar_v2_99');
  assert.equal(normalized.workOrderId, 'wo-99');
  assert.equal(normalized.questions.length, 2);
  assert.equal(normalized.questions[0].recommendedOptionId, 'both');
  assert.equal(normalized.questions[0].allowCustom, true);
  assert.equal(normalized.questions[1].allowCustom, false);
  assert.equal(normalized.questions[1].recommendedOptionId, undefined);
});

test('formatClarificationAnswerMessage produces natural unambiguous user replies for single, multi, and custom answers', () => {
  const singlePrompt = normalizeClarificationPrompt(
    {
      schema_version: 2,
      questions: [
        {
          id: 'dir',
          prompt: '你更想要哪个方向？',
          selection: 'single',
          options: [
            { id: 'html', label: '继续打磨 HTML 单页版', description: '补充交互细节' },
            { id: 'both', label: '两者都要', description: '同时交付交互版本与演示文稿' },
          ],
        },
      ],
    },
    'zh-CN',
  )!;

  assert.equal(
    formatClarificationAnswerMessage(
      singlePrompt,
      { dir: { selectedOptionIds: ['both'], customText: '' } },
      'zh-CN',
    ),
    '我选择：两者都要（同时交付交互版本与演示文稿）',
  );

  assert.equal(
    formatClarificationAnswerMessage(
      singlePrompt,
      { dir: { selectedOptionIds: [], customText: '只需要一页 PDF 摘要' } },
      'zh-CN',
    ),
    '我的想法：只需要一页 PDF 摘要',
  );

  assert.equal(
    formatClarificationAnswerMessage(
      singlePrompt,
      { dir: { selectedOptionIds: ['both'], customText: '' } },
      'en',
    ),
    'I choose: 两者都要 (同时交付交互版本与演示文稿)',
  );

  const multiPrompt = normalizeClarificationPrompt(
    {
      schema_version: 2,
      questions: [
        {
          id: 'dir',
          prompt: '交付方向',
          selection: 'single',
          options: [
            { id: 'a', label: 'HTML 版本' },
            { id: 'b', label: 'PPTX 版本' },
          ],
        },
        {
          id: 'focus',
          prompt: '重点模块',
          selection: 'multiple',
          options: [
            { id: 'm1', label: '财务数据' },
            { id: 'm2', label: '竞品对比' },
          ],
        },
      ],
    },
    'zh-CN',
  )!;

  assert.equal(hasValidClarificationAnswers(multiPrompt, { dir: { selectedOptionIds: ['a'], customText: '' } }), false);
  const fullAnswers = {
    dir: { selectedOptionIds: ['a'], customText: '' },
    focus: { selectedOptionIds: ['m1', 'm2'], customText: '加上 Q4 预测' },
  };
  assert.equal(hasValidClarificationAnswers(multiPrompt, fullAnswers), true);
  assert.equal(isClarificationQuestionAnswered(multiPrompt.questions[1], fullAnswers.focus), true);

  const formattedMulti = formatClarificationAnswerMessage(multiPrompt, fullAnswers, 'zh-CN');
  assert.equal(
    formattedMulti,
    '我的选择如下：\n- 交付方向：HTML 版本\n- 重点模块：财务数据、竞品对比；补充说明：加上 Q4 预测',
  );
});

test('extractMarkdownDecisionBlock extracts exact screenshot A/B/C sample cleanly', () => {
  const sample = [
    '建议的下一步',
    '告诉我你更想要哪个方向，我直接做：',
    '- **A. 继续打磨 HTML 单页版** — 补充更多交互细节与图表',
    '- **B. 用 pptx-morph 做 Morph 版 PPTX** — 导出可演讲的高质感演示文稿',
    '- **C. 两者都要** — 同时交付交互版本与演示文稿',
  ].join('\n');

  const res = extractMarkdownDecisionBlock(sample);
  assert.ok(res.decision);
  assert.equal(res.cleanedContent, '');
  assert.equal(res.decision.source, 'markdown');
  assert.equal(res.decision.heading, '建议的下一步');
  assert.equal(res.decision.questions.length, 1);
  const q = res.decision.questions[0];
  assert.equal(q.prompt, '告诉我你更想要哪个方向，我直接做');
  assert.equal(q.selection, 'single');
  assert.equal(q.allowCustom, true);
  assert.deepEqual(q.options, [
    { id: 'a', label: '继续打磨 HTML 单页版', description: '补充更多交互细节与图表' },
    { id: 'b', label: '用 pptx-morph 做 Morph 版 PPTX', description: '导出可演讲的高质感演示文稿' },
    { id: 'c', label: '两者都要', description: '同时交付交互版本与演示文稿' },
  ]);
});

test('extractMarkdownDecisionBlock preserves preceding prose, trailing notes, and recommendation badges', () => {
  const sample = [
    '已完成初稿并发布至输出目录。',
    '',
    '### 建议的下一步',
    '告诉我你更想要哪个方向，我直接做：',
    '- **A. 继续打磨 HTML 单页版** — 补充交互细节',
    '- **B. 用 pptx-morph 做 Morph 版 PPTX（推荐）** — 导出可演讲版本',
    '- **C. 两者都要** — 同时交付两个版本',
    '',
    '另外提醒：当前财报数据截至 Q3。',
  ].join('\n');

  const res = extractMarkdownDecisionBlock(sample);
  assert.ok(res.decision);
  assert.equal(
    res.cleanedContent,
    '已完成初稿并发布至输出目录。\n\n另外提醒：当前财报数据截至 Q3。',
  );
  const q = res.decision.questions[0];
  assert.equal(q.recommendedOptionId, 'b');
  assert.equal(q.options[1].label, '用 pptx-morph 做 Morph 版 PPTX');
  assert.equal(q.options[1].description, '导出可演讲版本');
});

test('extractMarkdownDecisionBlock supports English A)/B)/C) and explicit numbered 1./2./3.', () => {
  const enSample = [
    'Draft is ready.',
    '',
    'Which direction would you like me to pursue next?',
    '- **A) Polish the web dashboard** — add CSV export and filters',
    '- **B) Generate executive deck (Recommended)** — 10-slide board summary',
    '- **C) Deliver both** — dashboard plus deck',
  ].join('\n');

  const enRes = extractMarkdownDecisionBlock(enSample);
  assert.ok(enRes.decision);
  assert.equal(enRes.cleanedContent, 'Draft is ready.');
  assert.equal(enRes.decision.questions[0].recommendedOptionId, 'b');
  assert.equal(enRes.decision.questions[0].options[1].label, 'Generate executive deck');

  const numSample = [
    '请选择你偏好的方案：',
    '1. **精简版** — 聚焦核心 KPI',
    '2. **完整版** — 包含全部维度明细',
  ].join('\n');
  const numRes = extractMarkdownDecisionBlock(numSample);
  assert.ok(numRes.decision);
  assert.equal(numRes.decision.questions[0].options.length, 2);
  assert.equal(numRes.decision.questions[0].options[0].id, '1');
});

test('extractMarkdownDecisionBlock NEVER mangles code blocks, tables, blockquotes, exams, or analysis comparisons', () => {
  const negatives: Array<[string, string]> = [
    [
      'fenced code block',
      [
        '示例如下：',
        '```markdown',
        '告诉我你更想要哪个方向：',
        '- **A. 选项一** — 说明一',
        '- **B. 选项二** — 说明二',
        '```',
      ].join('\n'),
    ],
    [
      'blockquote',
      [
        '> 请选择你更想要的方向：',
        '> - **A. 选项一** — 说明一',
        '> - **B. 选项二** — 说明二',
      ].join('\n'),
    ],
    [
      'markdown table',
      [
        '请选择你偏好的方案：',
        '| 选项 | 说明 |',
        '| --- | --- |',
        '| A. 方案一 | 低成本 |',
        '| B. 方案二 | 高性能 |',
      ].join('\n'),
    ],
    [
      'analysis comparison without invitation',
      [
        '两种架构对比如下：',
        '- **A. 微服务架构** — 扩展性强但运维复杂',
        '- **B. 单体架构** — 部署简单但耦合度高',
      ].join('\n'),
    ],
    [
      'exam / multiple-choice quiz',
      [
        '以下哪项说法是正确的？',
        'A. HTTP 是有状态协议',
        'B. HTTPS 默认使用 443 端口',
        'C. TCP 是无连接协议',
      ].join('\n'),
    ],
    [
      'numbered workflow steps without choice invitation',
      [
        '接下来可以按以下步骤推进：',
        '1. 清洗原始 CSV 数据',
        '2. 校验异常值并生成图表',
        '3. 汇总管理层结论',
      ].join('\n'),
    ],
    [
      'nested multi-paragraph spec under options',
      [
        '告诉我你更想要哪个方向：',
        '- **A. 方案一** — 基础版',
        '  - 包含子项 1',
        '  - 包含子项 2',
        '- **B. 方案二** — 完整版',
      ].join('\n'),
    ],
    [
      'non-sequential letters (A then C)',
      [
        '告诉我你更想要哪个方向：',
        '- **A. 方案一** — 基础版',
        '- **C. 方案三** — 完整版',
      ].join('\n'),
    ],
    [
      'non-trailing list followed by another full section',
      [
        '告诉我你更想要哪个方向：',
        '- **A. 方案一** — 基础版',
        '- **B. 方案二** — 完整版',
        '',
        '### 附录：详细指标口径',
        '这里有完整的财务计算公式与更多章节内容。',
      ].join('\n'),
    ],
  ];

  for (const [label, md] of negatives) {
    const res = extractMarkdownDecisionBlock(md);
    assert.equal(res.decision, null, `expected null decision for negative case: ${label}`);
    assert.equal(res.cleanedContent, md, `expected untouched content for negative case: ${label}`);
  }
});

test('toolPresentation handles both v1 and v2 ask_clarification steps cleanly', () => {
  const v2Payload = {
    status: 'waiting_for_clarification',
    request_id: 'clar_step_2',
    work_order_id: 'wo-2',
    questions: {
      schema_version: 2,
      questions: [
        {
          id: 'fmt',
          prompt: '偏好哪种交付格式？',
          selection: 'single',
          options: [
            { id: 'html', label: 'HTML 页面' },
            { id: 'pptx', label: 'PPTX 演示文稿' },
          ],
          recommended_option_id: 'html',
        },
      ],
    },
  };

  const formatted = formatToolResultHuman('ask_clarification', v2Payload, 'zh-CN');
  assert.equal(formatted.status, 'success');
  assert.match(formatted.summary, /偏好哪种交付格式/);

  const argsPreview = summarizeToolArgsFromJson(
    'ask_clarification',
    JSON.stringify(v2Payload.questions),
    'zh-CN',
  );
  assert.equal(argsPreview, '偏好哪种交付格式？');

  const steps: ExecutionStepItem[] = [
    {
      id: 's1',
      callId: 'c1',
      toolName: 'ask_clarification',
      status: 'success',
      argsPreview,
      summary: formatted.summary,
      rawPayload: v2Payload,
    },
  ];
  const extracted = extractClarificationFromSteps(steps, 'zh-CN');
  assert.ok(extracted);
  assert.equal(extracted.version, 2);
  assert.equal(extracted.requestId, 'clar_step_2');
  assert.equal(extracted.questions[0].options.length, 2);
});

test('i18n catalogs maintain 100% key and placeholder parity across zh-CN and en', () => {
  const enKeys = Object.keys(enMessages).sort();
  const zhKeys = Object.keys(zhCnMessages).sort();
  assert.deepEqual(zhKeys, enKeys);

  const placeholderRe = /\{([a-zA-Z0-9_]+)\}/g;
  const extractPlaceholders = (s: string) =>
    Array.from(s.matchAll(placeholderRe), (m) => m[1]).sort();

  for (const key of enKeys as Array<keyof typeof enMessages>) {
    const enPh = extractPlaceholders(enMessages[key]);
    const zhPh = extractPlaceholders(zhCnMessages[key]);
    assert.deepEqual(zhPh, enPh, `placeholder mismatch for i18n key ${key}`);
  }
});
