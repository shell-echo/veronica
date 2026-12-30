'use client';

/**
 * Reusable domain-neutral presentation stage chrome (CAP-05).
 *
 * Provides 16:9 (or custom aspect ratio) stage framing, fullscreen (`F`), keyboard navigation,
 * step counter, elapsed timer, laser pointer (`L`), presenter notes drawer (`N`, stripped on
 * public projections), overview grid (`G`), and watermark overlay slot so any future slide,
 * storyboard, or interactive deck plugin can mount directly without duplicating stage mechanics.
 */

import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Clock,
  Grid,
  Maximize2,
  Minimize2,
  Pointer,
  Presentation,
  StickyNote,
  X,
} from 'lucide-react';
import { cn } from '@/lib/utils';

export interface PresentationStageItemMeta {
  readonly id: string;
  readonly title: string;
  readonly notes?: string;
}

export interface PresentationStageChromeProps {
  title: string;
  currentIndex: number;
  totalCount: number;
  currentStep?: number;
  totalSteps?: number;
  aspectRatio?: number;
  /** Optional item metadata for overview grid (`G`) and notes drawer (`N`). */
  items?: readonly PresentationStageItemMeta[];
  /** Explicit presenter notes for the active frame (ignored when `publicProjection` is true). */
  activeNotes?: string;
  /** Strips presenter notes when rendering public share projections. */
  publicProjection?: boolean;
  locale?: 'zh' | 'en';
  /** Optional watermark overlay node rendered above the stage. */
  watermarkOverlay?: ReactNode;
  /** Optional extra toolbar controls on the right side of the top chrome. */
  headerActions?: ReactNode;
  onSelectIndex: (index: number) => void;
  onStepForward?: () => void;
  onStepBackward?: () => void;
  onExit?: () => void;
  children: ReactNode;
}

function formatTimer(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function PresentationStageChrome({
  title,
  currentIndex,
  totalCount,
  currentStep = 0,
  totalSteps = 0,
  aspectRatio = 16 / 9,
  items,
  activeNotes,
  publicProjection = false,
  locale = 'en',
  watermarkOverlay,
  headerActions,
  onSelectIndex,
  onStepForward,
  onStepBackward,
  onExit,
  children,
}: PresentationStageChromeProps) {
  const zh = locale === 'zh';
  const rootRef = useRef<HTMLDivElement | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [laserEnabled, setLaserEnabled] = useState(false);
  const [laserPos, setLaserPos] = useState<{ x: number; y: number } | null>(null);
  const [showNotes, setShowNotes] = useState(false);
  const [showGrid, setShowGrid] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);

  const safeTotal = Math.max(1, totalCount);
  const clampedIndex = Math.max(0, Math.min(safeTotal - 1, currentIndex));
  const resolvedNotes = publicProjection
    ? ''
    : (activeNotes ?? items?.[clampedIndex]?.notes ?? '').trim();
  const hasNotes = !publicProjection && Boolean(resolvedNotes || items?.some((it) => Boolean(it.notes?.trim())));

  useEffect(() => {
    const id = window.setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    const onFs = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onFs);
    return () => document.removeEventListener('fullscreenchange', onFs);
  }, []);

  const toggleFullscreen = useCallback(() => {
    const el = rootRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    } else {
      void el.requestFullscreen?.().catch(() => undefined);
    }
  }, []);

  const goNext = useCallback(() => {
    if (onStepForward) {
      onStepForward();
      return;
    }
    if (clampedIndex + 1 < safeTotal) {
      onSelectIndex(clampedIndex + 1);
    }
  }, [onStepForward, clampedIndex, safeTotal, onSelectIndex]);

  const goPrev = useCallback(() => {
    if (onStepBackward) {
      onStepBackward();
      return;
    }
    if (clampedIndex > 0) {
      onSelectIndex(clampedIndex - 1);
    }
  }, [onStepBackward, clampedIndex, onSelectIndex]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable)) {
        return;
      }
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown' || e.key === ' ') {
        e.preventDefault();
        goNext();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp') {
        e.preventDefault();
        goPrev();
      } else if (e.key === 'Home') {
        e.preventDefault();
        onSelectIndex(0);
      } else if (e.key === 'End') {
        e.preventDefault();
        onSelectIndex(safeTotal - 1);
      } else if (e.key === 'f' || e.key === 'F') {
        e.preventDefault();
        toggleFullscreen();
      } else if (e.key === 'l' || e.key === 'L') {
        e.preventDefault();
        setLaserEnabled((v) => !v);
      } else if ((e.key === 'n' || e.key === 'N') && hasNotes) {
        e.preventDefault();
        setShowNotes((v) => !v);
      } else if ((e.key === 'g' || e.key === 'G') && items && items.length > 0) {
        e.preventDefault();
        setShowGrid((v) => !v);
      } else if (e.key === 'Escape') {
        if (showGrid) {
          setShowGrid(false);
        } else if (onExit) {
          if (document.fullscreenElement) {
            void document.exitFullscreen().catch(() => undefined);
          }
          onExit();
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [goNext, goPrev, onSelectIndex, safeTotal, toggleFullscreen, hasNotes, items, showGrid, onExit]);

  const safeAspect = Number.isFinite(aspectRatio) && aspectRatio > 0 ? aspectRatio : 16 / 9;

  return (
    <div
      ref={rootRef}
      data-testid="presentation-stage-chrome"
      className="relative flex h-full w-full flex-col overflow-hidden bg-zinc-950 text-zinc-100 select-none"
    >
      {watermarkOverlay}

      <header className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-950/90 px-4 py-2 text-xs">
        <div className="flex min-w-0 items-center gap-2">
          <Presentation className="size-4 shrink-0 text-sky-400" />
          <span className="truncate font-medium text-zinc-100">{title}</span>
          <span className="rounded bg-zinc-800 px-2 py-0.5 font-mono text-[11px] text-zinc-300">
            {clampedIndex + 1} / {safeTotal}
          </span>
          {totalSteps > 0 && (
            <span className="rounded border border-sky-500/40 bg-sky-500/15 px-2 py-0.5 font-mono text-[11px] text-sky-300">
              {zh ? `步进 ${currentStep}/${totalSteps}` : `Step ${currentStep}/${totalSteps}`}
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="hidden items-center gap-1 rounded border border-zinc-800 bg-zinc-900 px-2 py-0.5 font-mono text-[11px] text-zinc-300 sm:inline-flex">
            <Clock className="size-3 text-sky-400" />
            {formatTimer(elapsedSec)}
          </span>

          {headerActions}

          {items && items.length > 0 && (
            <button
              type="button"
              onClick={() => setShowGrid((v) => !v)}
              className={cn(
                'inline-flex h-7 items-center gap-1 rounded border px-2 text-[11px]',
                showGrid
                  ? 'border-sky-500 bg-sky-600 text-white'
                  : 'border-zinc-700 bg-zinc-900 text-zinc-200 hover:bg-zinc-800',
              )}
              title={zh ? '总览网格 (G)' : 'Overview Grid (G)'}
            >
              <Grid className="size-3" />
              {zh ? '总览' : 'Grid'}
            </button>
          )}

          <button
            type="button"
            onClick={() => setLaserEnabled((v) => !v)}
            className={cn(
              'inline-flex h-7 items-center gap-1 rounded border px-2 text-[11px]',
              laserEnabled
                ? 'border-rose-500 bg-rose-600 text-white'
                : 'border-zinc-700 bg-zinc-900 text-zinc-200 hover:bg-zinc-800',
            )}
            title={zh ? '激光笔 (L)' : 'Laser Pointer (L)'}
          >
            <Pointer className="size-3" />
            {zh ? '激光笔' : 'Laser'}
          </button>

          {hasNotes && (
            <button
              type="button"
              onClick={() => setShowNotes((v) => !v)}
              className={cn(
                'inline-flex h-7 items-center gap-1 rounded border px-2 text-[11px]',
                showNotes
                  ? 'border-sky-500 bg-sky-600 text-white'
                  : 'border-zinc-700 bg-zinc-900 text-zinc-200 hover:bg-zinc-800',
              )}
              title={zh ? '演讲者备注 (N)' : 'Presenter Notes (N)'}
            >
              <StickyNote className="size-3" />
              {zh ? '备注' : 'Notes'}
            </button>
          )}

          <button
            type="button"
            onClick={toggleFullscreen}
            className="inline-flex h-7 items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-2 text-[11px] text-zinc-200 hover:bg-zinc-800"
            title={zh ? '全屏切换 (F)' : 'Toggle Fullscreen (F)'}
          >
            {isFullscreen ? <Minimize2 className="size-3" /> : <Maximize2 className="size-3" />}
          </button>

          {onExit && (
            <button
              type="button"
              onClick={onExit}
              className="inline-flex h-7 items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-2 text-[11px] text-zinc-200 hover:bg-zinc-800"
              title={zh ? '退出 (Esc)' : 'Exit (Esc)'}
            >
              <X className="size-3" />
            </button>
          )}
        </div>
      </header>

      <div className="relative flex min-h-0 flex-1 items-center justify-center p-4">
        {showGrid && items && items.length > 0 ? (
          <div className="grid max-h-full w-full max-w-5xl grid-cols-2 gap-3 overflow-auto p-2 sm:grid-cols-3 lg:grid-cols-4">
            {items.map((item, idx) => (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onSelectIndex(idx);
                  setShowGrid(false);
                }}
                className={cn(
                  'flex flex-col items-start gap-1 rounded-lg border p-3 text-left transition',
                  idx === clampedIndex
                    ? 'border-sky-500 bg-sky-500/15 text-white'
                    : 'border-zinc-800 bg-zinc-900/80 text-zinc-300 hover:border-zinc-600',
                )}
              >
                <span className="font-mono text-[11px] text-zinc-400">#{idx + 1}</span>
                <span className="line-clamp-2 text-xs font-medium">{item.title}</span>
              </button>
            ))}
          </div>
        ) : (
          <div
            ref={stageRef}
            onMouseMove={(e) => {
              if (!laserEnabled || !stageRef.current) return;
              const rect = stageRef.current.getBoundingClientRect();
              setLaserPos({ x: e.clientX - rect.left, y: e.clientY - rect.top });
            }}
            onMouseLeave={() => setLaserPos(null)}
            style={{ aspectRatio: String(safeAspect) }}
            className="relative max-h-full max-w-full w-full overflow-hidden rounded-xl border border-zinc-800 bg-zinc-900 shadow-2xl"
          >
            {children}
            {laserEnabled && laserPos && (
              <span
                aria-hidden="true"
                style={{ left: laserPos.x - 7, top: laserPos.y - 7 }}
                className="pointer-events-none absolute z-30 size-3.5 rounded-full bg-rose-500 shadow-[0_0_16px_4px_rgba(244,63,94,0.85)]"
              />
            )}
          </div>
        )}
      </div>

      {hasNotes && showNotes && (
        <aside className="max-h-36 shrink-0 overflow-auto border-t border-zinc-800 bg-zinc-900/95 px-4 py-3 text-xs text-zinc-200">
          <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-sky-400">
            {zh ? '演讲者备注' : 'Presenter Notes'}
          </div>
          <p className="whitespace-pre-wrap leading-relaxed">
            {resolvedNotes || (zh ? '当前页无备注' : 'No notes for this slide.')}
          </p>
        </aside>
      )}

      <footer className="flex shrink-0 items-center justify-between border-t border-zinc-800/90 bg-zinc-950/90 px-4 py-2 text-xs">
        <button
          type="button"
          onClick={goPrev}
          disabled={clampedIndex === 0 && currentStep === 0}
          className="inline-flex items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-2.5 py-1 text-zinc-200 hover:bg-zinc-800 disabled:opacity-40"
        >
          <ChevronLeft className="size-3.5" />
          {zh ? '上一页' : 'Previous'}
        </button>

        <span className="font-mono text-[11px] text-zinc-400">
          {zh ? '方向键翻页 · F 全屏 · L 激光笔' : 'Arrows Navigate · F Fullscreen · L Laser'}
        </span>

        <button
          type="button"
          onClick={goNext}
          disabled={clampedIndex >= safeTotal - 1 && currentStep >= totalSteps}
          className="inline-flex items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-2.5 py-1 text-zinc-200 hover:bg-zinc-800 disabled:opacity-40"
        >
          {zh ? '下一页' : 'Next'}
          <ChevronRight className="size-3.5" />
        </button>
      </footer>
    </div>
  );
}
