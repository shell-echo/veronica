import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  buildSkillTurnPrompt,
  defineStudioConfig,
  detectIntentSkills,
  matchSkillBySlashCommand,
  resolveArtifactRenderer,
  resolveLocalizedText,
  type StudioPlugin,
} from '../plugins/registry.ts';
import { extractFollowUpsFromContent } from '../lib/workspace/followups.ts';
import { DEFAULT_HITL_APPROVAL_TOOLS, findGatedToolsInPayload } from '../studio.policy.ts';

const BASE_BRANDING = {
  productName: 'Test Studio',
  tagline: 'Test',
  logoText: 'TS',
  accentColor: '#111111',
  accentMuted: '#333333',
};

const TEST_PLUGINS: StudioPlugin[] = [
  {
    id: 'plugin.content-creator',
    name: 'Content Creator',
    skills: [
      {
        id: 'skill.content.xhs',
        name: { en: 'Xiaohongshu Post Studio', 'zh-CN': '小红书爆款图文' },
        description: { en: 'Carousel post studio', 'zh-CN': '小红书图文创作' },
        category: 'content',
        slashCommand: '/xhs',
        intentKeywords: ['小红书', 'xhs', '种草', '爆款图文'],
        routingHint: { taskTag: 'creative_writing', preferAutoRoute: true },
        requiredSandboxCapabilities: ['coding'],
        intakeQuestions: [
          {
            id: 'tone',
            label: { en: 'Tone', 'zh-CN': '风格基调' },
            options: [{ value: 'dry_goods', label: { en: 'Practical', 'zh-CN': '干货' } }],
          },
          {
            id: 'slides',
            label: { en: 'Slides', 'zh-CN': '图文页数' },
            options: [{ value: '6', label: '6' }],
          },
        ],
        outputHint: 'Output a fenced ```xhs-post JSON block.',
      },
      {
        id: 'skill.content.wechat',
        name: { en: 'WeChat Long-Form', 'zh-CN': '公众号深度长文' },
        description: { en: 'Editorial long-form', 'zh-CN': '微信公众号长文' },
        category: 'content',
        slashCommand: '/wechat',
        intentKeywords: ['公众号', 'wechat', '深度长文'],
        requiredSandboxCapabilities: ['coding'],
      },
    ],
    artifactRenderers: [
      {
        id: 'renderer.xhs-post',
        languages: ['xhs-post'],
        validate: (artifact) => {
          const parsed = JSON.parse(artifact.content) as Record<string, unknown>;
          return typeof parsed.title === 'string' && Array.isArray(parsed.slides);
        },
        render: () => null,
      },
    ],
  },
  {
    id: 'plugin.media-courseware',
    name: 'Media & Courseware',
    skills: [
      {
        id: 'skill.edu.courseware',
        name: { en: 'Courseware Studio', 'zh-CN': '交互式课件工坊' },
        description: { en: 'Interactive slides', 'zh-CN': '交互课件设计' },
        category: 'education',
        slashCommand: '/courseware',
        intentKeywords: ['课件', 'courseware', '教案'],
        requiredSandboxCapabilities: ['coding'],
      },
      {
        id: 'skill.video.drama',
        name: { en: 'Short-Drama Storyboard', 'zh-CN': '短剧分镜脚本' },
        description: { en: 'Shot-by-shot script', 'zh-CN': '短剧分镜与视频编辑' },
        category: 'video',
        slashCommand: '/drama',
        intentKeywords: ['短剧', '分镜', 'drama', 'storyboard'],
        requiredSandboxCapabilities: ['coding', 'desktop'],
      },
    ],
    artifactRenderers: [
      {
        id: 'renderer.drama-storyboard',
        languages: ['drama-storyboard'],
        validate: (artifact) => {
          const parsed = JSON.parse(artifact.content) as Record<string, unknown>;
          return typeof parsed.title === 'string' && Array.isArray(parsed.shots);
        },
        render: () => null,
      },
    ],
  },
];

describe('StudioPlugin v2 Registry, Intent Detection & Follow-Up Parser', () => {
  const cfg = defineStudioConfig({
    branding: BASE_BRANDING,
    navigation: [],
    plugins: TEST_PLUGINS,
  });

  it('rejects duplicate slash commands, invalid slash syntax, and unpermissioned panels (fail-closed)', () => {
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
    const slashHit = matchSkillBySlashCommand(cfg, '/xhs 写一篇多租户安全测评');
    assert.ok(slashHit);
    assert.equal(slashHit.skill.id, 'skill.content.xhs');
    assert.equal(slashHit.remainder, '写一篇多租户安全测评');

    const xhsIntent = detectIntentSkills(cfg, '帮我写一篇小红书种草图文笔记');
    assert.equal(xhsIntent[0]?.id, 'skill.content.xhs');

    const dramaIntent = detectIntentSkills(cfg, '做一个 60 秒悬疑短剧分镜脚本');
    assert.equal(dramaIntent[0]?.id, 'skill.video.drama');

    const courseIntent = detectIntentSkills(cfg, 'Prepare an interactive courseware deck for physics');
    assert.equal(courseIntent[0]?.id, 'skill.edu.courseware');

    const wechatIntent = detectIntentSkills(cfg, '写一篇公众号深度长文剖析架构演进');
    assert.equal(wechatIntent[0]?.id, 'skill.content.wechat');
  });

  it('builds structured skill turn prompts with localized intake parameters', () => {
    const xhs = cfg.skills.find((s) => s.id === 'skill.content.xhs');
    assert.ok(xhs);
    const promptZh = buildSkillTurnPrompt(
      xhs,
      'Veronica 安全沙箱测评',
      { tone: ['dry_goods'], slides: ['6'] },
      'zh-CN',
    );
    assert.ok(promptZh.includes('[Skill: 小红书爆款图文 (/xhs)]'));
    assert.ok(promptZh.includes('已确认需求参数：'));
    assert.ok(promptZh.includes('dry_goods'));
    assert.ok(promptZh.includes('xhs-post'));
    assert.ok(promptZh.includes('Veronica 安全沙箱测评'));

    assert.equal(resolveLocalizedText(xhs.name, 'en'), 'Xiaohongshu Post Studio');
  });

  it('resolves domain artifact renderers and rejects malformed JSON payloads fail-closed', () => {
    const xhsRenderer = resolveArtifactRenderer(cfg, {
      id: 'a1',
      title: 'xhs',
      language: 'xhs-post',
      content: JSON.stringify({
        title: 'AI Agent 落地必看',
        slides: [{ heading: '痛点', body: '传统 Agent 缺少沙箱' }],
      }),
    });
    assert.equal(xhsRenderer?.id, 'renderer.xhs-post');

    const invalidXhs = resolveArtifactRenderer(cfg, {
      id: 'a2',
      title: 'bad',
      language: 'xhs-post',
      content: '{not-valid-json',
    });
    assert.equal(invalidXhs, null);

    const dramaRenderer = resolveArtifactRenderer(cfg, {
      id: 'a5',
      title: 'dr',
      language: 'drama-storyboard',
      content: JSON.stringify({
        title: '第 1 集',
        shots: [{ shotNo: 1, durationSec: 3, visual: 'Close-up' }],
      }),
    });
    assert.equal(dramaRenderer?.id, 'renderer.drama-storyboard');
  });

  it('extracts veronica-followup blocks safely, caps options at 6, and handles malformed JSON fail-safe', () => {
    const raw = [
      'Here is your draft.',
      '```veronica-followup',
      JSON.stringify({
        question: '接下来你想先优化哪一块？',
        options: ['1', '2', '3', '4', '5', '6', '7-overflow'],
      }),
      '```',
      '```xhs-post',
      JSON.stringify({ title: 'Demo', slides: [{ heading: 'H1', body: 'B1' }] }),
      '```',
    ].join('\n');

    const parsed = extractFollowUpsFromContent(raw);
    assert.equal(parsed.followUps.length, 1);
    assert.equal(parsed.followUps[0].question, '接下来你想先优化哪一块？');
    assert.equal(parsed.followUps[0].options.length, 6);
    assert.ok(!parsed.cleanedContent.includes('veronica-followup'));
    assert.ok(parsed.cleanedContent.includes('xhs-post'));

    const malformed = 'Intro\n```veronica-followup\n{broken\n```';
    const parsedBad = extractFollowUpsFromContent(malformed);
    assert.equal(parsedBad.followUps.length, 0);
    assert.equal(parsedBad.cleanedContent, malformed);
  });

  it('detects server-side HITL gated tools by default when enable_sandbox_tools or enable_planner is set', () => {
    const defaultGated = findGatedToolsInPayload({ enable_sandbox_tools: true }, DEFAULT_HITL_APPROVAL_TOOLS);
    assert.deepEqual(defaultGated.sort(), ['sandbox_exec', 'sandbox_python', 'sandbox_write_file']);

    const customGated = findGatedToolsInPayload(
      { enable_sandbox_tools: true, enable_planner: true },
      ['sandbox_exec', 'sandbox_write_file', 'update_plan'],
    );
    assert.deepEqual(customGated.sort(), ['sandbox_exec', 'sandbox_write_file', 'update_plan']);
  });
});
