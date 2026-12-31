/**
 * Domain-neutral skill intent scoring, smart auto-bind / explicit nudge resolution,
 * and model-routing protection helpers.
 *
 * Guarantees:
 * - Strong matches against authorized skills' `intentKeywords` surface a prominent one-click
 *   activation bar and support optional smart auto-bind or an explicit pre-send nudge before
 *   falling back to plain chat.
 * - A skill's `routingHint.preferAutoRoute` NEVER silently overrides an explicitly user-selected
 *   live model or degrades a live model onto a lower-priority/stub fallback.
 */

import type { SkillRoutingHint, WorkspaceSkill } from '../../plugins/registry.ts';

export interface SkillIntentMatch {
  skill: WorkspaceSkill;
  score: number;
  strength: 'strong' | 'moderate';
  matchedKeywords: string[];
}

export interface SubmitSkillIntentResolution {
  action: 'use_active' | 'auto_bind' | 'nudge' | 'plain_chat';
  skill: WorkspaceSkill | null;
  match: SkillIntentMatch | null;
}

export interface ModelOfferingSummary {
  model_id: string;
  provider_id?: string | null;
  tier?: string | null;
  model_role?: string | null;
  display_name?: string | null;
}

export interface RouteExplainSummary {
  matched?: boolean;
  resolved_model?: string | null;
  tier?: string | null;
}

export interface ResolveTurnModelInput {
  selectedModel: string;
  autoRouteSentinel: string;
  userExplicitlySelectedModel: boolean;
  skillRoutingHint?: SkillRoutingHint | null;
  allowedModels?: readonly string[];
  offerings?: readonly ModelOfferingSummary[];
  routePreview?: RouteExplainSummary | null;
  fallbackModel?: string;
}

export interface ResolveTurnModelResult {
  model: string;
  source:
    | 'user_explicit'
    | 'selected_live_preserved'
    | 'skill_auto_route'
    | 'grant_default'
    | 'fallback';
  overrodeAutoRouteHint: boolean;
}

const STRONG_MATCH_SCORE_THRESHOLD = 8;
const CJK_CHAR_RE = /[\u3400-\u9fff\uf900-\ufaff]/g;
const STUB_MODEL_RE = /(?:^|[-_:/])(?:stub|mock|echo|fake|dummy|noop)(?:$|[-_:/])/i;
const SMART_AUTO_BIND_KEY_PREFIX = 'veronica_ws_skill_autobind:';

const NEGATION_IMMEDIATE_PHRASE_RE =
  /(?:不要|别用|别写|别按|别走|别做|别改|别转|别|不用|无需|不带|避免|去掉|删掉|删除|移除|去除|不是|而非|千万别|一定别|切忌|\b(?:don't|do not|never|avoid|without|remove|delete|no|not)\b)[^,，。！？!?;；\n的]{0,14}$/i;
const NEGATION_GOVERNING_ACTION_RE =
  /(?:不要|别|不用|无需|避免|千万别|一定别|切忌|\b(?:don't|do not|never|avoid|without|stop)\b)[^,，。！？!?;；\n]{0,14}(?:改成|改为|转成|转为|换成|换为|改写成|改写为|重写成|重写为|变成|变为|做成|写成|生成|写一篇|写个|做一个|做个|创作|\b(?:convert(?:ed)?\s+to|turn(?:ed)?\s+into|rewrite(?:n)?\s+as|switch\s+to|create|write|draft|generate|make)\b)/i;
const CONTRAST_RESET_RE = /(?:而是|反而|但是|但|不过|\bbut\b|\binstead\b)/i;
const DELETION_EDIT_CONTEXT_RE =
  /(?:删掉|删除|去掉|移除|去除|替换掉|删去|\b(?:delete|remove|strip)\b)/i;
const LITERAL_FIELD_EDIT_RE =
  /(?:(?:标题|副标题|主标题|名字|名称|作者|标签|措辞|文案|文字|字样|第一段|第二段|最后一段|这一段|这句话|这个词)\s*(?:改成|改为|换成|换为|写成|写为|替换成|替换为|加上|设为|定为|叫)|(?:改成|改为|替换成|替换为|换成|换为|写成|加上|加入|包含|提到)\s*[“"‘'「『《]?$)/i;
const FIELD_EDIT_PREFIX_RE =
  /(?:标题|副标题|主标题|名字|名称|作者|标签|措辞|文案|文字|字样|第一段|第二段|最后一段|这一段|这句话|这个词)\s*(?:改成|改为|换成|换为|写成|写为|替换成|替换为)/i;
const TARGET_CONVERSION_PREFIX_RE =
  /(?:改成|改为|转成|转为|换成|换为|改写成|改写为|重写成|重写为|变成|变为|而是|生成|新写|再写|创作|来一篇|写(?:一篇|一个|一份|一套|篇|个)|做(?:一篇|一个|一份|一套|篇|个)|\b(?:convert(?:ed)? to|turn(?:ed)? into|rewrite(?:n)? as|switch to|create|write|draft|generate|make)\b)[^,，。！？!?;；\n]{0,16}$/i;
const TOPIC_PREPOSITION_SUFFIX_RE =
  /(?:关于|介绍|讲|聊|分析|拆解|评测|对比|\b(?:about|regarding)\b)\s*$/i;
const TARGETED_CURRENT_DOC_EDIT_RE =
  /(?:\bbaseRevision\s*=|\barticleId\s*=|\bnoteId\s*=|\bdocumentId\s*=|仅使用\s*replace|定点改稿|局部修改)/i;

const ASYMMETRIC_QUOTE_PAIRS: Record<string, string> = {
  '“': '”',
  '‘': '’',
  '「': '」',
  '『': '』',
  '《': '》',
};

interface QuotedRange {
  start: number;
  end: number;
  openChar: string;
}

interface RawKeywordSpan {
  kw: string;
  start: number;
  end: number;
  score: number;
}

interface EvaluatedKeywordSpan extends RawKeywordSpan {
  explicitTarget: boolean;
}

interface DetailedSkillIntentMatch extends SkillIntentMatch {
  hasExplicitTarget: boolean;
}

function computeQuotedRanges(text: string): QuotedRange[] {
  const ranges: QuotedRange[] = [];
  let i = 0;
  while (i < text.length) {
    const ch = text[i];
    const asymClose = ASYMMETRIC_QUOTE_PAIRS[ch];
    if (asymClose) {
      const closeIdx = text.indexOf(asymClose, i + 1);
      const nlIdx = text.indexOf('\n', i + 1);
      if (closeIdx > i + 1 && (nlIdx < 0 || closeIdx < nlIdx)) {
        ranges.push({ start: i + 1, end: closeIdx, openChar: ch });
        i = closeIdx + 1;
        continue;
      }
    } else if (ch === '"') {
      const closeIdx = text.indexOf('"', i + 1);
      const nlIdx = text.indexOf('\n', i + 1);
      if (closeIdx > i + 1 && (nlIdx < 0 || closeIdx < nlIdx)) {
        ranges.push({ start: i + 1, end: closeIdx, openChar: ch });
        i = closeIdx + 1;
        continue;
      }
    } else if (ch === "'") {
      const prev = i > 0 ? text[i - 1] : '';
      // Skip contractions / possessives like don't or user's
      if (!prev || !/[a-z0-9]/i.test(prev)) {
        let search = i + 1;
        const nlIdx = text.indexOf('\n', i + 1);
        const bound = nlIdx >= 0 ? nlIdx : text.length;
        while (search < bound) {
          const closeIdx = text.indexOf("'", search);
          if (closeIdx < 0 || closeIdx >= bound) break;
          const after = closeIdx + 1 < text.length ? text[closeIdx + 1] : '';
          if (!after || !/[a-z0-9]/i.test(after)) {
            if (closeIdx > i + 1) {
              ranges.push({ start: i + 1, end: closeIdx, openChar: ch });
              i = closeIdx + 1;
            }
            break;
          }
          search = closeIdx + 1;
        }
        if (i > search) continue;
      }
    }
    i += 1;
  }
  return ranges;
}

function findRawKeywordSpans(kw: string, normalizedInput: string): RawKeywordSpan[] {
  if (!kw) return [];
  const spans: RawKeywordSpan[] = [];
  let searchFrom = 0;
  const cjkCount = (kw.match(CJK_CHAR_RE) ?? []).length;
  const isAsciiWord = cjkCount === 0 && /^[a-z0-9_-]{2,}$/.test(kw);

  const nonCjkCount = Math.max(0, kw.length - cjkCount);
  let score = Math.min(14, Math.round(cjkCount * 3 + nonCjkCount * 1.5));
  if (isAsciiWord) {
    score += 3;
  }
  score = Math.max(2, score);

  while (searchFrom <= normalizedInput.length - kw.length) {
    const idx = normalizedInput.indexOf(kw, searchFrom);
    if (idx < 0) break;
    searchFrom = idx + 1;

    // Avoid matching ASCII keyword fragments inside larger ASCII identifiers
    if (isAsciiWord) {
      const beforeChar = idx > 0 ? normalizedInput[idx - 1] : '';
      const afterChar = idx + kw.length < normalizedInput.length ? normalizedInput[idx + kw.length] : '';
      if ((beforeChar && /[a-z0-9_]/i.test(beforeChar)) || (afterChar && /[a-z0-9_]/i.test(afterChar))) {
        continue;
      }
    }

    spans.push({ kw, start: idx, end: idx + kw.length, score });
  }
  return spans;
}

function isClausePrefixNegated(clausePrefix: string): boolean {
  const contrastParts = clausePrefix.split(CONTRAST_RESET_RE);
  const activeSegment = (contrastParts[contrastParts.length - 1] ?? '').replace(/[“"‘'「『《\s]+$/, '');
  if (!activeSegment) return false;
  if (NEGATION_IMMEDIATE_PHRASE_RE.test(activeSegment)) return true;
  if (NEGATION_GOVERNING_ACTION_RE.test(activeSegment)) return true;
  return false;
}

function evaluateDeduplicatedSkillSpans(
  skill: WorkspaceSkill,
  normalizedInput: string,
  quotedRanges: readonly QuotedRange[],
): EvaluatedKeywordSpan[] {
  const seenKw = new Set<string>();
  const rawSpans: RawKeywordSpan[] = [];
  for (const rawKw of skill.intentKeywords ?? []) {
    const kw = (rawKw || '').trim().toLowerCase();
    if (!kw || seenKw.has(kw)) continue;
    seenKw.add(kw);
    rawSpans.push(...findRawKeywordSpans(kw, normalizedInput));
  }

  // Deduplicate overlapping spans BEFORE evaluating negation, quotes, or target intent so a
  // shorter substring entry can never bypass suppression applied to its enclosing longer phrase.
  rawSpans.sort((a, b) => (b.end - b.start) - (a.end - a.start) || b.score - a.score || a.start - b.start);
  const nonOverlapping: RawKeywordSpan[] = [];
  for (const span of rawSpans) {
    if (nonOverlapping.some((a) => span.start < a.end && span.end > a.start)) {
      continue;
    }
    nonOverlapping.push(span);
  }

  const evaluated: EvaluatedKeywordSpan[] = [];
  for (const span of nonOverlapping) {
    // Extract current clause prefix before this occurrence (bounded by punctuation)
    const rawPrefix = normalizedInput.slice(Math.max(0, span.start - 40), span.start);
    const clauseParts = rawPrefix.split(/[,，。！？!?;；\n]/);
    const clausePrefix = clauseParts[clauseParts.length - 1] ?? '';

    const enclosingQuote = quotedRanges.find((q) => span.start >= q.start && span.end <= q.end) ?? null;
    if (enclosingQuote) {
      // Quoted book titles, deletions, or literal copy/title edits never represent a skill intent
      if (
        enclosingQuote.openChar === '《' ||
        DELETION_EDIT_CONTEXT_RE.test(clausePrefix) ||
        LITERAL_FIELD_EDIT_RE.test(clausePrefix)
      ) {
        continue;
      }
    }

    if (isClausePrefixNegated(clausePrefix)) {
      continue;
    }

    const explicitTarget =
      enclosingQuote === null &&
      !FIELD_EDIT_PREFIX_RE.test(clausePrefix) &&
      !TOPIC_PREPOSITION_SUFFIX_RE.test(clausePrefix) &&
      TARGET_CONVERSION_PREFIX_RE.test(clausePrefix);

    evaluated.push({ ...span, explicitTarget });
  }
  return evaluated;
}

function evaluateSkillIntentMatchesDetailed(
  skills: readonly WorkspaceSkill[],
  rawInput: string,
  limit = 3,
): DetailedSkillIntentMatch[] {
  const normalized = (rawInput || '').trim().toLowerCase();
  if (normalized.length < 2 || skills.length === 0) return [];

  const quotedRanges = computeQuotedRanges(normalized);
  const matches: DetailedSkillIntentMatch[] = [];
  for (const skill of skills) {
    let score = 0;
    const matchedKeywords: string[] = [];
    let hasExplicitTarget = false;

    if (skill.slashCommand && normalized.startsWith(skill.slashCommand.toLowerCase())) {
      score += 100;
      matchedKeywords.push(skill.slashCommand);
      hasExplicitTarget = true;
    }

    const acceptedSpans = evaluateDeduplicatedSkillSpans(skill, normalized, quotedRanges);
    for (const span of acceptedSpans) {
      score += span.score;
      matchedKeywords.push(span.kw);
      if (span.explicitTarget) {
        hasExplicitTarget = true;
      }
    }

    if (acceptedSpans.length >= 2) {
      score += (acceptedSpans.length - 1) * 4;
    }

    if (score > 0) {
      matches.push({
        skill,
        score,
        strength: score >= STRONG_MATCH_SCORE_THRESHOLD || matchedKeywords.length >= 2 ? 'strong' : 'moderate',
        matchedKeywords,
        hasExplicitTarget,
      });
    }
  }

  matches.sort(
    (a, b) =>
      Number(b.hasExplicitTarget) - Number(a.hasExplicitTarget) ||
      b.score - a.score ||
      b.matchedKeywords.length - a.matchedKeywords.length ||
      a.skill.id.localeCompare(b.skill.id),
  );
  return matches.slice(0, Math.max(1, limit));
}

/**
 * Deterministically score authorized skills against user input using `slashCommand` and
 * `intentKeywords`. Deduplicates overlapping substring keyword matches before evaluating
 * negation, quotation, and explicit target context so ordinary edits never trigger false switches.
 */
export function evaluateSkillIntentMatches(
  skills: readonly WorkspaceSkill[],
  rawInput: string,
  limit = 3,
): SkillIntentMatch[] {
  return evaluateSkillIntentMatchesDetailed(skills, rawInput, limit).map(
    ({ hasExplicitTarget: _t, ...rest }) => rest,
  );
}

/**
 * Decide whether submitting `rawInput` should auto-bind a strongly matched skill (including
 * seamlessly switching away from a previously active skill ONLY when the user expresses explicit
 * conversion/creation intent targeting a different skill), display an explicit pre-send nudge,
 * use the already-active skill, or proceed directly as plain chat.
 */
export function resolveSubmitSkillIntent(params: {
  activeSkill: WorkspaceSkill | null;
  skills: readonly WorkspaceSkill[];
  rawInput: string;
  autoBindEnabled: boolean;
  dismissedForPrompt?: string | null;
  nudgeBypassedForPrompt?: string | null;
}): SubmitSkillIntentResolution {
  const { activeSkill, skills, rawInput, autoBindEnabled, dismissedForPrompt, nudgeBypassedForPrompt } = params;
  const trimmed = (rawInput || '').trim();
  if (!trimmed || trimmed.startsWith('/')) {
    return activeSkill
      ? { action: 'use_active', skill: activeSkill, match: null }
      : { action: 'plain_chat', skill: null, match: null };
  }

  if (dismissedForPrompt && dismissedForPrompt === trimmed) {
    return activeSkill
      ? { action: 'use_active', skill: activeSkill, match: null }
      : { action: 'plain_chat', skill: null, match: null };
  }

  const detailedMatches = evaluateSkillIntentMatchesDetailed(skills, trimmed, Math.max(3, skills.length));
  const top = detailedMatches[0] ?? null;
  const second = detailedMatches[1] ?? null;
  const stripInternal = (m: DetailedSkillIntentMatch | null): SkillIntentMatch | null =>
    m ? { skill: m.skill, score: m.score, strength: m.strength, matchedKeywords: m.matchedKeywords } : null;

  if (activeSkill) {
    // Protect targeted edits / revision patches on the active artifact from accidental switches
    if (TARGETED_CURRENT_DOC_EDIT_RE.test(trimmed)) {
      return { action: 'use_active', skill: activeSkill, match: null };
    }
    if (autoBindEnabled && top && top.strength === 'strong' && top.skill.id !== activeSkill.id) {
      const activeEntry = detailedMatches.find((m) => m.skill.id === activeSkill.id) ?? null;
      const topExplicit = top.hasExplicitTarget;
      const activeExplicit = Boolean(activeEntry?.hasExplicitTarget);
      const secondExplicit = Boolean(
        second && second.skill.id !== activeSkill.id && second.hasExplicitTarget,
      );
      // Require explicit creation/conversion target intent on the new skill (e.g. `改成...`, `写一篇...`)
      // and ensure neither the active skill nor another rival skill is also explicitly targeted.
      if (topExplicit && !activeExplicit && !secondExplicit) {
        return { action: 'auto_bind', skill: top.skill, match: stripInternal(top) };
      }
    }
    return { action: 'use_active', skill: activeSkill, match: null };
  }

  if (!top || top.strength !== 'strong') {
    return { action: 'plain_chat', skill: null, match: stripInternal(top) };
  }

  if (autoBindEnabled) {
    const isAmbiguousTie =
      second !== null &&
      second.strength === 'strong' &&
      second.score === top.score &&
      top.hasExplicitTarget === second.hasExplicitTarget;
    if (!isAmbiguousTie) {
      return { action: 'auto_bind', skill: top.skill, match: stripInternal(top) };
    }
  }

  if (nudgeBypassedForPrompt && nudgeBypassedForPrompt === trimmed) {
    return { action: 'plain_chat', skill: null, match: stripInternal(top) };
  }

  return { action: 'nudge', skill: top.skill, match: stripInternal(top) };
}

/**
 * Identify local stub / echo / mock fallback models so live models are never silently downgraded.
 */
export function isStubOrFallbackModel(
  modelId: string | null | undefined,
  offerings?: readonly ModelOfferingSummary[],
): boolean {
  const clean = (modelId || '').trim();
  if (!clean) return true;
  if (STUB_MODEL_RE.test(clean)) return true;
  const off = offerings?.find((o) => o.model_id === clean);
  if (!off) return false;
  if (off.provider_id && STUB_MODEL_RE.test(off.provider_id)) return true;
  if (off.tier && STUB_MODEL_RE.test(off.tier)) return true;
  if (off.display_name && STUB_MODEL_RE.test(off.display_name)) return true;
  return false;
}

export function isAutoRoutePreviewDegraded(
  routePreview: RouteExplainSummary | null | undefined,
  offerings?: readonly ModelOfferingSummary[],
): boolean {
  if (!routePreview) return false;
  if (routePreview.matched === false) return true;
  if (routePreview.resolved_model && isStubOrFallbackModel(routePreview.resolved_model, offerings)) {
    return true;
  }
  return false;
}

/**
 * Guard skill activation so `routingHint.preferAutoRoute` does NOT overwrite an explicitly
 * user-selected live model (or any active non-stub live model when auto-route is degraded).
 */
export function shouldApplySkillAutoRouteOnActivate(params: {
  selectedModel: string;
  autoRouteSentinel: string;
  userExplicitlySelectedModel: boolean;
  skillRoutingHint?: SkillRoutingHint | null;
  offerings?: readonly ModelOfferingSummary[];
  routePreview?: RouteExplainSummary | null;
}): boolean {
  if (!params.skillRoutingHint?.preferAutoRoute) return false;
  if (params.userExplicitlySelectedModel) return false;
  if (isAutoRoutePreviewDegraded(params.routePreview, params.offerings)) return false;

  const current = (params.selectedModel || '').trim();
  if (!current || current === params.autoRouteSentinel) return true;
  // Never replace an already-active live (non-stub) model silently on skill activation
  return isStubOrFallbackModel(current, params.offerings);
}

/**
 * Resolve the effective model for a turn dispatch while protecting explicitly user-selected
 * live models from being overridden by `skill.routingHint.preferAutoRoute`.
 */
export function resolveEffectiveTurnModel(input: ResolveTurnModelInput): ResolveTurnModelResult {
  const {
    selectedModel,
    autoRouteSentinel,
    userExplicitlySelectedModel,
    skillRoutingHint,
    allowedModels = [],
    offerings,
    routePreview,
    fallbackModel = 'gpt-4o-mini',
  } = input;

  const current = (selectedModel || '').trim();
  const wantsAutoRoute = Boolean(skillRoutingHint?.preferAutoRoute);
  const autoDegraded = isAutoRoutePreviewDegraded(routePreview, offerings);

  if (current === autoRouteSentinel) {
    // If user explicitly chose Auto-Route, respect it; if auto-route is known degraded and a live
    // allowed model exists while NOT explicitly chosen, prefer the live model.
    if (!userExplicitlySelectedModel && autoDegraded) {
      const liveAllowed = allowedModels.find((m) => !isStubOrFallbackModel(m, offerings));
      if (liveAllowed) {
        return { model: liveAllowed, source: 'selected_live_preserved', overrodeAutoRouteHint: true };
      }
    }
    return { model: autoRouteSentinel, source: userExplicitlySelectedModel ? 'user_explicit' : 'skill_auto_route', overrodeAutoRouteHint: false };
  }

  if (current) {
    if (userExplicitlySelectedModel) {
      return {
        model: current,
        source: 'user_explicit',
        overrodeAutoRouteHint: wantsAutoRoute,
      };
    }
    const currentIsStub = isStubOrFallbackModel(current, offerings);
    if (!currentIsStub) {
      return {
        model: current,
        source: 'selected_live_preserved',
        overrodeAutoRouteHint: wantsAutoRoute,
      };
    }
    if (wantsAutoRoute && !autoDegraded) {
      return {
        model: autoRouteSentinel,
        source: 'skill_auto_route',
        overrodeAutoRouteHint: false,
      };
    }
    return {
      model: current,
      source: 'grant_default',
      overrodeAutoRouteHint: false,
    };
  }

  if (wantsAutoRoute && !autoDegraded) {
    return {
      model: autoRouteSentinel,
      source: 'skill_auto_route',
      overrodeAutoRouteHint: false,
    };
  }

  const firstLive = allowedModels.find((m) => !isStubOrFallbackModel(m, offerings));
  if (firstLive) {
    return { model: firstLive, source: 'grant_default', overrodeAutoRouteHint: wantsAutoRoute };
  }
  if (allowedModels[0]) {
    return { model: allowedModels[0], source: 'grant_default', overrodeAutoRouteHint: wantsAutoRoute };
  }
  return { model: fallbackModel, source: 'fallback', overrodeAutoRouteHint: false };
}

export interface KeyValueStorageLike {
  getItem: (key: string) => string | null;
  setItem: (key: string, value: string) => void;
}

function resolveDefaultStorage(): KeyValueStorageLike | null {
  try {
    const candidate = (globalThis as { localStorage?: KeyValueStorageLike }).localStorage;
    if (candidate && typeof candidate.getItem === 'function' && typeof candidate.setItem === 'function') {
      return candidate;
    }
  } catch {
    // ignore restricted storage environments
  }
  return null;
}

export function loadSmartAutoBindPref(
  storageIdentity: string,
  storage: KeyValueStorageLike | null = resolveDefaultStorage(),
): boolean {
  // Default to seamless intent-driven skill auto-binding (opt-out via explicit `'0'`),
  // so users can trigger authorized skills directly from natural language without extra clicks.
  if (!storage || !storageIdentity) return true;
  try {
    const raw = storage.getItem(`${SMART_AUTO_BIND_KEY_PREFIX}${storageIdentity}`);
    if (raw === null) return true;
    return raw !== '0';
  } catch {
    return true;
  }
}

export function saveSmartAutoBindPref(
  storageIdentity: string,
  enabled: boolean,
  storage: KeyValueStorageLike | null = resolveDefaultStorage(),
): void {
  if (!storage || !storageIdentity) return;
  try {
    storage.setItem(`${SMART_AUTO_BIND_KEY_PREFIX}${storageIdentity}`, enabled ? '1' : '0');
  } catch {
    // ignore storage quota/privacy restrictions
  }
}
