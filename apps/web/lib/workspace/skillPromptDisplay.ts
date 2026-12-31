/**
 * Structured skill-turn prompt envelope builder and display parser (CAP-04).
 *
 * Separates user-authored natural-language requests from internal skill protocol guidance,
 * structured intake parameters, server-assembled tenant skill envelopes, and bounded
 * auto-repair turn markers so the chat UI, copy/reuse actions, branch tree previews,
 * approval dialogs, and session titles display only what the user actually wrote.
 *
 * Pure TypeScript, domain-neutral (zero React/DOM imports, zero vertical domain terms).
 */

import {
  AUTO_REPAIR_ENVELOPE_PREFIX,
  parseAutoRepairTurnPrompt,
} from './deliveryAutoRepair.ts';

export const SKILL_ENVELOPE_OPEN_TAG = '<veronica_skill_envelope>';
export const SKILL_ENVELOPE_CLOSE_TAG = '</veronica_skill_envelope>';
export const SKILL_GUIDANCE_OPEN_TAG = '<veronica_skill_guidance>';
export const SKILL_GUIDANCE_CLOSE_TAG = '</veronica_skill_guidance>';
export const SKILL_PREFERENCES_OPEN_TAG = '<veronica_skill_preferences>';
export const SKILL_PREFERENCES_CLOSE_TAG = '</veronica_skill_preferences>';
export const SKILL_USER_REQUEST_OPEN_TAG = '<veronica_user_request>';
export const SKILL_USER_REQUEST_CLOSE_TAG = '</veronica_user_request>';

export const AUTO_REPAIR_HEADER_PREFIX = AUTO_REPAIR_ENVELOPE_PREFIX;

export interface SkillPromptIntakeTag {
  label: string;
  value: string;
}

export interface SkillPromptAttachmentSummary {
  filename: string;
  detail: string;
  path?: string;
  rawLine: string;
}

export interface SkillPromptAutoRepairMeta {
  attempt?: number;
  maxAttempts?: number;
  reason?: string;
  language?: string;
  label: string;
}

export type SkillPromptEnvelopeFormat =
  | 'plain'
  | 'veronica_envelope'
  | 'tenant_skill_envelope'
  | 'legacy_skill_header'
  | 'auto_repair';

export interface ParsedSkillTurnPrompt {
  /** True when a structured skill envelope or internal auto-repair marker was parsed. */
  isStructuredEnvelope: boolean;
  /** Which envelope format was recognized (`plain` for ordinary user messages). */
  format: SkillPromptEnvelopeFormat;
  /** Localized display name of the invoked skill, when present. */
  skillName: string | null;
  /** Normalized slash command (e.g. `/brief`), when present. */
  slashCommand: string | null;
  /** Confirmed structured intake parameter chips extracted from the envelope. */
  intakeTags: SkillPromptIntakeTag[];
  /** Clean user request text with internal skill protocol instructions stripped. */
  userText: string;
  /** Uploaded file summaries extracted from trailing attachment blocks inside an envelope. */
  attachments: SkillPromptAttachmentSummary[];
  /** True when the turn carried custom per-skill preference notes. */
  hasCustomPreferences: boolean;
  /** True when this message is an internal bounded auto-repair pass. */
  isInternalAutoRepair: boolean;
  /** Compact human-readable status label for internal auto-repair turns. */
  autoRepairLabel: string | null;
  /** Structured attributes parsed from `[veronica:auto-repair ...]`, when present. */
  autoRepairMeta: SkillPromptAutoRepairMeta | null;
}

export interface ParseSkillTurnPromptOptions {
  /**
   * Optional registered skill hints used to deterministically strip unusual legacy
   * `outputHint` blocks that do not carry standard structured-protocol markers.
   */
  knownOutputHints?: ReadonlyArray<{ slashCommand?: string; outputHint?: string }>;
  /** Locale fallback used when synthesizing a default label for unlabeled auto-repair turns. */
  locale?: 'en' | 'zh-CN';
}

export interface FormatSkillTurnEnvelopeInput {
  skillName: string;
  slashCommand: string;
  userInput: string;
  locale: 'en' | 'zh-CN';
  intakeParameters?: ReadonlyArray<SkillPromptIntakeTag>;
  outputHint?: string;
  customNote?: string;
}

const ENVELOPE_TAG_RE = /<\/?\s*veronica_(?:skill_envelope|skill_guidance|skill_preferences|user_request)\b[^>]*>/gi;
const SKILL_LINE_RE = /^\[Skill:\s*([^\n\]]+?)\s+\((\/[a-z0-9][a-z0-9_-]{0,31})\)\][ \t]*$/i;
const TENANT_SKILL_LINE_RE = /^Skill:\s*([^\n]+?)\s+\((\/[a-z0-9][a-z0-9_-]{0,31})\)[ \t]*$/i;
const TENANT_ENVELOPE_OPEN_RE = /^<tenant_skill_guidance_([0-9a-f]{8,32})\b[^>]*>[ \t]*\n/;
const INTAKE_HEADER_RE = /^(?:已确认需求参数|Confirmed parameters)\s*[:：][ \t]*$/i;
const INTAKE_BULLET_RE = /^-\s+([^:\n：]{1,80})\s*[:：]\s*(.+)$/;
const EXPLICIT_USER_REQUEST_SPLIT_RE = /(?:^|\n{2,})(?:User request|用户请求|用户需求)\s*[:：][ \t]*\n([\s\S]+)$/i;
const CUSTOM_PREFS_TAIL_RE = /\n{2,}\[User Custom Preferences for (\/[a-z0-9][a-z0-9_-]{0,31})\][ \t]*\n([\s\S]*)$/i;
const ATTACHMENTS_TAIL_RE = /\n{2,}\[(?:已上传文件|Uploaded Files)\][ \t]*\n((?:-[^\n]*(?:\n|$))+)\s*$/i;
const MAX_LEGACY_UNWRAP_DEPTH = 2;

function normalizeNewlines(raw: string): string {
  return String(raw ?? '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
}

function sanitizeEnvelopeInterior(text: string): string {
  return text.replace(ENVELOPE_TAG_RE, '[veronica-tag]');
}

function containsCjk(text: string): boolean {
  return /[\u4e00-\u9fff]/.test(text);
}

function defaultAutoRepairLabel(locale?: 'en' | 'zh-CN', hintText = ''): string {
  if (locale === 'en') return 'Auto-repair delivery';
  if (locale === 'zh-CN') return '自动校准交付';
  return containsCjk(hintText) ? '自动校准交付' : 'Auto-repair delivery';
}

/**
 * Format a first-party skill turn with unambiguous semantic delimiters so LLMs receive
 * crisp separation between skill protocol guidance and the user's actual request, while
 * the Studio UI can parse and hide internal guidance losslessly without heuristics.
 */
export function formatSkillTurnEnvelope(input: FormatSkillTurnEnvelopeInput): string {
  const cleanUser = normalizeNewlines(input.userInput).trim();
  const safeName = sanitizeEnvelopeInterior(input.skillName.replace(/[\r\n]+/g, ' ').trim());
  const safeSlash = input.slashCommand.trim().toLowerCase();

  const headerParts: string[] = [`[Skill: ${safeName} (${safeSlash})]`];

  const validIntake = (input.intakeParameters ?? [])
    .map((item) => ({
      label: sanitizeEnvelopeInterior(item.label.replace(/[\r\n]+/g, ' ').trim()),
      value: sanitizeEnvelopeInterior(item.value.replace(/[\r\n]+/g, ' ').trim()),
    }))
    .filter((item) => item.label.length > 0 && item.value.length > 0);

  if (validIntake.length > 0) {
    const intakeHeader = input.locale === 'zh-CN' ? '已确认需求参数：' : 'Confirmed parameters:';
    const bulletLines = validIntake.map((item) => `- ${item.label}: ${item.value}`);
    headerParts.push(`${intakeHeader}\n${bulletLines.join('\n')}`);
  }

  const cleanGuidance = normalizeNewlines(input.outputHint ?? '').trim();
  if (cleanGuidance) {
    headerParts.push(
      `${SKILL_GUIDANCE_OPEN_TAG}\n${sanitizeEnvelopeInterior(cleanGuidance)}\n${SKILL_GUIDANCE_CLOSE_TAG}`,
    );
  }

  const cleanNote = normalizeNewlines(input.customNote ?? '').trim();
  if (cleanNote) {
    headerParts.push(
      `${SKILL_PREFERENCES_OPEN_TAG}\n[User Custom Preferences for ${safeSlash}]\n${sanitizeEnvelopeInterior(cleanNote)}\n${SKILL_PREFERENCES_CLOSE_TAG}`,
    );
  }

  const envelopeBlock = `${SKILL_ENVELOPE_OPEN_TAG}\n${headerParts.join('\n\n')}\n${SKILL_ENVELOPE_CLOSE_TAG}`;
  const requestBlock = `${SKILL_USER_REQUEST_OPEN_TAG}\n${cleanUser}\n${SKILL_USER_REQUEST_CLOSE_TAG}`;
  return `${envelopeBlock}\n\n${requestBlock}`;
}

function parseAttachmentLines(rawBlock: string): SkillPromptAttachmentSummary[] {
  const out: SkillPromptAttachmentSummary[] = [];
  for (const rawLine of rawBlock.split('\n')) {
    const trimmed = rawLine.trim();
    if (!trimmed.startsWith('-')) continue;
    const body = trimmed.replace(/^-\s+/, '');
    const m = /^(.+?)\s+\(([^)]+)\)\s*[:：]\s*`([^`]+)`/.exec(body);
    if (m) {
      out.push({
        filename: m[1].trim(),
        detail: m[2].trim(),
        path: m[3].trim(),
        rawLine: trimmed,
      });
      continue;
    }
    const simple = /^(.+?)\s*[:：]\s*(.+)$/.exec(body);
    if (simple) {
      out.push({
        filename: simple[1].trim(),
        detail: simple[2].trim(),
        rawLine: trimmed,
      });
      continue;
    }
    if (body) {
      out.push({
        filename: body,
        detail: '',
        rawLine: trimmed,
      });
    }
  }
  return out;
}

const SANDBOX_UPLOAD_PATH_PREFIX = '/mnt/user-data/uploads/';

function stripTrailingAttachmentsBlock(
  text: string,
  options?: { requireSandboxPath?: boolean },
): {
  body: string;
  attachments: SkillPromptAttachmentSummary[];
} {
  const attMatch = ATTACHMENTS_TAIL_RE.exec(text);
  if (!attMatch) {
    return { body: text.trim(), attachments: [] };
  }
  const parsedAtts = parseAttachmentLines(attMatch[1]);
  if (parsedAtts.length === 0) {
    return { body: text.trim(), attachments: [] };
  }
  if (
    options?.requireSandboxPath &&
    !parsedAtts.every((item) => Boolean(item.path && item.path.startsWith(SANDBOX_UPLOAD_PATH_PREFIX)))
  ) {
    return { body: text.trim(), attachments: [] };
  }
  return {
    body: text.slice(0, attMatch.index),
    attachments: parsedAtts,
  };
}

function stripRecognizedEnvelopeTails(text: string): {
  body: string;
  attachments: SkillPromptAttachmentSummary[];
  hasCustomPreferences: boolean;
} {
  let body = text;
  let attachments: SkillPromptAttachmentSummary[] = [];
  let hasCustomPreferences = false;

  // Strip in loop (max 2 passes) so either ordering of custom prefs + uploaded files is handled cleanly.
  for (let pass = 0; pass < 2; pass += 1) {
    let changed = false;
    const attStripped = stripTrailingAttachmentsBlock(body);
    if (attStripped.attachments.length > 0) {
      attachments = [...attStripped.attachments, ...attachments];
      body = attStripped.body;
      changed = true;
    }
    const prefMatch = CUSTOM_PREFS_TAIL_RE.exec(body);
    if (prefMatch) {
      hasCustomPreferences = true;
      body = body.slice(0, prefMatch.index);
      changed = true;
    }
    if (!changed) break;
  }

  return { body: body.trim(), attachments, hasCustomPreferences };
}

function tryParseAutoRepairPrompt(
  normalized: string,
  options?: ParseSkillTurnPromptOptions,
): ParsedSkillTurnPrompt | null {
  const parsed = parseAutoRepairTurnPrompt(normalized);
  if (!parsed) return null;
  const label =
    parsed.label === 'Auto-repair delivery' && options?.locale === 'zh-CN'
      ? defaultAutoRepairLabel('zh-CN', parsed.body)
      : parsed.label || defaultAutoRepairLabel(options?.locale, parsed.body);
  const meta: SkillPromptAutoRepairMeta = {
    ...(parsed.attempt !== null ? { attempt: parsed.attempt } : {}),
    ...(parsed.maxAttempts !== null ? { maxAttempts: parsed.maxAttempts } : {}),
    ...(parsed.reasonCode ? { reason: parsed.reasonCode } : {}),
    ...(parsed.language ? { language: parsed.language } : {}),
    label,
  };
  return {
    isStructuredEnvelope: true,
    format: 'auto_repair',
    skillName: null,
    slashCommand: null,
    intakeTags: [],
    userText: parsed.body,
    attachments: [],
    hasCustomPreferences: false,
    isInternalAutoRepair: true,
    autoRepairLabel: meta.label,
    autoRepairMeta: meta,
  };
}

function parseIntakeFromLines(lines: readonly string[]): SkillPromptIntakeTag[] {
  const tags: SkillPromptIntakeTag[] = [];
  for (const line of lines) {
    const m = INTAKE_BULLET_RE.exec(line.trim());
    if (m) {
      tags.push({ label: m[1].trim(), value: m[2].trim() });
    }
  }
  return tags;
}

function parseVeronicaEnvelopeHeader(envelopeBody: string): {
  skillName: string | null;
  slashCommand: string | null;
  intakeTags: SkillPromptIntakeTag[];
  hasCustomPreferences: boolean;
} | null {
  const hasCustomPreferences =
    envelopeBody.includes(SKILL_PREFERENCES_OPEN_TAG) && envelopeBody.includes(SKILL_PREFERENCES_CLOSE_TAG);

  // Remove guidance and preferences sub-blocks before parsing the header & intake lines.
  const withoutBlocks = envelopeBody
    .replace(
      new RegExp(`${SKILL_GUIDANCE_OPEN_TAG}[\\s\\S]*?${SKILL_GUIDANCE_CLOSE_TAG}`, 'g'),
      '',
    )
    .replace(
      new RegExp(`${SKILL_PREFERENCES_OPEN_TAG}[\\s\\S]*?${SKILL_PREFERENCES_CLOSE_TAG}`, 'g'),
      '',
    )
    .trim();

  const lines = withoutBlocks.split('\n').map((l) => l.trim()).filter(Boolean);
  if (lines.length === 0) return null;
  const firstMatch = SKILL_LINE_RE.exec(lines[0]);
  if (!firstMatch) return null;

  const skillName = firstMatch[1].trim();
  const slashCommand = firstMatch[2].trim().toLowerCase();
  const intakeTags: SkillPromptIntakeTag[] = [];

  let inIntake = false;
  for (let i = 1; i < lines.length; i += 1) {
    const line = lines[i];
    if (INTAKE_HEADER_RE.test(line)) {
      inIntake = true;
      continue;
    }
    if (inIntake) {
      const bm = INTAKE_BULLET_RE.exec(line);
      if (bm) {
        intakeTags.push({ label: bm[1].trim(), value: bm[2].trim() });
      }
    }
  }

  return { skillName, slashCommand, intakeTags, hasCustomPreferences };
}

function tryParseVeronicaEnvelope(
  normalized: string,
): ParsedSkillTurnPrompt | null {
  const trimmed = normalized.trim();
  if (!trimmed.startsWith(`${SKILL_ENVELOPE_OPEN_TAG}\n`)) {
    return null;
  }
  const closeEnvIdx = trimmed.indexOf(`\n${SKILL_ENVELOPE_CLOSE_TAG}`);
  if (closeEnvIdx === -1) return null;

  const envelopeInner = trimmed.slice(SKILL_ENVELOPE_OPEN_TAG.length + 1, closeEnvIdx);
  const header = parseVeronicaEnvelopeHeader(envelopeInner);
  if (!header) return null;

  const afterEnvelope = trimmed.slice(closeEnvIdx + 1 + SKILL_ENVELOPE_CLOSE_TAG.length).trimStart();
  if (!afterEnvelope.startsWith(SKILL_USER_REQUEST_OPEN_TAG)) {
    return null;
  }
  const reqBodyStart =
    afterEnvelope[SKILL_USER_REQUEST_OPEN_TAG.length] === '\n'
      ? SKILL_USER_REQUEST_OPEN_TAG.length + 1
      : SKILL_USER_REQUEST_OPEN_TAG.length;

  // Locate the closing `</veronica_user_request>` on its own line (preferring the last one
  // whose tail is either empty or recognized external suffixes like custom prefs / attachments).
  const candidateCloseIndices: number[] = [];
  let searchPos = reqBodyStart;
  while (searchPos <= afterEnvelope.length) {
    const idx = afterEnvelope.indexOf(SKILL_USER_REQUEST_CLOSE_TAG, searchPos);
    if (idx === -1) break;
    const beforeOk = idx === reqBodyStart || afterEnvelope[idx - 1] === '\n';
    const afterChar = afterEnvelope[idx + SKILL_USER_REQUEST_CLOSE_TAG.length];
    const afterOk = afterChar === undefined || afterChar === '\n' || afterChar === ' ' || afterChar === '\t';
    if (beforeOk && afterOk) {
      candidateCloseIndices.push(idx);
    }
    searchPos = idx + SKILL_USER_REQUEST_CLOSE_TAG.length;
  }
  if (candidateCloseIndices.length === 0) return null;

  let chosenCloseIdx = -1;
  let tailAttachments: SkillPromptAttachmentSummary[] = [];
  let tailCustomPrefs = false;
  for (let i = candidateCloseIndices.length - 1; i >= 0; i -= 1) {
    const candIdx = candidateCloseIndices[i];
    const tailRaw = afterEnvelope.slice(candIdx + SKILL_USER_REQUEST_CLOSE_TAG.length);
    if (!tailRaw.trim()) {
      chosenCloseIdx = candIdx;
      break;
    }
    const tailStripped = stripRecognizedEnvelopeTails(`\n\n${tailRaw.trimStart()}`);
    if (!tailStripped.body) {
      chosenCloseIdx = candIdx;
      tailAttachments = tailStripped.attachments;
      tailCustomPrefs = tailStripped.hasCustomPreferences;
      break;
    }
  }
  if (chosenCloseIdx === -1) return null;

  // Treat the interior of explicit `<veronica_user_request>` strictly as literal user prose
  // (never classify quoted `[veronica:auto-repair ...]` or `[Skill: ...]` inside it as internal envelopes).
  const rawUserText = afterEnvelope.slice(reqBodyStart, chosenCloseIdx).replace(/^\n+|\n+$/g, '').trim();

  return {
    isStructuredEnvelope: true,
    format: 'veronica_envelope',
    skillName: header.skillName,
    slashCommand: header.slashCommand,
    intakeTags: header.intakeTags,
    userText: rawUserText,
    attachments: tailAttachments,
    hasCustomPreferences: header.hasCustomPreferences || tailCustomPrefs,
    isInternalAutoRepair: false,
    autoRepairLabel: null,
    autoRepairMeta: null,
  };
}

function tryParseTenantSkillEnvelope(
  normalized: string,
): ParsedSkillTurnPrompt | null {
  const trimmed = normalized.trim();
  const openMatch = TENANT_ENVELOPE_OPEN_RE.exec(trimmed);
  if (!openMatch) return null;
  const nonce = openMatch[1];
  const closeGuidanceTag = `</tenant_skill_guidance_${nonce}>`;
  const openReqTag = `<user_request_${nonce}>`;
  const closeReqTag = `</user_request_${nonce}>`;

  const closeGuidanceIdx = trimmed.indexOf(closeGuidanceTag, openMatch[0].length);
  if (closeGuidanceIdx === -1) return null;

  const guidanceInner = trimmed.slice(openMatch[0].length, closeGuidanceIdx);
  const afterGuidance = trimmed.slice(closeGuidanceIdx + closeGuidanceTag.length).trimStart();
  if (!afterGuidance.startsWith(openReqTag)) return null;

  const reqStart =
    afterGuidance[openReqTag.length] === '\n' ? openReqTag.length + 1 : openReqTag.length;
  const closeReqIdx = afterGuidance.lastIndexOf(closeReqTag);
  if (closeReqIdx < reqStart) return null;

  const rawTail = afterGuidance.slice(closeReqIdx + closeReqTag.length);
  let tailAttachments: SkillPromptAttachmentSummary[] = [];
  let tailCustomPrefs = false;
  if (rawTail.trim()) {
    const tailStripped = stripRecognizedEnvelopeTails(`\n\n${rawTail.trimStart()}`);
    if (tailStripped.body) {
      return null;
    }
    tailAttachments = tailStripped.attachments;
    tailCustomPrefs = tailStripped.hasCustomPreferences;
  }

  let skillName: string | null = null;
  let slashCommand: string | null = null;
  const intakeTags: SkillPromptIntakeTag[] = [];
  let hasCustomPreferences = tailCustomPrefs;

  const guidanceLines = guidanceInner.split('\n');
  let section: 'header' | 'preferences' | 'other' = 'header';
  for (const rawLine of guidanceLines) {
    const line = rawLine.trim();
    if (!line) continue;
    if (line.startsWith('### ')) {
      const heading = line.slice(4).trim().toLowerCase();
      if (heading === 'structured preferences') {
        section = 'preferences';
      } else if (heading === 'user preferences note') {
        hasCustomPreferences = true;
        section = 'other';
      } else {
        section = 'other';
      }
      continue;
    }
    if (section === 'header' && !skillName) {
      const sm = TENANT_SKILL_LINE_RE.exec(line);
      if (sm) {
        skillName = sm[1].trim();
        slashCommand = sm[2].trim().toLowerCase();
      }
    } else if (section === 'preferences') {
      const bm = INTAKE_BULLET_RE.exec(line);
      if (bm) {
        intakeTags.push({ label: bm[1].trim(), value: bm[2].trim() });
      }
    }
  }

  // For server-assembled tenant skills, Workspace appends `[已上传文件]` / `[Uploaded Files]`
  // to the user prompt before submitting to the backend, so attachments sit inside `<user_request_{nonce}>`.
  // Strip ONLY verified sandbox-upload attachment tails while treating user request text strictly as literal prose.
  const rawInnerUserText = afterGuidance.slice(reqStart, closeReqIdx).replace(/^\n+|\n+$/g, '').trim();
  const innerAttachmentsStripped = stripTrailingAttachmentsBlock(rawInnerUserText, {
    requireSandboxPath: true,
  });
  const mergedAttachments = [...innerAttachmentsStripped.attachments, ...tailAttachments];

  return {
    isStructuredEnvelope: true,
    format: 'tenant_skill_envelope',
    skillName,
    slashCommand,
    intakeTags,
    userText: innerAttachmentsStripped.body.trim(),
    attachments: mergedAttachments,
    hasCustomPreferences,
    isInternalAutoRepair: false,
    autoRepairLabel: null,
    autoRepairMeta: null,
  };
}

/**
 * Domain-neutral structural classifier detecting legacy `outputHint` / protocol guidance
 * paragraphs injected immediately after `[Skill: <name> (<slash>)]` before the user's request.
 */
function isLegacySkillGuidanceBlock(
  block: string,
  slashCommand: string,
  options?: ParseSkillTurnPromptOptions,
): boolean {
  const trimmed = block.trim();
  if (!trimmed) return true;

  // 1. Deterministic match against caller-provided registered skill hints (exact or long prefix).
  if (options?.knownOutputHints && options.knownOutputHints.length > 0) {
    const normalizedBlock = normalizeNewlines(trimmed);
    for (const item of options.knownOutputHints) {
      if (!item?.outputHint) continue;
      if (item.slashCommand && item.slashCommand.trim().toLowerCase() !== slashCommand) continue;
      const hint = normalizeNewlines(item.outputHint).trim();
      if (!hint) continue;
      if (normalizedBlock === hint) return true;
      if (hint.length >= 40 && normalizedBlock.startsWith(hint.slice(0, 80))) return true;
    }
  }

  // 2. Structured JSONL operation stream protocol blocks (CAP-04 op-log schema instructions).
  const opProtocolHits = [
    /"op"\s*:\s*"begin"/,
    /"op"\s*:\s*"meta"/,
    /"op"\s*:\s*"insert"/,
    /"op"\s*:\s*"commit"/,
    /\bbaseRevision\b/,
    /\bexpectedBlocks\b/,
    /replace\/insert\/remove\/move/,
  ].filter((re) => re.test(trimmed)).length;
  if (opProtocolHits >= 2) {
    return true;
  }

  // 3. Fenced structured output directives (English or Chinese).
  const hasFencedLangSpec = /```[a-z0-9][a-z0-9._+-]{1,47}/i.test(trimmed);
  if (
    hasFencedLangSpec &&
    (/(?:output\s+(?:a|an)\b|emit\s+(?:a\s+)?fenced|fenced\s+`{3}|json\s+block|jsonl|veronica-followup|follow-?up\s+json)/i.test(
      trimmed,
    ) ||
      /(?:围栏|增量操作流|行协议|严格遵守|合法\s*JSON|严禁违规输出|严禁输出任何裸|veronica-followup)/i.test(
        trimmed,
      ))
  ) {
    return true;
  }

  // 4. Multi-line internal Chinese rule/policy section blocks (e.g. `【严禁违规输出...】`, `【JSONL...】`).
  if (
    trimmed.length >= 80 &&
    /【(?:严禁|篇幅|JSONL|断点续写|输出规范|输出格式|格式要求|行协议)/.test(trimmed)
  ) {
    return true;
  }

  // 5. Concise structured-template output hints (English starter templates & Chinese draft hints).
  if (
    /^(?:Output\s+(?:a|an)\s+(?:concise|structured|fenced|detailed|implementation)\b|Emit\s+(?:a\s+)?fenced\b)/i.test(
      trimmed,
    ) &&
    /(?:json|jsonl|markdown|fenced|block|records|table|matrix)/i.test(trimmed)
  ) {
    return true;
  }
  if (/^(?:输出《[^》]+》|按「[^」]+」)/.test(trimmed) && /(?:结构化输出|Markdown|矩阵|清单|建议)/i.test(trimmed)) {
    return true;
  }

  return false;
}

function tryParseLegacySkillPrompt(
  normalized: string,
  options?: ParseSkillTurnPromptOptions,
): ParsedSkillTurnPrompt | null {
  const trimmed = normalized.trim();
  const firstNl = trimmed.indexOf('\n');
  if (firstNl === -1) return null;

  const firstLine = trimmed.slice(0, firstNl).trim();
  const headerMatch = SKILL_LINE_RE.exec(firstLine);
  if (!headerMatch) return null;

  const rawAfterFirstLine = trimmed.slice(firstNl + 1);
  // Require a blank line after `[Skill: ...]` unless immediately followed by a recognized structured section.
  const hasBlankLineAfterHeader = /^\s*\n/.test(rawAfterFirstLine);
  const afterTrimmed = rawAfterFirstLine.trim();
  if (!afterTrimmed) return null;
  if (
    !hasBlankLineAfterHeader &&
    !/^(?:已确认需求参数|Confirmed parameters|User request|用户请求|用户需求)\s*[:：]/i.test(afterTrimmed)
  ) {
    return null;
  }

  const skillName = headerMatch[1].trim();
  const slashCommand = headerMatch[2].trim().toLowerCase();

  const tailResult = stripRecognizedEnvelopeTails(afterTrimmed);
  let body = tailResult.body;
  let attachments = tailResult.attachments;
  let hasCustomPreferences = tailResult.hasCustomPreferences;

  if (!body) {
    return {
      isStructuredEnvelope: true,
      format: 'legacy_skill_header',
      skillName,
      slashCommand,
      intakeTags: [],
      userText: '',
      attachments,
      hasCustomPreferences,
      isInternalAutoRepair: false,
      autoRepairLabel: null,
      autoRepairMeta: null,
    };
  }

  const blocks = body.split(/\n{2,}/).map((b) => b.trim()).filter(Boolean);
  let idx = 0;
  const intakeTags: SkillPromptIntakeTag[] = [];

  // Consume optional confirmed intake parameters block(s).
  if (idx < blocks.length) {
    const firstBlockLines = blocks[idx].split('\n').map((l) => l.trim()).filter(Boolean);
    if (firstBlockLines.length > 0 && INTAKE_HEADER_RE.test(firstBlockLines[0])) {
      if (firstBlockLines.length > 1) {
        intakeTags.push(...parseIntakeFromLines(firstBlockLines.slice(1)));
      }
      idx += 1;
      // Legacy `buildSkillTurnPrompt` joined every `- label: value` line with `\n\n`.
      while (idx < blocks.length - 1) {
        const subLines = blocks[idx].split('\n').map((l) => l.trim()).filter(Boolean);
        if (subLines.length > 0 && subLines.every((l) => INTAKE_BULLET_RE.test(l))) {
          intakeTags.push(...parseIntakeFromLines(subLines));
          idx += 1;
        } else {
          break;
        }
      }
    }
  }

  const remainingAfterIntake = blocks.slice(idx).join('\n\n');
  let userText: string;

  // Check for explicit `User request:` / `用户需求：` / `用户请求：` section marker first.
  const explicitMatch = EXPLICIT_USER_REQUEST_SPLIT_RE.exec(remainingAfterIntake);
  if (explicitMatch && explicitMatch[1].trim()) {
    userText = explicitMatch[1].trim();
  } else {
    // Strip leading legacy `outputHint` guidance blocks while keeping at least one final block as userText.
    while (
      idx < blocks.length - 1 &&
      isLegacySkillGuidanceBlock(blocks[idx], slashCommand, options)
    ) {
      idx += 1;
    }
    userText = blocks.slice(idx).join('\n\n').trim();
  }

  return {
    isStructuredEnvelope: true,
    format: 'legacy_skill_header',
    skillName,
    slashCommand,
    intakeTags,
    userText,
    attachments,
    hasCustomPreferences,
    isInternalAutoRepair: false,
    autoRepairLabel: null,
    autoRepairMeta: null,
  };
}

/**
 * Parse a persisted or live user-turn prompt string for clean Studio UI rendering.
 *
 * Handles:
 * 1. Internal bounded auto-repair prompts (`[veronica:auto-repair ...]`)
 * 2. New unambiguous first-party skill envelopes (`<veronica_skill_envelope>...</veronica_skill_envelope>` + `<veronica_user_request>...</veronica_user_request>`)
 * 3. Server-assembled P0-1 tenant runtime skill envelopes (`<tenant_skill_guidance_{nonce}>` + `<user_request_{nonce}>`)
 * 4. Legacy persisted `[Skill: <name> (<slash>)]` prompts with intake blocks, `outputHint` protocols, custom preferences, attachments, and `User request:` separators
 * 5. Ordinary user messages (returned completely untouched with `isStructuredEnvelope: false`)
 */
export function parseSkillTurnPromptForDisplay(
  rawContent: string,
  options?: ParseSkillTurnPromptOptions,
): ParsedSkillTurnPrompt {
  const normalized = normalizeNewlines(rawContent);
  const plainFallback = (): ParsedSkillTurnPrompt => ({
    isStructuredEnvelope: false,
    format: 'plain',
    skillName: null,
    slashCommand: null,
    intakeTags: [],
    userText: rawContent ?? '',
    attachments: [],
    hasCustomPreferences: false,
    isInternalAutoRepair: false,
    autoRepairLabel: null,
    autoRepairMeta: null,
  });

  if (!normalized.trim()) {
    return plainFallback();
  }

  const first =
    tryParseAutoRepairPrompt(normalized, options) ??
    tryParseVeronicaEnvelope(normalized) ??
    tryParseTenantSkillEnvelope(normalized) ??
    tryParseLegacySkillPrompt(normalized, options);
  if (!first) {
    return plainFallback();
  }

  // Bounded depth-2 unwrap ONLY for legacy `[Skill: ...]` prompts that were accidentally
  // double-wrapped by historical regenerate passes. Explicit `<veronica_user_request>` and
  // `<user_request_{nonce}>` blocks are always treated as literal user prose without re-parsing.
  if (first.format !== 'legacy_skill_header') {
    return first;
  }

  let current = first;
  for (let depth = 1; depth < MAX_LEGACY_UNWRAP_DEPTH; depth += 1) {
    if (!current.userText) break;
    const inner = tryParseLegacySkillPrompt(current.userText, options);
    if (!inner) break;
    current = {
      ...inner,
      skillName: current.skillName ?? inner.skillName,
      slashCommand: current.slashCommand ?? inner.slashCommand,
      intakeTags: current.intakeTags.length > 0 ? current.intakeTags : inner.intakeTags,
      attachments: [...current.attachments, ...inner.attachments],
      hasCustomPreferences: current.hasCustomPreferences || inner.hasCustomPreferences,
    };
  }

  return current;
}

/**
 * Convenience helper returning the concise display text for single-line surfaces
 * (session titles, branch tree previews, approval dialogs, copy/reuse/regenerate actions).
 */
export function extractDisplayUserPrompt(
  rawContent: string,
  options?: ParseSkillTurnPromptOptions,
): string {
  const parsed = parseSkillTurnPromptForDisplay(rawContent, options);
  if (parsed.isInternalAutoRepair) {
    return parsed.autoRepairLabel || parsed.userText;
  }
  return parsed.userText;
}
