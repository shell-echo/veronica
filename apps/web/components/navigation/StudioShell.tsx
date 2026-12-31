import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router';
import { Building2, ShieldAlert, ShieldCheck, PanelsTopLeft, Layers2, Blocks, Moon, Sun, Monitor, Languages, ChevronDown } from 'lucide-react';
import {
  canAccessPlatformConsole,
  canAccessTenantConsole,
  isCrossSpaHref,
  useShellConfig,
  type ShellNavEntry,
} from '@/lib/shellConfig';
import { prefetchSpaPlane } from '@/lib/prefetchSpaPlane';
import { handleSpaPlaneAnchorClick } from '@/lib/spaPlaneHost';
import {
  clearShellSessionSnapshot,
  readShellSessionSnapshot,
  writeShellSessionSnapshot,
} from '@/lib/shellNavSnapshot';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { resolveCatalogLocalizedText } from '@/lib/i18n/catalogLabels';
import { useTheme } from '@/lib/theme/ThemeProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Separator } from '@/components/ui/separator';
import { LoginGate } from './LoginGate';
import { UserAccountMenu } from './UserAccountMenu';

interface StudioShellProps {
  /** Lock desktop shell to a single 100dvh viewport with internal pane scrolling (ideal for /workspace). */
  viewportLock?: boolean;
  /** Hide the top-right account trigger when the page renders UserAccountMenu in its own SidebarFooter. */
  hideHeaderAccountMenu?: boolean;
  /** Use full-viewport shadcn/ui sidebar-08 inset layout without a global top navbar when authenticated. */
  insetSidebar?: boolean;
  children: (ctx: {
    sessionInfo: SessionInfoResponse;
    refreshSession: () => Promise<void>;
    logout: () => Promise<void>;
  }) => React.ReactNode;
}

export function StudioShell({
  viewportLock = false,
  hideHeaderAccountMenu = false,
  insetSidebar = false,
  children,
}: StudioShellProps) {
  const { pathname } = useLocation();
  const {
    branding,
    navigation,
    currentApp,
    workspaceUrl,
    tenantConsoleUrl,
    controlPlaneUrl,
    platformApiEnabled,
  } = useShellConfig();
  const { locale, toggleLocale, t } = useI18n();
  const { theme, cycleTheme } = useTheme();
  const [initialSnapshot] = useState<SessionInfoResponse | null>(() => readShellSessionSnapshot());
  const [sessionInfo, setSessionInfo] = useState<SessionInfoResponse | null>(initialSnapshot);
  const [loading, setLoading] = useState<boolean>(initialSnapshot === null);
  const sessionReqSeqRef = useRef(0);

  const loadSession = useCallback(async () => {
    const reqSeq = ++sessionReqSeqRef.current;
    const res = await apiJson<SessionInfoResponse>('/api/auth/session');
    if (reqSeq !== sessionReqSeqRef.current) return;
    if (res.ok && res.data.authenticated) {
      writeShellSessionSnapshot(res.data);
      setSessionInfo(res.data);
    } else {
      clearShellSessionSnapshot();
      setSessionInfo(res.ok ? res.data : null);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  const handleLogout = async () => {
    sessionReqSeqRef.current += 1;
    clearShellSessionSnapshot();
    let csrfToken = sessionInfo?.csrfToken;
    if (!csrfToken) {
      const live = await apiJson<SessionInfoResponse>('/api/auth/session');
      if (live.ok && live.data.authenticated && live.data.csrfToken) {
        csrfToken = live.data.csrfToken;
      } else {
        setSessionInfo(live.ok ? live.data : null);
        setLoading(false);
        return;
      }
    }
    await apiJson('/api/auth/logout', {
      method: 'POST',
      csrfToken,
    });
    await loadSession();
  };

  if (loading || !sessionInfo) {
    if (insetSidebar) {
      return (
        <div
          role="status"
          aria-live="polite"
          aria-label={t('common.loading')}
          data-testid="studio-shell-skeleton"
          className={cn(
            'flex min-h-screen flex-col bg-sidebar text-foreground',
            viewportLock && 'h-dvh min-h-0 overflow-hidden',
          )}
        >
          <span className="sr-only">{t('common.loading')}</span>
          <div className="flex min-h-0 flex-1 overflow-hidden">
            <aside className="veronica-vt-sidebar hidden shrink-0 flex-col gap-3 bg-sidebar p-2 lg:flex lg:w-[var(--ws-left-w,264px)]">
              <div className="flex h-9 items-center gap-2.5 px-2">
                <div className="size-7 animate-pulse rounded-lg bg-sidebar-accent/70" />
                <div className="h-3.5 w-24 animate-pulse rounded bg-sidebar-accent/70" />
              </div>
              <div className="space-y-2 px-1">
                <div className="h-8 w-full animate-pulse rounded-lg bg-sidebar-accent/60" />
                <div className="h-7 w-full animate-pulse rounded-md bg-sidebar-accent/45" />
                <div className="h-7 w-5/6 animate-pulse rounded-md bg-sidebar-accent/40" />
                <div className="h-7 w-4/5 animate-pulse rounded-md bg-sidebar-accent/35" />
              </div>
              <div className="mt-auto border-t border-sidebar-border/60 px-1 pt-2.5">
                <div className="h-9 w-full animate-pulse rounded-lg bg-sidebar-accent/50" />
              </div>
            </aside>
            <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden bg-background lg:my-2 lg:mr-2 lg:rounded-xl lg:shadow-sm lg:ring-1 lg:ring-border/60">
              <div className="flex h-11 shrink-0 items-center justify-between border-b border-border/60 px-3 sm:px-4">
                <div className="flex items-center gap-2">
                  <div className="size-6 animate-pulse rounded-md bg-muted/70" />
                  <div className="h-3.5 w-32 animate-pulse rounded bg-muted/60" />
                </div>
                <div className="h-7 w-20 animate-pulse rounded-md bg-muted/50" />
              </div>
              <div className="app-scroll-viewport min-h-0 flex-1 overflow-y-auto overflow-x-hidden">
                <div className="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6">
                  <div className="space-y-2">
                    <div className="h-6 w-48 animate-pulse rounded-md bg-muted/70" />
                    <div className="h-4 w-80 max-w-full animate-pulse rounded bg-muted/45" />
                  </div>
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                    <div className="h-28 animate-pulse rounded-xl border bg-card/60" />
                    <div className="h-28 animate-pulse rounded-xl border bg-card/60" />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      );
    }

    return (
      <div
        role="status"
        aria-live="polite"
        aria-label={t('common.loading')}
        data-testid="studio-shell-skeleton"
        className={cn(
          'flex min-h-screen flex-col bg-background text-foreground',
          viewportLock && 'h-dvh min-h-0 overflow-hidden',
        )}
      >
        <span className="sr-only">{t('common.loading')}</span>
        <header className="sticky top-0 z-30 shrink-0 border-b bg-background/95">
          <div
            className={cn(
              'flex w-full items-center justify-between gap-3 px-3 sm:px-4 lg:px-5',
              viewportLock ? 'h-12' : 'h-14',
            )}
          >
            <div className="flex items-center gap-3">
              <div className="size-8 animate-pulse rounded-lg bg-muted/70" />
              <div className="h-4 w-28 animate-pulse rounded bg-muted/60" />
            </div>
            <div className="h-7 w-24 animate-pulse rounded-full bg-muted/50" />
          </div>
        </header>
        <main className="mx-auto flex w-full min-w-0 max-w-6xl flex-1 flex-col gap-5 px-4 py-6 sm:px-8">
          <div className="space-y-2">
            <div className="h-6 w-48 animate-pulse rounded-md bg-muted/70" />
            <div className="h-4 w-72 max-w-full animate-pulse rounded bg-muted/45" />
          </div>
          <div className="h-40 animate-pulse rounded-xl border bg-card/60" />
        </main>
      </div>
    );
  }

  const maturity = (sessionInfo.health?.maturity as Record<string, unknown> | undefined) ?? {};
  const healthOk = sessionInfo.health?.status === 'ok';
  const readyOk = sessionInfo.ready?.status === 'ready';
  const productionApproved = maturity.production_approved === true;
  const formalContractPassed = maturity.formal_contract_gate_passed === true;
  const formalStatusRaw = String(maturity.r36_49_formal_status ?? 'not_executed');

  const ThemeIcon = theme === 'system' ? Monitor : theme === 'dark' ? Moon : Sun;
  const themeLabel =
    theme === 'system' ? t('shell.theme.system') : theme === 'dark' ? t('shell.theme.dark') : t('shell.theme.light');

  const navLabel = (item: ShellNavEntry) => {
    if (item.id === 'workspace') return t('shell.nav.workspace');
    if (item.id === 'capabilities') return t('shell.nav.capabilities');
    if (item.id === 'tenant') return t('shell.nav.tenant');
    if (item.id === 'admin') return t('shell.nav.platform');
    const raw = item.localizedLabel ?? item.label;
    return resolveCatalogLocalizedText(raw, locale) || item.label;
  };

  const lockViewport = viewportLock && sessionInfo.authenticated;
  const showTopBar = !insetSidebar;

  return (
    <div
      className={cn(
        'flex min-h-screen flex-col bg-background text-foreground',
        lockViewport && 'h-dvh min-h-0 overflow-hidden',
        !showTopBar && 'bg-sidebar',
      )}
    >
      {/* Top Bar (shown on login screen & standalone routes without full-height sidebar-08 shell) */}
      {showTopBar && (
      <header className="sticky top-0 z-30 shrink-0 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
        <div
          className={cn(
            'flex w-full items-center justify-between gap-2 px-3 sm:gap-4 sm:px-4 lg:px-5',
            lockViewport ? 'h-12' : 'h-14',
          )}
        >
          <div className="flex min-w-0 items-center gap-2.5 sm:gap-4 lg:gap-5">
            {isCrossSpaHref(workspaceUrl, currentApp) ? (
              <a
                href={workspaceUrl}
                onClick={(e) => handleSpaPlaneAnchorClick(e, workspaceUrl)}
                onPointerEnter={() => void prefetchSpaPlane(workspaceUrl)}
                onFocus={() => void prefetchSpaPlane(workspaceUrl)}
                className="flex shrink-0 items-center gap-2.5"
              >
                {branding.logoImageUrl ? (
                  <img
                    src={branding.logoImageUrl}
                    alt={branding.productName}
                    className="size-8 shrink-0 rounded-lg object-contain"
                  />
                ) : (
                  <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground shadow-xs">
                    {branding.logoText}
                  </div>
                )}
                <div className="hidden md:block">
                  <div className="text-sm font-semibold leading-none tracking-tight">
                    {branding.productName}
                  </div>
                  <div className="mt-0.5 hidden text-[11px] text-muted-foreground xl:block">{t('shell.subtitle')}</div>
                </div>
              </a>
            ) : (
              <Link to={workspaceUrl} className="flex shrink-0 items-center gap-2.5">
                {branding.logoImageUrl ? (
                  <img
                    src={branding.logoImageUrl}
                    alt={branding.productName}
                    className="size-8 shrink-0 rounded-lg object-contain"
                  />
                ) : (
                  <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground shadow-xs">
                    {branding.logoText}
                  </div>
                )}
                <div className="hidden md:block">
                  <div className="text-sm font-semibold leading-none tracking-tight">
                    {branding.productName}
                  </div>
                  <div className="mt-0.5 hidden text-[11px] text-muted-foreground xl:block">{t('shell.subtitle')}</div>
                </div>
              </Link>
            )}

            {sessionInfo.authenticated && (
              <>
                <Separator orientation="vertical" className="hidden h-5 md:block" />
                <nav className="flex min-w-0 items-center gap-1 overflow-x-auto">
                  {navigation.map((item) => {
                    if (
                      item.id === 'tenant' &&
                      !canAccessTenantConsole(sessionInfo) &&
                      currentApp !== 'tenant-console'
                    ) {
                      return null;
                    }
                    if (
                      item.id === 'admin' &&
                      !canAccessPlatformConsole(sessionInfo, platformApiEnabled) &&
                      currentApp !== 'control-plane'
                    ) {
                      return null;
                    }
                    const resolvedHref =
                      item.id === 'admin'
                        ? controlPlaneUrl
                        : item.id === 'tenant'
                          ? tenantConsoleUrl
                          : item.href;
                    const active =
                      (item.id === 'tenant' && currentApp === 'tenant-console') ||
                      (item.id === 'admin' && currentApp === 'control-plane') ||
                      (item.id === 'workspace' &&
                        currentApp === 'studio' &&
                        (pathname === '/' ||
                          pathname === '/chat' ||
                          Boolean(pathname?.startsWith('/chat/')) ||
                          pathname === '/workspace' ||
                          pathname === '/capabilities' ||
                          pathname === '/library' ||
                          pathname === '/projects' ||
                          Boolean(pathname?.startsWith('/projects/')))) ||
                      pathname === item.href ||
                      Boolean(pathname?.startsWith(`${item.href}/`));
                    const allPerms = new Set([
                      ...(sessionInfo.tenantPermissions ?? []),
                      ...(sessionInfo.platformPermissions ?? []),
                    ]);
                    if (item.permission && !allPerms.has(item.permission)) {
                      return null;
                    }
                    const Icon =
                      item.id === 'workspace'
                        ? PanelsTopLeft
                        : item.id === 'capabilities'
                          ? Blocks
                          : item.id === 'tenant'
                            ? Building2
                            : Layers2;
                    const linkClass = cn(
                      'inline-flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md px-2.5 text-xs font-medium transition-colors sm:px-3',
                      active
                        ? 'bg-secondary text-foreground shadow-2xs'
                        : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                    );
                    if (item.external || isCrossSpaHref(resolvedHref, currentApp)) {
                      return (
                        <a
                          key={item.id}
                          href={resolvedHref}
                          className={linkClass}
                          onClick={!active ? (e) => handleSpaPlaneAnchorClick(e, resolvedHref) : undefined}
                          onPointerEnter={!active ? () => void prefetchSpaPlane(resolvedHref) : undefined}
                          onFocus={!active ? () => void prefetchSpaPlane(resolvedHref) : undefined}
                        >
                          <Icon className="size-3.5" />
                          <span>{navLabel(item)}</span>
                        </a>
                      );
                    }
                    return (
                      <Link key={item.id} to={resolvedHref} className={linkClass}>
                        <Icon className="size-3.5" />
                        <span>{navLabel(item)}</span>
                      </Link>
                    );
                  })}
                </nav>
              </>
            )}
          </div>

          <div className="flex shrink-0 items-center gap-1.5">
            {/* Compact Runtime & Governance Status Popover (shadcn Popover) */}
            <Popover>
              <PopoverTrigger asChild>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="h-8 gap-1.5 rounded-full px-2.5 text-xs font-normal text-muted-foreground hover:text-foreground"
                  title={t('shell.envBadgeHint')}
                >
                  <span
                    className={cn(
                      'size-2 rounded-full',
                      !healthOk
                        ? 'bg-destructive'
                        : readyOk
                          ? 'bg-emerald-500'
                          : 'bg-amber-500',
                    )}
                  />
                  <span className="hidden sm:inline">
                    {productionApproved ? t('shell.envProdBadge') : t('shell.envPreviewBadge')}
                  </span>
                  <ChevronDown className="size-3 opacity-60" />
                </Button>
              </PopoverTrigger>
              <PopoverContent align="end" className="w-80 p-3.5 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-semibold text-foreground">
                    {productionApproved ? (
                      <ShieldCheck className="size-3.5 text-emerald-500" />
                    ) : (
                      <ShieldAlert className="size-3.5 text-amber-500" />
                    )}
                    <span>{t('shell.envPopoverTitle')}</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <Badge variant={healthOk ? 'success' : 'destructive'} className="h-5 gap-1 px-1.5 font-mono text-[10px]">
                      {healthOk ? t('shell.health.ok') : t('shell.health.offline')}
                    </Badge>
                    <Badge variant={readyOk ? 'secondary' : 'warning'} className="h-5 px-1.5 font-mono text-[10px]">
                      {readyOk ? t('shell.ready.ok') : t('shell.ready.degraded')}
                    </Badge>
                  </div>
                </div>
                <p className="mt-1.5 text-[11px] leading-relaxed text-muted-foreground">
                  {productionApproved ? t('shell.envPopoverDescProd') : t('shell.envPopoverDescPreview')}
                </p>
                <div className="mt-2.5 space-y-1.5 rounded-lg border bg-muted/40 p-2.5 text-[11px]">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-muted-foreground">{t('shell.gateProduction')}</span>
                    <span className={cn('font-medium', productionApproved ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400')}>
                      {productionApproved ? t('shell.gatePassed') : t('shell.gateNotApproved')}
                    </span>
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-muted-foreground">{t('shell.gateContract')}</span>
                    <span className="font-medium text-foreground">
                      {formalContractPassed ? t('shell.gatePassed') : t('shell.gatePending')}
                    </span>
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-muted-foreground">{t('shell.gateFormalVerify')}</span>
                    <span className="font-medium text-foreground">
                      {formalStatusRaw === 'not_executed' ? t('shell.gateNotExecuted') : formalStatusRaw}
                    </span>
                  </div>
                </div>
                <div className="mt-2 border-t pt-2 font-mono text-[10px] text-muted-foreground">
                  {t('shell.zeroCdnHint')}
                </div>
              </PopoverContent>
            </Popover>

            {sessionInfo.authenticated && sessionInfo.session ? (
              <UserAccountMenu
                sessionInfo={sessionInfo}
                variant="header"
                onRefreshSession={loadSession}
                onLogout={handleLogout}
                className={hideHeaderAccountMenu ? 'lg:hidden' : undefined}
              />
            ) : (
              <>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="h-8 gap-1 px-2 text-xs font-medium"
                  onClick={toggleLocale}
                  title={t('shell.switchLanguage')}
                >
                  <Languages className="size-3.5" />
                  <span className="hidden sm:inline">{locale === 'zh-CN' ? '中文' : 'EN'}</span>
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="h-8 gap-1 px-2 text-xs font-medium"
                  onClick={cycleTheme}
                  title={t('shell.theme.toggle', { mode: themeLabel })}
                >
                  <ThemeIcon className="size-3.5" />
                </Button>
              </>
            )}
          </div>
        </div>
      </header>
      )}

      {/* Main Content */}
      <main className={cn('min-w-0 flex-1', lockViewport && 'flex min-h-0 flex-col overflow-hidden')}>
        {!sessionInfo.authenticated ? (
          <LoginGate sessionInfo={sessionInfo} onAuthenticated={loadSession} />
        ) : (
          children({ sessionInfo, refreshSession: loadSession, logout: handleLogout })
        )}
      </main>
    </div>
  );
}
