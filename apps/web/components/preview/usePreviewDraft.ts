'use client';

import { useCallback, useMemo, useRef, useState } from 'react';
import { toast } from '@/lib/toast';
import {
  fetchPreviewDescriptor,
  generateIdempotencyKey,
  savePreviewEdit,
} from '@/lib/preview/api';
import { utf8ByteLength } from '@/lib/workspace/filePreview';
import type { PreviewDescriptor, PreviewSource, SaveMode } from '@/lib/preview/contract';
import {
  evaluateSaveCallback,
  shouldResetDraftOnDescriptorChange,
  type PreviewDraftBaseline,
} from '@/lib/preview/draftState';

export interface UsePreviewDraftOptions {
  descriptor: PreviewDescriptor;
  sourceIdentity: string;
  inlineText: string;
  effectiveTenantId: string;
  effectiveSessionId: string;
  csrfToken?: string;
  zh: boolean;
  onDescriptorUpdated?: (next: PreviewDescriptor) => void;
}

export function usePreviewDraft({
  descriptor,
  sourceIdentity,
  inlineText,
  effectiveTenantId,
  effectiveSessionId,
  csrfToken,
  zh,
  onDescriptorUpdated,
}: UsePreviewDraftOptions) {
  const rep = descriptor.representation;
  const actions = descriptor.allowed_actions;
  const editCap = descriptor.edit_capability;
  const fmt = rep.format;

  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(inlineText);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [conflictState, setConflictState] = useState<{ sourceId: string; currentVersion?: string } | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [previewUnavailableNotice, setPreviewUnavailableNotice] = useState<string | null>(null);

  const [saveAsOpen, setSaveAsOpen] = useState(false);
  const [saveAsMode, setSaveAsMode] = useState<SaveMode>(
    editCap.save_modes.includes('save_as_new_revision') ? 'save_as_new_revision' : 'save_as_copy',
  );
  const [saveAsTargetKind, setSaveAsTargetKind] = useState<'sandbox_file' | 'object_storage' | 'cloud_fs'>(
    descriptor.source.kind === 'object_storage'
      ? 'object_storage'
      : descriptor.source.kind === 'cloud_fs'
        ? 'cloud_fs'
        : 'sandbox_file',
  );
  const [saveAsPath, setSaveAsPath] = useState(
    descriptor.source.kind === 'sandbox_file'
      ? `${descriptor.source.path}.copy`
      : descriptor.source.kind === 'object_storage'
        ? `${descriptor.source.object_key}.copy`
        : descriptor.source.kind === 'cloud_fs'
          ? `${descriptor.source.relative_path}.copy`
          : `/mnt/user-data/workspace/${descriptor.filename}`,
  );
  const [saveAsConnId, setSaveAsConnId] = useState(
    descriptor.source.kind === 'object_storage' || descriptor.source.kind === 'cloud_fs'
      ? descriptor.source.connection_id
      : '',
  );

  // Wave 4A P1-16 state ownership invariants:
  // file identity generation, draftRevision, save request seq, and confirmed version baseline
  const pendingIdemRef = useRef<{ content: string; key: string } | null>(null);
  const prevSourceIdentityRef = useRef<string>(sourceIdentity);
  const fileGenRef = useRef(0);
  const draftRevisionRef = useRef(0);
  const lastSyncedDraftRevRef = useRef(0);
  const saveReqSeqRef = useRef(0);
  const savingRef = useRef(false);
  savingRef.current = saving;
  const editingRef = useRef(false);
  editingRef.current = editing;
  const conflictStateRef = useRef<{ sourceId: string; currentVersion?: string } | null>(null);
  conflictStateRef.current = conflictState;
  const confirmedBaselineRef = useRef<PreviewDraftBaseline>({
    sourceIdentity,
    versionToken: editCap.version_token || rep.version_token,
  });
  const activeContextRef = useRef<{ descriptorId: string; sourceIdentity: string }>({
    descriptorId: descriptor.descriptor_id,
    sourceIdentity,
  });
  activeContextRef.current = { descriptorId: descriptor.descriptor_id, sourceIdentity };

  const handleDraftChange = useCallback((nextValue: string) => {
    draftRevisionRef.current += 1;
    setDraft(nextValue);
  }, []);

  /**
   * Synchronize draft state when the incoming descriptor changes.
   * Returns true if the draft was reset (caller should reset viewMode / diff).
   */
  const syncOnDescriptorChange = useCallback((): boolean => {
    const sourceChanged = prevSourceIdentityRef.current !== sourceIdentity;
    prevSourceIdentityRef.current = sourceIdentity;
    const incomingVersion = editCap.version_token || rep.version_token;

    if (sourceChanged) {
      fileGenRef.current += 1;
      saveReqSeqRef.current += 1;
      draftRevisionRef.current += 1;
      lastSyncedDraftRevRef.current = draftRevisionRef.current;
      confirmedBaselineRef.current = { sourceIdentity, versionToken: incomingVersion };
      setConflictState(null);
      setDraft(inlineText);
      setEditing(false);
      setSaving(false);
      setSaveAsOpen(false);
      setSaveAsMode(actions.save_as_new_revision ? 'save_as_new_revision' : 'save_as_copy');
      setSaveAsTargetKind(effectiveSessionId ? 'sandbox_file' : 'object_storage');
      setSaveAsConnId('');
      setSaveAsPath('');
      setSaveError(null);
      setPreviewUnavailableNotice(null);
      setSavedNotice(null);
      pendingIdemRef.current = null;
      return true;
    }

    const currentConflict = conflictStateRef.current;
    const shouldReset = shouldResetDraftOnDescriptorChange({
      sourceChanged: false,
      editing: editingRef.current,
      hasSameSourceConflict: Boolean(currentConflict && currentConflict.sourceId === sourceIdentity),
      currentDraftRevision: draftRevisionRef.current,
      lastSyncedDraftRevision: lastSyncedDraftRevRef.current,
      saveInFlight: savingRef.current,
    });
    if (shouldReset) {
      draftRevisionRef.current += 1;
      lastSyncedDraftRevRef.current = draftRevisionRef.current;
      if (incomingVersion) {
        confirmedBaselineRef.current = { sourceIdentity, versionToken: incomingVersion };
      }
      setDraft(inlineText);
      setEditing(false);
      setSaveError(null);
      pendingIdemRef.current = null;
      return true;
    }
    return false;
    // Deliberately exclude `conflictState` from deps callers pass so conflict banner does not clear `saveError`.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sourceIdentity, inlineText, editCap.version_token, rep.version_token, actions.save_as_new_revision, effectiveSessionId]);

  const isDirty = editing && draft !== inlineText;
  const draftBytes = useMemo(() => (editing ? utf8ByteLength(draft) : 0), [editing, draft]);
  const draftTooLarge = editing && editCap.max_edit_bytes > 0 && draftBytes > editCap.max_edit_bytes;
  const canStartEdit =
    editCap.edit_mode !== 'none' &&
    editCap.edit_mode !== 'office_session' &&
    editCap.save_modes.length > 0 &&
    !rep.truncated;

  const jsonValidationError = useMemo(() => {
    if (fmt !== 'json' || !editing) return null;
    try {
      if (draft.trim()) JSON.parse(draft);
      return null;
    } catch (err) {
      return err instanceof Error ? err.message : 'Invalid JSON';
    }
  }, [fmt, editing, draft]);

  const getIdempotencyKeyForDraft = useCallback((content: string) => {
    if (pendingIdemRef.current && pendingIdemRef.current.content === content) {
      return pendingIdemRef.current.key;
    }
    const next = generateIdempotencyKey();
    pendingIdemRef.current = { content, key: next };
    return next;
  }, []);

  const handleSaveInPlace = useCallback(async () => {
    if (!editing || saving || draftTooLarge || jsonValidationError) return;
    if (!actions.edit_in_place) {
      setSaveAsOpen(true);
      return;
    }
    const captured = {
      fileGen: fileGenRef.current,
      saveSeq: ++saveReqSeqRef.current,
      draftRev: draftRevisionRef.current,
      descriptorId: descriptor.descriptor_id,
      sourceIdentity,
      draftSnapshot: draft,
    };
    const expectedVersionToken =
      confirmedBaselineRef.current.sourceIdentity === sourceIdentity && confirmedBaselineRef.current.versionToken
        ? confirmedBaselineRef.current.versionToken
        : editCap.version_token || rep.version_token;

    setSaving(true);
    setSaveError(null);
    setPreviewUnavailableNotice(null);
    try {
      const res = await savePreviewEdit({
        descriptorId: descriptor.descriptor_id,
        saveMode: 'in_place_overwrite',
        contentUtf8: captured.draftSnapshot,
        expectedVersionToken,
        idempotencyKey: getIdempotencyKeyForDraft(captured.draftSnapshot),
        csrfToken,
      });
      const prelimEval = evaluateSaveCallback({
        currentFileGen: fileGenRef.current,
        capturedFileGen: captured.fileGen,
        currentSaveSeq: saveReqSeqRef.current,
        capturedSaveSeq: captured.saveSeq,
        currentSourceIdentity: activeContextRef.current.sourceIdentity,
        capturedSourceIdentity: captured.sourceIdentity,
        currentDraftRevision: draftRevisionRef.current,
        capturedDraftRevision: captured.draftRev,
        saveMode: 'in_place_overwrite',
        currentBaseline: confirmedBaselineRef.current,
      });
      if (prelimEval.stale) {
        return;
      }
      if (!res.ok) {
        if (res.conflict) {
          setConflictState({ sourceId: sourceIdentity, currentVersion: res.currentVersionToken });
          setSaveError(
            zh
              ? '检测到版本冲突（409/412）：原文件已被修改。您的草稿已保留，可选择刷新对比或另存为副本。'
              : 'Version conflict (409/412): the source changed concurrently. Your draft is preserved — refresh to compare or Save As.',
          );
          return;
        }
        setSaveError(res.error);
        return;
      }
      pendingIdemRef.current = null;
      setConflictState(null);

      let nextDescriptor: PreviewDescriptor | undefined = res.result.descriptor;
      let refreshUnavailableReason: string | null =
        res.result.preview_refresh_status === 'unavailable' ? res.result.preview_error || 'refresh-failed' : null;
      if (!nextDescriptor && !refreshUnavailableReason && res.result.descriptor_id) {
        const fetched = await fetchPreviewDescriptor(res.result.descriptor_id);
        if (
          fileGenRef.current !== captured.fileGen ||
          saveReqSeqRef.current !== captured.saveSeq ||
          activeContextRef.current.sourceIdentity !== captured.sourceIdentity
        ) {
          return;
        }
        if (fetched.ok) {
          nextDescriptor = fetched.descriptor;
        } else {
          refreshUnavailableReason = fetched.error;
        }
      }

      const returnedVersion =
        nextDescriptor?.edit_capability?.version_token ||
        nextDescriptor?.representation?.version_token ||
        res.result.new_version_token;
      const finalEval = evaluateSaveCallback({
        currentFileGen: fileGenRef.current,
        capturedFileGen: captured.fileGen,
        currentSaveSeq: saveReqSeqRef.current,
        capturedSaveSeq: captured.saveSeq,
        currentSourceIdentity: activeContextRef.current.sourceIdentity,
        capturedSourceIdentity: captured.sourceIdentity,
        currentDraftRevision: draftRevisionRef.current,
        capturedDraftRevision: captured.draftRev,
        saveMode: 'in_place_overwrite',
        currentBaseline: confirmedBaselineRef.current,
        returnedVersionToken: returnedVersion,
      });
      if (finalEval.stale) return;
      confirmedBaselineRef.current = finalEval.nextBaseline;

      if (refreshUnavailableReason || !nextDescriptor) {
        setPreviewUnavailableNotice(
          zh
            ? `已保存，但预览重建暂不可用（${refreshUnavailableReason || 'descriptor-unavailable'}）。`
            : `Saved, but preview refresh is temporarily unavailable (${refreshUnavailableReason || 'descriptor-unavailable'}).`,
        );
        return;
      }
      if (finalEval.shouldExitEditMode) {
        lastSyncedDraftRevRef.current = draftRevisionRef.current;
        setEditing(false);
        const savedMsg = zh ? '已保存并完成安全复检' : 'Saved & re-verified';
        setSavedNotice(savedMsg);
        toast.success(savedMsg);
        window.setTimeout(() => {
          if (fileGenRef.current === captured.fileGen) setSavedNotice(null);
        }, 2500);
      } else {
        const preservedMsg = zh
          ? '已保存先前版本；保存期间的新输入已保留，请再次保存以提交最新更改'
          : 'Previous version saved; edits made while saving were preserved — save again to commit';
        setSavedNotice(preservedMsg);
        toast.success(preservedMsg);
        window.setTimeout(() => {
          if (fileGenRef.current === captured.fileGen) setSavedNotice(null);
        }, 3500);
      }
      onDescriptorUpdated?.(nextDescriptor);
    } finally {
      if (fileGenRef.current === captured.fileGen && saveReqSeqRef.current === captured.saveSeq) {
        setSaving(false);
      }
    }
  }, [
    editing,
    saving,
    draftTooLarge,
    jsonValidationError,
    actions.edit_in_place,
    descriptor.descriptor_id,
    sourceIdentity,
    draft,
    editCap.version_token,
    rep.version_token,
    getIdempotencyKeyForDraft,
    csrfToken,
    zh,
    onDescriptorUpdated,
  ]);

  const handleSaveAsSubmit = useCallback(async () => {
    if (saving || draftTooLarge || jsonValidationError) return;
    const captured = {
      fileGen: fileGenRef.current,
      saveSeq: ++saveReqSeqRef.current,
      draftRev: draftRevisionRef.current,
      descriptorId: descriptor.descriptor_id,
      sourceIdentity,
      draftSnapshot: draft,
      mode: saveAsMode,
    };

    let targetSource: PreviewSource | null = null;
    if (saveAsMode === 'save_as_copy') {
      if (saveAsTargetKind === 'sandbox_file') {
        if (!effectiveSessionId) {
          setSaveError(zh ? '当前来源未绑定有效会话，无法另存到沙箱工作区。' : 'No active session bound for sandbox Save-As.');
          return;
        }
        if (!saveAsPath.trim()) {
          setSaveError(zh ? '请输入目标路径。' : 'Target path is required.');
          return;
        }
        targetSource = { kind: 'sandbox_file', session_id: effectiveSessionId, path: saveAsPath.trim() };
      } else if (saveAsTargetKind === 'object_storage') {
        if (!effectiveTenantId) {
          setSaveError(zh ? '缺少受权租户上下文，无法另存到外部对象存储。' : 'Missing authenticated tenant context for external Save-As.');
          return;
        }
        if (!saveAsConnId.trim() || !saveAsPath.trim()) {
          setSaveError(zh ? '请填写目标连接 ID 与对象键。' : 'Connection ID and object key are required.');
          return;
        }
        targetSource = {
          kind: 'object_storage',
          tenant_id: effectiveTenantId,
          connection_id: saveAsConnId.trim(),
          object_key: saveAsPath.trim(),
        };
      } else {
        if (!effectiveTenantId) {
          setSaveError(zh ? '缺少受权租户上下文，无法另存到外部云文件系统。' : 'Missing authenticated tenant context for external Save-As.');
          return;
        }
        if (!saveAsConnId.trim() || !saveAsPath.trim()) {
          setSaveError(zh ? '请填写目标连接 ID 与相对路径。' : 'Connection ID and relative path are required.');
          return;
        }
        targetSource = {
          kind: 'cloud_fs',
          tenant_id: effectiveTenantId,
          connection_id: saveAsConnId.trim(),
          relative_path: saveAsPath.trim(),
        };
      }
    }

    setSaving(true);
    setSaveError(null);
    setPreviewUnavailableNotice(null);

    const saveAsIdemSeed = `saveas:${captured.mode}:${saveAsTargetKind}:${saveAsConnId}:${saveAsPath}:${captured.draftSnapshot}`;
    try {
      const res = await savePreviewEdit({
        descriptorId: descriptor.descriptor_id,
        saveMode: captured.mode,
        contentUtf8: captured.draftSnapshot,
        targetSource,
        idempotencyKey: getIdempotencyKeyForDraft(saveAsIdemSeed),
        csrfToken,
      });
      if (
        fileGenRef.current !== captured.fileGen ||
        saveReqSeqRef.current !== captured.saveSeq ||
        activeContextRef.current.sourceIdentity !== captured.sourceIdentity
      ) {
        return;
      }
      if (!res.ok) {
        setSaveError(res.error);
        return;
      }
      setSaveAsOpen(false);
      setConflictState(null);

      let nextDescriptor: PreviewDescriptor | undefined = res.result.descriptor;
      let refreshUnavailableReason: string | null =
        res.result.preview_refresh_status === 'unavailable' ? res.result.preview_error || 'refresh-failed' : null;
      if (!nextDescriptor && !refreshUnavailableReason && res.result.descriptor_id) {
        const fetched = await fetchPreviewDescriptor(res.result.descriptor_id);
        if (
          fileGenRef.current !== captured.fileGen ||
          saveReqSeqRef.current !== captured.saveSeq ||
          activeContextRef.current.sourceIdentity !== captured.sourceIdentity
        ) {
          return;
        }
        if (fetched.ok) {
          nextDescriptor = fetched.descriptor;
        } else {
          refreshUnavailableReason = fetched.error;
        }
      }

      const returnedVersion =
        nextDescriptor?.edit_capability?.version_token ||
        nextDescriptor?.representation?.version_token ||
        res.result.new_version_token;
      const finalEval = evaluateSaveCallback({
        currentFileGen: fileGenRef.current,
        capturedFileGen: captured.fileGen,
        currentSaveSeq: saveReqSeqRef.current,
        capturedSaveSeq: captured.saveSeq,
        currentSourceIdentity: activeContextRef.current.sourceIdentity,
        capturedSourceIdentity: captured.sourceIdentity,
        currentDraftRevision: draftRevisionRef.current,
        capturedDraftRevision: captured.draftRev,
        saveMode: captured.mode,
        currentBaseline: confirmedBaselineRef.current,
        returnedVersionToken: returnedVersion,
      });
      if (finalEval.stale) return;
      confirmedBaselineRef.current = finalEval.nextBaseline;

      if (refreshUnavailableReason || !nextDescriptor) {
        setPreviewUnavailableNotice(
          zh
            ? `另存成功，但新版本预览暂不可用（${refreshUnavailableReason || 'descriptor-unavailable'}）。`
            : `Saved as new copy, preview temporarily unavailable (${refreshUnavailableReason || 'descriptor-unavailable'}).`,
        );
        return;
      }
      if (finalEval.shouldExitEditMode && captured.mode !== 'save_as_copy') {
        lastSyncedDraftRevRef.current = draftRevisionRef.current;
        setEditing(false);
      }
      const saveAsMsg =
        captured.mode === 'save_as_new_revision'
          ? zh
            ? '已签发新交付修订'
            : 'Published new delivery revision'
          : zh
            ? '已另存为新副本'
            : 'Saved copy successfully';
      setSavedNotice(saveAsMsg);
      toast.success(saveAsMsg);
      window.setTimeout(() => {
        if (fileGenRef.current === captured.fileGen) setSavedNotice(null);
      }, 2500);
      onDescriptorUpdated?.(nextDescriptor);
    } finally {
      if (fileGenRef.current === captured.fileGen && saveReqSeqRef.current === captured.saveSeq) {
        setSaving(false);
      }
    }
  }, [
    saving,
    draftTooLarge,
    jsonValidationError,
    descriptor.descriptor_id,
    sourceIdentity,
    draft,
    saveAsMode,
    saveAsTargetKind,
    effectiveSessionId,
    saveAsPath,
    effectiveTenantId,
    saveAsConnId,
    getIdempotencyKeyForDraft,
    csrfToken,
    zh,
    onDescriptorUpdated,
  ]);

  return {
    editing,
    setEditing,
    draft,
    setDraft,
    saving,
    saveError,
    setSaveError,
    conflictState,
    setConflictState,
    savedNotice,
    setSavedNotice,
    previewUnavailableNotice,
    setPreviewUnavailableNotice,
    saveAsOpen,
    setSaveAsOpen,
    saveAsMode,
    setSaveAsMode,
    saveAsTargetKind,
    setSaveAsTargetKind,
    saveAsPath,
    setSaveAsPath,
    saveAsConnId,
    setSaveAsConnId,
    activeContextRef,
    draftRevisionRef,
    lastSyncedDraftRevRef,
    pendingIdemRef,
    handleDraftChange,
    syncOnDescriptorChange,
    isDirty,
    draftBytes,
    draftTooLarge,
    canStartEdit,
    jsonValidationError,
    handleSaveInPlace,
    handleSaveAsSubmit,
  };
}
