'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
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
  FileImage,
  FileJson,
  FileSpreadsheet,
  FileText,
  FileVideo,
  FolderSync,
  HardDrive,
  Loader2,
  Lock,
  Maximize2,
  Minimize2,
  Pencil,
  RefreshCw,
  Save,
  SaveAll,
  Search,
  Share2,
  ShieldCheck,
  Terminal,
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

  // Media / Image / Pagination / Sheet states
  const [imageZoom, setImageZoom] = useState<'fit' | 'actual'>('fit');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageContent, setPageContent] = useState<{ kind: 'image' | 'text'; url?: string; text?: string; title?: string } | null>(null);
  const [pageLoading, setPageLoading] = useState(false);
  const [activeSheetIdx, setActiveSheetIdx] = useState(0);
  const [sheetOffset, setSheetOffset] = useState(0);
  const [sheetData, setSheetData] = useState<SheetPagePayload | null>(null);
  const [sheetLoading, setSheetLoading] = useState(false);
  const [tableFilter, setTableFilter] = useState('');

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
    setImageZoom('fit');
    setCurrentPage(1);
    setActiveSheetIdx(0);
    setSheetOffset(0);
    setTableFilter('');
    // Deliberately exclude `conflictState` so setting conflict state does NOT wipe `saveError`!
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scopeKey, sourceIdentity, inlineText, defaultViewMode]);

  // Fetch paginated document / PDF page resource (PNG or text page)
  useEffect(() => {
    if (!descriptor.pages_url_template || !selection.allowRender) {
      setPageContent(null);
      return;
    }
    if (!['pdf', 'docx', 'pptx', 'odt', 'odp'].includes(fmt)) return;

    let cancelled = false;
    let createdBlobUrl: string | null = null;
    setPageLoading(true);
    const url = descriptor.pages_url_template.replace('{page}', String(currentPage));

    // Do not forward AbortSignal to window.fetch (Next.js 16 dev overlay surfaces aborted fetch reasons)
    fetch(url, { credentials: 'same-origin', cache: 'no-store' })
      .then(async (res) => {
        if (cancelled) return;
        if (!res.ok) {
          setPageContent(null);
          return;
        }
        const ct = (res.headers.get('content-type') || '').toLowerCase();
        if (ct.startsWith('image/')) {
          const blob = await res.blob();
          if (cancelled) return;
          createdBlobUrl = URL.createObjectURL(blob);
          setPageContent({ kind: 'image', url: createdBlobUrl });
        } else {
          const doc = (await res.json()) as { title?: string; text?: string };
          if (!cancelled) {
            setPageContent({ kind: 'text', title: doc.title, text: doc.text || '' });
          }
        }
      })
      .catch(() => {
        if (!cancelled) setPageContent(null);
      })
      .finally(() => {
        if (!cancelled) setPageLoading(false);
      });

    return () => {
      cancelled = true;
      if (createdBlobUrl) URL.revokeObjectURL(createdBlobUrl);
    };
  }, [scopeKey, descriptor.pages_url_template, currentPage, fmt, selection.allowRender]);

  // Fetch paginated spreadsheet resource (XLSX / ODS / CSV / TSV)
  useEffect(() => {
    if (!descriptor.sheets_url_template || !selection.allowRender) {
      setSheetData(null);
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
  const canStartEdit = editCap.edit_mode !== 'none' && editCap.save_modes.length > 0 && !rep.truncated;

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
    if (!q) return sheetData.rows;
    return sheetData.rows.filter((r) => r.some((cell) => cell.display.toLowerCase().includes(q)));
  }, [sheetData, tableFilter]);

  const formattedJson = useMemo(() => {
    if (fmt !== 'json') return null;
    try {
      return JSON.stringify(JSON.parse(inlineText), null, 2);
    } catch {
      return null;
    }
  }, [fmt, inlineText]);

  const totalPages = rep.page_count ?? 0;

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
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-1.5 border-b border-border/60 bg-muted/30 px-2.5 py-1.5">
        <div className="flex min-w-0 items-center gap-1.5">
          {leadingSlot}
          <FormatIcon format={fmt} />
          <span className="truncate font-mono text-[11px] font-medium text-foreground" title={descriptor.filename}>
            {descriptor.filename}
          </span>
          <SourceBadge source={descriptor.source} zh={zh} />
          <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 font-mono text-[9.5px] text-muted-foreground">
            {formatByteSize(rep.byte_length)}
          </span>
          {!canStartEdit && (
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
                onClick={() => setViewMode('preview')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                  viewMode === 'preview' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Eye className="size-2.5" />
                {zh ? '预览' : 'Preview'}
              </button>
              {fmt === 'markdown' && editing && (
                <button
                  type="button"
                  onClick={() => setViewMode('split')}
                  className={cn(
                    'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                    viewMode === 'split' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <Columns2 className="size-2.5" />
                  {zh ? '分栏' : 'Split'}
                </button>
              )}
              <button
                type="button"
                onClick={() => setViewMode('source')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                  viewMode === 'source' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Code2 className="size-2.5" />
                {zh ? '源码' : 'Source'}
              </button>
            </div>
          )}

          {/* Image zoom */}
          {fmt === 'image' && (
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-6 gap-1 px-1.5 text-[10px]"
              onClick={() => setImageZoom((z) => (z === 'fit' ? 'actual' : 'fit'))}
            >
              {imageZoom === 'fit' ? <Maximize2 className="size-2.5" /> : <Minimize2 className="size-2.5" />}
              {imageZoom === 'fit' ? '100%' : zh ? '适应' : 'Fit'}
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

          {actions.download && (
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
      ) : fmt === 'markdown' && viewMode === 'split' && editing ? (
        <div className="grid min-h-0 flex-1 grid-cols-1 divide-y md:grid-cols-2 md:divide-x md:divide-y-0">
          <div className="flex min-h-0 flex-col">
            <MonacoCodeView
              value={draft}
              language="markdown"
              readOnly={false}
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
          onChange={setDraft}
          onSave={() => void handleSaveInPlace()}
        />
      ) : fmt === 'markdown' ? (
        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3 text-[12.5px]">
          <MarkdownMessage content={inlineText} />
        </div>
      ) : fmt === 'html' || fmt === 'svg' ? (
        <div className="flex min-h-0 flex-1 flex-col bg-white">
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
          </div>
          <IsolatedPreview
            html={inlineText}
            title={descriptor.filename}
            permitted={selection.effectiveIsolationTier === 'isolated_origin_iframe'}
            scopeKey={scopeKey}
          />
        </div>
      ) : fmt === 'json' || fmt === 'yaml' ? (
        <div className="min-h-0 flex-1 overflow-auto p-3 font-mono text-[11.5px] leading-relaxed">
          <pre className="whitespace-pre-wrap break-words text-foreground">{formattedJson ?? inlineText}</pre>
        </div>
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
            <div className="flex items-center gap-2">
              <div className="relative w-44">
                <Search className="pointer-events-none absolute top-1.5 left-2 size-3 text-muted-foreground" />
                <input
                  value={tableFilter}
                  onChange={(e) => setTableFilter(e.target.value)}
                  placeholder={zh ? '筛选单元格…' : 'Filter cells…'}
                  className="h-6 w-full rounded-md border bg-background pr-2 pl-6 text-[11px] outline-none focus:border-primary"
                />
              </div>
              {sheetData?.has_formulas && (
                <Badge variant="outline" className="h-5 text-[9.5px]">
                  {zh ? '公式仅展示缓存值' : 'Formulas not evaluated'}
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
                      <th key={i} className="max-w-56 truncate border-r border-b px-2.5 py-1 font-semibold">
                        {h}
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
                            'max-w-64 truncate border-r px-2.5 py-1',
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
        <div
          className="flex min-h-0 flex-1 overflow-auto p-3"
          style={{
            backgroundImage:
              'linear-gradient(45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(-45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(45deg, transparent 75%, rgba(128,128,128,0.12) 75%), linear-gradient(-45deg, transparent 75%, rgba(128,128,128,0.12) 75%)',
            backgroundSize: '16px 16px',
            backgroundPosition: '0 0, 0 8px, 8px -8px, -8px 0px',
          }}
        >
          <div className={cn('m-auto flex items-center justify-center', imageZoom === 'fit' && 'h-full w-full')}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              key={scopeKey}
              src={descriptor.content_url}
              alt={descriptor.filename}
              className={cn(
                'rounded border border-border/60 shadow-sm',
                imageZoom === 'fit' ? 'max-h-full max-w-full object-contain' : 'max-w-none',
              )}
            />
          </div>
        </div>
      ) : fmt === 'video' || fmt === 'audio' ? (
        <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-3 bg-muted/10 p-6">
          {rep.media_metadata.browser_playable === false ? (
            <div className="space-y-2 text-center">
              <AlertTriangle className="mx-auto size-7 text-amber-500" />
              <div className="text-xs font-medium">
                {zh ? '当前媒体编解码器不支持浏览器原生播放，请受权下载观看。' : 'Codec not directly playable in browser. Please download.'}
              </div>
            </div>
          ) : fmt === 'video' ? (
            <video
              key={scopeKey}
              src={descriptor.content_url}
              poster={descriptor.poster_url || undefined}
              controls
              preload="metadata"
              playsInline
              className="max-h-full max-w-full rounded-lg border bg-black shadow-sm"
            />
          ) : (
            <div className="w-full max-w-md space-y-3 rounded-xl border bg-card p-5 shadow-xs">
              <div className="flex items-center gap-2 text-xs font-medium">
                <FileAudio className="size-4 text-fuchsia-500" />
                <span className="truncate">{descriptor.filename}</span>
              </div>
              <audio key={scopeKey} src={descriptor.content_url} controls preload="metadata" className="w-full" />
            </div>
          )}
        </div>
      ) : fmt === 'pdf' || fmt === 'docx' || fmt === 'pptx' || fmt === 'odt' || fmt === 'odp' ? (
        <div className="flex min-h-0 flex-1 overflow-hidden">
          {descriptor.outline && descriptor.outline.length > 0 && (
            <aside className="hidden w-48 shrink-0 overflow-y-auto border-r bg-muted/15 p-2 md:block">
              <div className="mb-1.5 px-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                {zh ? '文档大纲' : 'Outline'}
              </div>
              <div className="space-y-0.5">
                {descriptor.outline.map((item, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => item.page && setCurrentPage(item.page)}
                    className="flex w-full cursor-pointer items-center justify-between rounded px-1.5 py-1 text-left text-[11px] text-foreground/85 hover:bg-accent"
                  >
                    <span className="truncate">{item.title}</span>
                    {item.page && <span className="font-mono text-[9.5px] text-muted-foreground">{item.page}</span>}
                  </button>
                ))}
              </div>
            </aside>
          )}
          <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
            {totalPages > 0 && (
              <div className="flex shrink-0 items-center justify-between border-b bg-muted/20 px-3 py-1 text-[11px]">
                <span className="text-muted-foreground">
                  {zh ? `第 ${currentPage} / ${totalPages} 页` : `Page ${currentPage} of ${totalPages}`}
                </span>
                <div className="flex items-center gap-1">
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    disabled={currentPage <= 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  >
                    <ChevronLeft className="size-3" />
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    disabled={currentPage >= totalPages}
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  >
                    <ChevronRight className="size-3" />
                  </Button>
                </div>
              </div>
            )}
            <div className="flex min-h-0 flex-1 overflow-auto bg-muted/10 p-4">
              {pageLoading ? (
                <div className="m-auto flex items-center gap-2 text-xs text-muted-foreground">
                  <Loader2 className="size-4 animate-spin" />
                  {zh ? '正在隔离渲染页面…' : 'Rendering isolated page…'}
                </div>
              ) : pageContent?.kind === 'image' && pageContent.url ? (
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  src={pageContent.url}
                  alt={`${descriptor.filename} page ${currentPage}`}
                  className="m-auto max-h-full max-w-full rounded border bg-white shadow-sm"
                />
              ) : pageContent?.kind === 'text' ? (
                <div className="mx-auto w-full max-w-3xl space-y-2 rounded-xl border bg-card p-5 shadow-xs">
                  {pageContent.title && <h3 className="text-sm font-semibold">{pageContent.title}</h3>}
                  <pre className="whitespace-pre-wrap break-words font-sans text-xs leading-relaxed text-foreground/90">
                    {pageContent.text}
                  </pre>
                  {descriptor.degraded_reason && (
                    <p className="border-t pt-2 text-[10.5px] text-muted-foreground">
                      {zh ? `当前为本地最小模式文本提取视图（${descriptor.degraded_reason}）。` : `Minimal local text mode (${descriptor.degraded_reason}).`}
                    </p>
                  )}
                </div>
              ) : (
                <div className="m-auto max-w-sm space-y-2 text-center">
                  <FileText className="mx-auto size-8 text-rose-500/80" />
                  <div className="text-xs font-medium">{descriptor.filename}</div>
                  <div className="text-[11px] text-muted-foreground">
                    {descriptor.degraded_reason
                      ? zh
                        ? `隔离渲染服务未启用（${descriptor.degraded_reason}），已禁止裸 PDF/Office 直读以防恶意脚本执行。`
                        : `Isolated rasterizer unavailable (${descriptor.degraded_reason}); raw inline PDF/Office is blocked for safety.`
                      : zh
                        ? '暂无可展示页面，请受权下载查看。'
                        : 'No rendered pages available; please download.'}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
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
