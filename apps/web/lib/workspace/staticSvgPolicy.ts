/**
 * Strict Static SVG Input Contract & Normalization Guard for Client Rasterization (CAP-05).
 *
 * Pure TypeScript (zero React, zero DOM, zero external dependencies).
 *
 * Security invariants (fail-closed, non-relaxable):
 * - Enforces a fixed static SVG allowlist: callers may optionally narrow allowed tags,
 *   attributes, or byte/depth limits, but may NEVER widen them or admit scripts, `<style>`,
 *   `<foreignObject>`, `<image>`, `<use>`, SMIL animations, event handlers, or external URLs.
 * - Rejects XML DTDs, entity/element/attlist declarations, CDATA sections, processing
 *   instructions (`<?...?>`), and comments (`<!--`) BEFORE XML parsing.
 * - Enforces single `<svg>` root element, exact SVG namespace (`http://www.w3.org/2000/svg`),
 *   bounded finite `viewBox`, element count cap, path `d` complexity caps, safe color/paint
 *   value domains, and bounded target raster dimensions (`<= 4096px`, `<= 16 MP`).
 */

import {
  verifyCompiledScriptlessHtml,
  type CompilerOutputPolicy,
} from './compilerOutputGuard.ts';
import { isWellFormedUnicode, utf8ByteLength } from './htmlCompileUtils.ts';

export const SVG_XML_NAMESPACE = 'http://www.w3.org/2000/svg';

export const STATIC_SVG_RASTER_LIMITS = {
  maxSvgBytes: 512 * 1024,
  maxDomDepth: 16,
  maxElements: 2000,
  maxSinglePathChars: 16_384,
  maxTotalPathChars: 256 * 1024,
  maxViewBoxSpan: 16_384,
  maxRasterDimensionPx: 4096,
  maxRasterTotalPixels: 16_777_216,
} as const;

const PAINT_ATTRS = new Set(['fill', 'stroke']);
const SAFE_PAINT_VALUE_RE =
  /^(?:none|currentcolor|transparent|#[0-9a-f]{3,8}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\))$/i;
const SAFE_BG_COLOR_RE =
  /^(?:#[0-9a-f]{3,8}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\))$/i;
const FORBIDDEN_XML_DIRECTIVE_RE = /<!(?:doctype|entity|element|attlist|notation|\[cdata\[|--)|<\?/i;
const FORBIDDEN_URI_OR_REF_RE = /\b(?:url\s*\(|javascript\s*:|vbscript\s*:|data\s*:|https?\s*:)/i;
const SAFE_VIEWBOX_RE =
  /^\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s*$/;
const SAFE_FONT_FAMILY_RE = /^[A-Za-z0-9\s,'"-]{1,240}$/;

export const STRICT_STATIC_SVG_ALLOWED_TAGS: ReadonlySet<string> = new Set([
  'svg',
  'g',
  'rect',
  'circle',
  'ellipse',
  'line',
  'polyline',
  'polygon',
  'path',
  'text',
  'tspan',
]);

export const STRICT_STATIC_SVG_ALLOWED_ATTRIBUTES: ReadonlySet<string> = new Set([
  'xmlns',
  'viewbox',
  'width',
  'height',
  'preserveaspectratio',
  'shape-rendering',
  'role',
  'aria-label',
  'x',
  'y',
  'dx',
  'dy',
  'rx',
  'ry',
  'cx',
  'cy',
  'r',
  'x1',
  'y1',
  'x2',
  'y2',
  'd',
  'points',
  'fill',
  'fill-opacity',
  'fill-rule',
  'stroke',
  'stroke-width',
  'stroke-opacity',
  'stroke-dasharray',
  'stroke-linecap',
  'stroke-linejoin',
  'opacity',
  'font-family',
  'font-size',
  'font-weight',
  'letter-spacing',
  'text-anchor',
  'dominant-baseline',
]);

/**
 * Non-relaxable platform policy for standalone static SVG rasterization.
 */
export const STRICT_STATIC_SVG_RASTER_POLICY: CompilerOutputPolicy = {
  allowedTags: STRICT_STATIC_SVG_ALLOWED_TAGS,
  allowedAttributes: STRICT_STATIC_SVG_ALLOWED_ATTRIBUTES,
  allowedSmilAttributeNames: new Set(),
  maxLengthBytes: STATIC_SVG_RASTER_LIMITS.maxSvgBytes,
  maxDomDepth: STATIC_SVG_RASTER_LIMITS.maxDomDepth,
  validateElement({ tagName, attrs, addReason }) {
    for (const [attrName, rawVal] of attrs.entries()) {
      const val = rawVal.trim();
      if (attrName === 'xmlns') {
        if (tagName !== 'svg' || val !== SVG_XML_NAMESPACE) {
          addReason('svg-invalid-xmlns');
        }
        continue;
      }
      if (FORBIDDEN_URI_OR_REF_RE.test(val)) {
        addReason(`svg-forbidden-reference:${attrName}`);
      }
      if (PAINT_ATTRS.has(attrName) && val && !SAFE_PAINT_VALUE_RE.test(val)) {
        addReason(`svg-invalid-paint:${attrName}`);
      }
      if (attrName === 'font-family' && val && !SAFE_FONT_FAMILY_RE.test(val)) {
        addReason('svg-invalid-font-family');
      }
      if (attrName === 'd' && val.length > STATIC_SVG_RASTER_LIMITS.maxSinglePathChars) {
        addReason('svg-path-too-complex');
      }
    }
  },
};

export interface StaticSvgRasterPrepareOptions {
  /** Target output raster width in pixels (`1..4096`). */
  width: number;
  /** Target output raster height in pixels (`1..4096`). */
  height: number;
  /** Optional solid canvas background color (hex or rgb/rgba only). */
  backgroundColor?: string;
  /**
   * Optional caller policy that can ONLY narrow (intersect) allowed tags/attributes
   * and lower byte/depth caps; it can never relax `STRICT_STATIC_SVG_RASTER_POLICY`.
   */
  narrowPolicy?: Partial<
    Pick<CompilerOutputPolicy, 'allowedTags' | 'allowedAttributes' | 'maxLengthBytes' | 'maxDomDepth' | 'validateElement'>
  >;
}

export interface PreparedStaticSvgResult {
  safe: boolean;
  reasons: readonly string[];
  svg?: string;
  width: number;
  height: number;
  viewBox?: { minX: number; minY: number; width: number; height: number };
  backgroundColor?: string;
  effectivePolicy: CompilerOutputPolicy;
}

function intersectSets(base: ReadonlySet<string>, narrow?: ReadonlySet<string>): ReadonlySet<string> {
  if (!narrow) return base;
  const out = new Set<string>();
  for (const item of base) {
    if (narrow.has(item)) out.add(item);
  }
  return out;
}

export function buildEffectiveStaticSvgPolicy(
  narrowPolicy?: StaticSvgRasterPrepareOptions['narrowPolicy'],
): CompilerOutputPolicy {
  if (!narrowPolicy) return STRICT_STATIC_SVG_RASTER_POLICY;
  const baseValidate = STRICT_STATIC_SVG_RASTER_POLICY.validateElement;
  const extraValidate = narrowPolicy.validateElement;
  return {
    allowedTags: intersectSets(STRICT_STATIC_SVG_ALLOWED_TAGS, narrowPolicy.allowedTags),
    allowedAttributes: intersectSets(STRICT_STATIC_SVG_ALLOWED_ATTRIBUTES, narrowPolicy.allowedAttributes),
    allowedSmilAttributeNames: new Set(),
    maxLengthBytes: Math.min(
      STATIC_SVG_RASTER_LIMITS.maxSvgBytes,
      typeof narrowPolicy.maxLengthBytes === 'number' && narrowPolicy.maxLengthBytes > 0
        ? Math.floor(narrowPolicy.maxLengthBytes)
        : STATIC_SVG_RASTER_LIMITS.maxSvgBytes,
    ),
    maxDomDepth: Math.min(
      STATIC_SVG_RASTER_LIMITS.maxDomDepth,
      typeof narrowPolicy.maxDomDepth === 'number' && narrowPolicy.maxDomDepth > 0
        ? Math.floor(narrowPolicy.maxDomDepth)
        : STATIC_SVG_RASTER_LIMITS.maxDomDepth,
    ),
    validateElement(ctx) {
      baseValidate?.(ctx);
      extraValidate?.(ctx);
    },
  };
}

function parseRootSvgAttributes(openTag: string): Map<string, string> {
  const attrs = new Map<string, string>();
  const attrRe = /([A-Za-z_][A-Za-z0-9_:-]*)\s*=\s*(?:"([^"]*)"|'([^']*)')/g;
  let m: RegExpExecArray | null;
  while ((m = attrRe.exec(openTag)) !== null) {
    attrs.set(m[1].toLowerCase(), m[2] ?? m[3] ?? '');
  }
  return attrs;
}

function rewriteRootSvgDimensions(svg: string, width: number, height: number): string {
  const openMatch = /^<svg\b([^>]*)>/i.exec(svg);
  if (!openMatch) return svg;
  const rawAttrs = openMatch[1];
  const stripped = rawAttrs
    .replace(/\s+\b(?:width|height)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '')
    .trim();
  const rebuiltOpen = `<svg ${stripped}${stripped ? ' ' : ''}width="${width}" height="${height}">`;
  return rebuiltOpen + svg.slice(openMatch[0].length);
}

/**
 * Validate and normalize a standalone static SVG string fail-closed before browser
 * XML parsing and offscreen `<canvas>` rasterization.
 */
export function prepareSafeSvgForRasterization(
  rawSvg: string,
  options: StaticSvgRasterPrepareOptions,
): PreparedStaticSvgResult {
  const reasons: string[] = [];
  const addReason = (r: string) => {
    if (!reasons.includes(r)) reasons.push(r);
  };

  const effectivePolicy = buildEffectiveStaticSvgPolicy(options.narrowPolicy);
  const width = Number.isInteger(options.width) ? options.width : -1;
  const height = Number.isInteger(options.height) ? options.height : -1;

  if (
    width < 1 ||
    height < 1 ||
    width > STATIC_SVG_RASTER_LIMITS.maxRasterDimensionPx ||
    height > STATIC_SVG_RASTER_LIMITS.maxRasterDimensionPx
  ) {
    addReason('svg-invalid-target-dimensions');
  } else if (width * height > STATIC_SVG_RASTER_LIMITS.maxRasterTotalPixels) {
    addReason('svg-pixel-budget-exceeded');
  }

  let normalizedBg: string | undefined;
  if (options.backgroundColor !== undefined) {
    const bg = options.backgroundColor.trim();
    if (!SAFE_BG_COLOR_RE.test(bg)) {
      addReason('svg-invalid-background-color');
    } else {
      normalizedBg = bg;
    }
  }

  if (typeof rawSvg !== 'string' || !rawSvg.trim()) {
    addReason('svg-empty-input');
    return { safe: false, reasons, width, height, effectivePolicy };
  }

  const trimmed = rawSvg.trim();
  if (trimmed.includes('\u0000') || !isWellFormedUnicode(trimmed)) {
    addReason('svg-malformed-unicode');
  }
  if (utf8ByteLength(trimmed) > effectivePolicy.maxLengthBytes) {
    addReason('svg-byte-limit-exceeded');
  }
  if (FORBIDDEN_XML_DIRECTIVE_RE.test(trimmed)) {
    addReason('svg-forbidden-xml-directive');
  }

  // Must be a single `<svg ...>...</svg>` document with zero leading/trailing sibling markup
  if (!/^<svg\b[^>]*>[\s\S]*<\/svg>$/i.test(trimmed)) {
    addReason('svg-invalid-root-envelope');
  }

  const svgOpenTags = trimmed.match(/<svg\b/gi);
  if (!svgOpenTags || svgOpenTags.length !== 1) {
    addReason('svg-multiple-or-missing-svg-root');
  }

  // Element count and aggregate path complexity caps
  const allStartTags = trimmed.match(/<[a-zA-Z][a-zA-Z0-9:-]*\b/g);
  if (allStartTags && allStartTags.length > STATIC_SVG_RASTER_LIMITS.maxElements) {
    addReason('svg-element-limit-exceeded');
  }
  let totalPathChars = 0;
  const pathAttrRe = /\bd\s*=\s*(?:"([^"]*)"|'([^']*)')/gi;
  let pm: RegExpExecArray | null;
  while ((pm = pathAttrRe.exec(trimmed)) !== null) {
    const dVal = pm[1] ?? pm[2] ?? '';
    totalPathChars += dVal.length;
    if (dVal.length > STATIC_SVG_RASTER_LIMITS.maxSinglePathChars) {
      addReason('svg-path-too-complex');
    }
  }
  if (totalPathChars > STATIC_SVG_RASTER_LIMITS.maxTotalPathChars) {
    addReason('svg-total-path-budget-exceeded');
  }

  // Inspect root `<svg>` namespace and bounded `viewBox`
  let parsedViewBox: PreparedStaticSvgResult['viewBox'];
  const rootOpen = /^<svg\b[^>]*>/i.exec(trimmed);
  if (rootOpen) {
    const rootAttrs = parseRootSvgAttributes(rootOpen[0]);
    if (rootAttrs.get('xmlns') !== SVG_XML_NAMESPACE) {
      addReason('svg-missing-or-invalid-xmlns');
    }
    const vbRaw = rootAttrs.get('viewbox') ?? '';
    const vbMatch = SAFE_VIEWBOX_RE.exec(vbRaw);
    if (!vbMatch) {
      addReason('svg-missing-or-invalid-viewbox');
    } else {
      const minX = Number.parseFloat(vbMatch[1]);
      const minY = Number.parseFloat(vbMatch[2]);
      const vbW = Number.parseFloat(vbMatch[3]);
      const vbH = Number.parseFloat(vbMatch[4]);
      if (
        !Number.isFinite(minX) ||
        !Number.isFinite(minY) ||
        !Number.isFinite(vbW) ||
        !Number.isFinite(vbH) ||
        vbW <= 0 ||
        vbH <= 0 ||
        vbW > STATIC_SVG_RASTER_LIMITS.maxViewBoxSpan ||
        vbH > STATIC_SVG_RASTER_LIMITS.maxViewBoxSpan
      ) {
        addReason('svg-viewbox-out-of-bounds');
      } else {
        parsedViewBox = { minX, minY, width: vbW, height: vbH };
      }
    }
  }

  // Run full CAP-05 structural compiler-output guard on input
  const initialGuard = verifyCompiledScriptlessHtml(trimmed, effectivePolicy);
  if (!initialGuard.safe) {
    for (const r of initialGuard.reasons) addReason(r);
  }

  if (reasons.length > 0) {
    return { safe: false, reasons, width, height, viewBox: parsedViewBox, effectivePolicy };
  }

  const normalizedSvg = rewriteRootSvgDimensions(trimmed, width, height);
  const finalGuard = verifyCompiledScriptlessHtml(normalizedSvg, effectivePolicy);
  if (!finalGuard.safe) {
    for (const r of finalGuard.reasons) addReason(r);
    return { safe: false, reasons, width, height, viewBox: parsedViewBox, effectivePolicy };
  }

  return {
    safe: true,
    reasons: [],
    svg: normalizedSvg,
    width,
    height,
    viewBox: parsedViewBox,
    backgroundColor: normalizedBg,
    effectivePolicy,
  };
}
