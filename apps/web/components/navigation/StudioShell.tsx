'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { ShieldAlert, ShieldCheck, PanelsTopLeft, Layers2, Blocks, Moon, Sun, Monitor, Languages, ChevronDown } from 'lucide-react';
import studioConfig from '@/studio.config';
import { resolveLocalizedText, type StudioNavItem } from '@/plugins/registry';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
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
  const pathname = usePathname();
  const { locale, toggleLocale, t } = useI18n();
  const { theme, cycleTheme } = useTheme();
  const [sessionInfo, setSessionInfo] = useState<SessionInfoResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const loadSession = useCallback(async () => {
    const res = await apiJson<SessionInfoResponse>('/api/auth/session');
    if (res.ok) {
      setSessionInfo(res.data);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  const handleLogout = async () => {
    if (!sessionInfo?.csrfToken) return;
    await apiJson('/api/auth/logout', {
      method: 'POST',
      csrfToken: sessionInfo.csrfToken,
    });
    await loadSession();
  };

  if (loading || !sessionInfo) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-sm text-muted-foreground">
        {t('common.loading')}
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

  const navLabel = (item: StudioNavItem) => {
    if (item.id === 'workspace') return t('shell.nav.workspace');
    if (item.id === 'capabilities') return t('shell.nav.capabilities');
    if (item.id === 'admin') return t('shell.nav.admin');
    return resolveLocalizedText(item.localizedLabel ?? item.label, locale);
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
            <Link href="/chat" className="flex shrink-0 items-center gap-2.5">
              {studioConfig.branding.logoImageUrl ? (
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  src={studioConfig.branding.logoImageUrl}
                  alt={studioConfig.branding.productName}
                  className="size-8 shrink-0 rounded-lg object-contain"
                />
              ) : (
                <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground shadow-xs">
                  {studioConfig.branding.logoText}
                </div>
              )}
              <div className="hidden md:block">
                <div className="text-sm font-semibold leading-none tracking-tight">
                  {studioConfig.branding.productName}
                </div>
                <div className="mt-0.5 hidden text-[11px] text-muted-foreground xl:block">{t('shell.subtitle')}</div>
              </div>
            </Link>

            {sessionInfo.authenticated && (
              <>
                <Separator orientation="vertical" className="hidden h-5 md:block" />
                <nav className="flex min-w-0 items-center gap-1 overflow-x-auto">
                  {studioConfig.navigation.map((item) => {
                    const active =
                      pathname === item.href ||
                      Boolean(pathname?.startsWith(`${item.href}/`)) ||
                      (item.id === 'workspace' &&
                        (pathname === '/capabilities' ||
                          pathname === '/library' ||
                          pathname === '/projects' ||
                          Boolean(pathname?.startsWith('/projects/'))));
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
                          : Layers2;
                    return (
                      <Link
                        key={item.id}
                        href={item.href}
                        className={cn(
                          'inline-flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md px-2.5 text-xs font-medium transition-colors sm:px-3',
                          active
                            ? 'bg-secondary text-foreground shadow-2xs'
                            : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                        )}
                      >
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
