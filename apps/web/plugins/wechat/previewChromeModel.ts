/**
 * Pure-TypeScript layout model, authentic WeChat Official Account chrome palettes,
 * live streaming JSONL source projector, and budget meter helpers.
 *
 * Kept JSX-free so Node unit tests verify Mobile/PC chrome specifications, dark-mode
 * surface tokens, budget thresholds, and live JSONL projection directly.
 */

import { utf8ByteLength } from '../../lib/workspace/htmlCompileUtils.ts';
import type { LiveArtifactSnapshot } from '../../lib/workspace/liveArtifacts.ts';
import type { StudioLocale } from '../registry.ts';
import {
  WECHAT_ARTICLE_LANGUAGE,
  WECHAT_LIMITS,
  type WeChatThemePalette,
} from './articleSchema.ts';
import { splitGraphemes, toWellFormedUnicode } from './svgTextLayout.ts';

export type WeChatViewportMode = 'mobile' | 'pc';

export type WeChatPreviewTabMode =
  | 'live_react'
  | 'smil_iframe'
  | 'static_copy'
  | 'source'
  | 'split_live';

export type WeChatSourceViewKind = 'jsonl' | 'html';

export const WECHAT_VIEWPORT_WIDTHS: Readonly<Record<WeChatViewportMode, 375 | 677>> = {
  mobile: 375,
  pc: 677,
};

export const WECHAT_AUTHENTIC_FONT_STACK =
  '-apple-system-font, BlinkMacSystemFont, "Helvetica Neue", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei UI", "Microsoft YaHei", Arial, sans-serif';

export interface WeChatChromePalette {
  mode: 'light' | 'dark';
  /** Outer stage canvas for Mobile device framing. */
  mobileStageBg: string;
  /** Authentic `mp.weixin.qq.com` outer page backdrop (`#f5f5f5` light / `#111111` dark). */
  pcCanvasBg: string;
  /** Authentic WeChat article sheet background (`#ffffff` light / `#191919` dark). */
  sheetBg: string;
  sheetBorder: string;
  titleColor: string;
  /** Authentic WeChat article body ink (`#191919` light / `#d6d6d6` dark). */
  bodyColor: string;
  secondaryColor: string;
  mutedColor: string;
  subtleColor: string;
  originalBadgeBg: string;
  originalBadgeText: string;
  /** Authentic WeChat Official Account link blue (`#576b95` light / `#7d90a9` dark). */
  accountLinkColor: string;
  hairline: string;
  footerIconColor: string;
  statusBarFg: string;
  pcTopBarBg: string;
  pcTopBarText: string;
  /** High-contrast QR surface (dark modules on white quiet zone). */
  qrFg: string;
  qrBg: string;
}

export function resolveWeChatChromePalette(darkMode: boolean): WeChatChromePalette {
  if (!darkMode) {
    return {
      mode: 'light',
      mobileStageBg: '#ededed',
      pcCanvasBg: '#f5f5f5',
      sheetBg: '#ffffff',
      sheetBorder: 'rgba(0, 0, 0, 0.08)',
      titleColor: '#191919',
      bodyColor: '#191919',
      secondaryColor: '#333333',
      mutedColor: 'rgba(0, 0, 0, 0.45)',
      subtleColor: 'rgba(0, 0, 0, 0.30)',
      originalBadgeBg: 'rgba(0, 0, 0, 0.05)',
      originalBadgeText: 'rgba(0, 0, 0, 0.55)',
      accountLinkColor: '#576b95',
      hairline: 'rgba(0, 0, 0, 0.06)',
      footerIconColor: 'rgba(0, 0, 0, 0.58)',
      statusBarFg: '#191919',
      pcTopBarBg: 'rgba(255, 255, 255, 0.85)',
      pcTopBarText: 'rgba(0, 0, 0, 0.52)',
      qrFg: '#191919',
      qrBg: '#ffffff',
    };
  }
  return {
    mode: 'dark',
    mobileStageBg: '#111111',
    pcCanvasBg: '#111111',
    sheetBg: '#191919',
    sheetBorder: 'rgba(255, 255, 255, 0.09)',
    titleColor: '#e5e5e5',
    bodyColor: '#d6d6d6',
    secondaryColor: '#b8b8b8',
    mutedColor: 'rgba(255, 255, 255, 0.45)',
    subtleColor: 'rgba(255, 255, 255, 0.32)',
    originalBadgeBg: 'rgba(255, 255, 255, 0.08)',
    originalBadgeText: 'rgba(255, 255, 255, 0.55)',
    accountLinkColor: '#7d90a9',
    hairline: 'rgba(255, 255, 255, 0.08)',
    footerIconColor: 'rgba(255, 255, 255, 0.58)',
    statusBarFg: '#e5e5e5',
    pcTopBarBg: 'rgba(25, 25, 25, 0.90)',
    pcTopBarText: 'rgba(255, 255, 255, 0.52)',
    qrFg: '#191919',
    qrBg: '#ffffff',
  };
}

/**
 * Aligns each article visual theme's canvas & body ink with authentic WeChat Light (`#ffffff`/`#191919`)
 * and Dark (`#191919`/`#d6d6d6`) reading environments while preserving theme accents & hero cards.
 */
export function resolveWeChatArticleDisplayPalette(
  base: WeChatThemePalette,
  darkMode: boolean,
): WeChatThemePalette {
  if (!darkMode) {
    return {
      ...base,
      pageBg: '#ffffff',
      inkPrimary: '#191919',
      inkSecondary: '#191919',
    };
  }
  return {
    ...base,
    pageBg: '#191919',
    surfaceBg: '#232326',
    surfaceAltBg: '#272936',
    inkPrimary: '#e5e5e5',
    inkSecondary: '#d6d6d6',
    inkMuted: '#8f939e',
    border: '#343640',
    accentSoft: '#2b2e47',
    accentInk: '#c7d2fe',
  };
}

export interface WeChatPublishMetaCopy {
  originalBadge: string;
  defaultAccountName: string;
  publishDateIp: string;
  modifiedLabel: string;
  readCountLabel: string;
  previewChromeTag: string;
  pcQrHeading: string;
  pcQrSubheading: string;
  pcQrNote: string;
}

const EN_MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
] as const;

/**
 * Formats authentic WeChat Official Account publish date + IP region metadata.
 * Defaults to a deterministic reference date when `now` is omitted so SSR and client match.
 */
export function formatWeChatPublishMeta(
  locale: StudioLocale,
  now?: Date,
): WeChatPublishMetaCopy {
  const ref = now ?? new Date(Date.UTC(2026, 11, 30, 11, 0, 0));
  const year = now ? ref.getFullYear() : 2026;
  const month = now ? ref.getMonth() + 1 : 12;
  const day = now ? ref.getDate() : 30;
  const zh = locale === 'zh-CN';

  if (zh) {
    const dateStr = `${year}年${month}月${day}日`;
    return {
      originalBadge: '原创',
      defaultAccountName: '公众号原创',
      publishDateIp: `${dateStr} · 上海`,
      modifiedLabel: `修改于 ${dateStr}`,
      readCountLabel: '阅读 10万+',
      previewChromeTag: '预览示意',
      pcQrHeading: '微信扫一扫',
      pcQrSubheading: '关注该公众号',
      pcQrNote: '本地矢量示意',
    };
  }

  const enDate = `${EN_MONTHS[Math.max(0, Math.min(11, month - 1))]} ${day}, ${year}`;
  return {
    originalBadge: 'Original',
    defaultAccountName: 'Official Account',
    publishDateIp: `${enDate} · Shanghai`,
    modifiedLabel: `Modified ${enDate}`,
    readCountLabel: 'Reads 100k+',
    previewChromeTag: 'Preview chrome',
    pcQrHeading: 'Scan in WeChat',
    pcQrSubheading: 'Follow account',
    pcQrNote: 'Local SVG preview',
  };
}

export interface WeChatInteractionPreviewCounts {
  readonly like: number;
  readonly share: number;
  readonly collect: number;
  readonly wow: number;
}

export const WECHAT_PREVIEW_INTERACTION_COUNTS: WeChatInteractionPreviewCounts = {
  like: 1286,
  share: 368,
  collect: 512,
  wow: 429,
};

export interface WeChatBudgetMeter {
  charCount: number;
  maxChars: number;
  ratioPercent: number;
  tone: 'safe' | 'warning' | 'danger';
  label: string;
}

export function buildWeChatBudgetMeter(
  charCount: number,
  maxChars: number = WECHAT_LIMITS.maxContentChars,
): WeChatBudgetMeter {
  const safeCount = Math.max(0, Math.floor(charCount));
  const safeMax = Math.max(1, Math.floor(maxChars));
  const ratioPercent = Math.min(100, Math.round((safeCount / safeMax) * 100));
  const tone: WeChatBudgetMeter['tone'] =
    safeCount >= safeMax || ratioPercent >= 95
      ? 'danger'
      : safeCount >= WECHAT_LIMITS.warnContentChars || ratioPercent >= 80
        ? 'warning'
        : 'safe';
  return {
    charCount: safeCount,
    maxChars: safeMax,
    ratioPercent,
    tone,
    label: `${safeCount.toLocaleString('en-US')} / ${safeMax.toLocaleString('en-US')}`,
  };
}

export interface WeChatJsonlLineEntry {
  lineNumber: number;
  text: string;
  op: string | null;
  blockType: string | null;
  blockId: string | null;
  isPartial: boolean;
}

export interface WeChatLiveJsonlSource {
  rawText: string;
  lines: readonly WeChatJsonlLineEntry[];
  totalLines: number;
}

function inspectJsonlLineMeta(line: string): {
  op: string | null;
  blockType: string | null;
  blockId: string | null;
} {
  const trimmed = line.trim();
  if (!trimmed.startsWith('{')) {
    return { op: null, blockType: null, blockId: null };
  }
  try {
    const parsed = JSON.parse(trimmed) as Record<string, unknown>;
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return { op: null, blockType: null, blockId: null };
    }
    return {
      op: typeof parsed.op === 'string' ? parsed.op : null,
      blockType: typeof parsed.type === 'string' ? parsed.type : null,
      blockId: typeof parsed.id === 'string' ? parsed.id : null,
    };
  } catch {
    const opMatch = /"op"\s*:\s*"([a-zA-Z0-9_-]+)"/.exec(trimmed);
    const typeMatch = /"type"\s*:\s*"([a-zA-Z0-9_-]+)"/.exec(trimmed);
    const idMatch = /"id"\s*:\s*"([a-zA-Z0-9._-]+)"/.exec(trimmed);
    return {
      op: opMatch ? opMatch[1] : null,
      blockType: typeMatch ? typeMatch[1] : null,
      blockId: idMatch ? idMatch[1] : null,
    };
  }
}

/**
 * Projects the latest active `wechat-article` structured snapshot into numbered JSONL lines
 * (including any in-flight partial trailing line while streaming) for live code inspection.
 */
export function extractActiveWeChatJsonlSource(
  snapshots: readonly LiveArtifactSnapshot[],
  partialLinePreview: string,
): WeChatLiveJsonlSource {
  const matching = snapshots.filter((s) => s.language === WECHAT_ARTICLE_LANGUAGE);
  const latest = matching.length > 0 ? matching[matching.length - 1] : null;
  const baseRaw = latest ? latest.rawContent.replace(/\r\n/g, '\n').replace(/\r/g, '\n') : '';
  const rawLines = baseRaw.split('\n').filter((ln) => ln.length > 0);
  const cleanPartial = partialLinePreview.trim();

  const entries: WeChatJsonlLineEntry[] = rawLines.map((text, idx) => {
    const meta = inspectJsonlLineMeta(text);
    const isLastRaw = idx === rawLines.length - 1;
    const isPartial = Boolean(cleanPartial && isLastRaw && text.trim() === cleanPartial);
    return {
      lineNumber: idx + 1,
      text,
      op: meta.op,
      blockType: meta.blockType,
      blockId: meta.blockId,
      isPartial,
    };
  });

  if (
    cleanPartial &&
    (entries.length === 0 || entries[entries.length - 1].text.trim() !== cleanPartial)
  ) {
    const meta = inspectJsonlLineMeta(cleanPartial);
    entries.push({
      lineNumber: entries.length + 1,
      text: cleanPartial,
      op: meta.op,
      blockType: meta.blockType,
      blockId: meta.blockId,
      isPartial: true,
    });
  }

  return {
    rawText: entries.map((e) => e.text).join('\n'),
    lines: entries,
    totalLines: entries.length,
  };
}

const QR_PREVIEW_PREFIX = 'WECHAT-PREVIEW:';
const QR_PREVIEW_FALLBACK = 'WECHAT-PREVIEW:OFFICIAL-ACCOUNT';
/** Strictly below CAP-05 `qrSvg.ts` Version 10 capacity (213 UTF-8 bytes). */
const MAX_QR_PREVIEW_PAYLOAD_UTF8_BYTES = 200;

/**
 * Builds an offline, non-URL plain-text preview label for the local SVG QR widget
 * in PC mode (encoded via `CAP-05` `encodeQrMatrix` with zero external URLs/images).
 * Enforces both grapheme-boundary safety and a strict UTF-8 byte cap (`<= 200` bytes)
 * so ZWJ emoji clusters can never exceed the QR Version 10 byte ceiling.
 */
export function buildWeChatPreviewQrPayload(accountName: string): string {
  const cleaned = toWellFormedUnicode(accountName).replace(/[\r\n\t]+/g, ' ').trim();
  if (!cleaned) return QR_PREVIEW_FALLBACK;

  let acc = '';
  let graphemeCount = 0;
  for (const g of splitGraphemes(cleaned)) {
    if (graphemeCount >= 24) break;
    const candidate = `${QR_PREVIEW_PREFIX}${acc}${g}`;
    if (utf8ByteLength(candidate) > MAX_QR_PREVIEW_PAYLOAD_UTF8_BYTES) break;
    acc += g;
    graphemeCount += 1;
  }
  return acc ? `${QR_PREVIEW_PREFIX}${acc}` : QR_PREVIEW_FALLBACK;
}
