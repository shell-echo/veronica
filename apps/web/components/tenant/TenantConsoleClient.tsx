import React, { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import {
  AppWindow,
  BookOpen,
  Boxes,
  Cpu,
  Download,
  Eye,
  Key,
  RefreshCw,
  Sparkles,
  X,
} from 'lucide-react';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import { GovernedModuleIcon } from '@/components/ui/semanticIcons';
import {
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarTrigger,
} from '@/components/ui/sidebar';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { SidebarBrandHeader } from '@/components/navigation/SidebarBrandHeader';
import { SidebarSecondaryNav } from '@/components/navigation/SidebarSecondaryNav';
import { UserAccountMenu } from '@/components/navigation/UserAccountMenu';
import { resolveSyncedLeftRailWidth } from '@/lib/workspace/layoutStorage';
import { ModelIcon } from '@/components/workspace/ModelIcon';
import { ApiReferencePanel } from '@/components/shared/ApiReferencePanel';
import { ExternalMcpServersPanel } from '@/components/admin/ExternalMcpServersPanel';
import { TenantCapabilitiesPanel } from '@/components/admin/TenantCapabilitiesPanel';
import { PreviewPolicyCard } from '@/components/admin/PreviewPolicyCard';
import { StorageConnectionsPanel } from '@/components/admin/StorageConnectionsPanel';
import { TenantApplicationsPanel } from '@/components/tenant/TenantApplicationsPanel';
import { TenantSandboxConnectionsPanel } from '@/components/tenant/TenantSandboxConnectionsPanel';

interface GrantRecord {
  grant_id: string;
  principal_id: string;
  allowed_models: string[];
  budget_token_limit: number;
  used_tokens?: number;
  remaining_tokens?: number;
  revoked?: boolean;
  budget_frozen?: boolean;
}

interface ModuleRecord {
  module_dir: string;
  module_id: string;
  state: string;
  version?: string;
}

const useIsomorphicLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect;

export type TenantTab =
  | 'tenant-grants'
  | 'tenant-modules'
  | 'tenant-capabilities'
  | 'tenant-sandboxes'
  | 'tenant-preview'
  | 'tenant-applications'
  | 'tenant-audit'
  | 'tenant-api-docs';

const VALID_TENANT_TABS = new Set<TenantTab>([
  'tenant-grants',
  'tenant-modules',
  'tenant-capabilities',
  'tenant-sandboxes',
  'tenant-preview',
  'tenant-applications',
  'tenant-audit',
  'tenant-api-docs',
]);

const TENANT_TAB_PATHS: Readonly<Record<TenantTab, string>> = {
  'tenant-grants': '/grants',
  'tenant-modules': '/modules',
  'tenant-capabilities': '/capabilities',
  'tenant-sandboxes': '/sandboxes',
  'tenant-preview': '/preview',
  'tenant-applications': '/applications',
  'tenant-audit': '/snapshots',
  'tenant-api-docs': '/api-docs',
};

function resolveInitialTenantTab(initialTab: TenantTab | undefined, search: string): TenantTab {
  if (initialTab && VALID_TENANT_TABS.has(initialTab)) return initialTab;
  const fromQuery = new URLSearchParams(search).get('tab')?.trim();
  if (fromQuery && VALID_TENANT_TABS.has(fromQuery as TenantTab)) {
    return fromQuery as TenantTab;
  }
  return 'tenant-grants';
}

export function TenantConsoleClient({
  sessionInfo,
  refreshSession,
  onLogout,
  initialTab,
}: {
  sessionInfo: SessionInfoResponse;
  refreshSession: () => Promise<void>;
  onLogout?: () => Promise<void>;
  initialTab?: TenantTab;
}) {
  const { locale, t } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const layoutStorageKey = `veronica_ws_layout:${sessionInfo.session?.tenantId ?? 'anon'}:${sessionInfo.session?.principalId || 'anon'}`;
  const [leftRailWidth, setLeftRailWidth] = useState<number | null>(null);

  useIsomorphicLayoutEffect(() => {
    const syncWidth = () => {
      const measured = containerRef.current?.getBoundingClientRect().width ?? window.innerWidth;
      setLeftRailWidth(
        resolveSyncedLeftRailWidth({
          storageKey: layoutStorageKey,
          containerWidth: Number.isFinite(measured) && measured > 0 ? Math.round(measured) : 0,
        }),
      );
    };
    syncWidth();
    let observer: ResizeObserver | null = null;
    if (typeof ResizeObserver !== 'undefined' && containerRef.current) {
      observer = new ResizeObserver(() => syncWidth());
      observer.observe(containerRef.current);
    }
    const onStorage = (ev: StorageEvent) => {
      if (ev.key === layoutStorageKey) syncWidth();
    };
    window.addEventListener('resize', syncWidth);
    window.addEventListener('storage', onStorage);
    return () => {
      observer?.disconnect();
      window.removeEventListener('resize', syncWidth);
      window.removeEventListener('storage', onStorage);
    };
  }, [layoutStorageKey]);

  const csrf = sessionInfo.csrfToken ?? '';
  const tPerms = useMemo(() => new Set(sessionInfo.tenantPermissions ?? []), [sessionInfo.tenantPermissions]);

  const [tab, setTab] = useState<TenantTab>(() => resolveInitialTenantTab(initialTab, location.search));

  useEffect(() => {
    const resolved = resolveInitialTenantTab(initialTab, location.search);
    setTab(resolved);
  }, [initialTab, location.search]);

  const selectTab = useCallback(
    (nextTab: TenantTab) => {
      setTab(nextTab);
      setMobileDrawerOpen(false);
      const targetPath = TENANT_TAB_PATHS[nextTab];
      if (location.pathname !== targetPath || location.search.includes('tab=')) {
        const params = new URLSearchParams(location.search);
        params.delete('tab');
        if (nextTab !== 'tenant-api-docs') {
          params.delete('view');
          params.delete('chapter');
        }
        const qs = params.toString();
        void navigate(`${targetPath}${qs ? `?${qs}` : ''}`);
      }
    },
    [location.pathname, location.search, navigate],
  );

  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const setNotice = useCallback((msg: string | null) => {
    if (msg) toast.success(msg);
  }, []);

  // Tenant Grants & Modules state
  const [grants, setGrants] = useState<GrantRecord[]>([]);
  const [modules, setModules] = useState<ModuleRecord[]>([]);
  const [grantFormId, setGrantFormId] = useState('grant-studio-1');
  const [grantFormModels, setGrantFormModels] = useState('gpt-4o-mini,deepseek-chat');
  const [grantFormBudget, setGrantFormBudget] = useState(200000);
  const [grantFormMaxPerCall, setGrantFormMaxPerCall] = useState(16384);
  const [grantFormPrincipal, setGrantFormPrincipal] = useState('');
  const [snapshotPreview, setSnapshotPreview] = useState<string>('');

  const canReadGrants = !sessionInfo.rbacEnabled || tPerms.has('agent:grant:read');
  const canReadModules = !sessionInfo.rbacEnabled || tPerms.has('module:read');

  const loadTenantGrants = useCallback(async () => {
    const res = await apiJson<{ grants?: GrantRecord[] }>('/api/tenant/agent/grants');
    if (res.ok) setGrants(res.data.grants ?? []);
    else setError(`Load grants failed (${res.status}): ${res.error}`);
  }, [setError]);

  const loadTenantModules = useCallback(async () => {
    const res = await apiJson<{ modules?: ModuleRecord[] }>('/api/tenant/modules');
    if (res.ok) setModules(res.data.modules ?? []);
    else setError(`Load modules failed (${res.status}): ${res.error}`);
  }, [setError]);

  useEffect(() => {
    if (tab === 'tenant-grants' && canReadGrants) void loadTenantGrants();
    if (tab === 'tenant-modules' && canReadModules) void loadTenantModules();
  }, [tab, canReadGrants, canReadModules, loadTenantGrants, loadTenantModules]);

  const issueGrant = async (e: React.FormEvent) => {
    e.preventDefault();
    const models = grantFormModels
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const budgetVal = Math.max(1, Math.floor(Number(grantFormBudget) || 0));
    const perCallVal = Math.max(1, Math.min(budgetVal, Math.floor(Number(grantFormMaxPerCall) || 0)));
    const res = await apiJson('/api/tenant/agent/grants', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        grant_id: grantFormId.trim(),
        allowed_models: models,
        budget_token_limit: budgetVal,
        max_tokens_per_call: perCallVal,
        ...(grantFormPrincipal.trim() ? { principal_id: grantFormPrincipal.trim() } : {}),
      },
    });
    if (!res.ok) {
      setError(`Issue grant failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Issued grant ${grantFormId}.`);
    await loadTenantGrants();
  };

  const revokeGrant = async (grantId: string) => {
    const res = await apiJson(`/api/tenant/agent/grants/${encodeURIComponent(grantId)}/revoke`, {
      method: 'POST',
      csrfToken: csrf,
      body: {},
    });
    if (!res.ok) {
      setError(`Revoke grant failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Revoked grant ${grantId}.`);
    await loadTenantGrants();
  };

  const runModuleAction = async (moduleId: string, action: 'admit' | 'deprecate' | 'revoke') => {
    const res = await apiJson(`/api/tenant/modules/${encodeURIComponent(moduleId)}/${action}`, {
      method: 'POST',
      csrfToken: csrf,
      body: {},
    });
    if (!res.ok) {
      setError(`Module ${action} failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Module ${moduleId}: ${action} completed.`);
    await loadTenantModules();
  };

  const exportSnapshot = async (kind: 'agent' | 'modules') => {
    const url = kind === 'agent' ? '/api/tenant/agent/audit' : '/api/tenant/modules/audit';
    const res = await apiJson(url);
    if (!res.ok) {
      setError(`Audit export failed (${res.status}): ${res.error}`);
      return;
    }
    const text = JSON.stringify(res.data, null, 2);
    setSnapshotPreview(text);
    const blob = new Blob([text], { type: 'application/json' });
    const dl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = dl;
    a.download = `veronica-${sessionInfo.session?.tenantId}-${kind}-audit.json`;
    a.click();
    URL.revokeObjectURL(dl);
    setNotice(`Downloaded tamper-evident ${kind} audit snapshot.`);
  };

  const navBtn = (
    id: TenantTab,
    label: string,
    Icon: React.ComponentType<{ className?: string }>,
    allowed = true,
  ) => (
    <SidebarMenuItem key={id}>
      <SidebarMenuButton
        isActive={tab === id}
        disabled={!allowed}
        onClick={() => selectTab(id)}
        className={cn(
          'h-8 cursor-pointer gap-2.5 text-[13px]',
          !allowed && 'cursor-not-allowed opacity-45',
        )}
      >
        <Icon className="size-3.5 shrink-0 text-muted-foreground" />
        <span className="truncate">{label}</span>
      </SidebarMenuButton>
    </SidebarMenuItem>
  );

  const activeTabMeta: Record<TenantTab, { title: string; desc: string; onRefresh?: () => void }> = {
    'tenant-grants': {
      title: t('admin.grants.title', { tenant: sessionInfo.session?.tenantId ?? '' }),
      desc: t('admin.grants.desc'),
      onRefresh: canReadGrants ? () => void loadTenantGrants() : undefined,
    },
    'tenant-modules': {
      title: t('admin.modules.title'),
      desc: t('admin.modules.desc'),
      onRefresh: canReadModules ? () => void loadTenantModules() : undefined,
    },
    'tenant-capabilities': {
      title: locale === 'zh-CN' ? '租户技能与扩展编排' : 'Tenant Skills & Extensions',
      desc:
        locale === 'zh-CN'
          ? '创建、发布、停用或回滚租户级声明式技能与扩展版本。'
          : 'Author, publish, disable, or roll back tenant-scoped declarative skills and extensions.',
    },
    'tenant-sandboxes': {
      title: t('admin.sandboxes.title'),
      desc: t('admin.sandboxes.desc'),
    },
    'tenant-preview': {
      title: t('admin.preview.title'),
      desc: t('admin.preview.desc'),
    },
    'tenant-applications': {
      title: t('admin.applications.title'),
      desc: t('admin.applications.desc'),
    },
    'tenant-audit': {
      title: t('admin.snapshots.title'),
      desc: t('admin.snapshots.desc'),
    },
    'tenant-api-docs': {
      title: t('tenant.apiDocs.title'),
      desc: t('tenant.apiDocs.desc'),
    },
  };

  const currentMeta = activeTabMeta[tab];
  const activeGrantCount = grants.filter((x) => !x.revoked).length;
  const activeModuleCount = modules.filter((x) => x.state === 'active').length;
  const formatCompactTokens = (value: number) =>
    value >= 1_000_000
      ? `${(value / 1_000_000).toFixed(1)}M`
      : value >= 1_000
        ? `${(value / 1_000).toFixed(1)}K`
        : String(value);

  return (
    <div
      ref={containerRef}
      className="relative flex h-full min-h-0 w-full flex-1 flex-col overflow-hidden bg-sidebar lg:flex-row"
    >
      {/* Mobile Left Drawer Backdrop */}
      {mobileDrawerOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 backdrop-blur-[1px] lg:hidden"
          onClick={() => setMobileDrawerOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Left Tenant Console Sidebar (shadcn/ui sidebar-08 inset pattern, width-synced with Workspace) */}
      <aside
        data-variant="inset"
        style={
          leftRailWidth !== null
            ? ({ '--resized-width': `${leftRailWidth}px` } as React.CSSProperties)
            : undefined
        }
        className={cn(
          'peer fixed inset-y-0 left-0 z-50 flex w-[min(86vw,320px)] shrink-0 flex-col gap-2 border-r bg-sidebar p-2 shadow-2xl transition-transform duration-200 lg:static lg:z-auto lg:h-full lg:min-h-0 lg:w-[var(--resized-width,var(--ws-left-w,264px))] lg:translate-x-0 lg:border-r-0 lg:shadow-none',
          mobileDrawerOpen ? 'translate-x-0' : '-translate-x-full',
          sidebarOpen ? 'veronica-vt-sidebar' : 'lg:hidden',
        )}
      >
        <SidebarHeader className="px-1">
          <SidebarBrandHeader
            scope="tenant"
            sessionInfo={sessionInfo}
            trailing={
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                className="size-7 shrink-0 lg:hidden"
                onClick={() => setMobileDrawerOpen(false)}
                title={t('common.close')}
                aria-label={t('common.close')}
              >
                <X className="size-3.5" />
              </Button>
            }
          />
        </SidebarHeader>

        <SidebarContent className="space-y-4 px-1 pt-1">
          <div className="space-y-1">
            <div className="px-2 pb-0.5 text-[11px] font-medium text-muted-foreground">
              {t('admin.section.tenant', { tenant: sessionInfo.session?.tenantId ?? '' })}
            </div>
            <SidebarMenu className="flex flex-col gap-0.5">
              {navBtn('tenant-grants', t('admin.tab.grants'), Key, canReadGrants)}
              {navBtn('tenant-modules', t('admin.tab.modules'), Boxes, canReadModules)}
              {navBtn(
                'tenant-capabilities',
                locale === 'zh-CN' ? '技能与扩展' : 'Skills & Extensions',
                Sparkles,
                !sessionInfo.rbacEnabled || tPerms.has('capability:read') || tPerms.has('capability:manage'),
              )}
              {navBtn(
                'tenant-sandboxes',
                t('admin.tab.sandboxes'),
                Cpu,
                !sessionInfo.rbacEnabled ||
                  tPerms.has('sandbox:provider:manage') ||
                  tPerms.has('sandbox:catalog:discover'),
              )}
              {navBtn(
                'tenant-preview',
                t('admin.tab.preview'),
                Eye,
                !sessionInfo.rbacEnabled ||
                  tPerms.has('capability:read') ||
                  tPerms.has('capability:manage') ||
                  tPerms.has('sandbox:provider:manage'),
              )}
              {navBtn(
                'tenant-applications',
                t('admin.tab.applications'),
                AppWindow,
                !sessionInfo.rbacEnabled || tPerms.has('application:read') || tPerms.has('application:manage'),
              )}
              {navBtn(
                'tenant-audit',
                t('admin.tab.snapshots'),
                Download,
                !sessionInfo.rbacEnabled || tPerms.has('agent:audit') || tPerms.has('module:audit'),
              )}
            </SidebarMenu>
          </div>

          <Separator className="bg-sidebar-border/70" />

          <div className="space-y-1">
            <div className="px-2 pb-0.5 text-[11px] font-medium text-muted-foreground">
              {t('tenant.section.developer')}
            </div>
            <SidebarMenu className="flex flex-col gap-0.5">
              {navBtn('tenant-api-docs', t('tenant.tab.apiDocs'), BookOpen, true)}
            </SidebarMenu>
          </div>
        </SidebarContent>

        <SidebarSecondaryNav scope="tenant" sessionInfo={sessionInfo} />

        <SidebarFooter className="border-t border-sidebar-border/60 px-1 pt-2 pb-0.5">
          <UserAccountMenu
            sessionInfo={sessionInfo}
            variant="sidebar"
            onRefreshSession={refreshSession}
            onLogout={onLogout}
          />
        </SidebarFooter>
      </aside>

      {/* Main Content Inset Card (matches /workspace shadcn sidebar-08 geometry) */}
      <SidebarInset
        className={cn(
          'min-h-0 min-w-0 flex-1 overflow-hidden bg-background lg:my-2 lg:mr-2 lg:rounded-xl lg:shadow-sm lg:ring-1 lg:ring-border/60',
          !sidebarOpen && 'lg:ml-2',
        )}
      >
        <header className="flex h-11 shrink-0 items-center justify-between gap-3 border-b border-border/60 px-3 sm:px-4">
          <div className="flex min-w-0 items-center gap-2">
            <SidebarTrigger
              type="button"
              className="-ml-1 lg:hidden"
              aria-label={locale === 'zh-CN' ? '切换导航栏' : 'Toggle sidebar'}
              onClick={() => setMobileDrawerOpen((v) => !v)}
            />
            <SidebarTrigger
              type="button"
              className="-ml-1 hidden lg:inline-flex"
              aria-label={locale === 'zh-CN' ? '切换导航栏' : 'Toggle sidebar'}
              onClick={() => setSidebarOpen((v) => !v)}
            />
            <Separator orientation="vertical" className="h-4" />
            <div className="flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground">
              <span className="shrink-0">{t('shell.nav.tenant')}</span>
              <span aria-hidden="true" className="text-border">
                /
              </span>
              <span className="truncate font-medium text-foreground/90">{currentMeta.title}</span>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {currentMeta.onRefresh && (
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-7 gap-1.5 px-2.5 text-xs"
                onClick={currentMeta.onRefresh}
              >
                <RefreshCw className="size-3.5" />
                <span>{t('common.refresh')}</span>
              </Button>
            )}
          </div>
        </header>

        <div className="app-scroll-viewport min-h-0 flex-1 overflow-y-auto overflow-x-hidden">
          <div className="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6">
            <div className="min-w-0 space-y-1">
              <h1 className="text-lg font-semibold leading-snug tracking-tight text-foreground">
                {currentMeta.title}
              </h1>
              <p className="max-w-3xl text-[13px] leading-relaxed text-muted-foreground">{currentMeta.desc}</p>
            </div>

            {/* TENANT: GRANTS */}
            {tab === 'tenant-grants' && (
              <div className="space-y-5">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <Card className="gap-0 py-0 shadow-none">
                    <CardContent className="px-4 py-3.5">
                      <div className="text-[11px] text-muted-foreground">
                        {locale === 'zh-CN' ? '授权总数' : 'Total Grants'}
                      </div>
                      <div className="mt-1 text-xl font-semibold tabular-nums">{grants.length}</div>
                    </CardContent>
                  </Card>
                  <Card className="gap-0 py-0 shadow-none">
                    <CardContent className="px-4 py-3.5">
                      <div className="text-[11px] text-muted-foreground">
                        {locale === 'zh-CN' ? '生效中' : 'Active Grants'}
                      </div>
                      <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
                        {activeGrantCount}
                      </div>
                    </CardContent>
                  </Card>
                  <Card className="col-span-2 gap-0 py-0 shadow-none sm:col-span-1">
                    <CardContent className="px-4 py-3.5">
                      <div className="text-[11px] text-muted-foreground">
                        {locale === 'zh-CN' ? '累计已用 Token' : 'Total Used Tokens'}
                      </div>
                      <div className="mt-1 text-xl font-semibold tabular-nums">
                        {formatCompactTokens(grants.reduce((acc, g) => acc + (g.used_tokens ?? 0), 0))}
                      </div>
                    </CardContent>
                  </Card>
                </div>
                {(!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
                  <Card>
                    <CardHeader className="pb-2">
                      <CardTitle className="text-sm">{t('admin.grants.issueCard')}</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                        <span className="text-muted-foreground">
                          {locale === 'zh-CN' ? '预算预设：' : 'Presets:'}
                        </span>
                        {[
                          {
                            label: locale === 'zh-CN' ? '基础问答 (32K / 4K)' : 'Basic Q&A (32K / 4K)',
                            budget: 32000,
                            perCall: 4096,
                          },
                          {
                            label: locale === 'zh-CN' ? '自主工具 (200K / 16K)' : 'Autonomous Tools (200K / 16K)',
                            budget: 200000,
                            perCall: 16384,
                          },
                          {
                            label: locale === 'zh-CN' ? '复杂交付/长推理 (1M / 32K)' : 'Complex / Reasoning (1M / 32K)',
                            budget: 1000000,
                            perCall: 32768,
                          },
                        ].map((preset) => (
                          <Button
                            key={preset.budget}
                            type="button"
                            variant="outline"
                            size="sm"
                            className="h-6 px-2 text-[11px]"
                            onClick={() => {
                              setGrantFormBudget(preset.budget);
                              setGrantFormMaxPerCall(preset.perCall);
                            }}
                          >
                            {preset.label}
                          </Button>
                        ))}
                      </div>
                      <form onSubmit={issueGrant} className="grid grid-cols-1 gap-2.5 sm:grid-cols-6">
                        <Input
                          value={grantFormId}
                          onChange={(e) => setGrantFormId(e.target.value)}
                          placeholder={t('admin.grants.idPlaceholder')}
                          className="h-8 font-mono text-xs"
                          required
                        />
                        <Input
                          value={grantFormModels}
                          onChange={(e) => setGrantFormModels(e.target.value)}
                          placeholder={t('admin.grants.modelsPlaceholder')}
                          className="h-8 font-mono text-xs"
                          required
                        />
                        <Input
                          type="number"
                          min={1}
                          value={grantFormBudget}
                          onChange={(e) => setGrantFormBudget(Number(e.target.value))}
                          placeholder={locale === 'zh-CN' ? '总预算 Token' : 'Total budget'}
                          title={
                            locale === 'zh-CN'
                              ? '总预算 Token 上限 (budget_token_limit)'
                              : 'Total token budget (budget_token_limit)'
                          }
                          className="h-8 font-mono text-xs"
                        />
                        <Input
                          type="number"
                          min={1}
                          max={32768}
                          value={grantFormMaxPerCall}
                          onChange={(e) => setGrantFormMaxPerCall(Number(e.target.value))}
                          placeholder={locale === 'zh-CN' ? '单次输出上限' : 'Max per call'}
                          title={
                            locale === 'zh-CN'
                              ? '单次调用输出上限 (max_tokens_per_call)'
                              : 'Max output tokens per call'
                          }
                          className="h-8 font-mono text-xs"
                        />
                        <Input
                          value={grantFormPrincipal}
                          onChange={(e) => setGrantFormPrincipal(e.target.value)}
                          placeholder={t('admin.grants.principalPlaceholder')}
                          className="h-8 font-mono text-xs"
                        />
                        <Button type="submit" size="sm" className="h-8 text-xs">
                          {t('admin.grants.issueBtn')}
                        </Button>
                      </form>
                      {(grantFormBudget < 16000 ||
                        grantFormMaxPerCall < 2048 ||
                        grantFormMaxPerCall > grantFormBudget) && (
                        <div className="rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-700 dark:text-amber-300">
                          {grantFormMaxPerCall > grantFormBudget
                            ? locale === 'zh-CN'
                              ? '单次输出上限超过总预算，提交时将自动封顶为总预算。'
                              : 'Max per-call output exceeds total budget and will be capped to total budget.'
                            : locale === 'zh-CN'
                              ? '当前预算配置偏低（自主工具模式首轮系统提示词与工具定义约消耗 3,000–4,500 tokens）。建议总预算 ≥ 64,000 且单次输出 ≥ 4,096，避免首轮即触发预算熔断或输出截断。'
                              : 'Budget is low for autonomous tooling (initial system prompt + tool schemas alone consume ~3,000–4,500 tokens). Recommend total budget >= 64,000 and max per call >= 4,096.'}
                        </div>
                      )}
                    </CardContent>
                  </Card>
                )}
                <Card>
                  <CardHeader className="pb-3">
                    <div className="flex min-w-0 items-center justify-between gap-2">
                      <CardTitle className="text-sm">{t('admin.tab.grants')}</CardTitle>
                      <Badge variant="secondary" className="font-mono text-[11px] tabular-nums">
                        {grants.length}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="p-0">
                    <Table fixedLayout className="min-w-[680px]">
                      <colgroup>
                        <col className="w-[26%]" />
                        <col className="w-[30%]" />
                        <col className="w-[28%]" />
                        <col className="w-[16%]" />
                      </colgroup>
                      <TableHeader>
                        <TableRow>
                          <TableHead>{t('admin.grants.colGrant')}</TableHead>
                          <TableHead>{t('admin.grants.colModels')}</TableHead>
                          <TableHead>{t('admin.grants.colUsage')}</TableHead>
                          <TableHead className="text-right">{t('admin.grants.colAction')}</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {grants.map((g) => (
                          <TableRow key={g.grant_id}>
                            <TableCell>
                              <div className="flex flex-wrap items-center gap-1.5 font-mono text-xs font-semibold">
                                <span className="min-w-0 truncate">{g.grant_id}</span>
                                {g.revoked ? (
                                  <Badge variant="destructive" className="text-[10px]">
                                    {t('common.revoked')}
                                  </Badge>
                                ) : !g.budget_frozen ? (
                                  <Badge variant="success" className="text-[10px]">
                                    {t('common.active')}
                                  </Badge>
                                ) : null}
                                {g.budget_frozen && (
                                  <Badge variant="warning" className="text-[10px]">
                                    {t('common.frozen')}
                                  </Badge>
                                )}
                              </div>
                              <div className="truncate font-mono text-[11px] text-muted-foreground">
                                {g.principal_id}
                              </div>
                            </TableCell>
                            <TableCell>
                              <div className="flex min-w-0 flex-wrap gap-1">
                                {g.allowed_models.map((modelId, idx) => (
                                  <Badge
                                    key={`${modelId}-${idx}`}
                                    variant="outline"
                                    className="max-w-full gap-1.5 font-mono text-[11px] font-normal [&>svg]:size-3.5"
                                  >
                                    <ModelIcon modelId={modelId} className="size-3.5 shrink-0" />
                                    <span className="truncate">{modelId}</span>
                                  </Badge>
                                ))}
                              </div>
                            </TableCell>
                            <TableCell>
                              {(() => {
                                const used = g.used_tokens ?? 0;
                                const limit = Math.max(1, g.budget_token_limit);
                                const pct = Math.min(100, Math.round((used / limit) * 100));
                                return (
                                  <div className="w-full max-w-44 space-y-1">
                                    <div className="flex items-center justify-between font-mono text-[11px] tabular-nums">
                                      <span>
                                        {formatCompactTokens(used)} / {formatCompactTokens(g.budget_token_limit)}
                                      </span>
                                      <span className="text-muted-foreground">{pct}%</span>
                                    </div>
                                    <Progress
                                      value={pct}
                                      className="h-1.5"
                                      indicatorClassName={
                                        pct >= 90 ? 'bg-destructive' : pct >= 70 ? 'bg-amber-500' : 'bg-emerald-500'
                                      }
                                    />
                                  </div>
                                );
                              })()}
                            </TableCell>
                            <TableCell className="text-right">
                              {!g.revoked && (!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
                                <Button
                                  type="button"
                                  variant="destructive"
                                  size="xs"
                                  onClick={() => void revokeGrant(g.grant_id)}
                                >
                                  {t('admin.grants.revoke')}
                                </Button>
                              )}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </CardContent>
                </Card>
              </div>
            )}

            {/* TENANT: MODULES & EXTERNAL MCP */}
            {tab === 'tenant-modules' && (
              <div className="space-y-5">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <Card className="gap-0 py-0 shadow-none">
                    <CardContent className="px-4 py-3.5">
                      <div className="text-[11px] text-muted-foreground">
                        {locale === 'zh-CN' ? '模块总数' : 'Total Modules'}
                      </div>
                      <div className="mt-1 text-xl font-semibold tabular-nums">{modules.length}</div>
                    </CardContent>
                  </Card>
                  <Card className="gap-0 py-0 shadow-none">
                    <CardContent className="px-4 py-3.5">
                      <div className="text-[11px] text-muted-foreground">
                        {locale === 'zh-CN' ? '已准入活跃' : 'Admitted Active'}
                      </div>
                      <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
                        {activeModuleCount}
                      </div>
                    </CardContent>
                  </Card>
                  <Card className="col-span-2 gap-0 py-0 shadow-none sm:col-span-1">
                    <CardContent className="px-4 py-3.5">
                      <div className="text-[11px] text-muted-foreground">
                        {locale === 'zh-CN' ? '未活跃 / 停用' : 'Inactive / Revoked'}
                      </div>
                      <div className="mt-1 text-xl font-semibold tabular-nums text-muted-foreground">
                        {modules.length - activeModuleCount}
                      </div>
                    </CardContent>
                  </Card>
                </div>
                <div className="grid grid-cols-[minmax(0,1fr)] gap-3.5 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                  {modules.map((m) => {
                    const modKey = m.module_dir || m.module_id;
                    return (
                      <Card key={modKey} className="min-w-0 overflow-hidden">
                        <CardHeader className="pb-2">
                          <div className="flex items-center justify-between gap-2">
                            <div className="flex min-w-0 items-center gap-2">
                              <GovernedModuleIcon moduleId={modKey} className="size-4 shrink-0" />
                              <CardTitle className="min-w-0 truncate font-mono text-sm">{modKey}</CardTitle>
                            </div>
                            <Badge
                              variant={
                                m.state === 'active'
                                  ? 'success'
                                  : m.state === 'deprecated'
                                    ? 'warning'
                                    : m.state === 'revoked'
                                      ? 'destructive'
                                      : 'secondary'
                              }
                              className="shrink-0 font-mono text-[11px]"
                            >
                              {m.state}
                            </Badge>
                          </div>
                        </CardHeader>
                        {(!sessionInfo.rbacEnabled || tPerms.has('module:manage')) && (
                          <CardContent className="flex gap-2">
                            <Button
                              type="button"
                              variant="outline"
                              size="xs"
                              onClick={() => void runModuleAction(modKey, 'admit')}
                            >
                              {t('admin.modules.admit')}
                            </Button>
                            <Button
                              type="button"
                              variant="secondary"
                              size="xs"
                              onClick={() => void runModuleAction(modKey, 'deprecate')}
                            >
                              {t('admin.modules.deprecate')}
                            </Button>
                            <Button
                              type="button"
                              variant="destructive"
                              size="xs"
                              onClick={() => void runModuleAction(modKey, 'revoke')}
                            >
                              {t('admin.modules.revoke')}
                            </Button>
                          </CardContent>
                        )}
                      </Card>
                    );
                  })}
                </div>
                <ExternalMcpServersPanel
                  csrf={csrf}
                  canManage={!sessionInfo.rbacEnabled || tPerms.has('module:manage')}
                />
              </div>
            )}

            {/* TENANT: DECLARATIVE SKILLS & EXTENSIONS AUTHORING */}
            {tab === 'tenant-capabilities' && (
              <TenantCapabilitiesPanel
                tenantId={sessionInfo.session?.tenantId ?? ''}
                csrf={csrf}
                canManage={!sessionInfo.rbacEnabled || tPerms.has('capability:manage')}
              />
            )}

            {/* TENANT: SANDBOX CONNECTIONS & INTERACTION POLICY */}
            {tab === 'tenant-sandboxes' && (
              <TenantSandboxConnectionsPanel
                csrf={csrf}
                canManage={!sessionInfo.rbacEnabled || tPerms.has('sandbox:provider:manage')}
              />
            )}

            {/* TENANT: PREVIEW & EXTERNAL STORAGE GOVERNANCE */}
            {tab === 'tenant-preview' && (
              <div className="space-y-5">
                <PreviewPolicyCard
                  csrf={csrf}
                  canManage={
                    !sessionInfo.rbacEnabled ||
                    tPerms.has('capability:manage') ||
                    tPerms.has('sandbox:provider:manage') ||
                    tPerms.has('application:manage')
                  }
                />
                <StorageConnectionsPanel
                  csrf={csrf}
                  canManage={
                    !sessionInfo.rbacEnabled ||
                    tPerms.has('capability:manage') ||
                    tPerms.has('sandbox:provider:manage') ||
                    tPerms.has('application:manage')
                  }
                />
              </div>
            )}

            {/* TENANT: APPLICATIONS */}
            {tab === 'tenant-applications' && (
              <TenantApplicationsPanel
                csrf={csrf}
                canManage={!sessionInfo.rbacEnabled || tPerms.has('application:manage')}
              />
            )}

            {/* TENANT: AUDIT SNAPSHOTS */}
            {tab === 'tenant-audit' && (
              <div className="space-y-5">
                <div className="flex flex-wrap gap-3">
                  <Button type="button" onClick={() => void exportSnapshot('agent')}>
                    <Download className="size-4" /> {t('admin.snapshots.exportAgent')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void exportSnapshot('modules')}>
                    <Download className="size-4" /> {t('admin.snapshots.exportModules')}
                  </Button>
                </div>
                {snapshotPreview && (
                  <Card>
                    <CardHeader className="pb-2">
                      <CardTitle className="text-sm">{t('admin.snapshots.title')}</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <pre className="max-h-96 overflow-auto rounded-lg border bg-muted/40 p-3.5 font-mono text-[11px]">
                        {snapshotPreview}
                      </pre>
                    </CardContent>
                  </Card>
                )}
              </div>
            )}

            {/* TENANT: API & CUSTOMIZATION */}
            {tab === 'tenant-api-docs' && (
              <ApiReferencePanel
                scope="tenant"
                tenantId={sessionInfo.session?.tenantId}
                principalId={sessionInfo.session?.principalId}
                urlSearch={location.search}
              />
            )}
          </div>
        </div>
      </SidebarInset>
    </div>
  );
}
