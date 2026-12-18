import React from 'react';
import type { ArtifactRenderer, StudioPlugin, WorkspaceSkill } from './registry';

interface XhsPostPayload {
  title: string;
  slides?: Array<{ heading?: string; bullets?: string[]; visual?: string }>;
  caption?: string;
  hashtags?: string[];
}

interface WechatArticlePayload {
  title: string;
  subtitle?: string;
  lead?: string;
  sections?: Array<{ heading: string; summary?: string; body: string }>;
  cta?: string;
}

function tryParseObject(raw: string): Record<string, unknown> | null {
  try {
    const parsed = JSON.parse(raw.trim()) as unknown;
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
      ? (parsed as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}

function safeStr(v: unknown): string {
  if (typeof v === 'string') return v;
  if (typeof v === 'number' || typeof v === 'boolean') return String(v);
  return '';
}

function safeObjects(v: unknown, limit: number): Array<Record<string, unknown>> {
  if (!Array.isArray(v)) return [];
  return v
    .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object' && !Array.isArray(item))
    .slice(0, limit);
}

const xhsArtifactRenderer: ArtifactRenderer = {
  id: 'content.xhs-post-renderer',
  languages: ['xhs-post'],
  label: { en: 'Xiaohongshu Card', 'zh-CN': '小红书图文预览' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.title === 'string' && obj.title.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const title = safeStr(data.title);
    const caption = safeStr(data.caption);
    const slides = safeObjects(data.slides, 12);
    const hashtags = Array.isArray(data.hashtags)
      ? data.hashtags.map(safeStr).filter(Boolean).slice(0, 12)
      : [];
    return (
      <div className="space-y-3 p-3.5 text-xs">
        <div className="rounded-xl border border-rose-500/25 bg-gradient-to-br from-rose-500/10 via-card to-amber-500/10 p-3.5">
          <div className="mb-1.5 inline-flex items-center gap-1.5 rounded-full bg-rose-500/15 px-2 py-0.5 font-mono text-[10px] font-semibold text-rose-600 dark:text-rose-300">
            {locale === 'zh-CN' ? '小红书图文封面' : 'XHS Cover'}
          </div>
          <h4 className="text-sm font-semibold leading-snug text-foreground">{title}</h4>
        </div>

        {slides.length > 0 && (
          <div className="space-y-2">
            {slides.map((s, idx) => {
              const heading = safeStr(s.heading);
              const visual = safeStr(s.visual);
              const bullets = Array.isArray(s.bullets) ? s.bullets.map(safeStr).filter(Boolean).slice(0, 6) : [];
              return (
                <div key={idx} className="rounded-lg border bg-background p-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-foreground">
                      {idx + 1}/{slides.length} {heading}
                    </span>
                    {visual && (
                      <span className="truncate font-mono text-[10px] text-muted-foreground">{visual}</span>
                    )}
                  </div>
                  {bullets.length > 0 && (
                    <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-[11px] text-muted-foreground">
                      {bullets.map((b, bi) => (
                        <li key={bi}>{b}</li>
                      ))}
                    </ul>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {caption && (
          <div className="whitespace-pre-wrap rounded-lg border bg-muted/40 p-2.5 text-[11px] leading-relaxed text-foreground">
            {caption}
          </div>
        )}

        {hashtags.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {hashtags.map((tag, i) => (
              <span
                key={i}
                className="rounded-md bg-rose-500/10 px-1.5 py-0.5 font-mono text-[10px] text-rose-700 dark:text-rose-300"
              >
                {tag.startsWith('#') ? tag : `#${tag}`}
              </span>
            ))}
          </div>
        )}
      </div>
    );
  },
};

const wechatArtifactRenderer: ArtifactRenderer = {
  id: 'content.wechat-article-renderer',
  languages: ['wechat-article'],
  label: { en: 'WeChat Article', 'zh-CN': '公众号排版预览' },
  validate(artifact) {
    const obj = tryParseObject(artifact.content);
    return obj !== null && typeof obj.title === 'string' && obj.title.trim().length > 0;
  },
  render({ artifact, locale }) {
    const data = tryParseObject(artifact.content);
    if (!data) return null;
    const title = safeStr(data.title);
    const subtitle = safeStr(data.subtitle);
    const lead = safeStr(data.lead);
    const cta = safeStr(data.cta);
    const sections = safeObjects(data.sections, 12);
    return (
      <article className="space-y-3 p-4 text-xs">
        <header className="border-b pb-3">
          <div className="mb-1 font-mono text-[10px] uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
            {locale === 'zh-CN' ? '微信公众号图文预览' : 'WeChat Official Account Preview'}
          </div>
          <h4 className="text-base font-bold leading-snug text-foreground">{title}</h4>
          {subtitle && <p className="mt-1 text-[11px] text-muted-foreground">{subtitle}</p>}
        </header>
        {lead && (
          <blockquote className="rounded-r-md border-l-2 border-emerald-500 bg-muted/40 px-3 py-2 text-[11px] italic text-foreground">
            {lead}
          </blockquote>
        )}
        <div className="space-y-3">
          {sections.map((sec, idx) => {
            const heading = safeStr(sec.heading);
            const summary = safeStr(sec.summary);
            const body = safeStr(sec.body);
            return (
              <section key={idx} className="space-y-1">
                <h5 className="font-semibold text-foreground">
                  {String(idx + 1).padStart(2, '0')} · {heading}
                </h5>
                {summary && <div className="text-[11px] font-medium text-muted-foreground">{summary}</div>}
                <p className="whitespace-pre-wrap leading-relaxed text-foreground/90">{body}</p>
              </section>
            );
          })}
        </div>
        {cta && (
          <footer className="rounded-lg border border-emerald-500/25 bg-emerald-500/10 p-2.5 text-[11px] text-emerald-800 dark:text-emerald-200">
            {cta}
          </footer>
        )}
      </article>
    );
  },
};

const xhsSkill: WorkspaceSkill = {
  id: 'skill.content.xhs',
  name: { en: 'Xiaohongshu Post Studio', 'zh-CN': '小红书爆款图文' },
  description: {
    en: 'Plan hook titles, multi-slide visual cards, body copy, and high-conversion hashtags with card preview.',
    'zh-CN': '一键策划爆款封面标题、多页图文卡片结构、正文种草文案与高转化标签，支持右侧卡片预览。',
  },
  category: 'content',
  slashCommand: '/xhs',
  intentKeywords: ['小红书', 'xhs', '种草', '图文笔记', '爆款笔记', 'rednote', '封面标题'],
  routingHint: { taskTag: 'fast_triage', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding'],
  starterPrompts: [
    {
      en: 'Create a 5-slide Xiaohongshu carousel post introducing practical AI coding workflows for solo developers.',
      'zh-CN': '帮我策划一篇 5 页小红书干货图文：独立开发者如何用 AI Agent 提效 3 倍。',
    },
    {
      en: 'Draft a product review note with punchy hooks and comparison bullets.',
      'zh-CN': '写一篇高收藏率的效率工具深度测评小红书笔记，带避坑清单。',
    },
  ],
  intakeQuestions: [
    {
      id: 'tone',
      label: { en: 'Content Tone', 'zh-CN': '笔记风格' },
      options: [
        { value: 'practical-guide', label: { en: 'Practical Guide', 'zh-CN': '干货教程' } },
        { value: 'honest-review', label: { en: 'Honest Review', 'zh-CN': '真实测评/避坑' } },
        { value: 'storytelling', label: { en: 'Personal Story', 'zh-CN': '个人经历/情绪共鸣' } },
      ],
    },
    {
      id: 'slides',
      label: { en: 'Carousel Length', 'zh-CN': '图文页数' },
      options: [
        { value: '4-slides', label: { en: '4 slides (Quick)', 'zh-CN': '4 页精简' } },
        { value: '6-slides', label: { en: '6 slides (Standard)', 'zh-CN': '6 页标准' } },
        { value: '8-slides', label: { en: '8 slides (Deep)', 'zh-CN': '8 页深度清单' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Generate 5 alternative high-CTR cover titles', 'zh-CN': '再给 5 个高点击率封面备选标题' },
    { en: 'Rewrite caption in a more conversational tone', 'zh-CN': '把正文改得更口语化、更有网感' },
    { en: 'Add visual layout prompts for each slide', 'zh-CN': '为每一页补充封面与配图视觉指令' },
  ],
  outputHint:
    'Output a concise summary followed by a structured ```xhs-post JSON block (`{"title","slides":[{"heading","bullets":[],"visual"}],"caption","hashtags":[]}`) and an optional ```veronica-followup JSON block (`{"question","options":[]}`).',
};

const wechatSkill: WorkspaceSkill = {
  id: 'skill.content.wechat',
  name: { en: 'WeChat Long-Form Writer', 'zh-CN': '公众号深度长文' },
  description: {
    en: 'Structure in-depth editorial articles with lead hooks, numbered sections, and reader CTA preview.',
    'zh-CN': '打造结构严谨的公众号深度长文（金句导语、分节论点、结尾互动引导），支持右侧排版预览。',
  },
  category: 'content',
  slashCommand: '/wechat',
  intentKeywords: ['公众号', '微信文章', '推文', 'wechat', '深度长文', '专栏文章', 'newsletter'],
  routingHint: { taskTag: 'deep_analysis', preferAutoRoute: true },
  requiredSandboxCapabilities: ['coding'],
  starterPrompts: [
    {
      en: 'Write an editorial WeChat article analyzing multi-agent governance and model routing in enterprise AI.',
      'zh-CN': '写一篇公众号深度文章：为什么企业级 AI 落地必须先建“模型路由与预算治理底座”。',
    },
  ],
  intakeQuestions: [
    {
      id: 'style',
      label: { en: 'Editorial Angle', 'zh-CN': '文章定位' },
      options: [
        { value: 'industry-insight', label: { en: 'Industry Insight', 'zh-CN': '行业深度洞察' } },
        { value: 'case-study', label: { en: 'Case Study', 'zh-CN': '实战复盘拆解' } },
        { value: 'opinion', label: { en: 'Editorial Opinion', 'zh-CN': '观点评论' } },
      ],
    },
    {
      id: 'length',
      label: { en: 'Target Length', 'zh-CN': '篇幅目标' },
      options: [
        { value: '1500-words', label: { en: '~1,500 chars', 'zh-CN': '约 1500 字精读' } },
        { value: '3000-words', label: { en: '~3,000 chars', 'zh-CN': '约 3000 字长文' } },
      ],
    },
  ],
  followUpSuggestions: [
    { en: 'Draft 3 viral title variants + digest blurb', 'zh-CN': '补充 3 个备选标题与摘要文案' },
    { en: 'Add a concrete enterprise comparison table', 'zh-CN': '补充一张核心方案对比表格' },
  ],
  outputHint:
    'Output editorial prose plus a structured ```wechat-article JSON block (`{"title","subtitle","lead","sections":[{"heading","summary","body"}],"cta"}`) and an optional ```veronica-followup JSON block (`{"question","options":[]}`).',
};

export const contentCreatorPlugin: StudioPlugin = {
  id: 'plugin.content-creator',
  name: 'Content Creator Pack',
  description: 'Xiaohongshu carousel studio & WeChat long-form editorial skills with native card/article previewers.',
  skills: [xhsSkill, wechatSkill],
  artifactRenderers: [xhsArtifactRenderer, wechatArtifactRenderer],
};
