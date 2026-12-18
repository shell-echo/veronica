'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Layers, Plus, RefreshCw, Route, ShieldAlert, ShieldCheck, SlidersHorizontal } from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { NativeSelect } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

export interface ModelRoleRecord {
  role_id: string;
  display_name: string;
  description: string;
  default_input_modalities: string[];
  default_output_modalities: string[];
  allowed_completion_modes: string[];
  default_usage_dimension: string;
  default_allow_tool_calls: boolean;
  require_structured_output: boolean;
  builtin: boolean;
  enabled: boolean;
  version: number;
  metadata: Record<string, unknown>;
}

export interface ModelOfferingRecord {
  offering_id: string;
  provider_id: string;
  model_id: string;
  display_name: string;
  model_role: string;
  input_modalities: string[];
  output_modalities: string[];
  completion_mode: string;
  usage_dimension: string;
  context_window: number;
  priority: number;
  allow_tool_calls: boolean;
  tenant_scope: string | null;
  enabled: boolean;
  version: number;
  metadata: Record<string, unknown>;
}

interface ProviderOption {
  provider_id: string;
  display_name: string;
  enabled: boolean;
}

interface ResolutionResult {
  matched: boolean;
  tenant_id: string;
  model_role: string;
  reason: string;
  selected: ModelOfferingRecord | null;
  provider: {
    provider_id: string;
    display_name: string;
    provider_kind: string;
    tenant_scope: string | null;
    api_key_configured?: boolean;
  } | null;
  effective_guardrails: {
    allow_tool_calls: boolean;
    require_structured_output: boolean;
    completion_mode: string;
    usage_dimension: string;
    model_role: string;
  } | null;
  fallbacks: Array<{
    offering: ModelOfferingRecord;
    provider: {
      provider_id: string;
      display_name: string;
      provider_kind: string;
      tenant_scope: string | null;
    };
  }>;
  rejected_candidates: Array<{
    offering_id: string;
    model_id: string;
    reason: string;
  }>;
}

function parseCsvTokens(raw: string): string[] {
  return raw
    .split(',')
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
}

function parseNonNegativeInt(raw: string, fallback: number): number {
  const trimmed = raw.trim();
  if (!trimmed) return fallback;
  const parsed = Number.parseInt(trimmed, 10);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : fallback;
}

function parsePositiveInt(raw: string, fallback: number): number {
  const trimmed = raw.trim();
  if (!trimmed) return fallback;
  const parsed = Number.parseInt(trimmed, 10);
  return Number.isFinite(parsed) && parsed >= 1 ? parsed : fallback;
}

type SubTab = 'offerings' | 'roles' | 'resolver';

export function ModelOfferingsPanel({
  providers,
  defaultTenantId,
  canWrite,
  csrf,
  refreshToken = 0,
  onNotice,
  onError,
}: {
  providers: ProviderOption[];
  defaultTenantId: string;
  canWrite: boolean;
  csrf: string;
  refreshToken?: number;
  onNotice: (msg: string) => void;
  onError: (msg: string) => void;
}) {
  const { t } = useI18n();
  const [subTab, setSubTab] = useState<SubTab>('offerings');
  const [roles, setRoles] = useState<ModelRoleRecord[]>([]);
  const [offerings, setOfferings] = useState<ModelOfferingRecord[]>([]);

  // Offering creation form
  const [offId, setOffId] = useState('');
  const [offProviderId, setOffProviderId] = useState('');
  const [offModelId, setOffModelId] = useState('');
  const [offDisplayName, setOffDisplayName] = useState('');
  const [offRole, setOffRole] = useState('text_chat');
  const [offInMods, setOffInMods] = useState('text');
  const [offOutMods, setOffOutMods] = useState('text,tool_call');
  const [offMode, setOffMode] = useState('sync');
  const [offUsage, setOffUsage] = useState('tokens');
  const [offCtx, setOffCtx] = useState('128000');
  const [offPriority, setOffPriority] = useState('100');
  const [offScope, setOffScope] = useState('');
  const [offAllowTools, setOffAllowTools] = useState(true);

  // Custom role creation form
  const [roleId, setRoleId] = useState('');
  const [roleName, setRoleName] = useState('');
  const [roleDesc, setRoleDesc] = useState('');
  const [roleInMods, setRoleInMods] = useState('text');
  const [roleOutMods, setRoleOutMods] = useState('text');
  const [roleModes, setRoleModes] = useState('sync,async_job');
  const [roleUsage, setRoleUsage] = useState('tokens');
  const [roleAllowTools, setRoleAllowTools] = useState(true);
  const [roleRequireStruct, setRoleRequireStruct] = useState(false);

  // Inline edit state for model offerings
  const [editingOfferingId, setEditingOfferingId] = useState<string | null>(null);
  const [editDisplayName, setEditDisplayName] = useState('');
  const [editPriority, setEditPriority] = useState('100');
  const [editInMods, setEditInMods] = useState('');
  const [editOutMods, setEditOutMods] = useState('');
  const [editAllowTools, setEditAllowTools] = useState(true);

  // Resolver simulator state
  const [resTenant, setResTenant] = useState(defaultTenantId || 'acme');
  const [resRole, setResRole] = useState('text_chat');
  const [resExplicit, setResExplicit] = useState('');
  const [resAllowed, setResAllowed] = useState('');
  const [resReqIn, setResReqIn] = useState('');
  const [resReqOut, setResReqOut] = useState('');
  const [resReqMode, setResReqMode] = useState('');
  const [resolution, setResolution] = useState<ResolutionResult | null>(null);

  const roleById = useMemo(() => {
    const map = new Map<string, ModelRoleRecord>();
    for (const r of roles) map.set(r.role_id, r);
    return map;
  }, [roles]);

  const onErrorRef = useRef(onError);
  useEffect(() => {
    onErrorRef.current = onError;
  }, [onError]);

  const loadAll = useCallback(async () => {
    const [rolesRes, offRes] = await Promise.all([
      apiJson<{ items?: ModelRoleRecord[] }>('/api/platform/model-roles'),
      apiJson<{ items?: ModelOfferingRecord[] }>('/api/platform/model-offerings'),
    ]);
    if (rolesRes.ok) {
      const nextRoles = rolesRes.data.items ?? [];
      setRoles(nextRoles);
      if (nextRoles.length > 0) {
        setOffRole((cur) => (nextRoles.some((r) => r.role_id === cur) ? cur : nextRoles[0].role_id));
        setResRole((cur) => (nextRoles.some((r) => r.role_id === cur) ? cur : nextRoles[0].role_id));
      }
    } else {
      onErrorRef.current(rolesRes.error ?? `load-model-roles-failed (${rolesRes.status})`);
    }
    if (offRes.ok) {
      setOfferings(offRes.data.items ?? []);
    } else {
      onErrorRef.current(offRes.error ?? `load-model-offerings-failed (${offRes.status})`);
    }
  }, []);

  useEffect(() => {
    void loadAll();
    setResolution(null);
  }, [loadAll, refreshToken]);

  useEffect(() => {
    setOffProviderId((cur) => {
      if (cur && providers.some((p) => p.provider_id === cur)) return cur;
      return providers[0]?.provider_id ?? '';
    });
  }, [providers]);

  function applyRoleDefaults(nextRoleId: string) {
    setOffRole(nextRoleId);
    const rec = roleById.get(nextRoleId);
    if (!rec) return;
    setOffInMods(rec.default_input_modalities.join(','));
    setOffOutMods(rec.default_output_modalities.join(','));
    setOffMode(rec.allowed_completion_modes[0] ?? 'sync');
    setOffUsage(rec.default_usage_dimension);
    setOffAllowTools(rec.default_allow_tool_calls);
  }

  async function handleCreateOffering(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiJson<{ offering?: ModelOfferingRecord; error?: string }>('/api/platform/model-offerings', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        offering_id: offId.trim(),
        provider_id: offProviderId.trim(),
        model_id: offModelId.trim(),
        display_name: offDisplayName.trim(),
        model_role: offRole,
        input_modalities: parseCsvTokens(offInMods),
        output_modalities: parseCsvTokens(offOutMods),
        completion_mode: offMode.trim().toLowerCase(),
        usage_dimension: offUsage.trim().toLowerCase(),
        context_window: parsePositiveInt(offCtx, 128000),
        priority: parseNonNegativeInt(offPriority, 100),
        allow_tool_calls: offAllowTools,
        tenant_scope: offScope.trim() || null,
        enabled: true,
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'create-model-offering-failed');
      return;
    }
    onNotice(t('admin.offerings.createdNotice', { id: offId.trim() }));
    setOffId('');
    setOffModelId('');
    setOffDisplayName('');
    setOffScope('');
    setResolution(null);
    await loadAll();
  }

  function startEditOffering(off: ModelOfferingRecord) {
    setEditingOfferingId(off.offering_id);
    setEditDisplayName(off.display_name);
    setEditPriority(String(off.priority));
    setEditInMods(off.input_modalities.join(','));
    setEditOutMods(off.output_modalities.join(','));
    setEditAllowTools(off.allow_tool_calls);
  }

  async function saveEditOffering(off: ModelOfferingRecord) {
    const res = await apiJson<{ offering?: ModelOfferingRecord }>(
      `/api/platform/model-offerings/${encodeURIComponent(off.offering_id)}`,
      {
        method: 'PATCH',
        csrfToken: csrf,
        body: {
          expected_version: off.version,
          display_name: editDisplayName.trim(),
          priority: parseNonNegativeInt(editPriority, off.priority),
          input_modalities: parseCsvTokens(editInMods),
          output_modalities: parseCsvTokens(editOutMods),
          allow_tool_calls: editAllowTools,
          reason: 'admin-edit-offering',
        },
      },
    );
    if (!res.ok) {
      onError(res.error ?? 'update-model-offering-failed');
      return;
    }
    setEditingOfferingId(null);
    setResolution(null);
    onNotice(t('admin.offerings.updatedNotice', { id: off.offering_id, version: off.version + 1 }));
    await loadAll();
  }

  async function toggleOfferingEnabled(off: ModelOfferingRecord) {
    const res = await apiJson<{ offering?: ModelOfferingRecord }>(`/api/platform/model-offerings/${encodeURIComponent(off.offering_id)}`, {
      method: 'PATCH',
      csrfToken: csrf,
      body: {
        expected_version: off.version,
        enabled: !off.enabled,
        reason: 'admin-toggle-offering',
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'update-model-offering-failed');
      return;
    }
    onNotice(t('admin.offerings.updatedNotice', { id: off.offering_id, version: off.version + 1 }));
    setResolution(null);
    await loadAll();
  }

  async function deleteOffering(off: ModelOfferingRecord) {
    const res = await apiJson(`/api/platform/model-offerings/${encodeURIComponent(off.offering_id)}`, {
      method: 'DELETE',
      csrfToken: csrf,
      body: {
        expected_version: off.version,
        reason: 'admin-delete-offering',
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'delete-model-offering-failed');
      return;
    }
    onNotice(t('admin.offerings.deletedNotice', { id: off.offering_id }));
    setResolution(null);
    await loadAll();
  }

  async function handleCreateRole(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiJson<{ role?: ModelRoleRecord }>('/api/platform/model-roles', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        role_id: roleId.trim().toLowerCase(),
        display_name: roleName.trim(),
        description: roleDesc.trim(),
        default_input_modalities: parseCsvTokens(roleInMods),
        default_output_modalities: parseCsvTokens(roleOutMods),
        allowed_completion_modes: parseCsvTokens(roleModes),
        default_usage_dimension: roleUsage.trim().toLowerCase(),
        default_allow_tool_calls: roleAllowTools,
        require_structured_output: roleRequireStruct,
        enabled: true,
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'create-model-role-failed');
      return;
    }
    onNotice(t('admin.offerings.roleCreatedNotice', { id: roleId.trim().toLowerCase() }));
    setRoleId('');
    setRoleName('');
    setRoleDesc('');
    setResolution(null);
    await loadAll();
  }

  async function toggleRoleEnabled(role: ModelRoleRecord) {
    const res = await apiJson(`/api/platform/model-roles/${encodeURIComponent(role.role_id)}`, {
      method: 'PATCH',
      csrfToken: csrf,
      body: {
        expected_version: role.version,
        enabled: !role.enabled,
        reason: 'admin-toggle-role',
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'update-model-role-failed');
      return;
    }
    onNotice(t('admin.offerings.roleUpdatedNotice', { id: role.role_id, version: role.version + 1 }));
    setResolution(null);
    await loadAll();
  }

  async function deleteRole(role: ModelRoleRecord) {
    const res = await apiJson(`/api/platform/model-roles/${encodeURIComponent(role.role_id)}`, {
      method: 'DELETE',
      csrfToken: csrf,
      body: {
        expected_version: role.version,
        reason: 'admin-delete-custom-role',
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'delete-model-role-failed');
      return;
    }
    onNotice(t('admin.offerings.roleDeletedNotice', { id: role.role_id }));
    setResolution(null);
    await loadAll();
  }

  async function handleSimulateResolve(e: React.FormEvent) {
    e.preventDefault();
    const payload: Record<string, unknown> = {
      tenant_id: resTenant.trim() || 'acme',
      model_role: resRole,
    };
    if (resExplicit.trim()) payload.explicit_model = resExplicit.trim();
    const allowedList = resAllowed
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    if (allowedList.length > 0) payload.allowed_models = allowedList;
    const reqInList = parseCsvTokens(resReqIn);
    if (reqInList.length > 0) payload.required_input_modalities = reqInList;
    const reqOutList = parseCsvTokens(resReqOut);
    if (reqOutList.length > 0) payload.required_output_modalities = reqOutList;
    if (resReqMode.trim()) payload.required_completion_mode = resReqMode.trim().toLowerCase();

    const res = await apiJson<{ resolution?: ResolutionResult }>('/api/platform/model-offerings/resolve', {
      method: 'POST',
      csrfToken: csrf,
      body: payload,
    });
    if (!res.ok) {
      onError(res.error ?? 'resolve-model-offering-failed');
      return;
    }
    setResolution(res.data.resolution ?? null);
  }

  const selectedRoleSpec = roleById.get(offRole);

  return (
    <div className="space-y-4 pt-2">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold tracking-tight">{t('admin.offerings.sectionTitle')}</h3>
          <p className="text-xs text-muted-foreground">{t('admin.offerings.sectionDesc')}</p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={() => void loadAll()}>
          <RefreshCw className="size-3.5" /> {t('common.refresh')}
        </Button>
      </div>

      {/* Sub-navigation tabs */}
      <div className="flex flex-wrap gap-1.5 border-b border-border pb-2">
        <Button
          type="button"
          size="sm"
          variant={subTab === 'offerings' ? 'default' : 'ghost'}
          onClick={() => setSubTab('offerings')}
        >
          <Layers className="size-3.5" />
          {t('admin.offerings.tabOfferings', { count: offerings.length })}
        </Button>
        <Button
          type="button"
          size="sm"
          variant={subTab === 'roles' ? 'default' : 'ghost'}
          onClick={() => setSubTab('roles')}
        >
          <SlidersHorizontal className="size-3.5" />
          {t('admin.offerings.tabRoles', { count: roles.length })}
        </Button>
        <Button
          type="button"
          size="sm"
          variant={subTab === 'resolver' ? 'default' : 'ghost'}
          onClick={() => setSubTab('resolver')}
        >
          <Route className="size-3.5" />
          {t('admin.offerings.tabResolver')}
        </Button>
      </div>

      {/* SUB-TAB 1: MODEL OFFERINGS */}
      {subTab === 'offerings' && (
        <div className="space-y-4">
          {canWrite && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">{t('admin.offerings.registerCard')}</CardTitle>
              </CardHeader>
              <CardContent>
                {providers.length === 0 ? (
                  <p className="text-xs text-muted-foreground">{t('admin.offerings.noProvidersHint')}</p>
                ) : (
                  <form onSubmit={handleCreateOffering} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <Input
                      value={offId}
                      onChange={(e) => setOffId(e.target.value)}
                      placeholder={t('admin.offerings.idPlaceholder')}
                      className="font-mono text-xs"
                      required
                    />
                    <NativeSelect
                      value={offProviderId}
                      onChange={(e) => setOffProviderId(e.target.value)}
                      className="font-mono text-xs"
                    >
                      {providers.map((p) => (
                        <option key={p.provider_id} value={p.provider_id}>
                          {p.provider_id} ({p.display_name})
                        </option>
                      ))}
                    </NativeSelect>
                    <Input
                      value={offModelId}
                      onChange={(e) => setOffModelId(e.target.value)}
                      placeholder={t('admin.offerings.modelPlaceholder')}
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      value={offDisplayName}
                      onChange={(e) => setOffDisplayName(e.target.value)}
                      placeholder={t('admin.offerings.namePlaceholder')}
                      required
                    />
                    <NativeSelect
                      value={offRole}
                      onChange={(e) => applyRoleDefaults(e.target.value)}
                      className="font-mono text-xs"
                    >
                      {roles.map((r) => (
                        <option key={r.role_id} value={r.role_id}>
                          {r.role_id} · {r.display_name}
                        </option>
                      ))}
                    </NativeSelect>
                    <Input
                      value={offInMods}
                      onChange={(e) => setOffInMods(e.target.value)}
                      placeholder={t('admin.offerings.inModPlaceholder')}
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      value={offOutMods}
                      onChange={(e) => setOffOutMods(e.target.value)}
                      placeholder={t('admin.offerings.outModPlaceholder')}
                      className="font-mono text-xs"
                      required
                    />
                    {selectedRoleSpec && selectedRoleSpec.allowed_completion_modes.length > 0 ? (
                      <NativeSelect
                        value={offMode}
                        onChange={(e) => setOffMode(e.target.value)}
                        className="font-mono text-xs"
                      >
                        {selectedRoleSpec.allowed_completion_modes.map((m) => (
                          <option key={m} value={m}>
                            mode={m}
                          </option>
                        ))}
                      </NativeSelect>
                    ) : (
                      <Input
                        value={offMode}
                        onChange={(e) => setOffMode(e.target.value)}
                        placeholder={t('admin.offerings.modePlaceholder')}
                        className="font-mono text-xs"
                        required
                      />
                    )}
                    <Input
                      value={offUsage}
                      onChange={(e) => setOffUsage(e.target.value)}
                      placeholder={t('admin.offerings.usagePlaceholder')}
                      className="font-mono text-xs"
                      required
                    />
                    <Input
                      type="number"
                      min={1}
                      value={offCtx}
                      onChange={(e) => setOffCtx(e.target.value)}
                      placeholder={t('admin.offerings.ctxPlaceholder')}
                      className="font-mono text-xs"
                    />
                    <Input
                      type="number"
                      min={0}
                      value={offPriority}
                      onChange={(e) => setOffPriority(e.target.value)}
                      placeholder={t('admin.offerings.priorityPlaceholder')}
                      className="font-mono text-xs"
                    />
                    <Input
                      value={offScope}
                      onChange={(e) => setOffScope(e.target.value)}
                      placeholder={t('admin.offerings.scopePlaceholder')}
                      className="font-mono text-xs"
                    />
                    <label className="flex items-center gap-2 text-xs text-muted-foreground sm:col-span-2">
                      <input
                        type="checkbox"
                        checked={offAllowTools}
                        onChange={(e) => setOffAllowTools(e.target.checked)}
                        className="size-3.5 rounded border-input accent-primary"
                      />
                      {t('admin.offerings.allowToolsLabel')}
                    </label>
                    <Button type="submit">
                      <Plus className="size-3.5" /> {t('admin.offerings.registerBtn')}
                    </Button>
                  </form>
                )}
              </CardContent>
            </Card>
          )}

          <Card>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>{t('admin.offerings.colOffering')}</TableHead>
                    <TableHead>{t('admin.offerings.colRole')}</TableHead>
                    <TableHead>{t('admin.offerings.colPolicy')}</TableHead>
                    <TableHead className="text-right">{t('admin.offerings.colActions')}</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {offerings.map((off) => {
                    const rSpec = roleById.get(off.model_role);
                    const effTools = Boolean(off.allow_tool_calls && (rSpec?.default_allow_tool_calls ?? true));
                    const isEditing = editingOfferingId === off.offering_id;
                    return (
                      <TableRow key={off.offering_id}>
                        <TableCell>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-mono text-xs font-semibold">{off.offering_id}</span>
                            <Badge variant={off.enabled ? 'success' : 'secondary'} className="font-mono text-[10px]">
                              {off.enabled ? t('common.enabled') : t('common.disabled')} · v{off.version}
                            </Badge>
                          </div>
                          {isEditing ? (
                            <Input
                              value={editDisplayName}
                              onChange={(e) => setEditDisplayName(e.target.value)}
                              className="mt-1 h-7 text-xs"
                            />
                          ) : (
                            <div className="mt-0.5 text-xs text-muted-foreground">{off.display_name}</div>
                          )}
                          <div className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                            {off.provider_id} / {off.model_id}
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="flex flex-wrap items-center gap-1">
                            <Badge variant="default" className="font-mono text-[10px]">
                              {off.model_role}
                            </Badge>
                            <Badge variant="outline" className="font-mono text-[10px]">
                              {off.completion_mode}
                            </Badge>
                            <Badge variant="outline" className="font-mono text-[10px]">
                              {off.usage_dimension}
                            </Badge>
                          </div>
                          {isEditing ? (
                            <div className="mt-1 grid grid-cols-2 gap-1.5">
                              <Input
                                value={editInMods}
                                onChange={(e) => setEditInMods(e.target.value)}
                                className="h-7 font-mono text-[11px]"
                                placeholder="in CSV"
                              />
                              <Input
                                value={editOutMods}
                                onChange={(e) => setEditOutMods(e.target.value)}
                                className="h-7 font-mono text-[11px]"
                                placeholder="out CSV"
                              />
                            </div>
                          ) : (
                            <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                              in:[{off.input_modalities.join(',')}] → out:[{off.output_modalities.join(',')}]
                            </div>
                          )}
                        </TableCell>
                        <TableCell>
                          {isEditing ? (
                            <div className="space-y-1.5">
                              <Input
                                type="number"
                                min={0}
                                value={editPriority}
                                onChange={(e) => setEditPriority(e.target.value)}
                                className="h-7 w-24 font-mono text-[11px]"
                              />
                              <label className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
                                <input
                                  type="checkbox"
                                  checked={editAllowTools}
                                  onChange={(e) => setEditAllowTools(e.target.checked)}
                                  className="size-3.5 rounded border-input accent-primary"
                                />
                                {t('admin.offerings.allowToolsLabel')}
                              </label>
                            </div>
                          ) : (
                            <>
                              <div className="flex flex-wrap items-center gap-1">
                                <Badge variant="outline" className="font-mono text-[10px]">
                                  {t('admin.offerings.priorityBadge', { priority: off.priority })}
                                </Badge>
                                <Badge variant="outline" className="font-mono text-[10px]">
                                  scope={off.tenant_scope ?? t('common.global')}
                                </Badge>
                                <Badge variant={effTools ? 'secondary' : 'destructive'} className="font-mono text-[10px]">
                                  {effTools ? t('admin.offerings.toolsAllowed') : t('admin.offerings.toolsBlocked')}
                                </Badge>
                              </div>
                              <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                                ctx={off.context_window.toLocaleString()}
                              </div>
                            </>
                          )}
                        </TableCell>
                        <TableCell className="text-right">
                          {canWrite && (
                            <div className="inline-flex gap-1.5">
                              {isEditing ? (
                                <>
                                  <Button type="button" size="xs" onClick={() => void saveEditOffering(off)}>
                                    {t('admin.offerings.saveBtn')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="xs"
                                    onClick={() => setEditingOfferingId(null)}
                                  >
                                    {t('admin.offerings.cancelBtn')}
                                  </Button>
                                </>
                              ) : (
                                <>
                                  <Button
                                    type="button"
                                    variant="outline"
                                    size="xs"
                                    onClick={() => startEditOffering(off)}
                                  >
                                    {t('admin.offerings.editBtn')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="secondary"
                                    size="xs"
                                    onClick={() => void toggleOfferingEnabled(off)}
                                  >
                                    {off.enabled ? t('common.disable') : t('common.enable')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="destructive"
                                    size="xs"
                                    onClick={() => void deleteOffering(off)}
                                  >
                                    {t('common.delete')}
                                  </Button>
                                </>
                              )}
                            </div>
                          )}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                  {offerings.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                        {t('admin.offerings.empty')}
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )}

      {/* SUB-TAB 2: EXTENSIBLE MODEL ROLES */}
      {subTab === 'roles' && (
        <div className="space-y-4">
          {canWrite && (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">{t('admin.offerings.rolesRegisterCard')}</CardTitle>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleCreateRole} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <Input
                    value={roleId}
                    onChange={(e) => setRoleId(e.target.value)}
                    placeholder={t('admin.offerings.roleIdPlaceholder')}
                    className="font-mono text-xs"
                    required
                  />
                  <Input
                    value={roleName}
                    onChange={(e) => setRoleName(e.target.value)}
                    placeholder={t('admin.offerings.roleNamePlaceholder')}
                    required
                  />
                  <Input
                    value={roleDesc}
                    onChange={(e) => setRoleDesc(e.target.value)}
                    placeholder={t('admin.offerings.roleDescPlaceholder')}
                  />
                  <Input
                    value={roleInMods}
                    onChange={(e) => setRoleInMods(e.target.value)}
                    placeholder={t('admin.offerings.inModPlaceholder')}
                    className="font-mono text-xs"
                    required
                  />
                  <Input
                    value={roleOutMods}
                    onChange={(e) => setRoleOutMods(e.target.value)}
                    placeholder={t('admin.offerings.outModPlaceholder')}
                    className="font-mono text-xs"
                    required
                  />
                  <Input
                    value={roleModes}
                    onChange={(e) => setRoleModes(e.target.value)}
                    placeholder={t('admin.offerings.roleModesPlaceholder')}
                    className="font-mono text-xs"
                    required
                  />
                  <Input
                    value={roleUsage}
                    onChange={(e) => setRoleUsage(e.target.value)}
                    placeholder={t('admin.offerings.usagePlaceholder')}
                    className="font-mono text-xs"
                    required
                  />
                  <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        checked={roleAllowTools}
                        onChange={(e) => setRoleAllowTools(e.target.checked)}
                        className="size-3.5 rounded border-input accent-primary"
                      />
                      {t('admin.offerings.allowToolsLabel')}
                    </label>
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        checked={roleRequireStruct}
                        onChange={(e) => setRoleRequireStruct(e.target.checked)}
                        className="size-3.5 rounded border-input accent-primary"
                      />
                      {t('admin.offerings.roleRequireStruct')}
                    </label>
                  </div>
                  <Button type="submit">
                    <Plus className="size-3.5" /> {t('admin.offerings.roleRegisterBtn')}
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
                    <TableHead>{t('admin.offerings.colRoleDef')}</TableHead>
                    <TableHead>{t('admin.offerings.colRoleCaps')}</TableHead>
                    <TableHead>{t('admin.offerings.colRoleGuards')}</TableHead>
                    <TableHead className="text-right">{t('admin.offerings.colActions')}</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {roles.map((r) => (
                    <TableRow key={r.role_id}>
                      <TableCell>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono text-xs font-semibold">{r.role_id}</span>
                          <Badge variant={r.builtin ? 'secondary' : 'default'} className="font-mono text-[10px]">
                            {r.builtin ? t('admin.offerings.roleBuiltin') : t('admin.offerings.roleCustom')}
                          </Badge>
                          <Badge variant={r.enabled ? 'success' : 'secondary'} className="font-mono text-[10px]">
                            {r.enabled ? t('common.enabled') : t('common.disabled')} · v{r.version}
                          </Badge>
                        </div>
                        <div className="mt-0.5 text-xs font-medium">{r.display_name}</div>
                        {r.description && <div className="mt-0.5 text-[11px] text-muted-foreground">{r.description}</div>}
                      </TableCell>
                      <TableCell>
                        <div className="font-mono text-[11px] text-muted-foreground">
                          in:[{r.default_input_modalities.join(',')}] → out:[{r.default_output_modalities.join(',')}]
                        </div>
                        <div className="mt-1 flex flex-wrap gap-1">
                          {r.allowed_completion_modes.map((m) => (
                            <Badge key={m} variant="outline" className="font-mono text-[10px]">
                              {m}
                            </Badge>
                          ))}
                          <Badge variant="outline" className="font-mono text-[10px]">
                            dim={r.default_usage_dimension}
                          </Badge>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex flex-wrap gap-1">
                          <Badge
                            variant={r.default_allow_tool_calls ? 'secondary' : 'destructive'}
                            className="font-mono text-[10px]"
                          >
                            {r.default_allow_tool_calls
                              ? t('admin.offerings.toolsAllowed')
                              : t('admin.offerings.toolsBlocked')}
                          </Badge>
                          {r.require_structured_output && (
                            <Badge variant="outline" className="font-mono text-[10px]">
                              {t('admin.offerings.structuredReq')}
                            </Badge>
                          )}
                        </div>
                      </TableCell>
                      <TableCell className="text-right">
                        {canWrite && (
                          <div className="inline-flex gap-1.5">
                            <Button
                              type="button"
                              variant="secondary"
                              size="xs"
                              onClick={() => void toggleRoleEnabled(r)}
                            >
                              {r.enabled ? t('common.disable') : t('common.enable')}
                            </Button>
                            {!r.builtin && (
                              <Button
                                type="button"
                                variant="destructive"
                                size="xs"
                                onClick={() => void deleteRole(r)}
                              >
                                {t('common.delete')}
                              </Button>
                            )}
                          </div>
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

      {/* SUB-TAB 3: ROLE ROUTING RESOLVER SIMULATOR */}
      {subTab === 'resolver' && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">{t('admin.offerings.resolverCard')}</CardTitle>
            <CardDescription>{t('admin.offerings.resolverDesc')}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleSimulateResolve} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <Input
                value={resTenant}
                onChange={(e) => setResTenant(e.target.value)}
                placeholder={t('admin.offerings.resolverTenantPlaceholder')}
                className="font-mono text-xs"
                required
              />
              <NativeSelect
                value={resRole}
                onChange={(e) => setResRole(e.target.value)}
                className="font-mono text-xs"
              >
                {roles.map((r) => (
                  <option key={r.role_id} value={r.role_id}>
                    {r.role_id} · {r.display_name}
                  </option>
                ))}
              </NativeSelect>
              <Input
                value={resExplicit}
                onChange={(e) => setResExplicit(e.target.value)}
                placeholder={t('admin.offerings.resolverExplicitPlaceholder')}
                className="font-mono text-xs"
              />
              <Input
                value={resAllowed}
                onChange={(e) => setResAllowed(e.target.value)}
                placeholder={t('admin.offerings.resolverAllowedPlaceholder')}
                className="font-mono text-xs"
              />
              <Input
                value={resReqIn}
                onChange={(e) => setResReqIn(e.target.value)}
                placeholder={t('admin.offerings.resolverInPlaceholder')}
                className="font-mono text-xs"
              />
              <Input
                value={resReqOut}
                onChange={(e) => setResReqOut(e.target.value)}
                placeholder={t('admin.offerings.resolverOutPlaceholder')}
                className="font-mono text-xs"
              />
              <Input
                value={resReqMode}
                onChange={(e) => setResReqMode(e.target.value)}
                placeholder={t('admin.offerings.resolverModePlaceholder')}
                className="font-mono text-xs"
              />
              <div className="sm:col-span-2">
                <Button type="submit">
                  <Route className="size-3.5" /> {t('admin.offerings.resolverBtn')}
                </Button>
              </div>
            </form>

            {resolution && (
              <div className="space-y-3 rounded-lg border border-border bg-muted/30 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  {resolution.matched ? (
                    <ShieldCheck className="size-4 text-emerald-600 dark:text-emerald-400" />
                  ) : (
                    <ShieldAlert className="size-4 text-destructive" />
                  )}
                  <Badge variant={resolution.matched ? 'success' : 'destructive'} className="font-mono text-xs">
                    {resolution.matched
                      ? t('admin.offerings.resolverMatched', { reason: resolution.reason })
                      : t('admin.offerings.resolverRejected', { reason: resolution.reason })}
                  </Badge>
                </div>

                {resolution.matched && resolution.selected && resolution.provider && (
                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div className="rounded-md border border-border bg-background p-3">
                      <div className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                        {t('admin.offerings.resolverPrimary')}
                      </div>
                      <div className="mt-1 font-mono text-xs font-semibold">
                        {resolution.selected.offering_id} ({resolution.selected.model_id})
                      </div>
                      <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                        provider={resolution.provider.provider_id} ({resolution.provider.provider_kind}) ·{' '}
                        {t('admin.offerings.priorityBadge', { priority: resolution.selected.priority })}
                      </div>
                      {resolution.effective_guardrails && (
                        <div className="mt-2 flex flex-wrap gap-1">
                          <Badge
                            variant={resolution.effective_guardrails.allow_tool_calls ? 'secondary' : 'destructive'}
                            className="font-mono text-[10px]"
                          >
                            {resolution.effective_guardrails.allow_tool_calls
                              ? t('admin.offerings.toolsAllowed')
                              : t('admin.offerings.toolsBlocked')}
                          </Badge>
                          {resolution.effective_guardrails.require_structured_output && (
                            <Badge variant="outline" className="font-mono text-[10px]">
                              {t('admin.offerings.structuredReq')}
                            </Badge>
                          )}
                          <Badge variant="outline" className="font-mono text-[10px]">
                            {resolution.effective_guardrails.completion_mode}
                          </Badge>
                          <Badge variant="outline" className="font-mono text-[10px]">
                            {resolution.effective_guardrails.usage_dimension}
                          </Badge>
                        </div>
                      )}
                    </div>

                    <div className="rounded-md border border-border bg-background p-3">
                      <div className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                        {t('admin.offerings.resolverFallbacks', { count: resolution.fallbacks.length })}
                      </div>
                      {resolution.fallbacks.length === 0 ? (
                        <div className="mt-1 text-xs text-muted-foreground">
                          {t('admin.offerings.resolverNoFallbacks')}
                        </div>
                      ) : (
                        <ul className="mt-1.5 space-y-1">
                          {resolution.fallbacks.map((fb, idx) => (
                            <li key={fb.offering.offering_id} className="font-mono text-[11px]">
                              #{idx + 1} {fb.offering.offering_id} ({fb.offering.model_id}) → {fb.provider.provider_id} [
                              {t('admin.offerings.priorityBadge', { priority: fb.offering.priority })}]
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </div>
                )}

                {resolution.rejected_candidates.length > 0 && (
                  <div className="rounded-md border border-border bg-background p-3">
                    <div className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                      {t('admin.offerings.resolverRejectedCandidates', {
                        count: resolution.rejected_candidates.length,
                      })}
                    </div>
                    <ul className="mt-1.5 space-y-1">
                      {resolution.rejected_candidates.map((rc) => (
                        <li
                          key={`${rc.offering_id}-${rc.reason}`}
                          className={cn('font-mono text-[11px] text-muted-foreground')}
                        >
                          {rc.offering_id} ({rc.model_id}): {rc.reason}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
