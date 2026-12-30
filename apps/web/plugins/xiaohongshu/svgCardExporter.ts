/**
 * Pure, deterministic, zero-script standalone 3:4 (900x1200) Xiaohongshu SVG slide exporter
 * and offline gallery HTML bundle builder.
 *
 * Security & platform reuse invariants:
 * - Zero `<script>`, zero `<foreignObject>`, zero `on*` event handlers, zero `id` attributes,
 *   zero `url(...)` references, and zero external URLs so every emitted SVG passes CAP-05
 *   `verifyCompiledScriptlessHtml` strictly.
 * - Reuses `escHtml` and `buildSafeDownloadableHtmlDocument` from `htmlCompileUtils.ts`.
 */

import {
  buildSafeDownloadableHtmlDocument,
  escHtml,
  escMultiline,
} from '../../lib/workspace/htmlCompileUtils.ts';
import {
  XIAOHONGSHU_LIMITS,
  XIAOHONGSHU_THEMES,
  formatXiaohongshuPlainText,
  splitGraphemes,
  toWellFormedUnicode,
  type XiaohongshuCard,
  type XiaohongshuNoteAst,
  type XiaohongshuNoteMeta,
  type XiaohongshuThemeId,
  type XiaohongshuThemePalette,
} from './noteSchema.ts';

const W = XIAOHONGSHU_LIMITS.slideWidthPx;
const H = XIAOHONGSHU_LIMITS.slideHeightPx;
const FONT_SANS =
  "-apple-system, BlinkMacSystemFont, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif";

const LINE_START_FORBIDDEN = new Set(Array.from('，。！？：；、）》】」』”’·…—～.,!?;:)]}%'));
const NARROW_ASCII = new Set(Array.from("ilI1.,:;'|!()[] /\\-`"));
const WIDE_ASCII = new Set(Array.from('MW@#%&+='));

function graphemeUnits(g: string): number {
  const cp = g.codePointAt(0) ?? 0;
  if (cp === 0x0a || cp === 0x0d) return 0;
  if (
    (cp >= 0x2e80 && cp <= 0x9fff) ||
    (cp >= 0xac00 && cp <= 0xd7af) ||
    (cp >= 0xf900 && cp <= 0xfaff) ||
    (cp >= 0xff00 && cp <= 0xff60) ||
    (cp >= 0x20000 && cp <= 0x3ffff)
  ) {
    return 1.02;
  }
  if (g.includes('\u200d') || g.includes('\ufe0f') || (cp >= 0x1f000 && cp <= 0x1faff)) {
    return 1.2;
  }
  if (cp <= 0x7f) {
    if (NARROW_ASCII.has(g)) return 0.36;
    if (WIDE_ASCII.has(g)) return 0.82;
    if (g >= 'A' && g <= 'Z') return 0.68;
    if (g >= '0' && g <= '9') return 0.6;
    return 0.56;
  }
  return 0.72;
}

export function measureSvgUnits(text: string): number {
  let total = 0;
  for (const g of splitGraphemes(text)) total += graphemeUnits(g);
  return total;
}

/** Deterministic grapheme-safe line wrapper for 900x1200 editorial cards. */
export function wrapCardLines(text: string, maxUnits: number, maxLines: number): string[] {
  const safe = toWellFormedUnicode(text).replace(/\r\n?/g, '\n').trim();
  if (!safe) return [];
  const capUnits = Math.max(3, maxUnits);
  const capLines = Math.max(1, maxLines);
  const lines: string[] = [];

  for (const rawPara of safe.split('\n')) {
    const para = rawPara.trim();
    if (!para) continue;
    const gs = splitGraphemes(para);
    let cur = '';
    let curU = 0;
    for (let i = 0; i < gs.length; i += 1) {
      const g = gs[i];
      const u = graphemeUnits(g);
      if (curU + u <= capUnits) {
        cur += g;
        curU += u;
        continue;
      }
      if (LINE_START_FORBIDDEN.has(g) && curU + u <= capUnits + 0.85) {
        cur += g;
        curU += u;
        continue;
      }
      if (cur) lines.push(cur.trimEnd());
      cur = g === ' ' ? '' : g;
      curU = g === ' ' ? 0 : u;
    }
    if (cur.trim()) lines.push(cur.trimEnd());
  }

  if (lines.length <= capLines) return lines;
  const trimmed = lines.slice(0, capLines);
  const lastGs = splitGraphemes(trimmed[capLines - 1]);
  let fitted = '';
  let used = 0;
  for (const g of lastGs) {
    const u = graphemeUnits(g);
    if (used + u > capUnits - 0.9 && fitted.length > 0) break;
    fitted += g;
    used += u;
  }
  trimmed[capLines - 1] = `${fitted.trimEnd()}…`;
  return trimmed;
}

function svgTextLines(
  lines: readonly string[],
  x: number,
  startY: number,
  lineHeight: number,
  attrs: {
    size: number;
    fill: string;
    weight?: string | number;
    anchor?: 'start' | 'middle' | 'end';
    letterSpacing?: string;
  },
): string {
  if (lines.length === 0) return '';
  const weightAttr = attrs.weight ? ` font-weight="${attrs.weight}"` : '';
  const anchorAttr = attrs.anchor ? ` text-anchor="${attrs.anchor}"` : '';
  const lsAttr = attrs.letterSpacing ? ` letter-spacing="${attrs.letterSpacing}"` : '';
  return lines
    .map(
      (line, idx) =>
        `<text x="${x}" y="${Math.round(startY + idx * lineHeight)}" font-family="${FONT_SANS}" font-size="${attrs.size}" fill="${attrs.fill}"${weightAttr}${anchorAttr}${lsAttr}>${escHtml(line)}</text>`,
    )
    .join('');
}

function pillWidth(label: string, fontSize: number, padX = 22, minW = 96, maxW = 340): number {
  const est = Math.ceil(measureSvgUnits(label) * fontSize + padX * 2);
  return Math.max(minW, Math.min(maxW, est));
}

function renderSlideChrome(
  palette: XiaohongshuThemePalette,
  slideIndex: number,
  totalSlides: number,
  badgeText: string | undefined,
  author: string,
  footerNote: string | undefined,
  isCover: boolean,
): { bg: string; header: string; footer: string } {
  const bgColor = isCover ? palette.coverBg : palette.cardBg;
  const inkMuted = isCover ? palette.coverMuted : palette.inkMuted;
  const accent = isCover ? palette.coverAccent : palette.accent;
  const pageTag = `${String(slideIndex + 1).padStart(2, '0')} / ${String(Math.max(1, totalSlides)).padStart(2, '0')}`;

  const bgParts = [
    `<rect x="0" y="0" width="${W}" height="${H}" fill="${bgColor}"/>`,
    `<circle cx="${W - 70}" cy="96" r="148" fill="${accent}" fill-opacity="${isCover ? '0.16' : '0.07'}"/>`,
    `<circle cx="72" cy="${H - 92}" r="126" fill="${palette.accentSecondary}" fill-opacity="${isCover ? '0.14' : '0.06'}"/>`,
    `<rect x="34" y="34" width="${W - 68}" height="${H - 68}" rx="34" fill="none" stroke="${isCover ? palette.coverInk : palette.border}" stroke-opacity="${isCover ? '0.18' : '0.9'}" stroke-width="2"/>`,
  ];

  const headerParts: string[] = [];
  if (badgeText) {
    const label = wrapCardLines(badgeText, 12, 1)[0] || badgeText;
    const pw = pillWidth(label, 22, 22, 108, 340);
    const pillBg = isCover ? palette.coverBadgeBg : palette.accentSoft;
    const pillInk = isCover ? palette.coverBadgeInk : palette.accentInk;
    headerParts.push(
      `<rect x="64" y="66" width="${pw}" height="46" rx="23" fill="${pillBg}"/>`,
      `<text x="${64 + Math.round(pw / 2)}" y="97" font-family="${FONT_SANS}" font-size="22" font-weight="700" fill="${pillInk}" text-anchor="middle">${escHtml(label)}</text>`,
    );
  } else {
    headerParts.push(
      `<rect x="64" y="84" width="64" height="8" rx="4" fill="${accent}"/>`,
    );
  }

  headerParts.push(
    `<rect x="${W - 184}" y="66" width="120" height="44" rx="22" fill="${isCover ? palette.coverSurface : palette.cardSurfaceAlt}"/>`,
    `<text x="${W - 124}" y="96" font-family="${FONT_SANS}" font-size="20" font-weight="700" fill="${isCover ? palette.coverInk : palette.inkSecondary}" text-anchor="middle">${escHtml(pageTag)}</text>`,
  );

  const leftFoot = footerNote || (author ? `@${author}` : 'XIAOHONGSHU NOTE');
  const safeLeftFoot = wrapCardLines(leftFoot, 22, 1)[0] || leftFoot;
  const footerParts = [
    `<line x1="64" y1="${H - 114}" x2="${W - 64}" y2="${H - 114}" stroke="${isCover ? palette.coverInk : palette.border}" stroke-opacity="${isCover ? '0.2' : '0.9'}" stroke-width="1.5"/>`,
    `<text x="64" y="${H - 72}" font-family="${FONT_SANS}" font-size="22" font-weight="600" fill="${inkMuted}">${escHtml(safeLeftFoot)}</text>`,
    `<text x="${W - 64}" y="${H - 72}" font-family="${FONT_SANS}" font-size="20" font-weight="700" fill="${accent}" text-anchor="end">${escHtml(isCover ? 'SWIPE →' : 'RED STUDIO')}</text>`,
  ];

  return {
    bg: bgParts.join(''),
    header: headerParts.join(''),
    footer: footerParts.join(''),
  };
}

/**
 * Render a deterministic, zero-script standalone 3:4 (900x1200) Xiaohongshu slide SVG.
 */
export function renderXiaohongshuSlideSvg(
  card: XiaohongshuCard,
  themeId: XiaohongshuThemeId,
  slideIndex: number,
  totalSlides: number,
  meta?: Pick<XiaohongshuNoteMeta, 'author' | 'title'>,
): string {
  const palette = XIAOHONGSHU_THEMES[themeId] ?? XIAOHONGSHU_THEMES['cream-editorial'];
  const isCover = card.type === 'cover_poster';
  const chrome = renderSlideChrome(
    palette,
    slideIndex,
    totalSlides,
    card.badge,
    meta?.author ?? '',
    card.footerNote,
    isCover,
  );

  const body: string[] = [];

  switch (card.type) {
    case 'cover_poster': {
      let y = 210;
      if (card.kicker) {
        const kickerLines = wrapCardLines(card.kicker, 24, 1);
        body.push(
          svgTextLines(kickerLines, 68, y, 34, {
            size: 26,
            fill: palette.coverAccent,
            weight: '700',
            letterSpacing: '2',
          }),
        );
        y += 58;
      }

      const headlineLines = wrapCardLines(card.headline, 10.5, 4);
      body.push(
        svgTextLines(headlineLines, 68, y + 48, 86, {
          size: 68,
          fill: palette.coverInk,
          weight: '800',
        }),
      );
      y += headlineLines.length * 86 + 38;

      body.push(`<rect x="68" y="${y}" width="112" height="10" rx="5" fill="${palette.coverAccent}"/>`);
      y += 46;

      if (card.subtitle) {
        const subLines = wrapCardLines(card.subtitle, 22, 3);
        body.push(
          svgTextLines(subLines, 68, y + 26, 46, {
            size: 31,
            fill: palette.coverMuted,
            weight: '500',
          }),
        );
        y += subLines.length * 46 + 44;
      }

      if (card.highlights && card.highlights.length > 0) {
        const boxY = Math.max(y, 740);
        const items = card.highlights.slice(0, 3);
        const boxH = Math.min(280, items.length * 76 + 40);
        body.push(
          `<rect x="64" y="${boxY}" width="${W - 128}" height="${boxH}" rx="28" fill="${palette.coverSurface}" fill-opacity="0.94" stroke="${palette.coverInk}" stroke-opacity="0.1" stroke-width="1.5"/>`,
        );
        items.forEach((hl, idx) => {
          const itemY = boxY + 58 + idx * 74;
          const hlLine = wrapCardLines(hl, 23, 1)[0] || hl;
          body.push(
            `<circle cx="106" cy="${itemY - 8}" r="10" fill="${palette.coverAccent}"/>`,
            `<text x="132" y="${itemY}" font-family="${FONT_SANS}" font-size="27" font-weight="600" fill="${palette.coverInk}">${escHtml(hlLine)}</text>`,
          );
        });
      }
      break;
    }

    case 'list_card': {
      let y = 176;
      const titleLines = wrapCardLines(card.title, 15, 2);
      body.push(
        svgTextLines(titleLines, 64, y, 58, {
          size: 46,
          fill: palette.inkPrimary,
          weight: '800',
        }),
      );
      y += titleLines.length * 58 + 10;

      if (card.subtitle) {
        const subLines = wrapCardLines(card.subtitle, 28, 1);
        body.push(svgTextLines(subLines, 64, y + 18, 34, { size: 24, fill: palette.inkMuted, weight: '500' }));
        y += 44;
      }

      const items = card.items.slice(0, 5);
      const availH = H - 144 - y;
      const gap = 18;
      const rowH = Math.max(118, Math.min(164, Math.floor((availH - gap * (items.length - 1)) / Math.max(1, items.length))));

      items.forEach((item, idx) => {
        const top = y + idx * (rowH + gap);
        const indexText = item.index || String(idx + 1).padStart(2, '0');
        body.push(
          `<rect x="64" y="${top}" width="${W - 128}" height="${rowH}" rx="24" fill="${palette.cardSurface}" stroke="${palette.border}" stroke-width="1.5"/>`,
          `<rect x="86" y="${top + 24}" width="64" height="64" rx="18" fill="${palette.accentSoft}"/>`,
          `<text x="118" y="${top + 66}" font-family="${FONT_SANS}" font-size="28" font-weight="800" fill="${palette.accent}" text-anchor="middle">${escHtml(indexText)}</text>`,
        );
        const headLines = wrapCardLines(item.heading, 19, 1);
        body.push(
          svgTextLines(headLines, 172, top + 52, 36, {
            size: 30,
            fill: palette.inkPrimary,
            weight: '700',
          }),
        );
        if (item.detail) {
          const detLines = wrapCardLines(item.detail, 25, 2);
          body.push(
            svgTextLines(detLines, 172, top + 90, 32, {
              size: 23,
              fill: palette.inkSecondary,
              weight: '400',
            }),
          );
        }
      });
      break;
    }

    case 'comparison_card': {
      let y = 176;
      const titleLines = wrapCardLines(card.title, 15, 2);
      body.push(
        svgTextLines(titleLines, 64, y, 56, { size: 44, fill: palette.inkPrimary, weight: '800' }),
      );
      y += titleLines.length * 56 + 24;

      const colW = 374;
      const colH = card.verdict ? 610 : 730;
      const leftX = 64;
      const rightX = leftX + colW + 24;

      // Left column (Avoid / Before)
      body.push(
        `<rect x="${leftX}" y="${y}" width="${colW}" height="${colH}" rx="26" fill="${palette.cardSurfaceAlt}" stroke="${palette.border}" stroke-width="1.5"/>`,
        `<rect x="${leftX + 22}" y="${y + 24}" width="${colW - 44}" height="52" rx="16" fill="${palette.cardSurface}"/>`,
        `<text x="${leftX + Math.round(colW / 2)}" y="${y + 58}" font-family="${FONT_SANS}" font-size="25" font-weight="800" fill="${palette.inkSecondary}" text-anchor="middle">${escHtml(wrapCardLines(card.leftTitle, 11, 1)[0] || card.leftTitle)}</text>`,
      );

      // Right column (Recommended / After)
      body.push(
        `<rect x="${rightX}" y="${y}" width="${colW}" height="${colH}" rx="26" fill="${palette.cardSurface}" stroke="${palette.accent}" stroke-width="2.5"/>`,
        `<rect x="${rightX + 22}" y="${y + 24}" width="${colW - 44}" height="52" rx="16" fill="${palette.accent}"/>`,
        `<text x="${rightX + Math.round(colW / 2)}" y="${y + 58}" font-family="${FONT_SANS}" font-size="25" font-weight="800" fill="#ffffff" text-anchor="middle">${escHtml(wrapCardLines(card.rightTitle, 11, 1)[0] || card.rightTitle)}</text>`,
      );

      const leftList = card.leftItems.slice(0, 5);
      const rightList = card.rightItems.slice(0, 5);
      const stepY = Math.floor((colH - 110) / Math.max(1, Math.max(leftList.length, rightList.length)));

      leftList.forEach((txt, idx) => {
        const iy = y + 114 + idx * stepY;
        const lines = wrapCardLines(txt, 11.5, 2);
        body.push(
          `<text x="${leftX + 24}" y="${iy}" font-family="${FONT_SANS}" font-size="24" font-weight="700" fill="${palette.inkMuted}">✕</text>`,
          svgTextLines(lines, leftX + 54, iy, 33, { size: 23, fill: palette.inkSecondary, weight: '500' }),
        );
      });

      rightList.forEach((txt, idx) => {
        const iy = y + 114 + idx * stepY;
        const lines = wrapCardLines(txt, 11.5, 2);
        body.push(
          `<text x="${rightX + 24}" y="${iy}" font-family="${FONT_SANS}" font-size="24" font-weight="800" fill="${palette.accent}">✓</text>`,
          svgTextLines(lines, rightX + 54, iy, 33, { size: 23, fill: palette.inkPrimary, weight: '600' }),
        );
      });

      if (card.verdict) {
        const vy = y + colH + 24;
        const vLines = wrapCardLines(card.verdict, 26, 2);
        body.push(
          `<rect x="64" y="${vy}" width="${W - 128}" height="114" rx="22" fill="${palette.accentSoft}"/>`,
          svgTextLines(vLines, 92, vy + 46, 36, { size: 25, fill: palette.accentInk, weight: '700' }),
        );
      }
      break;
    }

    case 'quote_card': {
      body.push(
        `<rect x="64" y="182" width="${W - 128}" height="680" rx="32" fill="${palette.cardSurface}" stroke="${palette.border}" stroke-width="1.5"/>`,
        `<text x="108" y="300" font-family="${FONT_SANS}" font-size="136" font-weight="800" fill="${palette.accent}" fill-opacity="0.28">“</text>`,
      );
      const qLines = wrapCardLines(card.quote, 14.5, 6);
      body.push(
        svgTextLines(qLines, 112, 344, 68, {
          size: 46,
          fill: palette.inkPrimary,
          weight: '800',
        }),
      );
      const afterQuoteY = Math.min(760, 344 + qLines.length * 68 + 26);
      if (card.author || card.context) {
        const attrLine = [card.author ? `— ${card.author}` : '', card.context ?? ''].filter(Boolean).join(' · ');
        body.push(
          svgTextLines(wrapCardLines(attrLine, 25, 1), 112, afterQuoteY, 36, {
            size: 25,
            fill: palette.inkMuted,
            weight: '600',
          }),
        );
      }
      if (card.takeaway) {
        const tLines = wrapCardLines(card.takeaway, 26, 2);
        body.push(
          `<rect x="64" y="892" width="${W - 128}" height="148" rx="26" fill="${palette.accentSoft}"/>`,
          svgTextLines(tLines, 96, 950, 42, { size: 27, fill: palette.accentInk, weight: '700' }),
        );
      }
      break;
    }

    case 'steps_card': {
      let y = 176;
      const titleLines = wrapCardLines(card.title, 15, 2);
      body.push(
        svgTextLines(titleLines, 64, y, 56, { size: 46, fill: palette.inkPrimary, weight: '800' }),
      );
      y += titleLines.length * 56 + 12;
      if (card.subtitle) {
        body.push(
          svgTextLines(wrapCardLines(card.subtitle, 28, 1), 64, y + 18, 34, {
            size: 24,
            fill: palette.inkMuted,
            weight: '500',
          }),
        );
        y += 44;
      }

      const steps = card.steps.slice(0, 5);
      const availH = H - 144 - y;
      const rowStep = Math.max(132, Math.min(180, Math.floor(availH / Math.max(1, steps.length))));
      if (steps.length > 1) {
        body.push(
          `<line x1="104" y1="${y + 42}" x2="104" y2="${y + (steps.length - 1) * rowStep + 34}" stroke="${palette.accent}" stroke-opacity="0.35" stroke-width="4" stroke-dasharray="8 8"/>`,
        );
      }
      steps.forEach((st, idx) => {
        const top = y + idx * rowStep;
        body.push(
          `<circle cx="104" cy="${top + 42}" r="26" fill="${palette.accent}"/>`,
          `<text x="104" y="${top + 51}" font-family="${FONT_SANS}" font-size="24" font-weight="800" fill="#ffffff" text-anchor="middle">${idx + 1}</text>`,
          `<rect x="150" y="${top + 6}" width="${W - 214}" height="${rowStep - 22}" rx="22" fill="${palette.cardSurface}" stroke="${palette.border}" stroke-width="1.5"/>`,
        );
        body.push(
          svgTextLines(wrapCardLines(st.title, 20, 1), 176, top + 46, 36, {
            size: 28,
            fill: palette.inkPrimary,
            weight: '700',
          }),
        );
        if (st.detail) {
          body.push(
            svgTextLines(wrapCardLines(st.detail, 25, 2), 176, top + 84, 32, {
              size: 23,
              fill: palette.inkSecondary,
              weight: '400',
            }),
          );
        }
      });
      break;
    }

    case 'stat_card': {
      let y = 176;
      const titleLines = wrapCardLines(card.title, 15, 2);
      body.push(
        svgTextLines(titleLines, 64, y, 56, { size: 46, fill: palette.inkPrimary, weight: '800' }),
      );
      y += titleLines.length * 56 + 16;
      if (card.subtitle) {
        body.push(
          svgTextLines(wrapCardLines(card.subtitle, 28, 1), 64, y + 14, 34, {
            size: 24,
            fill: palette.inkMuted,
            weight: '500',
          }),
        );
        y += 44;
      }

      const stats = card.stats.slice(0, 4);
      const cols = stats.length <= 2 ? 1 : 2;
      const cellGap = 22;
      const cellW = cols === 1 ? W - 128 : Math.floor((W - 128 - cellGap) / 2);
      const rows = Math.ceil(stats.length / cols);
      const gridAvail = (card.takeaway ? 870 : 1020) - y;
      const cellH = Math.max(180, Math.min(280, Math.floor((gridAvail - cellGap * (rows - 1)) / Math.max(1, rows))));

      stats.forEach((st, idx) => {
        const col = idx % cols;
        const row = Math.floor(idx / cols);
        const cx = 64 + col * (cellW + cellGap);
        const cy = y + row * (cellH + cellGap);
        const hi = st.highlight === true;
        const boxFill = hi ? palette.accent : palette.cardSurface;
        const valFill = hi ? '#ffffff' : palette.accent;
        const lblFill = hi ? '#ffffff' : palette.inkPrimary;
        const noteFill = hi ? '#ffe4e8' : palette.inkMuted;
        body.push(
          `<rect x="${cx}" y="${cy}" width="${cellW}" height="${cellH}" rx="28" fill="${boxFill}" stroke="${hi ? palette.accent : palette.border}" stroke-width="1.5"/>`,
          `<text x="${cx + 30}" y="${cy + 94}" font-family="${FONT_SANS}" font-size="${cols === 1 ? 66 : 54}" font-weight="800" fill="${valFill}">${escHtml(wrapCardLines(st.value, 10, 1)[0] || st.value)}</text>`,
          svgTextLines(wrapCardLines(st.label, cols === 1 ? 24 : 12, 1), cx + 30, cy + 146, 36, {
            size: 27,
            fill: lblFill,
            weight: '700',
          }),
        );
        if (st.note) {
          body.push(
            svgTextLines(wrapCardLines(st.note, cols === 1 ? 28 : 14, 2), cx + 30, cy + 184, 30, {
              size: 21,
              fill: noteFill,
              weight: '400',
            }),
          );
        }
      });

      if (card.takeaway) {
        const tLines = wrapCardLines(card.takeaway, 26, 2);
        body.push(
          `<rect x="64" y="896" width="${W - 128}" height="142" rx="24" fill="${palette.accentSoft}"/>`,
          svgTextLines(tLines, 94, 952, 40, { size: 26, fill: palette.accentInk, weight: '700' }),
        );
      }
      break;
    }

    case 'checklist_card': {
      let y = 176;
      const titleLines = wrapCardLines(card.title, 15, 2);
      body.push(
        svgTextLines(titleLines, 64, y, 56, { size: 46, fill: palette.inkPrimary, weight: '800' }),
      );
      y += titleLines.length * 56 + 12;
      if (card.subtitle) {
        body.push(
          svgTextLines(wrapCardLines(card.subtitle, 28, 1), 64, y + 16, 34, {
            size: 24,
            fill: palette.inkMuted,
            weight: '500',
          }),
        );
        y += 42;
      }

      const items = card.items.slice(0, 7);
      const bottomLimit = card.tip ? 884 : 1040;
      const stepH = Math.max(84, Math.min(114, Math.floor((bottomLimit - y) / Math.max(1, items.length))));

      items.forEach((it, idx) => {
        const top = y + idx * stepH;
        const checked = it.checked !== false;
        body.push(
          `<rect x="64" y="${top}" width="${W - 128}" height="${stepH - 14}" rx="20" fill="${palette.cardSurface}" stroke="${palette.border}" stroke-width="1.5"/>`,
          `<rect x="88" y="${top + Math.round((stepH - 52) / 2)}" width="38" height="38" rx="11" fill="${checked ? palette.accent : palette.cardSurfaceAlt}" stroke="${checked ? palette.accent : palette.border}" stroke-width="2"/>`,
        );
        if (checked) {
          body.push(
            `<text x="107" y="${top + Math.round((stepH - 52) / 2) + 28}" font-family="${FONT_SANS}" font-size="25" font-weight="800" fill="#ffffff" text-anchor="middle">✓</text>`,
          );
        }
        body.push(
          svgTextLines(wrapCardLines(it.text, 23, 1), 146, top + 40, 32, {
            size: 26,
            fill: palette.inkPrimary,
            weight: '700',
          }),
        );
        if (it.note) {
          body.push(
            svgTextLines(wrapCardLines(it.note, 28, 1), 146, top + 72, 28, {
              size: 20,
              fill: palette.inkMuted,
              weight: '400',
            }),
          );
        }
      });

      if (card.tip) {
        const tipLines = wrapCardLines(card.tip, 26, 2);
        body.push(
          `<rect x="64" y="900" width="${W - 128}" height="136" rx="24" fill="${palette.accentSoft}"/>`,
          svgTextLines(tipLines, 94, 954, 38, { size: 25, fill: palette.accentInk, weight: '700' }),
        );
      }
      break;
    }
  }

  return [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${escHtml(meta?.title || card.id)}">`,
    chrome.bg,
    chrome.header,
    body.join(''),
    chrome.footer,
    '</svg>',
  ].join('');
}

export function renderAllXiaohongshuSlideSvgs(ast: XiaohongshuNoteAst): string[] {
  return ast.cards.map((card, idx) =>
    renderXiaohongshuSlideSvg(card, ast.theme, idx, ast.cards.length, ast.meta),
  );
}

/**
 * Build a validated, zero-script standalone offline HTML package containing all 3:4 SVG
 * slide cards and formatted Xiaohongshu caption/hashtags using platform `htmlCompileUtils`.
 */
export function buildXiaohongshuOfflineBundleBodyHtml(
  ast: XiaohongshuNoteAst,
  slideSvgs: readonly string[],
): string {
  const plainText = formatXiaohongshuPlainText(ast);
  const hashtagHtml = ast.meta.hashtags
    .map(
      (tag) =>
        `<span style="display:inline-block;margin:0 8px 8px 0;color:#13386c;font-size:14px;font-weight:600;">#${escHtml(tag)}</span>`,
    )
    .join('');

  const slidesHtml = slideSvgs
    .map(
      (svg, idx) =>
        `<section style="margin:0 0 24px 0;padding:16px;border-radius:16px;border:1px solid #e5e7eb;background:#ffffff;">` +
        `<div style="margin:0 0 10px 0;font-size:12px;font-weight:700;color:#6b7280;">SLIDE ${String(idx + 1).padStart(2, '0')} / ${String(slideSvgs.length).padStart(2, '0')}</div>` +
        `<div style="width:100%;max-width:450px;margin:0 auto;">${svg}</div>` +
        `</section>`,
    )
    .join('');

  return [
    `<article style="font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;padding:24px;color:#1f2937;">`,
    `<section style="margin:0 0 24px 0;padding:20px;border-radius:16px;border:1px solid #f3d5d9;background:#fff8f9;">`,
    `<h1 style="margin:0 0 12px 0;font-size:20px;line-height:1.4;color:#111827;">${escHtml(ast.meta.title || '小红书图文笔记')}</h1>`,
    `<p style="margin:0 0 14px 0;font-size:15px;line-height:1.65;color:#374151;">${escMultiline(ast.meta.body)}</p>`,
    hashtagHtml ? `<div style="margin:0 0 12px 0;">${hashtagHtml}</div>` : '',
    `<div style="font-size:12px;color:#6b7280;">${escHtml([ast.meta.author, ast.meta.publishDate, ast.meta.location].filter(Boolean).join(' · '))}</div>`,
    `</section>`,
    `<section style="margin:0 0 24px 0;padding:16px;border-radius:12px;border:1px dashed #d1d5db;background:#f9fafb;">`,
    `<div style="margin:0 0 8px 0;font-size:12px;font-weight:700;color:#374151;">纯文本复制区（标题 + 正文 + 话题）</div>`,
    `<pre style="margin:0;white-space:pre-wrap;font-family:inherit;font-size:13px;line-height:1.6;color:#111827;">${escHtml(plainText)}</pre>`,
    `</section>`,
    slidesHtml,
    `</article>`,
  ].join('');
}

export function buildXiaohongshuOfflineBundleHtml(
  ast: XiaohongshuNoteAst,
  slideSvgs: readonly string[],
): string {
  const bodyHtml = buildXiaohongshuOfflineBundleBodyHtml(ast, slideSvgs);
  return buildSafeDownloadableHtmlDocument({
    title: ast.meta.title || ast.noteId || '小红书图文笔记',
    bodyHtml,
    lang: 'zh-CN',
    maxWidthPx: 760,
    outerBg: '#f7f7f7',
    innerBg: '#ffffff',
  });
}
