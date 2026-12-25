'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  Lock,
  Save,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { resolveLocalizedText, type StudioPlugin, type WorkspaceSkill } from '@/plugins/registry';
import { apiJson } from '@/lib/studioApi';
import { loadSkillCustomNote, saveSkillCustomNote } from '@/lib/workspace/skillNotes';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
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

export type CapabilityDetailItem =
  | {
      kind: 'tool';
      item: {
        id: string;
        name: string;
        version: string;
        description: string;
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
  const { t, locale } = useI18n();
  const [busy, setBusy] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ ok: boolean; text: string } | null>(null);
  const [skillNote, setSkillNote] = useState('');

  useEffect(() => {
    setFeedback(null);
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
    setFeedback(null);
    const res = await apiJson(`/api/tenant/modules/${encodeURIComponent(moduleId)}/${action}`, {
      method: 'POST',
      csrfToken,
      body: {},
    });
    setBusy(null);
    if (!res.ok) {
      const text = `${action} failed (${res.status}): ${res.error ?? ''}`;
      setFeedback({ ok: false, text });
      toast.error(text);
      return;
    }
    const doneText = t('capabilities.detail.actionDone', { action });
    setFeedback({ ok: true, text: doneText });
    toast.success(doneText);
    await onMutated();
  };

  const runSandboxProbe = async (connectionId: string) => {
    if (!csrfToken || !canManageSandboxes) return;
    setBusy('probe');
    setFeedback(null);
    const res = await apiJson<{ ctk_report?: { all_required_passed?: boolean; error?: string } }>(
      `/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/probe`,
      { method: 'POST', csrfToken, body: { apply_ctk_evidence: true } },
    );
    setBusy(null);
    if (!res.ok) {
      const text = `${t('capabilities.sandboxes.probeFailed')} (${res.status}): ${res.error ?? ''}`;
      setFeedback({ ok: false, text });
      toast.error(text);
      return;
    }
    if (res.data.ctk_report?.all_required_passed) {
      const text = t('capabilities.sandboxes.probePassed', { id: connectionId });
      setFeedback({ ok: true, text });
      toast.success(text);
    } else {
      const text = `${t('capabilities.sandboxes.probeIncomplete', { id: connectionId })}: ${res.data.ctk_report?.error ?? ''}`;
      setFeedback({ ok: false, text });
      toast.warning(text);
    }
    await onMutated();
  };

  const runSandboxState = async (connectionId: string, state: string, expectedVersion: number) => {
    if (!csrfToken || !canManageSandboxes) return;
    setBusy(state);
    setFeedback(null);
    const res = await apiJson(`/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/state`, {
      method: 'POST',
      csrfToken,
      body: { state, expected_version: expectedVersion, tenant_explicit_grant: true },
    });
    setBusy(null);
    if (!res.ok) {
      const text = `${t('capabilities.sandboxes.stateFailed')} (${res.status}): ${res.error ?? ''}`;
      setFeedback({ ok: false, text });
      toast.error(text);
      return;
    }
    const text = t('capabilities.sandboxes.stateUpdated', { id: connectionId, state });
    setFeedback({ ok: true, text });
    toast.success(text);
    await onMutated();
  };

  const handleSaveSkillNote = () => {
    if (selected.kind !== 'ui_skill') return;
    saveSkillCustomNote(tenantId, principalId, selected.item.id, skillNote);
    const text = t('capabilities.detail.skillNoteSaved');
    setFeedback({ ok: true, text });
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

  const title =
    selected.kind === 'tool'
      ? selected.item.name
      : selected.kind === 'sandbox_connection'
        ? selected.item.connection_id
        : selected.kind === 'sandbox_profile'
          ? selected.item.alias
          : selected.kind === 'backend_skill'
            ? selected.item.name
            : selected.kind === 'ui_skill'
              ? resolveLocalizedText(selected.item.name, locale)
              : selected.item.plugin.name;

  const subtitle =
    selected.kind === 'tool'
      ? `${selected.item.id}${selected.item.version ? ` · v${selected.item.version}` : ''} · ${selected.item.source_kind}`
      : selected.kind === 'sandbox_connection'
        ? `${selected.item.adapter_kind} · ${selected.item.guarantee_tier} · v${selected.item.version}`
        : selected.kind === 'sandbox_profile'
          ? selected.item.canonical_ref
          : selected.kind === 'backend_skill'
            ? `v${selected.item.version} · ${selected.item.source_kind}`
            : selected.kind === 'ui_skill'
              ? `${selected.item.slashCommand} · ${selected.item.id}`
              : selected.item.plugin.id;

  return (
    <Dialog open={selected !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle className="flex flex-wrap items-center gap-2 text-base">
            <span>{title}</span>
            {selected.kind === 'ui_skill' && (
              <Badge variant="outline" className="font-mono text-[11px]">
                {selected.item.slashCommand}
              </Badge>
            )}
          </DialogTitle>
          <DialogDescription className="font-mono text-xs">{subtitle}</DialogDescription>
        </DialogHeader>

        {feedback && (
          <div
            className={
              feedback.ok
                ? 'flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-700 dark:text-emerald-300'
                : 'flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive'
            }
          >
            {feedback.ok ? <CheckCircle2 className="size-3.5 shrink-0" /> : <AlertCircle className="size-3.5 shrink-0" />}
            <span>{feedback.text}</span>
          </div>
        )}

        {/* 1. B08 / MCP Tool */}
        {selected.kind === 'tool' && (
          <div className="space-y-4 text-xs">
            {selected.item.description && <p className="text-muted-foreground">{selected.item.description}</p>}
            <div className="grid grid-cols-2 gap-2 rounded-lg border bg-muted/30 p-3">
              <div>
                <span className="text-muted-foreground">{t('capabilities.detail.stateLabel')}: </span>
                <span className="font-mono font-medium">{selected.item.state}</span>
              </div>
              <div>
                <span className="text-muted-foreground">{t('capabilities.detail.riskLabel')}: </span>
                <span className="font-mono font-medium">{selected.item.risk_tier}</span>
              </div>
              <div className="col-span-2 flex flex-wrap items-center gap-1 pt-1">
                <span className="text-muted-foreground">{t('capabilities.detail.channelsLabel')}:</span>
                {selected.item.exposure_channels.map((ch) => (
                  <Badge key={ch} variant="secondary" className="text-[10px]">
                    {ch}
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
                  {selected.item.approved_profiles.map((p) => (
                    <span key={p} className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px]">
                      {p}
                    </span>
                  ))}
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
                  <Link href="/admin" className="ml-auto inline-flex items-center gap-1 text-primary hover:underline">
                    <span>{t('capabilities.sandboxes.manageInAdmin')}</span>
                    <ExternalLink className="size-3" />
                  </Link>
                </div>
              </>
            )}
          </div>
        )}

        {/* 3. Sandbox Profile */}
        {selected.kind === 'sandbox_profile' && (
          <div className="space-y-4 text-xs">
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
                <Link href="/admin" className="inline-flex items-center gap-1 text-primary hover:underline">
                  <span>{t('capabilities.sandboxes.manageInAdmin')}</span>
                  <ExternalLink className="size-3" />
                </Link>
              </div>
            )}
          </div>
        )}

        {/* 4. Backend Governed Skill Package */}
        {selected.kind === 'backend_skill' && (
          <div className="space-y-4 text-xs">
            <p className="text-muted-foreground">{selected.item.description}</p>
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
            {selected.item.plugin.description && (
              <p className="text-muted-foreground">{selected.item.plugin.description}</p>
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
                  href={`/workspace?skill=${encodeURIComponent(selected.item.id)}${selectedAppId ? `&app=${encodeURIComponent(selectedAppId)}` : ''}`}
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
