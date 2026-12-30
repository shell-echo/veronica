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

function scoreKeyword(kw: string, normalizedInput: string): number {
  if (!kw || !normalizedInput.includes(kw)) return 0;
  const cjkCount = (kw.match(CJK_CHAR_RE) ?? []).length;
  const nonCjkCount = Math.max(0, kw.length - cjkCount);
  let score = Math.min(14, Math.round(cjkCount * 3 + nonCjkCount * 1.5));

  // Reward standalone ASCII word matches (e.g. short acronyms) without penalizing CJK phrases
  if (cjkCount === 0 && /^[a-z0-9_-]{2,}$/.test(kw)) {
    const escaped = kw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (new RegExp(`(?:^|[^a-z0-9_])${escaped}(?:$|[^a-z0-9_])`, 'i').test(normalizedInput)) {
      score += 3;
    }
  }
  return Math.max(2, score);
}

/**
 * Deterministically score authorized skills against user input using `slashCommand` and
 * `intentKeywords`. Works across both built-in/plugin skills and runtime tenant skills.
 */
export function evaluateSkillIntentMatches(
  skills: readonly WorkspaceSkill[],
  rawInput: string,
  limit = 3,
): SkillIntentMatch[] {
  const normalized = (rawInput || '').trim().toLowerCase();
  if (normalized.length < 2 || skills.length === 0) return [];

  const matches: SkillIntentMatch[] = [];
  for (const skill of skills) {
    let score = 0;
    const matchedKeywords: string[] = [];

    if (skill.slashCommand && normalized.startsWith(skill.slashCommand.toLowerCase())) {
      score += 100;
      matchedKeywords.push(skill.slashCommand);
    }

    const seenKw = new Set<string>();
    for (const rawKw of skill.intentKeywords ?? []) {
      const kw = (rawKw || '').trim().toLowerCase();
      if (!kw || seenKw.has(kw)) continue;
      seenKw.add(kw);
      const kwScore = scoreKeyword(kw, normalized);
      if (kwScore > 0) {
        score += kwScore;
        matchedKeywords.push(kw);
      }
    }

    if (matchedKeywords.length >= 2) {
      score += (matchedKeywords.length - 1) * 4;
    }

    if (score > 0) {
      matches.push({
        skill,
        score,
        strength: score >= STRONG_MATCH_SCORE_THRESHOLD || matchedKeywords.length >= 2 ? 'strong' : 'moderate',
        matchedKeywords,
      });
    }
  }

  matches.sort(
    (a, b) =>
      b.score - a.score ||
      b.matchedKeywords.length - a.matchedKeywords.length ||
      a.skill.id.localeCompare(b.skill.id),
  );
  return matches.slice(0, Math.max(1, limit));
}

/**
 * Decide whether submitting `rawInput` should auto-bind a strongly matched skill, display an
 * explicit pre-send nudge, use the already-active skill, or proceed directly as plain chat.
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
  if (activeSkill) {
    return { action: 'use_active', skill: activeSkill, match: null };
  }
  const trimmed = (rawInput || '').trim();
  if (!trimmed || trimmed.startsWith('/')) {
    return { action: 'plain_chat', skill: null, match: null };
  }
  if (dismissedForPrompt && dismissedForPrompt === trimmed) {
    return { action: 'plain_chat', skill: null, match: null };
  }

  const matches = evaluateSkillIntentMatches(skills, trimmed, 2);
  const top = matches[0] ?? null;
  if (!top || top.strength !== 'strong') {
    return { action: 'plain_chat', skill: null, match: top };
  }

  if (autoBindEnabled) {
    return { action: 'auto_bind', skill: top.skill, match: top };
  }

  if (nudgeBypassedForPrompt && nudgeBypassedForPrompt === trimmed) {
    return { action: 'plain_chat', skill: null, match: top };
  }

  return { action: 'nudge', skill: top.skill, match: top };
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
  if (!storage || !storageIdentity) return false;
  try {
    return storage.getItem(`${SMART_AUTO_BIND_KEY_PREFIX}${storageIdentity}`) === '1';
  } catch {
    return false;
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
