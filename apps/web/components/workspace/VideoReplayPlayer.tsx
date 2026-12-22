'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronDown,
  FastForward,
  Film,
  Pause,
  Play,
  ShieldCheck,
  SkipBack,
  SkipForward,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import {
  classifyActivitySurface,
  formatReplayChapterTitle,
  isOverlaySurface,
  type ActivitySurface,
  type ReplaySpeed,
} from '@/lib/workspace/visualSession';
import { ActivityStageOverlay, type ActivityOverlayData } from './ActivityStageOverlay';

export interface ReplayVideoSegment {
  kind: 'video';
  recording_id: string;
  slot?: string;
  surface?: string;
  start_ms: number;
  duration_ms: number;
  media_url: string;
  mime_type: string;
  codec?: string;
  width?: number;
  height?: number;
  size_bytes?: number;
  complete?: boolean;
  stop_reason?: string;
}

export interface ReplayGapSegment {
  kind: 'gap';
  start_ms: number;
  duration_ms: number;
  reason: 'human_control' | string;
}

export type ReplaySegment = ReplayVideoSegment | ReplayGapSegment;

export interface ReplayChapter {
  event_id: string;
  seq: number;
  recording_id: string;
  offset_ms: number;
  end_offset_ms?: number;
  local_offset_ms: number;
  kind: string;
  surface?: ActivitySurface;
  tool_name?: string;
  status?: 'running' | 'completed' | 'failed';
  label: string;
  asset_id?: string;
  command?: string;
  code?: string;
  path?: string;
  url?: string;
  stdout?: string;
  stderr?: string;
  exit_code?: number | null;
}

export interface ComputerReplayManifest {
  version: number;
  session_id: string;
  mode: 'video' | 'event_timeline' | 'step_only';
  duration_ms: number;
  has_pending_recording?: boolean;
  pending_recording_states?: string[];
  segments: ReplaySegment[];
  chapters: ReplayChapter[];
}

export interface VideoReplayPlayerProps {
  manifest: ComputerReplayManifest;
  onReturnToLive: () => void;
  onOpenFile?: (path: string) => void;
  initialOffsetMs?: number;
  /** Start playing immediately when mounted (e.g., user clicked Play from Live view). */
  autoPlay?: boolean;
  /** Inherit the selected replay speed from the outer scrubber bar. */
  initialSpeed?: ReplaySpeed;
}

function resolveChapterSurface(ch: ReplayChapter): ActivitySurface {
  if (ch.surface) return ch.surface;
  return classifyActivitySurface(ch.tool_name, ch.kind);
}

function surfaceDotClass(surface: ActivitySurface): string {
  switch (surface) {
    case 'shell':
      return 'bg-emerald-400';
    case 'code':
      return 'bg-violet-400';
    case 'file':
      return 'bg-amber-400';
    case 'browser':
      return 'bg-sky-400';
    default:
      return 'bg-zinc-400';
  }
}

function surfaceBandClass(surface: ActivitySurface): string {
  switch (surface) {
    case 'shell':
      return 'bg-emerald-500/45';
    case 'code':
      return 'bg-violet-500/45';
    case 'file':
      return 'bg-amber-500/45';
    case 'browser':
      return 'bg-sky-500/35';
    default:
      return 'bg-zinc-500/25';
  }
}

function formatClock(ms: number): string {
  const totalSec = Math.max(0, Math.floor(ms / 1000));
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

function findActiveChapter(chapters: readonly ReplayChapter[], positionMs: number): ReplayChapter | null {
  if (chapters.length === 0) return null;
  let lo = 0;
  let hi = chapters.length - 1;
  let ans = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (chapters[mid].offset_ms <= positionMs + 150) {
      ans = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  return ans >= 0 ? chapters[ans] : chapters[0];
}

function findSegmentIndexForMs(segments: readonly ReplaySegment[], targetMs: number): number {
  if (segments.length === 0) return 0;
  for (let i = 0; i < segments.length; i += 1) {
    const s = segments[i];
    const isLast = i === segments.length - 1;
    if (targetMs >= s.start_ms && (targetMs < s.start_ms + s.duration_ms || isLast)) {
      return i;
    }
  }
  return segments.length - 1;
}

export function VideoReplayPlayer({
  manifest,
  onReturnToLive,
  onOpenFile,
  initialOffsetMs = 0,
  autoPlay = false,
  initialSpeed = 1,
}: VideoReplayPlayerProps) {
  const { locale, t } = useI18n();
  const isZh = locale === 'zh-CN';
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const initialSegIdx = findSegmentIndexForMs(manifest.segments, initialOffsetMs);
  const initialSeg = manifest.segments[initialSegIdx] ?? manifest.segments[0] ?? null;
  const pendingSeekRef = useRef<{ localSec: number; autoPlay: boolean } | null>(
    autoPlay || initialOffsetMs > 0
      ? {
          localSec:
            initialSeg && initialSeg.kind === 'video'
              ? Math.max(0, (initialOffsetMs - initialSeg.start_ms) / 1000)
              : 0,
          autoPlay: Boolean(autoPlay),
        }
      : null,
  );
  const speedRef = useRef<ReplaySpeed>(initialSpeed);
  const manifestSegmentsRef = useRef<ReplaySegment[]>(manifest.segments);
  manifestSegmentsRef.current = manifest.segments;

  const [segIdx, setSegIdx] = useState<number>(initialSegIdx);
  const [positionMs, setPositionMs] = useState<number>(initialOffsetMs);
  const [playing, setPlaying] = useState<boolean>(Boolean(autoPlay));
  const [buffering, setBuffering] = useState<boolean>(Boolean(autoPlay));
  const [speed, setSpeed] = useState<ReplaySpeed>(initialSpeed);
  const [showChapters, setShowChapters] = useState<boolean>(false);
  const [videoErr, setVideoErr] = useState<string | null>(null);

  const totalDurationMs = Math.max(1, manifest.duration_ms || 1);
  const activeSeg = manifest.segments[segIdx] ?? manifest.segments[0] ?? null;
  const activeVideoKey = activeSeg?.kind === 'video' ? activeSeg.recording_id : null;
  const activeSegStartMs = activeSeg?.start_ms ?? 0;
  const activeSegDurationMs = activeSeg?.duration_ms ?? 0;

  const activeChapter = useMemo(
    () => findActiveChapter(manifest.chapters, positionMs),
    [manifest.chapters, positionMs],
  );

  const activeChapterSurface: ActivitySurface = activeChapter ? resolveChapterSurface(activeChapter) : 'browser';
  const activeChapterTitle = activeChapter
    ? formatReplayChapterTitle(activeChapter, locale)
    : isZh
      ? '任务连续录屏回放'
      : 'Continuous Task Recording';

  // Smoothly activate the translucent Shell / Code / File stage overlay only while the playback
  // cursor is inside a non-browser chapter's active window (gracefully fading back to full Chrome video after).
  const activeOverlayData = useMemo<ActivityOverlayData | null>(() => {
    if (!activeSeg || activeSeg.kind !== 'video' || !activeChapter) return null;
    const surface = resolveChapterSurface(activeChapter);
    if (!isOverlaySurface(surface)) return null;
    const startMs = activeChapter.offset_ms;
    const endMs = activeChapter.end_offset_ms ?? startMs + 2200;
    const curIdx = manifest.chapters.findIndex((c) => c.event_id === activeChapter.event_id);
    const nextCh = curIdx >= 0 && curIdx + 1 < manifest.chapters.length ? manifest.chapters[curIdx + 1] : null;
    const holdLimit = nextCh ? Math.min(endMs + 900, nextCh.offset_ms) : endMs + 1400;
    if (positionMs < startMs - 150 || positionMs > holdLimit) return null;
    return {
      id: activeChapter.event_id,
      surface,
      title: formatReplayChapterTitle(activeChapter, locale),
      status: activeChapter.status ?? 'completed',
      command: activeChapter.command,
      code: activeChapter.code,
      path: activeChapter.path,
      stdout: activeChapter.stdout,
      stderr: activeChapter.stderr,
      exitCode: activeChapter.exit_code,
      timeLabel: `${formatClock(startMs)} → ${formatClock(endMs)}`,
    };
  }, [activeSeg, activeChapter, manifest.chapters, positionMs, locale]);

  // Apply playbackRate whenever speed or segment changes
  useEffect(() => {
    speedRef.current = speed;
    const v = videoRef.current;
    if (v) v.playbackRate = speed;
  }, [speed, segIdx]);

  // Synchronize global scrubber position strictly from video.currentTime (single master clock)
  useEffect(() => {
    const v = videoRef.current;
    if (!v || !activeVideoKey) return;
    let rafId = 0;
    let cancelled = false;

    const syncFromVideo = () => {
      if (cancelled) return;
      const localMs = Math.max(0, Math.round((v.currentTime || 0) * 1000));
      setPositionMs(Math.min(totalDurationMs, activeSegStartMs + localMs));
    };

    const flushPendingSeekAndPlay = () => {
      const pending = pendingSeekRef.current;
      if (!pending) return;
      pendingSeekRef.current = null;
      const maxSec =
        Number.isFinite(v.duration) && v.duration > 0 ? v.duration : activeSegDurationMs / 1000;
      if (pending.localSec > 0.01) {
        v.currentTime = Math.max(0, Math.min(pending.localSec, maxSec));
      }
      if (pending.autoPlay) {
        setPlaying(true);
        void v.play().catch(() => {
          if (!cancelled) {
            setPlaying(false);
            setBuffering(false);
          }
        });
      }
    };

    const onTimeUpdate = () => syncFromVideo();
    const onSeeked = () => syncFromVideo();
    const onPlay = () => setPlaying(true);
    const onPlaying = () => {
      setPlaying(true);
      setBuffering(false);
    };
    const onWaiting = () => {
      if (!v.paused) setBuffering(true);
    };
    const onCanPlay = () => {
      setBuffering(false);
      flushPendingSeekAndPlay();
    };
    const onPause = () => {
      setPlaying(false);
      setBuffering(false);
    };
    const onEnded = () => {
      setBuffering(false);
      const segs = manifestSegmentsRef.current;
      const nextIdx = segIdx + 1;
      if (nextIdx < segs.length) {
        setSegIdx(nextIdx);
        const nextSeg = segs[nextIdx];
        if (nextSeg && nextSeg.kind === 'video') {
          pendingSeekRef.current = { localSec: 0, autoPlay: true };
        }
      } else {
        setPlaying(false);
        setPositionMs(totalDurationMs);
      }
    };
    const onLoadedMetadata = () => {
      setVideoErr(null);
      v.playbackRate = speedRef.current;
      flushPendingSeekAndPlay();
    };
    const onError = () => {
      setVideoErr(isZh ? '视频片段加载失败，请重试或切换时间线查看' : 'Failed to load video segment');
      setPlaying(false);
      setBuffering(false);
    };

    v.addEventListener('timeupdate', onTimeUpdate);
    v.addEventListener('seeked', onSeeked);
    v.addEventListener('play', onPlay);
    v.addEventListener('playing', onPlaying);
    v.addEventListener('waiting', onWaiting);
    v.addEventListener('canplay', onCanPlay);
    v.addEventListener('pause', onPause);
    v.addEventListener('ended', onEnded);
    v.addEventListener('loadedmetadata', onLoadedMetadata);
    v.addEventListener('error', onError);

    // Trigger immediate playback if requested on mount or segment switch (do not wait for a second click)
    v.playbackRate = speedRef.current;
    if (pendingSeekRef.current) {
      if (v.readyState >= 1) {
        flushPendingSeekAndPlay();
      } else if (pendingSeekRef.current.autoPlay && pendingSeekRef.current.localSec <= 0.01) {
        pendingSeekRef.current = null;
        setPlaying(true);
        setBuffering(true);
        void v.play().catch(() => {
          if (!cancelled) {
            setPlaying(false);
            setBuffering(false);
          }
        });
      }
    }

    // Use requestVideoFrameCallback when available for smooth frame-accurate scrubber sync
    const vWithRvfc = v as unknown as {
      requestVideoFrameCallback?: (cb: () => void) => number;
      cancelVideoFrameCallback?: (id: number) => void;
    };
    const rvfc = typeof vWithRvfc.requestVideoFrameCallback === 'function' ? vWithRvfc.requestVideoFrameCallback : null;
    const cancelRvfc =
      typeof vWithRvfc.cancelVideoFrameCallback === 'function' ? vWithRvfc.cancelVideoFrameCallback : null;

    const scheduleFrame = () => {
      if (cancelled || !rvfc) return;
      rafId = rvfc.call(v, () => {
        syncFromVideo();
        scheduleFrame();
      });
    };
    if (rvfc) scheduleFrame();

    return () => {
      cancelled = true;
      if (rafId && cancelRvfc) cancelRvfc.call(v, rafId);
      v.removeEventListener('timeupdate', onTimeUpdate);
      v.removeEventListener('seeked', onSeeked);
      v.removeEventListener('play', onPlay);
      v.removeEventListener('playing', onPlaying);
      v.removeEventListener('waiting', onWaiting);
      v.removeEventListener('canplay', onCanPlay);
      v.removeEventListener('pause', onPause);
      v.removeEventListener('ended', onEnded);
      v.removeEventListener('loadedmetadata', onLoadedMetadata);
      v.removeEventListener('error', onError);
    };
  }, [activeVideoKey, activeSegStartMs, activeSegDurationMs, segIdx, totalDurationMs, isZh]);

  const seekToGlobalMs = useCallback(
    (targetMs: number, keepPlaying?: boolean) => {
      const clamped = Math.max(0, Math.min(targetMs, totalDurationMs));
      const foundIdx = findSegmentIndexForMs(manifest.segments, clamped);
      const targetSeg = manifest.segments[foundIdx];
      if (!targetSeg) return;
      setPositionMs(clamped);

      if (targetSeg.kind === 'gap') {
        setSegIdx(foundIdx);
        setPlaying(false);
        return;
      }

      const localSec = Math.max(0, (clamped - targetSeg.start_ms) / 1000);
      const shouldPlay = keepPlaying ?? playing;
      if (foundIdx === segIdx && videoRef.current && videoRef.current.readyState >= 1) {
        videoRef.current.currentTime = localSec;
        if (shouldPlay) {
          void videoRef.current.play().catch(() => setPlaying(false));
        }
      } else {
        pendingSeekRef.current = { localSec, autoPlay: shouldPlay };
        setSegIdx(foundIdx);
      }
    },
    [manifest.segments, totalDurationMs, segIdx, playing],
  );

  const handleTogglePlay = () => {
    if (!activeSeg) return;
    if (activeSeg.kind === 'gap') {
      // Skip privacy gap directly to next video segment
      const nextVideoIdx = manifest.segments.findIndex((s, i) => i > segIdx && s.kind === 'video');
      if (nextVideoIdx >= 0) {
        pendingSeekRef.current = { localSec: 0, autoPlay: true };
        setSegIdx(nextVideoIdx);
      }
      return;
    }
    const v = videoRef.current;
    if (!v) return;
    if (playing) {
      pendingSeekRef.current = null;
      setBuffering(false);
      v.pause();
    } else {
      if (positionMs >= totalDurationMs - 200) {
        seekToGlobalMs(0, true);
      } else {
        setPlaying(true);
        void v.play().catch(() => {
          setPlaying(false);
          setBuffering(false);
        });
      }
    }
  };

  const handleStepChapter = (delta: -1 | 1) => {
    if (manifest.chapters.length === 0) return;
    const curIdx = activeChapter
      ? manifest.chapters.findIndex((c) => c.event_id === activeChapter.event_id)
      : 0;
    const nextIdx = Math.max(0, Math.min(manifest.chapters.length - 1, curIdx + delta));
    const ch = manifest.chapters[nextIdx];
    if (ch) seekToGlobalMs(Math.max(0, ch.offset_ms - 300));
  };

  return (
    <div
      className="flex min-h-0 flex-1 flex-col overflow-hidden bg-zinc-950 text-zinc-100"
      data-testid="video-replay-player"
    >
      {/* Top Replay Header */}
      <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-900/85 px-3 py-1.5">
        <div className="flex min-w-0 items-center gap-1.5 text-[10.5px]">
          <Badge variant="warning" className="h-4 gap-1 px-1.5 text-[9px]">
            <Film className="size-2.5" />
            {t('workspace.computer.replayModeVideo')}
          </Badge>
          <span
            className={cn('size-1.5 shrink-0 rounded-full', surfaceDotClass(activeChapterSurface))}
            aria-hidden="true"
          />
          <span className="truncate font-medium text-zinc-100">{activeChapterTitle}</span>
        </div>
        <div className="flex shrink-0 items-center gap-1.5 font-mono text-[10px] text-zinc-400">
          {activeSeg?.kind === 'video' && activeSeg.width && activeSeg.height ? (
            <span>
              {activeSeg.width}×{activeSeg.height}
            </span>
          ) : null}
          <span>
            {formatClock(positionMs)} / {formatClock(totalDurationMs)}
          </span>
        </div>
      </div>

      {/* Main Video Stage or Privacy Gap Interstitial */}
      <div className="relative flex min-h-0 flex-1 items-center justify-center bg-black">
        {activeSeg?.kind === 'video' ? (
          <video
            key={activeSeg.recording_id}
            ref={videoRef}
            src={activeSeg.media_url}
            preload="auto"
            playsInline
            muted
            onClick={handleTogglePlay}
            className="h-full w-full cursor-pointer object-contain"
            data-testid="video-replay-element"
          />
        ) : activeSeg?.kind === 'gap' ? (
          <div className="flex max-w-xs flex-col items-center gap-2.5 rounded-xl border border-zinc-800 bg-zinc-900/90 p-5 text-center">
            <ShieldCheck className="size-6 text-amber-400" />
            <div className="text-xs font-medium text-zinc-100">
              {isZh ? '人工接管期间未录制' : 'Not Recorded During Human Takeover'}
            </div>
            <p className="text-[11px] leading-relaxed text-zinc-400">
              {isZh
                ? `为保护账号密码与验证隐私，${formatClock(activeSeg.start_ms)} — ${formatClock(activeSeg.start_ms + activeSeg.duration_ms)} 期间已自动停止录制。`
                : `Recording paused between ${formatClock(activeSeg.start_ms)} and ${formatClock(activeSeg.start_ms + activeSeg.duration_ms)} to protect user privacy.`}
            </p>
            <Button type="button" size="xs" variant="secondary" onClick={handleTogglePlay}>
              <FastForward className="size-3" />
              {isZh ? '跳过至下一段录屏' : 'Skip to Next Recording'}
            </Button>
          </div>
        ) : null}

        {buffering && !videoErr && (
          <div className="pointer-events-none absolute top-3 right-3 rounded-full border border-zinc-700/70 bg-zinc-950/80 px-2.5 py-0.5 text-[10px] text-zinc-300 backdrop-blur-sm">
            {isZh ? '缓冲中…' : 'Buffering…'}
          </div>
        )}

        {videoErr && (
          <div className="absolute inset-x-4 top-3 rounded-lg border border-rose-500/40 bg-rose-950/90 px-3 py-2 text-[11px] text-rose-100">
            {videoErr}
          </div>
        )}

        {/* Seamless Shell / Python / File Stage Overlay synchronized to video.currentTime */}
        <ActivityStageOverlay activity={activeOverlayData} mode="replay" onOpenFile={onOpenFile} />

        {/* Synced Chapter Overlay Pill (shown during Browser/Desktop segments when full overlay is not open) */}
        {activeSeg?.kind === 'video' && activeChapter && !activeOverlayData && (
          <div className="pointer-events-none absolute inset-x-3 bottom-3 z-10 flex justify-center">
            <div className="inline-flex max-w-[90%] items-center gap-1.5 rounded-full border border-zinc-700/70 bg-zinc-950/82 px-3 py-1 text-[11px] text-zinc-100 shadow-lg backdrop-blur-md">
              <span className={cn('size-1.5 shrink-0 rounded-full', surfaceDotClass(activeChapterSurface))} />
              <span className="font-mono text-[10px] text-sky-400">{formatClock(activeChapter.offset_ms)}</span>
              <span className="truncate">{activeChapterTitle}</span>
            </div>
          </div>
        )}
      </div>

      {/* Expandable Chapter List */}
      {showChapters && manifest.chapters.length > 0 && (
        <div className="max-h-44 shrink-0 overflow-y-auto border-t border-zinc-800 bg-zinc-900/95 p-1.5">
          {manifest.chapters.map((ch) => {
            const isActive = activeChapter?.event_id === ch.event_id;
            const chSurface = resolveChapterSurface(ch);
            const chTitle = formatReplayChapterTitle(ch, locale);
            return (
              <button
                key={`${ch.event_id}-${ch.offset_ms}`}
                type="button"
                onClick={() => {
                  seekToGlobalMs(isOverlaySurface(chSurface) ? ch.offset_ms : Math.max(0, ch.offset_ms - 200));
                  setShowChapters(false);
                }}
                className={cn(
                  'flex w-full cursor-pointer items-center justify-between gap-2 rounded-md px-2 py-1 text-left text-[11px] transition-colors',
                  isActive
                    ? 'bg-sky-500/15 font-medium text-sky-200'
                    : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                )}
              >
                <span className="flex min-w-0 items-center gap-1.5">
                  <span className={cn('size-1.5 shrink-0 rounded-full', surfaceDotClass(chSurface))} />
                  <span className="truncate">{chTitle}</span>
                </span>
                <span className="shrink-0 font-mono text-[10px] opacity-75">{formatClock(ch.offset_ms)}</span>
              </button>
            );
          })}
        </div>
      )}

      {/* Docked Video Scrubber & Controls */}
      <div className="shrink-0 border-t border-zinc-800 bg-zinc-900/95 px-2.5 py-2">
        <div className="flex items-center gap-1.5">
          <Button
            type="button"
            size="icon-sm"
            variant="ghost"
            className="size-6 text-zinc-300 hover:bg-zinc-800 hover:text-white"
            disabled={manifest.chapters.length === 0}
            onClick={() => handleStepChapter(-1)}
            title={isZh ? '上一章节' : 'Previous chapter'}
          >
            <SkipBack className="size-3" />
          </Button>
          <Button
            type="button"
            size="icon-sm"
            variant={playing ? 'secondary' : 'default'}
            className="size-6"
            onClick={handleTogglePlay}
            data-testid="video-replay-play-btn"
          >
            {playing ? <Pause className="size-3" /> : <Play className="size-3" />}
          </Button>
          <Button
            type="button"
            size="icon-sm"
            variant="ghost"
            className="size-6 text-zinc-300 hover:bg-zinc-800 hover:text-white"
            disabled={manifest.chapters.length === 0}
            onClick={() => handleStepChapter(1)}
            title={isZh ? '下一章节' : 'Next chapter'}
          >
            <SkipForward className="size-3" />
          </Button>

          <button
            type="button"
            onClick={() => {
              const speeds: ReplaySpeed[] = [1, 1.5, 2, 4];
              setSpeed((cur) => speeds[(speeds.indexOf(cur) + 1) % speeds.length] ?? 1);
            }}
            className="inline-flex h-5 shrink-0 cursor-pointer items-center rounded px-1 font-mono text-[10px] text-zinc-300 transition-colors hover:bg-zinc-800 hover:text-white"
            data-testid="video-replay-speed-btn"
          >
            {speed}x
          </button>

          {/* Progress Scrubber with Color-Coded Activity Bands & Chapter Dots */}
          <div className="relative flex min-w-0 flex-1 items-center">
            {/* Subtle multi-surface activity bands (Sky=Browser, Emerald=Shell, Violet=Python, Amber=File) */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-x-0 top-1/2 h-1.5 -translate-y-1/2 overflow-hidden rounded-full bg-zinc-800/90"
            >
              {manifest.chapters.slice(0, 40).map((ch) => {
                const startPct = Math.max(0, Math.min(100, (ch.offset_ms / totalDurationMs) * 100));
                const endMs = Math.max(ch.offset_ms + 300, ch.end_offset_ms ?? ch.offset_ms + 800);
                const widthPct = Math.max(0.8, Math.min(100 - startPct, ((endMs - ch.offset_ms) / totalDurationMs) * 100));
                const chSurface = resolveChapterSurface(ch);
                return (
                  <span
                    key={`band-${ch.event_id}-${ch.offset_ms}`}
                    style={{ left: `${startPct}%`, width: `${widthPct}%` }}
                    className={cn('absolute inset-y-0', surfaceBandClass(chSurface))}
                  />
                );
              })}
            </div>
            <input
              type="range"
              min={0}
              max={totalDurationMs}
              step={100}
              value={Math.min(positionMs, totalDurationMs)}
              onChange={(e) => seekToGlobalMs(Number(e.target.value))}
              className="relative z-10 h-1.5 w-full cursor-pointer accent-sky-400"
              data-testid="video-replay-scrubber"
            />
            {manifest.chapters.slice(0, 30).map((ch) => {
              const leftPct = Math.max(0, Math.min(100, (ch.offset_ms / totalDurationMs) * 100));
              const chSurface = resolveChapterSurface(ch);
              const chTitle = formatReplayChapterTitle(ch, locale);
              return (
                <button
                  key={`dot-${ch.event_id}-${ch.offset_ms}`}
                  type="button"
                  onClick={() =>
                    seekToGlobalMs(isOverlaySurface(chSurface) ? ch.offset_ms : Math.max(0, ch.offset_ms - 200))
                  }
                  title={`${formatClock(ch.offset_ms)} · ${chTitle}`}
                  style={{ left: `${leftPct}%` }}
                  className={cn(
                    'absolute top-1/2 z-20 size-1.5 -translate-x-1/2 -translate-y-1/2 cursor-pointer rounded-full transition-transform hover:scale-150',
                    surfaceDotClass(chSurface),
                  )}
                />
              );
            })}
          </div>

          {manifest.chapters.length > 0 && (
            <button
              type="button"
              onClick={() => setShowChapters((v) => !v)}
              className="inline-flex h-5 shrink-0 cursor-pointer items-center gap-0.5 rounded px-1.5 font-mono text-[10px] text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
            >
              <span>{manifest.chapters.length}</span>
              <ChevronDown className={cn('size-2.5 transition-transform', showChapters && 'rotate-180')} />
            </button>
          )}

          <button
            type="button"
            onClick={onReturnToLive}
            className="inline-flex h-5 shrink-0 cursor-pointer items-center gap-1 rounded-full border border-zinc-700 bg-zinc-900 px-2 text-[10px] font-medium text-zinc-200 transition-colors hover:bg-zinc-800"
            data-testid="video-replay-return-live"
          >
            <span className="size-1.5 rounded-full bg-emerald-500" />
            {t('workspace.computer.returnToLive')}
          </button>
        </div>
      </div>
    </div>
  );
}
