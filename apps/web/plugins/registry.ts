import type { ReactNode } from 'react';
import {
  resolveCatalogLocalizedText,
  type CatalogLocalizedText,
} from '../lib/i18n/catalogLabels.ts';
import type { LiveArtifactSnapshot } from '../lib/workspace/liveArtifacts.ts';
import type { StructuredDeliveryEvaluator } from '../lib/workspace/deliveryAutoRepair.ts';
import {
  formatSkillTurnEnvelope,
  type SkillPromptIntakeTag,
} from '../lib/workspace/skillPromptDisplay.ts';
import type { StructuredStreamArtifact } from '../lib/workspace/structuredStream.ts';
import type {
  ExtensionPageSearchParams,
  StudioPageSessionSummary,
  StudioPluginHost,
} from '../lib/workspace/studioPluginHost.ts';

export type StudioLocale = 'en' | 'zh-CN';

export type LocalizedText = CatalogLocalizedText;

export function resolveLocalizedText(
  text: LocalizedText | undefined,
  locale: StudioLocale | string = 'en',
): string {
  return resolveCatalogLocalizedText(text, locale);
}

export interface StudioBranding {
  productName: string;
  tagline: string;
  logoText: string;
  /** Optional local logo image path (e.g. '/logo.png'); falls back to logoText when omitted. */
  logoImageUrl?: string;
  accentColor: string;
  accentMuted: string;
}

export interface StudioNavItem {
  id: string;
  href: string;
  label: string;
  /** Optional bilingual label rendered dynamically according to the active UI locale. */
  localizedLabel?: LocalizedText;
  description?: string;
  /** Optional permission key required in either tenant or platform permissions to highlight/show this tab. */
  permission?: string;
  /** Optional platform-only badge. */
  scope?: 'workspace' | 'tenant' | 'platform' | 'plugin';
}

export interface ToolResultContext {
  toolName: string;
  payload: unknown;
}

export interface ToolResultRenderer {
  id: string;
  /** Return true when `payload` matches the renderer's expected runtime shape. */
  validate: (payload: unknown) => boolean;
  render: (ctx: ToolResultContext) => ReactNode;
}

export type SkillCategory = 'document' | 'research' | 'engineering' | 'data' | 'governance' | 'custom';

export interface SkillIntakeOption {
  value: string;
  label: LocalizedText;
}

export interface SkillIntakeQuestion {
  id: string;
  label: LocalizedText;
  options: SkillIntakeOption[];
  multiSelect?: boolean;
}

export interface SkillRoutingHint {
  taskTag?: string;
  modelRole?: string;
  preferAutoRoute?: boolean;
}

export interface WorkspaceSkill {
  id: string;
  pluginId?: string;
  name: LocalizedText;
  description: LocalizedText;
  category: SkillCategory;
  /** Slash command trigger starting with `/`, e.g. `/brief`, `/research`, `/deck`, `/workflow`. */
  slashCommand: string;
  /** Case-insensitive intent keywords used for deterministic local skill discovery. */
  intentKeywords: string[];
  /** Optional routing hint bridging this skill directly into Veronica Control Plane CT42 rules. */
  routingHint?: SkillRoutingHint;
  /** Optional shell-echo/sandbox capability slots required for isolated execution (e.g. `coding`, `browser`, `desktop`). */
  requiredSandboxCapabilities?: string[];
  /** Optional admitted B08 governed module tool names recommended for this skill. */
  recommendedTools?: string[];
  /** Starter prompt suggestions displayed in the empty-state Workspace Launchpad. */
  starterPrompts?: LocalizedText[];
  /** Structured pre-flight intake/clarification chips shown before sending a turn. */
  intakeQuestions?: SkillIntakeQuestion[];
  /** Default follow-up prompt chips offered after a turn completes. */
  followUpSuggestions?: LocalizedText[];
  /** Concise structured output guidance injected into the turn envelope. */
  outputHint?: string;
  /** Optional custom prompt composer overriding the default structured envelope. */
  buildPrompt?: (userInput: string, intakeAnswers: Record<string, string[]>, locale: StudioLocale) => string;
  /**
   * Present ONLY for server-governed runtime tenant skills loaded from `/capabilities/catalog`.
   * When set, Workspace submits structured `skill_invocation` metadata so the server loads the
   * published revision, verifies live authorization, and assembles the prompt safely.
   */
  tenantRuntime?: {
    owner: 'tenant';
    resourceId: string;
    revisionId: string;
    digest: string;
    trustTier: string;
  };
}

export interface ArtifactRenderCandidate {
  id: string;
  title: string;
  language: string;
  content: string;
  /** True while this artifact is still receiving incremental streaming chunks. */
  isStreaming?: boolean;
  /** Optional pre-parsed live structured snapshot supplied by the host (avoids re-fencing). */
  liveSnapshot?: LiveArtifactSnapshot;
}

export interface ArtifactRenderer {
  id: string;
  /** Fenced block language identifiers handled by this renderer (lowercased). */
  languages: string[];
  label?: LocalizedText;
  /** Hide the generic Code/Preview/Copy/Save toolbar when the renderer provides its own studio chrome. */
  hideDefaultToolbar?: boolean;
  /** Optional custom actions rendered in the artifact preview header. */
  headerActions?: (ctx: {
    artifact: ArtifactRenderCandidate;
    locale: StudioLocale;
    host?: StudioPluginHost;
  }) => ReactNode;
  validate: (artifact: ArtifactRenderCandidate) => boolean;
  render: (ctx: {
    artifact: ArtifactRenderCandidate;
    locale: StudioLocale;
    liveSnapshot?: LiveArtifactSnapshot;
    host?: StudioPluginHost;
  }) => ReactNode;
}

/** Domain-neutral card summary returned by a plugin for collapsed structured stream blocks in chat. */
export interface StructuredArtifactCardSummary {
  title: string;
  subtitle?: string;
  itemCount?: number;
  itemLabel?: string;
}

/**
 * Minimal enum-only routing metadata passed to inspector panel `match()` functions.
 * Never carries raw tool stdout, command text, tickets, signed URLs, or prompt prose.
 */
export interface WorkspaceInspectorMatchContext {
  activeSkillCategory: SkillCategory | null;
  enabledCapabilityProfiles: readonly string[];
  activeToolKinds: readonly string[];
  artifactMediaTypes: readonly string[];
  /** Normalized structured stream language tags currently present in the active session/branch. */
  activeLiveArtifactLanguages?: readonly string[];
  hasActiveLiveSession: boolean;
}

/**
 * Compute deterministic keep-alive cache key enforcing session/binding/auth isolation.
 * Any change to tenant, principal, session, binding revision, or auth generation forces immediate unmount.
 */
export function buildInspectorKeepAliveKey(parts: {
  tenantId: string;
  principalId: string;
  appId?: string;
  sessionId: string;
  bindingRev: number;
  authGen: number;
  panelId: string;
}): string {
  return [
    parts.tenantId,
    parts.principalId,
    parts.appId || '__tenant__',
    parts.sessionId,
    String(parts.bindingRev),
    String(parts.authGen),
    parts.panelId,
  ].join('::');
}

export interface WorkspaceInspectorPanel {
  id: string;
  label: LocalizedText;
  /** Required tenant or platform permission key to mount this panel (fail-closed). */
  permission: string;
  /** Slot placement inside Workspace Canvas; defaults to `'overflow'`. */
  placement?: 'primary' | 'overflow';
  /** Optional priority matcher over minimal enum metadata only (no raw secrets/stdout). */
  match?: (ctx: WorkspaceInspectorMatchContext) => number;
  /** Keep panel alive across tab switches within the exact same (tenant, principal, session, bindingRev, authGen). */
  keepAlive?: boolean;
  /** Optional cleanup hook invoked immediately on session switch, permission revoke, or logout. */
  onEvict?: () => void;
  /** Optional list of structured stream languages this panel is authorized to observe via `liveArtifacts`. */
  subscribedArtifactLanguages?: readonly string[];
  render: (ctx: {
    sessionId: string;
    activeSkill: WorkspaceSkill | null;
    locale: StudioLocale;
    /** Scoped, read-only live structured artifact snapshots filtered to `subscribedArtifactLanguages`. */
    liveArtifacts?: readonly LiveArtifactSnapshot[];
    /** Scoped, read-only workspace host view and safe navigation/prefill actions. */
    host?: StudioPluginHost;
  }) => ReactNode;
}

export interface StudioPlugin {
  id: string;
  name: LocalizedText;
  description?: LocalizedText;
  nav?: StudioNavItem[];
  toolResultRenderers?: Record<string, ToolResultRenderer>;
  skills?: WorkspaceSkill[];
  artifactRenderers?: ArtifactRenderer[];
  workspacePanels?: WorkspaceInspectorPanel[];
  /** Fenced JSONL structured stream language tags handled by this plugin (e.g. `structured-doc`). */
  structuredStreamLanguages?: readonly string[];
  /** Optional domain summary callback for collapsed structured stream progress cards in chat. */
  summarizeStructuredArtifact?: (
    artifact: StructuredStreamArtifact,
    locale: StudioLocale,
  ) => StructuredArtifactCardSummary | null;
  /** Optional custom inline card renderer for collapsed structured stream blocks in chat. */
  renderInlineCard?: (ctx: {
    artifact: StructuredStreamArtifact;
    locale: StudioLocale;
    onOpen?: () => void;
  }) => ReactNode;
  /** Optional post-generation structured delivery quality gate driving bounded auto-repair (CAP-04). */
  evaluateDelivery?: StructuredDeliveryEvaluator;
  themeTokens?: Record<string, string>;
}

export type ExtensionPageLayoutMode = 'default' | 'fullscreen-studio';

export interface ExtensionPageDefinition {
  /** Safe URL slug automatically mounted at `/ext/<slug>` without editing `apps/web/spa/`. */
  slug: string;
  title: LocalizedText;
  description?: LocalizedText;
  /** Required tenant or platform permission key (fail-closed RBAC). */
  permission: string;
  /** Automatically register `/ext/<slug>` in the top Studio navigation bar (default: true). */
  showInNav?: boolean;
  /** Page layout chrome (`fullscreen-studio` locks viewport height and removes the outer padded header). */
  layout?: ExtensionPageLayoutMode;
  render: (ctx: {
    sessionInfo: unknown;
    sessionSummary?: StudioPageSessionSummary;
    searchParams?: ExtensionPageSearchParams;
    locale: StudioLocale;
  }) => ReactNode;
}

export interface StudioExtension {
  /** Partial branding overrides merged onto upstream defaults. */
  branding?: Partial<StudioBranding>;
  /** Include upstream's domain-neutral starter templates plugin (default: true). */
  includeStarterTemplates?: boolean;
  /** Selectively disable specific built-in starter skill IDs (e.g. `['skill.template.deck']`) without hiding all starters. */
  disabledStarterSkillIds?: readonly string[];
  /** Downstream business plugins (skills, artifact renderers, tool renderers, inspector panels, nav). */
  plugins?: StudioPlugin[];
  /** Downstream custom full pages automatically routed at `/ext/<slug>`. */
  pages?: ExtensionPageDefinition[];
  /** Optional CSS variable overrides merged onto theme tokens. */
  themeTokens?: Record<string, string>;
  /** Optional per-locale UI copy overrides passed to `I18nProvider`. */
  i18nOverrides?: Partial<Record<StudioLocale, Record<string, string>>>;
}

export function defineStudioExtension(ext: StudioExtension): StudioExtension {
  if (!ext || typeof ext !== 'object' || Array.isArray(ext)) {
    throw new Error('studio-extension-invalid-object');
  }
  return ext;
}

export interface StudioConfig {
  branding: StudioBranding;
  navigation: StudioNavItem[];
  plugins: StudioPlugin[];
  toolResultRenderers: Record<string, ToolResultRenderer>;
  skills: WorkspaceSkill[];
  artifactRenderers: ArtifactRenderer[];
  workspacePanels: WorkspaceInspectorPanel[];
  structuredStreamLanguages: string[];
  extensionPages: ExtensionPageDefinition[];
  i18nOverrides: Partial<Record<StudioLocale, Record<string, string>>>;
  themeTokens: Record<string, string>;
  /** B08 module / tool names requiring explicit Human-in-the-Loop approval before execution. */
  hitlApprovalTools: string[];
}

const SAFE_PLUGIN_ID_RE = /^[a-z0-9][a-z0-9._-]{0,63}$/;
const SAFE_SLASH_CMD_RE = /^\/[a-z0-9][a-z0-9_-]{0,31}$/;
const SAFE_PAGE_SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,47}$/;
const SAFE_STREAM_LANG_RE = /^[a-z0-9][a-z0-9._+-]{0,47}$/;

export function defineStudioConfig(input: {
  branding: StudioBranding;
  navigation: StudioNavItem[];
  plugins?: StudioPlugin[];
  toolResultRenderers?: Record<string, ToolResultRenderer>;
  extensionPages?: ExtensionPageDefinition[];
  i18nOverrides?: Partial<Record<StudioLocale, Record<string, string>>>;
  themeTokens?: Record<string, string>;
  hitlApprovalTools?: string[];
}): StudioConfig {
  const plugins = input.plugins ?? [];
  const mergedNav: StudioNavItem[] = [...input.navigation];
  const mergedRenderers: Record<string, ToolResultRenderer> = {
    ...(input.toolResultRenderers ?? {}),
  };
  const mergedSkills: WorkspaceSkill[] = [];
  const mergedArtifactRenderers: ArtifactRenderer[] = [];
  const mergedPanels: WorkspaceInspectorPanel[] = [];
  const mergedStructuredStreamLanguages: string[] = [];
  const mergedPages: ExtensionPageDefinition[] = [];
  const mergedTokens: Record<string, string> = {
    '--studio-accent': input.branding.accentColor,
    '--studio-accent-muted': input.branding.accentMuted,
    ...(input.themeTokens ?? {}),
  };

  const seenPluginIds = new Set<string>();
  const seenSkillIds = new Set<string>();
  const seenSlashCommands = new Set<string>();
  const seenArtifactRendererIds = new Set<string>();
  const seenToolRenderers = new Map<string, ToolResultRenderer>(
    Object.values(mergedRenderers)
      .filter((r) => Boolean(r?.id))
      .map((r) => [r.id, r]),
  );
  const seenPanelIds = new Set<string>();
  const seenStreamLanguages = new Set<string>();
  const seenPageSlugs = new Set<string>();

  for (const page of input.extensionPages ?? []) {
    const slug = (page.slug || '').trim().toLowerCase();
    if (!SAFE_PAGE_SLUG_RE.test(slug)) {
      throw new Error(`studio-extension-page-invalid-slug:${page.slug}`);
    }
    if (!page.permission || !page.permission.trim()) {
      throw new Error(`studio-extension-page-requires-permission:${slug}`);
    }
    if (seenPageSlugs.has(slug)) {
      throw new Error(`studio-extension-page-duplicate-slug:${slug}`);
    }
    seenPageSlugs.add(slug);
    const normalizedPage: ExtensionPageDefinition = { ...page, slug };
    mergedPages.push(normalizedPage);
    if (page.showInNav !== false) {
      mergedNav.push({
        id: `ext-${slug}`,
        href: `/ext/${slug}`,
        label: resolveLocalizedText(page.title, 'en') || slug,
        localizedLabel: page.title,
        description: page.description ? resolveLocalizedText(page.description, 'en') || undefined : undefined,
        permission: page.permission,
        scope: 'plugin',
      });
    }
  }

  for (const plugin of plugins) {
    if (!plugin.id || !SAFE_PLUGIN_ID_RE.test(plugin.id)) {
      throw new Error(`studio-plugin-invalid-id:${plugin.id}`);
    }
    if (seenPluginIds.has(plugin.id)) {
      throw new Error(`studio-plugin-duplicate-id:${plugin.id}`);
    }
    seenPluginIds.add(plugin.id);

    if (plugin.nav) {
      for (const item of plugin.nav) {
        if (!item.permission) {
          throw new Error(`studio-plugin-nav-requires-permission:${plugin.id}:${item.id}`);
        }
        mergedNav.push({ ...item, scope: item.scope ?? 'plugin' });
      }
    }
    if (plugin.toolResultRenderers) {
      for (const [toolKey, renderer] of Object.entries(plugin.toolResultRenderers)) {
        if (!renderer.id || !SAFE_PLUGIN_ID_RE.test(renderer.id)) {
          throw new Error(`studio-tool-renderer-invalid-id:${plugin.id}:${renderer.id}`);
        }
        const existing = seenToolRenderers.get(renderer.id);
        if (existing && existing !== renderer) {
          throw new Error(`studio-tool-renderer-duplicate-id:${renderer.id}`);
        }
        seenToolRenderers.set(renderer.id, renderer);
        mergedRenderers[toolKey] = renderer;
      }
    }
    if (plugin.skills) {
      for (const skill of plugin.skills) {
        if (!skill.id || !SAFE_PLUGIN_ID_RE.test(skill.id)) {
          throw new Error(`studio-skill-invalid-id:${plugin.id}:${skill.id}`);
        }
        if (seenSkillIds.has(skill.id)) {
          throw new Error(`studio-skill-duplicate-id:${skill.id}`);
        }
        const normalizedSlash = (skill.slashCommand || '').trim().toLowerCase();
        if (!SAFE_SLASH_CMD_RE.test(normalizedSlash)) {
          throw new Error(`studio-skill-invalid-slash-command:${plugin.id}:${skill.id}:${skill.slashCommand}`);
        }
        if (seenSlashCommands.has(normalizedSlash)) {
          throw new Error(`studio-skill-duplicate-slash-command:${normalizedSlash}`);
        }
        seenSkillIds.add(skill.id);
        seenSlashCommands.add(normalizedSlash);
        mergedSkills.push({
          ...skill,
          pluginId: plugin.id,
          slashCommand: normalizedSlash,
          intentKeywords: (skill.intentKeywords ?? []).map((kw) => kw.trim().toLowerCase()).filter(Boolean),
        });
      }
    }
    if (plugin.artifactRenderers) {
      for (const ar of plugin.artifactRenderers) {
        if (!ar.id || !SAFE_PLUGIN_ID_RE.test(ar.id)) {
          throw new Error(`studio-artifact-renderer-invalid-id:${plugin.id}:${ar.id}`);
        }
        if (seenArtifactRendererIds.has(ar.id)) {
          throw new Error(`studio-artifact-renderer-duplicate-id:${ar.id}`);
        }
        const langs = (ar.languages ?? []).map((l) => l.trim().toLowerCase()).filter(Boolean);
        if (langs.length === 0) {
          throw new Error(`studio-artifact-renderer-empty-languages:${plugin.id}:${ar.id}`);
        }
        seenArtifactRendererIds.add(ar.id);
        mergedArtifactRenderers.push({ ...ar, languages: langs });
      }
    }
    if (plugin.workspacePanels) {
      for (const panel of plugin.workspacePanels) {
        if (!panel.id || !SAFE_PLUGIN_ID_RE.test(panel.id)) {
          throw new Error(`studio-panel-invalid-id:${plugin.id}:${panel.id}`);
        }
        if (!panel.permission) {
          throw new Error(`studio-panel-requires-permission:${plugin.id}:${panel.id}`);
        }
        if (seenPanelIds.has(panel.id)) {
          throw new Error(`studio-panel-duplicate-id:${panel.id}`);
        }
        seenPanelIds.add(panel.id);
        mergedPanels.push(panel);
      }
    }
    if (plugin.structuredStreamLanguages) {
      for (const rawLang of plugin.structuredStreamLanguages) {
        const lang = (rawLang || '').trim().toLowerCase();
        if (!SAFE_STREAM_LANG_RE.test(lang)) {
          throw new Error(`studio-structured-stream-invalid-language:${plugin.id}:${rawLang}`);
        }
        if (seenStreamLanguages.has(lang)) {
          throw new Error(`studio-structured-stream-duplicate-language:${lang}`);
        }
        seenStreamLanguages.add(lang);
        mergedStructuredStreamLanguages.push(lang);
      }
    }
    if (plugin.themeTokens) {
      Object.assign(mergedTokens, plugin.themeTokens);
    }
  }

  return {
    branding: input.branding,
    navigation: mergedNav,
    plugins,
    toolResultRenderers: mergedRenderers,
    skills: mergedSkills,
    artifactRenderers: mergedArtifactRenderers,
    workspacePanels: mergedPanels,
    structuredStreamLanguages: mergedStructuredStreamLanguages,
    extensionPages: mergedPages,
    i18nOverrides: input.i18nOverrides ?? {},
    themeTokens: mergedTokens,
    hitlApprovalTools: input.hitlApprovalTools ?? [],
  };
}

/**
 * Composes upstream defaults with a downstream `StudioExtension` overlay cleanly without
 * weakening core governance defaults (e.g., upstream HITL tools are always preserved).
 */
export function applyStudioExtension(
  base: {
    branding: StudioBranding;
    navigation: StudioNavItem[];
    corePlugins: StudioPlugin[];
    starterPlugin?: StudioPlugin;
    /** Official optional plugin packs resolved explicitly at build time (default-off upstream). */
    optionalPluginPacks?: readonly StudioPlugin[];
    themeTokens?: Record<string, string>;
    hitlApprovalTools: readonly string[];
  },
  extension?: StudioExtension,
): StudioConfig {
  if (extension !== undefined) {
    defineStudioExtension(extension);
  }
  const includeStarter = extension?.includeStarterTemplates !== false;
  const disabledStarterSkillSet = new Set(
    (extension?.disabledStarterSkillIds ?? []).map((id) => id.trim()).filter(Boolean),
  );
  const filteredStarterPlugin: StudioPlugin | undefined =
    includeStarter && base.starterPlugin
      ? disabledStarterSkillSet.size > 0
        ? {
            ...base.starterPlugin,
            skills: (base.starterPlugin.skills ?? []).filter((s) => !disabledStarterSkillSet.has(s.id)),
          }
        : base.starterPlugin
      : undefined;

  const plugins: StudioPlugin[] = [
    ...base.corePlugins,
    ...(filteredStarterPlugin ? [filteredStarterPlugin] : []),
    ...(base.optionalPluginPacks ?? []),
    ...(extension?.plugins ?? []),
  ];
  const mergedBranding: StudioBranding = {
    ...base.branding,
    ...(extension?.branding ?? {}),
  };
  return defineStudioConfig({
    branding: mergedBranding,
    navigation: base.navigation,
    plugins,
    extensionPages: extension?.pages ?? [],
    i18nOverrides: extension?.i18nOverrides ?? {},
    themeTokens: {
      ...(base.themeTokens ?? {}),
      ...(extension?.themeTokens ?? {}),
    },
    hitlApprovalTools: Array.from(new Set(base.hitlApprovalTools)),
  });
}

export function resolveToolResultRenderer(
  config: StudioConfig,
  toolName: string,
  payload: unknown,
): ToolResultRenderer | null {
  const candidate = config.toolResultRenderers[toolName];
  if (!candidate) return null;
  try {
    return candidate.validate(payload) ? candidate : null;
  } catch {
    return null;
  }
}

export function resolveArtifactRenderer(
  config: StudioConfig,
  artifact: ArtifactRenderCandidate,
): ArtifactRenderer | null {
  const lang = (artifact.language || '').trim().toLowerCase();
  if (!lang) return null;
  for (const renderer of config.artifactRenderers) {
    if (!renderer.languages.includes(lang)) continue;
    try {
      if (renderer.validate(artifact)) {
        return renderer;
      }
    } catch {
      continue;
    }
  }
  return null;
}

export function matchSkillBySlashCommand(
  config: StudioConfig,
  rawInput: string,
): { skill: WorkspaceSkill; remainder: string } | null {
  const trimmed = rawInput.trimStart();
  if (!trimmed.startsWith('/')) return null;
  const spaceIdx = trimmed.search(/\s/);
  const cmd = (spaceIdx === -1 ? trimmed : trimmed.slice(0, spaceIdx)).toLowerCase();
  const remainder = spaceIdx === -1 ? '' : trimmed.slice(spaceIdx).trim();
  const hit = config.skills.find((s) => s.slashCommand === cmd);
  if (!hit) return null;
  return { skill: hit, remainder };
}

export function detectIntentSkills(config: StudioConfig, rawInput: string, limit = 3): WorkspaceSkill[] {
  const text = rawInput.trim().toLowerCase();
  if (text.length < 2) return [];
  const scored: Array<{ skill: WorkspaceSkill; score: number }> = [];
  for (const skill of config.skills) {
    let score = 0;
    if (text.startsWith(skill.slashCommand)) {
      score += 100;
    }
    for (const kw of skill.intentKeywords) {
      if (kw && text.includes(kw)) {
        score += Math.min(10, Math.max(2, kw.length));
      }
    }
    if (score > 0) {
      scored.push({ skill, score });
    }
  }
  scored.sort((a, b) => b.score - a.score || a.skill.id.localeCompare(b.skill.id));
  return scored.slice(0, Math.max(1, limit)).map((x) => x.skill);
}

export interface BuildSkillTurnPromptOptions {
  /** Optional per-skill custom user preference note kept cleanly inside the skill envelope. */
  customNote?: string;
}

export function buildSkillTurnPrompt(
  skill: WorkspaceSkill,
  userInput: string,
  intakeAnswers: Record<string, string[]>,
  locale: StudioLocale,
  options?: BuildSkillTurnPromptOptions,
): string {
  const cleanInput = userInput.trim();
  if (skill.buildPrompt) {
    return skill.buildPrompt(cleanInput, intakeAnswers, locale);
  }
  const skillLabel = resolveLocalizedText(skill.name, locale);
  const intakeParameters: SkillPromptIntakeTag[] = [];
  for (const q of skill.intakeQuestions ?? []) {
    const picked = intakeAnswers[q.id];
    if (picked && picked.length > 0) {
      const qLabel = resolveLocalizedText(q.label, locale);
      intakeParameters.push({
        label: qLabel,
        value: picked.join(', '),
      });
    }
  }
  return formatSkillTurnEnvelope({
    skillName: skillLabel,
    slashCommand: skill.slashCommand,
    userInput: cleanInput,
    locale,
    intakeParameters,
    outputHint: skill.outputHint,
    customNote: options?.customNote,
  });
}
