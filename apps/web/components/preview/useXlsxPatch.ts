'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { toast } from '@/lib/toast';
import {
  fetchOfficeEditModel,
  fetchPreviewDescriptor,
  generateIdempotencyKey,
  submitOfficeStructuredPatch,
  type SheetPagePayload,
} from '@/lib/preview/api';
import type {
  OfficeEditModelResponse,
  PreviewDescriptor,
  SaveMode,
  XlsxEditCell,
} from '@/lib/preview/contract';
import {
  applyXlsxCellDraft,
  buildNonCollidingCopyFilename,
  buildXlsxPatchOperation,
  cancelXlsxCellEditSession,
  createEmptyXlsxEditHistory,
  resolveOfficePatchSaveMode,
  revertXlsxCellEdit,
  undoXlsxEditHistory,
  type XlsxEditableValueType,
  type XlsxEditHistoryState,
  type XlsxPendingCellEdit,
} from '@/lib/preview/xlsxEditHelpers';

export interface UseXlsxPatchOptions {
  descriptor: PreviewDescriptor;
  activeSheetIdx: number;
  sheetData: SheetPagePayload | null;
  activeContextRef: React.MutableRefObject<{ descriptorId: string; sourceIdentity: string }>;
  csrfToken?: string;
  zh: boolean;
  onDescriptorUpdated?: (next: PreviewDescriptor) => void;
}

export function useXlsxPatch({
  descriptor,
  activeSheetIdx,
  sheetData,
  activeContextRef,
  csrfToken,
  zh,
  onDescriptorUpdated,
}: UseXlsxPatchOptions) {
  const rep = descriptor.representation;

  const [xlsxEditing, setXlsxEditing] = useState(false);
  const [xlsxEditModel, setXlsxEditModel] = useState<OfficeEditModelResponse | null>(null);
  const [xlsxModelLoading, setXlsxModelLoading] = useState(false);
  const [xlsxEditHistory, setXlsxEditHistory] = useState<XlsxEditHistoryState>(createEmptyXlsxEditHistory);
  const xlsxPendingEdits = xlsxEditHistory.present;
  const xlsxUndoCount = xlsxEditHistory.past.length;
  const [xlsxConfirmDiscard, setXlsxConfirmDiscard] = useState(false);
  const [xlsxSaveMode, setXlsxSaveMode] = useState<SaveMode>(() =>
    resolveOfficePatchSaveMode(descriptor.office_patch?.save_modes ?? []),
  );
  const [xlsxSaving, setXlsxSaving] = useState(false);
  const [xlsxInlineCell, setXlsxInlineCell] = useState<string | null>(null);
  const xlsxEditHistoryRef = useRef<XlsxEditHistoryState>(xlsxEditHistory);
  xlsxEditHistoryRef.current = xlsxEditHistory;
  const xlsxInlineSnapshotRef = useRef<{
    present: Record<string, XlsxPendingCellEdit>;
    pastLength: number;
    pushedUndo: boolean;
  } | null>(null);
  const xlsxFormulaSnapshotRef = useRef<{
    key: string;
    present: Record<string, XlsxPendingCellEdit>;
    pastLength: number;
    pushedUndo: boolean;
  } | null>(null);
  const [selectedEditCell, setSelectedEditCell] = useState<{ row: number; col: number } | null>(null);
  const xlsxGridRef = useRef<HTMLDivElement | null>(null);
  const pendingXlsxIdemRef = useRef<{ sig: string; key: string; targetFilename?: string } | null>(null);
  const xlsxReqSeqRef = useRef(0);

  const resetXlsxEditState = useCallback((saveModes: readonly SaveMode[] = []) => {
    setXlsxEditing(false);
    setXlsxEditModel(null);
    setXlsxModelLoading(false);
    setXlsxSaving(false);
    setXlsxEditHistory(createEmptyXlsxEditHistory());
    setXlsxConfirmDiscard(false);
    setXlsxSaveMode(resolveOfficePatchSaveMode(saveModes));
    setXlsxInlineCell(null);
    xlsxInlineSnapshotRef.current = null;
    xlsxFormulaSnapshotRef.current = null;
    setSelectedEditCell(null);
    pendingXlsxIdemRef.current = null;
    xlsxReqSeqRef.current += 1;
  }, []);

  const activeXlsxEditSheet = useMemo(() => {
    if (!xlsxEditModel || xlsxEditModel.model.format !== 'xlsx') return null;
    const expectedName = rep.sheet_names[activeSheetIdx] || sheetData?.sheet_name;
    if (expectedName) {
      const byName = xlsxEditModel.model.sheets.find((s) => s.sheet_name === expectedName);
      if (byName) return byName;
    }
    return xlsxEditModel.model.sheets[activeSheetIdx] ?? null;
  }, [xlsxEditModel, activeSheetIdx, rep.sheet_names, sheetData?.sheet_name]);

  const activeXlsxCellMap = useMemo(() => {
    const map = new Map<string, XlsxEditCell>();
    if (!activeXlsxEditSheet) return map;
    for (const c of activeXlsxEditSheet.cells) {
      map.set(c.cell_ref, c);
    }
    return map;
  }, [activeXlsxEditSheet]);

  const isMergedSlaveCell = useCallback(
    (row1: number, col1: number): boolean => {
      if (!activeXlsxEditSheet) return false;
      for (const mr of activeXlsxEditSheet.merged_ranges || []) {
        if (row1 >= mr.min_row && row1 <= mr.max_row && col1 >= mr.min_col && col1 <= mr.max_col) {
          if (!(row1 === mr.min_row && col1 === mr.min_col)) return true;
        }
      }
      return false;
    },
    [activeXlsxEditSheet],
  );

  const startXlsxEdit = useCallback(
    async (initialCell?: { row: number; col: number }) => {
      if (!descriptor.office_patch || xlsxModelLoading) return;
      if (xlsxEditModel && xlsxEditModel.descriptor_id === descriptor.descriptor_id) {
        setXlsxEditing(true);
        setXlsxConfirmDiscard(false);
        setSelectedEditCell((prev) => initialCell ?? prev ?? { row: 1, col: 1 });
        return;
      }
      const mySeq = ++xlsxReqSeqRef.current;
      const targetDescId = descriptor.descriptor_id;
      setXlsxModelLoading(true);
      let res: Awaited<ReturnType<typeof fetchOfficeEditModel>>;
      try {
        res = await fetchOfficeEditModel(descriptor.office_patch.model_url);
      } finally {
        if (xlsxReqSeqRef.current === mySeq && activeContextRef.current.descriptorId === targetDescId) {
          setXlsxModelLoading(false);
        }
      }
      if (xlsxReqSeqRef.current !== mySeq || activeContextRef.current.descriptorId !== targetDescId) {
        return;
      }
      if (!res.ok) {
        toast.error(zh ? `无法加载表格编辑模型：${res.error}` : `Failed to load sheet edit model: ${res.error}`);
        return;
      }
      setXlsxEditModel(res.data);
      setXlsxEditHistory(createEmptyXlsxEditHistory());
      setXlsxConfirmDiscard(false);
      setXlsxSaveMode(resolveOfficePatchSaveMode(descriptor.office_patch?.save_modes ?? []));
      if (initialCell && res.data.model.format === 'xlsx') {
        const sheet = res.data.model.sheets[activeSheetIdx] ?? res.data.model.sheets[0];
        const maxRow = sheet ? Math.min(Math.max(sheet.max_row, 1), 500) : 1;
        const maxCol = sheet ? Math.min(Math.max(sheet.max_col, 1), 50) : 1;
        setSelectedEditCell({
          row: Math.min(maxRow, Math.max(1, initialCell.row)),
          col: Math.min(maxCol, Math.max(1, initialCell.col)),
        });
      } else {
        setSelectedEditCell({ row: 1, col: 1 });
      }
      setXlsxEditing(true);
    },
    [descriptor.office_patch, descriptor.descriptor_id, xlsxEditModel, xlsxModelLoading, activeSheetIdx, activeContextRef, zh],
  );

  const recordXlsxCellDraft = useCallback(
    (
      sheetRId: string,
      cellRef: string,
      rawInput: string,
      originalCell?: XlsxEditCell,
      explicitType?: XlsxEditableValueType,
      pushUndo = false,
    ) => {
      if (!xlsxEditModel || xlsxEditModel.model.format !== 'xlsx') return;
      const emptyCellSha256 = xlsxEditModel.model.empty_cell_sha256;
      setXlsxEditHistory((prev) =>
        applyXlsxCellDraft(prev, {
          sheetRId,
          cellRef,
          rawInput,
          originalCell,
          emptyCellSha256,
          explicitType,
          pushUndo,
        }),
      );
    },
    [xlsxEditModel],
  );

  const handleUndoXlsxEdit = useCallback(() => {
    xlsxInlineSnapshotRef.current = null;
    xlsxFormulaSnapshotRef.current = null;
    setXlsxInlineCell(null);
    setXlsxEditHistory((prev) => undoXlsxEditHistory(prev));
  }, []);

  const revertXlsxCell = useCallback((key: string) => {
    setXlsxEditHistory((prev) => revertXlsxCellEdit(prev, key));
  }, []);

  const beginXlsxInlineEdit = useCallback(
    (sheetRId: string, cellRef: string, initialChar?: string, originalCell?: XlsxEditCell) => {
      const key = `${sheetRId}:${cellRef}`;
      const curHistory = xlsxEditHistoryRef.current;
      const curPending = curHistory.present[key];
      const willChangeOnInitialChar =
        initialChar !== undefined &&
        (curPending?.valueType === 'empty' ||
          (curPending ? curPending.rawInput : originalCell?.display ?? '') !== initialChar);
      xlsxInlineSnapshotRef.current = {
        present: { ...curHistory.present },
        pastLength: curHistory.past.length,
        pushedUndo: willChangeOnInitialChar,
      };
      setXlsxInlineCell(key);
      if (initialChar !== undefined) {
        recordXlsxCellDraft(sheetRId, cellRef, initialChar, originalCell, undefined, willChangeOnInitialChar);
      }
    },
    [recordXlsxCellDraft],
  );

  const cancelXlsxInlineEdit = useCallback(() => {
    const snap = xlsxInlineSnapshotRef.current;
    if (snap) {
      setXlsxEditHistory((prev) => cancelXlsxCellEditSession(prev, snap.present, snap.pastLength));
      xlsxInlineSnapshotRef.current = null;
    }
    setXlsxInlineCell(null);
    xlsxGridRef.current?.focus();
  }, []);

  const handleSaveXlsxPatch = useCallback(async () => {
    const patchCap = descriptor.office_patch;
    if (!patchCap || !xlsxEditModel || xlsxSaving) return;
    if (xlsxEditModel.descriptor_id !== descriptor.descriptor_id) return;
    const entries = Object.values(xlsxPendingEdits);
    if (entries.length === 0) return;

    const mySeq = ++xlsxReqSeqRef.current;
    const targetDescId = descriptor.descriptor_id;
    const operations: Array<Record<string, unknown>> = [];
    for (const entry of entries) {
      const built = buildXlsxPatchOperation(entry);
      if (!built.ok) {
        toast.error(
          built.error.startsWith('invalid-number:')
            ? zh
              ? `单元格 ${entry.cell_ref} 不是合法的十进制数字（若为编号请切换为文本类型）`
              : `Cell ${entry.cell_ref} is not a valid decimal number (use Text for IDs/codes)`
            : zh
              ? `单元格 ${entry.cell_ref} 布尔值仅支持 TRUE / FALSE`
              : `Cell ${entry.cell_ref} boolean must be TRUE or FALSE`,
        );
        return;
      }
      operations.push(built.op);
    }

    const saveMode: SaveMode = resolveOfficePatchSaveMode(patchCap.save_modes, xlsxSaveMode);
    const baseSig = JSON.stringify({ v: xlsxEditModel.version_token, saveMode, operations });
    const reuseSamePending = pendingXlsxIdemRef.current?.sig === baseSig;
    const targetFilename =
      saveMode === 'save_as_copy'
        ? reuseSamePending && pendingXlsxIdemRef.current?.targetFilename
          ? pendingXlsxIdemRef.current.targetFilename
          : buildNonCollidingCopyFilename(descriptor.filename)
        : undefined;
    const idemKey =
      reuseSamePending && pendingXlsxIdemRef.current
        ? pendingXlsxIdemRef.current.key
        : generateIdempotencyKey('oxlsx');
    pendingXlsxIdemRef.current = { sig: baseSig, key: idemKey, targetFilename };

    setXlsxSaving(true);
    let res: Awaited<ReturnType<typeof submitOfficeStructuredPatch>>;
    try {
      res = await submitOfficeStructuredPatch({
        patchUrl: patchCap.patch_url,
        operations,
        saveMode,
        expectedVersionToken: xlsxEditModel.version_token,
        ifMatch: xlsxEditModel.etag,
        idempotencyKey: idemKey,
        targetFilename,
        csrfToken,
      });
    } finally {
      if (xlsxReqSeqRef.current === mySeq && activeContextRef.current.descriptorId === targetDescId) {
        setXlsxSaving(false);
      }
    }
    if (xlsxReqSeqRef.current !== mySeq || activeContextRef.current.descriptorId !== targetDescId) {
      return;
    }

    if (!res.ok) {
      toast.error(
        res.conflict
          ? zh
            ? `表格保存冲突（已被修改或锁定）：${res.error}`
            : `Sheet save conflict: ${res.error}`
          : `${zh ? '保存失败' : 'Save failed'}: ${res.error}`,
      );
      return;
    }

    pendingXlsxIdemRef.current = null;
    setXlsxEditHistory(createEmptyXlsxEditHistory());
    setXlsxConfirmDiscard(false);
    setXlsxInlineCell(null);
    xlsxInlineSnapshotRef.current = null;
    xlsxFormulaSnapshotRef.current = null;
    setSelectedEditCell(null);
    setXlsxEditing(false);
    if (res.receipt.descriptor_id && res.receipt.preview_refresh_status === 'refreshed') {
      const nextDesc = await fetchPreviewDescriptor(res.receipt.descriptor_id);
      if (activeContextRef.current.descriptorId !== targetDescId) return;
      if (nextDesc.ok && onDescriptorUpdated) {
        toast.success(zh ? `已保存 ${res.receipt.applied_count} 个单元格` : `Saved ${res.receipt.applied_count} cells`);
        onDescriptorUpdated(nextDesc.descriptor);
        return;
      }
    }
    toast.warning(zh ? '表格已保存，但预览刷新暂不可用。' : 'Spreadsheet saved; preview refresh unavailable.');
  }, [
    descriptor.office_patch,
    descriptor.descriptor_id,
    descriptor.filename,
    xlsxEditModel,
    xlsxSaving,
    xlsxPendingEdits,
    xlsxSaveMode,
    activeContextRef,
    csrfToken,
    zh,
    onDescriptorUpdated,
  ]);

  const xlsxDirtyCount = Object.keys(xlsxPendingEdits).length;

  useEffect(() => {
    if (!xlsxEditing) return;
    const onGlobalKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        if (xlsxDirtyCount > 0 && !xlsxSaving) {
          void handleSaveXlsxPatch();
        }
      } else if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z' && !e.shiftKey) {
        const target = e.target as HTMLElement | null;
        if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) return;
        e.preventDefault();
        handleUndoXlsxEdit();
      }
    };
    window.addEventListener('keydown', onGlobalKeyDown);
    return () => window.removeEventListener('keydown', onGlobalKeyDown);
  }, [xlsxEditing, xlsxDirtyCount, xlsxSaving, handleSaveXlsxPatch, handleUndoXlsxEdit]);

  return {
    xlsxEditing,
    setXlsxEditing,
    xlsxEditModel,
    xlsxModelLoading,
    xlsxEditHistory,
    setXlsxEditHistory,
    xlsxEditHistoryRef,
    xlsxPendingEdits,
    xlsxUndoCount,
    xlsxDirtyCount,
    xlsxConfirmDiscard,
    setXlsxConfirmDiscard,
    xlsxSaveMode,
    setXlsxSaveMode,
    xlsxSaving,
    xlsxInlineCell,
    setXlsxInlineCell,
    xlsxInlineSnapshotRef,
    xlsxFormulaSnapshotRef,
    selectedEditCell,
    setSelectedEditCell,
    xlsxGridRef,
    activeXlsxEditSheet,
    activeXlsxCellMap,
    isMergedSlaveCell,
    startXlsxEdit,
    recordXlsxCellDraft,
    handleUndoXlsxEdit,
    revertXlsxCell,
    beginXlsxInlineEdit,
    cancelXlsxInlineEdit,
    handleSaveXlsxPatch,
    resetXlsxEditState,
  };
}
