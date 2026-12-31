/**
 * Strongly-typed WeChat Official Account Article AST & Rule-Pack Contract.
 *
 * All model output is validated against this closed schema before rendering or compilation.
 * Raw HTML, arbitrary CSS strings, inline JS handlers, and external URLs are never accepted.
 */

import { safeTruncateText, toWellFormedUnicode } from './svgTextLayout.ts';

export const WECHAT_ARTICLE_LANGUAGE = 'wechat-article' as const;

export const WECHAT_SPEC_RULEPACK = {
  id: 'wechat-mp-article-spec',
  version: '2026.12.18+vas-0.2.41',
  pluginSpecEditedAt: '2026-12-18',
  verifyArticleStructureVersion: '0.2.41',
  draftApiEditedAt: '2026-11-02',
  uploadImgApiEditedAt: '2026-03-10',
} as const;

export const WECHAT_LIMITS = {
  maxTitleChars: 32,
  maxAuthorChars: 16,
  maxDigestChars: 120,
  maxContentChars: 20_000,
  maxContentBytes: 1024 * 1024,
  warnContentChars: 16_000,
  maxBlocks: 64,
  maxNestingDepth: 10,
  maxNegativeMarginPx: 49,
  maxParagraphChars: 3000,
  maxCalloutBodyChars: 1500,
  maxExpandDrawerBodyChars: 1500,
} as const;

export const WECHAT_THEME_IDS = [
  'editorial-indigo',
  'minimal-paper',
  'tech-obsidian',
  'warm-magazine',
] as const;
export type WeChatThemeId = (typeof WECHAT_THEME_IDS)[number];

export interface WeChatThemePalette {
  id: WeChatThemeId;
  name: { en: string; 'zh-CN': string };
  pageBg: string;
  surfaceBg: string;
  surfaceAltBg: string;
  inkPrimary: string;
  inkSecondary: string;
  inkMuted: string;
  accent: string;
  accentSoft: string;
  accentInk: string;
  accentAlt: string;
  border: string;
  heroBg: string;
  heroInk: string;
  heroMuted: string;
  heroAccent: string;
  /** Decorative text-free gradient permitted by spec 4.1.3. */
  accentBarGradient: string;
}

export const WECHAT_THEMES: Readonly<Record<WeChatThemeId, WeChatThemePalette>> = {
  'editorial-indigo': {
    id: 'editorial-indigo',
    name: { en: 'Editorial Indigo', 'zh-CN': '编辑部靛蓝' },
    pageBg: '#ffffff',
    surfaceBg: '#f6f7fb',
    surfaceAltBg: '#eef2ff',
    inkPrimary: '#1a1f36',
    inkSecondary: '#3c4257',
    inkMuted: '#697386',
    accent: '#4f46e5',
    accentSoft: '#e0e7ff',
    accentInk: '#3730a3',
    accentAlt: '#0ea5e9',
    border: '#dce1f2',
    heroBg: '#1e1b4b',
    heroInk: '#ffffff',
    heroMuted: '#c7d2fe',
    heroAccent: '#818cf8',
    accentBarGradient: 'linear-gradient(90deg, #4f46e5, #0ea5e9)',
  },
  'minimal-paper': {
    id: 'minimal-paper',
    name: { en: 'Minimal Paper', 'zh-CN': '极简白纸' },
    pageBg: '#ffffff',
    surfaceBg: '#f8f8f7',
    surfaceAltBg: '#f1f0ec',
    inkPrimary: '#18181b',
    inkSecondary: '#3f3f46',
    inkMuted: '#71717a',
    accent: '#18181b',
    accentSoft: '#e4e4e7',
    accentInk: '#18181b',
    accentAlt: '#059669',
    border: '#e4e4e7',
    heroBg: '#18181b',
    heroInk: '#fafafa',
    heroMuted: '#a1a1aa',
    heroAccent: '#34d399',
    accentBarGradient: 'linear-gradient(90deg, #18181b, #059669)',
  },
  'tech-obsidian': {
    id: 'tech-obsidian',
    name: { en: 'Tech Emerald', 'zh-CN': '科技极客' },
    pageBg: '#ffffff',
    surfaceBg: '#f3f7f6',
    surfaceAltBg: '#e6f4f1',
    inkPrimary: '#0f172a',
    inkSecondary: '#334155',
    inkMuted: '#64748b',
    accent: '#059669',
    accentSoft: '#d1fae5',
    accentInk: '#065f46',
    accentAlt: '#0284c7',
    border: '#cce3dc',
    heroBg: '#06201b',
    heroInk: '#f0fdf9',
    heroMuted: '#99f6e4',
    heroAccent: '#10b981',
    accentBarGradient: 'linear-gradient(90deg, #059669, #0284c7)',
  },
  'warm-magazine': {
    id: 'warm-magazine',
    name: { en: 'Warm Magazine', 'zh-CN': '人文暖刊' },
    pageBg: '#ffffff',
    surfaceBg: '#fbf8f3',
    surfaceAltBg: '#f6ede0',
    inkPrimary: '#29211b',
    inkSecondary: '#54463a',
    inkMuted: '#827162',
    accent: '#c2410c',
    accentSoft: '#ffedd5',
    accentInk: '#9a3412',
    accentAlt: '#d97706',
    border: '#eadbc8',
    heroBg: '#2c1810',
    heroInk: '#fff7ed',
    heroMuted: '#fed7aa',
    heroAccent: '#fb923c',
    accentBarGradient: 'linear-gradient(90deg, #c2410c, #d97706)',
  },
};

export interface WeChatArticleMeta {
  title: string;
  author: string;
  digest: string;
  issueLabel?: string;
}

export interface HeroBlock {
  id: string;
  type: 'hero';
  kicker?: string;
  headline: string;
  subtitle?: string;
  badge?: string;
}

export interface HeadingBlock {
  id: string;
  type: 'heading';
  level: 1 | 2;
  number?: string;
  text: string;
  subtitle?: string;
}

export interface ParagraphBlock {
  id: string;
  type: 'paragraph';
  text: string;
  lead?: boolean;
  align?: 'left' | 'center' | 'right' | 'justify';
}

export interface CalloutBlock {
  id: string;
  type: 'callout';
  tone: 'insight' | 'tip' | 'warning' | 'quote';
  title?: string;
  body: string;
}

export interface StatGridBlock {
  id: string;
  type: 'stat_grid';
  items: Array<{
    value: string;
    label: string;
    note?: string;
  }>;
}

export interface SvgChartBlock {
  id: string;
  type: 'svg_chart';
  title?: string;
  kind: 'bar' | 'progress';
  items: Array<{
    label: string;
    value: number;
    max?: number;
    unit?: string;
    highlight?: boolean;
  }>;
}

export interface FlipCardBlock {
  id: string;
  type: 'flip_card';
  frontBadge?: string;
  frontTitle: string;
  frontHint?: string;
  backBadge?: string;
  backTitle: string;
  backBody: string;
}

export interface ExpandDrawerBlock {
  id: string;
  type: 'expand_drawer';
  prompt: string;
  hint?: string;
  expandedTitle?: string;
  expandedBody: string;
}

export interface QuizCardBlock {
  id: string;
  type: 'quiz_card';
  question: string;
  options: Array<{
    label: string;
    feedback: string;
    isCorrect?: boolean;
  }>;
  explanation: string;
}

export interface SwipeDeckBlock {
  id: string;
  type: 'swipe_deck';
  hint?: string;
  cards: Array<{
    tag?: string;
    title: string;
    body: string;
    footer?: string;
  }>;
}

export interface TimelineBlock {
  id: string;
  type: 'timeline';
  title?: string;
  items: Array<{
    time: string;
    title: string;
    detail: string;
  }>;
}

export interface DividerBlock {
  id: string;
  type: 'divider';
  label?: string;
}

export interface CtaBlock {
  id: string;
  type: 'cta';
  headline: string;
  body: string;
  actionLabel?: string;
}

export type WeChatBlock =
  | HeroBlock
  | HeadingBlock
  | ParagraphBlock
  | CalloutBlock
  | StatGridBlock
  | SvgChartBlock
  | FlipCardBlock
  | ExpandDrawerBlock
  | QuizCardBlock
  | SwipeDeckBlock
  | TimelineBlock
  | DividerBlock
  | CtaBlock;

export interface WeChatArticleAst {
  articleId: string;
  revision: number;
  theme: WeChatThemeId;
  meta: WeChatArticleMeta;
  blocks: readonly WeChatBlock[];
}

const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$/;

export function normalizeThemeId(raw: unknown): WeChatThemeId {
  if (typeof raw === 'string') {
    const k = raw.trim().toLowerCase();
    if (Object.prototype.hasOwnProperty.call(WECHAT_THEMES, k)) {
      return k as WeChatThemeId;
    }
  }
  return 'editorial-indigo';
}

const SAFE_DECIMAL_RE = /^[+-]?(?:0|[1-9]\d*)(?:\.\d+)?$/;

/**
 * Parse a finite numeric value strictly without ever calling `Number(obj)` on arbitrary
 * JSON objects (prevents `TypeError: Cannot convert object to primitive value` and
 * implicit coercion of `null` / `""` / `true` / `[]`).
 */
export function parseSafeFiniteNumber(raw: unknown): number | null {
  if (typeof raw === 'number') {
    return Number.isFinite(raw) ? raw : null;
  }
  if (typeof raw === 'string') {
    const trimmed = raw.trim();
    if (!trimmed || !SAFE_DECIMAL_RE.test(trimmed)) return null;
    const parsed = Number(trimmed);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export interface ChartBarMetric {
  label: string;
  value: number;
  formattedValue: string;
  /** Strictly in [0, 1]; zero value yields exact `0` (never a fake minimum bar). */
  ratio: number;
  /** CSS display width percent aligned with SVG minimum-sliver semantics for tiny positive values. */
  displayPercent: number;
  percent: number;
  highlight: boolean;
}

/**
 * Shared deterministic chart bar scale shared by both the SVG compiler and React preview.
 */
export function computeChartBarMetrics(block: SvgChartBlock): readonly ChartBarMetric[] {
  const barScaleMax = Math.max(
    1,
    ...block.items.map((it) => {
      const v = Number.isFinite(it.value) && it.value > 0 ? it.value : 0;
      const m = it.max !== undefined && Number.isFinite(it.max) && it.max > 0 ? it.max : 0;
      return Math.max(v, m);
    }),
  );

  return block.items.map((it) => {
    const safeVal = Number.isFinite(it.value) && it.value > 0 ? it.value : 0;
    const denom =
      block.kind === 'progress'
        ? it.max !== undefined && Number.isFinite(it.max) && it.max > 0
          ? Math.max(it.max, safeVal)
          : Math.max(100, safeVal)
        : barScaleMax;
    const ratio = safeVal <= 0 || denom <= 0 ? 0 : Math.min(1, safeVal / denom);
    const displayPercent = ratio <= 0 ? 0 : Math.max(1, Number((ratio * 100).toFixed(2)));
    return {
      label: it.label,
      value: safeVal,
      formattedValue: `${safeVal}${it.unit ? it.unit : ''}`,
      ratio,
      displayPercent,
      percent: Math.round(ratio * 100),
      highlight: it.highlight === true,
    };
  });
}

export function cleanText(raw: unknown, maxLen = 2000): string {
  if (typeof raw === 'number' || typeof raw === 'boolean') return String(raw);
  if (typeof raw !== 'string') return '';
  return safeTruncateText(toWellFormedUnicode(raw).trim(), maxLen);
}

export function cleanBlockId(raw: unknown, fallback: string): string {
  if (typeof raw === 'string') {
    const trimmed = raw.trim();
    if (SAFE_ID_RE.test(trimmed)) return trimmed;
  }
  return fallback;
}

function normalizeAlign(raw: unknown): 'left' | 'center' | 'right' | 'justify' {
  if (raw === 'center' || raw === 'right' || raw === 'justify') return raw;
  return 'left';
}

export function parseWeChatBlock(
  rec: Record<string, unknown>,
  fallbackId: string,
): WeChatBlock | null {
  const type = typeof rec.type === 'string' ? rec.type.trim().toLowerCase() : '';
  const id = cleanBlockId(rec.id, fallbackId);

  switch (type) {
    case 'hero': {
      const headline = cleanText(rec.headline ?? rec.title, 120);
      if (!headline) return null;
      return {
        id,
        type: 'hero',
        kicker: cleanText(rec.kicker, 40) || undefined,
        headline,
        subtitle: cleanText(rec.subtitle, 220) || undefined,
        badge: cleanText(rec.badge, 32) || undefined,
      };
    }
    case 'heading': {
      const text = cleanText(rec.text ?? rec.title, 120);
      if (!text) return null;
      const level = rec.level === 2 ? 2 : 1;
      return {
        id,
        type: 'heading',
        level,
        number: cleanText(rec.number, 16) || undefined,
        text,
        subtitle: cleanText(rec.subtitle, 160) || undefined,
      };
    }
    case 'paragraph': {
      const text = cleanText(rec.text ?? rec.body, WECHAT_LIMITS.maxParagraphChars);
      if (!text) return null;
      return {
        id,
        type: 'paragraph',
        text,
        lead: rec.lead === true,
        align: normalizeAlign(rec.align),
      };
    }
    case 'callout': {
      const body = cleanText(rec.body ?? rec.text, WECHAT_LIMITS.maxCalloutBodyChars);
      if (!body) return null;
      const rawTone = typeof rec.tone === 'string' ? rec.tone.trim().toLowerCase() : 'insight';
      const tone =
        rawTone === 'tip' || rawTone === 'warning' || rawTone === 'quote' ? rawTone : 'insight';
      return {
        id,
        type: 'callout',
        tone,
        title: cleanText(rec.title, 80) || undefined,
        body,
      };
    }
    case 'stat_grid': {
      if (!Array.isArray(rec.items)) return null;
      const items = rec.items
        .slice(0, 6)
        .map((it) => {
          if (!it || typeof it !== 'object') return null;
          const o = it as Record<string, unknown>;
          const value = cleanText(o.value, 32);
          const label = cleanText(o.label, 48);
          if (!value || !label) return null;
          return { value, label, note: cleanText(o.note, 64) || undefined };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (items.length === 0) return null;
      return { id, type: 'stat_grid', items };
    }
    case 'svg_chart': {
      if (!Array.isArray(rec.items)) return null;
      const kind = rec.kind === 'progress' ? 'progress' : 'bar';
      const items = rec.items
        .slice(0, 8)
        .map((it) => {
          if (!it || typeof it !== 'object' || Array.isArray(it)) return null;
          const o = it as Record<string, unknown>;
          const label = cleanText(o.label, 40);
          const rawVal = parseSafeFiniteNumber(o.value);
          // Reject missing, non-numeric, or negative values explicitly rather than distorting data
          if (!label || rawVal === null || rawVal < 0) return null;
          const rawMax = o.max !== undefined ? parseSafeFiniteNumber(o.max) : null;
          return {
            label,
            value: rawVal,
            max: rawMax !== null && rawMax > 0 ? rawMax : undefined,
            unit: cleanText(o.unit, 16) || undefined,
            highlight: o.highlight === true,
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (items.length === 0) return null;
      return {
        id,
        type: 'svg_chart',
        title: cleanText(rec.title, 80) || undefined,
        kind,
        items,
      };
    }
    case 'flip_card':
    case 'reveal': {
      const frontTitle = cleanText(rec.frontTitle ?? rec.summary, 100);
      const backTitle = cleanText(rec.backTitle ?? rec.frontTitle ?? rec.summary, 100);
      const backBody = cleanText(rec.backBody ?? rec.detail, 800);
      if (!frontTitle || !backBody) return null;
      return {
        id,
        type: 'flip_card',
        frontBadge: cleanText(rec.frontBadge, 24) || undefined,
        frontTitle,
        frontHint: cleanText(rec.frontHint, 40) || undefined,
        backBadge: cleanText(rec.backBadge, 24) || undefined,
        backTitle: backTitle || frontTitle,
        backBody,
      };
    }
    case 'expand_drawer': {
      const prompt = cleanText(rec.prompt ?? rec.title, 100);
      const expandedBody = cleanText(
        rec.expandedBody ?? rec.body ?? rec.detail,
        WECHAT_LIMITS.maxExpandDrawerBodyChars,
      );
      if (!prompt || !expandedBody) return null;
      return {
        id,
        type: 'expand_drawer',
        prompt,
        hint: cleanText(rec.hint, 40) || undefined,
        expandedTitle: cleanText(rec.expandedTitle, 80) || undefined,
        expandedBody,
      };
    }
    case 'quiz_card': {
      const question = cleanText(rec.question, 160);
      if (!question || !Array.isArray(rec.options)) return null;
      // Validate raw option array length BEFORE item parsing so invalid entries never bypass caps or renumber letters
      if (rec.options.length < 2 || rec.options.length > 6) return null;
      const allValidOptions: QuizCardBlock['options'] = [];
      for (const opt of rec.options) {
        if (!opt || typeof opt !== 'object' || Array.isArray(opt)) return null;
        const o = opt as Record<string, unknown>;
        const label = cleanText(o.label ?? o.text, 80);
        if (!label) return null;
        const isCorrect = o.isCorrect === true;
        const feedback = cleanText(o.feedback, 220);
        allValidOptions.push({
          label,
          feedback: feedback || (isCorrect ? '回答正确' : '再想想看'),
          isCorrect,
        });
      }
      if (!allValidOptions.some((o) => o.isCorrect)) return null;
      return {
        id,
        type: 'quiz_card',
        question,
        options: allValidOptions,
        explanation: cleanText(rec.explanation, 400),
      };
    }
    case 'swipe_deck': {
      if (!Array.isArray(rec.cards)) return null;
      const cards = rec.cards
        .slice(0, 8)
        .map((c) => {
          if (!c || typeof c !== 'object') return null;
          const o = c as Record<string, unknown>;
          const title = cleanText(o.title, 80);
          const body = cleanText(o.body, 360);
          if (!title || !body) return null;
          return {
            tag: cleanText(o.tag, 24) || undefined,
            title,
            body,
            footer: cleanText(o.footer, 48) || undefined,
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (cards.length === 0) return null;
      return {
        id,
        type: 'swipe_deck',
        hint: cleanText(rec.hint, 48) || undefined,
        cards,
      };
    }
    case 'timeline': {
      if (!Array.isArray(rec.items)) return null;
      const items = rec.items
        .slice(0, 10)
        .map((it) => {
          if (!it || typeof it !== 'object') return null;
          const o = it as Record<string, unknown>;
          const time = cleanText(o.time ?? o.step, 32);
          const title = cleanText(o.title, 80);
          const detail = cleanText(o.detail ?? o.body, 320);
          if (!title) return null;
          return { time: time || 'STEP', title, detail };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (items.length === 0) return null;
      return {
        id,
        type: 'timeline',
        title: cleanText(rec.title, 80) || undefined,
        items,
      };
    }
    case 'divider':
      return { id, type: 'divider', label: cleanText(rec.label, 32) || undefined };
    case 'cta': {
      const headline = cleanText(rec.headline ?? rec.title, 100);
      const body = cleanText(rec.body ?? rec.text, 300);
      if (!headline) return null;
      return {
        id,
        type: 'cta',
        headline,
        body,
        actionLabel: cleanText(rec.actionLabel, 32) || undefined,
      };
    }
    default:
      return null;
  }
}

export function isInteractiveWeChatBlock(block: WeChatBlock): boolean {
  return (
    block.type === 'flip_card' ||
    block.type === 'expand_drawer' ||
    block.type === 'quiz_card' ||
    block.type === 'swipe_deck'
  );
}
