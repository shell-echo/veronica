import React from 'react';
import type {
  ArtifactRenderer,
  StudioPlugin,
  WorkspaceInspectorPanel,
  WorkspaceSkill,
} from '../registry';
import { toLiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import { parseStructuredStreamText } from '@/lib/workspace/structuredStream';
import { XIAOHONGSHU_NOTE_LANGUAGE } from './noteSchema';
import { evaluateXiaohongshuDelivery } from './reducer';
import { XiaohongshuNoteStudio } from './XiaohongshuNoteStudio';

const XIAOHONGSHU_STREAM_LANG_SET = new Set<string>([XIAOHONGSHU_NOTE_LANGUAGE]);

export { evaluateXiaohongshuDelivery };

export const XIAOHONGSHU_OUTPUT_HINT = [
  '创作小红书互动图文笔记时，先用 1-2 句简短中文说明选题与视觉节奏，然后输出一个 ```xiaohongshu-note 围栏的 JSONL 增量操作流（每行一个合法 JSON 对象，严禁输出任何裸 HTML/CSS/SVG/<script> 或内联事件），最后用 1 句引导后续微调。',
  '小红书平台硬性规范：标题 <= 20 字，正文文案 <= 1000 字，3:4 竖版轮播卡片 4–8 张（上限 18 张），话题标签 4–8 个（上限 10 个，不含空格与 # 前缀）。',
  'JSONL 行协议（严格遵守）：',
  '1) 首行：{"op":"begin","schema":1,"noteId":"xhs_1","baseRevision":0,"theme":"cream-editorial|red-magazine|minimal-clean|dark-aesthetic"}（多轮局部修改时保持原 noteId 与当前 revision，仅用 replace/insert/remove/move 修改目标卡片）',
  '2) 元信息：{"op":"meta","title":"<=20字吸睛标题","body":"带合理换行与emoji的小红书正文文案(<=1000字)","hashtags":["话题1","话题2","话题3","话题4"],"author":"作者昵称","location":"上海","publishDate":"2026-12-30"}',
  '3) 3:4 竖版卡片行（每行一个 {"op":"insert","id":"card_唯一英文ID","type":...}）：',
  '   - cover_poster（第1张封面）: {"op":"insert","id":"card_1","type":"cover_poster","badge":"必看干货","kicker":"EDITORIAL GUIDE","headline":"核心主标题","subtitle":"一句副标题钩子","highlights":["亮点一","亮点二","亮点三"]}',
  '   - list_card: {"op":"insert","id":"card_2","type":"list_card","badge":"核心清单","title":"卡片标题","subtitle":"可选副标","items":[{"index":"01","heading":"要点标题","detail":"简明解读","tag":"推荐"}]}',
  '   - comparison_card: {"op":"insert","id":"card_3","type":"comparison_card","badge":"避坑对比","title":"对比标题","leftTitle":"踩坑做法","leftItems":["痛点1","痛点2"],"rightTitle":"推荐做法","rightItems":["方案1","方案2"],"verdict":"一句话结论"}',
  '   - quote_card: {"op":"insert","id":"card_4","type":"quote_card","badge":"核心金句","quote":"高传播度金句正文","author":"作者或来源","takeaway":"行动建议"}',
  '   - steps_card: {"op":"insert","id":"card_5","type":"steps_card","badge":"实操步骤","title":"3步落地法","steps":[{"step":"STEP 1","title":"第一步","detail":"操作说明"},{"step":"STEP 2","title":"第二步","detail":"操作说明"}]}',
  '   - stat_card: {"op":"insert","id":"card_6","type":"stat_card","badge":"关键数据","title":"效果复盘","stats":[{"value":"3.2x","label":"收藏率提升","note":"实测数据","highlight":true},{"value":"15min","label":"平均成稿","note":"端到端耗时"}],"takeaway":"核心结论"}',
  '   - checklist_card: {"op":"insert","id":"card_7","type":"checklist_card","badge":"发布前自查","title":"收藏核对清单","items":[{"text":"标题控制在20字内","checked":true,"note":"直击痛点"},{"text":"封面留白充足","checked":true}],"tip":"建议先收藏再按步骤打卡"}',
  '4) 末行：直接输出 {"op":"commit"} 并正确闭合 ``` 围栏（默认省略 expectedBlocks 以免手工计数偏差导致提交失败；仅在 100% 确认实际卡片总数无误时才可选附带 expectedBlocks）。严禁在 JSON 字符串中写入 HTML 标签、脚本或 \\uXXXX 转义。可附带 ```veronica-followup 严格合法 JSON 块提供精修建议（字符串内避免未转义双引号）。',
  '5) 断点续写与多轮局部修改：若处于同一未闭合围栏的无缝续写（不新开 ```xiaohongshu-note 围栏、不重发 begin），不要重复已输出卡片，直接继续 insert 剩余卡片并以 {"op":"commit"} 及闭合 ``` 结束；若针对未提交草稿新开 ```xiaohongshu-note 围栏（含 baseRevision:0），必须完整重放 meta 与此前已生成的所有合法卡片再补齐剩余卡片，严禁遗漏前序卡片；若在已提交版本上局部修改，保持原 noteId 与当前 revision 作为 baseRevision，仅对目标卡片使用 replace/insert/remove/move。',
].join('\n');

const xiaohongshuSkill: WorkspaceSkill = {
  id: 'skill.xiaohongshu.note',
  name: { en: 'Xiaohongshu Interactive Note', 'zh-CN': '小红书互动图文笔记' },
  description: {
    en: 'Compose Xiaohongshu-compliant 3:4 carousel slide cards, punchy captions, and hashtags with real-time Mobile App & PC Web preview, 1080×1440 PNG/ZIP export, and local QR handoff.',
    'zh-CN': '按小红书规范实时创作 3:4 竖版轮播卡片、吸睛标题（<=20字）、正文与话题标签，支持手机/PC双端真实预览、1080×1440 高清 PNG 与 ZIP 一键导出及手机扫码交接。',
  },
  category: 'document',
  slashCommand: '/xhs',
  intentKeywords: [
    '小红书',
    '小红书笔记',
    '小红书图文',
    '小红书推文',
    '红书',
    '种草笔记',
    '图文笔记',
    'xhs',
    'xiaohongshu',
  ],
  routingHint: { preferAutoRoute: false },
  starterPrompts: [
    {
      en: 'Create a 6-card Xiaohongshu carousel note on building a morning deep-work routine with a cover poster, comparison card, steps card, and checklist.',
      'zh-CN': '创作一篇 6 张卡片的小红书干货图文笔记《打工人高效深度工作法》，包含封面海报、踩坑vs推荐对比卡、实操步骤卡、核心金句卡与发布自查清单。',
    },
    {
      en: 'Draft a minimal-clean Xiaohongshu product review & buying guide with key stats, pros/cons comparison, and a 5-item checklist.',
      'zh-CN': '写一篇极简清冷风的咖啡机避坑种草小红书图文笔记，带关键数据卡、新手对比卡、清单卡和 6 个精准话题标签。',
    },
  ],
  intakeQuestions: [
    {
      id: 'theme',
      label: { en: 'Editorial Card Theme', 'zh-CN': '卡片视觉风格' },
      options: [
        { value: 'cream-editorial', label: { en: 'Cream Editorial', 'zh-CN': '奶油杂志' } },
        { value: 'red-magazine', label: { en: 'Red Magazine', 'zh-CN': '小红书红刊' } },
        { value: 'minimal-clean', label: { en: 'Minimal Clean', 'zh-CN': '极简清冷' } },
        { value: 'dark-aesthetic', label: { en: 'Dark Aesthetic', 'zh-CN': '暗调氛围' } },
      ],
    },
    {
      id: 'cards',
      label: { en: 'Preferred Slide Cards', 'zh-CN': '期望卡片结构' },
      multiSelect: true,
      options: [
        { value: 'cover_poster', label: { en: 'Cover Poster', 'zh-CN': '吸睛封面海报' } },
        { value: 'list_card', label: { en: 'List Card', 'zh-CN': '干货要点清单' } },
        { value: 'comparison_card', label: { en: 'Comparison Card', 'zh-CN': '避坑对比卡' } },
        { value: 'steps_card', label: { en: 'Steps Card', 'zh-CN': '实操步骤卡' } },
        { value: 'stat_card', label: { en: 'Stat Card', 'zh-CN': '核心数据卡' } },
        { value: 'quote_card', label: { en: 'Quote Card', 'zh-CN': '金句传播卡' } },
        { value: 'checklist_card', label: { en: 'Checklist Card', 'zh-CN': '收藏核对清单' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Punch up the cover headline and tighten title under 16 chars', 'zh-CN': '升级封面大字钩子，把标题压缩到 16 字以内更吸睛' },
    { en: 'Switch visual theme to Red Magazine and add a comparison slide', 'zh-CN': '切换为「小红书红刊」风格并补充一张避坑对比卡' },
    { en: 'Add a final save-worthy checklist card and refine hashtags', 'zh-CN': '末尾增加一张可收藏核对清单卡片并优化话题标签' },
  ],
  outputHint: XIAOHONGSHU_OUTPUT_HINT,
};

const xiaohongshuInspectorPanel: WorkspaceInspectorPanel = {
  id: 'xiaohongshu.live-studio',
  label: { en: 'Xiaohongshu Studio', 'zh-CN': '小红书画布' },
  permission: 'agent:grant:read',
  placement: 'primary',
  keepAlive: true,
  subscribedArtifactLanguages: [XIAOHONGSHU_NOTE_LANGUAGE],
  match(ctx) {
    if (ctx.activeLiveArtifactLanguages?.includes(XIAOHONGSHU_NOTE_LANGUAGE)) return 95;
    if (ctx.artifactMediaTypes.includes(XIAOHONGSHU_NOTE_LANGUAGE)) return 85;
    return 0;
  },
  render({ locale, liveArtifacts = [], host }) {
    return <XiaohongshuNoteStudio snapshots={liveArtifacts} locale={locale} host={host} />;
  },
};

const xiaohongshuArtifactRenderer: ArtifactRenderer = {
  id: 'xiaohongshu.note-renderer',
  languages: [XIAOHONGSHU_NOTE_LANGUAGE],
  label: { en: 'Xiaohongshu Note Preview', 'zh-CN': '小红书图文预览' },
  validate(artifact) {
    return artifact.language === XIAOHONGSHU_NOTE_LANGUAGE && artifact.content.trim().length > 0;
  },
  render({ artifact, locale, liveSnapshot, host }) {
    if (liveSnapshot && liveSnapshot.language === XIAOHONGSHU_NOTE_LANGUAGE) {
      return <XiaohongshuNoteStudio snapshots={[liveSnapshot]} locale={locale} host={host} />;
    }
    const fenced = `\`\`\`${XIAOHONGSHU_NOTE_LANGUAGE}\n${artifact.content}${artifact.isStreaming ? '' : '\n```'}`;
    const parsed = parseStructuredStreamText(fenced, XIAOHONGSHU_STREAM_LANG_SET, {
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
    return <XiaohongshuNoteStudio snapshots={snapshots} locale={locale} host={host} />;
  },
};

export const xiaohongshuNotePlugin: StudioPlugin = {
  id: 'plugin.xiaohongshu-note',
  name: { en: 'Xiaohongshu Interactive Note Studio', 'zh-CN': '小红书互动图文工作台' },
  description: {
    en: 'Xiaohongshu-compliant 3:4 carousel slide composer with authentic Mobile App & PC Web live previews, compliance checking, scriptless 1080×1440 PNG/SVG/ZIP export, and local QR handoff.',
    'zh-CN': '面向小红书规范的 3:4 竖版轮播图文创作工作台，支持手机端与 PC 端真实预览、合规核查、1080×1440 高清 PNG / SVG / ZIP 导出与局域网扫码交接。',
  },
  structuredStreamLanguages: [XIAOHONGSHU_NOTE_LANGUAGE],
  evaluateDelivery: evaluateXiaohongshuDelivery,
  summarizeStructuredArtifact(artifact, locale) {
    if (artifact.language !== XIAOHONGSHU_NOTE_LANGUAGE) return null;
    const zh = locale === 'zh-CN';
    const metaRecord = artifact.records.find((r) => r.op === 'meta');
    const title =
      typeof metaRecord?.title === 'string' && metaRecord.title.trim()
        ? metaRecord.title.trim()
        : zh
          ? '小红书互动图文笔记'
          : 'Xiaohongshu Interactive Note';
    const cardCount = artifact.records.filter(
      (r) => r.op === 'insert' || r.op === 'replace',
    ).length;
    return {
      title,
      itemCount: cardCount,
      itemLabel: zh ? '张 3:4 卡片' : 'slide card(s)',
    };
  },
  skills: [xiaohongshuSkill],
  artifactRenderers: [xiaohongshuArtifactRenderer],
  workspacePanels: [xiaohongshuInspectorPanel],
};
