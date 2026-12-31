/**
 * Deterministic, Unicode-Safe SVG Text Typography & Grapheme Layout Engine
 * (Domain-Neutral CAP-05 Platform Primitive — Zero DOM / Canvas / External Dependencies).
 *
 * Guarantees:
 * - Never splits UTF-16 surrogate pairs, ZWJ emoji sequences, skin-tone modifiers,
 *   regional indicator flags, or combining diacritics.
 * - Handles CJK Extension B-I ideographs as 1.0 fullwidth units (never misclassified as emoji).
 * - Applies CJK kinsoku line-start / line-end punctuation rules with strict progress &
 *   termination guarantees (zero infinite loops even on degenerate inputs).
 * - Preserves English words, decimal numbers, percentages, and URL segment boundaries.
 */

import {
  isWellFormedUnicode,
  safeTruncateGraphemes,
  safeTruncateText,
  splitGraphemes,
  toWellFormedUnicode,
} from './htmlCompileUtils.ts';

export {
  isWellFormedUnicode,
  safeTruncateGraphemes,
  safeTruncateText,
  splitGraphemes,
  toWellFormedUnicode,
};

export interface SvgTextLayoutOptions {
  /** Maximum visual width units per line (1.0 unit ≈ 1 CJK character at `fontSize`). */
  maxLineUnits: number;
  /** Maximum allowed lines before graceful truncation / overflow signaling. */
  maxLines: number;
  /** SVG font-size in user units (used to compute lineHeight and total height). */
  fontSize: number;
  /** Line height multiplier (default 1.5). */
  lineHeightRatio?: number;
}

export interface SvgTextLayoutResult {
  lines: readonly string[];
  lineCount: number;
  lineHeight: number;
  height: number;
  truncated: boolean;
  overflow: boolean;
}

export interface BadgeLayoutResult {
  text: string;
  width: number;
  truncated: boolean;
}

const LINE_START_FORBIDDEN = new Set(
  Array.from('，。！？：；、）》】」』”’·…—～.,!?;:)]}%‰°'),
);
const LINE_END_FORBIDDEN = new Set(Array.from('（《【「『“‘([￥$'));
const NARROW_ASCII = new Set(Array.from("ilI1.,:;'|!()[] /\\-`"));
const WIDE_ASCII = new Set(Array.from('MW@#%&+='));

function isCjkIdeographOrFullwidth(cp: number): boolean {
  return (
    (cp >= 0x2e80 && cp <= 0x9fff) ||
    (cp >= 0xac00 && cp <= 0xd7af) ||
    (cp >= 0xf900 && cp <= 0xfaff) ||
    (cp >= 0xfe30 && cp <= 0xfe6f) ||
    (cp >= 0xff00 && cp <= 0xff60) ||
    (cp >= 0xffe0 && cp <= 0xffe6) ||
    (cp >= 0x20000 && cp <= 0x3ffff) // CJK Extension B-I (e.g. 𠮷)
  );
}

function isEmojiCluster(grapheme: string, firstCp: number): boolean {
  if (grapheme.includes('\u200d') || grapheme.includes('\ufe0f')) return true;
  return (
    (firstCp >= 0x1f000 && firstCp <= 0x1faff) ||
    (firstCp >= 0x2600 && firstCp <= 0x27bf)
  );
}

/**
 * Conservative visual width estimate in CJK-em units (1.0 ≈ 1 Chinese character).
 * Intentionally slightly conservative to prevent right-edge clipping across iOS/Android fonts.
 */
export function measureGraphemeUnits(grapheme: string): number {
  if (!grapheme) return 0;
  const cp = grapheme.codePointAt(0) ?? 0;
  if (cp === 0x0a || cp === 0x0d) return 0;
  if (isCjkIdeographOrFullwidth(cp)) return 1.02;
  if (isEmojiCluster(grapheme, cp)) return 1.22;
  if (cp <= 0x7f) {
    const ch = grapheme[0];
    if (NARROW_ASCII.has(ch)) return 0.36;
    if (WIDE_ASCII.has(ch)) return 0.82;
    if (ch >= 'A' && ch <= 'Z') return 0.68;
    if (ch >= '0' && ch <= '9') return 0.6;
    return 0.56;
  }
  // Latin extended / Greek / Cyrillic / Arrows
  if (cp >= 0x2190 && cp <= 0x21ff) return 0.9;
  return 0.68;
}

export function measureTextUnits(text: string): number {
  let total = 0;
  for (const g of splitGraphemes(text)) {
    total += measureGraphemeUnits(g);
  }
  return total;
}

interface LayoutToken {
  text: string;
  graphemes: string[];
  units: number;
  isSpace: boolean;
  isWordLike: boolean;
}

function isAsciiWordChar(g: string): boolean {
  return g.length === 1 && /[A-Za-z0-9_%+.#@-]/.test(g);
}

function isUrlBreakAfterChar(g: string): boolean {
  return g === '/' || g === '?' || g === '&' || g === '=' || g === '-';
}

function tokenizeParagraph(paragraph: string): LayoutToken[] {
  const graphemes = splitGraphemes(paragraph);
  const tokens: LayoutToken[] = [];
  let i = 0;

  while (i < graphemes.length) {
    const g = graphemes[i];
    if (g === ' ' || g === '\t') {
      while (i < graphemes.length && (graphemes[i] === ' ' || graphemes[i] === '\t')) {
        i += 1;
      }
      tokens.push({ text: ' ', graphemes: [' '], units: 0.34, isSpace: true, isWordLike: false });
      continue;
    }

    if (isAsciiWordChar(g)) {
      const wordGs: string[] = [];
      let units = 0;
      while (i < graphemes.length && isAsciiWordChar(graphemes[i])) {
        const cur = graphemes[i];
        wordGs.push(cur);
        units += measureGraphemeUnits(cur);
        i += 1;
        // Break long URLs / hyphenated identifiers right after delimiter chars
        if (isUrlBreakAfterChar(cur) && wordGs.length >= 2) {
          break;
        }
        // Keep trailing punctuation attached to numbers like `1,024` or `94.5%`
        if (
          i < graphemes.length &&
          (graphemes[i] === ',' || graphemes[i] === ':') &&
          i + 1 < graphemes.length &&
          /[0-9]/.test(graphemes[i + 1])
        ) {
          wordGs.push(graphemes[i]);
          units += measureGraphemeUnits(graphemes[i]);
          i += 1;
        }
      }
      tokens.push({
        text: wordGs.join(''),
        graphemes: wordGs,
        units,
        isSpace: false,
        isWordLike: true,
      });
      continue;
    }

    tokens.push({
      text: g,
      graphemes: [g],
      units: measureGraphemeUnits(g),
      isSpace: false,
      isWordLike: false,
    });
    i += 1;
  }

  return tokens;
}

function fitWithEllipsis(lineText: string, maxUnits: number): string {
  const ellipsisUnits = 0.85;
  const budget = Math.max(0.5, maxUnits - ellipsisUnits);
  const gs = splitGraphemes(lineText);
  let out = '';
  let used = 0;
  for (const g of gs) {
    const w = measureGraphemeUnits(g);
    if (used + w > budget && out.length > 0) break;
    out += g;
    used += w;
  }
  return `${out.trimEnd()}…`;
}

/**
 * Deterministic multi-line SVG text layout with CJK kinsoku rules, grapheme safety,
 * word/URL protection, and strict termination guarantees.
 */
export function layoutSvgText(text: string, options: SvgTextLayoutOptions): SvgTextLayoutResult {
  const safe = toWellFormedUnicode(text).replace(/\r\n/g, '\n').replace(/\r/g, '\n').trim();
  const maxUnits = Math.max(2, options.maxLineUnits);
  const maxLines = Math.max(1, Math.floor(options.maxLines));
  const lineHeight = Math.round(options.fontSize * (options.lineHeightRatio ?? 1.5));

  if (!safe) {
    return {
      lines: [],
      lineCount: 0,
      lineHeight,
      height: 0,
      truncated: false,
      overflow: false,
    };
  }

  const allLines: string[] = [];
  const paragraphs = safe.split('\n');

  for (const rawPara of paragraphs) {
    const para = rawPara.trim();
    if (!para) continue;

    const tokens = tokenizeParagraph(para);
    let curTokens: LayoutToken[] = [];
    let curUnits = 0;

    const flushLine = () => {
      while (curTokens.length > 0 && curTokens[curTokens.length - 1].isSpace) {
        curUnits -= curTokens.pop()!.units;
      }
      if (curTokens.length > 0) {
        allLines.push(curTokens.map((t) => t.text).join(''));
      }
      curTokens = [];
      curUnits = 0;
    };

    const pushOversizedToken = (tok: LayoutToken) => {
      // Force-split single oversized token at grapheme boundaries (guaranteed ≥1 grapheme/line)
      let part = '';
      let partUnits = 0;
      for (const g of tok.graphemes) {
        const gw = measureGraphemeUnits(g);
        if (part.length > 0 && partUnits + gw > maxUnits) {
          allLines.push(part);
          part = g;
          partUnits = gw;
        } else {
          part += g;
          partUnits += gw;
        }
      }
      if (part) {
        curTokens = [
          {
            text: part,
            graphemes: splitGraphemes(part),
            units: partUnits,
            isSpace: false,
            isWordLike: tok.isWordLike,
          },
        ];
        curUnits = partUnits;
      }
    };

    for (const tok of tokens) {
      if (curTokens.length === 0 && tok.isSpace) {
        continue;
      }

      if (curUnits + tok.units <= maxUnits) {
        curTokens.push(tok);
        curUnits += tok.units;
        continue;
      }

      // Kinsoku #1: Line-start forbidden punctuation — squeeze slightly (+0.85u) if single char fits,
      // otherwise pull the previous non-space token onto the next line (only if >= 2 tokens exist).
      if (!tok.isSpace && tok.graphemes.length === 1 && LINE_START_FORBIDDEN.has(tok.text)) {
        if (curUnits + tok.units <= maxUnits + 0.85) {
          curTokens.push(tok);
          curUnits += tok.units;
          continue;
        }
        if (curTokens.length >= 2) {
          const pulled = curTokens.pop()!;
          curUnits -= pulled.units;
          flushLine();
          if (pulled.units + tok.units <= maxUnits) {
            curTokens = [pulled, tok];
            curUnits = pulled.units + tok.units;
          } else {
            // Degenerate narrow width: emit pulled alone, then tok cleanly without loop
            allLines.push(pulled.text);
            curTokens = [tok];
            curUnits = tok.units;
          }
          continue;
        }
      }

      // Kinsoku #2: Line-end forbidden opening punctuation — pull it onto the next line with `tok`
      if (
        curTokens.length >= 2 &&
        curTokens[curTokens.length - 1].graphemes.length === 1 &&
        LINE_END_FORBIDDEN.has(curTokens[curTokens.length - 1].text)
      ) {
        const opener = curTokens.pop()!;
        curUnits -= opener.units;
        flushLine();
        if (opener.units + tok.units <= maxUnits) {
          curTokens = [opener, tok];
          curUnits = opener.units + tok.units;
        } else {
          allLines.push(opener.text);
          if (tok.units > maxUnits && tok.graphemes.length > 1) {
            pushOversizedToken(tok);
          } else {
            curTokens = [tok];
            curUnits = tok.units;
          }
        }
        continue;
      }

      flushLine();
      if (tok.isSpace) continue;
      if (tok.units > maxUnits && tok.graphemes.length > 1) {
        pushOversizedToken(tok);
      } else {
        curTokens = [tok];
        curUnits = tok.units;
      }
    }

    flushLine();
  }

  const overflow = allLines.length > maxLines;
  let finalLines: string[];
  if (overflow) {
    finalLines = allLines.slice(0, maxLines);
    finalLines[maxLines - 1] = fitWithEllipsis(finalLines[maxLines - 1], maxUnits);
  } else {
    finalLines = allLines;
  }

  return {
    lines: finalLines,
    lineCount: finalLines.length,
    lineHeight,
    height: finalLines.length * lineHeight,
    truncated: overflow,
    overflow,
  };
}

/**
 * Compute dynamic badge pill width and safely truncated label within `[minWidth, maxWidth]`.
 */
export function computeBadgeLayout(
  rawText: string,
  options: {
    fontSize: number;
    padX?: number;
    minWidth?: number;
    maxWidth?: number;
  },
): BadgeLayoutResult {
  const safe = toWellFormedUnicode(rawText).replace(/\r?\n/g, ' ').trim();
  const padX = options.padX ?? 16;
  const minWidth = options.minWidth ?? 88;
  const maxWidth = options.maxWidth ?? 260;

  const maxTextUnits = Math.max(2, (maxWidth - padX * 2) / options.fontSize);
  const rawUnits = measureTextUnits(safe);
  let text = safe;
  let truncated = false;
  if (rawUnits > maxTextUnits) {
    text = fitWithEllipsis(safe, maxTextUnits);
    truncated = true;
  }
  const finalUnits = measureTextUnits(text);
  const rawWidth = Math.ceil(finalUnits * options.fontSize + padX * 2);
  const width = Math.max(minWidth, Math.min(maxWidth, rawWidth));
  return { text, width, truncated };
}
