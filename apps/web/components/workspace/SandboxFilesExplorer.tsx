'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  ChevronDown,
  ChevronRight,
  ChevronsDownUp,
  FileCode2,
  Folder,
  FolderOpen,
  Loader2,
  PanelLeft,
  RefreshCw,
  Upload,
} from 'lucide-react';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import {
  FilePreviewPane,
  type PreviewableSandboxFile,
} from '@/components/workspace/FilePreviewPane';

export interface SandboxTreeEntry {
  name: string;
  path: string;
  is_dir: boolean;
  size: number;
}

export interface SandboxRootSpec {
  id: string;
  path: string;
  label: string;
}

export interface SandboxFilesExplorerProps {
  sessionId: string;
  tenantId?: string;
  csrfToken?: string;
  roots: readonly SandboxRootSpec[];
  isConnected: boolean;
  canEdit: boolean;
  isErased: boolean;
  busyAction: string | null;
  filePreview: PreviewableSandboxFile | null;
  uploadInputRef: React.RefObject<HTMLInputElement | null>;
  onUploadFile: (e: React.ChangeEvent<HTMLInputElement>) => void;
  onOpenFile: (entry: SandboxTreeEntry) => Promise<void> | void;
  onSaveFile: (path: string, nextContent: string) => Promise<{ ok: boolean; error?: string }>;
  onDownloadFile: () => void;
  onClosePreview: () => void;
  onError?: (msg: string) => void;
  /** External counter bumped when files change (upload/save/sandbox state refresh). */
  refreshVersion?: number;
  /** Optional sandbox file path to reveal and expand in the directory tree. */
  revealPath?: string | null;
  formatBytes: (n: number) => string;
}

function sortTreeEntries(entries: SandboxTreeEntry[]): SandboxTreeEntry[] {
  return [...entries].sort((a, b) => {
    if (a.is_dir !== b.is_dir) return a.is_dir ? -1 : 1;
    return a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: 'base' });
  });
}

function getFileTreeIcon(name: string) {
  return <FileTypeIcon filename={name} className="size-4 shrink-0" />;
}

/**
 * VS Code-style split workbench for Sandbox Files:
 * - Left resizable collapsible directory tree across workspace / uploads / outputs
 * - Right edge-to-edge breadcrumb & rich FilePreviewPane (Monaco / Markdown / HTML / CSV / Image / PDF)
 */
export function SandboxFilesExplorer({
  sessionId,
  tenantId,
  csrfToken,
  roots,
  isConnected,
  canEdit,
  isErased,
  busyAction,
  filePreview,
  uploadInputRef,
  onUploadFile,
  onOpenFile,
  onSaveFile,
  onDownloadFile,
  onClosePreview,
  onError,
  refreshVersion = 0,
  revealPath = null,
  formatBytes,
}: SandboxFilesExplorerProps) {
  const { locale, t } = useI18n();
  const isZh = locale === 'zh-CN';

  const [treeOpen, setTreeOpen] = useState(true);
  const [treeWidth, setTreeWidth] = useState(216);
  const [containerWidth, setContainerWidth] = useState(0);
  const [dirEntries, setDirEntries] = useState<Record<string, SandboxTreeEntry[]>>({});
  const [loadingDirs, setLoadingDirs] = useState<Record<string, boolean>>({});
  const [expandedDirs, setExpandedDirs] = useState<Record<string, boolean>>(() => {
    const initial: Record<string, boolean> = {};
    if (roots[0]) initial[roots[0].path] = true;
    if (roots[2]) initial[roots[2].path] = true;
    return initial;
  });

  const activeSessionRef = useRef(sessionId);
  activeSessionRef.current = sessionId;
  const dirEntriesRef = useRef(dirEntries);
  dirEntriesRef.current = dirEntries;
  const expandedDirsRef = useRef(expandedDirs);
  expandedDirsRef.current = expandedDirs;
  const reqSeqRef = useRef(0);
  const draggingRef = useRef(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const prevPreviewPathRef = useRef<string | null>(null);

  // Measure explorer pane width so narrow layouts (e.g. 1280px split pane) never crush HTML/Office preview iframes
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const updateWidth = () => {
      const w = Math.round(el.getBoundingClientRect().width);
      if (w > 0) setContainerWidth(w);
    };
    updateWidth();
    if (typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(updateWidth);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // Auto-collapse directory tree when opening a file preview in narrow pane widths (< 640px).
  // Wait until a positive container width is measured so hidden/initial-mount opens still collapse reliably.
  useEffect(() => {
    const nextPath = filePreview?.path ?? null;
    if (!nextPath) {
      prevPreviewPathRef.current = null;
      return;
    }
    if (nextPath === prevPreviewPathRef.current) return;
    const liveW = containerWidth || Math.round(containerRef.current?.getBoundingClientRect().width ?? 0);
    if (liveW <= 0) return;
    prevPreviewPathRef.current = nextPath;
    if (liveW < 640) {
      setTreeOpen(false);
    }
  }, [filePreview?.path, containerWidth]);

  const fetchDir = useCallback(
    async (dirPath: string, opts?: { silent?: boolean }) => {
      const targetSession = activeSessionRef.current;
      if (!targetSession || isErased || !isConnected) return;
      const mySeq = ++reqSeqRef.current;
      setLoadingDirs((prev) => ({ ...prev, [dirPath]: true }));
      try {
        const res = await apiJson<{
          attached?: boolean;
          listing?: { path?: string; entries?: SandboxTreeEntry[] };
        }>(
          `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/files?path=${encodeURIComponent(dirPath)}`,
        );
        if (activeSessionRef.current !== targetSession) return;
        if (res.ok) {
          const entries = Array.isArray(res.data.listing?.entries)
            ? sortTreeEntries(res.data.listing.entries)
            : [];
          setDirEntries((prev) => ({ ...prev, [dirPath]: entries }));
        } else if (!opts?.silent && mySeq === reqSeqRef.current) {
          onError?.(res.error ?? `list-files-${res.status}`);
        }
      } finally {
        if (activeSessionRef.current === targetSession) {
          setLoadingDirs((prev) => {
            if (!prev[dirPath]) return prev;
            const next = { ...prev };
            delete next[dirPath];
            return next;
          });
        }
      }
    },
    [isErased, isConnected, onError],
  );

  // Reset tree cache on session switch
  useEffect(() => {
    setDirEntries({});
    setLoadingDirs({});
    const initial: Record<string, boolean> = {};
    if (roots[0]) initial[roots[0].path] = true;
    if (roots[2]) initial[roots[2].path] = true;
    setExpandedDirs(initial);
  }, [sessionId, roots]);

  // Load roots (and currently expanded subdirectories) when connected or refreshed
  const refreshAllExpanded = useCallback(async () => {
    if (!sessionId || !isConnected || isErased) return;
    const dirsToLoad = new Set<string>(roots.map((r) => r.path));
    for (const [dir, isExp] of Object.entries(expandedDirsRef.current)) {
      if (isExp) dirsToLoad.add(dir);
    }
    await Promise.all(Array.from(dirsToLoad).map((d) => fetchDir(d, { silent: true })));
  }, [sessionId, isConnected, isErased, roots, fetchDir]);

  useEffect(() => {
    if (!isConnected || !sessionId || isErased) return;
    void refreshAllExpanded();
  }, [isConnected, sessionId, isErased, refreshVersion, refreshAllExpanded]);

  // Auto-expand ancestor folders whenever a specific file path is revealed (e.g. from Terminal / Tool Trace)
  useEffect(() => {
    if (!revealPath || !isConnected || !sessionId || isErased) return;
    const matchedRoot = roots.find((r) => revealPath === r.path || revealPath.startsWith(`${r.path}/`));
    if (!matchedRoot) return;
    const rel = revealPath.slice(matchedRoot.path.length).replace(/^\/+/, '');
    const parts = rel.split('/').filter(Boolean);
    const ancestors: string[] = [matchedRoot.path];
    let acc = matchedRoot.path;
    for (let i = 0; i < parts.length - 1; i += 1) {
      acc = `${acc}/${parts[i]}`;
      ancestors.push(acc);
    }
    const liveW = containerWidth || Math.round(containerRef.current?.getBoundingClientRect().width ?? 0);
    if (!liveW || liveW >= 640) {
      setTreeOpen(true);
    }
    setExpandedDirs((prev) => {
      const next = { ...prev };
      for (const dir of ancestors) next[dir] = true;
      return next;
    });
    for (const dir of ancestors) {
      if (!dirEntriesRef.current[dir]) {
        void fetchDir(dir, { silent: true });
      }
    }
  }, [revealPath, isConnected, sessionId, isErased, roots, fetchDir]);

  // Smooth horizontal drag resizing for the VS Code explorer sidebar
  const handleStartResize = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    e.preventDefault();
    draggingRef.current = true;
    const startX = e.clientX;
    const startW = treeWidth;
    const containerW = containerRef.current?.getBoundingClientRect().width ?? 640;
    const maxW = Math.max(200, Math.min(340, Math.round(containerW * 0.52)));

    const onMove = (ev: PointerEvent) => {
      if (!draggingRef.current) return;
      const next = Math.max(148, Math.min(maxW, startW + (ev.clientX - startX)));
      setTreeWidth(next);
    };
    const onUp = () => {
      draggingRef.current = false;
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
    };
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  };

  const toggleDir = (dirPath: string) => {
    const nextExpanded = !expandedDirs[dirPath];
    setExpandedDirs((prev) => ({ ...prev, [dirPath]: nextExpanded }));
    if (nextExpanded && !dirEntries[dirPath]) {
      void fetchDir(dirPath);
    }
  };

  const handleCollapseAll = () => {
    setExpandedDirs({});
  };

  const anyLoading = Object.keys(loadingDirs).length > 0;
  const readingFilePath = busyAction?.startsWith('read:') ? busyAction.slice('read:'.length) : null;

  const renderTreeChildren = (dirPath: string, depth: number): React.ReactNode => {
    const entries = dirEntries[dirPath];
    const isLoadingDir = Boolean(loadingDirs[dirPath]);

    if (isLoadingDir && !entries) {
      return (
        <div
          style={{ paddingLeft: `${depth * 12 + 22}px` }}
          className="flex items-center gap-1.5 py-1 text-[11px] text-muted-foreground"
        >
          <Loader2 className="size-3 animate-spin" />
          <span>{isZh ? '加载中…' : 'Loading…'}</span>
        </div>
      );
    }

    if (!entries || entries.length === 0) {
      return (
        <div
          style={{ paddingLeft: `${depth * 12 + 22}px` }}
          className="py-1 text-[10.5px] italic text-muted-foreground/65"
        >
          {isZh ? '空目录' : 'Empty'}
        </div>
      );
    }

    return entries.map((entry) => {
      if (entry.is_dir) {
        const isOpen = Boolean(expandedDirs[entry.path]);
        const isDirBusy = Boolean(loadingDirs[entry.path]);
        return (
          <div key={entry.path}>
            <button
              type="button"
              onClick={() => toggleDir(entry.path)}
              style={{ paddingLeft: `${depth * 12 + 8}px` }}
              title={entry.path}
              className="group flex h-7 w-full cursor-pointer items-center gap-1 pr-2 text-left text-[11.5px] text-foreground/90 transition-colors hover:bg-accent/60"
            >
              {isDirBusy ? (
                <Loader2 className="size-3 shrink-0 animate-spin text-muted-foreground" />
              ) : isOpen ? (
                <ChevronDown className="size-3 shrink-0 text-muted-foreground" />
              ) : (
                <ChevronRight className="size-3 shrink-0 text-muted-foreground" />
              )}
              {isOpen ? (
                <FolderOpen className="size-3.5 shrink-0 text-amber-500" />
              ) : (
                <Folder className="size-3.5 shrink-0 text-amber-500/85" />
              )}
              <span className="min-w-0 flex-1 truncate font-mono text-[11px]">{entry.name}</span>
            </button>
            {isOpen && (
              <div className="relative">
                <span
                  aria-hidden="true"
                  style={{ left: `${depth * 12 + 13}px` }}
                  className="pointer-events-none absolute inset-y-0 w-px bg-border/50"
                />
                {renderTreeChildren(entry.path, depth + 1)}
              </div>
            )}
          </div>
        );
      }

      const isSelected = filePreview?.path === entry.path;
      const isReadingThis = readingFilePath === entry.path;
      return (
        <button
          key={entry.path}
          type="button"
          onClick={() => void onOpenFile(entry)}
          style={{ paddingLeft: `${depth * 12 + 22}px` }}
          title={`${entry.path} (${formatBytes(entry.size)})`}
          className={cn(
            'group relative flex h-7 w-full cursor-pointer items-center justify-between gap-1.5 pr-2 text-left transition-colors',
            isSelected
              ? 'bg-accent font-medium text-foreground before:absolute before:inset-y-0 before:left-0 before:w-0.5 before:bg-primary'
              : 'text-foreground/85 hover:bg-accent/55 hover:text-foreground',
          )}
        >
          <span className="flex min-w-0 flex-1 items-center gap-1.5">
            {isReadingThis ? (
              <Loader2 className="size-3.5 shrink-0 animate-spin text-primary" />
            ) : (
              getFileTreeIcon(entry.name)
            )}
            <span className="truncate font-mono text-[11px]">{entry.name}</span>
          </span>
          <span className="shrink-0 font-mono text-[9.5px] text-muted-foreground/75 opacity-0 transition-opacity group-hover:opacity-100">
            {formatBytes(entry.size)}
          </span>
        </button>
      );
    });
  };

  if (!isConnected) {
    return (
      <div className="flex min-h-0 flex-1 items-center justify-center p-6">
        <div className="max-w-xs rounded-xl border border-dashed p-5 text-center text-[11.5px] text-muted-foreground">
          {t('workspace.sandbox.filesNeedSandbox')}
        </div>
      </div>
    );
  }

  const effectiveTreeWidth =
    containerWidth > 0 && containerWidth < 640
      ? Math.min(treeWidth, Math.max(140, Math.floor(containerWidth * 0.42)))
      : treeWidth;

  const explorerLeadingSlot = filePreview ? (
    <div className="flex shrink-0 items-center gap-1">
      <Button
        type="button"
        variant="ghost"
        size="xs"
        className="h-6 shrink-0 gap-1 px-1.5 text-[11px] font-medium text-foreground hover:bg-accent sm:hidden"
        onClick={() => {
          setTreeOpen(true);
          onClosePreview();
        }}
      >
        <ArrowLeft className="size-3.5" />
        <span>{isZh ? '文件' : 'Files'}</span>
      </Button>
      <Button
        type="button"
        variant={treeOpen ? 'secondary' : 'ghost'}
        size="icon-sm"
        className="hidden size-6 shrink-0 text-muted-foreground hover:text-foreground sm:inline-flex"
        title={treeOpen ? (isZh ? '收起目录树' : 'Hide explorer') : (isZh ? '展开目录树' : 'Show explorer')}
        aria-label={treeOpen ? (isZh ? '收起目录树' : 'Hide explorer') : (isZh ? '展开目录树' : 'Show explorer')}
        onClick={() => setTreeOpen((v) => !v)}
      >
        <PanelLeft className="size-3.5" />
      </Button>
    </div>
  ) : null;

  return (
    <div
      ref={containerRef}
      data-testid="sandbox-vscode-explorer"
      className="flex min-h-0 flex-1 overflow-hidden bg-background text-foreground"
    >
      {/* Hidden Upload Input */}
      {sessionId && !isErased && canEdit && (
        <input
          ref={uploadInputRef}
          type="file"
          className="hidden"
          onChange={onUploadFile}
        />
      )}

      {/* Left VS Code Directory Tree Sidebar (Mobile: full-width when no file preview active; hidden while previewing) */}
      {(treeOpen || (!filePreview && !readingFilePath)) && (
        <>
          <aside
            style={{ '--tree-w': `${effectiveTreeWidth}px` } as React.CSSProperties}
            aria-label={isZh ? '文件目录树' : 'File Explorer'}
            className={cn(
              'min-h-0 shrink-0 flex-col border-border/60 bg-muted/20 sm:w-[var(--tree-w)] sm:border-r',
              filePreview || readingFilePath
                ? 'hidden sm:flex'
                : treeOpen
                  ? 'flex w-full sm:w-[var(--tree-w)]'
                  : 'flex w-full sm:hidden',
            )}
          >
            {/* Explorer Header */}
            <div className="flex h-8 shrink-0 items-center justify-between gap-1 border-b border-border/60 px-2.5">
              <span className="truncate text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                {isZh ? '资源管理器' : 'EXPLORER'}
              </span>
              <div className="flex shrink-0 items-center gap-0.5">
                {sessionId && !isErased && canEdit && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    className="size-6 text-muted-foreground hover:text-foreground"
                    disabled={busyAction !== null}
                    title={t('workspace.sandbox.uploadFile')}
                    aria-label={t('workspace.sandbox.uploadFile')}
                    onClick={() => uploadInputRef.current?.click()}
                  >
                    <Upload className="size-3" />
                  </Button>
                )}
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-6 text-muted-foreground hover:text-foreground"
                  title={isZh ? '全部折叠' : 'Collapse all folders'}
                  aria-label={isZh ? '全部折叠' : 'Collapse all folders'}
                  onClick={handleCollapseAll}
                >
                  <ChevronsDownUp className="size-3" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-6 text-muted-foreground hover:text-foreground"
                  disabled={anyLoading}
                  title={isZh ? '刷新目录树' : 'Refresh explorer'}
                  aria-label={isZh ? '刷新目录树' : 'Refresh explorer'}
                  onClick={() => void refreshAllExpanded()}
                >
                  <RefreshCw className={cn('size-3', anyLoading && 'animate-spin')} />
                </Button>
              </div>
            </div>

            {/* Recursive Root Sections */}
            <div className="min-h-0 flex-1 overflow-y-auto py-1 select-none">
              {roots.map((root) => {
                const isOpen = Boolean(expandedDirs[root.path]);
                const count = dirEntries[root.path]?.length;
                const isBusyRoot = Boolean(loadingDirs[root.path]);
                return (
                  <div key={root.id} className="mb-0.5">
                    <button
                      type="button"
                      onClick={() => toggleDir(root.path)}
                      className="flex h-7 w-full cursor-pointer items-center justify-between gap-1 px-2 text-left text-[11px] font-semibold tracking-tight text-foreground/90 transition-colors hover:bg-accent/60"
                    >
                      <span className="flex min-w-0 items-center gap-1">
                        {isBusyRoot ? (
                          <Loader2 className="size-3 shrink-0 animate-spin text-muted-foreground" />
                        ) : isOpen ? (
                          <ChevronDown className="size-3 shrink-0 text-muted-foreground" />
                        ) : (
                          <ChevronRight className="size-3 shrink-0 text-muted-foreground" />
                        )}
                        <span className="truncate font-mono text-[10.5px] uppercase text-muted-foreground">
                          {root.label.replace(/^\//, '')}
                        </span>
                      </span>
                      {typeof count === 'number' && count > 0 && (
                        <span className="shrink-0 rounded-full bg-muted px-1.5 py-0.2 font-mono text-[9.5px] font-normal text-muted-foreground">
                          {count}
                        </span>
                      )}
                    </button>
                    {isOpen && (
                      <div className="relative">
                        <span
                          aria-hidden="true"
                          className="pointer-events-none absolute inset-y-0 left-[13px] w-px bg-border/50"
                        />
                        {renderTreeChildren(root.path, 1)}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </aside>

          {/* Subtle VS Code Sash Resize Handle */}
          {treeOpen && (
            <div
              role="separator"
              aria-orientation="vertical"
              aria-label={isZh ? '拖动调整目录树宽度' : 'Resize file tree'}
              onPointerDown={handleStartResize}
              onDoubleClick={() => setTreeWidth(216)}
              className="hidden w-1 shrink-0 cursor-col-resize bg-transparent transition-colors hover:bg-primary/35 sm:block"
            />
          )}
        </>
      )}

      {/* Right Editor / Content Preview Pane (2-layer header: Panel Tabs -> Single PreviewHost Action Bar) */}
      <div
        className={cn(
          'min-h-0 min-w-0 flex-1 flex-col overflow-hidden bg-card',
          filePreview || readingFilePath ? 'flex' : 'hidden sm:flex',
        )}
      >
        {filePreview ? (
          <FilePreviewPane
            file={filePreview}
            sessionId={sessionId}
            tenantId={tenantId}
            csrfToken={csrfToken}
            canEdit={Boolean(isConnected && sessionId && !isErased && canEdit)}
            onSaveContent={onSaveFile}
            onDownload={onDownloadFile}
            onClose={() => {
              onClosePreview();
            }}
            formatBytes={formatBytes}
            borderless
            leadingSlot={explorerLeadingSlot}
          />
        ) : (
          <div className="flex min-h-0 flex-1 flex-col">
            {!treeOpen && (
              <div className="flex h-8 shrink-0 items-center border-b border-border/60 px-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="xs"
                  className="h-6 gap-1.5 px-2 text-[11px] text-muted-foreground hover:text-foreground"
                  onClick={() => setTreeOpen(true)}
                >
                  <PanelLeft className="size-3.5" />
                  <span>{isZh ? '显示目录树' : 'Show Explorer'}</span>
                </Button>
              </div>
            )}
            <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2.5 px-6 text-center">
              {readingFilePath ? (
                <>
                  <Loader2 className="size-5 animate-spin text-muted-foreground" />
                  <p className="font-mono text-[11px] text-muted-foreground">
                    {readingFilePath.split('/').pop()}
                  </p>
                </>
              ) : (
                <>
                  <div className="flex size-10 items-center justify-center rounded-xl border border-border/70 bg-muted/50 text-muted-foreground">
                    <FileCode2 className="size-4.5" />
                  </div>
                  <div className="space-y-1">
                    <p className="text-xs font-medium text-foreground">
                      {isZh ? '选择文件查看内容' : 'Select a file to preview'}
                    </p>
                    <p className="max-w-[240px] text-[11px] leading-relaxed text-muted-foreground">
                      {isZh
                        ? '点击左侧目录树中的任意文件，即可在此预览或编辑代码、Markdown、表格与图片。'
                        : 'Click any file in the explorer tree on the left to inspect or edit code, Markdown, tables, or images.'}
                    </p>
                  </div>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
