'use client';

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { LogOut, RefreshCw, ShieldAlert, Terminal, Layers } from 'lucide-react';
import studioConfig from '@/studio.config';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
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
      <div className="flex min-h-screen items-center justify-center text-sm text-slate-400">
        Connecting to Veronica Studio BFF...
      </div>
    );
  }

  const maturity = (sessionInfo.health?.maturity as Record<string, unknown> | undefined) ?? {};
  const healthOk = sessionInfo.health?.status === 'ok';
  const readyOk = sessionInfo.ready?.status === 'ready';

  return (
    <div className="flex min-h-screen flex-col">
      {/* Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-2.5">
          <div className="flex items-center gap-6">
            <Link href="/workspace" className="flex items-center gap-2.5">
              <div
                className="flex h-8 w-8 items-center justify-center rounded-lg font-mono text-sm font-bold text-slate-950"
                style={{ backgroundColor: studioConfig.branding.accentColor }}
              >
                {studioConfig.branding.logoText}
              </div>
              <div>
                <div className="text-sm font-semibold leading-tight text-white">
                  {studioConfig.branding.productName}
                </div>
                <div className="font-mono text-[10px] text-slate-400">Sig v2 BFF · Multi-Tenant</div>
              </div>
            </Link>

            {sessionInfo.authenticated && (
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
                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                        active
                          ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/40'
                          : 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5" />
                      {item.label}
                    </Link>
                  );
                })}
              </nav>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] ${
                healthOk
                  ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                  : 'border-rose-500/40 bg-rose-500/10 text-rose-300'
              }`}
            >
              health:{healthOk ? 'ok' : 'down'}
            </span>
            <span
              className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] ${
                readyOk
                  ? 'border-sky-500/40 bg-sky-500/10 text-sky-300'
                  : 'border-amber-500/40 bg-amber-500/10 text-amber-300'
              }`}
            >
              ready:{readyOk ? 'ready' : 'degraded'}
            </span>

            {sessionInfo.authenticated && sessionInfo.session && (
              <>
                <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 font-mono text-[11px] text-slate-200">
                  <span className="text-emerald-400">{sessionInfo.session.tenantId}</span>
                  <span className="text-slate-600">/</span>
                  <span>{sessionInfo.session.principalId}</span>
                  {(sessionInfo.platformRoles?.length ?? 0) > 0 && (
                    <span className="rounded bg-violet-500/20 px-1.5 py-0.5 text-[10px] text-violet-300">
                      {sessionInfo.platformRoles?.join(',')}
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => void loadSession()}
                  title="Refresh live session & permissions"
                  className="rounded-lg border border-slate-800 bg-slate-900 p-1.5 text-slate-300 hover:border-slate-600 hover:text-white"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => void handleLogout()}
                  title="Sign out"
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-300 hover:border-rose-500/50 hover:text-rose-200"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Sign out
                </button>
              </>
            )}
          </div>
        </div>

        {/* Honest Maturity Disclosure Bar (mirrors Veronica /health) */}
        <div className="border-t border-amber-500/20 bg-amber-500/8 px-4 py-1 text-[11px] text-amber-200/90">
          <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5">
              <ShieldAlert className="h-3.5 w-3.5 text-amber-400" />
              <strong>Honest Maturity Disclosure:</strong> formal_contract_gate_passed=
              <code className="font-mono">{String(maturity.formal_contract_gate_passed ?? false)}</code> ·
              production_approved=
              <code className="font-mono">{String(maturity.production_approved ?? false)}</code> · r36_49_formal_status=
              <code className="font-mono">{String(maturity.r36_49_formal_status ?? 'not_executed')}</code>
            </span>
            <span className="font-mono text-[10px] text-amber-300/80">
              Built-in zero-CDN diagnostic shell remains at Veronica /ui
            </span>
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
