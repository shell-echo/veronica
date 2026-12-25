'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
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
  FileAudio,
  FileCode2,
  FileDiff,
  FileImage,
  FileJson,
  FileSpreadsheet,
  FileText,
  FileVideo,
  FolderSync,
  HardDrive,
  ListTree,
  Loader2,
  Lock,
  Maximize2,
  Pencil,
  RefreshCw,
  Save,
  SaveAll,
  Search,
  Share2,
  ShieldCheck,
  Terminal,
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
  fetchPreviewDescriptor,
  fetchPreviewSheetByUrl,
  generateIdempotencyKey,
  savePreviewEdit,
  type SheetPagePayload,
} from '@/lib/preview/api';
import {
  type PreviewDescriptor,
  type PreviewFormat,
  type PreviewSource,
  type SaveMode,
} from '@/lib/preview/contract';
import { resolvePreviewRenderer } from '@/lib/preview/registry';
import {
  JsonYamlTreeViewer,
  LineDiffPreview,
  OfficeEngineFrame,
  ProDocumentReader,
  ProImageViewer,
  ProMediaPlayer,
  extractMarkdownHeadings,
} from './ProViewers';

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

function FormatIcon({ format }: { format: PreviewFormat }) {
  switch (format) {
    case 'image':
    case 'svg':
      return <FileImage className="size-3.5 shrink-0 text-sky-500" />;
    case 'video':
      return <FileVideo className="size-3.5 shrink-0 text-violet-500" />;
    case 'audio':
      return <FileAudio className="size-3.5 shrink-0 text-fuchsia-500" />;
    case 'csv':
    case 'tsv':
    case 'xlsx':
    case 'ods':
      return <FileSpreadsheet className="size-3.5 shrink-0 text-emerald-500" />;
    case 'json':
    case 'yaml':
      return <FileJson className="size-3.5 shrink-0 text-amber-500" />;
    case 'pdf':
    case 'docx':
    case 'pptx':
    case 'odt':
    case 'odp':
      return <FileText className="size-3.5 shrink-0 text-rose-500" />;
    case 'binary':
      return <FileArchive className="size-3.5 shrink-0 text-muted-foreground" />;
    default:
      return <FileCode2 className="size-3.5 shrink-0 text-primary" />;
  }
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
  descriptor,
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
  const defaultViewMode: 'preview' | 'source' =
    hasTextSource && (!hasRichView || rep.truncated) ? 'source' : 'preview';

  const [viewMode, setViewMode] = useState<'preview' | 'split' | 'source'>(defaultViewMode);
  const [editing, setEditing] = useState(false);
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

  // Pro Viewer, Office Engine, Table Sort, Diff & Wrap states
  const [preferOfficeEngine, setPreferOfficeEngine] = useState(Boolean(descriptor.office_session_url));
  const [wordWrap, setWordWrap] = useState<'on' | 'off'>('on');
  const [showDiff, setShowDiff] = useState(false);
  const [showMdToc, setShowMdToc] = useState(false);
  const [activeSheetIdx, setActiveSheetIdx] = useState(0);
  const [sheetOffset, setSheetOffset] = useState(0);
  const [sheetData, setSheetData] = useState<SheetPagePayload | null>(null);
  const [sheetLoading, setSheetLoading] = useState(false);
  const [tableFilter, setTableFilter] = useState('');
  const [sortCol, setSortCol] = useState<number | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [autoFitCols, setAutoFitCols] = useState(true);
  const htmlStageRef = useRef<HTMLDivElement | null>(null);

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
    setPreferOfficeEngine(Boolean(descriptor.office_session_url));
    setShowDiff(false);
    setActiveSheetIdx(0);
    setSheetOffset(0);
    setTableFilter('');
    setSortCol(null);
    // Deliberately exclude `conflictState` so setting conflict state does NOT wipe `saveError`!
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scopeKey, sourceIdentity, inlineText, defaultViewMode, descriptor.office_session_url]);

  // Fetch paginated spreadsheet resource (XLSX / ODS / CSV / TSV)
  useEffect(() => {
    // P1-F: Clear stale sheet data immediately on descriptor or sheet switch before fetching!
    setSheetData(null);
    if (!descriptor.sheets_url_template || !selection.allowRender) {
      return;
    }
    if (!['xlsx', 'ods', 'csv', 'tsv'].includes(fmt)) return;

    let cancelled = false;
    setSheetLoading(true);
    const sheetUrl = descriptor.sheets_url_template.replace('{sheet}', String(activeSheetIdx));
    fetchPreviewSheetByUrl(sheetUrl, {
      offset: sheetOffset,
      limit: 200,
    })
      .then((res) => {
        if (cancelled) return;
        if (res.ok) setSheetData(res.data);
        else setSheetData(null);
      })
      .finally(() => {
        if (!cancelled) setSheetLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [scopeKey, descriptor.descriptor_id, descriptor.sheets_url_template, activeSheetIdx, sheetOffset, fmt, selection.allowRender]);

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
    setSavedNotice(zh ? '已保存并完成安全复检' : 'Saved & re-verified');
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
    setSavedNotice(
      saveAsMode === 'save_as_new_revision'
        ? zh
          ? '已签发新交付修订'
          : 'Published new delivery revision'
        : zh
          ? '已另存为新副本'
          : 'Saved copy successfully',
    );
    window.setTimeout(() => setSavedNotice(null), 2500);
    onDescriptorUpdated?.(nextDescriptor);
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(editing ? draft : inlineText);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore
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
  const activeOfficeFrame = Boolean(isOfficeFormat && descriptor.office_session_url && preferOfficeEngine && selection.allowRender);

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
              <FormatIcon format={fmt} />
              <span className="truncate font-mono text-[11px] font-medium text-foreground" title={descriptor.filename}>
                {descriptor.filename}
              </span>
            </>
          )}
          <SourceBadge source={descriptor.source} zh={zh} />
          <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 font-mono text-[9.5px] text-muted-foreground">
            {formatByteSize(rep.byte_length)}
          </span>
          {!canStartEdit && editCap.edit_mode !== 'office_session' && (
            <span
              className="inline-flex shrink-0 items-center gap-0.5 rounded bg-muted px-1.5 py-0.5 text-[9.5px] text-muted-foreground"
              title={editCap.readonly_reason || undefined}
            >
              <Lock className="size-2.5" />
              {zh ? '只读' : 'Read-only'}
            </span>
          )}
          {isDirty && (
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

        <div className="flex shrink-0 items-center gap-1">
          {/* Mode Switcher: Preview / Split (Markdown) / Source */}
          {hasRichView && !rep.truncated && (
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
          {hasTextSource && (viewMode === 'source' || editing || fmt === 'code' || fmt === 'text') && !showDiff && (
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
            canStartEdit && (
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
            )
          )}

          {descriptor.inline_text !== null && descriptor.inline_text !== undefined && (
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
      {rep.truncated && (
        <div className="flex shrink-0 items-center gap-1.5 border-b border-amber-500/25 bg-amber-500/10 px-2.5 py-1 text-[10.5px] text-amber-700 dark:text-amber-300">
          <AlertTriangle className="size-3 shrink-0" />
          <span>
            {zh
              ? '内容超出在线预览上限已截断，禁止原地写回；HTML/SVG 强制仅展示源码。'
              : 'Preview truncated due to size limit. In-place save disabled; HTML/SVG forced to source-only.'}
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

      {/* Main Content Surface */}
      {!selection.allowRender ? (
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
          onFallbackToPages={
            descriptor.allow_fallback_to_pages !== false ? () => setPreferOfficeEngine(false) : undefined
          }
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
      ) : fmt === 'html' || fmt === 'svg' ? (
        <div ref={htmlStageRef} className="flex min-h-0 flex-1 flex-col bg-white">
          <div className="flex shrink-0 items-center justify-between border-b border-zinc-200 bg-zinc-50 px-2.5 py-1 text-[10px] text-zinc-500">
            <span>
              {selection.effectiveIsolationTier === 'isolated_origin_iframe'
                ? zh
                  ? '独立跨站无 Cookie 隔离预览（credentialless）'
                  : 'Dedicated cross-site cookieless isolated preview'
                : zh
                  ? '严格静态沙箱预览（sandbox=""，零脚本/零外发）'
                  : 'Strict static sandbox preview (sandbox="", zero scripts/network)'}
            </span>
            {fmt === 'html' && (
              <button
                type="button"
                onClick={() => {
                  const el = htmlStageRef.current;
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
          <IsolatedPreview
            html={inlineText}
            title={descriptor.filename}
            permitted={selection.effectiveIsolationTier === 'isolated_origin_iframe'}
            scopeKey={scopeKey}
          />
        </div>
      ) : fmt === 'json' || fmt === 'yaml' ? (
        <JsonYamlTreeViewer content={inlineText} format={fmt} zh={zh} />
      ) : fmt === 'csv' || fmt === 'tsv' || fmt === 'xlsx' || fmt === 'ods' ? (
        <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
          <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/25 px-2.5 py-1.5">
            <div className="flex items-center gap-1 overflow-x-auto">
              {rep.sheet_names.map((sname, idx) => (
                <button
                  key={`${sname}-${idx}`}
                  type="button"
                  onClick={() => {
                    setActiveSheetIdx(idx);
                    setSheetOffset(0);
                    setSortCol(null);
                  }}
                  className={cn(
                    'cursor-pointer rounded-md border px-2 py-0.5 text-[10.5px] transition-colors',
                    idx === activeSheetIdx
                      ? 'border-primary bg-primary/10 font-medium text-primary'
                      : 'border-border bg-background text-muted-foreground hover:text-foreground',
                  )}
                >
                  {sname}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              <div className="relative w-44">
                <Search className="pointer-events-none absolute top-1.5 left-2 size-3 text-muted-foreground" />
                <input
                  value={tableFilter}
                  onChange={(e) => setTableFilter(e.target.value)}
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
              {isOfficeFormat && descriptor.office_session_url && (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-6 px-2 text-[10px]"
                  onClick={() => setPreferOfficeEngine(true)}
                >
                  {zh ? '高保真表格引擎' : 'Office Engine'}
                </Button>
              )}
              {sheetData?.has_formulas && (
                <Badge variant="outline" className="h-5 text-[9.5px]">
                  {zh ? '公式仅展示缓存值' : 'Cached formula values'}
                </Badge>
              )}
              {sheetData && (
                <span className="font-mono text-[10px] text-muted-foreground">
                  {sheetOffset + 1}–{Math.min(sheetOffset + sheetData.rows.length, sheetData.total_rows)} / {sheetData.total_rows}
                </span>
              )}
            </div>
          </div>
          <div className="min-h-0 flex-1 overflow-auto">
            {sheetLoading ? (
              <div className="flex h-full items-center justify-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-4 animate-spin" />
                {zh ? '加载工作表…' : 'Loading sheet…'}
              </div>
            ) : sheetData ? (
              <table className="w-full border-collapse text-left font-mono text-[11px]">
                <thead className="sticky top-0 z-10 bg-muted/95">
                  <tr>
                    <th className="w-9 border-r border-b px-2 py-1 text-right text-[10px] font-normal text-muted-foreground">#</th>
                    {sheetData.headers.map((h, i) => (
                      <th key={i} className={cn('border-r border-b px-2.5 py-1 font-semibold', autoFitCols && 'max-w-56')}>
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
                  {filteredSheetRows.map((row, rIdx) => (
                    <tr key={rIdx} className="border-b hover:bg-muted/40">
                      <td className="border-r px-2 py-1 text-right text-[10px] text-muted-foreground">{sheetOffset + rIdx + 1}</td>
                      {row.map((cell, cIdx) => (
                        <td
                          key={cIdx}
                          className={cn(
                            'border-r px-2.5 py-1',
                            autoFitCols ? 'max-w-64 truncate' : 'whitespace-nowrap',
                            cell.type === 'number' && 'text-right text-sky-600 dark:text-sky-400',
                            cell.type === 'error' && 'text-destructive',
                            cell.type === 'null' && 'italic text-muted-foreground/50',
                          )}
                          title={cell.display}
                        >
                          {cell.type === 'null' ? '∅' : cell.display}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : fallbackCsv ? (
              <table className="w-full border-collapse text-left font-mono text-[11px]">
                <thead className="sticky top-0 bg-muted/95">
                  <tr>
                    {fallbackCsv.headers.map((h, i) => (
                      <th key={i} className="border-r border-b px-2.5 py-1 font-semibold">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {fallbackCsv.rows.map((r, ri) => (
                    <tr key={ri} className="border-b">
                      {r.map((c, ci) => (
                        <td key={ci} className="border-r px-2.5 py-1">{c}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
          </div>
          {sheetData && sheetData.total_rows > sheetData.limit && (
            <div className="flex shrink-0 items-center justify-end gap-2 border-t bg-muted/20 px-3 py-1 text-[11px]">
              <Button
                type="button"
                variant="outline"
                size="xs"
                disabled={sheetOffset === 0}
                onClick={() => setSheetOffset((o) => Math.max(0, o - sheetData.limit))}
              >
                <ChevronLeft className="size-3" />
              </Button>
              <Button
                type="button"
                variant="outline"
                size="xs"
                disabled={sheetOffset + sheetData.limit >= sheetData.total_rows}
                onClick={() => setSheetOffset((o) => o + sheetData.limit)}
              >
                <ChevronRight className="size-3" />
              </Button>
            </div>
          )}
        </div>
      ) : fmt === 'image' ? (
        <ProImageViewer
          src={descriptor.content_url}
          filename={descriptor.filename}
          byteLength={rep.byte_length}
          scopeKey={scopeKey}
          zh={zh}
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
          zh={zh}
        />
      ) : fmt === 'pdf' || fmt === 'docx' || fmt === 'pptx' || fmt === 'odt' || fmt === 'odp' ? (
        <ProDocumentReader
          descriptor={descriptor}
          scopeKey={scopeKey}
          zh={zh}
          onSwitchToOfficeEngine={
            isOfficeFormat && descriptor.office_session_url ? () => setPreferOfficeEngine(true) : undefined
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
              {rep.mime_type} · {formatByteSize(rep.byte_length)} · sha256:{rep.content_digest.slice(0, 12)}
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
  );
}
