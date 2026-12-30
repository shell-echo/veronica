import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link } from 'react-router';
import {
  AlertCircle,
  ArrowLeft,
  ArrowUp,
  Blocks,
  ChevronLeft,
  ChevronRight,
  Cloud,
  Code2,
  Download,
  ExternalLink,
  Eye,
  FileArchive,
  FileText,
  Folder,
  FolderKanban,
  HardDrive,
  Image as ImageIcon,
  Layers,
  LayoutGrid,
  List,
  Loader2,
  Maximize2,
  Minimize2,
  Package,
  Presentation,
  RefreshCw,
  Search,
  Table2,
  X,
} from 'lucide-react';
import { apiJson, safeAbort, type SessionInfoResponse } from '@/lib/studioApi';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import { deliveryPath, type Delivery } from '@/lib/workspace/artifacts';
import {
  buildSessionPrefsScope,
  loadSessionPreferences,
  SESSION_PREFS_EVENT,
  type SessionPreferenceMap,
} from '@/lib/workspace/sessionPreferences';
import { PreviewHost } from '@/components/preview/PreviewHost';
import {
  browseStorageConnection,
  listStorageConnections,
  resolvePreviewDescriptor,
  type StorageBrowseEntry,
} from '@/lib/preview/api';
import type { PreviewDescriptor, StorageConnectionRecord } from '@/lib/preview/contract';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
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
import { AdminSectionIcon } from '@/components/ui/semanticIcons';

type ArtifactCategory = 'all' | 'document' | 'code' | 'data' | 'media' | 'office' | 'other';

function LibraryCategoryIcon({ cat, className }: { cat: ArtifactCategory; className?: string }) {
  const cls = cn('size-3.5 shrink-0', className);
  switch (cat) {
    case 'all':
      return <Layers className={cn(cls, 'text-indigo-600 dark:text-indigo-400')} aria-hidden="true" />;
    case 'document':
      return <FileText className={cn(cls, 'text-blue-600 dark:text-blue-400')} aria-hidden="true" />;
    case 'code':
      return <Code2 className={cn(cls, 'text-violet-600 dark:text-violet-400')} aria-hidden="true" />;
    case 'data':
      return <Table2 className={cn(cls, 'text-emerald-600 dark:text-emerald-400')} aria-hidden="true" />;
    case 'media':
      return <ImageIcon className={cn(cls, 'text-rose-600 dark:text-rose-400')} aria-hidden="true" />;
    case 'office':
      return <Presentation className={cn(cls, 'text-amber-600 dark:text-amber-400')} aria-hidden="true" />;
    case 'other':
    default:
      return <FileArchive className={cn(cls, 'text-muted-foreground')} aria-hidden="true" />;
  }
}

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

type ActivePreviewTarget =
  | {
      kind: 'delivery';
      key: string;
      sessionId: string;
      file: Delivery;
      category: Exclude<ArtifactCategory, 'all'>;
    }
  | {
      kind: 'external';
      key: string;
      conn: StorageConnectionRecord;
      entry: StorageBrowseEntry;
    };

const SAFE_THUMB_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp', 'image/gif']);
const MAX_THUMB_BYTES = 8 * 1024 * 1024;
const inflightLibraryThumbs = new Map<string, Promise<Blob | null>>();

function fetchLibraryThumbBlob(url: string, mediaType: string, cacheKey: string): Promise<Blob | null> {
  const existing = inflightLibraryThumbs.get(cacheKey);
  if (existing) return existing;
  // Never pass AbortSignal to window.fetch in Next.js 16 dev mode (avoids Runtime Error Overlay on StrictMode unmount).
  const pending = fetch(url, {
    credentials: 'same-origin',
    redirect: 'error',
    cache: 'no-store',
  })
    .then((res) => (res.ok ? res.arrayBuffer() : null))
    .then((buf) => (buf && buf.byteLength > 0 && buf.byteLength <= MAX_THUMB_BYTES ? new Blob([buf], { type: mediaType }) : null))
    .catch(() => null)
    .finally(() => {
      if (inflightLibraryThumbs.get(cacheKey) === pending) {
        inflightLibraryThumbs.delete(cacheKey);
      }
    });
  inflightLibraryThumbs.set(cacheKey, pending);
  return pending;
}

function LibraryImageThumb({ identityKey, sessionId, file }: { identityKey: string; sessionId: string; file: Delivery }) {
  const [url, setUrl] = useState<string | null>(null);
  const [visible, setVisible] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const eligible =
    SAFE_THUMB_TYPES.has((file.media_type || '').toLowerCase()) &&
    file.byte_length > 0 &&
    file.byte_length <= MAX_THUMB_BYTES;

  useEffect(() => {
    if (!eligible) return;
    const node = containerRef.current;
    if (!node || typeof IntersectionObserver === 'undefined') {
      setVisible(true);
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { rootMargin: '160px' },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [eligible]);

  useEffect(() => {
    if (!eligible || !visible) {
      setUrl(null);
      return;
    }
    let cancelled = false;
    let objUrl: string | null = null;
    const href = deliveryPath(sessionId, file.revision_id, 'content');
    const key = `${identityKey}:${sessionId}:${file.revision_id}:${file.sha256 || ''}`;
    void fetchLibraryThumbBlob(href, file.media_type, key).then((blob) => {
      if (cancelled || !blob) return;
      objUrl = URL.createObjectURL(blob);
      setUrl(objUrl);
    });
    return () => {
      cancelled = true;
      if (objUrl) URL.revokeObjectURL(objUrl);
    };
  }, [eligible, visible, identityKey, sessionId, file.revision_id, file.media_type, file.sha256]);

  if (!url) {
    return (
      <div ref={containerRef} className="flex h-32 w-full items-center justify-center bg-muted/40 text-muted-foreground/60">
        <ImageIcon className="size-6" />
      </div>
    );
  }
  return (
    <div ref={containerRef} className="relative h-32 w-full overflow-hidden bg-zinc-950/90">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={url}
        alt={file.filename}
        loading="lazy"
        className="h-full w-full object-cover object-top transition-transform duration-300 group-hover:scale-[1.03]"
      />
    </div>
  );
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
  onOpenSession?: (sessionId: string, artifactRevisionId?: string) => void;
  /** Optional session title map from parent workspace for immediate display consistency. */
  sessionTitles?: Record<string, string>;
}

/**
 * Cross-session Artifacts Library (`资料库`) bounded strictly to the
 * authenticated caller's tenant and principal sessions, with full-viewport modal preview.
 */
export function ArtifactsLibraryClient({
  sessionInfo,
  onRefreshSession,
  onLogout,
  embedded = false,
  appIdOverride,
  headerLeading,
  onOpenSession,
  sessionTitles,
}: ArtifactsLibraryClientProps) {
  const { locale, t } = useI18n();
  const zh = locale === 'zh-CN';
  const [items, setItems] = useState<IndexedArtifact[]>([]);
  const [sessionsIndexed, setSessionsIndexed] = useState(0);
  const [category, setCategory] = useState<ArtifactCategory>('all');
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const [appId, setAppId] = useState(appIdOverride ?? '');
  const [librarySourceTab, setLibrarySourceTab] = useState<'deliveries' | 'external'>('deliveries');

  // Full-viewport Preview Modal state
  const [previewTarget, setPreviewTarget] = useState<ActivePreviewTarget | null>(null);
  const [activeDescriptor, setActiveDescriptor] = useState<PreviewDescriptor | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [previewFullscreen, setPreviewFullscreen] = useState(false);

  // Governed Object Storage & Cloud FS browser state
  const [storageConns, setStorageConns] = useState<StorageConnectionRecord[]>([]);
  const [selectedConnId, setSelectedConnId] = useState<string>('');
  const [storagePrefix, setStoragePrefix] = useState<string>('');
  const [storageEntries, setStorageEntries] = useState<StorageBrowseEntry[]>([]);
  const [storageLoading, setStorageLoading] = useState(false);

  const csrf = sessionInfo.csrfToken ?? '';
  const tenantId = sessionInfo.session?.tenantId ?? '';
  const principalId = sessionInfo.session?.principalId ?? '';
  const identityKey = `${tenantId}:${principalId}`;
  const prefsScope = useMemo(() => buildSessionPrefsScope(tenantId, principalId), [tenantId, principalId]);
  const [sessionPrefs, setSessionPrefs] = useState<SessionPreferenceMap>({});

  const abortRef = useRef<AbortController | null>(null);
  const storageAbortRef = useRef<AbortController | null>(null);
  const previewAbortRef = useRef<AbortController | null>(null);
  const seqRef = useRef(0);
  const storageSeqRef = useRef(0);
  const previewSeqRef = useRef(0);
  const connSeqRef = useRef(0);
  const prevFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    setSessionPrefs(loadSessionPreferences(prefsScope));
    if (!prefsScope || typeof window === 'undefined') return;
    const onChanged = () => setSessionPrefs(loadSessionPreferences(prefsScope));
    window.addEventListener(SESSION_PREFS_EVENT, onChanged);
    window.addEventListener('storage', onChanged);
    return () => {
      window.removeEventListener(SESSION_PREFS_EVENT, onChanged);
      window.removeEventListener('storage', onChanged);
    };
  }, [prefsScope]);

  const resolveSessionLabel = useCallback(
    (sid: string) => {
      const custom = sessionPrefs[sid]?.title?.trim();
      if (custom) return custom;
      const fallback = sessionTitles?.[sid]?.trim();
      if (fallback) return fallback;
      return sid;
    },
    [sessionPrefs, sessionTitles],
  );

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
        .slice(0, 20);
      setSessionsIndexed(activeSessions.length);

      const collected: IndexedArtifact[] = [];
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

  // Full identity-boundary reset: clear stale previews, storage connections, and in-flight seqs (P1-06)
  useEffect(() => {
    safeAbort(previewAbortRef.current);
    safeAbort(storageAbortRef.current);
    previewSeqRef.current += 1;
    storageSeqRef.current += 1;
    const myConnSeq = ++connSeqRef.current;
    setPreviewTarget(null);
    setActiveDescriptor(null);
    setPreviewLoading(false);
    setPreviewError(null);
    setPreviewFullscreen(false);
    setStorageConns([]);
    setSelectedConnId('');
    setStoragePrefix('');
    setStorageEntries([]);
    setItems([]);
    void loadLibrary();
    void listStorageConnections(false).then((res) => {
      if (myConnSeq !== connSeqRef.current) return;
      if (res.ok && Array.isArray(res.data.items)) {
        const readable = res.data.items.filter((c) => c.state === 'active' || c.state === 'draining');
        setStorageConns(readable);
        if (readable[0]) {
          setSelectedConnId(readable[0].connection_id);
        }
      }
    });
    return () => {
      safeAbort(abortRef.current);
      safeAbort(previewAbortRef.current);
      safeAbort(storageAbortRef.current);
    };
  }, [identityKey, loadLibrary]);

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

  const previewUnsavedRef = useRef<{ hasUnsaved: boolean; isSaving: boolean }>({
    hasUnsaved: false,
    isSaving: false,
  });
  const [previewIsSaving, setPreviewIsSaving] = useState(false);
  const [pendingOuterAction, setPendingOuterAction] = useState<{ label: string; run: () => void } | null>(null);

  const performClosePreview = useCallback(() => {
    safeAbort(previewAbortRef.current);
    previewSeqRef.current += 1;
    previewUnsavedRef.current = { hasUnsaved: false, isSaving: false };
    setPreviewIsSaving(false);
    setPendingOuterAction(null);
    setPreviewTarget(null);
    setActiveDescriptor(null);
    setPreviewLoading(false);
    setPreviewError(null);
    setPreviewFullscreen(false);
    const prev = prevFocusRef.current;
    prevFocusRef.current = null;
    if (prev && typeof prev.focus === 'function') {
      window.setTimeout(() => prev.focus(), 0);
    }
  }, []);

  const guardOuterPreviewAction = useCallback(
    (label: string, action: () => void) => {
      if (previewUnsavedRef.current.isSaving) {
        toast.info(
          zh
            ? '文档正在保存，请等待保存确认后再关闭或切换。'
            : 'Document save is still in progress; wait for confirmation before closing or switching.',
        );
        return;
      }
      if (previewUnsavedRef.current.hasUnsaved) {
        setPendingOuterAction({ label, run: action });
        return;
      }
      setPendingOuterAction(null);
      action();
    },
    [zh],
  );

  const closePreview = useCallback(() => {
    guardOuterPreviewAction(zh ? '关闭预览窗口' : 'close preview', performClosePreview);
  }, [guardOuterPreviewAction, performClosePreview, zh]);

  const openDeliveryPreview = useCallback(
    async (entry: IndexedArtifact) => {
      if (!prevFocusRef.current && typeof document !== 'undefined' && document.activeElement instanceof HTMLElement) {
        prevFocusRef.current = document.activeElement;
      }
      safeAbort(previewAbortRef.current);
      const ctrl = new AbortController();
      previewAbortRef.current = ctrl;
      const mySeq = ++previewSeqRef.current;
      const key = `${entry.sessionId}:${entry.file.revision_id}`;
      setPreviewTarget({
        kind: 'delivery',
        key,
        sessionId: entry.sessionId,
        file: entry.file,
        category: entry.category,
      });
      setActiveDescriptor(null);
      setPreviewLoading(true);
      setPreviewError(null);
      const res = await resolvePreviewDescriptor(
        { kind: 'delivery_revision', session_id: entry.sessionId, revision_id: entry.file.revision_id },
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
      setPreviewTarget({
        kind: 'external',
        key: `${conn.connection_id}:${entry.path}`,
        conn,
        entry,
      });
      setActiveDescriptor(null);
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
      const sessionTitle = resolveSessionLabel(entry.sessionId).toLowerCase();
      return (
        (entry.file.filename || '').toLowerCase().includes(q) ||
        (entry.file.media_type || '').toLowerCase().includes(q) ||
        entry.sessionId.toLowerCase().includes(q) ||
        sessionTitle.includes(q)
      );
    });
  }, [items, category, q, resolveSessionLabel]);

  const externalFileEntries = useMemo(
    () => storageEntries.filter((e) => !e.is_dir),
    [storageEntries],
  );

  // Prev / Next navigation index inside the preview modal
  const previewNav = useMemo(() => {
    if (!previewTarget) return { index: -1, total: 0, prev: null as (() => void) | null, next: null as (() => void) | null };
    if (previewTarget.kind === 'delivery') {
      const idx = filtered.findIndex((e) => `${e.sessionId}:${e.file.revision_id}` === previewTarget.key);
      if (idx < 0) return { index: -1, total: filtered.length, prev: null, next: null };
      return {
        index: idx,
        total: filtered.length,
        prev: idx > 0 ? () => void openDeliveryPreview(filtered[idx - 1]) : null,
        next: idx < filtered.length - 1 ? () => void openDeliveryPreview(filtered[idx + 1]) : null,
      };
    }
    const idx = externalFileEntries.findIndex(
      (e) => `${previewTarget.conn.connection_id}:${e.path}` === previewTarget.key,
    );
    if (idx < 0) return { index: -1, total: externalFileEntries.length, prev: null, next: null };
    return {
      index: idx,
      total: externalFileEntries.length,
      prev:
        idx > 0
          ? () => void openExternalEntryPreview(previewTarget.conn, externalFileEntries[idx - 1])
          : null,
      next:
        idx < externalFileEntries.length - 1
          ? () => void openExternalEntryPreview(previewTarget.conn, externalFileEntries[idx + 1])
          : null,
    };
  }, [previewTarget, filtered, externalFileEntries, openDeliveryPreview, openExternalEntryPreview]);

  // Keyboard shortcuts while preview modal is open: Esc to close, Left/Right to flip artifacts
  useEffect(() => {
    if (!previewTarget) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.defaultPrevented) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        closePreview();
        return;
      }
      const tag = (e.target as HTMLElement | null)?.tagName?.toLowerCase();
      const editable =
        tag === 'input' ||
        tag === 'textarea' ||
        tag === 'select' ||
        Boolean((e.target as HTMLElement | null)?.isContentEditable) ||
        Boolean((e.target as HTMLElement | null)?.closest('.monaco-editor'));
      if (editable) return;
      if (e.key === 'ArrowLeft' && previewNav.prev) {
        e.preventDefault();
        guardOuterPreviewAction(zh ? '切换上一个产物' : 'switch to previous artifact', () => previewNav.prev?.());
      } else if (e.key === 'ArrowRight' && previewNav.next) {
        e.preventDefault();
        guardOuterPreviewAction(zh ? '切换下一个产物' : 'switch to next artifact', () => previewNav.next?.());
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [previewTarget, previewNav, closePreview, guardOuterPreviewAction, zh]);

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

  const storageBreadcrumbs = useMemo(() => {
    const clean = storagePrefix.replace(/^\/+|\/+$/g, '');
    if (!clean) return [];
    const parts = clean.split('/').filter(Boolean);
    return parts.map((label, i) => ({
      label,
      prefix: parts.slice(0, i + 1).join('/'),
    }));
  }, [storagePrefix]);

  const retryActivePreview = useCallback(() => {
    if (!previewTarget) return;
    if (previewTarget.kind === 'delivery') {
      void openDeliveryPreview({
        sessionId: previewTarget.sessionId,
        file: previewTarget.file,
        category: previewTarget.category,
      });
    } else {
      void openExternalEntryPreview(previewTarget.conn, previewTarget.entry);
    }
  }, [previewTarget, openDeliveryPreview, openExternalEntryPreview]);

  const previewModal =
    previewTarget && typeof document !== 'undefined'
      ? createPortal(
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-3 backdrop-blur-[2px] sm:p-5"
            role="dialog"
            aria-modal="true"
            aria-label={
              previewTarget.kind === 'delivery'
                ? previewTarget.file.filename
                : previewTarget.entry.name || previewTarget.entry.path
            }
            onClick={closePreview}
          >
            <div
              className={cn(
                'flex flex-col overflow-hidden rounded-2xl border border-border/80 bg-background shadow-2xl transition-[border-color,box-shadow] duration-150',
                previewFullscreen
                  ? 'h-[96dvh] w-[98vw]'
                  : 'h-[min(88dvh,860px)] w-[min(94vw,1240px)]',
              )}
              onClick={(e) => e.stopPropagation()}
            >
              {/* Modal Top Bar (wraps gracefully on narrow viewports, close button always visible) */}
              <div className="flex min-h-12 shrink-0 flex-wrap items-center justify-between gap-2 border-b border-border/70 bg-muted/25 px-3 py-1.5 sm:flex-nowrap sm:px-4">
                <div className="flex min-w-0 items-center gap-2.5">
                  <span className="inline-flex size-7 shrink-0 items-center justify-center rounded-lg border bg-background">
                    {previewTarget.kind === 'delivery' ? (
                      <FileTypeIcon
                        filename={previewTarget.file.filename}
                        mediaType={previewTarget.file.media_type}
                        className="size-4"
                      />
                    ) : previewTarget.conn.backend_kind === 'object_storage' ? (
                      <Cloud className="size-3.5 text-sky-500" />
                    ) : (
                      <HardDrive className="size-3.5 text-amber-500" />
                    )}
                  </span>
                  <div className="min-w-0">
                    <div className="truncate text-xs font-semibold text-foreground sm:text-[13px]">
                      {previewTarget.kind === 'delivery'
                        ? previewTarget.file.filename
                        : previewTarget.entry.name || previewTarget.entry.path}
                    </div>
                    <div className="flex items-center gap-1.5 truncate font-mono text-[10px] text-muted-foreground">
                      {previewTarget.kind === 'delivery' ? (
                        <>
                          <span className="truncate">{resolveSessionLabel(previewTarget.sessionId)}</span>
                          <span>·</span>
                          <span className="tabular-nums">{formatBytes(previewTarget.file.byte_length)}</span>
                        </>
                      ) : (
                        <>
                          <span className="truncate">{previewTarget.conn.display_name}</span>
                          <span>·</span>
                          <span className="truncate">{previewTarget.entry.path}</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-1.5">
                  {previewNav.total > 1 && previewNav.index >= 0 && (
                    <div className="mr-1 inline-flex items-center gap-0.5 rounded-lg border bg-background/80 p-0.5">
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        className="size-6"
                        disabled={!previewNav.prev}
                        onClick={() =>
                          guardOuterPreviewAction(zh ? '切换上一个产物' : 'switch to previous artifact', () =>
                            previewNav.prev?.(),
                          )
                        }
                        title={zh ? '上一个产物 (←)' : 'Previous artifact (←)'}
                        aria-label={zh ? '上一个产物' : 'Previous artifact'}
                      >
                        <ChevronLeft className="size-3.5" />
                      </Button>
                      <span className="px-1.5 font-mono text-[10.5px] text-muted-foreground tabular-nums">
                        {previewNav.index + 1} / {previewNav.total}
                      </span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        className="size-6"
                        disabled={!previewNav.next}
                        onClick={() =>
                          guardOuterPreviewAction(zh ? '切换下一个产物' : 'switch to next artifact', () =>
                            previewNav.next?.(),
                          )
                        }
                        title={zh ? '下一个产物 (→)' : 'Next artifact (→)'}
                        aria-label={zh ? '下一个产物' : 'Next artifact'}
                      >
                        <ChevronRight className="size-3.5" />
                      </Button>
                    </div>
                  )}

                  {previewTarget.kind === 'delivery' && (
                    <>
                      {onOpenSession ? (
                        <Button
                          type="button"
                          variant="outline"
                          size="xs"
                          className="h-7 gap-1 px-2 text-[11px]"
                          onClick={() => {
                            const sid = previewTarget.sessionId;
                            const revId = previewTarget.file.revision_id;
                            guardOuterPreviewAction(zh ? '跳转会话' : 'open session', () => {
                              performClosePreview();
                              onOpenSession(sid, revId);
                            });
                          }}
                        >
                          <ExternalLink className="size-3" />
                          <span className="hidden sm:inline">{t('library.openSession')}</span>
                        </Button>
                      ) : (
                        <Button type="button" variant="outline" size="xs" className="h-7 gap-1 px-2 text-[11px]" asChild>
                          <Link
                            to={`/chat/${encodeURIComponent(previewTarget.sessionId)}?artifact=${encodeURIComponent(previewTarget.file.revision_id)}${appId ? `&app=${encodeURIComponent(appId)}` : ''}`}
                          >
                            <ExternalLink className="size-3" />
                            <span className="hidden sm:inline">{t('library.openSession')}</span>
                          </Link>
                        </Button>
                      )}
                      {!activeDescriptor && (
                        <Button type="button" variant="outline" size="xs" className="h-7 gap-1 px-2 text-[11px]" asChild>
                          <a
                            href={deliveryPath(previewTarget.sessionId, previewTarget.file.revision_id, 'content')}
                            download={previewTarget.file.filename}
                          >
                            <Download className="size-3" />
                            <span className="hidden sm:inline">{t('library.download')}</span>
                          </a>
                        </Button>
                      )}
                    </>
                  )}

                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    className="size-7 text-muted-foreground hover:text-foreground"
                    onClick={() => setPreviewFullscreen((v) => !v)}
                    title={previewFullscreen ? (zh ? '还原窗口大小' : 'Restore size') : zh ? '全屏预览' : 'Fullscreen preview'}
                    aria-label={previewFullscreen ? 'Restore size' : 'Fullscreen preview'}
                  >
                    {previewFullscreen ? <Minimize2 className="size-3.5" /> : <Maximize2 className="size-3.5" />}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    className="size-7 text-muted-foreground hover:text-foreground"
                    onClick={closePreview}
                    title={zh ? '关闭 (Esc)' : 'Close (Esc)'}
                    aria-label={t('common.close')}
                  >
                    <X className="size-4" />
                  </Button>
                </div>
              </div>

              {/* Outer unsaved edit guard bar */}
              {pendingOuterAction && (
                <div
                  role="alert"
                  data-testid="library-unsaved-exit-bar"
                  className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-amber-500/30 bg-amber-500/12 px-4 py-1.5 text-[11px] text-amber-800 dark:text-amber-200"
                >
                  <span>
                    {zh
                      ? `当前文档有未保存更改，确认放弃更改并${pendingOuterAction.label}吗？`
                      : `You have unsaved changes. Discard edits and ${pendingOuterAction.label}?`}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <Button
                      type="button"
                      variant="outline"
                      size="xs"
                      className="h-6 px-2 text-[10px]"
                      disabled={previewIsSaving}
                      onClick={() => {
                        if (previewUnsavedRef.current.isSaving) {
                          toast.info(
                            zh
                              ? '文档正在保存，请等待保存确认后再关闭或切换。'
                              : 'Document save is still in progress; wait for confirmation before closing or switching.',
                          );
                          return;
                        }
                        const run = pendingOuterAction.run;
                        previewUnsavedRef.current = { hasUnsaved: false, isSaving: false };
                        setPreviewIsSaving(false);
                        setPendingOuterAction(null);
                        run();
                      }}
                    >
                      {zh ? '放弃更改并继续' : 'Discard & Continue'}
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="xs"
                      className="h-6 px-2 text-[10px]"
                      onClick={() => setPendingOuterAction(null)}
                    >
                      {zh ? '留在此页' : 'Stay'}
                    </Button>
                  </div>
                </div>
              )}

              {/* Modal Body */}
              <div className="relative flex min-h-0 flex-1 flex-col overflow-hidden bg-background">
                {previewLoading ? (
                  <div className="flex flex-1 flex-col items-center justify-center gap-3 p-8 text-xs text-muted-foreground">
                    <Loader2 className="size-6 animate-spin text-primary" />
                    <span>{zh ? '正在解析受权预览…' : 'Resolving authorized preview…'}</span>
                  </div>
                ) : previewError ? (
                  <div className="flex flex-1 flex-col items-center justify-center gap-3 overflow-y-auto p-8 text-center">
                    <AlertCircle className="size-7 text-destructive" />
                    <div className="text-xs font-medium text-foreground">
                      {zh ? '产物预览加载失败' : 'Failed to load artifact preview'}
                    </div>
                    <div className="max-w-md break-words font-mono text-[11px] text-muted-foreground">{previewError}</div>
                    <div className="flex items-center gap-2 pt-1">
                      <Button type="button" variant="outline" size="xs" className="h-7 gap-1.5 px-3 text-xs" onClick={retryActivePreview}>
                        <RefreshCw className="size-3" />
                        {zh ? '重试' : 'Retry'}
                      </Button>
                      {previewTarget.kind === 'delivery' && (
                        <Button type="button" variant="secondary" size="xs" className="h-7 gap-1.5 px-3 text-xs" asChild>
                          <a
                            href={deliveryPath(previewTarget.sessionId, previewTarget.file.revision_id, 'content')}
                            download={previewTarget.file.filename}
                          >
                            <Download className="size-3" />
                            {t('library.download')}
                          </a>
                        </Button>
                      )}
                    </div>
                  </div>
                ) : activeDescriptor ? (
                  <PreviewHost
                    descriptor={activeDescriptor}
                    csrfToken={csrf}
                    tenantId={tenantId}
                    sessionId={previewTarget.kind === 'delivery' ? previewTarget.sessionId : undefined}
                    borderless
                    className="h-full min-h-0 flex-1 rounded-none border-0 shadow-none"
                    onDescriptorUpdated={setActiveDescriptor}
                    onUnsavedStateChange={(st) => {
                      previewUnsavedRef.current = st;
                      setPreviewIsSaving(st.isSaving);
                      if ((!st.hasUnsaved && !st.isSaving) || st.isSaving) {
                        setPendingOuterAction(null);
                      }
                    }}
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
                  />
                ) : null}
              </div>
            </div>
          </div>,
          document.body,
        )
      : null;

  const mainContent = (
    <div className="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 space-y-1">
          <div className="flex flex-wrap items-center gap-2.5">
            <AdminSectionIcon section="library" badged size="sm" />
            <h1 className="text-lg font-semibold leading-snug tracking-tight text-foreground">{t('library.title')}</h1>
            <Badge variant="outline" className="font-mono text-[11px] tabular-nums">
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
              'inline-flex cursor-pointer items-center gap-1.5 rounded-md px-3 py-1 font-medium tabular-nums transition-colors',
              librarySourceTab === 'deliveries'
                ? 'bg-background text-foreground shadow-2xs'
                : 'text-muted-foreground hover:text-foreground',
            )}
          >
            <Package className="size-3.5 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
            <span>{zh ? `会话交付物 (${items.length})` : `Deliveries (${items.length})`}</span>
          </button>
          <button
            type="button"
            onClick={() => setLibrarySourceTab('external')}
            className={cn(
              'inline-flex cursor-pointer items-center gap-1.5 rounded-md px-3 py-1 font-medium tabular-nums transition-colors',
              librarySourceTab === 'external'
                ? 'bg-background text-foreground shadow-2xs'
                : 'text-muted-foreground hover:text-foreground',
            )}
          >
            <HardDrive className="size-3.5 shrink-0 text-cyan-600 dark:text-cyan-400" aria-hidden="true" />
            <span>{zh ? `外部存储 (${storageConns.length})` : `External Storage (${storageConns.length})`}</span>
          </button>
        </div>
        <span className="text-[11px] text-muted-foreground">
          {zh ? '点击任意卡片即可全屏预览与在线编辑' : 'Click any item to open full-viewport preview & editor'}
        </span>
      </div>

      {librarySourceTab === 'external' ? (
        <div className="space-y-3 rounded-xl border bg-card p-4">
          <div className="flex items-center gap-2.5 border-b border-border/50 pb-2.5">
            <AdminSectionIcon section="storage" badged size="sm" />
            <div className="min-w-0">
              <div className="text-xs font-semibold text-foreground">
                {zh ? '受治理外部存储浏览' : 'Governed External Storage'}
              </div>
              <div className="text-[11px] text-muted-foreground">
                {zh ? '直接浏览租户授权的对象存储与云文件系统目录。' : 'Browse tenant-authorized object storage buckets and cloud filesystems.'}
              </div>
            </div>
          </div>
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

              {/* Breadcrumbs for External Storage */}
              {storageBreadcrumbs.length > 0 && (
                <div className="flex flex-wrap items-center gap-1 rounded-lg border bg-muted/25 px-2.5 py-1.5 text-[11px]">
                  <Button
                    type="button"
                    size="xs"
                    variant="ghost"
                    className="h-6 gap-1 px-1.5 text-[11px]"
                    onClick={() => {
                      const parent = storageBreadcrumbs.slice(0, -1).at(-1)?.prefix ?? '';
                      setStoragePrefix(parent);
                    }}
                  >
                    <ArrowUp className="size-3" />
                    {zh ? '上一级' : 'Up'}
                  </Button>
                  <Separator orientation="vertical" className="mx-1 h-3.5" />
                  <button
                    type="button"
                    className="cursor-pointer font-mono text-muted-foreground hover:text-foreground"
                    onClick={() => setStoragePrefix('')}
                  >
                    /
                  </button>
                  {storageBreadcrumbs.map((bc, idx) => (
                    <React.Fragment key={bc.prefix}>
                      <span className="text-border">/</span>
                      <button
                        type="button"
                        onClick={() => setStoragePrefix(bc.prefix)}
                        className={cn(
                          'cursor-pointer font-mono hover:underline',
                          idx === storageBreadcrumbs.length - 1
                            ? 'font-medium text-foreground'
                            : 'text-muted-foreground',
                        )}
                      >
                        {bc.label}
                      </button>
                    </React.Fragment>
                  ))}
                </div>
              )}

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
                    const isSelected =
                      previewTarget?.kind === 'external' &&
                      activeConn &&
                      previewTarget.key === `${activeConn.connection_id}:${entry.path}`;
                    return (
                      <div
                        key={entry.path}
                        role="button"
                        tabIndex={0}
                        onClick={() => activeConn && void openExternalEntryPreview(activeConn, entry)}
                        onKeyDown={(e) => {
                          if (e.target !== e.currentTarget) return;
                          if ((e.key === 'Enter' || e.key === ' ') && activeConn) {
                            e.preventDefault();
                            void openExternalEntryPreview(activeConn, entry);
                          }
                        }}
                        className={cn(
                          'flex cursor-pointer items-center justify-between gap-3 px-3 py-2.5 text-xs transition-colors hover:bg-accent/50',
                          isSelected && 'bg-primary/5 ring-1 ring-inset ring-primary/30',
                        )}
                      >
                        <div className="flex min-w-0 flex-1 items-center gap-2">
                          {entry.is_dir ? (
                            <Folder className="size-3.5 shrink-0 text-amber-500" />
                          ) : activeConn?.backend_kind === 'object_storage' ? (
                            <Cloud className="size-3.5 shrink-0 text-sky-500" />
                          ) : (
                            <HardDrive className="size-3.5 shrink-0 text-amber-500" />
                          )}
                          <span className="truncate font-mono">{entry.path}</span>
                          {!entry.is_dir && (
                            <span className="shrink-0 font-mono text-[10px] text-muted-foreground tabular-nums">
                              {formatBytes(entry.size)}
                            </span>
                          )}
                        </div>
                        {activeConn && (
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            className="h-6 shrink-0 gap-1 px-2 text-[10.5px]"
                            onClick={(e) => {
                              e.stopPropagation();
                              void openExternalEntryPreview(activeConn, entry);
                            }}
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
                  onClick={() => setCategory(cat)}
                  className="h-7 gap-1.5 text-xs tabular-nums"
                >
                  <LibraryCategoryIcon cat={cat} className="size-3" />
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

          {loading && items.length === 0 ? (
            <div
              aria-busy="true"
              aria-label={t('common.loading')}
              className="grid grid-cols-[minmax(0,1fr)] gap-3.5 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]"
            >
              {Array.from({ length: 6 }).map((_, idx) => (
                <div
                  key={idx}
                  className="flex min-h-[144px] min-w-0 flex-col justify-between gap-3 overflow-hidden rounded-xl border bg-card p-4 shadow-2xs"
                >
                  <div className="flex items-start gap-2.5">
                    <div className="size-9 shrink-0 animate-pulse rounded-xl bg-muted/60" />
                    <div className="min-w-0 flex-1 space-y-2">
                      <div className="h-4 w-3/4 animate-pulse rounded bg-muted/70" />
                      <div className="h-3 w-1/2 animate-pulse rounded bg-muted/50" />
                    </div>
                  </div>
                  <div className="h-3 w-2/3 animate-pulse rounded bg-muted/45" />
                  <div className="border-t border-border/50 pt-2.5">
                    <div className="h-3 w-24 animate-pulse rounded bg-muted/50" />
                  </div>
                </div>
              ))}
            </div>
          ) : filtered.length === 0 ? (
            <div className="rounded-xl border border-dashed p-10 text-center text-sm text-muted-foreground">
              {t('library.empty')}
            </div>
          ) : viewMode === 'grid' ? (
            <div className="grid grid-cols-[minmax(0,1fr)] gap-3.5 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]">
              {filtered.map((entry) => {
                const entryKey = `${entry.sessionId}:${entry.file.revision_id}`;
                const isSelected = previewTarget?.kind === 'delivery' && previewTarget.key === entryKey;
                const downloadHref = deliveryPath(entry.sessionId, entry.file.revision_id, 'content');
                const sessionHref = `/chat/${encodeURIComponent(entry.sessionId)}?artifact=${encodeURIComponent(entry.file.revision_id)}${appId ? `&app=${encodeURIComponent(appId)}` : ''}`;
                const sessionLabel = resolveSessionLabel(entry.sessionId);
                const isRasterImage =
                  entry.category === 'media' &&
                  SAFE_THUMB_TYPES.has((entry.file.media_type || '').toLowerCase());
                return (
                  <div
                    key={entryKey}
                    role="button"
                    tabIndex={0}
                    onClick={() => void openDeliveryPreview(entry)}
                    onKeyDown={(e) => {
                      if (e.target !== e.currentTarget) return;
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        void openDeliveryPreview(entry);
                      }
                    }}
                    className={cn(
                      'group flex min-w-0 cursor-pointer flex-col justify-between overflow-hidden rounded-xl border bg-card shadow-2xs transition-[border-color,box-shadow] hover:border-primary/50 hover:shadow-sm',
                      isSelected && 'border-primary ring-2 ring-primary/25',
                    )}
                  >
                    {isRasterImage && <LibraryImageThumb identityKey={identityKey} sessionId={entry.sessionId} file={entry.file} />}
                    <div className="flex flex-1 flex-col justify-between gap-3 p-4">
                      <div className="space-y-2">
                        <div className="flex items-start gap-2.5">
                          <span className="inline-flex size-9 shrink-0 items-center justify-center rounded-xl border bg-muted/40">
                            <FileTypeIcon
                              filename={entry.file.filename}
                              mediaType={entry.file.media_type}
                              className="size-5"
                            />
                          </span>
                          <div className="min-w-0 flex-1">
                            <div className="truncate text-sm font-semibold group-hover:text-primary" title={entry.file.filename}>
                              {entry.file.filename}
                            </div>
                            <div className="truncate font-mono text-[11px] text-muted-foreground tabular-nums">
                              {entry.file.media_type} · {formatBytes(entry.file.byte_length)}
                            </div>
                          </div>
                        </div>
                        <div className="truncate text-[11px] text-muted-foreground" title={entry.sessionId}>
                          {sessionLabel}
                        </div>
                      </div>

                      <div className="flex items-center justify-between gap-2 border-t border-border/50 pt-2.5 text-xs">
                        <div className="flex items-center gap-3">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              void openDeliveryPreview(entry);
                            }}
                            className="inline-flex cursor-pointer items-center gap-1 font-medium text-primary hover:underline"
                          >
                            <Eye className="size-3" />
                            <span>{zh ? '预览' : 'Preview'}</span>
                          </button>
                          {onOpenSession ? (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                onOpenSession(entry.sessionId, entry.file.revision_id);
                              }}
                              className="inline-flex cursor-pointer items-center gap-1 text-muted-foreground hover:text-foreground"
                            >
                              <ExternalLink className="size-3" />
                              <span>{t('library.openSession')}</span>
                            </button>
                          ) : (
                            <Link
                              to={sessionHref}
                              onClick={(e) => e.stopPropagation()}
                              className="inline-flex items-center gap-1 text-muted-foreground hover:text-foreground"
                            >
                              <ExternalLink className="size-3" />
                              <span>{t('library.openSession')}</span>
                            </Link>
                          )}
                        </div>
                        <a
                          href={downloadHref}
                          download={entry.file.filename}
                          onClick={(e) => e.stopPropagation()}
                          className="inline-flex items-center gap-1 text-muted-foreground hover:text-foreground"
                        >
                          <Download className="size-3" />
                          <span>{t('library.download')}</span>
                        </a>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="divide-y rounded-xl border bg-card">
              {filtered.map((entry) => {
                const entryKey = `${entry.sessionId}:${entry.file.revision_id}`;
                const isSelected = previewTarget?.kind === 'delivery' && previewTarget.key === entryKey;
                const downloadHref = deliveryPath(entry.sessionId, entry.file.revision_id, 'content');
                const sessionHref = `/chat/${encodeURIComponent(entry.sessionId)}?artifact=${encodeURIComponent(entry.file.revision_id)}${appId ? `&app=${encodeURIComponent(appId)}` : ''}`;
                const sessionLabel = resolveSessionLabel(entry.sessionId);
                return (
                  <div
                    key={entryKey}
                    role="button"
                    tabIndex={0}
                    onClick={() => void openDeliveryPreview(entry)}
                    onKeyDown={(e) => {
                      if (e.target !== e.currentTarget) return;
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        void openDeliveryPreview(entry);
                      }
                    }}
                    className={cn(
                      'flex cursor-pointer flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs transition-colors hover:bg-accent/50',
                      isSelected && 'bg-primary/5 ring-1 ring-inset ring-primary/30',
                    )}
                  >
                    <div className="flex min-w-0 flex-1 items-center gap-2.5">
                      <FileTypeIcon
                        filename={entry.file.filename}
                        mediaType={entry.file.media_type}
                        className="size-4.5 shrink-0"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="truncate font-medium text-foreground">{entry.file.filename}</div>
                        <div className="truncate font-mono text-[10px] text-muted-foreground tabular-nums">
                          {sessionLabel} · {entry.file.media_type} · {formatBytes(entry.file.byte_length)}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          void openDeliveryPreview(entry);
                        }}
                        className="cursor-pointer font-medium text-primary hover:underline"
                      >
                        {zh ? '预览' : 'Preview'}
                      </button>
                      {onOpenSession ? (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onOpenSession(entry.sessionId, entry.file.revision_id);
                          }}
                          className="cursor-pointer text-muted-foreground hover:text-foreground"
                        >
                          {t('library.openSession')}
                        </button>
                      ) : (
                        <Link
                          to={sessionHref}
                          onClick={(e) => e.stopPropagation()}
                          className="text-muted-foreground hover:text-foreground"
                        >
                          {t('library.openSession')}
                        </Link>
                      )}
                      <a
                        href={downloadHref}
                        download={entry.file.filename}
                        onClick={(e) => e.stopPropagation()}
                        className="text-muted-foreground hover:text-foreground"
                      >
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
      {previewModal}
    </div>
  );

  if (embedded) {
    return (
      <div className="flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <header className="flex h-11 shrink-0 items-center justify-between gap-2 border-b border-border/60 px-2.5 sm:gap-3 sm:px-4">
          <div className="flex min-w-0 flex-1 items-center gap-1.5 sm:gap-2">
            {headerLeading}
            <Separator orientation="vertical" className="h-4 shrink-0" />
            <div className="flex min-w-0 flex-1 items-center gap-1.5 text-xs text-muted-foreground">
              <span className="hidden shrink-0 sm:inline">{t('shell.nav.workspace')}</span>
              <span aria-hidden="true" className="hidden text-border sm:inline">/</span>
              <span className="min-w-0 truncate font-medium text-foreground/90">{t('library.title')}</span>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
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
              aria-label={t('common.refresh')}
              title={t('common.refresh')}
              onClick={() => void loadLibrary()}
              className="h-7 gap-1.5 px-2 text-xs sm:px-2.5"
            >
              <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
              <span className="hidden sm:inline">{t('common.refresh')}</span>
            </Button>
          </div>
        </header>
        <div className="app-scroll-viewport min-h-0 flex-1 overflow-y-auto overflow-x-hidden">{mainContent}</div>
      </div>
    );
  }

  return (
    <div className="flex h-full min-h-0 flex-1 overflow-hidden bg-sidebar/50">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-sidebar-border bg-sidebar p-2 md:flex">
        <SidebarHeader className="px-2 py-2">
          <div className="flex items-center gap-2 text-sm font-semibold tracking-tight">
            <AdminSectionIcon section="library" badged size="sm" />
            <span>{t('library.navLabel')}</span>
          </div>
        </SidebarHeader>

        <SidebarContent className="px-1">
          <SidebarMenu>
            {categories.map((cat) => (
              <SidebarMenuItem key={cat}>
                <SidebarMenuButton isActive={category === cat} onClick={() => setCategory(cat)}>
                  <LibraryCategoryIcon cat={cat} />
                  <span className="flex-1 truncate">{t(`library.filter.${cat}` as Parameters<typeof t>[0])}</span>
                  <span className="font-mono text-[10px] text-muted-foreground tabular-nums">{counts[cat]}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>

          <div className="mt-4 border-t border-sidebar-border/60 pt-3">
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton asChild>
                  <Link to={appId ? `/projects?app=${encodeURIComponent(appId)}` : '/projects'}>
                    <FolderKanban className="size-4" />
                    <span>{zh ? '项目空间' : 'Projects'}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton asChild>
                  <Link to={appId ? `/capabilities?app=${encodeURIComponent(appId)}` : '/capabilities'}>
                    <Blocks className="size-4" />
                    <span>{t('capabilities.title')}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton asChild>
                  <Link to={appId ? `/chat?app=${encodeURIComponent(appId)}` : '/chat'}>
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

      <SidebarInset className="app-scroll-viewport m-0 min-h-0 flex-1 overflow-y-auto overflow-x-hidden md:m-2 md:rounded-xl md:border md:shadow-xs">
        {mainContent}
      </SidebarInset>
    </div>
  );
}
