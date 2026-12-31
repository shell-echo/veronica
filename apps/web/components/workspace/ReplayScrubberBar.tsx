import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Check, Monitor, Terminal as TerminalIcon } from 'lucide-react';
import { cn } from '@/lib/utils';
import { REPLAY_SPEEDS, type ReplaySpeed } from '@/lib/workspace/visualSession';

export interface ScrubberTaskNotch {
  id: string;
  position: number;
  label: string;
  shortLabel: string;
}

export interface ScrubberHoverPreview {
  timeLabel: string;
  title: string;
  taskLabel?: string;
  snapshotUrl?: string | null;
  commandSnippet?: string | null;
}

export interface ReplayScrubberBarProps {
  min: number;
  max: number;
  value: number;
  onChange: (nextValue: number) => void;
  /** Optional bounded active task range rendered as a subtle tinted highlight band. */
  activeRange?: { start: number; end: number } | null;
  /** Clean vertical task-boundary notches distinguishing multiple tasks in one session. */
  taskNotches?: readonly ScrubberTaskNotch[];
  /** Optional resolver returning hover snapshot + metadata for any hovered track value. */
  resolveHoverPreview?: (hoverValue: number) => ScrubberHoverPreview | null;
  ariaLabel?: string;
  testId?: string;
}

/**
 * Sleek custom media scrubber replacing native browser `<input type="range">` across
 * both continuous Video Replay and Event Timeline Replay:
 * - Thin dark track (`h-1`) expanding smoothly on hover/drag (`h-1.5`)
 * - Hover-only crisp circular thumb (zero visual clutter at rest)
 * - Vertical task-boundary dividers instead of noisy overlapping dot chains
 * - Floating hover snapshot preview card clamped safely within track bounds
 */
export function ReplayScrubberBar({
  min,
  max,
  value,
  onChange,
  activeRange = null,
  taskNotches = [],
  resolveHoverPreview,
  ariaLabel = 'Replay timeline',
  testId,
}: ReplayScrubberBarProps) {
  const trackRef = useRef<HTMLDivElement | null>(null);
  const [hoverInfo, setHoverInfo] = useState<{ pct: number; value: number; trackWidth: number } | null>(null);
  const [dragging, setDragging] = useState(false);

  const span = Math.max(1, max - min);
  const clampedValue = Math.max(min, Math.min(max, value));
  const progressPct = max <= min ? 100 : ((clampedValue - min) / span) * 100;

  const valueFromClientX = useCallback(
    (clientX: number) => {
      const el = trackRef.current;
      if (!el) return null;
      const rect = el.getBoundingClientRect();
      if (rect.width <= 0) return null;
      const rawPct = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
      const rawVal = min + rawPct * (max - min);
      const val = max - min <= 1000 ? Math.round(rawVal) : Math.round(rawVal / 50) * 50;
      return {
        pct: rawPct * 100,
        value: Math.max(min, Math.min(max, val)),
        trackWidth: rect.width,
      };
    },
    [min, max],
  );

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    e.preventDefault();
    const res = valueFromClientX(e.clientX);
    if (!res) return;
    setDragging(true);
    setHoverInfo(res);
    e.currentTarget.setPointerCapture(e.pointerId);
    onChange(res.value);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const res = valueFromClientX(e.clientX);
    if (!res) return;
    setHoverInfo(res);
    if (dragging) {
      onChange(res.value);
    }
  };

  const handlePointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
    if (dragging) {
      setDragging(false);
      try {
        e.currentTarget.releasePointerCapture(e.pointerId);
      } catch {
        // ignore if already released
      }
    }
  };

  const handlePointerLeave = () => {
    if (!dragging) {
      setHoverInfo(null);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (max <= min) return;
    const step = max - min <= 200 ? 1 : Math.max(500, Math.round((max - min) / 40));
    if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') {
      e.preventDefault();
      onChange(Math.max(min, clampedValue - step));
    } else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') {
      e.preventDefault();
      onChange(Math.min(max, clampedValue + step));
    } else if (e.key === 'Home') {
      e.preventDefault();
      onChange(min);
    } else if (e.key === 'End') {
      e.preventDefault();
      onChange(max);
    }
  };

  const hoverPreview = hoverInfo && resolveHoverPreview ? resolveHoverPreview(hoverInfo.value) : null;
  const active = Boolean(hoverInfo || dragging);

  // Clamp floating preview card horizontally within the scrubber track width
  const previewWidth = 188;
  let previewLeftPx = 0;
  if (hoverInfo && hoverInfo.trackWidth > 0) {
    const rawCenter = (hoverInfo.pct / 100) * hoverInfo.trackWidth;
    const half = previewWidth / 2;
    const minCenter = Math.min(half, hoverInfo.trackWidth / 2);
    const maxCenter = Math.max(minCenter, hoverInfo.trackWidth - half);
    previewLeftPx = Math.max(minCenter, Math.min(maxCenter, rawCenter));
  }

  const rangeStartPct =
    activeRange && max > min ? Math.max(0, Math.min(100, ((activeRange.start - min) / span) * 100)) : 0;
  const rangeWidthPct =
    activeRange && max > min
      ? Math.max(1.5, Math.min(100 - rangeStartPct, ((activeRange.end - activeRange.start) / span) * 100))
      : 0;

  return (
    <div
      ref={trackRef}
      role="slider"
      tabIndex={0}
      aria-label={ariaLabel}
      aria-valuemin={min}
      aria-valuemax={max}
      aria-valuenow={clampedValue}
      data-testid={testId}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerUp}
      onPointerLeave={handlePointerLeave}
      onKeyDown={handleKeyDown}
      className="group relative flex h-6 min-w-0 flex-1 cursor-pointer touch-none select-none items-center focus:outline-none"
    >
      {/* Floating Hover Snapshot Preview Card */}
      {hoverInfo && hoverPreview && (
        <div
          style={{ left: `${previewLeftPx}px`, width: `${previewWidth}px` }}
          className="pointer-events-none absolute bottom-full z-40 mb-2 -translate-x-1/2 overflow-hidden rounded-lg border border-zinc-700/90 bg-zinc-950/95 shadow-2xl ring-1 ring-black/60 backdrop-blur-md"
        >
          {hoverPreview.snapshotUrl ? (
            <div className="relative h-[104px] w-full overflow-hidden bg-black">
              <img
                src={hoverPreview.snapshotUrl}
                alt={hoverPreview.title}
                className="h-full w-full object-contain"
              />
            </div>
          ) : hoverPreview.commandSnippet ? (
            <div className="flex h-[68px] w-full flex-col justify-center gap-1 bg-[#09090b] px-2.5 py-2 font-mono text-[10px] leading-snug text-zinc-300">
              <div className="flex items-center gap-1 text-emerald-400">
                <TerminalIcon className="size-2.5 shrink-0" />
                <span className="truncate">$ {hoverPreview.commandSnippet}</span>
              </div>
            </div>
          ) : (
            <div className="flex h-[56px] w-full items-center justify-center bg-zinc-950 text-zinc-600">
              <Monitor className="size-4" />
            </div>
          )}
          <div className="space-y-0.5 border-t border-zinc-800/90 bg-zinc-900/95 px-2 py-1.5">
            <div className="flex items-center justify-between gap-1.5 text-[10px]">
              {hoverPreview.taskLabel ? (
                <span className="truncate font-medium text-sky-300">{hoverPreview.taskLabel}</span>
              ) : (
                <span className="text-zinc-500">&nbsp;</span>
              )}
              <span className="shrink-0 font-mono text-[10px] text-zinc-300">{hoverPreview.timeLabel}</span>
            </div>
            <div className="truncate text-[10.5px] font-medium text-zinc-100">{hoverPreview.title}</div>
          </div>
        </div>
      )}

      {/* Main Sleek Track */}
      <div
        className={cn(
          'relative w-full overflow-hidden rounded-full bg-zinc-800/95 transition-[height] duration-150',
          active ? 'h-1.5' : 'h-1',
        )}
      >
        {/* Bounded Task Highlight Band */}
        {activeRange && rangeWidthPct > 0 && (
          <div
            style={{ left: `${rangeStartPct}%`, width: `${rangeWidthPct}%` }}
            className="absolute inset-y-0 bg-sky-400/30"
          />
        )}

        {/* Hover Ghost Fill */}
        {hoverInfo && (
          <div
            style={{ width: `${hoverInfo.pct}%` }}
            className="absolute inset-y-0 left-0 bg-zinc-600/45"
          />
        )}

        {/* Played Progress Fill */}
        <div
          style={{ width: `${Math.max(0, Math.min(100, progressPct))}%` }}
          className={cn(
            'absolute inset-y-0 left-0 rounded-full transition-colors',
            activeRange ? 'bg-sky-400' : 'bg-zinc-100',
          )}
        />
      </div>

      {/* Crisp Task Boundary Dividers (only shown when session has multiple tasks, or marking task starts) */}
      {max > min &&
        taskNotches.map((notch, idx) => {
          const leftPct = Math.max(0, Math.min(100, ((notch.position - min) / span) * 100));
          // Avoid overlapping notch at very left edge 0% unless there are multiple tasks
          if (idx === 0 && leftPct < 1) return null;
          return (
            <span
              key={notch.id}
              style={{ left: `${leftPct}%` }}
              title={notch.label}
              className={cn(
                'pointer-events-none absolute top-1/2 z-10 -translate-x-1/2 -translate-y-1/2 rounded-full transition-[height,width,background-color,opacity] duration-150',
                active
                  ? 'h-3 w-[2.5px] bg-sky-300 ring-1 ring-zinc-950'
                  : 'h-2.5 w-[2px] bg-zinc-300/80 ring-1 ring-zinc-950/90',
              )}
            />
          );
        })}

      {/* Sleek Hover/Drag Thumb (never transition `left` so 60fps rAF playback glides cleanly) */}
      <span
        style={{ left: `${Math.max(0, Math.min(100, progressPct))}%` }}
        className={cn(
          'pointer-events-none absolute top-1/2 z-20 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white shadow-md ring-2 ring-zinc-950 transition-[opacity,transform,width,height] duration-150',
          active ? 'size-3 scale-100 opacity-100' : 'size-2 scale-75 opacity-0 group-focus-visible:scale-100 group-focus-visible:opacity-100',
        )}
      />
    </div>
  );
}

export interface ReplaySpeedMenuProps {
  speed: ReplaySpeed;
  onChange: (nextSpeed: ReplaySpeed) => void;
  locale?: string;
  testId?: string;
}

/**
 * Compact playback speed picker mounted directly inside the replay scrubber bar.
 * Opens an upward floating menu with crisp speed presets (0.5x – 4x).
 */
export function ReplaySpeedMenu({
  speed,
  onChange,
  locale = 'zh-CN',
  testId,
}: ReplaySpeedMenuProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const isZh = locale === 'zh-CN';

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  const options = [...REPLAY_SPEEDS].reverse();

  return (
    <div ref={rootRef} className="relative shrink-0">
      {open && (
        <div
          role="menu"
          aria-label={isZh ? '回放倍速' : 'Playback speed'}
          className="absolute bottom-full left-1/2 z-40 mb-2 w-24 -translate-x-1/2 overflow-hidden rounded-lg border border-zinc-700/90 bg-zinc-950/95 p-1 text-[11px] text-zinc-200 shadow-2xl ring-1 ring-black/60 backdrop-blur-md"
        >
          <div className="px-2 py-1 text-[10px] font-medium text-zinc-500">
            {isZh ? '倍速播放' : 'Speed'}
          </div>
          {options.map((opt) => {
            const active = opt === speed;
            return (
              <button
                key={opt}
                type="button"
                role="menuitemradio"
                aria-checked={active}
                onClick={() => {
                  onChange(opt);
                  setOpen(false);
                }}
                className={cn(
                  'flex w-full cursor-pointer items-center justify-between rounded-md px-2 py-1 font-mono text-[11px] transition-colors',
                  active
                    ? 'bg-zinc-800 font-semibold text-zinc-100'
                    : 'text-zinc-300 hover:bg-zinc-800 hover:text-white',
                )}
              >
                <span>{opt}x</span>
                {active && <Check className="size-3 text-zinc-100" />}
              </button>
            );
          })}
        </div>
      )}
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        title={isZh ? '调整回放倍速' : 'Playback speed'}
        onClick={() => setOpen((v) => !v)}
        data-testid={testId}
        className={cn(
          'inline-flex h-5 shrink-0 cursor-pointer items-center justify-center rounded-md border px-1.5 font-mono text-[10px] font-medium tabular-nums transition-colors',
          speed !== 1 || open
            ? 'border-sky-500/45 bg-sky-500/15 text-sky-200 hover:bg-sky-500/25'
            : 'border-zinc-700/80 bg-zinc-900/90 text-zinc-300 hover:border-zinc-600 hover:bg-zinc-800 hover:text-white',
        )}
      >
        {speed}x
      </button>
    </div>
  );
}
