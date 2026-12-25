'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  Archive,
  CheckCircle2,
  History,
  PauseCircle,
  Rocket,
  RotateCcw,
  Save,
  Sparkles,
  Puzzle,
  Wand2,
  X,
} from 'lucide-react';
import type { SkillCategory } from '@/plugins/registry';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import {
  SKILL_DRAFT_PRESETS,
  generateSkillDraftFromScenario,
  type GeneratedSkillDraft,
  type SkillPresetKey,
} from '@/lib/capabilities/skillDraftGenerator';
import {
  type CapabilityDefinitionDoc,
  type CapabilityRevisionDoc,
  type DeclarativeBlock,
  type DeclarativeExtensionSpec,
  type TenantCapabilityKind,
  type TenantSkillSpec,
} from '@/lib/capabilities/runtimeCatalog';
import { DeclarativeExtensionRenderer } from '@/components/workspace/DeclarativeExtensionRenderer';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';

interface DefinitionDetailResponse {
  tenant_id: string;
  definition: CapabilityDefinitionDoc;
  revisions: CapabilityRevisionDoc[];
}

export interface TenantCapabilityEditorDialogProps {
  open: boolean;
  tenantId: string;
  kind: TenantCapabilityKind;
  /** Omit or null to create a brand-new tenant capability. */
  resourceId: string | null;
  csrf: string;
  canManage: boolean;
  onClose: () => void;
  onChanged: () => Promise<void> | void;
}

const SKILL_CATEGORIES: SkillCategory[] = ['document', 'research', 'engineering', 'data', 'governance', 'custom'];
const ACCENT_OPTIONS: Array<DeclarativeExtensionSpec['view_spec']['accent']> = [
  'neutral',
  'indigo',
  'emerald',
  'amber',
  'rose',
];

function stateBadgeStyle(state: string): string {
  switch (state) {
    case 'active':
      return 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300';
    case 'draft':
      return 'border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300';
    case 'disabled':
      return 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300';
    default:
      return 'border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300';
  }
}

export function TenantCapabilityEditorDialog({
  open,
  tenantId,
  kind,
  resourceId,
  csrf,
  canManage,
  onClose,
  onChanged,
}: TenantCapabilityEditorDialogProps) {
  const { t, locale } = useI18n();
  const isCreate = !resourceId;
  const expectedScopeKey = `${tenantId}:${kind}:${resourceId ?? '__new__'}`;
  const [dialogTab, setDialogTab] = useState<'editor' | 'revisions'>('editor');
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [confirmArchive, setConfirmArchive] = useState(false);
  const [loadedScopeKey, setLoadedScopeKey] = useState<string | null>(null);
  const loadSeqRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const [definition, setDefinition] = useState<CapabilityDefinitionDoc | null>(null);
  const [revisions, setRevisions] = useState<CapabilityRevisionDoc[]>([]);

  // Common form state
  const [ridInput, setRidInput] = useState('');
  const [nameZh, setNameZh] = useState('');
  const [nameEn, setNameEn] = useState('');
  const [descZh, setDescZh] = useState('');
  const [descEn, setDescEn] = useState('');
  const [changeNote, setChangeNote] = useState('');

  // Skill-specific state
  const [slashCommand, setSlashCommand] = useState('/custom-skill');
  const [category, setCategory] = useState<SkillCategory>('custom');
  const [methodology, setMethodology] = useState('');
  const [outputHint, setOutputHint] = useState('');
  const [starterPromptZh, setStarterPromptZh] = useState('');
  const [starterPromptEn, setStarterPromptEn] = useState('');
  const [requiredToolsRaw, setRequiredToolsRaw] = useState('');
  const [keywordsRaw, setKeywordsRaw] = useState('');
  const [quickGenInput, setQuickGenInput] = useState('');

  const applyGeneratedDraft = useCallback((draft: GeneratedSkillDraft) => {
    setRidInput(draft.resourceId);
    setSlashCommand(draft.slashCommand);
    setCategory(draft.category);
    setNameZh(draft.nameZh);
    setNameEn(draft.nameEn);
    setDescZh(draft.descZh);
    setDescEn(draft.descEn);
    setMethodology(draft.methodology);
    setOutputHint(draft.outputHint);
    setStarterPromptZh(draft.starterZh);
    setStarterPromptEn(draft.starterEn);
    setKeywordsRaw(draft.keywords);
  }, []);

  // Extension-specific state
  const [surface, setSurface] = useState<'inspector_panel' | 'tool_result_card'>('inspector_panel');
  const [placement, setPlacement] = useState<'primary' | 'overflow'>('primary');
  const [targetToolsRaw, setTargetToolsRaw] = useState('');
  const [accent, setAccent] = useState<DeclarativeExtensionSpec['view_spec']['accent']>('indigo');
  const [bannerTone, setBannerTone] = useState<'info' | 'success' | 'warning'>('info');
  const [bannerText, setBannerText] = useState('');
  const [noteBody, setNoteBody] = useState('');
  const [checklistLines, setChecklistLines] = useState('');
  const [metricLines, setMetricLines] = useState('');

  const hydrateFromSkillSpec = useCallback((spec: TenantSkillSpec) => {
    setNameZh(spec.display_name?.['zh-CN'] ?? '');
    setNameEn(spec.display_name?.en ?? '');
    setDescZh(spec.description?.['zh-CN'] ?? '');
    setDescEn(spec.description?.en ?? '');
    setSlashCommand(spec.slash_command ?? '/custom-skill');
    setCategory(spec.category ?? 'custom');
    setMethodology(spec.methodology ?? '');
    setOutputHint(spec.output_hint ?? '');
    setStarterPromptZh(spec.starter_prompts?.[0]?.['zh-CN'] ?? '');
    setStarterPromptEn(spec.starter_prompts?.[0]?.en ?? '');
    setRequiredToolsRaw((spec.required_tools ?? []).join(', '));
    setKeywordsRaw((spec.intent_keywords ?? []).join(', '));
  }, []);

  const hydrateFromExtSpec = useCallback((spec: DeclarativeExtensionSpec) => {
    setNameZh(spec.display_name?.['zh-CN'] ?? '');
    setNameEn(spec.display_name?.en ?? '');
    setDescZh(spec.description?.['zh-CN'] ?? '');
    setDescEn(spec.description?.en ?? '');
    setSurface(spec.surface ?? 'inspector_panel');
    setPlacement(spec.placement ?? 'overflow');
    setTargetToolsRaw((spec.target_tool_names ?? []).join(', '));
    setAccent(spec.view_spec?.accent ?? 'indigo');
    let bTone: 'info' | 'success' | 'warning' = 'info';
    let bText = '';
    let nBody = '';
    const cItems: string[] = [];
    const mItems: string[] = [];
    for (const blk of spec.view_spec?.blocks ?? []) {
      if (blk.type === 'status_banner') {
        bTone = blk.tone;
        bText = blk.text['zh-CN'] || blk.text.en || '';
      } else if (blk.type === 'markdown_note') {
        nBody = blk.body['zh-CN'] || blk.body.en || '';
      } else if (blk.type === 'checklist') {
        for (const item of blk.items) {
          cItems.push(item['zh-CN'] || item.en || '');
        }
      } else if (blk.type === 'metric_grid') {
        for (const item of blk.items) {
          const lbl = item.label['zh-CN'] || item.label.en || item.field_path;
          mItems.push(`${lbl}=${item.field_path}`);
        }
      }
    }
    setBannerTone(bTone);
    setBannerText(bText);
    setNoteBody(nBody);
    setChecklistLines(cItems.join('\n'));
    setMetricLines(mItems.join('\n'));
  }, []);

  const resetForCreate = useCallback(() => {
    safeAbort(abortRef.current);
    loadSeqRef.current += 1;
    setDefinition(null);
    setRevisions([]);
    setLoadedScopeKey(expectedScopeKey);
    setDialogTab('editor');
    setConfirmArchive(false);
    setError(null);
    setNotice(null);
    setChangeNote('');
    if (kind === 'skill') {
      setRidInput('');
      setNameZh('');
      setNameEn('');
      setDescZh('');
      setDescEn('');
      setSlashCommand('/');
      setCategory('custom');
      setMethodology('');
      setOutputHint('');
      setStarterPromptZh('');
      setStarterPromptEn('');
      setRequiredToolsRaw('');
      setKeywordsRaw('');
    } else {
      setRidInput('');
      setNameZh('');
      setNameEn('');
      setDescZh('');
      setDescEn('');
      setSurface('inspector_panel');
      setPlacement('primary');
      setTargetToolsRaw('');
      setAccent('indigo');
      setBannerTone('info');
      setBannerText('');
      setNoteBody('');
      setChecklistLines('');
      setMetricLines('');
    }
  }, [kind, expectedScopeKey]);

  const loadExisting = useCallback(async (rid: string, scopeKeyForReq: string) => {
    // P1-5: Abort prior fetch, increment monotonic sequence, and synchronously clear stale
    // definition/revisions so a slow response from another resource or tenant can never overwrite
    // the active editor or trigger mutations on the wrong resource/generation!
    safeAbort(abortRef.current);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const seq = ++loadSeqRef.current;
    setLoadedScopeKey(null);
    setDefinition(null);
    setRevisions([]);
    setLoading(true);
    setError(null);
    setConfirmArchive(false);
    let res;
    try {
      res = await apiJson<DefinitionDetailResponse>(
        `/api/tenant/capabilities/definitions/${encodeURIComponent(kind)}/${encodeURIComponent(rid)}`,
        { signal: ctrl.signal },
      );
    } catch (err) {
      if (ctrl.signal.aborted || seq !== loadSeqRef.current) return;
      setLoading(false);
      setLoadedScopeKey(null);
      setError(err instanceof Error ? err.message : t('capabilities.editor.loadError'));
      return;
    }
    if (ctrl.signal.aborted || seq !== loadSeqRef.current) return;
    setLoading(false);
    if (!res.ok) {
      setLoadedScopeKey(null);
      setError(res.error || t('capabilities.editor.loadError'));
      return;
    }
    if (
      res.data.definition.resource_id !== rid ||
      res.data.definition.kind !== kind ||
      (tenantId && res.data.tenant_id !== tenantId)
    ) {
      setLoadedScopeKey(null);
      setError(t('capabilities.editor.loadError'));
      return;
    }
    setDefinition(res.data.definition);
    setRevisions(res.data.revisions ?? []);
    setLoadedScopeKey(scopeKeyForReq);
    setRidInput(res.data.definition.resource_id);
    const latest = res.data.revisions?.[0];
    if (latest) {
      if (kind === 'skill') {
        hydrateFromSkillSpec(latest.spec as unknown as TenantSkillSpec);
      } else {
        hydrateFromExtSpec(latest.spec as unknown as DeclarativeExtensionSpec);
      }
    }
  }, [kind, tenantId, hydrateFromSkillSpec, hydrateFromExtSpec, t]);

  useEffect(() => {
    if (!open) {
      safeAbort(abortRef.current);
      setLoadedScopeKey(null);
      setDefinition(null);
      setRevisions([]);
      return;
    }
    if (resourceId) {
      setDialogTab('editor');
      setNotice(null);
      void loadExisting(resourceId, expectedScopeKey);
    } else {
      resetForCreate();
    }
    return () => {
      safeAbort(abortRef.current);
    };
  }, [open, tenantId, kind, resourceId, expectedScopeKey, loadExisting, resetForCreate]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  const previewExtSpec = useMemo<DeclarativeExtensionSpec | null>(() => {
    if (kind !== 'extension') return null;
    const blocks: DeclarativeBlock[] = [];
    if (bannerText.trim()) {
      blocks.push({
        type: 'status_banner',
        tone: bannerTone,
        text: { en: bannerText.trim(), 'zh-CN': bannerText.trim() },
      });
    }
    const cLines = checklistLines
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean);
    if (cLines.length > 0) {
      blocks.push({
        type: 'checklist',
        title: { en: 'Checklist', 'zh-CN': '核查清单' },
        items: cLines.map((line) => ({ en: line, 'zh-CN': line })),
      });
    }
    const mEntries = metricLines
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
      .map((line) => {
        const [lbl, path] = line.split('=').map((x) => x.trim());
        return path ? { label: { en: lbl || path, 'zh-CN': lbl || path }, field_path: path, format: 'text' as const } : null;
      })
      .filter((x): x is { label: { en: string; 'zh-CN': string }; field_path: string; format: 'text' } => x !== null);
    if (mEntries.length > 0) {
      blocks.push({ type: 'metric_grid', items: mEntries });
    }
    if (noteBody.trim()) {
      blocks.push({
        type: 'markdown_note',
        title: { en: 'Guidance', 'zh-CN': '说明' },
        body: { en: noteBody.trim(), 'zh-CN': noteBody.trim() },
      });
    }
    if (blocks.length === 0) {
      blocks.push({
        type: 'status_banner',
        tone: 'info',
        text: { en: 'Add a banner, checklist, metric, or note block.', 'zh-CN': '请至少填写一项横幅、清单、指标或说明内容。' },
      });
    }
    const titleFallback = nameZh.trim() || nameEn.trim() || ridInput.trim() || 'Preview';
    return {
      extension_mode: 'declarative',
      display_name: { en: nameEn.trim() || titleFallback, 'zh-CN': nameZh.trim() || titleFallback },
      description: { en: descEn.trim() || descZh.trim(), 'zh-CN': descZh.trim() || descEn.trim() },
      surface,
      placement: surface === 'inspector_panel' ? placement : 'overflow',
      target_tool_names: targetToolsRaw
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      match_skill_categories: [],
      view_spec: {
        title: { en: nameEn.trim() || titleFallback, 'zh-CN': nameZh.trim() || titleFallback },
        subtitle: { en: descEn.trim() || descZh.trim(), 'zh-CN': descZh.trim() || descEn.trim() },
        accent,
        blocks,
      },
    };
  }, [kind, bannerText, bannerTone, checklistLines, metricLines, noteBody, nameZh, nameEn, descZh, descEn, ridInput, surface, placement, targetToolsRaw, accent]);

  const buildPayloadSpec = (): Record<string, unknown> => {
    // P2-7: Preserve untouched fields from the latest revision when editing an existing capability
    if (kind === 'skill') {
      const prevSkill = revisions[0]?.spec as unknown as TenantSkillSpec | undefined;
      const displayFallback = nameZh.trim() || nameEn.trim();
      const firstStarter =
        starterPromptZh.trim() || starterPromptEn.trim()
          ? [{ en: starterPromptEn.trim() || starterPromptZh.trim(), 'zh-CN': starterPromptZh.trim() || starterPromptEn.trim() }]
          : [];
      const extraStarters = prevSkill?.starter_prompts?.slice(1) ?? [];
      return {
        display_name: { en: nameEn.trim() || displayFallback, 'zh-CN': nameZh.trim() || displayFallback },
        description: { en: descEn.trim() || descZh.trim(), 'zh-CN': descZh.trim() || descEn.trim() },
        category,
        slash_command: slashCommand.trim().toLowerCase(),
        methodology: methodology.trim(),
        output_hint: outputHint.trim(),
        intent_keywords: keywordsRaw
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        starter_prompts: [...firstStarter, ...extraStarters],
        intake_questions: prevSkill?.intake_questions ?? [],
        follow_up_suggestions: prevSkill?.follow_up_suggestions ?? [],
        required_tools: requiredToolsRaw
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        recommended_tools: prevSkill?.recommended_tools ?? [],
        ...(prevSkill?.routing_hint ? { routing_hint: prevSkill.routing_hint } : {}),
      };
    }
    const prevExt = revisions[0]?.spec as unknown as DeclarativeExtensionSpec | undefined;
    const baseExt = previewExtSpec;
    if (!baseExt) return {};
    // Preserve untouched key_value blocks and match_skill_categories from previous revision
    const preservedKvBlocks = (prevExt?.view_spec?.blocks ?? []).filter((b) => b.type === 'key_value');
    return {
      ...baseExt,
      match_skill_categories: prevExt?.match_skill_categories ?? [],
      view_spec: {
        ...baseExt.view_spec,
        blocks: [...baseExt.view_spec.blocks, ...preservedKvBlocks],
      },
    } as unknown as Record<string, unknown>;
  };

  const scopeReadyForMutation = isCreate
    ? loadedScopeKey === expectedScopeKey
    : loadedScopeKey === expectedScopeKey &&
      definition !== null &&
      definition.resource_id === resourceId &&
      definition.kind === kind;

  const handleSaveDraft = async (andPublish: boolean) => {
    if (!scopeReadyForMutation) return;
    const rid = (definition?.resource_id ?? ridInput).trim().toLowerCase();
    if (!rid) {
      setError(t('capabilities.editor.resourceIdRequired'));
      return;
    }
    const opSeq = loadSeqRef.current;
    const targetScopeKey = `${tenantId}:${kind}:${rid}`;
    setBusy(true);
    setError(null);
    setNotice(null);
    const expGen = definition?.generation ?? 0;
    const draftRes = await apiJson<{ definition: CapabilityDefinitionDoc; revision: CapabilityRevisionDoc }>(
      `/api/tenant/capabilities/definitions/${encodeURIComponent(kind)}/${encodeURIComponent(rid)}/draft`,
      {
        method: 'POST',
        csrfToken: csrf,
        body: {
          expected_generation: expGen,
          spec: buildPayloadSpec(),
          change_note: changeNote.trim() || (expGen === 0 ? 'initial draft' : 'update draft'),
        },
      },
    );
    if (opSeq !== loadSeqRef.current) {
      setBusy(false);
      return;
    }
    if (!draftRes.ok) {
      setBusy(false);
      setError(`${draftRes.status}: ${draftRes.error ?? t('capabilities.editor.saveFailed')}`);
      return;
    }
    if (andPublish) {
      const pubRes = await apiJson<{ definition: CapabilityDefinitionDoc; revision: CapabilityRevisionDoc }>(
        `/api/tenant/capabilities/definitions/${encodeURIComponent(kind)}/${encodeURIComponent(rid)}/publish`,
        {
          method: 'POST',
          csrfToken: csrf,
          body: {
            expected_generation: draftRes.data.definition.generation,
            revision_id: draftRes.data.revision.revision_id,
            reason: changeNote.trim() || 'publish hot update',
          },
        },
      );
      if (opSeq !== loadSeqRef.current) {
        setBusy(false);
        return;
      }
      setBusy(false);
      if (!pubRes.ok) {
        setError(`${pubRes.status}: ${pubRes.error ?? t('capabilities.editor.publishFailed')}`);
        await loadExisting(rid, targetScopeKey);
        await onChanged();
        return;
      }
      const msg = t('capabilities.editor.publishedNotice', { rev: pubRes.data.revision.revision_id });
      setNotice(msg);
      toast.success(msg);
      setChangeNote('');
      await loadExisting(rid, targetScopeKey);
      await onChanged();
      return;
    }
    setBusy(false);
    const draftMsg = t('capabilities.editor.draftSavedNotice', { rev: draftRes.data.revision.revision_id });
    setNotice(draftMsg);
    toast.success(draftMsg);
    setChangeNote('');
    await loadExisting(rid, targetScopeKey);
    await onChanged();
  };

  const handlePublishRevision = async (revId: string) => {
    if (!definition || !scopeReadyForMutation) return;
    const opSeq = loadSeqRef.current;
    const rid = definition.resource_id;
    setBusy(true);
    setError(null);
    setNotice(null);
    const res = await apiJson<{ definition: CapabilityDefinitionDoc; revision: CapabilityRevisionDoc }>(
      `/api/tenant/capabilities/definitions/${encodeURIComponent(kind)}/${encodeURIComponent(rid)}/publish`,
      {
        method: 'POST',
        csrfToken: csrf,
        body: {
          expected_generation: definition.generation,
          revision_id: revId,
          reason: `publish ${revId}`,
        },
      },
    );
    if (opSeq !== loadSeqRef.current) {
      setBusy(false);
      return;
    }
    setBusy(false);
    if (!res.ok) {
      setError(`${res.status}: ${res.error ?? t('capabilities.editor.publishFailed')}`);
      return;
    }
    const msg = t('capabilities.editor.publishedNotice', { rev: revId });
    setNotice(msg);
    toast.success(msg);
    await loadExisting(rid, expectedScopeKey);
    await onChanged();
  };

  const handleDisable = async () => {
    if (!definition || !scopeReadyForMutation) return;
    const opSeq = loadSeqRef.current;
    const rid = definition.resource_id;
    setBusy(true);
    setError(null);
    setNotice(null);
    const res = await apiJson<{ definition: CapabilityDefinitionDoc }>(
      `/api/tenant/capabilities/definitions/${encodeURIComponent(kind)}/${encodeURIComponent(rid)}/disable`,
      {
        method: 'POST',
        csrfToken: csrf,
        body: { expected_generation: definition.generation, reason: 'disabled via capability hub' },
      },
    );
    if (opSeq !== loadSeqRef.current) {
      setBusy(false);
      return;
    }
    setBusy(false);
    if (!res.ok) {
      setError(`${res.status}: ${res.error ?? t('capabilities.editor.actionFailed')}`);
      return;
    }
    const msg = t('capabilities.editor.disabledNotice');
    setNotice(msg);
    toast.success(msg);
    await loadExisting(rid, expectedScopeKey);
    await onChanged();
  };

  const handleArchive = async () => {
    if (!definition || !scopeReadyForMutation) return;
    const opSeq = loadSeqRef.current;
    const rid = definition.resource_id;
    setBusy(true);
    setError(null);
    setNotice(null);
    const res = await apiJson<{ definition: CapabilityDefinitionDoc }>(
      `/api/tenant/capabilities/definitions/${encodeURIComponent(kind)}/${encodeURIComponent(rid)}/archive`,
      {
        method: 'POST',
        csrfToken: csrf,
        body: { expected_generation: definition.generation, reason: 'archived via capability hub' },
      },
    );
    if (opSeq !== loadSeqRef.current) {
      setBusy(false);
      return;
    }
    setBusy(false);
    if (!res.ok) {
      setError(`${res.status}: ${res.error ?? t('capabilities.editor.actionFailed')}`);
      return;
    }
    toast.success(locale === 'zh-CN' ? '已归档该能力定义' : 'Capability definition archived');
    await onChanged();
    onClose();
  };

  if (!open) return null;

  const hasUnpublishedDraft =
    definition !== null &&
    definition.state !== 'archived' &&
    (definition.state !== 'active' || definition.active_revision_id !== definition.latest_revision_id);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-4 backdrop-blur-xs"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className={
          kind === 'extension'
            ? 'flex max-h-[90vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-border bg-background shadow-2xl'
            : 'flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-border bg-background shadow-2xl'
        }
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-border px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              {kind === 'skill' ? (
                <Sparkles className="size-4 text-primary" />
              ) : (
                <Puzzle className="size-4 text-primary" />
              )}
              <h2 className="truncate text-base font-semibold text-foreground">
                {isCreate
                  ? kind === 'skill'
                    ? t('capabilities.editor.createSkillTitle')
                    : t('capabilities.editor.createExtTitle')
                  : definition?.resource_id ?? resourceId}
              </h2>
              {definition && (
                <>
                  <Badge variant="outline" className={`text-[10px] ${stateBadgeStyle(definition.state)}`}>
                    {t(`capabilities.editor.state.${definition.state}` as Parameters<typeof t>[0])}
                  </Badge>
                  <Badge variant="outline" className="font-mono text-[10px]">
                    gen {definition.generation}
                  </Badge>
                  {definition.active_revision_id && (
                    <Badge variant="outline" className="font-mono text-[10px]">
                      live: {definition.active_revision_id}
                    </Badge>
                  )}
                </>
              )}
            </div>
            <p className="mt-1 text-xs text-muted-foreground">
              {kind === 'skill'
                ? t('capabilities.editor.skillSubtitle')
                : t('capabilities.editor.extSubtitle')}
            </p>
          </div>
          <Button type="button" variant="ghost" size="icon-sm" onClick={onClose} aria-label="Close">
            <X className="size-4" />
          </Button>
        </div>

        {/* Sub-nav & Live Lifecycle Bar */}
        {definition && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-muted/20 px-5 py-2.5">
            <div className="flex items-center gap-1.5">
              <Button
                type="button"
                size="sm"
                variant={dialogTab === 'editor' ? 'secondary' : 'ghost'}
                className="h-7 text-xs"
                onClick={() => setDialogTab('editor')}
              >
                {t('capabilities.editor.tabEditor')}
              </Button>
              <Button
                type="button"
                size="sm"
                variant={dialogTab === 'revisions' ? 'secondary' : 'ghost'}
                className="h-7 gap-1.5 text-xs"
                onClick={() => setDialogTab('revisions')}
              >
                <History className="size-3.5" />
                {t('capabilities.editor.tabRevisions', { count: String(revisions.length) })}
              </Button>
            </div>
            {canManage && definition.state !== 'archived' && (
              <div className="flex flex-wrap items-center gap-1.5">
                {hasUnpublishedDraft && (
                  <Button
                    type="button"
                    size="sm"
                    className="h-7 gap-1 text-xs"
                    disabled={busy || loading || !scopeReadyForMutation}
                    onClick={() => void handlePublishRevision(definition.latest_revision_id)}
                  >
                    <Rocket className="size-3.5" />
                    {t('capabilities.editor.publishLatest', { rev: definition.latest_revision_id })}
                  </Button>
                )}
                {definition.state === 'active' && (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    className="h-7 gap-1 text-xs"
                    disabled={busy || loading || !scopeReadyForMutation}
                    onClick={() => void handleDisable()}
                  >
                    <PauseCircle className="size-3.5" />
                    {t('capabilities.editor.disableBtn')}
                  </Button>
                )}
                {!confirmArchive ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    className="h-7 gap-1 text-xs text-destructive hover:text-destructive"
                    disabled={busy || loading || !scopeReadyForMutation}
                    onClick={() => setConfirmArchive(true)}
                  >
                    <Archive className="size-3.5" />
                    {t('capabilities.editor.archiveBtn')}
                  </Button>
                ) : (
                  <div className="flex items-center gap-1 rounded-md border border-destructive/40 bg-destructive/10 px-2 py-0.5">
                    <span className="text-[11px] text-destructive">{t('capabilities.editor.archiveConfirm')}</span>
                    <Button
                      type="button"
                      size="sm"
                      variant="destructive"
                      className="h-6 px-2 text-[11px]"
                      disabled={busy || loading || !scopeReadyForMutation}
                      onClick={() => void handleArchive()}
                    >
                      {t('capabilities.editor.confirmYes')}
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      className="h-6 px-1.5 text-[11px]"
                      onClick={() => setConfirmArchive(false)}
                    >
                      {t('common.cancel')}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Body */}
        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-4">
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="size-4" />
              <AlertDescription className="text-xs">{error}</AlertDescription>
            </Alert>
          )}
          {notice && (
            <Alert className="border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300">
              <CheckCircle2 className="size-4" />
              <AlertDescription className="text-xs">{notice}</AlertDescription>
            </Alert>
          )}

          {loading ? (
            <div className="py-12 text-center text-xs text-muted-foreground">{t('common.loading')}</div>
          ) : dialogTab === 'revisions' && definition ? (
            <div className="space-y-2.5">
              {revisions.map((rev) => {
                const isLive = definition.state === 'active' && definition.active_revision_id === rev.revision_id;
                return (
                  <div
                    key={rev.revision_id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-card/60 p-3.5"
                  >
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-foreground">{rev.revision_id}</span>
                        {isLive && (
                          <Badge variant="outline" className="border-emerald-500/30 bg-emerald-500/10 text-[10px] text-emerald-700 dark:text-emerald-300">
                            {t('capabilities.editor.activeBadge')}
                          </Badge>
                        )}
                        <span className="font-mono text-[10px] text-muted-foreground">
                          sha256:{rev.digest.slice(0, 12)}…
                        </span>
                      </div>
                      <div className="text-xs text-muted-foreground">
                        {rev.change_note || '—'} · {rev.created_by}
                      </div>
                    </div>
                    {canManage && definition.state !== 'archived' && !isLive && (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        className="h-7 gap-1 text-xs"
                        disabled={busy || loading || !scopeReadyForMutation}
                        onClick={() => void handlePublishRevision(rev.revision_id)}
                      >
                        <RotateCcw className="size-3.5" />
                        {t('capabilities.editor.publishOrRollback')}
                      </Button>
                    )}
                  </div>
                );
              })}
            </div>
          ) : (
            <div className={kind === 'extension' ? 'grid gap-5 lg:grid-cols-[1.15fr_0.85fr]' : 'space-y-4'}>
              <div className="space-y-4">
              {isCreate && kind === 'skill' && canManage && (
                <div className="space-y-2.5 rounded-xl border border-primary/25 bg-primary/[0.04] p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
                    <Wand2 className="size-3.5 text-primary" />
                    <span>{t('capabilities.editor.quickGenHeading')}</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Input
                      value={quickGenInput}
                      onChange={(e) => setQuickGenInput(e.target.value)}
                      placeholder={t('capabilities.editor.quickGenPlaceholder')}
                      className="h-8 min-w-[200px] flex-1 bg-background text-xs"
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && quickGenInput.trim()) {
                          e.preventDefault();
                          applyGeneratedDraft(generateSkillDraftFromScenario(quickGenInput));
                        }
                      }}
                    />
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      className="h-8 gap-1 text-xs"
                      disabled={!quickGenInput.trim()}
                      onClick={() => applyGeneratedDraft(generateSkillDraftFromScenario(quickGenInput))}
                    >
                      <Wand2 className="size-3.5" />
                      {t('capabilities.editor.quickGenBtn')}
                    </Button>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground">
                    <span>{t('capabilities.editor.quickGenPresets')}</span>
                    {(['contract', 'weekly', 'arch', 'competitor'] as SkillPresetKey[]).map((key) => (
                      <button
                        key={key}
                        type="button"
                        onClick={() => applyGeneratedDraft(SKILL_DRAFT_PRESETS[key])}
                        className="cursor-pointer rounded-md border border-border/70 bg-background px-2 py-0.5 text-[11px] text-foreground transition-colors hover:border-primary/40 hover:bg-accent"
                      >
                        {t(`capabilities.editor.preset.${key}` as Parameters<typeof t>[0])}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label className="text-xs">{t('capabilities.editor.resourceId')}</Label>
                  <Input
                    value={ridInput}
                    onChange={(e) => setRidInput(e.target.value)}
                    disabled={!isCreate || !canManage}
                    placeholder={kind === 'skill' ? 'contract-review' : 'legal-checklist'}
                    className="h-8 font-mono text-xs"
                  />
                </div>
                {kind === 'skill' ? (
                  <div className="space-y-1">
                    <Label className="text-xs">{t('capabilities.editor.slashCommand')}</Label>
                    <Input
                      value={slashCommand}
                      onChange={(e) => setSlashCommand(e.target.value)}
                      disabled={!canManage}
                      placeholder="/contract"
                      className="h-8 font-mono text-xs"
                    />
                  </div>
                ) : (
                  <div className="space-y-1">
                    <Label className="text-xs">{t('capabilities.editor.surface')}</Label>
                    <NativeSelect
                      value={surface}
                      onChange={(e) => setSurface(e.target.value as 'inspector_panel' | 'tool_result_card')}
                      disabled={!canManage}
                      className="h-8 text-xs"
                    >
                      <option value="inspector_panel">{t('capabilities.editor.surfaceInspector')}</option>
                      <option value="tool_result_card">{t('capabilities.editor.surfaceToolCard')}</option>
                    </NativeSelect>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label className="text-xs">{t('capabilities.editor.nameZh')}</Label>
                  <Input
                    value={nameZh}
                    onChange={(e) => setNameZh(e.target.value)}
                    disabled={!canManage}
                    placeholder={kind === 'skill' ? '合同审查' : '法务核查清单'}
                    className="h-8 text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">{t('capabilities.editor.nameEn')}</Label>
                  <Input
                    value={nameEn}
                    onChange={(e) => setNameEn(e.target.value)}
                    disabled={!canManage}
                    placeholder={kind === 'skill' ? 'Contract Review' : 'Legal Checklist'}
                    className="h-8 text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label className="text-xs">{t('capabilities.editor.descZh')}</Label>
                  <Input
                    value={descZh}
                    onChange={(e) => setDescZh(e.target.value)}
                    disabled={!canManage}
                    className="h-8 text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">{t('capabilities.editor.descEn')}</Label>
                  <Input
                    value={descEn}
                    onChange={(e) => setDescEn(e.target.value)}
                    disabled={!canManage}
                    className="h-8 text-xs"
                  />
                </div>
              </div>

              {kind === 'skill' ? (
                <>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.category')}</Label>
                      <NativeSelect
                        value={category}
                        onChange={(e) => setCategory(e.target.value as SkillCategory)}
                        disabled={!canManage}
                        className="h-8 text-xs"
                      >
                        {SKILL_CATEGORIES.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </NativeSelect>
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.requiredTools')}</Label>
                      <Input
                        value={requiredToolsRaw}
                        onChange={(e) => setRequiredToolsRaw(e.target.value)}
                        disabled={!canManage}
                        placeholder="echo_governed_module"
                        className="h-8 font-mono text-xs"
                      />
                    </div>
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">{t('capabilities.editor.methodology')}</Label>
                    <Textarea
                      value={methodology}
                      onChange={(e) => setMethodology(e.target.value)}
                      disabled={!canManage}
                      rows={6}
                      placeholder={t('capabilities.editor.methodologyPlaceholder')}
                      className="text-xs"
                    />
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.outputHint')}</Label>
                      <Input
                        value={outputHint}
                        onChange={(e) => setOutputHint(e.target.value)}
                        disabled={!canManage}
                        className="h-8 text-xs"
                      />
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.keywords')}</Label>
                      <Input
                        value={keywordsRaw}
                        onChange={(e) => setKeywordsRaw(e.target.value)}
                        disabled={!canManage}
                        placeholder="contract, nda, 合同"
                        className="h-8 text-xs"
                      />
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.starterZh')}</Label>
                      <Input
                        value={starterPromptZh}
                        onChange={(e) => setStarterPromptZh(e.target.value)}
                        disabled={!canManage}
                        className="h-8 text-xs"
                      />
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.starterEn')}</Label>
                      <Input
                        value={starterPromptEn}
                        onChange={(e) => setStarterPromptEn(e.target.value)}
                        disabled={!canManage}
                        className="h-8 text-xs"
                      />
                    </div>
                  </div>
                </>
              ) : (
                <>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    {surface === 'inspector_panel' ? (
                      <div className="space-y-1">
                        <Label className="text-xs">{t('capabilities.editor.placement')}</Label>
                        <NativeSelect
                          value={placement}
                          onChange={(e) => setPlacement(e.target.value as 'primary' | 'overflow')}
                          disabled={!canManage}
                          className="h-8 text-xs"
                        >
                          <option value="primary">primary</option>
                          <option value="overflow">overflow</option>
                        </NativeSelect>
                      </div>
                    ) : (
                      <div className="space-y-1 sm:col-span-2">
                        <Label className="text-xs">{t('capabilities.editor.targetTools')}</Label>
                        <Input
                          value={targetToolsRaw}
                          onChange={(e) => setTargetToolsRaw(e.target.value)}
                          disabled={!canManage}
                          placeholder="echo_governed_module"
                          className="h-8 font-mono text-xs"
                        />
                      </div>
                    )}
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.accent')}</Label>
                      <NativeSelect
                        value={accent}
                        onChange={(e) => setAccent(e.target.value as DeclarativeExtensionSpec['view_spec']['accent'])}
                        disabled={!canManage}
                        className="h-8 text-xs"
                      >
                        {ACCENT_OPTIONS.map((a) => (
                          <option key={a} value={a}>
                            {a}
                          </option>
                        ))}
                      </NativeSelect>
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.bannerTone')}</Label>
                      <NativeSelect
                        value={bannerTone}
                        onChange={(e) => setBannerTone(e.target.value as 'info' | 'success' | 'warning')}
                        disabled={!canManage}
                        className="h-8 text-xs"
                      >
                        <option value="info">info</option>
                        <option value="success">success</option>
                        <option value="warning">warning</option>
                      </NativeSelect>
                    </div>
                  </div>

                  <div className="space-y-1">
                    <Label className="text-xs">{t('capabilities.editor.bannerText')}</Label>
                    <Input
                      value={bannerText}
                      onChange={(e) => setBannerText(e.target.value)}
                      disabled={!canManage}
                      className="h-8 text-xs"
                    />
                  </div>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.checklistLines')}</Label>
                      <Textarea
                        value={checklistLines}
                        onChange={(e) => setChecklistLines(e.target.value)}
                        disabled={!canManage}
                        rows={4}
                        placeholder={t('capabilities.editor.checklistPlaceholder')}
                        className="text-xs"
                      />
                    </div>
                    <div className="space-y-1">
                      <Label className="text-xs">{t('capabilities.editor.metricLines')}</Label>
                      <Textarea
                        value={metricLines}
                        onChange={(e) => setMetricLines(e.target.value)}
                        disabled={!canManage}
                        rows={4}
                        placeholder="Status=status&#10;Score=summary.score"
                        className="font-mono text-xs"
                      />
                    </div>
                  </div>

                  <div className="space-y-1">
                    <Label className="text-xs">{t('capabilities.editor.noteBody')}</Label>
                    <Textarea
                      value={noteBody}
                      onChange={(e) => setNoteBody(e.target.value)}
                      disabled={!canManage}
                      rows={3}
                      className="text-xs"
                    />
                  </div>
                </>
              )}

              {canManage && definition?.state !== 'archived' && (
                <div className="space-y-1">
                  <Label className="text-xs">{t('capabilities.editor.changeNote')}</Label>
                  <Input
                    value={changeNote}
                    onChange={(e) => setChangeNote(e.target.value)}
                    placeholder={t('capabilities.editor.changeNotePlaceholder')}
                    className="h-8 text-xs"
                  />
                </div>
              )}
              </div>

              {kind === 'extension' && previewExtSpec && (
                <div className="space-y-2 lg:sticky lg:top-0 lg:self-start">
                  <Label className="text-xs font-medium text-muted-foreground">{t('capabilities.editor.livePreview')}</Label>
                  <DeclarativeExtensionRenderer spec={previewExtSpec} locale={locale} revisionLabel="preview" />
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border px-5 py-3">
          <div className="text-[11px] text-muted-foreground">
            {t('capabilities.editor.provenanceHint')}
          </div>
          <div className="flex items-center gap-2">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>
              {t('common.cancel')}
            </Button>
            {canManage && dialogTab === 'editor' && definition?.state !== 'archived' && (
              <>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  className="gap-1.5"
                  disabled={busy || loading || !scopeReadyForMutation}
                  onClick={() => void handleSaveDraft(false)}
                >
                  <Save className="size-3.5" />
                  {t('capabilities.editor.saveDraftBtn')}
                </Button>
                <Button
                  type="button"
                  size="sm"
                  className="gap-1.5"
                  disabled={busy || loading || !scopeReadyForMutation}
                  onClick={() => void handleSaveDraft(true)}
                >
                  <Rocket className="size-3.5" />
                  {t('capabilities.editor.saveAndPublishBtn')}
                </Button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
