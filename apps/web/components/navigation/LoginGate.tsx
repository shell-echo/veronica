'use client';

import React, { useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  KeyRound,
  Languages,
  Lock,
  Monitor,
  Moon,
  ShieldCheck,
  Sun,
} from 'lucide-react';
import studioConfig from '@/studio.config';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { useTheme } from '@/lib/theme/ThemeProvider';
import type { MessageKey } from '@/lib/i18n';
import { cn } from '@/lib/utils';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

interface LoginGateProps {
  sessionInfo: SessionInfoResponse;
  onAuthenticated: () => Promise<void>;
}

const KNOWN_PERSONA_IDS = new Set(['platform-admin', 'tenant-admin', 'agent-operator', 'auditor']);

/**
 * Authentication entry aligned with shadcn/ui login-04 split-card geometry and
 * sidebar-08 surface tokens (bg-sidebar outer canvas + elevated bg-background card).
 */
export function LoginGate({ sessionInfo, onAuthenticated }: LoginGateProps) {
  const { t, locale, toggleLocale } = useI18n();
  const { theme, cycleTheme } = useTheme();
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
      setError(res.error ?? t('login.authFailed'));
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
      setError(res.error ?? t('login.authFailed'));
      return;
    }
    await onAuthenticated();
  };

  const healthOk = Boolean(sessionInfo.health && sessionInfo.health.status === 'ok');
  const ThemeIcon = theme === 'system' ? Monitor : theme === 'dark' ? Moon : Sun;
  const themeLabel =
    theme === 'system' ? t('shell.theme.system') : theme === 'dark' ? t('shell.theme.dark') : t('shell.theme.light');
  const isZh = locale === 'zh-CN';

  return (
    <div className="relative flex min-h-dvh flex-col items-center justify-center bg-sidebar p-6 md:p-10">
      {/* Subtle top-right locale, theme & runtime status strip */}
      <div className="absolute top-4 right-4 flex items-center gap-1.5 sm:top-5 sm:right-6">
        <span className="inline-flex h-7 items-center gap-1.5 rounded-full border border-sidebar-border bg-background/70 px-2.5 text-[11px] text-muted-foreground">
          <span className={cn('size-1.5 rounded-full', healthOk ? 'bg-emerald-500' : 'bg-destructive')} />
          <span>{healthOk ? t('login.runtimeOnline') : t('login.runtimeOffline')}</span>
        </span>
        <Button
          type="button"
          variant="ghost"
          size="xs"
          className="h-7 gap-1 px-2 text-xs text-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-foreground"
          onClick={toggleLocale}
          title={t('shell.switchLanguage')}
        >
          <Languages className="size-3.5" />
          <span className="hidden sm:inline">{isZh ? '中文' : 'EN'}</span>
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="icon-sm"
          className="size-7 text-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-foreground"
          onClick={cycleTheme}
          title={t('shell.theme.toggle', { mode: themeLabel })}
          aria-label={t('shell.theme.toggle', { mode: themeLabel })}
        >
          <ThemeIcon className="size-3.5" />
        </Button>
      </div>

      {/* Main login-04 Split Card Container */}
      <div className="w-full max-w-sm space-y-5 md:max-w-4xl">
        <div className="overflow-hidden rounded-2xl border border-border/80 bg-background shadow-sm">
          <div className="grid md:grid-cols-[1.25fr_0.95fr]">
            {/* Left Column: Authentication Form & Quick Dev Personas */}
            <div className="flex flex-col justify-center p-6 sm:p-8">
              <div className="mb-6 space-y-1.5">
                <div className="flex items-center gap-2 md:hidden">
                  {studioConfig.branding.logoImageUrl ? (
                    /* eslint-disable-next-line @next/next/no-img-element */
                    <img
                      src={studioConfig.branding.logoImageUrl}
                      alt={studioConfig.branding.productName}
                      className="size-7 shrink-0 rounded-lg object-contain"
                    />
                  ) : (
                    <div className="flex size-7 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground">
                      {studioConfig.branding.logoText}
                    </div>
                  )}
                  <span className="text-sm font-semibold tracking-tight">{studioConfig.branding.productName}</span>
                </div>
                <h1 className="text-lg font-semibold leading-snug tracking-tight text-foreground">
                  {t('login.title')}
                </h1>
                <p className="text-[13px] leading-relaxed text-muted-foreground">
                  {sessionInfo.authProvider.isDevelopmentMode
                    ? isZh
                      ? '选择体验角色一键进入，或输入自定义租户与主体标识登录。'
                      : 'Choose a quick persona or sign in with a custom tenant and principal.'
                    : t('login.oidcDescription')}
                </p>
              </div>

              {error && (
                <Alert variant="destructive" className="mb-5">
                  <AlertCircle className="size-4" />
                  <AlertTitle>{t('login.authFailed')}</AlertTitle>
                  <AlertDescription className="font-mono text-xs">{error}</AlertDescription>
                </Alert>
              )}

              {sessionInfo.authProvider.isDevelopmentMode ? (
                <div className="space-y-5">
                  {/* Dev Personas Quick Access */}
                  <div className="space-y-2">
                    <div className="flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
                      <ShieldCheck className="size-3.5 text-foreground/80" />
                      <span>{t('login.devPersonasHeading', { provider: sessionInfo.authProvider.displayName })}</span>
                    </div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      {sessionInfo.authProvider.personas.map((p) => {
                        const known = KNOWN_PERSONA_IDS.has(p.id);
                        const label = known ? t(`login.persona.${p.id}.label` as MessageKey) : p.label;
                        const desc = known ? t(`login.persona.${p.id}.desc` as MessageKey) : p.description;
                        const badge = known ? t(`login.persona.${p.id}.badge` as MessageKey) : p.badge;
                        return (
                          <button
                            key={p.id}
                            type="button"
                            disabled={busyId !== null}
                            onClick={() => loginWithPersona(p.id)}
                            className="group flex cursor-pointer flex-col justify-between rounded-xl border border-border/80 bg-card/65 p-3 text-left transition-all hover:border-foreground/25 hover:bg-accent/55 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
                          >
                            <div>
                              <div className="flex items-start justify-between gap-2">
                                <span className="text-xs font-semibold text-foreground">{label}</span>
                                <Badge variant="secondary" className="shrink-0 font-mono text-[10px]">
                                  {badge}
                                </Badge>
                              </div>
                              <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-muted-foreground">
                                {desc}
                              </p>
                            </div>
                            <div className="mt-2.5 flex items-center justify-between border-t border-border/50 pt-2 font-mono text-[10px] text-muted-foreground">
                              <span className="truncate">
                                {p.tenantId} / {p.principalId}
                              </span>
                              <span className="inline-flex shrink-0 items-center gap-0.5 font-sans text-[11px] font-medium text-foreground transition-transform group-hover:translate-x-0.5">
                                {busyId === p.id ? t('login.signingIn') : t('login.continue')}
                                <ArrowRight className="size-3" />
                              </span>
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* Classic shadcn login-04 Divider */}
                  <div className="relative text-center text-xs after:absolute after:inset-0 after:top-1/2 after:z-0 after:flex after:items-center after:border-t after:border-border/80">
                    <span className="relative z-10 inline-flex items-center gap-1.5 bg-background px-2.5 text-[11px] text-muted-foreground">
                      <KeyRound className="size-3" />
                      {t('login.customHeading')}
                    </span>
                  </div>

                  {/* Custom Tenant / Principal Form */}
                  <form onSubmit={loginCustom} className="space-y-3">
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div className="space-y-1.5">
                        <Label htmlFor="dev-tenant" className="text-xs">
                          {t('login.tenantId')}
                        </Label>
                        <Input
                          id="dev-tenant"
                          value={tenantId}
                          onChange={(e) => setTenantId(e.target.value)}
                          placeholder="acme"
                          className="h-9 bg-card/50 font-mono text-xs"
                          required
                        />
                      </div>
                      <div className="space-y-1.5">
                        <Label htmlFor="dev-principal" className="text-xs">
                          {t('login.principalId')}
                        </Label>
                        <Input
                          id="dev-principal"
                          value={principalId}
                          onChange={(e) => setPrincipalId(e.target.value)}
                          placeholder="alice"
                          className="h-9 bg-card/50 font-mono text-xs"
                          required
                        />
                      </div>
                    </div>
                    <Button type="submit" disabled={busyId !== null} className="h-9 w-full">
                      {busyId === 'custom' ? t('login.signingIn') : t('login.signIn')}
                    </Button>
                  </form>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex flex-col items-center rounded-xl border border-border/80 bg-card/60 px-6 py-8 text-center">
                    <div className="mb-3 flex size-10 items-center justify-center rounded-xl border border-border bg-background">
                      <Lock className="size-4 text-foreground" />
                    </div>
                    <p className="text-sm font-medium text-foreground">{sessionInfo.authProvider.displayName}</p>
                    <p className="mt-1 max-w-xs text-xs leading-relaxed text-muted-foreground">
                      {t('login.oidcDescription')}
                    </p>
                    <Button asChild className="mt-5 w-full">
                      <a href="/api/auth/oidc/start">
                        {t('login.oidcButton')}
                        <ArrowRight className="size-4" />
                      </a>
                    </Button>
                  </div>
                </div>
              )}
            </div>

            {/* Right Column: Monochrome Enterprise Visual Panel (login-04 aesthetic) */}
            <div className="relative hidden flex-col justify-between border-l border-border/70 bg-card/70 p-8 md:flex">
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 opacity-[0.045] dark:opacity-[0.06]"
                style={{
                  backgroundImage:
                    'radial-gradient(circle at 1px 1px, currentColor 1px, transparent 0)',
                  backgroundSize: '20px 20px',
                }}
              />

              <div className="relative flex items-center gap-2.5">
                {studioConfig.branding.logoImageUrl ? (
                  /* eslint-disable-next-line @next/next/no-img-element */
                  <img
                    src={studioConfig.branding.logoImageUrl}
                    alt={studioConfig.branding.productName}
                    className="size-9 shrink-0 rounded-xl object-contain"
                  />
                ) : (
                  <div className="flex size-9 items-center justify-center rounded-xl bg-primary text-xs font-bold text-primary-foreground">
                    {studioConfig.branding.logoText}
                  </div>
                )}
                <div className="min-w-0">
                  <div className="truncate text-sm font-semibold tracking-tight text-foreground">
                    {studioConfig.branding.productName}
                  </div>
                  <div className="truncate text-[11px] text-muted-foreground">
                    {isZh ? '多租户智能体平台' : 'Enterprise Agent Platform'}
                  </div>
                </div>
              </div>

              <div className="relative my-8 space-y-5">
                <p className="text-sm font-medium leading-relaxed text-foreground/90">
                  {studioConfig.branding.tagline}
                </p>
                <ul className="space-y-2.5 text-xs text-muted-foreground">
                  <li className="flex items-start gap-2.5">
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-foreground/50" />
                    <span className="leading-relaxed">
                      {isZh
                        ? '严格租户隔离与分层能力授权，沙箱、技能与扩展均按需治理装配'
                        : 'Strict multi-tenant isolation with layered capability entitlements across sandboxes, skills, and extensions'}
                    </span>
                  </li>
                  <li className="flex items-start gap-2.5">
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-foreground/50" />
                    <span className="leading-relaxed">
                      {isZh
                        ? '服务端全链路 Sig v2 签名鉴权、高危动作人工审批与防篡改审计'
                        : 'Server-side Sig v2 request signing, HITL approval gates, and tamper-evident audit trails'}
                    </span>
                  </li>
                  <li className="flex items-start gap-2.5">
                    <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-foreground/50" />
                    <span className="leading-relaxed">
                      {isZh
                        ? '统一工作区与平台控制平面，支持分支会话、实时观察与跨会话产物库'
                        : 'Unified workspace and control plane with branching conversations, live observation, and cross-session library'}
                    </span>
                  </li>
                </ul>
              </div>

              <div className="relative flex items-center justify-between border-t border-border/60 pt-4 font-mono text-[11px] text-muted-foreground">
                <span>{sessionInfo.authProvider.isDevelopmentMode ? 'LOCAL DEV MODE' : 'ENTERPRISE SSO'}</span>
                <span>Sig v2 · Fail-Closed</span>
              </div>
            </div>
          </div>
        </div>

        {/* Footer Security Note (shadcn login-03/04 bottom caption) */}
        <p className="px-4 text-center text-[11px] leading-relaxed text-muted-foreground">
          {t('login.subtitlePrefix')} <code className="font-mono text-[11px] text-foreground/80">HttpOnly</code>{' '}
          {t('login.subtitleMid')}{' '}
          <code className="font-mono text-[11px] text-foreground/80">X-Veronica-Sig-Version: 2</code>.
        </p>
      </div>
    </div>
  );
}
