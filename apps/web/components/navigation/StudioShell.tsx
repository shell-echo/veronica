'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { LogOut, RefreshCw, ShieldAlert, Terminal, Layers, Moon, Sun } from 'lucide-react';
import studioConfig from '@/studio.config';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { LoginGate } from './LoginGate';

interface StudioShellProps {
  children: (ctx: {
    sessionInfo: SessionInfoResponse;
    refreshSession: () => Promise<void>;
  }) => React.ReactNode;
}

export function StudioShell({ children }: StudioShellProps) {
  const pathname = usePathname();
  const [sessionInfo, setSessionInfo] = useState<SessionInfoResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [dark, setDark] = useState(false);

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

  const toggleTheme = () => {
    setDark((prev) => {
      const next = !prev;
      if (typeof document !== 'undefined') {
        document.documentElement.classList.toggle('dark', next);
      }
      return next;
    });
  };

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
        Connecting to Veronica Studio BFF...
      </div>
    );
  }

  const maturity = (sessionInfo.health?.maturity as Record<string, unknown> | undefined) ?? {};
  const healthOk = sessionInfo.health?.status === 'ok';
  const readyOk = sessionInfo.ready?.status === 'ready';

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
        <div className="mx-auto flex h-14 max-w-[1600px] items-center justify-between gap-4 px-4 lg:px-6">
          <div className="flex items-center gap-5">
            <Link href="/workspace" className="flex items-center gap-2.5">
              <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground shadow-xs">
                {studioConfig.branding.logoText}
              </div>
              <div className="hidden sm:block">
                <div className="text-sm font-semibold leading-none tracking-tight">
                  {studioConfig.branding.productName}
                </div>
                <div className="mt-0.5 text-[11px] text-muted-foreground">Multi-Tenant Sig v2 BFF</div>
              </div>
            </Link>

            {sessionInfo.authenticated && (
              <>
                <Separator orientation="vertical" className="hidden h-5 sm:block" />
                <nav className="flex items-center gap-1">
                  {studioConfig.navigation.map((item) => {
                    const active = pathname?.startsWith(item.href);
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
                          'inline-flex h-8 items-center gap-1.5 rounded-md px-3 text-xs font-medium transition-colors',
                          active
                            ? 'bg-secondary text-foreground shadow-2xs'
                            : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                        )}
                      >
                        <Icon className="size-3.5" />
                        {item.label}
                      </Link>
                    );
                  })}
                </nav>
              </>
            )}
          </div>

          <div className="flex items-center gap-2">
            <div className="hidden items-center gap-1.5 md:flex">
              <Badge variant={healthOk ? 'success' : 'destructive'} className="gap-1.5 font-mono text-[11px]">
                <span className={cn('size-1.5 rounded-full', healthOk ? 'bg-emerald-500' : 'bg-destructive')} />
                {healthOk ? 'healthy' : 'offline'}
              </Badge>
              <Badge variant={readyOk ? 'secondary' : 'warning'} className="font-mono text-[11px]">
                {readyOk ? 'ready' : 'degraded'}
              </Badge>
            </div>

            {sessionInfo.authenticated && sessionInfo.session && (
              <>
                <Separator orientation="vertical" className="hidden h-5 md:block" />
                <div className="flex items-center gap-1.5 rounded-md border bg-muted/40 px-2.5 py-1 text-xs">
                  <span className="font-mono font-medium text-foreground">{sessionInfo.session.tenantId}</span>
                  <span className="text-muted-foreground">/</span>
                  <span className="font-mono text-muted-foreground">{sessionInfo.session.principalId}</span>
                  {(sessionInfo.platformRoles?.length ?? 0) > 0 && (
                    <Badge variant="outline" className="ml-1 font-mono text-[10px]">
                      {sessionInfo.platformRoles?.join(', ')}
                    </Badge>
                  )}
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  onClick={() => void loadSession()}
                  title="Refresh live session & permissions"
                >
                  <RefreshCw className="size-3.5" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  onClick={toggleTheme}
                  title={dark ? 'Switch to light theme' : 'Switch to dark theme'}
                >
                  {dark ? <Sun className="size-3.5" /> : <Moon className="size-3.5" />}
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={() => void handleLogout()}>
                  <LogOut className="size-3.5" />
                  <span className="hidden sm:inline">Sign out</span>
                </Button>
              </>
            )}

            {!sessionInfo.authenticated && (
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                onClick={toggleTheme}
                title={dark ? 'Switch to light theme' : 'Switch to dark theme'}
              >
                {dark ? <Sun className="size-3.5" /> : <Moon className="size-3.5" />}
              </Button>
            )}
          </div>
        </div>

        {/* Honest Maturity Disclosure Strip */}
        <div className="border-t bg-muted/40 px-4 py-1 text-[11px] text-muted-foreground lg:px-6">
          <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5">
              <ShieldAlert className="size-3.5 text-amber-600 dark:text-amber-400" />
              <span className="font-medium text-foreground">Maturity Disclosure:</span>
              <code className="font-mono">
                formal_contract_gate_passed={String(maturity.formal_contract_gate_passed ?? false)}
              </code>
              <span>·</span>
              <code className="font-mono">production_approved={String(maturity.production_approved ?? false)}</code>
              <span>·</span>
              <code className="font-mono">
                r36_49_formal_status={String(maturity.r36_49_formal_status ?? 'not_executed')}
              </code>
            </span>
            <span className="hidden font-mono text-[10px] sm:inline">Zero-CDN diagnostic shell at Veronica /ui</span>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1">
        {!sessionInfo.authenticated ? (
          <LoginGate sessionInfo={sessionInfo} onAuthenticated={loadSession} />
        ) : (
          children({ sessionInfo, refreshSession: loadSession })
        )}
      </main>
    </div>
  );
}
