import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { toast } from '@/lib/toast';
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Check,
  ChevronLeft,
  ChevronRight,
  Cloud,
  Code2,
  Columns2,
  Copy,
  Download,
  Eye,
  FileDiff,
  FolderSync,
  Grid2x2,
  HardDrive,
  ListTree,
  Loader2,
  Lock,
  Maximize2,
  MessageSquareText,
  Pencil,
  Presentation,
  RefreshCw,
  RotateCcw,
  Save,
  SaveAll,
  Search,
  Share2,
  ShieldCheck,
  Terminal,
  Undo2,
  WrapText,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { MarkdownMessage } from '@/components/workspace/MarkdownMessage';
import {
  ReadOnlyCodeView,
  usePreviewCodeEditor,
} from '@/components/preview/PreviewCodeEditorContext';
import { useShellConfig } from '@/lib/shellConfig';
import {
  IsolatedPreview,
  getDedicatedPreviewOrigin,
  supportsCredentiallessIframe,
} from '@/components/workspace/IsolatedPreview';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { buildInteractiveSandboxedHtmlDoc, detectMonacoLanguage, parseCsvPreview } from '@/lib/workspace/filePreview';
import {
  cancelPreviewJob,
  fetchPreviewDescriptor,
  fetchPreviewSheetByUrl,
  getPreviewJob,
  listDocumentAnnotations,
  resolvePreviewDescriptor,
  type SheetPagePayload,
} from '@/lib/preview/api';
import { apiJson } from '@/lib/studioApi';
import { HITL_APPROVED_HEADER } from '@/studio.policy';
import { transferUpload } from '@/lib/workspace/uploads';
import {
  type OfficeSessionMode,
  type PreviewDescriptor,
  type PreviewFormat,
  type PreviewSource,
  type SaveMode,
} from '@/lib/preview/contract';
import { dispatchPreviewRenderer, resolvePreviewRenderer } from '@/lib/preview/registry';
import { buildSafeCsvContent } from '@/lib/preview/csvExport';
import {
  cancelXlsxCellEditSession,
  createEmptyXlsxEditHistory,
  exceedsExcelNumericPrecision,
  resolveInitialXlsxCellType,
  type XlsxEditableValueType,
} from '@/lib/preview/xlsxEditHelpers';
import { usePreviewDraft } from './usePreviewDraft';
import { useXlsxPatch } from './useXlsxPatch';
import {
  moveSpreadsheetSelection,
  resolveProfessionalOfficeEditAction,
  shouldAutoOpenOfficeEngine,
} from '@/lib/preview/officeEditPolicy';
import {
  canAcceptWorkingCopyResult,
  evaluateOfficeExitGuard,
} from '@/lib/preview/officeSessionState';
import { type OfficeEngineStatusSnapshot } from './OfficeEngineFrame';
import {
  JsonYamlTreeViewer,
  LargeTextWindowViewer,
  LineDiffPreview,
  OfficeEngineFrame,
  ProDocumentReader,
  ProImageViewer,
  ProMediaPlayer,
  extractMarkdownHeadings,
} from './ProViewers';
import { DynamicWatermarkOverlay } from './DynamicWatermarkOverlay';
import { AnnotationsDrawer } from './AnnotationsDrawer';
import { TaskShareDialog } from '@/components/share/TaskShareDialog';

function toExcelColLabel(index: number): string {
  let n = index;
  let label = '';
  while (n >= 0) {
    label = String.fromCharCode((n % 26) + 65) + label;
    n = Math.floor(n / 26) - 1;
  }
  return label;
}

export interface PreviewHostProps {
  descriptor: PreviewDescriptor;
  csrfToken?: string;
  /** Trusted tenant identifier from authenticated Studio session (used for cross-storage Save-As). */
  tenantId?: string;
  /** Trusted active session identifier (used for sandbox Save-As target). */
  sessionId?: string;
  /** Called after a successful edit/save-as returns a refreshed descriptor. */
  onDescriptorUpdated?: (next: PreviewDescriptor) => void;
  /** Called when the user clicks Refresh (e.g. after CAS 409/412 conflict). */
  onRefreshDescriptor?: () => Promise<void> | void;
  /** Reports active unsaved/saving editor status so outer modals/navigators can enforce exit protection. */
  onUnsavedStateChange?: (state: { hasUnsaved: boolean; isSaving: boolean }) => void;
  onClose?: () => void;
  borderless?: boolean;
  /** Compact embedded mode: omits duplicate filename and redundant download button when nested inside outer chrome. */
  embedded?: boolean;
  leadingSlot?: React.ReactNode;
  className?: string;
}

function formatByteSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

import { FileTypeIcon } from '@/components/preview/FileTypeIcon';

function FormatIcon({ format, filename }: { format: PreviewFormat; filename?: string }) {
  return <FileTypeIcon format={format} filename={filename} className="size-4 shrink-0" />;
}

function SourceBadge({ source, zh }: { source: PreviewSource; zh: boolean }) {
  switch (source.kind) {
    case 'sandbox_file':
      return (
        <Badge variant="outline" className="h-4 gap-1 px-1.5 text-[9.5px] font-normal">
          <Terminal className="size-2.5" />
          {zh ? '沙箱' : 'Sandbox'}
        </Badge>
      );
    case 'delivery_revision':
      return (
        <Badge variant="outline" className="h-4 gap-1 border-emerald-500/40 bg-emerald-500/10 px-1.5 text-[9.5px] font-normal text-emerald-700 dark:text-emerald-300">
          <ShieldCheck className="size-2.5" />
          {zh ? '交付修订' : 'Delivery'}
        </Badge>
      );
    case 'snippet':
      return (
        <Badge variant="outline" className="h-4 gap-1 px-1.5 text-[9.5px] font-normal">
          <Code2 className="size-2.5" />
          {zh ? '对话片段' : 'Snippet'}
        </Badge>
      );
    case 'object_storage':
      return (
        <Badge variant="outline" className="h-4 gap-1 border-sky-500/40 bg-sky-500/10 px-1.5 text-[9.5px] font-normal text-sky-700 dark:text-sky-300">
          <Cloud className="size-2.5" />
          {zh ? '对象存储' : 'Object Storage'}
        </Badge>
      );
    case 'cloud_fs':
      return (
        <Badge variant="outline" className="h-4 gap-1 border-amber-500/40 bg-amber-500/10 px-1.5 text-[9.5px] font-normal text-amber-700 dark:text-amber-300">
          <HardDrive className="size-2.5" />
          {zh ? '云文件系统' : 'Cloud FS'}
        </Badge>
      );
    case 'share_snapshot':
      return (
        <Badge variant="outline" className="h-4 gap-1 border-violet-500/40 bg-violet-500/10 px-1.5 text-[9.5px] font-normal text-violet-700 dark:text-violet-300">
          <Share2 className="size-2.5" />
          {zh ? '只读分享快照' : 'Shared Snapshot'}
        </Badge>
      );
  }
}

export function PreviewHost({
  descriptor: propDescriptor,
  csrfToken,
  tenantId,
  sessionId,
  onDescriptorUpdated,
  onRefreshDescriptor,
  onUnsavedStateChange,
  onClose,
  borderless = false,
  embedded = false,
  leadingSlot,
  className,
}: PreviewHostProps) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  // Local refreshed descriptor fallback when async job completes and caller did not replace propDescriptor yet
  const [polledDescriptor, setPolledDescriptor] = useState<PreviewDescriptor | null>(null);
  // Governed mutable sandbox working copy when the user edits an immutable delivery_revision in the Office engine
  const [workingCopyState, setWorkingCopyState] = useState<{
    sourceDescriptorId: string;
    descriptor: PreviewDescriptor;
    path: string;
  } | null>(null);
  const [preparingWorkingCopy, setPreparingWorkingCopy] = useState(false);
  const [pendingOfficeExit, setPendingOfficeExit] = useState<{
    kind: 'view' | 'present' | 'fallback_pages' | 'close';
    saveFirst: boolean;
  } | null>(null);
  const workingCopyReqSeqRef = useRef(0);
  const propDescIdRef = useRef(propDescriptor.descriptor_id);
  propDescIdRef.current = propDescriptor.descriptor_id;
  const activeWorkingCopy =
    workingCopyState && workingCopyState.sourceDescriptorId === propDescriptor.descriptor_id
      ? workingCopyState
      : null;
  const descriptor =
    activeWorkingCopy?.descriptor ??
    (polledDescriptor && polledDescriptor.descriptor_id === propDescriptor.descriptor_id
      ? polledDescriptor
      : propDescriptor);

  const [asyncJobState, setAsyncJobState] = useState<string | null>(descriptor.job?.state ?? null);
  const [asyncJobError, setAsyncJobError] = useState<string | null>(descriptor.job?.error_code ?? null);
  const [asyncCancelling, setAsyncCancelling] = useState(false);
  const asyncPollGenRef = useRef(0);

  useEffect(() => {
    workingCopyReqSeqRef.current += 1;
    setPolledDescriptor((prev) => (prev && prev.descriptor_id === propDescriptor.descriptor_id ? prev : null));
    setWorkingCopyState((prev) => (prev && prev.sourceDescriptorId === propDescriptor.descriptor_id ? prev : null));
    setPreparingWorkingCopy(false);
    setPendingOfficeExit(null);
    return () => {
      workingCopyReqSeqRef.current += 1;
    };
  }, [propDescriptor.descriptor_id]);

  // Poll queued/running async conversion jobs with bounded backoff, timeout, and request-generation guard (no AbortSignal!)
  const activeJobId = descriptor.job?.job_id ?? null;
  const activeJobInitialState = descriptor.job?.state ?? null;
  const activeDescriptorId = descriptor.descriptor_id;

  useEffect(() => {
    const myGen = ++asyncPollGenRef.current;
    setAsyncJobState(activeJobInitialState);
    setAsyncJobError(descriptor.job?.error_code ?? null);
    setAsyncCancelling(false);

    if (!activeJobId || (activeJobInitialState !== 'queued' && activeJobInitialState !== 'running')) {
      return () => {
        asyncPollGenRef.current += 1;
      };
    }

    const backoffsMs = [350, 500, 800, 1200, 1800, 2000];
    const deadline = Date.now() + 90_000;
    let attempt = 0;
    let timerId: number | null = null;

    const scheduleNext = () => {
      if (asyncPollGenRef.current !== myGen) return;
      if (Date.now() >= deadline) {
        setAsyncJobState('failed');
        setAsyncJobError('conversion-poll-timeout');
        return;
      }
      const delay = backoffsMs[Math.min(attempt, backoffsMs.length - 1)];
      attempt += 1;
      timerId = window.setTimeout(() => {
        void pollOnce();
      }, delay);
    };

    const pollOnce = async () => {
      if (asyncPollGenRef.current !== myGen) return;
      const res = await getPreviewJob(activeJobId);
      if (asyncPollGenRef.current !== myGen) return;
      if (!res.ok) {
        if (res.status === 403 || res.status === 404 || res.status === 410) {
          setAsyncJobState('revoked');
          setAsyncJobError(res.error);
          return;
        }
        scheduleNext();
        return;
      }
      const st = res.job.state;
      setAsyncJobState(st);
      if (st === 'queued' || st === 'running') {
        scheduleNext();
        return;
      }
      if (st === 'completed') {
        const refreshed = await fetchPreviewDescriptor(activeDescriptorId);
        if (asyncPollGenRef.current !== myGen) return;
        if (refreshed.ok) {
          setPolledDescriptor(refreshed.descriptor);
          onDescriptorUpdated?.(refreshed.descriptor);
        } else {
          setAsyncJobState('failed');
          setAsyncJobError(refreshed.error);
        }
        return;
      }
      setAsyncJobError(res.job.error_code || st);
    };

    scheduleNext();

    return () => {
      asyncPollGenRef.current += 1;
      if (timerId !== null) window.clearTimeout(timerId);
    };
  }, [activeJobId, activeJobInitialState, activeDescriptorId, descriptor.job?.error_code, onDescriptorUpdated]);

  const isAsyncJobPending = Boolean(
    activeJobId && (asyncJobState === 'queued' || asyncJobState === 'running'),
  );
  const isAsyncJobTerminalError = Boolean(
    activeJobId &&
      (asyncJobState === 'failed' || asyncJobState === 'cancelled' || asyncJobState === 'revoked') &&
      !descriptor.representation.page_count &&
      descriptor.representation.sheet_names.length === 0,
  );

  const handleCancelAsyncJob = useCallback(async () => {
    if (!activeJobId || asyncCancelling) return;
    const myGen = asyncPollGenRef.current;
    setAsyncCancelling(true);
    const res = await cancelPreviewJob(activeJobId, { csrfToken });
    if (asyncPollGenRef.current !== myGen) return;
    setAsyncCancelling(false);
    if (res.ok) {
      asyncPollGenRef.current += 1;
      setAsyncJobState(res.job.state);
      setAsyncJobError(res.job.error_code || 'cancelled-by-user');
    }
  }, [activeJobId, asyncCancelling, csrfToken]);

  const rep = descriptor.representation;
  const actions = descriptor.allowed_actions;
  const editCap = descriptor.edit_capability;
  const fmt = rep.format;
  const monacoLang = useMemo(() => detectMonacoLanguage(descriptor.filename), [descriptor.filename]);

  const { runtimeConfig } = useShellConfig();
  const browserCaps = useMemo(
    () => ({
      hasDedicatedCrossSiteOrigin: Boolean(
        getDedicatedPreviewOrigin(runtimeConfig.isolatedPreviewOrigin),
      ),
      supportsCredentiallessIframe: supportsCredentiallessIframe(),
    }),
    [runtimeConfig.isolatedPreviewOrigin],
  );

  const selection = useMemo(
    () => resolvePreviewRenderer(descriptor, browserCaps),
    [descriptor, browserCaps],
  );

  const scopeKey = `${descriptor.descriptor_id}:${rep.version_token}:${descriptor.policy_version}:${descriptor.session_generation}`;
  const sourceIdentity = useMemo(() => JSON.stringify(descriptor.source), [descriptor.source]);
  const inlineText = descriptor.inline_text ?? '';

  const isTextSourceFormat =
    fmt === 'code' ||
    fmt === 'text' ||
    fmt === 'markdown' ||
    fmt === 'html' ||
    fmt === 'svg' ||
    fmt === 'json' ||
    fmt === 'yaml' ||
    fmt === 'csv' ||
    fmt === 'tsv';
  const hasTextSource = isTextSourceFormat && descriptor.inline_text !== null && descriptor.inline_text !== undefined;

  // View & Edit states: binary/media/office/pdf formats MUST always stay in 'preview' mode (P1-01)
  const hasRichView =
    fmt === 'markdown' ||
    fmt === 'html' ||
    fmt === 'svg' ||
    fmt === 'json' ||
    fmt === 'yaml' ||
    fmt === 'csv' ||
    fmt === 'tsv';
  const isStreamingDelimited = (fmt === 'csv' || fmt === 'tsv') && Boolean(descriptor.sheets_url_template);
  const defaultViewMode: 'preview' | 'source' =
    isStreamingDelimited ? 'preview' : hasTextSource && (!hasRichView || rep.truncated) ? 'source' : 'preview';

  const effectiveTenantId =
    ('tenant_id' in descriptor.source && descriptor.source.tenant_id) || tenantId || '';
  const effectiveSessionId =
    ('session_id' in descriptor.source && descriptor.source.session_id) || sessionId || '';

  const CodeEditor = usePreviewCodeEditor() ?? ReadOnlyCodeView;
  const metaEnv =
    typeof import.meta !== 'undefined'
      ? (import.meta as { env?: Record<string, string | undefined> }).env
      : undefined;
  const isLocalInteractiveHtmlEnabled =
    runtimeConfig.allowSandboxedHtmlInteraction ||
    metaEnv?.VITE_ALLOW_SANDBOXED_HTML_INTERACTION === '1' ||
    (typeof process !== 'undefined' && process.env?.NEXT_PUBLIC_ALLOW_SANDBOXED_HTML_INTERACTION === '1');
  const [htmlRunMode, setHtmlRunMode] = useState<'static' | 'interactive'>(() =>
    isLocalInteractiveHtmlEnabled && !descriptor.watermark?.enforced ? 'interactive' : 'static',
  );
  useEffect(() => {
    setHtmlRunMode(
      isLocalInteractiveHtmlEnabled && !descriptor.watermark?.enforced ? 'interactive' : 'static',
    );
  }, [scopeKey, isLocalInteractiveHtmlEnabled, descriptor.watermark?.enforced]);
  const useLocalInteractiveHtml =
    fmt === 'html' &&
    selection.effectiveIsolationTier !== 'isolated_origin_iframe' &&
    htmlRunMode === 'interactive' &&
    !descriptor.watermark?.enforced;
  const interactiveHtmlDoc = useMemo(
    () => (useLocalInteractiveHtml ? buildInteractiveSandboxedHtmlDoc(inlineText) : ''),
    [useLocalInteractiveHtml, inlineText],
  );
  const [viewMode, setViewMode] = useState<'preview' | 'split' | 'source'>(defaultViewMode);
  const {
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
  } = usePreviewDraft({
    descriptor,
    sourceIdentity,
    inlineText,
    effectiveTenantId,
    effectiveSessionId,
    csrfToken,
    zh,
    onDescriptorUpdated,
  });

  const isLargeTextWindowActive = Boolean(
    isTextSourceFormat &&
      !editing &&
      (rep.truncated || rep.byte_length > 2 * 1024 * 1024) &&
      descriptor.text_window_url &&
      (!(fmt === 'csv' || fmt === 'tsv') || viewMode === 'source'),
  );
  const isFullStreamingView =
    isLargeTextWindowActive || (isStreamingDelimited && viewMode === 'preview');
  const [copied, setCopied] = useState(false);

  // Professional Office Engine First: auto-open Collabora/ONLYOFFICE for crisp WYSIWYG preview & seamless edit
  const autoOpenOfficeEngine = shouldAutoOpenOfficeEngine(descriptor);
  const [preferOfficeEngine, setPreferOfficeEngine] = useState(autoOpenOfficeEngine);
  const [officeInitialMode, setOfficeInitialMode] = useState<OfficeSessionMode>('view');
  const [officeEngineStatus, setOfficeEngineStatus] = useState<OfficeEngineStatusSnapshot>({
    connectionState: 'creating_session',
    saveState: 'idle',
    error: null,
  });
  const [officeSaveTriggerSeq, setOfficeSaveTriggerSeq] = useState(0);
  const [wordWrap, setWordWrap] = useState<'on' | 'off'>('on');
  const [showDiff, setShowDiff] = useState(false);
  const [showMdToc, setShowMdToc] = useState(false);
  const [activeSheetIdx, setActiveSheetIdx] = useState(0);
  const [sheetOffset, setSheetOffset] = useState(0);
  const [sheetRetryNonce, setSheetRetryNonce] = useState(0);
  const sheetOffsetStackRef = useRef<number[]>([]);
  const [sheetData, setSheetData] = useState<SheetPagePayload | null>(null);
  const [sheetLoading, setSheetLoading] = useState(false);
  const [tableFilter, setTableFilter] = useState('');
  const [sortCol, setSortCol] = useState<number | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [autoFitCols, setAutoFitCols] = useState(true);
  const [selectedCell, setSelectedCell] = useState<{ row: number; col: number } | null>(null);
  const [svgCheckerboard, setSvgCheckerboard] = useState(true);
  const [svgBlobUrl, setSvgBlobUrl] = useState<string | null>(null);
  const [svgImgFailed, setSvgImgFailed] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);
  const [annotationsOpen, setAnnotationsOpen] = useState(false);
  const [openAnnotationCount, setOpenAnnotationCount] = useState(0);
  const htmlStageRef = useRef<HTMLDivElement | null>(null);
  const previewSurfaceRef = useRef<HTMLDivElement | null>(null);
  const annCountSeqRef = useRef(0);

  const canAnnotate = descriptor.source.kind !== 'share_snapshot';
  const enforcedWatermark = Boolean(descriptor.watermark?.enforced);

  useEffect(() => {
    if (!canAnnotate) {
      setAnnotationsOpen(false);
      setOpenAnnotationCount(0);
      return;
    }
    const mySeq = ++annCountSeqRef.current;
    setOpenAnnotationCount(0);
    void listDocumentAnnotations(descriptor.descriptor_id).then((res) => {
      if (annCountSeqRef.current !== mySeq) return;
      if (res.ok && typeof res.data.open_count === 'number') {
        setOpenAnnotationCount(res.data.open_count);
      } else {
        setOpenAnnotationCount(0);
      }
    });
  }, [canAnnotate, descriptor.descriptor_id, rep.version_token]);

  // Professional Office Editing state (Boundary-4 WYSIWYG Office engine; never falls back to textarea quick-edit)
  const officeEditAction = useMemo(
    () => resolveProfessionalOfficeEditAction(descriptor, { hasSessionId: Boolean(effectiveSessionId) }),
    [descriptor, effectiveSessionId],
  );
  const [docOfficeEditing, setDocOfficeEditing] = useState(false);
  const [docOfficeDirtyCount, setDocOfficeDirtyCount] = useState(0);
  const {
    xlsxEditing,
    setXlsxEditing,
    xlsxModelLoading,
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
  } = useXlsxPatch({
    descriptor,
    activeSheetIdx,
    sheetData,
    activeContextRef,
    csrfToken,
    zh,
    onDescriptorUpdated,
  });

  // Per-scopeKey spreadsheet page cache (cleared immediately on scopeKey change — P1-F)
  const sheetCacheRef = useRef<Map<string, SheetPagePayload>>(new Map());
  const prevSheetScopeRef = useRef<string>(scopeKey);

  // Full reset when switching to a DIFFERENT source file; protect active unsaved/in-flight drafts on same-source refresh (P1-16)
  useEffect(() => {
    const didResetDraft = syncOnDescriptorChange();
    if (didResetDraft) {
      setViewMode(defaultViewMode);
      setShowDiff(false);
    }
    setPreferOfficeEngine(shouldAutoOpenOfficeEngine(descriptor));
    setOfficeInitialMode((prev) =>
      activeWorkingCopy && descriptor.descriptor_id === activeWorkingCopy.descriptor.descriptor_id ? prev : 'view',
    );
    setOfficeEngineStatus({ connectionState: 'creating_session', saveState: 'idle', error: null });
    setActiveSheetIdx(0);
    setSheetOffset(0);
    setSheetRetryNonce(0);
    sheetOffsetStackRef.current = [];
    setTableFilter('');
    setSortCol(null);
    setSelectedCell(null);
    setShareOpen(false);
    setDocOfficeEditing(false);
    setDocOfficeDirtyCount(0);
    resetXlsxEditState(descriptor.office_patch?.save_modes ?? []);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scopeKey, sourceIdentity, inlineText, defaultViewMode, descriptor.office_session_url, descriptor.allow_fallback_to_pages]);

  // Fetch paginated spreadsheet resource (XLSX / ODS / CSV / TSV) with zero-flash same-scope caching
  useEffect(() => {
    const scopeChanged = prevSheetScopeRef.current !== scopeKey;
    if (scopeChanged) {
      prevSheetScopeRef.current = scopeKey;
      sheetCacheRef.current.clear();
      sheetOffsetStackRef.current = [];
      setSheetData(null);
    }
    if (!descriptor.sheets_url_template || !selection.allowRender) {
      setSheetData(null);
      return;
    }
    if (!['xlsx', 'ods', 'csv', 'tsv'].includes(fmt)) return;

    const cacheKey = `${activeSheetIdx}:${sheetOffset}`;
    const cached = sheetCacheRef.current.get(cacheKey);
    if (cached && !(cached.rows.length === 0 && cached.has_more)) {
      setSheetData(cached);
      setSheetLoading(false);
      return;
    }

    let cancelled = false;
    setSheetLoading(true);
    const sheetUrl = descriptor.sheets_url_template.replace('{sheet}', String(activeSheetIdx));
    fetchPreviewSheetByUrl(sheetUrl, {
      offset: sheetOffset,
      limit: 200,
    })
      .then((res) => {
        if (cancelled) return;
        if (res.ok) {
          if (!(res.data.rows.length === 0 && res.data.has_more)) {
            sheetCacheRef.current.set(cacheKey, res.data);
          }
          setSheetData(res.data);
        } else {
          setSheetData(null);
        }
      })
      .finally(() => {
        if (!cancelled) setSheetLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [scopeKey, descriptor.descriptor_id, descriptor.sheets_url_template, activeSheetIdx, sheetOffset, sheetRetryNonce, fmt, selection.allowRender]);

  // Manage local non-interactive image/svg+xml Blob URL so SVG gets full ProImageViewer pinch/pan/rotate
  // while remaining strictly script-free and network-free per W3C SVG-as-Image security model.
  useEffect(() => {
    setSvgImgFailed(false);
    if (fmt !== 'svg' || rep.truncated || !inlineText || !selection.allowRender) {
      setSvgBlobUrl(null);
      return undefined;
    }
    const blob = new Blob([inlineText], { type: 'image/svg+xml;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    setSvgBlobUrl(url);
    return () => {
      URL.revokeObjectURL(url);
    };
  }, [fmt, rep.truncated, inlineText, selection.allowRender, scopeKey]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(editing ? draft : inlineText);
      setCopied(true);
      toast.success(zh ? '已复制到剪贴板' : 'Copied to clipboard');
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      toast.error(zh ? '无法访问剪贴板' : 'Clipboard unavailable');
    }
  };

  const fallbackCsv = useMemo(() => {
    if ((fmt !== 'csv' && fmt !== 'tsv') || sheetData) return null;
    return parseCsvPreview(editing ? draft : inlineText, fmt === 'tsv' ? '\t' : ',');
  }, [fmt, sheetData, editing, draft, inlineText]);

  const filteredSheetRows = useMemo(() => {
    if (!sheetData) return [];
    const q = tableFilter.trim().toLowerCase();
    const base = q
      ? sheetData.rows.filter((r) => r.some((cell) => cell.display.toLowerCase().includes(q)))
      : sheetData.rows;
    if (sortCol === null) return base;
    return [...base].sort((a, b) => {
      const ca = a[sortCol];
      const cb = b[sortCol];
      const va = ca?.value;
      const vb = cb?.value;
      if (typeof va === 'number' && typeof vb === 'number') {
        return sortDir === 'asc' ? va - vb : vb - va;
      }
      const sa = (ca?.display ?? '').toLowerCase();
      const sb = (cb?.display ?? '').toLowerCase();
      return sortDir === 'asc' ? sa.localeCompare(sb) : sb.localeCompare(sa);
    });
  }, [sheetData, tableFilter, sortCol, sortDir]);

  const mdHeadings = useMemo(
    () => (fmt === 'markdown' ? extractMarkdownHeadings(editing ? draft : inlineText) : []),
    [fmt, editing, draft, inlineText],
  );

  const toggleSortCol = (colIdx: number) => {
    if (sortCol === colIdx) {
      if (sortDir === 'asc') setSortDir('desc');
      else setSortCol(null);
    } else {
      setSortCol(colIdx);
      setSortDir('asc');
    }
  };

  const handleExportCsv = () => {
    if (!sheetData || !actions.download) return;
    const csvText = buildSafeCsvContent(
      sheetData.headers,
      filteredSheetRows.map((row) => row.map((c) => c.display)),
    );
    const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${sheetData.sheet_name || descriptor.filename}.csv`;
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const isOfficeFormat = ['docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'].includes(fmt);
  const activeOfficeFrame = Boolean(
    isOfficeFormat &&
      descriptor.source.kind !== 'share_snapshot' &&
      descriptor.office_session_url &&
      preferOfficeEngine &&
      selection.allowRender,
  );
  const isAnyOfficeEditing = Boolean(
    xlsxEditing || docOfficeEditing || (activeOfficeFrame && officeInitialMode === 'edit'),
  );
  // Notify the Workspace host so full-feature Office editing automatically expands into widescreen
  // and cleanly restores split view when returning to preview or unmounting.
  const emittedOfficeEditRef = useRef(false);
  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (isAnyOfficeEditing !== emittedOfficeEditRef.current) {
      emittedOfficeEditRef.current = isAnyOfficeEditing;
      window.dispatchEvent(
        new CustomEvent('veronica:office-edit-mode', { detail: { editing: isAnyOfficeEditing } }),
      );
    }
  }, [isAnyOfficeEditing]);
  useEffect(() => {
    return () => {
      if (emittedOfficeEditRef.current && typeof window !== 'undefined') {
        emittedOfficeEditRef.current = false;
        window.dispatchEvent(
          new CustomEvent('veronica:office-edit-mode', { detail: { editing: false } }),
        );
      }
    };
  }, []);
  const canShareCurrentSource = Boolean(
    effectiveSessionId &&
      (descriptor.source.kind === 'sandbox_file' ||
        descriptor.source.kind === 'delivery_revision' ||
        descriptor.source.kind === 'snippet'),
  );

  const effectiveSessionIdRef = useRef<string>(effectiveSessionId ?? '');
  effectiveSessionIdRef.current = effectiveSessionId ?? '';
  const officeInitialModeRef = useRef<OfficeSessionMode>(officeInitialMode);
  officeInitialModeRef.current = officeInitialMode;
  const activeWorkingCopyPathRef = useRef<string | null>(activeWorkingCopy?.path ?? null);
  activeWorkingCopyPathRef.current = activeWorkingCopy?.path ?? null;
  const prevOfficeSaveStateRef = useRef(officeEngineStatus.saveState);

  // Invalidate in-flight working-copy creation/refresh whenever sessionId changes too
  useEffect(() => {
    workingCopyReqSeqRef.current += 1;
    setPreparingWorkingCopy(false);
  }, [effectiveSessionId]);

  // Notify outer host containers (e.g. ArtifactsLibraryClient modal) about active unsaved/saving state
  useEffect(() => {
    const officeDirty = activeOfficeFrame && officeInitialMode === 'edit' && officeEngineStatus.saveState === 'dirty';
    const officeSaving = activeOfficeFrame && officeInitialMode === 'edit' && officeEngineStatus.saveState === 'saving';
    const localDirty = Boolean(isDirty || (xlsxEditing && xlsxDirtyCount > 0) || (docOfficeEditing && docOfficeDirtyCount > 0));
    onUnsavedStateChange?.({
      hasUnsaved: Boolean(officeDirty || localDirty),
      isSaving: Boolean(officeSaving),
    });
  }, [
    activeOfficeFrame,
    docOfficeDirtyCount,
    docOfficeEditing,
    isDirty,
    officeEngineStatus.saveState,
    officeInitialMode,
    onUnsavedStateChange,
    xlsxDirtyCount,
    xlsxEditing,
  ]);

  const refreshActiveAfterOfficeEdit = useCallback(async () => {
    const wc = activeWorkingCopy;
    if (wc && effectiveSessionId) {
      const targetSeq = ++workingCopyReqSeqRef.current;
      const originDescId = propDescriptor.descriptor_id;
      const originSessId = effectiveSessionId;
      const targetPath = wc.path;
      const resolved = await resolvePreviewDescriptor(
        { kind: 'sandbox_file', session_id: originSessId, path: targetPath },
        { csrfToken },
      );
      if (
        !canAcceptWorkingCopyResult({
          requestSeq: targetSeq,
          currentSeq: workingCopyReqSeqRef.current,
          originDescriptorId: originDescId,
          currentDescriptorId: propDescIdRef.current,
          originSessionId: originSessId,
          currentSessionId: effectiveSessionIdRef.current,
        }) ||
        officeInitialModeRef.current === 'edit' ||
        activeWorkingCopyPathRef.current !== targetPath
      ) {
        return;
      }
      if (resolved.ok) {
        setWorkingCopyState({
          sourceDescriptorId: originDescId,
          descriptor: resolved.descriptor,
          path: targetPath,
        });
      }
      return;
    }
    void onRefreshDescriptor?.();
  }, [activeWorkingCopy, csrfToken, effectiveSessionId, onRefreshDescriptor, propDescriptor.descriptor_id]);

  const executeOfficeExit = useCallback(
    (kind: 'view' | 'present' | 'fallback_pages' | 'close') => {
      const wasEditing = officeInitialMode === 'edit';
      if (activeOfficeFrame && wasEditing && officeEngineStatus.saveState === 'saving') {
        toast.info(
          zh
            ? '文档正在保存，请等待保存确认后再切换或关闭。'
            : 'Document save is still in progress; wait for confirmation before leaving.',
        );
        return;
      }
      setPendingOfficeExit(null);
      if (kind === 'close') {
        onClose?.();
        return;
      }
      if (kind === 'fallback_pages') {
        setOfficeInitialMode('view');
        setPreferOfficeEngine(false);
        if (wasEditing) {
          void refreshActiveAfterOfficeEdit();
        }
        return;
      }
      setOfficeInitialMode(kind);
      if (wasEditing) {
        void refreshActiveAfterOfficeEdit();
      }
    },
    [activeOfficeFrame, officeEngineStatus.saveState, officeInitialMode, onClose, refreshActiveAfterOfficeEdit, zh],
  );

  const requestOfficeExit = useCallback(
    (kind: 'view' | 'present' | 'fallback_pages' | 'close') => {
      const decision = evaluateOfficeExitGuard({
        inEditMode: activeOfficeFrame && officeInitialMode === 'edit',
        saveState: officeEngineStatus.saveState,
      });
      if (decision === 'block_saving') {
        toast.info(
          zh
            ? '文档正在保存，请等待保存确认后再切换或关闭。'
            : 'Document save is still in progress; wait for confirmation before leaving.',
        );
        return;
      }
      if (decision === 'confirm_dirty') {
        setPendingOfficeExit({ kind, saveFirst: false });
        return;
      }
      executeOfficeExit(kind);
    },
    [activeOfficeFrame, executeOfficeExit, officeEngineStatus.saveState, officeInitialMode, zh],
  );

  useEffect(() => {
    const prevState = prevOfficeSaveStateRef.current;
    prevOfficeSaveStateRef.current = officeEngineStatus.saveState;
    if (!pendingOfficeExit || !pendingOfficeExit.saveFirst) return;
    if (officeEngineStatus.saveState === 'saved') {
      executeOfficeExit(pendingOfficeExit.kind);
    } else if (
      officeEngineStatus.saveState === 'dirty' &&
      (Boolean(officeEngineStatus.error) || prevState === 'saving')
    ) {
      // Unlock confirmation bar cleanly if save failed, timed out, or user edited again during save
      setPendingOfficeExit((prev) => (prev ? { ...prev, saveFirst: false } : null));
    }
  }, [executeOfficeExit, officeEngineStatus.error, officeEngineStatus.saveState, pendingOfficeExit]);

  const handleCopyDeliveryToWorkspaceAndEdit = useCallback(async () => {
    if (!effectiveSessionId || !descriptor.download_url || preparingWorkingCopy) return;
    const mySeq = ++workingCopyReqSeqRef.current;
    const originDescId = propDescriptor.descriptor_id;
    const originSessId = effectiveSessionId;
    const isFresh = () =>
      canAcceptWorkingCopyResult({
        requestSeq: mySeq,
        currentSeq: workingCopyReqSeqRef.current,
        originDescriptorId: originDescId,
        currentDescriptorId: propDescIdRef.current,
        originSessionId: originSessId,
        currentSessionId: effectiveSessionIdRef.current,
      });
    setPreparingWorkingCopy(true);
    try {
      const resp = await fetch(descriptor.download_url, { credentials: 'same-origin' });
      if (!isFresh()) return;
      if (!resp.ok) {
        toast.error(zh ? `读取原文档失败 (${resp.status})` : `Failed to load source file (${resp.status})`);
        return;
      }
      const blob = await resp.blob();
      if (!isFresh()) return;
      const rawName = descriptor.filename || `document.${fmt}`;
      const dotIdx = rawName.lastIndexOf('.');
      const stem = dotIdx > 0 ? rawName.slice(0, dotIdx) : rawName;
      const ext = dotIdx > 0 ? rawName.slice(dotIdx) : `.${fmt}`;
      const copyName = `${stem}-edit${ext}`;
      const fileObj = new File([blob], copyName, {
        type: blob.type || descriptor.representation.mime_type || 'application/octet-stream',
      });
      const uploadReceipt = await transferUpload(
        fileObj,
        async (suffix, body, method) => {
          const res = await apiJson<Record<string, unknown>>(
            `/api/tenant/agent/sessions/${encodeURIComponent(originSessId)}/uploads${suffix}`,
            {
              method: method ?? 'POST',
              csrfToken,
              headers: { [HITL_APPROVED_HEADER]: '1' },
              body: method === 'DELETE' ? undefined : body,
            },
          );
          if (!res.ok) {
            throw new Error(res.error || `upload-failed-${res.status}`);
          }
          return res.data;
        },
        isFresh,
      );
      if (!isFresh()) return;
      const uploadedPath =
        typeof uploadReceipt.path === 'string' && uploadReceipt.path.startsWith('/mnt/user-data/')
          ? uploadReceipt.path
          : '';
      if (!uploadedPath) {
        toast.error(zh ? '创建可编辑副本失败：未返回沙箱路径' : 'Failed to create editable workspace copy');
        return;
      }
      const resolved = await resolvePreviewDescriptor(
        { kind: 'sandbox_file', session_id: originSessId, path: uploadedPath },
        { csrfToken },
      );
      if (!isFresh()) return;
      if (!resolved.ok) {
        toast.error(resolved.error || (zh ? '无法打开工作区副本' : 'Failed to open editable copy'));
        return;
      }
      setWorkingCopyState({
        sourceDescriptorId: originDescId,
        descriptor: resolved.descriptor,
        path: uploadedPath,
      });
      setOfficeInitialMode('edit');
      setPreferOfficeEngine(true);
      toast.success(
        zh
          ? '已创建可编辑工作区副本（原交付物保持只读不可变）'
          : 'Opened editable workspace copy (original delivery stays immutable)',
      );
    } catch (err) {
      if (!isFresh()) return;
      toast.error(
        err instanceof Error
          ? err.message
          : zh
            ? '创建可编辑工作区副本失败'
            : 'Failed to prepare editable workspace copy',
      );
    } finally {
      if (isFresh()) {
        setPreparingWorkingCopy(false);
      }
    }
  }, [
    csrfToken,
    descriptor.download_url,
    descriptor.filename,
    descriptor.representation.mime_type,
    effectiveSessionId,
    fmt,
    preparingWorkingCopy,
    propDescriptor.descriptor_id,
    zh,
  ]);

  const handleEnterOfficeEdit = useCallback(
    () => {
      // Cancel any stale in-flight working-copy refresh before re-entering edit mode
      workingCopyReqSeqRef.current += 1;
      if (officeEditAction === 'office_engine') {
        setOfficeInitialMode('edit');
        setPreferOfficeEngine(true);
        return;
      }
      if (officeEditAction === 'copy_to_workspace_and_edit') {
        void handleCopyDeliveryToWorkspaceAndEdit();
        return;
      }
      if (officeEditAction === 'engine_unavailable') {
        toast.info(
          zh
            ? '专业 Office 编辑引擎尚未连接，请启动 Collabora / ONLYOFFICE 或在管理台预览策略中配置引擎端点。'
            : 'Professional Office editor engine is not connected. Configure Collabora or ONLYOFFICE in Admin Preview Policy.',
        );
      }
    },
    [officeEditAction, handleCopyDeliveryToWorkspaceAndEdit, zh],
  );

  const selectedCellSummary = useMemo(() => {
    if (!sheetData || !selectedCell) return null;
    const row = filteredSheetRows[selectedCell.row];
    if (!row) return null;
    const cell = row[selectedCell.col];
    if (!cell) return null;
    const colLabel = toExcelColLabel(selectedCell.col);
    const rowNum = sheetOffset + selectedCell.row + 1;
    const header = sheetData.headers[selectedCell.col] ?? colLabel;
    let numCount = 0;
    let numSum = 0;
    for (const r of filteredSheetRows) {
      const c = r[selectedCell.col];
      if (c && c.type === 'number' && typeof c.value === 'number' && Number.isFinite(c.value)) {
        numCount += 1;
        numSum += c.value;
      }
    }
    return {
      coord: `${colLabel}${rowNum}`,
      header,
      cell,
      numCount,
      numSum,
      numAvg: numCount > 0 ? numSum / numCount : 0,
    };
  }, [sheetData, filteredSheetRows, selectedCell, sheetOffset]);

  return (
    <div
      data-testid="unified-preview-host"
      data-preview-format={fmt}
      data-isolation-tier={selection.effectiveIsolationTier}
      data-renderer-id={selection.renderer.id}
      data-structured-edit={String(selection.supportsStructuredEdit)}
      className={cn(
        'flex min-h-0 flex-1 flex-col overflow-hidden bg-card text-foreground',
        !borderless && 'rounded-xl border shadow-xs',
        className,
      )}
    >
      {/* Unified Toolbar */}
      <div className={cn('flex shrink-0 flex-wrap items-center justify-between gap-1.5 border-b border-border/60 bg-muted/30 px-2.5', embedded ? 'py-1' : 'py-1.5')}>
        <div className="flex min-w-0 items-center gap-1.5">
          {leadingSlot}
          {!embedded && (
            <>
              <FormatIcon format={fmt} filename={descriptor.filename} />
              <span className="truncate font-mono text-[11px] font-medium text-foreground" title={descriptor.filename}>
                {descriptor.filename}
              </span>
            </>
          )}
          <SourceBadge source={descriptor.source} zh={zh} />
          {activeWorkingCopy && (
            <Badge
              variant="outline"
              className="h-4 gap-1 border-emerald-500/40 bg-emerald-500/10 px-1.5 text-[9.5px] font-normal text-emerald-700 dark:text-emerald-300"
              title={activeWorkingCopy.path}
            >
              {zh ? '工作区编辑副本' : 'Editable Copy'}
            </Badge>
          )}
          <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 font-mono text-[9.5px] text-muted-foreground">
            {formatByteSize(rep.byte_length)}
          </span>
          {!canStartEdit &&
            (officeEditAction === 'readonly' || officeEditAction === 'engine_unavailable') && (
            <span
              className="inline-flex shrink-0 items-center gap-0.5 rounded bg-muted px-1.5 py-0.5 text-[9.5px] text-muted-foreground"
              title={
                isOfficeFormat
                  ? officeEditAction === 'engine_unavailable'
                    ? zh
                      ? '需连接专业 Office 引擎（Collabora / ONLYOFFICE）以启用完整所见即所得编辑。'
                      : 'Connect Collabora or ONLYOFFICE in Admin Preview Policy to enable full WYSIWYG editing.'
                    : zh
                      ? '当前为只读预览模式；如需在线编辑 Office 文档，请在管理台预览策略开启对应格式的编辑权限。'
                      : 'Read-only preview mode. Enable edit permissions in Admin Preview Policy.'
                  : editCap.readonly_reason || undefined
              }
            >
              <Lock className="size-2.5" />
              {officeEditAction === 'engine_unavailable'
                ? zh
                  ? '需编辑引擎'
                  : 'Engine Required'
                : zh
                  ? '只读'
                  : 'Read-only'}
            </span>
          )}
          {activeOfficeFrame && officeEngineStatus.saveState === 'dirty' && (
            <span className="shrink-0 rounded bg-amber-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-amber-600 dark:text-amber-300">
              {zh ? '未保存' : 'Unsaved'}
            </span>
          )}
          {activeOfficeFrame && officeEngineStatus.saveState === 'saving' && (
            <span className="inline-flex shrink-0 items-center gap-1 rounded bg-muted px-1.5 py-0.5 text-[9.5px] text-muted-foreground">
              <Loader2 className="size-2.5 animate-spin" />
              {zh ? '保存中…' : 'Saving…'}
            </span>
          )}
          {activeOfficeFrame && officeEngineStatus.saveState === 'saved' && officeInitialMode === 'edit' && (
            <span className="inline-flex shrink-0 items-center gap-0.5 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-emerald-600 dark:text-emerald-300">
              <Check className="size-2.5" />
              {zh ? '已保存' : 'Saved'}
            </span>
          )}
          {activeOfficeFrame && officeEngineStatus.error && officeEngineStatus.connectionState === 'ready' && (
            <span
              className="inline-flex shrink-0 items-center gap-0.5 rounded bg-destructive/15 px-1.5 py-0.5 text-[9.5px] font-medium text-destructive"
              title={officeEngineStatus.error}
            >
              <AlertTriangle className="size-2.5" />
              {zh ? '保存异常' : 'Save Error'}
            </span>
          )}
          {activeWorkingCopy && (
            <button
              type="button"
              onClick={() => {
                if (officeInitialMode === 'edit' && (officeEngineStatus.saveState === 'dirty' || officeEngineStatus.saveState === 'saving')) {
                  toast.info(
                    zh ? '请先保存或放弃当前工作副本的更改后再返回原交付物。' : 'Save or discard working copy changes before viewing the original delivery.',
                  );
                  return;
                }
                workingCopyReqSeqRef.current += 1;
                setWorkingCopyState(null);
                setOfficeInitialMode('view');
              }}
              className="inline-flex shrink-0 cursor-pointer items-center gap-0.5 rounded border border-border/70 bg-muted/40 px-1.5 py-0.5 text-[9.5px] font-medium text-muted-foreground hover:text-foreground"
              title={zh ? '切换回只读原交付物' : 'Switch back to original immutable delivery'}
            >
              <Undo2 className="size-2.5" />
              {zh ? '原交付物' : 'Original'}
            </button>
          )}
          {(isDirty || (xlsxEditing && xlsxDirtyCount > 0) || (docOfficeEditing && docOfficeDirtyCount > 0)) && (
            <span className="shrink-0 rounded bg-amber-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-amber-600 dark:text-amber-300">
              {zh ? '未保存' : 'Unsaved'}
            </span>
          )}
          {savedNotice && (
            <span className="inline-flex shrink-0 items-center gap-0.5 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-emerald-600 dark:text-emerald-300">
              <Check className="size-2.5" />
              {savedNotice}
            </span>
          )}
        </div>

        <div className="flex max-w-full flex-wrap items-center gap-1">
          {/* Mode Switcher: Preview / Split (Markdown) / Source */}
          {hasRichView && (!rep.truncated || isStreamingDelimited) && (
            <div className="inline-flex items-center rounded-md border bg-background p-0.5">
              <button
                type="button"
                onClick={() => {
                  setViewMode('preview');
                  setShowDiff(false);
                }}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                  viewMode === 'preview' && !showDiff ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Eye className="size-2.5" />
                {zh ? '预览' : 'Preview'}
              </button>
              {fmt === 'markdown' && editing && (
                <button
                  type="button"
                  onClick={() => {
                    setViewMode('split');
                    setShowDiff(false);
                  }}
                  className={cn(
                    'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                    viewMode === 'split' && !showDiff ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <Columns2 className="size-2.5" />
                  {zh ? '分栏' : 'Split'}
                </button>
              )}
              <button
                type="button"
                onClick={() => {
                  setViewMode('source');
                  setShowDiff(false);
                }}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                  viewMode === 'source' && !showDiff ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Code2 className="size-2.5" />
                {zh ? '源码' : 'Source'}
              </button>
            </div>
          )}

          {/* Markdown TOC toggle */}
          {fmt === 'markdown' && mdHeadings.length > 0 && (
            <Button
              type="button"
              variant={showMdToc ? 'secondary' : 'outline'}
              size="xs"
              className="h-6 gap-1 px-1.5 text-[10px]"
              onClick={() => setShowMdToc((v) => !v)}
              title={zh ? '目录大纲' : 'Outline'}
            >
              <ListTree className="size-2.5" />
              {zh ? '目录' : 'TOC'}
            </Button>
          )}

          {/* Code / Text Word Wrap toggle */}
          {hasTextSource &&
            (viewMode === 'source' || editing || fmt === 'code' || fmt === 'text') &&
            !showDiff &&
            !isLargeTextWindowActive && (
            <Button
              type="button"
              variant={wordWrap === 'on' ? 'secondary' : 'outline'}
              size="icon-sm"
              className="size-6"
              onClick={() => setWordWrap((w) => (w === 'on' ? 'off' : 'on'))}
              title={zh ? '自动换行' : 'Toggle Word Wrap'}
            >
              <WrapText className="size-3" />
            </Button>
          )}

          {/* Pre-Save Diff Preview toggle while editing */}
          {editing && isDirty && (
            <Button
              type="button"
              variant={showDiff ? 'default' : 'outline'}
              size="xs"
              className="h-6 gap-1 px-2 text-[10px]"
              onClick={() => setShowDiff((d) => !d)}
            >
              <FileDiff className="size-2.5" />
              Diff
            </Button>
          )}

          {/* Edit / Save / Save As Controls */}
          {editing ? (
            <>
              {actions.edit_in_place && (
                <Button
                  type="button"
                  size="xs"
                  className="h-6 gap-1 px-2 text-[10px]"
                  disabled={saving || !isDirty || draftTooLarge || Boolean(jsonValidationError)}
                  onClick={() => void handleSaveInPlace()}
                >
                  {saving ? <Loader2 className="size-2.5 animate-spin" /> : <Save className="size-2.5" />}
                  {zh ? '保存' : 'Save'}
                </Button>
              )}
              {(actions.save_as_new_revision || actions.save_as_copy) && (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-6 gap-1 px-2 text-[10px]"
                  disabled={saving || draftTooLarge || Boolean(jsonValidationError)}
                  onClick={() => setSaveAsOpen((v) => !v)}
                >
                  <SaveAll className="size-2.5" />
                  {zh ? '另存为' : 'Save As'}
                </Button>
              )}
              <Button
                type="button"
                variant="ghost"
                size="xs"
                className="h-6 px-2 text-[10px]"
                disabled={saving}
                onClick={() => {
                  draftRevisionRef.current += 1;
                  lastSyncedDraftRevRef.current = draftRevisionRef.current;
                  setDraft(inlineText);
                  setEditing(false);
                  setShowDiff(false);
                  setConflictState(null);
                  setSaveError(null);
                  setSaveAsOpen(false);
                }}
              >
                {zh ? '取消' : 'Cancel'}
              </Button>
            </>
          ) : (
            canStartEdit ? (
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-6 gap-1 px-2 text-[10px]"
                onClick={() => {
                  draftRevisionRef.current += 1;
                  lastSyncedDraftRevRef.current = draftRevisionRef.current;
                  setDraft(inlineText);
                  setEditing(true);
                  setShowDiff(false);
                  setViewMode(fmt === 'markdown' ? 'split' : 'source');
                }}
              >
                <Pencil className="size-2.5" />
                {actions.edit_in_place
                  ? zh
                    ? '编辑'
                    : 'Edit'
                  : zh
                    ? '编辑并另存'
                    : 'Edit & Save As'}
              </Button>
            ) : activeOfficeFrame ? (
              <div className="inline-flex items-center gap-1.5">
                <div
                  data-testid="preview-office-mode-switch"
                  className="inline-flex items-center rounded-md border border-border/70 bg-background p-0.5 shadow-2xs"
                >
                  <button
                    type="button"
                    onClick={() => requestOfficeExit('view')}
                    className={cn(
                      'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                      officeInitialMode === 'view'
                        ? 'bg-primary text-primary-foreground'
                        : 'text-muted-foreground hover:text-foreground',
                    )}
                  >
                    <Eye className="size-2.5" />
                    {zh ? '预览' : 'Preview'}
                  </button>
                  {(officeEditAction === 'office_engine' || officeEditAction === 'copy_to_workspace_and_edit') && (
                    <button
                      type="button"
                      data-testid="preview-office-edit-btn"
                      disabled={preparingWorkingCopy}
                      onClick={() => handleEnterOfficeEdit()}
                      className={cn(
                        'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors disabled:opacity-60',
                        officeInitialMode === 'edit'
                          ? 'bg-primary text-primary-foreground'
                          : 'text-muted-foreground hover:text-foreground',
                      )}
                    >
                      {preparingWorkingCopy ? (
                        <Loader2 className="size-2.5 animate-spin" />
                      ) : (
                        <Pencil className="size-2.5" />
                      )}
                      {zh ? '编辑' : 'Edit'}
                    </button>
                  )}
                  {actions.present && (fmt === 'pptx' || fmt === 'odp') && (
                    <button
                      type="button"
                      onClick={() => requestOfficeExit('present')}
                      className={cn(
                        'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                        officeInitialMode === 'present'
                          ? 'bg-primary text-primary-foreground'
                          : 'text-muted-foreground hover:text-foreground',
                      )}
                    >
                      <Presentation className="size-2.5" />
                      {zh ? '放映' : 'Present'}
                    </button>
                  )}
                </div>
                {officeInitialMode === 'edit' &&
                  descriptor.office_engine_provider === 'collabora_wopi' &&
                  officeEngineStatus.connectionState === 'ready' && (
                    <Button
                      type="button"
                      variant={officeEngineStatus.saveState === 'dirty' ? 'default' : 'outline'}
                      size="xs"
                      className="h-6 gap-1 px-2 text-[10px]"
                      disabled={officeEngineStatus.saveState === 'saving'}
                      onClick={() => setOfficeSaveTriggerSeq((s) => s + 1)}
                    >
                      {officeEngineStatus.saveState === 'saving' ? (
                        <Loader2 className="size-2.5 animate-spin" />
                      ) : (
                        <Save className="size-2.5" />
                      )}
                      {zh ? '保存' : 'Save'}
                    </Button>
                  )}
              </div>
            ) : (
              (officeEditAction === 'office_engine' || officeEditAction === 'copy_to_workspace_and_edit') &&
              !isAnyOfficeEditing &&
              selection.allowRender &&
              !isAsyncJobPending &&
              !isAsyncJobTerminalError && (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  data-testid="preview-office-edit-btn"
                  className="h-6 gap-1 px-2 text-[10px]"
                  disabled={preparingWorkingCopy}
                  onClick={() => handleEnterOfficeEdit()}
                >
                  {preparingWorkingCopy ? (
                    <Loader2 className="size-2.5 animate-spin" />
                  ) : (
                    <Pencil className="size-2.5" />
                  )}
                  {zh ? '编辑' : 'Edit'}
                </Button>
              )
            )
          )}

          {canAnnotate && (
            <Button
              type="button"
              variant={annotationsOpen ? 'secondary' : 'outline'}
              size="xs"
              data-testid="preview-annotations-toggle"
              className="h-6 gap-1 px-2 text-[10px]"
              onClick={() => setAnnotationsOpen((v) => !v)}
              title={zh ? '文档批注（加密存储）' : 'Encrypted Document Annotations'}
            >
              <MessageSquareText className="size-2.5" />
              {zh ? '批注' : 'Notes'}
              {openAnnotationCount > 0 && (
                <span className="inline-flex h-3.5 min-w-3.5 items-center justify-center rounded-full bg-primary px-1 font-mono text-[9px] text-primary-foreground">
                  {openAnnotationCount}
                </span>
              )}
            </Button>
          )}

          {canShareCurrentSource && (
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-6 gap-1 px-2 text-[10px]"
              onClick={() => setShareOpen(true)}
              title={zh ? '创建受控只读分享链接' : 'Create governed read-only share link'}
            >
              <Share2 className="size-2.5" />
              {zh ? '分享' : 'Share'}
            </Button>
          )}

          {descriptor.inline_text !== null && descriptor.inline_text !== undefined && !rep.truncated && (
            <Button type="button" variant="ghost" size="icon-sm" className="size-6" onClick={() => void handleCopy()}>
              {copied ? <Check className="size-3 text-emerald-500" /> : <Copy className="size-3" />}
            </Button>
          )}

          {activeOfficeFrame && (
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-6"
              title={zh ? '全屏' : 'Fullscreen'}
              onClick={() => {
                const el = previewSurfaceRef.current;
                if (!el) return;
                if (document.fullscreenElement) {
                  void document.exitFullscreen().catch(() => undefined);
                } else {
                  void el.requestFullscreen?.().catch(() => undefined);
                }
              }}
            >
              <Maximize2 className="size-3" />
            </Button>
          )}

          {!embedded && actions.download && (
            <Button type="button" variant="outline" size="xs" className="h-6 gap-1 px-2 text-[10px]" asChild>
              <a href={descriptor.download_url} download={descriptor.filename}>
                <Download className="size-2.5" />
                {zh ? '下载' : 'Download'}
              </a>
            </Button>
          )}

          {onClose && (
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-6"
              onClick={() => {
                if (activeOfficeFrame && officeInitialMode === 'edit') {
                  requestOfficeExit('close');
                } else {
                  onClose();
                }
              }}
            >
              <X className="size-3" />
            </Button>
          )}
        </div>
      </div>

      {/* Unsaved Office edit exit confirmation bar (NEW-P1-02) */}
      {pendingOfficeExit && (
        <div
          role="alert"
          data-testid="office-unsaved-exit-bar"
          className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-amber-500/30 bg-amber-500/12 px-3 py-1.5 text-[11px] text-amber-800 dark:text-amber-200"
        >
          <div className="flex items-center gap-1.5">
            <AlertTriangle className="size-3.5 shrink-0" />
            <span>
              {zh
                ? '当前文档有尚未保存的更改，离开编辑模式前请选择操作：'
                : 'You have unsaved document changes. Choose how to proceed:'}
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <Button
              type="button"
              size="xs"
              className="h-6 px-2 text-[10px]"
              disabled={pendingOfficeExit.saveFirst || officeEngineStatus.saveState === 'saving'}
              onClick={() => {
                setPendingOfficeExit((prev) => (prev ? { ...prev, saveFirst: true } : null));
                setOfficeSaveTriggerSeq((n) => n + 1);
              }}
            >
              {pendingOfficeExit.saveFirst ? (
                <Loader2 className="size-2.5 animate-spin" />
              ) : (
                <Save className="size-2.5" />
              )}
              {zh ? '保存并继续' : 'Save & Continue'}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-6 px-2 text-[10px]"
              disabled={pendingOfficeExit.saveFirst || officeEngineStatus.saveState === 'saving'}
              onClick={() => executeOfficeExit(pendingOfficeExit.kind)}
            >
              {zh ? '放弃更改' : 'Discard'}
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="xs"
              className="h-6 px-2 text-[10px]"
              disabled={pendingOfficeExit.saveFirst || officeEngineStatus.saveState === 'saving'}
              onClick={() => setPendingOfficeExit(null)}
            >
              {zh ? '取消' : 'Cancel'}
            </Button>
          </div>
        </div>
      )}

      {/* Status & Safety Banners */}
      {rep.truncated && !isFullStreamingView && (
        <div className="flex shrink-0 items-center gap-1.5 border-b border-amber-500/25 bg-amber-500/10 px-2.5 py-1 text-[10.5px] text-amber-700 dark:text-amber-300">
          <AlertTriangle className="size-3 shrink-0" />
          <span>
            {fmt === 'html' || fmt === 'svg'
              ? zh
                ? '文件超出在线渲染上限，内容已截断并切换为只读源码展示；如需完整查看请下载原文件。'
                : 'File exceeds inline render limit; showing truncated read-only source. Download for the full file.'
              : zh
                ? '内容超出单次内联预览上限，当前仅展示前段内容（只读）；如需完整查看请下载原文件。'
                : 'Content exceeds inline preview limit; showing a read-only excerpt. Download for the full file.'}
          </span>
        </div>
      )}

      {rep.truncated && isLargeTextWindowActive && (fmt === 'html' || fmt === 'svg') && (
        <div className="flex shrink-0 items-center gap-1.5 border-b border-border/60 bg-muted/40 px-2.5 py-1 text-[10.5px] text-muted-foreground">
          <AlertTriangle className="size-3 shrink-0 text-amber-500" />
          <span>
            {zh
              ? '文件超出直接渲染上限，已切换为大文件流式源码只读查看；如需完整渲染请下载原文件。'
              : 'File exceeds direct render limit; showing full streaming source in read-only mode. Download for full rendering.'}
          </span>
        </div>
      )}

      {previewUnavailableNotice && (
        <div className="flex shrink-0 items-center gap-1.5 border-b border-amber-500/30 bg-amber-500/10 px-2.5 py-1 text-[10.5px] text-amber-700 dark:text-amber-300">
          <AlertTriangle className="size-3 shrink-0" />
          <span>{previewUnavailableNotice}</span>
        </div>
      )}

      {conflictState && (
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-destructive/30 bg-destructive/10 px-2.5 py-1.5 text-[11px] text-destructive">
          <span className="flex items-center gap-1.5">
            <AlertTriangle className="size-3.5 shrink-0" />
            {saveError}
          </span>
          <div className="flex items-center gap-1.5">
            {onRefreshDescriptor && (
              <Button
                type="button"
                size="xs"
                variant="outline"
                className="h-6 gap-1 text-[10px]"
                onClick={() => void onRefreshDescriptor()}
              >
                <RefreshCw className="size-2.5" />
                {zh ? '刷新最新' : 'Refresh Latest'}
              </Button>
            )}
            {(actions.save_as_new_revision || actions.save_as_copy) && (
              <Button
                type="button"
                size="xs"
                variant="default"
                className="h-6 gap-1 text-[10px]"
                onClick={() => setSaveAsOpen(true)}
              >
                <FolderSync className="size-2.5" />
                {zh ? '另存为副本' : 'Save As Copy'}
              </Button>
            )}
          </div>
        </div>
      )}

      {!conflictState && (saveError || jsonValidationError || draftTooLarge) && (
        <div className="flex shrink-0 items-center gap-1.5 border-b border-destructive/25 bg-destructive/10 px-2.5 py-1 text-[10.5px] text-destructive">
          <AlertTriangle className="size-3 shrink-0" />
          <span className="truncate">
            {draftTooLarge
              ? zh
                ? `编辑内容 (${formatByteSize(draftBytes)}) 超出策略上限 (${formatByteSize(editCap.max_edit_bytes)})`
                : `Draft (${formatByteSize(draftBytes)}) exceeds limit (${formatByteSize(editCap.max_edit_bytes)})`
              : jsonValidationError || saveError}
          </span>
        </div>
      )}

      {/* Save-As Sub-Bar */}
      {saveAsOpen && (
        <div className="flex shrink-0 flex-wrap items-center gap-2 border-b bg-muted/40 px-3 py-2 text-xs">
          <select
            value={saveAsMode}
            onChange={(e) => setSaveAsMode(e.target.value as SaveMode)}
            className="h-7 rounded-md border bg-background px-2 text-xs"
          >
            {actions.save_as_new_revision && (
              <option value="save_as_new_revision">{zh ? '签发新交付修订' : 'Save as New Delivery Revision'}</option>
            )}
            {actions.save_as_copy && (
              <option value="save_as_copy">{zh ? '另存为副本' : 'Save as Copy'}</option>
            )}
          </select>
          {saveAsMode === 'save_as_copy' && (
            <>
              <select
                value={saveAsTargetKind}
                onChange={(e) => setSaveAsTargetKind(e.target.value as 'sandbox_file' | 'object_storage' | 'cloud_fs')}
                className="h-7 rounded-md border bg-background px-2 text-xs"
              >
                {effectiveSessionId && (
                  <option value="sandbox_file">{zh ? '沙箱工作区' : 'Sandbox Workspace'}</option>
                )}
                {effectiveTenantId && (
                  <>
                    <option value="object_storage">{zh ? '对象存储连接' : 'Object Storage'}</option>
                    <option value="cloud_fs">{zh ? '云文件系统连接' : 'Cloud FS'}</option>
                  </>
                )}
              </select>
              {saveAsTargetKind !== 'sandbox_file' && (
                <Input
                  value={saveAsConnId}
                  onChange={(e) => setSaveAsConnId(e.target.value)}
                  placeholder={zh ? '连接 ID' : 'Connection ID'}
                  className="h-7 w-36 text-xs"
                />
              )}
              <Input
                value={saveAsPath}
                onChange={(e) => setSaveAsPath(e.target.value)}
                placeholder={zh ? '目标路径 / 对象键' : 'Target path / key'}
                className="h-7 min-w-[180px] flex-1 font-mono text-xs"
              />
            </>
          )}
          <Button type="button" size="xs" className="h-7 px-3 text-xs" disabled={saving} onClick={() => void handleSaveAsSubmit()}>
            {saving ? <Loader2 className="size-3 animate-spin" /> : zh ? '确认另存' : 'Confirm Save As'}
          </Button>
        </div>
      )}

      {/* Main Content Surface + Collapsible Workspace Annotations Drawer */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
      <div
        ref={previewSurfaceRef}
        data-testid="preview-watermark-surface"
        className="relative flex min-h-0 flex-1 flex-col overflow-hidden"
      >
      <DynamicWatermarkOverlay watermark={descriptor.watermark} />
      {isAsyncJobPending ? (
        <div
          data-testid="preview-async-conversion-progress"
          className="flex min-h-0 flex-1 flex-col items-center justify-center gap-3 p-6 text-center"
        >
          <div className="flex size-11 items-center justify-center rounded-xl border bg-muted/50">
            <Loader2 className="size-5 animate-spin text-primary" />
          </div>
          <div className="space-y-1">
            <div className="text-xs font-medium text-foreground">
              {asyncJobState === 'queued'
                ? zh
                  ? '文档已进入异步转换队列…'
                  : 'Queued for background preview conversion…'
                : zh
                  ? '正在隔离转换并生成预览页…'
                  : 'Converting document in isolated worker…'}
            </div>
            <div className="font-mono text-[10.5px] text-muted-foreground">
              {descriptor.filename} · {formatByteSize(rep.byte_length)}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-7 px-2.5 text-[11px]"
              disabled={asyncCancelling}
              onClick={() => void handleCancelAsyncJob()}
            >
              {zh ? '取消转换' : 'Cancel'}
            </Button>
            {actions.download && (
              <Button type="button" variant="outline" size="xs" className="h-7 gap-1 px-2.5 text-[11px]" asChild>
                <a href={descriptor.download_url} download={descriptor.filename}>
                  <Download className="size-3" />
                  {zh ? '直接下载' : 'Download'}
                </a>
              </Button>
            )}
          </div>
        </div>
      ) : isAsyncJobTerminalError ? (
        <div
          data-testid="preview-async-conversion-error"
          className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center"
        >
          <AlertTriangle className="size-7 text-amber-500" />
          <div className="text-xs font-medium text-foreground">
            {zh ? '文档异步转换未完成' : 'Background preview conversion did not complete'}
          </div>
          {asyncJobError && (
            <div className="font-mono text-[10.5px] text-muted-foreground">{asyncJobError}</div>
          )}
          <div className="flex items-center gap-2">
            {onRefreshDescriptor && (
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-7 gap-1 px-2.5 text-[11px]"
                onClick={() => void onRefreshDescriptor()}
              >
                <RefreshCw className="size-3" />
                {zh ? '重新解析' : 'Retry'}
              </Button>
            )}
            {actions.download && (
              <Button type="button" variant="outline" size="xs" className="h-7 gap-1 px-2.5 text-[11px]" asChild>
                <a href={descriptor.download_url} download={descriptor.filename}>
                  <Download className="size-3" />
                  {zh ? '受权下载' : 'Download'}
                </a>
              </Button>
            )}
          </div>
        </div>
      ) : !selection.allowRender ? (
        <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center">
          <AlertTriangle className="size-8 text-amber-500" />
          <div className="text-xs font-medium text-foreground">
            {zh ? '当前策略或安全检查不允许直接预览此文件' : 'Preview blocked by policy or security inspection'}
          </div>
          {descriptor.degraded_reason && (
            <div className="font-mono text-[11px] text-muted-foreground">{descriptor.degraded_reason}</div>
          )}
          {actions.download && (
            <Button type="button" variant="outline" size="xs" asChild>
              <a href={descriptor.download_url} download={descriptor.filename}>
                <Download className="size-3" />
                {zh ? '受权下载原文件' : 'Download File'}
              </a>
            </Button>
          )}
        </div>
      ) : editing && showDiff ? (
        <LineDiffPreview original={inlineText} modified={draft} zh={zh} />
      ) : activeOfficeFrame ? (
        <OfficeEngineFrame
          key={scopeKey}
          descriptor={descriptor}
          csrfToken={csrfToken}
          zh={zh}
          mode={officeInitialMode}
          onModeChange={(nextMode) => {
            if (officeInitialMode === 'edit' && nextMode !== 'edit') {
              requestOfficeExit(nextMode === 'present' ? 'present' : 'view');
              return;
            }
            setOfficeInitialMode(nextMode);
          }}
          hideChromeHeader
          saveTriggerSeq={officeSaveTriggerSeq}
          onStatusChange={setOfficeEngineStatus}
          fullscreenTargetRef={enforcedWatermark ? previewSurfaceRef : undefined}
          onFallbackToPages={
            descriptor.allow_fallback_to_pages !== false
              ? () => requestOfficeExit('fallback_pages')
              : undefined
          }
        />
      ) : isLargeTextWindowActive && descriptor.text_window_url ? (
        <LargeTextWindowViewer
          key={scopeKey}
          windowUrl={descriptor.text_window_url}
          searchUrl={descriptor.search_url}
          totalBytes={rep.byte_length}
          csrfToken={csrfToken}
          scopeKey={scopeKey}
          zh={zh}
          structureValidated={descriptor.structure_validated}
          degradedReason={descriptor.degraded_reason}
        />
      ) : hasTextSource && (viewMode === 'source' || editing) && !(fmt === 'markdown' && viewMode === 'split' && editing) ? (
        <CodeEditor
          value={editing ? draft : inlineText}
          language={monacoLang}
          readOnly={!editing}
          wordWrap={wordWrap}
          onChange={handleDraftChange}
          onSave={() => void handleSaveInPlace()}
        />
      ) : (
        dispatchPreviewRenderer<React.ReactNode>(selection, {
          monaco_code: () => (
        <CodeEditor
          value={editing ? draft : inlineText}
          language={monacoLang}
          readOnly={!editing}
          wordWrap={wordWrap}
          onChange={handleDraftChange}
          onSave={() => void handleSaveInPlace()}
        />
          ),
          markdown_view: () =>
            viewMode === 'split' && editing ? (
        <div className="grid min-h-0 flex-1 grid-cols-1 divide-y md:grid-cols-2 md:divide-x md:divide-y-0">
          <div className="flex min-h-0 flex-col">
            <CodeEditor
              value={draft}
              language="markdown"
              readOnly={false}
              wordWrap={wordWrap}
              onChange={handleDraftChange}
              onSave={() => void handleSaveInPlace()}
            />
          </div>
          <div className="min-h-0 overflow-y-auto px-4 py-3 text-[12.5px]">
            <MarkdownMessage content={draft} />
          </div>
        </div>
            ) : (
        <div className="flex min-h-0 flex-1 overflow-hidden">
          {showMdToc && mdHeadings.length > 0 && (
            <aside className="hidden w-52 shrink-0 overflow-y-auto border-r bg-muted/15 p-2.5 md:block">
              <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                {zh ? '文档目录' : 'Table of Contents'}
              </div>
              <div className="space-y-1">
                {mdHeadings.map((h, i) => (
                  <div
                    key={i}
                    style={{ paddingLeft: `${(h.level - 1) * 10}px` }}
                    className="truncate text-[11px] text-foreground/85"
                    title={h.text}
                  >
                    {h.text}
                  </div>
                ))}
              </div>
            </aside>
          )}
          <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3 text-[12.5px]">
            <MarkdownMessage content={inlineText} />
          </div>
        </div>
            ),
          html_isolated: () => (
        <div
          ref={htmlStageRef}
          className={cn(
            'relative flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden',
            fmt === 'svg' ? 'bg-background' : 'bg-white',
          )}
        >
          <div className="flex shrink-0 items-center justify-end gap-1.5 border-b border-border/60 bg-muted/30 px-2.5 py-1">
            {fmt === 'html' && selection.effectiveIsolationTier !== 'isolated_origin_iframe' && !enforcedWatermark ? (
              <div className="pointer-events-auto inline-flex items-center overflow-hidden rounded-md border border-border/70 bg-background/90 text-[10px] shadow-2xs backdrop-blur-xs">
                <button
                  type="button"
                  onClick={() => setHtmlRunMode('static')}
                  title={zh ? '严格静态沙箱预览（sandbox=""，零脚本/零外发）' : 'Strict static sandbox preview (zero scripts/network)'}
                  className={cn(
                    'inline-flex cursor-pointer items-center gap-1 px-1.5 py-0.5 transition-colors',
                    htmlRunMode === 'static'
                      ? 'bg-secondary font-medium text-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <ShieldCheck className="size-2.5 text-emerald-500" />
                  <span>{zh ? '静态' : 'Static'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setHtmlRunMode('interactive')}
                  title={zh ? '不透明源交互沙箱（allow-scripts，零同源权限，零网络外发，内存 Storage 垫片）' : 'Opaque-origin interactive sandbox (no same-origin, no network)'}
                  className={cn(
                    'inline-flex cursor-pointer items-center gap-1 border-l border-border/70 px-1.5 py-0.5 transition-colors',
                    htmlRunMode === 'interactive'
                      ? 'bg-primary/15 font-medium text-primary'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <span>{zh ? '交互' : 'Interactive'}</span>
                </button>
              </div>
            ) : (
              <span
                title={
                  selection.effectiveIsolationTier === 'isolated_origin_iframe'
                    ? zh
                      ? '独立跨站无 Cookie 隔离预览（credentialless）'
                      : 'Dedicated cross-site cookieless isolated preview'
                    : zh
                      ? '严格静态沙箱预览（sandbox=""，零脚本/零外发）'
                      : 'Strict static sandbox preview (sandbox="", zero scripts/network)'
                }
                className="pointer-events-auto inline-flex items-center gap-1 rounded-md border border-border/70 bg-background/85 px-1.5 py-0.5 text-[10px] text-muted-foreground shadow-2xs backdrop-blur-xs"
              >
                <ShieldCheck className="size-2.5 text-emerald-500" />
                <span>
                  {selection.effectiveIsolationTier === 'isolated_origin_iframe'
                    ? (zh ? '隔离预览' : 'Isolated')
                    : (zh ? '静态沙箱' : 'Static')}
                </span>
              </span>
            )}
            {fmt === 'svg' && (
              <Button
                type="button"
                variant={svgCheckerboard ? 'secondary' : 'outline'}
                size="icon-sm"
                className="pointer-events-auto size-6 bg-background/85 backdrop-blur-xs"
                onClick={() => setSvgCheckerboard((v) => !v)}
                title={zh ? '切换透明棋盘格' : 'Toggle transparency grid'}
              >
                <Grid2x2 className="size-3" />
              </Button>
            )}
            {fmt === 'html' && (
              <button
                type="button"
                onClick={() => {
                  const el = (enforcedWatermark && previewSurfaceRef.current) || htmlStageRef.current;
                  if (!el) return;
                  if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
                  else void el.requestFullscreen?.().catch(() => undefined);
                }}
                className="pointer-events-auto inline-flex cursor-pointer items-center gap-1 rounded-md border border-border/70 bg-background/85 px-1.5 py-0.5 text-[10px] text-foreground shadow-2xs backdrop-blur-xs hover:bg-accent"
              >
                <Maximize2 className="size-2.5" />
                {zh ? '全屏' : 'Fullscreen'}
              </button>
            )}
          </div>
          <div
            className="flex min-h-0 min-w-0 flex-1 flex-col"
            style={
              fmt === 'svg' && svgCheckerboard
                ? {
                    backgroundImage:
                      'linear-gradient(45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(-45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(45deg, transparent 75%, rgba(128,128,128,0.12) 75%), linear-gradient(-45deg, transparent 75%, rgba(128,128,128,0.12) 75%)',
                    backgroundSize: '16px 16px',
                    backgroundPosition: '0 0, 0 8px, 8px -8px, -8px 0px',
                  }
                : undefined
            }
          >
            {useLocalInteractiveHtml ? (
              <iframe
                key={`interactive-${scopeKey}`}
                title={descriptor.filename}
                sandbox="allow-scripts"
                referrerPolicy="no-referrer"
                allow="camera 'none'; microphone 'none'; geolocation 'none'; payment 'none'; usb 'none'"
                srcDoc={interactiveHtmlDoc}
                className="h-full min-h-[240px] min-w-0 w-full flex-1 border-0 bg-white"
              />
            ) : (
              <IsolatedPreview
                html={inlineText}
                title={descriptor.filename}
                permitted={selection.effectiveIsolationTier === 'isolated_origin_iframe'}
                scopeKey={scopeKey}
                transparentCanvas={fmt === 'svg'}
                checkerboard={fmt === 'svg' && svgCheckerboard}
                enforcedWatermark={enforcedWatermark}
              />
            )}
          </div>
        </div>
          ),
          svg_isolated: () =>
            svgBlobUrl && !svgImgFailed ? (
        <ProImageViewer
          src={svgBlobUrl}
          filename={descriptor.filename}
          byteLength={rep.byte_length}
          scopeKey={scopeKey}
          zh={zh}
          fullscreenTargetRef={enforcedWatermark ? previewSurfaceRef : undefined}
          onImageError={() => setSvgImgFailed(true)}
        />
            ) : (
        <div
          ref={htmlStageRef}
          className={cn(
            'relative flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden',
            fmt === 'svg' ? 'bg-background' : 'bg-white',
          )}
        >
          <div className="flex shrink-0 items-center justify-end gap-1.5 border-b border-border/60 bg-muted/30 px-2.5 py-1">
            {fmt === 'html' && selection.effectiveIsolationTier !== 'isolated_origin_iframe' && !enforcedWatermark ? (
              <div className="pointer-events-auto inline-flex items-center overflow-hidden rounded-md border border-border/70 bg-background/90 text-[10px] shadow-2xs backdrop-blur-xs">
                <button
                  type="button"
                  onClick={() => setHtmlRunMode('static')}
                  title={zh ? '严格静态沙箱预览（sandbox=""，零脚本/零外发）' : 'Strict static sandbox preview (zero scripts/network)'}
                  className={cn(
                    'inline-flex cursor-pointer items-center gap-1 px-1.5 py-0.5 transition-colors',
                    htmlRunMode === 'static'
                      ? 'bg-secondary font-medium text-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <ShieldCheck className="size-2.5 text-emerald-500" />
                  <span>{zh ? '静态' : 'Static'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setHtmlRunMode('interactive')}
                  title={zh ? '不透明源交互沙箱（allow-scripts，零同源权限，零网络外发，内存 Storage 垫片）' : 'Opaque-origin interactive sandbox (no same-origin, no network)'}
                  className={cn(
                    'inline-flex cursor-pointer items-center gap-1 border-l border-border/70 px-1.5 py-0.5 transition-colors',
                    htmlRunMode === 'interactive'
                      ? 'bg-primary/15 font-medium text-primary'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <span>{zh ? '交互' : 'Interactive'}</span>
                </button>
              </div>
            ) : (
              <span
                title={
                  selection.effectiveIsolationTier === 'isolated_origin_iframe'
                    ? zh
                      ? '独立跨站无 Cookie 隔离预览（credentialless）'
                      : 'Dedicated cross-site cookieless isolated preview'
                    : zh
                      ? '严格静态沙箱预览（sandbox=""，零脚本/零外发）'
                      : 'Strict static sandbox preview (sandbox="", zero scripts/network)'
                }
                className="pointer-events-auto inline-flex items-center gap-1 rounded-md border border-border/70 bg-background/85 px-1.5 py-0.5 text-[10px] text-muted-foreground shadow-2xs backdrop-blur-xs"
              >
                <ShieldCheck className="size-2.5 text-emerald-500" />
                <span>
                  {selection.effectiveIsolationTier === 'isolated_origin_iframe'
                    ? (zh ? '隔离预览' : 'Isolated')
                    : (zh ? '静态沙箱' : 'Static')}
                </span>
              </span>
            )}
            {fmt === 'svg' && (
              <Button
                type="button"
                variant={svgCheckerboard ? 'secondary' : 'outline'}
                size="icon-sm"
                className="pointer-events-auto size-6 bg-background/85 backdrop-blur-xs"
                onClick={() => setSvgCheckerboard((v) => !v)}
                title={zh ? '切换透明棋盘格' : 'Toggle transparency grid'}
              >
                <Grid2x2 className="size-3" />
              </Button>
            )}
            {fmt === 'html' && (
              <button
                type="button"
                onClick={() => {
                  const el = (enforcedWatermark && previewSurfaceRef.current) || htmlStageRef.current;
                  if (!el) return;
                  if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
                  else void el.requestFullscreen?.().catch(() => undefined);
                }}
                className="pointer-events-auto inline-flex cursor-pointer items-center gap-1 rounded-md border border-border/70 bg-background/85 px-1.5 py-0.5 text-[10px] text-foreground shadow-2xs backdrop-blur-xs hover:bg-accent"
              >
                <Maximize2 className="size-2.5" />
                {zh ? '全屏' : 'Fullscreen'}
              </button>
            )}
          </div>
          <div
            className="flex min-h-0 min-w-0 flex-1 flex-col"
            style={
              fmt === 'svg' && svgCheckerboard
                ? {
                    backgroundImage:
                      'linear-gradient(45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(-45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(45deg, transparent 75%, rgba(128,128,128,0.12) 75%), linear-gradient(-45deg, transparent 75%, rgba(128,128,128,0.12) 75%)',
                    backgroundSize: '16px 16px',
                    backgroundPosition: '0 0, 0 8px, 8px -8px, -8px 0px',
                  }
                : undefined
            }
          >
            {useLocalInteractiveHtml ? (
              <iframe
                key={`interactive-${scopeKey}`}
                title={descriptor.filename}
                sandbox="allow-scripts"
                referrerPolicy="no-referrer"
                allow="camera 'none'; microphone 'none'; geolocation 'none'; payment 'none'; usb 'none'"
                srcDoc={interactiveHtmlDoc}
                className="h-full min-h-[240px] min-w-0 w-full flex-1 border-0 bg-white"
              />
            ) : (
              <IsolatedPreview
                html={inlineText}
                title={descriptor.filename}
                permitted={selection.effectiveIsolationTier === 'isolated_origin_iframe'}
                scopeKey={scopeKey}
                transparentCanvas={fmt === 'svg'}
                checkerboard={fmt === 'svg' && svgCheckerboard}
                enforcedWatermark={enforcedWatermark}
              />
            )}
          </div>
        </div>
            ),
          structured_json_yaml: () => (
        <JsonYamlTreeViewer content={inlineText} format={fmt === 'yaml' ? 'yaml' : 'json'} zh={zh} />
          ),
          tabular_grid: () => (
        <div className="flex min-h-0 flex-1 flex-col overflow-hidden bg-background">
          {/* Top Spreadsheet Action Bar */}
          <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/25 px-2.5 py-1.5">
            <div className="flex flex-wrap items-center gap-1.5">
              <div className="relative w-44">
                <Search className="pointer-events-none absolute top-1.5 left-2 size-3 text-muted-foreground" />
                <input
                  value={tableFilter}
                  onChange={(e) => {
                    setTableFilter(e.target.value);
                    setSelectedCell(null);
                  }}
                  placeholder={zh ? '筛选单元格…' : 'Filter cells…'}
                  className="h-6 w-full rounded-md border bg-background pr-2 pl-6 text-[11px] outline-none focus:border-primary"
                />
              </div>
              <Button
                type="button"
                variant={autoFitCols ? 'secondary' : 'outline'}
                size="xs"
                className="h-6 px-2 text-[10px]"
                onClick={() => setAutoFitCols((v) => !v)}
              >
                {autoFitCols ? (zh ? '紧凑列宽' : 'Auto-fit') : zh ? '完整列宽' : 'Full Width'}
              </Button>
              {actions.download && sheetData && (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-6 gap-1 px-2 text-[10px]"
                  onClick={handleExportCsv}
                  title={
                    zh
                      ? `导出当前筛选页的 ${filteredSheetRows.length} 行 CSV`
                      : `Export current ${filteredSheetRows.length} filtered rows as CSV`
                  }
                >
                  <Download className="size-2.5" />
                  {zh ? `CSV (${filteredSheetRows.length} 行)` : `CSV (${filteredSheetRows.length} rows)`}
                </Button>
              )}
              {xlsxEditing && (
                <>
                  <Badge variant="secondary" className="h-5 gap-1 px-1.5 text-[9.5px] font-medium">
                    <Pencil className="size-2.5" />
                    {zh ? '表格编辑' : 'Editing'}
                  </Badge>
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    className="h-6 gap-1 px-2 text-[10px]"
                    disabled={xlsxSaving || xlsxUndoCount === 0}
                    onClick={handleUndoXlsxEdit}
                    title={zh ? '撤销上一步单元格修改 (⌘Z)' : 'Undo last cell edit (⌘Z)'}
                  >
                    <Undo2 className="size-2.5" />
                    {zh ? '撤销' : 'Undo'}
                  </Button>
                  {descriptor.office_patch && descriptor.office_patch.save_modes.length > 1 && (
                    <select
                      aria-label={zh ? '保存模式' : 'Save mode'}
                      disabled={xlsxSaving}
                      value={xlsxSaveMode}
                      onChange={(e) => setXlsxSaveMode(e.target.value as SaveMode)}
                      className="h-6 cursor-pointer rounded-md border border-input bg-background px-2 text-[10px] text-foreground shadow-xs outline-none focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[2px]"
                    >
                      {descriptor.office_patch.save_modes.map((m) => (
                        <option key={m} value={m}>
                          {m === 'in_place_overwrite'
                            ? zh
                              ? '覆盖原文件'
                              : 'Overwrite'
                            : m === 'save_as_copy'
                              ? zh
                                ? '另存副本'
                                : 'Save as Copy'
                              : zh
                                ? '新修订版'
                                : 'New Revision'}
                        </option>
                      ))}
                    </select>
                  )}
                  <Button
                    type="button"
                    size="xs"
                    className="h-6 gap-1 px-2.5 text-[10px]"
                    disabled={xlsxSaving || xlsxDirtyCount === 0}
                    onClick={() => void handleSaveXlsxPatch()}
                    title={zh ? '保存修改 (⌘S)' : 'Save changes (⌘S)'}
                  >
                    {xlsxSaving ? <Loader2 className="size-2.5 animate-spin" /> : <Save className="size-2.5" />}
                    {xlsxDirtyCount > 0
                      ? zh
                        ? `保存 (${xlsxDirtyCount})`
                        : `Save (${xlsxDirtyCount})`
                      : zh
                        ? '保存'
                        : 'Save'}
                  </Button>
                  {xlsxConfirmDiscard ? (
                    <div className="inline-flex items-center gap-1 rounded-md border border-destructive/30 bg-destructive/10 px-1.5 py-0.5 text-[10px]">
                      <span className="text-destructive">{zh ? '放弃修改？' : 'Discard?'}</span>
                      <Button
                        type="button"
                        variant="destructive"
                        size="xs"
                        className="h-5 px-1.5 text-[9.5px]"
                        onClick={() => {
                          setXlsxEditHistory(createEmptyXlsxEditHistory());
                          setXlsxInlineCell(null);
                          xlsxInlineSnapshotRef.current = null;
                          xlsxFormulaSnapshotRef.current = null;
                          setXlsxConfirmDiscard(false);
                          setXlsxEditing(false);
                        }}
                      >
                        {zh ? '确认' : 'Discard'}
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="xs"
                        className="h-5 px-1.5 text-[9.5px]"
                        onClick={() => setXlsxConfirmDiscard(false)}
                      >
                        {zh ? '继续编辑' : 'Keep'}
                      </Button>
                    </div>
                  ) : (
                    <Button
                      type="button"
                      variant="ghost"
                      size="xs"
                      className="h-6 px-2 text-[10px]"
                      disabled={xlsxSaving}
                      onClick={() => {
                        if (xlsxDirtyCount > 0) {
                          setXlsxConfirmDiscard(true);
                          return;
                        }
                        setXlsxEditHistory(createEmptyXlsxEditHistory());
                        setXlsxInlineCell(null);
                        xlsxInlineSnapshotRef.current = null;
                        xlsxFormulaSnapshotRef.current = null;
                        setXlsxEditing(false);
                      }}
                    >
                      {zh ? '退出编辑' : 'Exit Edit'}
                    </Button>
                  )}
                </>
              )}
              {sheetData?.has_formulas && (
                <Badge variant="outline" className="h-5 text-[9.5px]">
                  {zh ? '公式展示缓存值' : 'Cached formula values'}
                </Badge>
              )}
            </div>
            {sheetData && (
              <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
                {sheetOffset + 1}–{Math.min(sheetOffset + sheetData.rows.length, sheetData.total_rows)} / {sheetData.total_rows} {zh ? '行' : 'rows'} · {sheetData.headers.length} {zh ? '列' : 'cols'}
              </span>
            )}
          </div>

          {/* Excel-style Formula / Inspector Bar */}
          {(sheetData || (xlsxEditing && activeXlsxEditSheet)) && (() => {
            if (xlsxEditing && activeXlsxEditSheet) {
              const realCellRef = selectedEditCell
                ? `${toExcelColLabel(selectedEditCell.col - 1)}${selectedEditCell.row}`
                : null;
              const ooxmlCell = realCellRef ? activeXlsxCellMap.get(realCellRef) : undefined;
              const isSlave = selectedEditCell ? isMergedSlaveCell(selectedEditCell.row, selectedEditCell.col) : false;
              const canEditSelectedCell = Boolean(
                realCellRef && !isSlave && (ooxmlCell ? ooxmlCell.editable : true),
              );
              const pendingKey = realCellRef ? `${activeXlsxEditSheet.sheet_r_id}:${realCellRef}` : '';
              const pendingDraft = pendingKey ? xlsxPendingEdits[pendingKey] : undefined;
              const currentValueType: XlsxEditableValueType = pendingDraft
                ? pendingDraft.valueType
                : resolveInitialXlsxCellType(ooxmlCell);
              const currentInputVal = pendingDraft
                ? pendingDraft.rawInput
                : ooxmlCell
                  ? ooxmlCell.display
                  : '';
              const showPrecisionWarn =
                currentValueType === 'number' && exceedsExcelNumericPrecision(currentInputVal);
              return (
                <div className="flex shrink-0 flex-wrap items-center gap-2 border-b border-border/60 bg-muted/20 px-2.5 py-1.5 text-[11px]">
                  <span className="inline-flex h-6 min-w-12 items-center justify-center rounded-md border border-input bg-background px-2 font-mono text-[10.5px] font-semibold text-foreground shadow-xs">
                    {realCellRef || 'A1'}
                  </span>
                  {realCellRef && canEditSelectedCell && (
                    <select
                      aria-label={`Cell type ${realCellRef}`}
                      disabled={xlsxSaving}
                      value={currentValueType}
                      onChange={(e) => {
                        const nextType = e.target.value as XlsxEditableValueType;
                        recordXlsxCellDraft(
                          activeXlsxEditSheet.sheet_r_id,
                          realCellRef,
                          nextType === 'empty' ? '' : currentInputVal,
                          ooxmlCell,
                          nextType,
                          true,
                        );
                      }}
                      className="h-6 cursor-pointer rounded-md border border-input bg-background px-1.5 text-[10.5px] text-foreground shadow-xs outline-none focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[2px]"
                    >
                      <option value="string">{zh ? '文本' : 'Text'}</option>
                      <option value="number">{zh ? '数字' : 'Number'}</option>
                      <option value="boolean">{zh ? '布尔' : 'Boolean'}</option>
                      <option value="empty">{zh ? '清空' : 'Empty'}</option>
                    </select>
                  )}
                  <span className="select-none font-serif text-xs italic text-muted-foreground">fx</span>
                  <div className="flex min-w-0 flex-1 items-center gap-2 overflow-hidden rounded-md border border-input bg-background px-2 py-0.5 shadow-xs focus-within:border-ring focus-within:ring-ring/50 focus-within:ring-[2px]">
                    {realCellRef ? (
                      canEditSelectedCell ? (
                        <input
                          aria-label={`Edit cell ${realCellRef}`}
                          disabled={xlsxSaving || currentValueType === 'empty'}
                          placeholder={
                            currentValueType === 'empty'
                              ? zh
                                ? '（将清空单元格）'
                                : '(will clear cell)'
                              : currentValueType === 'boolean'
                                ? 'TRUE / FALSE'
                                : zh
                                  ? '输入单元格内容…'
                                  : 'Enter cell value…'
                          }
                          value={currentInputVal}
                          onFocus={() => {
                            const curHistory = xlsxEditHistoryRef.current;
                            xlsxFormulaSnapshotRef.current = {
                              key: pendingKey,
                              present: { ...curHistory.present },
                              pastLength: curHistory.past.length,
                              pushedUndo: false,
                            };
                          }}
                          onBlur={() => {
                            xlsxFormulaSnapshotRef.current = null;
                          }}
                          onChange={(e) => {
                            const snap = xlsxFormulaSnapshotRef.current;
                            const shouldPush = Boolean(snap && snap.key === pendingKey && !snap.pushedUndo);
                            if (snap && snap.key === pendingKey && !snap.pushedUndo) {
                              snap.pushedUndo = true;
                            }
                            recordXlsxCellDraft(
                              activeXlsxEditSheet.sheet_r_id,
                              realCellRef,
                              e.target.value,
                              ooxmlCell,
                              currentValueType,
                              shouldPush,
                            );
                          }}
                          onKeyDown={(e) => {
                            if (e.nativeEvent.isComposing || e.key === 'Process' || e.keyCode === 229) return;
                            if (e.key === 'Escape') {
                              e.preventDefault();
                              const snap = xlsxFormulaSnapshotRef.current;
                              if (snap && snap.key === pendingKey) {
                                setXlsxEditHistory((prev) =>
                                  cancelXlsxCellEditSession(prev, snap.present, snap.pastLength),
                                );
                              }
                              xlsxFormulaSnapshotRef.current = null;
                              (e.currentTarget as HTMLInputElement).blur();
                              xlsxGridRef.current?.focus();
                              return;
                            }
                            if (e.key === 'Enter') {
                              e.preventDefault();
                              xlsxFormulaSnapshotRef.current = null;
                              const totalRows = Math.min(Math.max(activeXlsxEditSheet.max_row, 1), 500);
                              const totalCols = Math.min(Math.max(activeXlsxEditSheet.max_col, 1), 50);
                              setSelectedEditCell((cur) =>
                                moveSpreadsheetSelection(cur, 'enter', { maxRow: totalRows, maxCol: totalCols }),
                              );
                              xlsxGridRef.current?.focus();
                            }
                          }}
                          className="h-5 min-w-0 flex-1 bg-transparent font-mono text-[11px] text-foreground outline-none disabled:opacity-60"
                        />
                      ) : (
                        <>
                          <span className="truncate font-mono text-[11px] text-muted-foreground">
                            {ooxmlCell?.formula ? `${ooxmlCell.formula}  →  ${ooxmlCell.display}` : ooxmlCell?.display || '—'}
                          </span>
                          <span className="ml-auto inline-flex shrink-0 items-center gap-1 rounded bg-muted px-1.5 py-0.5 text-[9.5px] text-muted-foreground">
                            <Lock className="size-2.5" />
                            {zh ? '公式/合并单元格受保护' : 'Formula/Merged protected'}
                          </span>
                        </>
                      )
                    ) : (
                      <span className="truncate text-[10.5px] text-muted-foreground">
                        {zh
                          ? '方向键 / Tab 导航，Enter / F2 或直接输入编辑，⌘Z 撤销，⌘S 保存'
                          : 'Arrows / Tab to navigate, Enter / F2 or type to edit, ⌘Z undo, ⌘S save'}
                      </span>
                    )}
                  </div>
                  {pendingDraft && pendingKey && (
                    <Button
                      type="button"
                      variant="ghost"
                      size="xs"
                      className="h-6 gap-1 px-1.5 text-[10px] text-muted-foreground hover:text-foreground"
                      onClick={() => revertXlsxCell(pendingKey)}
                      title={zh ? '还原该单元格' : 'Revert cell'}
                    >
                      <RotateCcw className="size-2.5" />
                      {zh ? '还原' : 'Revert'}
                    </Button>
                  )}
                  {showPrecisionWarn && (
                    <span className="shrink-0 rounded-md border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[9.5px] text-amber-700 dark:text-amber-300">
                      {zh
                        ? 'Excel 数值最多保留 15 位有效数字，超长编号请改用「文本」'
                        : 'Excel numbers keep 15 significant digits; use Text for long IDs'}
                    </span>
                  )}
                </div>
              );
            }
            return (
              <div className="flex shrink-0 items-center gap-2 border-b bg-muted/10 px-2.5 py-1 text-[11px]">
                <span className="inline-flex h-5 min-w-12 items-center justify-center rounded border bg-background px-1.5 font-mono text-[10.5px] font-semibold text-foreground">
                  {selectedCellSummary ? selectedCellSummary.coord : 'A1'}
                </span>
                <span className="select-none font-serif text-xs italic text-muted-foreground">fx</span>
                <div className="flex min-w-0 flex-1 items-center gap-2 overflow-hidden rounded border bg-background/80 px-2 py-0.5">
                  {selectedCellSummary ? (
                    <>
                      <span className="shrink-0 rounded bg-muted px-1 py-0.5 font-mono text-[9.5px] text-muted-foreground">
                        {selectedCellSummary.header}
                      </span>
                      <span className="truncate font-mono text-[11px] text-foreground" title={selectedCellSummary.cell.display}>
                        {selectedCellSummary.cell.type === 'null' ? '∅' : selectedCellSummary.cell.display}
                      </span>
                    </>
                  ) : (
                    <span className="truncate text-[10.5px] text-muted-foreground">
                      {zh ? '点击任意单元格查看完整值与列统计' : 'Click any cell to inspect value & column summary'}
                    </span>
                  )}
                </div>
                {selectedCellSummary && selectedCellSummary.cell.type !== 'null' && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="xs"
                    className="h-5 gap-1 px-1.5 text-[10px]"
                    onClick={() => {
                      void navigator.clipboard?.writeText(selectedCellSummary.cell.display).then(() => {
                        toast.success(zh ? `已复制单元格 ${selectedCellSummary.coord}` : `Copied ${selectedCellSummary.coord}`);
                      });
                    }}
                  >
                    <Copy className="size-2.5" />
                    {zh ? '复制' : 'Copy'}
                  </Button>
                )}
              </div>
            );
          })()}

          {/* Spreadsheet Grid */}
          <div
            ref={xlsxGridRef}
            tabIndex={xlsxEditing ? 0 : undefined}
            onKeyDown={(e) => {
              if (!xlsxEditing || !activeXlsxEditSheet || xlsxSaving || xlsxInlineCell) return;
              if (e.nativeEvent.isComposing || e.key === 'Process' || e.keyCode === 229) return;
              const target = e.target as HTMLElement | null;
              if (target && (target.tagName === 'INPUT' || target.tagName === 'SELECT' || target.tagName === 'TEXTAREA')) {
                return;
              }
              const totalRows = Math.min(Math.max(activeXlsxEditSheet.max_row, 1), 500);
              const totalCols = Math.min(Math.max(activeXlsxEditSheet.max_col, 1), 50);
              const bounds = { maxRow: totalRows, maxCol: totalCols };
              if (e.key === 'ArrowUp' || e.key === 'ArrowDown' || e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
                e.preventDefault();
                const dir =
                  e.key === 'ArrowUp'
                    ? 'up'
                    : e.key === 'ArrowDown'
                      ? 'down'
                      : e.key === 'ArrowLeft'
                        ? 'left'
                        : 'right';
                setSelectedEditCell((cur) => moveSpreadsheetSelection(cur, dir, bounds));
                return;
              }
              if (e.key === 'Tab') {
                e.preventDefault();
                setSelectedEditCell((cur) =>
                  moveSpreadsheetSelection(cur, e.shiftKey ? 'shift-tab' : 'tab', bounds),
                );
                return;
              }
              const cur = selectedEditCell ?? { row: 1, col: 1 };
              const ref = `${toExcelColLabel(cur.col - 1)}${cur.row}`;
              const ooxmlCell = activeXlsxCellMap.get(ref);
              const isSlave = isMergedSlaveCell(cur.row, cur.col);
              const cellEditable = !isSlave && (ooxmlCell ? ooxmlCell.editable : true);
              if (!cellEditable) return;
              if (e.key === 'Enter' || e.key === 'F2') {
                e.preventDefault();
                setSelectedEditCell(cur);
                beginXlsxInlineEdit(activeXlsxEditSheet.sheet_r_id, ref, undefined, ooxmlCell);
                return;
              }
              if (e.key === 'Delete' || e.key === 'Backspace') {
                e.preventDefault();
                recordXlsxCellDraft(activeXlsxEditSheet.sheet_r_id, ref, '', ooxmlCell, 'empty', true);
                return;
              }
              if (e.key.length === 1 && !e.metaKey && !e.ctrlKey && !e.altKey) {
                e.preventDefault();
                setSelectedEditCell(cur);
                beginXlsxInlineEdit(activeXlsxEditSheet.sheet_r_id, ref, e.key, ooxmlCell);
              }
            }}
            className="min-h-0 flex-1 overflow-auto outline-none"
          >
            {xlsxEditing && activeXlsxEditSheet ? (() => {
              const totalRows = Math.min(Math.max(activeXlsxEditSheet.max_row, 1), 500);
              const totalCols = Math.min(Math.max(activeXlsxEditSheet.max_col, 1), 50);
              return (
                <table data-testid="xlsx-authoritative-edit-grid" className="w-full border-collapse text-left font-mono text-[11px]">
                  <thead className="sticky top-0 z-10 bg-muted/95 text-[10px] text-muted-foreground">
                    <tr>
                      <th className="sticky left-0 z-20 w-10 border-r border-b bg-muted px-1.5 py-1 text-center font-normal">
                        #
                      </th>
                      {Array.from({ length: totalCols }, (_, ci) => (
                        <th
                          key={ci}
                          className={cn(
                            'border-r border-b px-2 py-1 text-center font-medium select-none',
                            selectedEditCell?.col === ci + 1 && 'bg-primary/15 text-primary',
                          )}
                        >
                          {toExcelColLabel(ci)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Array.from({ length: totalRows }, (_, ri) => {
                      const row1 = ri + 1;
                      const isRowSel = selectedEditCell?.row === row1;
                      return (
                        <tr
                          key={row1}
                          className={cn(
                            'border-b transition-colors',
                            row1 === 1 ? 'bg-muted/45 font-semibold' : 'even:bg-muted/15 hover:bg-muted/35',
                            isRowSel && 'bg-primary/5',
                          )}
                        >
                          <td
                            className={cn(
                              'sticky left-0 z-[5] border-r bg-muted/60 px-2 py-1 text-right text-[10px] tabular-nums text-muted-foreground select-none',
                              isRowSel && 'bg-primary/15 font-semibold text-primary',
                            )}
                          >
                            {row1}
                          </td>
                          {Array.from({ length: totalCols }, (_, ci) => {
                            const col1 = ci + 1;
                            const ref = `${toExcelColLabel(ci)}${row1}`;
                            const ooxmlCell = activeXlsxCellMap.get(ref);
                            const isSlave = isMergedSlaveCell(row1, col1);
                            const cellEditable = !isSlave && (ooxmlCell ? ooxmlCell.editable : true);
                            const pendingKey = `${activeXlsxEditSheet.sheet_r_id}:${ref}`;
                            const pendingEdit = xlsxPendingEdits[pendingKey];
                            const isSelected = selectedEditCell?.row === row1 && selectedEditCell?.col === col1;
                            const isInline = xlsxInlineCell === pendingKey && cellEditable && !xlsxSaving;
                            return (
                              <td
                                key={col1}
                                onClick={() => {
                                  setSelectedEditCell({ row: row1, col: col1 });
                                  xlsxGridRef.current?.focus();
                                }}
                                onDoubleClick={() => {
                                  if (xlsxSaving || !cellEditable) return;
                                  setSelectedEditCell({ row: row1, col: col1 });
                                  beginXlsxInlineEdit(activeXlsxEditSheet.sheet_r_id, ref, undefined, ooxmlCell);
                                }}
                                className={cn(
                                  'border-r px-2.5 py-1 transition-colors',
                                  cellEditable ? 'cursor-cell' : 'cursor-not-allowed bg-muted/30 text-muted-foreground',
                                  autoFitCols ? 'max-w-64 truncate' : 'whitespace-nowrap',
                                  ooxmlCell?.raw_type === 'number' && !pendingEdit && 'text-right tabular-nums text-sky-700 dark:text-sky-300',
                                  pendingEdit && 'bg-primary/[0.06] font-medium text-foreground ring-1 ring-inset ring-amber-500/45',
                                  isSelected && 'bg-primary/10 ring-2 ring-inset ring-primary',
                                )}
                                title={pendingEdit ? pendingEdit.rawInput : ooxmlCell?.formula || ooxmlCell?.display || ''}
                              >
                                {isInline ? (
                                  <input
                                    autoFocus
                                    disabled={xlsxSaving}
                                    value={pendingEdit ? pendingEdit.rawInput : ooxmlCell ? ooxmlCell.display : ''}
                                    onChange={(e) => {
                                      const snap = xlsxInlineSnapshotRef.current;
                                      const shouldPush = Boolean(snap && !snap.pushedUndo);
                                      if (snap && !snap.pushedUndo) {
                                        snap.pushedUndo = true;
                                      }
                                      recordXlsxCellDraft(
                                        activeXlsxEditSheet.sheet_r_id,
                                        ref,
                                        e.target.value,
                                        ooxmlCell,
                                        undefined,
                                        shouldPush,
                                      );
                                    }}
                                    onBlur={() => {
                                      xlsxInlineSnapshotRef.current = null;
                                      setXlsxInlineCell(null);
                                    }}
                                    onKeyDown={(e) => {
                                      if (e.nativeEvent.isComposing || e.key === 'Process' || e.keyCode === 229) return;
                                      if (e.key === 'Escape') {
                                        e.preventDefault();
                                        cancelXlsxInlineEdit();
                                      } else if (e.key === 'Enter') {
                                        e.preventDefault();
                                        xlsxInlineSnapshotRef.current = null;
                                        setXlsxInlineCell(null);
                                        setSelectedEditCell((cur) =>
                                          moveSpreadsheetSelection(cur, 'enter', { maxRow: totalRows, maxCol: totalCols }),
                                        );
                                        xlsxGridRef.current?.focus();
                                      } else if (e.key === 'Tab') {
                                        e.preventDefault();
                                        xlsxInlineSnapshotRef.current = null;
                                        setXlsxInlineCell(null);
                                        setSelectedEditCell((cur) =>
                                          moveSpreadsheetSelection(cur, e.shiftKey ? 'shift-tab' : 'tab', {
                                            maxRow: totalRows,
                                            maxCol: totalCols,
                                          }),
                                        );
                                        xlsxGridRef.current?.focus();
                                      }
                                    }}
                                    className="w-full min-w-16 bg-background px-1 font-mono text-[11px] text-foreground outline-none"
                                  />
                                ) : pendingEdit ? (
                                  <span className="inline-flex items-center gap-1.5">
                                    <span className="size-1.5 shrink-0 rounded-full bg-amber-500" />
                                    <span>{pendingEdit.valueType === 'empty' ? '∅' : pendingEdit.rawInput || '—'}</span>
                                  </span>
                                ) : ooxmlCell?.raw_type === 'formula' ? (
                                  <span className="inline-flex items-center gap-1">
                                    <span className="font-serif text-[10px] italic text-amber-500">fx</span>
                                    <span>{ooxmlCell.display || ooxmlCell.formula}</span>
                                  </span>
                                ) : ooxmlCell?.raw_type === 'boolean' ? (
                                  <span className="inline-flex rounded bg-emerald-500/15 px-1.5 py-0.2 text-[10px] font-semibold text-emerald-700 dark:text-emerald-300">
                                    {ooxmlCell.display.toUpperCase()}
                                  </span>
                                ) : (
                                  ooxmlCell?.display || ''
                                )}
                              </td>
                            );
                          })}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              );
            })() : sheetLoading && !sheetData ? (
              <div className="flex h-full items-center justify-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-4 animate-spin" />
                {zh ? '加载工作表…' : 'Loading sheet…'}
              </div>
            ) : sheetData ? (
              <table className={cn('w-full border-collapse text-left font-mono text-[11px] transition-opacity', sheetLoading && 'opacity-60')}>
                <thead className="sticky top-0 z-10">
                  {/* Excel A/B/C column letter strip */}
                  <tr className="bg-muted/95 text-[10px] text-muted-foreground">
                    <th className="sticky left-0 z-20 w-10 border-r border-b bg-muted px-1.5 py-0.5 text-center font-normal">
                      #
                    </th>
                    {sheetData.headers.map((_, i) => (
                      <th
                        key={`col-${i}`}
                        className={cn(
                          'border-r border-b px-2 py-0.5 text-center font-medium select-none',
                          selectedCell?.col === i && 'bg-primary/15 text-primary',
                        )}
                      >
                        {toExcelColLabel(i)}
                      </th>
                    ))}
                  </tr>
                  {/* Dataset Column Headers */}
                  <tr className="bg-muted/70 backdrop-blur-xs">
                    <th className="sticky left-0 z-20 w-10 border-r border-b bg-muted/95 px-2 py-1.5 text-right text-[10px] font-normal text-muted-foreground">
                      0
                    </th>
                    {sheetData.headers.map((h, i) => (
                      <th
                        key={i}
                        className={cn(
                          'border-r border-b px-2.5 py-1.5 font-sans text-[11px] font-semibold text-foreground',
                          autoFitCols && 'max-w-56',
                          selectedCell?.col === i && 'bg-primary/10',
                        )}
                      >
                        <button
                          type="button"
                          onClick={() => toggleSortCol(i)}
                          className="flex w-full cursor-pointer items-center justify-between gap-1 text-left"
                        >
                          <span className={cn(autoFitCols && 'truncate')}>{h}</span>
                          {sortCol === i ? (
                            sortDir === 'asc' ? (
                              <ArrowUp className="size-2.5 shrink-0 text-primary" />
                            ) : (
                              <ArrowDown className="size-2.5 shrink-0 text-primary" />
                            )
                          ) : (
                            <ArrowUpDown className="size-2.5 shrink-0 opacity-35" />
                          )}
                        </button>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredSheetRows.map((row, rIdx) => {
                    const isRowSelected = selectedCell?.row === rIdx;
                    return (
                      <tr
                        key={rIdx}
                        className={cn(
                          'border-b transition-colors even:bg-muted/15 hover:bg-muted/40',
                          isRowSelected && 'bg-primary/5',
                        )}
                      >
                        <td
                          className={cn(
                            'sticky left-0 z-[5] border-r bg-muted/60 px-2 py-1 text-right text-[10px] tabular-nums text-muted-foreground select-none',
                            isRowSelected && 'bg-primary/15 font-semibold text-primary',
                          )}
                        >
                          {sheetOffset + rIdx + 1}
                        </td>
                        {row.map((cell, cIdx) => {
                          const isSelected = selectedCell?.row === rIdx && selectedCell?.col === cIdx;
                          return (
                            <td
                              key={cIdx}
                              onClick={() => setSelectedCell({ row: rIdx, col: cIdx })}
                              onDoubleClick={() => {
                                if (officeEditAction === 'office_engine' || officeEditAction === 'copy_to_workspace_and_edit') {
                                  handleEnterOfficeEdit();
                                }
                              }}
                              className={cn(
                                'cursor-cell border-r px-2.5 py-1 transition-colors',
                                autoFitCols ? 'max-w-64 truncate' : 'whitespace-nowrap',
                                cell.type === 'number' && 'text-right font-medium tabular-nums text-sky-700 dark:text-sky-300',
                                cell.type === 'date' && 'tabular-nums text-violet-700 dark:text-violet-300',
                                cell.type === 'error' && 'bg-destructive/10 font-semibold text-destructive',
                                cell.type === 'null' && 'text-muted-foreground/45',
                                isSelected && 'bg-primary/10 ring-2 ring-inset ring-primary',
                              )}
                              title={cell.display}
                            >
                              {cell.type === 'null' ? (
                                '—'
                              ) : cell.type === 'boolean' ? (
                                <span
                                  className={cn(
                                    'inline-flex rounded px-1.5 py-0.2 text-[10px] font-semibold',
                                    cell.value
                                      ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                                      : 'bg-zinc-500/15 text-zinc-600 dark:text-zinc-300',
                                  )}
                                >
                                  {cell.display.toUpperCase()}
                                </span>
                              ) : (
                                cell.display
                              )}
                            </td>
                          );
                        })}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            ) : fallbackCsv ? (
              <table className="w-full border-collapse text-left font-mono text-[11px]">
                <thead className="sticky top-0 bg-muted/95">
                  <tr>
                    <th className="w-9 border-r border-b px-2 py-1 text-right text-[10px] font-normal text-muted-foreground">#</th>
                    {fallbackCsv.headers.map((h, i) => (
                      <th key={i} className="border-r border-b px-2.5 py-1 font-semibold">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {fallbackCsv.rows.map((r, ri) => (
                    <tr key={ri} className="border-b even:bg-muted/15">
                      <td className="border-r px-2 py-1 text-right text-[10px] text-muted-foreground">{ri + 1}</td>
                      {r.map((c, ci) => (
                        <td key={ci} className="border-r px-2.5 py-1">{c}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
          </div>

          {/* Excel-style Bottom Sheet Tabs + Numeric Column Stats + Pagination */}
          <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t bg-muted/30 px-2 py-1 text-[11px]">
            <div className="flex items-center gap-1 overflow-x-auto">
              {(rep.sheet_names.length > 0 ? rep.sheet_names : [zh ? '默认工作表' : 'Sheet1']).map((sname, idx) => (
                <button
                  key={`${sname}-${idx}`}
                  type="button"
                  onClick={() => {
                    setActiveSheetIdx(idx);
                    setSheetOffset(0);
                    setSheetRetryNonce(0);
                    sheetOffsetStackRef.current = [];
                    setSortCol(null);
                    setSelectedCell(null);
                    setXlsxInlineCell(null);
                    xlsxInlineSnapshotRef.current = null;
                    xlsxFormulaSnapshotRef.current = null;
                    if (xlsxEditing) {
                      setSelectedEditCell({ row: 1, col: 1 });
                    }
                  }}
                  className={cn(
                    'cursor-pointer rounded-t-md border-b-2 px-2.5 py-0.5 text-[11px] font-medium whitespace-nowrap transition-colors',
                    activeSheetIdx === idx
                      ? 'border-emerald-600 bg-background text-emerald-700 shadow-xs dark:border-emerald-400 dark:text-emerald-300'
                      : 'border-transparent text-muted-foreground hover:bg-muted hover:text-foreground',
                  )}
                >
                  {sname}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-3 text-[10.5px] text-muted-foreground">
              {selectedCellSummary && selectedCellSummary.numCount > 0 && (
                <div className="hidden items-center gap-2.5 font-mono tabular-nums sm:flex">
                  <span>
                    {zh ? '列求和' : 'Sum'}:{' '}
                    <strong className="text-foreground">
                      {selectedCellSummary.numSum.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                    </strong>
                  </span>
                  <span>
                    {zh ? '均值' : 'Avg'}:{' '}
                    <strong className="text-foreground">
                      {selectedCellSummary.numAvg.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                    </strong>
                  </span>
                  <span>
                    {zh ? '数值项' : 'Num'}: <strong className="text-foreground">{selectedCellSummary.numCount}</strong>
                  </span>
                </div>
              )}
              {sheetData && (sheetOffset > 0 || sheetData.total_rows > sheetData.limit || sheetData.has_more) && (
                <div className="flex items-center gap-1.5">
                  <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
                    {sheetData.total_rows_exact === false
                      ? zh
                        ? `已索引 ${sheetData.total_rows}+ 行`
                        : `Indexed ${sheetData.total_rows}+ rows`
                      : zh
                        ? `共 ${sheetData.total_rows} 行`
                        : `${sheetData.total_rows} rows`}
                  </span>
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    className="h-5 px-1.5"
                    disabled={sheetOffset === 0 || sheetLoading}
                    onClick={() => {
                      const prev = sheetOffsetStackRef.current.pop();
                      setSheetOffset(prev !== undefined ? prev : Math.max(0, sheetOffset - sheetData.limit));
                    }}
                  >
                    <ChevronLeft className="size-3" />
                  </Button>
                  {sheetData.rows.length === 0 && sheetData.has_more ? (
                    <Button
                      type="button"
                      variant="outline"
                      size="xs"
                      className="h-5 px-2 text-[10px]"
                      disabled={sheetLoading}
                      onClick={() => setSheetRetryNonce((n) => n + 1)}
                    >
                      {zh ? '继续扫描该页' : 'Continue scan'}
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      variant="outline"
                      size="xs"
                      className="h-5 px-1.5"
                      disabled={sheetLoading || (sheetData.has_more ? sheetData.rows.length === 0 : sheetOffset + sheetData.rows.length >= sheetData.total_rows)}
                      onClick={() => {
                        const nextOff = sheetData.next_offset ?? (sheetOffset + sheetData.rows.length);
                        if (nextOff > sheetOffset) {
                          sheetOffsetStackRef.current.push(sheetOffset);
                          setSheetOffset(nextOff);
                        }
                      }}
                    >
                      <ChevronRight className="size-3" />
                    </Button>
                  )}
                </div>
              )}
              {sheetData?.record_too_large && (
                <span className="font-mono text-[10px] text-amber-600 dark:text-amber-400">
                  {zh ? '存在超长记录，已截断显示' : 'Oversized record truncated'}
                </span>
              )}
            </div>
          </div>
        </div>
          ),
          raster_image: () => (
        <ProImageViewer
          src={descriptor.content_url}
          filename={descriptor.filename}
          byteLength={rep.byte_length}
          scopeKey={scopeKey}
          zh={zh}
          fullscreenTargetRef={enforcedWatermark ? previewSurfaceRef : undefined}
        />
          ),
          pdf_pages: () => (
        <ProDocumentReader
          descriptor={descriptor}
          scopeKey={scopeKey}
          zh={zh}
          csrfToken={csrfToken}
          onDescriptorUpdated={onDescriptorUpdated}
          editorOpen={docOfficeEditing}
          onEditorOpenChange={setDocOfficeEditing}
          onEditorDirtyCountChange={setDocOfficeDirtyCount}
          onSwitchToOfficePresent={
            isOfficeFormat &&
            descriptor.source.kind !== 'share_snapshot' &&
            descriptor.office_session_url &&
            descriptor.allowed_actions.present
              ? () => {
                  setOfficeInitialMode('present');
                  setPreferOfficeEngine(true);
                }
              : undefined
          }
        />
          ),
          media_stream: () => (
        <ProMediaPlayer
          kind={fmt === 'audio' ? 'audio' : 'video'}
          src={descriptor.content_url}
          posterUrl={descriptor.poster_url}
          filename={descriptor.filename}
          byteLength={rep.byte_length}
          mediaMetadata={rep.media_metadata}
          scopeKey={scopeKey}
          expectedEtag={rep.etag}
          enforcedWatermark={enforcedWatermark}
          fullscreenTargetRef={enforcedWatermark ? previewSurfaceRef : undefined}
          zh={zh}
        />
          ),
          office_document: () => (
        <ProDocumentReader
          descriptor={descriptor}
          scopeKey={scopeKey}
          zh={zh}
          csrfToken={csrfToken}
          onDescriptorUpdated={onDescriptorUpdated}
          editorOpen={docOfficeEditing}
          onEditorOpenChange={setDocOfficeEditing}
          onEditorDirtyCountChange={setDocOfficeDirtyCount}
          onSwitchToOfficePresent={
            isOfficeFormat &&
            descriptor.source.kind !== 'share_snapshot' &&
            descriptor.office_session_url &&
            descriptor.allowed_actions.present
              ? () => {
                  setOfficeInitialMode('present');
                  setPreferOfficeEngine(true);
                }
              : undefined
          }
        />
          ),
          binary_fallback: () => (
        <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center">
          <div className="flex size-10 items-center justify-center rounded-xl border bg-muted/60">
            <FileTypeIcon format={fmt} filename={descriptor.filename} className="size-4 shrink-0" />
          </div>
          <div className="space-y-0.5">
            <div className="font-mono text-xs font-medium text-foreground">{descriptor.filename}</div>
            <div className="font-mono text-[10.5px] text-muted-foreground">
              {rep.mime_type} · {formatByteSize(rep.byte_length)} ·{' '}
              {descriptor.digest_kind === 'scoped_content_digest'
                ? 'scoped-digest'
                : descriptor.digest_kind === 'scoped_version_validator'
                  ? 'version-validator'
                  : 'digest'}
              :{rep.content_digest.slice(0, 12)}
            </div>
            <div className="text-[11px] text-muted-foreground">
              {zh ? '二进制文件不支持直接预览，仅提供受权下载。' : 'Binary format cannot be previewed inline.'}
            </div>
          </div>
          {actions.download && (
            <Button type="button" variant="outline" size="xs" className="h-7 gap-1.5 px-3 text-[11px]" asChild>
              <a href={descriptor.download_url} download={descriptor.filename}>
                <Download className="size-3" />
                {zh ? '受权下载' : 'Download'}
              </a>
            </Button>
          )}
        </div>
          ),
        })
      )}
      </div>
      {canAnnotate && annotationsOpen && (
        <AnnotationsDrawer
          key={scopeKey}
          descriptorId={descriptor.descriptor_id}
          format={fmt}
          csrfToken={csrfToken}
          zh={zh}
          onClose={() => setAnnotationsOpen(false)}
          onOpenCountChange={setOpenAnnotationCount}
        />
      )}
      </div>

      {canShareCurrentSource && (
        <TaskShareDialog
          open={shareOpen}
          onClose={() => setShareOpen(false)}
          sessionId={effectiveSessionId}
          csrfToken={csrfToken}
          customSources={[
            {
              id: sourceIdentity,
              source: descriptor.source,
              filename: descriptor.filename,
              subtitle:
                descriptor.source.kind === 'sandbox_file'
                  ? descriptor.source.path
                  : descriptor.source.kind === 'delivery_revision'
                    ? descriptor.source.revision_id.slice(0, 12)
                    : undefined,
            },
          ]}
        />
      )}
    </div>
  );
}
