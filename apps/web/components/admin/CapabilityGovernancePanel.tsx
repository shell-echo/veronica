import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ExternalLink,
  Plus,
  Puzzle,
  RefreshCw,
  Save,
} from 'lucide-react';
import {
  createEmptyUiCapabilityManifest,
  fetchUiCapabilityManifest,
  isValidCapabilityId,
  resolveManifestLocalizedText,
  type UiCapabilityManifestV1,
} from '@/lib/capabilities/uiCapabilityManifest';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import {
  AdminSectionIcon,
  CapabilityProfileIcon,
  ExtensionVisualIcon,
  GovernedModuleIcon,
  SectionIconBadge,
  SkillVisualIcon,
  StatusBadgeIcon,
} from '@/components/ui/semanticIcons';
import { Switch } from '@/components/ui/switch';
import { SandboxInteractionPolicyCard } from '@/components/admin/SandboxInteractionPolicyCard';

interface EntitlementDoc {
  tenant_id: string;
  version: number;
  provisioned: boolean;
  sandbox_enabled: boolean;
  allowed_sandbox_profiles: string[];
  max_sandbox_connections: number;
  allowed_skill_packages: string[];
  allowed_module_ids: string[];
  allow_tenant_custom_modules: boolean;
  allow_tenant_custom_skills?: boolean;
  max_tenant_custom_skills?: number;
  allow_tenant_custom_extensions?: boolean;
  max_tenant_custom_extensions?: number;
  allowed_ui_skills: string[];
  allowed_ui_extensions: string[];
  updated_by: string;
  updated_at: number;
  reason: string;
}

interface AvailableCatalog {
  sandbox_profiles: Array<{
    alias: string;
    canonical_ref: string;
    default_enabled: boolean;
    classification: string;
  }>;
  skill_packages: string[];
  module_ids: string[];
}

interface EntitlementResponse {
  tenant_id: string;
  enforced: boolean;
  entitlement: EntitlementDoc;
  available_catalog: AvailableCatalog;
}

interface ApplicationProfileDoc {
  tenant_id: string;
  app_id: string;
  version: number;
  state: 'active' | 'disabled';
  display_name: string;
  description: string;
  default_sandbox_connection_id: string | null;
  allowed_sandbox_profiles: string[];
  allowed_module_ids: string[];
  allowed_skill_packages: string[];
  allowed_ui_skills: string[];
  default_ui_skill_id: string | null;
  allowed_ui_extensions: string[];
  allowed_tenant_skills?: string[];
  default_tenant_skill_id?: string | null;
  allowed_tenant_extensions?: string[];
  updated_by: string;
  updated_at: number;
  reason: string;
}

interface TenantApplicationsResponse {
  tenant_id: string;
  enforced: boolean;
  tenant_entitlement: {
    enforced: boolean;
    entitlement_version: number;
    sandbox_enabled: boolean;
    allowed_sandbox_profiles: string[];
    max_sandbox_connections: number;
    allow_tenant_custom_modules: boolean;
    allow_tenant_custom_skills?: boolean;
    max_tenant_custom_skills?: number;
    allow_tenant_custom_extensions?: boolean;
    max_tenant_custom_extensions?: number;
    allowed_ui_skills: string[];
    allowed_ui_extensions: string[];
  };
  applications: ApplicationProfileDoc[];
}

function toggleInList(list: string[], value: string): string[] {
  return list.includes(value) ? list.filter((x) => x !== value) : [...list, value];
}

function parseManualIdTokens(rawInput: string): { valid: string[]; invalid: string[] } {
  const valid: string[] = [];
  const invalid: string[] = [];
  const seen = new Set<string>();
  for (const part of rawInput.split(/[,\s]+/)) {
    const token = part.trim().toLowerCase();
    if (!token) continue;
    if (!isValidCapabilityId(token)) {
      invalid.push(token);
      continue;
    }
    if (!seen.has(token)) {
      seen.add(token);
      valid.push(token);
    }
  }
  return { valid, invalid };
}

function useUiCapabilityManifest(): UiCapabilityManifestV1 {
  const [manifest, setManifest] = useState<UiCapabilityManifestV1>(() =>
    createEmptyUiCapabilityManifest(),
  );

  useEffect(() => {
    const ctrl = new AbortController();
    void fetchUiCapabilityManifest({ signal: ctrl.signal }).then((res) => {
      if (!ctrl.signal.aborted && res.ok) {
        setManifest(res.manifest);
      }
    });
    return () => {
      safeAbort(ctrl);
    };
  }, []);

  return manifest;
}

export function PlatformEntitlementsPanel({
  csrf,
  canWrite,
  tenantOptions,
  defaultTenantId,
}: {
  csrf: string;
  canWrite: boolean;
  tenantOptions: Array<{ tenant_id: string; display_name: string; state: string }>;
  defaultTenantId: string;
}) {
  const { t, locale } = useI18n();
  const [selectedTenant, setSelectedTenant] = useState(defaultTenantId || tenantOptions[0]?.tenant_id || 'acme');
  const [loadedTenantId, setLoadedTenantId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const loadSeqRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const [version, setVersion] = useState(0);
  const [provisioned, setProvisioned] = useState(false);
  const [catalog, setCatalog] = useState<AvailableCatalog>({
    sandbox_profiles: [],
    skill_packages: [],
    module_ids: [],
  });

  const [sandboxEnabled, setSandboxEnabled] = useState(false);
  const [maxSandboxConnections, setMaxSandboxConnections] = useState('2');
  const [allowedProfiles, setAllowedProfiles] = useState<string[]>([]);
  const [allowedSkillPackages, setAllowedSkillPackages] = useState<string[]>([]);
  const [allowedModules, setAllowedModules] = useState<string[]>([]);
  const [allowCustomModules, setAllowCustomModules] = useState(false);
  const [allowCustomSkills, setAllowCustomSkills] = useState(false);
  const [maxCustomSkills, setMaxCustomSkills] = useState('20');
  const [allowCustomExtensions, setAllowCustomExtensions] = useState(false);
  const [maxCustomExtensions, setMaxCustomExtensions] = useState('20');
  const [allowedUiSkills, setAllowedUiSkills] = useState<string[]>([]);
  const [allowedUiExtensions, setAllowedUiExtensions] = useState<string[]>([]);
  const [manualUiSkillInput, setManualUiSkillInput] = useState('');
  const [manualUiExtInput, setManualUiExtInput] = useState('');
  const [reason, setReason] = useState('');
  const uiManifest = useUiCapabilityManifest();

  useEffect(() => {
    if (!selectedTenant && tenantOptions.length > 0) {
      setSelectedTenant(tenantOptions[0].tenant_id);
    }
  }, [selectedTenant, tenantOptions]);

  const loadEntitlement = useCallback(async (tid: string) => {
    const target = tid.trim();
    if (!target) return;
    // P1-10: Abort prior tenant fetch, increment sequence, and clear loadedTenantId synchronously
    // so stale responses from Tenant A can NEVER overwrite Tenant B's form or submit cross-tenant!
    safeAbort(abortRef.current);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const seq = ++loadSeqRef.current;
    setLoadedTenantId(null);
    setLoading(true);
    setError(null);
    let res;
    try {
      res = await apiJson<EntitlementResponse>(
        `/api/platform/tenants/${encodeURIComponent(target)}/capabilities/entitlements`,
        { signal: ctrl.signal },
      );
    } catch (err) {
      if (ctrl.signal.aborted || seq !== loadSeqRef.current) return;
      setLoading(false);
      setLoadedTenantId(null);
      setError(err instanceof Error ? err.message : t('admin.capabilities.loadError'));
      return;
    }
    if (ctrl.signal.aborted || seq !== loadSeqRef.current) return;
    setLoading(false);
    if (!res.ok) {
      setLoadedTenantId(null);
      setError(res.error || t('admin.capabilities.loadError'));
      return;
    }
    const ent = res.data.entitlement;
    if (ent.tenant_id !== target) {
      setLoadedTenantId(null);
      setError(t('admin.capabilities.loadError'));
      return;
    }
    setLoadedTenantId(ent.tenant_id);
    setVersion(ent.version);
    setProvisioned(ent.provisioned);
    setCatalog(res.data.available_catalog);
    setSandboxEnabled(ent.sandbox_enabled);
    setMaxSandboxConnections(String(ent.max_sandbox_connections));
    setAllowedProfiles(ent.allowed_sandbox_profiles ?? []);
    setAllowedSkillPackages(ent.allowed_skill_packages ?? []);
    setAllowedModules(ent.allowed_module_ids ?? []);
    setAllowCustomModules(ent.allow_tenant_custom_modules);
    setAllowCustomSkills(Boolean(ent.allow_tenant_custom_skills));
    setMaxCustomSkills(String(ent.max_tenant_custom_skills ?? 0));
    setAllowCustomExtensions(Boolean(ent.allow_tenant_custom_extensions));
    setMaxCustomExtensions(String(ent.max_tenant_custom_extensions ?? 0));
    setAllowedUiSkills(ent.allowed_ui_skills ?? []);
    setAllowedUiExtensions(ent.allowed_ui_extensions ?? []);
    setReason('');
  }, [t]);

  useEffect(() => {
    if (selectedTenant) {
      void loadEntitlement(selectedTenant);
    } else {
      setLoadedTenantId(null);
    }
    return () => {
      safeAbort(abortRef.current);
    };
  }, [selectedTenant, loadEntitlement]);

  const tenantSnapshotReady = loadedTenantId !== null && loadedTenantId === selectedTenant.trim();

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const target = selectedTenant.trim();
    if (!canWrite || !target || loadedTenantId !== target) return;
    setSaving(true);
    setError(null);
    const maxConnNum = Math.max(0, Math.min(100, Number.parseInt(maxSandboxConnections, 10) || 0));
    const maxSkillsNum = Math.max(0, Math.min(100, Number.parseInt(maxCustomSkills, 10) || 0));
    const maxExtsNum = Math.max(0, Math.min(100, Number.parseInt(maxCustomExtensions, 10) || 0));
    const saveSeq = loadSeqRef.current;
    const res = await apiJson<{ entitlement: EntitlementDoc }>(
      `/api/platform/tenants/${encodeURIComponent(target)}/capabilities/entitlements`,
      {
        method: 'PUT',
        csrfToken: csrf,
        body: {
          expected_version: version,
          sandbox_enabled: sandboxEnabled,
          allowed_sandbox_profiles: sandboxEnabled ? allowedProfiles : [],
          max_sandbox_connections: sandboxEnabled ? maxConnNum : 0,
          allowed_skill_packages: allowedSkillPackages,
          allowed_module_ids: allowedModules,
          allow_tenant_custom_modules: allowCustomModules,
          allow_tenant_custom_skills: allowCustomSkills,
          max_tenant_custom_skills: allowCustomSkills ? maxSkillsNum : 0,
          allow_tenant_custom_extensions: allowCustomExtensions,
          max_tenant_custom_extensions: allowCustomExtensions ? maxExtsNum : 0,
          allowed_ui_skills: allowedUiSkills,
          allowed_ui_extensions: allowedUiExtensions,
          reason: reason.trim() || 'platform capability entitlement update',
        },
      },
    );
    if (saveSeq !== loadSeqRef.current) {
      setSaving(false);
      return;
    }
    setSaving(false);
    if (!res.ok) {
      setError(`${t('admin.capabilities.saveFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(
      t('admin.capabilities.savedNotice', {
        tenant: target,
        version: String(res.data.entitlement.version),
      }),
    );
    await loadEntitlement(target);
  };

  const uiSkillEntries = useMemo(() => {
    const byId = new Map(uiManifest.ui_skills.map((sk) => [sk.id, sk]));
    const merged = [...uiManifest.ui_skills];
    for (const id of allowedUiSkills) {
      if (!byId.has(id)) {
        merged.push({ id, name: id });
      }
    }
    return merged;
  }, [uiManifest.ui_skills, allowedUiSkills]);

  const uiExtensionEntries = useMemo(() => {
    const byId = new Map(uiManifest.ui_extensions.map((pl) => [pl.id, pl]));
    const merged = [...uiManifest.ui_extensions];
    for (const id of allowedUiExtensions) {
      if (!byId.has(id)) {
        merged.push({ id, name: id });
      }
    }
    return merged;
  }, [uiManifest.ui_extensions, allowedUiExtensions]);

  const allUiSkillIds = useMemo(() => uiSkillEntries.map((s) => s.id), [uiSkillEntries]);
  const allUiExtIds = useMemo(() => uiExtensionEntries.map((p) => p.id), [uiExtensionEntries]);

  const handleAddManualUiSkills = () => {
    if (!canWrite || !manualUiSkillInput.trim()) return;
    const { valid, invalid } = parseManualIdTokens(manualUiSkillInput);
    if (invalid.length > 0) {
      toast.error(
        locale === 'zh-CN'
          ? `技能 ID 格式无效：${invalid.join(', ')}`
          : `Invalid UI skill ID format: ${invalid.join(', ')}`,
      );
      return;
    }
    if (valid.length > 0) {
      setAllowedUiSkills((prev) => Array.from(new Set([...prev, ...valid])));
      setManualUiSkillInput('');
    }
  };

  const handleAddManualUiExtensions = () => {
    if (!canWrite || !manualUiExtInput.trim()) return;
    const { valid, invalid } = parseManualIdTokens(manualUiExtInput);
    if (invalid.length > 0) {
      toast.error(
        locale === 'zh-CN'
          ? `扩展 ID 格式无效：${invalid.join(', ')}`
          : `Invalid UI extension ID format: ${invalid.join(', ')}`,
      );
      return;
    }
    if (valid.length > 0) {
      setAllowedUiExtensions((prev) => Array.from(new Set([...prev, ...valid])));
      setManualUiExtInput('');
    }
  };

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader className="pb-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-2.5">
              <AdminSectionIcon section="capabilities" badged size="sm" />
              <div className="min-w-0">
                <CardTitle className="text-sm font-semibold">
                  {t('admin.capabilities.targetTenant')}
                </CardTitle>
                <CardDescription className="text-xs">{t('admin.capabilities.strictDenyHint')}</CardDescription>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={provisioned ? 'success' : 'outline'}>
                <StatusBadgeIcon status={provisioned ? 'active' : 'draft'} className="size-3 shrink-0" />
                {provisioned
                  ? t('admin.capabilities.versionBadge', { version: String(version) })
                  : t('admin.capabilities.unprovisionedBadge')}
              </Badge>
              {tenantOptions.length > 0 ? (
                <NativeSelect
                  value={selectedTenant}
                  onChange={(e) => setSelectedTenant(e.target.value)}
                  className="h-8 w-48 text-xs"
                >
                  {tenantOptions.map((item) => (
                    <option key={item.tenant_id} value={item.tenant_id}>
                      {item.tenant_id} ({item.display_name})
                    </option>
                  ))}
                </NativeSelect>
              ) : (
                <Input
                  value={selectedTenant}
                  onChange={(e) => setSelectedTenant(e.target.value)}
                  className="h-8 w-44 font-mono text-xs"
                  placeholder="tenant_id"
                />
              )}
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={loading}
                onClick={() => void loadEntitlement(selectedTenant)}
              >
                <RefreshCw className={loading ? 'size-3.5 animate-spin' : 'size-3.5'} />
              </Button>
            </div>
          </div>
        </CardHeader>
      </Card>

      <form onSubmit={(e) => void handleSave(e)} className="space-y-4">
        <div className="grid gap-4 lg:grid-cols-2">
          {/* 1. Sandbox Entitlements */}
          <Card>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <AdminSectionIcon section="sandboxes" badged size="sm" />
                  <div className="min-w-0">
                    <CardTitle className="text-sm">{t('admin.capabilities.sandboxSection')}</CardTitle>
                    <CardDescription className="text-xs">{t('admin.capabilities.sandboxSectionDesc')}</CardDescription>
                  </div>
                </div>
                <Switch
                  checked={sandboxEnabled}
                  disabled={!canWrite}
                  onCheckedChange={(checked) => {
                    setSandboxEnabled(checked);
                    if (checked && allowedProfiles.length === 0) {
                      setAllowedProfiles(
                        catalog.sandbox_profiles
                          .filter((p) => p.default_enabled)
                          .map((p) => p.canonical_ref),
                      );
                      if (Number.parseInt(maxSandboxConnections, 10) <= 0) {
                        setMaxSandboxConnections('3');
                      }
                    }
                  }}
                />
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-center gap-3">
                <Label className="text-xs">{t('admin.capabilities.maxConnections')}</Label>
                <Input
                  type="number"
                  min={0}
                  max={100}
                  disabled={!canWrite || !sandboxEnabled}
                  value={maxSandboxConnections}
                  onChange={(e) => setMaxSandboxConnections(e.target.value)}
                  className="h-8 w-24 text-xs"
                />
              </div>
              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-muted-foreground">
                    {t('admin.capabilities.sandboxProfiles')}
                  </span>
                  {canWrite && sandboxEnabled && (
                    <div className="flex gap-1.5">
                      <Button
                        type="button"
                        size="xs"
                        variant="ghost"
                        onClick={() => setAllowedProfiles(catalog.sandbox_profiles.map((p) => p.canonical_ref))}
                      >
                        {t('admin.capabilities.selectAll')}
                      </Button>
                      <Button type="button" size="xs" variant="ghost" onClick={() => setAllowedProfiles([])}>
                        {t('admin.capabilities.clearAll')}
                      </Button>
                    </div>
                  )}
                </div>
                <div className="grid gap-1.5 sm:grid-cols-2">
                  {catalog.sandbox_profiles.map((prof) => {
                    const checked = allowedProfiles.includes(prof.canonical_ref);
                    return (
                      <label
                        key={prof.canonical_ref}
                        className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                      >
                        <input
                          type="checkbox"
                          disabled={!canWrite || !sandboxEnabled}
                          checked={checked}
                          onChange={() => setAllowedProfiles((prev) => toggleInList(prev, prof.canonical_ref))}
                        />
                        <CapabilityProfileIcon
                          profileId={prof.alias || prof.canonical_ref}
                          className="size-3.5 shrink-0"
                        />
                        <span className="truncate font-mono text-[11px]">{prof.alias}</span>
                        {!prof.default_enabled && (
                          <Badge variant="outline" className="ml-auto text-[9px]">
                            exp
                          </Badge>
                        )}
                      </label>
                    );
                  })}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* 2. Modules & Backend Skills */}
          <Card>
            <CardHeader className="pb-3">
              <div className="flex min-w-0 items-center gap-2.5">
                <AdminSectionIcon section="modules" badged size="sm" />
                <div className="min-w-0">
                  <CardTitle className="text-sm">{t('admin.capabilities.modulesAndSkillsSection')}</CardTitle>
                  <CardDescription className="text-xs">{t('admin.capabilities.modulesAndSkillsDesc')}</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between rounded-lg border p-2.5">
                <span className="text-xs font-medium">{t('admin.capabilities.allowCustomModules')}</span>
                <Switch
                  checked={allowCustomModules}
                  disabled={!canWrite}
                  onCheckedChange={setAllowCustomModules}
                />
              </div>

              <div className="grid gap-2 sm:grid-cols-2">
                <div className="space-y-2 rounded-lg border p-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-medium">{t('admin.capabilities.allowCustomSkills')}</span>
                    <Switch
                      checked={allowCustomSkills}
                      disabled={!canWrite}
                      onCheckedChange={(checked) => {
                        setAllowCustomSkills(checked);
                        if (checked && (Number.parseInt(maxCustomSkills, 10) || 0) <= 0) {
                          setMaxCustomSkills('20');
                        }
                      }}
                    />
                  </div>
                  <div className="flex items-center gap-2">
                    <Label className="text-[11px] text-muted-foreground">{t('admin.capabilities.maxQuota')}</Label>
                    <Input
                      type="number"
                      min={0}
                      max={100}
                      disabled={!canWrite || !allowCustomSkills}
                      value={maxCustomSkills}
                      onChange={(e) => setMaxCustomSkills(e.target.value)}
                      className="h-7 w-20 text-xs"
                    />
                  </div>
                </div>
                <div className="space-y-2 rounded-lg border p-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-medium">{t('admin.capabilities.allowCustomExtensions')}</span>
                    <Switch
                      checked={allowCustomExtensions}
                      disabled={!canWrite}
                      onCheckedChange={(checked) => {
                        setAllowCustomExtensions(checked);
                        if (checked && (Number.parseInt(maxCustomExtensions, 10) || 0) <= 0) {
                          setMaxCustomExtensions('20');
                        }
                      }}
                    />
                  </div>
                  <div className="flex items-center gap-2">
                    <Label className="text-[11px] text-muted-foreground">{t('admin.capabilities.maxQuota')}</Label>
                    <Input
                      type="number"
                      min={0}
                      max={100}
                      disabled={!canWrite || !allowCustomExtensions}
                      value={maxCustomExtensions}
                      onChange={(e) => setMaxCustomExtensions(e.target.value)}
                      className="h-7 w-20 text-xs"
                    />
                  </div>
                </div>
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-muted-foreground">
                    {t('admin.capabilities.allowedModules')}
                  </span>
                  {canWrite && (
                    <Button
                      type="button"
                      size="xs"
                      variant="ghost"
                      onClick={() => setAllowedModules(catalog.module_ids)}
                    >
                      {t('admin.capabilities.selectAll')}
                    </Button>
                  )}
                </div>
                {catalog.module_ids.length === 0 ? (
                  <p className="text-xs text-muted-foreground">{t('capabilities.empty')}</p>
                ) : (
                  <div className="grid gap-1.5 sm:grid-cols-2">
                    {catalog.module_ids.map((mid) => (
                      <label
                        key={mid}
                        className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                      >
                        <input
                          type="checkbox"
                          disabled={!canWrite}
                          checked={allowedModules.includes(mid)}
                          onChange={() => setAllowedModules((prev) => toggleInList(prev, mid))}
                        />
                        <GovernedModuleIcon moduleId={mid} className="size-3.5 shrink-0" />
                        <span className="truncate font-mono text-[11px]">{mid}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-muted-foreground">
                    {t('admin.capabilities.backendSkills')}
                  </span>
                  {canWrite && catalog.skill_packages.length > 0 && (
                    <Button
                      type="button"
                      size="xs"
                      variant="ghost"
                      onClick={() => setAllowedSkillPackages(catalog.skill_packages)}
                    >
                      {t('admin.capabilities.selectAll')}
                    </Button>
                  )}
                </div>
                {catalog.skill_packages.length === 0 ? (
                  <p className="text-xs text-muted-foreground">{t('capabilities.empty')}</p>
                ) : (
                  <div className="grid gap-1.5 sm:grid-cols-2">
                    {catalog.skill_packages.map((pkg) => (
                      <label
                        key={pkg}
                        className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                      >
                        <input
                          type="checkbox"
                          disabled={!canWrite}
                          checked={allowedSkillPackages.includes(pkg)}
                          onChange={() => setAllowedSkillPackages((prev) => toggleInList(prev, pkg))}
                        />
                        <SkillVisualIcon skillId={pkg} className="size-3.5 shrink-0" />
                        <span className="truncate font-mono text-[11px]">{pkg}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* 3. Frontend Workspace Skills */}
          <Card>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <SkillVisualIcon category="general" badged size="sm" />
                  <div className="min-w-0">
                    <CardTitle className="text-sm">{t('admin.capabilities.uiSkillsSection')}</CardTitle>
                    <CardDescription className="text-xs">{t('admin.capabilities.uiSkillsDesc')}</CardDescription>
                  </div>
                </div>
                {canWrite && (
                  <div className="flex shrink-0 gap-1">
                    <Button type="button" size="xs" variant="ghost" onClick={() => setAllowedUiSkills(allUiSkillIds)}>
                      {t('admin.capabilities.selectAll')}
                    </Button>
                    <Button type="button" size="xs" variant="ghost" onClick={() => setAllowedUiSkills([])}>
                      {t('admin.capabilities.clearAll')}
                    </Button>
                  </div>
                )}
              </div>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {uiSkillEntries.length > 0 ? (
                <div className="grid gap-1.5 sm:grid-cols-2">
                  {uiSkillEntries.map((sk) => (
                    <label
                      key={sk.id}
                      className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                    >
                      <input
                        type="checkbox"
                        disabled={!canWrite}
                        checked={allowedUiSkills.includes(sk.id)}
                        onChange={() => setAllowedUiSkills((prev) => toggleInList(prev, sk.id))}
                      />
                      <SkillVisualIcon
                        skillId={sk.id}
                        category={'category' in sk ? sk.category : undefined}
                        className="size-3.5 shrink-0"
                      />
                      <span className="truncate">{resolveManifestLocalizedText(sk.name, locale)}</span>
                      {sk.slash_command && (
                        <span className="ml-auto shrink-0 font-mono text-[10px] text-muted-foreground">
                          {sk.slash_command}
                        </span>
                      )}
                    </label>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-muted-foreground">{t('capabilities.empty')}</p>
              )}
              {canWrite && (
                <div className="flex items-center gap-1.5 pt-1">
                  <Input
                    value={manualUiSkillInput}
                    onChange={(e) => setManualUiSkillInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        handleAddManualUiSkills();
                      }
                    }}
                    placeholder={
                      locale === 'zh-CN'
                        ? '手动输入 UI 技能 ID（支持逗号分隔，如 skill.custom.brief）'
                        : 'Add UI skill IDs (comma-separated, e.g. skill.custom.brief)'
                    }
                    className="h-7 flex-1 font-mono text-xs"
                  />
                  <Button type="button" size="xs" variant="outline" onClick={handleAddManualUiSkills}>
                    <Plus className="size-3" />
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          {/* 4. Frontend Studio Extensions */}
          <Card>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2.5">
                  <SectionIconBadge
                    tone="violet"
                    size="sm"
                    icon={<Puzzle className="size-3.5 shrink-0" aria-hidden="true" />}
                  />
                  <div className="min-w-0">
                    <CardTitle className="text-sm">{t('admin.capabilities.uiExtensionsSection')}</CardTitle>
                    <CardDescription className="text-xs">{t('admin.capabilities.uiExtensionsDesc')}</CardDescription>
                  </div>
                </div>
                {canWrite && (
                  <div className="flex shrink-0 gap-1">
                    <Button type="button" size="xs" variant="ghost" onClick={() => setAllowedUiExtensions(allUiExtIds)}>
                      {t('admin.capabilities.selectAll')}
                    </Button>
                    <Button type="button" size="xs" variant="ghost" onClick={() => setAllowedUiExtensions([])}>
                      {t('admin.capabilities.clearAll')}
                    </Button>
                  </div>
                )}
              </div>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {uiExtensionEntries.length > 0 ? (
                <div className="grid gap-1.5">
                  {uiExtensionEntries.map((pl) => (
                    <label
                      key={pl.id}
                      className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                    >
                      <input
                        type="checkbox"
                        disabled={!canWrite}
                        checked={allowedUiExtensions.includes(pl.id)}
                        onChange={() => setAllowedUiExtensions((prev) => toggleInList(prev, pl.id))}
                      />
                      <ExtensionVisualIcon extensionId={pl.id} className="size-3.5 shrink-0" />
                      <span className="truncate font-medium">{pl.name}</span>
                      <span className="ml-auto shrink-0 font-mono text-[10px] text-muted-foreground">{pl.id}</span>
                    </label>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-muted-foreground">{t('capabilities.empty')}</p>
              )}
              {canWrite && (
                <div className="flex items-center gap-1.5 pt-1">
                  <Input
                    value={manualUiExtInput}
                    onChange={(e) => setManualUiExtInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        handleAddManualUiExtensions();
                      }
                    }}
                    placeholder={
                      locale === 'zh-CN'
                        ? '手动输入 UI 扩展 ID（支持逗号分隔，如 plugin.custom-app）'
                        : 'Add UI extension IDs (comma-separated, e.g. plugin.custom-app)'
                    }
                    className="h-7 flex-1 font-mono text-xs"
                  />
                  <Button type="button" size="xs" variant="outline" onClick={handleAddManualUiExtensions}>
                    <Plus className="size-3" />
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {canWrite && (
          <div className="flex flex-wrap items-center justify-end gap-2 rounded-xl border bg-card p-3">
            <Input
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder={t('admin.capabilities.reasonPlaceholder')}
              className="h-8 max-w-sm flex-1 text-xs"
            />
            <Button type="submit" size="sm" disabled={saving || loading || !tenantSnapshotReady}>
              <Save className="mr-1.5 size-3.5" />
              {saving ? t('common.loading') : t('admin.capabilities.saveBtn')}
            </Button>
          </div>
        )}
      </form>
    </div>
  );
}

export function TenantApplicationsPanel({
  csrf,
  canManage,
}: {
  csrf: string;
  canManage: boolean;
}) {
  const { t, locale } = useI18n();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const [data, setData] = useState<TenantApplicationsResponse | null>(null);
  const [catalogModules, setCatalogModules] = useState<string[]>([]);
  const [catalogSkills, setCatalogSkills] = useState<string[]>([]);
  const [tenantSkillDefs, setTenantSkillDefs] = useState<Array<{ resource_id: string; state: string; slash_command: string | null }>>([]);
  const [tenantExtDefs, setTenantExtDefs] = useState<Array<{ resource_id: string; state: string }>>([]);
  const [tenantDefsLoaded, setTenantDefsLoaded] = useState(false);

  const [editingVersion, setEditingVersion] = useState(0);
  const [appId, setAppId] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [description, setDescription] = useState('');
  const [selectedProfiles, setSelectedProfiles] = useState<string[]>([]);
  const [selectedModules, setSelectedModules] = useState<string[]>([]);
  const [selectedSkills, setSelectedSkills] = useState<string[]>([]);
  const [selectedUiSkills, setSelectedUiSkills] = useState<string[]>([]);
  const [defaultUiSkill, setDefaultUiSkill] = useState('');
  const [defaultSandboxConnId, setDefaultSandboxConnId] = useState<string | null>(null);
  const [selectedUiExtensions, setSelectedUiExtensions] = useState<string[]>([]);
  const [selectedTenantSkills, setSelectedTenantSkills] = useState<string[]>([]);
  const [defaultTenantSkill, setDefaultTenantSkill] = useState('');
  const [selectedTenantExtensions, setSelectedTenantExtensions] = useState<string[]>([]);
  const [manualAppSkillInput, setManualAppSkillInput] = useState('');
  const [manualAppExtInput, setManualAppExtInput] = useState('');
  const uiManifest = useUiCapabilityManifest();

  const loadApplications = useCallback(async () => {
    setLoading(true);
    setError(null);
    const [appRes, catRes, defsRes] = await Promise.all([
      apiJson<TenantApplicationsResponse>('/api/tenant/applications'),
      apiJson<{
        sections?: {
          tools_and_integrations?: { entries?: Array<{ id: string }> };
          skills?: { governed_packages?: Array<{ name: string }> };
        };
      }>('/api/tenant/capabilities/catalog'),
      apiJson<{
        definitions?: Array<{
          definition: { kind: string; resource_id: string; state: string; slash_command: string | null };
        }>;
      }>('/api/tenant/capabilities/definitions'),
    ]);
    setLoading(false);
    if (!appRes.ok) {
      setError(appRes.error || t('admin.applications.loadError'));
      return;
    }
    setData(appRes.data);
    if (catRes.ok) {
      setCatalogModules((catRes.data.sections?.tools_and_integrations?.entries ?? []).map((m) => m.id));
      setCatalogSkills((catRes.data.sections?.skills?.governed_packages ?? []).map((s) => s.name));
    }
    if (defsRes.ok) {
      const defs = (defsRes.data.definitions ?? []).map((d) => d.definition);
      setTenantSkillDefs(defs.filter((d) => d.kind === 'skill' && d.state !== 'archived'));
      setTenantExtDefs(defs.filter((d) => d.kind === 'extension' && d.state !== 'archived'));
      setTenantDefsLoaded(true);
    } else {
      setTenantDefsLoaded(false);
    }
  }, [t]);

  useEffect(() => {
    void loadApplications();
  }, [loadApplications]);

  const startNew = () => {
    setEditingVersion(0);
    setAppId('');
    setDisplayName('');
    setDescription('');
    setSelectedProfiles([]);
    setSelectedModules([]);
    setSelectedSkills([]);
    setSelectedUiSkills([]);
    setDefaultUiSkill('');
    setDefaultSandboxConnId(null);
    setSelectedUiExtensions([]);
    setSelectedTenantSkills([]);
    setDefaultTenantSkill('');
    setSelectedTenantExtensions([]);
  };

  const startEdit = (app: ApplicationProfileDoc) => {
    const validSkillSet = tenantDefsLoaded ? new Set(tenantSkillDefs.map((s) => s.resource_id)) : null;
    const validExtSet = tenantDefsLoaded ? new Set(tenantExtDefs.map((e) => e.resource_id)) : null;
    const prunedSkills = (app.allowed_tenant_skills ?? []).filter((id) => !validSkillSet || validSkillSet.has(id));
    const prunedExts = (app.allowed_tenant_extensions ?? []).filter((id) => !validExtSet || validExtSet.has(id));
    setEditingVersion(app.version);
    setAppId(app.app_id);
    setDisplayName(app.display_name);
    setDescription(app.description);
    setSelectedProfiles(app.allowed_sandbox_profiles);
    setSelectedModules(app.allowed_module_ids);
    setSelectedSkills(app.allowed_skill_packages);
    setSelectedUiSkills(app.allowed_ui_skills);
    setDefaultUiSkill(app.default_ui_skill_id ?? '');
    setDefaultSandboxConnId(app.default_sandbox_connection_id ?? null);
    setSelectedUiExtensions(app.allowed_ui_extensions);
    setSelectedTenantSkills(prunedSkills);
    setDefaultTenantSkill(
      app.default_tenant_skill_id && prunedSkills.includes(app.default_tenant_skill_id)
        ? app.default_tenant_skill_id
        : '',
    );
    setSelectedTenantExtensions(prunedExts);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canManage || !appId.trim()) return;
    setSaving(true);
    setError(null);
    const validSkillSet = tenantDefsLoaded ? new Set(tenantSkillDefs.map((s) => s.resource_id)) : null;
    const validExtSet = tenantDefsLoaded ? new Set(tenantExtDefs.map((e) => e.resource_id)) : null;
    const cleanTenantSkills = selectedTenantSkills.filter((id) => !validSkillSet || validSkillSet.has(id));
    const cleanTenantExts = selectedTenantExtensions.filter((id) => !validExtSet || validExtSet.has(id));
    const resolvedDefaultUi = defaultUiSkill && selectedUiSkills.includes(defaultUiSkill) ? defaultUiSkill : null;
    const resolvedDefaultTenant =
      !resolvedDefaultUi && defaultTenantSkill && cleanTenantSkills.includes(defaultTenantSkill)
        ? defaultTenantSkill
        : null;
    const res = await apiJson<{ application: ApplicationProfileDoc }>('/api/tenant/applications', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        app_id: appId.trim(),
        expected_version: editingVersion,
        display_name: displayName.trim() || appId.trim(),
        description: description.trim(),
        default_sandbox_connection_id: selectedProfiles.length > 0 ? defaultSandboxConnId : null,
        allowed_sandbox_profiles: selectedProfiles,
        allowed_module_ids: selectedModules,
        allowed_skill_packages: selectedSkills,
        allowed_ui_skills: selectedUiSkills,
        default_ui_skill_id: resolvedDefaultUi,
        allowed_ui_extensions: selectedUiExtensions,
        allowed_tenant_skills: ent?.allow_tenant_custom_skills ? cleanTenantSkills : [],
        default_tenant_skill_id: ent?.allow_tenant_custom_skills ? resolvedDefaultTenant : null,
        allowed_tenant_extensions: ent?.allow_tenant_custom_extensions ? cleanTenantExts : [],
      },
    });
    setSaving(false);
    if (!res.ok) {
      setError(`${t('admin.applications.saveFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(
      t('admin.applications.savedNotice', {
        id: res.data.application.app_id,
        version: String(res.data.application.version),
      }),
    );
    startNew();
    await loadApplications();
  };

  const handleToggleState = async (app: ApplicationProfileDoc) => {
    if (!canManage) return;
    setError(null);
    const nextState = app.state === 'active' ? 'disabled' : 'active';
    const res = await apiJson<{ application: ApplicationProfileDoc }>(
      `/api/tenant/applications/${encodeURIComponent(app.app_id)}/state`,
      {
        method: 'POST',
        csrfToken: csrf,
        body: {
          state: nextState,
          expected_version: app.version,
          reason: `admin toggled state to ${nextState}`,
        },
      },
    );
    if (!res.ok) {
      setError(`${t('admin.applications.stateFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(t('admin.applications.stateUpdated', { id: app.app_id, state: nextState }));
    await loadApplications();
  };

  const ent = data?.tenant_entitlement;
  const entitledProfiles = ent?.allowed_sandbox_profiles ?? [];

  const entitledUiSkills = useMemo(() => {
    const manifestMap = new Map(uiManifest.ui_skills.map((s) => [s.id, s]));
    if (ent?.enforced) {
      const ids = Array.from(new Set(ent.allowed_ui_skills ?? []));
      return ids.map((id) => manifestMap.get(id) ?? { id, name: id });
    }
    const ids = Array.from(
      new Set([
        ...uiManifest.ui_skills.map((s) => s.id),
        ...(ent?.allowed_ui_skills ?? []),
        ...selectedUiSkills,
      ]),
    );
    return ids.map((id) => manifestMap.get(id) ?? { id, name: id });
  }, [uiManifest.ui_skills, ent?.enforced, ent?.allowed_ui_skills, selectedUiSkills]);

  const entitledUiExts = useMemo(() => {
    const manifestMap = new Map(uiManifest.ui_extensions.map((p) => [p.id, p]));
    if (ent?.enforced) {
      const ids = Array.from(new Set(ent.allowed_ui_extensions ?? []));
      return ids.map((id) => manifestMap.get(id) ?? { id, name: id });
    }
    const ids = Array.from(
      new Set([
        ...uiManifest.ui_extensions.map((p) => p.id),
        ...(ent?.allowed_ui_extensions ?? []),
        ...selectedUiExtensions,
      ]),
    );
    return ids.map((id) => manifestMap.get(id) ?? { id, name: id });
  }, [uiManifest.ui_extensions, ent?.enforced, ent?.allowed_ui_extensions, selectedUiExtensions]);

  const handleAddManualAppSkills = () => {
    if (!canManage || !manualAppSkillInput.trim()) return;
    const { valid, invalid } = parseManualIdTokens(manualAppSkillInput);
    if (invalid.length > 0) {
      toast.error(
        locale === 'zh-CN'
          ? `技能 ID 格式无效：${invalid.join(', ')}`
          : `Invalid UI skill ID format: ${invalid.join(', ')}`,
      );
      return;
    }
    const allowedSet = ent?.enforced ? new Set(ent.allowed_ui_skills ?? []) : null;
    const permitted = allowedSet ? valid.filter((id) => allowedSet.has(id)) : valid;
    const blocked = allowedSet ? valid.filter((id) => !allowedSet.has(id)) : [];
    if (blocked.length > 0) {
      toast.error(
        locale === 'zh-CN'
          ? `超出租户能力上限：${blocked.join(', ')}`
          : `Exceeds tenant entitlement ceiling: ${blocked.join(', ')}`,
      );
    }
    if (permitted.length > 0) {
      setSelectedUiSkills((prev) => Array.from(new Set([...prev, ...permitted])));
      setManualAppSkillInput('');
    }
  };

  const handleAddManualAppExtensions = () => {
    if (!canManage || !manualAppExtInput.trim()) return;
    const { valid, invalid } = parseManualIdTokens(manualAppExtInput);
    if (invalid.length > 0) {
      toast.error(
        locale === 'zh-CN'
          ? `扩展 ID 格式无效：${invalid.join(', ')}`
          : `Invalid UI extension ID format: ${invalid.join(', ')}`,
      );
      return;
    }
    const allowedSet = ent?.enforced ? new Set(ent.allowed_ui_extensions ?? []) : null;
    const permitted = allowedSet ? valid.filter((id) => allowedSet.has(id)) : valid;
    const blocked = allowedSet ? valid.filter((id) => !allowedSet.has(id)) : [];
    if (blocked.length > 0) {
      toast.error(
        locale === 'zh-CN'
          ? `超出租户能力上限：${blocked.join(', ')}`
          : `Exceeds tenant entitlement ceiling: ${blocked.join(', ')}`,
      );
    }
    if (permitted.length > 0) {
      setSelectedUiExtensions((prev) => Array.from(new Set([...prev, ...permitted])));
      setManualAppExtInput('');
    }
  };

  return (
    <div className="space-y-5">
      {ent && (
        <Card>
          <CardHeader className="pb-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex min-w-0 items-center gap-2.5">
                <AdminSectionIcon section="security" badged size="sm" />
                <div className="min-w-0">
                  <CardTitle className="text-sm">{t('admin.applications.ceilingHeading')}</CardTitle>
                  <CardDescription className="text-xs">{t('admin.applications.ceilingDesc')}</CardDescription>
                </div>
              </div>
              <Button type="button" size="xs" variant="outline" disabled={loading} onClick={() => void loadApplications()}>
                <RefreshCw className={loading ? 'size-3 shrink-0 animate-spin' : 'size-3 shrink-0'} />
              </Button>
            </div>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2 text-xs">
            <Badge variant={ent.sandbox_enabled ? 'success' : 'outline'}>
              <StatusBadgeIcon status={ent.sandbox_enabled ? 'active' : 'disabled'} className="size-3 shrink-0" />
              Sandbox: {ent.sandbox_enabled ? `${entitledProfiles.length} profiles` : 'OFF'}
            </Badge>
            <Badge variant="secondary" className="tabular-nums">UI Skills: {entitledUiSkills.length}</Badge>
            <Badge variant="secondary" className="tabular-nums">UI Extensions: {entitledUiExts.length}</Badge>
            <Badge variant="secondary" className="tabular-nums">Modules: {catalogModules.length}</Badge>
            <Badge variant="outline" className="tabular-nums">Entitlement v{ent.entitlement_version}</Badge>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-3 md:grid-cols-2">
        {(data?.applications ?? []).map((app) => (
          <Card key={app.app_id} className="min-w-0 overflow-hidden">
            <CardHeader className="pb-2">
              <div className="flex items-start justify-between gap-2">
                <div className="flex min-w-0 items-start gap-2.5">
                  <AdminSectionIcon section="applications" badged size="sm" />
                  <div className="min-w-0">
                    <CardTitle className="truncate text-sm">{app.display_name}</CardTitle>
                    <div className="mt-0.5 truncate font-mono text-[11px] text-muted-foreground tabular-nums">
                      {app.app_id} · v{app.version}
                    </div>
                  </div>
                </div>
                <Badge variant={app.state === 'active' ? 'success' : 'outline'} className="shrink-0">
                  <StatusBadgeIcon status={app.state} className="size-3 shrink-0" />
                  {app.state}
                </Badge>
              </div>
              {app.description && <CardDescription className="text-xs">{app.description}</CardDescription>}
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap gap-1.5 text-[11px]">
                <Badge variant="secondary" className="tabular-nums">sandbox: {app.allowed_sandbox_profiles.length}</Badge>
                <Badge variant="secondary" className="tabular-nums">modules: {app.allowed_module_ids.length}</Badge>
                <Badge variant="secondary" className="tabular-nums">ui skills: {app.allowed_ui_skills.length}</Badge>
                <Badge variant="secondary" className="tabular-nums">extensions: {app.allowed_ui_extensions.length}</Badge>
                {(app.allowed_tenant_skills?.length ?? 0) > 0 && (
                  <Badge variant="outline" className="tabular-nums">tenant skills: {app.allowed_tenant_skills?.length}</Badge>
                )}
                {(app.allowed_tenant_extensions?.length ?? 0) > 0 && (
                  <Badge variant="outline" className="tabular-nums">tenant ext: {app.allowed_tenant_extensions?.length}</Badge>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-2 border-t pt-2.5">
                {app.state === 'active' && (
                  <>
                    <a
                      href={`/workspace?app=${encodeURIComponent(app.app_id)}`}
                      className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                    >
                      {t('admin.applications.openWorkspace')}
                      <ExternalLink className="size-3 shrink-0" />
                    </a>
                    <a
                      href={`/capabilities?app=${encodeURIComponent(app.app_id)}`}
                      className="inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground hover:underline"
                    >
                      {t('admin.applications.openCapabilities')}
                    </a>
                  </>
                )}
                {canManage && (
                  <div className="ml-auto flex gap-1.5">
                    <Button type="button" size="xs" variant="outline" onClick={() => startEdit(app)}>
                      {t('admin.applications.editBtn')}
                    </Button>
                    <Button type="button" size="xs" variant="ghost" onClick={() => void handleToggleState(app)}>
                      {app.state === 'active' ? t('common.disable') : t('capabilities.sandboxes.activateBtn')}
                    </Button>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {canManage && (
        <Card>
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between gap-2">
              <div className="flex min-w-0 items-center gap-2.5">
                <AdminSectionIcon section="applications" badged size="sm" />
                <div className="min-w-0">
                  <CardTitle className="text-sm">
                    {editingVersion > 0
                      ? t('admin.applications.editHeading', { id: appId })
                      : t('admin.applications.createHeading')}
                  </CardTitle>
                  <CardDescription className="text-xs">{t('admin.applications.formDesc')}</CardDescription>
                </div>
              </div>
              {editingVersion > 0 && (
                <Button type="button" size="xs" variant="ghost" onClick={startNew}>
                  {t('common.cancel')}
                </Button>
              )}
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1">
                  <Label className="text-xs">{t('admin.applications.fieldAppId')}</Label>
                  <Input
                    required
                    disabled={editingVersion > 0}
                    value={appId}
                    onChange={(e) => setAppId(e.target.value)}
                    placeholder="dev-copilot"
                    className="h-8 font-mono text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">{t('admin.applications.fieldDisplayName')}</Label>
                  <Input
                    required
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder="Dev Copilot"
                    className="h-8 text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">{t('admin.applications.fieldDesc')}</Label>
                  <Input
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Scoped workspace for engineering tasks"
                    className="h-8 text-xs"
                  />
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                {ent?.sandbox_enabled && entitledProfiles.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.capabilities.sandboxProfiles')}</span>
                    <div className="grid gap-1">
                      {entitledProfiles.map((p) => (
                        <label key={p} className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40">
                          <input
                            type="checkbox"
                            checked={selectedProfiles.includes(p)}
                            onChange={() => setSelectedProfiles((prev) => toggleInList(prev, p))}
                          />
                          <CapabilityProfileIcon profileId={p} className="size-3.5 shrink-0" />
                          <span className="truncate font-mono text-[11px]">{p}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                )}

                {(entitledUiSkills.length > 0 || !ent?.enforced) && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.capabilities.uiSkillsSection')}</span>
                    {entitledUiSkills.length > 0 && (
                      <div className="grid gap-1">
                        {entitledUiSkills.map((sk) => (
                          <label key={sk.id} className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40">
                            <input
                              type="checkbox"
                              checked={selectedUiSkills.includes(sk.id)}
                              onChange={() => setSelectedUiSkills((prev) => toggleInList(prev, sk.id))}
                            />
                            <SkillVisualIcon
                              skillId={sk.id}
                              category={'category' in sk ? sk.category : undefined}
                              className="size-3.5 shrink-0"
                            />
                            <span className="truncate">{resolveManifestLocalizedText(sk.name, locale)}</span>
                          </label>
                        ))}
                      </div>
                    )}
                    {!ent?.enforced && (
                      <div className="flex items-center gap-1.5">
                        <Input
                          value={manualAppSkillInput}
                          onChange={(e) => setManualAppSkillInput(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') {
                              e.preventDefault();
                              handleAddManualAppSkills();
                            }
                          }}
                          placeholder={
                            locale === 'zh-CN'
                              ? '手动添加 UI 技能 ID'
                              : 'Add UI skill ID'
                          }
                          className="h-7 flex-1 font-mono text-xs"
                        />
                        <Button type="button" size="xs" variant="outline" onClick={handleAddManualAppSkills}>
                          <Plus className="size-3" />
                        </Button>
                      </div>
                    )}
                    {selectedUiSkills.length > 0 && (
                      <div className="pt-1">
                        <NativeSelect
                          value={defaultUiSkill}
                          onChange={(e) => setDefaultUiSkill(e.target.value)}
                          className="h-7 w-full text-xs"
                        >
                          <option value="">{t('admin.applications.noDefaultSkill')}</option>
                          {selectedUiSkills.map((sid) => (
                            <option key={sid} value={sid}>
                              {sid}
                            </option>
                          ))}
                        </NativeSelect>
                      </div>
                    )}
                  </div>
                )}

                {catalogModules.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.capabilities.allowedModules')}</span>
                    <div className="grid gap-1">
                      {catalogModules.map((m) => (
                        <label key={m} className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40">
                          <input
                            type="checkbox"
                            checked={selectedModules.includes(m)}
                            onChange={() => setSelectedModules((prev) => toggleInList(prev, m))}
                          />
                          <GovernedModuleIcon moduleId={m} className="size-3.5 shrink-0" />
                          <span className="truncate font-mono text-[11px]">{m}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                )}

                {(entitledUiExts.length > 0 || !ent?.enforced) && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.capabilities.uiExtensionsSection')}</span>
                    {entitledUiExts.length > 0 && (
                      <div className="grid gap-1">
                        {entitledUiExts.map((pl) => (
                          <label key={pl.id} className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40">
                            <input
                              type="checkbox"
                              checked={selectedUiExtensions.includes(pl.id)}
                              onChange={() => setSelectedUiExtensions((prev) => toggleInList(prev, pl.id))}
                            />
                            <ExtensionVisualIcon extensionId={pl.id} className="size-3.5 shrink-0" />
                            <span className="truncate">{pl.name}</span>
                          </label>
                        ))}
                      </div>
                    )}
                    {!ent?.enforced && (
                      <div className="flex items-center gap-1.5">
                        <Input
                          value={manualAppExtInput}
                          onChange={(e) => setManualAppExtInput(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') {
                              e.preventDefault();
                              handleAddManualAppExtensions();
                            }
                          }}
                          placeholder={
                            locale === 'zh-CN'
                              ? '手动添加 UI 扩展 ID'
                              : 'Add UI extension ID'
                          }
                          className="h-7 flex-1 font-mono text-xs"
                        />
                        <Button type="button" size="xs" variant="outline" onClick={handleAddManualAppExtensions}>
                          <Plus className="size-3" />
                        </Button>
                      </div>
                    )}
                  </div>
                )}

                {catalogSkills.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.capabilities.backendSkills')}</span>
                    <div className="grid gap-1">
                      {catalogSkills.map((sk) => (
                        <label key={sk} className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40">
                          <input
                            type="checkbox"
                            checked={selectedSkills.includes(sk)}
                            onChange={() => setSelectedSkills((prev) => toggleInList(prev, sk))}
                          />
                          <SkillVisualIcon skillId={sk} className="size-3.5 shrink-0" />
                          <span className="truncate font-mono text-[11px]">{sk}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                )}

                {ent?.allow_tenant_custom_skills && tenantSkillDefs.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.applications.tenantSkillsHeading')}</span>
                    <div className="grid gap-1">
                      {tenantSkillDefs.map((sk) => (
                        <label key={sk.resource_id} className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40">
                          <input
                            type="checkbox"
                            checked={selectedTenantSkills.includes(sk.resource_id)}
                            onChange={() => setSelectedTenantSkills((prev) => toggleInList(prev, sk.resource_id))}
                          />
                          <SkillVisualIcon skillId={sk.resource_id} className="size-3.5 shrink-0" />
                          <span className="truncate font-mono text-[11px]">{sk.resource_id}</span>
                          {sk.slash_command && (
                            <span className="ml-auto shrink-0 font-mono text-[10px] text-muted-foreground">{sk.slash_command}</span>
                          )}
                        </label>
                      ))}
                    </div>
                    {selectedTenantSkills.length > 0 && !defaultUiSkill && (
                      <div className="pt-1">
                        <NativeSelect
                          value={defaultTenantSkill}
                          onChange={(e) => setDefaultTenantSkill(e.target.value)}
                          className="h-7 w-full text-xs"
                        >
                          <option value="">{t('admin.applications.noDefaultTenantSkill')}</option>
                          {selectedTenantSkills.map((sid) => (
                            <option key={sid} value={sid}>
                              {sid}
                            </option>
                          ))}
                        </NativeSelect>
                      </div>
                    )}
                  </div>
                )}

                {ent?.allow_tenant_custom_extensions && tenantExtDefs.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.applications.tenantExtensionsHeading')}</span>
                    <div className="grid gap-1">
                      {tenantExtDefs.map((ext) => (
                        <label key={ext.resource_id} className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40">
                          <input
                            type="checkbox"
                            checked={selectedTenantExtensions.includes(ext.resource_id)}
                            onChange={() => setSelectedTenantExtensions((prev) => toggleInList(prev, ext.resource_id))}
                          />
                          <ExtensionVisualIcon extensionId={ext.resource_id} className="size-3.5 shrink-0" />
                          <span className="truncate font-mono text-[11px]">{ext.resource_id}</span>
                          <span className="ml-auto inline-flex shrink-0 items-center gap-1 text-[10px] text-muted-foreground">
                            <StatusBadgeIcon status={ext.state} className="size-3 shrink-0" />
                            {ext.state}
                          </span>
                        </label>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="flex justify-end">
                <Button type="submit" size="sm" disabled={saving}>
                  <Save className="mr-1.5 size-3.5" />
                  {saving ? t('common.loading') : t('admin.applications.saveBtn')}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

interface SandboxConnRecord {
  connection_id: string;
  version: number;
  adapter_kind: string;
  guarantee_tier: string;
  endpoint_fencing_proven: boolean;
  approved_profiles: string[];
  state: string;
  health_status: string;
}

export function TenantSandboxConnectionsPanel({
  csrf,
  canManage,
}: {
  csrf: string;
  canManage: boolean;
}) {
  const { t } = useI18n();
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const [sandboxEnabled, setSandboxEnabled] = useState(true);
  const [connections, setConnections] = useState<SandboxConnRecord[]>([]);
  const [secrets, setSecrets] = useState<Array<{ logical_secret_id: string; service_identity: string; purpose: string }>>([]);
  const [form, setForm] = useState({
    connection_id: '',
    adapter_kind: 'neutral_http',
    endpoint_url: '',
    logical_secret_id: '',
    approved_profiles: ['workspace', 'exec'],
  });

  const loadConnections = useCallback(async () => {
    setLoading(true);
    setError(null);
    const [connRes, secRes] = await Promise.all([
      apiJson<{ sandbox_enabled?: boolean; connections?: SandboxConnRecord[] }>('/api/tenant/sandbox/connections'),
      canManage
        ? apiJson<{ secrets?: Array<{ logical_secret_id: string; service_identity: string; purpose: string }> }>(
            '/api/tenant/sandbox/secrets',
          )
        : Promise.resolve({ ok: false, status: 403, data: {} as { secrets?: [] }, error: undefined }),
    ]);
    setLoading(false);
    if (!connRes.ok) {
      setError(connRes.error || t('capabilities.loadError'));
      return;
    }
    setSandboxEnabled(connRes.data.sandbox_enabled !== false);
    setConnections(connRes.data.connections ?? []);
    if (secRes.ok) {
      setSecrets(secRes.data.secrets ?? []);
    }
  }, [canManage, t]);

  useEffect(() => {
    void loadConnections();
  }, [loadConnections]);

  const handleCreateDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canManage || !form.connection_id.trim() || !form.endpoint_url.trim()) return;
    setBusy('create');
    setError(null);
    const res = await apiJson('/api/tenant/sandbox/connections', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        connection_id: form.connection_id.trim(),
        adapter_kind: form.adapter_kind,
        endpoint_url: form.endpoint_url.trim(),
        logical_secret_id: form.logical_secret_id.trim() || null,
        approved_profiles: form.approved_profiles,
      },
    });
    setBusy(null);
    if (!res.ok) {
      setError(`${t('capabilities.sandboxes.saveFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(t('capabilities.sandboxes.savedDraft'));
    setForm({
      connection_id: '',
      adapter_kind: 'neutral_http',
      endpoint_url: '',
      logical_secret_id: '',
      approved_profiles: ['workspace', 'exec'],
    });
    await loadConnections();
  };

  const handleProbe = async (connectionId: string) => {
    setBusy(`probe:${connectionId}`);
    setError(null);
    const res = await apiJson<{ ctk_report?: { all_required_passed?: boolean; error?: string } }>(
      `/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/probe`,
      { method: 'POST', csrfToken: csrf, body: { apply_ctk_evidence: true } },
    );
    setBusy(null);
    if (!res.ok) {
      setError(`${t('capabilities.sandboxes.probeFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    if (res.data.ctk_report?.all_required_passed) {
      toast.success(t('capabilities.sandboxes.probePassed', { id: connectionId }));
    } else {
      const msg = `${t('capabilities.sandboxes.probeIncomplete', { id: connectionId })}: ${res.data.ctk_report?.error ?? ''}`;
      toast.warning(msg);
    }
    await loadConnections();
  };

  const handleTransition = async (connectionId: string, state: string, expectedVersion: number) => {
    setBusy(`state:${connectionId}`);
    setError(null);
    const res = await apiJson(`/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/state`, {
      method: 'POST',
      csrfToken: csrf,
      body: { state, expected_version: expectedVersion, tenant_explicit_grant: true },
    });
    setBusy(null);
    if (!res.ok) {
      setError(`${t('capabilities.sandboxes.stateFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(t('capabilities.sandboxes.stateUpdated', { id: connectionId, state }));
    await loadConnections();
  };

  return (
    <div className="space-y-5">
      {!sandboxEnabled && (
        <Alert className="border-amber-500/30 bg-amber-500/5 text-amber-800 dark:text-amber-200">
          <AlertDescription>{t('capabilities.sandboxDisabledBanner')}</AlertDescription>
        </Alert>
      )}

      {sandboxEnabled && (
        <SandboxInteractionPolicyCard csrf={csrf} canManage={canManage} />
      )}

      {canManage && sandboxEnabled && (
        <Card>
          <CardHeader className="pb-3">
            <div className="flex min-w-0 items-center gap-2.5">
              <AdminSectionIcon section="sandboxes" badged size="sm" />
              <div className="min-w-0">
                <CardTitle className="text-sm">{t('capabilities.sandboxes.addConnection')}</CardTitle>
                <CardDescription className="text-xs">{t('capabilities.sandboxes.connectionsDesc')}</CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleCreateDraft(e)} className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldId')}</Label>
                <Input
                  required
                  value={form.connection_id}
                  onChange={(e) => setForm((f) => ({ ...f, connection_id: e.target.value }))}
                  placeholder="k8s-sandbox-prod"
                  className="h-8 font-mono text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldAdapter')}</Label>
                <NativeSelect
                  value={form.adapter_kind}
                  onChange={(e) => setForm((f) => ({ ...f, adapter_kind: e.target.value }))}
                  className="h-8 w-full text-xs"
                >
                  <option value="neutral_http">Neutral HTTP Sandbox</option>
                  <option value="shell_echo_provider">Shell Echo Provider</option>
                </NativeSelect>
              </div>
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldEndpoint')}</Label>
                <Input
                  required
                  value={form.endpoint_url}
                  onChange={(e) => setForm((f) => ({ ...f, endpoint_url: e.target.value }))}
                  placeholder="https://sandbox.example.com"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldSecret')}</Label>
                {secrets.length > 0 ? (
                  <NativeSelect
                    value={form.logical_secret_id}
                    onChange={(e) => setForm((f) => ({ ...f, logical_secret_id: e.target.value }))}
                    className="h-8 w-full text-xs"
                  >
                    <option value="">{t('capabilities.sandboxes.noSecret')}</option>
                    {secrets
                      .filter((s) => s.purpose === 'sandbox_api')
                      .map((s) => (
                        <option key={s.logical_secret_id} value={s.logical_secret_id}>
                          {s.logical_secret_id} ({s.service_identity})
                        </option>
                      ))}
                  </NativeSelect>
                ) : (
                  <Input
                    value={form.logical_secret_id}
                    onChange={(e) => setForm((f) => ({ ...f, logical_secret_id: e.target.value }))}
                    placeholder="logical-secret-id (optional)"
                    className="h-8 text-xs"
                  />
                )}
              </div>
              <div className="flex justify-end sm:col-span-2">
                <Button type="submit" size="sm" disabled={busy !== null}>
                  {t('capabilities.sandboxes.saveDraftBtn')}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted-foreground">
          {t('capabilities.sandboxes.connectionsHeading')} ({connections.length})
        </span>
        <Button type="button" size="xs" variant="outline" disabled={loading} onClick={() => void loadConnections()}>
          <RefreshCw className={loading ? 'size-3 animate-spin' : 'size-3'} />
        </Button>
      </div>

      {connections.length === 0 ? (
        <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
          {t('capabilities.empty')}
        </div>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {connections.map((conn) => (
            <Card key={conn.connection_id} className="min-w-0 overflow-hidden">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex min-w-0 items-start gap-2.5">
                    <AdminSectionIcon section="sandboxes" badged size="sm" />
                    <div className="min-w-0">
                      <CardTitle className="truncate text-sm">{conn.connection_id}</CardTitle>
                      <div className="truncate font-mono text-[11px] text-muted-foreground tabular-nums">
                        {conn.adapter_kind} · {conn.guarantee_tier} · v{conn.version}
                      </div>
                    </div>
                  </div>
                  <Badge
                    variant={
                      conn.state === 'active'
                        ? 'success'
                        : conn.state === 'draining' || conn.state === 'draft'
                          ? 'warning'
                          : 'outline'
                    }
                    className="shrink-0"
                  >
                    <StatusBadgeIcon status={conn.state} className="size-3 shrink-0" />
                    {conn.state}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-1.5 text-[11px]">
                  <Badge variant="secondary">
                    <StatusBadgeIcon status={conn.health_status} className="size-3 shrink-0" />
                    health: {conn.health_status}
                  </Badge>
                  <Badge variant="outline">
                    <StatusBadgeIcon
                      status={conn.endpoint_fencing_proven ? 'verified' : 'pending'}
                      className="size-3 shrink-0"
                    />
                    {conn.endpoint_fencing_proven
                      ? t('capabilities.sandboxes.fencingProven')
                      : t('capabilities.sandboxes.fencingUnproven')}
                  </Badge>
                </div>
                {canManage && (
                  <div className="flex flex-wrap gap-1.5 border-t pt-2.5">
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={busy !== null}
                      onClick={() => void handleProbe(conn.connection_id)}
                    >
                      {t('capabilities.sandboxes.probeBtn')}
                    </Button>
                    {conn.state !== 'active' && (
                      <Button
                        type="button"
                        size="xs"
                        disabled={busy !== null || !conn.endpoint_fencing_proven}
                        onClick={() => void handleTransition(conn.connection_id, 'active', conn.version)}
                      >
                        {t('capabilities.sandboxes.activateBtn')}
                      </Button>
                    )}
                    {conn.state === 'active' && (
                      <Button
                        type="button"
                        size="xs"
                        variant="outline"
                        disabled={busy !== null}
                        onClick={() => void handleTransition(conn.connection_id, 'draining', conn.version)}
                      >
                        {t('capabilities.sandboxes.drainBtn')}
                      </Button>
                    )}
                    {conn.state !== 'disabled' && conn.state !== 'archived' && (
                      <Button
                        type="button"
                        size="xs"
                        variant="ghost"
                        disabled={busy !== null}
                        onClick={() => void handleTransition(conn.connection_id, 'disabled', conn.version)}
                      >
                        {t('common.disable')}
                      </Button>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
