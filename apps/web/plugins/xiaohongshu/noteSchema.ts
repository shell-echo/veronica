/**
 * Strongly-typed Xiaohongshu (RED) Interactive Note AST & Platform Limits Contract.
 *
 * Pure, React-free, DOM-free domain schema consumed by the CoW reducer, 3:4 slide card
 * renderer/SVG exporter, compliance validator, and live preview studio.
 */

export const XIAOHONGSHU_NOTE_LANGUAGE = 'xiaohongshu-note' as const;

export const XIAOHONGSHU_SPEC_RULEPACK = {
  id: 'xiaohongshu-interactive-note-spec',
  version: '2026.12.30',
} as const;

export const XIAOHONGSHU_LIMITS = {
  maxTitleChars: 20,
  warnTitleChars: 17,
  maxBodyChars: 1000,
  warnBodyChars: 850,
  minCards: 1,
  maxCards: 18,
  maxHashtags: 10,
  maxHashtagChars: 24,
  maxAuthorChars: 24,
  maxLocationChars: 24,
  slideAspectRatio: 3 / 4,
  slideWidthPx: 900,
  slideHeightPx: 1200,
} as const;

export const XIAOHONGSHU_THEME_IDS = [
  'cream-editorial',
  'red-magazine',
  'minimal-clean',
  'dark-aesthetic',
] as const;

export type XiaohongshuThemeId = (typeof XIAOHONGSHU_THEME_IDS)[number];

export interface XiaohongshuThemePalette {
  id: XiaohongshuThemeId;
  name: { en: string; 'zh-CN': string };
  cardBg: string;
  cardSurface: string;
  cardSurfaceAlt: string;
  inkPrimary: string;
  inkSecondary: string;
  inkMuted: string;
  accent: string;
  accentSoft: string;
  accentInk: string;
  accentSecondary: string;
  border: string;
  coverBg: string;
  coverSurface: string;
  coverInk: string;
  coverMuted: string;
  coverAccent: string;
  coverBadgeBg: string;
  coverBadgeInk: string;
  isDarkCard: boolean;
}

export const XIAOHONGSHU_THEMES: Readonly<Record<XiaohongshuThemeId, XiaohongshuThemePalette>> = {
  'cream-editorial': {
    id: 'cream-editorial',
    name: { en: 'Cream Editorial', 'zh-CN': '奶油杂志' },
    cardBg: '#faf5ec',
    cardSurface: '#ffffff',
    cardSurfaceAlt: '#f4ebdc',
    inkPrimary: '#2a2018',
    inkSecondary: '#5b4b3e',
    inkMuted: '#8d7b6b',
    accent: '#ff2442',
    accentSoft: '#ffe9ec',
    accentInk: '#c41631',
    accentSecondary: '#d97736',
    border: '#e8dccb',
    coverBg: '#f6ede0',
    coverSurface: '#fffdf9',
    coverInk: '#241a13',
    coverMuted: '#7a6859',
    coverAccent: '#ff2442',
    coverBadgeBg: '#ff2442',
    coverBadgeInk: '#ffffff',
    isDarkCard: false,
  },
  'red-magazine': {
    id: 'red-magazine',
    name: { en: 'Red Magazine', 'zh-CN': '小红书红刊' },
    cardBg: '#fff8f9',
    cardSurface: '#ffffff',
    cardSurfaceAlt: '#ffeff2',
    inkPrimary: '#1d191a',
    inkSecondary: '#4a4042',
    inkMuted: '#877579',
    accent: '#ff2442',
    accentSoft: '#ffe6ea',
    accentInk: '#be122c',
    accentSecondary: '#1d191a',
    border: '#f4d3d8',
    coverBg: '#ff2442',
    coverSurface: '#e51c39',
    coverInk: '#ffffff',
    coverMuted: '#ffd6dc',
    coverAccent: '#ffe26a',
    coverBadgeBg: '#1d191a',
    coverBadgeInk: '#ffffff',
    isDarkCard: false,
  },
  'minimal-clean': {
    id: 'minimal-clean',
    name: { en: 'Minimal Clean', 'zh-CN': '极简清冷' },
    cardBg: '#f8fafc',
    cardSurface: '#ffffff',
    cardSurfaceAlt: '#f1f5f9',
    inkPrimary: '#0f172a',
    inkSecondary: '#334155',
    inkMuted: '#64748b',
    accent: '#18181b',
    accentSoft: '#e2e8f0',
    accentInk: '#0f172a',
    accentSecondary: '#ff2442',
    border: '#e2e8f0',
    coverBg: '#ffffff',
    coverSurface: '#f8fafc',
    coverInk: '#0f172a',
    coverMuted: '#64748b',
    coverAccent: '#ff2442',
    coverBadgeBg: '#0f172a',
    coverBadgeInk: '#ffffff',
    isDarkCard: false,
  },
  'dark-aesthetic': {
    id: 'dark-aesthetic',
    name: { en: 'Dark Aesthetic', 'zh-CN': '暗调氛围' },
    cardBg: '#141418',
    cardSurface: '#1e1e26',
    cardSurfaceAlt: '#262632',
    inkPrimary: '#f4f4f7',
    inkSecondary: '#c9cad6',
    inkMuted: '#8d8f9e',
    accent: '#ff3b5c',
    accentSoft: '#351a24',
    accentInk: '#ff96a8',
    accentSecondary: '#f3be72',
    border: '#2e2f3d',
    coverBg: '#111116',
    coverSurface: '#1d1d26',
    coverInk: '#ffffff',
    coverMuted: '#a6a8b8',
    coverAccent: '#ff3b5c',
    coverBadgeBg: '#ff3b5c',
    coverBadgeInk: '#ffffff',
    isDarkCard: true,
  },
};

export interface XiaohongshuNoteMeta {
  title: string;
  body: string;
  hashtags: readonly string[];
  author: string;
  location?: string;
  publishDate?: string;
  likesLabel?: string;
  collectsLabel?: string;
  commentsLabel?: string;
}

export interface CoverPosterCard {
  id: string;
  type: 'cover_poster';
  kicker?: string;
  headline: string;
  subtitle?: string;
  badge?: string;
  highlights?: readonly string[];
  footerNote?: string;
}

export interface ListCard {
  id: string;
  type: 'list_card';
  badge?: string;
  title: string;
  subtitle?: string;
  items: readonly {
    index?: string;
    heading: string;
    detail?: string;
    tag?: string;
  }[];
  footerNote?: string;
}

export interface ComparisonCard {
  id: string;
  type: 'comparison_card';
  badge?: string;
  title: string;
  leftTitle: string;
  leftItems: readonly string[];
  rightTitle: string;
  rightItems: readonly string[];
  verdict?: string;
  footerNote?: string;
}

export interface QuoteCard {
  id: string;
  type: 'quote_card';
  badge?: string;
  quote: string;
  author?: string;
  context?: string;
  takeaway?: string;
  footerNote?: string;
}

export interface StepsCard {
  id: string;
  type: 'steps_card';
  badge?: string;
  title: string;
  subtitle?: string;
  steps: readonly {
    step?: string;
    title: string;
    detail: string;
  }[];
  footerNote?: string;
}

export interface StatCard {
  id: string;
  type: 'stat_card';
  badge?: string;
  title: string;
  subtitle?: string;
  stats: readonly {
    value: string;
    label: string;
    note?: string;
    highlight?: boolean;
  }[];
  takeaway?: string;
  footerNote?: string;
}

export interface ChecklistCard {
  id: string;
  type: 'checklist_card';
  badge?: string;
  title: string;
  subtitle?: string;
  items: readonly {
    text: string;
    checked?: boolean;
    note?: string;
  }[];
  tip?: string;
  footerNote?: string;
}

export type XiaohongshuCard =
  | CoverPosterCard
  | ListCard
  | ComparisonCard
  | QuoteCard
  | StepsCard
  | StatCard
  | ChecklistCard;

export type XiaohongshuCardType = XiaohongshuCard['type'];

export const XIAOHONGSHU_CARD_TYPES: readonly XiaohongshuCardType[] = [
  'cover_poster',
  'list_card',
  'comparison_card',
  'quote_card',
  'steps_card',
  'stat_card',
  'checklist_card',
] as const;

export interface XiaohongshuNoteAst {
  noteId: string;
  revision: number;
  theme: XiaohongshuThemeId;
  meta: XiaohongshuNoteMeta;
  cards: readonly XiaohongshuCard[];
}

const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$/;

const GRAPHEME_SEGMENTER: Intl.Segmenter | null =
  typeof Intl !== 'undefined' && typeof Intl.Segmenter === 'function'
    ? new Intl.Segmenter('zh', { granularity: 'grapheme' })
    : null;

export function isWellFormedUnicode(text: string): boolean {
  const s = text as string & { isWellFormed?: () => boolean };
  if (typeof s.isWellFormed === 'function') {
    return s.isWellFormed();
  }
  for (let i = 0; i < text.length; i += 1) {
    const code = text.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff) {
      const next = i + 1 < text.length ? text.charCodeAt(i + 1) : 0;
      if (next >= 0xdc00 && next <= 0xdfff) {
        i += 1;
      } else {
        return false;
      }
    } else if (code >= 0xdc00 && code <= 0xdfff) {
      return false;
    }
  }
  return true;
}

export function toWellFormedUnicode(text: string): string {
  const noNul = text.replace(/\u0000/g, '');
  const s = noNul as string & { toWellFormed?: () => string };
  if (typeof s.toWellFormed === 'function') {
    return s.toWellFormed();
  }
  let out = '';
  for (let i = 0; i < noNul.length; i += 1) {
    const code = noNul.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff) {
      const next = i + 1 < noNul.length ? noNul.charCodeAt(i + 1) : 0;
      if (next >= 0xdc00 && next <= 0xdfff) {
        out += noNul[i] + noNul[i + 1];
        i += 1;
      } else {
        out += '\uFFFD';
      }
    } else if (code >= 0xdc00 && code <= 0xdfff) {
      out += '\uFFFD';
    } else {
      out += noNul[i];
    }
  }
  return out;
}

export function splitGraphemes(text: string): string[] {
  const safe = toWellFormedUnicode(text);
  if (!safe) return [];
  if (GRAPHEME_SEGMENTER) {
    const out: string[] = [];
    for (const seg of GRAPHEME_SEGMENTER.segment(safe)) {
      out.push(seg.segment);
    }
    return out;
  }
  return Array.from(safe);
}

/** Count user-perceived characters (CJK, ASCII, emoji grapheme clusters) for Xiaohongshu limits. */
export function countDisplayChars(text: string): number {
  return splitGraphemes(text).length;
}

export function safeTruncateText(
  text: string,
  maxCodeUnits: number,
  options: { ellipsis?: boolean } = {},
): string {
  const safe = toWellFormedUnicode(text);
  const cap = Math.max(0, Math.floor(maxCodeUnits));
  if (cap === 0 || !safe) return '';
  if (safe.length <= cap) return safe;

  const useEllipsis = options.ellipsis === true && cap >= 2;
  const budget = useEllipsis ? cap - 1 : cap;
  const graphemes = splitGraphemes(safe);
  let out = '';
  for (const g of graphemes) {
    if (out.length + g.length > budget) break;
    out += g;
  }
  return useEllipsis ? `${out}…` : out;
}

export function cleanNoteText(raw: unknown, maxLen = 500): string {
  if (typeof raw === 'number' || typeof raw === 'boolean') return String(raw);
  if (typeof raw !== 'string') return '';
  return safeTruncateText(toWellFormedUnicode(raw).replace(/\r\n?/g, '\n').trim(), maxLen);
}

export function cleanCardId(raw: unknown, fallback: string): string {
  if (typeof raw === 'string') {
    const trimmed = raw.trim();
    if (SAFE_ID_RE.test(trimmed)) return trimmed;
  }
  return fallback;
}

export function normalizeXiaohongshuThemeId(raw: unknown): XiaohongshuThemeId {
  if (typeof raw === 'string') {
    const k = raw.trim().toLowerCase();
    if (Object.prototype.hasOwnProperty.call(XIAOHONGSHU_THEMES, k)) {
      return k as XiaohongshuThemeId;
    }
  }
  return 'cream-editorial';
}

/**
 * Normalize hashtag inputs (array of strings or whitespace-separated `#tag` string).
 * Keeps up to 30 raw items (stripping leading `#` only) so the compliance validator can
 * accurately detect >10 hashtags, duplicates, or malformed/unsafe hashtag syntax.
 */
export function normalizeHashtags(raw: unknown): string[] {
  let parts: string[] = [];
  if (Array.isArray(raw)) {
    parts = raw
      .filter((x): x is string => typeof x === 'string')
      .map((s) => toWellFormedUnicode(s).trim());
  } else if (typeof raw === 'string') {
    const trimmed = toWellFormedUnicode(raw).trim();
    if (trimmed) {
      parts = trimmed
        .split(/[\n,，]+/)
        .flatMap((seg) => {
          const t = seg.trim();
          if (!t) return [];
          if (t.includes('#')) {
            return t
              .split(/\s+/)
              .map((tok) => tok.trim())
              .filter(Boolean);
          }
          return [t];
        });
    }
  }

  return parts
    .slice(0, 30)
    .map((tag) => tag.replace(/^#+/, '').replace(/#+$/, '').trim())
    .filter((tag) => tag.length > 0);
}

function parseStringList(raw: unknown, maxItems: number, maxItemLen: number): string[] {
  if (!Array.isArray(raw)) return [];
  return raw
    .slice(0, maxItems)
    .map((item) => cleanNoteText(item, maxItemLen))
    .filter(Boolean);
}

export function parseXiaohongshuCard(
  rec: Record<string, unknown>,
  fallbackId: string,
): XiaohongshuCard | null {
  const type = typeof rec.type === 'string' ? rec.type.trim().toLowerCase() : '';
  const id = cleanCardId(rec.id, fallbackId);

  switch (type) {
    case 'cover_poster':
    case 'cover': {
      const headline = cleanNoteText(rec.headline ?? rec.title, 120);
      if (!headline) return null;
      const highlights = parseStringList(rec.highlights ?? rec.tags ?? rec.points, 4, 48);
      return {
        id,
        type: 'cover_poster',
        kicker: cleanNoteText(rec.kicker, 40) || undefined,
        headline,
        subtitle: cleanNoteText(rec.subtitle, 160) || undefined,
        badge: cleanNoteText(rec.badge, 32) || undefined,
        highlights: highlights.length > 0 ? highlights : undefined,
        footerNote: cleanNoteText(rec.footerNote, 60) || undefined,
      };
    }

    case 'list_card':
    case 'list': {
      const title = cleanNoteText(rec.title ?? rec.headline, 80);
      if (!title || !Array.isArray(rec.items)) return null;
      const items = rec.items
        .slice(0, 6)
        .map((it, idx) => {
          if (typeof it === 'string') {
            const heading = cleanNoteText(it, 120);
            if (!heading) return null;
            return { index: String(idx + 1).padStart(2, '0'), heading };
          }
          if (!it || typeof it !== 'object' || Array.isArray(it)) return null;
          const o = it as Record<string, unknown>;
          const heading = cleanNoteText(o.heading ?? o.title ?? o.text, 100);
          if (!heading) return null;
          return {
            index: cleanNoteText(o.index, 12) || String(idx + 1).padStart(2, '0'),
            heading,
            detail: cleanNoteText(o.detail ?? o.body ?? o.desc, 180) || undefined,
            tag: cleanNoteText(o.tag, 24) || undefined,
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (items.length === 0) return null;
      return {
        id,
        type: 'list_card',
        badge: cleanNoteText(rec.badge, 28) || undefined,
        title,
        subtitle: cleanNoteText(rec.subtitle, 100) || undefined,
        items,
        footerNote: cleanNoteText(rec.footerNote, 60) || undefined,
      };
    }

    case 'comparison_card':
    case 'comparison': {
      const title = cleanNoteText(rec.title ?? rec.headline, 80);
      const leftTitle = cleanNoteText(rec.leftTitle ?? rec.beforeTitle ?? '踩坑做法', 40);
      const rightTitle = cleanNoteText(rec.rightTitle ?? rec.afterTitle ?? '推荐做法', 40);
      const leftItems = parseStringList(rec.leftItems ?? rec.beforeItems, 6, 100);
      const rightItems = parseStringList(rec.rightItems ?? rec.afterItems, 6, 100);
      if (!title || leftItems.length === 0 || rightItems.length === 0) return null;
      return {
        id,
        type: 'comparison_card',
        badge: cleanNoteText(rec.badge, 28) || undefined,
        title,
        leftTitle,
        leftItems,
        rightTitle,
        rightItems,
        verdict: cleanNoteText(rec.verdict ?? rec.summary, 140) || undefined,
        footerNote: cleanNoteText(rec.footerNote, 60) || undefined,
      };
    }

    case 'quote_card':
    case 'quote': {
      const quote = cleanNoteText(rec.quote ?? rec.text ?? rec.body, 280);
      if (!quote) return null;
      return {
        id,
        type: 'quote_card',
        badge: cleanNoteText(rec.badge, 28) || undefined,
        quote,
        author: cleanNoteText(rec.author, 48) || undefined,
        context: cleanNoteText(rec.context ?? rec.subtitle, 120) || undefined,
        takeaway: cleanNoteText(rec.takeaway ?? rec.note, 160) || undefined,
        footerNote: cleanNoteText(rec.footerNote, 60) || undefined,
      };
    }

    case 'steps_card':
    case 'steps': {
      const title = cleanNoteText(rec.title ?? rec.headline, 80);
      const rawSteps = Array.isArray(rec.steps) ? rec.steps : Array.isArray(rec.items) ? rec.items : null;
      if (!title || !rawSteps) return null;
      const steps = rawSteps
        .slice(0, 6)
        .map((st, idx) => {
          if (!st || typeof st !== 'object' || Array.isArray(st)) return null;
          const o = st as Record<string, unknown>;
          const stepTitle = cleanNoteText(o.title ?? o.heading, 80);
          const detail = cleanNoteText(o.detail ?? o.body ?? o.desc, 180);
          if (!stepTitle) return null;
          return {
            step: cleanNoteText(o.step ?? o.time, 16) || `STEP ${idx + 1}`,
            title: stepTitle,
            detail,
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (steps.length === 0) return null;
      return {
        id,
        type: 'steps_card',
        badge: cleanNoteText(rec.badge, 28) || undefined,
        title,
        subtitle: cleanNoteText(rec.subtitle, 100) || undefined,
        steps,
        footerNote: cleanNoteText(rec.footerNote, 60) || undefined,
      };
    }

    case 'stat_card':
    case 'stats': {
      const title = cleanNoteText(rec.title ?? rec.headline, 80);
      const rawStats = Array.isArray(rec.stats) ? rec.stats : Array.isArray(rec.items) ? rec.items : null;
      if (!title || !rawStats) return null;
      const stats = rawStats
        .slice(0, 6)
        .map((st) => {
          if (!st || typeof st !== 'object' || Array.isArray(st)) return null;
          const o = st as Record<string, unknown>;
          const value = cleanNoteText(o.value, 28);
          const label = cleanNoteText(o.label, 48);
          if (!value || !label) return null;
          return {
            value,
            label,
            note: cleanNoteText(o.note, 64) || undefined,
            highlight: o.highlight === true,
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (stats.length === 0) return null;
      return {
        id,
        type: 'stat_card',
        badge: cleanNoteText(rec.badge, 28) || undefined,
        title,
        subtitle: cleanNoteText(rec.subtitle, 100) || undefined,
        stats,
        takeaway: cleanNoteText(rec.takeaway ?? rec.summary, 140) || undefined,
        footerNote: cleanNoteText(rec.footerNote, 60) || undefined,
      };
    }

    case 'checklist_card':
    case 'checklist': {
      const title = cleanNoteText(rec.title ?? rec.headline, 80);
      if (!title || !Array.isArray(rec.items)) return null;
      const items = rec.items
        .slice(0, 8)
        .map((it) => {
          if (typeof it === 'string') {
            const text = cleanNoteText(it, 100);
            if (!text) return null;
            return { text, checked: true };
          }
          if (!it || typeof it !== 'object' || Array.isArray(it)) return null;
          const o = it as Record<string, unknown>;
          const text = cleanNoteText(o.text ?? o.label ?? o.title, 100);
          if (!text) return null;
          return {
            text,
            checked: o.checked !== false,
            note: cleanNoteText(o.note ?? o.detail, 100) || undefined,
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      if (items.length === 0) return null;
      return {
        id,
        type: 'checklist_card',
        badge: cleanNoteText(rec.badge, 28) || undefined,
        title,
        subtitle: cleanNoteText(rec.subtitle, 100) || undefined,
        items,
        tip: cleanNoteText(rec.tip ?? rec.takeaway, 140) || undefined,
        footerNote: cleanNoteText(rec.footerNote, 60) || undefined,
      };
    }

    default:
      return null;
  }
}

/**
 * Format title, caption body, and `#hashtags` as clean plain text ready for 1-click Xiaohongshu paste.
 */
export function formatXiaohongshuPlainText(ast: XiaohongshuNoteAst): string {
  const sections: string[] = [];
  if (ast.meta.title.trim()) {
    sections.push(ast.meta.title.trim());
  }
  if (ast.meta.body.trim()) {
    sections.push(ast.meta.body.trim());
  }
  if (ast.meta.hashtags.length > 0) {
    sections.push(ast.meta.hashtags.map((tag) => `#${tag}`).join(' '));
  }
  return sections.join('\n\n');
}

export function describeXiaohongshuCardLabel(card: XiaohongshuCard, locale: 'en' | 'zh-CN'): string {
  const zh = locale === 'zh-CN';
  switch (card.type) {
    case 'cover_poster':
      return zh ? '封面海报' : 'Cover';
    case 'list_card':
      return zh ? '清单卡片' : 'List';
    case 'comparison_card':
      return zh ? '对比卡片' : 'Compare';
    case 'quote_card':
      return zh ? '金句卡片' : 'Quote';
    case 'steps_card':
      return zh ? '步骤卡片' : 'Steps';
    case 'stat_card':
      return zh ? '数据卡片' : 'Stats';
    case 'checklist_card':
      return zh ? '核对清单' : 'Checklist';
  }
}
