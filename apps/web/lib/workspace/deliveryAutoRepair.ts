/**
 * Domain-neutral Bounded Post-Generation Delivery Quality Gate & Auto-Repair Primitive (CAP-04).
 *
 * Pure TypeScript with zero React, zero DOM, and zero vertical domain dependencies.
 * Allows structured-stream plugins to register deterministic post-generation delivery evaluators
 * (`evaluateDelivery`) and provides a strict, bounded auto-repair decision gate + run tracker
 * so fixable validation/commit defects are healed automatically before handing artifacts to users
 * without ever weakening `CAP-04` fail-closed reducer integrity.
 */

import type { LiveArtifactSnapshot } from './liveArtifacts.ts';

export const DEFAULT_MAX_AUTO_REPAIRS = 2;
export const MAX_ALLOWED_AUTO_REPAIRS = 3;
export const AUTO_REPAIR_ENVELOPE_PREFIX = '[veronica:auto-repair';

export type StructuredDeliveryLocale = 'zh-CN' | 'en';

export type StructuredDeliveryStatus = 'ready' | 'repairable' | 'unrepairable';

export interface StructuredDeliveryEvaluation {
  status: StructuredDeliveryStatus;
  /** Optional normalized structured stream language identifier. */
  language?: string;
  /** Machine-readable defect code (e.g. `block_count_mismatch`, `invalid_draft`, `compliance_violation`). */
  reasonCode?: string;
  /** Concise localized summary suitable for calm status UI or compact repair badges. */
  summary?: string;
  /** Actionable repair prompt dispatched to the model when `status === 'repairable'`. */
  repairPrompt?: string;
  /**
   * Deterministic fingerprint of the defect state used to prevent futile retries when a repair
   * attempt reproduces the exact same defect with zero progress.
   */
  diagnosticFingerprint?: string;
}

export type StructuredDeliveryEvaluator = (
  snapshots: readonly LiveArtifactSnapshot[],
  locale: StructuredDeliveryLocale,
) => StructuredDeliveryEvaluation | null;

export interface DeliveryEvaluatorPluginLike {
  id: string;
  structuredStreamLanguages?: readonly string[];
  evaluateDelivery?: StructuredDeliveryEvaluator;
}

export interface EvaluatedStructuredDelivery {
  pluginId: string;
  language: string;
  evaluation: StructuredDeliveryEvaluation;
}

export type AutoRepairDecisionReason =
  | 'eligible'
  | 'disabled'
  | 'cancelled'
  | 'errored'
  | 'needs_continuation'
  | 'turn_not_clean'
  | 'no_evaluation'
  | 'already_ready'
  | 'unrepairable'
  | 'missing_repair_prompt'
  | 'cap_reached'
  | 'repeated_diagnostic';

export interface AutoRepairDecisionInput {
  /** Whether automatic post-generation repair is enabled (defaults to `true`). */
  enabled?: boolean;
  /** True only when the preceding turn completed cleanly (not aborted, errored, or paused for clarification). */
  turnCompletedCleanly: boolean;
  /** True when the turn was truncated and defers to seamless auto-continuation first. */
  needsContinuation?: boolean;
  /** True when the user explicitly cancelled or aborted the run. */
  cancelled: boolean;
  /** True when the turn ended in a transport or execution error. */
  errored: boolean;
  /** Result produced by a registered `StructuredDeliveryEvaluator`. */
  evaluation: StructuredDeliveryEvaluation | null | undefined;
  /** Number of auto-repair attempts already dispatched in the current turn chain. */
  attemptsUsed: number;
  /** Configurable attempt ceiling (defaults to 2, hard-clamped to `[0, 3]`). */
  maxAttempts?: number;
  /** Diagnostic fingerprint from the immediately preceding repair attempt, if any. */
  previousDiagnosticFingerprint?: string | null;
}

export interface AutoRepairDecision {
  shouldRepair: boolean;
  nextAttempt: number;
  maxAttempts: number;
  reason: AutoRepairDecisionReason;
  diagnosticFingerprint: string | null;
  repairPrompt: string | null;
}

export interface AutoRepairRunState {
  sessionId: string;
  runId: string;
  attemptsUsed: number;
  maxAttempts: number;
  lastDiagnosticFingerprint: string | null;
  lastReasonCode: string | null;
  lastSummary: string | null;
  inFlight: boolean;
}

export interface ParsedAutoRepairTurnPrompt {
  isAutoRepair: true;
  attempt: number | null;
  maxAttempts: number | null;
  reasonCode: string | null;
  language: string | null;
  label: string;
  body: string;
}

const SAFE_ATTR_SLUG_RE = /^[a-z0-9][a-z0-9._+-]{0,63}$/i;

export function clampAutoRepairMaxAttempts(maxAttempts?: number): number {
  const raw =
    typeof maxAttempts === 'number' && Number.isFinite(maxAttempts)
      ? Math.floor(maxAttempts)
      : DEFAULT_MAX_AUTO_REPAIRS;
  return Math.max(0, Math.min(MAX_ALLOWED_AUTO_REPAIRS, raw));
}

/**
 * Resolve a deterministic diagnostic fingerprint from an evaluation so duplicate-error protection
 * works even when a plugin evaluator omits an explicit `diagnosticFingerprint`.
 */
export function resolveEvaluationDiagnosticFingerprint(
  evaluation: StructuredDeliveryEvaluation | null | undefined,
): string | null {
  if (!evaluation) return null;
  const explicit = evaluation.diagnosticFingerprint?.trim();
  if (explicit) return explicit;
  const lang = (evaluation.language ?? '').trim().toLowerCase();
  const code = (evaluation.reasonCode ?? '').trim();
  const summary = (evaluation.summary ?? '').trim();
  if (!lang && !code && !summary) return null;
  return [lang || 'structured', code || evaluation.status, summary].filter(Boolean).join('::');
}

/**
 * Pure bounded decision policy controlling whether a settled turn should automatically dispatch
 * a follow-up repair pass.
 *
 * Invariants:
 *  - Never triggers on aborted, errored, unclear/paused, or truncated (needs-continuation) turns.
 *  - Strictly bounded by `maxAttempts` (default 2, hard ceiling 3).
 *  - Stops immediately when `diagnosticFingerprint` repeats identically from the previous attempt.
 */
export function shouldAutoRepairDelivery(input: AutoRepairDecisionInput): AutoRepairDecision {
  const maxAttempts = clampAutoRepairMaxAttempts(input.maxAttempts);
  const used =
    typeof input.attemptsUsed === 'number' && Number.isFinite(input.attemptsUsed)
      ? Math.max(0, Math.floor(input.attemptsUsed))
      : 0;

  const deny = (
    reason: AutoRepairDecisionReason,
    diagnosticFingerprint: string | null = null,
  ): AutoRepairDecision => ({
    shouldRepair: false,
    nextAttempt: used,
    maxAttempts,
    reason,
    diagnosticFingerprint,
    repairPrompt: null,
  });

  if (input.enabled === false) return deny('disabled');
  if (input.cancelled) return deny('cancelled');
  if (input.errored) return deny('errored');
  if (input.needsContinuation === true) return deny('needs_continuation');
  if (!input.turnCompletedCleanly) return deny('turn_not_clean');
  if (!input.evaluation) return deny('no_evaluation');

  const fingerprint = resolveEvaluationDiagnosticFingerprint(input.evaluation);
  if (input.evaluation.status === 'ready') return deny('already_ready', fingerprint);
  if (input.evaluation.status !== 'repairable') return deny('unrepairable', fingerprint);

  const trimmedPrompt = input.evaluation.repairPrompt?.trim() ?? '';
  if (!trimmedPrompt) return deny('missing_repair_prompt', fingerprint);
  if (used >= maxAttempts) return deny('cap_reached', fingerprint);

  const prevFp = input.previousDiagnosticFingerprint?.trim() ?? '';
  if (fingerprint && prevFp && fingerprint === prevFp) {
    return deny('repeated_diagnostic', fingerprint);
  }

  return {
    shouldRepair: true,
    nextAttempt: used + 1,
    maxAttempts,
    reason: 'eligible',
    diagnosticFingerprint: fingerprint,
    repairPrompt: trimmedPrompt,
  };
}

export function createAutoRepairRunState(
  sessionId: string,
  runId: string,
  maxAttempts = DEFAULT_MAX_AUTO_REPAIRS,
): AutoRepairRunState {
  return {
    sessionId,
    runId,
    attemptsUsed: 0,
    maxAttempts: clampAutoRepairMaxAttempts(maxAttempts),
    lastDiagnosticFingerprint: null,
    lastReasonCode: null,
    lastSummary: null,
    inFlight: false,
  };
}

export function recordAutoRepairAttempt(
  state: AutoRepairRunState,
  decision: Pick<AutoRepairDecision, 'nextAttempt' | 'maxAttempts' | 'diagnosticFingerprint'>,
  evaluation?: Pick<StructuredDeliveryEvaluation, 'reasonCode' | 'summary'> | null,
): AutoRepairRunState {
  return {
    ...state,
    attemptsUsed: Math.max(state.attemptsUsed, decision.nextAttempt),
    maxAttempts: clampAutoRepairMaxAttempts(decision.maxAttempts),
    lastDiagnosticFingerprint: decision.diagnosticFingerprint ?? state.lastDiagnosticFingerprint,
    lastReasonCode: evaluation?.reasonCode?.trim() || state.lastReasonCode,
    lastSummary: evaluation?.summary?.trim() || state.lastSummary,
    inFlight: true,
  };
}

export function finishAutoRepairRun(state: AutoRepairRunState): AutoRepairRunState {
  if (!state.inFlight) return state;
  return { ...state, inFlight: false };
}

/**
 * Look up the registered `evaluateDelivery` hook for a structured stream language,
 * fail-closed against `authorizedLanguages` when provided.
 */
export function resolveStructuredDeliveryEvaluator(
  plugins: readonly DeliveryEvaluatorPluginLike[],
  language: string,
  authorizedLanguages?: ReadonlySet<string>,
): { pluginId: string; language: string; evaluateDelivery: StructuredDeliveryEvaluator } | null {
  const normalizedLang = (language || '').trim().toLowerCase();
  if (!normalizedLang) return null;
  if (authorizedLanguages && !authorizedLanguages.has(normalizedLang)) {
    return null;
  }
  for (const plugin of plugins) {
    if (typeof plugin.evaluateDelivery !== 'function') continue;
    const langs = plugin.structuredStreamLanguages ?? [];
    if (langs.some((l) => (l || '').trim().toLowerCase() === normalizedLang)) {
      return {
        pluginId: plugin.id,
        language: normalizedLang,
        evaluateDelivery: plugin.evaluateDelivery,
      };
    }
  }
  return null;
}

/**
 * Evaluate structured delivery artifacts produced in a session branch using registered
 * plugin evaluators (fail-closed on `authorizedLanguages` and resilient to evaluator errors).
 *
 * When `params.languages` is supplied, only those languages (typically the ones emitted by the
 * just-settled turn) are evaluated, while still passing the full ordered branch snapshots for
 * that language so multi-turn incremental revisions reduce accurately.
 */
export function evaluateStructuredDeliveries(params: {
  plugins: readonly DeliveryEvaluatorPluginLike[];
  snapshots: readonly LiveArtifactSnapshot[];
  locale: StructuredDeliveryLocale;
  authorizedLanguages?: ReadonlySet<string>;
  languages?: readonly string[];
}): EvaluatedStructuredDelivery | null {
  const { plugins, snapshots, locale, authorizedLanguages, languages } = params;
  if (snapshots.length === 0 || plugins.length === 0) return null;

  let candidateLanguages: string[];
  if (languages !== undefined) {
    candidateLanguages = Array.from(
      new Set(languages.map((l) => (l || '').trim().toLowerCase()).filter(Boolean)),
    );
  } else {
    const seen = new Set<string>();
    candidateLanguages = [];
    for (let i = snapshots.length - 1; i >= 0; i -= 1) {
      const lang = (snapshots[i].language || '').trim().toLowerCase();
      if (!lang || seen.has(lang)) continue;
      seen.add(lang);
      candidateLanguages.push(lang);
    }
  }

  if (candidateLanguages.length === 0) return null;

  let firstUnrepairable: EvaluatedStructuredDelivery | null = null;
  let firstReady: EvaluatedStructuredDelivery | null = null;

  for (const lang of candidateLanguages) {
    const resolved = resolveStructuredDeliveryEvaluator(plugins, lang, authorizedLanguages);
    if (!resolved) continue;
    const langSnapshots = snapshots.filter((s) => (s.language || '').trim().toLowerCase() === lang);
    if (langSnapshots.length === 0) continue;

    let evaluation: StructuredDeliveryEvaluation | null = null;
    try {
      evaluation = resolved.evaluateDelivery(langSnapshots, locale);
    } catch {
      evaluation = {
        status: 'unrepairable',
        language: lang,
        reasonCode: 'evaluator_error',
        summary:
          locale === 'zh-CN'
            ? '交付校验器执行异常，已停止自动修复。'
            : 'Delivery evaluator threw an unexpected error; auto-repair skipped.',
      };
    }
    if (!evaluation) continue;
    const normalizedEvaluation: StructuredDeliveryEvaluation = {
      ...evaluation,
      language: evaluation.language || lang,
    };
    const wrapped: EvaluatedStructuredDelivery = {
      pluginId: resolved.pluginId,
      language: lang,
      evaluation: normalizedEvaluation,
    };
    if (normalizedEvaluation.status === 'repairable') {
      return wrapped;
    }
    if (normalizedEvaluation.status === 'unrepairable' && !firstUnrepairable) {
      firstUnrepairable = wrapped;
    } else if (normalizedEvaluation.status === 'ready' && !firstReady) {
      firstReady = wrapped;
    }
  }

  return firstUnrepairable ?? firstReady;
}

function sanitizeEnvelopeSlug(raw: string | undefined): string | null {
  if (!raw) return null;
  const trimmed = raw.trim().toLowerCase();
  return SAFE_ATTR_SLUG_RE.test(trimmed) ? trimmed : null;
}

function sanitizeEnvelopeLabel(raw: string | undefined): string {
  if (!raw) return '';
  return raw
    .replace(/[\r\n"\]]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 80);
}

/**
 * Wrap an actionable repair prompt in a compact, unambiguous internal metadata header so the
 * chat UI renders a subtle neutral status pill (e.g. "自动校准交付") instead of exposing a raw
 * JSONL replay payload as a user chat bubble.
 */
export function formatAutoRepairTurnPrompt(params: {
  repairPrompt: string;
  locale: StructuredDeliveryLocale;
  attempt?: number;
  maxAttempts?: number;
  reasonCode?: string;
  language?: string;
  label?: string;
}): string {
  const body = params.repairPrompt.trim();
  const attrs: string[] = [];
  if (
    typeof params.attempt === 'number' &&
    typeof params.maxAttempts === 'number' &&
    Number.isFinite(params.attempt) &&
    Number.isFinite(params.maxAttempts) &&
    params.attempt >= 1 &&
    params.maxAttempts >= 1
  ) {
    attrs.push(`attempt=${Math.floor(params.attempt)}/${Math.floor(params.maxAttempts)}`);
  }
  const safeReason = sanitizeEnvelopeSlug(params.reasonCode);
  if (safeReason) {
    attrs.push(`reason=${safeReason}`);
  }
  const safeLang = sanitizeEnvelopeSlug(params.language);
  if (safeLang) {
    attrs.push(`lang=${safeLang}`);
  }
  const defaultLabel = params.locale === 'zh-CN' ? '自动校准交付' : 'Auto-repair delivery';
  const safeLabel = sanitizeEnvelopeLabel(params.label) || defaultLabel;
  attrs.push(`label="${safeLabel}"`);
  return `${AUTO_REPAIR_ENVELOPE_PREFIX} ${attrs.join(' ')}]\n\n${body}`;
}

/**
 * Parse an internal auto-repair turn envelope formatted by `formatAutoRepairTurnPrompt`.
 * Returns `null` for ordinary user messages to avoid false-positive stripping.
 */
export function parseAutoRepairTurnPrompt(rawContent: string): ParsedAutoRepairTurnPrompt | null {
  if (!rawContent) return null;
  const trimmedStart = rawContent.trimStart();
  if (!trimmedStart.startsWith(`${AUTO_REPAIR_ENVELOPE_PREFIX} `)) {
    return null;
  }
  const nlIdx = trimmedStart.indexOf('\n');
  const firstLine = (nlIdx === -1 ? trimmedStart : trimmedStart.slice(0, nlIdx)).trimEnd();
  if (!firstLine.endsWith(']')) {
    return null;
  }
  const body = nlIdx === -1 ? '' : trimmedStart.slice(nlIdx + 1).trim();
  if (!body) {
    return null;
  }

  const attrStr = firstLine.slice(AUTO_REPAIR_ENVELOPE_PREFIX.length + 1, -1).trim();
  if (!attrStr) {
    return null;
  }

  let attempt: number | null = null;
  let maxAttempts: number | null = null;
  let reasonCode: string | null = null;
  let language: string | null = null;
  let label = '';
  let recognizedCount = 0;

  // Deterministic linear scan over key=value and key="..." pairs
  let idx = 0;
  const len = attrStr.length;
  while (idx < len) {
    while (idx < len && attrStr[idx] === ' ') idx += 1;
    if (idx >= len) break;
    const eqIdx = attrStr.indexOf('=', idx);
    if (eqIdx === -1) break;
    const key = attrStr.slice(idx, eqIdx).trim();
    idx = eqIdx + 1;
    let value = '';
    if (idx < len && attrStr[idx] === '"') {
      const closeQuote = attrStr.indexOf('"', idx + 1);
      if (closeQuote === -1) break;
      value = attrStr.slice(idx + 1, closeQuote);
      idx = closeQuote + 1;
    } else {
      let end = idx;
      while (end < len && attrStr[end] !== ' ') end += 1;
      value = attrStr.slice(idx, end);
      idx = end;
    }

    if (key === 'attempt') {
      const m = /^(\d+)\/(\d+)$/.exec(value);
      if (m) {
        const a = Number(m[1]);
        const b = Number(m[2]);
        if (a >= 1 && b >= 1) {
          attempt = a;
          maxAttempts = b;
          recognizedCount += 1;
        }
      }
    } else if (key === 'reason' && SAFE_ATTR_SLUG_RE.test(value)) {
      reasonCode = value.toLowerCase();
      recognizedCount += 1;
    } else if (key === 'lang' && SAFE_ATTR_SLUG_RE.test(value)) {
      language = value.toLowerCase();
      recognizedCount += 1;
    } else if (key === 'label' && value.trim()) {
      label = value.trim();
      recognizedCount += 1;
    }
  }

  if (recognizedCount === 0) {
    return null;
  }

  return {
    isAutoRepair: true,
    attempt,
    maxAttempts,
    reasonCode,
    language,
    label: label || 'Auto-repair delivery',
    body,
  };
}

export function isAutoRepairTurnPrompt(rawContent: string): boolean {
  return parseAutoRepairTurnPrompt(rawContent) !== null;
}
