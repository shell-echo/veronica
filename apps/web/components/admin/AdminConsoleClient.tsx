'use client';

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Building2,
  Shield,
  Flame,
  FileSearch,
  Key,
  Boxes,
  Download,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  Cpu,
  Activity,
} from 'lucide-react';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { cn } from '@/lib/utils';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Textarea } from '@/components/ui/textarea';

interface TenantRecord {
  tenant_id: string;
  display_name: string;
  state: 'active' | 'suspended' | 'archived';
  version: number;
  metadata: { region?: string; plan?: string; labels?: Record<string, string> };
  quota: Record<string, number>;
  updated_at: string;
}

interface ReservationItem {
  turn_id: string;
  grant_id: string;
  execution_id: string;
  owner_epoch: number;
  reserved_tokens: number;
  state: string;
  reason?: string;
}

interface AuditEvent {
  seq: number;
  event_id: string;
  tenant_id: string | null;
  actor_principal_id: string;
  action: string;
  event_digest: string;
  created_at: string;
  payload: Record<string, unknown>;
}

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

interface ModelProviderRecord {
  provider_id: string;
  display_name: string;
  provider_kind: 'openai_compat' | 'stub';
  base_url: string;
  api_key_env_var: string;
  api_key_configured: boolean;
  models: string[];
  tenant_scope: string | null;
  enabled: boolean;
  timeout_seconds: number;
  version: number;
}

type AdminTab =
  | 'platform-tenants'
  | 'platform-providers'
  | 'platform-rbac'
  | 'platform-budget'
  | 'platform-audit'
  | 'tenant-grants'
  | 'tenant-modules'
  | 'tenant-audit';

export function AdminConsoleClient({
  sessionInfo,
  refreshSession,
}: {
  sessionInfo: SessionInfoResponse;
  refreshSession: () => Promise<void>;
}) {
  const csrf = sessionInfo.csrfToken ?? '';
  const pPerms = useMemo(() => new Set(sessionInfo.platformPermissions ?? []), [sessionInfo.platformPermissions]);
  const tPerms = useMemo(() => new Set(sessionInfo.tenantPermissions ?? []), [sessionInfo.tenantPermissions]);
  const hasAnyPlatform = pPerms.size > 0;

  const [tab, setTab] = useState<AdminTab>(hasAnyPlatform ? 'platform-tenants' : 'tenant-grants');
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Platform Tenants state
  const [tenants, setTenants] = useState<TenantRecord[]>([]);
  const [newTenantId, setNewTenantId] = useState('');
  const [newTenantName, setNewTenantName] = useState('');
  const [newTenantPlan, setNewTenantPlan] = useState('enterprise');
  const [lifecycleReason, setLifecycleReason] = useState('operator-action');

  // Dynamic RBAC state
  const [rbacScope, setRbacScope] = useState<'platform' | 'tenant'>('tenant');
  const [rbacTenantId, setRbacTenantId] = useState(sessionInfo.session?.tenantId ?? 'acme');
  const [rbacVersion, setRbacVersion] = useState(0);
  const [rbacJson, setRbacJson] = useState('{}');
  const [rbacReason, setRbacReason] = useState('policy-update');

  // Budget Recovery state
  const [budgetTenantId, setBudgetTenantId] = useState(sessionInfo.session?.tenantId ?? 'acme');
  const [reservations, setReservations] = useState<ReservationItem[]>([]);
  const [freezeGrantId, setFreezeGrantId] = useState('');
  const [freezeFlag, setFreezeFlag] = useState(false);

  // Platform Audit & Health
  const [platformAudit, setPlatformAudit] = useState<AuditEvent[]>([]);
  const [platformHealth, setPlatformHealth] = useState<Record<string, unknown> | null>(null);

  // Platform Model Providers state
  const [providers, setProviders] = useState<ModelProviderRecord[]>([]);
  const [provId, setProvId] = useState('');
  const [provName, setProvName] = useState('');
  const [provKind, setProvKind] = useState<'openai_compat' | 'stub'>('openai_compat');
  const [provUrl, setProvUrl] = useState('https://api.openai.com/v1');
  const [provKeyEnv, setProvKeyEnv] = useState('OPENAI_API_KEY');
  const [provModels, setProvModels] = useState('gpt-4o-mini,gpt-4o*');
  const [provScope, setProvScope] = useState('');
  const [probeResults, setProbeResults] = useState<
    Record<string, { reachable: boolean; status_code: number | null; latency_ms: number; error: string | null }>
  >({});

  // Tenant Grants & Modules
  const [grants, setGrants] = useState<GrantRecord[]>([]);
  const [modules, setModules] = useState<ModuleRecord[]>([]);
  const [grantFormId, setGrantFormId] = useState('grant-studio-1');
  const [grantFormModels, setGrantFormModels] = useState('gpt-4o-mini,deepseek-chat');
  const [grantFormBudget, setGrantFormBudget] = useState(4000);
  const [grantFormPrincipal, setGrantFormPrincipal] = useState('');
  const [snapshotPreview, setSnapshotPreview] = useState<string>('');

  const clearFlash = () => {
    setError(null);
    setNotice(null);
  };

  const loadTenants = useCallback(async () => {
    const res = await apiJson<{ items?: TenantRecord[] }>('/api/platform/tenants');
    if (res.ok) setTenants(res.data.items ?? []);
    else setError(`Load tenants failed (${res.status}): ${res.error}`);
  }, []);

  const loadRbacPolicy = useCallback(async () => {
    const url =
      rbacScope === 'platform'
        ? '/api/platform/rbac/policy'
        : `/api/platform/tenants/${encodeURIComponent(rbacTenantId)}/rbac/policy`;
    const res = await apiJson<{ version?: number; bindings?: Record<string, string[]> }>(url);
    if (res.ok) {
      setRbacVersion(res.data.version ?? 0);
      setRbacJson(JSON.stringify(res.data.bindings ?? {}, null, 2));
    } else {
      setError(`Load RBAC policy failed (${res.status}): ${res.error}`);
    }
  }, [rbacScope, rbacTenantId]);

  const loadBudgetReservations = useCallback(async () => {
    const res = await apiJson<{ items?: ReservationItem[] }>(
      `/api/platform/tenants/${encodeURIComponent(budgetTenantId)}/budget/reservations`,
    );
    if (res.ok) setReservations(res.data.items ?? []);
    else setError(`Load reservations failed (${res.status}): ${res.error}`);
  }, [budgetTenantId]);

  const loadPlatformAuditAndHealth = useCallback(async () => {
    const [aRes, hRes] = await Promise.all([
      apiJson<{ items?: AuditEvent[] }>('/api/platform/audit?limit=100'),
      apiJson<Record<string, unknown>>('/api/platform/health'),
    ]);
    if (aRes.ok) setPlatformAudit(aRes.data.items ?? []);
    if (hRes.ok) setPlatformHealth(hRes.data);
  }, []);

  const loadProviders = useCallback(async () => {
    const res = await apiJson<{ items?: ModelProviderRecord[] }>('/api/platform/providers');
    if (res.ok) setProviders(res.data.items ?? []);
    else setError(`Load model providers failed (${res.status}): ${res.error}`);
  }, []);

  const loadTenantGrants = useCallback(async () => {
    const res = await apiJson<{ grants?: GrantRecord[] }>('/api/tenant/agent/grants');
    if (res.ok) setGrants(res.data.grants ?? []);
    else setError(`Load grants failed (${res.status}): ${res.error}`);
  }, []);

  const loadTenantModules = useCallback(async () => {
    const res = await apiJson<{ modules?: ModuleRecord[] }>('/api/tenant/modules');
    if (res.ok) setModules(res.data.modules ?? []);
    else setError(`Load modules failed (${res.status}): ${res.error}`);
  }, []);

  useEffect(() => {
    clearFlash();
    if (tab === 'platform-tenants' && pPerms.has('platform:tenant:read')) void loadTenants();
    if (tab === 'platform-providers' && pPerms.has('platform:provider:read')) void loadProviders();
    if (tab === 'platform-rbac' && pPerms.has('platform:rbac:read')) void loadRbacPolicy();
    if (tab === 'platform-budget' && pPerms.has('platform:budget:read')) void loadBudgetReservations();
    if (tab === 'platform-audit' && pPerms.has('platform:audit:read')) void loadPlatformAuditAndHealth();
    if (tab === 'tenant-grants') void loadTenantGrants();
    if (tab === 'tenant-modules') void loadTenantModules();
  }, [
    tab,
    pPerms,
    loadTenants,
    loadProviders,
    loadRbacPolicy,
    loadBudgetReservations,
    loadPlatformAuditAndHealth,
    loadTenantGrants,
    loadTenantModules,
  ]);

  const createProvider = async (e: React.FormEvent) => {
    e.preventDefault();
    clearFlash();
    const models = provModels
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const res = await apiJson('/api/platform/providers', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        provider_id: provId.trim(),
        display_name: provName.trim(),
        provider_kind: provKind,
        base_url: provKind === 'stub' ? '' : provUrl.trim(),
        api_key_env_var: provKind === 'stub' ? '' : provKeyEnv.trim(),
        models,
        tenant_scope: provScope.trim() || null,
        enabled: true,
      },
    });
    if (!res.ok) {
      setError(`Register provider failed (${res.status}): ${res.error}`);
      return;
    }
    setProvId('');
    setProvName('');
    setNotice('Model provider registered in control plane.');
    await loadProviders();
  };

  const toggleProviderEnabled = async (p: ModelProviderRecord) => {
    clearFlash();
    const res = await apiJson(`/api/platform/providers/${encodeURIComponent(p.provider_id)}`, {
      method: 'PATCH',
      csrfToken: csrf,
      body: {
        expected_version: p.version,
        enabled: !p.enabled,
        reason: p.enabled ? 'studio-disable-provider' : 'studio-enable-provider',
      },
    });
    if (!res.ok) {
      setError(`Update provider failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Provider ${p.provider_id} enabled=${String(!p.enabled)}.`);
    await loadProviders();
  };

  const deleteProvider = async (p: ModelProviderRecord) => {
    clearFlash();
    const res = await apiJson(`/api/platform/providers/${encodeURIComponent(p.provider_id)}`, {
      method: 'DELETE',
      csrfToken: csrf,
      body: { expected_version: p.version, reason: 'studio-remove-provider' },
    });
    if (!res.ok) {
      setError(`Delete provider failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Deleted provider ${p.provider_id}.`);
    await loadProviders();
  };

  const probeProvider = async (providerId: string) => {
    clearFlash();
    const res = await apiJson<{
      probe?: { reachable: boolean; status_code: number | null; latency_ms: number; error: string | null };
    }>(`/api/platform/providers/${encodeURIComponent(providerId)}/health`, {
      method: 'POST',
      csrfToken: csrf,
      body: {},
    });
    if (!res.ok) {
      setError(`Probe failed (${res.status}): ${res.error}`);
      return;
    }
    if (res.data.probe) {
      setProbeResults((prev) => ({ ...prev, [providerId]: res.data.probe! }));
    }
  };

  const createTenant = async (e: React.FormEvent) => {
    e.preventDefault();
    clearFlash();
    const res = await apiJson('/api/platform/tenants', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        tenant_id: newTenantId.trim(),
        display_name: newTenantName.trim(),
        metadata: { plan: newTenantPlan, region: 'local', labels: {} },
      },
    });
    if (!res.ok) {
      setError(`Create tenant failed (${res.status}): ${res.error}`);
      return;
    }
    setNewTenantId('');
    setNewTenantName('');
    setNotice('Tenant registered in control plane.');
    await loadTenants();
  };

  const transitionTenant = async (t: TenantRecord, action: 'suspend' | 'resume' | 'archive') => {
    clearFlash();
    const res = await apiJson(`/api/platform/tenants/${encodeURIComponent(t.tenant_id)}/${action}`, {
      method: 'POST',
      csrfToken: csrf,
      body: { expected_version: t.version, reason: lifecycleReason.trim() || action },
    });
    if (!res.ok) {
      setError(`Transition failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Tenant ${t.tenant_id} transitioned via ${action}.`);
    await loadTenants();
    await refreshSession();
  };

  const saveRbacPolicy = async (e: React.FormEvent) => {
    e.preventDefault();
    clearFlash();
    let bindings: Record<string, string[]>;
    try {
      bindings = JSON.parse(rbacJson) as Record<string, string[]>;
    } catch {
      setError('Invalid RBAC bindings JSON');
      return;
    }
    const url =
      rbacScope === 'platform'
        ? '/api/platform/rbac/policy'
        : `/api/platform/tenants/${encodeURIComponent(rbacTenantId)}/rbac/policy`;
    const res = await apiJson<{ version?: number }>(url, {
      method: 'PUT',
      csrfToken: csrf,
      body: {
        expected_version: rbacVersion,
        bindings,
        reason: rbacReason.trim() || 'studio-policy-update',
      },
    });
    if (!res.ok) {
      setError(`Save RBAC policy failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`RBAC policy saved (version ${res.data.version ?? rbacVersion + 1}).`);
    await loadRbacPolicy();
    await refreshSession();
  };

  const toggleGrantFreeze = async (e: React.FormEvent) => {
    e.preventDefault();
    clearFlash();
    const res = await apiJson(
      `/api/platform/tenants/${encodeURIComponent(budgetTenantId)}/budget/grants/${encodeURIComponent(freezeGrantId.trim())}/freeze`,
      {
        method: 'POST',
        csrfToken: csrf,
        body: { frozen: freezeFlag, reason: 'studio-budget-recovery' },
      },
    );
    if (!res.ok) {
      setError(`Freeze toggle failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Grant ${freezeGrantId} budget_frozen=${String(freezeFlag)}.`);
    await loadBudgetReservations();
  };

  const issueGrant = async (e: React.FormEvent) => {
    e.preventDefault();
    clearFlash();
    const models = grantFormModels
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const res = await apiJson('/api/tenant/agent/grants', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        grant_id: grantFormId.trim(),
        allowed_models: models,
        budget_token_limit: Number(grantFormBudget),
        max_tokens_per_call: 512,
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
    clearFlash();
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
    clearFlash();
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
    clearFlash();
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

  const navBtn = (id: AdminTab, label: string, Icon: React.ComponentType<{ className?: string }>, allowed = true) => (
    <button
      key={id}
      type="button"
      disabled={!allowed}
      onClick={() => setTab(id)}
      className={cn(
        'flex w-full items-center gap-2.5 rounded-md px-3 py-2 text-left text-xs font-medium transition-colors',
        tab === id
          ? 'bg-secondary text-foreground shadow-2xs'
          : allowed
            ? 'text-muted-foreground hover:bg-accent hover:text-accent-foreground cursor-pointer'
            : 'cursor-not-allowed text-muted-foreground/40',
      )}
    >
      <Icon className="size-4 shrink-0" />
      <span className="truncate">{label}</span>
    </button>
  );

  return (
    <div className="mx-auto grid min-h-[calc(100vh-5.75rem)] max-w-[1600px] grid-cols-1 lg:grid-cols-12">
      {/* Sidebar */}
      <aside className="space-y-6 border-b bg-sidebar p-4 lg:col-span-3 lg:border-r lg:border-b-0">
        <div className="space-y-1.5">
          <div className="px-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Platform Plane (Sig v2)
          </div>
          <div className="space-y-0.5">
            {navBtn('platform-tenants', 'Tenant Registry & Lifecycle', Building2, pPerms.has('platform:tenant:read'))}
            {navBtn('platform-providers', 'Model Providers & Routing', Cpu, pPerms.has('platform:provider:read'))}
            {navBtn('platform-rbac', 'Dynamic RBAC Policies', Shield, pPerms.has('platform:rbac:read'))}
            {navBtn('platform-budget', 'Budget Recovery & Freeze', Flame, pPerms.has('platform:budget:read'))}
            {navBtn('platform-audit', 'Platform Audit & Health', FileSearch, pPerms.has('platform:audit:read'))}
          </div>
          {!hasAnyPlatform && (
            <p className="px-3 pt-1 text-xs text-muted-foreground">
              Current principal has no platform roles (fail-closed).
            </p>
          )}
        </div>

        <Separator />

        <div className="space-y-1.5">
          <div className="px-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Tenant Plane ({sessionInfo.session?.tenantId})
          </div>
          <div className="space-y-0.5">
            {navBtn('tenant-grants', 'BP03 Agent Grants', Key, !sessionInfo.rbacEnabled || tPerms.has('agent:grant:read'))}
            {navBtn('tenant-modules', 'B08 Governed Modules', Boxes, !sessionInfo.rbacEnabled || tPerms.has('module:read'))}
            {navBtn(
              'tenant-audit',
              'Audit Snapshots & Export',
              Download,
              !sessionInfo.rbacEnabled || tPerms.has('agent:audit') || tPerms.has('module:audit'),
            )}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <section className="space-y-5 bg-background p-6 lg:col-span-9">
        {error && (
          <Alert variant="destructive">
            <AlertCircle className="size-4" />
            <AlertDescription className="font-mono">{error}</AlertDescription>
          </Alert>
        )}
        {notice && (
          <Alert variant="success">
            <CheckCircle2 className="size-4" />
            <AlertDescription className="font-mono">{notice}</AlertDescription>
          </Alert>
        )}

        {/* PLATFORM: TENANTS */}
        {tab === 'platform-tenants' && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold tracking-tight">Tenant Registry &amp; Lifecycle</h2>
                <p className="text-sm text-muted-foreground">
                  Register tenants, configure quotas, and enforce suspended (HTTP 423) or archived (HTTP 410) isolation.
                </p>
              </div>
              <Button type="button" variant="outline" size="sm" onClick={() => void loadTenants()}>
                <RefreshCw className="size-3.5" /> Refresh
              </Button>
            </div>

            {pPerms.has('platform:tenant:write') && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">Register Tenant</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={createTenant} className="grid grid-cols-1 gap-3 sm:grid-cols-4">
                    <Input
                      value={newTenantId}
                      onChange={(e) => setNewTenantId(e.target.value)}
                      placeholder="tenant_id (e.g. globex)"
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      value={newTenantName}
                      onChange={(e) => setNewTenantName(e.target.value)}
                      placeholder="Display Name"
                      required
                    />
                    <Input
                      value={newTenantPlan}
                      onChange={(e) => setNewTenantPlan(e.target.value)}
                      placeholder="Plan (e.g. enterprise)"
                      className="font-mono text-xs"
                    />
                    <Button type="submit">Create Tenant</Button>
                  </form>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <CardTitle className="text-sm">Registered Tenants ({tenants.length})</CardTitle>
                    <CardDescription>All transitions require CAS version matching and audit reason.</CardDescription>
                  </div>
                  <div className="flex items-center gap-2">
                    <Label htmlFor="lifecycle-reason" className="text-xs text-muted-foreground">
                      Audit reason
                    </Label>
                    <Input
                      id="lifecycle-reason"
                      value={lifecycleReason}
                      onChange={(e) => setLifecycleReason(e.target.value)}
                      className="h-8 w-56 font-mono text-xs"
                    />
                  </div>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Tenant</TableHead>
                      <TableHead>State</TableHead>
                      <TableHead>Plan / Quota</TableHead>
                      <TableHead className="text-right">Lifecycle Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {tenants.map((t) => (
                      <TableRow key={t.tenant_id}>
                        <TableCell>
                          <div className="font-mono text-xs font-semibold">{t.tenant_id}</div>
                          <div className="text-xs text-muted-foreground">{t.display_name}</div>
                        </TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              t.state === 'active' ? 'success' : t.state === 'suspended' ? 'warning' : 'destructive'
                            }
                            className="font-mono text-[11px]"
                          >
                            {t.state} · v{t.version}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-mono text-xs text-muted-foreground">
                          plan={t.metadata?.plan ?? '--'} · streams={t.quota?.max_active_streams ?? '--'}
                        </TableCell>
                        <TableCell className="text-right">
                          <div className="inline-flex gap-1.5">
                            {t.state === 'active' && pPerms.has('platform:tenant:suspend') && (
                              <Button
                                type="button"
                                variant="outline"
                                size="xs"
                                onClick={() => void transitionTenant(t, 'suspend')}
                              >
                                Suspend (423)
                              </Button>
                            )}
                            {t.state === 'suspended' && pPerms.has('platform:tenant:write') && (
                              <Button
                                type="button"
                                variant="secondary"
                                size="xs"
                                onClick={() => void transitionTenant(t, 'resume')}
                              >
                                Resume
                              </Button>
                            )}
                            {t.state !== 'archived' && pPerms.has('platform:tenant:archive') && (
                              <Button
                                type="button"
                                variant="destructive"
                                size="xs"
                                onClick={() => void transitionTenant(t, 'archive')}
                              >
                                Archive (410)
                              </Button>
                            )}
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                    {tenants.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                          No tenants registered yet.
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        )}

        {/* PLATFORM: MODEL PROVIDERS */}
        {tab === 'platform-providers' && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold tracking-tight">Model Providers &amp; Multi-Tenant Routing</h2>
                <p className="text-sm text-muted-foreground">
                  Route models dynamically to OpenAI, DeepSeek, vLLM, Ollama, or stub backends. API keys are referenced
                  by server env var name only — never stored in the database.
                </p>
              </div>
              <Button type="button" variant="outline" size="sm" onClick={() => void loadProviders()}>
                <RefreshCw className="size-3.5" /> Refresh
              </Button>
            </div>

            {pPerms.has('platform:provider:write') && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">Register Model Provider</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={createProvider} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <Input
                      value={provId}
                      onChange={(e) => setProvId(e.target.value)}
                      placeholder="provider_id (e.g. deepseek-prod)"
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      value={provName}
                      onChange={(e) => setProvName(e.target.value)}
                      placeholder="Display Name (e.g. DeepSeek API)"
                      required
                    />
                    <NativeSelect
                      value={provKind}
                      onChange={(e) => setProvKind(e.target.value as 'openai_compat' | 'stub')}
                      className="font-mono text-xs"
                    >
                      <option value="openai_compat">openai_compat (HTTPS / loopback)</option>
                      <option value="stub">stub (deterministic local)</option>
                    </NativeSelect>
                    {provKind === 'openai_compat' && (
                      <>
                        <Input
                          value={provUrl}
                          onChange={(e) => setProvUrl(e.target.value)}
                          placeholder="Base URL (e.g. https://api.openai.com/v1)"
                          className="font-mono text-xs"
                          required
                        />
                        <Input
                          value={provKeyEnv}
                          onChange={(e) => setProvKeyEnv(e.target.value)}
                          placeholder="API Key Env Var (e.g. OPENAI_API_KEY)"
                          className="font-mono text-xs"
                        />
                      </>
                    )}
                    <Input
                      value={provModels}
                      onChange={(e) => setProvModels(e.target.value)}
                      placeholder="Models CSV (e.g. deepseek-*,gpt-4o-mini)"
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      value={provScope}
                      onChange={(e) => setProvScope(e.target.value)}
                      placeholder="Tenant scope (blank = global)"
                      className="font-mono text-xs"
                    />
                    <Button type="submit">Register Provider</Button>
                  </form>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Active Routing Registry ({providers.length})</CardTitle>
                <CardDescription>Tenant-scoped providers override global routes for matching model patterns.</CardDescription>
              </CardHeader>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Provider</TableHead>
                      <TableHead>Scope &amp; Models</TableHead>
                      <TableHead>Credentials &amp; Health</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {providers.map((p) => {
                      const pr = probeResults[p.provider_id];
                      return (
                        <TableRow key={p.provider_id}>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-xs font-semibold">{p.provider_id}</span>
                              <Badge variant={p.enabled ? 'success' : 'secondary'} className="font-mono text-[10px]">
                                {p.enabled ? 'enabled' : 'disabled'} · v{p.version}
                              </Badge>
                            </div>
                            <div className="mt-0.5 text-xs text-muted-foreground">{p.display_name}</div>
                            {p.base_url && (
                              <div className="mt-0.5 font-mono text-[11px] text-muted-foreground">{p.base_url}</div>
                            )}
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline" className="font-mono text-[10px]">
                              scope={p.tenant_scope ?? 'global'}
                            </Badge>
                            <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                              {p.models.join(', ')}
                            </div>
                          </TableCell>
                          <TableCell>
                            <div className="space-y-1">
                              <Badge
                                variant={
                                  !p.api_key_env_var ? 'secondary' : p.api_key_configured ? 'success' : 'destructive'
                                }
                                className="font-mono text-[10px]"
                              >
                                {p.api_key_env_var
                                  ? `${p.api_key_env_var}: ${p.api_key_configured ? 'set' : 'missing'}`
                                  : 'keyless local'}
                              </Badge>
                              {pr && (
                                <div
                                  className={cn(
                                    'font-mono text-[11px]',
                                    pr.reachable ? 'text-emerald-700 dark:text-emerald-400' : 'text-destructive',
                                  )}
                                >
                                  probe: reachable={String(pr.reachable)} status={String(pr.status_code ?? '--')} (
                                  {pr.latency_ms}ms)
                                  {pr.error ? ` · ${pr.error}` : ''}
                                </div>
                              )}
                            </div>
                          </TableCell>
                          <TableCell className="text-right">
                            <div className="inline-flex gap-1.5">
                              <Button
                                type="button"
                                variant="outline"
                                size="xs"
                                onClick={() => void probeProvider(p.provider_id)}
                              >
                                <Activity className="size-3" /> Probe
                              </Button>
                              {pPerms.has('platform:provider:write') && (
                                <>
                                  <Button
                                    type="button"
                                    variant="secondary"
                                    size="xs"
                                    onClick={() => void toggleProviderEnabled(p)}
                                  >
                                    {p.enabled ? 'Disable' : 'Enable'}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="destructive"
                                    size="xs"
                                    onClick={() => void deleteProvider(p)}
                                  >
                                    Delete
                                  </Button>
                                </>
                              )}
                            </div>
                          </TableCell>
                        </TableRow>
                      );
                    })}
                    {providers.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                          No custom model providers registered yet (using runtime default provider).
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        )}

        {/* PLATFORM: DYNAMIC RBAC */}
        {tab === 'platform-rbac' && (
          <div className="space-y-5">
            <div>
              <h2 className="text-lg font-semibold tracking-tight">Dynamic RBAC Policy Editor</h2>
              <p className="text-sm text-muted-foreground">
                Hot-applied role bindings backed by ControlPlaneStorePort with optimistic version CAS and anti-lockout
                guards.
              </p>
            </div>
            <Card>
              <CardContent className="space-y-4 pt-5">
                <div className="flex flex-wrap items-center gap-2">
                  <NativeSelect
                    value={rbacScope}
                    onChange={(e) => setRbacScope(e.target.value as 'platform' | 'tenant')}
                    className="w-56 font-mono text-xs"
                  >
                    <option value="tenant">Tenant RBAC Policy</option>
                    <option value="platform">Platform Admin RBAC Policy</option>
                  </NativeSelect>
                  {rbacScope === 'tenant' && (
                    <Input
                      value={rbacTenantId}
                      onChange={(e) => setRbacTenantId(e.target.value)}
                      className="w-44 font-mono text-xs"
                    />
                  )}
                  <Button type="button" variant="outline" size="sm" onClick={() => void loadRbacPolicy()}>
                    Load Policy (v{rbacVersion})
                  </Button>
                </div>
                <form onSubmit={saveRbacPolicy} className="space-y-3">
                  <Textarea
                    rows={10}
                    value={rbacJson}
                    onChange={(e) => setRbacJson(e.target.value)}
                    className="font-mono text-xs"
                  />
                  <div className="flex flex-wrap items-center gap-3">
                    <Input
                      value={rbacReason}
                      onChange={(e) => setRbacReason(e.target.value)}
                      placeholder="Audit reason (required)"
                      className="flex-1 font-mono text-xs"
                      required
                    />
                    {pPerms.has('platform:rbac:write') && (
                      <Button type="submit">Save Policy (expected_version={rbacVersion})</Button>
                    )}
                  </div>
                </form>
              </CardContent>
            </Card>
          </div>
        )}

        {/* PLATFORM: BUDGET RECOVERY */}
        {tab === 'platform-budget' && (
          <div className="space-y-5">
            <div>
              <h2 className="text-lg font-semibold tracking-tight">BP03R1 Budget Recovery &amp; Freeze Control</h2>
              <p className="text-sm text-muted-foreground">
                Inspect active/unresolved reservations and unfreeze grants after verifying settlement evidence.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Input
                value={budgetTenantId}
                onChange={(e) => setBudgetTenantId(e.target.value)}
                className="w-48 font-mono text-xs"
              />
              <Button type="button" variant="outline" size="sm" onClick={() => void loadBudgetReservations()}>
                Load Reservations
              </Button>
            </div>

            {pPerms.has('platform:budget:recover') && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">Grant Freeze Override</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={toggleGrantFreeze} className="flex flex-wrap items-center gap-2">
                    <Input
                      value={freezeGrantId}
                      onChange={(e) => setFreezeGrantId(e.target.value)}
                      placeholder="Grant ID (e.g. g-rec)"
                      className="w-56 font-mono text-xs"
                      required
                    />
                    <NativeSelect
                      value={freezeFlag ? 'freeze' : 'unfreeze'}
                      onChange={(e) => setFreezeFlag(e.target.value === 'freeze')}
                      className="w-60 font-mono text-xs"
                    >
                      <option value="unfreeze">Unfreeze Grant (frozen=false)</option>
                      <option value="freeze">Freeze Grant (frozen=true)</option>
                    </NativeSelect>
                    <Button type="submit" variant="secondary">
                      Apply Freeze State
                    </Button>
                  </form>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Turn / Grant</TableHead>
                      <TableHead>State</TableHead>
                      <TableHead>Reserved</TableHead>
                      <TableHead>Execution / Epoch</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {reservations.map((r) => (
                      <TableRow key={r.turn_id}>
                        <TableCell className="font-mono text-xs">
                          <div className="font-medium">{r.turn_id}</div>
                          <div className="text-muted-foreground">{r.grant_id}</div>
                        </TableCell>
                        <TableCell>
                          <Badge variant="warning" className="font-mono text-[10px]">
                            {r.state}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-mono text-xs">{r.reserved_tokens} tok</TableCell>
                        <TableCell className="font-mono text-xs text-muted-foreground">
                          {r.execution_id} · epoch={r.owner_epoch}
                        </TableCell>
                      </TableRow>
                    ))}
                    {reservations.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                          Zero reservations found for tenant {budgetTenantId}.
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        )}

        {/* PLATFORM: AUDIT & HEALTH */}
        {tab === 'platform-audit' && (
          <div className="space-y-5">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold tracking-tight">Platform Audit Ledger &amp; Runtime Health</h2>
                <p className="text-sm text-muted-foreground">
                  Hash-chained control plane mutations and live Veronica runtime telemetry.
                </p>
              </div>
              <Button type="button" variant="outline" size="sm" onClick={() => void loadPlatformAuditAndHealth()}>
                <RefreshCw className="size-3.5" /> Refresh
              </Button>
            </div>
            {platformHealth && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">Control Plane Health Telemetry</CardTitle>
                </CardHeader>
                <CardContent>
                  <pre className="max-h-48 overflow-auto rounded-lg border bg-muted/40 p-3 font-mono text-[11px]">
                    {JSON.stringify(platformHealth, null, 2)}
                  </pre>
                </CardContent>
              </Card>
            )}
            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>#</TableHead>
                      <TableHead>Action</TableHead>
                      <TableHead>Actor</TableHead>
                      <TableHead>Event Digest</TableHead>
                      <TableHead>Timestamp</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {platformAudit.map((ev) => (
                      <TableRow key={ev.event_id}>
                        <TableCell className="font-mono text-xs">{ev.seq}</TableCell>
                        <TableCell>
                          <Badge variant="outline" className="font-mono text-[11px]">
                            {ev.action}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-mono text-xs">{ev.actor_principal_id}</TableCell>
                        <TableCell className="max-w-[220px] truncate font-mono text-[11px] text-muted-foreground">
                          {ev.event_digest}
                        </TableCell>
                        <TableCell className="font-mono text-[11px] text-muted-foreground">{ev.created_at}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        )}

        {/* TENANT: GRANTS */}
        {tab === 'tenant-grants' && (
          <div className="space-y-5">
            <div>
              <h2 className="text-lg font-semibold tracking-tight">
                BP03 Agent Grants ({sessionInfo.session?.tenantId})
              </h2>
              <p className="text-sm text-muted-foreground">
                Issue model allowlists and hard token budgets with atomic pre-call reservation enforcement.
              </p>
            </div>
            {(!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm">Issue New Grant</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={issueGrant} className="grid grid-cols-1 gap-3 sm:grid-cols-5">
                    <Input
                      value={grantFormId}
                      onChange={(e) => setGrantFormId(e.target.value)}
                      placeholder="Grant ID"
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      value={grantFormModels}
                      onChange={(e) => setGrantFormModels(e.target.value)}
                      placeholder="Models CSV"
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      type="number"
                      min={1}
                      value={grantFormBudget}
                      onChange={(e) => setGrantFormBudget(Number(e.target.value))}
                      className="font-mono text-xs"
                    />
                    <Input
                      value={grantFormPrincipal}
                      onChange={(e) => setGrantFormPrincipal(e.target.value)}
                      placeholder="Principal (optional)"
                      className="font-mono text-xs"
                    />
                    <Button type="submit">Issue Grant</Button>
                  </form>
                </CardContent>
              </Card>
            )}
            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Grant / Principal</TableHead>
                      <TableHead>Allowed Models</TableHead>
                      <TableHead>Budget Usage</TableHead>
                      <TableHead className="text-right">Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {grants.map((g) => (
                      <TableRow key={g.grant_id}>
                        <TableCell>
                          <div className="flex items-center gap-2 font-mono text-xs font-semibold">
                            {g.grant_id}
                            {g.revoked && <Badge variant="destructive">Revoked</Badge>}
                            {g.budget_frozen && <Badge variant="warning">Frozen</Badge>}
                          </div>
                          <div className="font-mono text-[11px] text-muted-foreground">{g.principal_id}</div>
                        </TableCell>
                        <TableCell className="font-mono text-xs text-muted-foreground">
                          {g.allowed_models.join(', ')}
                        </TableCell>
                        <TableCell className="font-mono text-xs">
                          {g.used_tokens ?? 0} / {g.budget_token_limit} tok
                        </TableCell>
                        <TableCell className="text-right">
                          {!g.revoked && (!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
                            <Button
                              type="button"
                              variant="destructive"
                              size="xs"
                              onClick={() => void revokeGrant(g.grant_id)}
                            >
                              Revoke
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

        {/* TENANT: MODULES */}
        {tab === 'tenant-modules' && (
          <div className="space-y-5">
            <div>
              <h2 className="text-lg font-semibold tracking-tight">B08 Governed Modules</h2>
              <p className="text-sm text-muted-foreground">
                SHA-256 admitted built-in modules with subprocess isolation and instant cascading revocation.
              </p>
            </div>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {modules.map((m) => {
                const modKey = m.module_dir || m.module_id;
                return (
                  <Card key={modKey}>
                    <CardHeader className="pb-2">
                      <div className="flex items-center justify-between gap-2">
                        <CardTitle className="font-mono text-sm">{modKey}</CardTitle>
                        <Badge
                          variant={
                            m.state === 'active' ? 'success' : m.state === 'deprecated' ? 'warning' : 'secondary'
                          }
                          className="font-mono text-[11px]"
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
                          Admit
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          size="xs"
                          onClick={() => void runModuleAction(modKey, 'deprecate')}
                        >
                          Deprecate
                        </Button>
                        <Button
                          type="button"
                          variant="destructive"
                          size="xs"
                          onClick={() => void runModuleAction(modKey, 'revoke')}
                        >
                          Revoke
                        </Button>
                      </CardContent>
                    )}
                  </Card>
                );
              })}
            </div>
          </div>
        )}

        {/* TENANT: AUDIT */}
        {tab === 'tenant-audit' && (
          <div className="space-y-5">
            <div>
              <h2 className="text-lg font-semibold tracking-tight">Tamper-Evident Audit Snapshots</h2>
              <p className="text-sm text-muted-foreground">
                Export cryptographically sealed JSON snapshots for offline verification via the Veronica CLI or Go
                Witness.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Button type="button" onClick={() => void exportSnapshot('agent')}>
                <Download className="size-4" /> Export Agent Audit Snapshot
              </Button>
              <Button type="button" variant="outline" onClick={() => void exportSnapshot('modules')}>
                <Download className="size-4" /> Export Module Audit Snapshot
              </Button>
            </div>
            {snapshotPreview && (
              <Card>
                <CardContent className="pt-5">
                  <pre className="max-h-96 overflow-auto rounded-lg border bg-muted/40 p-3.5 font-mono text-[11px]">
                    {snapshotPreview}
                  </pre>
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
