'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Clock,
  Copy,
  Download,
  ExternalLink,
  Eye,
  FileAudio,
  FileText,
  Film,
  Grid2x2,
  Loader2,
  Maximize2,
  Minimize2,
  PanelLeft,
  Pencil,
  PictureInPicture2,
  Play,
  Presentation,
  RotateCw,
  Search,
  StickyNote,
  Volume2,
  VolumeX,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { createOfficeSession, fetchPreviewPageText } from '@/lib/preview/api';
import type { OfficeSessionInfo, OfficeSessionMode, PreviewDescriptor } from '@/lib/preview/contract';

function formatDuration(sec: unknown): string | null {
  const n = typeof sec === 'number' ? sec : Number(sec);
  if (!Number.isFinite(n) || n <= 0) return null;
  const total = Math.round(n);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
    : `${m}:${String(s).padStart(2, '0')}`;
}

function formatBytesCompact(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

// ── 1. Boundary-4 Office Engine Frame (WOPI Collabora / ONLYOFFICE / WPS) ────

function buildIsolatedOnlyOfficeSrcDoc(launchUrl: string, frameOrigin: string, config: Record<string, unknown>): string {
  // P0-05: Never load ONLYOFFICE remote script into Studio's main document.head!
  // Isolate DocsAPI inside an opaque-origin sandboxed iframe with strict origin-bound CSP.
  const safeOrigin = new URL(frameOrigin).origin;
  const safeScript = new URL(launchUrl).toString();
  const safeConfigJson = JSON.stringify(config).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026');
  return [
    '<!doctype html><html><head><meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src ${safeOrigin} 'unsafe-inline'; frame-src ${safeOrigin}; connect-src ${safeOrigin}; style-src 'unsafe-inline' ${safeOrigin}; img-src ${safeOrigin} data: blob:;">`,
    '<style>html,body,#oo-root{margin:0;padding:0;width:100%;height:100%;overflow:hidden;background:#fff;}</style>',
    '</head><body><div id="oo-root"></div>',
    `<script src="${safeScript.replace(/"/g, '&quot;')}"></script>`,
    `<script>(function(){try{if(window.DocsAPI&&window.DocsAPI.DocEditor){new window.DocsAPI.DocEditor('oo-root',${safeConfigJson});}}catch(e){document.body.textContent='ONLYOFFICE initialization failed';}})();</script>`,
    '</body></html>',
  ].join('');
}

export function OfficeEngineFrame({
  descriptor,
  csrfToken,
  zh,
  onFallbackToPages,
}: {
  descriptor: PreviewDescriptor;
  csrfToken?: string;
  zh: boolean;
  onFallbackToPages?: () => void;
}) {
  const sessionUrl = descriptor.office_session_url;
  const actions = descriptor.allowed_actions;
  const canEdit = Boolean(actions.edit_in_place && descriptor.edit_capability.edit_mode === 'office_session');
  const canPresent = Boolean(actions.present);

  const [mode, setMode] = useState<OfficeSessionMode>('view');
  const [session, setSession] = useState<OfficeSessionInfo | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [frameKey, setFrameKey] = useState(0);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const wopiFormRef = useRef<HTMLFormElement | null>(null);
  const reqSeqRef = useRef(0);
  const activeDescIdRef = useRef(descriptor.descriptor_id);
  activeDescIdRef.current = descriptor.descriptor_id;

  const iframeName = useMemo(
    () => `veronica-wopi-${descriptor.descriptor_id.replace(/[^a-zA-Z0-9_-]/g, '')}-${frameKey}`,
    [descriptor.descriptor_id, frameKey],
  );

  // Reset mode safely to 'view' whenever descriptor changes (P1-06)
  useEffect(() => {
    setMode('view');
    setSession(null);
    setError(null);
  }, [descriptor.descriptor_id]);

  const launchSession = useCallback(
    async (targetMode: OfficeSessionMode) => {
      if (!sessionUrl) return;
      const mySeq = ++reqSeqRef.current;
      const targetDescId = descriptor.descriptor_id;
      setLoading(true);
      setError(null);
      setSession(null);
      const res = await createOfficeSession(sessionUrl, targetMode, { csrfToken });
      // Discard stale async responses if file or mode changed in-flight (P1-06)
      if (reqSeqRef.current !== mySeq || activeDescIdRef.current !== targetDescId) {
        return;
      }
      setLoading(false);
      if (!res.ok) {
        setError(res.error || `office-session-${res.status}`);
        return;
      }
      if (res.data.degraded) {
        setError(res.data.degraded_reason || 'office-engine-degraded');
        return;
      }
      setSession(res.data);
      setFrameKey((k) => k + 1);
    },
    [sessionUrl, csrfToken, descriptor.descriptor_id],
  );

  useEffect(() => {
    void launchSession(mode);
    return () => {
      reqSeqRef.current += 1;
    };
  }, [descriptor.descriptor_id, mode, launchSession]);

  // Submit MS-WOPI POST form into the sandboxed iframe once rendered
  useEffect(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || !session.launch_url) return;
    const form = wopiFormRef.current;
    if (form) {
      form.submit();
    }
  }, [session, frameKey]);

  const onlyOfficeSrcDoc = useMemo(() => {
    if (!session || session.engine_provider !== 'onlyoffice' || !session.launch_url || !session.frame_origin || !session.config) {
      return null;
    }
    try {
      return buildIsolatedOnlyOfficeSrcDoc(session.launch_url, session.frame_origin, session.config);
    } catch {
      return null;
    }
  }, [session]);

  const handleFullscreen = () => {
    const el = containerRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    } else {
      void el.requestFullscreen?.().catch(() => undefined);
    }
  };

  return (
    <div ref={containerRef} data-testid="office-engine-frame" className="flex min-h-0 flex-1 flex-col bg-background">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/25 px-2.5 py-1.5 text-[11px]">
        <div className="flex items-center gap-1.5">
          <Badge variant="outline" className="h-5 font-mono text-[9.5px] uppercase">
            {descriptor.office_engine_provider || 'office-engine'}
          </Badge>
          <div className="inline-flex items-center rounded-md border bg-background p-0.5">
            <button
              type="button"
              onClick={() => setMode('view')}
              className={cn(
                'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium',
                mode === 'view' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
              )}
            >
              <Eye className="size-2.5" />
              {zh ? '高保真阅读' : 'View'}
            </button>
            {canEdit && (
              <button
                type="button"
                onClick={() => setMode('edit')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium',
                  mode === 'edit' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Pencil className="size-2.5" />
                {zh ? '在线编辑' : 'Edit'}
              </button>
            )}
            {canPresent && (
              <button
                type="button"
                onClick={() => setMode('present')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium',
                  mode === 'present' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Presentation className="size-2.5" />
                {zh ? '放映' : 'Present'}
              </button>
            )}
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <Button type="button" variant="outline" size="xs" className="h-6 gap-1 text-[10px]" onClick={handleFullscreen}>
            <Maximize2 className="size-2.5" />
            {zh ? '全屏' : 'Fullscreen'}
          </Button>
          {onFallbackToPages && (
            <Button type="button" variant="ghost" size="xs" className="h-6 gap-1 text-[10px]" onClick={onFallbackToPages}>
              <FileText className="size-2.5" />
              {zh ? '切换分页只读视图' : 'Page View'}
            </Button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex flex-1 items-center justify-center gap-2 text-xs text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          {zh ? '正在建立受控 Office 会话…' : 'Starting governed Office session…'}
        </div>
      ) : error ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center">
          <AlertTriangle className="size-7 text-amber-500" />
          <div className="text-xs font-medium">
            {zh ? '专业 Office 引擎暂不可用' : 'Office engine temporarily unavailable'}
          </div>
          <div className="font-mono text-[10.5px] text-muted-foreground">{error}</div>
          <div className="flex items-center gap-2">
            <Button type="button" variant="outline" size="xs" onClick={() => void launchSession(mode)}>
              {zh ? '重试连接' : 'Retry'}
            </Button>
            {onFallbackToPages && (
              <Button type="button" size="xs" onClick={onFallbackToPages}>
                {zh ? '降级至分页视图' : 'Fallback to Page View'}
              </Button>
            )}
          </div>
        </div>
      ) : session?.engine_provider === 'collabora_wopi' && session.launch_url ? (
        <div className="relative min-h-0 flex-1">
          <form
            ref={wopiFormRef}
            action={session.launch_url}
            method="POST"
            target={iframeName}
            className="hidden"
          >
            <input type="hidden" name="access_token" value={session.access_token || ''} />
            <input type="hidden" name="access_token_ttl" value={String(session.access_token_ttl || 0)} />
          </form>
          <iframe
            key={iframeName}
            name={iframeName}
            title={descriptor.filename}
            sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-downloads"
            referrerPolicy="no-referrer"
            allow="fullscreen; clipboard-read; clipboard-write"
            className="h-full w-full border-0 bg-white"
          />
        </div>
      ) : session?.engine_provider === 'onlyoffice' && onlyOfficeSrcDoc ? (
        <div className="relative min-h-0 flex-1 bg-white">
          <iframe
            key={`oo-${session.session_id}-${frameKey}`}
            title={descriptor.filename}
            srcDoc={onlyOfficeSrcDoc}
            sandbox="allow-scripts allow-forms allow-popups allow-downloads"
            referrerPolicy="no-referrer"
            allow="fullscreen"
            className="h-full w-full border-0 bg-white"
          />
        </div>
      ) : session?.launch_url ? (
        <iframe
          key={`${session.session_id}-${frameKey}`}
          src={session.launch_url}
          title={descriptor.filename}
          sandbox="allow-scripts allow-same-origin allow-forms"
          referrerPolicy="no-referrer"
          allow="fullscreen"
          className="h-full w-full border-0 bg-white"
        />
      ) : null}
    </div>
  );
}

// ── 2. Pro Image Viewer (Fit / Width / 1:1 / Zoom / Rotate / Checkerboard) ───

export function ProImageViewer({
  src,
  filename,
  byteLength,
  scopeKey,
  zh,
}: {
  src: string;
  filename: string;
  byteLength: number;
  scopeKey: string;
  zh: boolean;
}) {
  const [fitMode, setFitMode] = useState<'fit' | 'width' | 'custom'>('fit');
  const [zoomPct, setZoomPct] = useState(100);
  const [rotation, setRotation] = useState(0);
  const [checkerboard, setCheckerboard] = useState(true);
  const [dims, setDims] = useState<{ w: number; h: number } | null>(null);

  useEffect(() => {
    setFitMode('fit');
    setZoomPct(100);
    setRotation(0);
    setDims(null);
  }, [scopeKey]);

  const isTallImage = Boolean(dims && dims.h > dims.w * 1.8);

  const adjustZoom = (delta: number) => {
    setFitMode('custom');
    setZoomPct((z) => Math.max(25, Math.min(400, z + delta)));
  };

  return (
    <div data-testid="pro-image-viewer" className="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-1.5 border-b bg-muted/20 px-2.5 py-1 text-[10.5px]">
        <div className="flex flex-wrap items-center gap-1">
          <Button
            type="button"
            variant={fitMode === 'fit' ? 'default' : 'outline'}
            size="xs"
            className="h-6 px-2 text-[10px]"
            onClick={() => {
              setFitMode('fit');
              setZoomPct(100);
            }}
          >
            {zh ? '适应窗口' : 'Fit'}
          </Button>
          <Button
            type="button"
            variant={fitMode === 'width' ? 'default' : 'outline'}
            size="xs"
            className="h-6 px-2 text-[10px]"
            onClick={() => {
              setFitMode('width');
              setZoomPct(100);
            }}
          >
            {zh ? '适应宽度' : 'Fit Width'}
          </Button>
          <Button
            type="button"
            variant={fitMode === 'custom' && zoomPct === 100 ? 'default' : 'outline'}
            size="xs"
            className="h-6 px-2 text-[10px]"
            onClick={() => {
              setFitMode('custom');
              setZoomPct(100);
            }}
          >
            1:1
          </Button>
          <Button type="button" variant="outline" size="icon-sm" className="size-6" onClick={() => adjustZoom(-25)} title={zh ? '缩小' : 'Zoom out'}>
            <ZoomOut className="size-3" />
          </Button>
          <span className="min-w-10 text-center font-mono text-[10px] text-muted-foreground">
            {fitMode === 'custom' ? `${zoomPct}%` : fitMode === 'width' ? 'W' : 'Fit'}
          </span>
          <Button type="button" variant="outline" size="icon-sm" className="size-6" onClick={() => adjustZoom(25)} title={zh ? '放大' : 'Zoom in'}>
            <ZoomIn className="size-3" />
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="size-6"
            onClick={() => setRotation((r) => (r + 90) % 360)}
            title={zh ? '旋转 90°' : 'Rotate 90°'}
          >
            <RotateCw className="size-3" />
          </Button>
          <Button
            type="button"
            variant={checkerboard ? 'secondary' : 'outline'}
            size="icon-sm"
            className="size-6"
            onClick={() => setCheckerboard((c) => !c)}
            title={zh ? '切换透明棋盘格' : 'Toggle transparency grid'}
          >
            <Grid2x2 className="size-3" />
          </Button>
        </div>
        <div className="flex items-center gap-2 font-mono text-[10px] text-muted-foreground">
          {dims && (
            <span>
              {dims.w} × {dims.h} px
            </span>
          )}
          <span>{formatBytesCompact(byteLength)}</span>
        </div>
      </div>

      <div
        className={cn(
          'flex min-h-0 flex-1 overflow-auto p-3',
          isTallImage || fitMode !== 'fit' ? 'items-start justify-center' : 'items-center justify-center',
        )}
        style={
          checkerboard
            ? {
                backgroundImage:
                  'linear-gradient(45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(-45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(45deg, transparent 75%, rgba(128,128,128,0.12) 75%), linear-gradient(-45deg, transparent 75%, rgba(128,128,128,0.12) 75%)',
                backgroundSize: '16px 16px',
                backgroundPosition: '0 0, 0 8px, 8px -8px, -8px 0px',
              }
            : undefined
        }
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          key={scopeKey}
          src={src}
          alt={filename}
          onLoad={(e) => {
            const img = e.currentTarget;
            if (img.naturalWidth && img.naturalHeight) {
              setDims({ w: img.naturalWidth, h: img.naturalHeight });
            }
          }}
          style={{
            transform: rotation ? `rotate(${rotation}deg)` : undefined,
            width:
              fitMode === 'width'
                ? '100%'
                : fitMode === 'custom' && dims
                  ? `${Math.round((dims.w * zoomPct) / 100)}px`
                  : undefined,
          }}
          className={cn(
            'rounded border border-border/60 shadow-sm transition-transform',
            fitMode === 'fit' && !isTallImage ? 'max-h-full max-w-full object-contain' : 'h-auto max-w-none',
            fitMode === 'fit' && isTallImage && 'max-w-full',
          )}
        />
      </div>
    </div>
  );
}

// ── 3. Pro Video & Audio Player (Range Seeking + Speed + PiP + Metadata) ─────

const PLAYBACK_RATES = [0.5, 0.75, 1, 1.25, 1.5, 2] as const;

export function ProMediaPlayer({
  kind,
  src,
  posterUrl,
  filename,
  byteLength,
  mediaMetadata,
  scopeKey,
  zh,
}: {
  kind: 'video' | 'audio';
  src: string;
  posterUrl?: string | null;
  filename: string;
  byteLength: number;
  mediaMetadata: Record<string, unknown>;
  scopeKey: string;
  zh: boolean;
}) {
  const mediaRef = useRef<HTMLVideoElement | HTMLAudioElement | null>(null);
  const [rate, setRate] = useState<number>(1);
  const [muted, setMuted] = useState(false);

  useEffect(() => {
    setRate(1);
    setMuted(false);
  }, [scopeKey]);

  const applyRate = (next: number) => {
    setRate(next);
    if (mediaRef.current) {
      mediaRef.current.playbackRate = next;
    }
  };

  const toggleMute = () => {
    setMuted((m) => {
      const next = !m;
      if (mediaRef.current) mediaRef.current.muted = next;
      return next;
    });
  };

  const handlePip = async () => {
    const el = mediaRef.current;
    if (kind !== 'video' || !el || !(el instanceof HTMLVideoElement)) return;
    try {
      if (document.pictureInPictureElement) {
        await document.exitPictureInPicture();
      } else if (typeof el.requestPictureInPicture === 'function') {
        await el.requestPictureInPicture();
      }
    } catch {
      // ignore unsupported PiP
    }
  };

  const dur = formatDuration(mediaMetadata.duration_seconds ?? mediaMetadata.duration);
  const width = typeof mediaMetadata.width === 'number' ? mediaMetadata.width : null;
  const height = typeof mediaMetadata.height === 'number' ? mediaMetadata.height : null;
  const videoCodecs = Array.isArray(mediaMetadata.video_codecs) ? mediaMetadata.video_codecs : [];
  const audioCodecs = Array.isArray(mediaMetadata.audio_codecs) ? mediaMetadata.audio_codecs : [];
  const codec =
    typeof mediaMetadata.video_codec === 'string'
      ? mediaMetadata.video_codec
      : typeof videoCodecs[0] === 'string'
        ? videoCodecs[0]
        : typeof mediaMetadata.audio_codec === 'string'
          ? mediaMetadata.audio_codec
          : typeof audioCodecs[0] === 'string'
            ? audioCodecs[0]
            : typeof mediaMetadata.codec === 'string'
              ? mediaMetadata.codec
              : null;

  if (mediaMetadata.browser_playable === false) {
    return (
      <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2 bg-muted/10 p-6 text-center">
        <AlertTriangle className="size-7 text-amber-500" />
        <div className="text-xs font-medium">
          {zh ? '当前媒体编解码器不支持浏览器原生播放，请受权下载观看。' : 'Codec not directly playable in browser. Please download.'}
        </div>
      </div>
    );
  }

  return (
    <div data-testid="pro-media-player" className="flex min-h-0 flex-1 flex-col bg-muted/10">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/20 px-2.5 py-1 text-[10.5px]">
        <div className="flex flex-wrap items-center gap-1.5 font-mono text-[10px] text-muted-foreground">
          {kind === 'video' ? <Film className="size-3 text-violet-500" /> : <FileAudio className="size-3 text-fuchsia-500" />}
          {dur && <Badge variant="outline" className="h-4 px-1.5 text-[9.5px]">{dur}</Badge>}
          {width && height && <Badge variant="outline" className="h-4 px-1.5 text-[9.5px]">{width}×{height}</Badge>}
          {codec && <Badge variant="outline" className="h-4 px-1.5 text-[9.5px] uppercase">{codec}</Badge>}
          <span>{formatBytesCompact(byteLength)}</span>
        </div>

        <div className="flex items-center gap-1">
          <div className="inline-flex items-center rounded border bg-background p-0.5">
            {PLAYBACK_RATES.map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => applyRate(r)}
                className={cn(
                  'h-5 cursor-pointer rounded px-1.5 font-mono text-[9.5px]',
                  rate === r ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {r}x
              </button>
            ))}
          </div>
          <Button type="button" variant="outline" size="icon-sm" className="size-6" onClick={toggleMute} title={zh ? '静音/取消静音' : 'Mute / Unmute'}>
            {muted ? <VolumeX className="size-3" /> : <Volume2 className="size-3" />}
          </Button>
          {kind === 'video' && (
            <Button type="button" variant="outline" size="icon-sm" className="size-6" onClick={() => void handlePip()} title={zh ? '画中画' : 'Picture in Picture'}>
              <PictureInPicture2 className="size-3" />
            </Button>
          )}
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col items-center justify-center p-5">
        {kind === 'video' ? (
          <video
            key={scopeKey}
            ref={(el) => {
              mediaRef.current = el;
            }}
            src={src}
            poster={posterUrl || undefined}
            controls
            preload="metadata"
            playsInline
            muted={muted}
            onLoadedMetadata={(e) => {
              e.currentTarget.playbackRate = rate;
            }}
            className="max-h-full max-w-full rounded-lg border bg-black shadow-sm"
          />
        ) : (
          <div className="w-full max-w-lg space-y-3 rounded-xl border bg-card p-5 shadow-xs">
            <div className="flex items-center gap-2 text-xs font-medium">
              <FileAudio className="size-4 text-fuchsia-500" />
              <span className="truncate">{filename}</span>
            </div>
            <audio
              key={scopeKey}
              ref={(el) => {
                mediaRef.current = el;
              }}
              src={src}
              controls
              preload="metadata"
              muted={muted}
              onLoadedMetadata={(e) => {
                e.currentTarget.playbackRate = rate;
              }}
              className="w-full"
            />
          </div>
        )}
      </div>
    </div>
  );
}

// ── 4. Pro Document & Presentation Reader (PDF / DOCX / PPTX / ODT / ODP) ────

export function ProDocumentReader({
  descriptor,
  scopeKey,
  zh,
  onSwitchToOfficeEngine,
}: {
  descriptor: PreviewDescriptor;
  scopeKey: string;
  zh: boolean;
  onSwitchToOfficeEngine?: () => void;
}) {
  const fmt = descriptor.representation.format;
  const totalPages = descriptor.representation.page_count ?? 0;
  const isSlideDeck = fmt === 'pptx' || fmt === 'odp';

  const [currentPage, setCurrentPage] = useState(1);
  const [pageInput, setPageInput] = useState('1');
  const [pageContent, setPageContent] = useState<{
    kind: 'image' | 'text';
    url?: string;
    text?: string;
    title?: string;
    notes?: string;
  } | null>(null);
  const [pageTextLayer, setPageTextLayer] = useState<{ title?: string; text?: string; notes?: string } | null>(null);
  const [pageLoading, setPageLoading] = useState(false);

  const [zoomMode, setZoomMode] = useState<'fit' | 'width' | 'pct'>('fit');
  const [zoomPct, setZoomPct] = useState(100);
  const [rotation, setRotation] = useState(0);
  const [showOutline, setShowOutline] = useState(true);
  const [showTextSearch, setShowTextSearch] = useState(false);
  const [textQuery, setTextQuery] = useState('');
  const [copiedText, setCopiedText] = useState(false);

  // Fullscreen Presentation & Presenter Notes / Timer for PPTX / ODP
  const [presenting, setPresenting] = useState(false);
  const [showNotes, setShowNotes] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const stageRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setCurrentPage(1);
    setPageInput('1');
    setZoomMode('fit');
    setZoomPct(100);
    setRotation(0);
    setPresenting(false);
    setShowNotes(false);
    setShowTextSearch(false);
    setTextQuery('');
  }, [scopeKey]);

  useEffect(() => {
    setPageInput(String(currentPage));
  }, [currentPage]);

  // Presenter timer
  useEffect(() => {
    if (!presenting && !showNotes) return;
    const id = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [presenting, showNotes]);

  // Keyboard navigation in presentation mode
  useEffect(() => {
    if (!presenting) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
        e.preventDefault();
        setCurrentPage((p) => (totalPages > 0 ? Math.min(totalPages, p + 1) : p));
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault();
        setCurrentPage((p) => Math.max(1, p - 1));
      } else if (e.key === 'Escape') {
        setPresenting(false);
        if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [presenting, totalPages]);

  // Fetch main page resource (PNG or text JSON) without AbortSignal on window.fetch
  useEffect(() => {
    // P1-07: Immediately clear stale page content & speaker notes when document or page changes!
    setPageContent(null);
    setPageTextLayer(null);
    if (!descriptor.pages_url_template) {
      return;
    }
    let cancelled = false;
    let createdBlobUrl: string | null = null;
    setPageLoading(true);
    const url = descriptor.pages_url_template.replace('{page}', String(currentPage));

    fetch(url, { credentials: 'same-origin', cache: 'no-store' })
      .then(async (res) => {
        if (cancelled) return;
        if (!res.ok) {
          setPageContent(null);
          setPageTextLayer(null);
          return;
        }
        const ct = (res.headers.get('content-type') || '').toLowerCase();
        if (ct.startsWith('image/')) {
          const blob = await res.blob();
          if (cancelled) return;
          createdBlobUrl = URL.createObjectURL(blob);
          setPageContent({ kind: 'image', url: createdBlobUrl });
          const txtRes = await fetchPreviewPageText(descriptor.pages_url_template!, currentPage);
          if (!cancelled) {
            setPageTextLayer(txtRes.ok ? txtRes.data : null);
          }
        } else {
          const doc = (await res.json()) as { title?: string; text?: string; notes?: string };
          if (!cancelled) {
            setPageContent({ kind: 'text', title: doc.title, text: doc.text || '', notes: doc.notes });
            setPageTextLayer({ title: doc.title, text: doc.text || '', notes: doc.notes });
          }
        }
      })
      .catch(() => {
        if (!cancelled) {
          setPageContent(null);
          setPageTextLayer(null);
        }
      })
      .finally(() => {
        if (!cancelled) setPageLoading(false);
      });

    return () => {
      cancelled = true;
      if (createdBlobUrl) URL.revokeObjectURL(createdBlobUrl);
    };
  }, [scopeKey, descriptor.pages_url_template, currentPage]);

  const togglePresentation = () => {
    const next = !presenting;
    setPresenting(next);
    if (next) {
      setElapsedSec(0);
      void stageRef.current?.requestFullscreen?.().catch(() => undefined);
    } else if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    }
  };

  const commitPageJump = () => {
    const num = Number(pageInput);
    if (Number.isInteger(num) && num >= 1 && (totalPages === 0 || num <= totalPages)) {
      setCurrentPage(num);
    } else {
      setPageInput(String(currentPage));
    }
  };

  const activeNotes = pageTextLayer?.notes || pageContent?.notes || '';
  const activeText = pageTextLayer?.text || pageContent?.text || '';

  return (
    <div ref={stageRef} data-testid="pro-document-reader" className={cn('flex min-h-0 flex-1 overflow-hidden', presenting && 'bg-zinc-950 text-zinc-100')}>
      {/* Outline / Slide Rail */}
      {!presenting && showOutline && descriptor.outline && descriptor.outline.length > 0 && (
        <aside className="hidden w-52 shrink-0 overflow-y-auto border-r bg-muted/15 p-2 md:block">
          <div className="mb-1.5 px-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            {isSlideDeck ? (zh ? '幻灯片目录' : 'Slides') : zh ? '文档大纲' : 'Outline'}
          </div>
          <div className="space-y-0.5">
            {descriptor.outline.map((item, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => item.page && setCurrentPage(item.page)}
                className={cn(
                  'flex w-full cursor-pointer items-center justify-between gap-1 rounded px-1.5 py-1 text-left text-[11px] transition-colors',
                  item.page === currentPage
                    ? 'bg-primary/15 font-medium text-primary'
                    : 'text-foreground/85 hover:bg-accent',
                )}
              >
                <span className="truncate">{item.title}</span>
                {item.page && <span className="shrink-0 font-mono text-[9.5px] text-muted-foreground">{item.page}</span>}
              </button>
            ))}
          </div>
        </aside>
      )}

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
        {/* Document / PDF / Slide Control Bar */}
        <div
          className={cn(
            'flex shrink-0 flex-wrap items-center justify-between gap-1.5 border-b px-2.5 py-1 text-[10.5px]',
            presenting ? 'border-zinc-800 bg-zinc-900 text-zinc-200' : 'bg-muted/20',
          )}
        >
          <div className="flex flex-wrap items-center gap-1">
            {!presenting && descriptor.outline && descriptor.outline.length > 0 && (
              <Button
                type="button"
                variant={showOutline ? 'secondary' : 'outline'}
                size="icon-sm"
                className="size-6"
                onClick={() => setShowOutline((v) => !v)}
                title={zh ? '切换大纲目录' : 'Toggle outline'}
              >
                <PanelLeft className="size-3" />
              </Button>
            )}
            {totalPages > 0 && (
              <div className="flex items-center gap-1">
                <Button
                  type="button"
                  variant="outline"
                  size="icon-sm"
                  className="size-6"
                  disabled={currentPage <= 1}
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeft className="size-3" />
                </Button>
                <input
                  aria-label={zh ? '页码' : 'Page number'}
                  value={pageInput}
                  onChange={(e) => setPageInput(e.target.value)}
                  onBlur={commitPageJump}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') commitPageJump();
                  }}
                  className="h-6 w-10 rounded border bg-background px-1 text-center font-mono text-[10.5px] text-foreground outline-none focus:border-primary"
                />
                <span className="font-mono text-[10px] text-muted-foreground">/ {totalPages}</span>
                <Button
                  type="button"
                  variant="outline"
                  size="icon-sm"
                  className="size-6"
                  disabled={currentPage >= totalPages}
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                >
                  <ChevronRight className="size-3" />
                </Button>
              </div>
            )}

            <div className="mx-1 hidden h-4 w-px bg-border sm:block" />

            <Button
              type="button"
              variant={zoomMode === 'fit' ? 'default' : 'outline'}
              size="xs"
              className="h-6 px-1.5 text-[10px]"
              onClick={() => {
                setZoomMode('fit');
                setZoomPct(100);
              }}
            >
              {zh ? '整页' : 'Fit'}
            </Button>
            <Button
              type="button"
              variant={zoomMode === 'width' ? 'default' : 'outline'}
              size="xs"
              className="h-6 px-1.5 text-[10px]"
              onClick={() => {
                setZoomMode('width');
                setZoomPct(100);
              }}
            >
              {zh ? '适宽' : 'Width'}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="icon-sm"
              className="size-6"
              onClick={() => {
                setZoomMode('pct');
                setZoomPct((z) => Math.max(50, z - 25));
              }}
            >
              <ZoomOut className="size-3" />
            </Button>
            <span className="min-w-9 text-center font-mono text-[10px]">{zoomPct}%</span>
            <Button
              type="button"
              variant="outline"
              size="icon-sm"
              className="size-6"
              onClick={() => {
                setZoomMode('pct');
                setZoomPct((z) => Math.min(250, z + 25));
              }}
            >
              <ZoomIn className="size-3" />
            </Button>
            <Button
              type="button"
              variant="outline"
              size="icon-sm"
              className="size-6"
              onClick={() => setRotation((r) => (r + 90) % 360)}
              title={zh ? '旋转 90°' : 'Rotate 90°'}
            >
              <RotateCw className="size-3" />
            </Button>
          </div>

          <div className="flex items-center gap-1">
            {activeText && (
              <Button
                type="button"
                variant={showTextSearch ? 'secondary' : 'outline'}
                size="xs"
                className="h-6 gap-1 px-2 text-[10px]"
                onClick={() => setShowTextSearch((v) => !v)}
              >
                <Search className="size-2.5" />
                {zh ? '文本/搜索' : 'Text'}
              </Button>
            )}
            {isSlideDeck && (
              <>
                <Button
                  type="button"
                  variant={showNotes ? 'secondary' : 'outline'}
                  size="xs"
                  className="h-6 gap-1 px-2 text-[10px]"
                  onClick={() => setShowNotes((v) => !v)}
                >
                  <StickyNote className="size-2.5" />
                  {zh ? '演讲者备注' : 'Notes'}
                </Button>
                {descriptor.allowed_actions.present && (
                  <Button
                    type="button"
                    variant={presenting ? 'default' : 'outline'}
                    size="xs"
                    className="h-6 gap-1 px-2 text-[10px]"
                    onClick={togglePresentation}
                  >
                    {presenting ? <Minimize2 className="size-2.5" /> : <Play className="size-2.5" />}
                    {presenting ? (zh ? '退出演示' : 'Exit') : zh ? '全屏放映' : 'Present'}
                  </Button>
                )}
              </>
            )}
            {onSwitchToOfficeEngine && !presenting && (
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-6 gap-1 px-2 text-[10px]"
                onClick={onSwitchToOfficeEngine}
              >
                <ExternalLink className="size-2.5" />
                {zh ? '高保真引擎' : 'Office Engine'}
              </Button>
            )}
          </div>
        </div>

        {/* Controlled Text Search & Copy Bar */}
        {showTextSearch && activeText && (
          <div className="flex shrink-0 flex-col gap-1.5 border-b bg-muted/30 px-3 py-2 text-xs">
            <div className="flex items-center justify-between gap-2">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute top-1.5 left-2 size-3 text-muted-foreground" />
                <input
                  value={textQuery}
                  onChange={(e) => setTextQuery(e.target.value)}
                  placeholder={zh ? '搜索当前页提取文本…' : 'Search extracted text on this page…'}
                  className="h-6 w-full rounded border bg-background pr-2 pl-6 text-[11px] outline-none focus:border-primary"
                />
              </div>
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-6 gap-1 text-[10px]"
                onClick={() => {
                  void navigator.clipboard.writeText(activeText).then(() => {
                    setCopiedText(true);
                    window.setTimeout(() => setCopiedText(false), 1500);
                  });
                }}
              >
                {copiedText ? <Check className="size-2.5 text-emerald-500" /> : <Copy className="size-2.5" />}
                {zh ? '复制文本' : 'Copy Text'}
              </Button>
            </div>
            <pre className="max-h-28 overflow-auto whitespace-pre-wrap break-words rounded border bg-background/80 p-2 font-sans text-[11px] leading-relaxed">
              {textQuery.trim()
                ? activeText
                    .split('\n')
                    .filter((l) => l.toLowerCase().includes(textQuery.trim().toLowerCase()))
                    .join('\n') || (zh ? '无匹配行' : 'No matching lines')
                : activeText}
            </pre>
          </div>
        )}

        {/* Main Page Surface */}
        <div className={cn('flex min-h-0 flex-1 overflow-auto p-4', presenting ? 'bg-zinc-950' : 'bg-muted/10')}>
          {pageLoading ? (
            <div className="m-auto flex items-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="size-4 animate-spin" />
              {zh ? '正在隔离渲染页面…' : 'Rendering isolated page…'}
            </div>
          ) : pageContent?.kind === 'image' && pageContent.url ? (
            <div className="m-auto flex items-center justify-center">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={pageContent.url}
                alt={`${descriptor.filename} page ${currentPage}`}
                style={{
                  transform: rotation ? `rotate(${rotation}deg)` : undefined,
                  width: zoomMode === 'width' ? '100%' : zoomMode === 'pct' ? `${zoomPct}%` : undefined,
                }}
                className={cn(
                  'rounded border bg-white shadow-sm transition-transform',
                  zoomMode === 'fit' ? 'max-h-full max-w-full object-contain' : 'h-auto max-w-none',
                )}
              />
            </div>
          ) : pageContent?.kind === 'text' ? (
            <div className={cn('mx-auto w-full max-w-3xl space-y-2.5 rounded-xl border p-5 shadow-xs', presenting ? 'border-zinc-700 bg-zinc-900' : 'bg-card')}>
              {pageContent.title && <h3 className="text-base font-semibold">{pageContent.title}</h3>}
              <pre className="whitespace-pre-wrap break-words font-sans text-[13px] leading-relaxed opacity-95">
                {pageContent.text}
              </pre>
              {descriptor.degraded_reason && !presenting && (
                <p className="border-t pt-2 text-[10.5px] text-muted-foreground">
                  {zh ? `当前为本地安全文本提取视图（${descriptor.degraded_reason}）。` : `Safe local text extraction view (${descriptor.degraded_reason}).`}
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
              {descriptor.allowed_actions.download && (
                <Button type="button" variant="outline" size="xs" asChild>
                  <a href={descriptor.download_url} download={descriptor.filename}>
                    <Download className="size-3" />
                    {zh ? '受权下载' : 'Download'}
                  </a>
                </Button>
              )}
            </div>
          )}
        </div>

        {/* Presenter Notes & Timer Bar */}
        {isSlideDeck && showNotes && (
          <div className={cn('flex shrink-0 items-start justify-between gap-3 border-t px-3 py-2 text-xs', presenting ? 'border-zinc-800 bg-zinc-900' : 'bg-muted/25')}>
            <div className="min-w-0 flex-1 space-y-0.5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                {zh ? `第 ${currentPage} 页演讲者备注` : `Slide ${currentPage} Speaker Notes`}
              </div>
              <p className="whitespace-pre-wrap text-[11.5px] leading-relaxed opacity-90">
                {activeNotes || (zh ? '（本页无备注）' : '(No speaker notes for this slide)')}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-1 rounded border bg-background/60 px-2 py-1 font-mono text-[11px] text-foreground">
              <Clock className="size-3 text-primary" />
              {formatDuration(elapsedSec) || '0:00'}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── 5. Interactive JSON / YAML Structured Tree Viewer ────────────────────────

function parseSimpleYamlToObject(src: string): unknown {
  // Lightweight safe YAML-subset parser (maps/lists/scalars) purely for read-only tree navigation
  const lines = src.split('\n');
  const root: Record<string, unknown> = {};
  const stack: Array<{ indent: number; obj: Record<string, unknown> }> = [{ indent: -1, obj: root }];
  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed || trimmed.startsWith('#') || trimmed === '---' || trimmed === '...') continue;
    const indent = rawLine.length - rawLine.trimStart().length;
    const colonIdx = trimmed.indexOf(':');
    if (colonIdx <= 0) continue;
    const key = trimmed.slice(0, colonIdx).trim().replace(/^["']|["']$/g, '');
    const rest = trimmed.slice(colonIdx + 1).trim();
    while (stack.length > 1 && stack[stack.length - 1].indent >= indent) {
      stack.pop();
    }
    const parent = stack[stack.length - 1].obj;
    if (!rest) {
      const child: Record<string, unknown> = {};
      parent[key] = child;
      stack.push({ indent, obj: child });
    } else if (rest === 'true' || rest === 'false') {
      parent[key] = rest === 'true';
    } else if (rest === 'null' || rest === '~') {
      parent[key] = null;
    } else if (/^-?\d+(\.\d+)?$/.test(rest)) {
      parent[key] = Number(rest);
    } else {
      parent[key] = rest.replace(/^["']|["']$/g, '');
    }
  }
  return root;
}

function JsonTreeNode({
  name,
  value,
  path,
  depth,
  query,
  defaultExpanded,
  onCopyPath,
}: {
  name?: string;
  value: unknown;
  path: string;
  depth: number;
  query: string;
  defaultExpanded: boolean;
  onCopyPath: (p: string) => void;
}) {
  const isObj = value !== null && typeof value === 'object';
  const isArr = Array.isArray(value);
  const [open, setOpen] = useState(defaultExpanded || depth < 2);

  useEffect(() => {
    if (query) setOpen(true);
    else setOpen(defaultExpanded || depth < 2);
  }, [defaultExpanded, query, depth]);

  const q = query.trim().toLowerCase();
  const selfMatch = Boolean(
    q &&
      ((name && name.toLowerCase().includes(q)) ||
        (!isObj && String(value).toLowerCase().includes(q)) ||
        path.toLowerCase().includes(q)),
  );

  if (!isObj) {
    const valClass =
      value === null
        ? 'text-muted-foreground italic'
        : typeof value === 'number'
          ? 'text-sky-600 dark:text-sky-400'
          : typeof value === 'boolean'
            ? 'text-violet-600 dark:text-violet-400'
            : 'text-emerald-700 dark:text-emerald-300';
    return (
      <div
        className={cn(
          'group flex items-baseline gap-1.5 rounded px-1 py-0.5 font-mono text-[11px] hover:bg-muted/40',
          selfMatch && 'bg-amber-500/20',
        )}
        style={{ paddingLeft: `${depth * 14 + 6}px` }}
      >
        {name !== undefined && <span className="font-medium text-foreground/85">{name}:</span>}
        <span className={cn('break-all', valClass)}>
          {typeof value === 'string' ? JSON.stringify(value) : String(value)}
        </span>
        <button
          type="button"
          onClick={() => onCopyPath(path)}
          className="ml-auto hidden cursor-pointer text-[9.5px] text-muted-foreground hover:text-foreground group-hover:inline"
          title={path}
        >
          {path}
        </button>
      </div>
    );
  }

  const entries: Array<[string, unknown]> = isArr
    ? (value as unknown[]).map((v, i) => [String(i), v])
    : Object.entries(value as Record<string, unknown>);

  return (
    <div>
      <div
        className={cn(
          'group flex cursor-pointer items-center gap-1 rounded px-1 py-0.5 font-mono text-[11px] hover:bg-muted/40',
          selfMatch && 'bg-amber-500/20',
        )}
        style={{ paddingLeft: `${depth * 14 + 4}px` }}
        onClick={() => setOpen((o) => !o)}
      >
        {open ? <ChevronDown className="size-3 shrink-0 text-muted-foreground" /> : <ChevronRight className="size-3 shrink-0 text-muted-foreground" />}
        {name !== undefined && <span className="font-medium text-foreground">{name}:</span>}
        <span className="text-muted-foreground">
          {isArr ? `[${entries.length}]` : `{${entries.length}}`}
        </span>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onCopyPath(path);
          }}
          className="ml-auto hidden cursor-pointer text-[9.5px] text-muted-foreground hover:text-foreground group-hover:inline"
        >
          {path}
        </button>
      </div>
      {open && (
        <div>
          {entries.slice(0, 500).map(([k, v]) => (
            <JsonTreeNode
              key={k}
              name={isArr ? `[${k}]` : k}
              value={v}
              path={isArr ? `${path}[${k}]` : `${path}.${k}`}
              depth={depth + 1}
              query={query}
              defaultExpanded={defaultExpanded}
              onCopyPath={onCopyPath}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export function JsonYamlTreeViewer({
  content,
  format,
  zh,
}: {
  content: string;
  format: 'json' | 'yaml';
  zh: boolean;
}) {
  const [query, setQuery] = useState('');
  const [expandAll, setExpandAll] = useState(false);
  const [copiedPath, setCopiedPath] = useState<string | null>(null);

  const parsed = useMemo(() => {
    if (format === 'json') {
      try {
        return { ok: true as const, data: JSON.parse(content) as unknown };
      } catch (err) {
        return { ok: false as const, error: err instanceof Error ? err.message : 'Invalid JSON' };
      }
    }
    try {
      return { ok: true as const, data: parseSimpleYamlToObject(content) };
    } catch {
      return { ok: false as const, error: 'YAML parse fallback' };
    }
  }, [content, format]);

  const handleCopyPath = (p: string) => {
    void navigator.clipboard.writeText(p).catch(() => undefined);
    setCopiedPath(p);
    window.setTimeout(() => setCopiedPath(null), 1500);
  };

  if (!parsed.ok) {
    return (
      <div className="min-h-0 flex-1 overflow-auto p-3 font-mono text-[11.5px]">
        <div className="mb-2 text-[11px] text-amber-600">{parsed.error}</div>
        <pre className="whitespace-pre-wrap break-words">{content}</pre>
      </div>
    );
  }

  return (
    <div data-testid="json-yaml-tree-viewer" className="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/20 px-2.5 py-1">
        <div className="relative w-56 max-w-full">
          <Search className="pointer-events-none absolute top-1.5 left-2 size-3 text-muted-foreground" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={zh ? '搜索键名、值或路径…' : 'Search keys, values, or paths…'}
            className="h-6 w-full rounded border bg-background pr-2 pl-6 text-[11px] outline-none focus:border-primary"
          />
        </div>
        <div className="flex items-center gap-1.5">
          {copiedPath && (
            <span className="font-mono text-[10px] text-emerald-600 dark:text-emerald-400">
              {zh ? '已复制' : 'Copied'} {copiedPath}
            </span>
          )}
          <Button type="button" variant="outline" size="xs" className="h-6 text-[10px]" onClick={() => setExpandAll((e) => !e)}>
            {expandAll ? (zh ? '折叠' : 'Collapse') : zh ? '全部展开' : 'Expand All'}
          </Button>
        </div>
      </div>
      <div className="min-h-0 flex-1 overflow-auto p-2">
        <JsonTreeNode
          value={parsed.data}
          path="$"
          depth={0}
          query={query}
          defaultExpanded={expandAll}
          onCopyPath={handleCopyPath}
        />
      </div>
    </div>
  );
}

// ── 6. Pre-Save / Conflict Line Diff Preview ─────────────────────────────────

export function LineDiffPreview({
  original,
  modified,
  zh,
}: {
  original: string;
  modified: string;
  zh: boolean;
}) {
  const diffRows = useMemo(() => {
    const a = original.split('\n');
    const b = modified.split('\n');
    const maxLen = Math.max(a.length, b.length);
    const out: Array<{ kind: 'same' | 'removed' | 'added'; lineNo: number; text: string }> = [];
    for (let i = 0; i < Math.min(maxLen, 2000); i++) {
      const la = a[i];
      const lb = b[i];
      if (la === lb && la !== undefined) {
        out.push({ kind: 'same', lineNo: i + 1, text: la });
      } else {
        if (la !== undefined) out.push({ kind: 'removed', lineNo: i + 1, text: la });
        if (lb !== undefined) out.push({ kind: 'added', lineNo: i + 1, text: lb });
      }
    }
    return out;
  }, [original, modified]);

  const addedCount = diffRows.filter((r) => r.kind === 'added').length;
  const removedCount = diffRows.filter((r) => r.kind === 'removed').length;

  return (
    <div data-testid="pre-save-diff-preview" className="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div className="flex shrink-0 items-center justify-between border-b bg-muted/25 px-3 py-1 text-[10.5px]">
        <span className="font-medium">{zh ? '保存前变更对比（Diff）' : 'Pre-Save Diff Preview'}</span>
        <div className="flex items-center gap-2 font-mono text-[10px]">
          <span className="text-emerald-600 dark:text-emerald-400">+{addedCount}</span>
          <span className="text-rose-600 dark:text-rose-400">-{removedCount}</span>
        </div>
      </div>
      <div className="min-h-0 flex-1 overflow-auto font-mono text-[11px]">
        {diffRows.map((row, idx) => (
          <div
            key={idx}
            className={cn(
              'flex gap-2 px-3 py-0.5 whitespace-pre-wrap break-all',
              row.kind === 'added' && 'bg-emerald-500/15 text-emerald-900 dark:text-emerald-200',
              row.kind === 'removed' && 'bg-rose-500/15 text-rose-900 dark:text-rose-200',
            )}
          >
            <span className="w-8 shrink-0 select-none text-right text-[10px] text-muted-foreground">{row.lineNo}</span>
            <span className="w-3 shrink-0 select-none font-bold">
              {row.kind === 'added' ? '+' : row.kind === 'removed' ? '-' : ' '}
            </span>
            <span className="flex-1">{row.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── 7. Markdown Heading TOC Helper ───────────────────────────────────────────

export function extractMarkdownHeadings(markdown: string): Array<{ level: number; text: string }> {
  const out: Array<{ level: number; text: string }> = [];
  for (const line of markdown.split('\n')) {
    const m = /^(#{1,3})\s+(.+?)\s*#*$/.exec(line.trim());
    if (m) {
      out.push({ level: m[1].length, text: m[2].trim() });
      if (out.length >= 60) break;
    }
  }
  return out;
}
