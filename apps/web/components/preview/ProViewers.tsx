'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Clock,
  Columns2,
  Copy,
  Download,
  Eye,
  FileAudio,
  FileText,
  Film,
  Grid2x2,
  Loader2,
  Lock,
  Maximize2,
  Minimize2,
  PanelLeft,
  Pause,
  Pencil,
  PictureInPicture2,
  Play,
  Presentation,
  Pointer,
  RotateCcw,
  RotateCw,
  Save,
  Search,
  Sparkles,
  StickyNote,
  Volume2,
  VolumeX,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import {
  createOfficeSession,
  fetchOfficeEditModel,
  fetchPresentationScene,
  fetchPreviewDescriptor,
  fetchPreviewPageText,
  fetchTextWindow,
  generateIdempotencyKey,
  searchTextByUrl,
  submitOfficeStructuredPatch,
  type SearchMatchItem,
  type TextWindowPayload,
} from '@/lib/preview/api';
import type {
  OfficeEditModelResponse,
  OfficeSessionInfo,
  OfficeSessionMode,
  PresentationScenePayload,
  PresentationSlideScene,
  PresentationTransition,
  PreviewDescriptor,
  SaveMode,
} from '@/lib/preview/contract';
import { DynamicWatermarkOverlay } from './DynamicWatermarkOverlay';
import {
  buildNonCollidingCopyFilename,
  resolveOfficePatchSaveMode,
} from '@/lib/preview/xlsxEditHelpers';
import {
  classifyDocxParagraphVariant,
  estimateParagraphRows,
} from '@/lib/preview/officeEditPolicy';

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
  initialMode = 'view',
  fullscreenTargetRef,
  onFallbackToPages,
}: {
  descriptor: PreviewDescriptor;
  csrfToken?: string;
  zh: boolean;
  initialMode?: OfficeSessionMode;
  fullscreenTargetRef?: React.RefObject<HTMLElement | null>;
  onFallbackToPages?: () => void;
}) {
  const sessionUrl = descriptor.office_session_url;
  const actions = descriptor.allowed_actions;
  const enforcedWatermark = Boolean(descriptor.watermark?.enforced);
  const canEdit = Boolean(actions.edit_in_place && descriptor.edit_capability.edit_mode === 'office_session');
  const canPresent = Boolean(actions.present);

  const safeInitialMode: OfficeSessionMode =
    initialMode === 'present' && canPresent
      ? 'present'
      : initialMode === 'edit' && canEdit
        ? 'edit'
        : 'view';

  const [mode, setMode] = useState<OfficeSessionMode>(safeInitialMode);
  const [session, setSession] = useState<OfficeSessionInfo | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [frameKey, setFrameKey] = useState(0);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const wopiFormRef = useRef<HTMLFormElement | null>(null);
  const wopiIframeRef = useRef<HTMLIFrameElement | null>(null);
  const presentTriggeredRef = useRef(false);
  const reqSeqRef = useRef(0);
  const activeDescIdRef = useRef(descriptor.descriptor_id);
  activeDescIdRef.current = descriptor.descriptor_id;

  const iframeName = useMemo(
    () => `veronica-wopi-${descriptor.descriptor_id.replace(/[^a-zA-Z0-9_-]/g, '')}-${frameKey}`,
    [descriptor.descriptor_id, frameKey],
  );

  // Reset mode safely whenever descriptor or requested initialMode changes (P1-06)
  useEffect(() => {
    setMode(safeInitialMode);
    setSession(null);
    setError(null);
    presentTriggeredRef.current = false;
  }, [descriptor.descriptor_id, safeInitialMode]);

  const sendCollaboraPresentAction = useCallback(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || mode !== 'present' || !session.frame_origin) {
      return;
    }
    const win = wopiIframeRef.current?.contentWindow;
    if (!win) return;
    let targetOrigin: string;
    try {
      targetOrigin = new URL(session.frame_origin).origin;
    } catch {
      return;
    }
    try {
      win.postMessage(JSON.stringify({ MessageId: 'Host_PostmessageReady' }), targetOrigin);
      win.postMessage(JSON.stringify({ MessageId: 'Action_Presentation' }), targetOrigin);
      presentTriggeredRef.current = true;
    } catch {
      // ignore cross-origin postMessage startup race; will retry on App_LoadingStatus
    }
  }, [session, mode]);

  // Collabora WOPI PostMessage handshake for 1-click Pro Slideshow presentation mode
  useEffect(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || mode !== 'present' || !session.frame_origin) {
      return;
    }
    let expectedOrigin: string;
    try {
      expectedOrigin = new URL(session.frame_origin).origin;
    } catch {
      return;
    }
    const onMessage = (event: MessageEvent) => {
      if (event.origin !== expectedOrigin) return;
      let parsed: Record<string, unknown> | null = null;
      if (typeof event.data === 'string') {
        try {
          const obj = JSON.parse(event.data);
          if (obj && typeof obj === 'object') parsed = obj as Record<string, unknown>;
        } catch {
          return;
        }
      } else if (event.data && typeof event.data === 'object') {
        parsed = event.data as Record<string, unknown>;
      }
      if (!parsed) return;
      const msgId = String(parsed.MessageId ?? '');
      const status = String((parsed.Values as Record<string, unknown> | undefined)?.Status ?? '');
      if (msgId === 'App_LoadingStatus' && status === 'Document_Loaded' && !presentTriggeredRef.current) {
        sendCollaboraPresentAction();
      }
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, [session, mode, sendCollaboraPresentAction]);

  // Clean fullscreen exit back to native viewer when in present mode
  useEffect(() => {
    if (mode !== 'present' || !onFallbackToPages) return;
    let wasFullscreen = Boolean(document.fullscreenElement);
    const onFsChange = () => {
      const nowFs = Boolean(document.fullscreenElement);
      if (wasFullscreen && !nowFs) {
        onFallbackToPages();
      }
      wasFullscreen = nowFs;
    };
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, [mode, onFallbackToPages]);

  const launchSession = useCallback(
    async (targetMode: OfficeSessionMode) => {
      if (!sessionUrl) return;
      const mySeq = ++reqSeqRef.current;
      const targetDescId = descriptor.descriptor_id;
      setLoading(true);
      setError(null);
      setSession(null);
      const activeTheme: 'dark' | 'light' =
        typeof document !== 'undefined' && document.documentElement.classList.contains('dark') ? 'dark' : 'light';
      const res = await createOfficeSession(sessionUrl, targetMode, {
        csrfToken,
        theme: activeTheme,
        uiMode: 'compact',
      });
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
    const el = (enforcedWatermark && fullscreenTargetRef?.current) || containerRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    } else {
      void el.requestFullscreen?.().catch(() => undefined);
    }
  };

  const providerLabel =
    descriptor.office_engine_provider === 'collabora_wopi'
      ? 'Collabora'
      : descriptor.office_engine_provider === 'onlyoffice'
        ? 'ONLYOFFICE'
        : descriptor.office_engine_provider === 'wps_weboffice'
          ? 'WPS'
          : 'Office';

  return (
    <div ref={containerRef} data-testid="office-engine-frame" className="flex min-h-0 flex-1 flex-col bg-background">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-border/60 bg-muted/25 px-2.5 py-1.5 text-[11px]">
        <div className="flex items-center gap-1.5">
          <Badge variant="secondary" className="h-5 gap-1 px-1.5 text-[9.5px] font-medium">
            {mode === 'edit' ? <Pencil className="size-2.5" /> : <Eye className="size-2.5" />}
            {providerLabel}
          </Badge>
          <div className="inline-flex items-center rounded-md border border-border/70 bg-background p-0.5 shadow-xs">
            <button
              type="button"
              onClick={() => setMode('view')}
              className={cn(
                'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                mode === 'view' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
              )}
            >
              <Eye className="size-2.5" />
              {zh ? '预览' : 'Preview'}
            </button>
            {canEdit && (
              <button
                type="button"
                onClick={() => setMode('edit')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                  mode === 'edit' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Pencil className="size-2.5" />
                {zh ? '编辑' : 'Edit'}
              </button>
            )}
            {canPresent && (
              <button
                type="button"
                onClick={() => setMode('present')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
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
              <ChevronLeft className="size-2.5" />
              {mode === 'edit' ? (zh ? '退出编辑' : 'Exit Edit') : zh ? '返回预览' : 'Back to Preview'}
            </Button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex flex-1 items-center justify-center gap-2 text-xs text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          {zh ? '正在加载文档编辑器…' : 'Loading Office workspace…'}
        </div>
      ) : error ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center">
          <AlertTriangle className="size-7 text-amber-500" />
          <div className="text-xs font-medium">
            {zh ? 'Office 编辑服务暂不可用' : 'Office service temporarily unavailable'}
          </div>
          <div className="font-mono text-[10.5px] text-muted-foreground">{error}</div>
          <div className="flex items-center gap-2">
            <Button type="button" variant="outline" size="xs" onClick={() => void launchSession(mode)}>
              {zh ? '重试连接' : 'Retry'}
            </Button>
            {onFallbackToPages && (
              <Button type="button" size="xs" onClick={onFallbackToPages}>
                {zh ? '返回预览' : 'Back to Preview'}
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
            {session.form_fields &&
              Object.entries(session.form_fields).map(([fieldName, fieldValue]) => (
                <input key={fieldName} type="hidden" name={fieldName} value={fieldValue} />
              ))}
          </form>
          <iframe
            ref={wopiIframeRef}
            key={iframeName}
            name={iframeName}
            title={descriptor.filename}
            onLoad={() => {
              if (mode === 'present') {
                sendCollaboraPresentAction();
              }
            }}
            sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-downloads"
            referrerPolicy="no-referrer"
            allow={enforcedWatermark ? "fullscreen 'none'; clipboard-read; clipboard-write" : 'fullscreen; clipboard-read; clipboard-write'}
            className="h-full w-full border-0 bg-background"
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
            allow={enforcedWatermark ? "fullscreen 'none'" : 'fullscreen'}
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
          allow={enforcedWatermark ? "fullscreen 'none'" : 'fullscreen'}
          className="h-full w-full border-0 bg-white"
        />
      ) : null}
    </div>
  );
}

// ── 2. Pro Image Viewer (Pinch / Wheel Zoom, Drag Pan, Double-Click, Rotate, Checkerboard) ───

const MIN_IMAGE_SCALE = 0.1;
const MAX_IMAGE_SCALE = 8;

function clampScale(s: number): number {
  return Math.max(MIN_IMAGE_SCALE, Math.min(MAX_IMAGE_SCALE, s));
}

export function ProImageViewer({
  src,
  filename,
  byteLength,
  scopeKey,
  zh,
  fullscreenTargetRef,
  onImageError,
}: {
  src: string;
  filename: string;
  byteLength: number;
  scopeKey: string;
  zh: boolean;
  fullscreenTargetRef?: React.RefObject<HTMLElement | null>;
  onImageError?: () => void;
}) {
  const [fitMode, setFitMode] = useState<'fit' | 'width' | 'custom'>('fit');
  const [scale, setScale] = useState(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [rotation, setRotation] = useState(0);
  const [checkerboard, setCheckerboard] = useState(true);
  const [dims, setDims] = useState<{ w: number; h: number } | null>(null);
  const [stageSize, setStageSize] = useState<{ w: number; h: number }>({ w: 0, h: 0 });
  const [interacting, setInteracting] = useState(false);
  const [hudVisible, setHudVisible] = useState(false);

  const rootRef = useRef<HTMLDivElement | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const hudTimerRef = useRef<number | null>(null);

  // Refs synced to latest transform for smooth 60/120fps pointer & touch gestures
  const scaleRef = useRef(scale);
  const panRef = useRef(pan);
  scaleRef.current = scale;
  panRef.current = pan;

  const dragRef = useRef<{
    pointerId: number;
    startX: number;
    startY: number;
    origPanX: number;
    origPanY: number;
  } | null>(null);

  const pinchRef = useRef<{
    startDist: number;
    startScale: number;
    startPanX: number;
    startPanY: number;
    startMidX: number;
    startMidY: number;
  } | null>(null);

  const flashHud = useCallback(() => {
    setHudVisible(true);
    if (hudTimerRef.current) window.clearTimeout(hudTimerRef.current);
    hudTimerRef.current = window.setTimeout(() => setHudVisible(false), 900);
  }, []);

  useEffect(() => {
    return () => {
      if (hudTimerRef.current) window.clearTimeout(hudTimerRef.current);
    };
  }, []);

  // Observe stage dimensions for exact Fit / Width scale computation
  useEffect(() => {
    const el = stageRef.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const update = () => {
      const rect = el.getBoundingClientRect();
      setStageSize({ w: rect.width, h: rect.height });
    };
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const isRotatedOdd = rotation % 180 !== 0;
  const effW = dims ? (isRotatedOdd ? dims.h : dims.w) : 0;
  const effH = dims ? (isRotatedOdd ? dims.w : dims.h) : 0;

  const clampPan = useCallback(
    (x: number, y: number, targetScale: number): { x: number; y: number } => {
      if (!effW || !effH || !stageSize.w || !stageSize.h) return { x, y };
      const margin = 64;
      const maxX = Math.max(80, stageSize.w / 2 + (effW * targetScale) / 2 - margin);
      const maxY = Math.max(80, stageSize.h / 2 + (effH * targetScale) / 2 - margin);
      return {
        x: Math.max(-maxX, Math.min(maxX, x)),
        y: Math.max(-maxY, Math.min(maxY, y)),
      };
    },
    [effW, effH, stageSize.w, stageSize.h],
  );
  const clampPanRef = useRef(clampPan);
  clampPanRef.current = clampPan;

  const fitScale = useMemo(() => {
    if (!effW || !effH || !stageSize.w || !stageSize.h) return 1;
    const pad = 28;
    const sw = Math.max(40, stageSize.w - pad);
    const sh = Math.max(40, stageSize.h - pad);
    return clampScale(Math.min(sw / effW, sh / effH, 1));
  }, [effW, effH, stageSize.w, stageSize.h]);

  const widthScale = useMemo(() => {
    if (!effW || !stageSize.w) return 1;
    const sw = Math.max(40, stageSize.w - 28);
    return clampScale(sw / effW);
  }, [effW, stageSize.w]);

  const resetView = useCallback(() => {
    setFitMode('fit');
    setScale(fitScale);
    setPan({ x: 0, y: 0 });
    setRotation(0);
    flashHud();
  }, [fitScale, flashHud]);

  const isOffset = Math.abs(pan.x) > 4 || Math.abs(pan.y) > 4;
  const isZoomedAway = dims ? Math.abs(scale - fitScale) > 0.04 : false;
  const isTransformed = isOffset || isZoomedAway || rotation !== 0 || fitMode !== 'fit';

  // Reset cleanly on new image
  useEffect(() => {
    setFitMode('fit');
    setScale(1);
    setPan({ x: 0, y: 0 });
    setRotation(0);
    setDims(null);
    setInteracting(false);
    setHudVisible(false);
  }, [scopeKey]);

  // Sync scale when in fit / width mode and dimensions or rotation settle
  useEffect(() => {
    if (!dims || !stageSize.w || !stageSize.h) return;
    if (fitMode === 'fit') {
      setScale(fitScale);
      setPan({ x: 0, y: 0 });
    } else if (fitMode === 'width') {
      setScale(widthScale);
      setPan({ x: 0, y: 0 });
    }
  }, [fitMode, fitScale, widthScale, dims, stageSize.w, stageSize.h]);

  // Anchor zoom cleanly around a viewport point `(clientX, clientY)` relative to stage center
  const zoomAroundPoint = useCallback(
    (nextScaleRaw: number, clientX?: number, clientY?: number) => {
      const el = stageRef.current;
      const curScale = scaleRef.current;
      const curPan = panRef.current;
      const nextScale = clampScale(nextScaleRaw);
      if (Math.abs(nextScale - curScale) < 0.0005) return;

      let nextPanX = curPan.x;
      let nextPanY = curPan.y;
      if (el && clientX !== undefined && clientY !== undefined) {
        const rect = el.getBoundingClientRect();
        const cx = clientX - (rect.left + rect.width / 2);
        const cy = clientY - (rect.top + rect.height / 2);
        const ratio = nextScale / curScale;
        nextPanX = cx - (cx - curPan.x) * ratio;
        nextPanY = cy - (cy - curPan.y) * ratio;
      } else {
        const ratio = nextScale / curScale;
        nextPanX = curPan.x * ratio;
        nextPanY = curPan.y * ratio;
      }

      setFitMode('custom');
      setScale(nextScale);
      setPan(clampPanRef.current(nextPanX, nextPanY, nextScale));
      flashHud();
    },
    [flashHud],
  );

  // Native non-passive Wheel (trackpad pinch ctrlKey/metaKey + Ctrl/Cmd scroll + two-finger pan)
  // AND Two-Finger Touch Pinch-to-Zoom!
  useEffect(() => {
    const el = stageRef.current;
    if (!el) return;

    const onWheel = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey) {
        // Trackpad pinch-to-zoom (Safari/Chrome/macOS emits ctrlKey=true wheel events) or Ctrl+Scroll
        e.preventDefault();
        setInteracting(true);
        const factor = Math.exp(-e.deltaY * 0.0085);
        zoomAroundPoint(scaleRef.current * factor, e.clientX, e.clientY);
        window.setTimeout(() => setInteracting(false), 120);
        return;
      }
      // Smooth 2-finger trackpad pan when zoomed beyond Fit
      if (scaleRef.current > fitScale * 1.02 || Math.abs(panRef.current.x) > 1 || Math.abs(panRef.current.y) > 1) {
        e.preventDefault();
        setFitMode('custom');
        setPan((prev) => clampPanRef.current(prev.x - e.deltaX, prev.y - e.deltaY, scaleRef.current));
      }
    };

    const touchDist = (t1: Touch, t2: Touch) =>
      Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY);

    const onTouchStart = (e: TouchEvent) => {
      if (e.touches.length === 2) {
        e.preventDefault();
        const [t1, t2] = [e.touches[0], e.touches[1]];
        setInteracting(true);
        pinchRef.current = {
          startDist: Math.max(10, touchDist(t1, t2)),
          startScale: scaleRef.current,
          startPanX: panRef.current.x,
          startPanY: panRef.current.y,
          startMidX: (t1.clientX + t2.clientX) / 2,
          startMidY: (t1.clientY + t2.clientY) / 2,
        };
      }
    };

    const onTouchMove = (e: TouchEvent) => {
      if (e.touches.length === 2 && pinchRef.current) {
        e.preventDefault();
        const [t1, t2] = [e.touches[0], e.touches[1]];
        const p = pinchRef.current;
        const curDist = Math.max(10, touchDist(t1, t2));
        const curMidX = (t1.clientX + t2.clientX) / 2;
        const curMidY = (t1.clientY + t2.clientY) / 2;
        const nextScale = clampScale(p.startScale * (curDist / p.startDist));
        const rect = el.getBoundingClientRect();
        const startRelX = p.startMidX - (rect.left + rect.width / 2);
        const startRelY = p.startMidY - (rect.top + rect.height / 2);
        const ratio = nextScale / p.startScale;
        const nextPanX = startRelX - (startRelX - p.startPanX) * ratio + (curMidX - p.startMidX);
        const nextPanY = startRelY - (startRelY - p.startPanY) * ratio + (curMidY - p.startMidY);
        setFitMode('custom');
        setScale(nextScale);
        setPan(clampPanRef.current(nextPanX, nextPanY, nextScale));
        flashHud();
      }
    };

    const onTouchEnd = (e: TouchEvent) => {
      if (e.touches.length < 2 && pinchRef.current) {
        pinchRef.current = null;
        setInteracting(false);
      }
    };

    el.addEventListener('wheel', onWheel, { passive: false });
    el.addEventListener('touchstart', onTouchStart, { passive: false });
    el.addEventListener('touchmove', onTouchMove, { passive: false });
    el.addEventListener('touchend', onTouchEnd);
    el.addEventListener('touchcancel', onTouchEnd);
    return () => {
      el.removeEventListener('wheel', onWheel);
      el.removeEventListener('touchstart', onTouchStart);
      el.removeEventListener('touchmove', onTouchMove);
      el.removeEventListener('touchend', onTouchEnd);
      el.removeEventListener('touchcancel', onTouchEnd);
    };
  }, [fitScale, zoomAroundPoint, flashHud]);

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0 || pinchRef.current) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    setInteracting(true);
    dragRef.current = {
      pointerId: e.pointerId,
      startX: e.clientX,
      startY: e.clientY,
      origPanX: panRef.current.x,
      origPanY: panRef.current.y,
    };
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    if (!d || d.pointerId !== e.pointerId || pinchRef.current) return;
    const dx = e.clientX - d.startX;
    const dy = e.clientY - d.startY;
    if (Math.abs(dx) > 2 || Math.abs(dy) > 2) {
      setFitMode('custom');
      setPan(clampPanRef.current(d.origPanX + dx, d.origPanY + dy, scaleRef.current));
    }
  };

  const handlePointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
    if (dragRef.current?.pointerId === e.pointerId) {
      dragRef.current = null;
      setInteracting(false);
    }
  };

  const handleDoubleClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (isOffset || isZoomedAway || rotation !== 0) {
      resetView();
    } else {
      const targetScale = fitScale < 0.85 ? Math.min(2, Math.max(1, fitScale * 2)) : 2;
      zoomAroundPoint(targetScale, e.clientX, e.clientY);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key === '+' || e.key === '=') {
      e.preventDefault();
      zoomAroundPoint(scaleRef.current * 1.25);
    } else if (e.key === '-' || e.key === '_') {
      e.preventDefault();
      zoomAroundPoint(scaleRef.current / 1.25);
    } else if (e.key === '0' || (e.key === 'Escape' && !document.fullscreenElement && isTransformed)) {
      e.preventDefault();
      resetView();
    } else if (e.key === '1') {
      e.preventDefault();
      setFitMode('custom');
      setScale(1);
      setPan({ x: 0, y: 0 });
      flashHud();
    } else if (e.key === 'r' || e.key === 'R') {
      e.preventDefault();
      setRotation((r) => (r + 90) % 360);
    }
  };

  const toggleFullscreen = () => {
    const el = fullscreenTargetRef?.current || rootRef.current;
    if (!el) return;
    if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
    else void el.requestFullscreen?.().catch(() => undefined);
  };

  const displayPct = Math.max(1, Math.round(scale * 100));

  return (
    <div
      ref={rootRef}
      tabIndex={0}
      onKeyDown={handleKeyDown}
      data-testid="pro-image-viewer"
      className="flex min-h-0 flex-1 flex-col overflow-hidden bg-background outline-none"
    >
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-1.5 border-b bg-muted/20 px-2.5 py-1 text-[10.5px]">
        <div className="flex flex-wrap items-center gap-1">
          <Button
            type="button"
            variant={fitMode === 'fit' ? 'default' : 'outline'}
            size="xs"
            className="h-6 px-2 text-[10px]"
            onClick={() => {
              setFitMode('fit');
              setScale(fitScale);
              setPan({ x: 0, y: 0 });
              flashHud();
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
              setScale(widthScale);
              setPan({ x: 0, y: 0 });
              flashHud();
            }}
          >
            {zh ? '适应宽度' : 'Fit Width'}
          </Button>
          <Button
            type="button"
            variant={fitMode === 'custom' && Math.abs(scale - 1) < 0.02 ? 'default' : 'outline'}
            size="xs"
            className="h-6 px-2 text-[10px]"
            onClick={() => {
              setFitMode('custom');
              setScale(1);
              setPan({ x: 0, y: 0 });
              flashHud();
            }}
          >
            1:1
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="size-6"
            onClick={() => zoomAroundPoint(scaleRef.current / 1.25)}
            title={zh ? '缩小 (-)' : 'Zoom out (-)'}
          >
            <ZoomOut className="size-3" />
          </Button>
          <span className="min-w-11 text-center font-mono text-[10px] tabular-nums text-muted-foreground">
            {displayPct}%
          </span>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="size-6"
            onClick={() => zoomAroundPoint(scaleRef.current * 1.25)}
            title={zh ? '放大 (+)' : 'Zoom in (+)'}
          >
            <ZoomIn className="size-3" />
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="size-6"
            onClick={() => setRotation((r) => (r + 90) % 360)}
            title={zh ? '旋转 90° (R)' : 'Rotate 90° (R)'}
          >
            <RotateCw className="size-3" />
          </Button>
          <Button
            type="button"
            variant={isTransformed ? 'secondary' : 'outline'}
            size="xs"
            className="h-6 gap-1 px-2 text-[10px]"
            disabled={!isTransformed}
            onClick={resetView}
            title={zh ? '重置缩放、位置与旋转 (0 / Esc)' : 'Reset zoom, position & rotation (0 / Esc)'}
            data-testid="image-reset-view-btn"
          >
            <RotateCcw className="size-3" />
            <span>{zh ? '重置' : 'Reset'}</span>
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
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="size-6"
            onClick={toggleFullscreen}
            title={zh ? '全屏查看' : 'Fullscreen'}
          >
            <Maximize2 className="size-3" />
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
        ref={stageRef}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
        onDoubleClick={handleDoubleClick}
        className={cn(
          'relative flex min-h-0 flex-1 select-none items-center justify-center overflow-hidden touch-none',
          interacting ? 'cursor-grabbing' : 'cursor-grab',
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
          draggable={false}
          onLoad={(e) => {
            const img = e.currentTarget;
            if (img.naturalWidth && img.naturalHeight) {
              setDims({ w: img.naturalWidth, h: img.naturalHeight });
            }
          }}
          onError={() => onImageError?.()}
          style={{
            transform: `translate3d(${pan.x}px, ${pan.y}px, 0) scale(${scale}) rotate(${rotation}deg)`,
            transformOrigin: 'center center',
            willChange: interacting ? 'transform' : 'auto',
          }}
          className={cn(
            'max-h-none max-w-none',
            interacting ? 'transition-none' : 'transition-transform duration-150 ease-out',
          )}
        />

        {/* Floating Reset Pill when panned/rotated, or transient Zoom Percentage HUD Pill */}
        {isOffset || rotation !== 0 ? (
          <button
            type="button"
            data-testid="image-reset-view-pill"
            onPointerDown={(e) => e.stopPropagation()}
            onDoubleClick={(e) => e.stopPropagation()}
            onClick={resetView}
            className="pointer-events-auto absolute bottom-3 left-1/2 flex -translate-x-1/2 items-center gap-1.5 rounded-full border border-border/80 bg-background/90 px-3 py-1 text-[11px] font-medium text-foreground shadow-md backdrop-blur-md transition-colors hover:bg-accent"
          >
            <RotateCcw className="size-3 text-muted-foreground" />
            <span>{zh ? '居中复位' : 'Recenter'}</span>
            <span className="font-mono text-[10.5px] text-muted-foreground">· {displayPct}%</span>
          </button>
        ) : (
          <div
            className={cn(
              'pointer-events-none absolute bottom-3 left-1/2 -translate-x-1/2 rounded-full border border-border/70 bg-background/85 px-3 py-1 font-mono text-[11px] font-medium text-foreground shadow-sm backdrop-blur-md transition-opacity duration-200',
              hudVisible ? 'opacity-100' : 'opacity-0',
            )}
          >
            {displayPct}%
          </div>
        )}

        {/* Subtle bottom-right gesture hint */}
        <div className="pointer-events-none absolute right-2.5 bottom-2 hidden rounded-md bg-background/70 px-2 py-0.5 text-[10px] text-muted-foreground backdrop-blur-xs sm:block">
          {zh ? '双指捏合缩放 · 拖拽平移 · 双击居中/缩放' : 'Pinch zoom · Drag pan · Double-click reset/zoom'}
        </div>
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
  expectedEtag,
  enforcedWatermark = false,
  fullscreenTargetRef,
  zh,
}: {
  kind: 'video' | 'audio';
  src: string;
  posterUrl?: string | null;
  filename: string;
  byteLength: number;
  mediaMetadata: Record<string, unknown>;
  scopeKey: string;
  expectedEtag?: string;
  enforcedWatermark?: boolean;
  fullscreenTargetRef?: React.RefObject<HTMLElement | null>;
  zh: boolean;
}) {
  const playerRootRef = useRef<HTMLDivElement | null>(null);
  const mediaRef = useRef<HTMLVideoElement | HTMLAudioElement | null>(null);
  const [rate, setRate] = useState<number>(1);
  const [muted, setMuted] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [durationSec, setDurationSec] = useState(0);
  const [versionChanged, setVersionChanged] = useState(false);
  const scopeRef = useRef(scopeKey);
  const probeSeqRef = useRef(0);
  scopeRef.current = scopeKey;

  useEffect(() => {
    probeSeqRef.current += 1;
    setRate(1);
    setMuted(false);
    setPlaying(false);
    setCurrentTime(0);
    setDurationSec(0);
    setVersionChanged(false);
  }, [scopeKey]);

  const togglePlayPause = () => {
    const el = mediaRef.current;
    if (!el) return;
    if (el.paused) {
      void el.play().catch(() => undefined);
    } else {
      el.pause();
    }
  };

  const handleSeek = (nextSec: number) => {
    const el = mediaRef.current;
    if (!el || !Number.isFinite(nextSec)) return;
    el.currentTime = Math.max(0, Math.min(durationSec || nextSec, nextSec));
    setCurrentTime(el.currentTime);
  };

  const handleOuterFullscreen = () => {
    const el = fullscreenTargetRef?.current || playerRootRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    } else {
      void el.requestFullscreen?.().catch(() => undefined);
    }
  };

  const probeMediaFailure = useCallback(async () => {
    const seq = ++probeSeqRef.current;
    const expectedScope = scopeKey;
    try {
      // Deliberately omit AbortSignal on short request (Next.js 16 dev rule)
      const res = await fetch(src, {
        method: 'HEAD',
        credentials: 'same-origin',
        cache: 'no-store',
        headers: expectedEtag ? { 'If-Match': expectedEtag } : undefined,
      });
      if (probeSeqRef.current !== seq || scopeRef.current !== expectedScope) return;
      const gotEtag = res.headers.get('etag');
      if (
        res.status === 412 ||
        res.status === 404 ||
        res.status === 403 ||
        (expectedEtag && gotEtag && gotEtag !== expectedEtag)
      ) {
        setVersionChanged(true);
      }
    } catch {
      // leave standard media error state
    }
  }, [src, scopeKey, expectedEtag]);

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
    <div ref={playerRootRef} data-testid="pro-media-player" className="flex min-h-0 flex-1 flex-col bg-muted/10">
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
          {kind === 'video' && !enforcedWatermark && (
            <Button type="button" variant="outline" size="icon-sm" className="size-6" onClick={() => void handlePip()} title={zh ? '画中画' : 'Picture in Picture'}>
              <PictureInPicture2 className="size-3" />
            </Button>
          )}
        </div>
      </div>

      {versionChanged && (
        <div className="flex shrink-0 items-center justify-center gap-2 border-b border-amber-500/40 bg-amber-500/10 px-3 py-1 text-[11px] text-amber-800 dark:text-amber-200">
          <AlertTriangle className="size-3.5 shrink-0" />
          <span>{zh ? '源媒体版本已变更或访问已失效，请刷新文件预览后重试。' : 'Media version changed or access expired — please refresh preview.'}</span>
        </div>
      )}
      <div className="flex min-h-0 flex-1 flex-col items-center justify-center p-5">
        {kind === 'video' ? (
          <div className="flex max-h-full max-w-full flex-col items-center gap-2">
            <video
              key={scopeKey}
              ref={(el) => {
                mediaRef.current = el;
              }}
              src={src}
              poster={posterUrl || undefined}
              controls={!enforcedWatermark}
              controlsList={enforcedWatermark ? 'nodownload nofullscreen' : undefined}
              disablePictureInPicture={enforcedWatermark || undefined}
              preload="metadata"
              playsInline
              muted={muted}
              onClick={enforcedWatermark ? togglePlayPause : undefined}
              onPlay={() => setPlaying(true)}
              onPause={() => setPlaying(false)}
              onEnded={() => setPlaying(false)}
              onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
              onError={() => void probeMediaFailure()}
              onLoadedMetadata={(e) => {
                e.currentTarget.playbackRate = rate;
                setDurationSec(Number.isFinite(e.currentTarget.duration) ? e.currentTarget.duration : 0);
              }}
              className={cn('max-h-[calc(100%-3rem)] max-w-full bg-black', enforcedWatermark && 'cursor-pointer')}
            />
            {enforcedWatermark && (
              <div
                data-testid="controlled-video-bar"
                className="flex w-full max-w-2xl items-center gap-2 rounded-lg border bg-card/95 px-2.5 py-1.5 text-[11px] shadow-xs"
              >
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-6 shrink-0"
                  onClick={togglePlayPause}
                  title={playing ? (zh ? '暂停' : 'Pause') : zh ? '播放' : 'Play'}
                >
                  {playing ? <Pause className="size-3.5" /> : <Play className="size-3.5" />}
                </Button>
                <input
                  type="range"
                  aria-label={zh ? '播放进度' : 'Seek timeline'}
                  min={0}
                  max={durationSec > 0 ? durationSec : 1}
                  step={0.1}
                  value={Math.min(currentTime, durationSec > 0 ? durationSec : 1)}
                  onChange={(e) => handleSeek(Number(e.target.value))}
                  className="h-1.5 min-w-0 flex-1 cursor-pointer accent-primary"
                />
                <span className="shrink-0 font-mono text-[10px] text-muted-foreground tabular-nums">
                  {formatDuration(currentTime) || '0:00'} / {formatDuration(durationSec) || '0:00'}
                </span>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-6 shrink-0"
                  onClick={toggleMute}
                  title={zh ? '静音/取消静音' : 'Mute / Unmute'}
                >
                  {muted ? <VolumeX className="size-3.5" /> : <Volume2 className="size-3.5" />}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-6 shrink-0"
                  onClick={handleOuterFullscreen}
                  title={zh ? '受控全屏（保留水印）' : 'Contained Fullscreen (Watermark Preserved)'}
                >
                  <Maximize2 className="size-3.5" />
                </Button>
              </div>
            )}
          </div>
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
              onError={() => void probeMediaFailure()}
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

// ── 3b. Cinema Native Slide Player (Poppler High-DPI + OOXML Scene Engine) ──

const NATIVE_SLIDE_KEYFRAMES_CSS = `
@keyframes vrn-slide-fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes vrn-slide-push-left { from { transform: translateX(100%); opacity: 0.6; } to { transform: translateX(0); opacity: 1; } }
@keyframes vrn-slide-push-right { from { transform: translateX(-100%); opacity: 0.6; } to { transform: translateX(0); opacity: 1; } }
@keyframes vrn-slide-push-up { from { transform: translateY(100%); opacity: 0.6; } to { transform: translateY(0); opacity: 1; } }
@keyframes vrn-slide-push-down { from { transform: translateY(-100%); opacity: 0.6; } to { transform: translateY(0); opacity: 1; } }
@keyframes vrn-slide-wipe-left { from { clip-path: inset(0 0 0 100%); } to { clip-path: inset(0 0 0 0); } }
@keyframes vrn-slide-wipe-right { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0 0 0 0); } }
@keyframes vrn-slide-wipe-up { from { clip-path: inset(100% 0 0 0); } to { clip-path: inset(0 0 0 0); } }
@keyframes vrn-slide-wipe-down { from { clip-path: inset(0 0 100% 0); } to { clip-path: inset(0 0 0 0); } }
@keyframes vrn-slide-split-h { from { clip-path: inset(50% 0 50% 0); } to { clip-path: inset(0 0 0 0); } }
@keyframes vrn-slide-split-v { from { clip-path: inset(0 50% 0 50%); } to { clip-path: inset(0 0 0 0); } }
@keyframes vrn-slide-cover-left { from { transform: translateX(35%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
@keyframes vrn-slide-zoom { from { transform: scale(0.86); opacity: 0; } to { transform: scale(1); opacity: 1; } }
@keyframes vrn-slide-morph { from { transform: scale(0.95); opacity: 0.25; filter: blur(2px); } to { transform: scale(1); opacity: 1; filter: blur(0); } }
@keyframes vrn-anim-reveal-ring {
  0% { box-shadow: 0 0 0 0 rgba(56, 189, 248, 0.85); border-color: rgba(56, 189, 248, 0.95); opacity: 1; }
  70% { box-shadow: 0 0 0 10px rgba(56, 189, 248, 0); border-color: rgba(56, 189, 248, 0.55); opacity: 0.85; }
  100% { box-shadow: 0 0 0 0 rgba(56, 189, 248, 0); border-color: rgba(56, 189, 248, 0); opacity: 0; }
}
@keyframes vrn-anim-emphasis-pulse {
  0%, 100% { transform: scale(1); box-shadow: 0 0 0 2px rgba(251, 191, 36, 0.85), 0 0 18px rgba(251, 191, 36, 0.45); }
  50% { transform: scale(1.025); box-shadow: 0 0 0 4px rgba(251, 191, 36, 0.95), 0 0 28px rgba(251, 191, 36, 0.65); }
}
`;

function resolveTransitionAnimationCss(
  transition: PresentationTransition | undefined,
  navDir: 'next' | 'prev',
): string | undefined {
  if (!transition || transition.kind === 'none') return undefined;
  const dur = Math.max(100, Math.min(3000, transition.duration_ms || 500));
  const dir = transition.direction || (navDir === 'prev' ? 'right' : 'left');
  switch (transition.kind) {
    case 'cut':
      return `vrn-slide-fade ${Math.min(120, dur)}ms linear both`;
    case 'fade':
      return `vrn-slide-fade ${dur}ms ease-out both`;
    case 'push': {
      const kf =
        dir === 'right'
          ? 'vrn-slide-push-right'
          : dir === 'up'
            ? 'vrn-slide-push-up'
            : dir === 'down'
              ? 'vrn-slide-push-down'
              : 'vrn-slide-push-left';
      return `${kf} ${dur}ms cubic-bezier(0.22, 1, 0.36, 1) both`;
    }
    case 'wipe': {
      const kf =
        dir === 'right'
          ? 'vrn-slide-wipe-right'
          : dir === 'up'
            ? 'vrn-slide-wipe-up'
            : dir === 'down'
              ? 'vrn-slide-wipe-down'
              : 'vrn-slide-wipe-left';
      return `${kf} ${dur}ms ease-out both`;
    }
    case 'split':
      return `${dir === 'vertical' ? 'vrn-slide-split-v' : 'vrn-slide-split-h'} ${dur}ms ease-out both`;
    case 'cover':
      return `vrn-slide-cover-left ${dur}ms cubic-bezier(0.22, 1, 0.36, 1) both`;
    case 'zoom':
      return `vrn-slide-zoom ${dur}ms cubic-bezier(0.16, 1, 0.3, 1) both`;
    case 'morph':
      return `vrn-slide-morph ${dur}ms cubic-bezier(0.25, 0.8, 0.25, 1) both`;
    default:
      return undefined;
  }
}

export function NativeSlidePlayer({
  descriptor,
  scene,
  currentPage,
  totalPages,
  pageContent,
  pageTextLayer,
  nextSlideThumbUrl,
  zh,
  onSelectPage,
  onExit,
  onSwitchToOfficePresent,
}: {
  descriptor: PreviewDescriptor;
  scene: PresentationScenePayload | null;
  currentPage: number;
  totalPages: number;
  pageContent: {
    kind: 'image' | 'text';
    url?: string;
    text?: string;
    title?: string;
    notes?: string;
  } | null;
  pageTextLayer: { title?: string; text?: string; notes?: string } | null;
  nextSlideThumbUrl?: string | null;
  zh: boolean;
  onSelectPage: (page: number) => void;
  onExit: () => void;
  onSwitchToOfficePresent?: () => void;
}) {
  const playerRootRef = useRef<HTMLDivElement | null>(null);
  const canvasBoxRef = useRef<HTMLDivElement | null>(null);
  const [navDir, setNavDir] = useState<'next' | 'prev'>('next');
  const [currentStep, setCurrentStep] = useState(0);
  const [laserEnabled, setLaserEnabled] = useState(false);
  const [laserPos, setLaserPos] = useState<{ x: number; y: number } | null>(null);
  const [showPresenterDrawer, setShowPresenterDrawer] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);

  const effectiveTotalPages = Math.max(1, totalPages || scene?.slide_count || 1);
  const activeSlideScene: PresentationSlideScene | null = useMemo(() => {
    if (!scene) return null;
    return scene.slides.find((s) => s.page === currentPage) ?? null;
  }, [scene, currentPage]);

  const totalSteps = activeSlideScene?.steps.length ?? 0;
  const aspectRatio = scene?.aspect_ratio && scene.aspect_ratio > 0 ? scene.aspect_ratio : 16 / 9;

  // On public shares (`public_projection === true`), speaker notes are stripped and drawer is omitted when no notes exist
  const isPublicShare = Boolean(scene?.public_projection || descriptor.source.kind === 'share_snapshot');
  const activeNotes = isPublicShare
    ? ''
    : (activeSlideScene?.notes || pageTextLayer?.notes || pageContent?.notes || '').trim();
  const hasAnyDeckNotes = useMemo(() => {
    if (isPublicShare) return false;
    if (activeNotes) return true;
    return Boolean(scene?.slides.some((s) => Boolean(s.notes && s.notes.trim())));
  }, [isPublicShare, activeNotes, scene]);

  // Timer
  useEffect(() => {
    const id = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, []);

  // Track browser fullscreen state on outer player container
  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  const toggleFullscreen = useCallback(() => {
    const el = playerRootRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    } else {
      void el.requestFullscreen?.().catch(() => undefined);
    }
  }, []);

  const handleExit = useCallback(() => {
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    }
    onExit();
  }, [onExit]);

  const stepForward = useCallback(() => {
    if (currentStep < totalSteps) {
      setCurrentStep((s) => s + 1);
      return;
    }
    if (currentPage < effectiveTotalPages) {
      setNavDir('next');
      setCurrentStep(0);
      onSelectPage(currentPage + 1);
    }
  }, [currentStep, totalSteps, currentPage, effectiveTotalPages, onSelectPage]);

  const stepBackward = useCallback(() => {
    if (currentStep > 0) {
      setCurrentStep((s) => s - 1);
      return;
    }
    if (currentPage > 1) {
      const prevPage = currentPage - 1;
      const prevSteps = scene?.slides.find((s) => s.page === prevPage)?.steps.length ?? 0;
      setNavDir('prev');
      setCurrentStep(prevSteps);
      onSelectPage(prevPage);
    }
  }, [currentStep, currentPage, scene, onSelectPage]);

  const jumpToPage = useCallback(
    (targetPage: number) => {
      const clamped = Math.max(1, Math.min(effectiveTotalPages, targetPage));
      setNavDir(clamped < currentPage ? 'prev' : 'next');
      setCurrentStep(0);
      onSelectPage(clamped);
    },
    [effectiveTotalPages, currentPage, onSelectPage],
  );

  // Cinema keyboard shortcuts: Space/→/↓ step forward, ←/↑ step backward, L laser, N notes, F fullscreen, Esc exit
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === ' ' || e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown' || e.key === 'Enter') {
        e.preventDefault();
        stepForward();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp' || e.key === 'Backspace') {
        e.preventDefault();
        stepBackward();
      } else if (e.key === 'l' || e.key === 'L') {
        e.preventDefault();
        setLaserEnabled((v) => !v);
      } else if (e.key === 'n' || e.key === 'N') {
        if (hasAnyDeckNotes) {
          e.preventDefault();
          setShowPresenterDrawer((v) => !v);
        }
      } else if (e.key === 'f' || e.key === 'F') {
        e.preventDefault();
        toggleFullscreen();
      } else if (e.key === 'Escape') {
        e.preventDefault();
        handleExit();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [stepForward, stepBackward, hasAnyDeckNotes, toggleFullscreen, handleExit]);

  const transitionAnim = resolveTransitionAnimationCss(activeSlideScene?.transition, navDir);
  const activeUnsupported = scene?.unsupported_features ?? [];

  return (
    <div
      ref={playerRootRef}
      data-testid="native-slide-player"
      className="fixed inset-0 z-50 flex flex-col bg-zinc-950 text-zinc-100 select-none"
    >
      <style>{NATIVE_SLIDE_KEYFRAMES_CSS}</style>
      <DynamicWatermarkOverlay watermark={descriptor.watermark} className="text-white" />

      {/* Top Cinema Control Bar */}
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-950/90 px-4 py-2 text-xs backdrop-blur-md">
        <div className="flex min-w-0 items-center gap-2.5">
          <Presentation className="size-4 shrink-0 text-sky-400" />
          <span className="truncate font-medium text-zinc-100">{descriptor.filename}</span>
          <span className="rounded-md bg-zinc-800 px-2 py-0.5 font-mono text-[11px] text-zinc-300">
            {currentPage} / {effectiveTotalPages}
          </span>
          {totalSteps > 0 && (
            <span
              data-testid="native-slide-step-indicator"
              className="rounded-md border border-sky-500/40 bg-sky-500/15 px-2 py-0.5 font-mono text-[11px] font-medium text-sky-300"
            >
              {zh ? `步进 ${currentStep} / ${totalSteps}` : `Step ${currentStep} / ${totalSteps}`}
            </span>
          )}
          {activeSlideScene?.transition && activeSlideScene.transition.kind !== 'none' && (
            <span className="hidden rounded bg-zinc-800/80 px-1.5 py-0.5 font-mono text-[10px] uppercase text-zinc-400 sm:inline">
              {activeSlideScene.transition.kind}
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="hidden items-center gap-1 rounded border border-zinc-800 bg-zinc-900 px-2 py-0.5 font-mono text-[11px] text-zinc-300 sm:inline-flex">
            <Clock className="size-3 text-sky-400" />
            {formatDuration(elapsedSec) || '0:00'}
          </span>

          <Button
            type="button"
            variant={laserEnabled ? 'default' : 'outline'}
            size="xs"
            className={cn(
              'h-7 gap-1 border-zinc-700 text-[11px]',
              laserEnabled ? 'bg-rose-600 text-white hover:bg-rose-500' : 'bg-zinc-900 text-zinc-200 hover:bg-zinc-800',
            )}
            onClick={() => setLaserEnabled((v) => !v)}
            title={zh ? '激光笔 (L)' : 'Laser Pointer (L)'}
          >
            <Pointer className="size-3" />
            {zh ? '激光笔' : 'Laser'} (L)
          </Button>

          {hasAnyDeckNotes && (
            <Button
              type="button"
              variant={showPresenterDrawer ? 'default' : 'outline'}
              size="xs"
              className={cn(
                'h-7 gap-1 border-zinc-700 text-[11px]',
                showPresenterDrawer ? 'bg-sky-600 text-white hover:bg-sky-500' : 'bg-zinc-900 text-zinc-200 hover:bg-zinc-800',
              )}
              onClick={() => setShowPresenterDrawer((v) => !v)}
              title={zh ? '演讲者视图 (N)' : 'Presenter Notes (N)'}
            >
              <StickyNote className="size-3" />
              {zh ? '备注' : 'Notes'} (N)
            </Button>
          )}

          {onSwitchToOfficePresent && (
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-7 gap-1 border-amber-500/40 bg-amber-500/10 text-[11px] text-amber-300 hover:bg-amber-500/20"
              onClick={() => {
                if (document.fullscreenElement) {
                  void document.exitFullscreen().catch(() => undefined);
                }
                onSwitchToOfficePresent();
              }}
            >
              <Sparkles className="size-3" />
              {activeUnsupported.length > 0
                ? zh
                  ? '含高级特效 · 切换专业放映'
                  : 'Advanced FX · Pro Slideshow'
                : zh
                  ? '专业引擎放映'
                  : 'Pro Slideshow'}
            </Button>
          )}

          <Button
            type="button"
            variant="outline"
            size="xs"
            className="h-7 gap-1 border-zinc-700 bg-zinc-900 text-[11px] text-zinc-200 hover:bg-zinc-800"
            onClick={toggleFullscreen}
            title={zh ? '全屏 (F)' : 'Fullscreen (F)'}
          >
            {isFullscreen ? <Minimize2 className="size-3" /> : <Maximize2 className="size-3" />}
            {isFullscreen ? (zh ? '退出全屏' : 'Exit FS') : zh ? '全屏' : 'Full'} (F)
          </Button>

          <Button
            type="button"
            variant="outline"
            size="xs"
            className="h-7 gap-1 border-zinc-700 bg-zinc-900 text-[11px] text-zinc-200 hover:bg-zinc-800"
            onClick={handleExit}
          >
            <X className="size-3" />
            {zh ? '退出' : 'Exit'} (Esc)
          </Button>
        </div>
      </div>

      {/* Main Cinema Stage + Optional Presenter Drawer */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        <div
          className={cn(
            'relative flex min-h-0 flex-1 items-center justify-center overflow-hidden bg-zinc-950 p-4 sm:p-8',
            laserEnabled && 'cursor-none',
          )}
          onClick={stepForward}
        >
          {/* Left / Right stage click navigation arrows */}
          <button
            type="button"
            aria-label={zh ? '上一步/上一页' : 'Previous'}
            disabled={currentPage <= 1 && currentStep <= 0}
            onClick={(e) => {
              e.stopPropagation();
              stepBackward();
            }}
            className="absolute top-1/2 left-4 z-20 flex size-10 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full border border-white/10 bg-black/50 text-white/80 backdrop-blur-xs transition-all hover:bg-black/80 hover:text-white disabled:opacity-20"
          >
            <ChevronLeft className="size-5" />
          </button>
          <button
            type="button"
            aria-label={zh ? '下一步/下一页' : 'Next'}
            disabled={currentPage >= effectiveTotalPages && currentStep >= totalSteps}
            onClick={(e) => {
              e.stopPropagation();
              stepForward();
            }}
            className="absolute top-1/2 right-4 z-20 flex size-10 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full border border-white/10 bg-black/50 text-white/80 backdrop-blur-xs transition-all hover:bg-black/80 hover:text-white disabled:opacity-20"
          >
            <ChevronRight className="size-5" />
          </button>

          {/* Animated Slide Frame */}
          <div
            key={`slide-${currentPage}`}
            ref={canvasBoxRef}
            style={{
              aspectRatio: String(aspectRatio),
              maxHeight: '100%',
              maxWidth: '100%',
              animation: transitionAnim,
            }}
            onPointerMove={(e) => {
              if (!laserEnabled || !canvasBoxRef.current) return;
              const rect = canvasBoxRef.current.getBoundingClientRect();
              setLaserPos({
                x: ((e.clientX - rect.left) / Math.max(1, rect.width)) * 100,
                y: ((e.clientY - rect.top) / Math.max(1, rect.height)) * 100,
              });
            }}
            onPointerLeave={() => {
              if (laserEnabled) setLaserPos(null);
            }}
            className="relative h-full max-h-[calc(100vh-8rem)] w-auto max-w-full overflow-hidden rounded-xl bg-zinc-900 shadow-[0_24px_80px_rgba(0,0,0,0.85)] ring-1 ring-white/10"
          >
            {pageContent?.kind === 'image' && pageContent.url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={pageContent.url}
                alt={`${descriptor.filename} slide ${currentPage}`}
                draggable={false}
                className="h-full w-full object-contain"
              />
            ) : (
              <div className="flex h-full w-full flex-col justify-between bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 p-10 text-white">
                <div className="space-y-3">
                  <div className="font-mono text-xs uppercase tracking-widest text-sky-400">
                    SLIDE {String(currentPage).padStart(2, '0')}
                  </div>
                  <h2 className="text-3xl font-bold tracking-tight">
                    {activeSlideScene?.title || pageContent?.title || `Slide ${currentPage}`}
                  </h2>
                </div>
                {pageContent?.text && (
                  <pre className="my-4 flex-1 overflow-auto whitespace-pre-wrap break-words font-sans text-base leading-relaxed text-slate-200">
                    {pageContent.text}
                  </pre>
                )}
                <div className="flex items-center justify-between border-t border-white/10 pt-3 font-mono text-xs text-slate-400">
                  <span>{descriptor.filename}</span>
                  <span>
                    {currentPage} / {effectiveTotalPages}
                  </span>
                </div>
              </div>
            )}

            {/* Click-Stepped OOXML Animation Overlays at exact box_pct coordinates */}
            {activeSlideScene && activeSlideScene.steps.length > 0 && (
              <div className="pointer-events-none absolute inset-0 z-10 overflow-hidden">
                {activeSlideScene.steps.map((step) =>
                  step.effects.map((eff, eIdx) => {
                    if (!eff.box_pct) return null;
                    const { x, y, w, h } = eff.box_pct;
                    const baseStyle: React.CSSProperties = {
                      left: `${x}%`,
                      top: `${y}%`,
                      width: `${w}%`,
                      height: `${h}%`,
                      transitionDuration: `${Math.max(160, Math.min(1200, eff.duration_ms || 400))}ms`,
                      transitionDelay: `${Math.min(500, eff.delay_ms || 0)}ms`,
                    };

                    if (eff.preset_class === 'entrance') {
                      const revealed = step.step_index <= currentStep;
                      const justRevealed = step.step_index === currentStep;
                      return (
                        <div
                          key={`s${step.step_index}-e${eIdx}-${eff.spid}`}
                          data-anim-step={step.step_index}
                          data-anim-state={revealed ? 'revealed' : 'pending'}
                          style={baseStyle}
                          className={cn(
                            'absolute rounded-md transition-all',
                            !revealed
                              ? 'bg-zinc-950/90 backdrop-blur-md ring-1 ring-white/10'
                              : justRevealed
                                ? 'border-2 border-sky-400 bg-transparent'
                                : 'opacity-0',
                          )}
                        >
                          {justRevealed && (
                            <div
                              style={{ animation: 'vrn-anim-reveal-ring 750ms ease-out forwards' }}
                              className="h-full w-full rounded-md border-2 border-sky-400"
                            />
                          )}
                        </div>
                      );
                    }

                    if (eff.preset_class === 'emphasis' && step.step_index === currentStep) {
                      return (
                        <div
                          key={`s${step.step_index}-e${eIdx}-${eff.spid}`}
                          data-anim-step={step.step_index}
                          data-anim-state="emphasis"
                          style={{
                            ...baseStyle,
                            animation: 'vrn-anim-emphasis-pulse 900ms ease-in-out 2',
                          }}
                          className="absolute rounded-md border-2 border-amber-400 bg-amber-400/10"
                        />
                      );
                    }

                    if (eff.preset_class === 'exit' && step.step_index <= currentStep) {
                      return (
                        <div
                          key={`s${step.step_index}-e${eIdx}-${eff.spid}`}
                          data-anim-step={step.step_index}
                          data-anim-state="exited"
                          style={baseStyle}
                          className="absolute rounded-md bg-zinc-950/85 backdrop-blur-xs transition-opacity"
                        />
                      );
                    }

                    if (eff.preset_class === 'path' && step.step_index === currentStep) {
                      return (
                        <div
                          key={`s${step.step_index}-e${eIdx}-${eff.spid}`}
                          data-anim-step={step.step_index}
                          data-anim-state="path"
                          style={baseStyle}
                          className="absolute rounded-md border-2 border-dashed border-violet-400 bg-violet-500/10"
                        />
                      );
                    }

                    return null;
                  }),
                )}
              </div>
            )}

            {/* Internal Verified Slide-Jump Hotspots */}
            {activeSlideScene && activeSlideScene.hotspots.length > 0 && (
              <div className="pointer-events-none absolute inset-0 z-20">
                {activeSlideScene.hotspots.map((hs, hIdx) => (
                  <button
                    key={`hs-${hIdx}-${hs.target_page}`}
                    type="button"
                    data-testid="slide-jump-hotspot"
                    style={{
                      left: `${hs.box_pct.x}%`,
                      top: `${hs.box_pct.y}%`,
                      width: `${hs.box_pct.w}%`,
                      height: `${hs.box_pct.h}%`,
                    }}
                    onClick={(e) => {
                      e.stopPropagation();
                      jumpToPage(hs.target_page);
                    }}
                    title={
                      zh
                        ? `跳转至第 ${hs.target_page} 页${hs.label ? ` · ${hs.label}` : ''}`
                        : `Jump to Slide ${hs.target_page}${hs.label ? ` · ${hs.label}` : ''}`
                    }
                    className="pointer-events-auto absolute cursor-pointer rounded-md border border-sky-400/35 bg-sky-400/5 transition-all hover:border-sky-300 hover:bg-sky-400/20 hover:shadow-[0_0_16px_rgba(56,189,248,0.45)] focus:outline-none focus:ring-2 focus:ring-sky-400"
                  >
                    <span className="sr-only">
                      {zh ? `跳转至第 ${hs.target_page} 页` : `Go to slide ${hs.target_page}`}
                    </span>
                  </button>
                ))}
              </div>
            )}

            {/* Glowing Laser Pointer Overlay */}
            {laserEnabled && laserPos && (
              <div
                data-testid="native-slide-laser"
                style={{
                  left: `${laserPos.x}%`,
                  top: `${laserPos.y}%`,
                }}
                className="pointer-events-none absolute z-30 size-4 -translate-x-1/2 -translate-y-1/2 rounded-full bg-rose-500 shadow-[0_0_14px_4px_rgba(244,63,94,0.95),0_0_28px_8px_rgba(244,63,94,0.55)] ring-2 ring-white/80"
              />
            )}
          </div>
        </div>

        {/* Presenter Notes + Next-Slide Preview + Timer Drawer (workspace only when notes exist) */}
        {hasAnyDeckNotes && showPresenterDrawer && (
          <aside
            data-testid="native-slide-presenter-drawer"
            className="flex w-80 shrink-0 flex-col border-l border-zinc-800 bg-zinc-900/95 p-4 text-xs"
          >
            <div className="mb-3 flex items-center justify-between border-b border-zinc-800 pb-2">
              <span className="font-semibold uppercase tracking-wider text-zinc-300">
                {zh ? '演讲者视图' : 'Presenter View'}
              </span>
              <span className="inline-flex items-center gap-1 font-mono text-sky-300">
                <Clock className="size-3" />
                {formatDuration(elapsedSec) || '0:00'}
              </span>
            </div>

            {currentPage < effectiveTotalPages && (
              <div className="mb-4 space-y-1.5">
                <div className="text-[10px] font-semibold uppercase tracking-wider text-zinc-400">
                  {zh ? `下一页预览（第 ${currentPage + 1} 页）` : `Next Slide (#${currentPage + 1})`}
                </div>
                <div
                  style={{ aspectRatio: String(aspectRatio) }}
                  className="overflow-hidden rounded-lg border border-zinc-700 bg-zinc-950"
                >
                  {nextSlideThumbUrl ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={nextSlideThumbUrl}
                      alt={`Next slide ${currentPage + 1}`}
                      className="h-full w-full object-contain"
                    />
                  ) : (
                    <div className="flex h-full w-full items-center justify-center px-3 text-center text-[11px] text-zinc-400">
                      {scene?.slides.find((s) => s.page === currentPage + 1)?.title ||
                        (zh ? `第 ${currentPage + 1} 页` : `Slide ${currentPage + 1}`)}
                    </div>
                  )}
                </div>
              </div>
            )}

            <div className="flex min-h-0 flex-1 flex-col space-y-1.5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-zinc-400">
                {zh ? `第 ${currentPage} 页演讲者备注` : `Slide ${currentPage} Notes`}
              </div>
              <div className="min-h-0 flex-1 overflow-y-auto rounded-lg border border-zinc-800 bg-zinc-950/70 p-3 whitespace-pre-wrap text-[12px] leading-relaxed text-zinc-200">
                {activeNotes || (zh ? '（本页无演讲者备注）' : '(No speaker notes for this slide)')}
              </div>
            </div>
          </aside>
        )}
      </div>

      {/* Bottom Hint Bar */}
      <div className="flex shrink-0 items-center justify-between border-t border-zinc-800/80 bg-zinc-950/90 px-4 py-1.5 text-[10.5px] text-zinc-400">
        <span>
          {zh
            ? '空格 / → / 点击：下一步或翻页 · ←：上一步 · L：激光笔 · F：全屏 · Esc：退出'
            : 'Space / → / Click: Next step or slide · ←: Back · L: Laser · F: Fullscreen · Esc: Exit'}
          {hasAnyDeckNotes ? (zh ? ' · N：演讲者备注' : ' · N: Notes') : ''}
        </span>
        <div className="flex items-center gap-1.5">
          <div className="h-1.5 w-28 overflow-hidden rounded-full bg-zinc-800">
            <div
              className="h-full bg-sky-400 transition-all duration-200"
              style={{ width: `${Math.round((currentPage / effectiveTotalPages) * 100)}%` }}
            />
          </div>
          <span className="font-mono text-[10px] text-zinc-300">
            {currentPage}/{effectiveTotalPages}
          </span>
        </div>
      </div>
    </div>
  );
}

// ── 4. Pro Document & Presentation Reader (PDF / DOCX / PPTX / ODT / ODP) ────

export function ProDocumentReader({
  descriptor,
  scopeKey,
  zh,
  csrfToken,
  onDescriptorUpdated,
  editorOpen = false,
  onEditorOpenChange,
  onEditorDirtyCountChange,
  onSwitchToOfficePresent,
}: {
  descriptor: PreviewDescriptor;
  scopeKey: string;
  zh: boolean;
  csrfToken?: string;
  onDescriptorUpdated?: (next: PreviewDescriptor) => void;
  editorOpen?: boolean;
  onEditorOpenChange?: (open: boolean) => void;
  onEditorDirtyCountChange?: (count: number) => void;
  onSwitchToOfficePresent?: () => void;
}) {
  const fmt = descriptor.representation.format;
  const totalPages = descriptor.representation.page_count ?? 0;
  const isPdf = fmt === 'pdf';
  const isSlideDeck = fmt === 'pptx' || fmt === 'odp';
  const isContinuousPdf = isPdf && totalPages > 0 && Boolean(descriptor.pages_url_template);

  const [currentPage, setCurrentPage] = useState(1);
  const [pageInput, setPageInput] = useState('1');
  const [pageContent, setPageContent] = useState<{
    kind: 'image' | 'text';
    url?: string;
    text?: string;
    title?: string;
    notes?: string;
    naturalWidth?: number;
    naturalHeight?: number;
  } | null>(null);
  const [pageTextLayer, setPageTextLayer] = useState<{ title?: string; text?: string; notes?: string } | null>(null);
  const [pageLoading, setPageLoading] = useState(false);
  // Persists across same-document slide switches so the 16:9 filmstrip NEVER flickers between PNG & card fallback!
  const [hasRasterPages, setHasRasterPages] = useState(false);
  const [cacheTick, setCacheTick] = useState(0);
  const [pdfPageAspect, setPdfPageAspect] = useState<number>(8.5 / 11);
  const [pdfFailedPages, setPdfFailedPages] = useState<Record<number, boolean>>({});
  const [pdfSidebarTab, setPdfSidebarTab] = useState<'thumbs' | 'outline'>('thumbs');

  // Per-scopeKey dual-track LRU page cache bounded by count + compressed bytes + decoded pixel budget
  const MAX_FULL_PAGES = 16;
  const MAX_COMPRESSED_BYTES = 24 * 1024 * 1024;
  const MAX_DECODED_PIXELS = 48_000_000;
  const pageCacheRef = useRef<
    Map<
      number,
      {
        content: {
          kind: 'image' | 'text';
          url?: string;
          text?: string;
          title?: string;
          notes?: string;
          naturalWidth?: number;
          naturalHeight?: number;
        };
        textLayer: { title?: string; text?: string; notes?: string } | null;
        compressedBytes: number;
        decodedPixels: number;
      }
    >
  >(new Map());
  const inflightPagesRef = useRef<Set<number>>(new Set());
  const currentPageRef = useRef(currentPage);
  currentPageRef.current = currentPage;

  const evictPageCacheIfNeeded = useCallback(
    (protectPage?: number) => {
      const cache = pageCacheRef.current;
      let totalBytes = 0;
      let totalPixels = 0;
      for (const e of cache.values()) {
        totalBytes += e.compressedBytes;
        totalPixels += e.decodedPixels;
      }
      const visCenter = currentPageRef.current;
      // Pass 1: Evict oldest non-protected pages (preserve protectPage and visible viewport ±2)
      for (const key of Array.from(cache.keys())) {
        if (cache.size <= MAX_FULL_PAGES && totalBytes <= MAX_COMPRESSED_BYTES && totalPixels <= MAX_DECODED_PIXELS) {
          return;
        }
        if (key === protectPage || Math.abs(key - visCenter) <= 2) continue;
        const entry = cache.get(key);
        if (!entry) continue;
        cache.delete(key);
        totalBytes -= entry.compressedBytes;
        totalPixels -= entry.decodedPixels;
        if (entry.content.kind === 'image' && entry.content.url) {
          URL.revokeObjectURL(entry.content.url);
        }
      }
      // Pass 2: If byte/pixel budget is STILL exceeded by ultra-high-res protected neighbors, evict furthest non-active pages
      if (totalBytes > MAX_COMPRESSED_BYTES || totalPixels > MAX_DECODED_PIXELS) {
        const candidates = Array.from(cache.keys())
          .filter((k) => k !== protectPage && k !== visCenter)
          .sort((a, b) => Math.abs(b - visCenter) - Math.abs(a - visCenter));
        for (const key of candidates) {
          if (totalBytes <= MAX_COMPRESSED_BYTES && totalPixels <= MAX_DECODED_PIXELS) {
            break;
          }
          const entry = cache.get(key);
          if (!entry) continue;
          cache.delete(key);
          totalBytes -= entry.compressedBytes;
          totalPixels -= entry.decodedPixels;
          if (entry.content.kind === 'image' && entry.content.url) {
            URL.revokeObjectURL(entry.content.url);
          }
        }
      }
    },
    [],
  );
  const activeScopeKeyRef = useRef(scopeKey);
  const pageReqSeqRef = useRef(0);
  const scrollSurfaceRef = useRef<HTMLDivElement | null>(null);
  const pdfPageElsRef = useRef<Map<number, HTMLDivElement>>(new Map());
  const pageInputFocusedRef = useRef(false);
  const programmaticScrollUntilRef = useRef(0);

  const clearPageCache = useCallback(() => {
    for (const entry of pageCacheRef.current.values()) {
      if (entry.content.kind === 'image' && entry.content.url) {
        URL.revokeObjectURL(entry.content.url);
      }
    }
    pageCacheRef.current.clear();
    inflightPagesRef.current.clear();
  }, []);

  useEffect(() => {
    return () => {
      clearPageCache();
    };
  }, [clearPageCache]);

  const [zoomMode, setZoomMode] = useState<'fit' | 'width' | 'pct'>(fmt === 'pdf' ? 'width' : 'fit');
  const [zoomPct, setZoomPct] = useState(100);
  const [rotation, setRotation] = useState(0);
  const [showOutline, setShowOutline] = useState(
    fmt === 'pdf' ? Boolean(descriptor.outline && descriptor.outline.length > 0) : true,
  );
  const [showTextSearch, setShowTextSearch] = useState(false);
  const [textQuery, setTextQuery] = useState('');
  const [copiedText, setCopiedText] = useState(false);

  // Fullscreen Presentation & Presenter Notes / Timer for PPTX / ODP
  const [presenting, setPresenting] = useState(false);
  const [showNotes, setShowNotes] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [presentationScene, setPresentationScene] = useState<PresentationScenePayload | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const sceneReqSeqRef = useRef(0);

  // Unified Native OOXML Document & Presentation Editor (DOCX / PPTX)
  const officePatch = descriptor.office_patch ?? null;
  const officeEditorOpen = Boolean(
    editorOpen &&
      officePatch &&
      ((fmt === 'pptx' && officePatch.operations.includes('pptx_set_text')) ||
        (fmt === 'docx' && officePatch.operations.includes('docx_set_paragraph'))),
  );
  const [docEditLayout, setDocEditLayout] = useState<'focus' | 'split'>(fmt === 'docx' ? 'focus' : 'split');
  const [confirmExitDiscard, setConfirmExitDiscard] = useState(false);
  const [officeEditSaveMode, setOfficeEditSaveMode] = useState<SaveMode>(() =>
    resolveOfficePatchSaveMode(officePatch?.save_modes ?? []),
  );
  const [editModel, setEditModel] = useState<OfficeEditModelResponse | null>(null);
  const [editModelLoading, setEditModelLoading] = useState(false);
  const [editModelError, setEditModelError] = useState<string | null>(null);
  const [draftTexts, setDraftTexts] = useState<Record<string, string>>({});
  const [draftNotes, setDraftNotes] = useState<Record<string, string>>({});
  const [draftSlideOrder, setDraftSlideOrder] = useState<string[] | null>(null);
  const [savingPatch, setSavingPatch] = useState(false);
  const [patchSaveError, setPatchSaveError] = useState<string | null>(null);
  const pendingPatchIdemRef = useRef<{ sig: string; key: string; targetFilename?: string } | null>(null);
  const officeEditSeqRef = useRef(0);
  const activeDescIdRef = useRef(descriptor.descriptor_id);
  activeDescIdRef.current = descriptor.descriptor_id;

  useEffect(() => {
    activeScopeKeyRef.current = scopeKey;
    officeEditSeqRef.current += 1;
    pageReqSeqRef.current += 1;
    // P1-07: Immediately evict & revoke cached pages whenever switching documents/versions!
    clearPageCache();
    pdfPageElsRef.current.clear();
    setPageContent(null);
    setPageTextLayer(null);
    setHasRasterPages(false);
    setCacheTick((t) => t + 1);
    setPdfPageAspect(8.5 / 11);
    setPdfFailedPages({});
    setPdfSidebarTab(descriptor.outline && descriptor.outline.length > 0 ? 'outline' : 'thumbs');
    setCurrentPage(1);
    setPageInput('1');
    setZoomMode(fmt === 'pdf' ? 'width' : 'fit');
    setZoomPct(100);
    setRotation(0);
    setShowOutline(fmt === 'pdf' ? Boolean(descriptor.outline && descriptor.outline.length > 0) : true);
    setPresenting(false);
    setShowNotes(false);
    setPresentationScene(null);
    sceneReqSeqRef.current += 1;
    setShowTextSearch(false);
    setTextQuery('');
    setConfirmExitDiscard(false);
    setDocEditLayout(fmt === 'docx' ? 'focus' : 'split');
    setOfficeEditSaveMode(resolveOfficePatchSaveMode(officePatch?.save_modes ?? []));
    setEditModel(null);
    setEditModelError(null);
    setDraftTexts({});
    setDraftNotes({});
    setDraftSlideOrder(null);
    setPatchSaveError(null);
    pendingPatchIdemRef.current = null;
    if (scrollSurfaceRef.current) {
      scrollSurfaceRef.current.scrollTop = 0;
    }
  }, [scopeKey, clearPageCache, fmt, descriptor.outline]);

  const loadOfficeEditModel = useCallback(async () => {
    if (!officePatch) return;
    setShowOutline(false);
    setConfirmExitDiscard(false);
    // Preserve in-progress drafts when reopening the editor for the same descriptor
    if (editModel && editModel.descriptor_id === descriptor.descriptor_id) {
      return;
    }
    const mySeq = ++officeEditSeqRef.current;
    const targetDescId = descriptor.descriptor_id;
    setEditModelLoading(true);
    setEditModelError(null);
    setPatchSaveError(null);
    const res = await fetchOfficeEditModel(officePatch.model_url);
    if (officeEditSeqRef.current !== mySeq || activeDescIdRef.current !== targetDescId) {
      return;
    }
    setEditModelLoading(false);
    if (!res.ok) {
      setEditModelError(res.error);
      return;
    }
    setEditModel(res.data);
    setOfficeEditSaveMode(resolveOfficePatchSaveMode(officePatch.save_modes));
    setDraftTexts({});
    setDraftNotes({});
    if (res.data.model.format === 'pptx') {
      setDraftSlideOrder(res.data.model.slides.map((s) => s.slide_id));
    } else {
      setDraftSlideOrder(null);
    }
  }, [officePatch, editModel, descriptor.descriptor_id]);

  useEffect(() => {
    if (officeEditorOpen) {
      void loadOfficeEditModel();
    }
  }, [officeEditorOpen, loadOfficeEditModel]);

  const officeEditDirtyCount = useMemo(() => {
    if (!editModel) return 0;
    let count = 0;
    if (editModel.model.format === 'docx') {
      for (const p of editModel.model.paragraphs) {
        if (p.target_id in draftTexts && draftTexts[p.target_id] !== p.text) count += 1;
      }
    } else if (editModel.model.format === 'pptx') {
      for (const sl of editModel.model.slides) {
        for (const el of sl.elements) {
          if (el.target_id in draftTexts && draftTexts[el.target_id] !== el.text) count += 1;
        }
        if (sl.notes && sl.notes.target_id in draftNotes && draftNotes[sl.notes.target_id] !== sl.notes.text) {
          count += 1;
        }
      }
      const origOrder = editModel.model.slides.map((s) => s.slide_id);
      if (draftSlideOrder && draftSlideOrder.join(',') !== origOrder.join(',')) {
        count += 1;
      }
    }
    return count;
  }, [editModel, draftTexts, draftNotes, draftSlideOrder]);

  useEffect(() => {
    onEditorDirtyCountChange?.(officeEditorOpen ? officeEditDirtyCount : 0);
  }, [officeEditorOpen, officeEditDirtyCount, onEditorDirtyCountChange]);

  const handleRevertAllOfficeEdits = useCallback(() => {
    setDraftTexts({});
    setDraftNotes({});
    if (editModel?.model.format === 'pptx') {
      setDraftSlideOrder(editModel.model.slides.map((s) => s.slide_id));
    }
    setPatchSaveError(null);
    setConfirmExitDiscard(false);
  }, [editModel]);

  const handleRequestExitOfficeEdit = useCallback(() => {
    if (officeEditDirtyCount > 0) {
      setConfirmExitDiscard(true);
      return;
    }
    setConfirmExitDiscard(false);
    onEditorOpenChange?.(false);
  }, [officeEditDirtyCount, onEditorOpenChange]);

  const handleSaveOfficeEdits = useCallback(async () => {
    if (!officePatch || !editModel || savingPatch) return;
    if (editModel.descriptor_id !== descriptor.descriptor_id) return;
    const mySeq = ++officeEditSeqRef.current;
    const targetDescId = descriptor.descriptor_id;
    const operations: Array<Record<string, unknown>> = [];
    if (editModel.model.format === 'docx') {
      for (const p of editModel.model.paragraphs) {
        if (p.editable && p.target_id in draftTexts && draftTexts[p.target_id] !== p.text) {
          operations.push({
            op: 'docx_set_paragraph',
            p_idx: p.p_idx,
            text: draftTexts[p.target_id].replace(/[\r\n]+/g, ' '),
            expected_sha256: p.expected_sha256,
          });
        }
      }
    } else if (editModel.model.format === 'pptx') {
      for (const sl of editModel.model.slides) {
        for (const el of sl.elements) {
          if (el.editable && el.target_id in draftTexts && draftTexts[el.target_id] !== el.text) {
            operations.push({
              op: 'pptx_set_text',
              slide_id: sl.slide_id,
              shape_id: el.shape_id,
              p_idx: el.p_idx,
              text: draftTexts[el.target_id].replace(/[\r\n]+/g, ' '),
              expected_sha256: el.expected_sha256,
            });
          }
        }
        if (sl.notes && sl.notes.editable && sl.notes.target_id in draftNotes && draftNotes[sl.notes.target_id] !== sl.notes.text) {
          operations.push({
            op: 'pptx_set_notes',
            slide_id: sl.slide_id,
            text: draftNotes[sl.notes.target_id],
            expected_sha256: sl.notes.expected_sha256,
          });
        }
      }
      const origOrder = editModel.model.slides.map((s) => s.slide_id);
      if (editModel.model.can_reorder_slides && draftSlideOrder && draftSlideOrder.join(',') !== origOrder.join(',')) {
        operations.push({
          op: 'pptx_reorder_slides',
          slide_ids: draftSlideOrder,
        });
      }
    }

    if (operations.length === 0) return;

    const saveMode: SaveMode = resolveOfficePatchSaveMode(officePatch.save_modes, officeEditSaveMode);
    const baseSig = JSON.stringify({ v: editModel.version_token, saveMode, operations });
    const reuseSamePending = pendingPatchIdemRef.current?.sig === baseSig;
    const targetFilename =
      saveMode === 'save_as_copy'
        ? reuseSamePending && pendingPatchIdemRef.current?.targetFilename
          ? pendingPatchIdemRef.current.targetFilename
          : buildNonCollidingCopyFilename(descriptor.filename)
        : undefined;
    const idemKey =
      reuseSamePending && pendingPatchIdemRef.current
        ? pendingPatchIdemRef.current.key
        : generateIdempotencyKey('opatch');
    pendingPatchIdemRef.current = { sig: baseSig, key: idemKey, targetFilename };

    setSavingPatch(true);
    setPatchSaveError(null);
    const res = await submitOfficeStructuredPatch({
      patchUrl: officePatch.patch_url,
      operations,
      saveMode,
      expectedVersionToken: editModel.version_token,
      ifMatch: editModel.etag,
      idempotencyKey: idemKey,
      targetFilename,
      csrfToken,
    });
    if (officeEditSeqRef.current !== mySeq || activeDescIdRef.current !== targetDescId) {
      return;
    }
    setSavingPatch(false);

    if (!res.ok) {
      const msg = res.conflict
        ? zh
          ? `保存冲突（文件已在其他编辑器修改或被锁定）：${res.error}`
          : `Save conflict (modified or locked elsewhere): ${res.error}`
        : `${zh ? '保存失败' : 'Save failed'}: ${res.error}`;
      setPatchSaveError(msg);
      toast.error(msg);
      return;
    }

    pendingPatchIdemRef.current = null;
    setConfirmExitDiscard(false);
    if (res.receipt.descriptor_id && res.receipt.preview_refresh_status === 'refreshed') {
      const nextDesc = await fetchPreviewDescriptor(res.receipt.descriptor_id);
      if (activeDescIdRef.current !== targetDescId) return;
      if (nextDesc.ok && onDescriptorUpdated) {
        toast.success(zh ? `已保存 ${res.receipt.applied_count} 处修改并完成复检` : `Saved ${res.receipt.applied_count} changes`);
        onEditorOpenChange?.(false);
        onDescriptorUpdated(nextDesc.descriptor);
        return;
      }
    }
    toast.warning(
      zh ? '修改已安全保存，但预览刷新暂不可用，请稍后刷新查看。' : 'Changes saved, but preview refresh is temporarily unavailable.',
    );
    onEditorOpenChange?.(false);
  }, [officePatch, editModel, descriptor.descriptor_id, descriptor.filename, savingPatch, draftTexts, draftNotes, draftSlideOrder, officeEditSaveMode, csrfToken, zh, onDescriptorUpdated, onEditorOpenChange]);

  useEffect(() => {
    if (!officeEditorOpen) return;
    const onSaveKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        if (officeEditDirtyCount > 0 && !savingPatch) {
          void handleSaveOfficeEdits();
        }
      }
    };
    window.addEventListener('keydown', onSaveKey);
    return () => window.removeEventListener('keydown', onSaveKey);
  }, [officeEditorOpen, officeEditDirtyCount, savingPatch, handleSaveOfficeEdits]);

  useEffect(() => {
    if (!pageInputFocusedRef.current) {
      setPageInput(String(currentPage));
    }
  }, [currentPage]);

  // Presenter timer
  useEffect(() => {
    if (!presenting && !showNotes) return;
    const id = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [presenting, showNotes]);

  // Fetch hardened OOXML Presentation Scene when available (no AbortSignal for Next.js 16 dev stability)
  useEffect(() => {
    const sceneUrl = descriptor.presentation_scene_url;
    if (!isSlideDeck || !sceneUrl) {
      setPresentationScene(null);
      return;
    }
    const mySeq = ++sceneReqSeqRef.current;
    const expectedScope = scopeKey;
    void fetchPresentationScene(sceneUrl).then((res) => {
      if (sceneReqSeqRef.current !== mySeq || activeScopeKeyRef.current !== expectedScope) return;
      if (res.ok) {
        setPresentationScene(res.scene);
      }
    });
  }, [isSlideDeck, descriptor.presentation_scene_url, scopeKey]);

  // Keyboard navigation for slide decks (when NativeSlidePlayer is open, it owns all keyboard navigation)
  useEffect(() => {
    if (!isSlideDeck || presenting) return;
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const isEditingInput =
        target &&
        (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable);
      if (isEditingInput) return;
      if (e.key === 'ArrowRight' || e.key === 'PageDown') {
        e.preventDefault();
        setCurrentPage((p) => (totalPages > 0 ? Math.min(totalPages, p + 1) : p));
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault();
        setCurrentPage((p) => Math.max(1, p - 1));
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isSlideDeck, presenting, totalPages]);

  // Helper: fetch & decode a single page into the scope-isolated cache (returns null on error/stale scope)
  const fetchAndCachePage = useCallback(
    async (pageNum: number, expectedScope: string, template: string) => {
      const existing = pageCacheRef.current.get(pageNum);
      if (existing) {
        // Refresh Map insertion order on cache hit for true LRU eviction (P1-20)
        pageCacheRef.current.delete(pageNum);
        pageCacheRef.current.set(pageNum, existing);
        return existing;
      }
      const url = template.replace('{page}', String(pageNum));
      const res = await fetch(url, { credentials: 'same-origin', cache: 'no-store' });
      if (activeScopeKeyRef.current !== expectedScope) return null;
      if (!res.ok) return null;
      const ct = (res.headers.get('content-type') || '').toLowerCase();
      if (ct.startsWith('image/')) {
        const blob = await res.blob();
        if (activeScopeKeyRef.current !== expectedScope) return null;
        // Double-check cache in case a concurrent preload beat us
        const raced = pageCacheRef.current.get(pageNum);
        if (raced) return raced;
        const blobUrl = URL.createObjectURL(blob);
        // Pre-decode bitmap offscreen so swapping <img> src paints in 1 frame with zero white flash!
        let naturalWidth: number | undefined;
        let naturalHeight: number | undefined;
        try {
          const preImg = new Image();
          preImg.src = blobUrl;
          await preImg.decode();
          if (preImg.naturalWidth > 0 && preImg.naturalHeight > 0) {
            naturalWidth = preImg.naturalWidth;
            naturalHeight = preImg.naturalHeight;
          }
        } catch {
          // decode() optional fallback
        }
        if (activeScopeKeyRef.current !== expectedScope) {
          URL.revokeObjectURL(blobUrl);
          return null;
        }
        const entry = {
          content: { kind: 'image' as const, url: blobUrl, naturalWidth, naturalHeight },
          textLayer: null as { title?: string; text?: string; notes?: string } | null,
          compressedBytes: blob.size,
          decodedPixels: (naturalWidth || 0) * (naturalHeight || 0),
        };
        pageCacheRef.current.set(pageNum, entry);
        evictPageCacheIfNeeded(pageNum);
        if (pageNum === 1 && naturalWidth && naturalHeight) {
          setPdfPageAspect(naturalWidth / naturalHeight);
        }
        setHasRasterPages(true);
        setCacheTick((t) => t + 1);
        // Fetch optional extracted text/notes layer without blocking visual paint
        void fetchPreviewPageText(template, pageNum).then((txtRes) => {
          if (activeScopeKeyRef.current !== expectedScope) return;
          const cached = pageCacheRef.current.get(pageNum);
          if (cached && txtRes.ok) {
            cached.textLayer = txtRes.data;
            setCacheTick((t) => t + 1);
          }
        });
        return entry;
      }
      const doc = (await res.json()) as { title?: string; text?: string; notes?: string };
      if (activeScopeKeyRef.current !== expectedScope) return null;
      const entry = {
        content: { kind: 'text' as const, title: doc.title, text: doc.text || '', notes: doc.notes },
        textLayer: { title: doc.title, text: doc.text || '', notes: doc.notes },
        compressedBytes: (doc.text || '').length,
        decodedPixels: 0,
      };
      pageCacheRef.current.set(pageNum, entry);
      evictPageCacheIfNeeded(pageNum);
      setCacheTick((t) => t + 1);
      return entry;
    },
    [evictPageCacheIfNeeded],
  );

  // Deduplicated lazy loader for continuous PDF scrolling
  const ensurePdfPageLoaded = useCallback(
    (pageNum: number) => {
      const template = descriptor.pages_url_template;
      if (!template || pageNum < 1 || (totalPages > 0 && pageNum > totalPages)) return;
      const existing = pageCacheRef.current.get(pageNum);
      if (existing) {
        // Refresh Map insertion order on continuous-scroll cache hit for true LRU (P1-20)
        pageCacheRef.current.delete(pageNum);
        pageCacheRef.current.set(pageNum, existing);
        return;
      }
      if (inflightPagesRef.current.has(pageNum)) return;
      const expectedScope = scopeKey;
      inflightPagesRef.current.add(pageNum);
      void fetchAndCachePage(pageNum, expectedScope, template)
        .then((entry) => {
          if (activeScopeKeyRef.current !== expectedScope) return;
          if (!entry) {
            setPdfFailedPages((prev) => (prev[pageNum] ? prev : { ...prev, [pageNum]: true }));
          }
        })
        .catch(() => {
          if (activeScopeKeyRef.current !== expectedScope) return;
          setPdfFailedPages((prev) => (prev[pageNum] ? prev : { ...prev, [pageNum]: true }));
        })
        .finally(() => {
          if (activeScopeKeyRef.current === expectedScope) {
            inflightPagesRef.current.delete(pageNum);
          }
        });
    },
    [descriptor.pages_url_template, totalPages, scopeKey, fetchAndCachePage],
  );

  // Smooth scroll to a specific PDF page (from outline, thumbnails, or page input jump)
  const scrollToPdfPage = useCallback(
    (pageNum: number) => {
      const clamped = Math.max(1, totalPages > 0 ? Math.min(totalPages, pageNum) : pageNum);
      setCurrentPage(clamped);
      setPageInput(String(clamped));
      ensurePdfPageLoaded(clamped);
      if (clamped + 1 <= totalPages) ensurePdfPageLoaded(clamped + 1);
      const targetEl = pdfPageElsRef.current.get(clamped);
      if (targetEl) {
        programmaticScrollUntilRef.current = Date.now() + 550;
        targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    },
    [totalPages, ensurePdfPageLoaded],
  );

  // Continuous PDF: eager load top pages + IntersectionObserver lazy preload + scroll-synced currentPage + Ctrl/Pinch zoom
  useEffect(() => {
    if (!isContinuousPdf) return;
    ensurePdfPageLoaded(1);
    if (totalPages >= 2) ensurePdfPageLoaded(2);
    if (totalPages >= 3) ensurePdfPageLoaded(3);

    const container = scrollSurfaceRef.current;
    if (!container) return;

    const io =
      typeof IntersectionObserver !== 'undefined'
        ? new IntersectionObserver(
            (entries) => {
              for (const ent of entries) {
                if (!ent.isIntersecting) continue;
                const pg = Number((ent.target as HTMLElement).dataset.pdfPage);
                if (Number.isInteger(pg) && pg >= 1) {
                  ensurePdfPageLoaded(pg);
                  if (pg + 1 <= totalPages) ensurePdfPageLoaded(pg + 1);
                }
              }
            },
            { root: container, rootMargin: '900px 0px', threshold: 0.01 },
          )
        : null;

    if (io) {
      for (const el of pdfPageElsRef.current.values()) {
        io.observe(el);
      }
    }

    let rafId = 0;
    const syncCurrentPageFromScroll = () => {
      rafId = 0;
      if (Date.now() < programmaticScrollUntilRef.current) return;
      const cRect = container.getBoundingClientRect();
      const anchorY = cRect.top + Math.min(220, cRect.height * 0.35);
      let bestPage = 1;
      let bestDist = Infinity;
      for (const [pg, el] of pdfPageElsRef.current.entries()) {
        const r = el.getBoundingClientRect();
        if (r.top <= anchorY && r.bottom >= anchorY) {
          bestPage = pg;
          bestDist = 0;
          break;
        }
        const mid = (r.top + r.bottom) / 2;
        const dist = Math.abs(mid - anchorY);
        if (dist < bestDist) {
          bestDist = dist;
          bestPage = pg;
        }
      }
      setCurrentPage((prev) => (prev === bestPage ? prev : bestPage));
    };

    const onScroll = () => {
      if (!rafId) rafId = window.requestAnimationFrame(syncCurrentPageFromScroll);
    };

    const onWheel = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey) {
        e.preventDefault();
        setZoomMode('pct');
        setZoomPct((prev) => {
          const next = Math.round(prev * Math.exp(-e.deltaY * 0.004));
          return Math.max(50, Math.min(250, next));
        });
      }
    };

    container.addEventListener('scroll', onScroll, { passive: true });
    container.addEventListener('wheel', onWheel, { passive: false });
    return () => {
      if (io) io.disconnect();
      if (rafId) window.cancelAnimationFrame(rafId);
      container.removeEventListener('scroll', onScroll);
      container.removeEventListener('wheel', onWheel);
    };
  }, [isContinuousPdf, totalPages, scopeKey, ensurePdfPageLoaded]);

  // Keep extracted text layer synced with visible page in continuous PDF mode
  useEffect(() => {
    if (!isContinuousPdf) return;
    const cached = pageCacheRef.current.get(currentPage);
    setPageTextLayer(cached?.textLayer ?? null);
  }, [isContinuousPdf, currentPage, cacheTick]);

  // Zero-flash single-page loader + adjacent page prefetcher (PPTX / DOCX / non-continuous fallback)
  useEffect(() => {
    if (isContinuousPdf) return;
    const template = descriptor.pages_url_template;
    if (!template) {
      setPageContent(null);
      setPageTextLayer(null);
      setPageLoading(false);
      return;
    }

    const expectedScope = scopeKey;
    const mySeq = ++pageReqSeqRef.current;

    // 1. Instant 0ms swap from same-document cache (zero blanking, zero spinner!)
    const cached = pageCacheRef.current.get(currentPage);
    if (cached) {
      setPageContent(cached.content);
      setPageTextLayer(cached.textLayer);
      if (cached.content.kind === 'image') setHasRasterPages(true);
      setPageLoading(false);
    } else {
      // Keep previous slide/page visible on screen while fetching the new page (zero blank flash!)
      setPageLoading(true);
      void fetchAndCachePage(currentPage, expectedScope, template)
        .then(async (entry) => {
          if (pageReqSeqRef.current !== mySeq || activeScopeKeyRef.current !== expectedScope) return;
          if (!entry) {
            setPageContent(null);
            setPageTextLayer(null);
            return;
          }
          setPageContent(entry.content);
          setPageTextLayer(entry.textLayer);
          if (entry.content.kind === 'image') {
            setHasRasterPages(true);
            if (!entry.textLayer) {
              const txtRes = await fetchPreviewPageText(template, currentPage);
              if (pageReqSeqRef.current === mySeq && activeScopeKeyRef.current === expectedScope && txtRes.ok) {
                entry.textLayer = txtRes.data;
                setPageTextLayer(txtRes.data);
              }
            }
          }
        })
        .catch(() => {
          if (pageReqSeqRef.current === mySeq && activeScopeKeyRef.current === expectedScope) {
            setPageContent(null);
            setPageTextLayer(null);
          }
        })
        .finally(() => {
          if (pageReqSeqRef.current === mySeq && activeScopeKeyRef.current === expectedScope) {
            setPageLoading(false);
          }
        });
    }

    // 2. Silently prefetch adjacent pages (currentPage + 1 and currentPage - 1) so next clicks are 0ms instant!
    const neighbors = [currentPage + 1, currentPage - 1].filter(
      (p) => p >= 1 && (totalPages <= 0 || p <= totalPages) && !pageCacheRef.current.has(p),
    );
    for (const np of neighbors) {
      void fetchAndCachePage(np, expectedScope, template).catch(() => undefined);
    }
  }, [scopeKey, descriptor.pages_url_template, currentPage, totalPages, fetchAndCachePage]);

  const togglePresentation = () => {
    setPresenting((prev) => {
      const next = !prev;
      if (next) setElapsedSec(0);
      return next;
    });
  };

  const commitPageJump = () => {
    const num = Number(pageInput);
    if (Number.isInteger(num) && num >= 1 && (totalPages === 0 || num <= totalPages)) {
      if (isContinuousPdf) {
        scrollToPdfPage(num);
      } else {
        setCurrentPage(num);
      }
    } else {
      setPageInput(String(currentPage));
    }
  };

  const activeNotes = pageTextLayer?.notes || pageContent?.notes || '';
  const activeText = pageTextLayer?.text || pageContent?.text || '';
  const isWordDoc = fmt === 'docx' || fmt === 'odt';
  const outlineTitles = useMemo(
    () => new Set((descriptor.outline ?? []).map((o) => o.title.trim()).filter(Boolean)),
    [descriptor.outline],
  );

  // Parse structured slide lines (remove redundant repeated title line and detect Key: Value bullets)
  const slideBlocks = useMemo(() => {
    if (!isSlideDeck || pageContent?.kind !== 'text') return { subtitle: '', items: [] as Array<{ label?: string; text: string }> };
    const rawLines = (pageContent.text || '')
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean);
    const titleNorm = (pageContent.title || '').trim();
    const bodyLines = rawLines.filter((ln, idx) => {
      if (idx === 0 && titleNorm && ln === titleNorm) return false;
      // Strip standalone slide-number footer placeholder (e.g. "2", "2/6", "2 / 6")
      if (
        idx === rawLines.length - 1 &&
        (ln === String(currentPage) ||
          ln === `${currentPage}/${totalPages}` ||
          ln === `${currentPage} / ${totalPages}`)
      ) {
        return false;
      }
      return true;
    });
    const items: Array<{ label?: string; text: string }> = [];
    let subtitle = '';
    for (const ln of bodyLines) {
      const cleaned = ln.replace(/^[•·\-*]\s*/, '').trim();
      if (!cleaned) continue;
      if (currentPage === 1 && !subtitle && items.length === 0 && !cleaned.includes('：') && !cleaned.includes(': ')) {
        subtitle = cleaned;
        continue;
      }
      const sepMatch = cleaned.match(/^([^：:]{2,24})[：:]\s*(.+)$/);
      if (sepMatch) {
        items.push({ label: sepMatch[1].trim(), text: sepMatch[2].trim() });
      } else {
        items.push({ text: cleaned });
      }
    }
    return { subtitle, items };
  }, [isSlideDeck, pageContent, currentPage]);

  // Parse DOCX/ODT paragraphs into headings & body blocks for A4 paper layout
  const docParagraphs = useMemo(() => {
    if (!isWordDoc || pageContent?.kind !== 'text') return [] as Array<{ kind: 'h1' | 'h2' | 'p'; text: string; id: string }>;
    const chunks = (pageContent.text || '')
      .split(/\n{2,}/)
      .map((c) => c.trim())
      .filter(Boolean);
    return chunks.map((text, idx) => {
      const isOutlineHeading = outlineTitles.has(text);
      const isSubHeading = /^\d+\.\d+[\s.、]/.test(text) && text.length < 90;
      const isMainHeading =
        (idx === 0 && text.length < 90) ||
        (/^\d+[\s.、]/.test(text) && text.length < 90 && !isSubHeading) ||
        (isOutlineHeading && !isSubHeading);
      const kind: 'h1' | 'h2' | 'p' = isSubHeading ? 'h2' : isMainHeading ? 'h1' : 'p';
      return { kind, text, id: `doc-sec-${idx}` };
    });
  }, [isWordDoc, pageContent, outlineTitles]);

  const scrollDocToHeading = (headingTitle: string) => {
    const idx = docParagraphs.findIndex((b) => b.text === headingTitle || b.text.startsWith(headingTitle));
    if (idx >= 0) {
      document.getElementById(`doc-sec-${idx}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const hasPdfSidebar = isContinuousPdf && (totalPages > 1 || Boolean(descriptor.outline && descriptor.outline.length > 0));
  const hasSidebarContent = hasPdfSidebar || Boolean(descriptor.outline && descriptor.outline.length > 0);
  const pdfPageNumbers = useMemo(
    () => (isContinuousPdf ? Array.from({ length: totalPages }, (_, i) => i + 1) : []),
    [isContinuousPdf, totalPages],
  );
  const pageSizeAspectMap = useMemo(() => {
    const m = new Map<number, number>();
    for (const entry of descriptor.page_sizes ?? []) {
      if (entry.width_pt > 0 && entry.height_pt > 0) {
        m.set(entry.page, entry.width_pt / entry.height_pt);
      }
    }
    return m;
  }, [descriptor.page_sizes]);
  const virtualizePdf = isContinuousPdf && totalPages > 24;
  const virtualMinPage = Math.max(1, currentPage - 4);
  const virtualMaxPage = Math.min(totalPages, currentPage + 4);

  return (
    <div ref={stageRef} data-testid="pro-document-reader" className={cn('flex min-h-0 flex-1 overflow-hidden', presenting && 'bg-zinc-950 text-zinc-100')}>
      {/* Outline / Visual 16:9 Slide Filmstrip / Chrome-style PDF Thumbnail Rail */}
      {!presenting && showOutline && hasSidebarContent && (
        <aside className={cn('hidden shrink-0 overflow-y-auto border-r bg-muted/15 p-2 md:block', isSlideDeck ? 'w-48' : isContinuousPdf ? 'w-44' : 'w-52')}>
          {isContinuousPdf ? (
            <>
              <div className="mb-2 flex items-center justify-between gap-1 px-0.5 text-[10px] font-semibold text-muted-foreground">
                {descriptor.outline && descriptor.outline.length > 0 ? (
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => setPdfSidebarTab('thumbs')}
                      className={cn(
                        'cursor-pointer rounded px-1.5 py-0.5 transition-colors',
                        pdfSidebarTab === 'thumbs' ? 'bg-primary/15 text-primary' : 'hover:bg-accent',
                      )}
                    >
                      {zh ? '缩略图' : 'Pages'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setPdfSidebarTab('outline')}
                      className={cn(
                        'cursor-pointer rounded px-1.5 py-0.5 transition-colors',
                        pdfSidebarTab === 'outline' ? 'bg-primary/15 text-primary' : 'hover:bg-accent',
                      )}
                    >
                      {zh ? '大纲' : 'Outline'}
                    </button>
                  </div>
                ) : (
                  <span className="uppercase tracking-wider">{zh ? '页面缩略图' : 'Pages'}</span>
                )}
                <span className="font-mono text-[9.5px]">{totalPages}</span>
              </div>

              {pdfSidebarTab === 'outline' && descriptor.outline && descriptor.outline.length > 0 ? (
                <div className="space-y-0.5">
                  {descriptor.outline.map((item, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => {
                        if (item.page) scrollToPdfPage(item.page);
                      }}
                      className={cn(
                        'flex w-full cursor-pointer items-center justify-between gap-1 rounded px-1.5 py-1 text-left text-[11px] transition-colors',
                        item.page === currentPage
                          ? 'bg-primary/15 font-medium text-primary'
                          : 'text-foreground/85 hover:bg-accent',
                      )}
                    >
                      <span className="truncate">{item.title}</span>
                      {item.page && (
                        <span className="shrink-0 font-mono text-[9.5px] text-muted-foreground">{item.page}</span>
                      )}
                    </button>
                  ))}
                </div>
              ) : (
                <div className="space-y-2.5">
                  {pdfPageNumbers.map((pg) => {
                    const active = pg === currentPage;
                    const cached = pageCacheRef.current.get(pg);
                    const basePageUrl = descriptor.pages_url_template?.replace('{page}', String(pg));
                    const thumbSrc = descriptor.supports_page_thumbnails && basePageUrl
                      ? `${basePageUrl}${basePageUrl.includes('?') ? '&' : '?'}thumb=1`
                      : cached?.content.kind === 'image' && cached.content.url
                        ? cached.content.url
                        : basePageUrl;
                    const thumbRatio = pageSizeAspectMap.get(pg) ?? pdfPageAspect;
                    return (
                      <button
                        key={pg}
                        type="button"
                        onClick={() => scrollToPdfPage(pg)}
                        className={cn(
                          'group flex w-full cursor-pointer flex-col items-center gap-1 rounded-lg p-1.5 transition-colors',
                          active ? 'bg-primary/10' : 'hover:bg-accent/60',
                        )}
                      >
                        <div
                          style={{ aspectRatio: String(thumbRatio) }}
                          className={cn(
                            'w-28 overflow-hidden rounded-md bg-muted/30 shadow-sm transition-all',
                            active
                              ? 'ring-2 ring-primary'
                              : 'ring-1 ring-border/40 group-hover:ring-primary/50',
                          )}
                        >
                          {thumbSrc ? (
                            // eslint-disable-next-line @next/next/no-img-element
                            <img
                              src={thumbSrc}
                              alt={`Page ${pg}`}
                              loading="lazy"
                              className="h-full w-full object-contain"
                            />
                          ) : (
                            <div className="flex h-full w-full items-center justify-center font-mono text-[10px] text-muted-foreground">
                              {pg}
                            </div>
                          )}
                        </div>
                        <span
                          className={cn(
                            'font-mono text-[10px]',
                            active ? 'font-semibold text-primary' : 'text-muted-foreground',
                          )}
                        >
                          {pg}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </>
          ) : (
            <>
              <div className="mb-2 flex items-center justify-between px-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                <span>{isSlideDeck ? (zh ? '幻灯片缩略图' : 'Slides') : zh ? '文档大纲' : 'Outline'}</span>
                <span className="font-mono text-[9.5px]">{descriptor.outline!.length}</span>
              </div>
              {isSlideDeck ? (
                <div className="space-y-2">
                  {descriptor.outline!.map((item, idx) => {
                    const pg = item.page ?? idx + 1;
                    const active = pg === currentPage;
                    const isCover = pg === 1;
                    return (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => setCurrentPage(pg)}
                        className={cn(
                          'group flex w-full cursor-pointer items-start gap-1.5 rounded-lg p-1 text-left transition-all',
                          active ? 'bg-primary/10' : 'hover:bg-accent/60',
                        )}
                      >
                        <span className={cn('mt-0.5 w-4 shrink-0 text-right font-mono text-[10px]', active ? 'font-semibold text-primary' : 'text-muted-foreground')}>
                          {pg}
                        </span>
                        <div
                          className={cn(
                            'relative flex aspect-[16/9] min-w-0 flex-1 flex-col justify-between overflow-hidden rounded-md border shadow-2xs transition-all',
                            hasRasterPages && descriptor.pages_url_template
                              ? 'bg-zinc-900 p-0'
                              : isCover
                                ? 'bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 p-2 text-white'
                                : 'bg-white p-2 text-slate-900 dark:bg-zinc-100',
                            active
                              ? 'border-primary ring-2 ring-primary/35'
                              : 'border-border/80 group-hover:border-primary/40',
                          )}
                        >
                          {hasRasterPages && descriptor.pages_url_template ? (
                            <>
                              {/* eslint-disable-next-line @next/next/no-img-element */}
                              <img
                                src={descriptor.pages_url_template.replace('{page}', String(pg))}
                                alt={`Slide ${pg}`}
                                loading="lazy"
                                className="h-full w-full object-cover"
                              />
                            </>
                          ) : (
                            <>
                              <div className={cn('h-1 w-6 rounded-full', isCover ? 'bg-sky-400' : 'bg-indigo-600')} />
                              <div className="line-clamp-2 text-[9px] font-semibold leading-tight">
                                {item.title}
                              </div>
                              <div className="flex items-center justify-between gap-1">
                                <span className={cn('h-0.5 w-8 rounded-full', isCover ? 'bg-white/25' : 'bg-slate-200')} />
                                <span className={cn('font-mono text-[7.5px]', isCover ? 'text-white/50' : 'text-slate-400')}>
                                  {pg}/{totalPages || descriptor.outline!.length}
                                </span>
                              </div>
                            </>
                          )}
                        </div>
                      </button>
                    );
                  })}
                </div>
              ) : (
                <div className="space-y-0.5">
                  {descriptor.outline!.map((item, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => {
                        if (isWordDoc) {
                          scrollDocToHeading(item.title);
                        } else if (item.page) {
                          setCurrentPage(item.page);
                        }
                      }}
                      className={cn(
                        'flex w-full cursor-pointer items-center justify-between gap-1 rounded px-1.5 py-1 text-left text-[11px] transition-colors',
                        !isWordDoc && item.page === currentPage
                          ? 'bg-primary/15 font-medium text-primary'
                          : 'text-foreground/85 hover:bg-accent',
                      )}
                    >
                      <span className="truncate">{item.title}</span>
                      {item.page && !isWordDoc && (
                        <span className="shrink-0 font-mono text-[9.5px] text-muted-foreground">{item.page}</span>
                      )}
                    </button>
                  ))}
                </div>
              )}
            </>
          )}
        </aside>
      )}

      <div
        className={cn(
          'flex min-h-0 flex-1 flex-col overflow-hidden',
          officeEditorOpen && docEditLayout === 'focus' && 'hidden',
          officeEditorOpen &&
            docEditLayout === 'split' &&
            (fmt === 'docx'
              ? 'hidden md:flex md:max-w-[46%] md:border-r md:border-border/60'
              : 'hidden sm:flex'),
        )}
      >
        {/* Document / PDF / Slide Control Bar */}
        <div
          className={cn(
            'flex shrink-0 flex-wrap items-center justify-between gap-1.5 border-b px-2.5 py-1 text-[10.5px]',
            presenting ? 'border-zinc-800 bg-zinc-900 text-zinc-200' : 'bg-muted/20',
          )}
        >
          <div className="flex flex-wrap items-center gap-1">
            {!presenting && hasSidebarContent && (
              <Button
                type="button"
                variant={showOutline ? 'secondary' : 'outline'}
                size="icon-sm"
                className="size-6"
                onClick={() => setShowOutline((v) => !v)}
                title={isContinuousPdf ? (zh ? '切换缩略图与大纲' : 'Toggle thumbnails & outline') : zh ? '切换大纲目录' : 'Toggle outline'}
              >
                <PanelLeft className="size-3" />
              </Button>
            )}
            {totalPages > 0 && (
              <div className="flex items-center gap-1">
                {!isContinuousPdf && (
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
                )}
                <input
                  aria-label={zh ? '页码' : 'Page number'}
                  value={pageInput}
                  onFocus={() => {
                    pageInputFocusedRef.current = true;
                  }}
                  onChange={(e) => setPageInput(e.target.value)}
                  onBlur={() => {
                    pageInputFocusedRef.current = false;
                    commitPageJump();
                  }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      pageInputFocusedRef.current = false;
                      commitPageJump();
                      (e.currentTarget as HTMLInputElement).blur();
                    }
                  }}
                  className="h-6 w-10 rounded border bg-background px-1 text-center font-mono text-[10.5px] text-foreground outline-none focus:border-primary"
                />
                <span className="font-mono text-[10px] text-muted-foreground">/ {totalPages}</span>
                {!isContinuousPdf && (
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
                )}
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

          <div className="flex flex-wrap items-center gap-1">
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
                {descriptor.source.kind !== 'share_snapshot' && (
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
                )}
                {descriptor.allowed_actions.present && (fmt !== 'pptx' || Boolean(descriptor.presentation_scene_url)) && (
                  <Button
                    type="button"
                    data-testid="native-present-btn"
                    variant={presenting ? 'default' : 'outline'}
                    size="xs"
                    className="h-6 gap-1 px-2 text-[10px]"
                    onClick={togglePresentation}
                  >
                    {presenting ? <Minimize2 className="size-2.5" /> : <Play className="size-2.5" />}
                    {presenting ? (zh ? '退出演示' : 'Exit') : zh ? '原生放映' : 'Present'}
                  </Button>
                )}
                {onSwitchToOfficePresent && !presenting && (
                  <Button
                    type="button"
                    data-testid="pro-slideshow-btn"
                    variant="outline"
                    size="xs"
                    className={cn(
                      'h-6 gap-1 px-2 text-[10px]',
                      presentationScene &&
                        presentationScene.unsupported_features.length > 0 &&
                        'border-amber-500/50 bg-amber-500/10 text-amber-700 hover:bg-amber-500/20 dark:text-amber-300',
                    )}
                    onClick={() => {
                      if (officeEditDirtyCount > 0) {
                        toast.warning(
                          zh
                            ? '请先保存或放弃当前文档中的未保存修改。'
                            : 'Please save or discard unsaved document edits first.',
                        );
                        return;
                      }
                      onSwitchToOfficePresent();
                    }}
                  >
                    {presentationScene && presentationScene.unsupported_features.length > 0 ? (
                      <>
                        <Sparkles className="size-2.5" />
                        {zh ? '含高级特效 · 放映' : 'Advanced FX · Present'}
                      </>
                    ) : (
                      <>
                        <Presentation className="size-2.5" />
                        {zh ? '放映' : 'Present'}
                      </>
                    )}
                  </Button>
                )}
              </>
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
        <div
          ref={scrollSurfaceRef}
          data-testid={isContinuousPdf ? 'pdf-continuous-scroll' : undefined}
          className={cn(
            'relative flex min-h-0 flex-1 overflow-auto p-3 sm:p-5',
            presenting
              ? 'bg-zinc-950'
              : isSlideDeck
                ? 'bg-zinc-900/90 dark:bg-zinc-950/95'
                : isContinuousPdf
                  ? 'bg-muted/35 dark:bg-zinc-900/75'
                  : 'bg-muted/25',
          )}
        >
          {isContinuousPdf ? (
            /* Chrome-style Continuous Vertical Scroll PDF Viewer (Isolated Server-Rasterized Pages) */
            <div
              className={cn(
                'mx-auto flex flex-col items-center gap-4 pb-8',
                zoomMode === 'pct' ? 'w-max min-w-full' : 'w-full',
              )}
              data-cache-tick={cacheTick}
            >
              {pdfPageNumbers.map((pg) => {
                const isVirtualizedOut = virtualizePdf && (pg < virtualMinPage || pg > virtualMaxPage);
                const cached = isVirtualizedOut ? undefined : pageCacheRef.current.get(pg);
                const failed = Boolean(pdfFailedPages[pg]);
                const pageRatio =
                  cached?.content.naturalWidth && cached?.content.naturalHeight
                    ? cached.content.naturalWidth / cached.content.naturalHeight
                    : pageSizeAspectMap.get(pg) ?? pdfPageAspect;
                const isOddRot = rotation % 180 !== 0;
                const visualRatio = isOddRot ? 1 / pageRatio : pageRatio;
                const pageStyle: React.CSSProperties =
                  zoomMode === 'width'
                    ? { width: '100%', maxWidth: '960px' }
                    : zoomMode === 'fit'
                      ? {
                          height: 'calc(100vh - 13.5rem)',
                          aspectRatio: String(visualRatio),
                          maxWidth: '100%',
                        }
                      : {
                          width: `${Math.round(820 * (zoomPct / 100))}px`,
                          maxWidth: 'none',
                        };

                return (
                  <div
                    key={pg}
                    data-pdf-page={pg}
                    ref={(el) => {
                      if (el) pdfPageElsRef.current.set(pg, el);
                      else pdfPageElsRef.current.delete(pg);
                    }}
                    style={pageStyle}
                    className="relative flex shrink-0 scroll-mt-3 flex-col items-center justify-center"
                  >
                    {isVirtualizedOut ? (
                      <div
                        style={{ aspectRatio: String(visualRatio) }}
                        className="flex w-full items-center justify-center rounded-md border border-border/30 bg-muted/20 font-mono text-[11px] text-muted-foreground/60"
                      >
                        {pg} / {totalPages}
                      </div>
                    ) : cached?.content.kind === 'image' && cached.content.url ? (
                      <div
                        style={
                          isOddRot
                            ? {
                                aspectRatio: String(visualRatio),
                                width: '100%',
                              }
                            : undefined
                        }
                        className={cn(
                          'relative flex w-full items-center justify-center overflow-hidden rounded-lg shadow-[0_8px_28px_-6px_rgba(0,0,0,0.28)] dark:shadow-[0_12px_32px_-6px_rgba(0,0,0,0.65)]',
                          zoomMode === 'fit' && 'h-full',
                        )}
                      >
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={cached.content.url}
                          alt={`${descriptor.filename} page ${pg}`}
                          draggable={false}
                          style={
                            isOddRot
                              ? {
                                  transform: `rotate(${rotation}deg)`,
                                  width: `${pageRatio * 100}%`,
                                  height: 'auto',
                                  maxWidth: 'none',
                                }
                              : rotation
                                ? { transform: `rotate(${rotation}deg)` }
                                : undefined
                          }
                          className={cn(
                            'block select-none transition-transform duration-150',
                            isOddRot
                              ? 'shrink-0'
                              : zoomMode === 'fit'
                                ? 'h-full w-full object-contain'
                                : 'h-auto w-full',
                          )}
                        />
                      </div>
                    ) : cached?.content.kind === 'text' ? (
                      <div className="w-full rounded-md border border-border/60 bg-white p-6 text-zinc-900 shadow-lg sm:p-10">
                        {cached.content.title && (
                          <h3 className="mb-3 border-b border-zinc-200 pb-2 text-base font-semibold">
                            {cached.content.title}
                          </h3>
                        )}
                        <pre className="whitespace-pre-wrap break-words font-sans text-[13px] leading-relaxed text-zinc-800">
                          {cached.content.text}
                        </pre>
                        <div className="mt-6 text-right font-mono text-[10px] text-zinc-400">
                          {pg} / {totalPages}
                        </div>
                      </div>
                    ) : failed ? (
                      <div
                        style={{ aspectRatio: String(visualRatio) }}
                        className="flex w-full flex-col items-center justify-center gap-2 rounded-md border border-border/60 bg-card/90 p-6 text-center shadow-sm"
                      >
                        <AlertTriangle className="size-5 text-amber-500" />
                        <div className="text-xs text-muted-foreground">
                          {zh ? `第 ${pg} 页渲染失败` : `Failed to render page ${pg}`}
                        </div>
                        <Button
                          type="button"
                          variant="outline"
                          size="xs"
                          className="h-6 text-[10.5px]"
                          onClick={() => {
                            setPdfFailedPages((prev) => {
                              const next = { ...prev };
                              delete next[pg];
                              return next;
                            });
                            ensurePdfPageLoaded(pg);
                          }}
                        >
                          {zh ? '重试' : 'Retry'}
                        </Button>
                      </div>
                    ) : (
                      <div
                        style={{ aspectRatio: String(visualRatio) }}
                        className="flex w-full flex-col items-center justify-center gap-2 rounded-md border border-border/40 bg-white/95 text-zinc-400 shadow-md dark:bg-zinc-900/90"
                      >
                        <Loader2 className="size-4 animate-spin" />
                        <span className="font-mono text-[11px]">
                          {zh ? `第 ${pg} / ${totalPages} 页` : `Page ${pg} / ${totalPages}`}
                        </span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          ) : pageLoading && !pageContent ? (
            <div className="m-auto flex items-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="size-4 animate-spin" />
              {zh ? '正在隔离渲染页面…' : 'Rendering isolated page…'}
            </div>
          ) : pageContent?.kind === 'image' && pageContent.url ? (
            <div className="relative flex min-h-full w-full items-center justify-center">
              {pageLoading && (
                <div className="pointer-events-none absolute top-2 right-2 z-10 inline-flex items-center gap-1.5 rounded-full border bg-background/85 px-2.5 py-1 text-[10.5px] text-muted-foreground shadow-xs backdrop-blur-xs">
                  <Loader2 className="size-3 animate-spin" />
                  {zh ? '切换中…' : 'Loading…'}
                </div>
              )}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={pageContent.url}
                alt={`${descriptor.filename} page ${currentPage}`}
                style={{
                  transform: rotation ? `rotate(${rotation}deg)` : undefined,
                  width: zoomMode === 'width' ? '100%' : zoomMode === 'pct' ? `${zoomPct}%` : undefined,
                }}
                className={cn(
                  'block rounded-lg shadow-[0_14px_38px_-8px_rgba(0,0,0,0.42)] transition-transform dark:shadow-[0_18px_44px_-8px_rgba(0,0,0,0.75)]',
                  zoomMode === 'fit' ? 'max-h-[calc(100vh-14rem)] max-w-full object-contain' : 'h-auto max-w-none',
                )}
              />
            </div>
          ) : pageContent?.kind === 'text' && isSlideDeck ? (
            <div className="m-auto flex w-full flex-col items-center gap-3">
              {/* True 16:9 Presentation Slide Canvas */}
              <div
                style={{
                  width:
                    zoomMode === 'width'
                      ? '100%'
                      : zoomMode === 'pct'
                        ? `${Math.round(920 * (zoomPct / 100))}px`
                        : 'min(100%, 920px)',
                  transform: rotation ? `rotate(${rotation}deg)` : undefined,
                }}
                className={cn(
                  'group relative flex aspect-[16/9] min-h-[240px] flex-col justify-between overflow-hidden rounded-xl border shadow-2xl transition-all',
                  currentPage === 1
                    ? 'border-slate-700/80 bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 text-slate-50'
                    : 'border-slate-200 bg-white text-slate-900',
                )}
              >
                {/* Decorative top accent stripe */}
                <div
                  className={cn(
                    'h-1.5 w-full shrink-0',
                    currentPage === 1
                      ? 'bg-gradient-to-r from-sky-400 via-indigo-400 to-emerald-400'
                      : 'bg-gradient-to-r from-indigo-600 via-sky-500 to-emerald-500',
                  )}
                />

                {/* Hover prev/next slide stage controls */}
                {currentPage > 1 && (
                  <button
                    type="button"
                    aria-label={zh ? '上一页幻灯片' : 'Previous slide'}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    className="absolute top-1/2 left-2.5 z-10 flex size-8 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full bg-black/35 text-white opacity-0 backdrop-blur-xs transition-opacity hover:bg-black/60 group-hover:opacity-100"
                  >
                    <ChevronLeft className="size-4" />
                  </button>
                )}
                {totalPages > 0 && currentPage < totalPages && (
                  <button
                    type="button"
                    aria-label={zh ? '下一页幻灯片' : 'Next slide'}
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    className="absolute top-1/2 right-2.5 z-10 flex size-8 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full bg-black/35 text-white opacity-0 backdrop-blur-xs transition-opacity hover:bg-black/60 group-hover:opacity-100"
                  >
                    <ChevronRight className="size-4" />
                  </button>
                )}

                {currentPage === 1 ? (
                  /* Cover Slide Layout */
                  <div className="relative flex flex-1 flex-col justify-center gap-4 px-8 py-6 sm:px-14 sm:py-10">
                    <div className="inline-flex w-fit items-center gap-2 rounded-full border border-sky-400/30 bg-sky-400/10 px-3 py-1 text-[11px] font-medium text-sky-300">
                      <Presentation className="size-3.5" />
                      <span>{fmt.toUpperCase()} · {totalPages || 1} {zh ? '页演示文稿' : 'Slides'}</span>
                    </div>
                    <h2 className="max-w-3xl text-2xl font-bold leading-tight tracking-tight text-white sm:text-4xl">
                      {pageContent.title || descriptor.filename}
                    </h2>
                    {slideBlocks.subtitle && (
                      <p className="max-w-2xl text-sm font-medium text-sky-200/90 sm:text-lg">
                        {slideBlocks.subtitle}
                      </p>
                    )}
                    {slideBlocks.items.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-2">
                        {slideBlocks.items.map((it, idx) => (
                          <div
                            key={idx}
                            className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-slate-200 backdrop-blur-xs"
                          >
                            {it.label && <span className="mr-1.5 font-semibold text-sky-300">{it.label}:</span>}
                            <span>{it.text}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ) : (
                  /* Content Slide Layout */
                  <div className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-7 py-5 sm:px-12 sm:py-8">
                    <div className="space-y-1.5 border-b border-slate-200 pb-3">
                      <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-indigo-600">
                        SLIDE {String(currentPage).padStart(2, '0')}
                      </div>
                      <h2 className="text-lg font-bold tracking-tight text-slate-900 sm:text-2xl">
                        {pageContent.title || `Slide ${currentPage}`}
                      </h2>
                    </div>

                    <div
                      className={cn(
                        'grid flex-1 content-start gap-2.5 sm:gap-3',
                        slideBlocks.items.length >= 4 && slideBlocks.items.every((i) => i.label)
                          ? 'grid-cols-1 sm:grid-cols-2'
                          : 'grid-cols-1',
                      )}
                    >
                      {slideBlocks.items.map((item, idx) => (
                        <div
                          key={idx}
                          className="flex items-start gap-3 rounded-xl border border-slate-200/90 bg-slate-50/85 px-4 py-3 shadow-2xs"
                        >
                          <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-lg bg-indigo-600/10 font-mono text-[11px] font-bold text-indigo-700">
                            {String(idx + 1).padStart(2, '0')}
                          </span>
                          <div className="min-w-0 flex-1 space-y-0.5">
                            {item.label && (
                              <div className="text-xs font-bold text-slate-900 sm:text-[13px]">{item.label}</div>
                            )}
                            <p className="text-xs leading-relaxed text-slate-700 sm:text-[13.5px]">{item.text}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Slide Footer Bar */}
                <div
                  className={cn(
                    'flex shrink-0 items-center justify-between border-t px-6 py-2 text-[10.5px]',
                    currentPage === 1
                      ? 'border-white/10 bg-black/25 text-slate-400'
                      : 'border-slate-200/80 bg-slate-50 text-slate-500',
                  )}
                >
                  <span className="truncate font-medium">{descriptor.filename}</span>
                  <div className="flex items-center gap-3">
                    <span className="hidden font-mono sm:inline">← / → {zh ? '翻页' : 'Navigate'}</span>
                    <span className="font-mono font-semibold">
                      {currentPage} / {totalPages || 1}
                    </span>
                  </div>
                </div>
              </div>

              {descriptor.degraded_reason && !presenting && (
                <div className="flex flex-wrap items-center justify-center gap-2 text-[10.5px] text-zinc-400">
                  <span>
                    {zh
                      ? `结构化幻灯片视图（如需 LibreOffice / Collabora 原版像素渲染，请启用 Preview Worker 或 Office 引擎）`
                      : `Structured slide deck view (enable Preview Worker or Office Engine for pixel-exact raster rendering)`}
                  </span>
                </div>
              )}
            </div>
          ) : pageContent?.kind === 'text' && isWordDoc ? (
            /* A4 Paper Document Reader for DOCX / ODT */
            <div className="mx-auto flex w-full flex-col items-center gap-3">
              <article
                style={{
                  width:
                    zoomMode === 'width'
                      ? '100%'
                      : zoomMode === 'pct'
                        ? `${Math.round(794 * (zoomPct / 100))}px`
                        : 'min(100%, 794px)',
                  transform: rotation ? `rotate(${rotation}deg)` : undefined,
                }}
                className="min-h-[680px] rounded-lg bg-white px-6 py-8 text-zinc-900 shadow-[0_10px_30px_-6px_rgba(0,0,0,0.22)] dark:shadow-[0_14px_36px_-6px_rgba(0,0,0,0.6)] sm:px-14 sm:py-12"
              >
                <div className="mb-6 flex items-center justify-between border-b border-zinc-200 pb-3 text-[10.5px] text-zinc-500">
                  <span className="truncate font-mono">{descriptor.filename}</span>
                  <span>
                    {fmt.toUpperCase()} · {activeText.length.toLocaleString()} {zh ? '字' : 'chars'}
                  </span>
                </div>
                <div className="space-y-4">
                  {docParagraphs.map((blk) =>
                    blk.kind === 'h1' ? (
                      <h1
                        id={blk.id}
                        key={blk.id}
                        className="scroll-mt-4 border-b border-zinc-200/80 pt-3 pb-1.5 text-lg font-bold tracking-tight text-zinc-950 first:pt-0 sm:text-xl"
                      >
                        {blk.text}
                      </h1>
                    ) : blk.kind === 'h2' ? (
                      <h2
                        id={blk.id}
                        key={blk.id}
                        className="scroll-mt-4 pt-2 text-[15px] font-semibold text-indigo-950"
                      >
                        {blk.text}
                      </h2>
                    ) : (
                      <p key={blk.id} className="text-[13.5px] leading-7 text-zinc-700">
                        {blk.text}
                      </p>
                    ),
                  )}
                </div>
              </article>
              {descriptor.degraded_reason && !presenting && (
                <p className="text-center text-[10.5px] text-muted-foreground">
                  {zh
                    ? 'A4 文档结构化阅读视图（接入 Preview Worker 或 Collabora/ONLYOFFICE 可启用原版排版与在线协同编辑）'
                    : 'A4 structured document view (connect Preview Worker or Collabora/ONLYOFFICE for full layout & live editing)'}
                </p>
              )}
            </div>
          ) : pageContent?.kind === 'text' ? (
            <div className={cn('mx-auto w-full max-w-3xl space-y-2.5 rounded-xl border p-5 shadow-xs', presenting ? 'border-zinc-700 bg-zinc-900' : 'bg-card')}>
              {pageContent.title && <h3 className="text-base font-semibold">{pageContent.title}</h3>}
              <pre className="whitespace-pre-wrap break-words font-sans text-[13px] leading-relaxed opacity-95">
                {pageContent.text}
              </pre>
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
        {isSlideDeck && showNotes && descriptor.source.kind !== 'share_snapshot' && (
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

      {/* Native Cinema Slide Player Overlay */}
      {isSlideDeck &&
        presenting &&
        descriptor.allowed_actions.present &&
        (fmt !== 'pptx' || Boolean(descriptor.presentation_scene_url)) && (
        <NativeSlidePlayer
          descriptor={descriptor}
          scene={presentationScene}
          currentPage={currentPage}
          totalPages={totalPages}
          pageContent={pageContent}
          pageTextLayer={pageTextLayer}
          nextSlideThumbUrl={
            currentPage < totalPages && descriptor.pages_url_template
              ? pageCacheRef.current.get(currentPage + 1)?.content.kind === 'image'
                ? pageCacheRef.current.get(currentPage + 1)?.content.url
                : descriptor.pages_url_template.replace('{page}', String(currentPage + 1))
              : null
          }
          zh={zh}
          onSelectPage={(pg) => setCurrentPage(pg)}
          onExit={() => setPresenting(false)}
          onSwitchToOfficePresent={
            onSwitchToOfficePresent
              ? () => {
                  setPresenting(false);
                  onSwitchToOfficePresent();
                }
              : undefined
          }
        />
      )}

      {/* Unified Professional Office Document / Presentation Editor (DOCX / PPTX) */}
      {officeEditorOpen && !presenting && (() => {
        const slideCount =
          editModel?.model.format === 'pptx' ? editModel.model.slides.length : totalPages || 1;
        return (
        <section
          data-testid="office-document-editor"
          className={cn(
            'flex min-h-0 flex-col bg-background text-foreground',
            fmt === 'docx' || docEditLayout === 'focus'
              ? 'min-w-0 flex-1'
              : 'w-full max-w-[440px] shrink-0 border-l border-border/60 bg-card sm:w-[360px] lg:w-[400px] xl:w-[440px]',
          )}
        >
          {/* Unified Editor Command Bar */}
          <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-border/60 bg-muted/25 px-3 py-1.5">
            <div className="flex min-w-0 items-center gap-1.5">
              <Badge variant="secondary" className="h-5 gap-1 px-1.5 text-[9.5px] font-medium">
                <Pencil className="size-2.5" />
                {fmt === 'pptx'
                  ? zh
                    ? `幻灯片编辑 · ${currentPage}/${slideCount}`
                    : `Slide Editor · ${currentPage}/${slideCount}`
                  : zh
                    ? '文档编辑'
                    : 'Document Editor'}
              </Badge>
              {(fmt === 'docx' || fmt === 'pptx') && (
                <div className="inline-flex items-center rounded-md border border-border/70 bg-background p-0.5 shadow-xs">
                  <button
                    type="button"
                    onClick={() => setDocEditLayout('split')}
                    className={cn(
                      'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                      docEditLayout === 'split' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                    )}
                  >
                    <Columns2 className="size-2.5" />
                    {zh ? '分栏' : 'Split'}
                  </button>
                  <button
                    type="button"
                    onClick={() => setDocEditLayout('focus')}
                    className={cn(
                      'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-1.5 text-[10px] font-medium transition-colors',
                      docEditLayout === 'focus' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                    )}
                  >
                    <FileText className="size-2.5" />
                    {zh ? '专注' : 'Focus'}
                  </button>
                </div>
              )}
              {officeEditDirtyCount > 0 && (
                <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 px-1.5 py-0.5 text-[9.5px] font-medium text-amber-600 dark:text-amber-300">
                  <span className="size-1.5 rounded-full bg-amber-500" />
                  {officeEditDirtyCount} {zh ? '处未保存' : 'unsaved'}
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {officeEditDirtyCount > 0 && (
                <Button
                  type="button"
                  variant="ghost"
                  size="xs"
                  className="h-6 gap-1 px-1.5 text-[10px] text-muted-foreground hover:text-foreground"
                  disabled={savingPatch}
                  onClick={handleRevertAllOfficeEdits}
                  title={zh ? '撤销全部未保存修改' : 'Revert all unsaved edits'}
                >
                  <RotateCcw className="size-2.5" />
                  {zh ? '撤销' : 'Revert'}
                </Button>
              )}
              {officePatch && officePatch.save_modes.length > 1 && (
                <select
                  aria-label={zh ? '保存模式' : 'Save mode'}
                  disabled={savingPatch}
                  value={officeEditSaveMode}
                  onChange={(e) => setOfficeEditSaveMode(e.target.value as SaveMode)}
                  className="h-6 cursor-pointer rounded-md border border-input bg-background px-2 text-[10px] text-foreground shadow-xs outline-none focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[2px]"
                >
                  {officePatch.save_modes.map((m) => (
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
                disabled={savingPatch || officeEditDirtyCount === 0}
                onClick={() => void handleSaveOfficeEdits()}
                title={zh ? '保存修改 (⌘S)' : 'Save changes (⌘S)'}
              >
                {savingPatch ? <Loader2 className="size-2.5 animate-spin" /> : <Save className="size-2.5" />}
                {zh ? '保存' : 'Save'}
              </Button>
              {confirmExitDiscard ? (
                <div className="inline-flex items-center gap-1 rounded-md border border-destructive/30 bg-destructive/10 px-1.5 py-0.5 text-[10px]">
                  <span className="text-destructive">{zh ? '放弃修改？' : 'Discard?'}</span>
                  <Button
                    type="button"
                    variant="destructive"
                    size="xs"
                    className="h-5 px-1.5 text-[9.5px]"
                    onClick={() => {
                      handleRevertAllOfficeEdits();
                      onEditorOpenChange?.(false);
                    }}
                  >
                    {zh ? '确认' : 'Discard'}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="xs"
                    className="h-5 px-1.5 text-[9.5px]"
                    onClick={() => setConfirmExitDiscard(false)}
                  >
                    {zh ? '继续' : 'Keep'}
                  </Button>
                </div>
              ) : (
                <Button
                  type="button"
                  variant="ghost"
                  size="xs"
                  className="h-6 gap-1 px-2 text-[10px]"
                  disabled={savingPatch}
                  onClick={handleRequestExitOfficeEdit}
                >
                  <X className="size-2.5" />
                  {zh ? '退出编辑' : 'Exit'}
                </Button>
              )}
            </div>
          </div>

          {patchSaveError && (
            <div className="flex shrink-0 items-center gap-1.5 border-b border-destructive/25 bg-destructive/10 px-3 py-1.5 text-[11px] text-destructive">
              <AlertTriangle className="size-3.5 shrink-0" />
              <span className="min-w-0 flex-1">{patchSaveError}</span>
            </div>
          )}

          {/* Editor Canvas Body */}
          <div className={cn('min-h-0 flex-1 overflow-y-auto', fmt === 'docx' ? 'bg-muted/20 p-4 sm:p-6' : 'p-3.5 space-y-3.5 text-xs')}>
            {editModelLoading ? (
              <div className="flex h-full min-h-40 items-center justify-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-4 animate-spin" />
                {zh ? '正在加载文档编辑视图…' : 'Loading document editor…'}
              </div>
            ) : editModelError ? (
              <div className="mx-auto max-w-md rounded-xl border border-destructive/40 bg-destructive/10 p-4 text-xs text-destructive">
                {editModelError}
              </div>
            ) : editModel?.model.format === 'pptx' ? (() => {
              const slides = editModel.model.slides;
              const activeOrder = draftSlideOrder ?? slides.map((s) => s.slide_id);
              const activeSlideId = activeOrder[currentPage - 1] ?? slides[currentPage - 1]?.slide_id;
              const activeSlide = slides.find((s) => s.slide_id === activeSlideId) ?? slides[0];
              if (!activeSlide) return null;
              const curOrderIdx = activeOrder.indexOf(activeSlide.slide_id);
              const moveSlide = (delta: number) => {
                const nextIdx = curOrderIdx + delta;
                if (curOrderIdx < 0 || nextIdx < 0 || nextIdx >= activeOrder.length) return;
                const copy = [...activeOrder];
                const [moved] = copy.splice(curOrderIdx, 1);
                copy.splice(nextIdx, 0, moved);
                setDraftSlideOrder(copy);
                setCurrentPage(nextIdx + 1);
              };
              return (
                <>
                  {/* Slide Navigator & Order Bar */}
                  <div className="flex items-center justify-between gap-2 rounded-lg border border-border/70 bg-muted/20 px-2.5 py-1.5">
                    <div className="flex items-center gap-1">
                      <Button
                        type="button"
                        variant="outline"
                        size="icon-sm"
                        className="size-6"
                        disabled={currentPage <= 1}
                        onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                        title={zh ? '上一页' : 'Previous slide'}
                      >
                        <ChevronLeft className="size-3" />
                      </Button>
                      <span className="px-1.5 font-mono text-[11px] font-medium tabular-nums text-foreground">
                        {curOrderIdx + 1} / {activeOrder.length}
                      </span>
                      <Button
                        type="button"
                        variant="outline"
                        size="icon-sm"
                        className="size-6"
                        disabled={currentPage >= activeOrder.length}
                        onClick={() => setCurrentPage((p) => Math.min(activeOrder.length, p + 1))}
                        title={zh ? '下一页' : 'Next slide'}
                      >
                        <ChevronRight className="size-3" />
                      </Button>
                    </div>
                    {editModel.model.can_reorder_slides && slides.length > 1 && (
                      <div className="flex items-center gap-1">
                        <Button
                          type="button"
                          variant="outline"
                          size="xs"
                          className="h-6 gap-0.5 px-1.5 text-[10px]"
                          disabled={curOrderIdx <= 0}
                          onClick={() => moveSlide(-1)}
                        >
                          <ArrowUp className="size-2.5" />
                          {zh ? '前移' : 'Move Up'}
                        </Button>
                        <Button
                          type="button"
                          variant="outline"
                          size="xs"
                          className="h-6 gap-0.5 px-1.5 text-[10px]"
                          disabled={curOrderIdx < 0 || curOrderIdx >= activeOrder.length - 1}
                          onClick={() => moveSlide(1)}
                        >
                          <ArrowDown className="size-2.5" />
                          {zh ? '后移' : 'Move Down'}
                        </Button>
                      </div>
                    )}
                  </div>

                  {/* Structured Slide Content Blocks */}
                  <div className="space-y-3">
                    {activeSlide.elements.map((el) => {
                      const val = el.target_id in draftTexts ? draftTexts[el.target_id] : el.text;
                      const dirty = val !== el.text;
                      const isTitle =
                        el.placeholder_type === 'ctrTitle' ||
                        el.placeholder_type === 'title' ||
                        el.placeholder_type === 'subTitle';
                      const label =
                        el.placeholder_type === 'ctrTitle' || el.placeholder_type === 'title'
                          ? zh
                            ? '标题'
                            : 'Title'
                          : el.placeholder_type === 'subTitle'
                            ? zh
                              ? '副标题'
                              : 'Subtitle'
                            : el.placeholder_type === 'body'
                              ? zh
                                ? `正文段落 #${el.p_idx + 1}`
                                : `Body #${el.p_idx + 1}`
                              : el.shape_name || (zh ? `文本框 #${el.p_idx + 1}` : `Text #${el.p_idx + 1}`);
                      return (
                        <div
                          key={el.target_id}
                          className={cn(
                            'rounded-lg border bg-background p-2.5 shadow-xs transition-colors',
                            dirty ? 'border-amber-500/45' : 'border-border/70 focus-within:border-ring focus-within:ring-ring/40 focus-within:ring-[2px]',
                          )}
                        >
                          <div className="mb-1.5 flex items-center justify-between gap-1.5 text-[10px]">
                            <span className="font-medium text-muted-foreground">{label}</span>
                            <div className="flex items-center gap-1.5">
                              {!el.editable ? (
                                <span className="inline-flex items-center gap-0.5 rounded bg-muted px-1.5 py-0.5 text-[9.5px] text-muted-foreground">
                                  <Lock className="size-2.5" />
                                  {zh ? '保留复杂排版' : 'Protected'}
                                </span>
                              ) : dirty ? (
                                <>
                                  <span className="inline-flex items-center gap-1 text-[9.5px] font-medium text-amber-600 dark:text-amber-300">
                                    <span className="size-1.5 rounded-full bg-amber-500" />
                                    {zh ? '已修改' : 'Modified'}
                                  </span>
                                  <button
                                    type="button"
                                    onClick={() =>
                                      setDraftTexts((prev) => {
                                        const next = { ...prev };
                                        delete next[el.target_id];
                                        return next;
                                      })
                                    }
                                    className="inline-flex cursor-pointer items-center gap-0.5 rounded px-1 py-0.5 text-[9.5px] text-muted-foreground hover:bg-muted hover:text-foreground"
                                    title={zh ? '还原此项' : 'Revert block'}
                                  >
                                    <RotateCcw className="size-2.5" />
                                    {zh ? '还原' : 'Revert'}
                                  </button>
                                </>
                              ) : null}
                            </div>
                          </div>
                          {el.editable ? (
                            <textarea
                              rows={estimateParagraphRows(val, isTitle ? 'h1' : 'body')}
                              disabled={savingPatch}
                              value={val}
                              onChange={(e) =>
                                setDraftTexts((prev) => ({
                                  ...prev,
                                  [el.target_id]: e.target.value.replace(/[\r\n]+/g, ' '),
                                }))
                              }
                              className={cn(
                                'w-full resize-none bg-transparent outline-none disabled:opacity-60',
                                isTitle ? 'text-sm font-semibold leading-snug text-foreground' : 'text-[12.5px] leading-relaxed text-foreground',
                              )}
                            />
                          ) : (
                            <p className="text-[12px] leading-relaxed text-muted-foreground">{el.text || '—'}</p>
                          )}
                        </div>
                      );
                    })}
                  </div>

                  {/* Speaker Notes Section */}
                  {activeSlide.notes && (() => {
                    const noteVal =
                      activeSlide.notes.target_id in draftNotes
                        ? draftNotes[activeSlide.notes.target_id]
                        : activeSlide.notes.text;
                    const noteDirty = noteVal !== activeSlide.notes.text;
                    return (
                      <div className="rounded-lg border border-border/70 bg-muted/15 p-2.5">
                        <div className="mb-1.5 flex items-center justify-between text-[10px]">
                          <span className="inline-flex items-center gap-1 font-medium text-muted-foreground">
                            <StickyNote className="size-3" />
                            {zh ? '演讲者备注' : 'Speaker Notes'}
                          </span>
                          <div className="flex items-center gap-1.5">
                            {!activeSlide.notes.editable ? (
                              <span className="inline-flex items-center gap-0.5 text-[9.5px] text-muted-foreground">
                                <Lock className="size-2.5" />
                                {zh ? '只读' : 'Read-only'}
                              </span>
                            ) : noteDirty ? (
                              <button
                                type="button"
                                onClick={() =>
                                  setDraftNotes((prev) => {
                                    const next = { ...prev };
                                    delete next[activeSlide.notes!.target_id];
                                    return next;
                                  })
                                }
                                className="inline-flex cursor-pointer items-center gap-0.5 rounded px-1 py-0.5 text-[9.5px] text-muted-foreground hover:bg-muted hover:text-foreground"
                              >
                                <RotateCcw className="size-2.5" />
                                {zh ? '还原' : 'Revert'}
                              </button>
                            ) : null}
                          </div>
                        </div>
                        <textarea
                          rows={4}
                          disabled={!activeSlide.notes.editable || savingPatch}
                          value={noteVal}
                          placeholder={zh ? '输入本页演讲者备注…' : 'Add speaker notes for this slide…'}
                          onChange={(e) =>
                            setDraftNotes((prev) => ({
                              ...prev,
                              [activeSlide.notes!.target_id]: e.target.value,
                            }))
                          }
                          className="w-full resize-y rounded-md border border-input bg-background px-2.5 py-2 text-[12px] leading-relaxed outline-none focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[2px] disabled:opacity-60"
                        />
                      </div>
                    );
                  })()}
                </>
              );
            })() : editModel?.model.format === 'docx' ? (
              /* Paper-like Professional Document Editor Canvas */
              <div className="mx-auto w-full max-w-3xl rounded-xl border border-border/70 bg-card px-6 py-7 shadow-xs sm:px-10 sm:py-9">
                <div className="mb-6 flex items-center justify-between border-b border-border/50 pb-3 text-[11px] text-muted-foreground">
                  <span className="truncate font-medium text-foreground">{descriptor.filename}</span>
                  <span className="shrink-0 font-mono text-[10px] tabular-nums">
                    {editModel.model.paragraphs.length} {zh ? '段落' : 'paragraphs'}
                  </span>
                </div>
                <div className="space-y-2">
                  {editModel.model.paragraphs.map((p) => {
                    const val = p.target_id in draftTexts ? draftTexts[p.target_id] : p.text;
                    const dirty = val !== p.text;
                    const variant = classifyDocxParagraphVariant(p.style);
                    const typographyClass =
                      variant === 'title'
                        ? 'text-2xl font-bold tracking-tight leading-snug'
                        : variant === 'h1'
                          ? 'text-xl font-semibold tracking-tight leading-snug'
                          : variant === 'h2'
                            ? 'text-lg font-semibold leading-snug'
                            : variant === 'h3'
                              ? 'text-[15px] font-semibold leading-snug'
                              : variant === 'quote'
                                ? 'text-[13.5px] italic leading-7 text-muted-foreground'
                                : 'text-[13.5px] leading-7';
                    return (
                      <div
                        key={p.target_id}
                        className={cn(
                          'group relative rounded-lg px-3 py-1.5 transition-colors',
                          variant === 'list' && 'pl-7',
                          variant === 'quote' && 'border-l-2 border-border pl-4',
                          p.editable
                            ? dirty
                              ? 'bg-primary/[0.04] ring-1 ring-amber-500/40'
                              : 'hover:bg-muted/35 focus-within:bg-background focus-within:ring-1 focus-within:ring-ring'
                            : 'hover:bg-muted/20',
                        )}
                      >
                        {variant === 'list' && (
                          <span aria-hidden="true" className="pointer-events-none absolute top-2.5 left-3 text-muted-foreground">
                            •
                          </span>
                        )}
                        <div
                          className={cn(
                            'mb-0.5 flex items-center justify-between gap-2 text-[9.5px] transition-opacity',
                            dirty ? 'opacity-100' : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100',
                          )}
                        >
                          <span className="font-mono text-muted-foreground/80">
                            {p.style || 'Normal'} · ¶{p.p_idx + 1}
                          </span>
                          <div className="flex items-center gap-1.5">
                            {!p.editable ? (
                              <span
                                className="inline-flex items-center gap-0.5 rounded bg-muted px-1.5 py-0.2 text-muted-foreground"
                                title={p.readonly_reason || undefined}
                              >
                                <Lock className="size-2.5" />
                                {zh ? '保留复杂格式 · 只读' : 'Protected formatting'}
                              </span>
                            ) : dirty ? (
                              <>
                                <span className="inline-flex items-center gap-1 font-medium text-amber-600 dark:text-amber-300">
                                  <span className="size-1.5 rounded-full bg-amber-500" />
                                  {zh ? '已修改' : 'Edited'}
                                </span>
                                <button
                                  type="button"
                                  onClick={() =>
                                    setDraftTexts((prev) => {
                                      const next = { ...prev };
                                      delete next[p.target_id];
                                      return next;
                                    })
                                  }
                                  className="inline-flex cursor-pointer items-center gap-0.5 rounded px-1 py-0.2 text-muted-foreground hover:bg-muted hover:text-foreground"
                                >
                                  <RotateCcw className="size-2.5" />
                                  {zh ? '还原' : 'Revert'}
                                </button>
                              </>
                            ) : null}
                          </div>
                        </div>
                        {p.editable ? (
                          <textarea
                            rows={estimateParagraphRows(val, variant)}
                            disabled={savingPatch}
                            value={val}
                            onChange={(e) =>
                              setDraftTexts((prev) => ({
                                ...prev,
                                [p.target_id]: e.target.value.replace(/[\r\n]+/g, ' '),
                              }))
                            }
                            className={cn(
                              'w-full resize-none bg-transparent text-foreground outline-none disabled:opacity-60',
                              typographyClass,
                            )}
                          />
                        ) : (
                          <p className={cn('whitespace-pre-wrap text-foreground/80', typographyClass)}>{p.text || ' '}</p>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : null}
          </div>

          {/* Subtle Status Footer */}
          <div className="flex shrink-0 items-center justify-between gap-2 border-t border-border/60 bg-muted/20 px-3 py-1.5 text-[10px] text-muted-foreground">
            <span>{zh ? '保留原文档样式 · 乐观锁 CAS 安全写回' : 'Style-preserving · CAS governed save'}</span>
            <span className="font-mono">⌘S {zh ? '保存' : 'Save'}</span>
          </div>
        </section>
        );
      })()}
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

// ── 8. Large Text / Log / JSON Server-Windowed Reader (O(1) DOM RAM) ─────────

export function LargeTextWindowViewer({
  windowUrl,
  searchUrl,
  totalBytes,
  csrfToken,
  scopeKey,
  zh,
  structureValidated,
  degradedReason,
}: {
  windowUrl: string;
  searchUrl?: string | null;
  totalBytes: number;
  csrfToken?: string;
  scopeKey: string;
  zh: boolean;
  structureValidated?: boolean | null;
  degradedReason?: string | null;
}) {
  const WINDOW_SIZE = 64 * 1024;
  const [win, setWin] = useState<TextWindowPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [wrap, setWrap] = useState(true);
  const [query, setQuery] = useState('');
  const [caseSensitive, setCaseSensitive] = useState(true);
  const [searching, setSearching] = useState(false);
  const [matches, setMatches] = useState<SearchMatchItem[]>([]);
  const [matchesCapped, setMatchesCapped] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [searchCursor, setSearchCursor] = useState<number>(0);
  const [searchEof, setSearchEof] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const reqSeqRef = useRef(0);
  const searchSeqRef = useRef(0);
  const activeSearchSigRef = useRef<string>('');
  const scopeRef = useRef(scopeKey);
  scopeRef.current = scopeKey;

  const loadWindow = useCallback(
    async (mode: 'head' | 'tail' | 'window', offset = 0) => {
      const seq = ++reqSeqRef.current;
      const expectedScope = scopeKey;
      setLoading(true);
      setError(null);
      const res = await fetchTextWindow(windowUrl, { mode, offset, limit: WINDOW_SIZE });
      if (reqSeqRef.current !== seq || scopeRef.current !== expectedScope) return;
      setLoading(false);
      if (!res.ok) {
        setError(res.error || 'text-window-failed');
        return;
      }
      setWin(res.data);
    },
    [windowUrl, scopeKey],
  );

  useEffect(() => {
    searchSeqRef.current += 1;
    activeSearchSigRef.current = '';
    setWin(null);
    setError(null);
    setSearching(false);
    setHasSearched(false);
    setMatches([]);
    setMatchesCapped(false);
    setSearchCursor(0);
    setSearchEof(false);
    setSearchError(null);
    void loadWindow('head', 0);
  }, [scopeKey, loadWindow]);

  const runSearch = useCallback(
    async (startOffset: number, append: boolean) => {
      const qTrim = query.trim();
      if (!searchUrl || !qTrim) return;
      const sig = `${caseSensitive ? 'cs' : 'ci'}:${qTrim}`;
      const effectiveOffset = append && activeSearchSigRef.current === sig ? startOffset : 0;
      const effectiveAppend = append && activeSearchSigRef.current === sig;
      activeSearchSigRef.current = sig;
      const mySeq = ++searchSeqRef.current;
      setSearching(true);
      setHasSearched(true);
      setSearchError(null);
      const expectedScope = scopeKey;
      const res = await searchTextByUrl(
        searchUrl,
        { query: qTrim, offset: effectiveOffset, case_sensitive: caseSensitive, max_matches: 50, scan_budget_bytes: 16 * 1024 * 1024 },
        csrfToken,
      );
      if (searchSeqRef.current !== mySeq || scopeRef.current !== expectedScope) return;
      setSearching(false);
      if (!res.ok) {
        setSearchError(res.error || 'search-failed');
        return;
      }
      setMatches((prev) => {
        if (!effectiveAppend) {
          setMatchesCapped(res.data.matches.length > 500);
          return res.data.matches.slice(0, 500);
        }
        // Rolling 500-match window: preserve 100% of newly scanned matches while dropping oldest hits (P1-18)
        const merged = [...prev, ...res.data.matches];
        if (merged.length > 500) {
          setMatchesCapped(true);
          return merged.slice(-500);
        }
        return merged;
      });
      setSearchCursor(res.data.next_offset);
      setSearchEof(res.data.eof);
    },
    [searchUrl, query, caseSensitive, scopeKey, csrfToken],
  );

  const pct = win && totalBytes > 0 ? Math.round((win.start_byte / totalBytes) * 100) : 0;

  return (
    <div data-testid="large-text-window-viewer" className="flex min-h-0 flex-1 flex-col bg-background">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/25 px-2.5 py-1.5 text-[11px]">
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge variant="outline" className="h-5 gap-1 font-mono text-[9.5px]">
            <Lock className="size-2.5" />
            {zh ? '大文件流式窗口只读' : 'Streamed Read-Only Window'}
          </Badge>
          {structureValidated === false && (
            <Badge variant="outline" className="h-5 border-amber-500/40 bg-amber-500/10 text-[9.5px] text-amber-700 dark:text-amber-300">
              {zh ? '超大 JSON（结构未全量校验）' : 'Large JSON (structure unvalidated)'}
            </Badge>
          )}
          {degradedReason === 'large-json-windowed-readonly' && structureValidated !== false && (
            <span className="font-mono text-[10px] text-amber-600 dark:text-amber-400">{degradedReason}</span>
          )}
          <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
            {win
              ? `${formatBytesCompact(win.start_byte)} – ${formatBytesCompact(win.end_byte)} / ${formatBytesCompact(win.total_bytes || totalBytes)}`
              : formatBytesCompact(totalBytes)}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1">
          <Button type="button" variant="outline" size="xs" className="h-6 px-2 text-[10px]" disabled={loading || Boolean(win?.bof)} onClick={() => void loadWindow('head', 0)}>
            {zh ? '开头' : 'Head'}
          </Button>
          <Button type="button" variant="outline" size="xs" className="h-6 px-1.5 text-[10px]" disabled={loading || Boolean(win?.bof)} onClick={() => void loadWindow('window', win?.prev_offset ?? 0)}>
            <ChevronLeft className="size-3" />
          </Button>
          <Button type="button" variant="outline" size="xs" className="h-6 px-1.5 text-[10px]" disabled={loading || Boolean(win?.eof)} onClick={() => void loadWindow('window', win?.next_offset ?? 0)}>
            <ChevronRight className="size-3" />
          </Button>
          <Button type="button" variant="outline" size="xs" className="h-6 px-2 text-[10px]" disabled={loading || Boolean(win?.eof)} onClick={() => void loadWindow('tail', 0)}>
            {zh ? '末尾' : 'Tail'}
          </Button>
          <Button type="button" variant={wrap ? 'secondary' : 'outline'} size="xs" className="h-6 px-2 text-[10px]" onClick={() => setWrap((w) => !w)}>
            {zh ? '换行' : 'Wrap'}
          </Button>
        </div>
      </div>

      {/* Byte-offset scrubber + POST literal search bar */}
      <div className="flex shrink-0 flex-wrap items-center gap-2 border-b bg-muted/15 px-2.5 py-1.5 text-[10.5px]">
        <div className="flex min-w-36 flex-1 items-center gap-2">
          <input
            type="range"
            min={0}
            max={Math.max(0, totalBytes - WINDOW_SIZE)}
            step={Math.max(1024, Math.floor(totalBytes / 200))}
            value={Math.min(win?.start_byte ?? 0, Math.max(0, totalBytes - WINDOW_SIZE))}
            onChange={(e) => void loadWindow('window', Number(e.target.value))}
            className="h-1.5 flex-1 accent-primary"
          />
          <span className="w-9 text-right font-mono text-[10px] tabular-nums text-muted-foreground">{pct}%</span>
        </div>

        {searchUrl && (
          <form
            className="flex flex-wrap items-center gap-1"
            onSubmit={(e) => {
              e.preventDefault();
              void runSearch(0, false);
            }}
          >
            <input
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setHasSearched(false);
                setSearchCursor(0);
                setSearchEof(false);
              }}
              placeholder={zh ? '流式检索（字面量）…' : 'Search literal…'}
              className="h-6 w-40 rounded border bg-background px-2 text-[11px] outline-none focus:border-primary"
            />
            <Button
              type="button"
              variant={caseSensitive ? 'secondary' : 'outline'}
              size="xs"
              className="h-6 px-1.5 font-mono text-[9.5px]"
              onClick={() => {
                setCaseSensitive((c) => !c);
                setHasSearched(false);
                setSearchCursor(0);
                setSearchEof(false);
              }}
              title={zh ? '区分大小写（关闭仅支持 ASCII 折叠）' : 'Case sensitive (off = ASCII fold)'}
            >
              Aa
            </Button>
            <Button type="submit" variant="outline" size="xs" className="h-6 gap-1 px-2 text-[10px]" disabled={searching || !query.trim()}>
              {searching ? <Loader2 className="size-2.5 animate-spin" /> : <Search className="size-2.5" />}
              {zh ? '检索' : 'Find'}
            </Button>
            {hasSearched && !searchEof && (
              <Button type="button" variant="ghost" size="xs" className="h-6 px-2 text-[10px]" disabled={searching} onClick={() => void runSearch(searchCursor, true)}>
                {matchesCapped
                  ? zh
                    ? '下一批 16 MB'
                    : 'Next +16 MB batch'
                  : zh
                    ? '继续扫 16 MB'
                    : 'Scan +16 MB'}
              </Button>
            )}
          </form>
        )}
      </div>

      {searchError && (
        <div className="shrink-0 border-b bg-destructive/10 px-3 py-1 text-[10.5px] text-destructive">{searchError}</div>
      )}

      {matches.length > 0 && (
        <div className="max-h-28 shrink-0 overflow-auto border-b bg-muted/10 px-2.5 py-1">
          <div className="mb-1 text-[10px] text-muted-foreground">
            {zh
              ? `命中 ${matches.length} 条${matchesCapped ? '（已达显示上限 500）' : ''}${searchEof ? '（已扫至末尾）' : '（未到末尾，可继续扫描）'}`
              : `${matches.length} match(es)${matchesCapped ? ' (display cap 500)' : ''}${searchEof ? ' (EOF)' : ' (more)'}`}
          </div>
          <div className="space-y-0.5">
            {matches.map((m, idx) => (
              <button
                key={`${m.byte_offset}-${idx}`}
                type="button"
                onClick={() => void loadWindow('window', Math.max(0, m.byte_offset - 256))}
                className="flex w-full cursor-pointer items-center gap-2 rounded px-1.5 py-0.5 text-left font-mono text-[10px] hover:bg-muted"
              >
                <span className="shrink-0 text-primary tabular-nums">@{formatBytesCompact(m.byte_offset)}</span>
                <span className="truncate text-muted-foreground">{m.snippet}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="min-h-0 flex-1 overflow-auto bg-background p-3">
        {loading && !win ? (
          <div className="flex h-full items-center justify-center gap-2 text-xs text-muted-foreground">
            <Loader2 className="size-4 animate-spin" />
            {zh ? '加载窗口切片…' : 'Loading window slice…'}
          </div>
        ) : error ? (
          <div className="flex h-full items-center justify-center text-xs text-destructive">{error}</div>
        ) : (
          <pre className={cn('font-mono text-[11.5px] leading-relaxed text-foreground', wrap ? 'whitespace-pre-wrap break-all' : 'whitespace-pre')}>
            {win?.text ?? ''}
          </pre>
        )}
      </div>
    </div>
  );
}
