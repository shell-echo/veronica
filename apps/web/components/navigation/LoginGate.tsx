'use client';

import React, { useState } from 'react';
import { ShieldCheck, KeyRound, ArrowRight, Lock, AlertCircle } from 'lucide-react';
import studioConfig from '@/studio.config';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';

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
    <div className="flex min-h-[calc(100vh-5.5rem)] items-center justify-center bg-muted/30 px-4 py-10">
      <div className="w-full max-w-3xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-xl bg-primary text-sm font-bold text-primary-foreground shadow-xs">
              {studioConfig.branding.logoText}
            </div>
            <div>
              <h1 className="text-xl font-semibold tracking-tight">{studioConfig.branding.productName}</h1>
              <p className="text-sm text-muted-foreground">{studioConfig.branding.tagline}</p>
            </div>
          </div>
          <Badge variant={healthOk ? 'success' : 'destructive'} className="gap-1.5 px-2.5 py-1 font-mono text-xs">
            <span className={`size-1.5 rounded-full ${healthOk ? 'bg-emerald-500' : 'bg-destructive'}`} />
            {healthOk ? 'Veronica Runtime Online' : 'Veronica Runtime Offline'}
          </Badge>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Sign in to your workspace</CardTitle>
            <CardDescription>
              Browser sessions use signed <code className="font-mono text-xs">HttpOnly</code> cookies. Upstream Veronica
              requests are signed server-side via <code className="font-mono text-xs">X-Veronica-Sig-Version: 2</code>.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-6">
            {error && (
              <Alert variant="destructive">
                <AlertCircle className="size-4" />
                <AlertTitle>Authentication failed</AlertTitle>
                <AlertDescription className="font-mono">{error}</AlertDescription>
              </Alert>
            )}

            {sessionInfo.authProvider.isDevelopmentMode ? (
              <>
                <div className="space-y-3">
                  <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                    <ShieldCheck className="size-4 text-foreground" />
                    Development Personas ({sessionInfo.authProvider.displayName})
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {sessionInfo.authProvider.personas.map((p) => (
                      <button
                        key={p.id}
                        type="button"
                        disabled={busyId !== null}
                        onClick={() => loginWithPersona(p.id)}
                        className="group flex flex-col justify-between rounded-lg border bg-card p-4 text-left shadow-2xs transition-all hover:border-foreground/30 hover:bg-accent/40 disabled:opacity-50 cursor-pointer"
                      >
                        <div>
                          <div className="flex items-start justify-between gap-2">
                            <span className="text-sm font-medium text-foreground">{p.label}</span>
                            <Badge variant="secondary" className="font-mono text-[10px]">
                              {p.badge}
                            </Badge>
                          </div>
                          <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">{p.description}</p>
                        </div>
                        <div className="mt-3 flex items-center justify-between border-t pt-2.5 font-mono text-[11px] text-muted-foreground">
                          <span>
                            {p.tenantId} / {p.principalId}
                          </span>
                          <span className="inline-flex items-center gap-1 font-sans text-xs font-medium text-foreground transition-transform group-hover:translate-x-0.5">
                            {busyId === p.id ? 'Signing in...' : 'Continue'}
                            <ArrowRight className="size-3.5" />
                          </span>
                        </div>
                      </button>
                    ))}
                  </div>
                </div>

                <Separator />

                <form onSubmit={loginCustom} className="space-y-3">
                  <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                    <KeyRound className="size-4 text-foreground" />
                    Custom Tenant &amp; Principal (Dev Mode)
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 sm:items-end">
                    <div className="space-y-1.5">
                      <Label htmlFor="dev-tenant">Tenant ID</Label>
                      <Input
                        id="dev-tenant"
                        value={tenantId}
                        onChange={(e) => setTenantId(e.target.value)}
                        placeholder="acme"
                        className="font-mono text-xs"
                        required
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="dev-principal">Principal ID</Label>
                      <Input
                        id="dev-principal"
                        value={principalId}
                        onChange={(e) => setPrincipalId(e.target.value)}
                        placeholder="alice"
                        className="font-mono text-xs"
                        required
                      />
                    </div>
                    <Button type="submit" disabled={busyId !== null} className="w-full">
                      Sign In
                    </Button>
                  </div>
                </form>
              </>
            ) : (
              <div className="flex flex-col items-center rounded-lg border bg-muted/30 px-6 py-8 text-center">
                <div className="mb-3 flex size-10 items-center justify-center rounded-full border bg-background">
                  <Lock className="size-4 text-foreground" />
                </div>
                <p className="text-sm font-medium">{sessionInfo.authProvider.displayName}</p>
                <p className="mt-1 max-w-md text-xs text-muted-foreground">
                  Authenticates via OIDC Authorization Code + PKCE (S256) with pure-Node JWKS ID token verification.
                </p>
                <Button asChild className="mt-5">
                  <a href="/api/auth/oidc/start">
                    Sign in with Enterprise SSO
                    <ArrowRight className="size-4" />
                  </a>
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
