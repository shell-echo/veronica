/**
 * Xiaohongshu Interactive Note Compliance Checker & Scriptless Export Gate.
 *
 * Enforces authentic Xiaohongshu platform limits:
 *  - Title <= 20 characters
 *  - Body <= 1,000 characters
 *  - Slide cards: 1..18 (3:4 ratio)
 *  - Hashtags: <= 10 tags, valid format, zero duplicates
 *  - Strict rejection of banned `<script>`, inline `on*` handlers, and raw HTML tags
 *  - Reuses platform CAP-05 `verifyCompiledScriptlessHtml` for every exported slide SVG
 */

import {
  verifyCompiledScriptlessHtml,
  type CompilerOutputPolicy,
} from '../../lib/workspace/compilerOutputGuard.ts';
import {
  XIAOHONGSHU_LIMITS,
  XIAOHONGSHU_SPEC_RULEPACK,
  countDisplayChars,
  isWellFormedUnicode,
  type XiaohongshuCard,
  type XiaohongshuNoteAst,
} from './noteSchema.ts';
import {
  buildXiaohongshuOfflineBundleBodyHtml,
  buildXiaohongshuOfflineBundleHtml,
} from './svgCardExporter.ts';

export type XiaohongshuIssueSeverity = 'error' | 'warning' | 'info';

export interface XiaohongshuComplianceIssue {
  ruleId: string;
  severity: XiaohongshuIssueSeverity;
  message: string;
  messageZh: string;
}

export interface XiaohongshuComplianceMetrics {
  titleChars: number;
  maxTitleChars: number;
  bodyChars: number;
  maxBodyChars: number;
  cardCount: number;
  minCards: number;
  maxCards: number;
  hashtagCount: number;
  maxHashtags: number;
}

export interface XiaohongshuValidationReport {
  status: 'passed' | 'warnings' | 'failed';
  rulepack: typeof XIAOHONGSHU_SPEC_RULEPACK;
  metrics: XiaohongshuComplianceMetrics;
  issues: readonly XiaohongshuComplianceIssue[];
}

export interface XiaohongshuExportGateResult {
  safe: boolean;
  reasons: readonly string[];
  report: XiaohongshuValidationReport;
  bundleHtml?: string;
}

/**
 * Strict zero-script static SVG policy passed to platform `verifyCompiledScriptlessHtml` (CAP-05).
 */
export const XIAOHONGSHU_SVG_POLICY: CompilerOutputPolicy = {
  allowedTags: new Set([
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
  ]),
  allowedAttributes: new Set([
    'xmlns',
    'viewbox',
    'width',
    'height',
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
    'stroke',
    'stroke-width',
    'stroke-opacity',
    'stroke-dasharray',
    'stroke-linecap',
    'opacity',
    'font-family',
    'font-size',
    'font-weight',
    'letter-spacing',
    'text-anchor',
    'dominant-baseline',
  ]),
  allowedSmilAttributeNames: new Set(),
  maxLengthBytes: 256 * 1024,
  maxDomDepth: 12,
};

export const XIAOHONGSHU_BUNDLE_BODY_POLICY: CompilerOutputPolicy = {
  allowedTags: new Set([
    'article',
    'section',
    'div',
    'h1',
    'p',
    'span',
    'br',
    'pre',
    ...XIAOHONGSHU_SVG_POLICY.allowedTags,
  ]),
  allowedAttributes: new Set([
    'style',
    ...(XIAOHONGSHU_SVG_POLICY.allowedAttributes ?? []),
  ]),
  allowedSmilAttributeNames: new Set(),
  maxLengthBytes: 2 * 1024 * 1024,
  maxDomDepth: 16,
};

const BANNED_SCRIPT_OR_HTML_RE =
  /<\s*\/?\s*(?:script|iframe|object|embed|foreignobject|style|link|meta|form|input|svg|img|div|span|p|a|br|html|body)\b|\b(?:javascript|vbscript)\s*:|data\s*:\s*(?:text\/html|image\/svg\+xml)|\bon[a-z]{2,20}\s*=/i;

const INVALID_HASHTAG_RE = /[\s#<>"'`\\/\u0000-\u001f]/;

export function containsBannedMarkupOrScript(text: string): boolean {
  if (!text) return false;
  return BANNED_SCRIPT_OR_HTML_RE.test(text);
}

function collectCardTextFields(card: XiaohongshuCard): string[] {
  const fields: string[] = [];
  if (card.badge) fields.push(card.badge);
  if (card.footerNote) fields.push(card.footerNote);

  switch (card.type) {
    case 'cover_poster':
      if (card.kicker) fields.push(card.kicker);
      fields.push(card.headline);
      if (card.subtitle) fields.push(card.subtitle);
      if (card.highlights) fields.push(...card.highlights);
      break;
    case 'list_card':
      fields.push(card.title);
      if (card.subtitle) fields.push(card.subtitle);
      for (const it of card.items) {
        if (it.index) fields.push(it.index);
        fields.push(it.heading);
        if (it.detail) fields.push(it.detail);
        if (it.tag) fields.push(it.tag);
      }
      break;
    case 'comparison_card':
      fields.push(card.title, card.leftTitle, card.rightTitle);
      fields.push(...card.leftItems, ...card.rightItems);
      if (card.verdict) fields.push(card.verdict);
      break;
    case 'quote_card':
      fields.push(card.quote);
      if (card.author) fields.push(card.author);
      if (card.context) fields.push(card.context);
      if (card.takeaway) fields.push(card.takeaway);
      break;
    case 'steps_card':
      fields.push(card.title);
      if (card.subtitle) fields.push(card.subtitle);
      for (const st of card.steps) {
        if (st.step) fields.push(st.step);
        fields.push(st.title, st.detail);
      }
      break;
    case 'stat_card':
      fields.push(card.title);
      if (card.subtitle) fields.push(card.subtitle);
      for (const st of card.stats) {
        fields.push(st.value, st.label);
        if (st.note) fields.push(st.note);
      }
      if (card.takeaway) fields.push(card.takeaway);
      break;
    case 'checklist_card':
      fields.push(card.title);
      if (card.subtitle) fields.push(card.subtitle);
      for (const it of card.items) {
        fields.push(it.text);
        if (it.note) fields.push(it.note);
      }
      if (card.tip) fields.push(card.tip);
      break;
  }
  return fields;
}

export function verifyXiaohongshuSlideSvg(svg: string): { safe: boolean; reasons: string[] } {
  if (!isWellFormedUnicode(svg)) {
    return { safe: false, reasons: ['malformed-unicode-surrogate'] };
  }
  return verifyCompiledScriptlessHtml(svg, XIAOHONGSHU_SVG_POLICY);
}

export function validateXiaohongshuNote(
  ast: XiaohongshuNoteAst,
  options?: { slideSvgs?: readonly string[]; requireTitle?: boolean },
): XiaohongshuValidationReport {
  const issues: XiaohongshuComplianceIssue[] = [];
  const titleChars = countDisplayChars(ast.meta.title.trim());
  const bodyChars = countDisplayChars(ast.meta.body.trim());
  const cardCount = ast.cards.length;
  const hashtagCount = ast.meta.hashtags.length;

  // 1. Title compliance (<= 20 chars)
  if (options?.requireTitle !== false && titleChars === 0) {
    issues.push({
      ruleId: 'xhs.title.required',
      severity: 'error',
      message: 'Xiaohongshu note title is required (1–20 characters).',
      messageZh: '小红书笔记标题不能为空（限 1–20 字）。',
    });
  } else if (titleChars > XIAOHONGSHU_LIMITS.maxTitleChars) {
    issues.push({
      ruleId: 'xhs.title.max_length',
      severity: 'error',
      message: `Title has ${titleChars} characters, exceeding Xiaohongshu's ${XIAOHONGSHU_LIMITS.maxTitleChars}-character limit.`,
      messageZh: `标题共 ${titleChars} 字，超出小红书 ${XIAOHONGSHU_LIMITS.maxTitleChars} 字上限，请精简标题。`,
    });
  } else if (titleChars > XIAOHONGSHU_LIMITS.warnTitleChars) {
    issues.push({
      ruleId: 'xhs.title.near_limit',
      severity: 'info',
      message: `Title is ${titleChars}/${XIAOHONGSHU_LIMITS.maxTitleChars} characters (close to platform ceiling).`,
      messageZh: `标题已用 ${titleChars}/${XIAOHONGSHU_LIMITS.maxTitleChars} 字，接近小红书上限。`,
    });
  }

  // 2. Caption body compliance (<= 1000 chars)
  if (bodyChars > XIAOHONGSHU_LIMITS.maxBodyChars) {
    issues.push({
      ruleId: 'xhs.body.max_length',
      severity: 'error',
      message: `Caption body has ${bodyChars} characters, exceeding Xiaohongshu's ${XIAOHONGSHU_LIMITS.maxBodyChars}-character limit.`,
      messageZh: `正文文案共 ${bodyChars} 字，超出小红书 ${XIAOHONGSHU_LIMITS.maxBodyChars} 字上限。`,
    });
  } else if (bodyChars > XIAOHONGSHU_LIMITS.warnBodyChars) {
    issues.push({
      ruleId: 'xhs.body.near_limit',
      severity: 'warning',
      message: `Caption body is ${bodyChars}/${XIAOHONGSHU_LIMITS.maxBodyChars} characters.`,
      messageZh: `正文文案已达 ${bodyChars}/${XIAOHONGSHU_LIMITS.maxBodyChars} 字，建议预留话题标签空间。`,
    });
  } else if (bodyChars === 0) {
    issues.push({
      ruleId: 'xhs.body.empty',
      severity: 'warning',
      message: 'Note caption body is empty; add concise copy with emojis for higher engagement.',
      messageZh: '正文文案为空，建议补充精炼种草/干货文案提升互动率。',
    });
  }

  // 3. Slide card count compliance (1..18)
  if (cardCount < XIAOHONGSHU_LIMITS.minCards || cardCount > XIAOHONGSHU_LIMITS.maxCards) {
    issues.push({
      ruleId: 'xhs.cards.range',
      severity: 'error',
      message: `Slide card count is ${cardCount}; Xiaohongshu allows ${XIAOHONGSHU_LIMITS.minCards}–${XIAOHONGSHU_LIMITS.maxCards} cards.`,
      messageZh: `当前卡片数量为 ${cardCount} 张，小红书图文规范要求 ${XIAOHONGSHU_LIMITS.minCards}–${XIAOHONGSHU_LIMITS.maxCards} 张 3:4 卡片。`,
    });
  }

  // 4. Hashtag count, format & deduplication
  if (hashtagCount > XIAOHONGSHU_LIMITS.maxHashtags) {
    issues.push({
      ruleId: 'xhs.hashtags.max_count',
      severity: 'error',
      message: `Hashtag count is ${hashtagCount}, exceeding the ${XIAOHONGSHU_LIMITS.maxHashtags}-tag limit.`,
      messageZh: `话题标签共 ${hashtagCount} 个，超出最多 ${XIAOHONGSHU_LIMITS.maxHashtags} 个的规范限制。`,
    });
  } else if (hashtagCount === 0) {
    issues.push({
      ruleId: 'xhs.hashtags.recommended',
      severity: 'info',
      message: 'No #hashtags set; adding 3–6 relevant hashtags improves Xiaohongshu discovery.',
      messageZh: '尚未配置话题标签，建议添加 3–6 个精准 #话题 提升曝光。',
    });
  }

  const seenTags = new Set<string>();
  let hasDuplicateTag = false;
  for (const tag of ast.meta.hashtags) {
    const lower = tag.toLowerCase();
    if (seenTags.has(lower)) {
      hasDuplicateTag = true;
    } else {
      seenTags.add(lower);
    }
    if (
      countDisplayChars(tag) > XIAOHONGSHU_LIMITS.maxHashtagChars ||
      INVALID_HASHTAG_RE.test(tag)
    ) {
      issues.push({
        ruleId: 'xhs.hashtags.format',
        severity: 'error',
        message: `Invalid hashtag format "${tag}" (must be <= ${XIAOHONGSHU_LIMITS.maxHashtagChars} chars without spaces or HTML brackets).`,
        messageZh: `话题标签「${tag}」格式不合规（不得含空格、尖括号或超过 ${XIAOHONGSHU_LIMITS.maxHashtagChars} 字）。`,
      });
    }
  }
  if (hasDuplicateTag) {
    issues.push({
      ruleId: 'xhs.hashtags.duplicate',
      severity: 'warning',
      message: 'Duplicate hashtags detected; keep each hashtag distinct.',
      messageZh: '检测到重复话题标签，建议去重以获得更好推荐权重。',
    });
  }

  // 5. Strict banned script / raw HTML & Unicode check across all meta + card strings
  const allStrings: string[] = [
    ast.meta.title,
    ast.meta.body,
    ast.meta.author,
    ast.meta.location ?? '',
    ast.meta.publishDate ?? '',
    ...ast.meta.hashtags,
    ...ast.cards.flatMap((card) => collectCardTextFields(card)),
  ];

  if (allStrings.some((s) => containsBannedMarkupOrScript(s))) {
    issues.push({
      ruleId: 'xhs.safety.no_raw_html_or_script',
      severity: 'error',
      message: 'Raw HTML tags, <script>, javascript: URIs, or inline event handlers are forbidden.',
      messageZh: '检测到禁用内容（裸 HTML 标签、<script>、javascript: 或内联事件处理器），已阻断导出。',
    });
  }

  if (allStrings.some((s) => !isWellFormedUnicode(s))) {
    issues.push({
      ruleId: 'xhs.safety.unicode_well_formed',
      severity: 'error',
      message: 'Malformed UTF-16 surrogate pair detected in note content.',
      messageZh: '检测到异常 Unicode 孤立代理字符，已阻断导出。',
    });
  }

  // 6. Optional standalone SVG Track-2 scriptless verification
  if (options?.slideSvgs) {
    options.slideSvgs.forEach((svg, idx) => {
      const check = verifyXiaohongshuSlideSvg(svg);
      if (!check.safe) {
        issues.push({
          ruleId: 'xhs.svg.scriptless_guard',
          severity: 'error',
          message: `Slide ${idx + 1} SVG failed scriptless verification: ${check.reasons.join(', ')}`,
          messageZh: `第 ${idx + 1} 张卡片 SVG 未通过无脚本安全门禁：${check.reasons.join(', ')}`,
        });
      }
    });
  }

  const hasError = issues.some((i) => i.severity === 'error');
  const hasWarning = issues.some((i) => i.severity === 'warning');

  return {
    status: hasError ? 'failed' : hasWarning ? 'warnings' : 'passed',
    rulepack: XIAOHONGSHU_SPEC_RULEPACK,
    metrics: {
      titleChars,
      maxTitleChars: XIAOHONGSHU_LIMITS.maxTitleChars,
      bodyChars,
      maxBodyChars: XIAOHONGSHU_LIMITS.maxBodyChars,
      cardCount,
      minCards: XIAOHONGSHU_LIMITS.minCards,
      maxCards: XIAOHONGSHU_LIMITS.maxCards,
      hashtagCount,
      maxHashtags: XIAOHONGSHU_LIMITS.maxHashtags,
    },
    issues,
  };
}

/**
 * Single-slide SVG export gate: fails closed if the note contains banned script/HTML markup,
 * malformed Unicode, compliance errors, OR if the rendered slide SVG fails CAP-05 scriptless checks.
 */
export function validateXiaohongshuSingleSlideExport(
  ast: XiaohongshuNoteAst,
  slideSvg: string,
): XiaohongshuExportGateResult {
  const report = validateXiaohongshuNote(ast, {
    slideSvgs: slideSvg ? [slideSvg] : [],
    requireTitle: true,
  });
  const reasons: string[] = report.issues
    .filter((i) => i.severity === 'error')
    .map((i) => i.ruleId);

  if (!slideSvg || !slideSvg.trim()) {
    if (!reasons.includes('missing-svg')) reasons.push('missing-svg');
  } else {
    const svgCheck = verifyXiaohongshuSlideSvg(slideSvg);
    if (!svgCheck.safe) {
      for (const r of svgCheck.reasons) {
        if (!reasons.includes(r)) reasons.push(r);
      }
    }
  }

  return {
    safe: reasons.length === 0,
    reasons,
    report,
  };
}

/**
 * Full fail-closed export gate verifying compliance, every standalone SVG slide, and the
 * offline gallery bundle HTML through platform CAP-05 `verifyCompiledScriptlessHtml`.
 */
export function validateXiaohongshuExport(
  ast: XiaohongshuNoteAst,
  slideSvgs: readonly string[],
): XiaohongshuExportGateResult {
  const report = validateXiaohongshuNote(ast, { slideSvgs, requireTitle: true });
  const reasons: string[] = report.issues
    .filter((i) => i.severity === 'error')
    .map((i) => i.ruleId);

  if (slideSvgs.length !== ast.cards.length) {
    reasons.push('slide-svg-count-mismatch');
  }

  const bodyHtml = buildXiaohongshuOfflineBundleBodyHtml(ast, slideSvgs);
  const bodyCheck = verifyCompiledScriptlessHtml(bodyHtml, XIAOHONGSHU_BUNDLE_BODY_POLICY);
  if (!bodyCheck.safe) {
    for (const r of bodyCheck.reasons) {
      if (!reasons.includes(r)) reasons.push(r);
    }
  }

  if (reasons.length > 0) {
    return { safe: false, reasons, report };
  }

  return {
    safe: true,
    reasons: [],
    report,
    bundleHtml: buildXiaohongshuOfflineBundleHtml(ast, slideSvgs),
  };
}
