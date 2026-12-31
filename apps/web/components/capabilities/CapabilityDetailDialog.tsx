import React, { useEffect, useState } from 'react';
import { Link } from 'react-router';
import {
  Box,
  ExternalLink,
  Lock,
  Save,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { useShellConfig } from '@/lib/shellConfig';
import { prefetchSpaPlane } from '@/lib/prefetchSpaPlane';
import { handleSpaPlaneAnchorClick } from '@/lib/spaPlaneHost';
import { resolveLocalizedText, type StudioPlugin, type WorkspaceSkill } from '@/plugins/registry';
import { apiJson } from '@/lib/studioApi';
import { loadSkillCustomNote, saveSkillCustomNote } from '@/lib/workspace/skillNotes';
import { useI18n } from '@/lib/i18n/I18nProvider';
import {
  resolveExtensionDisplay,
  resolveGovernedModuleDisplay,
  resolveSandboxProfileDisplay,
  resolveSkillPackageDisplay,
  type CatalogLocalizedText,
} from '@/lib/i18n/catalogLabels';
import type { MessageKey } from '@/lib/i18n';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import { Textarea } from '@/components/ui/textarea';
import {
  CapabilityProfileIcon,
  ExtensionVisualIcon,
  GovernedModuleIcon,
  SkillVisualIcon,
} from '@/components/ui/semanticIcons';

export function formatCapabilityTag(raw: string, t: (key: MessageKey) => string): string {
  switch (raw.trim().toLowerCase()) {
    case 'b08_module':
      return t('capabilities.tag.governedModule');
    case 'mcp_projection':
      return t('capabilities.tag.mcpProjection');
    case 'governed':
      return t('capabilities.tag.governed');
    case 'backend_skill_package_revision':
      return t('capabilities.tag.backendSkillPackage');
    default:
      return raw;
  }
}

export type CapabilityDetailItem =
  | {
      kind: 'tool';
      item: {
        id: string;
        name: string;
        version: string;
        description: string;
        display_name?: CatalogLocalizedText;
        display_name_i18n?: CatalogLocalizedText;
        description_i18n?: CatalogLocalizedText;
        source_kind: string;
        exposure_channels: string[];
        state: string;
        catalog_state: string;
        risk_tier: string;
      };
    }
  | {
      kind: 'sandbox_connection';
      item: {
        connection_id: string;
        version: number;
        adapter_kind: string;
        guarantee_tier: string;
        endpoint_fencing_proven: boolean;
        approved_profiles: string[];
        state: string;
        health_status: string;
        health_checked_at: number | null;
        catalog_state: string;
        qualification_level: string;
        admission_reason: string;
      };
    }
  | {
      kind: 'sandbox_profile';
      item: {
        alias: string;
        canonical_ref: string;
        classification: string;
        default_enabled: boolean;
        required_permissions: string[];
        requires_base_workspace: boolean;
        catalog_state: string;
      };
    }
  | {
      kind: 'backend_skill';
      item: {
        name: string;
        version: string;
        description: string;
        display_name?: CatalogLocalizedText;
        display_name_i18n?: CatalogLocalizedText;
        description_i18n?: CatalogLocalizedText;
        requires: string[];
        missing_dependencies?: string[];
        source_kind: string;
        catalog_state: string;
      };
    }
  | {
      kind: 'ui_skill';
      item: WorkspaceSkill;
    }
  | {
      kind: 'extension';
      item: {
        plugin: StudioPlugin;
        allowedPanelsCount: number;
      };
    };

export function CapabilityDetailDialog({
  selected,
  onClose,
  csrfToken,
  tenantId,
  principalId,
  selectedAppId,
  authorizedPerms,
  canManageModules,
  canManageSandboxes,
  onMutated,
  onUseSkillInWorkspace,
}: {
  selected: CapabilityDetailItem | null;
  onClose: () => void;
  csrfToken: string;
  tenantId: string;
  principalId: string;
  selectedAppId: string;
  authorizedPerms: ReadonlySet<string>;
  canManageModules: boolean;
  canManageSandboxes: boolean;
  onMutated: () => Promise<void>;
  onUseSkillInWorkspace?: (skillId: string) => void;
}) {
  const { t, locale, overrides } = useI18n();
  const { tenantConsoleUrl } = useShellConfig();
  const sandboxAdminUrl = `${tenantConsoleUrl.replace(/\/+$/, '')}/sandboxes`;
  const [busy, setBusy] = useState<string | null>(null);
  const [skillNote, setSkillNote] = useState('');

  useEffect(() => {
    setBusy(null);
    if (selected?.kind === 'ui_skill') {
      setSkillNote(loadSkillCustomNote(tenantId, principalId, selected.item.id));
    } else {
      setSkillNote('');
    }
  }, [selected, tenantId, principalId]);

  if (!selected) return null;

  const runModuleAction = async (moduleId: string, action: 'admit' | 'deprecate' | 'revoke') => {
    if (!csrfToken || !canManageModules) return;
    setBusy(action);
    const res = await apiJson(`/api/tenant/modules/${encodeURIComponent(moduleId)}/${action}`, {
      method: 'POST',
      csrfToken,
      body: {},
    });
    setBusy(null);
    if (!res.ok) {
      const text = `${action} failed (${res.status}): ${res.error ?? ''}`;
      toast.error(text);
      return;
    }
    const doneText = t('capabilities.detail.actionDone', { action });
    toast.success(doneText);
    await onMutated();
  };

  const runSandboxProbe = async (connectionId: string) => {
    if (!csrfToken || !canManageSandboxes) return;
    setBusy('probe');
    const res = await apiJson<{ ctk_report?: { all_required_passed?: boolean; error?: string } }>(
      `/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/probe`,
      { method: 'POST', csrfToken, body: { apply_ctk_evidence: true } },
    );
    setBusy(null);
    if (!res.ok) {
      const text = `${t('capabilities.sandboxes.probeFailed')} (${res.status}): ${res.error ?? ''}`;
      toast.error(text);
      return;
    }
    if (res.data.ctk_report?.all_required_passed) {
      const text = t('capabilities.sandboxes.probePassed', { id: connectionId });
      toast.success(text);
    } else {
      const text = `${t('capabilities.sandboxes.probeIncomplete', { id: connectionId })}: ${res.data.ctk_report?.error ?? ''}`;
      toast.warning(text);
    }
    await onMutated();
  };

  const runSandboxState = async (connectionId: string, state: string, expectedVersion: number) => {
    if (!csrfToken || !canManageSandboxes) return;
    setBusy(state);
    const res = await apiJson(`/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/state`, {
      method: 'POST',
      csrfToken,
      body: { state, expected_version: expectedVersion, tenant_explicit_grant: true },
    });
    setBusy(null);
    if (!res.ok) {
      const text = `${t('capabilities.sandboxes.stateFailed')} (${res.status}): ${res.error ?? ''}`;
      toast.error(text);
      return;
    }
    const text = t('capabilities.sandboxes.stateUpdated', { id: connectionId, state });
    toast.success(text);
    await onMutated();
  };

  const handleSaveSkillNote = () => {
    if (selected.kind !== 'ui_skill') return;
    saveSkillCustomNote(tenantId, principalId, selected.item.id, skillNote);
    const text = t('capabilities.detail.skillNoteSaved');
    toast.success(text);
  };

  const statusExplain = (catalogState: string, extraReason?: string) => {
    if (extraReason) return extraReason;
    switch (catalogState) {
      case 'dependencies_satisfied':
        return t('capabilities.detail.statusExplainReady');
      case 'discoverable':
        return t('capabilities.detail.statusExplainDiscoverable');
      case 'requires_config_or_approval':
        return t('capabilities.detail.statusExplainNeedsConfig');
      case 'temporarily_unavailable':
        return t('capabilities.detail.statusExplainUnavailable');
      default:
        return '';
    }
  };

  const toolDisp =
    selected.kind === 'tool' ? resolveGovernedModuleDisplay(selected.item, locale, overrides) : null;
  const profileDisp =
    selected.kind === 'sandbox_profile' ? resolveSandboxProfileDisplay(selected.item, locale, overrides) : null;
  const backendSkillDisp =
    selected.kind === 'backend_skill' ? resolveSkillPackageDisplay(selected.item, locale, overrides) : null;
  const extDisp =
    selected.kind === 'extension' ? resolveExtensionDisplay(selected.item.plugin, locale, overrides) : null;

  const title =
    selected.kind === 'tool'
      ? (toolDisp?.label ?? selected.item.name)
      : selected.kind === 'sandbox_connection'
        ? selected.item.connection_id
        : selected.kind === 'sandbox_profile'
          ? (profileDisp?.label ?? selected.item.alias)
          : selected.kind === 'backend_skill'
            ? (backendSkillDisp?.label ?? selected.item.name)
            : selected.kind === 'ui_skill'
              ? resolveLocalizedText(selected.item.name, locale)
              : (extDisp?.label ?? selected.item.plugin.id);

  const subtitle =
    selected.kind === 'tool'
      ? `${selected.item.id}${selected.item.version ? ` · v${selected.item.version}` : ''} · ${formatCapabilityTag(selected.item.source_kind, t)}`
      : selected.kind === 'sandbox_connection'
        ? `${selected.item.adapter_kind} · ${selected.item.guarantee_tier} · v${selected.item.version}`
        : selected.kind === 'sandbox_profile'
          ? (profileDisp?.secondaryId && profileDisp.secondaryId !== selected.item.canonical_ref
              ? `${profileDisp.secondaryId} · ${selected.item.canonical_ref}`
              : selected.item.canonical_ref)
          : selected.kind === 'backend_skill'
            ? [backendSkillDisp?.secondaryId, selected.item.version ? `v${selected.item.version}` : '', formatCapabilityTag(selected.item.source_kind, t)]
                .filter(Boolean)
                .join(' · ')
            : selected.kind === 'ui_skill'
              ? `${selected.item.slashCommand} · ${selected.item.id}`
              : (extDisp?.secondaryId ?? '');

  const dialogCatalogState =
    selected.kind === 'tool' ||
    selected.kind === 'sandbox_connection' ||
    selected.kind === 'sandbox_profile' ||
    selected.kind === 'backend_skill'
      ? selected.item.catalog_state
      : 'discoverable';

  const dialogStatusBadgeClass = (state: string): string => {
    switch (state) {
      case 'dependencies_satisfied':
        return 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300';
      case 'discoverable':
        return 'border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300';
      case 'requires_config_or_approval':
        return 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300';
      case 'temporarily_unavailable':
        return 'border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300';
      default:
        return '';
    }
  };

  const dialogStatusLabel =
    dialogCatalogState === 'dependencies_satisfied' ||
    dialogCatalogState === 'discoverable' ||
    dialogCatalogState === 'requires_config_or_approval' ||
    dialogCatalogState === 'temporarily_unavailable'
      ? t(`capabilities.state.${dialogCatalogState}` as MessageKey)
      : dialogCatalogState;

  const headerIcon =
    selected.kind === 'tool' ? (
      <GovernedModuleIcon moduleId={selected.item.id} sourceKind={selected.item.source_kind} className="size-4" />
    ) : selected.kind === 'sandbox_connection' ? (
      <Box className="size-4 text-muted-foreground" aria-hidden="true" />
    ) : selected.kind === 'sandbox_profile' ? (
      <CapabilityProfileIcon profileId={selected.item.alias || selected.item.canonical_ref} className="size-4" />
    ) : selected.kind === 'backend_skill' ? (
      <SkillVisualIcon skillId={selected.item.name} className="size-4" />
    ) : selected.kind === 'ui_skill' ? (
      <SkillVisualIcon skillId={selected.item.id} category={selected.item.category} className="size-4" />
    ) : (
      <ExtensionVisualIcon extensionId={selected.item.plugin.id} className="size-4" />
    );

  return (
    <Dialog open={selected !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <div className="flex items-start gap-3">
            <span className="mt-0.5 inline-flex size-9 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-muted/50">
              {headerIcon}
            </span>
            <div className="min-w-0 flex-1 space-y-1">
              <DialogTitle className="flex flex-wrap items-center gap-2 text-base">
                <span className="truncate">{title}</span>
                {selected.kind === 'ui_skill' && (
                  <Badge variant="outline" className="font-mono text-[11px]">
                    {selected.item.slashCommand}
                  </Badge>
                )}
                <Badge
                  variant="outline"
                  className={cn('text-[10.5px] font-medium', dialogStatusBadgeClass(dialogCatalogState))}
                >
                  {dialogStatusLabel}
                </Badge>
              </DialogTitle>
              {subtitle && <DialogDescription className="truncate font-mono text-xs">{subtitle}</DialogDescription>}
            </div>
          </div>
        </DialogHeader>

        {/* 1. Governed Module / MCP Tool */}
        {selected.kind === 'tool' && (
          <div className="space-y-4 text-xs">
            {toolDisp?.description && <p className="text-muted-foreground">{toolDisp.description}</p>}
            <div className="grid grid-cols-2 gap-2 rounded-lg border bg-muted/30 p-3">
              <div>
                <span className="text-muted-foreground">{t('capabilities.detail.stateLabel')}: </span>
                <span className="font-mono font-medium">{selected.item.state}</span>
              </div>
              <div>
                <span className="text-muted-foreground">{t('capabilities.detail.riskLabel')}: </span>
                <span className="font-mono font-medium">{formatCapabilityTag(selected.item.risk_tier, t)}</span>
              </div>
              <div className="col-span-2 flex flex-wrap items-center gap-1 pt-1">
                <span className="text-muted-foreground">{t('capabilities.detail.channelsLabel')}:</span>
                {selected.item.exposure_channels.map((ch) => (
                  <Badge key={ch} variant="secondary" className="text-[10px]">
                    {formatCapabilityTag(ch, t)}
                  </Badge>
                ))}
              </div>
            </div>
            <p className="text-muted-foreground">{statusExplain(selected.item.catalog_state)}</p>
            {canManageModules && (
              <>
                <Separator />
                <div className="space-y-2">
                  <div className="font-medium text-foreground">{t('capabilities.detail.adminActions')}</div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      size="xs"
                      disabled={busy !== null}
                      onClick={() => void runModuleAction(selected.item.id, 'admit')}
                    >
                      {t('admin.modules.admit')}
                    </Button>
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={busy !== null}
                      onClick={() => void runModuleAction(selected.item.id, 'deprecate')}
                    >
                      {t('admin.modules.deprecate')}
                    </Button>
                    <Button
                      type="button"
                      size="xs"
                      variant="destructive"
                      disabled={busy !== null}
                      onClick={() => void runModuleAction(selected.item.id, 'revoke')}
                    >
                      {t('admin.modules.revoke')}
                    </Button>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* 2. Sandbox Connection */}
        {selected.kind === 'sandbox_connection' && (
          <div className="space-y-4 text-xs">
            <div className="flex flex-wrap gap-1.5">
              <Badge variant="outline">{selected.item.state}</Badge>
              <Badge variant="secondary">health: {selected.item.health_status}</Badge>
              <Badge variant="outline">
                {selected.item.endpoint_fencing_proven ? (
                  <ShieldCheck className="mr-1 size-3 text-emerald-600" />
                ) : (
                  <ShieldAlert className="mr-1 size-3 text-amber-600" />
                )}
                {selected.item.endpoint_fencing_proven
                  ? t('capabilities.sandboxes.fencingProven')
                  : t('capabilities.sandboxes.fencingUnproven')}
              </Badge>
              <Badge variant="outline">{selected.item.qualification_level}</Badge>
            </div>
            <p className="rounded-lg border bg-muted/30 p-3 text-muted-foreground">
              {statusExplain(selected.item.catalog_state, selected.item.admission_reason || undefined)}
            </p>
            {selected.item.approved_profiles.length > 0 && (
              <div className="space-y-1.5">
                <div className="font-medium">{t('admin.capabilities.sandboxProfiles')}</div>
                <div className="flex flex-wrap gap-1">
                  {selected.item.approved_profiles.map((p) => {
                    const pDisp = resolveSandboxProfileDisplay(p, locale, overrides);
                    return (
                      <span
                        key={p}
                        title={p}
                        className="inline-flex items-center gap-1 rounded bg-muted px-1.5 py-0.5 text-[10px]"
                      >
                        <CapabilityProfileIcon profileId={p} className="size-3 shrink-0" />
                        <span>{pDisp.label}</span>
                      </span>
                    );
                  })}
                </div>
              </div>
            )}
            {canManageSandboxes && (
              <>
                <Separator />
                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    type="button"
                    size="xs"
                    variant="outline"
                    disabled={busy !== null}
                    onClick={() => void runSandboxProbe(selected.item.connection_id)}
                  >
                    {t('capabilities.sandboxes.probeBtn')}
                  </Button>
                  {selected.item.state !== 'active' && (
                    <Button
                      type="button"
                      size="xs"
                      disabled={busy !== null || !selected.item.endpoint_fencing_proven}
                      onClick={() => void runSandboxState(selected.item.connection_id, 'active', selected.item.version)}
                    >
                      {t('capabilities.sandboxes.activateBtn')}
                    </Button>
                  )}
                  {selected.item.state === 'active' && (
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={busy !== null}
                      onClick={() => void runSandboxState(selected.item.connection_id, 'draining', selected.item.version)}
                    >
                      {t('capabilities.sandboxes.drainBtn')}
                    </Button>
                  )}
                  {selected.item.state !== 'disabled' && selected.item.state !== 'archived' && (
                    <Button
                      type="button"
                      size="xs"
                      variant="ghost"
                      disabled={busy !== null}
                      onClick={() => void runSandboxState(selected.item.connection_id, 'disabled', selected.item.version)}
                    >
                      {t('common.disable')}
                    </Button>
                  )}
                  <a
                    href={sandboxAdminUrl}
                    onClick={(e) => handleSpaPlaneAnchorClick(e, sandboxAdminUrl)}
                    onPointerEnter={() => void prefetchSpaPlane(sandboxAdminUrl)}
                    className="ml-auto inline-flex items-center gap-1 text-primary hover:underline"
                  >
                    <span>{t('capabilities.sandboxes.manageInAdmin')}</span>
                    <ExternalLink className="size-3" />
                  </a>
                </div>
              </>
            )}
          </div>
        )}

        {/* 3. Sandbox Profile */}
        {selected.kind === 'sandbox_profile' && (
          <div className="space-y-4 text-xs">
            {profileDisp?.description && <p className="text-muted-foreground">{profileDisp.description}</p>}
            <div className="rounded-lg border bg-muted/30 p-3 space-y-1.5">
              <div>
                <span className="text-muted-foreground">{t('capabilities.detail.classificationLabel')}: </span>
                <span className="font-mono font-medium">{selected.item.classification}</span>
              </div>
              <div>
                <span className="text-muted-foreground">{t('capabilities.detail.defaultEnabledLabel')}: </span>
                <span className="font-medium">
                  {selected.item.default_enabled ? t('capabilities.detail.yes') : t('capabilities.sandboxes.experimental')}
                </span>
              </div>
              <div>
                <span className="text-muted-foreground">{t('capabilities.detail.requiresWorkspaceLabel')}: </span>
                <span className="font-medium">
                  {selected.item.requires_base_workspace ? t('capabilities.detail.yes') : t('capabilities.detail.no')}
                </span>
              </div>
            </div>
            <p className="text-muted-foreground">
              {selected.item.catalog_state === 'requires_config_or_approval'
                ? !selected.item.default_enabled
                  ? t('capabilities.detail.profileExperimentalReason')
                  : t('capabilities.detail.profileNeedsConnectionReason')
                : statusExplain(selected.item.catalog_state)}
            </p>
            {selected.item.required_permissions.length > 0 && (
              <div className="space-y-1.5">
                <div className="font-medium">{t('capabilities.detail.requiredPerms')}</div>
                <div className="flex flex-wrap gap-1">
                  {selected.item.required_permissions.map((perm) => (
                    <span key={perm} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px]">
                      {perm}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {canManageSandboxes && (
              <div className="pt-1">
                <a
                  href={sandboxAdminUrl}
                  onClick={(e) => handleSpaPlaneAnchorClick(e, sandboxAdminUrl)}
                  onPointerEnter={() => void prefetchSpaPlane(sandboxAdminUrl)}
                  className="inline-flex items-center gap-1 text-primary hover:underline"
                >
                  <span>{t('capabilities.sandboxes.manageInAdmin')}</span>
                  <ExternalLink className="size-3" />
                </a>
              </div>
            )}
          </div>
        )}

        {/* 4. Backend Governed Skill Package */}
        {selected.kind === 'backend_skill' && (
          <div className="space-y-4 text-xs">
            {backendSkillDisp?.description && <p className="text-muted-foreground">{backendSkillDisp.description}</p>}
            {(selected.item.missing_dependencies?.length ?? 0) > 0 ? (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 space-y-1.5">
                <div className="font-medium text-amber-800 dark:text-amber-200">
                  {t('capabilities.detail.missingDepsHeading')}
                </div>
                <p className="text-amber-800/80 dark:text-amber-200/80">
                  {t('capabilities.detail.missingDepsDesc')}
                </p>
                <div className="flex flex-wrap gap-1 pt-0.5">
                  {(selected.item.missing_dependencies ?? []).map((dep) => (
                    <Badge key={dep} variant="outline" className="border-amber-500/40 font-mono text-[10px]">
                      {dep}
                    </Badge>
                  ))}
                </div>
              </div>
            ) : (
              <p className="text-muted-foreground">{statusExplain(selected.item.catalog_state)}</p>
            )}
            <div className="space-y-1.5">
              <div className="font-medium">{t('capabilities.detail.requiredTools')}</div>
              <div className="flex flex-wrap gap-1">
                {selected.item.requires.map((req) => (
                  <span key={req} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px]">
                    {req}
                  </span>
                ))}
              </div>
            </div>
            <div className="flex items-start gap-2 rounded-lg border bg-muted/30 p-3 text-muted-foreground">
              <Lock className="mt-0.5 size-3.5 shrink-0" />
              <span>{t('capabilities.detail.immutableBackendSkillNote')}</span>
            </div>
          </div>
        )}

        {/* 5. Frontend Workspace Prompt Template (Editable Local Prompt Customization) */}
        {selected.kind === 'ui_skill' && (
          <div className="space-y-4 text-xs">
            <p className="text-muted-foreground">{resolveLocalizedText(selected.item.description, locale)}</p>
            {selected.item.recommendedTools && selected.item.recommendedTools.length > 0 && (
              <div className="space-y-1">
                <div className="font-medium">{t('capabilities.detail.recommendedTools')}</div>
                <div className="flex flex-wrap gap-1">
                  {selected.item.recommendedTools.map((tk) => (
                    <Badge key={tk} variant="secondary" className="font-mono text-[10px]">
                      {tk}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
            {selected.item.intakeQuestions && selected.item.intakeQuestions.length > 0 && (
              <div className="space-y-1.5">
                <div className="font-medium">{t('capabilities.detail.intakeQuestions')}</div>
                <div className="space-y-1.5 rounded-lg border bg-muted/30 p-2.5">
                  {selected.item.intakeQuestions.map((q) => (
                    <div key={q.id} className="flex flex-wrap items-center gap-1.5">
                      <span className="font-medium">{resolveLocalizedText(q.label, locale)}:</span>
                      {q.options.map((opt) => (
                        <Badge key={opt.value} variant="outline" className="text-[10px]">
                          {resolveLocalizedText(opt.label, locale)}
                        </Badge>
                      ))}
                    </div>
                  ))}
                </div>
              </div>
            )}
            {selected.item.starterPrompts && selected.item.starterPrompts.length > 0 && (
              <div className="space-y-1">
                <div className="font-medium">{t('capabilities.detail.starterPrompts')}</div>
                <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                  {selected.item.starterPrompts.map((sp, idx) => (
                    <li key={idx}>{resolveLocalizedText(sp, locale)}</li>
                  ))}
                </ul>
              </div>
            )}
            <Separator />
            <div className="space-y-2">
              <Label className="text-xs font-medium">{t('capabilities.detail.customSkillNoteLabel')}</Label>
              <Textarea
                rows={3}
                value={skillNote}
                onChange={(e) => setSkillNote(e.target.value)}
                placeholder={t('capabilities.detail.customSkillNotePlaceholder')}
                className="text-xs"
              />
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] text-muted-foreground">
                  {t('capabilities.detail.customSkillNoteHint')}
                </span>
                <Button type="button" size="xs" variant="outline" onClick={handleSaveSkillNote}>
                  <Save className="mr-1 size-3" />
                  {t('capabilities.detail.saveNoteBtn')}
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* 6. Studio Extension Plugin */}
        {selected.kind === 'extension' && (
          <div className="space-y-4 text-xs">
            {extDisp?.description && (
              <p className="text-muted-foreground">{extDisp.description}</p>
            )}
            <div className="space-y-2.5">
              {(selected.item.plugin.skills?.length ?? 0) > 0 && (
                <div className="space-y-1">
                  <div className="font-medium">{t('capabilities.tab.skills')} ({selected.item.plugin.skills?.length})</div>
                  <div className="flex flex-wrap gap-1">
                    {(selected.item.plugin.skills ?? []).map((sk) => (
                      <Badge key={sk.id} variant="secondary" className="text-[10px]">
                        {resolveLocalizedText(sk.name, locale)} ({sk.slashCommand})
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
              {Object.keys(selected.item.plugin.toolResultRenderers ?? {}).length > 0 && (
                <div className="space-y-1">
                  <div className="font-medium">{t('capabilities.detail.toolRenderers')}</div>
                  <div className="flex flex-wrap gap-1">
                    {Object.keys(selected.item.plugin.toolResultRenderers ?? {}).map((toolName) => (
                      <span key={toolName} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px]">
                        {toolName}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {(selected.item.plugin.artifactRenderers?.length ?? 0) > 0 && (
                <div className="space-y-1">
                  <div className="font-medium">{t('capabilities.detail.artifactRenderers')}</div>
                  <div className="flex flex-wrap gap-1">
                    {(selected.item.plugin.artifactRenderers ?? []).map((ar) => (
                      <Badge key={ar.id} variant="outline" className="font-mono text-[10px]">
                        {ar.id} ({ar.languages.join(', ')})
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
              {(selected.item.plugin.workspacePanels?.length ?? 0) > 0 && (
                <div className="space-y-1">
                  <div className="font-medium">{t('capabilities.detail.inspectorPanels')}</div>
                  <div className="space-y-1">
                    {(selected.item.plugin.workspacePanels ?? []).map((panel) => {
                      const hasPerm = authorizedPerms.has(panel.permission);
                      return (
                        <div key={panel.id} className="flex items-center justify-between rounded border px-2.5 py-1.5">
                          <div>
                            <div className="font-medium">{resolveLocalizedText(panel.label, locale)}</div>
                            <div className="font-mono text-[10px] text-muted-foreground">
                              {panel.id} · perm: {panel.permission} · {panel.placement ?? 'overflow'}
                            </div>
                          </div>
                          <Badge variant={hasPerm ? 'default' : 'outline'} className="text-[10px]">
                            {hasPerm ? t('capabilities.detail.authorized') : t('capabilities.detail.restricted')}
                          </Badge>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
            <div className="flex items-start gap-2 rounded-lg border bg-muted/30 p-3 text-muted-foreground">
              <Lock className="mt-0.5 size-3.5 shrink-0" />
              <span>{t('capabilities.detail.compiledExtensionNote')}</span>
            </div>
          </div>
        )}

        <DialogFooter className="gap-2">
          {selected.kind === 'ui_skill' &&
            (onUseSkillInWorkspace ? (
              <Button
                type="button"
                size="sm"
                onClick={() => {
                  const id = selected.item.id;
                  onClose();
                  onUseSkillInWorkspace(id);
                }}
              >
                <Sparkles className="mr-1.5 size-3.5" />
                {t('capabilities.skills.openInWorkspace')}
              </Button>
            ) : (
              <Button asChild size="sm">
                <Link
                  to={`/workspace?skill=${encodeURIComponent(selected.item.id)}${selectedAppId ? `&app=${encodeURIComponent(selectedAppId)}` : ''}`}
                >
                  <Sparkles className="mr-1.5 size-3.5" />
                  {t('capabilities.skills.openInWorkspace')}
                </Link>
              </Button>
            ))}
          <Button type="button" size="sm" variant="outline" onClick={onClose}>
            {t('common.close')}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
