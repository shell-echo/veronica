/**
 * Tier-1 Browser-Safe WeChat Official Account Compliance & SMIL Safety Validator.
 *
 * Runs deterministically in pure TypeScript (zero Puppeteer/Node dependencies) to verify:
 * 1. Official WeChat MP Draft Box field & content size limits (draft/add).
 * 2. Official plugin_spec.html & verify-article-structure@0.2.41 static rules (1.1–4.5).
 * 3. Strict SMIL attribute + value allowlisting before mounting the compiler-only SMIL iframe.
 *
 * Honesty invariant: Tier-1 checks NEVER claim Tier-2 Puppeteer multi-viewport layout validation
 * has passed; `tier2Status` remains `'unavailable'` until an isolated Tier-2 worker verifies it.
 */

import {
  verifyCompiledFragmentInBrowserDom,
  type CompilerOutputPolicy,
  type ScriptlessSafetyResult,
} from '../../lib/workspace/compilerOutputGuard.ts';
import { buildSafeDownloadableHtmlDocument } from '../../lib/workspace/htmlCompileUtils.ts';
import {
  WECHAT_LIMITS,
  WECHAT_SPEC_RULEPACK,
  type WeChatArticleAst,
} from './articleSchema.ts';
import type { WeChatCompilationResult } from './compiler.ts';
import { isWellFormedUnicode } from './svgTextLayout.ts';

/**
 * WeChat-owned Track 2 compiler output policy (lives strictly inside the WeChat plugin,
 * never inside domain-neutral `apps/web/lib/workspace/`).
 */
export const WECHAT_TRACK2_POLICY: CompilerOutputPolicy = {
  allowedTags: new Set([
    'section', 'div', 'p', 'span', 'strong', 'em', 'b', 'i', 'br', 'hr',
    'h1', 'h2', 'h3', 'h4', 'ul', 'ol', 'li', 'blockquote', 'pre', 'code',
    'table', 'thead', 'tbody', 'tr', 'th', 'td', 'img',
    'svg', 'g', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'path', 'text', 'tspan',
    'defs', 'lineargradient', 'radialgradient', 'stop', 'clippath',
    'animate', 'animatetransform', 'set',
  ]),
  allowedAttributes: new Set([
    'style', 'role', 'aria-label', 'title', 'alt', 'src', 'width', 'height',
    'colspan', 'rowspan', 'align', 'dir', 'lang',
    'data-ignore-width', 'data-mode', 'data-role',
    'xmlns', 'viewbox', 'preserveaspectratio',
    'x', 'y', 'cx', 'cy', 'r', 'rx', 'ry', 'x1', 'y1', 'x2', 'y2', 'd', 'points',
    'fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-dashoffset',
    'stroke-linecap', 'stroke-linejoin', 'opacity', 'visibility', 'transform',
    'font-size', 'font-weight', 'text-anchor', 'dominant-baseline', 'letter-spacing',
    'offset', 'stop-color', 'stop-opacity',
    'attributename', 'begin', 'dur', 'from', 'to', 'values', 'repeatcount', 'type', 'calcmode', 'keytimes', 'keysplines', 'restart',
  ]),
  allowedSmilAttributeNames: new Set([
    'opacity',
    'transform',
    'visibility',
    'width',
    'height',
    'x',
    'y',
    'stroke-dashoffset',
    'fill',
  ]),
  maxLengthBytes: WECHAT_LIMITS.maxContentBytes,
  maxDomDepth: 24,
  validateElement({ tagName, attrs, addReason }) {
    // WeChat plugin_spec.html Rule 1.7: any SMIL `touchstart` trigger must also include `click`
    // so iOS/Android touchscreens and desktop previews both work consistently.
    if (tagName === 'animate' || tagName === 'animatetransform' || tagName === 'set') {
      const begin = (attrs.get('begin') ?? '').trim();
      if (begin) {
        const baseTokens = new Set(
          begin
            .split(';')
            .map((t) => t.trim().toLowerCase().split('+')[0])
            .filter(Boolean),
        );
        if (baseTokens.has('touchstart') && !baseTokens.has('click')) {
          addReason('spec-1.7-touchstart-without-click');
        }
      }
    }
  },
};

/** Stricter static-degraded WeChat export policy: forbids SMIL animation elements altogether. */
export const WECHAT_STATIC_TRACK2_POLICY: CompilerOutputPolicy = {
  ...WECHAT_TRACK2_POLICY,
  allowedTags: new Set(
    Array.from(WECHAT_TRACK2_POLICY.allowedTags).filter(
      (tag) => tag !== 'animate' && tag !== 'animatetransform' && tag !== 'set',
    ),
  ),
  allowedSmilAttributeNames: new Set(),
};

export type ComplianceSeverity = 'error' | 'warning' | 'info';

export interface WeChatComplianceIssue {
  ruleId: string;
  severity: ComplianceSeverity;
  message: string;
  messageZh: string;
}

export interface WeChatValidationReport {
  rulepack: typeof WECHAT_SPEC_RULEPACK;
  tier1Status: 'passed' | 'warnings' | 'failed';
  tier2Status: 'unavailable' | 'pending' | 'passed' | 'failed' | 'stale';
  smilSafeForPreview: boolean;
  issues: readonly WeChatComplianceIssue[];
  metrics: {
    charCount: number;
    maxChars: number;
    utf8Bytes: number;
    maxBytes: number;
    maxDomDepth: number;
    interactiveBlockCount: number;
    totalBlocks: number;
  };
}

const UNICODE_ESCAPE_RE = /\\u[0-9a-fA-F]{4}/;

/**
 * Strict post-compile SMIL security check delegated to Veronica's shared Track 2
 * structural compiler-output guard BEFORE rendering inside `<iframe sandbox="">`.
 */
export function verifyCompiledSmilSafety(html: string): { safe: boolean; reasons: string[] } {
  return verifyCompiledFragmentInBrowserDom(html, WECHAT_TRACK2_POLICY);
}

export type WeChatExportKind =
  | 'interactive_rich_copy'
  | 'static_copy'
  | 'interactive_copy'
  | 'download_html';

export interface WeChatExportValidationResult extends ScriptlessSafetyResult {
  kind: WeChatExportKind;
  documentHtml?: string;
}

const PLAIN_TEXT_MD_TRIGGER_RULES: ReadonlyArray<{ code: string; re: RegExp }> = [
  { code: 'plain-text-markdown-bullet', re: /^[ \t]*[-*+][ \t]+/ },
  { code: 'plain-text-markdown-hr', re: /^[ \t]*---+[ \t]*$/ },
  { code: 'plain-text-markdown-fence', re: /^[ \t]*(?:```|~~~)/ },
  { code: 'plain-text-markdown-heading', re: /^[ \t]*#{1,6}[ \t]+/ },
  { code: 'plain-text-markdown-ordered', re: /^[ \t]*\d+\.[ \t]+/ },
];

/**
 * Detect line-start Markdown tokens in `text/plain` that trigger WeChat ProseMirror's
 * "检测到 Markdown 语法" popup on paste (strictly per-line `[ \t]*` matching).
 */
export function findPlainTextMarkdownTriggers(plainText: string): string[] {
  const hits: string[] = [];
  const lines = plainText.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');
  for (const line of lines) {
    for (const rule of PLAIN_TEXT_MD_TRIGGER_RULES) {
      if (rule.re.test(line) && !hits.includes(rule.code)) {
        hits.push(rule.code);
      }
    }
  }
  return hits;
}

/** True HTML void tags only — SVG elements like `<rect></rect>` use explicit `/>` or closing tags. */
const HTML_VOID_TAGS_FOR_GRADIENT_SCAN = new Set(['br', 'hr', 'img']);

/**
 * Structured tag-stack check for WeChat spec 4.1.3: verifies no container carrying
 * `linear-gradient` / `radial-gradient` (single or double quoted) contains non-whitespace
 * visible text nodes.
 */
export function hasTextInsideGradientContainer(html: string): boolean {
  let gradientDepth = 0;
  const stack: Array<{ tag: string; isGradient: boolean }> = [];
  const tokenRe = /(<\/?[a-zA-Z][a-zA-Z0-9:-]*\b[^>]*?>)|([^<]+)/g;
  let match: RegExpExecArray | null;
  while ((match = tokenRe.exec(html)) !== null) {
    const tagToken = match[1];
    const textToken = match[2];
    if (textToken !== undefined) {
      if (gradientDepth > 0 && textToken.trim().length > 0) {
        return true;
      }
      continue;
    }
    if (!tagToken) continue;
    const isClosing = tagToken.startsWith('</');
    const nameMatch = /^<\/?([a-zA-Z][a-zA-Z0-9:-]*)/.exec(tagToken);
    if (!nameMatch) continue;
    const tag = nameMatch[1].toLowerCase();
    const selfClosing = tagToken.endsWith('/>') || HTML_VOID_TAGS_FOR_GRADIENT_SCAN.has(tag);
    if (isClosing) {
      // Only pop if matching open tag exists on stack; never unwind past mismatched tags blindly
      let matchIdx = -1;
      for (let k = stack.length - 1; k >= 0; k -= 1) {
        if (stack[k].tag === tag) {
          matchIdx = k;
          break;
        }
      }
      if (matchIdx >= 0) {
        while (stack.length > matchIdx) {
          const popped = stack.pop()!;
          if (popped.isGradient) gradientDepth = Math.max(0, gradientDepth - 1);
        }
      }
    } else if (!selfClosing) {
      const styleMatch = /\bstyle\s*=\s*(?:"([^"]*)"|'([^']*)')/i.exec(tagToken);
      const styleVal = styleMatch ? (styleMatch[1] ?? styleMatch[2] ?? '') : '';
      const hasGrad = /(?:linear|radial)-gradient\s*\(/i.test(styleVal);
      stack.push({ tag, isGradient: hasGrad });
      if (hasGrad) gradientDepth += 1;
    }
  }
  return false;
}

/**
 * Independent final-artifact export gate run before clipboard copy or file download.
 * Executes both structural and browser standard DOMParser verification when available.
 */
export function validateWeChatExportPayload(
  kind: WeChatExportKind,
  compiled: WeChatCompilationResult,
  title: string,
): WeChatExportValidationResult {
  if (kind === 'static_copy') {
    const check = verifyCompiledFragmentInBrowserDom(compiled.staticHtml, WECHAT_STATIC_TRACK2_POLICY);
    const reasons = [...check.reasons];
    if (!isWellFormedUnicode(compiled.staticHtml)) {
      reasons.push('lone-surrogate-in-static-html');
    }
    if (!compiled.plainText.trim()) {
      reasons.push('empty-plain-text-fallback');
    } else {
      if (!isWellFormedUnicode(compiled.plainText)) {
        reasons.push('lone-surrogate-in-plain-text');
      }
      for (const trigger of findPlainTextMarkdownTriggers(compiled.plainText)) {
        reasons.push(trigger);
      }
    }
    return { kind, safe: reasons.length === 0, reasons };
  }

  const interactiveCheck = verifyCompiledFragmentInBrowserDom(compiled.html, WECHAT_TRACK2_POLICY);
  const reasons = [...interactiveCheck.reasons];
  if (!isWellFormedUnicode(compiled.html)) {
    reasons.push('lone-surrogate-in-interactive-html');
  }

  if (kind === 'interactive_rich_copy') {
    if (!compiled.plainText.trim()) {
      reasons.push('empty-plain-text-fallback');
    } else {
      if (!isWellFormedUnicode(compiled.plainText)) {
        reasons.push('lone-surrogate-in-plain-text');
      }
      for (const trigger of findPlainTextMarkdownTriggers(compiled.plainText)) {
        reasons.push(trigger);
      }
    }
    return { kind, safe: reasons.length === 0, reasons };
  }

  if (reasons.length > 0) {
    return { kind, safe: false, reasons };
  }

  if (kind === 'interactive_copy') {
    return { kind, safe: true, reasons: [] };
  }

  const documentHtml = buildSafeDownloadableHtmlDocument({
    title: title || 'WeChat Article',
    bodyHtml: compiled.html,
    lang: 'zh-CN',
    maxWidthPx: 677,
  });
  if (/<script\b/i.test(documentHtml)) {
    return { kind, safe: false, reasons: ['download-document-contains-script'] };
  }
  return { kind, safe: true, reasons: [], documentHtml };
}

export function validateWeChatCompilation(
  ast: WeChatArticleAst,
  compiled: WeChatCompilationResult,
): WeChatValidationReport {
  const issues: WeChatComplianceIssue[] = [];
  const html = compiled.html;

  // 1. Official draft/add metadata limits
  if (!ast.meta.title.trim()) {
    issues.push({
      ruleId: 'api.draft.title_missing',
      severity: 'warning',
      message: 'Article title is empty (required by draft/add).',
      messageZh: '尚未设置文章标题（草稿箱接口必填）。',
    });
  } else if (ast.meta.title.length > WECHAT_LIMITS.maxTitleChars) {
    issues.push({
      ruleId: 'api.draft.title_length',
      severity: 'error',
      message: `Title exceeds WeChat draft/add limit (${ast.meta.title.length}/${WECHAT_LIMITS.maxTitleChars} chars).`,
      messageZh: `标题超过微信草稿箱上限（${ast.meta.title.length}/${WECHAT_LIMITS.maxTitleChars} 字）。`,
    });
  }
  if (UNICODE_ESCAPE_RE.test(ast.meta.title) || UNICODE_ESCAPE_RE.test(ast.meta.author)) {
    issues.push({
      ruleId: 'api.draft.unicode_escape',
      severity: 'error',
      message: 'Title/author must not contain literal \\uXXXX escape sequences.',
      messageZh: '标题或作者不可包含 \\uXXXX 转义字符。',
    });
  }
  if (ast.meta.author.length > WECHAT_LIMITS.maxAuthorChars) {
    issues.push({
      ruleId: 'api.draft.author_length',
      severity: 'error',
      message: `Author exceeds WeChat limit (${ast.meta.author.length}/${WECHAT_LIMITS.maxAuthorChars} chars).`,
      messageZh: `作者名超过微信上限（${ast.meta.author.length}/${WECHAT_LIMITS.maxAuthorChars} 字）。`,
    });
  }
  if (ast.meta.digest.length > WECHAT_LIMITS.maxDigestChars) {
    issues.push({
      ruleId: 'api.draft.digest_length',
      severity: 'warning',
      message: `Digest exceeds WeChat limit (${ast.meta.digest.length}/${WECHAT_LIMITS.maxDigestChars} chars).`,
      messageZh: `摘要超过微信上限（${ast.meta.digest.length}/${WECHAT_LIMITS.maxDigestChars} 字）。`,
    });
  }

  // 2. Content character & byte budgets
  if (compiled.charCount >= WECHAT_LIMITS.maxContentChars) {
    issues.push({
      ruleId: 'api.draft.content_chars',
      severity: 'error',
      message: `Compiled HTML exceeds 20,000-character draft/add ceiling (${compiled.charCount}).`,
      messageZh: `编译后正文达到或超过 20,000 字符草稿箱红线（当前 ${compiled.charCount} 字符）。`,
    });
  } else if (compiled.charCount >= WECHAT_LIMITS.warnContentChars) {
    issues.push({
      ruleId: 'api.draft.content_chars_warn',
      severity: 'warning',
      message: `Compiled HTML is approaching 20,000-character ceiling (${compiled.charCount}/20,000).`,
      messageZh: `正文字符数接近 20,000 上限（${compiled.charCount}/20,000），建议精简模块。`,
    });
  }
  if (compiled.utf8Bytes >= WECHAT_LIMITS.maxContentBytes) {
    issues.push({
      ruleId: 'api.draft.content_bytes',
      severity: 'error',
      message: `Compiled HTML exceeds 1 MB draft/add ceiling (${compiled.utf8Bytes} bytes).`,
      messageZh: `编译后正文字节数超过 1 MB 红线（${compiled.utf8Bytes} bytes）。`,
    });
  }

  // 3. WeChat HTML/CSS/SVG sanitizer & plugin_spec static rules
  if (/\sid\s*=/i.test(html)) {
    issues.push({
      ruleId: 'mp.sanitizer.id_attr',
      severity: 'error',
      message: 'HTML/SVG contains id attributes that WeChat MP strips on save.',
      messageZh: '检测到 id 属性，微信保存时会被清洗导致交互失效。',
    });
  }
  if (/<style\b/i.test(html)) {
    issues.push({
      ruleId: 'mp.sanitizer.style_tag',
      severity: 'error',
      message: 'HTML contains <style> tag stripped by WeChat MP.',
      messageZh: '检测到 <style> 标签，微信后台会直接过滤。',
    });
  }
  if (/!important/i.test(html)) {
    issues.push({
      ruleId: 'spec.4.5.2.important',
      severity: 'error',
      message: 'CSS !important breaks WeChat Dark Mode conversion (spec 4.5.2).',
      messageZh: '违反规范 4.5.2：禁止使用 !important，避免破坏暗黑模式转换。',
    });
  }
  if (/font-family\s*:/i.test(html)) {
    issues.push({
      ruleId: 'spec.3.font_family',
      severity: 'warning',
      message: 'Custom font-family may render inconsistently on iOS 17+ (spec 3).',
      messageZh: '违反规范 3：不建议设置自定义 font-family，应沿用公众号默认字体栈。',
    });
  }
  if (/caret-color\s*:\s*(?:transparent|rgba\(\s*0\s*,\s*0\s*,\s*0\s*,\s*0\s*\))/i.test(html)) {
    issues.push({
      ruleId: 'spec.1.2.caret_color',
      severity: 'error',
      message: 'Transparent caret-color hides cursor in MP editor (spec 1.2).',
      messageZh: '违反规范 1.2：禁止将光标颜色设为全透明。',
    });
  }
  const smallLineHeightRe = /line-height\s*:\s*(?:0(?:\.0+)?(?:px|em|rem|%)?|0\.\d+)(?:\s*;|\s*"|$)/i;
  if (smallLineHeightRe.test(html) || smallLineHeightRe.test(compiled.staticHtml)) {
    issues.push({
      ruleId: 'spec.1.3.line_height',
      severity: 'error',
      message: 'line-height < 1 (or 0) triggers WeChat MP structure check #1.3 line-height warning.',
      messageZh: '违反规范 1.3：检测到 line-height 过小（如 line-height:0），公众号内容结构检测会报行高异常。',
    });
  }
  if (hasTextInsideGradientContainer(html) || hasTextInsideGradientContainer(compiled.staticHtml)) {
    issues.push({
      ruleId: 'spec.4.1.3.text_over_gradient',
      severity: 'error',
      message: 'Visible text placed inside a gradient background container breaks Dark Mode (spec 4.1.3).',
      messageZh: '违反规范 4.1.3：渐变背景容器内包含可见文字，暗黑模式下易出现对比度失效。',
    });
  }
  if (
    !isWellFormedUnicode(html) ||
    !isWellFormedUnicode(compiled.staticHtml) ||
    !isWellFormedUnicode(compiled.plainText)
  ) {
    issues.push({
      ruleId: 'spec.svg.lone_surrogate',
      severity: 'error',
      message: 'Compiled output contains unpaired UTF-16 surrogate code units.',
      messageZh: '编译产物包含孤立 UTF-16 代理字符（可能截断了 Emoji）。',
    });
  }
  const plainMdTriggers = findPlainTextMarkdownTriggers(compiled.plainText);
  if (plainMdTriggers.length > 0) {
    issues.push({
      ruleId: 'spec.mp.plain_text_markdown',
      severity: 'warning',
      message: `Plain-text fallback contains Markdown paste triggers (${plainMdTriggers.join(', ')}).`,
      messageZh: '纯文本兜底内容包含易触发微信「检测到 Markdown 语法」的符号，建议修改正文行首符号后再富文本粘贴。',
    });
  }
  if (/text-align\s*:\s*(?:start|end)\b/i.test(html)) {
    issues.push({
      ruleId: 'spec.1.6.text_align',
      severity: 'error',
      message: 'text-align: start/end causes cross-device alignment drift (spec 1.6).',
      messageZh: '违反规范 1.6：禁止使用 text-align: start / end。',
    });
  }
  const negMarginRe = /margin(?:-(?:top|right|bottom|left))?\s*:\s*[^;"]*-\s*(\d+(?:\.\d+)?)px/gi;
  let negMatch: RegExpExecArray | null;
  while ((negMatch = negMarginRe.exec(html)) !== null) {
    if (Number(negMatch[1]) >= 50) {
      issues.push({
        ruleId: 'spec.1.9.negative_margin',
        severity: 'error',
        message: `Negative margin -${negMatch[1]}px exceeds 50px occlusion limit (spec 1.9).`,
        messageZh: `违反规范 1.9：检测到 -${negMatch[1]}px 负外边距（≥50px 易遮挡正文）。`,
      });
      break;
    }
  }
  if (compiled.maxDomDepth > WECHAT_LIMITS.maxNestingDepth) {
    issues.push({
      ruleId: 'spec.2.1.nesting_depth',
      severity: 'warning',
      message: `DOM nesting depth (${compiled.maxDomDepth}) exceeds 10-layer safe target (spec 2.1).`,
      messageZh: `DOM 嵌套深度为 ${compiled.maxDomDepth} 层，建议控制在 10 层以内（规范 2.1）。`,
    });
  }

  // 4. SMIL safety gate
  const smilCheck = verifyCompiledSmilSafety(html);
  for (const reason of smilCheck.reasons) {
    issues.push({
      ruleId: `smil.safety.${reason}`,
      severity: 'error',
      message: `SMIL safety gate rejected compiled output: ${reason}.`,
      messageZh: `SMIL 安全校验未通过：${reason}。`,
    });
  }

  // 5. Clipboard advisory when interactive SMIL blocks are present
  if (compiled.interactiveBlockCount > 0) {
    issues.push({
      ruleId: 'mp.delivery.clipboard_degrade',
      severity: 'info',
      message: `${compiled.interactiveBlockCount} interactive block(s): "Copy Interactive" writes dual-MIME SMIL HTML (verified to survive paste & draft save in WeChat's new ProseMirror editor); use "Copy Static" as a lossless fallback for legacy editors.`,
      messageZh: `含 ${compiled.interactiveBlockCount} 个点击互动模块：主按钮「复制互动富文本」已适配新版公众号编辑器（粘贴与保存草稿均完整保留 SMIL 点击动画）；若需兼容旧版编辑器或纯静态展示，可使用「复制静态版」。`,
    });
  }

  const hasErrors = issues.some((i) => i.severity === 'error');
  const hasWarnings = issues.some((i) => i.severity === 'warning');

  return {
    rulepack: WECHAT_SPEC_RULEPACK,
    tier1Status: hasErrors ? 'failed' : hasWarnings ? 'warnings' : 'passed',
    tier2Status: 'unavailable',
    smilSafeForPreview: smilCheck.safe,
    issues,
    metrics: {
      charCount: compiled.charCount,
      maxChars: WECHAT_LIMITS.maxContentChars,
      utf8Bytes: compiled.utf8Bytes,
      maxBytes: WECHAT_LIMITS.maxContentBytes,
      maxDomDepth: compiled.maxDomDepth,
      interactiveBlockCount: compiled.interactiveBlockCount,
      totalBlocks: compiled.totalBlocks,
    },
  };
}
