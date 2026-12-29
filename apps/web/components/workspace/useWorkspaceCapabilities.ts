'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import { apiJson, safeAbort } from '@/lib/studioApi';
import {
  buildSandboxMountKey,
  reconcileKeepAlivePanels,
  selectIntentMatchedPanel,
  type MountedKeepAlivePanel,
  type WorkspaceInspectorTabId,
} from '@/lib/workspace/inspectorPanels';
import {
  resolveLocalizedText,
  type StudioConfig,
  type StudioLocale,
  type WorkspaceInspectorMatchContext,
  type WorkspaceInspectorPanel,
} from '@/plugins/registry';

export interface UseWorkspaceCapabilitiesOptions {
  tenantId: string;
  principalId: string;
  selectedSessionId: string;
  activeAppId: string;
  storageIdentity: string;
  entitlementVersion: number;
  tenantPermissions: readonly string[];
  platformPermissions: readonly string[];
  authGenOverride?: number;
  effectiveInspectorTab: string;
  currentSessionErased: boolean;
  sandboxAllowed: boolean;
  sandboxAutoEnabledRef: React.MutableRefObject<boolean>;
  authorizedPluginPanels: readonly WorkspaceInspectorPanel[];
  inspectorMatchContext: WorkspaceInspectorMatchContext;
  studioConfig: StudioConfig;
  locale: StudioLocale;
  onAutoEnableSandbox: () => void;
  onSelectInspectorTab: (tab: string) => void;
}

/**
 * Tracks a monotonically increasing authorization generation whenever tenant/platform
 * permissions change, so scoped caches (live artifacts, pending deliveries, keepAlive panels)
 * evict immediately on permission revocation or escalation.
 */
export function useAuthGeneration(
  tenantPermissions: readonly string[],
  platformPermissions: readonly string[],
): number {
  const authGenSignature = useMemo(
    () => `${[...tenantPermissions].sort().join(',')}|${[...platformPermissions].sort().join(',')}`,
    [tenantPermissions, platformPermissions],
  );
  const [authGenState, setAuthGenState] = useState<{ sig: string; gen: number }>(() => ({
    sig: authGenSignature,
    gen: 1,
  }));
  const authGen = authGenState.sig === authGenSignature ? authGenState.gen : authGenState.gen + 1;
  useEffect(() => {
    setAuthGenState((prev) =>
      prev.sig === authGenSignature ? prev : { sig: authGenSignature, gen: prev.gen + 1 },
    );
  }, [authGenSignature]);
  return authGen;
}

/**
 * Owns workspace capability probes, auth/binding revision keys, keep-alive plugin panel
 * eviction lifecycle (Wave 4A `bindingRev` invariant), and intent-driven extension matching
 * (extracted from WorkspaceClient — P2-01).
 */
export function useWorkspaceCapabilities({
  tenantId,
  principalId,
  selectedSessionId,
  activeAppId,
  storageIdentity,
  entitlementVersion,
  tenantPermissions,
  platformPermissions,
  authGenOverride,
  effectiveInspectorTab,
  currentSessionErased,
  sandboxAllowed,
  sandboxAutoEnabledRef,
  authorizedPluginPanels,
  inspectorMatchContext,
  studioConfig,
  locale,
  onAutoEnableSandbox,
  onSelectInspectorTab,
}: UseWorkspaceCapabilitiesOptions) {
  const onAutoEnableSandboxRef = useRef(onAutoEnableSandbox);
  onAutoEnableSandboxRef.current = onAutoEnableSandbox;
  const onSelectInspectorTabRef = useRef(onSelectInspectorTab);
  onSelectInspectorTabRef.current = onSelectInspectorTab;

  // Probe sandbox reachability ONLY when current tenant/app policy explicitly allows Sandbox
  useEffect(() => {
    if (!sandboxAllowed || sandboxAutoEnabledRef.current) return;
    let cancelled = false;
    const ctrl = new AbortController();
    void apiJson<{ sandbox?: { configured?: boolean; reachable?: boolean } }>('/api/tenant/sandbox/capabilities', {
      signal: ctrl.signal,
    })
      .then((sbRes) => {
        if (cancelled || ctrl.signal.aborted) return;
        if (sbRes.ok && sbRes.data.sandbox?.configured && sbRes.data.sandbox?.reachable) {
          sandboxAutoEnabledRef.current = true;
          onAutoEnableSandboxRef.current();
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      safeAbort(ctrl);
    };
  }, [sandboxAllowed, storageIdentity, activeAppId, sandboxAutoEnabledRef]);

  const [mountedKeepAlivePanels, setMountedKeepAlivePanels] = useState<MountedKeepAlivePanel[]>([]);
  const mountedKeepAliveRef = useRef<MountedKeepAlivePanel[]>([]);
  mountedKeepAliveRef.current = mountedKeepAlivePanels;

  const authGenSignature = useMemo(
    () => `${[...tenantPermissions].sort().join(',')}|${[...platformPermissions].sort().join(',')}`,
    [tenantPermissions, platformPermissions],
  );
  const internalAuthGen = useAuthGeneration(tenantPermissions, platformPermissions);
  const authGen = authGenOverride ?? internalAuthGen;
  const authGenRef = useRef<{ sig: string; gen: number }>({ sig: authGenSignature, gen: authGen });
  authGenRef.current = { sig: authGenSignature, gen: authGen };

  const activePluginPanelId = effectiveInspectorTab.startsWith('panel:')
    ? effectiveInspectorTab.slice('panel:'.length)
    : null;

  const sandboxMountKey = buildSandboxMountKey({
    tenantId: tenantId || 'anon',
    principalId: principalId || 'anon',
    sessionId: selectedSessionId || '',
    appId: activeAppId,
    entitlementVersion,
    authGen,
  });

  // Security-boundary mount key (excludes sessionId so switching tasks within the same
  // tenant/principal/app/auth scope swaps session data cleanly without destroying DOM or flashing)
  const sandboxSecurityMountKey = buildSandboxMountKey({
    tenantId: tenantId || 'anon',
    principalId: principalId || 'anon',
    sessionId: '__tenant_scoped__',
    appId: activeAppId,
    entitlementVersion,
    authGen,
  });

  const currentBindingRev = entitlementVersion;

  // Reconcile keep-alive panels: retain within same (tenant, principal, session, bindingRev, authGen),
  // evict immediately on change / erasure / revoke (Wave 4A P2-09 Web invariant)
  useEffect(() => {
    const scope = {
      tenantId,
      principalId,
      appId: activeAppId,
      sessionId: selectedSessionId,
      bindingRev: currentBindingRev,
      authGen,
      erased: currentSessionErased,
    };
    const { mounted, evictedPanelIds } = reconcileKeepAlivePanels(mountedKeepAliveRef.current, {
      scope,
      authorizedPanels: [...authorizedPluginPanels],
      activePanelId: activePluginPanelId,
    });
    for (const evictedId of evictedPanelIds) {
      const panel = studioConfig.workspacePanels.find((p) => p.id === evictedId);
      try {
        panel?.onEvict?.();
      } catch {
        // Never allow panel cleanup errors to disrupt session switch or erasure
      }
    }
    const prevKeys = mountedKeepAliveRef.current.map((m) => m.keepAliveKey).join('|');
    const nextKeys = mounted.map((m) => m.keepAliveKey).join('|');
    if (prevKeys !== nextKeys) {
      setMountedKeepAlivePanels(mounted);
    }
  }, [
    tenantId,
    principalId,
    activeAppId,
    selectedSessionId,
    currentBindingRev,
    authGen,
    authGenSignature,
    currentSessionErased,
    authorizedPluginPanels,
    activePluginPanelId,
    studioConfig.workspacePanels,
  ]);

  // Evict all keep-alive panels immediately on component unmount (logout / navigation away)
  useEffect(() => {
    return () => {
      for (const entry of mountedKeepAliveRef.current) {
        const panel = studioConfig.workspacePanels.find((p) => p.id === entry.panelId);
        try {
          panel?.onEvict?.();
        } catch {
          // ignore
        }
      }
    };
  }, [studioConfig.workspacePanels]);

  // Intent-driven panel matching over minimal enum-only metadata (zero raw stdout/commands/secrets)
  const intentMatchedPluginPanel = useMemo(() => {
    if (authorizedPluginPanels.length === 0) return null;
    return selectIntentMatchedPanel([...authorizedPluginPanels], inspectorMatchContext);
  }, [authorizedPluginPanels, inspectorMatchContext]);

  const matchedExtensionPanelTab = useMemo(() => {
    if (!intentMatchedPluginPanel) return null;
    return {
      tabId: `panel:${intentMatchedPluginPanel.id}` as WorkspaceInspectorTabId,
      label: resolveLocalizedText(intentMatchedPluginPanel.label, locale),
    };
  }, [intentMatchedPluginPanel, locale]);

  const lastAutoMatchedPanelRef = useRef<string | null>(null);
  useEffect(() => {
    if (!intentMatchedPluginPanel) {
      lastAutoMatchedPanelRef.current = null;
      return;
    }
    if (lastAutoMatchedPanelRef.current === intentMatchedPluginPanel.id) return;
    lastAutoMatchedPanelRef.current = intentMatchedPluginPanel.id;
    onSelectInspectorTabRef.current(`panel:${intentMatchedPluginPanel.id}`);
  }, [intentMatchedPluginPanel]);

  return {
    mountedKeepAlivePanels,
    authGen,
    authGenRef,
    currentBindingRev,
    sandboxMountKey,
    sandboxSecurityMountKey,
    intentMatchedPluginPanel,
    matchedExtensionPanelTab,
  };
}
