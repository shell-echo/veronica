/**
 * Compiler-Scoped Track 2 Scriptless Frame Guard (Domain-Neutral Platform Primitive).
 *
 * Honesty & Scope Boundary:
 * - This guard is STRICTLY scoped to verifying deterministic output from trusted internal
 *   compilers. It is NOT a general-purpose untrusted HTML sanitizer and MUST NEVER be fed
 *   raw user- or model-authored HTML.
 * - Combines structural tag/attribute/stack/depth/UTF-8 byte validation (usable in both
 *   Node tests and browsers) with a browser-side standard `DOMParser` + `namespaceURI` pass
 *   (`verifyCompiledFragmentInBrowserDom`) before mounting inside
 *   `<iframe sandbox="" referrerPolicy="no-referrer">` with strict CSP.
 * - Domain-specific policies (such as SVG/SMIL allowlists for a specific publishing target)
 *   live inside the owning plugin, never inside this domain-neutral platform primitive.
 */

import { utf8ByteLength } from './htmlCompileUtils.ts';

export const TRACK2_SCRIPTLESS_CSP =
  "default-src 'none'; script-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'; style-src 'unsafe-inline'; img-src data:";

export interface CompiledScriptlessFragment {
  readonly __brand: 'CompiledScriptlessFragment';
  readonly compilerId: string;
  readonly compilerVersion: string;
  readonly html: string;
}

export function createCompiledScriptlessFragment(params: {
  compilerId: string;
  compilerVersion: string;
  html: string;
}): CompiledScriptlessFragment {
  if (!params.compilerId.trim() || !params.compilerVersion.trim()) {
    throw new Error('track2-compiler-provenance-required');
  }
  return {
    __brand: 'CompiledScriptlessFragment',
    compilerId: params.compilerId.trim(),
    compilerVersion: params.compilerVersion.trim(),
    html: params.html,
  };
}

export interface ScriptlessSafetyResult {
  safe: boolean;
  reasons: string[];
}

export interface CompilerOutputPolicy {
  allowedTags: ReadonlySet<string>;
  /** Explicit allowlist of permitted lowercase attribute names across elements. */
  allowedAttributes?: ReadonlySet<string>;
  allowedSmilAttributeNames: ReadonlySet<string>;
  /** Maximum UTF-8 byte length of the compiled HTML fragment. */
  maxLengthBytes: number;
  /** Maximum allowed element nesting depth (default 32). */
  maxDomDepth?: number;
  /**
   * Optional domain-specific element/attribute rule hook supplied by the owning plugin.
   * Runs monotonically alongside platform security checks: can only add rejections, never bypass them.
   */
  validateElement?: (ctx: {
    tagName: string;
    attrs: ReadonlyMap<string, string>;
    addReason: (reason: string) => void;
  }) => void;
}

/**
 * Domain-neutral conservative default policy allowing semantic scriptless prose only
 * (zero SVG/SMIL animation elements). Domain plugins supply their own explicit policy.
 */
export const CONSERVATIVE_SCRIPTLESS_POLICY: CompilerOutputPolicy = {
  allowedTags: new Set([
    'section', 'article', 'div', 'p', 'span', 'strong', 'em', 'b', 'i', 'br', 'hr',
    'h1', 'h2', 'h3', 'h4', 'ul', 'ol', 'li', 'blockquote', 'pre', 'code',
    'table', 'thead', 'tbody', 'tr', 'th', 'td', 'img',
  ]),
  allowedAttributes: new Set([
    'style', 'role', 'aria-label', 'title', 'alt', 'src', 'width', 'height',
    'colspan', 'rowspan', 'align', 'dir', 'lang',
  ]),
  allowedSmilAttributeNames: new Set(),
  maxLengthBytes: 512 * 1024,
  maxDomDepth: 24,
};

const FORBIDDEN_TAG_SET = new Set([
  'script', 'style', 'foreignobject', 'iframe', 'object', 'embed', 'applet',
  'link', 'meta', 'base', 'form', 'input', 'button', 'textarea', 'select',
  'animatemotion', 'mpath', 'use', 'audio', 'video', 'source', 'portal', 'frame', 'frameset',
]);

const HTML_VOID_TAG_SET = new Set(['br', 'hr', 'img']);
const SVG_TAG_SET = new Set([
  'svg', 'g', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'path', 'text', 'tspan',
  'defs', 'lineargradient', 'radialgradient', 'stop', 'clippath',
  'animate', 'animatetransform', 'set',
]);

const HTML_NAMESPACE = 'http://www.w3.org/1999/xhtml';
const SVG_NAMESPACE = 'http://www.w3.org/2000/svg';

const SAFE_ATTR_NAME_RE = /^[a-z][a-z0-9_:-]{0,47}$/;
const SAFE_COLOR_RE = /^(?:none|currentcolor|transparent|#[0-9a-f]{3,8}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\))$/i;
const SAFE_DUR_RE = /^(?:0|[1-9]\d{0,2})(?:\.\d{1,3})?(?:ms|s)$/;
const SAFE_NUM_RE = /^-?(?:0|[1-9]\d{0,4})(?:\.\d{1,4})?$/;
const SAFE_TRANSFORM_TYPE_SET = new Set(['translate', 'scale', 'rotate', 'skewx', 'skewy']);
const SAFE_BEGIN_TOKEN_RE = /^(?:(?:click|touchstart)(?:\+(?:0|[1-9]\d{0,2})(?:\.\d{1,3})?(?:ms|s))?|(?:0|[1-9]\d{0,2})(?:\.\d{1,3})?(?:ms|s))$/i;

function decodeBasicEntities(value: string): string {
  return value
    .replace(/&#x([0-9a-f]+);?/gi, (_, hex) => {
      const cp = Number.parseInt(hex, 16);
      return Number.isFinite(cp) && cp > 0 && cp <= 0x10ffff ? String.fromCodePoint(cp) : '';
    })
    .replace(/&#([0-9]+);?/g, (_, dec) => {
      const cp = Number.parseInt(dec, 10);
      return Number.isFinite(cp) && cp > 0 && cp <= 0x10ffff ? String.fromCodePoint(cp) : '';
    })
    .replace(/&quot;/gi, '"')
    .replace(/&apos;/gi, "'")
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&amp;/gi, '&');
}

function addReason(reasons: string[], reason: string): void {
  if (!reasons.includes(reason)) {
    reasons.push(reason);
  }
}

function checkSmilTagAttributes(
  tagName: string,
  attrs: Map<string, string>,
  policy: CompilerOutputPolicy,
  reasons: string[],
): void {
  const attrName = decodeBasicEntities(attrs.get('attributename') ?? '').trim().toLowerCase();
  if (!attrName || !policy.allowedSmilAttributeNames.has(attrName)) {
    addReason(reasons, `disallowed-smil-attributeName:${attrName || 'missing'}`);
    return;
  }

  const begin = decodeBasicEntities(attrs.get('begin') ?? '').trim();
  if (begin) {
    const tokens = begin.split(';').map((t) => t.trim()).filter(Boolean);
    if (tokens.length === 0 || tokens.some((t) => !SAFE_BEGIN_TOKEN_RE.test(t))) {
      addReason(reasons, `disallowed-smil-begin:${begin}`);
    }
  }

  const dur = decodeBasicEntities(attrs.get('dur') ?? '').trim();
  if (dur && !SAFE_DUR_RE.test(dur)) {
    addReason(reasons, `invalid-smil-dur:${dur}`);
  }

  const fill = decodeBasicEntities(attrs.get('fill') ?? '').trim().toLowerCase();
  if (fill && fill !== 'freeze' && fill !== 'remove') {
    addReason(reasons, `invalid-smil-fill:${fill}`);
  }

  const repeatCount = decodeBasicEntities(attrs.get('repeatcount') ?? '').trim().toLowerCase();
  if (repeatCount && repeatCount !== 'indefinite' && !/^[1-9]\d{0,2}$/.test(repeatCount)) {
    addReason(reasons, `invalid-smil-repeatCount:${repeatCount}`);
  }

  if (tagName === 'animatetransform') {
    const tfType = decodeBasicEntities(attrs.get('type') ?? '').trim().toLowerCase();
    if (!tfType || !SAFE_TRANSFORM_TYPE_SET.has(tfType)) {
      addReason(reasons, `invalid-smil-transform-type:${tfType || 'missing'}`);
    }
  }

  const checkValueToken = (rawVal: string) => {
    const val = decodeBasicEntities(rawVal).trim();
    if (!val) return;
    if (attrName === 'opacity') {
      const n = Number.parseFloat(val);
      if (!SAFE_NUM_RE.test(val) || !Number.isFinite(n) || n < 0 || n > 1) {
        addReason(reasons, `invalid-smil-opacity-value:${val}`);
      }
    } else if (attrName === 'visibility') {
      if (val !== 'visible' && val !== 'hidden') {
        addReason(reasons, `invalid-smil-visibility-value:${val}`);
      }
    } else if (attrName === 'fill') {
      if (!SAFE_COLOR_RE.test(val)) {
        addReason(reasons, `invalid-smil-paint-fill:${val}`);
      }
    } else if (
      attrName === 'width' ||
      attrName === 'height' ||
      attrName === 'x' ||
      attrName === 'y' ||
      attrName === 'stroke-dashoffset'
    ) {
      const stripped = val.endsWith('%') ? val.slice(0, -1) : val;
      const n = Number.parseFloat(stripped);
      if (!SAFE_NUM_RE.test(stripped) || !Number.isFinite(n) || Math.abs(n) > 10_000) {
        addReason(reasons, `invalid-smil-numeric-value:${attrName}:${val}`);
      }
    } else if (attrName === 'transform') {
      const parts = val.split(/[\s,]+/).filter(Boolean);
      if (parts.length === 0 || parts.length > 6 || parts.some((p) => !SAFE_NUM_RE.test(p))) {
        addReason(reasons, `invalid-smil-transform-value:${val}`);
      }
    }
  };

  for (const key of ['from', 'to'] as const) {
    const v = attrs.get(key);
    if (v !== undefined) checkValueToken(v);
  }
  const vals = attrs.get('values');
  if (vals !== undefined) {
    for (const part of vals.split(';')) {
      checkValueToken(part);
    }
  }
}

function checkCommonAttributes(
  tagName: string,
  attrs: Map<string, string>,
  policy: CompilerOutputPolicy,
  reasons: string[],
): void {
  for (const [rawName, rawVal] of attrs.entries()) {
    const name = rawName.toLowerCase();
    const decoded = decodeBasicEntities(rawVal).replace(/\u0000/g, '').trim();
    const lowerVal = decoded.toLowerCase();

    if (!SAFE_ATTR_NAME_RE.test(name)) {
      addReason(reasons, `invalid-attribute-name:${name}`);
      continue;
    }
    if (name.startsWith('on')) {
      addReason(reasons, 'inline-event-handler-forbidden');
      continue;
    }
    if (name === 'id') {
      addReason(reasons, 'id-attribute-forbidden');
      continue;
    }
    if (name === 'href' || name === 'xlink:href' || name === 'srcdoc' || name === 'formaction' || name === 'action') {
      addReason(reasons, `forbidden-navigation-attr:${name}`);
      continue;
    }
    if (policy.allowedAttributes && !policy.allowedAttributes.has(name)) {
      addReason(reasons, `disallowed-attribute:${name}`);
      continue;
    }
    if (name === 'xmlns') {
      if (decoded !== SVG_NAMESPACE && decoded !== HTML_NAMESPACE) {
        addReason(reasons, `disallowed-xmlns:${decoded}`);
      }
      continue;
    }
    if (name === 'src') {
      if (tagName !== 'img' || !/^data:image\/(?:png|jpeg|jpg|webp|gif);base64,[a-z0-9+/=]+$/i.test(decoded)) {
        addReason(reasons, 'disallowed-src-value');
      }
      continue;
    }
    if (/\b(?:javascript|vbscript)\s*:/i.test(lowerVal)) {
      addReason(reasons, 'script-scheme-forbidden');
    }
    if (/data\s*:\s*(?:text\/html|image\/svg\+xml|application\/)/i.test(lowerVal)) {
      addReason(reasons, 'unsafe-data-uri-forbidden');
    }
    if (name === 'style') {
      if (/url\s*\(/i.test(lowerVal) || /expression\s*\(/i.test(lowerVal) || /@import/i.test(lowerVal) || /behavior\s*:/i.test(lowerVal)) {
        addReason(reasons, 'unsafe-style-value-forbidden');
      }
      if (/!important/i.test(lowerVal)) {
        addReason(reasons, 'important-style-forbidden');
      }
    } else if (/url\s*\(/i.test(lowerVal)) {
      addReason(reasons, 'external-url-function-forbidden');
    }
  }
}

/**
 * Deterministic structural verification of compiler-emitted HTML/SVG/SMIL output.
 * Fail-closed on UTF-8 byte cap, open/close tag balance, max DOM depth, comments, CDATA,
 * PI/DOCTYPE, malformed tags, unquoted/duplicate/unlisted attributes, forbidden tags,
 * or out-of-policy SMIL animations.
 */
export function verifyCompiledScriptlessHtml(
  input: string | CompiledScriptlessFragment,
  policy: CompilerOutputPolicy = CONSERVATIVE_SCRIPTLESS_POLICY,
): ScriptlessSafetyResult {
  const html =
    typeof input === 'string'
      ? input
      : input && typeof input === 'object' && input.__brand === 'CompiledScriptlessFragment'
        ? input.html
        : '';
  const reasons: string[] = [];
  if (typeof html !== 'string' || !html.trim()) {
    return { safe: false, reasons: ['empty-compiled-html'] };
  }
  if (utf8ByteLength(html) > policy.maxLengthBytes) {
    return { safe: false, reasons: ['compiled-html-size-exceeded'] };
  }
  if (html.includes('\u0000')) {
    return { safe: false, reasons: ['nul-byte-forbidden'] };
  }
  if (/<!--|<!\[CDATA\[|<\?|<!DOCTYPE/i.test(html)) {
    addReason(reasons, 'markup-directive-or-comment-forbidden');
  }

  const maxDepth = policy.maxDomDepth ?? 32;
  const tagStack: string[] = [];
  let svgDepth = 0;

  let i = 0;
  const n = html.length;
  while (i < n) {
    const lt = html.indexOf('<', i);
    if (lt === -1) break;
    i = lt + 1;
    if (i >= n) {
      addReason(reasons, 'truncated-tag');
      break;
    }

    const isClosing = html[i] === '/';
    if (isClosing) i += 1;

    const nameStart = i;
    while (i < n && /[A-Za-z0-9:-]/.test(html[i])) i += 1;
    const rawTagName = html.slice(nameStart, i);
    if (!rawTagName) {
      addReason(reasons, 'malformed-tag-syntax');
      break;
    }
    const tagName = rawTagName.toLowerCase();

    if (FORBIDDEN_TAG_SET.has(tagName) || !policy.allowedTags.has(tagName)) {
      addReason(reasons, `forbidden-tag:${tagName}`);
    }

    const attrs = new Map<string, string>();
    let closedProperly = false;
    let selfClosing = false;
    while (i < n) {
      while (i < n && /\s/.test(html[i])) i += 1;
      if (i >= n) break;
      if (html[i] === '>') {
        i += 1;
        closedProperly = true;
        break;
      }
      if (html[i] === '/' && html[i + 1] === '>') {
        i += 2;
        closedProperly = true;
        selfClosing = true;
        break;
      }
      if (isClosing) {
        addReason(reasons, 'closing-tag-attributes-forbidden');
        break;
      }

      const attrStart = i;
      while (i < n && !/[\s=/>"'<]/.test(html[i])) i += 1;
      const attrName = html.slice(attrStart, i).toLowerCase();
      if (!attrName) {
        addReason(reasons, 'malformed-attribute-syntax');
        break;
      }
      while (i < n && /\s/.test(html[i])) i += 1;

      let attrVal = '';
      if (html[i] === '=') {
        i += 1;
        while (i < n && /\s/.test(html[i])) i += 1;
        const quote = html[i];
        if (quote !== '"' && quote !== "'") {
          addReason(reasons, `unquoted-attribute-forbidden:${attrName}`);
          while (i < n && !/[\s>]/.test(html[i])) i += 1;
        } else {
          i += 1;
          const valStart = i;
          const closeIdx = html.indexOf(quote, valStart);
          if (closeIdx === -1) {
            addReason(reasons, `unterminated-attribute-quote:${attrName}`);
            i = n;
            break;
          }
          attrVal = html.slice(valStart, closeIdx);
          i = closeIdx + 1;
        }
      } else {
        // Deterministic compiler always emits quoted key="value" attributes; reject valueless attributes
        addReason(reasons, `valueless-attribute-forbidden:${attrName}`);
      }

      if (attrs.has(attrName)) {
        addReason(reasons, `duplicate-attribute-forbidden:${attrName}`);
      } else {
        attrs.set(attrName, attrVal);
      }
    }

    if (!closedProperly) {
      addReason(reasons, `unclosed-tag:${tagName}`);
      break;
    }

    if (isClosing) {
      if (HTML_VOID_TAG_SET.has(tagName)) {
        addReason(reasons, `unexpected-void-closing-tag:${tagName}`);
      } else if (tagStack.length === 0 || tagStack[tagStack.length - 1] !== tagName) {
        addReason(reasons, `mismatched-closing-tag:${tagName}`);
      } else {
        tagStack.pop();
        if (tagName === 'svg' && svgDepth > 0) svgDepth -= 1;
      }
    } else {
      const elemDepth = tagStack.length + 1;
      if (elemDepth > maxDepth) {
        addReason(reasons, `max-dom-depth-exceeded:${maxDepth}`);
      }
      if (selfClosing && !HTML_VOID_TAG_SET.has(tagName) && !SVG_TAG_SET.has(tagName)) {
        addReason(reasons, `html-nonvoid-self-closing-forbidden:${tagName}`);
      }
      if (tagName !== 'svg') {
        const isSvgChildTag = SVG_TAG_SET.has(tagName);
        if (isSvgChildTag && svgDepth === 0) {
          addReason(reasons, `svg-element-outside-svg-root:${tagName}`);
        } else if (!isSvgChildTag && svgDepth > 0) {
          addReason(reasons, `html-element-inside-svg-forbidden:${tagName}`);
        }
      }
      checkCommonAttributes(tagName, attrs, policy, reasons);
      if (tagName === 'animate' || tagName === 'animatetransform' || tagName === 'set') {
        checkSmilTagAttributes(tagName, attrs, policy, reasons);
      }
      if (policy.validateElement) {
        policy.validateElement({
          tagName,
          attrs,
          addReason: (reason) => addReason(reasons, reason),
        });
      }
      if (!selfClosing && !HTML_VOID_TAG_SET.has(tagName)) {
        tagStack.push(tagName);
        if (tagName === 'svg') svgDepth += 1;
      }
    }
  }

  if (tagStack.length > 0) {
    addReason(reasons, `unbalanced-open-tags:${tagStack.join(',')}`);
  }

  return { safe: reasons.length === 0, reasons };
}

/**
 * Browser-side defense-in-depth verification using standard `DOMParser` before mounting
 * into `<iframe sandbox="">`. Verifies `namespaceURI` (HTML vs SVG), tree depth, and
 * full attribute/SMIL policies. Falls back to structural verification in Node tests.
 */
export function verifyCompiledFragmentInBrowserDom(
  input: string | CompiledScriptlessFragment,
  policy: CompilerOutputPolicy = CONSERVATIVE_SCRIPTLESS_POLICY,
): ScriptlessSafetyResult {
  const html =
    typeof input === 'string'
      ? input
      : input && typeof input === 'object' && input.__brand === 'CompiledScriptlessFragment'
        ? input.html
        : '';
  const structural = verifyCompiledScriptlessHtml(html, policy);
  if (!structural.safe) return structural;
  if (typeof DOMParser === 'undefined') return structural;

  const reasons: string[] = [];
  const maxDepth = policy.maxDomDepth ?? 32;
  try {
    const doc = new DOMParser().parseFromString(`<div>${html}</div>`, 'text/html');
    const root = doc.body.firstElementChild;
    if (!root) return { safe: false, reasons: ['dom-parse-empty'] };

    const walk = (node: Element, depth: number) => {
      if (depth > maxDepth) {
        addReason(reasons, `dom-max-depth-exceeded:${maxDepth}`);
        return;
      }
      const tag = node.tagName.toLowerCase();
      if (FORBIDDEN_TAG_SET.has(tag) || !policy.allowedTags.has(tag)) {
        addReason(reasons, `dom-forbidden-tag:${tag}`);
      }
      const ns = node.namespaceURI;
      const expectedNs = SVG_TAG_SET.has(tag) ? SVG_NAMESPACE : HTML_NAMESPACE;
      if (ns !== expectedNs) {
        addReason(reasons, `dom-namespace-mismatch:${tag}:${ns ?? 'null'}`);
      }
      const attrs = new Map<string, string>();
      for (const attr of Array.from(node.attributes)) {
        attrs.set(attr.name.toLowerCase(), attr.value);
      }
      checkCommonAttributes(tag, attrs, policy, reasons);
      if (tag === 'animate' || tag === 'animatetransform' || tag === 'set') {
        checkSmilTagAttributes(tag, attrs, policy, reasons);
      }
      if (policy.validateElement) {
        policy.validateElement({
          tagName: tag,
          attrs,
          addReason: (reason) => addReason(reasons, reason),
        });
      }
      for (const child of Array.from(node.children)) {
        walk(child, depth + 1);
      }
    };

    for (const child of Array.from(root.children)) {
      walk(child, 1);
    }
  } catch {
    return { safe: false, reasons: ['dom-parser-error'] };
  }

  return { safe: reasons.length === 0, reasons };
}
