/**
 * Re-export shim for Veronica's domain-neutral CAP-05 SVG Typography & Grapheme Layout Engine.
 * Preserves backward compatibility for WeChat internal modules and tests while keeping
 * a single source of truth in `apps/web/lib/workspace/svgTextLayout.ts`.
 */

export {
  computeBadgeLayout,
  isWellFormedUnicode,
  layoutSvgText,
  measureGraphemeUnits,
  measureTextUnits,
  safeTruncateGraphemes,
  safeTruncateText,
  splitGraphemes,
  toWellFormedUnicode,
  type BadgeLayoutResult,
  type SvgTextLayoutOptions,
  type SvgTextLayoutResult,
} from '../../lib/workspace/svgTextLayout.ts';
