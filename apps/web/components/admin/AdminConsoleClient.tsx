'use client';

import React, { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import {
  Building2,
  Shield,
  Flame,
  FileSearch,
  Key,
  Boxes,
  Download,
  RefreshCw,
  Cpu,
  Activity,
  Sliders,
  AppWindow,
  Eye,
  Sparkles,
  X,
} from 'lucide-react';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import {
  AdminSectionIcon,
  GovernedModuleIcon,
  StatusBadgeIcon,
  type AdminSectionKey,
} from '@/components/ui/semanticIcons';
import {
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarTrigger,
} from '@/components/ui/sidebar';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Textarea } from '@/components/ui/textarea';
import { SidebarBrandHeader } from '@/components/navigation/SidebarBrandHeader';
import { SidebarSecondaryNav } from '@/components/navigation/SidebarSecondaryNav';
import { UserAccountMenu } from '@/components/navigation/UserAccountMenu';
import {
  resolveSyncedLeftRailWidth,
} from '@/lib/workspace/layoutStorage';
import { inferModelIconPreset } from '@/lib/workspace/modelIcons';
import { ModelOfferingsPanel } from '@/components/admin/ModelOfferingsPanel';
import { ModelIconPicker } from '@/components/admin/ModelIconPicker';
import { ModelIcon } from '@/components/workspace/ModelIcon';
import {
  PlatformEntitlementsPanel,
  TenantApplicationsPanel,
  TenantSandboxConnectionsPanel,
} from '@/components/admin/CapabilityGovernancePanel';
import { PreviewPolicyCard } from '@/components/admin/PreviewPolicyCard';
import { StorageConnectionsPanel } from '@/components/admin/StorageConnectionsPanel';
import { ExternalMcpServersPanel } from '@/components/admin/ExternalMcpServersPanel';
import { TenantCapabilitiesPanel } from '@/components/admin/TenantCapabilitiesPanel';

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
  icon?: string | null;
  version: number;
  circuit?: {
    circuit_state: 'closed' | 'open' | 'half_open';
    consecutive_failures: number;
    cooldown_remaining_seconds: number;
  };
}

const useIsomorphicLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect;

function resolveProviderIconHint(p: ModelProviderRecord, modelsOverride?: string[]): string {
  const models = modelsOverride ?? p.models;
  if (p.provider_id && inferModelIconPreset(p.provider_id) !== 'cpu') {
    return p.provider_id;
  }
  for (const m of models) {
    const clean = m.trim();
    if (clean && inferModelIconPreset(clean) !== 'cpu') {
      return clean;
    }
  }
  if (p.base_url && inferModelIconPreset(p.base_url) !== 'cpu') {
    return p.base_url;
  }
  return models[0]?.trim() || p.provider_id;
}

export type AdminTab =
  | 'platform-tenants'
  | 'platform-capabilities'
  | 'platform-providers'
  | 'platform-rbac'
  | 'platform-budget'
  | 'platform-audit'
  | 'tenant-grants'
  | 'tenant-modules'
  | 'tenant-capabilities'
  | 'tenant-sandboxes'
  | 'tenant-preview'
  | 'tenant-applications'
  | 'tenant-audit';

const VALID_ADMIN_TABS = new Set<AdminTab>([
  'platform-tenants',
  'platform-capabilities',
  'platform-providers',
  'platform-rbac',
  'platform-budget',
  'platform-audit',
  'tenant-grants',
  'tenant-modules',
  'tenant-capabilities',
  'tenant-sandboxes',
  'tenant-preview',
  'tenant-applications',
  'tenant-audit',
]);

export function AdminConsoleClient({
  sessionInfo,
  refreshSession,
  onLogout,
  initialTab,
}: {
  sessionInfo: SessionInfoResponse;
  refreshSession: () => Promise<void>;
  onLogout?: () => Promise<void>;
  initialTab?: AdminTab;
}) {
  const { locale, t } = useI18n();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const layoutStorageKey = `veronica_ws_layout:${sessionInfo.session?.tenantId ?? 'anon'}:${sessionInfo.session?.principalId || 'anon'}`;
  const [leftRailWidth, setLeftRailWidth] = useState<number | null>(null);

  useIsomorphicLayoutEffect(() => {
    const syncWidth = () => {
      const measured = containerRef.current?.getBoundingClientRect().width ?? window.innerWidth;
      setLeftRailWidth(
        resolveSyncedLeftRailWidth({
          storageKey: layoutStorageKey,
          containerWidth: Number.isFinite(measured) && measured > 0 ? Math.round(measured) : 0,
        }),
      );
    };
    syncWidth();
    let observer: ResizeObserver | null = null;
    if (typeof ResizeObserver !== 'undefined' && containerRef.current) {
      observer = new ResizeObserver(() => syncWidth());
      observer.observe(containerRef.current);
    }
    const onStorage = (ev: StorageEvent) => {
      if (ev.key === layoutStorageKey) syncWidth();
    };
    window.addEventListener('resize', syncWidth);
    window.addEventListener('storage', onStorage);
    return () => {
      observer?.disconnect();
      window.removeEventListener('resize', syncWidth);
      window.removeEventListener('storage', onStorage);
    };
  }, [layoutStorageKey]);
  const csrf = sessionInfo.csrfToken ?? '';
  const pPerms = useMemo(() => new Set(sessionInfo.platformPermissions ?? []), [sessionInfo.platformPermissions]);
  const tPerms = useMemo(() => new Set(sessionInfo.tenantPermissions ?? []), [sessionInfo.tenantPermissions]);
  const hasAnyPlatform = pPerms.size > 0;

  const [tab, setTab] = useState<AdminTab>(() => {
    if (initialTab && VALID_ADMIN_TABS.has(initialTab)) return initialTab;
    if (typeof window !== 'undefined') {
      const fromQuery = new URLSearchParams(window.location.search).get('tab');
      if (fromQuery && VALID_ADMIN_TABS.has(fromQuery as AdminTab)) {
        return fromQuery as AdminTab;
      }
    }
    return hasAnyPlatform ? 'platform-tenants' : 'tenant-grants';
  });
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const setNotice = useCallback((msg: string | null) => {
    if (msg) toast.success(msg);
  }, []);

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
  const [providerRefreshToken, setProviderRefreshToken] = useState(0);
  const [provId, setProvId] = useState('');
  const [provName, setProvName] = useState('');
  const [provKind, setProvKind] = useState<'openai_compat' | 'stub'>('openai_compat');
  const [provUrl, setProvUrl] = useState('https://api.openai.com/v1');
  const [provKeyEnv, setProvKeyEnv] = useState('OPENAI_API_KEY');
  const [provModels, setProvModels] = useState('gpt-4o-mini,gpt-4o*');
  const [provScope, setProvScope] = useState('');
  const [provIcon, setProvIcon] = useState('');
  const [editingProviderId, setEditingProviderId] = useState<string | null>(null);
  const [savingProviderId, setSavingProviderId] = useState<string | null>(null);
  const [editProvName, setEditProvName] = useState('');
  const [editProvUrl, setEditProvUrl] = useState('');
  const [editProvKeyEnv, setEditProvKeyEnv] = useState('');
  const [editProvModels, setEditProvModels] = useState('');
  const [editProvIcon, setEditProvIcon] = useState('');
  const [probeResults, setProbeResults] = useState<
    Record<string, { reachable: boolean; status_code: number | null; latency_ms: number; error: string | null }>
  >({});

  // Tenant Grants & Modules
  const [grants, setGrants] = useState<GrantRecord[]>([]);
  const [modules, setModules] = useState<ModuleRecord[]>([]);
  const [grantFormId, setGrantFormId] = useState('grant-studio-1');
  const [grantFormModels, setGrantFormModels] = useState('gpt-4o-mini,deepseek-chat');
  const [grantFormBudget, setGrantFormBudget] = useState(200000);
  const [grantFormMaxPerCall, setGrantFormMaxPerCall] = useState(16384);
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
    if (res.ok) {
      setProviders(res.data.items ?? []);
      setProviderRefreshToken((n) => n + 1);
    } else setError(`Load model providers failed (${res.status}): ${res.error}`);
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
        icon: provIcon.trim() || null,
        enabled: true,
      },
    });
    if (!res.ok) {
      setError(`Register provider failed (${res.status}): ${res.error}`);
      return;
    }
    setProvId('');
    setProvName('');
    setProvIcon('');
    setNotice('Model provider registered in control plane.');
    await loadProviders();
  };

  const startEditProvider = (p: ModelProviderRecord) => {
    setEditingProviderId(p.provider_id);
    setEditProvName(p.display_name);
    setEditProvUrl(p.base_url);
    setEditProvKeyEnv(p.api_key_env_var);
    setEditProvModels(p.models.join(', '));
    setEditProvIcon(p.icon ?? '');
  };

  const saveEditProvider = async (p: ModelProviderRecord) => {
    if (savingProviderId) return;
    clearFlash();
    const models = editProvModels
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const body: Record<string, unknown> = {
      expected_version: p.version,
      display_name: editProvName.trim(),
      models,
      icon: editProvIcon.trim() || null,
      reason: 'studio-edit-provider',
    };
    if (p.provider_kind === 'openai_compat') {
      body.base_url = editProvUrl.trim();
      body.api_key_env_var = editProvKeyEnv.trim();
    }
    setSavingProviderId(p.provider_id);
    try {
      const res = await apiJson(`/api/platform/providers/${encodeURIComponent(p.provider_id)}`, {
        method: 'PATCH',
        csrfToken: csrf,
        body,
      });
      if (!res.ok) {
        setError(`Update provider failed (${res.status}): ${res.error}`);
        return;
      }
      setEditingProviderId(null);
      setNotice(t('admin.providers.updatedNotice', { id: p.provider_id, version: p.version + 1 }));
      await loadProviders();
    } finally {
      setSavingProviderId(null);
    }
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

  const resetProviderCircuit = async (providerId: string) => {
    clearFlash();
    const res = await apiJson(`/api/platform/providers/${encodeURIComponent(providerId)}/circuit/reset`, {
      method: 'POST',
      csrfToken: csrf,
      body: { reason: 'studio-operator-circuit-reset' },
    });
    if (!res.ok) {
      setError(`Reset provider circuit failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(t('admin.providers.resetCircuitNotice', { id: providerId }));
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

  const transitionTenant = async (tenant: TenantRecord, action: 'suspend' | 'resume' | 'archive') => {
    clearFlash();
    const res = await apiJson(`/api/platform/tenants/${encodeURIComponent(tenant.tenant_id)}/${action}`, {
      method: 'POST',
      csrfToken: csrf,
      body: { expected_version: tenant.version, reason: lifecycleReason.trim() || action },
    });
    if (!res.ok) {
      setError(`Transition failed (${res.status}): ${res.error}`);
      return;
    }
    setNotice(`Tenant ${tenant.tenant_id} transitioned via ${action}.`);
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
    const budgetVal = Math.max(1, Math.floor(Number(grantFormBudget) || 0));
    const perCallVal = Math.max(1, Math.min(budgetVal, Math.floor(Number(grantFormMaxPerCall) || 0)));
    const res = await apiJson('/api/tenant/agent/grants', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        grant_id: grantFormId.trim(),
        allowed_models: models,
        budget_token_limit: budgetVal,
        max_tokens_per_call: perCallVal,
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
    <SidebarMenuItem key={id}>
      <SidebarMenuButton
        isActive={tab === id}
        disabled={!allowed}
        onClick={() => {
          setTab(id);
          setMobileDrawerOpen(false);
        }}
        className={cn(
          'h-8 cursor-pointer gap-2.5 text-[13px]',
          !allowed && 'cursor-not-allowed opacity-45',
        )}
      >
        <Icon className="size-3.5 shrink-0 text-muted-foreground" />
        <span className="truncate">{label}</span>
      </SidebarMenuButton>
    </SidebarMenuItem>
  );

  const activeTabMeta: Record<AdminTab, { title: string; desc: string; section: AdminSectionKey; onRefresh?: () => void }> = {
    'platform-tenants': {
      title: t('admin.tenants.title'),
      desc: t('admin.tenants.desc'),
      section: 'tenants',
      onRefresh: () => void loadTenants(),
    },
    'platform-capabilities': {
      title: t('admin.capabilities.title'),
      desc: t('admin.capabilities.desc'),
      section: 'capabilities',
    },
    'platform-providers': {
      title: t('admin.providers.title'),
      desc: t('admin.providers.desc'),
      section: 'providers',
      onRefresh: () => void loadProviders(),
    },
    'platform-rbac': {
      title: t('admin.rbac.title'),
      desc: t('admin.rbac.desc'),
      section: 'rbac',
      onRefresh: () => void loadRbacPolicy(),
    },
    'platform-budget': {
      title: t('admin.budget.title'),
      desc: t('admin.budget.desc'),
      section: 'budget',
      onRefresh: () => void loadBudgetReservations(),
    },
    'platform-audit': {
      title: t('admin.audit.title'),
      desc: t('admin.audit.desc'),
      section: 'audit',
      onRefresh: () => void loadPlatformAuditAndHealth(),
    },
    'tenant-grants': {
      title: t('admin.grants.title', { tenant: sessionInfo.session?.tenantId ?? '' }),
      desc: t('admin.grants.desc'),
      section: 'grants',
      onRefresh: () => void loadTenantGrants(),
    },
    'tenant-modules': {
      title: t('admin.modules.title'),
      desc: t('admin.modules.desc'),
      section: 'modules',
      onRefresh: () => void loadTenantModules(),
    },
    'tenant-capabilities': {
      title: locale === 'zh-CN' ? '租户技能与扩展编排' : 'Tenant Skills & Extensions',
      desc:
        locale === 'zh-CN'
          ? '创建、发布、停用或回滚租户级声明式技能与扩展版本。'
          : 'Author, publish, disable, or roll back tenant-scoped declarative skills and extensions.',
      section: 'capabilities',
    },
    'tenant-sandboxes': {
      title: t('admin.sandboxes.title'),
      desc: t('admin.sandboxes.desc'),
      section: 'sandboxes',
    },
    'tenant-preview': {
      title: t('admin.preview.title'),
      desc: t('admin.preview.desc'),
      section: 'preview',
    },
    'tenant-applications': {
      title: t('admin.applications.title'),
      desc: t('admin.applications.desc'),
      section: 'applications',
    },
    'tenant-audit': {
      title: t('admin.snapshots.title'),
      desc: t('admin.snapshots.desc'),
      section: 'audit',
    },
  };

  const currentMeta = activeTabMeta[tab];
  const activeTenantCount = tenants.filter((x) => x.state === 'active').length;
  const enabledProviderCount = providers.filter((x) => x.enabled).length;
  const configuredProviderCount = providers.filter((x) => !x.api_key_env_var || x.api_key_configured).length;
  const activeGrantCount = grants.filter((x) => !x.revoked).length;
  const activeModuleCount = modules.filter((x) => x.state === 'active').length;
  const formatCompactTokens = (value: number) =>
    value >= 1_000_000
      ? `${(value / 1_000_000).toFixed(1)}M`
      : value >= 1_000
        ? `${(value / 1_000).toFixed(1)}K`
        : String(value);

  return (
    <div ref={containerRef} className="relative flex h-full min-h-0 w-full flex-1 flex-col overflow-hidden bg-sidebar lg:flex-row">
      {/* Mobile Left Drawer Backdrop */}
      {mobileDrawerOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 backdrop-blur-[1px] lg:hidden"
          onClick={() => setMobileDrawerOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Left Control Plane Sidebar (shadcn/ui sidebar-08 inset pattern, width-synced with Workspace) */}
      <aside
        data-variant="inset"
        style={leftRailWidth !== null ? ({ '--resized-width': `${leftRailWidth}px` } as React.CSSProperties) : undefined}
        className={cn(
          'peer fixed inset-y-0 left-0 z-50 flex w-[min(86vw,320px)] shrink-0 flex-col gap-2 border-r bg-sidebar p-2 shadow-2xl transition-transform duration-200 lg:static lg:z-auto lg:h-full lg:min-h-0 lg:w-[var(--resized-width,var(--ws-left-w,264px))] lg:translate-x-0 lg:border-r-0 lg:shadow-none',
          mobileDrawerOpen ? 'translate-x-0' : '-translate-x-full',
          !sidebarOpen && 'lg:hidden',
        )}
      >
        <SidebarHeader className="px-1">
          <SidebarBrandHeader
            scope="admin"
            sessionInfo={sessionInfo}
            trailing={
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                className="size-7 shrink-0 lg:hidden"
                onClick={() => setMobileDrawerOpen(false)}
                title={t('common.close')}
                aria-label={t('common.close')}
              >
                <X className="size-3.5" />
              </Button>
            }
          />
        </SidebarHeader>

        <SidebarContent className="space-y-4 px-1 pt-1">
          <div className="space-y-1">
            <div className="px-2 pb-0.5 text-[11px] font-medium text-muted-foreground">
              {t('admin.section.platform')}
            </div>
            <SidebarMenu className="flex flex-col gap-0.5">
              {navBtn('platform-tenants', t('admin.tab.tenants'), Building2, pPerms.has('platform:tenant:read'))}
              {navBtn('platform-capabilities', t('admin.tab.capabilities'), Sliders, pPerms.has('platform:capability:read'))}
              {navBtn('platform-providers', t('admin.tab.providers'), Cpu, pPerms.has('platform:provider:read'))}
              {navBtn('platform-rbac', t('admin.tab.rbac'), Shield, pPerms.has('platform:rbac:read'))}
              {navBtn('platform-budget', t('admin.tab.budget'), Flame, pPerms.has('platform:budget:read'))}
              {navBtn('platform-audit', t('admin.tab.audit'), FileSearch, pPerms.has('platform:audit:read'))}
            </SidebarMenu>
            {!hasAnyPlatform && (
              <p className="px-2 pt-1 text-[11px] leading-relaxed text-muted-foreground">
                {t('admin.noPlatformRoles')}
              </p>
            )}
          </div>

          <Separator className="bg-sidebar-border/70" />

          <div className="space-y-1">
            <div className="px-2 pb-0.5 text-[11px] font-medium text-muted-foreground">
              {t('admin.section.tenant', { tenant: sessionInfo.session?.tenantId ?? '' })}
            </div>
            <SidebarMenu className="flex flex-col gap-0.5">
              {navBtn('tenant-grants', t('admin.tab.grants'), Key, !sessionInfo.rbacEnabled || tPerms.has('agent:grant:read'))}
              {navBtn('tenant-modules', t('admin.tab.modules'), Boxes, !sessionInfo.rbacEnabled || tPerms.has('module:read'))}
              {navBtn(
                'tenant-capabilities',
                locale === 'zh-CN' ? '技能与扩展' : 'Skills & Extensions',
                Sparkles,
                !sessionInfo.rbacEnabled || tPerms.has('capability:read') || tPerms.has('capability:manage'),
              )}
              {navBtn('tenant-sandboxes', t('admin.tab.sandboxes'), Cpu, !sessionInfo.rbacEnabled || tPerms.has('sandbox:provider:manage') || tPerms.has('sandbox:catalog:discover'))}
              {navBtn('tenant-preview', t('admin.tab.preview'), Eye, !sessionInfo.rbacEnabled || tPerms.has('capability:read') || tPerms.has('capability:manage') || tPerms.has('sandbox:provider:manage'))}
              {navBtn('tenant-applications', t('admin.tab.applications'), AppWindow, !sessionInfo.rbacEnabled || tPerms.has('application:read') || tPerms.has('application:manage'))}
              {navBtn(
                'tenant-audit',
                t('admin.tab.snapshots'),
                Download,
                !sessionInfo.rbacEnabled || tPerms.has('agent:audit') || tPerms.has('module:audit'),
              )}
            </SidebarMenu>
          </div>
        </SidebarContent>

        <SidebarSecondaryNav scope="admin" sessionInfo={sessionInfo} />

        <SidebarFooter className="border-t border-sidebar-border/60 px-1 pt-2 pb-0.5">
          <UserAccountMenu
            sessionInfo={sessionInfo}
            variant="sidebar"
            onRefreshSession={refreshSession}
            onLogout={onLogout}
          />
        </SidebarFooter>
      </aside>

      {/* Main Content Inset Card (matches /workspace shadcn sidebar-08 geometry) */}
      <SidebarInset
        className={cn(
          'min-h-0 min-w-0 flex-1 overflow-hidden bg-background lg:my-2 lg:mr-2 lg:rounded-xl lg:shadow-sm lg:ring-1 lg:ring-border/60',
          !sidebarOpen && 'lg:ml-2',
        )}
      >
        <header className="flex h-11 shrink-0 items-center justify-between gap-3 border-b border-border/60 px-3 sm:px-4">
          <div className="flex min-w-0 items-center gap-2">
            <SidebarTrigger
              type="button"
              className="-ml-1 lg:hidden"
              aria-label={locale === 'zh-CN' ? '切换导航栏' : 'Toggle sidebar'}
              onClick={() => setMobileDrawerOpen((v) => !v)}
            />
            <SidebarTrigger
              type="button"
              className="-ml-1 hidden lg:inline-flex"
              aria-label={locale === 'zh-CN' ? '切换导航栏' : 'Toggle sidebar'}
              onClick={() => setSidebarOpen((v) => !v)}
            />
            <Separator orientation="vertical" className="h-4" />
            <div className="flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground">
              <span className="shrink-0">{t('shell.nav.admin')}</span>
              <span aria-hidden="true" className="text-border">/</span>
              <span className="truncate font-medium text-foreground/90">{currentMeta.title}</span>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {currentMeta.onRefresh && (
              <Button type="button" variant="outline" size="xs" className="h-7 gap-1.5 px-2.5 text-xs" onClick={currentMeta.onRefresh}>
                <RefreshCw className="size-3.5" />
                <span>{t('common.refresh')}</span>
              </Button>
            )}
          </div>
        </header>

        <div className="app-scroll-viewport min-h-0 flex-1 overflow-y-auto overflow-x-hidden">
          <div className="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6">
            <div className="flex min-w-0 items-start gap-3">
              <AdminSectionIcon section={currentMeta.section} badged size="md" className="mt-0.5" />
              <div className="min-w-0 space-y-1">
                <h1 className="text-lg font-semibold leading-snug tracking-tight text-foreground">{currentMeta.title}</h1>
                <p className="max-w-3xl text-[13px] leading-relaxed text-muted-foreground">{currentMeta.desc}</p>
              </div>
            </div>

        {/* PLATFORM: TENANTS */}
        {tab === 'platform-tenants' && (
          <div className="space-y-5">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '租户总数' : 'Total Tenants'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums">{tenants.length}</div>
                </CardContent>
              </Card>
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '活跃租户' : 'Active'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">{activeTenantCount}</div>
                </CardContent>
              </Card>
              <Card className="col-span-2 gap-0 py-0 shadow-none sm:col-span-1">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '暂停 / 归档' : 'Suspended / Archived'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums text-muted-foreground">{tenants.length - activeTenantCount}</div>
                </CardContent>
              </Card>
            </div>

            {pPerms.has('platform:tenant:write') && (
              <Card>
                <CardHeader className="pb-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="tenants" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.tenants.registerCard')}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent>
                  <form onSubmit={createTenant} className="grid grid-cols-1 gap-2.5 sm:grid-cols-4">
                    <Input
                      value={newTenantId}
                      onChange={(e) => setNewTenantId(e.target.value)}
                      placeholder={t('admin.tenants.idPlaceholder')}
                      className="h-8 font-mono text-xs"
                      required
                    />
                    <Input
                      value={newTenantName}
                      onChange={(e) => setNewTenantName(e.target.value)}
                      placeholder={t('admin.tenants.namePlaceholder')}
                      className="h-8 text-xs"
                      required
                    />
                    <Input
                      value={newTenantPlan}
                      onChange={(e) => setNewTenantPlan(e.target.value)}
                      placeholder={t('admin.tenants.planPlaceholder')}
                      className="h-8 font-mono text-xs"
                    />
                    <Button type="submit" size="sm" className="h-8 text-xs">{t('admin.tenants.createBtn')}</Button>
                  </form>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="tenants" badged size="sm" />
                    <div className="min-w-0">
                      <CardTitle className="text-sm">{t('admin.tenants.listTitle', { count: tenants.length })}</CardTitle>
                      <CardDescription className="text-xs">{t('admin.tenants.listDesc')}</CardDescription>
                    </div>
                  </div>
                  <div className="flex w-full items-center gap-2 sm:w-auto">
                    <Label htmlFor="lifecycle-reason" className="shrink-0 text-xs text-muted-foreground">
                      {t('admin.tenants.auditReason')}
                    </Label>
                    <Input
                      id="lifecycle-reason"
                      value={lifecycleReason}
                      onChange={(e) => setLifecycleReason(e.target.value)}
                      className="h-8 min-w-0 flex-1 font-mono text-xs sm:w-56 sm:flex-none"
                    />
                  </div>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                {/* Mobile stacked tenant cards (zero horizontal clipping) */}
                <div className="divide-y md:hidden">
                  {tenants.map((tenant) => (
                    <div key={tenant.tenant_id} className="space-y-2.5 p-3.5">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="truncate font-mono text-xs font-semibold">{tenant.tenant_id}</div>
                          <div className="truncate text-xs text-muted-foreground">{tenant.display_name}</div>
                        </div>
                        <Badge
                          variant={
                            tenant.state === 'active'
                              ? 'success'
                              : tenant.state === 'suspended'
                                ? 'warning'
                                : 'destructive'
                          }
                          className="shrink-0 font-mono text-[11px] tabular-nums"
                        >
                          <StatusBadgeIcon status={tenant.state} className="size-3 shrink-0" />
                          {t(`common.${tenant.state}`)} · v{tenant.version}
                        </Badge>
                      </div>
                      <div className="font-mono text-[11px] text-muted-foreground">
                        plan={tenant.metadata?.plan ?? '--'} · streams={tenant.quota?.max_active_streams ?? '--'}
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                        {tenant.state === 'active' && pPerms.has('platform:tenant:suspend') && (
                          <Button
                            type="button"
                            variant="outline"
                            size="xs"
                            onClick={() => void transitionTenant(tenant, 'suspend')}
                          >
                            {t('admin.tenants.suspend')}
                          </Button>
                        )}
                        {tenant.state === 'suspended' && pPerms.has('platform:tenant:write') && (
                          <Button
                            type="button"
                            variant="secondary"
                            size="xs"
                            onClick={() => void transitionTenant(tenant, 'resume')}
                          >
                            {t('admin.tenants.resume')}
                          </Button>
                        )}
                        {tenant.state !== 'archived' && pPerms.has('platform:tenant:archive') && (
                          <Button
                            type="button"
                            variant="destructive"
                            size="xs"
                            onClick={() => void transitionTenant(tenant, 'archive')}
                          >
                            {t('admin.tenants.archive')}
                          </Button>
                        )}
                      </div>
                    </div>
                  ))}
                  {tenants.length === 0 && (
                    <div className="py-8 text-center text-xs text-muted-foreground">
                      {t('admin.tenants.empty')}
                    </div>
                  )}
                </div>

                {/* Desktop table */}
                <div className="hidden md:block">
                <Table fixedLayout className="min-w-[680px]">
                  <colgroup>
                    <col className="w-[30%]" />
                    <col className="w-[20%]" />
                    <col className="w-[26%]" />
                    <col className="w-[24%]" />
                  </colgroup>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t('admin.tenants.colTenant')}</TableHead>
                      <TableHead>{t('admin.tenants.colState')}</TableHead>
                      <TableHead>{t('admin.tenants.colPlan')}</TableHead>
                      <TableHead className="text-right">{t('admin.tenants.colActions')}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {tenants.map((tenant) => (
                      <TableRow key={tenant.tenant_id}>
                        <TableCell>
                          <div className="font-mono text-xs font-semibold">{tenant.tenant_id}</div>
                          <div className="text-xs text-muted-foreground">{tenant.display_name}</div>
                        </TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              tenant.state === 'active'
                                ? 'success'
                                : tenant.state === 'suspended'
                                  ? 'warning'
                                  : 'destructive'
                            }
                            className="font-mono text-[11px] tabular-nums"
                          >
                            <StatusBadgeIcon status={tenant.state} className="size-3 shrink-0" />
                            {t(`common.${tenant.state}`)} · v{tenant.version}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-mono text-xs text-muted-foreground">
                          plan={tenant.metadata?.plan ?? '--'} · streams={tenant.quota?.max_active_streams ?? '--'}
                        </TableCell>
                        <TableCell className="text-right">
                          <div className="inline-flex gap-1.5">
                            {tenant.state === 'active' && pPerms.has('platform:tenant:suspend') && (
                              <Button
                                type="button"
                                variant="outline"
                                size="xs"
                                onClick={() => void transitionTenant(tenant, 'suspend')}
                              >
                                {t('admin.tenants.suspend')}
                              </Button>
                            )}
                            {tenant.state === 'suspended' && pPerms.has('platform:tenant:write') && (
                              <Button
                                type="button"
                                variant="secondary"
                                size="xs"
                                onClick={() => void transitionTenant(tenant, 'resume')}
                              >
                                {t('admin.tenants.resume')}
                              </Button>
                            )}
                            {tenant.state !== 'archived' && pPerms.has('platform:tenant:archive') && (
                              <Button
                                type="button"
                                variant="destructive"
                                size="xs"
                                onClick={() => void transitionTenant(tenant, 'archive')}
                              >
                                {t('admin.tenants.archive')}
                              </Button>
                            )}
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                    {tenants.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                          {t('admin.tenants.empty')}
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* PLATFORM: MODEL PROVIDERS */}
        {tab === 'platform-providers' && (
          <div className="space-y-5">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '模型供应商' : 'Providers'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums">{providers.length}</div>
                </CardContent>
              </Card>
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '已启用' : 'Enabled'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">{enabledProviderCount}</div>
                </CardContent>
              </Card>
              <Card className="col-span-2 gap-0 py-0 shadow-none sm:col-span-1">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '凭据就绪' : 'Credentials Ready'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums">{configuredProviderCount} / {providers.length}</div>
                </CardContent>
              </Card>
            </div>

            {pPerms.has('platform:provider:write') && (
              <Card>
                <CardHeader className="pb-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="providers" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.providers.registerCard')}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent>
                  <form onSubmit={createProvider} className="space-y-3">
                    <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
                      <Input
                        value={provId}
                        onChange={(e) => setProvId(e.target.value)}
                        placeholder={t('admin.providers.idPlaceholder')}
                        className="h-8 font-mono text-xs"
                        required
                      />
                      <Input
                        value={provName}
                        onChange={(e) => setProvName(e.target.value)}
                        placeholder={t('admin.providers.namePlaceholder')}
                        className="h-8 text-xs"
                        required
                      />
                      <NativeSelect
                        value={provKind}
                        onChange={(e) => setProvKind(e.target.value as 'openai_compat' | 'stub')}
                        className="h-8 font-mono text-xs"
                      >
                        <option value="openai_compat">{t('admin.providers.kindOpenAi')}</option>
                        <option value="stub">{t('admin.providers.kindStub')}</option>
                      </NativeSelect>
                      {provKind === 'openai_compat' && (
                        <>
                          <Input
                            value={provUrl}
                            onChange={(e) => setProvUrl(e.target.value)}
                            placeholder={t('admin.providers.urlPlaceholder')}
                            className="h-8 font-mono text-xs"
                            required
                          />
                          <Input
                            value={provKeyEnv}
                            onChange={(e) => setProvKeyEnv(e.target.value)}
                            placeholder={t('admin.providers.keyEnvPlaceholder')}
                            className="h-8 font-mono text-xs"
                          />
                        </>
                      )}
                      <Input
                        value={provModels}
                        onChange={(e) => setProvModels(e.target.value)}
                        placeholder={t('admin.providers.modelsPlaceholder')}
                        className="h-8 font-mono text-xs"
                        required
                      />
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2.5">
                      <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2">
                        <Input
                          value={provScope}
                          onChange={(e) => setProvScope(e.target.value)}
                          placeholder={t('admin.providers.scopePlaceholder')}
                          className="h-8 flex-1 font-mono text-xs sm:max-w-xs"
                        />
                        <ModelIconPicker
                          value={provIcon}
                          onChange={setProvIcon}
                          previewModelId={provModels.split(',')[0]?.trim() || provId}
                          className="w-44"
                        />
                      </div>
                      <Button type="submit" size="sm" className="h-8 px-4 text-xs">
                        {t('admin.providers.registerBtn')}
                      </Button>
                    </div>
                  </form>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardHeader className="pb-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <AdminSectionIcon section="providers" badged size="sm" />
                  <div className="min-w-0">
                    <CardTitle className="text-sm">{t('admin.providers.registryTitle', { count: providers.length })}</CardTitle>
                    <CardDescription className="text-xs">{t('admin.providers.registryDesc')}</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <Table fixedLayout className="min-w-[760px]">
                  <colgroup>
                    <col className="w-[36%]" />
                    <col className="w-[22%]" />
                    <col className="w-[20%]" />
                    <col className="w-[22%]" />
                  </colgroup>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t('admin.providers.colProvider')}</TableHead>
                      <TableHead>{t('admin.providers.colScope')}</TableHead>
                      <TableHead>{t('admin.providers.colCreds')}</TableHead>
                      <TableHead className="text-right">{t('admin.providers.colActions')}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {providers.map((p) => {
                      const pr = probeResults[p.provider_id];
                      const isEditingProv = editingProviderId === p.provider_id;
                      const providerModelHint = resolveProviderIconHint(
                        p,
                        isEditingProv ? editProvModels.split(',') : p.models,
                      );
                      return (
                        <TableRow key={p.provider_id}>
                          <TableCell>
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="inline-flex size-6 shrink-0 items-center justify-center rounded-md border border-border/70 bg-muted/40">
                                <ModelIcon
                                  modelId={providerModelHint}
                                  icon={isEditingProv ? editProvIcon || null : p.icon}
                                  className="size-3.5 shrink-0"
                                />
                              </span>
                              <span className="font-mono text-xs font-semibold">{p.provider_id}</span>
                              <Badge variant={p.enabled ? 'success' : 'secondary'} className="font-mono text-[10px] tabular-nums">
                                <StatusBadgeIcon
                                  status={p.enabled ? 'enabled' : 'disabled'}
                                  className="size-3 shrink-0"
                                />
                                {p.enabled ? t('common.enabled') : t('common.disabled')} · v{p.version}
                              </Badge>
                              {p.circuit && (
                                <Badge
                                  variant={
                                    p.circuit.circuit_state === 'open'
                                      ? 'destructive'
                                      : p.circuit.circuit_state === 'half_open'
                                        ? 'warning'
                                        : 'outline'
                                  }
                                  className="font-mono text-[10px] tabular-nums"
                                >
                                  <StatusBadgeIcon
                                    status={
                                      p.circuit.circuit_state === 'open'
                                        ? 'error'
                                        : p.circuit.circuit_state === 'half_open'
                                          ? 'degraded'
                                          : 'healthy'
                                    }
                                    className="size-3 shrink-0"
                                  />
                                  {p.circuit.circuit_state === 'open'
                                    ? `${t('admin.providers.circuitOpen', { failures: p.circuit.consecutive_failures })}${p.circuit.cooldown_remaining_seconds > 0 ? ` · ${t('admin.providers.circuitCooldown', { seconds: Math.ceil(p.circuit.cooldown_remaining_seconds) })}` : ''}`
                                    : p.circuit.circuit_state === 'half_open'
                                      ? t('admin.providers.circuitHalfOpen')
                                      : t('admin.providers.circuitClosed')}
                                </Badge>
                              )}
                            </div>
                            {isEditingProv ? (
                              <div className="mt-1.5 space-y-1.5">
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <Input
                                    value={editProvName}
                                    onChange={(e) => setEditProvName(e.target.value)}
                                    placeholder={t('admin.providers.namePlaceholder')}
                                    className="h-7 min-w-[140px] flex-1 text-xs"
                                  />
                                  <ModelIconPicker
                                    value={editProvIcon}
                                    onChange={setEditProvIcon}
                                    previewModelId={providerModelHint}
                                    compact
                                    className="w-36"
                                  />
                                </div>
                                {p.provider_kind === 'openai_compat' && (
                                  <Input
                                    value={editProvUrl}
                                    onChange={(e) => setEditProvUrl(e.target.value)}
                                    placeholder={t('admin.providers.urlPlaceholder')}
                                    className="h-7 font-mono text-[11px]"
                                  />
                                )}
                              </div>
                            ) : (
                              <>
                                <div className="mt-0.5 text-xs text-muted-foreground">{p.display_name}</div>
                                {p.base_url && (
                                  <div className="mt-0.5 font-mono text-[11px] text-muted-foreground">{p.base_url}</div>
                                )}
                              </>
                            )}
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline" className="font-mono text-[10px]">
                              scope={p.tenant_scope ?? t('common.global')}
                            </Badge>
                            {isEditingProv ? (
                              <Input
                                value={editProvModels}
                                onChange={(e) => setEditProvModels(e.target.value)}
                                placeholder={t('admin.providers.modelsPlaceholder')}
                                className="mt-1 h-7 font-mono text-[11px]"
                              />
                            ) : (
                              <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                                {p.models.join(', ')}
                              </div>
                            )}
                          </TableCell>
                          <TableCell>
                            <div className="space-y-1">
                              {isEditingProv && p.provider_kind === 'openai_compat' ? (
                                <Input
                                  value={editProvKeyEnv}
                                  onChange={(e) => setEditProvKeyEnv(e.target.value)}
                                  placeholder={t('admin.providers.keyEnvPlaceholder')}
                                  className="h-7 font-mono text-[11px]"
                                />
                              ) : (
                                <Badge
                                  variant={
                                    !p.api_key_env_var ? 'secondary' : p.api_key_configured ? 'success' : 'destructive'
                                  }
                                  className="font-mono text-[10px]"
                                >
                                  <StatusBadgeIcon
                                    status={
                                      !p.api_key_env_var
                                        ? 'available'
                                        : p.api_key_configured
                                          ? 'verified'
                                          : 'error'
                                    }
                                    className="size-3 shrink-0"
                                  />
                                  {p.api_key_env_var
                                    ? `${p.api_key_env_var}: ${p.api_key_configured ? t('common.set') : t('common.missing')}`
                                    : t('admin.providers.keyless')}
                                </Badge>
                              )}
                              {pr && (
                                <div
                                  className={cn(
                                    'flex items-start gap-1 break-words font-mono text-[11px] tabular-nums',
                                    pr.reachable ? 'text-emerald-700 dark:text-emerald-400' : 'text-destructive',
                                  )}
                                >
                                  <StatusBadgeIcon
                                    status={pr.reachable ? 'healthy' : 'unhealthy'}
                                    className="mt-0.5 size-3 shrink-0"
                                  />
                                  <span className="min-w-0">
                                    probe: reachable={String(pr.reachable)} status={String(pr.status_code ?? '--')} (
                                    {pr.latency_ms}ms)
                                    {pr.error ? ` · ${pr.error}` : ''}
                                  </span>
                                </div>
                              )}
                            </div>
                          </TableCell>
                          <TableCell className="text-right">
                            <div className="inline-flex flex-wrap justify-end gap-1.5">
                              {isEditingProv ? (
                                <>
                                  <Button
                                    type="button"
                                    size="xs"
                                    disabled={savingProviderId === p.provider_id}
                                    onClick={() => void saveEditProvider(p)}
                                  >
                                    {t('admin.providers.saveBtn')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="xs"
                                    disabled={savingProviderId === p.provider_id}
                                    onClick={() => setEditingProviderId(null)}
                                  >
                                    {t('admin.providers.cancelBtn')}
                                  </Button>
                                </>
                              ) : (
                                <>
                                  <Button
                                    type="button"
                                    variant="outline"
                                    size="xs"
                                    onClick={() => void probeProvider(p.provider_id)}
                                  >
                                    <Activity className="size-3" /> {t('admin.providers.probe')}
                                  </Button>
                                  {pPerms.has('platform:provider:write') && (
                                    <>
                                      <Button
                                        type="button"
                                        variant="outline"
                                        size="xs"
                                        onClick={() => startEditProvider(p)}
                                      >
                                        {t('admin.providers.editBtn')}
                                      </Button>
                                      {p.circuit &&
                                        (p.circuit.circuit_state !== 'closed' || p.circuit.consecutive_failures > 0) && (
                                          <Button
                                            type="button"
                                            variant="outline"
                                            size="xs"
                                            onClick={() => void resetProviderCircuit(p.provider_id)}
                                          >
                                            {t('admin.providers.resetCircuit')}
                                          </Button>
                                        )}
                                      <Button
                                        type="button"
                                        variant="secondary"
                                        size="xs"
                                        onClick={() => void toggleProviderEnabled(p)}
                                      >
                                        {p.enabled ? t('common.disable') : t('common.enable')}
                                      </Button>
                                      <Button
                                        type="button"
                                        variant="destructive"
                                        size="xs"
                                        onClick={() => void deleteProvider(p)}
                                      >
                                        {t('common.delete')}
                                      </Button>
                                    </>
                                  )}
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
                          {t('admin.providers.empty')}
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>

            <Separator />

            <ModelOfferingsPanel
              providers={providers}
              defaultTenantId={sessionInfo.session?.tenantId ?? 'acme'}
              canWrite={pPerms.has('platform:provider:write')}
              csrf={csrf}
              refreshToken={providerRefreshToken}
              onNotice={(msg) => {
                toast.success(msg);
              }}
              onError={(msg) => {
                toast.error(msg);
              }}
            />
          </div>
        )}

        {/* PLATFORM: DYNAMIC RBAC */}
        {tab === 'platform-rbac' && (
          <div className="space-y-5">
            <Card>
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="rbac" badged size="sm" />
                    <div className="min-w-0">
                      <CardTitle className="text-sm">{t('admin.rbac.title')}</CardTitle>
                      <CardDescription className="text-xs">{t('admin.rbac.desc')}</CardDescription>
                    </div>
                  </div>
                  <Badge variant="outline" className="font-mono text-[11px] tabular-nums">
                    v{rbacVersion}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-wrap items-center gap-2">
                  <NativeSelect
                    value={rbacScope}
                    onChange={(e) => setRbacScope(e.target.value as 'platform' | 'tenant')}
                    className="w-56 font-mono text-xs"
                  >
                    <option value="tenant">{t('admin.rbac.scopeTenant')}</option>
                    <option value="platform">{t('admin.rbac.scopePlatform')}</option>
                  </NativeSelect>
                  {rbacScope === 'tenant' && (
                    <Input
                      value={rbacTenantId}
                      onChange={(e) => setRbacTenantId(e.target.value)}
                      className="w-44 font-mono text-xs"
                    />
                  )}
                  <Button type="button" variant="outline" size="sm" onClick={() => void loadRbacPolicy()}>
                    {t('admin.rbac.loadBtn', { version: rbacVersion })}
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
                      placeholder={t('admin.rbac.reasonPlaceholder')}
                      className="flex-1 font-mono text-xs"
                      required
                    />
                    {pPerms.has('platform:rbac:write') && (
                      <Button type="submit">{t('admin.rbac.saveBtn', { version: rbacVersion })}</Button>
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
            <div className="flex flex-wrap items-center gap-2">
              <Input
                value={budgetTenantId}
                onChange={(e) => setBudgetTenantId(e.target.value)}
                className="w-48 font-mono text-xs"
              />
              <Button type="button" variant="outline" size="sm" onClick={() => void loadBudgetReservations()}>
                {t('admin.budget.loadBtn')}
              </Button>
            </div>

            {pPerms.has('platform:budget:recover') && (
              <Card>
                <CardHeader className="pb-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="budget" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.budget.freezeCard')}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent>
                  <form onSubmit={toggleGrantFreeze} className="flex flex-wrap items-center gap-2">
                    <Input
                      value={freezeGrantId}
                      onChange={(e) => setFreezeGrantId(e.target.value)}
                      placeholder={t('admin.budget.grantPlaceholder')}
                      className="w-56 font-mono text-xs"
                      required
                    />
                    <NativeSelect
                      value={freezeFlag ? 'freeze' : 'unfreeze'}
                      onChange={(e) => setFreezeFlag(e.target.value === 'freeze')}
                      className="w-60 font-mono text-xs"
                    >
                      <option value="unfreeze">{t('admin.budget.unfreezeOpt')}</option>
                      <option value="freeze">{t('admin.budget.freezeOpt')}</option>
                    </NativeSelect>
                    <Button type="submit" variant="secondary">
                      {t('admin.budget.applyBtn')}
                    </Button>
                  </form>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardHeader className="pb-3">
                <div className="flex min-w-0 items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="budget" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.budget.title')}</CardTitle>
                  </div>
                  <Badge variant="secondary" className="font-mono text-[11px] tabular-nums">
                    {reservations.length}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <Table fixedLayout className="min-w-[680px]">
                  <colgroup>
                    <col className="w-[30%]" />
                    <col className="w-[16%]" />
                    <col className="w-[18%]" />
                    <col className="w-[36%]" />
                  </colgroup>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t('admin.budget.colTurn')}</TableHead>
                      <TableHead>{t('admin.budget.colState')}</TableHead>
                      <TableHead>{t('admin.budget.colReserved')}</TableHead>
                      <TableHead>{t('admin.budget.colExec')}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {reservations.map((r) => (
                      <TableRow key={r.turn_id}>
                        <TableCell className="font-mono text-xs">
                          <div className="truncate font-medium">{r.turn_id}</div>
                          <div className="truncate text-muted-foreground">{r.grant_id}</div>
                        </TableCell>
                        <TableCell>
                          <Badge variant="warning" className="font-mono text-[10px]">
                            <StatusBadgeIcon
                              status={r.state === 'reserved' ? 'pending' : r.state}
                              className="size-3 shrink-0"
                            />
                            {r.state}
                          </Badge>
                        </TableCell>
                        <TableCell className="font-mono text-xs tabular-nums">{r.reserved_tokens} tok</TableCell>
                        <TableCell className="truncate font-mono text-xs text-muted-foreground tabular-nums">
                          {r.execution_id} · epoch={r.owner_epoch}
                        </TableCell>
                      </TableRow>
                    ))}
                    {reservations.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                          {t('admin.budget.empty', { tenant: budgetTenantId })}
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
            {platformHealth && (
              <Card>
                <CardHeader className="pb-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="security" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.audit.healthCard')}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent>
                  <pre className="max-h-48 overflow-auto rounded-lg border bg-muted/40 p-3 font-mono text-[11px]">
                    {JSON.stringify(platformHealth, null, 2)}
                  </pre>
                </CardContent>
              </Card>
            )}
            <Card>
              <CardHeader className="pb-3">
                <div className="flex min-w-0 items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="audit" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.audit.title')}</CardTitle>
                  </div>
                  <Badge variant="secondary" className="font-mono text-[11px] tabular-nums">
                    {platformAudit.length}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <Table fixedLayout className="min-w-[700px]">
                  <colgroup>
                    <col className="w-[72px]" />
                    <col className="w-[24%]" />
                    <col className="w-[20%]" />
                    <col className="w-[26%]" />
                    <col className="w-[20%]" />
                  </colgroup>
                  <TableHeader>
                    <TableRow>
                      <TableHead>#</TableHead>
                      <TableHead>{t('admin.audit.colAction')}</TableHead>
                      <TableHead>{t('admin.audit.colActor')}</TableHead>
                      <TableHead>{t('admin.audit.colDigest')}</TableHead>
                      <TableHead>{t('admin.audit.colTime')}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {platformAudit.map((ev) => (
                      <TableRow key={ev.event_id}>
                        <TableCell className="font-mono text-xs tabular-nums">{ev.seq}</TableCell>
                        <TableCell>
                          <Badge variant="outline" className="max-w-full truncate font-mono text-[11px]">
                            {ev.action}
                          </Badge>
                        </TableCell>
                        <TableCell className="truncate font-mono text-xs">{ev.actor_principal_id}</TableCell>
                        <TableCell className="truncate font-mono text-[11px] text-muted-foreground">
                          {ev.event_digest}
                        </TableCell>
                        <TableCell className="truncate font-mono text-[11px] text-muted-foreground tabular-nums">{ev.created_at}</TableCell>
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
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '授权总数' : 'Total Grants'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums">{grants.length}</div>
                </CardContent>
              </Card>
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '生效中' : 'Active Grants'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">{activeGrantCount}</div>
                </CardContent>
              </Card>
              <Card className="col-span-2 gap-0 py-0 shadow-none sm:col-span-1">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '累计已用 Token' : 'Total Used Tokens'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums">
                    {formatCompactTokens(grants.reduce((acc, g) => acc + (g.used_tokens ?? 0), 0))}
                  </div>
                </CardContent>
              </Card>
            </div>
            {(!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
              <Card>
                <CardHeader className="pb-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="grants" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.grants.issueCard')}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                    <span className="text-muted-foreground">
                      {locale === 'zh-CN' ? '预算预设：' : 'Presets:'}
                    </span>
                    {[
                      {
                        label: locale === 'zh-CN' ? '基础问答 (32K / 4K)' : 'Basic Q&A (32K / 4K)',
                        budget: 32000,
                        perCall: 4096,
                      },
                      {
                        label: locale === 'zh-CN' ? '自主工具 (200K / 16K)' : 'Autonomous Tools (200K / 16K)',
                        budget: 200000,
                        perCall: 16384,
                      },
                      {
                        label: locale === 'zh-CN' ? '复杂交付/长推理 (1M / 32K)' : 'Complex / Reasoning (1M / 32K)',
                        budget: 1000000,
                        perCall: 32768,
                      },
                    ].map((preset) => (
                      <Button
                        key={preset.budget}
                        type="button"
                        variant="outline"
                        size="sm"
                        className="h-6 px-2 text-[11px]"
                        onClick={() => {
                          setGrantFormBudget(preset.budget);
                          setGrantFormMaxPerCall(preset.perCall);
                        }}
                      >
                        {preset.label}
                      </Button>
                    ))}
                  </div>
                  <form onSubmit={issueGrant} className="grid grid-cols-1 gap-2.5 sm:grid-cols-6">
                    <Input
                      value={grantFormId}
                      onChange={(e) => setGrantFormId(e.target.value)}
                      placeholder={t('admin.grants.idPlaceholder')}
                      className="h-8 font-mono text-xs"
                      required
                    />
                    <Input
                      value={grantFormModels}
                      onChange={(e) => setGrantFormModels(e.target.value)}
                      placeholder={t('admin.grants.modelsPlaceholder')}
                      className="h-8 font-mono text-xs"
                      required
                    />
                    <Input
                      type="number"
                      min={1}
                      value={grantFormBudget}
                      onChange={(e) => setGrantFormBudget(Number(e.target.value))}
                      placeholder={locale === 'zh-CN' ? '总预算 Token' : 'Total budget'}
                      title={locale === 'zh-CN' ? '总预算 Token 上限 (budget_token_limit)' : 'Total token budget (budget_token_limit)'}
                      className="h-8 font-mono text-xs"
                    />
                    <Input
                      type="number"
                      min={1}
                      max={32768}
                      value={grantFormMaxPerCall}
                      onChange={(e) => setGrantFormMaxPerCall(Number(e.target.value))}
                      placeholder={locale === 'zh-CN' ? '单次输出上限' : 'Max per call'}
                      title={locale === 'zh-CN' ? '单次调用输出上限 (max_tokens_per_call)' : 'Max output tokens per call'}
                      className="h-8 font-mono text-xs"
                    />
                    <Input
                      value={grantFormPrincipal}
                      onChange={(e) => setGrantFormPrincipal(e.target.value)}
                      placeholder={t('admin.grants.principalPlaceholder')}
                      className="h-8 font-mono text-xs"
                    />
                    <Button type="submit" size="sm" className="h-8 text-xs">{t('admin.grants.issueBtn')}</Button>
                  </form>
                  {(grantFormBudget < 16000 || grantFormMaxPerCall < 2048 || grantFormMaxPerCall > grantFormBudget) && (
                    <div className="rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-700 dark:text-amber-300">
                      {grantFormMaxPerCall > grantFormBudget
                        ? (locale === 'zh-CN'
                            ? '单次输出上限超过总预算，提交时将自动封顶为总预算。'
                            : 'Max per-call output exceeds total budget and will be capped to total budget.')
                        : (locale === 'zh-CN'
                            ? '当前预算配置偏低（自主工具模式首轮系统提示词与工具定义约消耗 3,000–4,500 tokens）。建议总预算 ≥ 64,000 且单次输出 ≥ 4,096，避免首轮即触发预算熔断或输出截断。'
                            : 'Budget is low for autonomous tooling (initial system prompt + tool schemas alone consume ~3,000–4,500 tokens). Recommend total budget >= 64,000 and max per call >= 4,096.')}
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
            <Card>
              <CardHeader className="pb-3">
                <div className="flex min-w-0 items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="grants" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.tab.grants')}</CardTitle>
                  </div>
                  <Badge variant="secondary" className="font-mono text-[11px] tabular-nums">
                    {grants.length}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <Table fixedLayout className="min-w-[680px]">
                  <colgroup>
                    <col className="w-[26%]" />
                    <col className="w-[30%]" />
                    <col className="w-[28%]" />
                    <col className="w-[16%]" />
                  </colgroup>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t('admin.grants.colGrant')}</TableHead>
                      <TableHead>{t('admin.grants.colModels')}</TableHead>
                      <TableHead>{t('admin.grants.colUsage')}</TableHead>
                      <TableHead className="text-right">{t('admin.grants.colAction')}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {grants.map((g) => (
                      <TableRow key={g.grant_id}>
                        <TableCell>
                          <div className="flex flex-wrap items-center gap-1.5 font-mono text-xs font-semibold">
                            <span className="min-w-0 truncate">{g.grant_id}</span>
                            {g.revoked ? (
                              <Badge variant="destructive" className="text-[10px]">
                                <StatusBadgeIcon status="revoked" className="size-3 shrink-0" />
                                {t('common.revoked')}
                              </Badge>
                            ) : !g.budget_frozen ? (
                              <Badge variant="success" className="text-[10px]">
                                <StatusBadgeIcon status="active" className="size-3 shrink-0" />
                                {t('common.active')}
                              </Badge>
                            ) : null}
                            {g.budget_frozen && (
                              <Badge variant="warning" className="text-[10px]">
                                <StatusBadgeIcon status="frozen" className="size-3 shrink-0" />
                                {t('common.frozen')}
                              </Badge>
                            )}
                          </div>
                          <div className="truncate font-mono text-[11px] text-muted-foreground">{g.principal_id}</div>
                        </TableCell>
                        <TableCell>
                          <div className="flex min-w-0 flex-wrap gap-1">
                            {g.allowed_models.map((modelId, idx) => (
                              <Badge
                                key={`${modelId}-${idx}`}
                                variant="outline"
                                className="max-w-full gap-1.5 font-mono text-[11px] font-normal [&>svg]:size-3.5"
                              >
                                <ModelIcon modelId={modelId} className="size-3.5 shrink-0" />
                                <span className="truncate">{modelId}</span>
                              </Badge>
                            ))}
                          </div>
                        </TableCell>
                        <TableCell>
                          {(() => {
                            const used = g.used_tokens ?? 0;
                            const limit = Math.max(1, g.budget_token_limit);
                            const pct = Math.min(100, Math.round((used / limit) * 100));
                            return (
                              <div className="w-full max-w-44 space-y-1">
                                <div className="flex items-center justify-between font-mono text-[11px] tabular-nums">
                                  <span>{formatCompactTokens(used)} / {formatCompactTokens(g.budget_token_limit)}</span>
                                  <span className="text-muted-foreground">{pct}%</span>
                                </div>
                                <Progress
                                  value={pct}
                                  className="h-1.5"
                                  indicatorClassName={
                                    pct >= 90 ? 'bg-destructive' : pct >= 70 ? 'bg-amber-500' : 'bg-emerald-500'
                                  }
                                />
                              </div>
                            );
                          })()}
                        </TableCell>
                        <TableCell className="text-right">
                          {!g.revoked && (!sessionInfo.rbacEnabled || tPerms.has('agent:grant:write')) && (
                            <Button
                              type="button"
                              variant="destructive"
                              size="xs"
                              onClick={() => void revokeGrant(g.grant_id)}
                            >
                              {t('admin.grants.revoke')}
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
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '模块总数' : 'Total Modules'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums">{modules.length}</div>
                </CardContent>
              </Card>
              <Card className="gap-0 py-0 shadow-none">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '已准入活跃' : 'Admitted Active'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">{activeModuleCount}</div>
                </CardContent>
              </Card>
              <Card className="col-span-2 gap-0 py-0 shadow-none sm:col-span-1">
                <CardContent className="px-4 py-3.5">
                  <div className="text-[11px] text-muted-foreground">{locale === 'zh-CN' ? '未活跃 / 停用' : 'Inactive / Revoked'}</div>
                  <div className="mt-1 text-xl font-semibold tabular-nums text-muted-foreground">{modules.length - activeModuleCount}</div>
                </CardContent>
              </Card>
            </div>
            <div className="grid grid-cols-[minmax(0,1fr)] gap-3.5 md:grid-cols-[repeat(2,minmax(0,1fr))]">
              {modules.map((m) => {
                const modKey = m.module_dir || m.module_id;
                return (
                  <Card key={modKey} className="min-w-0 overflow-hidden">
                    <CardHeader className="pb-2">
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex min-w-0 items-center gap-2.5">
                          <GovernedModuleIcon moduleId={modKey} badged size="sm" />
                          <CardTitle className="min-w-0 truncate font-mono text-sm">{modKey}</CardTitle>
                        </div>
                        <Badge
                          variant={
                            m.state === 'active'
                              ? 'success'
                              : m.state === 'deprecated'
                                ? 'warning'
                                : m.state === 'revoked'
                                  ? 'destructive'
                                  : 'secondary'
                          }
                          className="shrink-0 font-mono text-[11px]"
                        >
                          <StatusBadgeIcon
                            status={m.state === 'deprecated' ? 'warning' : m.state}
                            className="size-3 shrink-0"
                          />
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
                          {t('admin.modules.admit')}
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          size="xs"
                          onClick={() => void runModuleAction(modKey, 'deprecate')}
                        >
                          {t('admin.modules.deprecate')}
                        </Button>
                        <Button
                          type="button"
                          variant="destructive"
                          size="xs"
                          onClick={() => void runModuleAction(modKey, 'revoke')}
                        >
                          {t('admin.modules.revoke')}
                        </Button>
                      </CardContent>
                    )}
                  </Card>
                );
              })}
            </div>
            <ExternalMcpServersPanel
              csrf={csrf}
              canManage={!sessionInfo.rbacEnabled || tPerms.has('module:manage')}
            />
          </div>
        )}

        {/* PLATFORM: TENANT CAPABILITY ENTITLEMENTS */}
        {tab === 'platform-capabilities' && (
          <PlatformEntitlementsPanel
            csrf={csrf}
            canWrite={pPerms.has('platform:capability:write')}
            tenantOptions={tenants.map((item) => ({
              tenant_id: item.tenant_id,
              display_name: item.display_name,
              state: item.state,
            }))}
            defaultTenantId={sessionInfo.session?.tenantId ?? 'acme'}
          />
        )}

        {/* TENANT: DECLARATIVE SKILLS & EXTENSIONS AUTHORING */}
        {tab === 'tenant-capabilities' && (
          <TenantCapabilitiesPanel
            tenantId={sessionInfo.session?.tenantId ?? ''}
            csrf={csrf}
            canManage={!sessionInfo.rbacEnabled || tPerms.has('capability:manage')}
          />
        )}

        {/* TENANT: SANDBOX CONNECTIONS */}
        {tab === 'tenant-sandboxes' && (
          <TenantSandboxConnectionsPanel
            csrf={csrf}
            canManage={!sessionInfo.rbacEnabled || tPerms.has('sandbox:provider:manage')}
          />
        )}

        {/* TENANT: PREVIEW & EXTERNAL STORAGE GOVERNANCE */}
        {tab === 'tenant-preview' && (
          <div className="space-y-5">
            <PreviewPolicyCard
              csrf={csrf}
              canManage={
                !sessionInfo.rbacEnabled ||
                tPerms.has('capability:manage') ||
                tPerms.has('sandbox:provider:manage') ||
                tPerms.has('application:manage')
              }
            />
            <StorageConnectionsPanel
              csrf={csrf}
              canManage={
                !sessionInfo.rbacEnabled ||
                tPerms.has('capability:manage') ||
                tPerms.has('sandbox:provider:manage') ||
                tPerms.has('application:manage')
              }
            />
          </div>
        )}

        {/* TENANT: APPLICATIONS */}
        {tab === 'tenant-applications' && (
          <TenantApplicationsPanel
            csrf={csrf}
            canManage={!sessionInfo.rbacEnabled || tPerms.has('application:manage')}
          />
        )}

        {/* TENANT: AUDIT */}
        {tab === 'tenant-audit' && (
          <div className="space-y-5">
            <div className="flex flex-wrap gap-3">
              <Button type="button" onClick={() => void exportSnapshot('agent')}>
                <Download className="size-4" /> {t('admin.snapshots.exportAgent')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void exportSnapshot('modules')}>
                <Download className="size-4" /> {t('admin.snapshots.exportModules')}
              </Button>
            </div>
            {snapshotPreview && (
              <Card>
                <CardHeader className="pb-2">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AdminSectionIcon section="audit" badged size="sm" />
                    <CardTitle className="text-sm">{t('admin.snapshots.title')}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent>
                  <pre className="max-h-96 overflow-auto rounded-lg border bg-muted/40 p-3.5 font-mono text-[11px]">
                    {snapshotPreview}
                  </pre>
                </CardContent>
              </Card>
            )}
          </div>
        )}
          </div>
        </div>
      </SidebarInset>
    </div>
  );
}
