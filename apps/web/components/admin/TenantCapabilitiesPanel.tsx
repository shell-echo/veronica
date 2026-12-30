import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Plus, Puzzle, RefreshCw } from 'lucide-react';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import {
  AdminSectionIcon,
  ExtensionVisualIcon,
  SectionIconBadge,
  SkillVisualIcon,
  StatusBadgeIcon,
} from '@/components/ui/semanticIcons';
import { TenantCapabilityEditorDialog } from '@/components/capabilities/TenantCapabilityEditorDialog';
import {
  type DeclarativeExtensionSpec,
  type TenantCapabilityDefinitionsResponse,
  type TenantCapabilityKind,
  type TenantSkillSpec,
} from '@/lib/capabilities/runtimeCatalog';

function pickLocalized(
  text: string | { en: string; 'zh-CN': string } | undefined,
  locale: 'en' | 'zh-CN',
): string {
  if (!text) return '';
  if (typeof text === 'string') return text;
  return text[locale] ?? text.en ?? '';
}

/**
 * Control Plane Tenant Governance panel hosting creation, revision editing, publication,
 * disablement, and rollback of tenant-defined declarative Skills & Extensions via
 * `TenantCapabilityEditorDialog`.
 */
export function TenantCapabilitiesPanel({
  tenantId,
  csrf,
  canManage,
}: {
  tenantId: string;
  csrf: string;
  canManage: boolean;
}) {
  const { t, locale } = useI18n();
  const [loading, setLoading] = useState(true);
  const [defs, setDefs] = useState<TenantCapabilityDefinitionsResponse | null>(null);
  const [editorState, setEditorState] = useState<{
    open: boolean;
    kind: TenantCapabilityKind;
    resourceId: string | null;
  }>({ open: false, kind: 'skill', resourceId: null });
  const abortRef = useRef<AbortController | null>(null);

  const loadDefinitions = useCallback(async () => {
    safeAbort(abortRef.current);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setLoading(true);
    try {
      const res = await apiJson<TenantCapabilityDefinitionsResponse>(
        '/api/tenant/capabilities/definitions',
        { signal: ctrl.signal },
      );
      if (ctrl.signal.aborted) return;
      if (res.ok) {
        setDefs(res.data);
      } else {
        setDefs(null);
        toast.error(res.error || t('capabilities.loadError'));
      }
    } finally {
      if (!ctrl.signal.aborted) setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void loadDefinitions();
    return () => safeAbort(abortRef.current);
  }, [tenantId, loadDefinitions]);

  const skillDefs = (defs?.definitions ?? []).filter((d) => d.definition.kind === 'skill');
  const extDefs = (defs?.definitions ?? []).filter((d) => d.definition.kind === 'extension');
  const skillsCeilingEnabled = defs?.ceilings?.allow_tenant_custom_skills === true;
  const extsCeilingEnabled = defs?.ceilings?.allow_tenant_custom_extensions === true;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <AdminSectionIcon section="capabilities" badged size="sm" />
          <Badge variant={skillsCeilingEnabled ? 'secondary' : 'outline'}>
            <StatusBadgeIcon status={skillsCeilingEnabled ? 'enabled' : 'disabled'} className="size-3 shrink-0" />
            {locale === 'zh-CN' ? '自定义技能配额' : 'Custom Skills'}:{' '}
            <span className="ml-1 font-mono tabular-nums">
              {skillDefs.length} / {defs?.ceilings?.max_tenant_custom_skills ?? 0}
            </span>
          </Badge>
          <Badge variant={extsCeilingEnabled ? 'secondary' : 'outline'}>
            <StatusBadgeIcon status={extsCeilingEnabled ? 'enabled' : 'disabled'} className="size-3 shrink-0" />
            {locale === 'zh-CN' ? '自定义扩展配额' : 'Custom Extensions'}:{' '}
            <span className="ml-1 font-mono tabular-nums">
              {extDefs.length} / {defs?.ceilings?.max_tenant_custom_extensions ?? 0}
            </span>
          </Badge>
        </div>
        <Button
          type="button"
          size="xs"
          variant="outline"
          disabled={loading}
          onClick={() => void loadDefinitions()}
          className="h-7 gap-1.5 text-xs"
        >
          <RefreshCw className={cn('size-3.5 shrink-0', loading && 'animate-spin')} />
          <span>{t('common.refresh')}</span>
        </Button>
      </div>

      {/* Tenant Declarative Skills */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2.5">
              <SkillVisualIcon category="general" badged size="sm" />
              <div className="min-w-0">
                <CardTitle className="text-sm">{t('capabilities.skills.tenantHeading')}</CardTitle>
                <CardDescription className="text-xs">{t('capabilities.skills.tenantDesc')}</CardDescription>
              </div>
            </div>
            {canManage && skillsCeilingEnabled && (
              <Button
                type="button"
                size="xs"
                className="h-7 gap-1.5 text-xs"
                onClick={() => setEditorState({ open: true, kind: 'skill', resourceId: null })}
              >
                <Plus className="size-3.5 shrink-0" />
                {t('capabilities.editor.newSkillBtn')}
              </Button>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {skillDefs.length === 0 ? (
            <div className="rounded-lg border border-dashed p-4 text-xs text-muted-foreground">
              {skillsCeilingEnabled ? t('capabilities.skills.tenantEmpty') : t('capabilities.skills.tenantCeilingOff')}
            </div>
          ) : (
            <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
              {skillDefs.map((entry) => {
                const spec = (entry.active_revision?.spec ?? entry.latest_revision?.spec) as unknown as
                  | TenantSkillSpec
                  | undefined;
                const def = entry.definition;
                return (
                  <button
                    key={def.resource_id}
                    type="button"
                    onClick={() =>
                      setEditorState({ open: true, kind: 'skill', resourceId: def.resource_id })
                    }
                    className="flex min-w-0 cursor-pointer flex-col gap-2 overflow-hidden rounded-xl border bg-card p-3.5 text-left transition-colors hover:border-primary/40 hover:bg-accent/20"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex min-w-0 flex-1 items-start gap-2.5">
                        <SkillVisualIcon
                          skillId={def.resource_id}
                          category={spec?.category}
                          badged
                          size="sm"
                        />
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-sm font-semibold">
                            {spec ? pickLocalized(spec.display_name, locale) : def.resource_id}
                          </div>
                          <div className="truncate font-mono text-[11px] text-muted-foreground">
                            {spec?.slash_command || def.resource_id} · {def.active_revision_id ?? def.latest_revision_id}
                          </div>
                        </div>
                      </div>
                      <Badge
                        variant={
                          def.state === 'active'
                            ? 'success'
                            : def.state === 'draft'
                              ? 'warning'
                              : 'outline'
                        }
                        className="shrink-0 text-[10px]"
                      >
                        <StatusBadgeIcon status={def.state} className="size-3 shrink-0" />
                        {t(`capabilities.editor.state.${def.state}` as Parameters<typeof t>[0])}
                      </Badge>
                    </div>
                    {spec && (
                      <p className="line-clamp-2 text-xs text-muted-foreground">
                        {pickLocalized(spec.description, locale)}
                      </p>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Tenant Declarative Extensions */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2.5">
              <SectionIconBadge
                tone="violet"
                size="sm"
                icon={<Puzzle className="size-3.5 shrink-0" aria-hidden="true" />}
              />
              <div className="min-w-0">
                <CardTitle className="text-sm">{t('capabilities.extensions.tenantHeading')}</CardTitle>
                <CardDescription className="text-xs">{t('capabilities.extensions.tenantDesc')}</CardDescription>
              </div>
            </div>
            {canManage && extsCeilingEnabled && (
              <Button
                type="button"
                size="xs"
                className="h-7 gap-1.5 text-xs"
                onClick={() => setEditorState({ open: true, kind: 'extension', resourceId: null })}
              >
                <Plus className="size-3.5 shrink-0" />
                {t('capabilities.editor.newExtBtn')}
              </Button>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {extDefs.length === 0 ? (
            <div className="rounded-lg border border-dashed p-4 text-xs text-muted-foreground">
              {extsCeilingEnabled
                ? t('capabilities.extensions.tenantEmpty')
                : t('capabilities.extensions.tenantCeilingOff')}
            </div>
          ) : (
            <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
              {extDefs.map((entry) => {
                const spec = (entry.active_revision?.spec ?? entry.latest_revision?.spec) as unknown as
                  | DeclarativeExtensionSpec
                  | undefined;
                const def = entry.definition;
                return (
                  <button
                    key={def.resource_id}
                    type="button"
                    onClick={() =>
                      setEditorState({ open: true, kind: 'extension', resourceId: def.resource_id })
                    }
                    className="flex min-w-0 cursor-pointer flex-col gap-2 overflow-hidden rounded-xl border bg-card p-3.5 text-left transition-colors hover:border-primary/40 hover:bg-accent/20"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex min-w-0 flex-1 items-start gap-2.5">
                        <ExtensionVisualIcon
                          extensionId={def.resource_id}
                          category={spec?.match_skill_categories?.[0]}
                          badged
                          size="sm"
                        />
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-sm font-semibold">
                            {spec ? pickLocalized(spec.display_name, locale) : def.resource_id}
                          </div>
                          <div className="truncate font-mono text-[11px] text-muted-foreground">
                            {def.resource_id} · {spec?.surface ?? 'declarative'} ·{' '}
                            {def.active_revision_id ?? def.latest_revision_id}
                          </div>
                        </div>
                      </div>
                      <Badge
                        variant={
                          def.state === 'active'
                            ? 'success'
                            : def.state === 'draft'
                              ? 'warning'
                              : 'outline'
                        }
                        className="shrink-0 text-[10px]"
                      >
                        <StatusBadgeIcon status={def.state} className="size-3 shrink-0" />
                        {t(`capabilities.editor.state.${def.state}` as Parameters<typeof t>[0])}
                      </Badge>
                    </div>
                    {spec && (
                      <p className="line-clamp-2 text-xs text-muted-foreground">
                        {pickLocalized(spec.description, locale)}
                      </p>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>

      <TenantCapabilityEditorDialog
        open={editorState.open}
        tenantId={tenantId}
        kind={editorState.kind}
        resourceId={editorState.resourceId}
        csrf={csrf}
        canManage={canManage}
        onClose={() => setEditorState((prev) => ({ ...prev, open: false }))}
        onChanged={loadDefinitions}
      />
    </div>
  );
}
