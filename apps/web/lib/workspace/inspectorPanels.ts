import {
  buildInspectorKeepAliveKey,
  type SkillCategory,
  type WorkspaceInspectorMatchContext,
  type WorkspaceInspectorPanel,
} from '../../plugins/registry.ts';

export interface InspectorScopeIdentity {
  tenantId: string;
  principalId: string;
  appId?: string;
  sessionId: string;
  bindingRev: number;
  authGen: number;
  erased?: boolean;
}

/**
 * Construct the strictly minimal, enum-only matching context for Workspace Inspector panels.
 * Never exposes raw tool stdout, commands, credentials, tickets, signed URLs, or prompt prose.
 */
export function buildMinimalInspectorMatchContext(input: {
  activeSkillCategory: SkillCategory | null;
  enabledCapabilityProfiles?: readonly string[];
  activeToolKinds?: readonly string[];
  artifactMediaTypes?: readonly string[];
  activeLiveArtifactLanguages?: readonly string[];
  hasActiveLiveSession?: boolean;
}): WorkspaceInspectorMatchContext {
  const safeToken = (raw: string) => raw.trim().slice(0, 64);
  return {
    activeSkillCategory: input.activeSkillCategory,
    enabledCapabilityProfiles: Array.from(
      new Set((input.enabledCapabilityProfiles ?? []).filter((s) => typeof s === 'string' && s.trim()).map(safeToken)),
    ),
    activeToolKinds: Array.from(
      new Set((input.activeToolKinds ?? []).filter((s) => typeof s === 'string' && s.trim()).map(safeToken)),
    ),
    artifactMediaTypes: Array.from(
      new Set((input.artifactMediaTypes ?? []).filter((s) => typeof s === 'string' && s.trim()).map(safeToken)),
    ),
    activeLiveArtifactLanguages: Array.from(
      new Set((input.activeLiveArtifactLanguages ?? []).filter((s) => typeof s === 'string' && s.trim()).map((s) => safeToken(s).toLowerCase())),
    ),
    hasActiveLiveSession: Boolean(input.hasActiveLiveSession),
  };
}

/**
 * Select the highest-priority authorized panel whose `match(ctx)` returns > 0.
 * Fail-safe: a throwing matcher scores 0 and never breaks the workspace.
 */
export function selectIntentMatchedPanel(
  authorizedPanels: readonly WorkspaceInspectorPanel[],
  ctx: WorkspaceInspectorMatchContext,
): WorkspaceInspectorPanel | null {
  let best: WorkspaceInspectorPanel | null = null;
  let bestScore = 0;
  for (const panel of authorizedPanels) {
    if (typeof panel.match !== 'function') continue;
    let score = 0;
    try {
      const raw = panel.match(ctx);
      if (typeof raw === 'number' && Number.isFinite(raw) && raw > 0) {
        score = raw;
      }
    } catch {
      score = 0;
    }
    if (score > bestScore) {
      bestScore = score;
      best = panel;
    }
  }
  return best;
}

export interface MountedKeepAlivePanel {
  panelId: string;
  keepAliveKey: string;
}

/**
 * Pure state transition for Workspace Inspector keep-alive panels.
 *
 * Invariants:
 *  - Only authorized panels with `keepAlive === true` may remain mounted when inactive.
 *  - Any change in `(tenantId, principalId, sessionId, bindingRev, authGen)`, session erasure,
 *    or loss of authorization IMMEDIATELY evicts stale entries and returns their panel IDs so
 *    callers invoke `panel.onEvict?.()` and React unmounts the DOM/WebSocket/iframe immediately.
 */
export function reconcileKeepAlivePanels(
  previous: readonly MountedKeepAlivePanel[],
  params: {
    scope: InspectorScopeIdentity;
    authorizedPanels: readonly WorkspaceInspectorPanel[];
    activePanelId: string | null;
  },
): {
  mounted: MountedKeepAlivePanel[];
  evictedPanelIds: string[];
} {
  const { scope, authorizedPanels, activePanelId } = params;
  const authorizedKeepAlive = new Map<string, WorkspaceInspectorPanel>();
  for (const p of authorizedPanels) {
    if (p.keepAlive) authorizedKeepAlive.set(p.id, p);
  }

  // If session is erased or missing identity, evict EVERYTHING immediately!
  if (scope.erased || !scope.tenantId || !scope.principalId || !scope.sessionId) {
    return {
      mounted: [],
      evictedPanelIds: previous.map((m) => m.panelId),
    };
  }

  const nextMounted: MountedKeepAlivePanel[] = [];
  const evictedPanelIds: string[] = [];

  for (const entry of previous) {
    if (!authorizedKeepAlive.has(entry.panelId)) {
      evictedPanelIds.push(entry.panelId);
      continue;
    }
    const expectedKey = buildInspectorKeepAliveKey({
      tenantId: scope.tenantId,
      principalId: scope.principalId,
      appId: scope.appId,
      sessionId: scope.sessionId,
      bindingRev: scope.bindingRev,
      authGen: scope.authGen,
      panelId: entry.panelId,
    });
    if (entry.keepAliveKey !== expectedKey) {
      evictedPanelIds.push(entry.panelId);
      continue;
    }
    nextMounted.push(entry);
  }

  if (activePanelId && authorizedKeepAlive.has(activePanelId)) {
    const activeKey = buildInspectorKeepAliveKey({
      tenantId: scope.tenantId,
      principalId: scope.principalId,
      appId: scope.appId,
      sessionId: scope.sessionId,
      bindingRev: scope.bindingRev,
      authGen: scope.authGen,
      panelId: activePanelId,
    });
    if (!nextMounted.some((m) => m.panelId === activePanelId && m.keepAliveKey === activeKey)) {
      nextMounted.push({ panelId: activePanelId, keepAliveKey: activeKey });
    }
  }

  return { mounted: nextMounted, evictedPanelIds };
}

export const SANDBOX_OBSERVATION_PROFILE_REF = 'veronica.sandbox.observation@1.0.0/observation-v1';
export const SANDBOX_FILES_PROFILE_REF = 'veronica.sandbox.files@1.0.0/files-v1';

export interface CapabilityUiPolicy {
  enforced: boolean;
  entitlement_version: number;
  sandbox_enabled: boolean;
  allowed_sandbox_profiles: string[];
  max_sandbox_connections: number;
  allow_tenant_custom_modules: boolean;
  allow_tenant_custom_skills?: boolean;
  max_tenant_custom_skills?: number;
  allow_tenant_custom_extensions?: boolean;
  max_tenant_custom_extensions?: number;
  allowed_ui_skills: string[];
  default_ui_skill_id: string | null;
  allowed_ui_extensions: string[];
  allowed_tenant_skills?: string[];
  default_tenant_skill_id?: string | null;
  allowed_tenant_extensions?: string[];
  default_sandbox_connection_id: string | null;
  application: { app_id: string; display_name: string; version: number } | null;
}

export type BuiltinInspectorTabId = 'screen' | 'files' | 'artifacts' | 'tools' | 'tree';
export type WorkspaceInspectorTabId = BuiltinInspectorTabId | `panel:${string}`;

export interface WorkspaceInspectorLayout {
  sandboxAllowed: boolean;
  /** True when tenant/app policy + RBAC allow opening a Sandbox view on demand. */
  sandboxCapable: boolean;
  /** True when tenant/app policy + RBAC allow computer observation / screen replay on demand. */
  capableScreen: boolean;
  canMountScreen: boolean;
  canMountFiles: boolean;
  canMountSandbox: boolean;
  primaryTabs: WorkspaceInspectorTabId[];
  overflowTabs: WorkspaceInspectorTabId[];
  allTabs: WorkspaceInspectorTabId[];
  defaultTab: WorkspaceInspectorTabId;
}

/**
 * Derive Workspace Canvas tabs, default selection, and Sandbox mount permissions strictly
 * from server-authoritative `CapabilityUiPolicy` + RBAC + authorized extension panels + on-demand usage.
 *
 * Fail-closed invariants:
 *  - While policy is loading or errored, Sandbox tabs and panels NEVER mount.
 *  - Zero-sandbox tenants/apps get a neutral Workspace Canvas (`Artifacts · Tools · Tree` + primary plugins).
 *  - Even when Sandbox is entitled, when `sandboxDemanded` is `false` (no active sandbox session,
 *    no sandbox tool activity, no sandbox-requiring skill, and not explicitly opened), Sandbox tabs
 *    stay hidden so the right sidebar remains a clean, extensible capability canvas.
 *  - Files-only sandboxes never mount `screen` or trigger Computer observation polling.
 */
export function resolveWorkspaceInspectorLayout(params: {
  policyStatus: 'loading' | 'ready' | 'error';
  uiPolicy: CapabilityUiPolicy | null;
  authorizedPluginPanels: readonly WorkspaceInspectorPanel[];
  canObserveSandbox?: boolean;
  canUseSandboxFiles?: boolean;
  /** Whether the active conversation/skill/user explicitly demands a Sandbox view (defaults to true). */
  sandboxDemanded?: boolean;
  /** Optional minimal intent context: panels declaring `match()` promote to primaryTabs only when matched (> 0). */
  matchContext?: WorkspaceInspectorMatchContext;
}): WorkspaceInspectorLayout {
  const {
    policyStatus,
    uiPolicy,
    authorizedPluginPanels,
    canObserveSandbox = true,
    canUseSandboxFiles = true,
    sandboxDemanded = true,
    matchContext,
  } = params;

  const isReady = policyStatus === 'ready' && uiPolicy !== null;
  const sandboxAllowed = isReady && (!uiPolicy.enforced || uiPolicy.sandbox_enabled === true);
  const profiles = new Set(uiPolicy?.allowed_sandbox_profiles ?? []);

  const capableScreen =
    sandboxAllowed &&
    canObserveSandbox &&
    (!uiPolicy.enforced || profiles.has(SANDBOX_OBSERVATION_PROFILE_REF));
  const capableFiles =
    sandboxAllowed &&
    canUseSandboxFiles &&
    (!uiPolicy.enforced || profiles.has(SANDBOX_FILES_PROFILE_REF));
  const sandboxCapable = capableScreen || capableFiles;

  const canMountScreen = capableScreen && sandboxDemanded;
  const canMountFiles = capableFiles && sandboxDemanded;
  const canMountSandbox = canMountScreen || canMountFiles;

  const isPanelPromotedToPrimary = (panel: WorkspaceInspectorPanel): boolean => {
    if (panel.placement !== 'primary') return false;
    if (typeof panel.match !== 'function' || !matchContext) return true;
    try {
      const score = panel.match(matchContext);
      return typeof score === 'number' && Number.isFinite(score) && score > 0;
    } catch {
      return false;
    }
  };

  const primaryPlugins: WorkspaceInspectorTabId[] = authorizedPluginPanels
    .filter((p) => isPanelPromotedToPrimary(p))
    .map((p) => `panel:${p.id}` as WorkspaceInspectorTabId);
  const overflowPlugins: WorkspaceInspectorTabId[] = authorizedPluginPanels
    .filter((p) => !isPanelPromotedToPrimary(p))
    .map((p) => `panel:${p.id}` as WorkspaceInspectorTabId);

  let primaryTabs: WorkspaceInspectorTabId[];
  let overflowTabs: WorkspaceInspectorTabId[];
  let defaultTab: WorkspaceInspectorTabId;

  if (canMountScreen && canMountFiles) {
    primaryTabs = ['screen', 'files', 'artifacts', ...primaryPlugins];
    overflowTabs = ['tools', 'tree', ...overflowPlugins];
    defaultTab = 'screen';
  } else if (canMountScreen) {
    primaryTabs = ['screen', 'artifacts', 'tools', ...primaryPlugins];
    overflowTabs = ['tree', ...overflowPlugins];
    defaultTab = 'screen';
  } else if (canMountFiles) {
    primaryTabs = ['files', 'artifacts', 'tools', ...primaryPlugins];
    overflowTabs = ['tree', ...overflowPlugins];
    defaultTab = 'files';
  } else {
    primaryTabs = ['artifacts', 'tools', 'tree', ...primaryPlugins];
    overflowTabs = [...overflowPlugins];
    defaultTab = 'artifacts';
  }

  return {
    sandboxAllowed,
    sandboxCapable,
    capableScreen,
    canMountScreen,
    canMountFiles,
    canMountSandbox,
    primaryTabs,
    overflowTabs,
    allTabs: [...primaryTabs, ...overflowTabs],
    defaultTab,
  };
}

export function resolveSafeInspectorTab(
  requestedTab: string,
  layout: WorkspaceInspectorLayout,
): WorkspaceInspectorTabId {
  if (layout.allTabs.includes(requestedTab as WorkspaceInspectorTabId)) {
    return requestedTab as WorkspaceInspectorTabId;
  }
  return layout.defaultTab;
}

export function buildSandboxMountKey(params: {
  tenantId: string;
  principalId: string;
  sessionId: string;
  appId: string;
  entitlementVersion: number;
  authGen: number;
}): string {
  return [
    params.tenantId || 'anon',
    params.principalId || 'anon',
    params.sessionId || '__draft__',
    params.appId || '__tenant__',
    `ent:${params.entitlementVersion}`,
    `auth:${params.authGen}`,
  ].join('|');
}
