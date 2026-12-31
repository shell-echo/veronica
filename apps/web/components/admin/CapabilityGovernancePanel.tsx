import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Plus, RefreshCw, Save } from 'lucide-react';
import {
  createEmptyUiCapabilityManifest,
  fetchUiCapabilityManifest,
  isValidCapabilityId,
  resolveManifestLocalizedText,
  type UiCapabilityManifestV1,
} from '@/lib/capabilities/uiCapabilityManifest';
import {
  resolveExtensionDisplay,
  resolveGovernedModuleDisplay,
  resolveSandboxProfileDisplay,
  resolveSkillPackageDisplay,
} from '@/lib/i18n/catalogLabels';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { CapabilityProfileIcon } from '@/components/ui/semanticIcons';
import { Switch } from '@/components/ui/switch';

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
  const { t, locale, overrides } = useI18n();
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

  const loadEntitlement = useCallback(
    async (tid: string) => {
      const target = tid.trim();
      if (!target) return;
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
    },
    [setError, t],
  );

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
            <div className="min-w-0">
              <CardTitle className="text-sm font-semibold">
                {t('admin.capabilities.targetTenant')}
              </CardTitle>
              <CardDescription className="text-xs">{t('admin.capabilities.strictDenyHint')}</CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant={provisioned ? 'success' : 'outline'}>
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
                <div className="min-w-0">
                  <CardTitle className="text-sm">{t('admin.capabilities.sandboxSection')}</CardTitle>
                  <CardDescription className="text-xs">{t('admin.capabilities.sandboxSectionDesc')}</CardDescription>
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
                    const disp = resolveSandboxProfileDisplay(prof, locale, overrides);
                    return (
                      <label
                        key={prof.canonical_ref}
                        title={prof.canonical_ref}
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
                        <div className="min-w-0 flex-1 leading-tight">
                          <div className="truncate font-medium text-foreground">{disp.label}</div>
                          {disp.secondaryId && (
                            <div className="truncate font-mono text-[10px] text-muted-foreground">
                              {disp.secondaryId}
                            </div>
                          )}
                        </div>
                        {!prof.default_enabled && (
                          <Badge variant="outline" className="ml-auto shrink-0 text-[9px]">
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
              <div className="min-w-0">
                <CardTitle className="text-sm">{t('admin.capabilities.modulesAndSkillsSection')}</CardTitle>
                <CardDescription className="text-xs">{t('admin.capabilities.modulesAndSkillsDesc')}</CardDescription>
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
                    {catalog.module_ids.map((mid) => {
                      const disp = resolveGovernedModuleDisplay(mid, locale, overrides);
                      return (
                        <label
                          key={mid}
                          title={mid}
                          className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                        >
                          <input
                            type="checkbox"
                            disabled={!canWrite}
                            checked={allowedModules.includes(mid)}
                            onChange={() => setAllowedModules((prev) => toggleInList(prev, mid))}
                          />
                          <div className="min-w-0 flex-1 leading-tight">
                            <div className="truncate font-medium text-foreground">{disp.label}</div>
                            {disp.secondaryId && (
                              <div className="truncate font-mono text-[10px] text-muted-foreground">
                                {disp.secondaryId}
                              </div>
                            )}
                          </div>
                        </label>
                      );
                    })}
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
                    {catalog.skill_packages.map((pkg) => {
                      const disp = resolveSkillPackageDisplay(pkg, locale, overrides);
                      return (
                        <label
                          key={pkg}
                          title={pkg}
                          className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                        >
                          <input
                            type="checkbox"
                            disabled={!canWrite}
                            checked={allowedSkillPackages.includes(pkg)}
                            onChange={() => setAllowedSkillPackages((prev) => toggleInList(prev, pkg))}
                          />
                          <div className="min-w-0 flex-1 leading-tight">
                            <div className="truncate font-medium text-foreground">{disp.label}</div>
                            {disp.secondaryId && (
                              <div className="truncate font-mono text-[10px] text-muted-foreground">
                                {disp.secondaryId}
                              </div>
                            )}
                          </div>
                        </label>
                      );
                    })}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* 3. Frontend Workspace Skills */}
          <Card>
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <CardTitle className="text-sm">{t('admin.capabilities.uiSkillsSection')}</CardTitle>
                  <CardDescription className="text-xs">{t('admin.capabilities.uiSkillsDesc')}</CardDescription>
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
                <div className="min-w-0">
                  <CardTitle className="text-sm">{t('admin.capabilities.uiExtensionsSection')}</CardTitle>
                  <CardDescription className="text-xs">{t('admin.capabilities.uiExtensionsDesc')}</CardDescription>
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
                  {uiExtensionEntries.map((pl) => {
                    const disp = resolveExtensionDisplay(pl, locale, overrides);
                    return (
                      <label
                        key={pl.id}
                        title={pl.id}
                        className="flex min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs hover:bg-muted/40"
                      >
                        <input
                          type="checkbox"
                          disabled={!canWrite}
                          checked={allowedUiExtensions.includes(pl.id)}
                          onChange={() => setAllowedUiExtensions((prev) => toggleInList(prev, pl.id))}
                        />
                        <span className="truncate font-medium">{disp.label}</span>
                        {disp.secondaryId && (
                          <span className="ml-auto shrink-0 font-mono text-[10px] text-muted-foreground">
                            {disp.secondaryId}
                          </span>
                        )}
                      </label>
                    );
                  })}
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
