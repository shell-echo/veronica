import React from 'react';
import type {
  ArtifactRenderer,
  StudioPlugin,
  WorkspaceInspectorPanel,
  WorkspaceSkill,
} from '../registry';
import { parseStructuredStreamText } from '@/lib/workspace/structuredStream';
import { toLiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import { WECHAT_ARTICLE_LANGUAGE } from './articleSchema';
import { evaluateWeChatDelivery } from './reducer';
import { WECHAT_OUTPUT_HINT, WECHAT_SKILL_ROUTING_HINT } from './skillConfig';
import { WeChatArticleStudio } from './WeChatArticleStudio';

const WECHAT_STREAM_LANG_SET = new Set<string>([WECHAT_ARTICLE_LANGUAGE]);

export { WECHAT_OUTPUT_HINT, WECHAT_SKILL_ROUTING_HINT, evaluateWeChatDelivery };

const wechatSkill: WorkspaceSkill = {
  id: 'skill.wechat.article',
  name: { en: 'WeChat Interactive Article', 'zh-CN': '公众号互动推文创作' },
  description: {
    en: 'Compose high-craft, WeChat-compliant interactive articles with live block-by-block sidebar preview, Dark Mode check, and lossless clipboard copy.',
    'zh-CN': '按微信公众平台规范实时创作高颜值互动推文（翻卡、抽屉、问答、横滑卡片、矢量图表），侧边栏逐块同步预览与一键复制。',
  },
  category: 'document',
  slashCommand: '/wechat',
  intentKeywords: [
    'wechat',
    '公众号',
    '微信公众号',
    '公众号推文',
    '公众号文章',
    '微信推文',
    '微信文章',
    '微信图文',
    '微信排版',
    'svg互动',
  ],
  routingHint: WECHAT_SKILL_ROUTING_HINT,
  starterPrompts: [
    {
      en: 'Create an interactive WeChat article introducing AI Agent governance with a flip card, a horizontal swipe deck, and a 2-option quiz.',
      'zh-CN': '创作一篇《为什么企业级 AI Agent 需要安全护栏》的公众号互动推文，包含动效头图、翻卡揭秘、横滑案例卡片和一道互动小测。',
    },
    {
      en: 'Write a magazine-style product launch WeChat article with key metrics, an SVG bar chart, and an expandable technical deep-dive drawer.',
      'zh-CN': '写一篇杂志风产品发布公众号推文，带核心指标卡、矢量对比柱状图和可点击展开的技术彩蛋抽屉。',
    },
  ],
  intakeQuestions: [
    {
      id: 'theme',
      label: { en: 'Visual Theme', 'zh-CN': '视觉主题' },
      options: [
        { value: 'editorial-indigo', label: { en: 'Editorial Indigo', 'zh-CN': '编辑部靛蓝' } },
        { value: 'tech-obsidian', label: { en: 'Tech Emerald', 'zh-CN': '科技极客' } },
        { value: 'warm-magazine', label: { en: 'Warm Magazine', 'zh-CN': '人文暖刊' } },
        { value: 'minimal-paper', label: { en: 'Minimal Paper', 'zh-CN': '极简白纸' } },
      ],
    },
    {
      id: 'interactions',
      label: { en: 'Interactive Blocks', 'zh-CN': '期望互动组件' },
      multiSelect: true,
      options: [
        { value: 'flip_card', label: { en: 'Flip / Reveal Card', 'zh-CN': '点击翻卡揭秘' } },
        { value: 'swipe_deck', label: { en: 'Horizontal Swipe Deck', 'zh-CN': '左右横滑卡片墙' } },
        { value: 'expand_drawer', label: { en: 'Click-to-Expand Drawer', 'zh-CN': '点击展开详情' } },
        { value: 'quiz_card', label: { en: 'Interactive Quiz', 'zh-CN': '趣味互动问答' } },
        { value: 'svg_chart', label: { en: 'Vector Data Chart', 'zh-CN': '矢量数据图表' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Upgrade the opening hook and add a flip-card reveal', 'zh-CN': '优化开篇钩子，并增加一张点击翻卡揭秘' },
    { en: 'Switch theme to Warm Magazine and tighten copy', 'zh-CN': '切换为「人文暖刊」风格并精炼段落节奏' },
    { en: 'Add a 3-card horizontal swipe deck summarizing key takeaways', 'zh-CN': '补充一组 3 张卡片的左右横滑总结墙' },
  ],
  outputHint: WECHAT_OUTPUT_HINT,
};

const wechatInspectorPanel: WorkspaceInspectorPanel = {
  id: 'wechat.live-studio',
  label: { en: 'WeChat Studio', 'zh-CN': '公众号画布' },
  permission: 'agent:grant:read',
  placement: 'primary',
  keepAlive: true,
  subscribedArtifactLanguages: [WECHAT_ARTICLE_LANGUAGE],
  match(ctx) {
    if (ctx.activeLiveArtifactLanguages?.includes(WECHAT_ARTICLE_LANGUAGE)) return 95;
    if (ctx.artifactMediaTypes.includes(WECHAT_ARTICLE_LANGUAGE)) return 85;
    return 0;
  },
  render({ locale, liveArtifacts = [], host }) {
    return <WeChatArticleStudio snapshots={liveArtifacts} locale={locale} host={host} />;
  },
};

const wechatArtifactRenderer: ArtifactRenderer = {
  id: 'wechat.article-renderer',
  languages: [WECHAT_ARTICLE_LANGUAGE],
  label: { en: 'WeChat Interactive Preview', 'zh-CN': '公众号互动预览' },
  validate(artifact) {
    return artifact.language === WECHAT_ARTICLE_LANGUAGE && artifact.content.trim().length > 0;
  },
  render({ artifact, locale, liveSnapshot, host }) {
    if (liveSnapshot && liveSnapshot.language === WECHAT_ARTICLE_LANGUAGE) {
      return <WeChatArticleStudio snapshots={[liveSnapshot]} locale={locale} host={host} />;
    }
    const fenced = `\`\`\`${WECHAT_ARTICLE_LANGUAGE}\n${artifact.content}${artifact.isStreaming ? '' : '\n```'}`;
    const parsed = parseStructuredStreamText(fenced, WECHAT_STREAM_LANG_SET, {
      isStreaming: Boolean(artifact.isStreaming),
      idPrefix: artifact.id,
    });
    const snapshots = parsed.map((item) =>
      toLiveArtifactSnapshot(item, {
        source: artifact.isStreaming ? 'live_stream' : 'history',
        runId: null,
        branchLeafId: '__snippet__',
      }),
    );
    return <WeChatArticleStudio snapshots={snapshots} locale={locale} host={host} />;
  },
};

export const wechatArticlePlugin: StudioPlugin = {
  id: 'plugin.wechat-article',
  name: { en: 'WeChat Interactive Article Studio', 'zh-CN': '公众号互动推文工作台' },
  description: {
    en: 'WeChat Official Account compliant interactive article composer with live block-by-block sidebar preview, Dark Mode check, and lossless static export.',
    'zh-CN': '面向微信公众号规范的互动推文创作工作台，支持逐块实时侧栏预览、深色模式检查与无损静态导出。',
  },
  structuredStreamLanguages: [WECHAT_ARTICLE_LANGUAGE],
  evaluateDelivery: evaluateWeChatDelivery,
  summarizeStructuredArtifact(artifact, locale) {
    if (artifact.language !== WECHAT_ARTICLE_LANGUAGE) return null;
    const zh = locale === 'zh-CN';
    const metaRecord = artifact.records.find((r) => r.op === 'meta');
    const title =
      typeof metaRecord?.title === 'string' && metaRecord.title.trim()
        ? metaRecord.title.trim()
        : zh
          ? '公众号互动推文'
          : 'WeChat Interactive Article';
    const blockCount = artifact.records.filter(
      (r) => r.op === 'insert' || r.op === 'replace',
    ).length;
    return {
      title,
      itemCount: blockCount,
      itemLabel: zh ? '个内容模块' : 'block(s)',
    };
  },
  skills: [wechatSkill],
  artifactRenderers: [wechatArtifactRenderer],
  workspacePanels: [wechatInspectorPanel],
};
