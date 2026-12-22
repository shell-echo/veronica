'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { LogOut, RefreshCw, ShieldAlert, ShieldCheck, Terminal, Layers, Moon, Sun, Monitor, Languages, ChevronDown } from 'lucide-react';
import studioConfig from '@/studio.config';
import { resolveLocalizedText, type StudioNavItem } from '@/plugins/registry';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { useTheme } from '@/lib/theme/ThemeProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { LoginGate } from './LoginGate';

interface StudioShellProps {
  /** Lock desktop shell to a single 100dvh viewport with internal pane scrolling (ideal for /workspace). */
  viewportLock?: boolean;
  children: (ctx: {
    sessionInfo: SessionInfoResponse;
    refreshSession: () => Promise<void>;
  }) => React.ReactNode;
}

export function StudioShell({ viewportLock = false, children }: StudioShellProps) {
  const pathname = usePathname();
  const { locale, toggleLocale, t } = useI18n();
  const { theme, cycleTheme } = useTheme();
  const [sessionInfo, setSessionInfo] = useState<SessionInfoResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [envPopoverOpen, setEnvPopoverOpen] = useState(false);
  const envPopoverRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!envPopoverOpen) return;
    const onPointerDown = (ev: MouseEvent) => {
      if (envPopoverRef.current && !envPopoverRef.current.contains(ev.target as Node)) {
        setEnvPopoverOpen(false);
      }
    };
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') setEnvPopoverOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [envPopoverOpen]);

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
    if (item.id === 'admin') return t('shell.nav.admin');
    return resolveLocalizedText(item.localizedLabel ?? item.label, locale);
  };

  const lockViewport = viewportLock && sessionInfo.authenticated;

  return (
    <div
      className={cn(
        'flex min-h-screen flex-col bg-background text-foreground',
        lockViewport && 'h-dvh min-h-0 overflow-hidden',
      )}
    >
      {/* Top Bar */}
      <header className="sticky top-0 z-30 shrink-0 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
        <div
          className={cn(
            'flex w-full items-center justify-between gap-2 px-3 sm:gap-4 sm:px-4 lg:px-5',
            lockViewport ? 'h-12' : 'h-14',
          )}
        >
          <div className="flex min-w-0 items-center gap-2.5 sm:gap-4 lg:gap-5">
            <Link href="/workspace" className="flex shrink-0 items-center gap-2.5">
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
                    const active = pathname === item.href || Boolean(pathname?.startsWith(`${item.href}/`));
                    const allPerms = new Set([
                      ...(sessionInfo.tenantPermissions ?? []),
                      ...(sessionInfo.platformPermissions ?? []),
                    ]);
                    if (item.permission && !allPerms.has(item.permission)) {
                      return null;
                    }
                    const Icon = item.id === 'workspace' ? Terminal : Layers;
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

          <div className="flex shrink-0 items-center gap-1 sm:gap-1.5">
            <div className="hidden items-center gap-1.5 lg:flex">
              <div ref={envPopoverRef} className="relative">
                <button
                  type="button"
                  aria-expanded={envPopoverOpen}
                  onClick={() => setEnvPopoverOpen((v) => !v)}
                  className={cn(
                    'inline-flex h-6 cursor-pointer items-center gap-1 rounded-full border px-2 text-[11px] font-medium transition-colors',
                    productionApproved
                      ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-700 hover:bg-emerald-500/15 dark:text-emerald-300'
                      : 'border-amber-500/35 bg-amber-500/10 text-amber-700 hover:bg-amber-500/15 dark:text-amber-300',
                  )}
                  title={t('shell.envBadgeHint')}
                >
                  {productionApproved ? <ShieldCheck className="size-3" /> : <ShieldAlert className="size-3" />}
                  <span>{productionApproved ? t('shell.envProdBadge') : t('shell.envPreviewBadge')}</span>
                  <ChevronDown className={cn('size-2.5 opacity-70 transition-transform', envPopoverOpen && 'rotate-180')} />
                </button>

                {envPopoverOpen && (
                  <div className="absolute right-0 top-full z-50 mt-2 w-80 rounded-xl border bg-popover p-3 text-xs text-popover-foreground shadow-xl">
                    <div className="flex items-center gap-1.5 font-semibold text-foreground">
                      {productionApproved ? (
                        <ShieldCheck className="size-3.5 text-emerald-500" />
                      ) : (
                        <ShieldAlert className="size-3.5 text-amber-500" />
                      )}
                      <span>{t('shell.envPopoverTitle')}</span>
                    </div>
                    <p className="mt-1 text-[11px] leading-relaxed text-muted-foreground">
                      {productionApproved ? t('shell.envPopoverDescProd') : t('shell.envPopoverDescPreview')}
                    </p>
                    <div className="mt-2.5 space-y-1.5 rounded-lg border bg-muted/40 p-2 text-[11px]">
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
                  </div>
                )}
              </div>

              <Badge variant={healthOk ? 'success' : 'destructive'} className="gap-1.5 font-mono text-[11px]">
                <span className={cn('size-1.5 rounded-full', healthOk ? 'bg-emerald-500' : 'bg-destructive')} />
                {healthOk ? t('shell.health.ok') : t('shell.health.offline')}
              </Badge>
              <Badge variant={readyOk ? 'secondary' : 'warning'} className="hidden font-mono text-[11px] xl:inline-flex">
                {readyOk ? t('shell.ready.ok') : t('shell.ready.degraded')}
              </Badge>
            </div>

            {sessionInfo.authenticated && sessionInfo.session && (
              <>
                <Separator orientation="vertical" className="mx-1 hidden h-5 lg:block" />
                <div className="hidden max-w-[180px] items-center gap-1.5 truncate rounded-md border bg-muted/40 px-2.5 py-1 text-xs sm:flex md:max-w-none">
                  <span className="truncate font-mono font-medium text-foreground">{sessionInfo.session.tenantId}</span>
                  <span className="text-muted-foreground">/</span>
                  <span className="truncate font-mono text-muted-foreground">{sessionInfo.session.principalId}</span>
                  {(sessionInfo.platformRoles?.length ?? 0) > 0 && (
                    <Badge variant="outline" className="ml-1 hidden font-mono text-[10px] xl:inline-flex">
                      {sessionInfo.platformRoles?.join(', ')}
                    </Badge>
                  )}
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="hidden sm:inline-flex"
                  onClick={() => void loadSession()}
                  title={t('shell.refreshSession')}
                >
                  <RefreshCw className="size-3.5" />
                </Button>
              </>
            )}

            {/* Language Switcher (EN / 中文) */}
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

            {/* Theme Mode Switcher (System / Light / Dark) */}
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-8 gap-1 px-2 text-xs font-medium"
              onClick={cycleTheme}
              title={t('shell.theme.toggle', { mode: themeLabel })}
            >
              <ThemeIcon className="size-3.5" />
              <span className="hidden xl:inline">{themeLabel}</span>
            </Button>

            {sessionInfo.authenticated && sessionInfo.session && (
              <Button type="button" variant="outline" size="sm" className="h-8 px-2 sm:px-3" onClick={() => void handleLogout()}>
                <LogOut className="size-3.5" />
                <span className="hidden md:inline">{t('shell.signOut')}</span>
              </Button>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className={cn('min-w-0 flex-1', lockViewport && 'flex min-h-0 flex-col overflow-hidden')}>
        {!sessionInfo.authenticated ? (
          <LoginGate sessionInfo={sessionInfo} onAuthenticated={loadSession} />
        ) : (
          children({ sessionInfo, refreshSession: loadSession })
        )}
      </main>
    </div>
  );
}
