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
import { WeChatArticleStudio } from './WeChatArticleStudio';

const WECHAT_STREAM_LANG_SET = new Set<string>([WECHAT_ARTICLE_LANGUAGE]);

const WECHAT_OUTPUT_HINT = [
  '创作微信公众号互动推文时，先用 1-2 句简短中文说明构思，然后输出一个 ```wechat-article 围栏的 JSONL 增量操作流（每行一个合法 JSON 对象，禁止输出裸 HTML/CSS/SVG/JS），最后用 1 句引导后续修改。',
  'JSONL 行协议（严格遵守）：',
  '1) 首行：{"op":"begin","schema":1,"articleId":"art_1","baseRevision":0,"theme":"editorial-indigo|minimal-paper|tech-obsidian|warm-magazine"}（多轮局部修改时保持原 articleId 与当前 revision，仅用 replace/insert/remove/move 修改目标块）',
  '2) 元信息：{"op":"meta","title":"<=32字标题","author":"<=16字作者","digest":"<=120字摘要","issueLabel":"Vol.01"}',
  '3) 模块行（每行一个 {"op":"insert","id":"blk_唯一英文ID","type":...}）：',
  '   - hero: {"op":"insert","id":"blk_hero","type":"hero","kicker":"栏目","headline":"主标题","subtitle":"副标题","badge":"专题"}',
  '   - heading: {"op":"insert","id":"blk_h1","type":"heading","level":1,"number":"01","text":"章节标题","subtitle":"可选副标"}',
  '   - paragraph: {"op":"insert","id":"blk_p1","type":"paragraph","text":"正文段落","lead":true}',
  '   - callout: {"op":"insert","id":"blk_c1","type":"callout","tone":"insight|tip|warning|quote","title":"金句/要点","body":"内容"}',
  '   - stat_grid: {"op":"insert","id":"blk_s1","type":"stat_grid","items":[{"value":"2.4x","label":"完读率","note":"说明"}]}',
  '   - svg_chart: {"op":"insert","id":"blk_ch1","type":"svg_chart","title":"数据对比","kind":"bar","items":[{"label":"项A","value":86,"max":100,"unit":"%","highlight":true}]}',
  '   - flip_card: {"op":"insert","id":"blk_f1","type":"flip_card","frontBadge":"点击翻卡","frontTitle":"悬念提问","frontHint":"轻触揭晓 →","backBadge":"揭晓","backTitle":"核心结论","backBody":"详细解读"}',
  '   - expand_drawer: {"op":"insert","id":"blk_e1","type":"expand_drawer","prompt":"点击展开深度拆解","hint":"轻触展开 ↓","expandedTitle":"展开标题","expandedBody":"完整解析"}',
  '   - quiz_card: {"op":"insert","id":"blk_q1","type":"quiz_card","question":"互动选择题","options":[{"label":"选项A","feedback":"反馈","isCorrect":true},{"label":"选项B","feedback":"反馈"}],"explanation":"总解析"}',
  '   - swipe_deck: {"op":"insert","id":"blk_d1","type":"swipe_deck","hint":"← 左右滑动查看卡片 →","cards":[{"tag":"01","title":"卡片标题","body":"卡片内容","footer":"底部备注"}]}',
  '   - timeline: {"op":"insert","id":"blk_t1","type":"timeline","title":"演进脉络","items":[{"time":"Phase 1","title":"节点","detail":"说明"}]}',
  '   - divider / cta: {"op":"insert","id":"blk_div","type":"divider","label":"END"} / {"op":"insert","id":"blk_cta","type":"cta","headline":"结尾互动","body":"引导评论或转发","actionLabel":"点个在看"}',
  '4) 末行：{"op":"commit","expectedBlocks":模块总数}。禁止在 JSON 内写 HTML 标签或 \\uXXXX 转义。可附带 ```veronica-followup JSON 块提供精修建议。',
].join('\n');

const wechatSkill: WorkspaceSkill = {
  id: 'skill.wechat.article',
  name: { en: 'WeChat Interactive Article', 'zh-CN': '公众号互动推文创作' },
  description: {
    en: 'Compose high-craft, WeChat-compliant interactive articles with live block-by-block sidebar preview, Dark Mode check, and lossless clipboard copy.',
    'zh-CN': '按微信公众平台规范实时创作高颜值互动推文（翻卡、抽屉、问答、横滑卡片、矢量图表），侧边栏逐块同步预览与一键复制。',
  },
  category: 'document',
  slashCommand: '/wechat',
  intentKeywords: ['wechat', '公众号', '推文', '微信文章', 'svg互动', '排版', '图文'],
  routingHint: { taskTag: 'fast_triage', preferAutoRoute: true },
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
  name: 'WeChat Interactive Article Studio',
  description:
    'WeChat Official Account compliant interactive article composer with live block-by-block sidebar preview, Dark Mode check, and lossless static export.',
  structuredStreamLanguages: [WECHAT_ARTICLE_LANGUAGE],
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
