import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ExternalLink, Plus, RefreshCw, Save } from 'lucide-react';
import {
  createEmptyUiCapabilityManifest,
  fetchUiCapabilityManifest,
  isValidCapabilityId,
  resolveManifestLocalizedText,
  type UiCapabilityManifestV1,
} from '@/lib/capabilities/uiCapabilityManifest';
import {
  normalizeSandboxProfileKey,
  resolveExtensionDisplay,
  resolveGovernedModuleDisplay,
  resolveSandboxProfileDisplay,
  resolveSkillPackageDisplay,
  type CatalogLocalizedText,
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

export function TenantApplicationsPanel({
  csrf,
  canManage,
}: {
  csrf: string;
  canManage: boolean;
}) {
  const { t, locale, overrides } = useI18n();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const [data, setData] = useState<TenantApplicationsResponse | null>(null);
  const [catalogModules, setCatalogModules] = useState<
    Array<{
      id: string;
      name?: string;
      display_name?: CatalogLocalizedText;
      display_name_i18n?: CatalogLocalizedText;
      description?: string;
      description_i18n?: CatalogLocalizedText;
    }>
  >([]);
  const [catalogSkills, setCatalogSkills] = useState<
    Array<{
      name: string;
      display_name?: CatalogLocalizedText;
      display_name_i18n?: CatalogLocalizedText;
      description?: string;
      description_i18n?: CatalogLocalizedText;
    }>
  >([]);
  const [tenantSkillDefs, setTenantSkillDefs] = useState<
    Array<{ resource_id: string; state: string; slash_command: string | null }>
  >([]);
  const [tenantExtDefs, setTenantExtDefs] = useState<Array<{ resource_id: string; state: string }>>(
    [],
  );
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
          tools_and_integrations?: {
            entries?: Array<{
              id: string;
              name?: string;
              display_name?: CatalogLocalizedText;
              display_name_i18n?: CatalogLocalizedText;
              description?: string;
              description_i18n?: CatalogLocalizedText;
            }>;
          };
          skills?: {
            governed_packages?: Array<{
              name: string;
              display_name?: CatalogLocalizedText;
              display_name_i18n?: CatalogLocalizedText;
              description?: string;
              description_i18n?: CatalogLocalizedText;
            }>;
          };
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
      setCatalogModules(catRes.data.sections?.tools_and_integrations?.entries ?? []);
      setCatalogSkills(catRes.data.sections?.skills?.governed_packages ?? []);
    }
    if (defsRes.ok) {
      const defs = (defsRes.data.definitions ?? []).map((d) => d.definition);
      setTenantSkillDefs(defs.filter((d) => d.kind === 'skill' && d.state !== 'archived'));
      setTenantExtDefs(defs.filter((d) => d.kind === 'extension' && d.state !== 'archived'));
      setTenantDefsLoaded(true);
    } else {
      setTenantDefsLoaded(false);
    }
  }, [setError, t]);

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

  const ent = data?.tenant_entitlement;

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
              <div className="min-w-0">
                <CardTitle className="text-sm">{t('admin.applications.ceilingHeading')}</CardTitle>
                <CardDescription className="text-xs">{t('admin.applications.ceilingDesc')}</CardDescription>
              </div>
              <Button
                type="button"
                size="xs"
                variant="outline"
                disabled={loading}
                onClick={() => void loadApplications()}
              >
                <RefreshCw className={loading ? 'size-3 shrink-0 animate-spin' : 'size-3 shrink-0'} />
              </Button>
            </div>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2 text-xs">
            <Badge variant={ent.sandbox_enabled ? 'success' : 'outline'}>
              Sandbox: {ent.sandbox_enabled ? `${entitledProfiles.length} profiles` : 'OFF'}
            </Badge>
            <Badge variant="secondary" className="tabular-nums">
              UI Skills: {entitledUiSkills.length}
            </Badge>
            <Badge variant="secondary" className="tabular-nums">
              UI Extensions: {entitledUiExts.length}
            </Badge>
            <Badge variant="secondary" className="tabular-nums">
              Modules: {catalogModules.length}
            </Badge>
            <Badge variant="outline" className="tabular-nums">
              Entitlement v{ent.entitlement_version}
            </Badge>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-3 md:grid-cols-2">
        {(data?.applications ?? []).map((app) => (
          <Card key={app.app_id} className="min-w-0 overflow-hidden">
            <CardHeader className="pb-2">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <CardTitle className="truncate text-sm">{app.display_name}</CardTitle>
                  <div className="mt-0.5 truncate font-mono text-[11px] text-muted-foreground tabular-nums">
                    {app.app_id} · v{app.version}
                  </div>
                </div>
                <Badge variant={app.state === 'active' ? 'success' : 'outline'} className="shrink-0">
                  {app.state}
                </Badge>
              </div>
              {app.description && <CardDescription className="text-xs">{app.description}</CardDescription>}
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap gap-1.5 text-[11px]">
                <Badge variant="secondary" className="tabular-nums">
                  sandbox: {app.allowed_sandbox_profiles.length}
                </Badge>
                <Badge variant="secondary" className="tabular-nums">
                  modules: {app.allowed_module_ids.length}
                </Badge>
                <Badge variant="secondary" className="tabular-nums">
                  ui skills: {app.allowed_ui_skills.length}
                </Badge>
                <Badge variant="secondary" className="tabular-nums">
                  extensions: {app.allowed_ui_extensions.length}
                </Badge>
                {(app.allowed_tenant_skills?.length ?? 0) > 0 && (
                  <Badge variant="outline" className="tabular-nums">
                    tenant skills: {app.allowed_tenant_skills?.length}
                  </Badge>
                )}
                {(app.allowed_tenant_extensions?.length ?? 0) > 0 && (
                  <Badge variant="outline" className="tabular-nums">
                    tenant ext: {app.allowed_tenant_extensions?.length}
                  </Badge>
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
              <div className="min-w-0">
                <CardTitle className="text-sm">
                  {editingVersion > 0
                    ? t('admin.applications.editHeading', { id: appId })
                    : t('admin.applications.createHeading')}
                </CardTitle>
                <CardDescription className="text-xs">{t('admin.applications.formDesc')}</CardDescription>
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
                      {entitledProfiles.map((p) => {
                        const disp = resolveSandboxProfileDisplay(p, locale, overrides);
                        const shortId = normalizeSandboxProfileKey(p);
                        return (
                          <label
                            key={p}
                            title={p}
                            className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40"
                          >
                            <input
                              type="checkbox"
                              checked={selectedProfiles.includes(p)}
                              onChange={() => setSelectedProfiles((prev) => toggleInList(prev, p))}
                            />
                            <CapabilityProfileIcon profileId={p} className="size-3.5 shrink-0" />
                            <span className="truncate font-medium">{disp.label}</span>
                            {disp.secondaryId && (
                              <span className="ml-auto shrink-0 font-mono text-[10px] text-muted-foreground">
                                {shortId}
                              </span>
                            )}
                          </label>
                        );
                      })}
                    </div>
                  </div>
                )}

                {(entitledUiSkills.length > 0 || !ent?.enforced) && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.capabilities.uiSkillsSection')}</span>
                    {entitledUiSkills.length > 0 && (
                      <div className="grid gap-1">
                        {entitledUiSkills.map((sk) => (
                          <label
                            key={sk.id}
                            className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40"
                          >
                            <input
                              type="checkbox"
                              checked={selectedUiSkills.includes(sk.id)}
                              onChange={() => setSelectedUiSkills((prev) => toggleInList(prev, sk.id))}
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
                          placeholder={locale === 'zh-CN' ? '手动添加 UI 技能 ID' : 'Add UI skill ID'}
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
                      {catalogModules.map((m) => {
                        const disp = resolveGovernedModuleDisplay(m, locale, overrides);
                        return (
                          <label
                            key={m.id}
                            title={m.id}
                            className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40"
                          >
                            <input
                              type="checkbox"
                              checked={selectedModules.includes(m.id)}
                              onChange={() => setSelectedModules((prev) => toggleInList(prev, m.id))}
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
                  </div>
                )}

                {(entitledUiExts.length > 0 || !ent?.enforced) && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.capabilities.uiExtensionsSection')}</span>
                    {entitledUiExts.length > 0 && (
                      <div className="grid gap-1">
                        {entitledUiExts.map((pl) => {
                          const disp = resolveExtensionDisplay(pl, locale, overrides);
                          return (
                            <label
                              key={pl.id}
                              title={pl.id}
                              className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40"
                            >
                              <input
                                type="checkbox"
                                checked={selectedUiExtensions.includes(pl.id)}
                                onChange={() => setSelectedUiExtensions((prev) => toggleInList(prev, pl.id))}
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
                          placeholder={locale === 'zh-CN' ? '手动添加 UI 扩展 ID' : 'Add UI extension ID'}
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
                      {catalogSkills.map((sk) => {
                        const disp = resolveSkillPackageDisplay(sk, locale, overrides);
                        return (
                          <label
                            key={sk.name}
                            title={sk.name}
                            className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40"
                          >
                            <input
                              type="checkbox"
                              checked={selectedSkills.includes(sk.name)}
                              onChange={() => setSelectedSkills((prev) => toggleInList(prev, sk.name))}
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
                  </div>
                )}

                {ent?.allow_tenant_custom_skills && tenantSkillDefs.length > 0 && (
                  <div className="space-y-1.5">
                    <span className="text-xs font-medium">{t('admin.applications.tenantSkillsHeading')}</span>
                    <div className="grid gap-1">
                      {tenantSkillDefs.map((sk) => (
                        <label
                          key={sk.resource_id}
                          className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40"
                        >
                          <input
                            type="checkbox"
                            checked={selectedTenantSkills.includes(sk.resource_id)}
                            onChange={() => setSelectedTenantSkills((prev) => toggleInList(prev, sk.resource_id))}
                          />
                          <span className="truncate font-mono text-[11px]">{sk.resource_id}</span>
                          {sk.slash_command && (
                            <span className="ml-auto shrink-0 font-mono text-[10px] text-muted-foreground">
                              {sk.slash_command}
                            </span>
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
                        <label
                          key={ext.resource_id}
                          className="flex min-w-0 cursor-pointer items-center gap-2 rounded border px-2 py-1 text-xs hover:bg-muted/40"
                        >
                          <input
                            type="checkbox"
                            checked={selectedTenantExtensions.includes(ext.resource_id)}
                            onChange={() =>
                              setSelectedTenantExtensions((prev) => toggleInList(prev, ext.resource_id))
                            }
                          />
                          <span className="truncate font-mono text-[11px]">{ext.resource_id}</span>
                          <span className="ml-auto shrink-0 text-[10px] text-muted-foreground">{ext.state}</span>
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
