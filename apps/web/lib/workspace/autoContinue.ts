/**
 * Bounded automatic seamless continuation, overlap-safe chunk stitching, and structured-fence
 * resume hints for length-truncated assistant responses (`status === 'partial'`).
 *
 * Domain-neutral platform primitive: contains zero vertical-domain references and operates
 * uniformly across prose, code/HTML/SVG blocks, and registered JSONL structured streams.
 */

export const DEFAULT_MAX_AUTO_CONTINUES = 2;
export const MAX_ALLOWED_AUTO_CONTINUES = 5;
export const DEFAULT_ANCHOR_CHARS = 300;
export const DEFAULT_MIN_OVERLAP_CHARS = 12;

export interface AutoContinueGuardInput {
  status: string;
  attemptsUsed: number;
  maxAttempts?: number;
  enabled?: boolean;
  cancelled: boolean;
  errored: boolean;
  hasContent: boolean;
}

export type AutoContinueDecisionReason =
  | 'eligible'
  | 'not_partial'
  | 'disabled'
  | 'cancelled'
  | 'errored'
  | 'empty_output'
  | 'cap_reached';

export interface AutoContinueDecision {
  shouldContinue: boolean;
  nextAttempt: number;
  maxAttempts: number;
  reason: AutoContinueDecisionReason;
}

export interface UnclosedFenceContext {
  language: string;
  fenceChar: string;
  fenceLen: number;
  isStructuredJsonl: boolean;
  completeRecordCount: number;
  lastCompleteRecordPreview: string | null;
  trailingFragment: string;
  streamIdentifierKey: string | null;
  streamIdentifierValue: string | null;
}

export interface SeamlessStitchResult {
  stitched: string;
  overlapChars: number;
  matchedOverlap: boolean;
  removedDuplicateFenceHeader: boolean;
  repairedPartialJsonLine: boolean;
}

export interface TruncatedTurnDescriptor {
  sessionId: string;
  messageKey: string;
  leafEntryId: string | null;
  workOrderId: string | null;
  attemptsUsed: number;
  maxAttempts: number;
  unclosedFence: UnclosedFenceContext | null;
  originalUserPrompt: string;
  accumulatedContent: string;
  /** True when the truncated turn was an internal auto-repair pass (manual continuation preserves repair isolation). */
  isRepairPass?: boolean;
  /** Repair pass attempt number when `isRepairPass` is true. */
  repairPassAttempt?: number;
  /** Total auto-repair attempts already consumed in this turn chain (enforces bounded cap across manual continuations). */
  repairAttemptsUsed?: number;
  /** Last repair diagnostic fingerprint (preserves repeated_diagnostic loop protection across manual continuations). */
  lastRepairDiagnosticFingerprint?: string | null;
}

const OPEN_FENCE_RE = /^ {0,3}(`{3,}|~{3,})([^\n]*)$/;
const SEAMLESS_PROMPT_ZH_RE = /^继续（无缝(?:续写\s+\d+\/\d+|拼接续写)）[:：]/;
const SEAMLESS_PROMPT_EN_RE = /^Continue \(seamless (?:continuation \d+\/\d+|stitch)\)[:：]/i;

function isClosingFenceLine(line: string, fenceChar: string, fenceLen: number): boolean {
  const m = /^ {0,3}(`{3,}|~{3,})[ \t]*$/.exec(line);
  if (!m) return false;
  return m[1][0] === fenceChar && m[1].length >= fenceLen;
}

export function shouldAutoContinue(input: AutoContinueGuardInput): AutoContinueDecision {
  const maxAttempts = Math.max(
    0,
    Math.min(MAX_ALLOWED_AUTO_CONTINUES, Math.floor(input.maxAttempts ?? DEFAULT_MAX_AUTO_CONTINUES)),
  );
  const used = Math.max(0, Math.floor(input.attemptsUsed));

  if (input.status !== 'partial') {
    return { shouldContinue: false, nextAttempt: used, maxAttempts, reason: 'not_partial' };
  }
  if (input.enabled === false) {
    return { shouldContinue: false, nextAttempt: used, maxAttempts, reason: 'disabled' };
  }
  if (input.cancelled) {
    return { shouldContinue: false, nextAttempt: used, maxAttempts, reason: 'cancelled' };
  }
  if (input.errored) {
    return { shouldContinue: false, nextAttempt: used, maxAttempts, reason: 'errored' };
  }
  if (!input.hasContent) {
    return { shouldContinue: false, nextAttempt: used, maxAttempts, reason: 'empty_output' };
  }
  if (used >= maxAttempts) {
    return { shouldContinue: false, nextAttempt: used, maxAttempts, reason: 'cap_reached' };
  }
  return {
    shouldContinue: true,
    nextAttempt: used + 1,
    maxAttempts,
    reason: 'eligible',
  };
}

function tryParseJsonObject(line: string): Record<string, unknown> | null {
  const trimmed = line.trim();
  if (!trimmed.startsWith('{') || !trimmed.endsWith('}')) return null;
  try {
    const parsed = JSON.parse(trimmed);
    if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
      return parsed as Record<string, unknown>;
    }
  } catch {
    // incomplete or non-JSON line
  }
  return null;
}

function findStreamIdentifier(rec: Record<string, unknown>): { key: string; value: string } | null {
  for (const [k, v] of Object.entries(rec)) {
    if (
      typeof v === 'string' &&
      v.trim() &&
      (k === 'id' || (k.endsWith('Id') && k.length > 2) || (k.endsWith('_id') && k.length > 3))
    ) {
      return { key: k, value: v.trim() };
    }
  }
  return null;
}

/**
 * Inspect accumulated assistant output to determine whether it terminates inside an unclosed
 * fenced block (and extract JSONL resume hints if the block is a structured record stream).
 */
export function detectUnclosedFenceContext(
  text: string,
  structuredLanguages?: ReadonlySet<string>,
): UnclosedFenceContext | null {
  if (!text) return null;
  const structuredSet = new Set(
    Array.from(structuredLanguages ?? [])
      .map((l) => l.trim().toLowerCase())
      .filter(Boolean),
  );
  const lines = text.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');

  let open: {
    language: string;
    fenceChar: string;
    fenceLen: number;
    bodyLines: string[];
  } | null = null;

  for (const line of lines) {
    if (open) {
      if (isClosingFenceLine(line, open.fenceChar, open.fenceLen)) {
        open = null;
      } else {
        open.bodyLines.push(line);
      }
      continue;
    }
    const m = OPEN_FENCE_RE.exec(line);
    if (!m) continue;
    const marker = m[1];
    const info = m[2];
    if (marker[0] === '`' && info.includes('`')) continue;
    const firstTok = info.trim().split(/\s+/)[0]?.toLowerCase() ?? '';
    const language = firstTok && /^[a-z0-9._+-]+$/.test(firstTok) ? firstTok : 'text';
    open = {
      language,
      fenceChar: marker[0],
      fenceLen: marker.length,
      bodyLines: [],
    };
  }

  if (!open) return null;

  let completeRecordCount = 0;
  let lastCompleteLine: string | null = null;
  let streamIdentifierKey: string | null = null;
  let streamIdentifierValue: string | null = null;

  for (const line of open.bodyLines) {
    const rec = tryParseJsonObject(line);
    if (rec) {
      completeRecordCount += 1;
      lastCompleteLine = line.trim().slice(0, 180);
      if (!streamIdentifierValue) {
        const idHit = findStreamIdentifier(rec);
        if (idHit) {
          streamIdentifierKey = idHit.key;
          streamIdentifierValue = idHit.value;
        }
      }
    }
  }

  const lastRawLine = open.bodyLines.length > 0 ? open.bodyLines[open.bodyLines.length - 1] : '';
  const lastRawTrimmed = lastRawLine.trim();
  const isStructuredJsonl =
    structuredSet.has(open.language) ||
    open.language === 'jsonl' ||
    (completeRecordCount >= 1 && (lastRawTrimmed === '' || lastRawTrimmed.startsWith('{')));
  const trailingFragment =
    lastRawTrimmed && !tryParseJsonObject(lastRawTrimmed) ? lastRawLine : '';

  return {
    language: open.language,
    fenceChar: open.fenceChar,
    fenceLen: open.fenceLen,
    isStructuredJsonl,
    completeRecordCount,
    lastCompleteRecordPreview: lastCompleteLine,
    trailingFragment,
    streamIdentifierKey,
    streamIdentifierValue,
  };
}

export function hasTrailingUnclosedFence(text: string): boolean {
  return detectUnclosedFenceContext(text) !== null;
}

/**
 * Extract a deterministic tail anchor (~300 chars by default) from the end of truncated output.
 */
export function extractContinuationAnchor(
  text: string,
  maxChars = DEFAULT_ANCHOR_CHARS,
): string {
  if (!text) return '';
  const limit = Math.max(60, Math.floor(maxChars));
  if (text.length <= limit) return text;

  const rawTail = text.slice(text.length - limit);
  const firstNewline = rawTail.indexOf('\n');
  if (firstNewline > 0 && firstNewline <= Math.floor(limit * 0.35)) {
    const snapped = rawTail.slice(firstNewline + 1);
    if (snapped.length >= Math.floor(limit * 0.6)) {
      return snapped;
    }
  }
  return rawTail;
}

export function buildSeamlessContinuationPrompt(params: {
  accumulatedText: string;
  locale: 'en' | 'zh-CN';
  attempt?: number;
  maxAttempts?: number;
  structuredLanguages?: ReadonlySet<string>;
  anchorChars?: number;
}): string {
  const { accumulatedText, locale, attempt, maxAttempts, structuredLanguages, anchorChars } = params;
  const zh = locale === 'zh-CN';
  const unclosed = detectUnclosedFenceContext(accumulatedText, structuredLanguages);
  const anchor = extractContinuationAnchor(accumulatedText, anchorChars ?? DEFAULT_ANCHOR_CHARS);

  const header =
    typeof attempt === 'number' && typeof maxAttempts === 'number'
      ? zh
        ? `继续（无缝续写 ${attempt}/${maxAttempts}）：`
        : `Continue (seamless continuation ${attempt}/${maxAttempts}):`
      : zh
        ? '继续（无缝拼接续写）：'
        : 'Continue (seamless stitch):';

  if (unclosed?.isStructuredJsonl) {
    const idHint =
      unclosed.streamIdentifierKey && unclosed.streamIdentifierValue
        ? zh
          ? `保持现有 ${unclosed.streamIdentifierKey}="${unclosed.streamIdentifierValue}" 不变，`
          : `Keep the existing ${unclosed.streamIdentifierKey}="${unclosed.streamIdentifierValue}", `
        : '';
    const repairHint = unclosed.trailingFragment
      ? zh
        ? '最后一行 JSON 在半途截断，请先完整补发该条记录，再继续输出剩余记录。'
        : 'The final JSON line was cut mid-object; emit that complete record first, then continue with the remaining records.'
      : zh
        ? '紧接上一条完整记录继续输出剩余 JSONL 操作。'
        : 'Resume immediately after the last complete JSONL record.';

    return zh
      ? [
          `${header}上一条回复在 \`${unclosed.language}\` 结构化 JSONL 代码块内被长度截断（已完成 ${unclosed.completeRecordCount} 条记录）。`,
          `${idHint}不要重头开始，不要重复已输出的记录，不要重新输出开头的 \`\`\`${unclosed.language} 标记。${repairHint}`,
          `输出剩余记录并以最终 commit 操作和闭合标记 ${unclosed.fenceChar.repeat(unclosed.fenceLen)} 结束。`,
          '中断位置锚点（仅作定位，请勿重复前文）：',
          anchor,
        ].join('\n')
      : [
          `${header}The previous reply was truncated inside an open \`${unclosed.language}\` structured JSONL fence (${unclosed.completeRecordCount} complete record(s) already emitted).`,
          `${idHint}Do NOT restart from scratch, do NOT repeat already-emitted records, and do NOT repeat the opening \`\`\`${unclosed.language} fence. ${repairHint}`,
          `Emit only the remaining records, then finish with the final commit op and closing ${unclosed.fenceChar.repeat(unclosed.fenceLen)} fence.`,
          'Exact truncation anchor (for alignment only — do not repeat):',
          anchor,
        ].join('\n');
  }

  if (unclosed) {
    return zh
      ? [
          `${header}上一条回复在未闭合的 \`${unclosed.language}\` 代码块内达到长度上限。`,
          `请直接紧接下方末尾字符无缝续写剩余代码，不要重复已写内容，不要重新输出 \`\`\`${unclosed.language}，写完后正常输出闭合标记 ${unclosed.fenceChar.repeat(unclosed.fenceLen)} 及必要说明。`,
          '中断位置锚点（仅作定位，请勿重复）：',
          anchor,
        ].join('\n')
      : [
          `${header}The previous reply reached the length limit inside an unclosed \`${unclosed.language}\` fenced block.`,
          `Continue directly from the exact ending character below without repeating existing code or reopening \`\`\`${unclosed.language}, and close the block cleanly with ${unclosed.fenceChar.repeat(unclosed.fenceLen)} when complete.`,
          'Exact truncation anchor (for alignment only — do not repeat):',
          anchor,
        ].join('\n');
  }

  return zh
    ? [
        `${header}上一条回复因输出长度上限中断。请直接从下方末尾位置无缝续写剩余内容，不要重复前文，也不要添加“好的，继续”等寒暄。`,
        '中断位置锚点（仅作定位，请勿重复）：',
        anchor,
      ].join('\n')
    : [
        `${header}The previous reply was cut off due to the output length limit. Continue directly from the exact stopping point below without repeating prior text or adding preamble.`,
        'Exact truncation anchor (for alignment only — do not repeat):',
        anchor,
      ].join('\n');
}

export function isSeamlessContinuationPrompt(text: string): boolean {
  const trimmed = (text || '').trim();
  return SEAMLESS_PROMPT_ZH_RE.test(trimmed) || SEAMLESS_PROMPT_EN_RE.test(trimmed);
}

export function buildConciseRegeneratePrompt(params: {
  originalUserPrompt: string;
  locale: 'en' | 'zh-CN';
  unclosedFence?: UnclosedFenceContext | null;
}): string {
  const cleanOriginal = params.originalUserPrompt.trim();
  const zh = params.locale === 'zh-CN';
  const fenceHint = params.unclosedFence
    ? zh
      ? `请确保 \`${params.unclosedFence.language}\` 代码块结构精炼、一次完整输出并正确闭合。`
      : `Ensure the \`${params.unclosedFence.language}\` fenced block is concise, self-contained, and cleanly closed in a single response.`
    : zh
      ? '请精简冗余描述，确保单轮内完整收尾不截断。'
      : 'Keep the response concise and complete so it finishes cleanly within a single turn without truncation.';

  return zh
    ? `${cleanOriginal}\n\n[精简重生成要求] 上一次输出因长度上限被截断。请在保持核心质量的前提下采用更紧凑的结构重写，${fenceHint}`
    : `${cleanOriginal}\n\n[Concise regeneration request] The previous reply hit the output length limit. Rewrite with tighter structure while preserving core quality. ${fenceHint}`;
}

function stripDuplicateOpeningFenceHeader(
  chunk: string,
  unclosed: UnclosedFenceContext | null,
): { text: string; removed: boolean } {
  if (!unclosed) return { text: chunk, removed: false };
  const escapedChar = unclosed.fenceChar === '`' ? '`' : '~';
  const escapedLang = unclosed.language.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  // Match leading whitespace + opening fence matching the same language (or bare opening fence)
  const re = new RegExp(
    `^[ \\t\\r\\n]*${escapedChar}{${unclosed.fenceLen},}(?:${escapedLang}|[ \\t]*)(?:[ \\t]+[^\\r\\n]*)?\\r?\\n`,
    'i',
  );
  const m = re.exec(chunk);
  if (!m) return { text: chunk, removed: false };
  return { text: chunk.slice(m[0].length), removed: true };
}

function findExactSuffixPrefixOverlap(
  existing: string,
  incoming: string,
  maxWindow: number,
  minOverlap: number,
): number {
  const maxLen = Math.min(existing.length, incoming.length, maxWindow);
  for (let len = maxLen; len >= minOverlap; len -= 1) {
    if (existing.endsWith(incoming.slice(0, len))) {
      return len;
    }
  }
  return 0;
}

/**
 * Overlap-safe stitcher that merges a continuation chunk seamlessly onto truncated assistant
 * output without duplicating overlap text, reopening an already-open fence, or leaving a
 * half-cut JSONL line corrupted before a clean retry record.
 */
export function stitchContinuationChunk(
  existingText: string,
  continuationChunk: string,
  options: {
    anchorChars?: number;
    minOverlapChars?: number;
    unclosedFence?: UnclosedFenceContext | null;
    structuredLanguages?: ReadonlySet<string>;
  } = {},
): SeamlessStitchResult {
  if (!existingText) {
    return {
      stitched: continuationChunk,
      overlapChars: 0,
      matchedOverlap: false,
      removedDuplicateFenceHeader: false,
      repairedPartialJsonLine: false,
    };
  }
  if (!continuationChunk) {
    return {
      stitched: existingText,
      overlapChars: 0,
      matchedOverlap: false,
      removedDuplicateFenceHeader: false,
      repairedPartialJsonLine: false,
    };
  }

  const unclosed =
    options.unclosedFence !== undefined
      ? options.unclosedFence
      : detectUnclosedFenceContext(existingText, options.structuredLanguages);
  const anchorWindow = Math.max(120, (options.anchorChars ?? DEFAULT_ANCHOR_CHARS) * 2);
  const minOverlap = Math.max(4, options.minOverlapChars ?? DEFAULT_MIN_OVERLAP_CHARS);

  const stripped = stripDuplicateOpeningFenceHeader(continuationChunk, unclosed);
  const incoming = stripped.text;
  const removedDuplicateFenceHeader = stripped.removed;

  if (!incoming) {
    return {
      stitched: existingText,
      overlapChars: 0,
      matchedOverlap: false,
      removedDuplicateFenceHeader,
      repairedPartialJsonLine: false,
    };
  }

  // 1. Direct exact suffix-prefix overlap
  const directOverlap = findExactSuffixPrefixOverlap(existingText, incoming, anchorWindow, minOverlap);
  if (directOverlap > 0) {
    const healedJsonLine = Boolean(
      unclosed?.isStructuredJsonl &&
        unclosed.trailingFragment &&
        directOverlap >= unclosed.trailingFragment.trimStart().length,
    );
    return {
      stitched: existingText + incoming.slice(directOverlap),
      overlapChars: directOverlap,
      matchedOverlap: true,
      removedDuplicateFenceHeader,
      repairedPartialJsonLine: healedJsonLine,
    };
  }

  // 2. Leading-newline tolerant overlap (e.g. existing ended with `foo\n`, incoming starts with `foo\nbar`,
  //    or existing ended mid-line and incoming starts with `\n` + repeated anchor)
  const existingTrimmedEnd = existingText.replace(/[ \t\r\n]+$/, '');
  const incomingTrimmedStart = incoming.replace(/^[ \t\r\n]+/, '');
  const trimmedOverlap = findExactSuffixPrefixOverlap(
    existingTrimmedEnd,
    incomingTrimmedStart,
    anchorWindow,
    minOverlap,
  );
  if (trimmedOverlap > 0) {
    const remainder = incomingTrimmedStart.slice(trimmedOverlap);
    if (remainder.length === 0) {
      return {
        stitched: existingText,
        overlapChars: trimmedOverlap,
        matchedOverlap: true,
        removedDuplicateFenceHeader,
        repairedPartialJsonLine: false,
      };
    }
    const needsNewline =
      existingText.endsWith('\n') &&
      remainder.length > 0 &&
      !remainder.startsWith('\n') &&
      !remainder.startsWith('\r');
    return {
      stitched: existingTrimmedEnd + (needsNewline ? '\n' : '') + remainder,
      overlapChars: trimmedOverlap,
      matchedOverlap: true,
      removedDuplicateFenceHeader,
      repairedPartialJsonLine: false,
    };
  }

  // 3. Structured JSONL half-line completion / repair
  if (unclosed?.isStructuredJsonl && unclosed.trailingFragment) {
    const frag = unclosed.trailingFragment;
    const fragTrim = frag.trimStart();
    if (fragTrim.startsWith('{') && incomingTrimmedStart.startsWith('{')) {
      // Case 3a: incoming re-emits the truncated line starting with the exact partial prefix (even short >= 4 chars)
      if (fragTrim.length >= 4 && incomingTrimmedStart.startsWith(fragTrim)) {
        const cutIdx = existingText.length - frag.length;
        const prefixBeforeFrag = existingText.slice(0, cutIdx);
        return {
          stitched: prefixBeforeFrag + incomingTrimmedStart,
          overlapChars: fragTrim.length,
          matchedOverlap: true,
          removedDuplicateFenceHeader,
          repairedPartialJsonLine: true,
        };
      }
      // Case 3b: incoming starts with a valid complete JSON object line replacing the broken trailing fragment
      const firstIncomingLine = incomingTrimmedStart.split(/\r?\n/, 1)[0] ?? '';
      if (tryParseJsonObject(firstIncomingLine)) {
        const cutIdx = existingText.length - frag.length;
        const prefixBeforeFrag = existingText.slice(0, cutIdx);
        return {
          stitched: prefixBeforeFrag + incomingTrimmedStart,
          overlapChars: 0,
          matchedOverlap: false,
          removedDuplicateFenceHeader,
          repairedPartialJsonLine: true,
        };
      }
    }
  }

  // 4. Line-suffix anchor match (when whitespace at the very seam differs slightly, e.g. trailing spaces)
  const existingLines = existingText.slice(-anchorWindow).split(/\r?\n/);
  const incomingLines = incoming.split(/\r?\n/);
  const maxLineOverlap = Math.min(existingLines.length, incomingLines.length, 10);
  for (let count = maxLineOverlap; count >= 1; count -= 1) {
    const tailSlice = existingLines.slice(existingLines.length - count);
    const headSlice = incomingLines.slice(0, count);
    const joinedTail = tailSlice.map((l) => l.trimEnd()).join('\n');
    const joinedHead = headSlice.map((l) => l.trimEnd()).join('\n');
    if (joinedTail === joinedHead && joinedTail.trim().length >= minOverlap) {
      const restLines = incomingLines.slice(count);
      const needsSep = restLines.length > 0 && !existingText.endsWith('\n');
      return {
        stitched: existingText + (needsSep ? '\n' : '') + restLines.join('\n'),
        overlapChars: joinedTail.length,
        matchedOverlap: true,
        removedDuplicateFenceHeader,
        repairedPartialJsonLine: false,
      };
    }
  }

  // 5. Clean direct join (insert newline between adjacent JSONL objects when missing)
  if (
    unclosed?.isStructuredJsonl &&
    existingText.trimEnd().endsWith('}') &&
    incomingTrimmedStart.startsWith('{') &&
    !existingText.endsWith('\n') &&
    !incoming.startsWith('\n')
  ) {
    return {
      stitched: `${existingText}\n${incomingTrimmedStart}`,
      overlapChars: 0,
      matchedOverlap: false,
      removedDuplicateFenceHeader,
      repairedPartialJsonLine: false,
    };
  }

  return {
    stitched: existingText + incoming,
    overlapChars: 0,
    matchedOverlap: false,
    removedDuplicateFenceHeader,
    repairedPartialJsonLine: false,
  };
}

export interface CoalesceableMessage {
  role: string;
  content: string;
  entry_id?: string;
  parent_entry_id?: string | null;
  optimistic?: boolean;
  tool_calls?: unknown[];
  /** Preserves original entry_ids merged into this stitched assistant message. */
  mergedEntryIds?: string[];
  /** Number of seamless continuation chunks stitched into this assistant message. */
  continuationCount?: number;
}

export type CoalescedMessage<T extends CoalesceableMessage> = T & {
  mergedEntryIds?: string[];
  continuationCount?: number;
};

/**
 * Coalesce persisted `[assistant(partial), user(seamless continuation prompt), assistant(chunk)]`
 * sequences into ONE unified assistant message using `stitchContinuationChunk` so the UI,
 * artifact extraction, copy actions, and regeneration operate seamlessly on the complete reply.
 */
export function coalesceContinuedMessages<T extends CoalesceableMessage>(
  messages: readonly T[],
  options: { structuredLanguages?: ReadonlySet<string> } = {},
): CoalescedMessage<T>[] {
  if (messages.length < 3) return messages.slice() as CoalescedMessage<T>[];
  const out: CoalescedMessage<T>[] = [];
  let i = 0;

  while (i < messages.length) {
    const cur = messages[i];
    if (
      cur.role === 'user' &&
      isSeamlessContinuationPrompt(cur.content) &&
      out.length > 0 &&
      out[out.length - 1].role === 'assistant' &&
      !(out[out.length - 1].tool_calls && (out[out.length - 1].tool_calls?.length ?? 0) > 0)
    ) {
      const next = messages[i + 1];
      if (next && next.role === 'assistant' && !(next.tool_calls && next.tool_calls.length > 0)) {
        const prev = out[out.length - 1];
        const stitched = stitchContinuationChunk(prev.content, next.content, {
          structuredLanguages: options.structuredLanguages,
        });
        const mergedIds = [
          ...(prev.mergedEntryIds ?? (prev.entry_id ? [prev.entry_id] : [])),
          ...(cur.entry_id ? [cur.entry_id] : []),
          ...(next.entry_id ? [next.entry_id] : []),
        ];
        out[out.length - 1] = {
          ...prev,
          ...next,
          content: stitched.stitched,
          entry_id: next.entry_id ?? prev.entry_id,
          parent_entry_id: prev.parent_entry_id,
          mergedEntryIds: mergedIds,
          continuationCount: (prev.continuationCount ?? 0) + 1,
        };
        i += 2;
        continue;
      }
      // If a continuation user prompt is currently streaming (optimistic, no assistant reply yet),
      // hide the internal continuation user bubble so it does not clutter the chat feed
      if (cur.optimistic && !next) {
        i += 1;
        continue;
      }
    }
    out.push(cur);
    i += 1;
  }

  return out;
}

/**
 * Remove the coalesced message representing a truncated leaf currently being continued
 * (`baseAccumulatedText` + `continuingLeafEntryId`) from prior branch history before
 * evaluating post-continuation structured artifacts, preventing double-counting a closed
 * structured block from the truncated turn as a second revision.
 */
export function excludeContinuedLeafFromMessages<T extends CoalesceableMessage>(
  coalescedMessages: readonly T[],
  continuingLeafEntryId: string | null | undefined,
): T[] {
  if (!continuingLeafEntryId) return coalescedMessages.slice();
  return coalescedMessages.filter(
    (m) =>
      m.entry_id !== continuingLeafEntryId &&
      !(Array.isArray(m.mergedEntryIds) && m.mergedEntryIds.includes(continuingLeafEntryId)),
  );
}
