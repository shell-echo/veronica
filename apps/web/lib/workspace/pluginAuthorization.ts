/**
 * Centralized fail-closed authorization resolver for Workspace skills, panels,
 * artifact renderers, tool result renderers, and structured stream languages.
 *
 * Guarantees a single source of truth across WorkspaceClient, MarkdownMessage,
 * ArtifactsPanel, and InspectorPanelHost:
 *  - While policy is `loading` or `error` (or `uiPolicy === null`), ALL plugin/skill
 *    capabilities resolve empty (fail-closed).
 *  - When `uiPolicy.enforced === false`, registered plugins/skills are visible subject
 *    to panel RBAC permission checks.
 *  - When `uiPolicy.enforced === true`, skills require `allowed_ui_skills` AND
 *    (if the skill belongs to a plugin that declares structured stream languages or
 *    interactive panels) the owning plugin MUST ALSO be allowed in `allowed_ui_extensions`
 *    so a skill cannot activate an unauthorized plugin workflow.
 *  - Panels require BOTH RBAC permission AND owning plugin membership in `allowed_ui_extensions`.
 */

import type {
  ArtifactRenderer,
  StudioConfig,
  ToolResultRenderer,
  WorkspaceInspectorPanel,
  WorkspaceSkill,
} from '../../plugins/registry.ts';
import type { CapabilityUiPolicy } from './inspectorPanels.ts';

export interface AuthorizedStudioCapabilities {
  ready: boolean;
  enforced: boolean;
  skills: readonly WorkspaceSkill[];
  workspacePanels: readonly WorkspaceInspectorPanel[];
  artifactRenderers: readonly ArtifactRenderer[];
  toolResultRenderers: Readonly<Record<string, ToolResultRenderer>>;
  structuredStreamLanguages: readonly string[];
  structuredStreamLanguageSet: ReadonlySet<string>;
  rendererConfig: StudioConfig;
}

/**
 * Strict structural guard for `CapabilityUiPolicy` so missing/corrupted payloads
 * (for example `{}` or non-boolean `enforced`) NEVER fail open as unenforced.
 */
export function isValidCapabilityUiPolicy(policy: unknown): policy is CapabilityUiPolicy {
  if (!policy || typeof policy !== 'object' || Array.isArray(policy)) return false;
  const rec = policy as Record<string, unknown>;
  if (typeof rec.enforced !== 'boolean') return false;
  if (!Array.isArray(rec.allowed_ui_skills) || !rec.allowed_ui_skills.every((s) => typeof s === 'string')) {
    return false;
  }
  if (
    !Array.isArray(rec.allowed_ui_extensions) ||
    !rec.allowed_ui_extensions.every((s) => typeof s === 'string')
  ) {
    return false;
  }
  return true;
}

export function resolveAuthorizedStudioCapabilities(params: {
  config: StudioConfig;
  policyStatus: 'loading' | 'ready' | 'error';
  uiPolicy: CapabilityUiPolicy | null;
  rbacEnabled: boolean;
  tenantPermissions: ReadonlySet<string>;
  platformPermissions: ReadonlySet<string>;
}): AuthorizedStudioCapabilities {
  const { config, policyStatus, uiPolicy, rbacEnabled, tenantPermissions, platformPermissions } = params;

  const emptyConfig: StudioConfig = {
    ...config,
    skills: [],
    workspacePanels: [],
    artifactRenderers: [],
    toolResultRenderers: {},
    structuredStreamLanguages: [],
  };

  if (policyStatus !== 'ready' || !isValidCapabilityUiPolicy(uiPolicy)) {
    return {
      ready: false,
      enforced: true,
      skills: [],
      workspacePanels: [],
      artifactRenderers: [],
      toolResultRenderers: {},
      structuredStreamLanguages: [],
      structuredStreamLanguageSet: new Set<string>(),
      rendererConfig: emptyConfig,
    };
  }

  const enforced = uiPolicy.enforced;
  const allowedSkillSet = enforced ? new Set(uiPolicy.allowed_ui_skills) : null;
  const allowedExtSet = enforced ? new Set(uiPolicy.allowed_ui_extensions) : null;

  const pluginById = new Map(config.plugins.map((pl) => [pl.id, pl]));
  const panelOwnerById = new Map<string, string>();
  for (const pl of config.plugins) {
    for (const panel of pl.workspacePanels ?? []) {
      panelOwnerById.set(panel.id, pl.id);
    }
  }

  const hasPermission = (permission: string): boolean => {
    if (!rbacEnabled) return true;
    return tenantPermissions.has(permission) || platformPermissions.has(permission);
  };

  // 1. Skills: enforced checks `allowed_ui_skills` AND ensures plugin-backed creative workflows
  //    (plugins declaring structured streams or workspace panels) are also permitted in `allowed_ui_extensions`.
  const skills = config.skills.filter((skill) => {
    if (!enforced) return true;
    if (!allowedSkillSet?.has(skill.id)) return false;
    if (skill.pluginId) {
      const owner = pluginById.get(skill.pluginId);
      const dependsOnPluginUi = Boolean(
        owner &&
          ((owner.structuredStreamLanguages && owner.structuredStreamLanguages.length > 0) ||
            (owner.workspacePanels && owner.workspacePanels.length > 0)),
      );
      if (dependsOnPluginUi && !allowedExtSet?.has(skill.pluginId)) {
        return false;
      }
    }
    return true;
  });

  // 2. Panels: RBAC + (when enforced) owning plugin in `allowed_ui_extensions`
  const workspacePanels = config.workspacePanels.filter((panel) => {
    if (!hasPermission(panel.permission)) return false;
    if (enforced) {
      const ownerId = panelOwnerById.get(panel.id);
      if (ownerId && !allowedExtSet?.has(ownerId)) return false;
    }
    return true;
  });

  // 3. Renderers & structured stream languages: when enforced, strictly gated by `allowed_ui_extensions`
  const toolResultRenderers: Record<string, ToolResultRenderer> = {};
  const artifactRenderers: ArtifactRenderer[] = [];
  const structuredStreamLanguages: string[] = [];

  if (!enforced) {
    Object.assign(toolResultRenderers, config.toolResultRenderers);
    artifactRenderers.push(...config.artifactRenderers);
    structuredStreamLanguages.push(...config.structuredStreamLanguages);
  } else {
    for (const pl of config.plugins) {
      if (!allowedExtSet?.has(pl.id)) continue;
      if (pl.toolResultRenderers) {
        Object.assign(toolResultRenderers, pl.toolResultRenderers);
      }
      if (pl.artifactRenderers) {
        artifactRenderers.push(...pl.artifactRenderers);
      }
      if (pl.structuredStreamLanguages) {
        for (const lang of pl.structuredStreamLanguages) {
          const normalized = lang.trim().toLowerCase();
          if (normalized && !structuredStreamLanguages.includes(normalized)) {
            structuredStreamLanguages.push(normalized);
          }
        }
      }
    }
  }

  const normalizedLangs = Array.from(
    new Set(structuredStreamLanguages.map((l) => l.trim().toLowerCase()).filter(Boolean)),
  );

  const rendererConfig: StudioConfig = {
    ...config,
    skills: [...skills],
    workspacePanels: [...workspacePanels],
    toolResultRenderers,
    artifactRenderers,
    structuredStreamLanguages: normalizedLangs,
  };

  return {
    ready: true,
    enforced,
    skills,
    workspacePanels,
    artifactRenderers,
    toolResultRenderers,
    structuredStreamLanguages: normalizedLangs,
    structuredStreamLanguageSet: new Set<string>(normalizedLangs),
    rendererConfig,
  };
}
