'use client';

import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Check,
  Code2,
  Copy,
  Download,
  Eye,
  Loader2,
  Maximize2,
  Minimize2,
  Pencil,
  Save,
  Search,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { MarkdownMessage } from '@/components/workspace/MarkdownMessage';
import { MonacoCodeView } from '@/components/workspace/MonacoCodeView';
import { PreviewHost } from '@/components/preview/PreviewHost';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import {
  getCachedPreviewDescriptor,
  invalidatePreviewDescriptorCache,
  isSamePreviewContent,
  resolvePreviewDescriptor,
  setCachedPreviewDescriptor,
} from '@/lib/preview/api';
import type { PreviewDescriptor } from '@/lib/preview/contract';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import {
  base64ToUint8Array,
  detectFilePreviewKind,
  detectMonacoLanguage,
  getFileBasename,
  getFileExtension,
  getPreviewMimeType,
  MAX_EDITABLE_FILE_BYTES,
  parseCsvPreview,
  utf8ByteLength,
  buildSandboxedPreviewDoc,
  canDownloadPreview,
  type FilePreviewKind,
} from '@/lib/workspace/filePreview';

export interface PreviewableSandboxFile {
  path: string;
  size: number;
  truncated: boolean;
  is_text: boolean;
  content: string | null;
  content_base64: string;
}

interface FilePreviewPaneProps {
  file: PreviewableSandboxFile;
  /** Optional session ID enabling the unified server-governed PreviewHost (CAS edit, Office/PDF/Media). */
  sessionId?: string;
  /** Authenticated tenant ID for cross-storage Save-As targets. */
  tenantId?: string;
  csrfToken?: string;
  canEdit: boolean;
  onSaveContent: (path: string, nextContent: string) => Promise<{ ok: boolean; error?: string }>;
  onDownload: () => void;
  onClose: () => void;
  formatBytes: (n: number) => string;
  /** Flush workbench mode (no outer rounded border/shadow) for VS Code split explorer layout. */
  borderless?: boolean;
  /** Optional leading toolbar slot (e.g. sidebar toggle button). */
  leadingSlot?: React.ReactNode;
}

function FileKindIcon({ kind, filename }: { kind: FilePreviewKind; filename?: string }) {
  return <FileTypeIcon format={kind} filename={filename} className="size-4 shrink-0" />;
}

export function FilePreviewPane({
  file,
  sessionId,
  tenantId,
  csrfToken,
  canEdit,
  onSaveContent,
  onDownload,
  onClose,
  formatBytes,
  borderless = false,
  leadingSlot,
}: FilePreviewPaneProps) {
  const { t, locale } = useI18n();
  const rawInitialCached =
    sessionId && file.path
      ? getCachedPreviewDescriptor({ kind: 'sandbox_file', session_id: sessionId, path: file.path })
      : null;
  const initialCachedDescriptor =
    rawInitialCached && rawInitialCached.representation.byte_length === file.size ? rawInitialCached : null;
  const [unifiedStatus, setUnifiedStatus] = useState<'idle' | 'loading' | 'ready' | 'error' | 'fallback'>(
    sessionId ? (initialCachedDescriptor ? 'ready' : 'loading') : 'fallback',
  );
  const [unifiedDescriptor, setUnifiedDescriptor] = useState<PreviewDescriptor | null>(initialCachedDescriptor);
  const [unifiedDeniedError, setUnifiedDeniedError] = useState<string | null>(null);
  const [unifiedSwitching, setUnifiedSwitching] = useState(false);
  const prevUnifiedSessionRef = React.useRef<string | undefined>(sessionId);
  const filename = useMemo(() => getFileBasename(file.path), [file.path]);
  const ext = useMemo(() => getFileExtension(file.path), [file.path]);
  const kind = useMemo(() => detectFilePreviewKind(file.path, file.is_text), [file.path, file.is_text]);
  const monacoLang = useMemo(() => detectMonacoLanguage(file.path), [file.path]);

  const useAsyncConversion = useMemo(
    () =>
      kind === 'pdf' ||
      ext === 'docx' ||
      ext === 'pptx' ||
      ext === 'odt' ||
      ext === 'odp' ||
      ext === 'xlsx' ||
      ext === 'ods',
    [kind, ext],
  );

  // Prefer server-governed unified PreviewHost when sessionId is provided (handles PDF/Office/Media/CAS edit)
  useEffect(() => {
    const sessionChanged = prevUnifiedSessionRef.current !== sessionId;
    prevUnifiedSessionRef.current = sessionId;
    setUnifiedDeniedError(null);
    if (!sessionId || !file.path) {
      setUnifiedDescriptor(null);
      setUnifiedSwitching(false);
      setUnifiedStatus('fallback');
      return;
    }
    const source = { kind: 'sandbox_file' as const, session_id: sessionId, path: file.path };
    const cached = getCachedPreviewDescriptor(source);
    const cacheMatchesSize = Boolean(cached && cached.representation.byte_length === file.size);
    // Cross-session switch MUST clear previous descriptor immediately; within the same session,
    // use cached descriptor immediately or keep current PreviewHost mounted under a subtle loading pill!
    if (cacheMatchesSize && cached) {
      setUnifiedDescriptor(cached);
      setUnifiedStatus('ready');
      setUnifiedSwitching(false);
    } else if (sessionChanged) {
      setUnifiedDescriptor(null);
      setUnifiedStatus('loading');
      setUnifiedSwitching(false);
    } else {
      setUnifiedSwitching(true);
    }
    let cancelled = false;
    void resolvePreviewDescriptor(
      source,
      { csrfToken, asyncConversion: useAsyncConversion },
    ).then((res) => {
      if (cancelled) return;
      setUnifiedSwitching(false);
      if (res.ok) {
        // Preserve existing cached object reference when content/policy/version is unchanged so iframes don't remount
        setUnifiedDescriptor((prev) => (isSamePreviewContent(prev, res.descriptor) ? prev : res.descriptor));
        setUnifiedDeniedError(null);
        setUnifiedStatus('ready');
      } else if (res.status === 501) {
        invalidatePreviewDescriptorCache(source);
        // NEW-P1-07: Only fall back when unified preview endpoint is explicitly unimplemented (501), never on 404 resource-not-found
        setUnifiedDescriptor(null);
        setUnifiedStatus('fallback');
      } else {
        invalidatePreviewDescriptorCache(source);
        // P1-02 / NEW-P1-07: Never silently fall back to legacy renderer on auth/policy/erasure/server errors
        setUnifiedDescriptor(null);
        setUnifiedDeniedError(res.error || `preview-denied-${res.status}`);
        setUnifiedStatus('error');
      }
    });
    return () => {
      cancelled = true;
    };
  }, [sessionId, file.path, file.size, csrfToken, useAsyncConversion]);

  const isBinaryMediaKind = kind === 'image' || kind === 'pdf' || kind === 'binary';
  const hasRenderedPreview =
    kind === 'markdown' || kind === 'html' || kind === 'csv' || (kind === 'svg' && file.is_text);
  const canSwitchToSource = !isBinaryMediaKind && hasRenderedPreview && file.is_text && file.content !== null;
  const textContent = !isBinaryMediaKind && file.is_text && file.content !== null ? file.content : '';

  const [viewMode, setViewMode] = useState<'preview' | 'source'>(hasRenderedPreview ? 'preview' : 'source');
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(textContent);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);
  const [copied, setCopied] = useState(false);
  const [imageZoom, setImageZoom] = useState<'fit' | 'actual'>('fit');
  const [csvQuery, setCsvQuery] = useState('');
  const [blobUrl, setBlobUrl] = useState<string | null>(null);

  // Reset UI state cleanly whenever a different file is opened or reloaded
  useEffect(() => {
    setViewMode(hasRenderedPreview ? 'preview' : 'source');
    setEditing(false);
    setDraft(textContent);
    setSavedNotice(false);
    setImageZoom('fit');
    setCsvQuery('');
  }, [file.path, textContent, hasRenderedPreview]);

  // Manage safe Blob URL lifecycle for raster images and SVG (<img />) only.
  // Never mount raw untrusted PDF blobs into an unisolated iframe.
  useEffect(() => {
    if (kind !== 'image' && kind !== 'svg') {
      setBlobUrl(null);
      return;
    }
    if (!file.content_base64) {
      setBlobUrl(null);
      return;
    }
    try {
      const bytes = base64ToUint8Array(file.content_base64);
      const copy = new Uint8Array(bytes.byteLength);
      copy.set(bytes);
      const blob = new Blob([copy.buffer], { type: getPreviewMimeType(file.path) });
      const url = URL.createObjectURL(blob);
      setBlobUrl(url);
      return () => {
        URL.revokeObjectURL(url);
      };
    } catch {
      setBlobUrl(null);
      return undefined;
    }
  }, [file.path, file.content_base64, kind]);

  const draftBytes = useMemo(() => (editing ? utf8ByteLength(draft) : 0), [editing, draft]);
  const draftTooLarge = editing && draftBytes > MAX_EDITABLE_FILE_BYTES;
  const isDirty = editing && draft !== textContent;
  const isEditableFile =
    !isBinaryMediaKind &&
    canEdit &&
    file.is_text &&
    file.content !== null &&
    !file.truncated &&
    utf8ByteLength(textContent) <= MAX_EDITABLE_FILE_BYTES;

  const csvData = useMemo(() => {
    if (kind !== 'csv' || !file.is_text || file.content === null) return null;
    const delim = ext === 'tsv' ? '\t' : ',';
    return parseCsvPreview(file.content, delim);
  }, [kind, ext, file.is_text, file.content]);

  const filteredCsvRows = useMemo(() => {
    if (!csvData) return [];
    const q = csvQuery.trim().toLowerCase();
    if (!q) return csvData.rows;
    return csvData.rows.filter((row) => row.some((cell) => cell.toLowerCase().includes(q)));
  }, [csvData, csvQuery]);

  const handleStartEdit = () => {
    if (!isEditableFile) return;
    setDraft(textContent);
    setSavedNotice(false);
    setViewMode('source');
    setEditing(true);
  };

  const handleCancelEdit = () => {
    setDraft(textContent);
    setEditing(false);
  };

  const handleSave = async () => {
    if (!editing || saving || draftTooLarge) return;
    setSaving(true);
    try {
      const res = await onSaveContent(file.path, draft);
      if (!res.ok) {
        toast.error(res.error ?? t('workspace.sandbox.previewSaveFailed'));
        return;
      }
      setEditing(false);
      setSavedNotice(true);
      window.setTimeout(() => setSavedNotice(false), 2000);
    } finally {
      setSaving(false);
    }
  };

  const handleCopy = async () => {
    if (!file.is_text || file.content === null) return;
    try {
      await navigator.clipboard.writeText(editing ? draft : textContent);
      setCopied(true);
      toast.success(t('common.copied'));
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      toast.error(locale === 'zh-CN' ? '无法访问剪贴板' : 'Clipboard unavailable');
    }
  };

  const showingMonaco =
    !isBinaryMediaKind && file.is_text && file.content !== null && (kind === 'code' || viewMode === 'source' || editing);

  if (unifiedStatus === 'loading') {
    return (
      <div
        data-testid="sandbox-file-preview-loading"
        className={cn(
          'flex min-h-0 flex-1 items-center justify-center gap-2 bg-card p-6 text-xs text-muted-foreground',
          !borderless && 'rounded-xl border shadow-xs',
        )}
      >
        <Loader2 className="size-4 animate-spin" />
        <span>{locale === 'zh-CN' ? '正在加载文件预览…' : 'Loading preview…'}</span>
      </div>
    );
  }

  if (unifiedStatus === 'error' || unifiedDeniedError) {
    return (
      <div
        data-testid="sandbox-file-preview-denied"
        className={cn(
          'flex min-h-0 flex-1 flex-col items-center justify-center gap-2 bg-card p-6 text-center text-xs text-destructive',
          !borderless && 'rounded-xl border shadow-xs',
        )}
      >
        <AlertTriangle className="size-5 shrink-0" />
        <span className="font-mono">{unifiedDeniedError || 'preview-unavailable'}</span>
      </div>
    );
  }

  if (unifiedStatus === 'ready' && unifiedDescriptor) {
    return (
      <div className="relative flex min-h-0 flex-1 flex-col overflow-hidden">
        {unifiedSwitching && (
          <div className="pointer-events-none absolute top-2 right-2 z-20 inline-flex items-center gap-1.5 rounded-full border bg-background/90 px-2.5 py-1 text-[10.5px] text-muted-foreground shadow-xs backdrop-blur-xs">
            <Loader2 className="size-3 animate-spin" />
            <span>{locale === 'zh-CN' ? '切换预览中…' : 'Loading…'}</span>
          </div>
        )}
        <PreviewHost
          descriptor={unifiedDescriptor}
          csrfToken={csrfToken}
          tenantId={tenantId}
          sessionId={sessionId}
          onDescriptorUpdated={(nextDesc) => {
            if (sessionId && file.path) {
              setCachedPreviewDescriptor({ kind: 'sandbox_file', session_id: sessionId, path: file.path }, nextDesc);
            }
            setUnifiedDescriptor(nextDesc);
          }}
          onRefreshDescriptor={async () => {
            if (!sessionId) return;
            const res = await resolvePreviewDescriptor(
              { kind: 'sandbox_file', session_id: sessionId, path: file.path },
              { csrfToken, asyncConversion: useAsyncConversion },
            );
            if (res.ok) setUnifiedDescriptor(res.descriptor);
          }}
          onClose={onClose}
          borderless={borderless}
          leadingSlot={leadingSlot}
        />
      </div>
    );
  }

  return (
    <div
      data-testid="sandbox-file-preview-pane"
      data-preview-kind={kind}
      className={cn(
        'flex min-h-0 flex-1 flex-col overflow-hidden bg-card text-foreground',
        !borderless && 'rounded-xl border shadow-xs',
      )}
    >
      {/* Preview Toolbar */}
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-1.5 border-b border-border/60 bg-muted/30 px-2.5 py-1.5">
        <div className="flex min-w-0 items-center gap-1.5">
          {leadingSlot}
          <FileKindIcon kind={kind} filename={filename} />
          <span className="truncate font-mono text-[11px] font-medium text-foreground" title={file.path}>
            {filename}
          </span>
          <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 font-mono text-[9.5px] text-muted-foreground">
            {formatBytes(file.size)}
          </span>
          {showingMonaco && (
            <span className="hidden shrink-0 rounded bg-primary/10 px-1.5 py-0.5 font-mono text-[9.5px] text-primary sm:inline-block">
              {monacoLang}
            </span>
          )}
          {isDirty && (
            <span className="shrink-0 rounded bg-amber-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-amber-600 dark:text-amber-300">
              {t('workspace.sandbox.previewUnsaved')}
            </span>
          )}
          {savedNotice && !editing && (
            <span className="inline-flex shrink-0 items-center gap-0.5 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-emerald-600 dark:text-emerald-300">
              <Check className="size-2.5" />
              {t('workspace.sandbox.previewSaved')}
            </span>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-1">
          {/* Preview / Source segmented switch for Markdown, HTML, CSV, SVG */}
          {canSwitchToSource && !editing && (
            <div className="inline-flex items-center rounded-md border bg-background p-0.5">
              <button
                type="button"
                onClick={() => setViewMode('preview')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                  viewMode === 'preview'
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Eye className="size-2.5" />
                {t('artifacts.preview')}
              </button>
              <button
                type="button"
                onClick={() => setViewMode('source')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                  viewMode === 'source'
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Code2 className="size-2.5" />
                {t('artifacts.source')}
              </button>
            </div>
          )}

          {/* Image zoom toggle */}
          {(kind === 'image' || (kind === 'svg' && viewMode === 'preview')) && blobUrl && (
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-6 gap-1 px-1.5 text-[10px]"
              onClick={() => setImageZoom((z) => (z === 'fit' ? 'actual' : 'fit'))}
            >
              {imageZoom === 'fit' ? <Maximize2 className="size-2.5" /> : <Minimize2 className="size-2.5" />}
              {imageZoom === 'fit' ? '100%' : t('workspace.sandbox.previewZoomFit')}
            </Button>
          )}

          {/* Edit / Save / Cancel buttons */}
          {editing ? (
            <>
              <Button
                type="button"
                variant="default"
                size="xs"
                className="h-6 gap-1 px-2 text-[10px]"
                disabled={saving || !isDirty || draftTooLarge}
                onClick={() => void handleSave()}
              >
                {saving ? <Loader2 className="size-2.5 animate-spin" /> : <Save className="size-2.5" />}
                {t('workspace.sandbox.previewSave')}
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="xs"
                className="h-6 px-2 text-[10px]"
                disabled={saving}
                onClick={handleCancelEdit}
              >
                {t('common.cancel')}
              </Button>
            </>
          ) : (
            isEditableFile && (
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-6 gap-1 px-2 text-[10px]"
                onClick={handleStartEdit}
              >
                <Pencil className="size-2.5" />
                {t('workspace.sandbox.previewEdit')}
              </Button>
            )
          )}

          {!isBinaryMediaKind && file.is_text && file.content !== null && (
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-6"
              title={t('common.copy')}
              onClick={() => void handleCopy()}
            >
              {copied ? <Check className="size-3 text-emerald-500" /> : <Copy className="size-3" />}
            </Button>
          )}

          <Button
            type="button"
            variant="outline"
            size="xs"
            className="h-6 gap-1 px-2 text-[10px]"
            disabled={!canDownloadPreview(file)} onClick={onDownload}
          >
            <Download className="size-2.5" />
            {t('workspace.sandbox.previewDownload')}
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            className="size-6"
            title={t('common.close')}
            onClick={onClose}
          >
            <X className="size-3" />
          </Button>
        </div>
      </div>

      {/* Inline Warnings / Save Errors */}
      {file.truncated && (
        <div className="flex shrink-0 items-center gap-1.5 border-b border-amber-500/25 bg-amber-500/10 px-2.5 py-1 text-[10.5px] text-amber-700 dark:text-amber-300">
          <AlertTriangle className="size-3 shrink-0" />
          <span>{t('workspace.sandbox.previewTruncatedHint')}</span>
        </div>
      )}
      {draftTooLarge && (
        <div className="flex shrink-0 items-center gap-1.5 border-b border-destructive/25 bg-destructive/10 px-2.5 py-1 text-[10.5px] text-destructive">
          <AlertTriangle className="size-3 shrink-0" />
          <span>{t('workspace.sandbox.previewEditTooLarge', { size: formatBytes(draftBytes) })}</span>
        </div>
      )}

      {/* Preview Body */}
      {showingMonaco ? (
        <MonacoCodeView
          value={editing ? draft : textContent}
          language={monacoLang}
          readOnly={!editing}
          onChange={setDraft}
          onSave={() => void handleSave()}
        />
      ) : kind === 'markdown' ? (
        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3 text-[12.5px]">
          <MarkdownMessage content={textContent} />
        </div>
      ) : kind === 'html' ? (
        <div className="flex min-h-0 flex-1 flex-col bg-white">
          <div className="shrink-0 border-b border-zinc-200 bg-zinc-50 px-2.5 py-1 text-[10px] text-zinc-500">
            {t('workspace.sandbox.previewHtmlSandboxNote')}
          </div>
          <iframe
            title={`preview-${filename}`}
            sandbox=""
            referrerPolicy="no-referrer"
            srcDoc={buildSandboxedPreviewDoc(textContent)}
            className="min-h-0 flex-1 w-full border-0 bg-white"
          />
        </div>
      ) : kind === 'csv' && csvData ? (
        <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
          <div className="flex shrink-0 items-center justify-between gap-2 border-b bg-muted/25 px-2.5 py-1.5">
            <div className="relative flex min-w-0 flex-1 items-center">
              <Search className="pointer-events-none absolute left-2 size-3 text-muted-foreground" />
              <input
                type="text"
                value={csvQuery}
                onChange={(e) => setCsvQuery(e.target.value)}
                placeholder={t('workspace.sandbox.previewCsvFilterPlaceholder')}
                className="h-6 w-full rounded-md border bg-background pr-2 pl-6 text-[11px] text-foreground outline-none focus:border-primary"
              />
            </div>
            <span className="shrink-0 font-mono text-[10px] text-muted-foreground">
              {t('workspace.sandbox.previewCsvRowCount', {
                shown: filteredCsvRows.length,
                total: csvData.totalRows,
              })}
            </span>
          </div>
          <div className="min-h-0 flex-1 overflow-auto">
            {csvData.headers.length === 0 ? (
              <div className="p-4 text-center text-[11px] text-muted-foreground">
                {t('workspace.sandbox.filesEmpty')}
              </div>
            ) : (
              <table className="w-full border-collapse text-left font-mono text-[11px]">
                <thead className="sticky top-0 z-10 bg-muted/95 backdrop-blur-xs">
                  <tr>
                    <th className="w-9 border-r border-b px-2 py-1 text-right text-[10px] font-normal text-muted-foreground">
                      #
                    </th>
                    {csvData.headers.map((header, idx) => (
                      <th
                        key={`h-${idx}`}
                        className="max-w-56 truncate border-r border-b px-2.5 py-1 font-semibold text-foreground"
                        title={header}
                      >
                        {header || `col_${idx + 1}`}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredCsvRows.map((row, rIdx) => (
                    <tr key={`r-${rIdx}`} className="border-b transition-colors hover:bg-muted/40">
                      <td className="border-r px-2 py-1 text-right text-[10px] text-muted-foreground">
                        {rIdx + 1}
                      </td>
                      {row.map((cell, cIdx) => (
                        <td
                          key={`c-${rIdx}-${cIdx}`}
                          className="max-w-64 truncate border-r px-2.5 py-1 text-foreground/90"
                          title={cell}
                        >
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      ) : (kind === 'image' || kind === 'svg') && blobUrl ? (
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
              src={blobUrl}
              alt={filename}
              className={cn(
                'rounded border border-border/60 shadow-sm',
                imageZoom === 'fit' ? 'max-h-full max-w-full object-contain' : 'max-w-none',
              )}
            />
          </div>
        </div>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center">
          <div className="flex size-10 items-center justify-center rounded-xl border bg-muted/60">
            <FileKindIcon kind={kind} filename={filename} />
          </div>
          <div className="space-y-0.5">
            <div className="font-mono text-xs font-medium text-foreground">{filename}</div>
            <div className="text-[11px] text-muted-foreground">
              {kind === 'pdf' && file.truncated
                ? t('workspace.sandbox.previewPdfTooLarge')
                : t('workspace.sandbox.binaryPreviewHint')}
            </div>
          </div>
          <Button type="button" variant="outline" size="xs" className="h-7 gap-1.5 px-3 text-[11px]" disabled={!canDownloadPreview(file)} onClick={onDownload}>
            <Download className="size-3" />
            {t('workspace.sandbox.previewDownload')}
          </Button>
        </div>
      )}
    </div>
  );
}
