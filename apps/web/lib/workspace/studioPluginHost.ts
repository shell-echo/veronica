/**
 * Read-only, scope-fenced Workspace Host SDK contracts for authorized Studio plugins.
 *
 * Security & honesty invariants:
 * - Exposes strictly read-only views (`StudioPluginView`) and safe navigation/composer-prefill
 *   actions (`StudioPluginActions`).
 * - NEVER exposes `csrfToken`, `tenantId`, raw SSE frames, or unredacted `toolCards`.
 * - Writable server-mutating actions (`requestAction`) are intentionally deferred until
 *   server-side revision CAS, idempotency, and cancellation fencing land together.
 * - Both `keepAlive` and ephemeral panels in `InspectorPanelHost` share the exact same
 *   `buildPluginPanelRenderInput()` constructor so panel inputs never drift.
 */

import type { Delivery } from './artifacts.ts';
import type { LiveArtifactSnapshot } from './liveArtifacts.ts';
import type { LivePendingDelivery } from './liveDeliveries.ts';
import type { StudioLocale, WorkspaceInspectorPanel, WorkspaceSkill } from '../../plugins/registry.ts';

export type ProviderStreamMode = 'incremental' | 'buffered_fallback' | 'unknown';

/** Sanitized read-only projection of an authoritative confirmed delivery. */
export interface StudioPluginDeliveryView {
  deliveryId: string;
  revisionId: string;
  filename: string;
  title: string;
  mediaType: string;
  representation: string;
  byteLength: number;
  status: Delivery['status'];
  acceptance: Delivery['acceptance'];
  visualPassed: boolean | null;
}

/** Sanitized read-only projection of a provisional mid-turn pending delivery. */
export interface StudioPluginPendingDeliveryView {
  revisionId: string;
  filename: string;
  title: string;
  mediaType: string;
  byteLength: number | null;
  state: LivePendingDelivery['state'];
}

/** Sanitized read-only projection of a session plan step. */
export interface StudioPluginPlanStepView {
  id: string;
  title: string;
  status: string;
}

/** Read-only workspace projection passed into authorized plugins. */
export interface StudioPluginView {
  sessionId: string;
  activeBranchLeafId: string | null;
  isStreaming: boolean;
  streamMode: ProviderStreamMode;
  activeSkill: WorkspaceSkill | null;
  planSteps: readonly StudioPluginPlanStepView[];
  deliveries: readonly StudioPluginDeliveryView[];
  pendingDeliveries: readonly StudioPluginPendingDeliveryView[];
}

/** Safe read/navigation/prefill actions exposed to authorized plugins (zero direct mutation). */
export interface StudioPluginActions {
  prefillComposer: (text: string) => void;
  openInspectorTab: (tabId: string) => void;
  selectArtifact: (artifactId: string) => void;
  openExtensionPage: (slug: string, params?: Readonly<Record<string, string>>) => void;
}

export interface StudioPluginHost {
  view: StudioPluginView;
  actions: StudioPluginActions;
}

/** Sanitized session summary for `/ext/<slug>` pages (explicitly strips `csrfToken`). */
export interface StudioPageSessionSummary {
  authenticated: boolean;
  principalId: string;
  roles: readonly string[];
  tenantPermissions: readonly string[];
  platformPermissions: readonly string[];
  rbacEnabled: boolean;
  appId: string;
}

export interface ExtensionPageSearchParams {
  sessionId?: string;
  branchLeafId?: string;
  artifactId?: string;
  raw: Readonly<Record<string, string>>;
}

export function projectDeliveriesForPlugin(
  deliveries: readonly Delivery[],
): readonly StudioPluginDeliveryView[] {
  return deliveries.map((d) => ({
    deliveryId: d.delivery_id,
    revisionId: d.revision_id,
    filename: d.filename,
    title: d.title || d.filename,
    mediaType: d.media_type,
    representation: d.representation,
    byteLength: d.byte_length,
    status: d.status,
    acceptance: d.acceptance,
    visualPassed: d.visual_passed ?? null,
  }));
}

export function projectPendingDeliveriesForPlugin(
  pending: readonly LivePendingDelivery[],
): readonly StudioPluginPendingDeliveryView[] {
  return pending.map((p) => ({
    revisionId: p.revisionId,
    filename: p.filename,
    title: p.title,
    mediaType: p.mediaType,
    byteLength: p.byteLength,
    state: p.state,
  }));
}

export function projectSessionSummaryForExtensionPage(
  sessionInfo: unknown,
  options?: { appId?: string },
): StudioPageSessionSummary {
  const rec =
    sessionInfo && typeof sessionInfo === 'object' && !Array.isArray(sessionInfo)
      ? (sessionInfo as Record<string, unknown>)
      : {};
  const session =
    rec.session && typeof rec.session === 'object' && !Array.isArray(rec.session)
      ? (rec.session as Record<string, unknown>)
      : {};
  const strArr = (v: unknown): string[] =>
    Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string' && x.length > 0) : [];
  // Align with real `/api/auth/session` response fields (`tenantRoles` / `platformRoles`)
  // while preserving compatibility with callers passing a pre-merged `roles` array.
  const mergedRoles = Array.from(
    new Set([...strArr(rec.tenantRoles), ...strArr(rec.platformRoles), ...strArr(rec.roles)]),
  );
  const resolvedAppId =
    typeof options?.appId === 'string' && options.appId.trim()
      ? options.appId.trim()
      : typeof rec.activeAppId === 'string'
        ? rec.activeAppId.trim()
        : '';
  return {
    authenticated: rec.authenticated === true,
    principalId: typeof session.principalId === 'string' ? session.principalId : '',
    roles: mergedRoles,
    tenantPermissions: strArr(rec.tenantPermissions),
    platformPermissions: strArr(rec.platformPermissions),
    rbacEnabled: rec.rbacEnabled === true,
    appId: resolvedAppId,
  };
}

export function filterLiveArtifactsForPanel(
  panel: WorkspaceInspectorPanel,
  liveArtifacts: readonly LiveArtifactSnapshot[],
): readonly LiveArtifactSnapshot[] | undefined {
  const subs = panel.subscribedArtifactLanguages;
  if (!subs || subs.length === 0) return undefined;
  const allowed = new Set(subs.map((l) => l.trim().toLowerCase()));
  return liveArtifacts.filter((art) => allowed.has(art.language));
}

export interface PluginPanelRenderInput {
  sessionId: string;
  activeSkill: WorkspaceSkill | null;
  locale: StudioLocale;
  liveArtifacts?: readonly LiveArtifactSnapshot[];
  host?: StudioPluginHost;
}

/**
 * Shared input builder used by BOTH `keepAlive` and ephemeral panel branches
 * in `InspectorPanelHost` so panel contexts remain 100% consistent.
 */
export function buildPluginPanelRenderInput(params: {
  panel: WorkspaceInspectorPanel;
  sessionId: string;
  activeSkill: WorkspaceSkill | null;
  locale: StudioLocale;
  liveArtifacts: readonly LiveArtifactSnapshot[];
  host?: StudioPluginHost;
}): PluginPanelRenderInput {
  return {
    sessionId: params.sessionId,
    activeSkill: params.activeSkill,
    locale: params.locale,
    liveArtifacts: filterLiveArtifactsForPanel(params.panel, params.liveArtifacts),
    host: params.host,
  };
}
