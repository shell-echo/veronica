'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Activity, GitFork, Layers, Plus, RefreshCw, Route, SlidersHorizontal } from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { NativeSelect } from '@/components/ui/select';
import { AdminSectionIcon, StatusBadgeIcon } from '@/components/ui/semanticIcons';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { ModelIconPicker } from '@/components/admin/ModelIconPicker';
import { ModelIcon } from '@/components/workspace/ModelIcon';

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
  tier?: string;
  cost_per_1k_tokens?: number;
  latency_ms_p50?: number;
  live_telemetry?: {
    sample_count: number;
    observed_latency_ms_p50: number | null;
    observed_latency_ms_p95: number | null;
    success_count: number;
    failure_count: number;
    error_rate: number;
  } | null;
  tenant_scope: string | null;
  enabled: boolean;
  icon?: string | null;
  version: number;
  metadata: Record<string, unknown>;
}

export interface RoutingRuleRecord {
  rule_id: string;
  display_name: string;
  description: string;
  priority: number;
  tenant_scope: string | null;
  match: {
    task_tag?: string;
    has_tools?: boolean;
    input_modalities_contains?: string[];
    execution_surface?: string;
    min_prompt_chars?: number;
    max_prompt_chars?: number;
  };
  target_model_role: string;
  selection_strategy: 'priority' | 'lowest_cost' | 'lowest_latency' | 'highest_capacity';
  required_tier: string | null;
  min_context_window: number | null;
  max_cost_per_1k_tokens: number | null;
  max_latency_ms: number | null;
  enabled: boolean;
  version: number;
}

interface RuleEvaluationResult {
  matched: boolean;
  reason: string;
  tenant_id: string;
  matched_rule: RoutingRuleRecord | null;
  resolution: ResolutionResult | null;
  evaluated_rules: Array<{ rule_id: string; matched: boolean }>;
}

interface RoutingDecisionRecord {
  seq: number;
  decision_id: string;
  tenant_id: string;
  principal_id: string;
  execution_surface: string;
  requested_mode: string;
  task_tag: string;
  matched_rule_id: string;
  model_role: string;
  selection_strategy: string;
  selected_offering_id: string;
  executed_offering_id: string;
  executed_provider_id: string;
  executed_model_id: string;
  failover_used: boolean;
  executed_latency_ms: number;
  outcome: 'succeeded' | 'failed' | 'rejected';
  error_code: string;
  created_at: string;
}

interface RoutingAnalyticsSummary {
  tenant_id: string | null;
  window_hours: number | null;
  total_decisions: number;
  succeeded_count: number;
  failed_count: number;
  rejected_count: number;
  failover_count: number;
  success_rate: number;
  failover_rate: number;
  avg_latency_ms: number | null;
  p50_latency_ms: number | null;
  p95_latency_ms: number | null;
  by_rule: Array<{ rule_id: string; count: number; failover_count: number; avg_latency_ms: number | null }>;
  by_model: Array<{
    model_id: string;
    count: number;
    succeeded_count: number;
    failed_count: number;
    avg_latency_ms: number | null;
  }>;
  by_surface: Record<string, number>;
  by_mode: Record<string, number>;
}

interface ProviderOption {
  provider_id: string;
  display_name: string;
  enabled: boolean;
  icon?: string | null;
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

function parseNonNegativeFloat(raw: string, fallback: number): number {
  const trimmed = raw.trim();
  if (!trimmed) return fallback;
  const parsed = Number.parseFloat(trimmed);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : fallback;
}

type SubTab = 'offerings' | 'roles' | 'rules' | 'resolver' | 'decisions';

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
  const [rules, setRules] = useState<RoutingRuleRecord[]>([]);
  const [decisions, setDecisions] = useState<RoutingDecisionRecord[]>([]);
  const [analytics, setAnalytics] = useState<RoutingAnalyticsSummary | null>(null);
  const [decTenantFilter, setDecTenantFilter] = useState('');
  const [decOutcomeFilter, setDecOutcomeFilter] = useState<'' | 'succeeded' | 'failed' | 'rejected'>('');
  const [decWindowFilter, setDecWindowFilter] = useState<'' | '1' | '24' | '168'>('24');
  const decFiltersRef = useRef<{ tenant: string; outcome: string; window: string }>({
    tenant: '',
    outcome: '',
    window: '24',
  });
  const decReqSeqRef = useRef(0);

  // Inline edit state for auto-routing rules
  const [editingRuleId, setEditingRuleId] = useState<string | null>(null);
  const [savingRuleId, setSavingRuleId] = useState<string | null>(null);
  const [editRulePriority, setEditRulePriority] = useState('50');
  const [editRuleStrategy, setEditRuleStrategy] = useState<'priority' | 'lowest_cost' | 'lowest_latency' | 'highest_capacity'>('priority');
  const [editRuleTier, setEditRuleTier] = useState('');
  const [editRuleMaxCost, setEditRuleMaxCost] = useState('');
  const [editRuleMaxLatency, setEditRuleMaxLatency] = useState('');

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
  const [offTier, setOffTier] = useState('balanced');
  const [offCost, setOffCost] = useState('0');
  const [offLatency, setOffLatency] = useState('0');
  const [offScope, setOffScope] = useState('');
  const [offIcon, setOffIcon] = useState('');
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
  const [savingOfferingId, setSavingOfferingId] = useState<string | null>(null);
  const [editDisplayName, setEditDisplayName] = useState('');
  const [editPriority, setEditPriority] = useState('100');
  const [editTier, setEditTier] = useState('balanced');
  const [editCost, setEditCost] = useState('0');
  const [editLatency, setEditLatency] = useState('0');
  const [editInMods, setEditInMods] = useState('');
  const [editOutMods, setEditOutMods] = useState('');
  const [editIcon, setEditIcon] = useState('');
  const [editAllowTools, setEditAllowTools] = useState(true);

  // Auto-routing rule creation form
  const [ruleId, setRuleId] = useState('');
  const [ruleName, setRuleName] = useState('');
  const [ruleDesc, setRuleDesc] = useState('');
  const [rulePriority, setRulePriority] = useState('50');
  const [ruleScope, setRuleScope] = useState('');
  const [ruleTaskTag, setRuleTaskTag] = useState('');
  const [ruleHasTools, setRuleHasTools] = useState<'any' | 'true' | 'false'>('any');
  const [ruleSurface, setRuleSurface] = useState<'any' | 'sync' | 'sse' | 'ws'>('any');
  const [ruleInMods, setRuleInMods] = useState('');
  const [ruleMinChars, setRuleMinChars] = useState('');
  const [ruleMaxChars, setRuleMaxChars] = useState('');
  const [ruleTargetRole, setRuleTargetRole] = useState('text_chat');
  const [ruleStrategy, setRuleStrategy] = useState<'priority' | 'lowest_cost' | 'lowest_latency' | 'highest_capacity'>('priority');
  const [ruleReqTier, setRuleReqTier] = useState('');
  const [ruleMinCtx, setRuleMinCtx] = useState('');
  const [ruleMaxCost, setRuleMaxCost] = useState('');
  const [ruleMaxLatency, setRuleMaxLatency] = useState('');

  // Rule evaluator state
  const [evalTenant, setEvalTenant] = useState(defaultTenantId || 'acme');
  const [evalTaskTag, setEvalTaskTag] = useState('');
  const [evalPromptChars, setEvalPromptChars] = useState('256');
  const [evalInMods, setEvalInMods] = useState('text');
  const [evalHasTools, setEvalHasTools] = useState(false);
  const [evalUseCircuit, setEvalUseCircuit] = useState(true);
  const [evalUseLiveTelemetry, setEvalUseLiveTelemetry] = useState(true);
  const [ruleEvaluation, setRuleEvaluation] = useState<RuleEvaluationResult | null>(null);

  // Resolver simulator state
  const [resTenant, setResTenant] = useState(defaultTenantId || 'acme');
  const [resRole, setResRole] = useState('text_chat');
  const [resStrategy, setResStrategy] = useState<'priority' | 'lowest_cost' | 'lowest_latency' | 'highest_capacity'>('priority');
  const [resReqTier, setResReqTier] = useState('');
  const [resMinCtx, setResMinCtx] = useState('');
  const [resMaxCost, setResMaxCost] = useState('');
  const [resMaxLatency, setResMaxLatency] = useState('');
  const [resUseCircuit, setResUseCircuit] = useState(true);
  const [resUseLiveTelemetry, setResUseLiveTelemetry] = useState(true);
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

  const providerById = useMemo(() => {
    const map = new Map<string, ProviderOption>();
    for (const p of providers) map.set(p.provider_id, p);
    return map;
  }, [providers]);

  const offeringById = useMemo(() => {
    const map = new Map<string, ModelOfferingRecord>();
    for (const o of offerings) map.set(o.offering_id, o);
    return map;
  }, [offerings]);

  const offeringByModelId = useMemo(() => {
    const map = new Map<string, ModelOfferingRecord>();
    const sorted = [...offerings].sort((a, b) => {
      if (a.enabled !== b.enabled) return a.enabled ? -1 : 1;
      if (a.priority !== b.priority) return a.priority - b.priority;
      return a.offering_id.localeCompare(b.offering_id);
    });
    for (const o of sorted) {
      if (!map.has(o.model_id)) map.set(o.model_id, o);
    }
    return map;
  }, [offerings]);

  const offeringsByRole = useMemo(() => {
    const map = new Map<string, ModelOfferingRecord[]>();
    const sorted = [...offerings].sort((a, b) => {
      if (a.enabled !== b.enabled) return a.enabled ? -1 : 1;
      if (a.priority !== b.priority) return a.priority - b.priority;
      return a.offering_id.localeCompare(b.offering_id);
    });
    for (const o of sorted) {
      const list = map.get(o.model_role) ?? [];
      list.push(o);
      map.set(o.model_role, list);
    }
    return map;
  }, [offerings]);

  const onErrorRef = useRef(onError);
  useEffect(() => {
    onErrorRef.current = onError;
  }, [onError]);

  const loadDecisions = useCallback(async (tenantFilter?: string, outcomeFilter?: string, windowFilter?: string) => {
    const seq = ++decReqSeqRef.current;
    const decParams = new URLSearchParams({ limit: '100' });
    const anaParams = new URLSearchParams();
    const cleanTenant = (tenantFilter ?? '').trim();
    const cleanOutcome = (outcomeFilter ?? '').trim();
    const cleanWindow = (windowFilter ?? '').trim();
    if (cleanTenant) {
      decParams.set('tenant_id', cleanTenant);
      anaParams.set('tenant_id', cleanTenant);
    }
    if (cleanOutcome) decParams.set('outcome', cleanOutcome);
    if (cleanWindow) anaParams.set('window_hours', cleanWindow);
    const anaQuery = anaParams.toString();
    const [decRes, anaRes] = await Promise.all([
      apiJson<{ items?: RoutingDecisionRecord[] }>(`/api/platform/routing-decisions?${decParams.toString()}`),
      apiJson<{ analytics?: RoutingAnalyticsSummary }>(
        `/api/platform/routing-analytics${anaQuery ? `?${anaQuery}` : ''}`,
      ),
    ]);
    if (seq !== decReqSeqRef.current) return;
    if (decRes.ok) {
      setDecisions(decRes.data.items ?? []);
    } else if (decRes.status !== 403) {
      onErrorRef.current(decRes.error ?? `load-routing-decisions-failed (${decRes.status})`);
    }
    if (anaRes.ok && anaRes.data.analytics) {
      setAnalytics(anaRes.data.analytics);
    } else if (anaRes.status !== 403) {
      onErrorRef.current(anaRes.error ?? `load-routing-analytics-failed (${anaRes.status})`);
    }
  }, []);

  useEffect(() => {
    decFiltersRef.current = { tenant: decTenantFilter, outcome: decOutcomeFilter, window: decWindowFilter };
  }, [decTenantFilter, decOutcomeFilter, decWindowFilter]);

  const loadAll = useCallback(async () => {
    const [rolesRes, offRes, rulesRes] = await Promise.all([
      apiJson<{ items?: ModelRoleRecord[] }>('/api/platform/model-roles'),
      apiJson<{ items?: ModelOfferingRecord[] }>('/api/platform/model-offerings'),
      apiJson<{ items?: RoutingRuleRecord[] }>('/api/platform/routing-rules'),
    ]);
    if (rolesRes.ok) {
      const nextRoles = rolesRes.data.items ?? [];
      setRoles(nextRoles);
      if (nextRoles.length > 0) {
        setOffRole((cur) => (nextRoles.some((r) => r.role_id === cur) ? cur : nextRoles[0].role_id));
        setResRole((cur) => (nextRoles.some((r) => r.role_id === cur) ? cur : nextRoles[0].role_id));
        setRuleTargetRole((cur) => (nextRoles.some((r) => r.role_id === cur) ? cur : nextRoles[0].role_id));
      }
    } else {
      onErrorRef.current(rolesRes.error ?? `load-model-roles-failed (${rolesRes.status})`);
    }
    if (offRes.ok) {
      setOfferings(offRes.data.items ?? []);
    } else {
      onErrorRef.current(offRes.error ?? `load-model-offerings-failed (${offRes.status})`);
    }
    if (rulesRes.ok) {
      setRules(rulesRes.data.items ?? []);
    } else {
      onErrorRef.current(rulesRes.error ?? `load-routing-rules-failed (${rulesRes.status})`);
    }
    await loadDecisions(decFiltersRef.current.tenant, decFiltersRef.current.outcome, decFiltersRef.current.window);
  }, [loadDecisions]);

  useEffect(() => {
    void loadAll();
    setResolution(null);
    setRuleEvaluation(null);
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
        tier: offTier.trim().toLowerCase() || 'balanced',
        cost_per_1k_tokens: parseNonNegativeFloat(offCost, 0),
        latency_ms_p50: parseNonNegativeInt(offLatency, 0),
        allow_tool_calls: offAllowTools,
        tenant_scope: offScope.trim() || null,
        icon: offIcon.trim() || null,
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
    setOffIcon('');
    setResolution(null);
    await loadAll();
  }

  function startEditOffering(off: ModelOfferingRecord) {
    setEditingOfferingId(off.offering_id);
    setEditDisplayName(off.display_name);
    setEditPriority(String(off.priority));
    setEditTier(off.tier ?? 'balanced');
    setEditCost(String(off.cost_per_1k_tokens ?? 0));
    setEditLatency(String(off.latency_ms_p50 ?? 0));
    setEditInMods(off.input_modalities.join(','));
    setEditOutMods(off.output_modalities.join(','));
    setEditIcon(off.icon ?? '');
    setEditAllowTools(off.allow_tool_calls);
  }

  async function saveEditOffering(off: ModelOfferingRecord) {
    if (savingOfferingId) return;
    setSavingOfferingId(off.offering_id);
    try {
      const res = await apiJson<{ offering?: ModelOfferingRecord }>(
        `/api/platform/model-offerings/${encodeURIComponent(off.offering_id)}`,
        {
          method: 'PATCH',
          csrfToken: csrf,
          body: {
            expected_version: off.version,
            display_name: editDisplayName.trim(),
            priority: parseNonNegativeInt(editPriority, off.priority),
            tier: editTier.trim().toLowerCase() || 'balanced',
            cost_per_1k_tokens: parseNonNegativeFloat(editCost, off.cost_per_1k_tokens ?? 0),
            latency_ms_p50: parseNonNegativeInt(editLatency, off.latency_ms_p50 ?? 0),
            input_modalities: parseCsvTokens(editInMods),
            output_modalities: parseCsvTokens(editOutMods),
            icon: editIcon.trim() || null,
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
    } finally {
      setSavingOfferingId(null);
    }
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

  async function handleCreateRule(e: React.FormEvent) {
    e.preventDefault();
    const match: Record<string, unknown> = {};
    if (ruleTaskTag.trim()) match.task_tag = ruleTaskTag.trim().toLowerCase();
    if (ruleHasTools === 'true') match.has_tools = true;
    if (ruleHasTools === 'false') match.has_tools = false;
    if (ruleSurface !== 'any') match.execution_surface = ruleSurface;
    const inList = parseCsvTokens(ruleInMods);
    if (inList.length > 0) match.input_modalities_contains = inList;
    if (ruleMinChars.trim()) match.min_prompt_chars = parseNonNegativeInt(ruleMinChars, 0);
    if (ruleMaxChars.trim()) match.max_prompt_chars = parseNonNegativeInt(ruleMaxChars, 0);

    const body: Record<string, unknown> = {
      rule_id: ruleId.trim(),
      display_name: ruleName.trim(),
      description: ruleDesc.trim(),
      priority: parseNonNegativeInt(rulePriority, 50),
      tenant_scope: ruleScope.trim() || null,
      match,
      target_model_role: ruleTargetRole,
      selection_strategy: ruleStrategy,
      enabled: true,
    };
    if (ruleReqTier.trim()) body.required_tier = ruleReqTier.trim().toLowerCase();
    if (ruleMinCtx.trim()) body.min_context_window = parsePositiveInt(ruleMinCtx, 1);
    if (ruleMaxCost.trim()) body.max_cost_per_1k_tokens = parseNonNegativeFloat(ruleMaxCost, 0);
    if (ruleMaxLatency.trim()) body.max_latency_ms = parsePositiveInt(ruleMaxLatency, 1);

    const res = await apiJson<{ rule?: RoutingRuleRecord }>('/api/platform/routing-rules', {
      method: 'POST',
      csrfToken: csrf,
      body,
    });
    if (!res.ok) {
      onError(res.error ?? 'create-routing-rule-failed');
      return;
    }
    onNotice(t('admin.offerings.ruleCreatedNotice', { id: ruleId.trim() }));
    setRuleId('');
    setRuleName('');
    setRuleDesc('');
    setRuleTaskTag('');
    setRuleInMods('');
    setRuleMinChars('');
    setRuleMaxChars('');
    setRuleReqTier('');
    setRuleMinCtx('');
    setRuleMaxCost('');
    setRuleMaxLatency('');
    setRuleSurface('any');
    setRuleEvaluation(null);
    await loadAll();
  }

  function startEditRule(rule: RoutingRuleRecord) {
    setEditingRuleId(rule.rule_id);
    setEditRulePriority(String(rule.priority));
    setEditRuleStrategy(rule.selection_strategy);
    setEditRuleTier(rule.required_tier ?? '');
    setEditRuleMaxCost(rule.max_cost_per_1k_tokens != null ? String(rule.max_cost_per_1k_tokens) : '');
    setEditRuleMaxLatency(rule.max_latency_ms != null ? String(rule.max_latency_ms) : '');
  }

  async function saveEditRule(rule: RoutingRuleRecord) {
    if (savingRuleId === rule.rule_id) return;
    const prioRaw = editRulePriority.trim();
    const prioVal = prioRaw === '' ? rule.priority : Number(prioRaw);
    if (!Number.isInteger(prioVal) || prioVal < 0) {
      onError('invalid-rule-priority');
      return;
    }
    let maxCostVal: number | null = null;
    if (editRuleMaxCost.trim()) {
      const parsedCost = Number(editRuleMaxCost.trim());
      if (!Number.isFinite(parsedCost) || parsedCost < 0) {
        onError('invalid-rule-max-cost');
        return;
      }
      maxCostVal = parsedCost;
    }
    let maxLatVal: number | null = null;
    if (editRuleMaxLatency.trim()) {
      const parsedLat = Number(editRuleMaxLatency.trim());
      if (!Number.isInteger(parsedLat) || parsedLat < 1) {
        onError('invalid-rule-max-latency');
        return;
      }
      maxLatVal = parsedLat;
    }
    const body: Record<string, unknown> = {
      expected_version: rule.version,
      priority: prioVal,
      selection_strategy: editRuleStrategy,
      required_tier: editRuleTier.trim() ? editRuleTier.trim().toLowerCase() : null,
      max_cost_per_1k_tokens: maxCostVal,
      max_latency_ms: maxLatVal,
      reason: 'admin-inline-edit-routing-rule',
    };
    setSavingRuleId(rule.rule_id);
    try {
      const res = await apiJson(`/api/platform/routing-rules/${encodeURIComponent(rule.rule_id)}`, {
        method: 'PATCH',
        csrfToken: csrf,
        body,
      });
      if (!res.ok) {
        onError(res.error ?? 'update-routing-rule-failed');
        return;
      }
      onNotice(t('admin.offerings.ruleUpdatedNotice', { id: rule.rule_id, version: rule.version + 1 }));
      setEditingRuleId(null);
      setRuleEvaluation(null);
      await loadAll();
    } finally {
      setSavingRuleId(null);
    }
  }

  async function toggleRuleEnabled(rule: RoutingRuleRecord) {
    const res = await apiJson(`/api/platform/routing-rules/${encodeURIComponent(rule.rule_id)}`, {
      method: 'PATCH',
      csrfToken: csrf,
      body: {
        expected_version: rule.version,
        enabled: !rule.enabled,
        reason: 'admin-toggle-routing-rule',
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'update-routing-rule-failed');
      return;
    }
    onNotice(t('admin.offerings.ruleUpdatedNotice', { id: rule.rule_id, version: rule.version + 1 }));
    setRuleEvaluation(null);
    await loadAll();
  }

  async function deleteRule(rule: RoutingRuleRecord) {
    const res = await apiJson(`/api/platform/routing-rules/${encodeURIComponent(rule.rule_id)}`, {
      method: 'DELETE',
      csrfToken: csrf,
      body: {
        expected_version: rule.version,
        reason: 'admin-delete-routing-rule',
      },
    });
    if (!res.ok) {
      onError(res.error ?? 'delete-routing-rule-failed');
      return;
    }
    onNotice(t('admin.offerings.ruleDeletedNotice', { id: rule.rule_id }));
    setRuleEvaluation(null);
    await loadAll();
  }

  async function handleEvaluateRules(e: React.FormEvent) {
    e.preventDefault();
    const payload: Record<string, unknown> = {
      tenant_id: evalTenant.trim() || 'acme',
      has_tools: evalHasTools,
      prompt_chars: parseNonNegativeInt(evalPromptChars, 0),
      use_circuit_breaker: evalUseCircuit,
      use_live_telemetry: evalUseLiveTelemetry,
    };
    if (evalTaskTag.trim()) payload.task_tag = evalTaskTag.trim().toLowerCase();
    const inList = parseCsvTokens(evalInMods);
    if (inList.length > 0) payload.input_modalities = inList;

    const res = await apiJson<{ evaluation?: RuleEvaluationResult }>('/api/platform/routing-rules/evaluate', {
      method: 'POST',
      csrfToken: csrf,
      body: payload,
    });
    if (!res.ok) {
      onError(res.error ?? 'evaluate-routing-rules-failed');
      return;
    }
    setRuleEvaluation(res.data.evaluation ?? null);
  }

  async function handleSimulateResolve(e: React.FormEvent) {
    e.preventDefault();
    const payload: Record<string, unknown> = {
      tenant_id: resTenant.trim() || 'acme',
      model_role: resRole,
      selection_strategy: resStrategy,
      use_circuit_breaker: resUseCircuit,
      use_live_telemetry: resUseLiveTelemetry,
    };
    if (resReqTier.trim()) payload.required_tier = resReqTier.trim().toLowerCase();
    if (resMinCtx.trim()) payload.min_context_window = parsePositiveInt(resMinCtx, 1);
    if (resMaxCost.trim()) payload.max_cost_per_1k_tokens = parseNonNegativeFloat(resMaxCost, 0);
    if (resMaxLatency.trim()) payload.max_latency_ms = parseNonNegativeInt(resMaxLatency, 0);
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
        <div className="flex min-w-0 items-center gap-2.5">
          <AdminSectionIcon section="models" badged size="sm" />
          <div className="min-w-0">
            <h3 className="text-base font-semibold tracking-tight">{t('admin.offerings.sectionTitle')}</h3>
            <p className="text-xs text-muted-foreground">{t('admin.offerings.sectionDesc')}</p>
          </div>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={() => void loadAll()}>
          <RefreshCw className="size-3.5 shrink-0" /> {t('common.refresh')}
        </Button>
      </div>

      {/* Sub-navigation tabs (official shadcn Tabs) */}
      <Tabs value={subTab} onValueChange={(v) => setSubTab(v as SubTab)}>
        <TabsList className="h-auto flex-wrap justify-start gap-1 bg-muted/60 p-1">
          <TabsTrigger value="offerings" className="h-7 gap-1.5 px-2.5 text-xs">
            <Layers className="size-3.5" />
            {t('admin.offerings.tabOfferings', { count: offerings.length })}
          </TabsTrigger>
          <TabsTrigger value="roles" className="h-7 gap-1.5 px-2.5 text-xs">
            <SlidersHorizontal className="size-3.5" />
            {t('admin.offerings.tabRoles', { count: roles.length })}
          </TabsTrigger>
          <TabsTrigger value="rules" className="h-7 gap-1.5 px-2.5 text-xs">
            <GitFork className="size-3.5" />
            {t('admin.offerings.tabRules', { count: rules.length })}
          </TabsTrigger>
          <TabsTrigger value="resolver" className="h-7 gap-1.5 px-2.5 text-xs">
            <Route className="size-3.5" />
            {t('admin.offerings.tabResolver')}
          </TabsTrigger>
          <TabsTrigger value="decisions" className="h-7 gap-1.5 px-2.5 text-xs">
            <Activity className="size-3.5" />
            {t('admin.offerings.tabDecisions', { count: decisions.length })}
          </TabsTrigger>
        </TabsList>
      </Tabs>

      {/* SUB-TAB 1: MODEL OFFERINGS */}
      {subTab === 'offerings' && (
        <div className="space-y-4">
          {canWrite && (
            <Card>
              <CardHeader className="pb-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <AdminSectionIcon section="models" badged size="sm" />
                  <CardTitle className="text-sm">{t('admin.offerings.registerCard')}</CardTitle>
                </div>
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
                      value={offTier}
                      onChange={(e) => setOffTier(e.target.value)}
                      placeholder={t('admin.offerings.tierPlaceholder')}
                      className="font-mono text-xs"
                    />
                    <Input
                      type="number"
                      min={0}
                      step="0.0001"
                      value={offCost}
                      onChange={(e) => setOffCost(e.target.value)}
                      placeholder={t('admin.offerings.costPlaceholder')}
                      className="font-mono text-xs"
                    />
                    <Input
                      type="number"
                      min={0}
                      value={offLatency}
                      onChange={(e) => setOffLatency(e.target.value)}
                      placeholder={t('admin.offerings.latencyPlaceholder')}
                      className="font-mono text-xs"
                    />
                    <Input
                      value={offScope}
                      onChange={(e) => setOffScope(e.target.value)}
                      placeholder={t('admin.offerings.scopePlaceholder')}
                      className="font-mono text-xs"
                    />
                    <ModelIconPicker
                      value={offIcon}
                      onChange={setOffIcon}
                      previewModelId={offModelId}
                      fallbackProviderIcon={providerById.get(offProviderId)?.icon}
                      previewModelRole={offRole}
                      inheritLabel={
                        providerById.get(offProviderId)?.icon
                          ? t('admin.iconPicker.inheritLabel')
                          : t('admin.iconPicker.autoLabel')
                      }
                      className="h-9 w-full"
                    />
                    <label className="flex items-center gap-2 text-xs text-muted-foreground">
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
                    const provIcon = providerById.get(off.provider_id)?.icon ?? null;
                    const effTools = Boolean(off.allow_tool_calls && (rSpec?.default_allow_tool_calls ?? true));
                    const isEditing = editingOfferingId === off.offering_id;
                    return (
                      <TableRow key={off.offering_id}>
                        <TableCell>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="inline-flex size-6 shrink-0 items-center justify-center rounded-md border border-border/70 bg-muted/40">
                              <ModelIcon
                                modelId={off.model_id}
                                offeringIcon={isEditing ? editIcon || null : off.icon}
                                providerIcon={provIcon}
                                modelRole={off.model_role}
                                className="size-3.5 shrink-0"
                              />
                            </span>
                            <span className="font-mono text-xs font-semibold">{off.offering_id}</span>
                            <Badge variant={off.enabled ? 'success' : 'secondary'} className="font-mono text-[10px] tabular-nums">
                              <StatusBadgeIcon
                                status={off.enabled ? 'enabled' : 'disabled'}
                                className="size-3 shrink-0"
                              />
                              {off.enabled ? t('common.enabled') : t('common.disabled')} · v{off.version}
                            </Badge>
                          </div>
                          {isEditing ? (
                            <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                              <Input
                                value={editDisplayName}
                                onChange={(e) => setEditDisplayName(e.target.value)}
                                className="h-7 min-w-[140px] flex-1 text-xs"
                              />
                              <ModelIconPicker
                                value={editIcon}
                                onChange={setEditIcon}
                                previewModelId={off.model_id}
                                fallbackProviderIcon={provIcon}
                                previewModelRole={off.model_role}
                                inheritLabel={
                                  provIcon
                                    ? t('admin.iconPicker.inheritLabel')
                                    : t('admin.iconPicker.autoLabel')
                                }
                                compact
                                className="w-36"
                              />
                            </div>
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
                              <div className="grid grid-cols-2 gap-1.5">
                                <Input
                                  type="number"
                                  min={0}
                                  value={editPriority}
                                  onChange={(e) => setEditPriority(e.target.value)}
                                  className="h-7 font-mono text-[11px]"
                                  placeholder="prio"
                                />
                                <Input
                                  value={editTier}
                                  onChange={(e) => setEditTier(e.target.value)}
                                  className="h-7 font-mono text-[11px]"
                                  placeholder="tier"
                                />
                                <Input
                                  type="number"
                                  min={0}
                                  step="0.0001"
                                  value={editCost}
                                  onChange={(e) => setEditCost(e.target.value)}
                                  className="h-7 font-mono text-[11px]"
                                  placeholder="cost/1k"
                                />
                                <Input
                                  type="number"
                                  min={0}
                                  value={editLatency}
                                  onChange={(e) => setEditLatency(e.target.value)}
                                  className="h-7 font-mono text-[11px]"
                                  placeholder="p50 ms"
                                />
                              </div>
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
                                  tier={off.tier ?? 'balanced'}
                                </Badge>
                                <Badge variant="outline" className="font-mono text-[10px]">
                                  scope={off.tenant_scope ?? t('common.global')}
                                </Badge>
                                <Badge variant={effTools ? 'secondary' : 'destructive'} className="font-mono text-[10px]">
                                  {effTools ? t('admin.offerings.toolsAllowed') : t('admin.offerings.toolsBlocked')}
                                </Badge>
                              </div>
                              <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                                ctx={off.context_window.toLocaleString()} · cost=${Number(off.cost_per_1k_tokens ?? 0).toFixed(4)}/1k · p50={off.latency_ms_p50 ?? 0}ms
                              </div>
                              {off.live_telemetry &&
                                (off.live_telemetry.sample_count > 0 || off.live_telemetry.failure_count > 0) && (
                                  <div className="mt-1">
                                    <Badge variant="secondary" className="font-mono text-[10px]">
                                      {t('admin.offerings.liveTelemetryBadge', {
                                        p50: off.live_telemetry.observed_latency_ms_p50 ?? '--',
                                        ok: off.live_telemetry.success_count,
                                        err: off.live_telemetry.failure_count,
                                      })}
                                    </Badge>
                                  </div>
                                )}
                            </>
                          )}
                        </TableCell>
                        <TableCell className="text-right">
                          {canWrite && (
                            <div className="inline-flex gap-1.5">
                              {isEditing ? (
                                <>
                                  <Button
                                    type="button"
                                    size="xs"
                                    disabled={savingOfferingId === off.offering_id}
                                    onClick={() => void saveEditOffering(off)}
                                  >
                                    {t('admin.offerings.saveBtn')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="xs"
                                    disabled={savingOfferingId === off.offering_id}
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
                <div className="flex min-w-0 items-center gap-2.5">
                  <AdminSectionIcon section="models" badged size="sm" />
                  <CardTitle className="text-sm">{t('admin.offerings.rolesRegisterCard')}</CardTitle>
                </div>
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
                  {roles.map((r) => {
                    const roleOfferings = (offeringsByRole.get(r.role_id) ?? []).filter((o) => o.enabled);
                    const previewOfferings = roleOfferings.slice(0, 3);
                    const extraOfferingCount = Math.max(0, roleOfferings.length - previewOfferings.length);
                    return (
                    <TableRow key={r.role_id}>
                      <TableCell>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="inline-flex size-6 shrink-0 items-center justify-center rounded-md border border-border/70 bg-muted/40">
                            <ModelIcon
                              modelId={r.role_id}
                              icon={r.role_id === 'text_chat' ? 'bot' : undefined}
                              modelRole={r.role_id}
                              className="size-3.5 shrink-0"
                            />
                          </span>
                          <span className="font-mono text-xs font-semibold">{r.role_id}</span>
                          <Badge variant={r.builtin ? 'secondary' : 'default'} className="font-mono text-[10px]">
                            {r.builtin ? t('admin.offerings.roleBuiltin') : t('admin.offerings.roleCustom')}
                          </Badge>
                          <Badge variant={r.enabled ? 'success' : 'secondary'} className="font-mono text-[10px] tabular-nums">
                            <StatusBadgeIcon
                              status={r.enabled ? 'enabled' : 'disabled'}
                              className="size-3 shrink-0"
                            />
                            {r.enabled ? t('common.enabled') : t('common.disabled')} · v{r.version}
                          </Badge>
                        </div>
                        <div className="mt-0.5 text-xs font-medium">{r.display_name}</div>
                        {r.description && <div className="mt-0.5 text-[11px] text-muted-foreground">{r.description}</div>}
                        {previewOfferings.length > 0 && (
                          <div className="mt-1.5 flex flex-wrap items-center gap-1">
                            {previewOfferings.map((o, idx) => (
                              <Badge
                                key={o.offering_id}
                                variant={idx === 0 ? 'secondary' : 'outline'}
                                className="max-w-full gap-1 font-mono text-[10px] font-normal [&>svg]:size-3.5"
                                title={`${o.offering_id} (${o.provider_id} / ${o.model_id})`}
                              >
                                <ModelIcon
                                  modelId={o.model_id}
                                  offeringIcon={o.icon}
                                  providerIcon={providerById.get(o.provider_id)?.icon ?? null}
                                  modelRole={o.model_role}
                                  className="size-3.5 shrink-0"
                                />
                                <span className="truncate">{o.model_id}</span>
                              </Badge>
                            ))}
                            {extraOfferingCount > 0 && (
                              <Badge variant="outline" className="font-mono text-[10px] tabular-nums">
                                +{extraOfferingCount}
                              </Badge>
                            )}
                          </div>
                        )}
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
                    );
                  })}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )}

      {/* SUB-TAB 3: GOVERNED DETERMINISTIC AUTO-ROUTING RULES */}
      {subTab === 'rules' && (
        <div className="space-y-4">
          {canWrite && (
            <Card>
              <CardHeader className="pb-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <AdminSectionIcon section="routing" badged size="sm" />
                  <CardTitle className="text-sm">{t('admin.offerings.rulesRegisterCard')}</CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleCreateRule} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <Input
                    value={ruleId}
                    onChange={(e) => setRuleId(e.target.value)}
                    placeholder={t('admin.offerings.ruleIdPlaceholder')}
                    className="font-mono text-xs"
                    required
                  />
                  <Input
                    value={ruleName}
                    onChange={(e) => setRuleName(e.target.value)}
                    placeholder={t('admin.offerings.ruleNamePlaceholder')}
                    required
                  />
                  <Input
                    value={ruleDesc}
                    onChange={(e) => setRuleDesc(e.target.value)}
                    placeholder={t('admin.offerings.ruleDescPlaceholder')}
                  />
                  <Input
                    type="number"
                    min={0}
                    value={rulePriority}
                    onChange={(e) => setRulePriority(e.target.value)}
                    placeholder={t('admin.offerings.priorityPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Input
                    value={ruleScope}
                    onChange={(e) => setRuleScope(e.target.value)}
                    placeholder={t('admin.offerings.scopePlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Input
                    value={ruleTaskTag}
                    onChange={(e) => setRuleTaskTag(e.target.value)}
                    placeholder={t('admin.offerings.ruleTaskTagPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <NativeSelect
                    value={ruleHasTools}
                    onChange={(e) => setRuleHasTools(e.target.value as 'any' | 'true' | 'false')}
                    className="font-mono text-xs"
                  >
                    <option value="any">{t('admin.offerings.ruleHasToolsAny')}</option>
                    <option value="true">{t('admin.offerings.ruleHasToolsTrue')}</option>
                    <option value="false">{t('admin.offerings.ruleHasToolsFalse')}</option>
                  </NativeSelect>
                  <NativeSelect
                    value={ruleSurface}
                    onChange={(e) => setRuleSurface(e.target.value as 'any' | 'sync' | 'sse' | 'ws')}
                    className="font-mono text-xs"
                  >
                    <option value="any">{t('admin.offerings.ruleSurfaceAny')}</option>
                    <option value="sync">{t('admin.offerings.ruleSurfaceSync')}</option>
                    <option value="sse">{t('admin.offerings.ruleSurfaceSse')}</option>
                    <option value="ws">{t('admin.offerings.ruleSurfaceWs')}</option>
                  </NativeSelect>
                  <Input
                    value={ruleInMods}
                    onChange={(e) => setRuleInMods(e.target.value)}
                    placeholder={t('admin.offerings.ruleInModPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Input
                    type="number"
                    min={0}
                    value={ruleMinChars}
                    onChange={(e) => setRuleMinChars(e.target.value)}
                    placeholder={t('admin.offerings.ruleMinCharsPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Input
                    type="number"
                    min={0}
                    value={ruleMaxChars}
                    onChange={(e) => setRuleMaxChars(e.target.value)}
                    placeholder={t('admin.offerings.ruleMaxCharsPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <NativeSelect
                    value={ruleTargetRole}
                    onChange={(e) => setRuleTargetRole(e.target.value)}
                    className="font-mono text-xs"
                  >
                    {roles.map((r) => (
                      <option key={r.role_id} value={r.role_id}>
                        role={r.role_id}
                      </option>
                    ))}
                  </NativeSelect>
                  <NativeSelect
                    value={ruleStrategy}
                    onChange={(e) =>
                      setRuleStrategy(
                        e.target.value as 'priority' | 'lowest_cost' | 'lowest_latency' | 'highest_capacity',
                      )
                    }
                    className="font-mono text-xs"
                  >
                    <option value="priority">strategy=priority</option>
                    <option value="lowest_cost">strategy=lowest_cost</option>
                    <option value="lowest_latency">strategy=lowest_latency</option>
                    <option value="highest_capacity">strategy=highest_capacity</option>
                  </NativeSelect>
                  <Input
                    value={ruleReqTier}
                    onChange={(e) => setRuleReqTier(e.target.value)}
                    placeholder={t('admin.offerings.resolverTierPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Input
                    type="number"
                    min={1}
                    value={ruleMinCtx}
                    onChange={(e) => setRuleMinCtx(e.target.value)}
                    placeholder={t('admin.offerings.resolverMinCtxPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Input
                    type="number"
                    min={0}
                    step="0.0001"
                    value={ruleMaxCost}
                    onChange={(e) => setRuleMaxCost(e.target.value)}
                    placeholder={t('admin.offerings.resolverMaxCostPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Input
                    type="number"
                    min={1}
                    value={ruleMaxLatency}
                    onChange={(e) => setRuleMaxLatency(e.target.value)}
                    placeholder={t('admin.offerings.resolverMaxLatencyPlaceholder')}
                    className="font-mono text-xs"
                  />
                  <Button type="submit">
                    <Plus className="size-3.5" /> {t('admin.offerings.ruleRegisterBtn')}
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
                    <TableHead>{t('admin.offerings.colRule')}</TableHead>
                    <TableHead>{t('admin.offerings.colRuleMatch')}</TableHead>
                    <TableHead>{t('admin.offerings.colRuleTarget')}</TableHead>
                    <TableHead className="text-right">{t('admin.offerings.colActions')}</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {rules.map((rule) => {
                    const m = rule.match || {};
                    const isEditingRule = editingRuleId === rule.rule_id;
                    const predicates: string[] = [];
                    if (m.task_tag) predicates.push(`task_tag=${m.task_tag}`);
                    if (typeof m.has_tools === 'boolean') predicates.push(`has_tools=${String(m.has_tools)}`);
                    if (Array.isArray(m.input_modalities_contains) && m.input_modalities_contains.length > 0) {
                      predicates.push(`in=[${m.input_modalities_contains.join(',')}]`);
                    }
                    if (m.execution_surface) predicates.push(`surface=${m.execution_surface}`);
                    if (typeof m.min_prompt_chars === 'number') predicates.push(`chars>=${m.min_prompt_chars}`);
                    if (typeof m.max_prompt_chars === 'number') predicates.push(`chars<=${m.max_prompt_chars}`);
                    const roleCandidates = (offeringsByRole.get(rule.target_model_role) ?? []).filter(
                      (o) =>
                        o.enabled &&
                        (!rule.required_tier || (o.tier ?? 'balanced') === rule.required_tier),
                    );
                    const topRuleCandidate = roleCandidates[0] ?? null;
                    return (
                      <TableRow key={rule.rule_id}>
                        <TableCell>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-mono text-xs font-semibold">{rule.rule_id}</span>
                            {isEditingRule ? (
                              <Input
                                type="number"
                                min={0}
                                value={editRulePriority}
                                onChange={(e) => setEditRulePriority(e.target.value)}
                                className="h-6 w-20 font-mono text-[11px]"
                                placeholder="prio"
                              />
                            ) : (
                              <Badge variant="outline" className="font-mono text-[10px] tabular-nums">
                                {t('admin.offerings.priorityBadge', { priority: rule.priority })}
                              </Badge>
                            )}
                            <Badge variant={rule.enabled ? 'success' : 'secondary'} className="font-mono text-[10px] tabular-nums">
                              <StatusBadgeIcon
                                status={rule.enabled ? 'enabled' : 'disabled'}
                                className="size-3 shrink-0"
                              />
                              {rule.enabled ? t('common.enabled') : t('common.disabled')} · v{rule.version}
                            </Badge>
                          </div>
                          <div className="mt-0.5 text-xs font-medium">{rule.display_name}</div>
                          {rule.description && (
                            <div className="mt-0.5 text-[11px] text-muted-foreground">{rule.description}</div>
                          )}
                        </TableCell>
                        <TableCell>
                          <div className="flex flex-wrap gap-1">
                            <Badge variant="outline" className="font-mono text-[10px]">
                              scope={rule.tenant_scope ?? t('common.global')}
                            </Badge>
                            {predicates.length === 0 ? (
                              <Badge variant="secondary" className="font-mono text-[10px]">
                                catch-all (*)
                              </Badge>
                            ) : (
                              predicates.map((p) => (
                                <Badge key={p} variant="secondary" className="font-mono text-[10px]">
                                  {p}
                                </Badge>
                              ))
                            )}
                          </div>
                        </TableCell>
                        <TableCell>
                          {isEditingRule ? (
                            <div className="grid grid-cols-2 gap-1.5">
                              <NativeSelect
                                value={editRuleStrategy}
                                onChange={(e) =>
                                  setEditRuleStrategy(
                                    e.target.value as 'priority' | 'lowest_cost' | 'lowest_latency' | 'highest_capacity',
                                  )
                                }
                                className="h-7 font-mono text-[11px]"
                              >
                                <option value="priority">priority</option>
                                <option value="lowest_cost">lowest_cost</option>
                                <option value="lowest_latency">lowest_latency</option>
                                <option value="highest_capacity">highest_capacity</option>
                              </NativeSelect>
                              <Input
                                value={editRuleTier}
                                onChange={(e) => setEditRuleTier(e.target.value)}
                                className="h-7 font-mono text-[11px]"
                                placeholder="tier"
                              />
                              <Input
                                type="number"
                                min={0}
                                step="0.0001"
                                value={editRuleMaxCost}
                                onChange={(e) => setEditRuleMaxCost(e.target.value)}
                                className="h-7 font-mono text-[11px]"
                                placeholder="max cost/1k"
                              />
                              <Input
                                type="number"
                                min={1}
                                value={editRuleMaxLatency}
                                onChange={(e) => setEditRuleMaxLatency(e.target.value)}
                                className="h-7 font-mono text-[11px]"
                                placeholder="max p50 ms"
                              />
                            </div>
                          ) : (
                            <div className="flex flex-wrap gap-1">
                              <Badge variant="secondary" className="gap-1 font-mono text-[10px] [&>svg]:size-3.5">
                                <ModelIcon
                                  modelId={rule.target_model_role}
                                  icon={rule.target_model_role === 'text_chat' ? 'bot' : undefined}
                                  modelRole={rule.target_model_role}
                                  className="size-3.5 shrink-0"
                                />
                                {rule.target_model_role}
                              </Badge>
                              {topRuleCandidate && (
                                <Badge
                                  variant="outline"
                                  className="max-w-full gap-1 font-mono text-[10px] font-normal [&>svg]:size-3.5"
                                  title={`${topRuleCandidate.offering_id} (${topRuleCandidate.provider_id} / ${topRuleCandidate.model_id})`}
                                >
                                  <ModelIcon
                                    modelId={topRuleCandidate.model_id}
                                    offeringIcon={topRuleCandidate.icon}
                                    providerIcon={providerById.get(topRuleCandidate.provider_id)?.icon ?? null}
                                    modelRole={topRuleCandidate.model_role}
                                    className="size-3.5 shrink-0"
                                  />
                                  <span className="truncate">{topRuleCandidate.model_id}</span>
                                </Badge>
                              )}
                              <Badge variant="outline" className="font-mono text-[10px]">
                                {rule.selection_strategy}
                              </Badge>
                              {rule.required_tier && (
                                <Badge variant="outline" className="font-mono text-[10px]">
                                  tier={rule.required_tier}
                                </Badge>
                              )}
                              {rule.min_context_window != null && rule.min_context_window > 0 && (
                                <Badge variant="outline" className="font-mono text-[10px]">
                                  ctx&gt;={rule.min_context_window.toLocaleString()}
                                </Badge>
                              )}
                              {rule.max_cost_per_1k_tokens != null && (
                                <Badge variant="outline" className="font-mono text-[10px]">
                                  cost&lt;=${Number(rule.max_cost_per_1k_tokens).toFixed(4)}
                                </Badge>
                              )}
                              {rule.max_latency_ms != null && rule.max_latency_ms > 0 && (
                                <Badge variant="outline" className="font-mono text-[10px]">
                                  p50&lt;={rule.max_latency_ms}ms
                                </Badge>
                              )}
                            </div>
                          )}
                        </TableCell>
                        <TableCell className="text-right">
                          {canWrite && (
                            <div className="inline-flex gap-1.5">
                              {isEditingRule ? (
                                <>
                                  <Button
                                    type="button"
                                    size="xs"
                                    disabled={savingRuleId === rule.rule_id}
                                    onClick={() => void saveEditRule(rule)}
                                  >
                                    {t('admin.offerings.saveBtn')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="ghost"
                                    size="xs"
                                    onClick={() => setEditingRuleId(null)}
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
                                    onClick={() => startEditRule(rule)}
                                  >
                                    {t('admin.offerings.editBtn')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="secondary"
                                    size="xs"
                                    onClick={() => void toggleRuleEnabled(rule)}
                                  >
                                    {rule.enabled ? t('common.disable') : t('common.enable')}
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="destructive"
                                    size="xs"
                                    onClick={() => void deleteRule(rule)}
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
                  {rules.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                        {t('admin.offerings.rulesEmpty')}
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <div className="flex min-w-0 items-center gap-2.5">
                <AdminSectionIcon section="routing" badged size="sm" />
                <div className="min-w-0">
                  <CardTitle className="text-sm">{t('admin.offerings.ruleEvalCard')}</CardTitle>
                  <CardDescription className="text-xs">{t('admin.offerings.ruleEvalDesc')}</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <form onSubmit={handleEvaluateRules} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <Input
                  value={evalTenant}
                  onChange={(e) => setEvalTenant(e.target.value)}
                  placeholder={t('admin.offerings.resolverTenantPlaceholder')}
                  className="font-mono text-xs"
                  required
                />
                <Input
                  value={evalTaskTag}
                  onChange={(e) => setEvalTaskTag(e.target.value)}
                  placeholder={t('admin.offerings.ruleTaskTagPlaceholder')}
                  className="font-mono text-xs"
                />
                <Input
                  type="number"
                  min={0}
                  value={evalPromptChars}
                  onChange={(e) => setEvalPromptChars(e.target.value)}
                  placeholder={t('admin.offerings.ruleEvalPromptCharsPlaceholder')}
                  className="font-mono text-xs"
                />
                <Input
                  value={evalInMods}
                  onChange={(e) => setEvalInMods(e.target.value)}
                  placeholder={t('admin.offerings.inModPlaceholder')}
                  className="font-mono text-xs"
                />
                <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
                  <label className="flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={evalHasTools}
                      onChange={(e) => setEvalHasTools(e.target.checked)}
                      className="size-3.5 rounded border-input accent-primary"
                    />
                    {t('admin.offerings.ruleEvalHasToolsLabel')}
                  </label>
                  <label className="flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={evalUseCircuit}
                      onChange={(e) => setEvalUseCircuit(e.target.checked)}
                      className="size-3.5 rounded border-input accent-primary"
                    />
                    {t('admin.offerings.resolverUseCircuit')}
                  </label>
                  <label className="flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={evalUseLiveTelemetry}
                      onChange={(e) => setEvalUseLiveTelemetry(e.target.checked)}
                      className="size-3.5 rounded border-input accent-primary"
                    />
                    {t('admin.offerings.useLiveTelemetry')}
                  </label>
                </div>
                <Button type="submit">
                  <GitFork className="size-3.5" /> {t('admin.offerings.ruleEvalBtn')}
                </Button>
              </form>

              {ruleEvaluation && (
                <div className="space-y-2 rounded-lg border border-border bg-muted/30 p-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={ruleEvaluation.matched ? 'success' : 'destructive'} className="font-mono text-xs">
                      <StatusBadgeIcon
                        status={ruleEvaluation.matched ? 'ready' : 'rejected'}
                        className="size-3 shrink-0"
                      />
                      {ruleEvaluation.matched && ruleEvaluation.matched_rule
                        ? t('admin.offerings.ruleEvalMatched', {
                            rule: ruleEvaluation.matched_rule.rule_id,
                            role: ruleEvaluation.matched_rule.target_model_role,
                          })
                        : t('admin.offerings.ruleEvalRejected', { reason: ruleEvaluation.reason })}
                    </Badge>
                  </div>
                  {ruleEvaluation.matched && ruleEvaluation.resolution?.selected && ruleEvaluation.resolution.provider && (
                    <div className="rounded-md border border-border bg-background p-3 font-mono text-xs">
                      <div className="flex items-center gap-2 font-semibold">
                        <span className="inline-flex size-6 shrink-0 items-center justify-center rounded-md border border-border/70 bg-muted/40">
                          <ModelIcon
                            modelId={ruleEvaluation.resolution.selected.model_id}
                            offeringIcon={ruleEvaluation.resolution.selected.icon}
                            providerIcon={providerById.get(ruleEvaluation.resolution.provider.provider_id)?.icon ?? null}
                            modelRole={ruleEvaluation.resolution.selected.model_role}
                            className="size-3.5 shrink-0"
                          />
                        </span>
                        <span className="min-w-0 truncate">
                          {ruleEvaluation.resolution.selected.offering_id} ({ruleEvaluation.resolution.selected.model_id}) →{' '}
                          {ruleEvaluation.resolution.provider.provider_id}
                        </span>
                      </div>
                      <div className="mt-1 text-[11px] text-muted-foreground tabular-nums">
                        strategy={ruleEvaluation.matched_rule?.selection_strategy} · tier=
                        {ruleEvaluation.resolution.selected.tier ?? 'balanced'} · ctx=
                        {ruleEvaluation.resolution.selected.context_window.toLocaleString()} · fallbacks=
                        {ruleEvaluation.resolution.fallbacks.length}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* SUB-TAB 4: ROLE ROUTING RESOLVER SIMULATOR */}
      {subTab === 'resolver' && (
        <Card>
          <CardHeader className="pb-2">
            <div className="flex min-w-0 items-center gap-2.5">
              <AdminSectionIcon section="routing" badged size="sm" />
              <div className="min-w-0">
                <CardTitle className="text-sm">{t('admin.offerings.resolverCard')}</CardTitle>
                <CardDescription className="text-xs">{t('admin.offerings.resolverDesc')}</CardDescription>
              </div>
            </div>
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
              <NativeSelect
                value={resStrategy}
                onChange={(e) =>
                  setResStrategy(e.target.value as 'priority' | 'lowest_cost' | 'lowest_latency' | 'highest_capacity')
                }
                className="font-mono text-xs"
              >
                <option value="priority">strategy=priority</option>
                <option value="lowest_cost">strategy=lowest_cost</option>
                <option value="lowest_latency">strategy=lowest_latency</option>
                <option value="highest_capacity">strategy=highest_capacity</option>
              </NativeSelect>
              <Input
                value={resReqTier}
                onChange={(e) => setResReqTier(e.target.value)}
                placeholder={t('admin.offerings.resolverTierPlaceholder')}
                className="font-mono text-xs"
              />
              <Input
                type="number"
                min={1}
                value={resMinCtx}
                onChange={(e) => setResMinCtx(e.target.value)}
                placeholder={t('admin.offerings.resolverMinCtxPlaceholder')}
                className="font-mono text-xs"
              />
              <Input
                type="number"
                min={0}
                step="0.0001"
                value={resMaxCost}
                onChange={(e) => setResMaxCost(e.target.value)}
                placeholder={t('admin.offerings.resolverMaxCostPlaceholder')}
                className="font-mono text-xs"
              />
              <Input
                type="number"
                min={0}
                value={resMaxLatency}
                onChange={(e) => setResMaxLatency(e.target.value)}
                placeholder={t('admin.offerings.resolverMaxLatencyPlaceholder')}
                className="font-mono text-xs"
              />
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
              <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground sm:col-span-2">
                <label className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={resUseCircuit}
                    onChange={(e) => setResUseCircuit(e.target.checked)}
                    className="size-3.5 rounded border-input accent-primary"
                  />
                  {t('admin.offerings.resolverUseCircuit')}
                </label>
                <label className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={resUseLiveTelemetry}
                    onChange={(e) => setResUseLiveTelemetry(e.target.checked)}
                    className="size-3.5 rounded border-input accent-primary"
                  />
                  {t('admin.offerings.useLiveTelemetry')}
                </label>
              </div>
              <div>
                <Button type="submit">
                  <Route className="size-3.5" /> {t('admin.offerings.resolverBtn')}
                </Button>
              </div>
            </form>

            {resolution && (
              <div className="space-y-3 rounded-lg border border-border bg-muted/30 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={resolution.matched ? 'success' : 'destructive'} className="font-mono text-xs">
                    <StatusBadgeIcon
                      status={resolution.matched ? 'ready' : 'rejected'}
                      className="size-3 shrink-0"
                    />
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
                      <div className="mt-1.5 flex items-center gap-2 font-mono text-xs font-semibold">
                        <span className="inline-flex size-6 shrink-0 items-center justify-center rounded-md border border-border/70 bg-muted/40">
                          <ModelIcon
                            modelId={resolution.selected.model_id}
                            offeringIcon={resolution.selected.icon}
                            providerIcon={providerById.get(resolution.provider.provider_id)?.icon ?? null}
                            modelRole={resolution.selected.model_role}
                            className="size-3.5 shrink-0"
                          />
                        </span>
                        <span className="min-w-0 truncate">
                          {resolution.selected.offering_id} ({resolution.selected.model_id})
                        </span>
                      </div>
                      <div className="mt-1 font-mono text-[11px] text-muted-foreground tabular-nums">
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
                        <ul className="mt-1.5 space-y-1.5">
                          {resolution.fallbacks.map((fb, idx) => (
                            <li key={fb.offering.offering_id} className="flex min-w-0 items-center gap-1.5 font-mono text-[11px] tabular-nums">
                              <ModelIcon
                                modelId={fb.offering.model_id}
                                offeringIcon={fb.offering.icon}
                                providerIcon={providerById.get(fb.provider.provider_id)?.icon ?? null}
                                modelRole={fb.offering.model_role}
                                className="size-3.5 shrink-0"
                              />
                              <span className="min-w-0 truncate">
                                #{idx + 1} {fb.offering.offering_id} ({fb.offering.model_id}) → {fb.provider.provider_id} [
                                {t('admin.offerings.priorityBadge', { priority: fb.offering.priority })}]
                              </span>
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
                    <ul className="mt-1.5 space-y-1.5">
                      {resolution.rejected_candidates.map((rc) => {
                        const matchedOff = offeringById.get(rc.offering_id);
                        return (
                          <li
                            key={`${rc.offering_id}-${rc.reason}`}
                            className={cn('flex min-w-0 items-center gap-1.5 font-mono text-[11px] text-muted-foreground')}
                          >
                            <ModelIcon
                              modelId={rc.model_id}
                              offeringIcon={matchedOff?.icon}
                              providerIcon={matchedOff ? (providerById.get(matchedOff.provider_id)?.icon ?? null) : null}
                              modelRole={matchedOff?.model_role}
                              className="size-3.5 shrink-0 opacity-75"
                            />
                            <span className="min-w-0 truncate">
                              {rc.offering_id} ({rc.model_id}): {rc.reason}
                            </span>
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* SUB-TAB 5: ZERO-PII ROUTING DECISIONS AUDIT TRAIL & ANALYTICS */}
      {subTab === 'decisions' && (
        <div className="space-y-4">
          {analytics && (
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Card>
                <CardContent className="p-3.5">
                  <div className="text-[11px] text-muted-foreground">{t('admin.offerings.kpiTotalRouted')}</div>
                  <div className="mt-1 font-mono text-lg font-semibold tabular-nums">
                    {analytics.total_decisions.toLocaleString()}
                  </div>
                  <div className="mt-0.5 font-mono text-[10px] text-muted-foreground tabular-nums">
                    ok={analytics.succeeded_count} · fail={analytics.failed_count} · rej={analytics.rejected_count}
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-3.5">
                  <div className="text-[11px] text-muted-foreground">{t('admin.offerings.kpiSuccessRate')}</div>
                  <div className="mt-1 font-mono text-lg font-semibold tabular-nums">
                    {(analytics.success_rate * 100).toFixed(1)}%
                  </div>
                  <div className="mt-0.5 font-mono text-[10px] text-muted-foreground tabular-nums">
                    sync={analytics.by_surface.sync ?? 0} · sse={analytics.by_surface.sse ?? 0} · ws=
                    {analytics.by_surface.ws ?? 0}
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-3.5">
                  <div className="text-[11px] text-muted-foreground">{t('admin.offerings.kpiFailoverRate')}</div>
                  <div className="mt-1 font-mono text-lg font-semibold tabular-nums">
                    {(analytics.failover_rate * 100).toFixed(1)}%
                  </div>
                  <div className="mt-0.5 font-mono text-[10px] text-muted-foreground tabular-nums">
                    {t('admin.offerings.kpiFailoverCount', { count: analytics.failover_count })}
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-3.5">
                  <div className="text-[11px] text-muted-foreground">{t('admin.offerings.kpiLatency')}</div>
                  <div className="mt-1 font-mono text-lg font-semibold tabular-nums">
                    {analytics.p50_latency_ms != null ? `${analytics.p50_latency_ms}ms` : '--'}
                  </div>
                  <div className="mt-0.5 font-mono text-[10px] text-muted-foreground tabular-nums">
                    p95={analytics.p95_latency_ms != null ? `${analytics.p95_latency_ms}ms` : '--'} · avg=
                    {analytics.avg_latency_ms != null ? `${analytics.avg_latency_ms}ms` : '--'}
                  </div>
                </CardContent>
              </Card>
            </div>
          )}

          {analytics && (analytics.by_rule.length > 0 || analytics.by_model.length > 0) && (
            <Card>
              <CardContent className="grid grid-cols-1 gap-3 p-3.5 md:grid-cols-2">
                <div>
                  <div className="flex items-center gap-2 text-[11px] font-medium text-muted-foreground">
                    <AdminSectionIcon section="routing" badged size="sm" />
                    <span>{t('admin.offerings.kpiTopRules')}</span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {analytics.by_rule.slice(0, 6).map((r) => (
                      <Badge key={r.rule_id} variant="secondary" className="font-mono text-[10px] tabular-nums">
                        {r.rule_id} ×{r.count}
                        {r.avg_latency_ms != null ? ` · ${r.avg_latency_ms}ms` : ''}
                      </Badge>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="flex items-center gap-2 text-[11px] font-medium text-muted-foreground">
                    <AdminSectionIcon section="models" badged size="sm" />
                    <span>{t('admin.offerings.kpiTopModels')}</span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {analytics.by_model.slice(0, 6).map((m) => {
                      const matchedOff = offeringByModelId.get(m.model_id);
                      const provIcon = matchedOff ? (providerById.get(matchedOff.provider_id)?.icon ?? null) : null;
                      return (
                        <Badge
                          key={m.model_id}
                          variant="outline"
                          className="gap-1.5 font-mono text-[10px] tabular-nums [&>svg]:size-3.5"
                        >
                          <ModelIcon
                            modelId={m.model_id}
                            offeringIcon={matchedOff?.icon}
                            providerIcon={provIcon}
                            modelRole={matchedOff?.model_role}
                            className="size-3.5 shrink-0"
                          />
                          <span>
                            {m.model_id} ×{m.count}
                            {m.avg_latency_ms != null ? ` · ${m.avg_latency_ms}ms` : ''}
                          </span>
                        </Badge>
                      );
                    })}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader className="pb-2">
              <div className="flex min-w-0 items-center gap-2.5">
                <AdminSectionIcon section="routing" badged size="sm" />
                <div className="min-w-0">
                  <CardTitle className="text-sm">{t('admin.offerings.decisionsCard')}</CardTitle>
                  <CardDescription className="text-xs">{t('admin.offerings.decisionsDesc')}</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void loadDecisions(decTenantFilter, decOutcomeFilter, decWindowFilter);
                }}
                className="flex flex-wrap items-center gap-2"
              >
                <Input
                  value={decTenantFilter}
                  onChange={(e) => setDecTenantFilter(e.target.value)}
                  placeholder={t('admin.offerings.decisionsTenantPlaceholder')}
                  className="w-48 font-mono text-xs"
                />
                <NativeSelect
                  value={decOutcomeFilter}
                  onChange={(e) =>
                    setDecOutcomeFilter(e.target.value as '' | 'succeeded' | 'failed' | 'rejected')
                  }
                  className="w-44 font-mono text-xs"
                >
                  <option value="">{t('admin.offerings.decisionsOutcomeAll')}</option>
                  <option value="succeeded">{t('admin.offerings.decisionsOutcomeSucceeded')}</option>
                  <option value="failed">{t('admin.offerings.decisionsOutcomeFailed')}</option>
                  <option value="rejected">{t('admin.offerings.decisionsOutcomeRejected')}</option>
                </NativeSelect>
                <NativeSelect
                  value={decWindowFilter}
                  onChange={(e) => setDecWindowFilter(e.target.value as '' | '1' | '24' | '168')}
                  className="w-36 font-mono text-xs"
                >
                  <option value="">{t('admin.offerings.decisionsWindowAll')}</option>
                  <option value="1">{t('admin.offerings.decisionsWindow1h')}</option>
                  <option value="24">{t('admin.offerings.decisionsWindow24h')}</option>
                  <option value="168">{t('admin.offerings.decisionsWindow7d')}</option>
                </NativeSelect>
                <Button type="submit" size="sm" variant="outline">
                  <RefreshCw className="size-3.5" /> {t('admin.offerings.decisionsFilterBtn')}
                </Button>
              </form>

              <div className="overflow-x-auto rounded-md border border-border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>{t('admin.offerings.colDecisionContext')}</TableHead>
                      <TableHead>{t('admin.offerings.colDecisionRule')}</TableHead>
                      <TableHead>{t('admin.offerings.colDecisionExecution')}</TableHead>
                      <TableHead className="text-right">{t('admin.offerings.colDecisionOutcome')}</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {decisions.map((d) => {
                      const matchedOff =
                        (d.executed_offering_id ? offeringById.get(d.executed_offering_id) : undefined) ??
                        (d.executed_model_id ? offeringByModelId.get(d.executed_model_id) : undefined);
                      const matchedProvIcon =
                        (d.executed_provider_id ? providerById.get(d.executed_provider_id)?.icon : undefined) ??
                        (matchedOff ? providerById.get(matchedOff.provider_id)?.icon : undefined) ??
                        null;
                      return (
                      <TableRow key={d.decision_id}>
                        <TableCell>
                          <div className="flex flex-wrap items-center gap-1">
                            <Badge variant="outline" className="font-mono text-[10px]">
                              {d.tenant_id}
                            </Badge>
                            <Badge variant="secondary" className="font-mono text-[10px]">
                              {d.execution_surface}
                            </Badge>
                            <span className="font-mono text-[11px] text-muted-foreground">{d.principal_id}</span>
                          </div>
                          <div className="mt-1 font-mono text-[10px] text-muted-foreground tabular-nums">
                            {d.created_at} · #{d.seq}
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="flex flex-wrap items-center gap-1">
                            <Badge variant="outline" className="font-mono text-[10px]">
                              {d.requested_mode}
                            </Badge>
                            {d.task_tag && (
                              <Badge variant="secondary" className="font-mono text-[10px]">
                                tag={d.task_tag}
                              </Badge>
                            )}
                            {d.matched_rule_id && (
                              <Badge variant="default" className="font-mono text-[10px]">
                                {d.matched_rule_id}
                              </Badge>
                            )}
                          </div>
                          {d.model_role && (
                            <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                              role={d.model_role} · {d.selection_strategy}
                            </div>
                          )}
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-1.5 font-mono text-xs font-medium">
                            {d.executed_model_id && (
                              <ModelIcon
                                modelId={d.executed_model_id}
                                offeringIcon={matchedOff?.icon}
                                providerIcon={matchedProvIcon}
                                modelRole={d.model_role || matchedOff?.model_role}
                                className="size-3.5 shrink-0"
                              />
                            )}
                            <span className="min-w-0 truncate">
                              {d.executed_model_id || '--'}
                              {d.executed_provider_id ? ` @ ${d.executed_provider_id}` : ''}
                            </span>
                          </div>
                          <div className="mt-0.5 flex flex-wrap items-center gap-1 font-mono text-[10px] text-muted-foreground">
                            {d.executed_offering_id && <span>{d.executed_offering_id}</span>}
                            {d.failover_used && (
                              <Badge variant="warning" className="font-mono text-[10px]">
                                <StatusBadgeIcon status="warning" className="size-3 shrink-0" />
                                {t('admin.offerings.decisionsFailoverBadge')}
                              </Badge>
                            )}
                          </div>
                        </TableCell>
                        <TableCell className="text-right">
                          <div className="flex flex-col items-end gap-1">
                            <Badge
                              variant={
                                d.outcome === 'succeeded'
                                  ? 'success'
                                  : d.outcome === 'failed'
                                    ? 'destructive'
                                    : 'warning'
                              }
                              className="font-mono text-[10px] tabular-nums"
                            >
                              <StatusBadgeIcon
                                status={d.outcome === 'succeeded' ? 'completed' : d.outcome}
                                className="size-3 shrink-0"
                              />
                              {d.outcome}
                              {d.executed_latency_ms > 0 ? ` · ${d.executed_latency_ms}ms` : ''}
                            </Badge>
                            {d.error_code && (
                              <span className="max-w-[220px] truncate font-mono text-[10px] text-destructive">
                                {d.error_code}
                              </span>
                            )}
                          </div>
                        </TableCell>
                      </TableRow>
                      );
                    })}
                    {decisions.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4} className="py-8 text-center text-xs text-muted-foreground">
                          {t('admin.offerings.decisionsEmpty')}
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
    </div>
  );
}
