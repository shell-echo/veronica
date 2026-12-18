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
} from 'lucide-react';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';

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

type AdminTab =
  | 'platform-tenants'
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
    if (tab === 'platform-rbac' && pPerms.has('platform:rbac:read')) void loadRbacPolicy();
    if (tab === 'platform-budget' && pPerms.has('platform:budget:read')) void loadBudgetReservations();
    if (tab === 'platform-audit' && pPerms.has('platform:audit:read')) void loadPlatformAuditAndHealth();
    if (tab === 'tenant-grants') void loadTenantGrants();
    if (tab === 'tenant-modules') void loadTenantModules();
  }, [tab, pPerms, loadTenants, loadRbacPolicy, loadBudgetReservations, loadPlatformAuditAndHealth, loadTenantGrants, loadTenantModules]);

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
      className={`flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-xs font-medium transition ${
        tab === id
          ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/40'
          : allowed
            ? 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
            : 'cursor-not-allowed text-slate-600'
      }`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" />
      <span className="truncate">{label}</span>
    </button>
  );

  return (
    <div className="mx-auto grid max-w-[1600px] grid-cols-1 gap-4 p-4 lg:grid-cols-12">
      {/* Sidebar */}
      <aside className="space-y-5 rounded-xl border border-slate-800 bg-slate-900/85 p-3.5 lg:col-span-3">
        <div>
          <div className="mb-2 px-2 font-mono text-[10px] font-semibold uppercase tracking-wider text-violet-300">
            Platform Control Plane (Sig v2)
          </div>
          <div className="space-y-1">
            {navBtn('platform-tenants', 'Tenant Registry & Lifecycle', Building2, pPerms.has('platform:tenant:read'))}
            {navBtn('platform-rbac', 'Dynamic RBAC Policies', Shield, pPerms.has('platform:rbac:read'))}
            {navBtn('platform-budget', 'Budget Recovery & Freeze', Flame, pPerms.has('platform:budget:read'))}
            {navBtn('platform-audit', 'Platform Audit & Health', FileSearch, pPerms.has('platform:audit:read'))}
          </div>
          {!hasAnyPlatform && (
            <p className="mt-2 px-2 text-[11px] text-slate-500">
              Current principal has no platform roles (fail-closed).
            </p>
          )}
        </div>

        <div className="border-t border-slate-800 pt-4">
          <div className="mb-2 px-2 font-mono text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
            Tenant Plane ({sessionInfo.session?.tenantId})
          </div>
          <div className="space-y-1">
            {navBtn('tenant-grants', 'BP03 Agent Grants', Key, !sessionInfo.rbacEnabled || tPerms.has('agent:grant:read'))}
            {navBtn('tenant-modules', 'B08 Governed Modules', Boxes, !sessionInfo.rbacEnabled || tPerms.has('module:read'))}
            {navBtn('tenant-audit', 'Audit Snapshots & Export', Download, !sessionInfo.rbacEnabled || tPerms.has('agent:audit') || tPerms.has('module:audit'))}
          </div>
        </div>
      </aside>

      {/* Content */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/85 p-5 lg:col-span-9">
        {error && (
          <div className="mb-4 flex items-center gap-2 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3.5 py-2.5 font-mono text-xs text-rose-200">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}
        {notice && (
          <div className="mb-4 flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3.5 py-2.5 font-mono text-xs text-emerald-200">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
            <span>{notice}</span>
          </div>
        )}

        {/* PLATFORM: TENANTS */}
        {tab === 'platform-tenants' && (
          <div className="space-y-5">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold text-white">Tenant Registry & Lifecycle</h2>
                <p className="text-xs text-slate-400">
                  Register tenants, configure quotas, and enforce suspended (HTTP 423) or archived (HTTP 410) isolation.
                </p>
              </div>
              <button
                type="button"
                onClick={() => void loadTenants()}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-200 hover:border-slate-500"
              >
                <RefreshCw className="h-3.5 w-3.5" /> Refresh
              </button>
            </div>

            {pPerms.has('platform:tenant:write') && (
              <form onSubmit={createTenant} className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-4 sm:grid-cols-4">
                <input
                  value={newTenantId}
                  onChange={(e) => setNewTenantId(e.target.value)}
                  placeholder="tenant_id (e.g. globex)"
                  required
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white"
                />
                <input
                  value={newTenantName}
                  onChange={(e) => setNewTenantName(e.target.value)}
                  placeholder="Display Name"
                  required
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                />
                <input
                  value={newTenantPlan}
                  onChange={(e) => setNewTenantPlan(e.target.value)}
                  placeholder="Plan (e.g. enterprise)"
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
                >
                  Create Tenant
                </button>
              </form>
            )}

            <div className="flex items-center gap-2 text-xs">
              <span className="text-slate-400">Lifecycle audit reason:</span>
              <input
                value={lifecycleReason}
                onChange={(e) => setLifecycleReason(e.target.value)}
                className="w-72 rounded border border-slate-700 bg-slate-950 px-2.5 py-1 font-mono text-xs text-white"
              />
            </div>

            <div className="space-y-2.5">
              {tenants.map((t) => (
                <div
                  key={t.tenant_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-4"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-sm font-semibold text-white">{t.tenant_id}</span>
                      <span className="text-xs text-slate-300">{t.display_name}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 font-mono text-[10px] ${
                          t.state === 'active'
                            ? 'bg-emerald-500/15 text-emerald-300'
                            : t.state === 'suspended'
                              ? 'bg-amber-500/15 text-amber-300'
                              : 'bg-rose-500/15 text-rose-300'
                        }`}
                      >
                        {t.state} · v{t.version}
                      </span>
                    </div>
                    <div className="mt-1 font-mono text-[11px] text-slate-500">
                      plan={t.metadata?.plan ?? '--'} · max_streams={t.quota?.max_active_streams ?? '--'} · updated={t.updated_at}
                    </div>
                  </div>
                  <div className="flex gap-2">
                    {t.state === 'active' && pPerms.has('platform:tenant:suspend') && (
                      <button
                        type="button"
                        onClick={() => void transitionTenant(t, 'suspend')}
                        className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1 text-xs text-amber-200 hover:bg-amber-500/20"
                      >
                        Suspend (423)
                      </button>
                    )}
                    {t.state === 'suspended' && pPerms.has('platform:tenant:write') && (
                      <button
                        type="button"
                        onClick={() => void transitionTenant(t, 'resume')}
                        className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-200 hover:bg-emerald-500/20"
                      >
                        Resume
                      </button>
                    )}
                    {t.state !== 'archived' && pPerms.has('platform:tenant:archive') && (
                      <button
                        type="button"
                        onClick={() => void transitionTenant(t, 'archive')}
                        className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1 text-xs text-rose-200 hover:bg-rose-500/20"
                      >
                        Archive (410)
                      </button>
                    )}
                  </div>
                </div>
              ))}
              {tenants.length === 0 && (
                <div className="rounded-lg border border-dashed border-slate-800 p-6 text-center text-xs text-slate-500">
                  No tenants registered yet.
                </div>
              )}
            </div>
          </div>
        )}

        {/* PLATFORM: DYNAMIC RBAC */}
        {tab === 'platform-rbac' && (
          <div className="space-y-4">
            <div>
              <h2 className="text-base font-semibold text-white">Dynamic RBAC Policy Editor</h2>
              <p className="text-xs text-slate-400">
                Hot-applied role bindings backed by ControlPlaneStorePort with optimistic version CAS and anti-lockout guards.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={rbacScope}
                onChange={(e) => setRbacScope(e.target.value as 'platform' | 'tenant')}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-white"
              >
                <option value="tenant">Tenant RBAC Policy</option>
                <option value="platform">Platform Admin RBAC Policy</option>
              </select>
              {rbacScope === 'tenant' && (
                <input
                  value={rbacTenantId}
                  onChange={(e) => setRbacTenantId(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-white"
                />
              )}
              <button
                type="button"
                onClick={() => void loadRbacPolicy()}
                className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-200 hover:border-slate-500"
              >
                Load Policy (v{rbacVersion})
              </button>
            </div>
            <form onSubmit={saveRbacPolicy} className="space-y-3">
              <textarea
                rows={10}
                value={rbacJson}
                onChange={(e) => setRbacJson(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-emerald-100 focus:border-emerald-500 focus:outline-none"
              />
              <div className="flex flex-wrap items-center gap-3">
                <input
                  value={rbacReason}
                  onChange={(e) => setRbacReason(e.target.value)}
                  placeholder="Audit reason (required)"
                  required
                  className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-white"
                />
                {pPerms.has('platform:rbac:write') && (
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
                  >
                    Save Policy (expected_version={rbacVersion})
                  </button>
                )}
              </div>
            </form>
          </div>
        )}

        {/* PLATFORM: BUDGET RECOVERY */}
        {tab === 'platform-budget' && (
          <div className="space-y-4">
            <div>
              <h2 className="text-base font-semibold text-white">BP03R1 Budget Recovery & Freeze Control</h2>
              <p className="text-xs text-slate-400">
                Inspect active/unresolved reservations and unfreeze grants after verifying settlement evidence.
              </p>
            </div>
            <div className="flex gap-2">
              <input
                value={budgetTenantId}
                onChange={(e) => setBudgetTenantId(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-white"
              />
              <button
                type="button"
                onClick={() => void loadBudgetReservations()}
                className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-200 hover:border-slate-500"
              >
                Load Reservations
              </button>
            </div>

            {pPerms.has('platform:budget:recover') && (
              <form onSubmit={toggleGrantFreeze} className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5">
                <input
                  value={freezeGrantId}
                  onChange={(e) => setFreezeGrantId(e.target.value)}
                  placeholder="Grant ID (e.g. g-rec)"
                  required
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 font-mono text-xs text-white"
                />
                <select
                  value={freezeFlag ? 'freeze' : 'unfreeze'}
                  onChange={(e) => setFreezeFlag(e.target.value === 'freeze')}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 font-mono text-xs text-white"
                >
                  <option value="unfreeze">Unfreeze Grant (frozen=false)</option>
                  <option value="freeze">Freeze Grant (frozen=true)</option>
                </select>
                <button
                  type="submit"
                  className="rounded-lg bg-amber-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-500"
                >
                  Apply Freeze State
                </button>
              </form>
            )}

            <div className="space-y-2">
              {reservations.map((r) => (
                <div key={r.turn_id} className="rounded-lg border border-slate-800 bg-slate-950 p-3 font-mono text-xs">
                  <div className="flex justify-between">
                    <span className="text-white">
                      turn={r.turn_id} · grant={r.grant_id}
                    </span>
                    <span className="text-amber-300">
                      {r.state} ({r.reserved_tokens} tok)
                    </span>
                  </div>
                  <div className="mt-1 text-[11px] text-slate-400">
                    exec={r.execution_id} · epoch={r.owner_epoch} · reason={r.reason ?? '--'}
                  </div>
                </div>
              ))}
              {reservations.length === 0 && (
                <div className="rounded-lg border border-dashed border-slate-800 p-6 text-center text-xs text-slate-500">
                  Zero reservations found for tenant {budgetTenantId}.
                </div>
              )}
            </div>
          </div>
        )}

        {/* PLATFORM: AUDIT & HEALTH */}
        {tab === 'platform-audit' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">Platform Audit Ledger & Runtime Health</h2>
              <button
                type="button"
                onClick={() => void loadPlatformAuditAndHealth()}
                className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-200"
              >
                Refresh
              </button>
            </div>
            {platformHealth && (
              <pre className="max-h-48 overflow-auto rounded-xl border border-slate-800 bg-slate-950 p-3 font-mono text-[11px] text-sky-200">
                {JSON.stringify(platformHealth, null, 2)}
              </pre>
            )}
            <div className="max-h-96 space-y-2 overflow-y-auto">
              {platformAudit.map((ev) => (
                <div key={ev.event_id} className="rounded-lg border border-slate-800 bg-slate-950/80 p-3 font-mono text-[11px]">
                  <div className="flex flex-wrap justify-between gap-2 text-slate-200">
                    <span>
                      #{ev.seq} · <strong className="text-emerald-300">{ev.action}</strong> · actor={ev.actor_principal_id}
                    </span>
                    <span className="text-slate-500">{ev.created_at}</span>
                  </div>
                  <div className="mt-1 truncate text-slate-400">digest: {ev.event_digest}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TENANT: GRANTS */}
        {tab === 'tenant-grants' && (
          <div className="space-y-5">
            <h2 className="text-base font-semibold text-white">BP03 Agent Grants ({sessionInfo.session?.tenantId})</h2>
            {(!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
              <form onSubmit={issueGrant} className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-4 sm:grid-cols-5">
                <input
                  value={grantFormId}
                  onChange={(e) => setGrantFormId(e.target.value)}
                  placeholder="Grant ID"
                  required
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white"
                />
                <input
                  value={grantFormModels}
                  onChange={(e) => setGrantFormModels(e.target.value)}
                  placeholder="Models CSV"
                  required
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white"
                />
                <input
                  type="number"
                  min={1}
                  value={grantFormBudget}
                  onChange={(e) => setGrantFormBudget(Number(e.target.value))}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white"
                />
                <input
                  value={grantFormPrincipal}
                  onChange={(e) => setGrantFormPrincipal(e.target.value)}
                  placeholder="Principal (optional)"
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 font-mono text-xs text-white"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
                >
                  Issue Grant
                </button>
              </form>
            )}
            <div className="space-y-2.5">
              {grants.map((g) => (
                <div key={g.grant_id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5">
                  <div>
                    <div className="font-mono text-xs font-semibold text-white">
                      {g.grant_id} · principal={g.principal_id}
                      {g.revoked && <span className="ml-2 rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-300">REVOKED</span>}
                      {g.budget_frozen && <span className="ml-2 rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">FROZEN</span>}
                    </div>
                    <div className="mt-1 font-mono text-[11px] text-slate-400">
                      models=[{g.allowed_models.join(', ')}] · used={g.used_tokens ?? 0} / {g.budget_token_limit}
                    </div>
                  </div>
                  {!g.revoked && (!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
                    <button
                      type="button"
                      onClick={() => void revokeGrant(g.grant_id)}
                      className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1 text-xs text-rose-200 hover:bg-rose-500/20"
                    >
                      Revoke
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TENANT: MODULES */}
        {tab === 'tenant-modules' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-white">B08 Governed Modules</h2>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {modules.map((m) => {
                const modKey = m.module_dir || m.module_id;
                return (
                <div key={modKey} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-sm font-semibold text-white">{modKey}</span>
                    <span
                      className={`rounded-full px-2 py-0.5 font-mono text-[10px] ${
                        m.state === 'active'
                          ? 'bg-emerald-500/15 text-emerald-300'
                          : m.state === 'deprecated'
                            ? 'bg-amber-500/15 text-amber-300'
                            : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {m.state}
                    </span>
                  </div>
                  {(!sessionInfo.rbacEnabled || tPerms.has('module:manage')) && (
                    <div className="mt-3 flex gap-2">
                      <button
                        type="button"
                        onClick={() => void runModuleAction(modKey, 'admit')}
                        className="rounded border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-200"
                      >
                        Admit
                      </button>
                      <button
                        type="button"
                        onClick={() => void runModuleAction(modKey, 'deprecate')}
                        className="rounded border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-xs text-amber-200"
                      >
                        Deprecate
                      </button>
                      <button
                        type="button"
                        onClick={() => void runModuleAction(modKey, 'revoke')}
                        className="rounded border border-rose-500/40 bg-rose-500/10 px-2.5 py-1 text-xs text-rose-200"
                      >
                        Revoke
                      </button>
                    </div>
                  )}
                </div>
                );
              })}
            </div>
          </div>
        )}

        {/* TENANT: AUDIT */}
        {tab === 'tenant-audit' && (
          <div className="space-y-4">
            <h2 className="text-base font-semibold text-white">Tamper-Evident Audit Snapshots</h2>
            <p className="text-xs text-slate-400">
              Export cryptographically sealed JSON snapshots for offline verification via the Veronica CLI or Go Witness.
            </p>
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => void exportSnapshot('agent')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
              >
                <Download className="h-3.5 w-3.5" /> Export Agent Audit Snapshot
              </button>
              <button
                type="button"
                onClick={() => void exportSnapshot('modules')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-4 py-2 text-xs font-semibold text-slate-200 hover:border-slate-500"
              >
                <Download className="h-3.5 w-3.5" /> Export Module Audit Snapshot
              </button>
            </div>
            {snapshotPreview && (
              <pre className="max-h-96 overflow-auto rounded-xl border border-slate-800 bg-slate-950 p-3.5 font-mono text-[11px] text-slate-300">
                {snapshotPreview}
              </pre>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
