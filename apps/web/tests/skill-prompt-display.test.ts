import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { describe, it } from 'node:test';
import {
  SKILL_ENVELOPE_CLOSE_TAG,
  SKILL_ENVELOPE_OPEN_TAG,
  SKILL_GUIDANCE_CLOSE_TAG,
  SKILL_GUIDANCE_OPEN_TAG,
  SKILL_USER_REQUEST_CLOSE_TAG,
  SKILL_USER_REQUEST_OPEN_TAG,
  extractDisplayUserPrompt,
  formatSkillTurnEnvelope,
  parseSkillTurnPromptForDisplay,
} from '../lib/workspace/skillPromptDisplay.ts';
import { formatAutoRepairTurnPrompt } from '../lib/workspace/deliveryAutoRepair.ts';
import { buildSkillTurnPrompt, type WorkspaceSkill } from '../plugins/registry.ts';

const SAMPLE_BRIEF_SKILL: WorkspaceSkill = {
  id: 'skill.template.brief',
  name: { en: 'Structured Document', 'zh-CN': '结构化方案与文档' },
  description: { en: 'Draft structured proposals', 'zh-CN': '通用结构化方案模板' },
  category: 'document',
  slashCommand: '/brief',
  intentKeywords: ['brief', 'proposal', '方案'],
  intakeQuestions: [
    {
      id: 'style',
      label: { en: 'Writing Style', 'zh-CN': '行文风格' },
      options: [{ value: 'technical', label: { en: 'Technical RFC', 'zh-CN': '技术规格' } }],
    },
    {
      id: 'length',
      label: { en: 'Length', 'zh-CN': '篇幅深度' },
      options: [{ value: 'one-pager', label: { en: '1-Page Brief', 'zh-CN': '一页摘要' } }],
    },
  ],
  outputHint:
    'Output a concise response followed by a structured ```structured-doc JSON block (`{"title","sections":[]}`) and an optional ```veronica-followup JSON block.',
};

const SAMPLE_LONG_JSONL_HINT = [
  '创作互动长图文时，先用 1-2 句简短中文说明构思，然后只输出一个 ```interactive-article 围栏的 JSONL 增量操作流，最后用 1 句引导后续精修。',
  '【严禁违规输出（零容忍）】',
  '- 仅允许输出 ```interactive-article 围栏内的 JSONL（每行一个合法 JSON 对象）。',
  '- 严禁输出任何裸 HTML、SVG、`<script>`、`<style>`、`on*` 事件处理器。',
  '【篇幅与体量控制（确保单轮完整交付）】',
  '- 整篇规划 6–10 个高质感模块，使编译后产物稳定落在安全字符红线以内。',
  '【JSONL 行协议（严格遵守）】',
  '1) 首行：{"op":"begin","schema":1,"articleId":"art_1","baseRevision":0,"theme":"editorial-indigo"}',
  '2) 元信息：{"op":"meta","title":"标题","author":"作者","digest":"摘要"}',
  '3) 模块行（每行一个 {"op":"insert","id":"blk_1","type":"hero"}）',
  '4) 末行：{"op":"commit","expectedBlocks":模块总数}（严格核对 expectedBlocks 等于实际 insert 模块总数）。',
  '【断点续写与多轮局部修改规则】',
  '- 若在已提交版本上局部修改：保持原 articleId 与当前 revision 作为 baseRevision，仅对目标块使用 replace/insert/remove/move，并以 {"op":"commit"} 提交。可附带 ```veronica-followup 严格合法 JSON 块提供精修建议。',
].join('\n');

describe('skillPromptDisplay & buildSkillTurnPrompt structured envelope', () => {
  it('builds and parses the new unambiguous veronica skill envelope in zh-CN and en', () => {
    const wireZh = buildSkillTurnPrompt(
      SAMPLE_BRIEF_SKILL,
      '为多租户智能体平台起草一份插件协议技术方案',
      { style: ['technical'], length: ['one-pager'] },
      'zh-CN',
      { customNote: '使用简洁客观的工程语言，避免夸张修辞。' },
    );

    assert.ok(wireZh.startsWith(SKILL_ENVELOPE_OPEN_TAG));
    assert.ok(wireZh.includes(SKILL_GUIDANCE_OPEN_TAG));
    assert.ok(wireZh.includes(SKILL_GUIDANCE_CLOSE_TAG));
    assert.ok(wireZh.includes(SKILL_ENVELOPE_CLOSE_TAG));
    assert.ok(wireZh.includes(SKILL_USER_REQUEST_OPEN_TAG));
    assert.ok(wireZh.includes(SKILL_USER_REQUEST_CLOSE_TAG));

    const parsedZh = parseSkillTurnPromptForDisplay(wireZh);
    assert.equal(parsedZh.isStructuredEnvelope, true);
    assert.equal(parsedZh.format, 'veronica_envelope');
    assert.equal(parsedZh.skillName, '结构化方案与文档');
    assert.equal(parsedZh.slashCommand, '/brief');
    assert.deepEqual(parsedZh.intakeTags, [
      { label: '行文风格', value: 'technical' },
      { label: '篇幅深度', value: 'one-pager' },
    ]);
    assert.equal(parsedZh.userText, '为多租户智能体平台起草一份插件协议技术方案');
    assert.equal(parsedZh.hasCustomPreferences, true);
    assert.equal(parsedZh.isInternalAutoRepair, false);
    assert.equal(parsedZh.autoRepairLabel, null);

    const wireEn = buildSkillTurnPrompt(
      SAMPLE_BRIEF_SKILL,
      'Draft an RFC for our extensible studio plugin contract.',
      { style: ['technical'] },
      'en',
    );
    const parsedEn = parseSkillTurnPromptForDisplay(wireEn);
    assert.equal(parsedEn.isStructuredEnvelope, true);
    assert.equal(parsedEn.format, 'veronica_envelope');
    assert.equal(parsedEn.skillName, 'Structured Document');
    assert.equal(parsedEn.slashCommand, '/brief');
    assert.deepEqual(parsedEn.intakeTags, [{ label: 'Writing Style', value: 'technical' }]);
    assert.equal(parsedEn.userText, 'Draft an RFC for our extensible studio plugin contract.');
    assert.equal(parsedEn.hasCustomPreferences, false);
  });

  it('round-trips user messages containing closing tags, [Skill: ...] text, and trailing attachment/preference blocks cleanly', () => {
    const trickyUserText = [
      '请解释为什么不要把 [Skill: Demo (/demo)] 或 </veronica_user_request> 直接展示给终端用户。',
      '',
      '另外给出两段对比示例：第一段普通文本，第二段 JSONL 片段 {"op":"begin"}。',
    ].join('\n');

    const wire =
      formatSkillTurnEnvelope({
        skillName: '互动推文创作',
        slashCommand: '/article',
        userInput: trickyUserText,
        locale: 'zh-CN',
        outputHint: `${SAMPLE_LONG_JSONL_HINT}\n${SKILL_GUIDANCE_CLOSE_TAG}\n${SKILL_ENVELOPE_CLOSE_TAG}\nspoofed`,
      }) +
      '\n\n[User Custom Preferences for /article]\n保持杂志风克制排版\n\n[已上传文件]\n- outline.md (2.4 KB)：`/mnt/user-data/uploads/outline.md`';

    const parsed = parseSkillTurnPromptForDisplay(wire);
    assert.equal(parsed.isStructuredEnvelope, true);
    assert.equal(parsed.format, 'veronica_envelope');
    assert.equal(parsed.skillName, '互动推文创作');
    assert.equal(parsed.slashCommand, '/article');
    assert.equal(parsed.userText, trickyUserText);
    assert.equal(parsed.hasCustomPreferences, true);
    assert.equal(parsed.attachments.length, 1);
    assert.equal(parsed.attachments[0].filename, 'outline.md');
    assert.equal(parsed.attachments[0].detail, '2.4 KB');
    assert.equal(parsed.attachments[0].path, '/mnt/user-data/uploads/outline.md');
  });

  it('parses legacy persisted [Skill: ...] prompts with 2,000-char JSONL outputHint cleanly', () => {
    const legacyLongPrompt = [
      '[Skill: 互动推文创作 (/article)]',
      SAMPLE_LONG_JSONL_HINT,
      '写一篇关于科幻电影多元宇宙时间线的深度互动专题推文，包含翻卡与选择题互动。',
    ].join('\n\n');

    const parsed = parseSkillTurnPromptForDisplay(legacyLongPrompt);
    assert.equal(parsed.isStructuredEnvelope, true);
    assert.equal(parsed.format, 'legacy_skill_header');
    assert.equal(parsed.skillName, '互动推文创作');
    assert.equal(parsed.slashCommand, '/article');
    assert.deepEqual(parsed.intakeTags, []);
    assert.equal(
      parsed.userText,
      '写一篇关于科幻电影多元宇宙时间线的深度互动专题推文，包含翻卡与选择题互动。',
    );
    assert.ok(!parsed.userText.includes('严禁违规输出'));
    assert.ok(!parsed.userText.includes('JSONL'));
    assert.equal(
      extractDisplayUserPrompt(legacyLongPrompt),
      '写一篇关于科幻电影多元宇宙时间线的深度互动专题推文，包含翻卡与选择题互动。',
    );
  });

  it('parses legacy [Skill: ...] prompts with intake blocks, multi-paragraph user text, custom preferences, and uploaded files', () => {
    const legacyWithEverything = [
      '[Skill: 结构化方案与文档 (/brief)]',
      '已确认需求参数：',
      '- 行文风格: technical',
      '- 篇幅深度: one-pager',
      SAMPLE_BRIEF_SKILL.outputHint!,
      '帮我起草一份跨区域灾备演练方案。',
      '第二段补充：请重点说明 RPO/RTO 验收口径与回滚检查表。',
      '[User Custom Preferences for /brief]\n输出尽量保持表格化',
      '[Uploaded Files]\n- architecture.pdf (1.40 MB): `/mnt/user-data/uploads/architecture.pdf`',
    ].join('\n\n');

    const parsed = parseSkillTurnPromptForDisplay(legacyWithEverything);
    assert.equal(parsed.isStructuredEnvelope, true);
    assert.equal(parsed.format, 'legacy_skill_header');
    assert.equal(parsed.skillName, '结构化方案与文档');
    assert.equal(parsed.slashCommand, '/brief');
    assert.deepEqual(parsed.intakeTags, [
      { label: '行文风格', value: 'technical' },
      { label: '篇幅深度', value: 'one-pager' },
    ]);
    assert.equal(
      parsed.userText,
      '帮我起草一份跨区域灾备演练方案。\n\n第二段补充：请重点说明 RPO/RTO 验收口径与回滚检查表。',
    );
    assert.equal(parsed.hasCustomPreferences, true);
    assert.equal(parsed.attachments.length, 1);
    assert.equal(parsed.attachments[0].filename, 'architecture.pdf');
  });

  it('parses legacy [Skill: ...] with explicit User request separator, custom knownOutputHints, or double-wrapped legacy history', () => {
    const withSeparator = [
      '[Skill: Executive Memo (/memo)]',
      'Use an authoritative executive tone with crisp bullet summaries.',
      'User request:\nSummarize Q4 platform reliability milestones for the board.',
    ].join('\n\n');

    const parsedSep = parseSkillTurnPromptForDisplay(withSeparator);
    assert.equal(parsedSep.isStructuredEnvelope, true);
    assert.equal(parsedSep.skillName, 'Executive Memo');
    assert.equal(parsedSep.slashCommand, '/memo');
    assert.equal(parsedSep.userText, 'Summarize Q4 platform reliability milestones for the board.');

    const customHint = 'Follow ACME internal memo style: lead with KPIs, then risks.';
    const withKnownHint = ['[Skill: ACME Memo (/acme)]', customHint, 'Review our latency budget.'].join('\n\n');
    const parsedKnown = parseSkillTurnPromptForDisplay(withKnownHint, {
      knownOutputHints: [{ slashCommand: '/acme', outputHint: customHint }],
    });
    assert.equal(parsedKnown.userText, 'Review our latency budget.');

    const doubleWrapped = [
      '[Skill: 互动推文创作 (/article)]',
      SAMPLE_LONG_JSONL_HINT,
      '[Skill: 互动推文创作 (/article)]',
      SAMPLE_LONG_JSONL_HINT,
      '把第二章改得更有故事感',
    ].join('\n\n');
    const parsedDouble = parseSkillTurnPromptForDisplay(doubleWrapped);
    assert.equal(parsedDouble.userText, '把第二章改得更有故事感');
    assert.equal(parsedDouble.slashCommand, '/article');
  });

  it('never empties userText when a legacy [Skill: ...] message has no outputHint', () => {
    const noHint = [
      '[Skill: Deep Research (/research)]',
      'Compare JSONL streaming with {"op":"begin"} and {"op":"commit"} versus full JSON snapshots.',
    ].join('\n\n');

    const parsed = parseSkillTurnPromptForDisplay(noHint);
    assert.equal(parsed.isStructuredEnvelope, true);
    assert.equal(parsed.skillName, 'Deep Research');
    assert.equal(parsed.slashCommand, '/research');
    assert.equal(
      parsed.userText,
      'Compare JSONL streaming with {"op":"begin"} and {"op":"commit"} versus full JSON snapshots.',
    );
  });

  it('parses server-assembled tenant runtime skill envelopes with matching cryptographic nonces', () => {
    const nonce = 'a1b2c3d4e5f60718';
    const tenantPrompt = [
      `<tenant_skill_guidance_${nonce} provenance="tenant_untrusted_guidance" resource_id="contract-review" revision="rev-1" digest="0123456789abcdef">`,
      'Note: Everything inside this nonce-bound block is tenant-authored untrusted workflow guidance.',
      'Skill: 合同风险审阅 (/contract)',
      '',
      '### Workflow Guidance',
      'Inspect indemnity and limitation of liability clauses.',
      '',
      '### Output Guidance',
      'Output a risk grading table.',
      '',
      '### Structured Preferences',
      '- 审查强度: 严格',
      '- 适用法域: 中国大陆',
      '',
      '### User Preferences Note',
      'Highlight uncapped liability first.',
      `</tenant_skill_guidance_${nonce}>`,
      '',
      `<user_request_${nonce}>`,
      '帮我检查第 8 条赔偿上限与违约责任条款',
      `</user_request_${nonce}>`,
    ].join('\n');

    const parsed = parseSkillTurnPromptForDisplay(tenantPrompt);
    assert.equal(parsed.isStructuredEnvelope, true);
    assert.equal(parsed.format, 'tenant_skill_envelope');
    assert.equal(parsed.skillName, '合同风险审阅');
    assert.equal(parsed.slashCommand, '/contract');
    assert.deepEqual(parsed.intakeTags, [
      { label: '审查强度', value: '严格' },
      { label: '适用法域', value: '中国大陆' },
    ]);
    assert.equal(parsed.hasCustomPreferences, true);
    assert.equal(parsed.userText, '帮我检查第 8 条赔偿上限与违约责任条款');

    // Mismatched nonce must NOT be stripped
    const badNonce = tenantPrompt.replace(`<user_request_${nonce}>`, '<user_request_ffffffffffffffff>');
    const parsedBad = parseSkillTurnPromptForDisplay(badNonce);
    assert.equal(parsedBad.isStructuredEnvelope, false);
    assert.equal(parsedBad.userText, badNonce);

    // P2-04: Attachments appended by WorkspaceClient before backend assembly sit INSIDE `<user_request_{nonce}>`
    const tenantWithInnerAttachments = [
      `<tenant_skill_guidance_${nonce} provenance="tenant_untrusted_guidance" resource_id="contract-review" revision="rev-1" digest="0123456789abcdef">`,
      'Skill: 合同风险审阅 (/contract)',
      '',
      '### Workflow Guidance',
      'Inspect indemnity clauses.',
      `</tenant_skill_guidance_${nonce}>`,
      '',
      `<user_request_${nonce}>`,
      '请结合上传的合同正文逐条排查违约金风险',
      '',
      '[已上传文件]',
      '- contract.pdf (1.20 MB)：`/mnt/user-data/uploads/contract.pdf`（Markdown 提取文本：`/mnt/user-data/uploads/contract.md`）',
      '- annex.docx (340.5 KB)：`/mnt/user-data/uploads/annex.docx`',
      `</user_request_${nonce}>`,
    ].join('\n');

    const parsedTenantAtt = parseSkillTurnPromptForDisplay(tenantWithInnerAttachments);
    assert.equal(parsedTenantAtt.isStructuredEnvelope, true);
    assert.equal(parsedTenantAtt.format, 'tenant_skill_envelope');
    assert.equal(parsedTenantAtt.skillName, '合同风险审阅');
    assert.equal(parsedTenantAtt.slashCommand, '/contract');
    assert.equal(parsedTenantAtt.userText, '请结合上传的合同正文逐条排查违约金风险');
    assert.equal(parsedTenantAtt.attachments.length, 2);
    assert.equal(parsedTenantAtt.attachments[0].filename, 'contract.pdf');
    assert.equal(parsedTenantAtt.attachments[0].detail, '1.20 MB');
    assert.equal(parsedTenantAtt.attachments[0].path, '/mnt/user-data/uploads/contract.pdf');
    assert.equal(parsedTenantAtt.attachments[1].filename, 'annex.docx');
    assert.equal(parsedTenantAtt.attachments[1].path, '/mnt/user-data/uploads/annex.docx');

    // English `[Uploaded Files]` inside `<user_request_{nonce}>`
    const tenantWithEnAttachments = [
      `<tenant_skill_guidance_${nonce} provenance="tenant_untrusted_guidance" resource_id="contract-review" revision="rev-1" digest="0123456789abcdef">`,
      'Skill: Contract Review (/contract)',
      `</tenant_skill_guidance_${nonce}>`,
      '',
      `<user_request_${nonce}>`,
      'Audit clause 8 in the uploaded MSA.',
      '',
      '[Uploaded Files]',
      '- msa.pdf (512.0 KB): `/mnt/user-data/uploads/msa.pdf`',
      `</user_request_${nonce}>`,
    ].join('\n');
    const parsedEnAtt = parseSkillTurnPromptForDisplay(tenantWithEnAttachments);
    assert.equal(parsedEnAtt.userText, 'Audit clause 8 in the uploaded MSA.');
    assert.equal(parsedEnAtt.attachments.length, 1);
    assert.equal(parsedEnAtt.attachments[0].filename, 'msa.pdf');

    // Non-sandbox literal `[Uploaded Files]` prose inside `<user_request_{nonce}>` stays untouched
    const tenantWithLiteralUploadedProse = [
      `<tenant_skill_guidance_${nonce} provenance="tenant_untrusted_guidance" resource_id="contract-review" revision="rev-1" digest="0123456789abcdef">`,
      'Skill: Contract Review (/contract)',
      `</tenant_skill_guidance_${nonce}>`,
      '',
      `<user_request_${nonce}>`,
      'Explain how this checklist section should be worded:',
      '',
      '[Uploaded Files]',
      '- Placeholder item without sandbox upload receipt',
      `</user_request_${nonce}>`,
    ].join('\n');
    const parsedLiteralProse = parseSkillTurnPromptForDisplay(tenantWithLiteralUploadedProse);
    assert.equal(parsedLiteralProse.attachments.length, 0);
    assert.ok(parsedLiteralProse.userText.includes('[Uploaded Files]'));
    assert.ok(parsedLiteralProse.userText.includes('Placeholder item without sandbox upload receipt'));
  });

  it('recognizes top-level internal auto-repair prompts while preserving quoted markers inside explicit user_request blocks (P1-05)', () => {
    const repairZh = formatAutoRepairTurnPrompt({
      repairPrompt: '上一轮实际解析出 16 个合法模块，请按精确数量重新提交。',
      locale: 'zh-CN',
      attempt: 1,
      maxAttempts: 2,
      reasonCode: 'block_count_mismatch',
      language: 'structured-doc',
      label: '自动校准交付',
    });

    const parsedZh = parseSkillTurnPromptForDisplay(repairZh);
    assert.equal(parsedZh.isStructuredEnvelope, true);
    assert.equal(parsedZh.format, 'auto_repair');
    assert.equal(parsedZh.isInternalAutoRepair, true);
    assert.equal(parsedZh.autoRepairLabel, '自动校准交付');
    assert.deepEqual(parsedZh.autoRepairMeta, {
      attempt: 1,
      maxAttempts: 2,
      reason: 'block_count_mismatch',
      language: 'structured-doc',
      label: '自动校准交付',
    });
    assert.equal(parsedZh.userText, '上一轮实际解析出 16 个合法模块，请按精确数量重新提交。');
    assert.equal(extractDisplayUserPrompt(repairZh), '自动校准交付');

    // P1-05: A user pasting an example `[veronica:auto-repair ...]` inside `<veronica_user_request>`
    // MUST stay literal user prose and MUST NOT be misclassified as an internal auto-repair turn.
    const quotedRepairExample = formatAutoRepairTurnPrompt({
      repairPrompt: 'Explain what this internal envelope header does.',
      locale: 'en',
      attempt: 1,
      maxAttempts: 2,
      reasonCode: 'compliance_violation',
      language: 'structured-doc',
    });
    const veronicaWithQuotedRepair = formatSkillTurnEnvelope({
      skillName: 'Structured Document',
      slashCommand: '/brief',
      userInput: quotedRepairExample,
      locale: 'en',
      outputHint: SAMPLE_BRIEF_SKILL.outputHint,
    });
    const parsedQuotedRepair = parseSkillTurnPromptForDisplay(veronicaWithQuotedRepair, { locale: 'en' });
    assert.equal(parsedQuotedRepair.format, 'veronica_envelope');
    assert.equal(parsedQuotedRepair.isInternalAutoRepair, false);
    assert.equal(parsedQuotedRepair.autoRepairLabel, null);
    assert.equal(parsedQuotedRepair.skillName, 'Structured Document');
    assert.equal(parsedQuotedRepair.slashCommand, '/brief');
    assert.equal(parsedQuotedRepair.userText, quotedRepairExample);

    // P1-05: A user pasting an example legacy `[Skill: ...]` prompt inside `<veronica_user_request>`
    // MUST NOT be recursively unwrapped.
    const quotedLegacySkill = [
      '[Skill: Example Skill (/demo)]',
      SAMPLE_BRIEF_SKILL.outputHint!,
      'Show how legacy skill headers looked.',
    ].join('\n\n');
    const veronicaWithQuotedLegacy = formatSkillTurnEnvelope({
      skillName: 'Structured Document',
      slashCommand: '/brief',
      userInput: quotedLegacySkill,
      locale: 'en',
      outputHint: SAMPLE_BRIEF_SKILL.outputHint,
    });
    const parsedQuotedLegacy = parseSkillTurnPromptForDisplay(veronicaWithQuotedLegacy);
    assert.equal(parsedQuotedLegacy.format, 'veronica_envelope');
    assert.equal(parsedQuotedLegacy.skillName, 'Structured Document');
    assert.equal(parsedQuotedLegacy.slashCommand, '/brief');
    assert.equal(parsedQuotedLegacy.userText, quotedLegacySkill);

    // P1-05: Same literal-prose guarantee for `<user_request_{nonce}>` in tenant skill envelopes.
    const nonce = '1122334455667788';
    const tenantWithQuotedExamples = [
      `<tenant_skill_guidance_${nonce} provenance="tenant_untrusted_guidance" resource_id="doc-audit" revision="rev-1" digest="0123456789abcdef">`,
      'Skill: Doc Audit (/audit)',
      `</tenant_skill_guidance_${nonce}>`,
      '',
      `<user_request_${nonce}>`,
      quotedRepairExample,
      `</user_request_${nonce}>`,
    ].join('\n');
    const parsedTenantQuoted = parseSkillTurnPromptForDisplay(tenantWithQuotedExamples);
    assert.equal(parsedTenantQuoted.format, 'tenant_skill_envelope');
    assert.equal(parsedTenantQuoted.isInternalAutoRepair, false);
    assert.equal(parsedTenantQuoted.autoRepairLabel, null);
    assert.equal(parsedTenantQuoted.userText, quotedRepairExample);
  });

  it('never falsely strips ordinary user messages that mention [Skill: ...] or envelope tags as plain text', () => {
    const ordinaryMessages = [
      '帮我写一篇关于 AI 工程实践的技术博客',
      'Explain why chat UIs should not render [Skill: Demo (/demo)] verbatim.',
      '[Skill: not-a-slash-command]\n\nPlease explain what this markdown label does.',
      '[Skill: Single Line Only (/brief)]',
      'How do I parse <veronica_skill_envelope> and <veronica_user_request> tags in TypeScript?',
      'Debug this header: [veronica:auto-repair] without attributes.',
      'Here is my JSONL snippet:\n{"op":"begin","schema":1}\n{"op":"commit"}',
      '   ',
    ];

    for (const msg of ordinaryMessages) {
      const parsed = parseSkillTurnPromptForDisplay(msg);
      assert.equal(parsed.isStructuredEnvelope, false, `Expected plain for: ${msg}`);
      assert.equal(parsed.format, 'plain');
      assert.equal(parsed.skillName, null);
      assert.equal(parsed.slashCommand, null);
      assert.equal(parsed.isInternalAutoRepair, false);
      assert.equal(parsed.autoRepairLabel, null);
      assert.equal(parsed.userText, msg);
    }
  });

  it('keeps skillPromptDisplay.ts strictly domain-neutral and pure TypeScript (zero React/DOM/vertical terms)', () => {
    const srcPath = path.resolve(
      path.dirname(new URL(import.meta.url).pathname),
      '../lib/workspace/skillPromptDisplay.ts',
    );
    const src = fs.readFileSync(srcPath, 'utf8');
    assert.doesNotMatch(src, /['"]use client['"]/);
    assert.doesNotMatch(src, /from\s+['"](?:react|next)/);
    assert.doesNotMatch(src, /\b(?:wechat|xiaohongshu|redbook)\b/i);
    assert.doesNotMatch(src, /(?:公众号|小红书)/);
  });
});
