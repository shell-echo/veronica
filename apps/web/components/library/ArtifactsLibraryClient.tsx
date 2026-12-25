'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Link from 'next/link';
import {
  AlertCircle,
  ArrowLeft,
  Blocks,
  Cloud,
  Code2,
  Download,
  ExternalLink,
  Eye,
  FileCode2,
  FileSpreadsheet,
  FileText,
  FolderArchive,
  HardDrive,
  Image as ImageIcon,
  LayoutGrid,
  List,
  Loader2,
  RefreshCw,
  Search,
} from 'lucide-react';
import { apiJson, safeAbort, type SessionInfoResponse } from '@/lib/studioApi';
import { deliveryPath, type Delivery } from '@/lib/workspace/artifacts';
import { PreviewHost } from '@/components/preview/PreviewHost';
import {
  browseStorageConnection,
  listStorageConnections,
  resolvePreviewDescriptor,
  type StorageBrowseEntry,
} from '@/lib/preview/api';
import type { PreviewDescriptor, StorageConnectionRecord } from '@/lib/preview/contract';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Separator } from '@/components/ui/separator';
import {
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar';
import { UserAccountMenu } from '@/components/navigation/UserAccountMenu';

type ArtifactCategory = 'all' | 'document' | 'code' | 'data' | 'media' | 'office' | 'other';

interface SessionRow {
  session_id: string;
  state?: string;
  status?: string;
  tombstone_digest?: string;
  updated_at?: number;
  created_at?: number;
}

interface IndexedArtifact {
  sessionId: string;
  file: Delivery;
  category: Exclude<ArtifactCategory, 'all'>;
}

function classifyDelivery(file: Delivery): Exclude<ArtifactCategory, 'all'> {
  const name = (file.filename || '').toLowerCase();
  const mime = (file.media_type || '').toLowerCase();
  if (mime.startsWith('image/') || /\.(png|jpe?g|gif|webp|svg)$/.test(name)) return 'media';
  if (/\.(csv|tsv|xlsx|xls|json|parquet)$/.test(name) || mime.includes('spreadsheet') || mime.includes('csv')) return 'data';
  if (/\.(pdf|docx|doc|pptx|ppt)$/.test(name) || mime === 'application/pdf' || mime.includes('officedocument')) return 'office';
  if (/\.(md|markdown|txt|rst)$/.test(name) || mime === 'text/markdown' || mime === 'text/plain') return 'document';
  if (/\.(html?|css|js|jsx|ts|tsx|py|go|rs|java|sh|yaml|yml|toml|sql)$/.test(name) || mime.includes('html')) return 'code';
  return 'other';
}

function categoryIcon(cat: Exclude<ArtifactCategory, 'all'>): React.ReactNode {
  switch (cat) {
    case 'document':
      return <FileText className="size-4 text-sky-600 dark:text-sky-400" />;
    case 'code':
      return <Code2 className="size-4 text-emerald-600 dark:text-emerald-400" />;
    case 'data':
      return <FileSpreadsheet className="size-4 text-amber-600 dark:text-amber-400" />;
    case 'media':
      return <ImageIcon className="size-4 text-violet-600 dark:text-violet-400" />;
    case 'office':
      return <FileText className="size-4 text-rose-600 dark:text-rose-400" />;
    default:
      return <FileCode2 className="size-4 text-muted-foreground" />;
  }
}

function formatBytes(bytes: number | undefined): string {
  if (!bytes || !Number.isFinite(bytes)) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export interface ArtifactsLibraryClientProps {
  sessionInfo: SessionInfoResponse;
  onRefreshSession?: () => Promise<void>;
  onLogout?: () => Promise<void>;
  /** When embedded inside Workspace's inset card, omit duplicate sidebar chrome and render a compact breadcrumb header. */
  embedded?: boolean;
  appIdOverride?: string;
  headerLeading?: React.ReactNode;
  onOpenSession?: (sessionId: string) => void;
}

/**
 * Cross-session Artifacts Library (Manus-inspired `资料库`) bounded strictly to the
 * authenticated caller's tenant and principal sessions.
 */
export function ArtifactsLibraryClient({
  sessionInfo,
  onRefreshSession,
  onLogout,
  embedded = false,
  appIdOverride,
  headerLeading,
  onOpenSession,
}: ArtifactsLibraryClientProps) {
  const { locale, t } = useI18n();
  const zh = locale === 'zh-CN';
  const [items, setItems] = useState<IndexedArtifact[]>([]);
  const [sessionsIndexed, setSessionsIndexed] = useState(0);
  const [category, setCategory] = useState<ArtifactCategory>('all');
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [appId, setAppId] = useState(appIdOverride ?? '');
  const [librarySourceTab, setLibrarySourceTab] = useState<'deliveries' | 'external'>('deliveries');
  const [activeDescriptor, setActiveDescriptor] = useState<PreviewDescriptor | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);

  // Governed Object Storage & Cloud FS browser state
  const [storageConns, setStorageConns] = useState<StorageConnectionRecord[]>([]);
  const [selectedConnId, setSelectedConnId] = useState<string>('');
  const [storagePrefix, setStoragePrefix] = useState<string>('');
  const [storageEntries, setStorageEntries] = useState<StorageBrowseEntry[]>([]);
  const [storageLoading, setStorageLoading] = useState(false);

  const abortRef = useRef<AbortController | null>(null);
  const storageAbortRef = useRef<AbortController | null>(null);
  const previewAbortRef = useRef<AbortController | null>(null);
  const seqRef = useRef(0);
  const storageSeqRef = useRef(0);
  const previewSeqRef = useRef(0);
  const csrf = sessionInfo.csrfToken ?? '';
  const tenantId = sessionInfo.session?.tenantId ?? '';

  const identityKey = `${sessionInfo.session?.tenantId ?? ''}:${sessionInfo.session?.principalId ?? ''}`;

  useEffect(() => {
    if (appIdOverride !== undefined) {
      setAppId(appIdOverride);
      return;
    }
    if (typeof window === 'undefined') return;
    const raw = new URLSearchParams(window.location.search).get('app')?.trim() || '';
    if (raw) setAppId(raw);
  }, [appIdOverride]);

  const loadLibrary = useCallback(async () => {
    safeAbort(abortRef.current);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const seq = ++seqRef.current;
    setLoading(true);
    setError(null);

    try {
      const sessRes = await apiJson<{ sessions?: SessionRow[] }>('/api/tenant/agent/sessions', {
        signal: ctrl.signal,
      });
      if (ctrl.signal.aborted || seq !== seqRef.current) return;
      if (!sessRes.ok) {
        setItems([]);
        setSessionsIndexed(0);
        setError(sessRes.error || t('library.loadError'));
        setLoading(false);
        return;
      }

      const activeSessions = (sessRes.data.sessions ?? [])
        .filter((s) => !s.tombstone_digest && s.state !== 'erased' && s.status !== 'erased')
        .slice(0, 15);
      setSessionsIndexed(activeSessions.length);

      const collected: IndexedArtifact[] = [];
      // Bounded batching (max 5 concurrent requests)
      for (let i = 0; i < activeSessions.length; i += 5) {
        const batch = activeSessions.slice(i, i + 5);
        const results = await Promise.all(
          batch.map((s) =>
            apiJson<{ files?: Delivery[]; artifacts?: Delivery[] }>(
              `/api/tenant/agent/sessions/${encodeURIComponent(s.session_id)}/artifacts`,
              { signal: ctrl.signal },
            ).then((res) => ({ sid: s.session_id, res })),
          ),
        );
        if (ctrl.signal.aborted || seq !== seqRef.current) return;
        for (const { sid, res } of results) {
          if (!res.ok) continue;
          const files = res.data.files ?? res.data.artifacts ?? [];
          for (const f of files) {
            if (f.status === 'available' || !f.status) {
              collected.push({
                sessionId: sid,
                file: f,
                category: classifyDelivery(f),
              });
            }
          }
        }
      }
      if (!ctrl.signal.aborted && seq === seqRef.current) {
        setItems(collected);
      }
    } catch (err) {
      if (!ctrl.signal.aborted && seq === seqRef.current) {
        setError(err instanceof Error ? err.message : t('library.loadError'));
      }
    } finally {
      if (!ctrl.signal.aborted && seq === seqRef.current) {
        setLoading(false);
      }
    }
  }, [t]);

  useEffect(() => {
    setItems([]);
    void loadLibrary();
    void listStorageConnections(false).then((res) => {
      if (res.ok && Array.isArray(res.data.items)) {
        const readable = res.data.items.filter((c) => c.state === 'active' || c.state === 'draining');
        setStorageConns(readable);
        if (readable[0] && !selectedConnId) {
          setSelectedConnId(readable[0].connection_id);
        }
      }
    });
    return () => safeAbort(abortRef.current);
  }, [identityKey, loadLibrary, selectedConnId]);

  const loadStorageDir = useCallback(async (connId: string, prefix = '') => {
    if (!connId) return;
    safeAbort(storageAbortRef.current);
    const ctrl = new AbortController();
    storageAbortRef.current = ctrl;
    const mySeq = ++storageSeqRef.current;
    setStorageLoading(true);
    const res = await browseStorageConnection(connId, { prefix, signal: ctrl.signal });
    if (ctrl.signal.aborted || mySeq !== storageSeqRef.current) return;
    setStorageLoading(false);
    if (res.ok) {
      setStorageEntries(res.data.entries ?? []);
    } else {
      setStorageEntries([]);
    }
  }, []);

  useEffect(() => {
    if (librarySourceTab === 'external' && selectedConnId) {
      void loadStorageDir(selectedConnId, storagePrefix);
    }
    return () => safeAbort(storageAbortRef.current);
  }, [librarySourceTab, selectedConnId, storagePrefix, loadStorageDir]);

  const openDeliveryPreview = useCallback(
    async (sessionId: string, revisionId: string) => {
      safeAbort(previewAbortRef.current);
      const ctrl = new AbortController();
      previewAbortRef.current = ctrl;
      const mySeq = ++previewSeqRef.current;
      setPreviewLoading(true);
      setPreviewError(null);
      const res = await resolvePreviewDescriptor(
        { kind: 'delivery_revision', session_id: sessionId, revision_id: revisionId },
        { csrfToken: csrf, appId: appId || undefined, signal: ctrl.signal },
      );
      if (ctrl.signal.aborted || mySeq !== previewSeqRef.current) return;
      setPreviewLoading(false);
      if (res.ok) setActiveDescriptor(res.descriptor);
      else setPreviewError(res.error);
    },
    [csrf, appId],
  );

  const openExternalEntryPreview = useCallback(
    async (conn: StorageConnectionRecord, entry: StorageBrowseEntry) => {
      if (entry.is_dir) {
        setStoragePrefix(entry.path.replace(/\/+$/, ''));
        return;
      }
      safeAbort(previewAbortRef.current);
      const ctrl = new AbortController();
      previewAbortRef.current = ctrl;
      const mySeq = ++previewSeqRef.current;
      setPreviewLoading(true);
      setPreviewError(null);
      const source =
        conn.backend_kind === 'object_storage'
          ? {
              kind: 'object_storage' as const,
              tenant_id: tenantId,
              connection_id: conn.connection_id,
              bucket: entry.bucket || conn.allowed_buckets?.[0],
              object_key: entry.path,
            }
          : {
              kind: 'cloud_fs' as const,
              tenant_id: tenantId,
              connection_id: conn.connection_id,
              relative_path: entry.path,
            };
      const res = await resolvePreviewDescriptor(source, {
        csrfToken: csrf,
        appId: appId || undefined,
        signal: ctrl.signal,
      });
      if (ctrl.signal.aborted || mySeq !== previewSeqRef.current) return;
      setPreviewLoading(false);
      if (res.ok) setActiveDescriptor(res.descriptor);
      else setPreviewError(res.error);
    },
    [csrf, appId, tenantId],
  );

  const q = query.trim().toLowerCase();
  const filtered = useMemo(() => {
    return items.filter((entry) => {
      if (category !== 'all' && entry.category !== category) return false;
      if (!q) return true;
      return (
        (entry.file.filename || '').toLowerCase().includes(q) ||
        (entry.file.media_type || '').toLowerCase().includes(q) ||
        entry.sessionId.toLowerCase().includes(q)
      );
    });
  }, [items, category, q]);

  const counts = useMemo(() => {
    const map: Record<ArtifactCategory, number> = {
      all: items.length,
      document: 0,
      code: 0,
      data: 0,
      media: 0,
      office: 0,
      other: 0,
    };
    for (const item of items) {
      map[item.category] += 1;
    }
    return map;
  }, [items]);

  const categories: ArtifactCategory[] = ['all', 'document', 'code', 'data', 'media', 'office', 'other'];

  const mainContent = (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-5 py-6 sm:px-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg font-semibold leading-snug tracking-tight text-foreground">{t('library.title')}</h1>
            <Badge variant="outline" className="font-mono text-[11px]">
              {t('library.sessionsScanned', { count: String(sessionsIndexed) })}
            </Badge>
          </div>
          <p className="max-w-2xl text-[13px] leading-relaxed text-muted-foreground">{t('library.subtitle')}</p>
        </div>
        {!embedded && (
          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-lg border bg-muted/40 p-0.5">
              <Button
                type="button"
                size="icon-sm"
                variant={viewMode === 'grid' ? 'secondary' : 'ghost'}
                className="size-7"
                onClick={() => setViewMode('grid')}
                aria-label="Grid view"
              >
                <LayoutGrid className="size-3.5" />
              </Button>
              <Button
                type="button"
                size="icon-sm"
                variant={viewMode === 'list' ? 'secondary' : 'ghost'}
                className="size-7"
                onClick={() => setViewMode('list')}
                aria-label="List view"
              >
                <List className="size-3.5" />
              </Button>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={loading}
              onClick={() => void loadLibrary()}
              className="gap-1.5"
            >
              <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
              <span>{t('common.refresh')}</span>
            </Button>
          </div>
        )}
      </div>

      {/* Source domain switcher: Session Deliveries vs Governed External Storage */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b pb-2.5">
        <div className="inline-flex rounded-lg border bg-muted/40 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setLibrarySourceTab('deliveries')}
            className={cn(
              'cursor-pointer rounded-md px-3 py-1 font-medium transition-colors',
              librarySourceTab === 'deliveries'
                ? 'bg-background text-foreground shadow-2xs'
                : 'text-muted-foreground hover:text-foreground',
            )}
          >
            {zh ? `会话交付物 (${items.length})` : `Deliveries (${items.length})`}
          </button>
          <button
            type="button"
            onClick={() => setLibrarySourceTab('external')}
            className={cn(
              'inline-flex cursor-pointer items-center gap-1.5 rounded-md px-3 py-1 font-medium transition-colors',
              librarySourceTab === 'external'
                ? 'bg-background text-foreground shadow-2xs'
                : 'text-muted-foreground hover:text-foreground',
            )}
          >
            <Cloud className="size-3.5" />
            {zh ? `外部存储 (${storageConns.length})` : `External Storage (${storageConns.length})`}
          </button>
        </div>
        {previewLoading && (
          <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
            <Loader2 className="size-3.5 animate-spin" />
            {zh ? '正在解析受权预览…' : 'Resolving authorized preview…'}
          </span>
        )}
      </div>

      {previewError && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-2 text-xs text-destructive">
          <AlertCircle className="size-3.5 shrink-0" />
          <span>{previewError}</span>
        </div>
      )}

      {activeDescriptor && (
        <div className="h-[480px] min-h-[360px] w-full">
          <PreviewHost
            descriptor={activeDescriptor}
            csrfToken={csrf}
            tenantId={tenantId}
            onDescriptorUpdated={setActiveDescriptor}
            onRefreshDescriptor={async () => {
              const seq = ++previewSeqRef.current;
              const targetSource = activeDescriptor.source;
              const res = await resolvePreviewDescriptor(targetSource, {
                csrfToken: csrf,
                appId: appId || undefined,
              });
              if (seq !== previewSeqRef.current) return;
              if (res.ok) setActiveDescriptor(res.descriptor);
            }}
            onClose={() => {
              previewSeqRef.current += 1;
              setActiveDescriptor(null);
            }}
          />
        </div>
      )}

      {librarySourceTab === 'external' ? (
        <div className="space-y-3 rounded-xl border bg-card p-4">
          {storageConns.length === 0 ? (
            <div className="py-8 text-center text-xs text-muted-foreground">
              {zh
                ? '当前租户尚未启用对象存储或云文件系统连接。管理员可在「管理控制台 → 预览与存储治理」中配置。'
                : 'No active Object Storage or Cloud FS connections. Configure them in Admin Console -> Preview & Storage.'}
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={selectedConnId}
                  onChange={(e) => {
                    setSelectedConnId(e.target.value);
                    setStoragePrefix('');
                  }}
                  className="h-8 rounded-md border bg-background px-2.5 text-xs"
                >
                  {storageConns.map((c) => (
                    <option key={c.connection_id} value={c.connection_id}>
                      [{c.backend_kind === 'object_storage' ? 'S3/OSS/GCS' : 'Cloud FS'}] {c.display_name} ({c.connection_id})
                    </option>
                  ))}
                </select>
                <Input
                  value={storagePrefix}
                  onChange={(e) => setStoragePrefix(e.target.value)}
                  placeholder={zh ? '前缀 / 相对目录（可选）' : 'Prefix / subpath (optional)'}
                  className="h-8 max-w-xs font-mono text-xs"
                />
                <Button
                  type="button"
                  size="xs"
                  variant="outline"
                  className="h-8 gap-1 px-2.5 text-xs"
                  disabled={storageLoading}
                  onClick={() => void loadStorageDir(selectedConnId, storagePrefix)}
                >
                  <RefreshCw className={cn('size-3', storageLoading && 'animate-spin')} />
                  {zh ? '浏览' : 'Browse'}
                </Button>
              </div>
              {storageLoading ? (
                <div className="py-6 text-center text-xs text-muted-foreground">{t('common.loading')}</div>
              ) : storageEntries.length === 0 ? (
                <div className="py-6 text-center text-xs text-muted-foreground">
                  {zh ? '当前目录下无可读文件' : 'No readable entries in this prefix'}
                </div>
              ) : (
                <div className="divide-y rounded-lg border">
                  {storageEntries.map((entry) => {
                    const activeConn = storageConns.find((c) => c.connection_id === selectedConnId);
                    return (
                      <div key={entry.path} className="flex items-center justify-between gap-3 px-3 py-2 text-xs">
                        <div className="flex min-w-0 items-center gap-2">
                          {activeConn?.backend_kind === 'object_storage' ? (
                            <Cloud className="size-3.5 shrink-0 text-sky-500" />
                          ) : (
                            <HardDrive className="size-3.5 shrink-0 text-amber-500" />
                          )}
                          <span className="truncate font-mono">{entry.path}</span>
                          {!entry.is_dir && (
                            <span className="shrink-0 font-mono text-[10px] text-muted-foreground">
                              {formatBytes(entry.size)}
                            </span>
                          )}
                        </div>
                        {activeConn && (
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            className="h-6 gap-1 px-2 text-[10.5px]"
                            onClick={() => void openExternalEntryPreview(activeConn, entry)}
                          >
                            <Eye className="size-3" />
                            {entry.is_dir ? (zh ? '进入' : 'Open') : zh ? '预览 / 编辑' : 'Preview / Edit'}
                          </Button>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </>
          )}
        </div>
      ) : (
      <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-1.5">
              {categories.map((cat) => (
                <Button
                  key={cat}
                  type="button"
                  size="xs"
                  variant={category === cat ? 'secondary' : 'ghost'}
                  className="h-7 text-xs"
                  onClick={() => setCategory(cat)}
                >
                  {t(`library.filter.${cat}` as Parameters<typeof t>[0])} ({counts[cat]})
                </Button>
              ))}
            </div>
            <div className="relative w-full sm:w-72">
              <Search className="pointer-events-none absolute top-2.5 left-2.5 size-3.5 text-muted-foreground" />
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t('library.searchPlaceholder')}
                className="h-8 pl-8 text-xs"
              />
            </div>
          </div>

          {error && (
            <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
              <AlertCircle className="size-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <div className="rounded-xl border border-dashed p-10 text-center text-xs text-muted-foreground">
              {t('common.loading')}
            </div>
          ) : filtered.length === 0 ? (
            <div className="rounded-xl border border-dashed p-10 text-center text-sm text-muted-foreground">
              {t('library.empty')}
            </div>
          ) : viewMode === 'grid' ? (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {filtered.map((entry) => {
                const downloadHref = deliveryPath(entry.sessionId, entry.file.revision_id, 'content');
                const sessionHref = `/chat/${encodeURIComponent(entry.sessionId)}${appId ? `?app=${encodeURIComponent(appId)}` : ''}`;
                return (
                  <div
                    key={`${entry.sessionId}:${entry.file.revision_id}`}
                    className="flex flex-col justify-between gap-3 rounded-xl border bg-card p-4 shadow-2xs transition-colors hover:border-primary/40"
                  >
                    <div className="space-y-2">
                      <div className="flex items-start gap-2.5">
                        <span className="inline-flex size-9 shrink-0 items-center justify-center rounded-xl border bg-muted/40">
                          {categoryIcon(entry.category)}
                        </span>
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-sm font-semibold" title={entry.file.filename}>
                            {entry.file.filename}
                          </div>
                          <div className="truncate font-mono text-[11px] text-muted-foreground">
                            {entry.file.media_type} · {formatBytes(entry.file.byte_length)}
                          </div>
                        </div>
                      </div>
                      <div className="truncate font-mono text-[10px] text-muted-foreground">
                        session: {entry.sessionId}
                      </div>
                    </div>

                    <div className="flex items-center justify-between gap-2 border-t border-border/50 pt-2.5 text-xs">
                      <div className="flex items-center gap-3">
                        <button
                          type="button"
                          onClick={() => void openDeliveryPreview(entry.sessionId, entry.file.revision_id)}
                          className="inline-flex cursor-pointer items-center gap-1 font-medium text-primary hover:underline"
                        >
                          <Eye className="size-3" />
                          <span>{zh ? '预览' : 'Preview'}</span>
                        </button>
                        {onOpenSession ? (
                          <button
                            type="button"
                            onClick={() => onOpenSession(entry.sessionId)}
                            className="inline-flex cursor-pointer items-center gap-1 text-muted-foreground hover:text-foreground"
                          >
                            <ExternalLink className="size-3" />
                            <span>{t('library.openSession')}</span>
                          </button>
                        ) : (
                          <Link href={sessionHref} className="inline-flex items-center gap-1 text-muted-foreground hover:text-foreground">
                            <ExternalLink className="size-3" />
                            <span>{t('library.openSession')}</span>
                          </Link>
                        )}
                      </div>
                      <a
                        href={downloadHref}
                        download={entry.file.filename}
                        className="inline-flex items-center gap-1 text-muted-foreground hover:text-foreground"
                      >
                        <Download className="size-3" />
                        <span>{t('library.download')}</span>
                      </a>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="divide-y rounded-xl border bg-card">
              {filtered.map((entry) => {
                const downloadHref = deliveryPath(entry.sessionId, entry.file.revision_id, 'content');
                const sessionHref = `/chat/${encodeURIComponent(entry.sessionId)}${appId ? `?app=${encodeURIComponent(appId)}` : ''}`;
                return (
                  <div
                    key={`${entry.sessionId}:${entry.file.revision_id}`}
                    className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs"
                  >
                    <div className="flex min-w-0 items-center gap-2.5">
                      {categoryIcon(entry.category)}
                      <div className="min-w-0">
                        <div className="truncate font-medium text-foreground">{entry.file.filename}</div>
                        <div className="truncate font-mono text-[10px] text-muted-foreground">
                          {entry.sessionId} · {entry.file.media_type} · {formatBytes(entry.file.byte_length)}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <button
                        type="button"
                        onClick={() => void openDeliveryPreview(entry.sessionId, entry.file.revision_id)}
                        className="cursor-pointer font-medium text-primary hover:underline"
                      >
                        {zh ? '预览' : 'Preview'}
                      </button>
                      {onOpenSession ? (
                        <button
                          type="button"
                          onClick={() => onOpenSession(entry.sessionId)}
                          className="cursor-pointer text-muted-foreground hover:text-foreground"
                        >
                          {t('library.openSession')}
                        </button>
                      ) : (
                        <Link href={sessionHref} className="text-muted-foreground hover:text-foreground">
                          {t('library.openSession')}
                        </Link>
                      )}
                      <a href={downloadHref} download={entry.file.filename} className="text-muted-foreground hover:text-foreground">
                        {t('library.download')}
                      </a>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
      </>
      )}
        </div>
  );

  if (embedded) {
    return (
      <div className="flex h-full min-h-0 flex-1 flex-col overflow-hidden">
        <header className="flex h-11 shrink-0 items-center justify-between gap-3 border-b border-border/60 px-3 sm:px-4">
          <div className="flex min-w-0 items-center gap-2">
            {headerLeading}
            <Separator orientation="vertical" className="h-4" />
            <div className="flex min-w-0 items-center gap-1.5 text-xs text-muted-foreground">
              <span className="shrink-0">{t('shell.nav.workspace')}</span>
              <span aria-hidden="true" className="text-border">/</span>
              <span className="truncate font-medium text-foreground/90">{t('library.title')}</span>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <div className="inline-flex rounded-lg border bg-muted/40 p-0.5">
              <Button
                type="button"
                size="icon-sm"
                variant={viewMode === 'grid' ? 'secondary' : 'ghost'}
                className="size-6"
                onClick={() => setViewMode('grid')}
                aria-label="Grid view"
              >
                <LayoutGrid className="size-3.5" />
              </Button>
              <Button
                type="button"
                size="icon-sm"
                variant={viewMode === 'list' ? 'secondary' : 'ghost'}
                className="size-6"
                onClick={() => setViewMode('list')}
                aria-label="List view"
              >
                <List className="size-3.5" />
              </Button>
            </div>
            <Button
              type="button"
              variant="outline"
              size="xs"
              disabled={loading}
              onClick={() => void loadLibrary()}
              className="h-7 gap-1.5 px-2.5 text-xs"
            >
              <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
              <span>{t('common.refresh')}</span>
            </Button>
          </div>
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto">{mainContent}</div>
      </div>
    );
  }

  return (
    <div className="flex h-full min-h-0 flex-1 overflow-hidden bg-sidebar/50">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-sidebar-border bg-sidebar p-2 md:flex">
        <SidebarHeader className="px-2 py-2">
          <div className="flex items-center gap-2 text-sm font-semibold tracking-tight">
            <FolderArchive className="size-4 text-primary" />
            <span>{t('library.navLabel')}</span>
          </div>
        </SidebarHeader>

        <SidebarContent className="px-1">
          <SidebarMenu>
            {categories.map((cat) => (
              <SidebarMenuItem key={cat}>
                <SidebarMenuButton isActive={category === cat} onClick={() => setCategory(cat)}>
                  <span className="flex-1 truncate">{t(`library.filter.${cat}` as Parameters<typeof t>[0])}</span>
                  <span className="font-mono text-[10px] text-muted-foreground">{counts[cat]}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>

          <div className="mt-4 border-t border-sidebar-border/60 pt-3">
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton asChild>
                  <Link href={appId ? `/capabilities?app=${encodeURIComponent(appId)}` : '/capabilities'}>
                    <Blocks className="size-4" />
                    <span>{t('capabilities.title')}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton asChild>
                  <Link href={appId ? `/workspace?app=${encodeURIComponent(appId)}` : '/workspace'}>
                    <ArrowLeft className="size-4" />
                    <span>{t('capabilities.backToWorkspace')}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </div>
        </SidebarContent>

        <SidebarFooter className="mt-auto border-t border-sidebar-border/60 px-1 pt-2 pb-0.5">
          <UserAccountMenu
            sessionInfo={sessionInfo}
            variant="sidebar"
            onRefreshSession={onRefreshSession}
            onLogout={onLogout}
          />
        </SidebarFooter>
      </aside>

      <SidebarInset className="m-0 min-h-0 flex-1 overflow-y-auto md:m-2 md:rounded-xl md:border md:shadow-xs">
        {mainContent}
      </SidebarInset>
    </div>
  );
}
