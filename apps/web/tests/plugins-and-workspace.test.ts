import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  applyStudioExtension,
  buildSkillTurnPrompt,
  defineStudioConfig,
  defineStudioExtension,
  detectIntentSkills,
  matchSkillBySlashCommand,
  resolveArtifactRenderer,
  resolveLocalizedText,
  type StudioPlugin,
} from '../plugins/registry.ts';
import { translate } from '../lib/i18n/index.ts';
import { extractFollowUpsFromContent } from '../lib/workspace/followups.ts';
import {
  DEFAULT_HITL_APPROVAL_TOOLS,
  findGatedToolsForTenantRoute,
  findGatedToolsInPayload,
  resolveHitlApprovalTools,
} from '../studio.policy.ts';
import { EXTENSION_HITL_APPROVAL_TOOLS } from '../extensions/policy.ts';

const BASE_BRANDING = {
  productName: 'Test Studio',
  tagline: 'Test',
  logoText: 'TS',
  accentColor: '#111111',
  accentMuted: '#333333',
};

const TEST_PLUGINS: StudioPlugin[] = [
  {
    id: 'plugin.starter-templates',
    name: 'Starter Workspace Templates',
    skills: [
      {
        id: 'skill.template.brief',
        name: { en: 'Structured Document', 'zh-CN': '结构化方案与文档' },
        description: { en: 'Structured document brief', 'zh-CN': '通用文档与方案模板' },
        category: 'document',
        slashCommand: '/brief',
        intentKeywords: ['brief', 'document', 'proposal', '方案', '文档', '报告'],
        routingHint: { taskTag: 'fast_triage', preferAutoRoute: true },
        requiredSandboxCapabilities: ['coding'],
        intakeQuestions: [
          {
            id: 'style',
            label: { en: 'Style', 'zh-CN': '行文风格' },
            options: [{ value: 'technical', label: { en: 'Technical RFC', 'zh-CN': '技术规格' } }],
          },
          {
            id: 'length',
            label: { en: 'Length', 'zh-CN': '篇幅深度' },
            options: [{ value: 'one-pager', label: { en: '1-Page Brief', 'zh-CN': '一页摘要' } }],
          },
        ],
        outputHint: 'Output a fenced ```structured-doc JSON block.',
      },
      {
        id: 'skill.template.research',
        name: { en: 'Deep Research & Analysis', 'zh-CN': '深度调研与对比分析' },
        description: { en: 'Comparison synthesis', 'zh-CN': '通用调研分析模板' },
        category: 'research',
        slashCommand: '/research',
        intentKeywords: ['research', 'compare', 'benchmark', '调研', '对比', '分析'],
        requiredSandboxCapabilities: ['coding', 'browser'],
      },
      {
        id: 'skill.template.deck',
        name: { en: 'Presentation Outline', 'zh-CN': '演示大纲与页卡' },
        description: { en: 'Presentation deck', 'zh-CN': '通用演示文稿模板' },
        category: 'document',
        slashCommand: '/deck',
        intentKeywords: ['deck', 'slides', 'presentation', '演示', '幻灯片', '大纲'],
        requiredSandboxCapabilities: ['coding'],
      },
      {
        id: 'skill.template.workflow',
        name: { en: 'Automation & Engineering', 'zh-CN': '工程脚本与自动化流' },
        description: { en: 'Automation workflow', 'zh-CN': '通用工程自动化模板' },
        category: 'engineering',
        slashCommand: '/workflow',
        intentKeywords: ['workflow', 'script', 'pipeline', '自动化', '脚本', '工作流'],
        requiredSandboxCapabilities: ['coding', 'desktop'],
      },
    ],
    artifactRenderers: [
      {
        id: 'template.structured-doc-renderer',
        languages: ['structured-doc'],
        validate: (artifact) => {
          const parsed = JSON.parse(artifact.content) as Record<string, unknown>;
          return typeof parsed.title === 'string' && parsed.title.trim().length > 0;
        },
        render: () => null,
      },
      {
        id: 'template.workflow-spec-renderer',
        languages: ['workflow-spec'],
        validate: (artifact) => {
          const parsed = JSON.parse(artifact.content) as Record<string, unknown>;
          return typeof parsed.name === 'string' && parsed.name.trim().length > 0;
        },
        render: () => null,
      },
    ],
  },
];

describe('StudioPlugin Registry, Intent Detection & Follow-Up Parser', () => {
  const cfg = defineStudioConfig({
    branding: BASE_BRANDING,
    navigation: [],
    plugins: TEST_PLUGINS,
  });

  it('rejects duplicate slash commands, invalid slash syntax, duplicate renderers, and unpermissioned panels (fail-closed)', () => {
    assert.throws(
      () =>
        defineStudioConfig({
          branding: BASE_BRANDING,
          navigation: [],
          plugins: [
            {
              id: 'plugin.dup-a',
              name: 'Dup A',
              skills: [
                {
                  id: 'skill.a',
                  name: 'A',
                  description: 'A',
                  category: 'custom',
                  slashCommand: '/demo',
                  intentKeywords: ['demo'],
                },
              ],
            },
            {
              id: 'plugin.dup-b',
              name: 'Dup B',
              skills: [
                {
                  id: 'skill.b',
                  name: 'B',
                  description: 'B',
                  category: 'custom',
                  slashCommand: '/demo',
                  intentKeywords: ['demo'],
                },
              ],
            },
          ],
        }),
      /studio-skill-duplicate-slash-command:\/demo/,
    );

    assert.throws(
      () =>
        defineStudioConfig({
          branding: BASE_BRANDING,
          navigation: [],
          plugins: [
            {
              id: 'plugin.bad-slash',
              name: 'Bad Slash',
              skills: [
                {
                  id: 'skill.bad',
                  name: 'Bad',
                  description: 'Bad',
                  category: 'custom',
                  slashCommand: 'no-leading-slash',
                  intentKeywords: [],
                },
              ],
            },
          ],
        }),
      /studio-skill-invalid-slash-command/,
    );

    assert.throws(
      () =>
        defineStudioConfig({
          branding: BASE_BRANDING,
          navigation: [],
          plugins: [
            {
              id: 'plugin.no-perm-panel',
              name: 'No Perm Panel',
              workspacePanels: [
                {
                  id: 'panel.secret',
                  label: 'Secret',
                  permission: '',
                  render: () => null,
                },
              ],
            },
          ],
        }),
      /studio-panel-requires-permission/,
    );

    assert.throws(
      () =>
        defineStudioConfig({
          branding: BASE_BRANDING,
          navigation: [],
          plugins: [
            {
              id: 'plugin.dup-ar-1',
              name: 'Dup AR 1',
              artifactRenderers: [
                { id: 'renderer.shared', languages: ['a'], validate: () => true, render: () => null },
              ],
            },
            {
              id: 'plugin.dup-ar-2',
              name: 'Dup AR 2',
              artifactRenderers: [
                { id: 'renderer.shared', languages: ['b'], validate: () => true, render: () => null },
              ],
            },
          ],
        }),
      /studio-artifact-renderer-duplicate-id:renderer.shared/,
    );
  });

  it('matches slash commands and detects Chinese & English user intents accurately', () => {
    const slashHit = matchSkillBySlashCommand(cfg, '/brief 起草一份架构评审方案');
    assert.ok(slashHit);
    assert.equal(slashHit.skill.id, 'skill.template.brief');
    assert.equal(slashHit.remainder, '起草一份架构评审方案');

    const briefIntent = detectIntentSkills(cfg, '帮我写一份结构化技术方案文档');
    assert.equal(briefIntent[0]?.id, 'skill.template.brief');

    const researchIntent = detectIntentSkills(cfg, '对比调研一下容器沙箱与轻量虚拟机');
    assert.equal(researchIntent[0]?.id, 'skill.template.research');

    const deckIntent = detectIntentSkills(cfg, 'Prepare a presentation deck for quarterly review');
    assert.equal(deckIntent[0]?.id, 'skill.template.deck');

    const workflowIntent = detectIntentSkills(cfg, '设计一个自动化数据处理脚本工作流');
    assert.equal(workflowIntent[0]?.id, 'skill.template.workflow');
  });

  it('builds structured skill turn prompts with localized intake parameters', () => {
    const brief = cfg.skills.find((s) => s.id === 'skill.template.brief');
    assert.ok(brief);
    const promptZh = buildSkillTurnPrompt(
      brief,
      'Veronica 插件扩展架构方案',
      { style: ['technical'], length: ['one-pager'] },
      'zh-CN',
    );
    assert.ok(promptZh.includes('[Skill: 结构化方案与文档 (/brief)]'));
    assert.ok(promptZh.includes('已确认需求参数：'));
    assert.ok(promptZh.includes('technical'));
    assert.ok(promptZh.includes('structured-doc'));
    assert.ok(promptZh.includes('Veronica 插件扩展架构方案'));

    assert.equal(resolveLocalizedText(brief.name, 'en'), 'Structured Document');
  });

  it('resolves template artifact renderers and rejects malformed JSON payloads fail-closed', () => {
    const docRenderer = resolveArtifactRenderer(cfg, {
      id: 'a1',
      title: 'doc',
      language: 'structured-doc',
      content: JSON.stringify({
        title: 'Enterprise Harness RFC',
        sections: [{ heading: 'Overview', body: 'Governed execution.' }],
      }),
    });
    assert.equal(docRenderer?.id, 'template.structured-doc-renderer');

    const invalidDoc = resolveArtifactRenderer(cfg, {
      id: 'a2',
      title: 'bad',
      language: 'structured-doc',
      content: '{not-valid-json',
    });
    assert.equal(invalidDoc, null);

    const wfRenderer = resolveArtifactRenderer(cfg, {
      id: 'a3',
      title: 'wf',
      language: 'workflow-spec',
      content: JSON.stringify({
        name: 'Nightly Verification',
        steps: [{ title: 'Run tests', tool: 'sandbox_exec' }],
      }),
    });
    assert.equal(wfRenderer?.id, 'template.workflow-spec-renderer');
  });

  it('extracts veronica-followup blocks safely, caps options at 6, and strips malformed control fences without leaking raw JSON', () => {
    const raw = [
      'Here is your draft.',
      '```veronica-followup',
      JSON.stringify({
        question: '接下来你想先优化哪一块？',
        options: ['1', '2', '3', '4', '5', '6', '7-overflow'],
      }),
      '```',
      '```structured-doc',
      JSON.stringify({ title: 'Demo', sections: [{ heading: 'H1', body: 'B1' }] }),
      '```',
    ].join('\n');

    const parsed = extractFollowUpsFromContent(raw);
    assert.equal(parsed.hadFollowUpFence, true);
    assert.equal(parsed.followUps.length, 1);
    assert.equal(parsed.followUps[0].question, '接下来你想先优化哪一块？');
    assert.equal(parsed.followUps[0].options.length, 6);
    assert.ok(!parsed.cleanedContent.includes('veronica-followup'));
    assert.ok(parsed.cleanedContent.includes('structured-doc'));

    const malformed = 'Intro\n```veronica-followup\n{broken\n```';
    const parsedBad = extractFollowUpsFromContent(malformed);
    assert.equal(parsedBad.hadFollowUpFence, true);
    assert.equal(parsedBad.followUps.length, 0);
    assert.equal(parsedBad.cleanedContent, 'Intro');
  });

  it('enforces tiered HITL by default and strict sandbox gating when configured', async () => {
    // Tiered default: routine in-sandbox analysis/file authoring flows without pre-flight modal
    const defaultGated = findGatedToolsInPayload({ enable_sandbox_tools: true }, DEFAULT_HITL_APPROVAL_TOOLS);
    assert.deepEqual(defaultGated, []);

    // High-risk governed modules and human takeover remain gated by default
    assert.deepEqual(
      findGatedToolsForTenantRoute('POST', ['agent', 'sessions', 's', 'computer', 'control'], {}, DEFAULT_HITL_APPROVAL_TOOLS),
      ['sandbox_takeover'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 's', 'computer', 'connections', 'c1', 'mode'],
        { access_mode: 'control' },
        DEFAULT_HITL_APPROVAL_TOOLS,
      ),
      ['sandbox_takeover'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute('POST', ['modules', 'json_policy_eval_module', 'invoke'], {}, DEFAULT_HITL_APPROVAL_TOOLS),
      ['json_policy_eval_module'],
    );

    // Strict enterprise deployment mode via `STUDIO_HITL_APPROVAL_TOOLS=strict` gates all in-sandbox write/exec tools
    const strictGated = findGatedToolsInPayload({ enable_sandbox_tools: true }, resolveHitlApprovalTools('strict'));
    assert.deepEqual(strictGated.sort(), ['present_files', 'sandbox_exec', 'sandbox_python', 'sandbox_str_replace', 'sandbox_write_file']);

    for (const suffix of [['turns'], ['turns', 'stream']]) {
      assert.deepEqual(
        findGatedToolsForTenantRoute(
          'POST',
          ['agent', 'sessions', 's', ...suffix],
          { allowed_tools: ['sandbox_str_replace'] },
          resolveHitlApprovalTools('strict'),
        ),
        ['sandbox_str_replace'],
      );
    }
    const customGated = findGatedToolsInPayload(
      { enable_sandbox_tools: true, enable_planner: true },
      ['sandbox_exec', 'sandbox_write_file', 'update_plan'],
    );
    assert.deepEqual(customGated.sort(), ['sandbox_exec', 'sandbox_write_file', 'update_plan']);

    // Environment HITL overrides are strictly additive and never weaken core defaults.
    const mergedEnvHitl = resolveHitlApprovalTools('custom_write_module, sandbox_exec');
    for (const coreTool of DEFAULT_HITL_APPROVAL_TOOLS) {
      assert.ok(mergedEnvHitl.includes(coreTool));
    }
    assert.ok(mergedEnvHitl.includes('custom_write_module'));

    // Non-streaming tenant BFF routes also enforce HITL symmetrically with stream proxy.
    const effectiveTools = resolveHitlApprovalTools('strict, custom_write_module');
    assert.deepEqual(
      findGatedToolsForTenantRoute('POST', ['modules', 'custom_write_module', 'invoke'], {}, effectiveTools),
      ['custom_write_module'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute('POST', ['modules', 'echo_governed_module', 'invoke'], {}, effectiveTools),
      [],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 'sess-1', 'turns'],
        { allowed_tools: ['custom_write_module'] },
        effectiveTools,
      ),
      ['custom_write_module'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 'sess-1', 'turns', 'stream'],
        { allowed_tools: ['custom_write_module'] },
        effectiveTools,
      ),
      ['custom_write_module'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'tool-turns'],
        { allowed_tools: ['custom_write_module'] },
        effectiveTools,
      ),
      ['custom_write_module'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 'sess-1', 'sandbox', 'exec'],
        { command: 'ls' },
        effectiveTools,
      ),
      ['sandbox_exec'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 'sess-1', 'sandbox', 'files'],
        { path: '/mnt/user-data/workspace/a.txt', content_base64: '' },
        effectiveTools,
      ),
      ['sandbox_write_file'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['mcp'],
        { jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'custom_write_module', arguments: {} } },
        effectiveTools,
      ),
      ['custom_write_module'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['mcp'],
        [
          { jsonrpc: '2.0', id: 1, method: 'tools/list', params: {} },
          { jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'workspace_search_module', arguments: {} } },
        ],
        effectiveTools,
      ),
      ['workspace_search_module'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['mcp'],
        { jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'echo_governed_module', arguments: {} } },
        effectiveTools,
      ),
      [],
    );

    assert.ok(Array.isArray(EXTENSION_HITL_APPROVAL_TOOLS));
    // Only upstream CI asserts empty extension stubs; downstream forks may use JSX/path aliases
    // in `apps/web/extensions/index.ts` and populate plugins, pages, branding, and HITL tools.
    if (process.env.VERONICA_ASSERT_EMPTY_EXTENSION_STUBS === '1') {
      const { studioExtension } = await import('../extensions/index.ts');
      assert.deepEqual(studioExtension, {
        includeStarterTemplates: true,
        plugins: [],
        pages: [],
      });
      assert.deepEqual(EXTENSION_HITL_APPROVAL_TOOLS, []);
    }
  });

  it('composes downstream StudioExtension cleanly, preserves HITL defaults, and gates /ext/<slug> pages fail-closed', () => {
    assert.throws(
      () => defineStudioExtension(null as unknown as Parameters<typeof defineStudioExtension>[0]),
      /studio-extension-invalid-object/,
    );

    const customPlugin: StudioPlugin = {
      id: 'plugin.acme-ops',
      name: 'Acme Ops',
      skills: [
        {
          id: 'skill.acme.triage',
          name: { en: 'Incident Triage', 'zh-CN': '故障分诊' },
          description: { en: 'Structured triage workflow', 'zh-CN': '结构化故障分诊流程' },
          category: 'engineering',
          slashCommand: '/triage',
          intentKeywords: ['triage', 'incident'],
        },
      ],
    };

    const composed = applyStudioExtension(
      {
        branding: BASE_BRANDING,
        navigation: [{ id: 'workspace', href: '/workspace', label: 'Workspace' }],
        corePlugins: [],
        starterPlugin: TEST_PLUGINS[0],
        hitlApprovalTools: resolveHitlApprovalTools(),
      },
      defineStudioExtension({
        branding: { productName: 'Acme Governed Studio', accentColor: '#2563eb' },
        includeStarterTemplates: false,
        plugins: [customPlugin],
        pages: [
          {
            slug: 'ops-board',
            title: { en: 'Ops Board', 'zh-CN': '运维看板' },
            description: { en: 'Tenant operational metrics', 'zh-CN': '租户运维指标' },
            permission: 'agent:grant:read',
            showInNav: true,
            render: () => null,
          },
        ],
        i18nOverrides: {
          en: { 'shell.subtitle': 'Acme Harness' },
          'zh-CN': { 'shell.subtitle': 'Acme 业务工作台' },
        },
      }),
    );

    assert.equal(composed.branding.productName, 'Acme Governed Studio');
    assert.equal(composed.branding.logoText, 'TS');
    assert.deepEqual(
      composed.skills.map((s) => s.slashCommand),
      ['/triage'],
    );
    for (const coreTool of DEFAULT_HITL_APPROVAL_TOOLS) {
      assert.ok(composed.hitlApprovalTools.includes(coreTool));
    }

    assert.equal(composed.extensionPages.length, 1);
    assert.equal(composed.extensionPages[0].slug, 'ops-board');
    const extNav = composed.navigation.find((n) => n.id === 'ext-ops-board');
    assert.ok(extNav);
    assert.equal(extNav.href, '/ext/ops-board');
    assert.equal(extNav.permission, 'agent:grant:read');
    assert.equal(resolveLocalizedText(extNav.localizedLabel, 'zh-CN'), '运维看板');

    assert.equal(translate('en', 'shell.subtitle', undefined, composed.i18nOverrides), 'Acme Harness');
    assert.equal(translate('zh-CN', 'shell.subtitle', undefined, composed.i18nOverrides), 'Acme 业务工作台');

    assert.throws(
      () =>
        applyStudioExtension(
          {
            branding: BASE_BRANDING,
            navigation: [],
            corePlugins: [],
            hitlApprovalTools: DEFAULT_HITL_APPROVAL_TOOLS,
          },
          defineStudioExtension({
            pages: [{ slug: '../escape', title: 'Bad', permission: 'agent:grant:read', render: () => null }],
          }),
        ),
      /studio-extension-page-invalid-slug/,
    );

    assert.throws(
      () =>
        applyStudioExtension(
          {
            branding: BASE_BRANDING,
            navigation: [],
            corePlugins: [],
            hitlApprovalTools: DEFAULT_HITL_APPROVAL_TOOLS,
          },
          defineStudioExtension({
            pages: [{ slug: 'no-perm', title: 'No Perm', permission: '', render: () => null }],
          }),
        ),
      /studio-extension-page-requires-permission:no-perm/,
    );

    assert.throws(
      () =>
        applyStudioExtension(
          {
            branding: BASE_BRANDING,
            navigation: [],
            corePlugins: [],
            hitlApprovalTools: DEFAULT_HITL_APPROVAL_TOOLS,
          },
          defineStudioExtension({
            pages: [
              { slug: 'dup-page', title: 'A', permission: 'agent:grant:read', render: () => null },
              { slug: 'dup-page', title: 'B', permission: 'agent:grant:read', render: () => null },
            ],
          }),
        ),
      /studio-extension-page-duplicate-slug:dup-page/,
    );
  });
});

it('planner-only approvals include delegation and clarification', () => {
  const tools = ['spawn_subagent','ask_clarification'];
  assert.deepEqual(findGatedToolsInPayload({enable_planner: true}, tools).sort(), tools.sort());
});
