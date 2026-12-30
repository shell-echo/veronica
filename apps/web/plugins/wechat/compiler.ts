/**
 * Deterministic WeChat Official Account HTML/CSS/SVG Compiler + AST-Level Static Degrader.
 *
 * Enforces WeChat Official Account platform & plugin_spec.html invariants by construction:
 * - Zero `<script>`, `<style>`, `@keyframes`, `id`, `!important`, `font-family`, `caret-color`,
 *   `<foreignObject>`, `opacity:0` img overlays, negative margins, or `<pre>` prose blocks.
 * - All SMIL animations are self-contained children using `begin="touchstart; click"` + `fill="freeze"`,
 *   restricted strictly to allowlisted visual attributes with bounded values (never `href` / `url()`).
 * - Text never sits over `linear-gradient` backgrounds (gradients used strictly on text-free bars).
 * - Swipe decks carry official `data-ignore-width="1"`; SVG expanders carry official
 *   `data-role="absolute-layout" data-mode="svg"` semantics.
 * - AST-level static degradation converts interactive blocks into 100% readable static cards so
 *   zero-config rich-text copy-paste into WeChat MP Editor never hides content.
 */

import {
  escHtml,
  escMultiline,
  estimateHtmlMaxDepth,
  utf8ByteLength,
} from '../../lib/workspace/htmlCompileUtils.ts';
import {
  WECHAT_THEMES,
  computeChartBarMetrics,
  isInteractiveWeChatBlock,
  type CalloutBlock,
  type CtaBlock,
  type DividerBlock,
  type ExpandDrawerBlock,
  type FlipCardBlock,
  type HeadingBlock,
  type HeroBlock,
  type ParagraphBlock,
  type QuizCardBlock,
  type StatGridBlock,
  type SvgChartBlock,
  type SwipeDeckBlock,
  type TimelineBlock,
  type WeChatArticleAst,
  type WeChatBlock,
  type WeChatThemePalette,
} from './articleSchema.ts';
import {
  computeBadgeLayout,
  layoutSvgText,
  measureTextUnits,
} from './svgTextLayout.ts';

export type WeChatCompileMode = 'interactive' | 'static';

export interface WeChatCompilationResult {
  html: string;
  staticHtml: string;
  plainText: string;
  charCount: number;
  utf8Bytes: number;
  staticCharCount: number;
  /** Number of blocks that actually rendered as live interactive SMIL/swipe in `html`. */
  interactiveBlockCount: number;
  /** Block IDs of interactive AST blocks that auto-degraded to lossless static HTML due to overflow. */
  degradedInteractiveBlockIds: readonly string[];
  /** True iff compiled `html` actually contains any SMIL animation tag (`<animate>` / `<animateTransform>` / `<set>`). */
  hasSmilAnimation: boolean;
  /** True iff compiled `html` actually contains click-triggered SMIL interaction (`begin="...click..."`). */
  hasClickSmil: boolean;
  /** True iff compiled `html` contains a horizontal swipe deck (`data-ignore-width="1"`). */
  hasSwipeInteraction: boolean;
  totalBlocks: number;
  maxDomDepth: number;
}

export { estimateHtmlMaxDepth };

/**
 * Shared static-mode badge resolver so React preview (`static_copy` tab) and compiled
 * `staticHtml` never show misleading "点击翻卡" prompts on non-clickable static cards.
 */
export function resolveStaticFlipBadge(rawBadge?: string): string {
  const trimmed = (rawBadge || '').trim();
  if (!trimmed || /点击|翻卡|轻触|tap|click|flip/i.test(trimmed)) {
    return '互动要点';
  }
  return trimmed;
}

const GENERIC_STATIC_HINT_RE = /^(?:轻触卡片揭晓答案\s*→?|点击展开深度解析\s*↓?|轻触展开\s*↓?|轻触揭晓\s*→?|点击查看(?:详情|答案)?)$/i;

/**
 * Preserve substantive custom `frontHint` / `hint` copy during static rendering & plain-text
 * fallback, dropping only generic click-instruction defaults that would mislead static readers.
 */
export function resolveStaticPreservedHint(rawHint?: string): string | null {
  const trimmed = (rawHint || '').trim();
  if (!trimmed || GENERIC_STATIC_HINT_RE.test(trimmed)) return null;
  return trimmed;
}

function renderSvgTextLines(
  lines: readonly string[],
  options: {
    x: number;
    startBaselineY: number;
    lineHeight: number;
    fontSize: number;
    fill: string;
    fontWeight?: string;
    textAnchor?: 'start' | 'middle' | 'end';
  },
): string {
  const weightAttr = options.fontWeight ? ` font-weight="${options.fontWeight}"` : '';
  const anchorAttr = options.textAnchor && options.textAnchor !== 'start' ? ` text-anchor="${options.textAnchor}"` : '';
  return lines
    .map(
      (ln, idx) =>
        `<text x="${options.x}" y="${options.startBaselineY + idx * options.lineHeight}" font-size="${options.fontSize}"${weightAttr}${anchorAttr} fill="${options.fill}">${escHtml(ln)}</text>`,
    )
    .join('');
}

function renderHero(block: HeroBlock, t: WeChatThemePalette, mode: WeChatCompileMode): string {
  const kicker = block.kicker ? escHtml(block.kicker) : '';
  const headline = escHtml(block.headline);
  const subtitle = block.subtitle ? escHtml(block.subtitle) : '';
  const badge = block.badge ? escHtml(block.badge) : '';

  const pulseAnim =
    mode === 'interactive'
      ? '<animate attributeName="opacity" values="0.35;0.95;0.35" dur="3.2s" repeatCount="3" fill="freeze"/>'
      : '';
  const barAnim =
    mode === 'interactive'
      ? '<animate attributeName="width" from="32" to="148" dur="0.9s" begin="0.1s" fill="freeze"/>'
      : '';

  // Pure text-free decorative vector top strip (spec 4.1.3 & 4.4 safe)
  const decorSvg = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 44" style="display:block;width:100%;height:auto;" role="img" aria-label="头图装饰">',
    `<rect x="0" y="0" width="600" height="44" fill="${t.heroBg}"/>`,
    `<rect x="24" y="18" width="148" height="4" rx="2" fill="${t.heroAccent}">${barAnim}</rect>`,
    `<circle cx="556" cy="20" r="6" fill="${t.heroAccent}" opacity="0.85">${pulseAnim}</circle>`,
    `<circle cx="534" cy="20" r="3" fill="${t.heroMuted}" opacity="0.55"/>`,
    '</svg>',
  ].join('');

  return [
    `<section style="margin:0 0 22px 0;border-radius:16px;overflow:hidden;background-color:${t.heroBg};">`,
    decorSvg,
    '<section style="padding:8px 22px 24px 22px;">',
    kicker || badge
      ? `<p style="margin:0 0 10px 0;font-size:12px;line-height:1.5;letter-spacing:1.4px;color:${t.heroMuted};">${kicker}${kicker && badge ? ' · ' : ''}${badge ? `<span style="padding:2px 8px;border-radius:999px;background-color:${t.accent};color:#ffffff;font-size:11px;">${badge}</span>` : ''}</p>`
      : '',
    `<p style="margin:0;font-size:24px;line-height:1.38;font-weight:700;color:${t.heroInk};">${headline}</p>`,
    subtitle
      ? `<p style="margin:12px 0 0 0;font-size:14px;line-height:1.7;color:${t.heroMuted};">${subtitle}</p>`
      : '',
    '</section>',
    `<section style="height:4px;overflow:hidden;background-image:${t.accentBarGradient};"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 4" style="display:block;width:100%;height:4px;" role="presentation"><rect x="0" y="0" width="600" height="4" fill="none"/></svg></section>`,
    '</section>',
  ].join('');
}

function renderHeading(block: HeadingBlock, t: WeChatThemePalette): string {
  const num = block.number ? escHtml(block.number) : '';
  const text = escHtml(block.text);
  const subtitle = block.subtitle ? escHtml(block.subtitle) : '';
  if (block.level === 2) {
    return [
      `<section style="margin:22px 0 10px 0;padding-left:10px;border-left:3px solid ${t.accent};">`,
      `<p style="margin:0;font-size:17px;line-height:1.5;font-weight:700;color:${t.inkPrimary};">${num ? `${num} ` : ''}${text}</p>`,
      subtitle ? `<p style="margin:4px 0 0 0;font-size:13px;line-height:1.6;color:${t.inkMuted};">${subtitle}</p>` : '',
      '</section>',
    ].join('');
  }
  return [
    '<section style="margin:28px 0 14px 0;">',
    num
      ? `<p style="margin:0 0 6px 0;font-size:12px;line-height:1.4;font-weight:700;letter-spacing:1.5px;color:${t.accent};">${num}</p>`
      : '',
    `<p style="margin:0;font-size:20px;line-height:1.45;font-weight:700;color:${t.inkPrimary};">${text}</p>`,
    subtitle ? `<p style="margin:6px 0 0 0;font-size:13px;line-height:1.6;color:${t.inkMuted};">${subtitle}</p>` : '',
    `<section style="margin:10px 0 0 0;width:44px;height:3px;border-radius:2px;overflow:hidden;background-color:${t.accent};"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 3" style="display:block;width:44px;height:3px;" role="presentation"><rect x="0" y="0" width="44" height="3" fill="none"/></svg></section>`,
    '</section>',
  ].join('');
}

function renderParagraph(block: ParagraphBlock, t: WeChatThemePalette): string {
  const align = block.align ?? 'left';
  const fontSize = block.lead ? '16px' : '15px';
  const color = block.lead ? t.inkPrimary : t.inkSecondary;
  const weight = block.lead ? '500' : '400';
  return `<p style="margin:0 0 15px 0;font-size:${fontSize};line-height:1.8;font-weight:${weight};text-align:${align};color:${color};letter-spacing:0.3px;">${escMultiline(block.text)}</p>`;
}

function renderCallout(block: CalloutBlock, t: WeChatThemePalette): string {
  const borderColor =
    block.tone === 'warning' ? '#d97706' : block.tone === 'tip' ? t.accentAlt : t.accent;
  const bg = block.tone === 'quote' ? t.surfaceBg : t.surfaceAltBg;
  const title = block.title ? escHtml(block.title) : '';
  return [
    `<section style="margin:18px 0;padding:14px 16px;border-radius:12px;border-left:4px solid ${borderColor};background-color:${bg};">`,
    title
      ? `<p style="margin:0 0 6px 0;font-size:14px;line-height:1.5;font-weight:700;color:${t.inkPrimary};">${title}</p>`
      : '',
    `<p style="margin:0;font-size:14px;line-height:1.75;color:${t.inkSecondary};">${escMultiline(block.body)}</p>`,
    '</section>',
  ].join('');
}

function renderStatGrid(block: StatGridBlock, t: WeChatThemePalette): string {
  const cols = block.items.length === 1 ? '100%' : block.items.length === 2 ? '48%' : '31%';
  const cells = block.items
    .map((it) =>
      [
        `<section style="flex:1 1 ${cols};min-width:96px;padding:12px;border-radius:12px;border:1px solid ${t.border};background-color:${t.surfaceBg};box-sizing:border-box;">`,
        `<p style="margin:0;font-size:21px;line-height:1.3;font-weight:700;color:${t.accent};">${escHtml(it.value)}</p>`,
        `<p style="margin:6px 0 0 0;font-size:12px;line-height:1.5;font-weight:600;color:${t.inkPrimary};">${escHtml(it.label)}</p>`,
        it.note ? `<p style="margin:4px 0 0 0;font-size:11px;line-height:1.5;color:${t.inkMuted};">${escHtml(it.note)}</p>` : '',
        '</section>',
      ].join(''),
    )
    .join('');
  return `<section style="margin:18px 0;display:flex;flex-wrap:wrap;gap:10px;">${cells}</section>`;
}

function renderSvgChartStaticHtml(block: SvgChartBlock, t: WeChatThemePalette): string {
  const metrics = computeChartBarMetrics(block);
  const rows = metrics
    .map((m) => {
      const fill = m.highlight ? t.accent : t.accentAlt;
      const barHtml =
        m.ratio > 0
          ? `<section style="width:${m.displayPercent}%;height:10px;border-radius:5px;background-color:${fill};"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 10" style="display:block;width:100%;height:10px;" role="presentation"><rect x="0" y="0" width="100" height="10" fill="none"/></svg></section>`
          : '';
      return [
        '<section style="margin:10px 0 0 0;">',
        `<p style="margin:0 0 4px 0;font-size:14px;line-height:1.5;font-weight:600;color:${t.inkPrimary};">${escHtml(m.label)}</p>`,
        `<p style="margin:0 0 6px 0;font-size:13px;line-height:1.4;font-weight:700;color:${t.inkPrimary};">${escHtml(m.formattedValue)}</p>`,
        `<section style="height:10px;border-radius:5px;overflow:hidden;background-color:${t.border};">${barHtml}</section>`,
        '</section>',
      ].join('');
    })
    .join('');
  return [
    `<section style="margin:18px 0;padding:16px;border-radius:14px;border:1px solid ${t.border};background-color:${t.surfaceBg};">`,
    block.title
      ? `<p style="margin:0 0 8px 0;font-size:15px;line-height:1.5;font-weight:700;color:${t.inkPrimary};">${escHtml(block.title)}</p>`
      : '',
    rows,
    '</section>',
  ].join('');
}

function renderSvgChart(block: SvgChartBlock, t: WeChatThemePalette, mode: WeChatCompileMode): string {
  const metrics = computeChartBarMetrics(block);
  const padX = 28;
  const innerW = 560 - padX * 2;
  const barMaxW = innerW;
  const titleFont = 24;
  const labelFont = 22;
  const valueFont = 22;

  const titleLayout = block.title
    ? layoutSvgText(block.title, {
        maxLineUnits: Math.floor(innerW / titleFont),
        maxLines: 2,
        fontSize: titleFont,
        lineHeightRatio: 1.4,
      })
    : null;
  if (titleLayout?.overflow) {
    return renderSvgChartStaticHtml(block, t);
  }

  let cursorY = 26;
  let titleNodes = '';
  if (titleLayout && titleLayout.lineCount > 0) {
    titleNodes = renderSvgTextLines(titleLayout.lines, {
      x: padX,
      startBaselineY: cursorY + Math.round(titleFont * 0.85),
      lineHeight: titleLayout.lineHeight,
      fontSize: titleFont,
      fontWeight: '700',
      fill: t.inkPrimary,
    });
    cursorY += titleLayout.height + 16;
  }

  const rowNodes: string[] = [];
  for (const m of metrics) {
    const valWidthPx = Math.ceil(measureTextUnits(m.formattedValue) * valueFont) + 22;
    const useStacked = valWidthPx > 220;

    let labelSvg = '';
    let valueSvg = '';
    let barY = 0;

    if (useStacked) {
      const labelLayout = layoutSvgText(m.label, {
        maxLineUnits: Math.floor(innerW / labelFont),
        maxLines: 3,
        fontSize: labelFont,
        lineHeightRatio: 1.38,
      });
      const valLayout = layoutSvgText(m.formattedValue, {
        maxLineUnits: Math.floor(innerW / valueFont),
        maxLines: 2,
        fontSize: valueFont,
        lineHeightRatio: 1.38,
      });
      if (labelLayout.overflow || valLayout.overflow) {
        return renderSvgChartStaticHtml(block, t);
      }
      labelSvg = renderSvgTextLines(labelLayout.lines, {
        x: padX,
        startBaselineY: cursorY + Math.round(labelFont * 0.85),
        lineHeight: labelLayout.lineHeight,
        fontSize: labelFont,
        fontWeight: '600',
        fill: t.inkPrimary,
      });
      const valTopY = cursorY + labelLayout.height + 6;
      valueSvg = renderSvgTextLines(valLayout.lines, {
        x: padX,
        startBaselineY: valTopY + Math.round(valueFont * 0.85),
        lineHeight: valLayout.lineHeight,
        fontSize: valueFont,
        fontWeight: '700',
        fill: t.inkPrimary,
      });
      barY = valTopY + valLayout.height + 10;
    } else {
      const availLabelPx = Math.max(180, innerW - valWidthPx);
      const labelLayout = layoutSvgText(m.label, {
        maxLineUnits: Math.max(6, Math.floor(availLabelPx / labelFont)),
        maxLines: 2,
        fontSize: labelFont,
        lineHeightRatio: 1.36,
      });
      if (labelLayout.overflow) {
        return renderSvgChartStaticHtml(block, t);
      }
      const labelBaselineY = cursorY + Math.round(labelFont * 0.85);
      labelSvg = renderSvgTextLines(labelLayout.lines, {
        x: padX,
        startBaselineY: labelBaselineY,
        lineHeight: labelLayout.lineHeight,
        fontSize: labelFont,
        fontWeight: '600',
        fill: t.inkPrimary,
      });
      // Use `inkPrimary` for value labels so all 4 themes exceed WCAG AA (>= 10:1) on `surfaceBg`
      valueSvg = `<text x="${560 - padX}" y="${labelBaselineY}" font-size="${valueFont}" font-weight="700" text-anchor="end" fill="${t.inkPrimary}">${escHtml(m.formattedValue)}</text>`;
      barY = cursorY + Math.max(labelLayout.height, Math.round(labelFont * 1.36)) + 10;
    }

    const fill = m.highlight ? t.accent : t.accentAlt;
    const barW = m.ratio <= 0 ? 0 : Math.max(4, Math.round(barMaxW * m.ratio));
    const anim =
      mode === 'interactive' && barW > 0
        ? `<animate attributeName="width" from="0" to="${barW}" dur="0.75s" begin="0.1s" fill="freeze"/>`
        : '';
    const barFillSvg =
      barW > 0
        ? `<rect x="${padX}" y="${barY}" width="${barW}" height="14" rx="7" fill="${fill}">${anim}</rect>`
        : '';

    rowNodes.push(
      [
        labelSvg,
        valueSvg,
        `<rect x="${padX}" y="${barY}" width="${barMaxW}" height="14" rx="7" fill="${t.border}"/>`,
        barFillSvg,
      ].join(''),
    );
    cursorY = barY + 14 + 22;
  }

  const svgH = Math.max(110, cursorY + 6);
  if (svgH > 760) {
    return renderSvgChartStaticHtml(block, t);
  }
  const svg = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 ${svgH}" style="display:block;width:100%;height:auto;" role="img" aria-label="${escHtml(block.title || '数据图表')}">`,
    `<rect x="1" y="1" width="558" height="${svgH - 2}" rx="16" fill="${t.surfaceBg}" stroke="${t.border}" stroke-width="2"/>`,
    titleNodes,
    rowNodes.join(''),
    '</svg>',
  ].join('');

  // Outer section provides spacing only; SVG owns background & border uniformly for Dark Mode parity
  return `<section style="margin:18px 0;">${svg}</section>`;
}

function renderFlipCardStaticHtml(block: FlipCardBlock, t: WeChatThemePalette): string {
  const staticBadge = resolveStaticFlipBadge(block.frontBadge);
  const preservedHint = resolveStaticPreservedHint(block.frontHint);
  return [
    `<section style="margin:18px 0;border-radius:14px;border:1px solid ${t.border};overflow:hidden;background-color:${t.surfaceBg};">`,
    `<section style="padding:14px 16px;background-color:${t.heroBg};">`,
    `<p style="margin:0;font-size:11px;line-height:1.4;color:${t.heroMuted};">${escHtml(staticBadge)}</p>`,
    `<p style="margin:6px 0 0 0;font-size:16px;line-height:1.5;font-weight:700;color:${t.heroInk};">${escHtml(block.frontTitle)}</p>`,
    preservedHint
      ? `<p style="margin:6px 0 0 0;font-size:12px;line-height:1.5;color:${t.heroMuted};">${escMultiline(preservedHint)}</p>`
      : '',
    '</section>',
    '<section style="padding:14px 16px;">',
    `<p style="margin:0 0 6px 0;font-size:12px;line-height:1.4;font-weight:700;color:${t.accent};">${escHtml(block.backBadge || '揭晓答案')} · ${escHtml(block.backTitle)}</p>`,
    `<p style="margin:0;font-size:14px;line-height:1.75;color:${t.inkSecondary};">${escMultiline(block.backBody)}</p>`,
    '</section>',
    '</section>',
  ].join('');
}

interface RenderedBlockResult {
  html: string;
  interactiveActive: boolean;
  degradedToStatic: boolean;
}

function renderFlipCard(
  block: FlipCardBlock,
  t: WeChatThemePalette,
  mode: WeChatCompileMode,
): RenderedBlockResult {
  // AST-level lossless static degradation for static copy / legacy editors
  if (mode === 'static') {
    return {
      html: renderFlipCardStaticHtml(block, t),
      interactiveActive: false,
      degradedToStatic: false,
    };
  }

  // Mobile-calibrated SVG typography (560 coords ≈ 0.57x on 320px phone -> ~12.5-16px CSS)
  const frontBadge = computeBadgeLayout(block.frontBadge || '点击翻卡', {
    fontSize: 18,
    padX: 20,
    minWidth: 112,
    maxWidth: 280,
  });
  const frontTitle = layoutSvgText(block.frontTitle, {
    maxLineUnits: 17,
    maxLines: 3,
    fontSize: 28,
    lineHeightRatio: 1.42,
  });
  const frontHint = layoutSvgText(block.frontHint || '轻触卡片揭晓答案 →', {
    maxLineUnits: 23,
    maxLines: 2,
    fontSize: 20,
    lineHeightRatio: 1.4,
  });

  const backBadge = computeBadgeLayout(block.backBadge || '揭晓', {
    fontSize: 18,
    padX: 18,
    minWidth: 88,
    maxWidth: 240,
  });
  const backTitle = layoutSvgText(block.backTitle, {
    maxLineUnits: 19,
    maxLines: 3,
    fontSize: 26,
    lineHeightRatio: 1.4,
  });
  const backBody = layoutSvgText(block.backBody, {
    maxLineUnits: 22,
    maxLines: 7,
    fontSize: 22,
    lineHeightRatio: 1.52,
  });

  const badgeH = 34;
  const frontContentH = badgeH + 22 + frontTitle.height + 20 + frontHint.height;
  const frontH = 34 + frontContentH + 34;
  const backH = 26 + badgeH + 20 + backTitle.height + 14 + backBody.height + 28;
  const cardH = Math.max(228, frontH, backH);

  // Graceful lossless fallback: never silently truncate prose, badges, hints, or emit a multi-screen cover
  if (
    frontBadge.truncated ||
    backBadge.truncated ||
    frontTitle.overflow ||
    frontHint.overflow ||
    backTitle.overflow ||
    backBody.overflow ||
    cardH > 540 ||
    backH - frontH > 260
  ) {
    return {
      html: renderFlipCardStaticHtml(block, t),
      interactiveActive: false,
      degradedToStatic: true,
    };
  }

  const backBadgeY = 26;
  const backTitleStartY = backBadgeY + badgeH + 20 + Math.round(26 * 0.85);
  const backBodyStartY = backBadgeY + badgeH + 20 + backTitle.height + 14 + Math.round(22 * 0.85);

  const frontStartY = Math.round((cardH - frontContentH) / 2);
  const frontBadgeX = Math.round((560 - frontBadge.width) / 2);
  const frontTitleStartY = frontStartY + badgeH + 22 + Math.round(28 * 0.85);
  const frontHintStartY = frontStartY + badgeH + 22 + frontTitle.height + 20 + Math.round(20 * 0.85);

  const svg = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 ${cardH}" style="display:block;width:100%;height:auto;" role="img" aria-label="${escHtml(block.frontTitle)}">`,
    // Back layer (revealed after click)
    `<rect x="1" y="1" width="558" height="${cardH - 2}" rx="16" fill="${t.surfaceAltBg}" stroke="${t.border}" stroke-width="2"/>`,
    `<rect x="28" y="${backBadgeY}" width="${backBadge.width}" height="${badgeH}" rx="17" fill="${t.accent}"/>`,
    `<text x="${28 + Math.round(backBadge.width / 2)}" y="${backBadgeY + 23}" text-anchor="middle" font-size="18" font-weight="700" fill="#ffffff">${escHtml(backBadge.text)}</text>`,
    renderSvgTextLines(backTitle.lines, {
      x: 28,
      startBaselineY: backTitleStartY,
      lineHeight: backTitle.lineHeight,
      fontSize: 26,
      fontWeight: '700',
      fill: t.inkPrimary,
    }),
    renderSvgTextLines(backBody.lines, {
      x: 28,
      startBaselineY: backBodyStartY,
      lineHeight: backBody.lineHeight,
      fontSize: 22,
      fill: t.inkSecondary,
    }),
    // Front cover layer (verified WeChat MP self-contained SMIL click trigger, zero IDs)
    '<g opacity="1">',
    `<rect x="1" y="1" width="558" height="${cardH - 2}" rx="16" fill="${t.heroBg}"/>`,
    `<rect x="${frontBadgeX}" y="${frontStartY}" width="${frontBadge.width}" height="${badgeH}" rx="17" fill="${t.accent}"/>`,
    `<text x="280" y="${frontStartY + 23}" text-anchor="middle" font-size="18" font-weight="700" fill="#ffffff">${escHtml(frontBadge.text)}</text>`,
    renderSvgTextLines(frontTitle.lines, {
      x: 280,
      startBaselineY: frontTitleStartY,
      lineHeight: frontTitle.lineHeight,
      fontSize: 28,
      fontWeight: '700',
      textAnchor: 'middle',
      fill: t.heroInk,
    }),
    renderSvgTextLines(frontHint.lines, {
      x: 280,
      startBaselineY: frontHintStartY,
      lineHeight: frontHint.lineHeight,
      fontSize: 20,
      textAnchor: 'middle',
      fill: t.heroMuted,
    }),
    '<animate attributeName="opacity" from="1" to="0" dur="0.45s" begin="touchstart; click" fill="freeze"/>',
    '<set attributeName="visibility" to="hidden" begin="touchstart+0.45s; click+0.45s" fill="freeze"/>',
    '</g>',
    '</svg>',
  ].join('');

  return {
    html: `<section style="margin:18px 0;">${svg}</section>`,
    interactiveActive: true,
    degradedToStatic: false,
  };
}

function renderExpandDrawerStaticHtml(block: ExpandDrawerBlock, t: WeChatThemePalette): string {
  const hasDistinctTitle = Boolean(block.expandedTitle && block.expandedTitle.trim() && block.expandedTitle.trim() !== block.prompt.trim());
  const preservedHint = resolveStaticPreservedHint(block.hint);
  return [
    `<section style="margin:18px 0;padding:16px;border-radius:14px;border:1px solid ${t.border};background-color:${t.surfaceBg};">`,
    `<p style="margin:0 0 6px 0;font-size:15px;line-height:1.5;font-weight:700;color:${t.accent};">${escHtml(block.prompt)}</p>`,
    preservedHint
      ? `<p style="margin:0 0 6px 0;font-size:12px;line-height:1.5;color:${t.inkMuted};">${escMultiline(preservedHint)}</p>`
      : '',
    hasDistinctTitle
      ? `<p style="margin:0 0 6px 0;font-size:14px;line-height:1.5;font-weight:700;color:${t.inkPrimary};">${escHtml(block.expandedTitle!)}</p>`
      : '',
    `<p style="margin:0;font-size:14px;line-height:1.78;color:${t.inkSecondary};">${escMultiline(block.expandedBody)}</p>`,
    '</section>',
  ].join('');
}

function renderExpandDrawer(
  block: ExpandDrawerBlock,
  t: WeChatThemePalette,
  mode: WeChatCompileMode,
): RenderedBlockResult {
  if (mode === 'static') {
    return {
      html: renderExpandDrawerStaticHtml(block, t),
      interactiveActive: false,
      degradedToStatic: false,
    };
  }

  const promptLayout = layoutSvgText(block.prompt, {
    maxLineUnits: 18,
    maxLines: 3,
    fontSize: 26,
    lineHeightRatio: 1.42,
  });
  const hintLayout = layoutSvgText(block.hint || '点击展开深度解析 ↓', {
    maxLineUnits: 23,
    maxLines: 2,
    fontSize: 20,
    lineHeightRatio: 1.4,
  });
  const titleLayout = layoutSvgText(block.expandedTitle || block.prompt, {
    maxLineUnits: 19,
    maxLines: 3,
    fontSize: 26,
    lineHeightRatio: 1.4,
  });
  const bodyLayout = layoutSvgText(block.expandedBody, {
    maxLineUnits: 22,
    maxLines: 9,
    fontSize: 22,
    lineHeightRatio: 1.52,
  });

  const frontContentH = promptLayout.height + 18 + hintLayout.height;
  const frontH = 34 + frontContentH + 34;
  const backH = 28 + titleLayout.height + 8 + 26 + 14 + bodyLayout.height + 28;
  const expandedH = Math.max(210, frontH, backH);

  // Graceful overflow fallback: preserve 100% of prompt, title, hint, and long drawer body as readable HTML
  if (
    promptLayout.overflow ||
    hintLayout.overflow ||
    titleLayout.overflow ||
    bodyLayout.overflow ||
    expandedH > 620
  ) {
    return {
      html: renderExpandDrawerStaticHtml(block, t),
      interactiveActive: false,
      degradedToStatic: true,
    };
  }

  const titleStartY = 28 + Math.round(26 * 0.85);
  const subHintY = 28 + titleLayout.height + 8 + 18;
  const bodyStartY = 28 + titleLayout.height + 8 + 26 + 14 + Math.round(22 * 0.85);

  const frontStartY = Math.round((expandedH - frontContentH) / 2);
  const promptStartY = frontStartY + Math.round(26 * 0.85);
  const hintStartY = frontStartY + promptLayout.height + 18 + Math.round(20 * 0.85);

  const svg = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 ${expandedH}" style="display:block;width:100%;height:auto;" role="img" aria-label="${escHtml(block.prompt)}">`,
    `<rect x="1" y="1" width="558" height="${expandedH - 2}" rx="16" fill="${t.surfaceBg}" stroke="${t.border}" stroke-width="2"/>`,
    renderSvgTextLines(titleLayout.lines, {
      x: 28,
      startBaselineY: titleStartY,
      lineHeight: titleLayout.lineHeight,
      fontSize: 26,
      fontWeight: '700',
      fill: t.inkPrimary,
    }),
    `<text x="28" y="${subHintY}" font-size="18" font-weight="600" fill="${t.accent}">已展开详情</text>`,
    renderSvgTextLines(bodyLayout.lines, {
      x: 28,
      startBaselineY: bodyStartY,
      lineHeight: bodyLayout.lineHeight,
      fontSize: 22,
      fill: t.inkSecondary,
    }),
    // Collapsible curtain overlays detail until clicked (zero IDs, spec 1.7 compliant)
    '<g opacity="1">',
    `<rect x="1" y="1" width="558" height="${expandedH - 2}" rx="16" fill="${t.surfaceAltBg}" stroke="${t.accent}" stroke-width="2"/>`,
    renderSvgTextLines(promptLayout.lines, {
      x: 280,
      startBaselineY: promptStartY,
      lineHeight: promptLayout.lineHeight,
      fontSize: 26,
      fontWeight: '700',
      textAnchor: 'middle',
      fill: t.inkPrimary,
    }),
    renderSvgTextLines(hintLayout.lines, {
      x: 280,
      startBaselineY: hintStartY,
      lineHeight: hintLayout.lineHeight,
      fontSize: 20,
      fontWeight: '600',
      textAnchor: 'middle',
      fill: t.accent,
    }),
    '<animate attributeName="opacity" from="1" to="0" dur="0.4s" begin="touchstart; click" fill="freeze"/>',
    '<set attributeName="visibility" to="hidden" begin="touchstart+0.4s; click+0.4s" fill="freeze"/>',
    '</g>',
    '</svg>',
  ].join('');

  return {
    html: `<section data-role="absolute-layout" data-mode="svg" style="margin:18px 0;">${svg}</section>`,
    interactiveActive: true,
    degradedToStatic: false,
  };
}

function renderQuizCardStaticHtml(block: QuizCardBlock, t: WeChatThemePalette): string {
  const optsHtml = block.options
    .map((opt, idx) => {
      const prefix = String.fromCharCode(65 + idx);
      const bg = opt.isCorrect ? t.accentSoft : t.pageBg;
      const border = opt.isCorrect ? t.accent : t.border;
      return [
        `<section style="margin:8px 0;padding:10px 12px;border-radius:10px;border:1px solid ${border};background-color:${bg};">`,
        `<p style="margin:0;font-size:14px;line-height:1.5;font-weight:600;color:${t.inkPrimary};">${prefix}. ${escHtml(opt.label)}${opt.isCorrect ? ' ✓' : ''}</p>`,
        `<p style="margin:4px 0 0 0;font-size:12px;line-height:1.6;color:${t.inkMuted};">${escHtml(opt.feedback)}</p>`,
        '</section>',
      ].join('');
    })
    .join('');
  return [
    `<section style="margin:18px 0;padding:16px;border-radius:14px;border:1px solid ${t.border};background-color:${t.surfaceBg};">`,
    `<p style="margin:0 0 10px 0;font-size:15px;line-height:1.55;font-weight:700;color:${t.inkPrimary};">互动小测 · ${escHtml(block.question)}</p>`,
    optsHtml,
    block.explanation
      ? `<p style="margin:10px 0 0 0;padding-top:10px;border-top:1px dashed ${t.border};font-size:13px;line-height:1.65;color:${t.inkSecondary};">总解析：${escHtml(block.explanation)}</p>`
      : '',
    '</section>',
  ].join('');
}

function renderQuizCard(
  block: QuizCardBlock,
  t: WeChatThemePalette,
  mode: WeChatCompileMode,
): RenderedBlockResult {
  if (mode === 'static') {
    return {
      html: renderQuizCardStaticHtml(block, t),
      interactiveActive: false,
      degradedToStatic: false,
    };
  }

  const optLayouts = block.options.map((opt, idx) => {
    const prefix = String.fromCharCode(65 + idx);
    const frontLabel = layoutSvgText(`${prefix}. ${opt.label}`, {
      maxLineUnits: 19,
      maxLines: 2,
      fontSize: 22,
      lineHeightRatio: 1.38,
    });
    const resLabel = layoutSvgText(`${prefix}. ${opt.label}${opt.isCorrect ? ' · 正确' : ''}`, {
      maxLineUnits: 22,
      maxLines: 2,
      fontSize: 22,
      lineHeightRatio: 1.38,
    });
    const resFeedback = layoutSvgText(opt.feedback, {
      maxLineUnits: 24,
      maxLines: 3,
      fontSize: 20,
      lineHeightRatio: 1.45,
    });
    const frontH = 22 + frontLabel.height + 22;
    const resH = 18 + resLabel.height + 10 + resFeedback.height + 18;
    const optH = Math.max(84, frontH, resH);
    const overflow = frontLabel.overflow || resLabel.overflow || resFeedback.overflow || optH > 260;
    return { opt, frontLabel, resLabel, resFeedback, optH, overflow };
  });

  // If any option overflows safe SVG bounds, degrade entire quiz cleanly to static HTML
  if (optLayouts.some((l) => l.overflow)) {
    return {
      html: renderQuizCardStaticHtml(block, t),
      interactiveActive: false,
      degradedToStatic: true,
    };
  }

  const optSvgs = optLayouts
    .map(({ opt, frontLabel, resLabel, resFeedback, optH }) => {
      const resultBg = opt.isCorrect ? t.accentSoft : '#fef3c7';
      const resultStroke = opt.isCorrect ? t.accent : '#d97706';
      const resultInk = opt.isCorrect ? t.accentInk : '#92400e';
      const resLabelStartY = 18 + Math.round(22 * 0.85);
      const resFeedbackStartY = 18 + resLabel.height + 10 + Math.round(20 * 0.85);
      const frontStartY = Math.round((optH - frontLabel.height) / 2) + Math.round(22 * 0.85);
      const hintY = Math.round(optH / 2) + 7;

      return [
        `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 ${optH}" style="display:block;width:100%;height:auto;margin-top:10px;" role="img" aria-label="${escHtml(opt.label)}">`,
        `<rect x="1" y="1" width="538" height="${optH - 2}" rx="12" fill="${resultBg}" stroke="${resultStroke}" stroke-width="2"/>`,
        renderSvgTextLines(resLabel.lines, {
          x: 20,
          startBaselineY: resLabelStartY,
          lineHeight: resLabel.lineHeight,
          fontSize: 22,
          fontWeight: '700',
          fill: resultInk,
        }),
        renderSvgTextLines(resFeedback.lines, {
          x: 20,
          startBaselineY: resFeedbackStartY,
          lineHeight: resFeedback.lineHeight,
          fontSize: 20,
          fill: t.inkSecondary,
        }),
        '<g opacity="1">',
        `<rect x="1" y="1" width="538" height="${optH - 2}" rx="12" fill="${t.pageBg}" stroke="${t.border}" stroke-width="1.5"/>`,
        renderSvgTextLines(frontLabel.lines, {
          x: 20,
          startBaselineY: frontStartY,
          lineHeight: frontLabel.lineHeight,
          fontSize: 22,
          fontWeight: '600',
          fill: t.inkPrimary,
        }),
        `<text x="518" y="${hintY}" text-anchor="end" font-size="18" font-weight="600" fill="${t.inkMuted}">点选</text>`,
        '<animate attributeName="opacity" from="1" to="0" dur="0.3s" begin="touchstart; click" fill="freeze"/>',
        '<set attributeName="visibility" to="hidden" begin="touchstart+0.3s; click+0.3s" fill="freeze"/>',
        '</g>',
        '</svg>',
      ].join('');
    })
    .join('');

  return {
    html: [
      `<section style="margin:18px 0;padding:16px;border-radius:14px;border:1px solid ${t.border};background-color:${t.surfaceBg};">`,
      `<p style="margin:0 0 6px 0;font-size:15px;line-height:1.55;font-weight:700;color:${t.inkPrimary};">互动小测 · ${escHtml(block.question)}</p>`,
      optSvgs,
      block.explanation
        ? `<p style="margin:12px 0 0 0;padding-top:10px;border-top:1px dashed ${t.border};font-size:13px;line-height:1.65;color:${t.inkSecondary};">总解析：${escHtml(block.explanation)}</p>`
        : '',
      '</section>',
    ].join(''),
    interactiveActive: true,
    degradedToStatic: false,
  };
}

function renderSwipeDeck(block: SwipeDeckBlock, t: WeChatThemePalette): string {
  const cardsHtml = block.cards
    .map((card, idx) =>
      [
        `<section style="flex:0 0 256px;width:256px;padding:16px;border-radius:14px;border:1px solid ${t.border};background-color:${t.surfaceBg};box-sizing:border-box;">`,
        `<p style="margin:0 0 8px 0;font-size:11px;line-height:1.4;font-weight:700;color:${t.accent};">${escHtml(card.tag || `CARD 0${idx + 1}`)}</p>`,
        `<p style="margin:0 0 8px 0;font-size:16px;line-height:1.45;font-weight:700;color:${t.inkPrimary};">${escHtml(card.title)}</p>`,
        `<p style="margin:0;font-size:13px;line-height:1.7;color:${t.inkSecondary};">${escMultiline(card.body)}</p>`,
        card.footer
          ? `<p style="margin:10px 0 0 0;font-size:11px;line-height:1.4;color:${t.inkMuted};">${escHtml(card.footer)}</p>`
          : '',
        '</section>',
      ].join(''),
    )
    .join('');

  return [
    '<section style="margin:18px 0;">',
    `<p style="margin:0 0 8px 0;font-size:12px;line-height:1.5;color:${t.inkMuted};">${escHtml(block.hint || '← 左右滑动查看全部卡片 →')}</p>`,
    `<section data-ignore-width="1" style="display:flex;gap:12px;overflow-x:auto;padding-bottom:6px;">${cardsHtml}</section>`,
    '</section>',
  ].join('');
}

function renderTimeline(block: TimelineBlock, t: WeChatThemePalette): string {
  const rows = block.items
    .map((item) =>
      [
        `<section style="margin:0 0 12px 0;padding-left:14px;border-left:2px solid ${t.accent};">`,
        `<p style="margin:0;font-size:11px;line-height:1.4;font-weight:700;color:${t.accent};">${escHtml(item.time)}</p>`,
        `<p style="margin:3px 0 0 0;font-size:15px;line-height:1.5;font-weight:700;color:${t.inkPrimary};">${escHtml(item.title)}</p>`,
        item.detail
          ? `<p style="margin:4px 0 0 0;font-size:13px;line-height:1.7;color:${t.inkSecondary};">${escMultiline(item.detail)}</p>`
          : '',
        '</section>',
      ].join(''),
    )
    .join('');
  return [
    `<section style="margin:18px 0;padding:16px;border-radius:14px;border:1px solid ${t.border};background-color:${t.surfaceBg};">`,
    block.title
      ? `<p style="margin:0 0 12px 0;font-size:15px;line-height:1.5;font-weight:700;color:${t.inkPrimary};">${escHtml(block.title)}</p>`
      : '',
    rows,
    '</section>',
  ].join('');
}

function renderDivider(block: DividerBlock, t: WeChatThemePalette): string {
  if (block.label) {
    return `<section style="margin:24px 0;text-align:center;"><span style="display:inline-block;padding:2px 12px;border-radius:999px;border:1px solid ${t.border};background-color:${t.surfaceBg};font-size:11px;line-height:1.6;letter-spacing:1.2px;color:${t.inkMuted};">${escHtml(block.label)}</span></section>`;
  }
  return `<section style="margin:24px auto;width:64px;height:3px;border-radius:2px;overflow:hidden;background-image:${t.accentBarGradient};"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 3" style="display:block;width:64px;height:3px;" role="presentation"><rect x="0" y="0" width="64" height="3" fill="none"/></svg></section>`;
}

function renderCta(block: CtaBlock, t: WeChatThemePalette): string {
  return [
    `<section style="margin:24px 0 8px 0;padding:18px;border-radius:16px;background-color:${t.surfaceAltBg};border:1px solid ${t.border};text-align:center;">`,
    `<p style="margin:0;font-size:16px;line-height:1.5;font-weight:700;color:${t.inkPrimary};">${escHtml(block.headline)}</p>`,
    block.body
      ? `<p style="margin:8px 0 0 0;font-size:13px;line-height:1.7;color:${t.inkSecondary};">${escMultiline(block.body)}</p>`
      : '',
    block.actionLabel
      ? `<p style="margin:12px 0 0 0;"><span style="display:inline-block;padding:6px 16px;border-radius:999px;background-color:${t.accent};font-size:12px;line-height:1.5;font-weight:600;color:#ffffff;">${escHtml(block.actionLabel)}</span></p>`
      : '',
    '</section>',
  ].join('');
}

function renderBlock(
  block: WeChatBlock,
  t: WeChatThemePalette,
  mode: WeChatCompileMode,
): RenderedBlockResult {
  switch (block.type) {
    case 'hero':
      return { html: renderHero(block, t, mode), interactiveActive: false, degradedToStatic: false };
    case 'heading':
      return { html: renderHeading(block, t), interactiveActive: false, degradedToStatic: false };
    case 'paragraph':
      return { html: renderParagraph(block, t), interactiveActive: false, degradedToStatic: false };
    case 'callout':
      return { html: renderCallout(block, t), interactiveActive: false, degradedToStatic: false };
    case 'stat_grid':
      return { html: renderStatGrid(block, t), interactiveActive: false, degradedToStatic: false };
    case 'svg_chart':
      return { html: renderSvgChart(block, t, mode), interactiveActive: false, degradedToStatic: false };
    case 'flip_card':
      return renderFlipCard(block, t, mode);
    case 'expand_drawer':
      return renderExpandDrawer(block, t, mode);
    case 'quiz_card':
      return renderQuizCard(block, t, mode);
    case 'swipe_deck':
      return { html: renderSwipeDeck(block, t), interactiveActive: mode === 'interactive', degradedToStatic: false };
    case 'timeline':
      return { html: renderTimeline(block, t), interactiveActive: false, degradedToStatic: false };
    case 'divider':
      return { html: renderDivider(block, t), interactiveActive: false, degradedToStatic: false };
    case 'cta':
      return { html: renderCta(block, t), interactiveActive: false, degradedToStatic: false };
  }
}

/**
 * Neutralize line-start Markdown tokens ONLY inside the `text/plain` clipboard fallback
 * so WeChat ProseMirror never pops up "检测到 Markdown 语法" on dual-MIME paste,
 * while keeping the rendered `text/html` article prose 100% verbatim.
 */
function neutralizePlainTextMarkdownLine(line: string): string {
  if (/^[ \t]*---+[ \t]*$/.test(line)) return '···';
  if (/^[ \t]*```/.test(line)) return line.replace(/^([ \t]*)`+/, '$1＇＇＇');
  if (/^[ \t]*~~~/.test(line)) return line.replace(/^([ \t]*)~+/, '$1～～～');
  if (/^[ \t]*#{1,6}[ \t]+/.test(line)) return line.replace(/^([ \t]*)(#{1,6})[ \t]+/, '$1');
  if (/^[ \t]*[-*+][ \t]+/.test(line)) return line.replace(/^([ \t]*)[-*+][ \t]+/, '$1• ');
  if (/^[ \t]*\d+\.[ \t]+/.test(line)) return line.replace(/^([ \t]*)(\d+)\.[ \t]+/, '$1$2）');
  return line;
}

function renderPlainText(ast: WeChatArticleAst): string {
  const lines: string[] = [];
  if (ast.meta.title) lines.push(ast.meta.title);
  if (ast.meta.digest) lines.push(ast.meta.digest);
  for (const b of ast.blocks) {
    switch (b.type) {
      case 'hero':
        lines.push(b.headline, b.subtitle || '');
        break;
      case 'heading':
        lines.push(`${b.number ? `${b.number}｜` : ''}${b.text}`);
        break;
      case 'paragraph':
        lines.push(b.text);
        break;
      case 'callout':
        lines.push([b.title, b.body].filter(Boolean).join('\n'));
        break;
      case 'stat_grid':
        lines.push(b.items.map((i) => `${i.label}：${i.value}`).join(' ｜ '));
        break;
      case 'svg_chart':
        lines.push(
          [b.title, ...b.items.map((i) => `${i.label}：${i.value}${i.unit || ''}`)]
            .filter(Boolean)
            .join('\n'),
        );
        break;
      case 'flip_card': {
        const preservedHint = resolveStaticPreservedHint(b.frontHint);
        lines.push([b.frontTitle, preservedHint || '', `${b.backTitle}：${b.backBody}`].filter(Boolean).join('\n'));
        break;
      }
      case 'expand_drawer': {
        const preservedHint = resolveStaticPreservedHint(b.hint);
        const distinctTitle =
          b.expandedTitle && b.expandedTitle.trim() !== b.prompt.trim() ? b.expandedTitle.trim() : '';
        lines.push([b.prompt, preservedHint || '', distinctTitle, b.expandedBody].filter(Boolean).join('\n'));
        break;
      }
      case 'quiz_card':
        lines.push(
          [
            b.question,
            ...b.options.map((o, i) => `（${String.fromCharCode(65 + i)}）${o.label}`),
            b.explanation ? `总解析：${b.explanation}` : '',
          ]
            .filter(Boolean)
            .join('\n'),
        );
        break;
      case 'swipe_deck':
        lines.push(b.cards.map((c) => `${c.title}：${c.body}`).join('\n'));
        break;
      case 'timeline':
        lines.push(b.items.map((i) => `${i.time} ${i.title}：${i.detail}`).join('\n'));
        break;
      case 'divider':
        lines.push(b.label ? `· ${b.label} ·` : '···');
        break;
      case 'cta':
        lines.push([b.headline, b.body].filter(Boolean).join('\n'));
        break;
    }
  }
  return lines
    .filter((l) => l.trim().length > 0)
    .map((blockText) =>
      blockText
        .replace(/\r\n/g, '\n')
        .replace(/\r/g, '\n')
        .split('\n')
        .map(neutralizePlainTextMarkdownLine)
        .join('\n'),
    )
    .join('\n\n');
}

export function compileWeChatArticle(ast: WeChatArticleAst): WeChatCompilationResult {
  const palette = Object.prototype.hasOwnProperty.call(WECHAT_THEMES, ast.theme)
    ? WECHAT_THEMES[ast.theme]
    : WECHAT_THEMES['editorial-indigo'];

  let interactiveBlockCount = 0;
  const degradedInteractiveBlockIds: string[] = [];

  const interactiveParts: string[] = [];
  const staticParts: string[] = [];
  for (const b of ast.blocks) {
    const interRes = renderBlock(b, palette, 'interactive');
    interactiveParts.push(interRes.html);
    if (interRes.interactiveActive) {
      interactiveBlockCount += 1;
    } else if (interRes.degradedToStatic && isInteractiveWeChatBlock(b)) {
      degradedInteractiveBlockIds.push(b.id);
    }
    staticParts.push(renderBlock(b, palette, 'static').html);
  }

  const wrapRoot = (inner: string) =>
    `<section style="max-width:100%;box-sizing:border-box;padding:12px 14px;color:${palette.inkPrimary};background-color:${palette.pageBg};">${inner}</section>`;

  const html = wrapRoot(interactiveParts.join(''));
  const staticHtml = wrapRoot(staticParts.join(''));
  const plainText = renderPlainText(ast);
  const hasSmilAnimation = /<(?:animate|animatetransform|set)\b/i.test(html);
  const hasClickSmil = /<(?:animate|animatetransform|set)\b[^>]*\bbegin\s*=\s*"[^"]*\bclick\b/i.test(html);
  const hasSwipeInteraction = html.includes('data-ignore-width="1"');

  return {
    html,
    staticHtml,
    plainText,
    charCount: html.length,
    utf8Bytes: utf8ByteLength(html),
    staticCharCount: staticHtml.length,
    interactiveBlockCount,
    degradedInteractiveBlockIds,
    hasSmilAnimation,
    hasClickSmil,
    hasSwipeInteraction,
    totalBlocks: ast.blocks.length,
    maxDomDepth: estimateHtmlMaxDepth(html),
  };
}
