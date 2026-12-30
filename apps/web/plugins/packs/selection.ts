/**
 * Pure, React-free and DOM-free selection parser for official optional plugin packs.
 *
 * Security & governance invariants:
 * - Official optional plugin packs are DEFAULT-OFF in upstream builds.
 * - Build-time opt-in (`VITE_VERONICA_PLUGIN_PACKS`, with legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`
 *   fallback) controls ONLY whether an official pack is registered into the Studio catalog;
 *   runtime tenant/app authorization remains strictly enforced by `capabilityUiPolicy` and RBAC.
 * - Unknown or malformed pack IDs are rejected fail-closed.
 */

export const OFFICIAL_PLUGIN_PACK_IDS = ['wechat-article', 'xiaohongshu-note'] as const;

export type OfficialPluginPackId = (typeof OFFICIAL_PLUGIN_PACK_IDS)[number];

const OFFICIAL_PACK_ID_SET: ReadonlySet<string> = new Set(OFFICIAL_PLUGIN_PACK_IDS);
const SAFE_PACK_TOKEN_RE = /^[a-z0-9][a-z0-9._-]{0,47}$/;

export interface PluginPackSelectionResult<T extends string = OfficialPluginPackId> {
  enabledPackIds: readonly T[];
  invalidTokens: readonly string[];
}

/**
 * Parse and validate a comma-separated list of official plugin pack IDs.
 * Unknown or malformed tokens are reported explicitly so callers can fail closed.
 */
export function parseOfficialPluginPackSelection<T extends string = OfficialPluginPackId>(
  rawValue: string | undefined | null,
  allowedPackIds: ReadonlySet<T> = OFFICIAL_PACK_ID_SET as ReadonlySet<T>,
): PluginPackSelectionResult<T> {
  if (typeof rawValue !== 'string' || !rawValue.trim()) {
    return { enabledPackIds: [], invalidTokens: [] };
  }
  const enabled: T[] = [];
  const invalid: string[] = [];
  const seen = new Set<string>();

  for (const part of rawValue.split(',')) {
    const token = part.trim().toLowerCase();
    if (!token) continue;
    if (!SAFE_PACK_TOKEN_RE.test(token) || !allowedPackIds.has(token as T)) {
      if (!invalid.includes(token)) invalid.push(token);
      continue;
    }
    if (!seen.has(token)) {
      seen.add(token);
      enabled.push(token as T);
    }
  }

  return { enabledPackIds: enabled, invalidTokens: invalid };
}

function resolveEnvPluginPackSelection(): string | undefined {
  const metaEnv =
    typeof import.meta !== 'undefined'
      ? (import.meta as { env?: Record<string, string | undefined> }).env
      : undefined;
  const procEnv = typeof process !== 'undefined' && process.env ? process.env : undefined;

  // Dual-env compatibility: VITE_VERONICA_PLUGIN_PACKS takes precedence when defined (even empty string)
  if (metaEnv && metaEnv.VITE_VERONICA_PLUGIN_PACKS !== undefined) {
    return metaEnv.VITE_VERONICA_PLUGIN_PACKS;
  }
  if (procEnv && procEnv.VITE_VERONICA_PLUGIN_PACKS !== undefined) {
    return procEnv.VITE_VERONICA_PLUGIN_PACKS;
  }
  if (metaEnv && metaEnv.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS !== undefined) {
    return metaEnv.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS;
  }
  if (procEnv && procEnv.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS !== undefined) {
    return procEnv.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS;
  }
  return undefined;
}

/**
 * Resolve build-time enabled official plugin pack IDs strictly fail-closed on unknown tokens.
 */
export function resolveEnabledOfficialPluginPackIds<T extends string = OfficialPluginPackId>(
  rawEnvValue?: string | null,
  allowedPackIds: ReadonlySet<T> = OFFICIAL_PACK_ID_SET as ReadonlySet<T>,
): readonly T[] {
  const effectiveRaw = rawEnvValue !== undefined ? rawEnvValue : resolveEnvPluginPackSelection();
  const parsed = parseOfficialPluginPackSelection(effectiveRaw, allowedPackIds);
  if (parsed.invalidTokens.length > 0) {
    throw new Error(`studio-plugin-pack-unknown:${parsed.invalidTokens.join(',')}`);
  }
  return parsed.enabledPackIds;
}
