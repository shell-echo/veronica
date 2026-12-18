'use client';

import React, { useState } from 'react';
import { ShieldCheck, KeyRound, AlertTriangle, ArrowRight } from 'lucide-react';
import studioConfig from '@/studio.config';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';

interface LoginGateProps {
  sessionInfo: SessionInfoResponse;
  onAuthenticated: () => Promise<void>;
}

export function LoginGate({ sessionInfo, onAuthenticated }: LoginGateProps) {
  const [busyId, setBusyId] = useState<string | null>(null);
  const [tenantId, setTenantId] = useState('acme');
  const [principalId, setPrincipalId] = useState('alice');
  const [error, setError] = useState<string | null>(null);

  const loginWithPersona = async (personaId: string) => {
    setBusyId(personaId);
    setError(null);
    const res = await apiJson('/api/auth/login', {
      method: 'POST',
      body: { personaId },
    });
    setBusyId(null);
    if (!res.ok) {
      setError(res.error ?? 'Sign-in failed');
      return;
    }
    await onAuthenticated();
  };

  const loginCustom = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusyId('custom');
    setError(null);
    const res = await apiJson('/api/auth/login', {
      method: 'POST',
      body: { tenantId, principalId },
    });
    setBusyId(null);
    if (!res.ok) {
      setError(res.error ?? 'Sign-in failed');
      return;
    }
    await onAuthenticated();
  };

  const healthOk = Boolean(sessionInfo.health && sessionInfo.health.status === 'ok');

  return (
    <div className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-4xl flex-col justify-center px-6 py-12">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-8 shadow-2xl">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-6">
          <div className="flex items-center gap-3">
            <div
              className="flex h-11 w-11 items-center justify-center rounded-xl font-mono text-lg font-bold text-slate-950"
              style={{ backgroundColor: studioConfig.branding.accentColor }}
            >
              {studioConfig.branding.logoText}
            </div>
            <div>
              <h1 className="text-xl font-semibold text-white">{studioConfig.branding.productName}</h1>
              <p className="text-xs text-slate-400">{studioConfig.branding.tagline}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-xs ${
                healthOk
                  ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                  : 'border-rose-500/40 bg-rose-500/10 text-rose-300'
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${healthOk ? 'bg-emerald-400' : 'bg-rose-400'}`} />
              {healthOk ? 'Veronica Runtime Online' : 'Veronica Runtime Offline'}
            </span>
          </div>
        </div>

        <div className="mt-5 flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <div>
            <span className="font-semibold">BFF Security Architecture:</span> Browser authenticates via signed{' '}
            <code className="rounded bg-slate-900 px-1 py-0.5 font-mono">HttpOnly</code> session cookie. All
            upstream Veronica calls are signed server-side with{' '}
            <code className="rounded bg-slate-900 px-1 py-0.5 font-mono">X-Veronica-Sig-Version: 2</code>; signing
            keys never touch the browser.
          </div>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 font-mono text-xs text-rose-200">
            {error}
          </div>
        )}

        {sessionInfo.authProvider.isDevelopmentMode ? (
          <div className="mt-6 space-y-6">
            <div>
              <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                <ShieldCheck className="h-4 w-4 text-emerald-400" />
                Quick-Start Development Personas ({sessionInfo.authProvider.displayName})
              </div>
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {sessionInfo.authProvider.personas.map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    disabled={busyId !== null}
                    onClick={() => loginWithPersona(p.id)}
                    className="group flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-left transition hover:border-emerald-500/60 hover:bg-slate-900 disabled:opacity-50"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-white">{p.label}</span>
                        <span className="rounded-full border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-mono text-[10px] text-emerald-300">
                          {p.badge}
                        </span>
                      </div>
                      <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{p.description}</p>
                    </div>
                    <div className="mt-3 flex items-center justify-between border-t border-slate-800/80 pt-2.5 font-mono text-[11px] text-slate-500">
                      <span>
                        tenant={p.tenantId} · principal={p.principalId}
                      </span>
                      <span className="inline-flex items-center gap-1 text-emerald-400 group-hover:translate-x-0.5 transition">
                        {busyId === p.id ? 'Signing in...' : 'Enter'}
                        <ArrowRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            <form
              onSubmit={loginCustom}
              className="rounded-xl border border-slate-800 bg-slate-950/50 p-4"
            >
              <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                <KeyRound className="h-4 w-4 text-sky-400" />
                Custom Dev Tenant / Principal Sign-In
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <input
                  value={tenantId}
                  onChange={(e) => setTenantId(e.target.value)}
                  placeholder="Tenant ID (e.g. acme)"
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white focus:border-emerald-500 focus:outline-none"
                  required
                />
                <input
                  value={principalId}
                  onChange={(e) => setPrincipalId(e.target.value)}
                  placeholder="Principal ID (e.g. alice)"
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white focus:border-emerald-500 focus:outline-none"
                  required
                />
                <button
                  type="submit"
                  disabled={busyId !== null}
                  className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
                >
                  Sign In (Dev Mode)
                </button>
              </div>
            </form>
          </div>
        ) : (
          <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950/70 p-6 text-center">
            <p className="text-sm font-medium text-slate-200">
              Enterprise SSO ({sessionInfo.authProvider.displayName}) is active.
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Authenticates via OIDC Authorization Code + PKCE (S256) with server-side JWKS ID token verification.
            </p>
            <a
              href="/api/auth/oidc/start"
              className="mt-4 inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-xs font-semibold text-white transition hover:bg-emerald-500"
            >
              Sign in with Enterprise SSO
              <ArrowRight className="h-3.5 w-3.5" />
            </a>
          </div>
        )}
      </div>
    </div>
  );
}
