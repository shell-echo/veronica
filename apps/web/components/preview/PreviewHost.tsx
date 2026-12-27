'use client';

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
  FileArchive,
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
import { MonacoCodeView } from '@/components/workspace/MonacoCodeView';
import {
  IsolatedPreview,
  getDedicatedPreviewOrigin,
  supportsCredentiallessIframe,
} from '@/components/workspace/IsolatedPreview';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { detectMonacoLanguage, parseCsvPreview, utf8ByteLength } from '@/lib/workspace/filePreview';
import {
  cancelPreviewJob,
  fetchOfficeEditModel,
  fetchPreviewDescriptor,
  fetchPreviewSheetByUrl,
  generateIdempotencyKey,
  getPreviewJob,
  listDocumentAnnotations,
  savePreviewEdit,
  submitOfficeStructuredPatch,
  type SheetPagePayload,
} from '@/lib/preview/api';
import {
  type OfficeEditModelResponse,
  type OfficeSessionMode,
  type PreviewDescriptor,
  type PreviewFormat,
  type PreviewSource,
  type SaveMode,
  type XlsxEditCell,
} from '@/lib/preview/contract';
import { resolvePreviewRenderer } from '@/lib/preview/registry';
import {
  applyXlsxCellDraft,
  buildNonCollidingCopyFilename,
  buildXlsxPatchOperation,
  cancelXlsxCellEditSession,
  createEmptyXlsxEditHistory,
  exceedsExcelNumericPrecision,
  resolveInitialXlsxCellType,
  resolveOfficePatchSaveMode,
  revertXlsxCellEdit,
  undoXlsxEditHistory,
  type XlsxEditableValueType,
  type XlsxEditHistoryState,
  type XlsxPendingCellEdit,
} from '@/lib/preview/xlsxEditHelpers';
import {
  isOfficeEditSaveAsOnly,
  moveSpreadsheetSelection,
  resolveUnifiedOfficeEditBackend,
} from '@/lib/preview/officeEditPolicy';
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
  const descriptor =
    polledDescriptor && polledDescriptor.descriptor_id === propDescriptor.descriptor_id
      ? polledDescriptor
      : propDescriptor;

  const [asyncJobState, setAsyncJobState] = useState<string | null>(descriptor.job?.state ?? null);
  const [asyncJobError, setAsyncJobError] = useState<string | null>(descriptor.job?.error_code ?? null);
  const [asyncCancelling, setAsyncCancelling] = useState(false);
  const asyncPollGenRef = useRef(0);

  useEffect(() => {
    setPolledDescriptor((prev) => (prev && prev.descriptor_id === propDescriptor.descriptor_id ? prev : null));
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

  const browserCaps = useMemo(
    () => ({
      hasDedicatedCrossSiteOrigin: Boolean(getDedicatedPreviewOrigin()),
      supportsCredentiallessIframe: supportsCredentiallessIframe(),
    }),
    [],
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

  const [viewMode, setViewMode] = useState<'preview' | 'split' | 'source'>(defaultViewMode);
  const [editing, setEditing] = useState(false);
  const isLargeTextWindowActive = Boolean(
    isTextSourceFormat &&
      !editing &&
      (rep.truncated || rep.byte_length > 2 * 1024 * 1024) &&
      descriptor.text_window_url &&
      (!(fmt === 'csv' || fmt === 'tsv') || viewMode === 'source'),
  );
  const isFullStreamingView =
    isLargeTextWindowActive || (isStreamingDelimited && viewMode === 'preview');
  const [draft, setDraft] = useState(inlineText);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [conflictState, setConflictState] = useState<{ sourceId: string; currentVersion?: string } | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [previewUnavailableNotice, setPreviewUnavailableNotice] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  // Save-as drawer state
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

  // Native Preview First: only auto-enter remote Office engine when fallback is explicitly disabled (fail_closed).
  const mustUseOfficeEngine = Boolean(descriptor.office_session_url) && descriptor.allow_fallback_to_pages === false;
  const [preferOfficeEngine, setPreferOfficeEngine] = useState(mustUseOfficeEngine);
  const [officeInitialMode, setOfficeInitialMode] = useState<OfficeSessionMode>('view');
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

  // Unified Office Editing state (XLSX native editor + DOCX/PPTX editor + Boundary-4 Office engine)
  const officeEditBackend = useMemo(() => resolveUnifiedOfficeEditBackend(descriptor), [descriptor]);
  const officeEditSaveAsOnly = useMemo(
    () => isOfficeEditSaveAsOnly(descriptor, officeEditBackend),
    [descriptor, officeEditBackend],
  );
  const [docOfficeEditing, setDocOfficeEditing] = useState(false);
  const [docOfficeDirtyCount, setDocOfficeDirtyCount] = useState(0);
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
  // Per-scopeKey spreadsheet page cache (cleared immediately on scopeKey change — P1-F)
  const sheetCacheRef = useRef<Map<string, SheetPagePayload>>(new Map());
  const prevSheetScopeRef = useRef<string>(scopeKey);

  // Pending idempotency key for safe timeout retries of the same edit/save-as buffer
  const pendingIdemRef = useRef<{ content: string; key: string } | null>(null);
  const prevSourceIdentityRef = useRef<string>(sourceIdentity);
  // NEW-P1-08: Track active descriptor/source context so stale async saves never overwrite a newly selected file
  const activeContextRef = useRef<{ descriptorId: string; sourceIdentity: string }>({
    descriptorId: descriptor.descriptor_id,
    sourceIdentity,
  });
  activeContextRef.current = { descriptorId: descriptor.descriptor_id, sourceIdentity };

  const effectiveTenantId =
    ('tenant_id' in descriptor.source && descriptor.source.tenant_id) || tenantId || '';
  const effectiveSessionId =
    ('session_id' in descriptor.source && descriptor.source.session_id) || sessionId || '';

  // Full reset when switching to a DIFFERENT source file; preserve draft ONLY on same-source conflict (P1-15)
  useEffect(() => {
    const sourceChanged = prevSourceIdentityRef.current !== sourceIdentity;
    prevSourceIdentityRef.current = sourceIdentity;

    if (sourceChanged) {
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
    } else if (!conflictState || conflictState.sourceId !== sourceIdentity) {
      setDraft(inlineText);
      setEditing(false);
      setSaveError(null);
      pendingIdemRef.current = null;
    }
    setViewMode(defaultViewMode);
    setPreferOfficeEngine(Boolean(descriptor.office_session_url) && descriptor.allow_fallback_to_pages === false);
    setOfficeInitialMode('view');
    setShowDiff(false);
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
    setXlsxEditing(false);
    setXlsxEditModel(null);
    setXlsxEditHistory(createEmptyXlsxEditHistory());
    setXlsxConfirmDiscard(false);
    setXlsxSaveMode(resolveOfficePatchSaveMode(descriptor.office_patch?.save_modes ?? []));
    setXlsxInlineCell(null);
    xlsxInlineSnapshotRef.current = null;
    xlsxFormulaSnapshotRef.current = null;
    setSelectedEditCell(null);
    pendingXlsxIdemRef.current = null;
    xlsxReqSeqRef.current += 1;
    // Deliberately exclude `conflictState` so setting conflict state does NOT wipe `saveError`!
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scopeKey, sourceIdentity, inlineText, defaultViewMode, descriptor.office_session_url, descriptor.allow_fallback_to_pages]);

  // Fetch paginated spreadsheet resource (XLSX / ODS / CSV / TSV) with zero-flash same-scope caching
  useEffect(() => {
    const scopeChanged = prevSheetScopeRef.current !== scopeKey;
    if (scopeChanged) {
      prevSheetScopeRef.current = scopeKey;
      sheetCacheRef.current.clear();
      sheetOffsetStackRef.current = [];
      // P1-F: Clear stale sheet data immediately on cross-document / version switch!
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
          // Never cache empty budget-limited deep-jump responses so user can resume at the same offset (P1-19)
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

  const handleSaveInPlace = async () => {
    if (!editing || saving || draftTooLarge || jsonValidationError) return;
    if (!actions.edit_in_place) {
      setSaveAsOpen(true);
      return;
    }
    const captured = { descriptorId: descriptor.descriptor_id, sourceIdentity };
    setSaving(true);
    setSaveError(null);
    setPreviewUnavailableNotice(null);
    const res = await savePreviewEdit({
      descriptorId: descriptor.descriptor_id,
      saveMode: 'in_place_overwrite',
      contentUtf8: draft,
      expectedVersionToken: editCap.version_token || rep.version_token,
      idempotencyKey: getIdempotencyKeyForDraft(draft),
      csrfToken,
    });
    if (
      activeContextRef.current.descriptorId !== captured.descriptorId ||
      activeContextRef.current.sourceIdentity !== captured.sourceIdentity
    ) {
      return;
    }
    setSaving(false);
    if (!res.ok) {
      if (res.conflict) {
        // Keep unsaved draft intact for same-source refresh or Save-As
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

    // NEW-P1-05: On idempotent replay without inline descriptor, fetch the refreshed descriptor by ID before claiming refresh
    let nextDescriptor: PreviewDescriptor | undefined = res.result.descriptor;
    let refreshUnavailableReason: string | null =
      res.result.preview_refresh_status === 'unavailable' ? res.result.preview_error || 'refresh-failed' : null;
    if (!nextDescriptor && !refreshUnavailableReason && res.result.descriptor_id) {
      const fetched = await fetchPreviewDescriptor(res.result.descriptor_id);
      if (
        activeContextRef.current.descriptorId !== captured.descriptorId ||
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

    if (refreshUnavailableReason || !nextDescriptor) {
      setPreviewUnavailableNotice(
        zh
          ? `已保存，但预览重建暂不可用（${refreshUnavailableReason || 'descriptor-unavailable'}）。`
          : `Saved, but preview refresh is temporarily unavailable (${refreshUnavailableReason || 'descriptor-unavailable'}).`,
      );
      return;
    }
    setEditing(false);
    const savedMsg = zh ? '已保存并完成安全复检' : 'Saved & re-verified';
    setSavedNotice(savedMsg);
    toast.success(savedMsg);
    window.setTimeout(() => setSavedNotice(null), 2500);
    onDescriptorUpdated?.(nextDescriptor);
  };

  const handleSaveAsSubmit = async () => {
    if (saving || draftTooLarge || jsonValidationError) return;
    const captured = { descriptorId: descriptor.descriptor_id, sourceIdentity };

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

    const saveAsIdemSeed = `saveas:${saveAsMode}:${saveAsTargetKind}:${saveAsConnId}:${saveAsPath}:${draft}`;
    const res = await savePreviewEdit({
      descriptorId: descriptor.descriptor_id,
      saveMode: saveAsMode,
      contentUtf8: draft,
      targetSource,
      idempotencyKey: getIdempotencyKeyForDraft(saveAsIdemSeed),
      csrfToken,
    });
    if (
      activeContextRef.current.descriptorId !== captured.descriptorId ||
      activeContextRef.current.sourceIdentity !== captured.sourceIdentity
    ) {
      return;
    }
    setSaving(false);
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
        activeContextRef.current.descriptorId !== captured.descriptorId ||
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

    if (refreshUnavailableReason || !nextDescriptor) {
      setPreviewUnavailableNotice(
        zh
          ? `另存成功，但新版本预览暂不可用（${refreshUnavailableReason || 'descriptor-unavailable'}）。`
          : `Saved as new copy, preview temporarily unavailable (${refreshUnavailableReason || 'descriptor-unavailable'}).`,
      );
      return;
    }
    setEditing(false);
    const saveAsMsg =
      saveAsMode === 'save_as_new_revision'
        ? zh
          ? '已签发新交付修订'
          : 'Published new delivery revision'
        : zh
          ? '已另存为新副本'
          : 'Saved copy successfully';
    setSavedNotice(saveAsMsg);
    toast.success(saveAsMsg);
    window.setTimeout(() => setSavedNotice(null), 2500);
    onDescriptorUpdated?.(nextDescriptor);
  };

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
    const esc = (s: string) => (/[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s);
    const lines = [
      sheetData.headers.map(esc).join(','),
      ...filteredSheetRows.map((row) => row.map((c) => esc(c.display)).join(',')),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8' });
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
  const canShareCurrentSource = Boolean(
    effectiveSessionId &&
      (descriptor.source.kind === 'sandbox_file' ||
        descriptor.source.kind === 'delivery_revision' ||
        descriptor.source.kind === 'snippet'),
  );

  // Active XLSX edit-model sheet matched strictly by sheet_name (never blind array index fallback on mismatch)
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

  const startXlsxEdit = useCallback(async (initialCell?: { row: number; col: number }) => {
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
    const res = await fetchOfficeEditModel(descriptor.office_patch.model_url);
    if (xlsxReqSeqRef.current !== mySeq || activeContextRef.current.descriptorId !== targetDescId) {
      return;
    }
    setXlsxModelLoading(false);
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
  }, [descriptor.office_patch, descriptor.descriptor_id, xlsxEditModel, xlsxModelLoading, activeSheetIdx, zh]);

  const handleEnterOfficeEdit = useCallback((initialCell?: { row: number; col: number }) => {
    if (officeEditBackend === 'office_engine') {
      setOfficeInitialMode('edit');
      setPreferOfficeEngine(true);
      return;
    }
    if (officeEditBackend === 'native_ooxml') {
      if (fmt === 'xlsx') {
        void startXlsxEdit(initialCell);
      } else {
        setDocOfficeEditing(true);
      }
    }
  }, [officeEditBackend, fmt, startXlsxEdit]);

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
    const sig = JSON.stringify({ v: xlsxEditModel.version_token, saveMode, targetFilename, operations });
    const idemKey =
      reuseSamePending && pendingXlsxIdemRef.current
        ? pendingXlsxIdemRef.current.key
        : generateIdempotencyKey('oxlsx');
    pendingXlsxIdemRef.current = { sig: baseSig, key: idemKey, targetFilename };
    void sig;

    setXlsxSaving(true);
    const res = await submitOfficeStructuredPatch({
      patchUrl: patchCap.patch_url,
      operations,
      saveMode,
      expectedVersionToken: xlsxEditModel.version_token,
      ifMatch: xlsxEditModel.etag,
      idempotencyKey: idemKey,
      targetFilename,
      csrfToken,
    });
    if (xlsxReqSeqRef.current !== mySeq || activeContextRef.current.descriptorId !== targetDescId) {
      return;
    }
    setXlsxSaving(false);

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
  }, [descriptor.office_patch, descriptor.descriptor_id, descriptor.filename, xlsxEditModel, xlsxSaving, xlsxPendingEdits, xlsxSaveMode, csrfToken, zh, onDescriptorUpdated]);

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
          <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 font-mono text-[9.5px] text-muted-foreground">
            {formatByteSize(rep.byte_length)}
          </span>
          {!canStartEdit && officeEditBackend === 'none' && (
            <span
              className="inline-flex shrink-0 items-center gap-0.5 rounded bg-muted px-1.5 py-0.5 text-[9.5px] text-muted-foreground"
              title={
                isOfficeFormat
                  ? zh
                    ? '当前为只读预览模式；如需在线编辑 Office 文档，请在管理台预览策略开启对应格式的编辑权限。'
                    : 'Read-only preview mode. Enable edit permissions in Admin Preview Policy.'
                  : editCap.readonly_reason || undefined
              }
            >
              <Lock className="size-2.5" />
              {zh ? '只读' : 'Read-only'}
            </span>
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
            ) : (
              officeEditBackend !== 'none' &&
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
                  disabled={xlsxModelLoading}
                  onClick={() => handleEnterOfficeEdit()}
                >
                  {xlsxModelLoading ? <Loader2 className="size-2.5 animate-spin" /> : <Pencil className="size-2.5" />}
                  {officeEditSaveAsOnly
                    ? zh
                      ? '编辑并另存'
                      : 'Edit & Save As'
                    : zh
                      ? '编辑'
                      : 'Edit'}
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
              title={zh ? '文档批注（BP03R2 加密）' : 'Encrypted Document Annotations'}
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

          {!embedded && actions.download && (
            <Button type="button" variant="outline" size="xs" className="h-6 gap-1 px-2 text-[10px]" asChild>
              <a href={descriptor.download_url} download={descriptor.filename}>
                <Download className="size-2.5" />
                {zh ? '下载' : 'Download'}
              </a>
            </Button>
          )}

          {onClose && (
            <Button type="button" variant="ghost" size="icon-sm" className="size-6" onClick={onClose}>
              <X className="size-3" />
            </Button>
          )}
        </div>
      </div>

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
          initialMode={officeInitialMode}
          fullscreenTargetRef={enforcedWatermark ? previewSurfaceRef : undefined}
          onFallbackToPages={
            descriptor.allow_fallback_to_pages !== false
              ? () => {
                  const wasEditing = officeInitialMode === 'edit';
                  setOfficeInitialMode('view');
                  setPreferOfficeEngine(false);
                  if (wasEditing) {
                    void onRefreshDescriptor?.();
                  }
                }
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
      ) : fmt === 'markdown' && viewMode === 'split' && editing ? (
        <div className="grid min-h-0 flex-1 grid-cols-1 divide-y md:grid-cols-2 md:divide-x md:divide-y-0">
          <div className="flex min-h-0 flex-col">
            <MonacoCodeView
              value={draft}
              language="markdown"
              readOnly={false}
              wordWrap={wordWrap}
              onChange={setDraft}
              onSave={() => void handleSaveInPlace()}
            />
          </div>
          <div className="min-h-0 overflow-y-auto px-4 py-3 text-[12.5px]">
            <MarkdownMessage content={draft} />
          </div>
        </div>
      ) : hasTextSource && (viewMode === 'source' || editing || fmt === 'code' || fmt === 'text') ? (
        <MonacoCodeView
          value={editing ? draft : inlineText}
          language={monacoLang}
          readOnly={!editing}
          wordWrap={wordWrap}
          onChange={setDraft}
          onSave={() => void handleSaveInPlace()}
        />
      ) : fmt === 'markdown' ? (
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
      ) : fmt === 'svg' && svgBlobUrl && !svgImgFailed ? (
        <ProImageViewer
          src={svgBlobUrl}
          filename={descriptor.filename}
          byteLength={rep.byte_length}
          scopeKey={scopeKey}
          zh={zh}
          fullscreenTargetRef={enforcedWatermark ? previewSurfaceRef : undefined}
          onImageError={() => setSvgImgFailed(true)}
        />
      ) : fmt === 'html' || fmt === 'svg' ? (
        <div
          ref={htmlStageRef}
          className={cn(
            'flex min-h-0 flex-1 flex-col',
            fmt === 'svg' ? 'bg-background' : 'bg-white',
          )}
        >
          <div
            className={cn(
              'flex shrink-0 items-center justify-between border-b px-2.5 py-1 text-[10px]',
              fmt === 'svg'
                ? 'border-border/60 bg-muted/20 text-muted-foreground'
                : 'border-zinc-200 bg-zinc-50 text-zinc-500',
            )}
          >
            <span>
              {selection.effectiveIsolationTier === 'isolated_origin_iframe'
                ? zh
                  ? '独立跨站无 Cookie 隔离预览（credentialless）'
                  : 'Dedicated cross-site cookieless isolated preview'
                : zh
                  ? '严格静态沙箱预览（sandbox=""，零脚本/零外发）'
                  : 'Strict static sandbox preview (sandbox="", zero scripts/network)'}
            </span>
            <div className="flex items-center gap-1">
              {fmt === 'svg' && (
                <Button
                  type="button"
                  variant={svgCheckerboard ? 'secondary' : 'outline'}
                  size="icon-sm"
                  className="size-6"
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
                  className="inline-flex cursor-pointer items-center gap-1 rounded border border-zinc-300 bg-white px-1.5 py-0.5 text-[10px] text-zinc-700 hover:bg-zinc-100"
                >
                  <Maximize2 className="size-2.5" />
                  {zh ? '全屏演示' : 'Fullscreen'}
                </button>
              )}
            </div>
          </div>
          <div
            className="flex min-h-0 flex-1 flex-col"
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
            <IsolatedPreview
              html={inlineText}
              title={descriptor.filename}
              permitted={selection.effectiveIsolationTier === 'isolated_origin_iframe'}
              scopeKey={scopeKey}
              transparentCanvas={fmt === 'svg'}
              checkerboard={fmt === 'svg' && svgCheckerboard}
              enforcedWatermark={enforcedWatermark}
            />
          </div>
        </div>
      ) : fmt === 'json' || fmt === 'yaml' ? (
        <JsonYamlTreeViewer content={inlineText} format={fmt} zh={zh} />
      ) : fmt === 'csv' || fmt === 'tsv' || fmt === 'xlsx' || fmt === 'ods' ? (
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
                >
                  <Download className="size-2.5" />
                  CSV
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
                                if (officeEditBackend === 'none') return;
                                if (officeEditBackend === 'native_ooxml' && !tableFilter.trim() && sortCol === null) {
                                  handleEnterOfficeEdit({ row: sheetOffset + rIdx + 2, col: cIdx + 1 });
                                } else {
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
      ) : fmt === 'image' ? (
        <ProImageViewer
          src={descriptor.content_url}
          filename={descriptor.filename}
          byteLength={rep.byte_length}
          scopeKey={scopeKey}
          zh={zh}
          fullscreenTargetRef={enforcedWatermark ? previewSurfaceRef : undefined}
        />
      ) : fmt === 'video' || fmt === 'audio' ? (
        <ProMediaPlayer
          kind={fmt}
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
      ) : fmt === 'pdf' || fmt === 'docx' || fmt === 'pptx' || fmt === 'odt' || fmt === 'odp' ? (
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
      ) : (
        /* Unknown binary safe metadata fallback */
        <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center">
          <div className="flex size-10 items-center justify-center rounded-xl border bg-muted/60">
            <FileArchive className="size-4 text-amber-500" />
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
