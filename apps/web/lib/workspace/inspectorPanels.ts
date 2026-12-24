import {
  buildInspectorKeepAliveKey,
  type SkillCategory,
  type WorkspaceInspectorMatchContext,
  type WorkspaceInspectorPanel,
} from '../../plugins/registry.ts';

export interface InspectorScopeIdentity {
  tenantId: string;
  principalId: string;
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
