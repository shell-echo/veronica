import type { StudioPlugin } from '../registry';
import { wechatArticlePlugin } from '../wechat/plugin';
import { xiaohongshuNotePlugin } from '../xiaohongshu/plugin';
import {
  resolveEnabledOfficialPluginPackIds,
  type OfficialPluginPackId,
} from './selection';

/**
 * Official optional plugin pack registry.
 *
 * Keeps vertical domain plugins strictly outside `corePlugins` while allowing explicit
 * build-time opt-in via `VITE_VERONICA_PLUGIN_PACKS` (legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`
 * supported as fallback; default-off upstream).
 * Runtime visibility and execution remain governed by `capabilityUiPolicy` and RBAC.
 */
export const OFFICIAL_PLUGIN_PACK_CATALOG: Readonly<Record<OfficialPluginPackId, StudioPlugin>> = {
  'wechat-article': wechatArticlePlugin,
  'xiaohongshu-note': xiaohongshuNotePlugin,
};

export function resolveEnabledOfficialPluginPacks(
  rawEnvValue?: string | null,
): StudioPlugin[] {
  const enabledIds = resolveEnabledOfficialPluginPackIds(rawEnvValue);
  return enabledIds.map((id) => OFFICIAL_PLUGIN_PACK_CATALOG[id]);
}
