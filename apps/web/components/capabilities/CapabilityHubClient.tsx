'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Link from 'next/link';
import {
  ArrowLeft,
  Blocks,
  Box,
  Cpu,
  Plus,
  Puzzle,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Wrench,
} from 'lucide-react';
import studioConfig from '@/studio.config';
import { resolveLocalizedText } from '@/plugins/registry';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { NativeSelect } from '@/components/ui/select';
import {
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar';
import { UserAccountMenu } from '@/components/navigation/UserAccountMenu';

type CatalogState =
  | 'dependencies_satisfied'
  | 'discoverable'
  | 'requires_config_or_approval'
  | 'temporarily_unavailable';

type HubTab = 'skills' | 'tools' | 'sandboxes' | 'extensions';

interface CatalogResponse {
  tenant_id: string;
  principal_id: string;
  read_only: boolean;
  synchronous_remote_probes: boolean;
  sections: {
    skills: {
      authorized: boolean;
      separation_policy: string;
      governed_packages: Array<{
        name: string;
        version: string;
        description: string;
        requires: string[];
        source_kind: string;
        catalog_state: CatalogState;
        missing_dependencies: string[];
      }>;
    };
    tools_and_integrations: {
      authorized: boolean;
      deduplicated_mcp_projection: boolean;
      entries: Array<{
        id: string;
        name: string;
        version: string;
        description: string;
        source_kind: string;
        exposure_channels: string[];
        state: string;
        catalog_state: CatalogState;
        risk_tier: string;
      }>;
    };
    sandboxes: {
      authorized: boolean;
      connections: Array<{
        connection_id: string;
        version: number;
        adapter_kind: string;
        guarantee_tier: string;
        endpoint_fencing_proven: boolean;
        approved_profiles: string[];
        state: string;
        health_status: string;
        health_checked_at: number | null;
        catalog_state: CatalogState;
        qualification_level: string;
        admission_reason: string;
      }>;
      default_provider: {
        provider_name: string;
        adapter_kind: string;
        configured: boolean;
        catalog_state: CatalogState;
        health_status: string;
        note: string;
      } | null;
      profiles: Array<{
        alias: string;
        canonical_ref: string;
        classification: string;
        default_enabled: boolean;
        required_permissions: string[];
        requires_base_workspace: boolean;
        catalog_state: CatalogState;
      }>;
    };
  };
}

function stateBadgeClass(state: CatalogState): string {
  switch (state) {
    case 'dependencies_satisfied':
      return 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300';
    case 'discoverable':
      return 'border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300';
    case 'requires_config_or_approval':
      return 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300';
    case 'temporarily_unavailable':
      return 'border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300';
  }
}

export interface CapabilityHubClientProps {
  sessionInfo: SessionInfoResponse;
  onRefreshSession: () => Promise<void>;
  onLogout: () => Promise<void>;
}

export function CapabilityHubClient({
  sessionInfo,
  onRefreshSession,
  onLogout,
}: CapabilityHubClientProps) {
  const { t, locale } = useI18n();
  const [activeTab, setActiveTab] = useState<HubTab>('sandboxes');
  const [statusFilter, setStatusFilter] = useState<'all' | CatalogState>('all');
  const [query, setQuery] = useState('');
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [secretMeta, setSecretMeta] = useState<Array<{ logical_secret_id: string; service_identity: string; purpose: string }>>([]);
  const [showConnectForm, setShowConnectForm] = useState(false);
  const [connForm, setConnForm] = useState({
    connection_id: '',
    adapter_kind: 'neutral_http',
    endpoint_url: '',
    service_identity: '',
    logical_secret_id: '',
    approved_profiles: ['workspace', 'exec'],
  });
  const [actionBusy, setActionBusy] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<{ ok: boolean; text: string } | null>(null);

  const identityKey = `${sessionInfo.session?.tenantId ?? ''}:${sessionInfo.session?.principalId ?? ''}:${(
    sessionInfo.tenantPermissions ?? []
  )
    .slice()
    .sort()
    .join(',')}`;

  const authorizedPerms = useMemo(
    () => new Set([...(sessionInfo.tenantPermissions ?? []), ...(sessionInfo.platformPermissions ?? [])]),
    [sessionInfo.tenantPermissions, sessionInfo.platformPermissions],
  );
  const canManageSandboxes =
    authorizedPerms.has('sandbox:provider:manage') ||
    ((sessionInfo.tenantPermissions?.length ?? 0) === 0 && sessionInfo.authenticated);

  const activeIdentityRef = useRef(identityKey);
  const abortControllerRef = useRef<AbortController | null>(null);
  activeIdentityRef.current = identityKey;

  const loadCatalog = useCallback(async () => {
    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;
    const reqIdentity = activeIdentityRef.current;
    setLoading(true);
    setError(null);
    try {
      const res = await apiJson<CatalogResponse>('/api/tenant/capabilities/catalog', { signal: controller.signal });
      if (controller.signal.aborted || activeIdentityRef.current !== reqIdentity) return;
      if (res.ok) {
        setCatalog(res.data);
      } else {
        // P2-06: Clear stale catalog immediately on 403/error so revoked principals never see old entries
        setCatalog(null);
        setError(res.error || t('capabilities.loadError'));
      }
    } catch (err) {
      if (controller.signal.aborted || activeIdentityRef.current !== reqIdentity) return;
      setCatalog(null);
      setError(err instanceof Error ? err.message : t('capabilities.loadError'));
    } finally {
      if (!controller.signal.aborted && activeIdentityRef.current === reqIdentity) {
        setLoading(false);
      }
    }
  }, [t]);

  useEffect(() => {
    // Clear stale catalog on identity/permission change and cancel any in-flight manual or auto fetch
    setCatalog(null);
    setSecretMeta([]);
    void loadCatalog();
    if (canManageSandboxes) {
      void apiJson<{ secrets: Array<{ logical_secret_id: string; service_identity: string; purpose: string }> }>(
        '/api/tenant/sandbox/secrets',
      ).then((res) => {
        if (res.ok) setSecretMeta(res.data.secrets ?? []);
      });
    }
    return () => {
      abortControllerRef.current?.abort();
    };
  }, [identityKey, loadCatalog, canManageSandboxes]);

  const handleSaveConnection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sessionInfo.csrfToken || !canManageSandboxes) return;
    setActionBusy('create');
    setActionMsg(null);
    try {
      const res = await apiJson('/api/tenant/sandbox/connections', {
        method: 'POST',
        csrfToken: sessionInfo.csrfToken,
        body: {
          connection_id: connForm.connection_id.trim(),
          adapter_kind: connForm.adapter_kind,
          endpoint_url: connForm.endpoint_url.trim(),
          logical_secret_id: connForm.logical_secret_id.trim() || null,
          approved_profiles: connForm.approved_profiles,
        },
      });
      if (!res.ok) {
        setActionMsg({ ok: false, text: res.error || t('capabilities.sandboxes.saveFailed') });
      } else {
        setActionMsg({ ok: true, text: t('capabilities.sandboxes.savedDraft') });
        setShowConnectForm(false);
        setConnForm({
          connection_id: '',
          adapter_kind: 'neutral_http',
          endpoint_url: '',
          service_identity: '',
          logical_secret_id: '',
          approved_profiles: ['workspace', 'exec'],
        });
        await loadCatalog();
      }
    } finally {
      setActionBusy(null);
    }
  };

  const handleProbeConnection = async (connId: string) => {
    if (!sessionInfo.csrfToken || !canManageSandboxes) return;
    setActionBusy(`probe:${connId}`);
    setActionMsg(null);
    try {
      const res = await apiJson<{ ctk_report?: { all_required_passed?: boolean; error?: string } }>(
        `/api/tenant/sandbox/connections/${encodeURIComponent(connId)}/probe`,
        {
          method: 'POST',
          csrfToken: sessionInfo.csrfToken,
          body: { apply_ctk_evidence: true },
        },
      );
      if (!res.ok) {
        setActionMsg({ ok: false, text: res.error || t('capabilities.sandboxes.probeFailed') });
      } else {
        const passed = Boolean(res.data.ctk_report?.all_required_passed);
        setActionMsg({
          ok: passed,
          text: passed
            ? t('capabilities.sandboxes.probePassed', { id: connId })
            : `${t('capabilities.sandboxes.probeIncomplete', { id: connId })}${res.data.ctk_report?.error ? `: ${res.data.ctk_report.error}` : ''}`,
        });
        await loadCatalog();
      }
    } finally {
      setActionBusy(null);
    }
  };

  const handleTransitionConnection = async (connId: string, newState: string, expectedVersion: number) => {
    if (!sessionInfo.csrfToken || !canManageSandboxes) return;
    setActionBusy(`state:${connId}:${newState}`);
    setActionMsg(null);
    try {
      const res = await apiJson(`/api/tenant/sandbox/connections/${encodeURIComponent(connId)}/state`, {
        method: 'POST',
        csrfToken: sessionInfo.csrfToken,
        body: {
          state: newState,
          expected_version: expectedVersion,
          tenant_explicit_grant: newState === 'active',
        },
      });
      if (!res.ok) {
        setActionMsg({ ok: false, text: res.error || t('capabilities.sandboxes.stateFailed') });
      } else {
        setActionMsg({ ok: true, text: t('capabilities.sandboxes.stateUpdated', { id: connId, state: newState }) });
        await loadCatalog();
      }
    } finally {
      setActionBusy(null);
    }
  };

  const q = query.trim().toLowerCase();
  const matchesState = useCallback(
    (s: CatalogState) => statusFilter === 'all' || statusFilter === s,
    [statusFilter],
  );
  const matchesText = useCallback(
    (...fields: Array<string | undefined | null>) => {
      if (!q) return true;
      return fields.some((f) => (f ?? '').toLowerCase().includes(q));
    },
    [q],
  );

  const stateLabel = (s: CatalogState) => t(`capabilities.state.${s}` as Parameters<typeof t>[0]);

  const filteredConnections = useMemo(() => {
    const items = catalog?.sections.sandboxes.connections ?? [];
    return items.filter(
      (c) =>
        matchesState(c.catalog_state) &&
        matchesText(c.connection_id, c.adapter_kind, c.guarantee_tier, c.health_status, ...c.approved_profiles),
    );
  }, [catalog, matchesState, matchesText]);

  const filteredProfiles = useMemo(() => {
    const items = catalog?.sections.sandboxes.profiles ?? [];
    return items.filter(
      (p) => matchesState(p.catalog_state) && matchesText(p.alias, p.canonical_ref, p.classification),
    );
  }, [catalog, matchesState, matchesText]);

  const filteredTools = useMemo(() => {
    const items = catalog?.sections.tools_and_integrations.entries ?? [];
    return items.filter(
      (item) => matchesState(item.catalog_state) && matchesText(item.id, item.name, item.description, item.risk_tier),
    );
  }, [catalog, matchesState, matchesText]);

  const filteredBackendSkills = useMemo(() => {
    const items = catalog?.sections.skills.governed_packages ?? [];
    return items.filter(
      (item) => matchesState(item.catalog_state) && matchesText(item.name, item.version, item.description, ...item.requires),
    );
  }, [catalog, matchesState, matchesText]);

  const filteredUiTemplates = useMemo(() => {
    return studioConfig.skills.filter((sk) => {
      const title = resolveLocalizedText(sk.name, locale);
      const summary = resolveLocalizedText(sk.description, locale);
      return (
        matchesState('discoverable') &&
        matchesText(sk.id, sk.slashCommand, title, summary, sk.category)
      );
    });
  }, [locale, matchesState, matchesText]);

  const filteredPlugins = useMemo(() => {
    // P1-09: Filter plugin panels and nav entries strictly by current principal's authorized permissions
    return studioConfig.plugins
      .map((pl) => {
        const allowedPanels = (pl.workspacePanels ?? []).filter((p) => authorizedPerms.has(p.permission));
        const allowedNav = (pl.nav ?? []).filter((n) => !n.permission || authorizedPerms.has(n.permission));
        const hasDeclaredRestrictedSurface =
          (pl.workspacePanels?.length ?? 0) > 0 || (pl.nav?.length ?? 0) > 0;
        const hasPublicSurface =
          (pl.skills?.length ?? 0) > 0 ||
          Object.keys(pl.toolResultRenderers ?? {}).length > 0 ||
          (pl.artifactRenderers?.length ?? 0) > 0;
        if (hasDeclaredRestrictedSurface && allowedPanels.length === 0 && allowedNav.length === 0 && !hasPublicSurface) {
          return null;
        }
        return {
          plugin: pl,
          allowedPanelsCount: allowedPanels.length,
        };
      })
      .filter((entry): entry is NonNullable<typeof entry> => entry !== null)
      .filter(({ plugin }) => matchesText(plugin.id, plugin.name, plugin.description));
  }, [authorizedPerms, matchesText]);

  const tabs: Array<{ id: HubTab; label: string; icon: React.ReactNode }> = [
    { id: 'sandboxes', label: t('capabilities.tab.sandboxes'), icon: <Cpu className="size-4" /> },
    { id: 'tools', label: t('capabilities.tab.tools'), icon: <Wrench className="size-4" /> },
    { id: 'skills', label: t('capabilities.tab.skills'), icon: <Sparkles className="size-4" /> },
    { id: 'extensions', label: t('capabilities.tab.extensions'), icon: <Puzzle className="size-4" /> },
  ];

  return (
    <div className="flex h-full min-h-0 w-full flex-1 bg-sidebar">
      {/* Left Navigation Sidebar (shadcn sidebar-08 inset style) */}
      <aside className="hidden w-60 shrink-0 flex-col bg-sidebar p-2 md:flex">
        <SidebarHeader className="px-1">
          <div className="flex items-center gap-2 px-2 py-1 text-xs font-semibold text-sidebar-foreground">
            <Blocks className="size-4 text-primary" />
            <span>{t('capabilities.title')}</span>
          </div>
        </SidebarHeader>

        <SidebarContent className="px-1">
          <SidebarMenu>
            {tabs.map((tab) => (
              <SidebarMenuItem key={tab.id}>
                <SidebarMenuButton isActive={activeTab === tab.id} onClick={() => setActiveTab(tab.id)}>
                  {tab.icon}
                  <span>{tab.label}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>

          <div className="mt-4 border-t border-sidebar-border/60 pt-3">
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton asChild>
                  <Link href="/workspace">
                    <ArrowLeft className="size-4" />
                    <span>{t('capabilities.backToWorkspace')}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </div>
        </SidebarContent>

        <SidebarFooter className="mt-auto border-t border-sidebar-border/60 px-1 pt-2 pb-0.5">
          <UserAccountMenu
            sessionInfo={sessionInfo}
            variant="sidebar"
            onRefreshSession={onRefreshSession}
            onLogout={onLogout}
          />
        </SidebarFooter>
      </aside>

      {/* Main Inset Content Surface */}
      <SidebarInset className="m-0 min-h-0 flex-1 overflow-y-auto md:m-2 md:rounded-xl md:border md:shadow-xs">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-5 py-6 sm:px-8">
          {/* Header */}
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="text-2xl font-semibold tracking-tight">{t('capabilities.title')}</h1>
                <Badge variant="outline" className="border-emerald-500/30 bg-emerald-500/10 text-[11px] text-emerald-700 dark:text-emerald-300">
                  {t('capabilities.readOnlyBadge')}
                </Badge>
              </div>
              <p className="max-w-2xl text-sm text-muted-foreground">{t('capabilities.subtitle')}</p>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => void loadCatalog()}
              disabled={loading}
              className="gap-1.5"
            >
              <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
              <span>{t('common.refresh')}</span>
            </Button>
          </div>

          {/* Mobile Tabs + Search + Status Filters */}
          <div className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-2">
              {tabs.map((tab) => (
                <Button
                  key={tab.id}
                  type="button"
                  size="sm"
                  variant={activeTab === tab.id ? 'default' : 'outline'}
                  onClick={() => setActiveTab(tab.id)}
                  className="gap-1.5"
                >
                  {tab.icon}
                  <span>{tab.label}</span>
                </Button>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-1.5">
                {(
                  [
                    ['all', t('capabilities.filter.all')],
                    ['dependencies_satisfied', t('capabilities.filter.ready')],
                    ['discoverable', t('capabilities.filter.discoverable')],
                    ['requires_config_or_approval', t('capabilities.filter.needsConfig')],
                    ['temporarily_unavailable', t('capabilities.filter.unavailable')],
                  ] as const
                ).map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setStatusFilter(key)}
                    className={cn(
                      'rounded-full border px-3 py-1 text-xs font-medium transition-colors',
                      statusFilter === key
                        ? 'border-primary bg-primary/10 text-foreground'
                        : 'border-border bg-background text-muted-foreground hover:text-foreground',
                    )}
                  >
                    {label}
                  </button>
                ))}
              </div>
              <div className="relative w-full sm:w-72">
                <Search className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-muted-foreground" />
                <Input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={t('capabilities.searchPlaceholder')}
                  className="h-8 pl-8 text-xs"
                />
              </div>
            </div>
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
              <ShieldAlert className="size-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* TAB 1: Sandboxes */}
          {activeTab === 'sandboxes' && (
            <div className="space-y-6">
              {catalog && !catalog.sections.sandboxes.authorized ? (
                <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                  {t('capabilities.sectionRestricted')}
                </div>
              ) : (
                <>
                  <section className="space-y-3">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h2 className="text-base font-semibold">{t('capabilities.sandboxes.connectionsHeading')}</h2>
                        <p className="text-xs text-muted-foreground">{t('capabilities.sandboxes.connectionsDesc')}</p>
                      </div>
                      {canManageSandboxes && (
                        <Button
                          type="button"
                          size="sm"
                          variant={showConnectForm ? 'outline' : 'default'}
                          onClick={() => setShowConnectForm((v) => !v)}
                          className="gap-1.5"
                        >
                          <Plus className="size-3.5" />
                          <span>{t('capabilities.sandboxes.addConnection')}</span>
                        </Button>
                      )}
                    </div>

                    {actionMsg && (
                      <div
                        className={cn(
                          'rounded-lg border px-3.5 py-2 text-xs',
                          actionMsg.ok
                            ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-800 dark:text-emerald-200'
                            : 'border-destructive/30 bg-destructive/10 text-destructive',
                        )}
                      >
                        {actionMsg.text}
                      </div>
                    )}

                    {canManageSandboxes && showConnectForm && (
                      <form onSubmit={(e) => void handleSaveConnection(e)} className="grid gap-3 rounded-xl border bg-card p-4 shadow-xs sm:grid-cols-2">
                        <div className="space-y-1">
                          <label className="text-xs font-medium">{t('capabilities.sandboxes.fieldId')}</label>
                          <Input
                            required
                            value={connForm.connection_id}
                            onChange={(e) => setConnForm((f) => ({ ...f, connection_id: e.target.value }))}
                            placeholder="my-sandbox-prod"
                            className="h-8 text-xs"
                          />
                        </div>
                        <div className="space-y-1">
                          <label className="text-xs font-medium">{t('capabilities.sandboxes.fieldAdapter')}</label>
                          <NativeSelect
                            value={connForm.adapter_kind}
                            onChange={(e) => setConnForm((f) => ({ ...f, adapter_kind: e.target.value }))}
                            className="h-8 w-full text-xs"
                          >
                            <option value="neutral_http">Neutral HTTP Sandbox</option>
                            <option value="shell_echo_provider">Shell Echo Provider</option>
                          </NativeSelect>
                        </div>
                        <div className="space-y-1">
                          <label className="text-xs font-medium">{t('capabilities.sandboxes.fieldEndpoint')}</label>
                          <Input
                            required
                            value={connForm.endpoint_url}
                            onChange={(e) => setConnForm((f) => ({ ...f, endpoint_url: e.target.value }))}
                            placeholder="https://sandbox.example.com"
                            className="h-8 text-xs"
                          />
                        </div>
                        <div className="space-y-1">
                          <label className="text-xs font-medium">{t('capabilities.sandboxes.fieldSecret')}</label>
                          {secretMeta.length > 0 ? (
                            <NativeSelect
                              value={connForm.logical_secret_id}
                              onChange={(e) => setConnForm((f) => ({ ...f, logical_secret_id: e.target.value }))}
                              className="h-8 w-full text-xs"
                            >
                              <option value="">{t('capabilities.sandboxes.noSecret')}</option>
                              {secretMeta
                                .filter((s) => s.purpose === 'sandbox_api')
                                .map((s) => (
                                  <option key={s.logical_secret_id} value={s.logical_secret_id}>
                                    {s.logical_secret_id} ({s.service_identity})
                                  </option>
                                ))}
                            </NativeSelect>
                          ) : (
                            <Input
                              value={connForm.logical_secret_id}
                              onChange={(e) => setConnForm((f) => ({ ...f, logical_secret_id: e.target.value }))}
                              placeholder="logical-secret-id (optional)"
                              className="h-8 text-xs"
                            />
                          )}
                        </div>
                        <div className="flex items-center justify-end gap-2 sm:col-span-2">
                          <Button type="button" size="sm" variant="ghost" onClick={() => setShowConnectForm(false)}>
                            {t('common.cancel')}
                          </Button>
                          <Button type="submit" size="sm" disabled={actionBusy !== null}>
                            {t('capabilities.sandboxes.saveDraftBtn')}
                          </Button>
                        </div>
                      </form>
                    )}

                    {catalog?.sections.sandboxes.default_provider && filteredConnections.length === 0 && (
                      <div className="rounded-xl border bg-card p-4 shadow-2xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <Box className="size-4 text-primary" />
                            <span className="text-sm font-semibold">
                              {catalog.sections.sandboxes.default_provider.provider_name}
                            </span>
                            <Badge variant="outline" className="text-[11px]">
                              {catalog.sections.sandboxes.default_provider.adapter_kind}
                            </Badge>
                          </div>
                          <Badge
                            variant="outline"
                            className={cn('text-[11px]', stateBadgeClass(catalog.sections.sandboxes.default_provider.catalog_state))}
                          >
                            {stateLabel(catalog.sections.sandboxes.default_provider.catalog_state)}
                          </Badge>
                        </div>
                        <p className="mt-2 text-xs text-muted-foreground">
                          {catalog.sections.sandboxes.default_provider.note}
                        </p>
                      </div>
                    )}

                    {filteredConnections.length > 0 && (
                      <div className="grid gap-3 md:grid-cols-2">
                        {filteredConnections.map((conn) => (
                          <div key={conn.connection_id} className="flex flex-col gap-2.5 rounded-xl border bg-card p-4 shadow-2xs">
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <div className="text-sm font-semibold">{conn.connection_id}</div>
                                <div className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                                  {conn.adapter_kind} · {conn.guarantee_tier} · v{conn.version}
                                </div>
                              </div>
                              <Badge variant="outline" className={cn('text-[11px]', stateBadgeClass(conn.catalog_state))}>
                                {stateLabel(conn.catalog_state)}
                              </Badge>
                            </div>
                            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                              <Badge
                                variant="outline"
                                className={
                                  conn.endpoint_fencing_proven
                                    ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
                                    : 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300'
                                }
                              >
                                {conn.endpoint_fencing_proven ? (
                                  <ShieldCheck className="mr-1 size-3" />
                                ) : (
                                  <ShieldAlert className="mr-1 size-3" />
                                )}
                                {conn.endpoint_fencing_proven
                                  ? t('capabilities.sandboxes.fencingProven')
                                  : t('capabilities.sandboxes.fencingUnproven')}
                              </Badge>
                              <Badge variant="secondary" className="text-[11px]">
                                health: {conn.health_status}
                              </Badge>
                              <Badge variant="outline" className="text-[11px]">
                                {conn.qualification_level}
                              </Badge>
                            </div>
                            {conn.approved_profiles.length > 0 && (
                              <div className="flex flex-wrap gap-1 pt-1">
                                {conn.approved_profiles.map((prof) => (
                                  <span
                                    key={prof}
                                    className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground"
                                  >
                                    {prof}
                                  </span>
                                ))}
                              </div>
                            )}
                            {canManageSandboxes && (
                              <div className="mt-1 flex flex-wrap items-center gap-1.5 border-t border-border/60 pt-2.5">
                                <Button
                                  type="button"
                                  size="xs"
                                  variant="outline"
                                  disabled={actionBusy !== null}
                                  onClick={() => void handleProbeConnection(conn.connection_id)}
                                >
                                  {actionBusy === `probe:${conn.connection_id}`
                                    ? t('common.loading')
                                    : t('capabilities.sandboxes.probeBtn')}
                                </Button>
                                {conn.state !== 'active' && (
                                  <Button
                                    type="button"
                                    size="xs"
                                    disabled={actionBusy !== null || !conn.endpoint_fencing_proven}
                                    onClick={() =>
                                      void handleTransitionConnection(conn.connection_id, 'active', conn.version)
                                    }
                                  >
                                    {t('capabilities.sandboxes.activateBtn')}
                                  </Button>
                                )}
                                {conn.state === 'active' && (
                                  <Button
                                    type="button"
                                    size="xs"
                                    variant="outline"
                                    disabled={actionBusy !== null}
                                    onClick={() =>
                                      void handleTransitionConnection(conn.connection_id, 'draining', conn.version)
                                    }
                                  >
                                    {t('capabilities.sandboxes.drainBtn')}
                                  </Button>
                                )}
                                {conn.state !== 'disabled' && conn.state !== 'archived' && (
                                  <Button
                                    type="button"
                                    size="xs"
                                    variant="ghost"
                                    disabled={actionBusy !== null}
                                    onClick={() =>
                                      void handleTransitionConnection(conn.connection_id, 'disabled', conn.version)
                                    }
                                  >
                                    {t('common.disable')}
                                  </Button>
                                )}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </section>

                  <section className="space-y-3">
                    <div>
                      <h2 className="text-base font-semibold">{t('capabilities.sandboxes.profilesHeading')}</h2>
                      <p className="text-xs text-muted-foreground">{t('capabilities.sandboxes.profilesDesc')}</p>
                    </div>
                    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                      {filteredProfiles.map((prof) => (
                        <div key={prof.canonical_ref} className="flex flex-col gap-2 rounded-xl border bg-card p-3.5 shadow-2xs">
                          <div className="flex items-start justify-between gap-2">
                            <span className="text-sm font-semibold">{prof.alias}</span>
                            <Badge variant="outline" className={cn('text-[10px]', stateBadgeClass(prof.catalog_state))}>
                              {stateLabel(prof.catalog_state)}
                            </Badge>
                          </div>
                          <div className="truncate font-mono text-[11px] text-muted-foreground">
                            {prof.canonical_ref}
                          </div>
                          <div className="flex flex-wrap items-center gap-1 pt-1">
                            {!prof.default_enabled && (
                              <Badge variant="outline" className="border-amber-500/30 bg-amber-500/10 text-[10px] text-amber-700 dark:text-amber-300">
                                {t('capabilities.sandboxes.experimental')}
                              </Badge>
                            )}
                            {prof.required_permissions.map((perm) => (
                              <span key={perm} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                                {perm}
                              </span>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  </section>
                </>
              )}
            </div>
          )}

          {/* TAB 2: Tools & Integrations */}
          {activeTab === 'tools' && (
            <section className="space-y-3">
              <div>
                <h2 className="text-base font-semibold">{t('capabilities.tools.heading')}</h2>
                <p className="text-xs text-muted-foreground">{t('capabilities.tools.desc')}</p>
              </div>
              {catalog && !catalog.sections.tools_and_integrations.authorized ? (
                <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                  {t('capabilities.sectionRestricted')}
                </div>
              ) : filteredTools.length === 0 ? (
                <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                  {t('capabilities.empty')}
                </div>
              ) : (
                <div className="grid gap-3 md:grid-cols-2">
                  {filteredTools.map((tool) => (
                    <div key={tool.id} className="flex flex-col gap-2 rounded-xl border bg-card p-4 shadow-2xs">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-sm font-semibold">{tool.name}</div>
                          <div className="font-mono text-[11px] text-muted-foreground">
                            {tool.id} {tool.version ? `· v${tool.version}` : ''}
                          </div>
                        </div>
                        <Badge variant="outline" className={cn('text-[11px]', stateBadgeClass(tool.catalog_state))}>
                          {stateLabel(tool.catalog_state)}
                        </Badge>
                      </div>
                      {tool.description && <p className="text-xs text-muted-foreground">{tool.description}</p>}
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {tool.exposure_channels.map((ch) => (
                          <Badge key={ch} variant="secondary" className="text-[10px]">
                            {ch}
                          </Badge>
                        ))}
                        <Badge variant="outline" className="text-[10px]">
                          {tool.risk_tier}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          {/* TAB 3: Skills (Strictly separated Backend SkillPackageRevision vs Frontend WorkspaceSkill) */}
          {activeTab === 'skills' && (
            <div className="space-y-6">
              <section className="space-y-3">
                <div>
                  <h2 className="text-base font-semibold">{t('capabilities.skills.governedHeading')}</h2>
                  <p className="text-xs text-muted-foreground">{t('capabilities.skills.governedDesc')}</p>
                </div>
                {catalog && !catalog.sections.skills.authorized ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.sectionRestricted')}
                  </div>
                ) : filteredBackendSkills.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.empty')}
                  </div>
                ) : (
                  <div className="grid gap-3 md:grid-cols-2">
                    {filteredBackendSkills.map((pkg) => (
                      <div key={`${pkg.name}@${pkg.version}`} className="flex flex-col gap-2 rounded-xl border bg-card p-4 shadow-2xs">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <div className="text-sm font-semibold">{pkg.name}</div>
                            <div className="font-mono text-[11px] text-muted-foreground">
                              v{pkg.version} · {pkg.source_kind}
                            </div>
                          </div>
                          <Badge variant="outline" className={cn('text-[11px]', stateBadgeClass(pkg.catalog_state))}>
                            {stateLabel(pkg.catalog_state)}
                          </Badge>
                        </div>
                        <p className="text-xs text-muted-foreground">{pkg.description}</p>
                        {pkg.requires.length > 0 && (
                          <div className="flex flex-wrap gap-1 pt-1">
                            {pkg.requires.map((req) => (
                              <span key={req} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                                {req}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </section>

              <section className="space-y-3">
                <div>
                  <h2 className="text-base font-semibold">{t('capabilities.skills.templatesHeading')}</h2>
                  <p className="text-xs text-muted-foreground">{t('capabilities.skills.templatesDesc')}</p>
                </div>
                {filteredUiTemplates.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.empty')}
                  </div>
                ) : (
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {filteredUiTemplates.map((sk) => (
                      <div key={sk.id} className="flex flex-col justify-between gap-3 rounded-xl border bg-card p-4 shadow-2xs">
                        <div className="space-y-1.5">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-sm font-semibold">{resolveLocalizedText(sk.name, locale)}</span>
                            <Badge variant="outline" className="font-mono text-[10px]">
                              {sk.slashCommand}
                            </Badge>
                          </div>
                          <p className="text-xs text-muted-foreground">{resolveLocalizedText(sk.description, locale)}</p>
                        </div>
                        <div className="flex items-center justify-between pt-1">
                          <Badge variant="secondary" className="text-[10px]">
                            {sk.category}
                          </Badge>
                          <Link
                            href="/workspace"
                            className="text-xs font-medium text-primary hover:underline"
                          >
                            {t('capabilities.skills.openInWorkspace')}
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </div>
          )}

          {/* TAB 4: Extensions */}
          {activeTab === 'extensions' && (
            <section className="space-y-3">
              <div>
                <h2 className="text-base font-semibold">{t('capabilities.extensions.heading')}</h2>
                <p className="text-xs text-muted-foreground">{t('capabilities.extensions.desc')}</p>
              </div>
              {filteredPlugins.length === 0 ? (
                <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                  {t('capabilities.empty')}
                </div>
              ) : (
                <div className="grid gap-3 md:grid-cols-2">
                  {filteredPlugins.map(({ plugin: pl, allowedPanelsCount }) => (
                    <div key={pl.id} className="flex flex-col gap-2 rounded-xl border bg-card p-4 shadow-2xs">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-sm font-semibold">{pl.name}</div>
                          <div className="font-mono text-[11px] text-muted-foreground">{pl.id}</div>
                        </div>
                        <Badge variant="outline" className={cn('text-[11px]', stateBadgeClass('discoverable'))}>
                          {stateLabel('discoverable')}
                        </Badge>
                      </div>
                      {pl.description && <p className="text-xs text-muted-foreground">{pl.description}</p>}
                      <div className="flex flex-wrap gap-1.5 pt-1 text-[10px]">
                        <Badge variant="secondary">skills: {pl.skills?.length ?? 0}</Badge>
                        <Badge variant="secondary">
                          renderers: {Object.keys(pl.toolResultRenderers ?? {}).length + (pl.artifactRenderers?.length ?? 0)}
                        </Badge>
                        <Badge variant="secondary">panels: {allowedPanelsCount}</Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}
        </div>
      </SidebarInset>
    </div>
  );
}
