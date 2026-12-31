import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  Grid2x2,
  Maximize2,
  Pause,
  PictureInPicture2,
  Play,
  RotateCcw,
  RotateCw,
  Volume2,
  VolumeX,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import { resolveWatermarkMediaContainment } from '@/lib/preview/watermarkContainment';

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

// ── Image & Media Viewers ───────────────────────────────────────────────────

export const VERONICA_CHECKERBOARD_STYLE: React.CSSProperties = {
  backgroundImage:
    'linear-gradient(45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(-45deg, rgba(128,128,128,0.12) 25%, transparent 25%), linear-gradient(45deg, transparent 75%, rgba(128,128,128,0.12) 75%), linear-gradient(-45deg, transparent 75%, rgba(128,128,128,0.12) 75%)',
  backgroundSize: '16px 16px',
  backgroundPosition: '0 0, 0 8px, 8px -8px, -8px 0px',
};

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
        style={checkerboard ? VERONICA_CHECKERBOARD_STYLE : undefined}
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
      // Deliberately omit AbortSignal on short request; sequence/scope guards discard stale responses cleanly.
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
      <div
        data-checkerboard="true"
        className="flex min-h-0 flex-1 flex-col items-center justify-center bg-muted/20 p-6 text-center dark:bg-zinc-950"
        style={VERONICA_CHECKERBOARD_STYLE}
      >
        <div className="flex flex-col items-center gap-2 rounded-xl border border-border/80 bg-card/95 px-6 py-5 shadow-md backdrop-blur-xs">
          <AlertTriangle className="size-7 text-amber-500" />
          <div className="text-xs font-medium">
            {zh ? '当前媒体编解码器不支持浏览器原生播放，请受权下载观看。' : 'Codec not directly playable in browser. Please download.'}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div ref={playerRootRef} data-testid="pro-media-player" className="flex min-h-0 flex-1 flex-col bg-muted/10">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/20 px-2.5 py-1 text-[10.5px]">
        <div className="flex flex-wrap items-center gap-1.5 font-mono text-[10px] text-muted-foreground">
          <FileTypeIcon format={kind} filename={filename} className="size-3.5 shrink-0" />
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
      <div
        data-testid="media-checkerboard-stage"
        data-checkerboard="true"
        className="flex min-h-0 flex-1 flex-col items-center justify-center bg-muted/20 p-5 dark:bg-zinc-950"
        style={VERONICA_CHECKERBOARD_STYLE}
      >
        {kind === 'video' ? (
          <div className="flex max-h-full max-w-full flex-col items-center gap-2">
            <video
              key={scopeKey}
              ref={(el) => {
                mediaRef.current = el;
              }}
              src={src}
              poster={posterUrl || undefined}
              controls={resolveWatermarkMediaContainment(enforcedWatermark).videoControls}
              controlsList={resolveWatermarkMediaContainment(enforcedWatermark).videoControlsList}
              disablePictureInPicture={resolveWatermarkMediaContainment(enforcedWatermark).disablePictureInPicture}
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
              className={cn(
                'max-h-[calc(100%-3rem)] max-w-full rounded-lg bg-black shadow-lg ring-1 ring-black/15 dark:ring-white/15',
                enforcedWatermark && 'cursor-pointer',
              )}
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
          <div className="w-full max-w-lg space-y-3 rounded-xl border border-border/80 bg-card/95 p-5 shadow-md backdrop-blur-xs">
            <div className="flex items-center gap-2 text-xs font-medium">
              <FileTypeIcon format="audio" filename={filename} className="size-4 shrink-0" />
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
