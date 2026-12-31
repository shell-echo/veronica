/**
 * Domain-neutral incremental parser & message projector for fenced JSONL structured streams.
 *
 * Design invariants:
 * - Processes arbitrary SSE chunk boundaries (including split fence markers and CRLF) with
 *   deterministic parity against full-text parsing.
 * - Never attempts heuristic partial-JSON repair; only parses complete JSON object lines while
 *   surfacing the active incomplete line as `partialLine` for typing progress UI.
 * - Enforces strict upper bounds on line length, total bytes, and record count (fail-safe).
 * - Preserves diagnostics on malformed lines without corrupting previously validated records,
 *   and never marks a malformed or unclosed stream as cleanly completed.
 */

import { stripFollowUpFences } from './followups.ts';
import { utf8ByteLength } from './htmlCompileUtils.ts';

export type StructuredStreamLifecycleState =
  | 'streaming'
  | 'commit_received'
  | 'closed'
  | 'interrupted'
  | 'invalid';

export interface StructuredStreamDiagnostic {
  lineNumber: number;
  code:
    | 'invalid_json'
    | 'non_object_record'
    | 'line_limit_exceeded'
    | 'byte_limit_exceeded'
    | 'record_limit_exceeded'
    | 'unclosed_fence';
  message: string;
  rawPreview: string;
}

export interface StructuredStreamArtifact {
  id: string;
  language: string;
  state: StructuredStreamLifecycleState;
  rawContent: string;
  records: readonly Record<string, unknown>[];
  partialLine: string;
  diagnostics: readonly StructuredStreamDiagnostic[];
  hasCommit: boolean;
  fenceClosed: boolean;
  truncated: boolean;
  updatedAt: number;
}

export type StructuredMessageSegment =
  | { kind: 'markdown'; content: string }
  | { kind: 'structured_card'; artifact: StructuredStreamArtifact };

export interface StructuredStreamParserOptions {
  maxLineBytes?: number;
  maxTotalBytes?: number;
  maxRecords?: number;
  idPrefix?: string;
}

const DEFAULT_MAX_LINE_BYTES = 32 * 1024;
const DEFAULT_MAX_TOTAL_BYTES = 512 * 1024;
const DEFAULT_MAX_RECORDS = 400;

const OPEN_FENCE_RE = /^ {0,3}(`{3,}|~{3,})([A-Za-z0-9._+-]+)[ \t]*$/;
const POSSIBLE_FENCE_PREFIX_RE = /^ {0,3}(?:`{1,6}|~{1,6})[A-Za-z0-9._+-]*[ \t]*$/;

function isClosingFenceLine(line: string, fenceChar: string, fenceLen: number): boolean {
  const m = /^ {0,3}(`{3,}|~{3,})[ \t]*$/.exec(line);
  if (!m) return false;
  const marker = m[1];
  return marker[0] === fenceChar && marker.length >= fenceLen;
}

interface MutableArtifactState {
  id: string;
  language: string;
  fenceChar: string;
  fenceLen: number;
  state: StructuredStreamLifecycleState;
  rawChunks: string[];
  totalBytes: number;
  records: Record<string, unknown>[];
  diagnostics: StructuredStreamDiagnostic[];
  lineNumber: number;
  hasCommit: boolean;
  fenceClosed: boolean;
  truncated: boolean;
  updatedAt: number;
}

function freezeArtifact(mut: MutableArtifactState, partialLine: string): StructuredStreamArtifact {
  return {
    id: mut.id,
    language: mut.language,
    state: mut.state,
    rawContent: mut.rawChunks.join('\n'),
    records: mut.records.slice(),
    partialLine,
    diagnostics: mut.diagnostics.slice(),
    hasCommit: mut.hasCommit,
    fenceClosed: mut.fenceClosed,
    truncated: mut.truncated,
    updatedAt: mut.updatedAt,
  };
}

export class StructuredStreamParser {
  private readonly registeredLanguages: ReadonlySet<string>;
  private readonly maxLineBytes: number;
  private readonly maxTotalBytes: number;
  private readonly maxRecords: number;
  private readonly idPrefix: string;

  private lineBuffer = '';
  private pendingCr = false;
  private inGenericFence: { char: string; len: number } | null = null;
  private active: MutableArtifactState | null = null;
  private readonly completed: StructuredStreamArtifact[] = [];
  private seq = 0;

  constructor(
    registeredLanguages: ReadonlySet<string>,
    options: StructuredStreamParserOptions = {},
  ) {
    this.registeredLanguages = new Set(
      Array.from(registeredLanguages)
        .map((l) => l.trim().toLowerCase())
        .filter(Boolean),
    );
    this.maxLineBytes = Math.max(1024, options.maxLineBytes ?? DEFAULT_MAX_LINE_BYTES);
    this.maxTotalBytes = Math.max(4096, options.maxTotalBytes ?? DEFAULT_MAX_TOTAL_BYTES);
    this.maxRecords = Math.max(1, options.maxRecords ?? DEFAULT_MAX_RECORDS);
    this.idPrefix = options.idPrefix || 'live-art';
  }

  push(delta: string): void {
    if (!delta) return;
    let chunk = delta;
    if (this.pendingCr) {
      this.pendingCr = false;
      if (chunk.startsWith('\n')) {
        chunk = chunk.slice(1);
      }
      this.consumeCompleteLine(this.lineBuffer);
      this.lineBuffer = '';
    }

    let start = 0;
    for (let i = 0; i < chunk.length; i += 1) {
      const ch = chunk[i];
      if (ch === '\n') {
        const line = this.lineBuffer + chunk.slice(start, i);
        this.lineBuffer = '';
        this.consumeCompleteLine(line);
        start = i + 1;
      } else if (ch === '\r') {
        const line = this.lineBuffer + chunk.slice(start, i);
        this.lineBuffer = '';
        if (i + 1 < chunk.length) {
          if (chunk[i + 1] === '\n') {
            i += 1;
          }
          this.consumeCompleteLine(line);
          start = i + 1;
        } else {
          // Hold bare trailing CR in case next chunk starts with LF
          this.lineBuffer = line;
          this.pendingCr = true;
          start = chunk.length;
        }
      }
    }

    if (start < chunk.length) {
      const tail = chunk.slice(start);
      // Cap unbounded single-line accumulation inside active structured fence
      if (this.active && utf8ByteLength(this.lineBuffer) + utf8ByteLength(tail) > this.maxLineBytes) {
        this.lineBuffer = (this.lineBuffer + tail).slice(0, this.maxLineBytes);
      } else {
        this.lineBuffer += tail;
      }
    }

    if (this.active) {
      this.active.updatedAt = Date.now();
    }
  }

  /**
   * Called when an assistant segment pauses (e.g. tool call starts mid-turn).
   * Preserves already-parsed artifacts across tool calls without wiping them.
   */
  markSegmentBoundary(): void {
    if (this.pendingCr) {
      this.pendingCr = false;
      this.consumeCompleteLine(this.lineBuffer);
      this.lineBuffer = '';
    }
    if (this.lineBuffer.length > 0) {
      // Flush through consumeCompleteLine so a closing fence without a trailing newline
      // closes the active structured artifact cleanly instead of being parsed as JSONL.
      this.consumeCompleteLine(this.lineBuffer);
      this.lineBuffer = '';
    }
    this.inGenericFence = null;
  }

  finalize(mode: 'closed' | 'interrupted'): void {
    if (this.pendingCr) {
      this.pendingCr = false;
      this.consumeCompleteLine(this.lineBuffer);
      this.lineBuffer = '';
    }
    if (this.lineBuffer.length > 0) {
      this.consumeCompleteLine(this.lineBuffer);
      this.lineBuffer = '';
    }

    if (this.active) {
      const mut = this.active;
      if (mode === 'interrupted' || !mut.fenceClosed) {
        mut.state = mut.diagnostics.length > 0 && mut.records.length === 0 ? 'invalid' : 'interrupted';
        mut.diagnostics.push({
          lineNumber: mut.lineNumber + 1,
          code: 'unclosed_fence',
          message: 'Structured stream ended before closing fence.',
          rawPreview: '',
        });
      }
      mut.updatedAt = Date.now();
      this.completed.push(freezeArtifact(mut, ''));
      this.active = null;
    }
    this.inGenericFence = null;
  }

  getArtifacts(): readonly StructuredStreamArtifact[] {
    if (!this.active) return this.completed.slice();
    const partial = isClosingFenceLine(this.lineBuffer, this.active.fenceChar, this.active.fenceLen)
      ? ''
      : this.lineBuffer;
    return [...this.completed, freezeArtifact(this.active, partial)];
  }

  getLatestArtifact(): StructuredStreamArtifact | null {
    if (this.active) {
      const partial = isClosingFenceLine(this.lineBuffer, this.active.fenceChar, this.active.fenceLen)
        ? ''
        : this.lineBuffer;
      return freezeArtifact(this.active, partial);
    }
    return this.completed.length > 0 ? this.completed[this.completed.length - 1] : null;
  }

  hasActiveFence(): boolean {
    return this.active !== null;
  }

  private consumeCompleteLine(line: string): void {
    if (this.active) {
      if (isClosingFenceLine(line, this.active.fenceChar, this.active.fenceLen)) {
        this.active.fenceClosed = true;
        const hasFatal = this.active.records.length === 0 && this.active.diagnostics.length > 0;
        this.active.state = hasFatal ? 'invalid' : 'closed';
        this.active.updatedAt = Date.now();
        this.completed.push(freezeArtifact(this.active, ''));
        this.active = null;
        return;
      }
      this.consumeActiveLine(line);
      return;
    }

    if (this.inGenericFence) {
      if (isClosingFenceLine(line, this.inGenericFence.char, this.inGenericFence.len)) {
        this.inGenericFence = null;
      }
      return;
    }

    const openMatch = OPEN_FENCE_RE.exec(line);
    if (openMatch) {
      const marker = openMatch[1];
      const lang = openMatch[2].trim().toLowerCase();
      if (this.registeredLanguages.has(lang)) {
        this.seq += 1;
        this.active = {
          id: `${this.idPrefix}-${this.seq}`,
          language: lang,
          fenceChar: marker[0],
          fenceLen: marker.length,
          state: 'streaming',
          rawChunks: [],
          totalBytes: 0,
          records: [],
          diagnostics: [],
          lineNumber: 0,
          hasCommit: false,
          fenceClosed: false,
          truncated: false,
          updatedAt: Date.now(),
        };
        return;
      }
      this.inGenericFence = { char: marker[0], len: marker.length };
      return;
    }

    // Track anonymous generic fences (e.g. ``` without language) so nested markers inside them are ignored
    const bareFence = /^ {0,3}(`{3,}|~{3,})[ \t]*$/.exec(line);
    if (bareFence) {
      this.inGenericFence = { char: bareFence[1][0], len: bareFence[1].length };
    }
  }

  private consumeActiveLine(line: string): void {
    const mut = this.active;
    if (!mut) return;
    mut.lineNumber += 1;
    const trimmed = line.trim();
    const lineBytes = utf8ByteLength(line);

    if (lineBytes > this.maxLineBytes) {
      mut.truncated = true;
      mut.diagnostics.push({
        lineNumber: mut.lineNumber,
        code: 'line_limit_exceeded',
        message: `Line ${mut.lineNumber} exceeds ${this.maxLineBytes} byte limit.`,
        rawPreview: trimmed.slice(0, 120),
      });
      return;
    }

    if (mut.totalBytes + lineBytes > this.maxTotalBytes) {
      if (!mut.truncated) {
        mut.truncated = true;
        mut.diagnostics.push({
          lineNumber: mut.lineNumber,
          code: 'byte_limit_exceeded',
          message: `Structured stream exceeds ${this.maxTotalBytes} byte limit.`,
          rawPreview: trimmed.slice(0, 120),
        });
      }
      return;
    }

    mut.rawChunks.push(line);
    mut.totalBytes += lineBytes + 1;

    if (!trimmed) return;

    if (mut.records.length >= this.maxRecords) {
      if (!mut.truncated) {
        mut.truncated = true;
        mut.diagnostics.push({
          lineNumber: mut.lineNumber,
          code: 'record_limit_exceeded',
          message: `Structured stream exceeds ${this.maxRecords} operations limit.`,
          rawPreview: trimmed.slice(0, 120),
        });
      }
      return;
    }

    let parsed: unknown;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      mut.diagnostics.push({
        lineNumber: mut.lineNumber,
        code: 'invalid_json',
        message: `Malformed JSONL operation on line ${mut.lineNumber}.`,
        rawPreview: trimmed.slice(0, 120),
      });
      return;
    }

    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      mut.diagnostics.push({
        lineNumber: mut.lineNumber,
        code: 'non_object_record',
        message: `Expected JSON object on line ${mut.lineNumber}.`,
        rawPreview: trimmed.slice(0, 120),
      });
      return;
    }

    const rec = parsed as Record<string, unknown>;
    mut.records.push(rec);
    if (rec.op === 'commit') {
      mut.hasCommit = true;
      mut.state = 'commit_received';
    }
    mut.updatedAt = Date.now();
  }
}

export function parseStructuredStreamText(
  text: string,
  registeredLanguages: ReadonlySet<string>,
  options: StructuredStreamParserOptions & { isStreaming?: boolean; finalizeMode?: 'closed' | 'interrupted' } = {},
): readonly StructuredStreamArtifact[] {
  if (!text || registeredLanguages.size === 0) return [];
  const parser = new StructuredStreamParser(registeredLanguages, options);
  parser.push(text);
  if (!options.isStreaming) {
    parser.finalize(options.finalizeMode ?? 'closed');
  }
  return parser.getArtifacts();
}

/**
 * Project raw assistant Markdown into clean display segments:
 * - Normal prose & unregistered code blocks pass through untouched.
 * - Registered structured JSONL fences (both closed and currently-streaming) collapse into
 *   compact `structured_card` segments so raw JSON never floods the conversation pane.
 * - Partial fence prefixes at the very tail of an active stream are briefly buffered.
 */
export function projectStructuredMessageSegments(
  text: string,
  registeredLanguages: ReadonlySet<string>,
  options: { isStreaming?: boolean; idPrefix?: string } = {},
): StructuredMessageSegment[] {
  if (!text) return [];
  const normalizedLangs = new Set(
    Array.from(registeredLanguages)
      .map((l) => l.trim().toLowerCase())
      .filter(Boolean),
  );
  if (normalizedLangs.size === 0) {
    return [{ kind: 'markdown', content: text }];
  }

  const lines = text.split(/\r?\n/);
  const hasTrailingNewline = /\r?\n$/.test(text);
  const segments: StructuredMessageSegment[] = [];
  let proseLines: string[] = [];
  let genericFence: { char: string; len: number } | null = null;
  let structuredLines: string[] | null = null;
  let structuredHeader: { lang: string; char: string; len: number } | null = null;
  let seq = 0;

  const flushProse = () => {
    if (proseLines.length === 0) return;
    const joined = proseLines.join('\n');
    if (joined.trim().length > 0) {
      segments.push({ kind: 'markdown', content: joined });
    }
    proseLines = [];
  };

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    const isLastLine = i === lines.length - 1;

    if (structuredHeader && structuredLines) {
      if (isClosingFenceLine(line, structuredHeader.char, structuredHeader.len)) {
        seq += 1;
        const fenceText = `${structuredHeader.char.repeat(structuredHeader.len)}${structuredHeader.lang}\n${structuredLines.join('\n')}\n${line}`;
        const parsed = parseStructuredStreamText(fenceText, normalizedLangs, {
          isStreaming: false,
          idPrefix: `${options.idPrefix || 'msg-art'}-${seq}`,
        });
        if (parsed[0]) {
          segments.push({ kind: 'structured_card', artifact: parsed[0] });
        }
        structuredHeader = null;
        structuredLines = null;
        continue;
      }
      structuredLines.push(line);
      continue;
    }

    if (genericFence) {
      proseLines.push(line);
      if (isClosingFenceLine(line, genericFence.char, genericFence.len)) {
        genericFence = null;
      }
      continue;
    }

    // Hold a partial trailing fence prefix while streaming so registered structured fences never flicker in chat
    if (options.isStreaming && isLastLine && !hasTrailingNewline && POSSIBLE_FENCE_PREFIX_RE.test(line)) {
      const maybeLang = line.replace(/^ {0,3}(?:`+|~+)/, '').trim().toLowerCase();
      const couldMatchRegistered =
        maybeLang.length === 0 ||
        Array.from(normalizedLangs).some((lang) => lang.startsWith(maybeLang));
      if (couldMatchRegistered) {
        continue;
      }
    }

    const openMatch = OPEN_FENCE_RE.exec(line);
    if (openMatch) {
      const marker = openMatch[1];
      const lang = openMatch[2].trim().toLowerCase();
      if (normalizedLangs.has(lang)) {
        flushProse();
        structuredHeader = { lang, char: marker[0], len: marker.length };
        structuredLines = [];
        continue;
      }
      genericFence = { char: marker[0], len: marker.length };
      proseLines.push(line);
      continue;
    }

    const bareFence = /^ {0,3}(`{3,}|~{3,})[ \t]*$/.exec(line);
    if (bareFence) {
      genericFence = { char: bareFence[1][0], len: bareFence[1].length };
    }
    proseLines.push(line);
  }

  if (structuredHeader && structuredLines) {
    seq += 1;
    const fenceText = `${structuredHeader.char.repeat(structuredHeader.len)}${structuredHeader.lang}\n${structuredLines.join('\n')}`;
    const parsed = parseStructuredStreamText(fenceText, normalizedLangs, {
      isStreaming: Boolean(options.isStreaming),
      finalizeMode: 'interrupted',
      idPrefix: `${options.idPrefix || 'msg-art'}-${seq}`,
    });
    if (parsed[0]) {
      segments.push({ kind: 'structured_card', artifact: parsed[0] });
    }
  }

  flushProse();
  return segments;
}

/**
 * Strip registered structured JSONL blocks when copying visible prose from a chat bubble,
 * leaving a concise placeholder so users do not paste raw internal JSONL.
 */
export function projectReadableProseForCopy(
  text: string,
  registeredLanguages: ReadonlySet<string>,
): string {
  const segments = projectStructuredMessageSegments(text, registeredLanguages, { isStreaming: false });
  return segments
    .map((seg) =>
      seg.kind === 'markdown'
        ? stripFollowUpFences(seg.content).trim()
        : `[${seg.artifact.language} · ${seg.artifact.records.length} ops]`,
    )
    .filter(Boolean)
    .join('\n\n');
}

export interface TurnStructuredProjection {
  /** Authoritative structured artifacts parsed across all assistant segments of the turn. */
  artifacts: readonly StructuredStreamArtifact[];
  /** Clean readable prose per input assistant segment (zero raw JSONL or orphan closing fences). */
  proseBySegment: readonly string[];
  /** True when at least one registered structured fence spanned across a tool-call segment boundary. */
  hasCrossSegmentFence: boolean;
}

/**
 * Format compact human-readable copy text for a turn whose structured fence spanned
 * across assistant segments, combining cleaned prose with `[lang · N ops]` markers.
 */
export function formatCrossSegmentCopyText(
  finalProse: string,
  artifacts: readonly StructuredStreamArtifact[],
): string {
  const parts: string[] = [];
  const trimmed = stripFollowUpFences(finalProse).trim();
  if (trimmed) parts.push(trimmed);
  for (const art of artifacts) {
    parts.push(`[${art.language} · ${art.records.length} ops]`);
  }
  return parts.join('\n\n');
}

/**
 * Parse and project a sequence of assistant messages belonging to ONE assistant turn
 * (e.g. multiple tool-calling assistant steps plus optional final answer) while
 * maintaining cross-segment structured fence continuity — matching live SSE parsing
 * (`StructuredStreamParser` + `markSegmentBoundary()`).
 */
export function projectTurnStructuredMessages(
  segmentTexts: readonly string[],
  registeredLanguages: ReadonlySet<string>,
  options: { idPrefix?: string; isStreaming?: boolean; finalizeMode?: 'closed' | 'interrupted' } = {},
): TurnStructuredProjection {
  if (segmentTexts.length === 0) {
    return { artifacts: [], proseBySegment: [], hasCrossSegmentFence: false };
  }
  if (registeredLanguages.size === 0) {
    return {
      artifacts: [],
      proseBySegment: segmentTexts.map((t) => t.trim()),
      hasCrossSegmentFence: false,
    };
  }

  const normalizedLangs = new Set<string>();
  for (const l of registeredLanguages) {
    const clean = l.trim().toLowerCase();
    if (clean) normalizedLangs.add(clean);
  }

  const parser = new StructuredStreamParser(normalizedLangs, { idPrefix: options.idPrefix ?? 'turn' });
  const proseBySegment: string[] = [];

  let structuredHeader: { lang: string; char: string; len: number } | null = null;
  let genericFence: { char: string; len: number } | null = null;
  let hasCrossSegmentFence = false;

  for (let sIdx = 0; sIdx < segmentTexts.length; sIdx += 1) {
    if (sIdx > 0 && structuredHeader !== null) {
      hasCrossSegmentFence = true;
    }
    const raw = segmentTexts[sIdx] ?? '';
    parser.push(raw);
    if (sIdx < segmentTexts.length - 1) {
      parser.markSegmentBoundary();
    }

    const lines = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');
    const proseLines: string[] = [];
    for (const line of lines) {
      if (structuredHeader) {
        if (isClosingFenceLine(line, structuredHeader.char, structuredHeader.len)) {
          structuredHeader = null;
        }
        continue;
      }
      if (genericFence) {
        proseLines.push(line);
        if (isClosingFenceLine(line, genericFence.char, genericFence.len)) {
          genericFence = null;
        }
        continue;
      }
      const openMatch = OPEN_FENCE_RE.exec(line);
      if (openMatch) {
        const marker = openMatch[1];
        const lang = openMatch[2].trim().toLowerCase();
        if (normalizedLangs.has(lang)) {
          structuredHeader = { lang, char: marker[0], len: marker.length };
          continue;
        }
        genericFence = { char: marker[0], len: marker.length };
        proseLines.push(line);
        continue;
      }
      proseLines.push(line);
    }
    genericFence = null;
    proseBySegment.push(proseLines.join('\n').trim());
  }

  if (!options.isStreaming) {
    parser.finalize(options.finalizeMode ?? 'closed');
  }
  return {
    artifacts: parser.getArtifacts(),
    proseBySegment,
    hasCrossSegmentFence,
  };
}

export interface LiveTurnTailProjection {
  /** Clean text safe to render in the live, settling, or interrupted assistant bubble. */
  displayText: string;
  /** Pre-parsed turn-level structured artifacts when a fence spanned a prior tool-call boundary. */
  preParsedArtifacts: readonly StructuredStreamArtifact[];
  /** True when a structured fence opened before the latest tool call and continued into the current tail. */
  hasCrossSegmentFence: boolean;
  /** Human-readable copy text guaranteed never to leak raw structured JSONL. */
  copyText: string;
}

/**
 * Project the current tail segment of a live, settling, or interrupted turn while preserving
 * cross-tool-call fence state from `priorSegments` — ensuring all six UI exits (live bubble,
 * settling bubble, interrupted bubble, interrupted copy, tool narration, and historical replay)
 * obey the exact same structured fence boundaries.
 */
export function projectLiveTurnTail(
  priorSegments: readonly string[],
  currentRaw: string,
  registeredLanguages: ReadonlySet<string>,
  options: { idPrefix?: string; isStreaming?: boolean; finalizeMode?: 'closed' | 'interrupted' } = {},
): LiveTurnTailProjection {
  if (registeredLanguages.size === 0) {
    const clean = stripFollowUpFences(currentRaw);
    return {
      displayText: clean,
      preParsedArtifacts: [],
      hasCrossSegmentFence: false,
      copyText: clean.trim(),
    };
  }
  if (priorSegments.length === 0) {
    return {
      displayText: stripFollowUpFences(currentRaw),
      preParsedArtifacts: [],
      hasCrossSegmentFence: false,
      copyText: projectReadableProseForCopy(currentRaw, registeredLanguages),
    };
  }
  const projected = projectTurnStructuredMessages(
    [...priorSegments, currentRaw],
    registeredLanguages,
    options,
  );
  if (!projected.hasCrossSegmentFence) {
    return {
      displayText: stripFollowUpFences(currentRaw),
      preParsedArtifacts: [],
      hasCrossSegmentFence: false,
      copyText: projectReadableProseForCopy(currentRaw, registeredLanguages),
    };
  }
  const tailProse = stripFollowUpFences(
    projected.proseBySegment[projected.proseBySegment.length - 1] ?? '',
  );
  return {
    displayText: tailProse,
    preParsedArtifacts: projected.artifacts,
    hasCrossSegmentFence: true,
    copyText: formatCrossSegmentCopyText(tailProse, projected.artifacts),
  };
}
