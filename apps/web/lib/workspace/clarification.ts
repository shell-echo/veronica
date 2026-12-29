import type { Locale } from '../i18n/index.ts';

export type ClarificationSelectionMode = 'single' | 'multiple' | 'text';

export interface ClarificationOption {
  id: string;
  label: string;
  description?: string;
}

export interface ClarificationQuestion {
  id: string;
  prompt: string;
  selection: ClarificationSelectionMode;
  options: ClarificationOption[];
  recommendedOptionId?: string;
  allowCustom: boolean;
}

export interface NormalizedClarificationPrompt {
  requestId: string;
  workOrderId?: string;
  turnId?: string;
  version: 1 | 2;
  source: 'tool' | 'markdown';
  heading?: string;
  questions: ClarificationQuestion[];
}

export interface ClarificationAnswerEntry {
  selectedOptionIds: string[];
  customText: string;
}

export type ClarificationAnswersMap = Record<string, ClarificationAnswerEntry>;

export interface ExtractedMarkdownDecision {
  cleanedContent: string;
  decision: NormalizedClarificationPrompt | null;
}

function isPlainObject(val: unknown): val is Record<string, unknown> {
  return Boolean(val) && typeof val === 'object' && !Array.isArray(val);
}

function stableHash(input: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < input.length; i += 1) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return (h >>> 0).toString(36);
}

function prefixV1Prompt(label: string, text: string, locale: Locale): string {
  const clean = text.trim();
  const normalizedLabel = label.trim();
  const lower = clean.toLowerCase();
  if (
    lower.startsWith(`${normalizedLabel.toLowerCase()}:`) ||
    lower.startsWith(`${normalizedLabel.toLowerCase()}：`)
  ) {
    return clean;
  }
  return locale === 'zh-CN' ? `${normalizedLabel}：${clean}` : `${normalizedLabel}: ${clean}`;
}

export interface NormalizeClarificationMeta {
  requestId?: string;
  workOrderId?: string;
  turnId?: string;
  source?: 'tool' | 'markdown';
}

/**
 * Normalize both v1 (`{goal, audience, format}`) and v2 (`{schema_version: 2, questions: [...]}`)
 * clarification payloads (including `pending_clarification` / tool envelopes) into a single shape.
 */
export function normalizeClarificationPrompt(
  raw: unknown,
  locale: Locale,
  meta?: NormalizeClarificationMeta,
): NormalizedClarificationPrompt | null {
  if (!isPlainObject(raw)) return null;

  const envelopeRequestId =
    (typeof raw.request_id === 'string' && raw.request_id.trim()) ||
    (typeof raw.requestId === 'string' && raw.requestId.trim()) ||
    meta?.requestId?.trim() ||
    '';
  const envelopeWorkOrderId =
    (typeof raw.work_order_id === 'string' && raw.work_order_id.trim()) ||
    (typeof raw.workOrderId === 'string' && raw.workOrderId.trim()) ||
    meta?.workOrderId?.trim() ||
    undefined;
  const envelopeTurnId =
    (typeof raw.turn_id === 'string' && raw.turn_id.trim()) ||
    (typeof raw.turnId === 'string' && raw.turnId.trim()) ||
    meta?.turnId?.trim() ||
    undefined;
  const source: 'tool' | 'markdown' = meta?.source ?? 'tool';

  let body: Record<string, unknown> = raw;
  if (isPlainObject(raw.questions)) {
    body = raw.questions;
  }

  // v2 shape: { schema_version?: 2, questions: ClarificationQuestion[] }
  if (Array.isArray(body.questions)) {
    const seenQIds = new Set<string>();
    const questions: ClarificationQuestion[] = [];
    for (const rawQ of body.questions) {
      if (!isPlainObject(rawQ)) continue;
      const id = typeof rawQ.id === 'string' ? rawQ.id.trim() : '';
      const prompt = typeof rawQ.prompt === 'string' ? rawQ.prompt.trim() : '';
      const sel = rawQ.selection;
      if (!id || !prompt || seenQIds.has(id)) continue;
      if (sel !== 'single' && sel !== 'multiple' && sel !== 'text') continue;

      const allowCustom =
        typeof rawQ.allow_custom === 'boolean'
          ? rawQ.allow_custom
          : typeof rawQ.allowCustom === 'boolean'
            ? rawQ.allowCustom
            : true;

      const options: ClarificationOption[] = [];
      const seenOptIds = new Set<string>();
      if (sel === 'single' || sel === 'multiple') {
        if (!Array.isArray(rawQ.options)) continue;
        for (const rawOpt of rawQ.options) {
          if (!isPlainObject(rawOpt)) continue;
          const optId = typeof rawOpt.id === 'string' ? rawOpt.id.trim() : '';
          const label = typeof rawOpt.label === 'string' ? rawOpt.label.trim() : '';
          if (!optId || !label || seenOptIds.has(optId)) continue;
          const desc =
            typeof rawOpt.description === 'string' && rawOpt.description.trim()
              ? rawOpt.description.trim()
              : undefined;
          seenOptIds.add(optId);
          options.push(desc ? { id: optId, label, description: desc } : { id: optId, label });
          if (options.length >= 6) break;
        }
        if (options.length < 2) continue;
      }

      const rawRec =
        typeof rawQ.recommended_option_id === 'string'
          ? rawQ.recommended_option_id.trim()
          : typeof rawQ.recommendedOptionId === 'string'
            ? rawQ.recommendedOptionId.trim()
            : '';
      const recommendedOptionId =
        sel === 'single' && rawRec && seenOptIds.has(rawRec) ? rawRec : undefined;

      seenQIds.add(id);
      questions.push({
        id,
        prompt,
        selection: sel,
        options,
        ...(recommendedOptionId ? { recommendedOptionId } : {}),
        allowCustom,
      });
      if (questions.length >= 3) break;
    }

    if (questions.length === 0) return null;
    const requestId =
      envelopeRequestId ||
      `clar_v2_${stableHash(questions.map((q) => `${q.id}:${q.prompt}`).join('|'))}`;
    return {
      requestId,
      workOrderId: envelopeWorkOrderId,
      turnId: envelopeTurnId,
      version: 2,
      source,
      questions,
    };
  }

  // v1 shape: { goal, audience, format } -> up to 3 localized free-text questions
  const isZh = locale === 'zh-CN';
  const v1Defs: Array<{ key: 'goal' | 'audience' | 'format'; label: string }> = [
    { key: 'goal', label: isZh ? '任务目标' : 'Goal' },
    { key: 'audience', label: isZh ? '受众与侧重点' : 'Audience' },
    { key: 'format', label: isZh ? '输出格式' : 'Format' },
  ];
  const v1Questions: ClarificationQuestion[] = [];
  for (const def of v1Defs) {
    const val = typeof body[def.key] === 'string' ? (body[def.key] as string).trim() : '';
    if (!val) continue;
    v1Questions.push({
      id: def.key,
      prompt: prefixV1Prompt(def.label, val, locale),
      selection: 'text',
      options: [],
      allowCustom: true,
    });
  }
  if (v1Questions.length === 0) return null;
  const requestId =
    envelopeRequestId ||
    `clar_v1_${stableHash(v1Questions.map((q) => `${q.id}:${q.prompt}`).join('|'))}`;
  return {
    requestId,
    workOrderId: envelopeWorkOrderId,
    turnId: envelopeTurnId,
    version: 1,
    source,
    questions: v1Questions,
  };
}

export function isClarificationQuestionAnswered(
  question: ClarificationQuestion,
  entry: ClarificationAnswerEntry | undefined,
): boolean {
  const custom = (entry?.customText ?? '').trim();
  const validIds = new Set(question.options.map((o) => o.id));
  const selected = (entry?.selectedOptionIds ?? []).filter((id) => validIds.has(id));
  if (question.selection === 'text') {
    return custom.length > 0;
  }
  if (question.selection === 'single') {
    return selected.length === 1 || (question.allowCustom && custom.length > 0);
  }
  return selected.length >= 1 || (question.allowCustom && custom.length > 0);
}

export function hasValidClarificationAnswers(
  prompt: NormalizedClarificationPrompt,
  answers: ClarificationAnswersMap,
): boolean {
  if (prompt.questions.length === 0) return false;
  if (prompt.version === 1) {
    return prompt.questions.some((q) => isClarificationQuestionAnswered(q, answers[q.id]));
  }
  return prompt.questions.every((q) => isClarificationQuestionAnswered(q, answers[q.id]));
}

function formatSingleQuestionAnswer(
  question: ClarificationQuestion,
  entry: ClarificationAnswerEntry | undefined,
  locale: Locale,
): { text: string; fromOption: boolean } {
  const isZh = locale === 'zh-CN';
  const custom = (entry?.customText ?? '').trim();
  const optMap = new Map(question.options.map((o) => [o.id, o]));
  const selectedOpts = (entry?.selectedOptionIds ?? [])
    .map((id) => optMap.get(id))
    .filter((o): o is ClarificationOption => Boolean(o));

  if (question.selection === 'text') {
    return { text: custom, fromOption: false };
  }

  if (selectedOpts.length === 0) {
    return { text: question.allowCustom ? custom : '', fromOption: false };
  }

  let optionSummary: string;
  if (selectedOpts.length === 1) {
    const opt = selectedOpts[0];
    if (opt.description) {
      optionSummary = isZh
        ? `${opt.label}（${opt.description}）`
        : `${opt.label} (${opt.description})`;
    } else {
      optionSummary = opt.label;
    }
  } else {
    optionSummary = selectedOpts.map((o) => o.label).join(isZh ? '、' : ', ');
  }

  if (question.allowCustom && custom) {
    const combined = isZh
      ? `${optionSummary}；补充说明：${custom}`
      : `${optionSummary}; Additional note: ${custom}`;
    return { text: combined, fromOption: true };
  }

  return { text: optionSummary, fromOption: true };
}

/**
 * Format structured clarification answers into a concise, natural, unambiguous user message.
 */
export function formatClarificationAnswerMessage(
  prompt: NormalizedClarificationPrompt,
  answers: ClarificationAnswersMap,
  locale: Locale,
): string {
  const isZh = locale === 'zh-CN';
  if (prompt.questions.length === 1) {
    const q = prompt.questions[0];
    const resolved = formatSingleQuestionAnswer(q, answers[q.id], locale);
    if (!resolved.text) return '';
    if (q.selection === 'text') return resolved.text;
    if (!resolved.fromOption) {
      return isZh ? `我的想法：${resolved.text}` : `My preference: ${resolved.text}`;
    }
    return isZh ? `我选择：${resolved.text}` : `I choose: ${resolved.text}`;
  }

  const lines: string[] = [];
  for (const q of prompt.questions) {
    const resolved = formatSingleQuestionAnswer(q, answers[q.id], locale);
    if (!resolved.text) continue;
    const cleanPrompt = q.prompt.replace(/[：:]\s*$/, '');
    lines.push(isZh ? `- ${cleanPrompt}：${resolved.text}` : `- ${cleanPrompt}: ${resolved.text}`);
  }
  if (lines.length === 0) return '';
  return isZh
    ? `我的选择如下：\n${lines.join('\n')}`
    : `My choices:\n${lines.join('\n')}`;
}

// ---------------------------------------------------------------------------
// High-confidence Markdown A/B/C decision block fallback extractor
// ---------------------------------------------------------------------------

interface ParsedMarkdownOptionLine {
  lineIndex: number;
  kind: 'letter' | 'number';
  bulleted: boolean;
  seqIndex: number;
  id: string;
  label: string;
  description?: string;
  recommended: boolean;
}

const FENCE_RE = /^ {0,3}(`{3,}|~{3,})/;
const HEADING_RE = /^ {0,3}#{1,6}\s+/;
const QUOTE_OR_TABLE_RE = /^ {0,3}(?:>|\|)/;
const INDENTED_LIST_RE = /^ {2,}(?:[-*+]|\d+[.)、])\s+/;
const ANY_LIST_RE = /^ {0,3}(?:[-*+]|\d+[.)、])\s+/;

const RECOMMENDED_SUFFIX_RE =
  /(?:\s*[(（\[]\s*(?:推荐|强烈推荐|优先推荐|recommended)\s*[)）\]])+$/i;
const RECOMMENDED_PREFIX_RE =
  /^[(（\[]\s*(?:推荐|强烈推荐|优先推荐|recommended)\s*[)）\]]\s*[，,、:：—–-]?\s*/i;

const EXAM_OR_QUIZ_RE =
  /以下哪[项个条种句]|下列说法|下列哪|正确答案|单选题|多选题|选择题|不定项|判断题|\b(?:multiple[- ]choice|which of the following is (?:true|false|correct|incorrect)|correct answer)\b/i;

const LETTER_CHOICE_INVITATION_RE =
  /(?:(?:告诉|请告诉)?(?:我)?[你您](?:更想|想|希望|倾向|偏好|需要|要|打算|愿意).{0,28}(?:哪[个种一]|什么|怎么|如何|先看|先做|方向|方案|版本|路径|方式|下一步))|(?:(?:请)?(?:选择|选一个|选出|挑选|确认|告诉我)[你您]?(?:更?想|偏好|希望|要|需要)?.{0,24}(?:方向|方案|选项|版本|方式|路径|哪[个种一]|下一步)?[：:?？]?$)|(?:(?:哪[个种一]个?|哪种)(?:方向|方案|版本|选项|方式|路径).{0,18}(?:更适合|更符合|[你您]))|(?:(?:下一步|接下来).{0,16}(?:[你您](?:更?想|希望|需要)|请选择|选哪))|(?:回复\s*A\s*[\/、,，]\s*B)|\b(?:which\s+(?:direction|option|approach|path|plan|format|version|one)|what\s+(?:direction|option|approach)\s+would\s+you|would\s+you\s+(?:like|prefer)(?:\s+me)?\s+to|let\s+me\s+know\s+which|please\s+(?:choose|select|pick)|choose\s+(?:one|an\s+option|a\s+direction|between)|pick\s+(?:one|an\s+option|a\s+direction))\b/i;

const NUMBER_CHOICE_INVITATION_RE =
  /(?:(?:请)?(?:选择|选一个|选出|挑选)[你您]?(?:更?想|偏好|希望|要|需要)?.{0,24}(?:方向|方案|选项|版本|方式|路径|哪[个种一])?)|(?:(?:告诉|请告诉)?(?:我)?[你您](?:更想|想|希望|倾向|偏好).{0,24}(?:哪[个种一]|方向|方案|版本|选项))|(?:(?:哪[个种一]个?|哪种)(?:方向|方案|版本|选项).{0,16}(?:更适合|[你您]))|\b(?:which\s+(?:direction|option|approach|path|plan|format|version|one)|would\s+you\s+prefer|let\s+me\s+know\s+which|please\s+(?:choose|select|pick)|choose\s+(?:one|an\s+option|a\s+direction|between)|pick\s+(?:one|an\s+option|a\s+direction))\b/i;

const DECISION_SECTION_HEADER_RE =
  /^(?:#{1,4}\s+)?(?:\*\*)?(?:建议的下一步|下一步建议|下一步选择|下一步方向|下一步|可选方向|可选方案|选择方向|Next steps?|Suggested next steps?|Decision|Options?)(?:\*\*)?[：:]?$/i;

function stripMarkdownInline(text: string): string {
  return text
    .replace(/^\*{1,2}(.+?)\*{1,2}$/, '$1')
    .replace(/^`([^`]+)`$/, '$1')
    .trim();
}

function splitLabelAndDescription(rawBody: string): {
  label: string;
  description?: string;
  recommended: boolean;
} {
  let label = '';
  let desc = '';

  // Case 1: Bold lead `**Label** — desc` or `**Label**：desc`
  const boldLead = rawBody.match(/^\*\*([^*]+?)\*\*(?:\s*(?:—|–|--|-|:|：)\s*(.+))?$/);
  if (boldLead) {
    label = boldLead[1].trim();
    desc = (boldLead[2] ?? '').trim();
  } else {
    // Case 2: Split on first unambiguous separator (never bare hyphen inside words like pptx-morph)
    const sepMatch = rawBody.match(/^(.+?)(?:\s*(?:—|–)\s*|\s+(?:--|-)\s+|：\s*|:\s+)(.+)$/);
    if (sepMatch) {
      label = stripMarkdownInline(sepMatch[1].trim());
      desc = sepMatch[2].trim();
    } else {
      label = stripMarkdownInline(rawBody.trim());
    }
  }

  let recommended = false;
  if (RECOMMENDED_SUFFIX_RE.test(label)) {
    recommended = true;
    label = label.replace(RECOMMENDED_SUFFIX_RE, '').trim();
  }
  if (desc && RECOMMENDED_PREFIX_RE.test(desc)) {
    recommended = true;
    desc = desc.replace(RECOMMENDED_PREFIX_RE, '').trim();
  } else if (desc && RECOMMENDED_SUFFIX_RE.test(desc)) {
    recommended = true;
    desc = desc.replace(RECOMMENDED_SUFFIX_RE, '').trim();
  }

  return {
    label,
    ...(desc ? { description: desc } : {}),
    recommended,
  };
}

function parseOptionLine(rawLine: string, lineIndex: number): ParsedMarkdownOptionLine | null {
  if (!rawLine || QUOTE_OR_TABLE_RE.test(rawLine) || INDENTED_LIST_RE.test(rawLine)) {
    return null;
  }
  // Top-level only: disallow 2+ leading spaces
  if (/^ {2,}/.test(rawLine)) return null;
  const trimmed = rawLine.trim();
  if (!trimmed) return null;

  let bulleted = false;
  let rest = trimmed;
  const bulletMatch = rest.match(/^[-*+]\s+(.+)$/);
  if (bulletMatch) {
    bulleted = true;
    rest = bulletMatch[1].trim();
  }

  // Lettered options: A..F
  // 1) **A. Label** — desc  OR  **A) Label** — desc  OR  **A、Label** — desc
  const boldLetterFull = rest.match(
    /^\*\*([A-F])(?:\.|\)|、|:|：)\s*(.+?)\*\*(?:\s*(?:—|–|--|-|:|：)\s*(.+))?$/,
  );
  if (boldLetterFull) {
    const letter = boldLetterFull[1];
    const parsed = splitLabelAndDescription(
      boldLetterFull[3] ? `**${boldLetterFull[2].trim()}** — ${boldLetterFull[3].trim()}` : `**${boldLetterFull[2].trim()}**`,
    );
    if (!parsed.label || parsed.label.length > 80 || (parsed.description && parsed.description.length > 220)) {
      return null;
    }
    return {
      lineIndex,
      kind: 'letter',
      bulleted,
      seqIndex: letter.charCodeAt(0) - 65,
      id: letter.toLowerCase(),
      label: parsed.label,
      description: parsed.description,
      recommended: parsed.recommended,
    };
  }

  // 2) **A.** Label — desc  OR  **A)** Label — desc
  const boldLetterMarker = rest.match(/^\*\*([A-F])(?:\.|\)|、)\*\*\s+(.+)$/);
  if (boldLetterMarker) {
    const letter = boldLetterMarker[1];
    const parsed = splitLabelAndDescription(boldLetterMarker[2]);
    if (!parsed.label || parsed.label.length > 80 || (parsed.description && parsed.description.length > 220)) {
      return null;
    }
    return {
      lineIndex,
      kind: 'letter',
      bulleted,
      seqIndex: letter.charCodeAt(0) - 65,
      id: letter.toLowerCase(),
      label: parsed.label,
      description: parsed.description,
      recommended: parsed.recommended,
    };
  }

  // 3) A. Label — desc  OR  A) Label — desc  OR  A、Label — desc
  const plainLetter = rest.match(/^([A-F])(?:\.|\)|、)\s*(.+)$/);
  if (plainLetter) {
    const letter = plainLetter[1];
    // For ASCII `.` or `)`, require whitespace after punctuation unless CJK `、`
    if (/^[A-F][.)]\S/.test(rest)) return null;
    const parsed = splitLabelAndDescription(plainLetter[2]);
    if (!parsed.label || parsed.label.length > 80 || (parsed.description && parsed.description.length > 220)) {
      return null;
    }
    return {
      lineIndex,
      kind: 'letter',
      bulleted,
      seqIndex: letter.charCodeAt(0) - 65,
      id: letter.toLowerCase(),
      label: parsed.label,
      description: parsed.description,
      recommended: parsed.recommended,
    };
  }

  // Numbered options: 1..6 (only without leading bullet, e.g. `1. ...`, `1) ...`, `1、...`, or `**1. ...**`)
  if (!bulleted) {
    const boldNumFull = rest.match(
      /^\*\*([1-6])(?:\.|\)|、|:|：)\s*(.+?)\*\*(?:\s*(?:—|–|--|-|:|：)\s*(.+))?$/,
    );
    if (boldNumFull) {
      const digit = boldNumFull[1];
      const parsed = splitLabelAndDescription(
        boldNumFull[3] ? `**${boldNumFull[2].trim()}** — ${boldNumFull[3].trim()}` : `**${boldNumFull[2].trim()}**`,
      );
      if (!parsed.label || parsed.label.length > 80 || (parsed.description && parsed.description.length > 220)) {
        return null;
      }
      return {
        lineIndex,
        kind: 'number',
        bulleted: false,
        seqIndex: Number(digit) - 1,
        id: digit,
        label: parsed.label,
        description: parsed.description,
        recommended: parsed.recommended,
      };
    }

    const boldNumMarker = rest.match(/^\*\*([1-6])(?:\.|\)|、)\*\*\s+(.+)$/);
    if (boldNumMarker) {
      const digit = boldNumMarker[1];
      const parsed = splitLabelAndDescription(boldNumMarker[2]);
      if (!parsed.label || parsed.label.length > 80 || (parsed.description && parsed.description.length > 220)) {
        return null;
      }
      return {
        lineIndex,
        kind: 'number',
        bulleted: false,
        seqIndex: Number(digit) - 1,
        id: digit,
        label: parsed.label,
        description: parsed.description,
        recommended: parsed.recommended,
      };
    }

    const plainNum = rest.match(/^([1-6])(?:\.|\)|、)\s*(.+)$/);
    if (plainNum) {
      if (/^[1-6][.)]\S/.test(rest)) return null;
      const digit = plainNum[1];
      const parsed = splitLabelAndDescription(plainNum[2]);
      if (!parsed.label || parsed.label.length > 80 || (parsed.description && parsed.description.length > 220)) {
        return null;
      }
      return {
        lineIndex,
        kind: 'number',
        bulleted: false,
        seqIndex: Number(digit) - 1,
        id: digit,
        label: parsed.label,
        description: parsed.description,
        recommended: parsed.recommended,
      };
    }
  }

  return null;
}

function computeFenceMask(lines: string[]): boolean[] {
  const mask: boolean[] = new Array(lines.length).fill(false);
  let activeFenceChar = '';
  let activeFenceLen = 0;

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    const m = line.match(FENCE_RE);
    if (m) {
      const marker = m[1];
      const ch = marker[0];
      if (!activeFenceChar) {
        activeFenceChar = ch;
        activeFenceLen = marker.length;
        mask[i] = true;
        continue;
      }
      if (ch === activeFenceChar && marker.length >= activeFenceLen && line.trim().slice(marker.length).trim() === '') {
        mask[i] = true;
        activeFenceChar = '';
        activeFenceLen = 0;
        continue;
      }
    }
    mask[i] = Boolean(activeFenceChar);
  }
  return mask;
}

/**
 * High-confidence, view-layer-only extractor for trailing A/B/C (or 1/2/3 with explicit
 * choice invitation) decision blocks in completed assistant Markdown replies.
 *
 * Fail-safe: on ANY ambiguity, low confidence, nested structure, code block, table, blockquote,
 * or non-choice list, returns `{ cleanedContent: content, decision: null }` untouched.
 */
export function extractMarkdownDecisionBlock(content: string): ExtractedMarkdownDecision {
  const unchanged: ExtractedMarkdownDecision = { cleanedContent: content, decision: null };
  if (!content || content.length < 20) return unchanged;

  const normalized = content.replace(/\r\n/g, '\n');
  const lines = normalized.split('\n');
  const fenceMask = computeFenceMask(lines);

  let lastNonEmpty = lines.length - 1;
  while (lastNonEmpty >= 0 && !lines[lastNonEmpty].trim()) {
    lastNonEmpty -= 1;
  }
  if (lastNonEmpty < 2) return unchanged;

  // Locate the bottom-most candidate option line within the trailing section,
  // allowing at most 3 short non-structural trailing note lines (<= 280 chars) after the list.
  let listEnd = -1;
  let trailingNonEmpty = 0;
  let trailingChars = 0;

  for (let idx = lastNonEmpty; idx >= 0; idx -= 1) {
    if (fenceMask[idx]) return unchanged;
    const raw = lines[idx];
    const trimmed = raw.trim();
    if (!trimmed) continue;

    const opt = parseOptionLine(raw, idx);
    if (opt) {
      listEnd = idx;
      break;
    }

    // Disallow structural trailing blocks after a candidate list
    if (
      HEADING_RE.test(raw) ||
      QUOTE_OR_TABLE_RE.test(raw) ||
      ANY_LIST_RE.test(raw) ||
      INDENTED_LIST_RE.test(raw)
    ) {
      return unchanged;
    }
    trailingNonEmpty += 1;
    trailingChars += trimmed.length;
    if (trailingNonEmpty > 3 || trailingChars > 280) {
      return unchanged;
    }
  }

  if (listEnd < 2) return unchanged;

  // Collect consecutive same-level, same-style options walking upward from listEnd
  const collectedReversed: ParsedMarkdownOptionLine[] = [];
  const lastOpt = parseOptionLine(lines[listEnd], listEnd);
  if (!lastOpt) return unchanged;
  collectedReversed.push(lastOpt);

  let listStart = listEnd;
  let consecutiveBlankLines = 0;
  for (let idx = listEnd - 1; idx >= 0; idx -= 1) {
    if (fenceMask[idx]) return unchanged;
    const raw = lines[idx];
    const trimmed = raw.trim();
    if (!trimmed) {
      consecutiveBlankLines += 1;
      if (consecutiveBlankLines > 1) break;
      continue;
    }
    const opt = parseOptionLine(raw, idx);
    if (opt && opt.kind === lastOpt.kind && opt.bulleted === lastOpt.bulleted) {
      collectedReversed.push(opt);
      listStart = idx;
      consecutiveBlankLines = 0;
      continue;
    }
    // If there was a non-option line immediately indented/continuing under an option, reject!
    if (INDENTED_LIST_RE.test(raw) || /^ {2,}\S/.test(raw)) {
      return unchanged;
    }
    break;
  }

  const options = collectedReversed.reverse();
  if (options.length < 2 || options.length > 6) return unchanged;

  // Strictly sequential 0..N-1 (A..F or 1..6)
  for (let i = 0; i < options.length; i += 1) {
    if (options[i].seqIndex !== i) return unchanged;
  }

  // Ensure zero non-option / continuation lines exist between listStart and listEnd
  const optionLineSet = new Set(options.map((o) => o.lineIndex));
  for (let idx = listStart; idx <= listEnd; idx += 1) {
    if (fenceMask[idx]) return unchanged;
    if (!optionLineSet.has(idx) && lines[idx].trim()) {
      return unchanged;
    }
  }

  // Find explicit user-choice invitation line directly before listStart (skipping at most 1 blank line)
  let promptLineIdx = listStart - 1;
  let blankGap = 0;
  while (promptLineIdx >= 0 && !lines[promptLineIdx].trim()) {
    blankGap += 1;
    if (blankGap > 1) return unchanged;
    promptLineIdx -= 1;
  }
  if (promptLineIdx < 0 || fenceMask[promptLineIdx]) return unchanged;

  const promptRaw = lines[promptLineIdx];
  if (QUOTE_OR_TABLE_RE.test(promptRaw) || ANY_LIST_RE.test(promptRaw) || INDENTED_LIST_RE.test(promptRaw)) {
    return unchanged;
  }

  const promptClean = promptRaw
    .trim()
    .replace(/^#{1,6}\s+/, '')
    .replace(/^\*{1,2}(.+?)\*{1,2}$/, '$1')
    .trim();
  if (!promptClean || promptClean.length > 200) return unchanged;
  if (EXAM_OR_QUIZ_RE.test(promptClean)) return unchanged;

  const invitationMatched =
    lastOpt.kind === 'number'
      ? NUMBER_CHOICE_INVITATION_RE.test(promptClean)
      : LETTER_CHOICE_INVITATION_RE.test(promptClean);
  if (!invitationMatched) return unchanged;

  // Optional paired short section heading directly above the invitation line (e.g. `建议的下一步` / `### Next steps`)
  let stripStart = promptLineIdx;
  let heading: string | undefined;
  let prevIdx = promptLineIdx - 1;
  let headerBlankGap = 0;
  while (prevIdx >= 0 && !lines[prevIdx].trim()) {
    headerBlankGap += 1;
    if (headerBlankGap > 1) break;
    prevIdx -= 1;
  }
  if (prevIdx >= 0 && headerBlankGap <= 1 && !fenceMask[prevIdx]) {
    const candidateHeader = lines[prevIdx].trim();
    if (candidateHeader.length <= 36 && DECISION_SECTION_HEADER_RE.test(candidateHeader)) {
      heading = candidateHeader
        .replace(/^#{1,4}\s+/, '')
        .replace(/^\*{1,2}(.+?)\*{1,2}$/, '$1')
        .replace(/[：:]$/, '')
        .trim();
      stripStart = prevIdx;
    }
  }

  // Keep any preceding prose AND any trailing non-option note intact
  const beforeLines = lines.slice(0, stripStart);
  const afterLines = lines.slice(listEnd + 1);
  while (beforeLines.length > 0 && !beforeLines[beforeLines.length - 1].trim()) {
    beforeLines.pop();
  }
  while (afterLines.length > 0 && !afterLines[0].trim()) {
    afterLines.shift();
  }
  const cleanedParts: string[] = [];
  if (beforeLines.length > 0) cleanedParts.push(beforeLines.join('\n').trimEnd());
  if (afterLines.length > 0) cleanedParts.push(afterLines.join('\n').trimEnd());
  const cleanedContent = cleanedParts.join('\n\n').trim();

  const recommendedMatches = options.filter((o) => o.recommended);
  const recommendedOptionId = recommendedMatches.length === 1 ? recommendedMatches[0].id : undefined;

  const questionPrompt = promptClean.replace(/[：:]\s*$/, '').trim();
  const normalizedOptions: ClarificationOption[] = options.map((o) => ({
    id: o.id,
    label: o.label,
    ...(o.description ? { description: o.description } : {}),
  }));

  const requestId = `md_clar_${stableHash(
    `${questionPrompt}|${normalizedOptions.map((o) => `${o.id}:${o.label}`).join('|')}`,
  )}`;

  const decision: NormalizedClarificationPrompt = {
    requestId,
    version: 2,
    source: 'markdown',
    ...(heading ? { heading } : {}),
    questions: [
      {
        id: 'choice',
        prompt: questionPrompt,
        selection: 'single',
        options: normalizedOptions,
        ...(recommendedOptionId ? { recommendedOptionId } : {}),
        allowCustom: true,
      },
    ],
  };

  return { cleanedContent, decision };
}
