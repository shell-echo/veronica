import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router';
import {
  ArrowLeft,
  Blocks,
  BookOpen,
  Box,
  ExternalLink,
  FolderArchive,
  Puzzle,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Wrench,
} from 'lucide-react';
import studioConfig from '@/studio.config';
import { resolveLocalizedText, type SkillCategory } from '@/plugins/registry';
import { canAccessTenantConsole, useShellConfig } from '@/lib/shellConfig';
import { prefetchSpaPlane } from '@/lib/prefetchSpaPlane';
import { handleSpaPlaneAnchorClick } from '@/lib/spaPlaneHost';
import { apiJson, safeAbort, type SessionInfoResponse } from '@/lib/studioApi';
import { type CapabilityUiPolicy } from '@/lib/workspace/inspectorPanels';
import { useI18n } from '@/lib/i18n/I18nProvider';
import {
  resolveCatalogNoteText,
  resolveExtensionDisplay,
  resolveGovernedModuleDisplay,
  resolveSandboxProfileDisplay,
  resolveSkillPackageDisplay,
  type CatalogLocalizedText,
} from '@/lib/i18n/catalogLabels';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { NativeSelect } from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import {
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar';
import {
  CapabilityDetailDialog,
  formatCapabilityTag,
  type CapabilityDetailItem,
} from '@/components/capabilities/CapabilityDetailDialog';
import {
  type ActiveTenantExtensionEntry,
  type ActiveTenantSkillEntry,
  type DeclarativeExtensionSpec,
  type TenantCapabilityDefinitionsResponse,
  type TenantSkillSpec,
} from '@/lib/capabilities/runtimeCatalog';
import { UserAccountMenu } from '@/components/navigation/UserAccountMenu';
import {
  CapabilityProfileIcon,
  ExtensionVisualIcon,
  GovernedModuleIcon,
  SkillVisualIcon,
} from '@/components/ui/semanticIcons';

type HubTab = 'tools' | 'skills' | 'extensions';

type CatalogState =
  | 'dependencies_satisfied'
  | 'discoverable'
  | 'requires_config_or_approval'
  | 'temporarily_unavailable';

interface CatalogResponse {
  tenant_id: string;
  principal_id: string;
  read_only: boolean;
  synchronous_remote_probes: boolean;
  entitlement_enforced?: boolean;
  ui_policy?: CapabilityUiPolicy;
  sections: {
    skills: {
      authorized: boolean;
      separation_policy: string;
      governed_packages: Array<{
        name: string;
        version: string;
        description: string;
        display_name?: CatalogLocalizedText;
        display_name_i18n?: CatalogLocalizedText;
        description_i18n?: CatalogLocalizedText;
        requires: string[];
        missing_dependencies?: string[];
        source_kind: string;
        catalog_state: CatalogState;
      }>;
      tenant_skills?: ActiveTenantSkillEntry[];
    };
    extensions?: {
      authorized: boolean;
      source_kind: string;
      tenant_extensions?: ActiveTenantExtensionEntry[];
    };
    tools_and_integrations: {
      authorized: boolean;
      deduplicated_mcp_projection: boolean;
      entries: Array<{
        id: string;
        name: string;
        version: string;
        description: string;
        display_name?: CatalogLocalizedText;
        display_name_i18n?: CatalogLocalizedText;
        description_i18n?: CatalogLocalizedText;
        source_kind: string;
        exposure_channels: string[];
        state: string;
        catalog_state: CatalogState;
        risk_tier: string;
      }>;
    };
    sandboxes: {
      authorized: boolean;
      sandbox_enabled?: boolean;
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
        note_code?: string;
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

function CatalogCardGridSkeleton({ cols = 2, count = 4 }: { cols?: 2 | 3; count?: number }) {
  return (
    <div
      aria-busy="true"
      data-testid="catalog-skeleton-grid"
      className={cn(
        'grid grid-cols-[minmax(0,1fr)] gap-3',
        cols === 3
          ? 'sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]'
          : 'md:grid-cols-[repeat(2,minmax(0,1fr))]',
      )}
    >
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="flex min-h-[112px] min-w-0 flex-col justify-between gap-2.5 overflow-hidden rounded-xl border bg-card p-3.5 shadow-2xs sm:p-4"
        >
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0 flex-1 space-y-2">
              <div className="h-4 w-2/5 animate-pulse rounded bg-muted/70" />
              <div className="h-3 w-3/5 animate-pulse rounded bg-muted/50" />
            </div>
            <div className="h-5 w-16 shrink-0 animate-pulse rounded-full bg-muted/60" />
          </div>
          <div className="h-3 w-4/5 animate-pulse rounded bg-muted/45" />
          <div className="flex items-center gap-1.5 pt-1">
            <div className="h-4 w-12 animate-pulse rounded bg-muted/50" />
            <div className="h-4 w-14 animate-pulse rounded bg-muted/50" />
          </div>
        </div>
      ))}
    </div>
  );
}

export interface CapabilityHubClientProps {
  sessionInfo: SessionInfoResponse;
  onRefreshSession?: () => Promise<void>;
  onLogout?: () => Promise<void>;
  /** When embedded inside Workspace's inset card, omit duplicate sidebar chrome and render a compact breadcrumb header. */
  embedded?: boolean;
  /** Controlled initial app scope when embedded inside Workspace. */
  initialAppId?: string;
  /** Leading control (e.g. Workspace SidebarTrigger) rendered inside the embedded inset header. */
  headerLeading?: React.ReactNode;
  /** Notify parent Workspace to refresh live tenant skills & extensions after a mutation. */
  onCatalogMutated?: () => void;
  /** Activate a skill directly inside Workspace chat without full-page navigation. */
  onUseSkillInWorkspace?: (skillId: string, isTenantSkill: boolean) => void;
}

/**
 * Pure Read-Only Capability Hub (3-tab IA: Tools & Integrations, Skills, Extensions).
 *
 * Invariants:
 *  - Zero synchronous remote sandbox probes and zero secrets preloading on discovery.
 *  - Execution Environments (Sandboxes) live cleanly under Tools & Integrations while
 *    keeping independent RBAC, entitlement enforcement, and connection lifecycle in `/admin`.
 *  - Strict fail-closed rendering while loading or on 403/404/error (never falls back to
 *    exposing unentitled local UI templates or extensions).
 */
export function CapabilityHubClient({
  sessionInfo,
  onRefreshSession,
  onLogout,
  embedded = false,
  initialAppId,
  headerLeading,
  onCatalogMutated,
  onUseSkillInWorkspace,
}: CapabilityHubClientProps) {
  const { t, locale, overrides } = useI18n();
  const { tenantConsoleUrl } = useShellConfig();
  const tenantBase = tenantConsoleUrl.replace(/\/+$/, '');
  const controlPlaneAuthoringUrl = `${tenantBase}/capabilities`;
  const sandboxConsoleUrl = `${tenantBase}/sandboxes`;
  const showAdminGuideLink = canAccessTenantConsole(sessionInfo);
  const customizationGuideHref = `${tenantBase}/api-docs?view=guide`;
  const [activeTab, setActiveTab] = useState<HubTab>('tools');
  const [statusFilter, setStatusFilter] = useState<'all' | CatalogState>('all');
  const [sourceFilter, setSourceFilter] = useState<'all' | 'platform' | 'tenant'>('all');
  const [categoryFilter, setCategoryFilter] = useState<'all' | SkillCategory>('all');
  const [query, setQuery] = useState('');
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [selectedAppId, setSelectedAppId] = useState<string>(initialAppId ?? '');
  const [availableApps, setAvailableApps] = useState<Array<{ app_id: string; display_name: string; state: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const setError = useCallback((msg: string | null) => {
    setLoadFailed(Boolean(msg));
    if (msg) toast.error(msg);
  }, []);
  const [selectedDetail, setSelectedDetail] = useState<CapabilityDetailItem | null>(null);
  const [tenantDefs, setTenantDefs] = useState<TenantCapabilityDefinitionsResponse | null>(null);

  const identityKey = `${sessionInfo.session?.tenantId ?? ''}:${sessionInfo.session?.principalId ?? ''}:${(
    sessionInfo.tenantPermissions ?? []
  )
    .slice()
    .sort()
    .join(',')}`;
  const scopeKey = `${identityKey}:app=${selectedAppId}`;

  const authorizedPerms = useMemo(
    () => new Set([...(sessionInfo.tenantPermissions ?? []), ...(sessionInfo.platformPermissions ?? [])]),
    [sessionInfo.tenantPermissions, sessionInfo.platformPermissions],
  );
  const canManageSandboxes =
    authorizedPerms.has('sandbox:provider:manage') ||
    ((sessionInfo.tenantPermissions?.length ?? 0) === 0 && sessionInfo.authenticated);
  const canManageModules =
    authorizedPerms.has('module:manage') ||
    ((sessionInfo.tenantPermissions?.length ?? 0) === 0 && sessionInfo.authenticated);
  const canManageCapabilities =
    authorizedPerms.has('capability:manage') ||
    ((sessionInfo.tenantPermissions?.length ?? 0) === 0 && sessionInfo.authenticated);

  const activeScopeRef = useRef(scopeKey);
  const abortControllerRef = useRef<AbortController | null>(null);
  activeScopeRef.current = scopeKey;

  useEffect(() => {
    if (initialAppId !== undefined) {
      setSelectedAppId(initialAppId);
      return;
    }
    if (typeof window === 'undefined') return;
    const raw = new URLSearchParams(window.location.search).get('app')?.trim() || '';
    if (raw) setSelectedAppId(raw);
  }, [initialAppId]);

  const loadCatalog = useCallback(async () => {
    safeAbort(abortControllerRef.current);
    const controller = new AbortController();
    abortControllerRef.current = controller;
    const reqScope = activeScopeRef.current;
    setLoading(true);
    setError(null);
    try {
      const qs = selectedAppId ? `?app_id=${encodeURIComponent(selectedAppId)}` : '';
      const [res, defsRes] = await Promise.all([
        apiJson<CatalogResponse>(`/api/tenant/capabilities/catalog${qs}`, { signal: controller.signal }),
        apiJson<TenantCapabilityDefinitionsResponse>('/api/tenant/capabilities/definitions', { signal: controller.signal }),
      ]);
      if (controller.signal.aborted || activeScopeRef.current !== reqScope) return;
      if (res.ok) {
        setCatalog(res.data);
      } else {
        setCatalog(null);
        setError(res.error || t('capabilities.loadError'));
      }
      if (defsRes.ok) {
        setTenantDefs(defsRes.data);
      } else {
        setTenantDefs(null);
      }
    } catch (err) {
      if (controller.signal.aborted || activeScopeRef.current !== reqScope) return;
      setCatalog(null);
      setError(err instanceof Error ? err.message : t('capabilities.loadError'));
    } finally {
      if (!controller.signal.aborted && activeScopeRef.current === reqScope) {
        setLoading(false);
      }
    }
  }, [t, selectedAppId]);

  useEffect(() => {
    let cancelled = false;
    const appsController = new AbortController();
    setCatalog(null);
    void loadCatalog();
    void apiJson<{ applications: Array<{ app_id: string; display_name: string; state: string }> }>(
      '/api/tenant/applications',
      { signal: appsController.signal },
    )
      .then((res) => {
        if (!cancelled && !appsController.signal.aborted && res.ok) {
          setAvailableApps((res.data.applications ?? []).filter((a) => a.state === 'active'));
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      safeAbort(appsController);
      safeAbort(abortControllerRef.current);
    };
  }, [scopeKey, loadCatalog]);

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

  const uiPolicy = catalog?.ui_policy ?? null;
  const hasCatalogData = catalog !== null && uiPolicy !== null && !loadFailed;
  const initialLoading = loading && !hasCatalogData;
  const catalogReady = hasCatalogData;
  const sandboxPolicyEnabled =
    catalogReady &&
    catalog.sections.sandboxes.sandbox_enabled !== false &&
    (!uiPolicy.enforced || uiPolicy.sandbox_enabled === true);

  const filteredConnections = useMemo(() => {
    if (!sandboxPolicyEnabled) return [];
    const items = catalog?.sections.sandboxes.connections ?? [];
    return items.filter(
      (c) =>
        matchesState(c.catalog_state) &&
        matchesText(c.connection_id, c.adapter_kind, c.guarantee_tier, c.health_status, ...c.approved_profiles),
    );
  }, [catalog, sandboxPolicyEnabled, matchesState, matchesText]);

  const filteredProfiles = useMemo(() => {
    if (!sandboxPolicyEnabled) return [];
    const items = catalog?.sections.sandboxes.profiles ?? [];
    return items
      .map((p) => ({ ...p, _display: resolveSandboxProfileDisplay(p, locale, overrides) }))
      .filter(
        (p) =>
          matchesState(p.catalog_state) &&
          matchesText(p.alias, p.canonical_ref, p.classification, p._display.label, p._display.description),
      );
  }, [catalog, sandboxPolicyEnabled, locale, overrides, matchesState, matchesText]);

  const filteredTools = useMemo(() => {
    if (!catalogReady) return [];
    const items = catalog.sections.tools_and_integrations.entries ?? [];
    return items
      .map((item) => ({ ...item, _display: resolveGovernedModuleDisplay(item, locale, overrides) }))
      .filter(
        (item) =>
          matchesState(item.catalog_state) &&
          matchesText(
            item.id,
            item.name,
            item.description,
            item.risk_tier,
            item._display.label,
            item._display.description,
          ),
      );
  }, [catalog, catalogReady, locale, overrides, matchesState, matchesText]);

  const tenantSkillItems = useMemo(() => {
    if (!catalogReady) return [];
    const activeById = new Map((catalog.sections.skills.tenant_skills ?? []).map((s) => [s.resource_id, s]));
    if (selectedAppId) {
      return (catalog.sections.skills.tenant_skills ?? [])
        .filter((s) =>
          matchesState(s.catalog_state) &&
          (categoryFilter === 'all' || s.spec.category === categoryFilter) &&
          matchesText(
            s.resource_id,
            s.spec.slash_command,
            s.spec.display_name.en,
            s.spec.display_name['zh-CN'],
            s.spec.description.en,
            s.spec.description['zh-CN'],
          ),
        )
        .map((s) => ({
          resourceId: s.resource_id,
          state: s.state as string,
          generation: s.generation,
          activeRevisionId: s.revision_id,
          latestRevisionId: s.revision_id,
          spec: s.spec,
          catalogState: s.catalog_state,
          missingDependencies: s.missing_dependencies,
        }));
    }
    const defs = (tenantDefs?.definitions ?? []).filter((d) => d.definition.kind === 'skill');
    return defs
      .map((item) => {
        const spec = (item.active_revision?.spec ?? item.latest_revision?.spec) as unknown as TenantSkillSpec | undefined;
        const activeEntry = activeById.get(item.definition.resource_id);
        const cState: CatalogState =
          item.definition.state === 'active'
            ? (activeEntry?.catalog_state ?? 'dependencies_satisfied')
            : 'requires_config_or_approval';
        return {
          resourceId: item.definition.resource_id,
          state: item.definition.state,
          generation: item.definition.generation,
          activeRevisionId: item.definition.active_revision_id,
          latestRevisionId: item.definition.latest_revision_id,
          spec,
          catalogState: cState,
          missingDependencies: activeEntry?.missing_dependencies ?? [],
        };
      })
      .filter((entry) =>
        matchesState(entry.catalogState) &&
        (categoryFilter === 'all' || entry.spec?.category === categoryFilter) &&
        matchesText(
          entry.resourceId,
          entry.spec?.slash_command,
          entry.spec?.display_name?.en,
          entry.spec?.display_name?.['zh-CN'],
          entry.spec?.description?.en,
          entry.spec?.description?.['zh-CN'],
        ),
      );
  }, [catalog, catalogReady, selectedAppId, tenantDefs, matchesState, matchesText, categoryFilter]);

  const tenantExtItems = useMemo(() => {
    if (!catalogReady) return [];
    if (selectedAppId) {
      return (catalog.sections.extensions?.tenant_extensions ?? [])
        .filter((e) =>
          matchesState(e.catalog_state) &&
          matchesText(
            e.resource_id,
            e.spec.surface,
            e.spec.display_name.en,
            e.spec.display_name['zh-CN'],
            e.spec.description.en,
            e.spec.description['zh-CN'],
          ),
        )
        .map((e) => ({
          resourceId: e.resource_id,
          state: e.state as string,
          generation: e.generation,
          activeRevisionId: e.revision_id,
          latestRevisionId: e.revision_id,
          spec: e.spec,
          catalogState: e.catalog_state as CatalogState,
        }));
    }
    const defs = (tenantDefs?.definitions ?? []).filter((d) => d.definition.kind === 'extension');
    return defs
      .map((item) => {
        const spec = (item.active_revision?.spec ?? item.latest_revision?.spec) as unknown as DeclarativeExtensionSpec | undefined;
        const cState: CatalogState =
          item.definition.state === 'active' ? 'dependencies_satisfied' : 'requires_config_or_approval';
        return {
          resourceId: item.definition.resource_id,
          state: item.definition.state,
          generation: item.definition.generation,
          activeRevisionId: item.definition.active_revision_id,
          latestRevisionId: item.definition.latest_revision_id,
          spec,
          catalogState: cState,
        };
      })
      .filter((entry) =>
        matchesState(entry.catalogState) &&
        matchesText(
          entry.resourceId,
          entry.spec?.surface,
          entry.spec?.display_name?.en,
          entry.spec?.display_name?.['zh-CN'],
          entry.spec?.description?.en,
          entry.spec?.description?.['zh-CN'],
        ),
      );
  }, [catalog, catalogReady, selectedAppId, tenantDefs, matchesState, matchesText]);

  const filteredBackendSkills = useMemo(() => {
    if (!catalogReady) return [];
    const items = catalog.sections.skills.governed_packages ?? [];
    return items
      .map((item) => ({ ...item, _display: resolveSkillPackageDisplay(item, locale, overrides) }))
      .filter(
        (item) =>
          matchesState(item.catalog_state) &&
          matchesText(
            item.name,
            item.version,
            item.description,
            item._display.label,
            item._display.description,
            ...item.requires,
          ),
      );
  }, [catalog, catalogReady, locale, overrides, matchesState, matchesText]);

  const filteredUiTemplates = useMemo(() => {
    if (!catalogReady || !uiPolicy) return [];
    const allowedSet = uiPolicy.enforced ? new Set(uiPolicy.allowed_ui_skills) : null;
    return studioConfig.skills.filter((sk) => {
      if (allowedSet && !allowedSet.has(sk.id)) return false;
      if (categoryFilter !== 'all' && sk.category !== categoryFilter) return false;
      const title = resolveLocalizedText(sk.name, locale);
      const summary = resolveLocalizedText(sk.description, locale);
      return (
        matchesState('discoverable') &&
        matchesText(sk.id, sk.slashCommand, title, summary, sk.category)
      );
    });
  }, [catalogReady, uiPolicy, locale, matchesState, matchesText, categoryFilter]);

  const filteredPlugins = useMemo(() => {
    if (!catalogReady || !uiPolicy) return [];
    const allowedExtSet = uiPolicy.enforced ? new Set(uiPolicy.allowed_ui_extensions) : null;
    return studioConfig.plugins
      .map((pl) => {
        if (allowedExtSet && !allowedExtSet.has(pl.id)) return null;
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
      .filter(({ plugin }) => {
        const disp = resolveExtensionDisplay(plugin, locale, overrides);
        return matchesText(
          plugin.id,
          disp.label,
          disp.description,
          resolveLocalizedText(plugin.name, 'en'),
          resolveLocalizedText(plugin.name, 'zh-CN'),
          resolveLocalizedText(plugin.description, 'en'),
          resolveLocalizedText(plugin.description, 'zh-CN'),
        );
      });
  }, [catalogReady, uiPolicy, authorizedPerms, locale, overrides, matchesText]);

  const tabs: Array<{ id: HubTab; label: string; icon: React.ReactNode }> = [
    { id: 'tools', label: t('capabilities.tab.tools'), icon: <Wrench className="size-4" /> },
    { id: 'skills', label: t('capabilities.tab.skills'), icon: <Sparkles className="size-4" /> },
    { id: 'extensions', label: t('capabilities.tab.extensions'), icon: <Puzzle className="size-4" /> },
  ];

  const mainContent = (
    <div className="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg font-semibold leading-snug tracking-tight text-foreground">{t('capabilities.title')}</h1>
            <Badge variant="outline" className="border-emerald-500/30 bg-emerald-500/10 text-[11px] text-emerald-700 dark:text-emerald-300">
              {t('capabilities.readOnlyBadge')}
            </Badge>
          </div>
          <p className="max-w-2xl text-[13px] leading-relaxed text-muted-foreground">{t('capabilities.subtitle')}</p>
        </div>
        {(showAdminGuideLink || !embedded) && (
          <div className="flex flex-wrap items-center gap-2">
            {showAdminGuideLink && (
              <a
                href={customizationGuideHref}
                onClick={(e) => handleSpaPlaneAnchorClick(e, customizationGuideHref)}
                onPointerEnter={() => void prefetchSpaPlane(customizationGuideHref)}
                onFocus={() => void prefetchSpaPlane(customizationGuideHref)}
                className="inline-flex h-8 items-center gap-1.5 rounded-lg border bg-card px-2.5 text-xs font-medium text-foreground shadow-2xs transition-colors hover:bg-muted"
              >
                <BookOpen className="size-3.5 shrink-0 text-muted-foreground" aria-hidden="true" />
                <span>{locale === 'zh-CN' ? '开发文档' : 'Developer Docs'}</span>
              </a>
            )}
            {!embedded && (
              <>
                {(availableApps.length > 0 || selectedAppId) && (
                  <NativeSelect
                    value={selectedAppId}
                    onChange={(e) => setSelectedAppId(e.target.value)}
                    className="h-8 w-48 text-xs"
                  >
                    <option value="">{t('capabilities.appScopeAll')}</option>
                    {availableApps.map((app) => (
                      <option key={app.app_id} value={app.app_id}>
                        {app.display_name} ({app.app_id})
                      </option>
                    ))}
                    {selectedAppId && !availableApps.some((a) => a.app_id === selectedAppId) && (
                      <option value={selectedAppId}>{selectedAppId}</option>
                    )}
                  </NativeSelect>
                )}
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
              </>
            )}
          </div>
        )}
      </div>

          {/* Primary 3-Tab Switcher + Search + Status Filters */}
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

            <div className="flex flex-col gap-2.5 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between sm:gap-3">
              <div className="flex flex-nowrap items-center gap-1 overflow-x-auto pb-0.5 sm:flex-wrap sm:gap-1.5">
                {(
                  [
                    ['all', t('capabilities.filter.all')],
                    ['dependencies_satisfied', t('capabilities.filter.ready')],
                    ['discoverable', t('capabilities.filter.discoverable')],
                    ['requires_config_or_approval', t('capabilities.filter.needsConfig')],
                    ['temporarily_unavailable', t('capabilities.filter.unavailable')],
                  ] as const
                ).map(([key, label]) => (
                  <Button
                    key={key}
                    type="button"
                    size="xs"
                    variant={statusFilter === key ? 'secondary' : 'ghost'}
                    onClick={() => setStatusFilter(key)}
                    className="h-7 shrink-0 whitespace-nowrap text-xs"
                  >
                    {label}
                  </Button>
                ))}
              </div>
              <div className="relative w-full sm:w-72">
                <Search className="pointer-events-none absolute top-2.5 left-2.5 size-3.5 text-muted-foreground" />
                <Input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={t(`capabilities.searchPlaceholder.${activeTab}` as Parameters<typeof t>[0])}
                  className="h-8 pl-8 text-xs"
                />
              </div>
            </div>

            {(activeTab === 'skills' || activeTab === 'extensions') && (
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/50 pt-2.5">
                <div className="inline-flex items-center rounded-lg border bg-muted/40 p-0.5 text-xs">
                  {(
                    [
                      ['all', t('capabilities.source.all')],
                      ['tenant', t('capabilities.source.tenant')],
                      ['platform', t('capabilities.source.platform')],
                    ] as const
                  ).map(([val, label]) => (
                    <button
                      key={val}
                      type="button"
                      onClick={() => setSourceFilter(val)}
                      className={cn(
                        'cursor-pointer rounded-md px-2.5 py-1 text-xs font-medium transition-colors',
                        sourceFilter === val
                          ? 'bg-background text-foreground shadow-2xs'
                          : 'text-muted-foreground hover:text-foreground',
                      )}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                {activeTab === 'skills' && (
                  <div className="flex flex-wrap items-center gap-1">
                    {(
                      ['all', 'document', 'research', 'engineering', 'data', 'governance', 'custom'] as const
                    ).map((cat) => (
                      <Button
                        key={cat}
                        type="button"
                        size="xs"
                        variant={categoryFilter === cat ? 'secondary' : 'ghost'}
                        className="h-6 px-2 text-[11px]"
                        onClick={() => setCategoryFilter(cat)}
                      >
                        {t(`capabilities.category.${cat}` as Parameters<typeof t>[0])}
                      </Button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* TAB 1: Tools & Integrations (Governed Modules / MCP Tools + Execution Environments) */}
          {activeTab === 'tools' && (
            <div className="space-y-8">
              <section className="space-y-3">
                <div>
                  <h2 className="text-base font-semibold">{t('capabilities.tools.heading')}</h2>
                  <p className="text-xs text-muted-foreground">{t('capabilities.tools.desc')}</p>
                </div>
                {initialLoading ? (
                  <CatalogCardGridSkeleton cols={2} count={4} />
                ) : catalog && !catalog.sections.tools_and_integrations.authorized ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.sectionRestricted')}
                  </div>
                ) : filteredTools.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.empty')}
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                    {filteredTools.map((tool) => (
                      <div
                        key={tool.id}
                        role="button"
                        tabIndex={0}
                        onClick={() => setSelectedDetail({ kind: 'tool', item: tool })}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            setSelectedDetail({ kind: 'tool', item: tool });
                          }
                        }}
                        className="flex min-w-0 cursor-pointer flex-col gap-2 overflow-hidden rounded-xl border bg-card p-3.5 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20 sm:p-4"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex min-w-0 flex-1 items-start gap-2.5">
                            <span className="mt-0.5 inline-flex size-8 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-muted/50">
                              <GovernedModuleIcon
                                moduleId={tool.id}
                                sourceKind={tool.source_kind}
                                className="size-4"
                              />
                            </span>
                            <div className="min-w-0 flex-1">
                              <div className="truncate text-sm font-semibold">{tool._display.label}</div>
                              {(tool._display.secondaryId || tool.version) && (
                                <div className="truncate font-mono text-[11px] text-muted-foreground">
                                  {[tool._display.secondaryId, tool.version ? `v${tool.version}` : '']
                                    .filter(Boolean)
                                    .join(' · ')}
                                </div>
                              )}
                            </div>
                          </div>
                          <Badge variant="outline" className={cn('shrink-0 text-[11px]', stateBadgeClass(tool.catalog_state))}>
                            {stateLabel(tool.catalog_state)}
                          </Badge>
                        </div>
                        {tool._display.description && (
                          <p className="text-xs text-muted-foreground">{tool._display.description}</p>
                        )}
                        <div className="flex flex-wrap items-center gap-1.5 pt-1">
                          {tool.exposure_channels.map((ch) => (
                            <Badge key={ch} variant="secondary" className="text-[10px]">
                              {formatCapabilityTag(ch, t)}
                            </Badge>
                          ))}
                          <Badge variant="outline" className="text-[10px]">
                            {formatCapabilityTag(tool.risk_tier, t)}
                          </Badge>
                          <span className="ml-auto text-[11px] font-medium text-primary">
                            {t('capabilities.detail.viewDetail')}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              {/* Subsection 1B: Execution Environments (Sandboxes) — independent RBAC & entitlement boundary */}
              <section className="space-y-4 border-t pt-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-base font-semibold">{t('capabilities.sandboxes.connectionsHeading')}</h2>
                    <p className="text-xs text-muted-foreground">{t('capabilities.sandboxes.connectionsDesc')}</p>
                  </div>
                  {canManageSandboxes && (
                    <a
                      href={sandboxConsoleUrl}
                      onClick={(e) => handleSpaPlaneAnchorClick(e, sandboxConsoleUrl)}
                      onPointerEnter={() => void prefetchSpaPlane(sandboxConsoleUrl)}
                      className="inline-flex items-center gap-1.5 rounded-lg border bg-card px-3 py-1.5 text-xs font-medium text-foreground shadow-2xs transition-colors hover:bg-muted"
                    >
                      <span>{t('capabilities.sandboxes.manageInAdmin')}</span>
                      <ExternalLink className="size-3" />
                    </a>
                  )}
                </div>

                {initialLoading ? (
                  <CatalogCardGridSkeleton cols={2} count={2} />
                ) : catalog && !catalog.sections.sandboxes.authorized ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.sectionRestricted')}
                  </div>
                ) : catalogReady && !sandboxPolicyEnabled ? (
                  <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5 text-sm text-amber-800 dark:text-amber-200">
                    {t('capabilities.sandboxDisabledBanner')}
                  </div>
                ) : catalogReady ? (
                  <div className="space-y-5">
                    {catalog.sections.sandboxes.default_provider && filteredConnections.length === 0 && (
                      <div className="rounded-xl border bg-card p-4 shadow-2xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <Box className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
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
                          {resolveCatalogNoteText(
                            catalog.sections.sandboxes.default_provider.note_code,
                            catalog.sections.sandboxes.default_provider.note,
                            locale,
                            overrides,
                          )}
                        </p>
                      </div>
                    )}

                    {filteredConnections.length > 0 && (
                      <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                        {filteredConnections.map((conn) => (
                          <div
                            key={conn.connection_id}
                            role="button"
                            tabIndex={0}
                            onClick={() => setSelectedDetail({ kind: 'sandbox_connection', item: conn })}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter' || e.key === ' ') {
                                e.preventDefault();
                                setSelectedDetail({ kind: 'sandbox_connection', item: conn });
                              }
                            }}
                            className="flex min-w-0 cursor-pointer flex-col gap-2.5 overflow-hidden rounded-xl border bg-card p-4 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20"
                          >
                            <div className="flex items-start justify-between gap-2">
                              <div className="flex min-w-0 flex-1 items-start gap-2">
                                <Box className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                                <div className="min-w-0 flex-1">
                                  <div className="truncate text-sm font-semibold">{conn.connection_id}</div>
                                  <div className="mt-0.5 truncate font-mono text-[11px] text-muted-foreground">
                                    {conn.adapter_kind} · {conn.guarantee_tier} · v{conn.version}
                                  </div>
                                </div>
                              </div>
                              <Badge variant="outline" className={cn('shrink-0 text-[11px]', stateBadgeClass(conn.catalog_state))}>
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
                                {conn.approved_profiles.map((prof) => {
                                  const pDisp = resolveSandboxProfileDisplay(prof, locale, overrides);
                                  return (
                                    <span
                                      key={prof}
                                      title={prof}
                                      className="rounded bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground"
                                    >
                                      {pDisp.label}
                                    </span>
                                  );
                                })}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}

                    {filteredProfiles.length > 0 && (
                      <div className="space-y-2.5">
                        <div>
                          <h2 className="text-base font-semibold tracking-tight">{t('capabilities.sandboxes.profilesHeading')}</h2>
                          <p className="text-xs text-muted-foreground">{t('capabilities.sandboxes.profilesDesc')}</p>
                        </div>
                        <div className="grid grid-cols-[minmax(0,1fr)] gap-3 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]">
                          {filteredProfiles.map((prof) => (
                            <div
                              key={prof.canonical_ref}
                              role="button"
                              tabIndex={0}
                              onClick={() => setSelectedDetail({ kind: 'sandbox_profile', item: prof })}
                              onKeyDown={(e) => {
                                if (e.key === 'Enter' || e.key === ' ') {
                                  e.preventDefault();
                                  setSelectedDetail({ kind: 'sandbox_profile', item: prof });
                                }
                              }}
                              className="flex min-w-0 cursor-pointer flex-col gap-2 overflow-hidden rounded-xl border bg-card p-3.5 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20"
                            >
                              <div className="flex items-start justify-between gap-2">
                                <div className="flex min-w-0 flex-1 items-center gap-2">
                                  <CapabilityProfileIcon profileId={prof.alias || prof.canonical_ref} className="size-4 shrink-0" />
                                  <span className="min-w-0 truncate text-sm font-semibold">{prof._display.label}</span>
                                </div>
                                <Badge variant="outline" className={cn('shrink-0 text-[10px]', stateBadgeClass(prof.catalog_state))}>
                                  {stateLabel(prof.catalog_state)}
                                </Badge>
                              </div>
                              <div className="truncate font-mono text-[11px] text-muted-foreground" title={prof.canonical_ref}>
                                {prof._display.secondaryId && prof._display.secondaryId !== prof.canonical_ref
                                  ? `${prof._display.secondaryId} · ${prof.canonical_ref}`
                                  : prof.canonical_ref}
                              </div>
                              {prof._display.description && (
                                <p className="line-clamp-2 text-xs text-muted-foreground">{prof._display.description}</p>
                              )}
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
                      </div>
                    )}
                  </div>
                ) : null}
              </section>
            </div>
          )}

          {/* TAB 2: Skills (Strictly separated Tenant Declarative Skills, Backend SkillPackageRevision & Platform UI Templates) */}
          {activeTab === 'skills' && (
            <div className="space-y-6">
              {sourceFilter !== 'platform' && (
              <section className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold">{t('capabilities.skills.tenantHeading')}</h2>
                    <p className="text-xs text-muted-foreground">{t('capabilities.skills.tenantDesc')}</p>
                  </div>
                  {canManageCapabilities && (uiPolicy?.allow_tenant_custom_skills || tenantDefs?.ceilings.allow_tenant_custom_skills) && (
                    <a
                      href={controlPlaneAuthoringUrl}
                      onClick={(e) => handleSpaPlaneAnchorClick(e, controlPlaneAuthoringUrl)}
                      onPointerEnter={() => void prefetchSpaPlane(controlPlaneAuthoringUrl)}
                      className="inline-flex h-8 items-center gap-1.5 rounded-lg border bg-card px-3 text-xs font-medium text-foreground shadow-2xs transition-colors hover:bg-muted"
                    >
                      <span>{t('capabilities.sandboxes.manageInAdmin')}</span>
                      <ExternalLink className="size-3" />
                    </a>
                  )}
                </div>
                {initialLoading ? (
                  <CatalogCardGridSkeleton cols={3} count={3} />
                ) : tenantSkillItems.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-5 text-xs text-muted-foreground">
                    {uiPolicy?.allow_tenant_custom_skills || tenantDefs?.ceilings.allow_tenant_custom_skills
                      ? t('capabilities.skills.tenantEmpty')
                      : t('capabilities.skills.tenantCeilingOff')}
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]">
                    {tenantSkillItems.map((sk) => {
                      return (
                      <div
                        key={sk.resourceId}
                        className="flex min-w-0 flex-col justify-between gap-3 overflow-hidden rounded-xl border bg-card p-3.5 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20 sm:p-4"
                      >
                        <div className="space-y-2.5">
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex min-w-0 flex-1 items-center gap-2.5">
                              <span className="inline-flex size-8 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-muted/50">
                                <SkillVisualIcon
                                  skillId={sk.resourceId}
                                  category={sk.spec?.category}
                                  className="size-4"
                                />
                              </span>
                              <div className="min-w-0 flex-1">
                                <div className="truncate text-sm font-semibold">
                                  {sk.spec ? resolveLocalizedText(sk.spec.display_name, locale) : sk.resourceId}
                                </div>
                                <div className="truncate font-mono text-[11px] text-muted-foreground">
                                  {sk.spec?.slash_command || sk.resourceId} · {sk.activeRevisionId ?? sk.latestRevisionId}
                                </div>
                              </div>
                            </div>
                            <Badge variant="outline" className="shrink-0 text-[10px]">
                              {t('capabilities.source.tenant')}
                            </Badge>
                          </div>
                          {sk.spec && (
                            <p className="line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                              {resolveLocalizedText(sk.spec.description, locale)}
                            </p>
                          )}
                        </div>
                        <div className="flex items-center justify-between gap-2 border-t border-border/50 pt-2.5">
                          <span className="inline-flex items-center gap-1.5 text-[11px] text-muted-foreground">
                            <span className={cn('size-1.5 rounded-full', sk.state === 'active' ? 'bg-emerald-500' : 'bg-amber-500')} />
                            {t(`capabilities.editor.state.${sk.state}` as Parameters<typeof t>[0])}
                          </span>
                          <div className="flex items-center gap-2.5">
                            {sk.state === 'active' &&
                              (onUseSkillInWorkspace ? (
                                <button
                                  type="button"
                                  onClick={() => onUseSkillInWorkspace(sk.resourceId, true)}
                                  className="cursor-pointer text-xs font-medium text-primary hover:underline"
                                >
                                  {t('capabilities.skills.openInWorkspace')}
                                </button>
                              ) : (
                                <Link
                                  to={`/workspace?tenant_skill=${encodeURIComponent(sk.resourceId)}${selectedAppId ? `&app=${encodeURIComponent(selectedAppId)}` : ''}`}
                                  className="text-xs font-medium text-primary hover:underline"
                                >
                                  {t('capabilities.skills.openInWorkspace')}
                                </Link>
                              ))}
                            {canManageCapabilities && (
                              <a
                                href={controlPlaneAuthoringUrl}
                                onClick={(e) => handleSpaPlaneAnchorClick(e, controlPlaneAuthoringUrl)}
                                onPointerEnter={() => void prefetchSpaPlane(controlPlaneAuthoringUrl)}
                                className="inline-flex items-center gap-1 text-[11px] text-muted-foreground hover:text-foreground hover:underline"
                              >
                                <span>{t('capabilities.editor.manageLink')}</span>
                                <ExternalLink className="size-3" />
                              </a>
                            )}
                          </div>
                        </div>
                      </div>
                      );
                    })}
                  </div>
                )}
              </section>
              )}

              {sourceFilter !== 'tenant' && (
              <>
              <section className="space-y-3">
                <div>
                  <h2 className="text-base font-semibold">{t('capabilities.skills.governedHeading')}</h2>
                  <p className="text-xs text-muted-foreground">{t('capabilities.skills.governedDesc')}</p>
                </div>
                {initialLoading ? (
                  <CatalogCardGridSkeleton cols={2} count={2} />
                ) : catalog && !catalog.sections.skills.authorized ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.sectionRestricted')}
                  </div>
                ) : filteredBackendSkills.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.empty')}
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                    {filteredBackendSkills.map((pkg) => (
                      <div
                        key={`${pkg.name}@${pkg.version}`}
                        role="button"
                        tabIndex={0}
                        onClick={() => setSelectedDetail({ kind: 'backend_skill', item: pkg })}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            setSelectedDetail({ kind: 'backend_skill', item: pkg });
                          }
                        }}
                        className="flex min-w-0 cursor-pointer flex-col gap-2 overflow-hidden rounded-xl border bg-card p-4 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex min-w-0 flex-1 items-start gap-2.5">
                            <span className="mt-0.5 inline-flex size-8 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-muted/50">
                              <SkillVisualIcon skillId={pkg.name} className="size-4" />
                            </span>
                            <div className="min-w-0 flex-1">
                              <div className="truncate text-sm font-semibold">{pkg._display.label}</div>
                              <div className="truncate font-mono text-[11px] text-muted-foreground">
                                {[
                                  pkg._display.secondaryId,
                                  pkg.version ? `v${pkg.version}` : '',
                                  formatCapabilityTag(pkg.source_kind, t),
                                ]
                                  .filter(Boolean)
                                  .join(' · ')}
                              </div>
                            </div>
                          </div>
                          <Badge variant="outline" className={cn('shrink-0 text-[11px]', stateBadgeClass(pkg.catalog_state))}>
                            {stateLabel(pkg.catalog_state)}
                          </Badge>
                        </div>
                        {pkg._display.description && (
                          <p className="text-xs text-muted-foreground">{pkg._display.description}</p>
                        )}
                        {(pkg.missing_dependencies?.length ?? 0) > 0 && (
                          <div className="flex flex-wrap items-center gap-1 text-[10px] text-amber-700 dark:text-amber-300">
                            <span>{t('capabilities.detail.missingInline')}:</span>
                            {(pkg.missing_dependencies ?? []).map((dep) => (
                              <span key={dep} className="rounded bg-amber-500/15 px-1.5 py-0.5 font-mono">
                                {dep}
                              </span>
                            ))}
                          </div>
                        )}
                        {pkg.requires.length > 0 && (
                          <div className="flex flex-wrap items-center gap-1 pt-1">
                            {pkg.requires.map((req) => (
                              <span key={req} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                                {req}
                              </span>
                            ))}
                            <span className="ml-auto text-[11px] font-medium text-primary">
                              {t('capabilities.detail.viewDetail')}
                            </span>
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
                {initialLoading ? (
                  <CatalogCardGridSkeleton cols={3} count={3} />
                ) : filteredUiTemplates.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.empty')}
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]">
                    {filteredUiTemplates.map((sk) => {
                      return (
                      <div
                        key={sk.id}
                        role="button"
                        tabIndex={0}
                        onClick={() => setSelectedDetail({ kind: 'ui_skill', item: sk })}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            setSelectedDetail({ kind: 'ui_skill', item: sk });
                          }
                        }}
                        className="flex min-w-0 cursor-pointer flex-col justify-between gap-3 overflow-hidden rounded-xl border bg-card p-3.5 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20 sm:p-4"
                      >
                        <div className="space-y-2.5">
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex min-w-0 flex-1 items-center gap-2.5">
                              <span className="inline-flex size-8 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-muted/50">
                                <SkillVisualIcon skillId={sk.id} category={sk.category} className="size-4" />
                              </span>
                              <div className="min-w-0 flex-1">
                                <div className="truncate text-sm font-semibold">{resolveLocalizedText(sk.name, locale)}</div>
                                <div className="truncate font-mono text-[11px] text-muted-foreground">{sk.slashCommand}</div>
                              </div>
                            </div>
                            <Badge variant="secondary" className="shrink-0 text-[10px]">
                              {t('capabilities.source.platform')}
                            </Badge>
                          </div>
                          <p className="line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                            {resolveLocalizedText(sk.description, locale)}
                          </p>
                        </div>
                        <div className="flex items-center justify-between border-t border-border/50 pt-2.5">
                          <span className="text-[11px] text-muted-foreground">
                            {t(`capabilities.category.${sk.category}` as Parameters<typeof t>[0])}
                          </span>
                          <div className="flex items-center gap-2.5">
                            <span className="text-xs text-muted-foreground">{t('capabilities.detail.editOrDetail')}</span>
                            {onUseSkillInWorkspace ? (
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  onUseSkillInWorkspace(sk.id, false);
                                }}
                                className="cursor-pointer text-xs font-medium text-primary hover:underline"
                              >
                                {t('capabilities.skills.openInWorkspace')}
                              </button>
                            ) : (
                              <Link
                                to={`/workspace?skill=${encodeURIComponent(sk.id)}${selectedAppId ? `&app=${encodeURIComponent(selectedAppId)}` : ''}`}
                                onClick={(e) => e.stopPropagation()}
                                className="text-xs font-medium text-primary hover:underline"
                              >
                                {t('capabilities.skills.openInWorkspace')}
                              </Link>
                            )}
                          </div>
                        </div>
                      </div>
                      );
                    })}
                  </div>
                )}
              </section>
              </>
              )}
            </div>
          )}

          {/* TAB 3: Extensions */}
          {activeTab === 'extensions' && (
            <div className="space-y-6">
              {sourceFilter !== 'platform' && (
              <section className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold">{t('capabilities.extensions.tenantHeading')}</h2>
                    <p className="text-xs text-muted-foreground">{t('capabilities.extensions.tenantDesc')}</p>
                  </div>
                  {canManageCapabilities && (uiPolicy?.allow_tenant_custom_extensions || tenantDefs?.ceilings.allow_tenant_custom_extensions) && (
                    <a
                      href={controlPlaneAuthoringUrl}
                      onClick={(e) => handleSpaPlaneAnchorClick(e, controlPlaneAuthoringUrl)}
                      onPointerEnter={() => void prefetchSpaPlane(controlPlaneAuthoringUrl)}
                      className="inline-flex h-8 items-center gap-1.5 rounded-lg border bg-card px-3 text-xs font-medium text-foreground shadow-2xs transition-colors hover:bg-muted"
                    >
                      <span>{t('capabilities.sandboxes.manageInAdmin')}</span>
                      <ExternalLink className="size-3" />
                    </a>
                  )}
                </div>
                {initialLoading ? (
                  <CatalogCardGridSkeleton cols={2} count={2} />
                ) : tenantExtItems.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-5 text-xs text-muted-foreground">
                    {uiPolicy?.allow_tenant_custom_extensions || tenantDefs?.ceilings.allow_tenant_custom_extensions
                      ? t('capabilities.extensions.tenantEmpty')
                      : t('capabilities.extensions.tenantCeilingOff')}
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                    {tenantExtItems.map((ext) => {
                      return (
                      <div
                        key={ext.resourceId}
                        className="flex min-w-0 flex-col gap-2.5 overflow-hidden rounded-xl border bg-card p-3.5 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20 sm:p-4"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex min-w-0 flex-1 items-center gap-2.5">
                            <span className="inline-flex size-8 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-muted/50">
                              <ExtensionVisualIcon
                                extensionId={ext.resourceId}
                                category={ext.spec?.surface}
                                className="size-4"
                              />
                            </span>
                            <div className="min-w-0 flex-1">
                              <div className="truncate text-sm font-semibold">
                                {ext.spec ? resolveLocalizedText(ext.spec.display_name, locale) : ext.resourceId}
                              </div>
                              <div className="truncate font-mono text-[11px] text-muted-foreground">
                                {ext.resourceId} · {ext.spec?.surface ?? 'declarative'} · {ext.activeRevisionId ?? ext.latestRevisionId}
                              </div>
                            </div>
                          </div>
                          <Badge variant="outline" className="shrink-0 text-[10px]">
                            {t('capabilities.source.tenant')}
                          </Badge>
                        </div>
                        {ext.spec && (
                          <p className="line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                            {resolveLocalizedText(ext.spec.description, locale)}
                          </p>
                        )}
                        <div className="flex items-center justify-between gap-2 border-t border-border/50 pt-2.5">
                          <span className="inline-flex items-center gap-1.5 text-[11px] text-muted-foreground">
                            <span className={cn('size-1.5 rounded-full', ext.state === 'active' ? 'bg-emerald-500' : 'bg-amber-500')} />
                            {t(`capabilities.editor.state.${ext.state}` as Parameters<typeof t>[0])}
                          </span>
                          {canManageCapabilities && (
                            <a
                              href={controlPlaneAuthoringUrl}
                              onClick={(e) => handleSpaPlaneAnchorClick(e, controlPlaneAuthoringUrl)}
                              onPointerEnter={() => void prefetchSpaPlane(controlPlaneAuthoringUrl)}
                              className="inline-flex items-center gap-1 text-[11px] font-medium text-primary hover:underline"
                            >
                              <span>{t('capabilities.editor.manageLink')}</span>
                              <ExternalLink className="size-3" />
                            </a>
                          )}
                        </div>
                      </div>
                      );
                    })}
                  </div>
                )}
              </section>
              )}

              {sourceFilter !== 'tenant' && (
              <section className="space-y-3">
                <div>
                  <h2 className="text-base font-semibold">{t('capabilities.extensions.heading')}</h2>
                  <p className="text-xs text-muted-foreground">{t('capabilities.extensions.desc')}</p>
                </div>
                {initialLoading ? (
                  <CatalogCardGridSkeleton cols={2} count={2} />
                ) : filteredPlugins.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-sm text-muted-foreground">
                    {t('capabilities.empty')}
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                    {filteredPlugins.map((entry) => {
                      const { plugin: pl, allowedPanelsCount } = entry;
                      const disp = resolveExtensionDisplay(pl, locale, overrides);
                      return (
                        <div
                          key={pl.id}
                          role="button"
                          tabIndex={0}
                          onClick={() => setSelectedDetail({ kind: 'extension', item: entry })}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter' || e.key === ' ') {
                              e.preventDefault();
                              setSelectedDetail({ kind: 'extension', item: entry });
                            }
                          }}
                          className="flex min-w-0 cursor-pointer flex-col gap-2 overflow-hidden rounded-xl border bg-card p-3.5 text-left shadow-2xs transition-colors hover:border-primary/40 hover:bg-accent/20 sm:p-4"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex min-w-0 flex-1 items-start gap-2.5">
                              <span className="mt-0.5 inline-flex size-8 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-muted/50">
                                <ExtensionVisualIcon extensionId={pl.id} className="size-4" />
                              </span>
                              <div className="min-w-0 flex-1">
                                <div className="truncate text-sm font-semibold">{disp.label}</div>
                                {disp.secondaryId && (
                                  <div className="truncate font-mono text-[11px] text-muted-foreground">
                                    {disp.secondaryId}
                                  </div>
                                )}
                              </div>
                            </div>
                            <Badge variant="outline" className={cn('shrink-0 text-[11px]', stateBadgeClass('discoverable'))}>
                              {stateLabel('discoverable')}
                            </Badge>
                          </div>
                          {disp.description && <p className="text-xs text-muted-foreground">{disp.description}</p>}
                          <div className="flex flex-wrap items-center gap-1.5 pt-1 text-[10px]">
                            <Badge variant="secondary">skills: {pl.skills?.length ?? 0}</Badge>
                            <Badge variant="secondary">
                              renderers: {Object.keys(pl.toolResultRenderers ?? {}).length + (pl.artifactRenderers?.length ?? 0)}
                            </Badge>
                            <Badge variant="secondary">panels: {allowedPanelsCount}</Badge>
                            <span className="ml-auto text-[11px] font-medium text-primary">
                              {t('capabilities.detail.viewDetail')}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>
              )}
            </div>
          )}
          <CapabilityDetailDialog
            selected={selectedDetail}
            onClose={() => setSelectedDetail(null)}
            csrfToken={sessionInfo.csrfToken ?? ''}
            tenantId={sessionInfo.session?.tenantId ?? ''}
            principalId={sessionInfo.session?.principalId ?? ''}
            selectedAppId={selectedAppId}
            authorizedPerms={authorizedPerms}
            canManageModules={canManageModules}
            canManageSandboxes={canManageSandboxes}
            onMutated={async () => {
              await loadCatalog();
              onCatalogMutated?.();
            }}
            onUseSkillInWorkspace={
              onUseSkillInWorkspace ? (skillId) => onUseSkillInWorkspace(skillId, false) : undefined
            }
          />
        </div>
  );

  if (embedded) {
    return (
      <div className="flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <header className="flex h-11 shrink-0 items-center justify-between gap-2 border-b border-border/60 px-2.5 sm:gap-3 sm:px-4">
          <div className="flex min-w-0 flex-1 items-center gap-1.5 sm:gap-2">
            {headerLeading}
            <Separator orientation="vertical" className="h-4 shrink-0" />
            <div className="flex min-w-0 flex-1 items-center gap-1.5 text-xs text-muted-foreground">
              <span className="hidden shrink-0 sm:inline">{t('shell.nav.workspace')}</span>
              <span aria-hidden="true" className="hidden text-border sm:inline">/</span>
              <span className="min-w-0 truncate font-medium text-foreground/90">{t('capabilities.title')}</span>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
            {(availableApps.length > 0 || selectedAppId) && (
              <NativeSelect
                value={selectedAppId}
                onChange={(e) => setSelectedAppId(e.target.value)}
                className="h-7 w-36 max-w-[44vw] text-xs sm:w-44"
              >
                <option value="">{t('capabilities.appScopeAll')}</option>
                {availableApps.map((app) => (
                  <option key={app.app_id} value={app.app_id}>
                    {app.display_name} ({app.app_id})
                  </option>
                ))}
                {selectedAppId && !availableApps.some((a) => a.app_id === selectedAppId) && (
                  <option value={selectedAppId}>{selectedAppId}</option>
                )}
              </NativeSelect>
            )}
            <Button
              type="button"
              variant="outline"
              size="xs"
              onClick={() => void loadCatalog()}
              disabled={loading}
              aria-label={t('common.refresh')}
              title={t('common.refresh')}
              className="h-7 gap-1.5 px-2 text-xs sm:px-2.5"
            >
              <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
              <span className="hidden sm:inline">{t('common.refresh')}</span>
            </Button>
          </div>
        </header>
        <div className="app-scroll-viewport min-h-0 flex-1 overflow-y-auto overflow-x-hidden">{mainContent}</div>
      </div>
    );
  }

  return (
    <div className="flex h-full min-h-0 w-full flex-1 bg-sidebar">
      {/* Left Navigation Sidebar (shadcn sidebar-08 inset style) */}
      <aside className="hidden w-60 shrink-0 flex-col bg-sidebar p-2 md:flex">
        <SidebarHeader className="px-1">
          <div className="flex items-center gap-2 px-2 py-1 text-xs font-semibold text-sidebar-foreground">
            <Blocks className="size-4 text-muted-foreground" aria-hidden="true" />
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
                  <Link to={selectedAppId ? `/library?app=${encodeURIComponent(selectedAppId)}` : '/library'}>
                    <FolderArchive className="size-4" />
                    <span>{t('library.navLabel')}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton asChild>
                  <Link to={selectedAppId ? `/workspace?app=${encodeURIComponent(selectedAppId)}` : '/workspace'}>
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
      <SidebarInset className="app-scroll-viewport m-0 min-h-0 flex-1 overflow-y-auto overflow-x-hidden md:m-2 md:rounded-xl md:border md:shadow-xs">
        {mainContent}
      </SidebarInset>
    </div>
  );
}
