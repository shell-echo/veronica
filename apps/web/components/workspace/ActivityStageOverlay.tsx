'use client';

import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import {
  ArrowDown,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Code2,
  ExternalLink,
  FileCode2,
  Loader2,
  Terminal as TerminalIcon,
  XCircle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { formatTerminalStdout } from '@/lib/workspace/toolPresentation';
import {
  TOUCH_MOVE_THRESHOLD_PX,
  doesInnerScrollableConsume,
  isDownwardScrollKey,
  isEditableElementLike,
  isScrollbarPointerEvent,
  isUpwardScrollKey,
  resolveTerminalScrollAction,
  scrollChildIntoContainerNearest,
} from '@/lib/workspace/stickyScroll';
import { useStickyScroll } from '@/lib/workspace/useStickyScroll';
import type { ActivitySurface } from '@/lib/workspace/visualSession';

const useIsomorphicLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect;

export interface ActivityOverlayData {
  id: string;
  surface: ActivitySurface;
  title: string;
  status: 'running' | 'completed' | 'failed';
  command?: string;
  code?: string;
  path?: string;
  stdout?: string;
  stderr?: string;
  exitCode?: number | null;
  timeLabel?: string;
}

export interface ActivityTerminalLogEntry {
  id: string;
  timeLabel: string;
  tag: string;
  text: string;
  isActive?: boolean;
  isError?: boolean;
}

export interface ActivityStageOverlayProps {
  /** Active shell/code/file activity rendered in a docked bottom terminal pane below the screen. */
  activity: ActivityOverlayData | null;
  /** Keep the bottom terminal pane permanently mounted (e.g. during replay) so the split never jumps. */
  alwaysVisible?: boolean;
  /** Chronological activity log rendered when `alwaysVisible` is true and no shell/script is active. */
  logEntries?: ActivityTerminalLogEntry[];
  /** Suppress panel completely during active human remote control. */
  suppressed?: boolean;
  /** Mode badge context ('live' vs 'replay'). */
  mode: 'live' | 'replay';
  /** Optional handler to open the referenced file in the Files preview tab. */
  onOpenFile?: (path: string) => void;
  /** Optional extra content appended inside the terminal body (e.g. plan snapshot or raw event details). */
  extraBody?: React.ReactNode;
  /** Adaptive full-height terminal mode when the step has no browser/desktop visual frame. */
  fullHeight?: boolean;
}

/**
 * Docked bottom Terminal / Script Activity Panel mounted directly beneath the
 * Desktop/Browser live stream or Video Replay canvas (never overlays or blurs
 * the screen above it).
 */
export function ActivityStageOverlay({
  activity,
  alwaysVisible = false,
  logEntries = [],
  suppressed = false,
  mode,
  onOpenFile,
  extraBody,
  fullHeight = false,
}: ActivityStageOverlayProps) {
  const { locale } = useI18n();
  const isZh = locale === 'zh-CN';
  const [collapsed, setCollapsed] = useState(false);
  const isCollapsed = !fullHeight && collapsed;
  const isVisible = !suppressed && (Boolean(activity) || alwaysVisible);
  const formattedStdout = activity?.stdout
    ? formatTerminalStdout(activity.stdout, locale, fullHeight ? 6000 : 2400)
    : null;

  const lastLogId = logEntries.length > 0 ? logEntries[logEntries.length - 1]?.id : '';
  const activeLogId = logEntries.find((entry) => entry.isActive)?.id ?? null;

  const terminalScroll = useStickyScroll<HTMLDivElement, HTMLDivElement>({
    enabled: isVisible && !isCollapsed && mode === 'live',
    initialPinned: true,
    bottomThresholdPx: 24,
    overflowThresholdPx: 8,
  });

  const prevModeRef = useRef(mode);
  const prevReplayActivityIdRef = useRef<string | null>(null);
  const replayLogManualLockRef = useRef(false);
  const [replayLogUserScrolled, setReplayLogUserScrolled] = useState(false);
  const logEntryElsRef = useRef<Map<string, HTMLDivElement>>(new Map());

  // Re-engage live sticky-follow before paint when switching from replay -> live
  useIsomorphicLayoutEffect(() => {
    if (prevModeRef.current !== 'live' && mode === 'live') {
      prevReplayActivityIdRef.current = null;
      replayLogManualLockRef.current = false;
      setReplayLogUserScrolled(false);
      terminalScroll.pin(true);
    }
    if (mode !== 'replay') {
      prevReplayActivityIdRef.current = null;
    }
    prevModeRef.current = mode;
  }, [mode, terminalScroll.pin]);

  // Reset replay log manual lock when leaving replay log mode or collapsing
  useEffect(() => {
    if (mode !== 'replay' || Boolean(activity) || isCollapsed || !isVisible) {
      replayLogManualLockRef.current = false;
      setReplayLogUserScrolled(false);
    }
  }, [mode, activity, isCollapsed, isVisible]);

  // Detect manual user scroll inside replay log mode so playback never fights user inspection
  useEffect(() => {
    if (!isVisible || isCollapsed || mode !== 'replay' || Boolean(activity)) return;
    const el = terminalScroll.scrollElRef.current;
    if (!el) return;

    let touchStartY: number | null = null;

    const markManual = () => {
      if (el.scrollHeight - el.clientHeight <= 8) return;
      replayLogManualLockRef.current = true;
      setReplayLogUserScrolled(true);
    };
    const onWheel = (ev: WheelEvent) => {
      if (ev.deltaY === 0) return;
      const direction = ev.deltaY < 0 ? 'up' : 'down';
      if (doesInnerScrollableConsume(ev.target, el, direction)) return;
      markManual();
    };
    const onTouchStart = (ev: TouchEvent) => {
      const touch = ev.touches[0];
      touchStartY = touch ? touch.clientY : null;
    };
    const onTouchMove = (ev: TouchEvent) => {
      const touch = ev.touches[0];
      if (!touch || touchStartY === null) return;
      const deltaFingerY = touch.clientY - touchStartY;
      if (Math.abs(deltaFingerY) <= TOUCH_MOVE_THRESHOLD_PX) return;
      touchStartY = touch.clientY;
      const direction = deltaFingerY > 0 ? 'up' : 'down';
      if (doesInnerScrollableConsume(ev.target, el, direction)) return;
      markManual();
    };
    const onTouchEnd = () => {
      touchStartY = null;
    };
    const onPointerDown = (ev: PointerEvent) => {
      if (ev.button === 1 || (ev.button === 0 && isScrollbarPointerEvent(el, ev))) {
        markManual();
      }
    };
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.ctrlKey || ev.altKey) return;
      const targetEl = ev.target instanceof HTMLElement ? ev.target : null;
      if (isEditableElementLike(targetEl)) return;
      const isUp = isUpwardScrollKey(ev.key, ev.shiftKey, ev.metaKey);
      const isDown = isDownwardScrollKey(ev.key, ev.shiftKey, ev.metaKey);
      if (!isUp && !isDown) return;
      if (doesInnerScrollableConsume(ev.target, el, isUp ? 'up' : 'down')) return;
      markManual();
    };

    el.addEventListener('wheel', onWheel, { passive: true });
    el.addEventListener('touchstart', onTouchStart, { passive: true });
    el.addEventListener('touchmove', onTouchMove, { passive: true });
    el.addEventListener('touchend', onTouchEnd, { passive: true });
    el.addEventListener('touchcancel', onTouchEnd, { passive: true });
    el.addEventListener('pointerdown', onPointerDown, { passive: true });
    el.addEventListener('keydown', onKeyDown);

    return () => {
      el.removeEventListener('wheel', onWheel);
      el.removeEventListener('touchstart', onTouchStart);
      el.removeEventListener('touchmove', onTouchMove);
      el.removeEventListener('touchend', onTouchEnd);
      el.removeEventListener('touchcancel', onTouchEnd);
      el.removeEventListener('pointerdown', onPointerDown);
      el.removeEventListener('keydown', onKeyDown);
    };
  }, [isVisible, isCollapsed, mode, activity, terminalScroll.scrollElRef]);

  // Coordinate live sticky-bottom vs replay top-header / active-log-row scrolling
  useEffect(() => {
    const el = terminalScroll.scrollElRef.current;
    if (!el || !isVisible || isCollapsed) return;

    const action = resolveTerminalScrollAction({
      mode,
      isCollapsed,
      suppressed,
      activityId: activity?.id ?? null,
      prevReplayActivityId: prevReplayActivityIdRef.current,
      activeLogId,
      replayLogManualLock: replayLogManualLockRef.current,
    });

    if (action.kind === 'sticky_follow') {
      const rafId = window.requestAnimationFrame(() => terminalScroll.reconcile());
      return () => window.cancelAnimationFrame(rafId);
    }

    if (action.kind === 'scroll_top') {
      prevReplayActivityIdRef.current = activity?.id ?? null;
      el.scrollTop = 0;
      return;
    }

    if (mode === 'replay' && !activity) {
      prevReplayActivityIdRef.current = null;
    }

    if (action.kind === 'scroll_active_log') {
      const row = logEntryElsRef.current.get(action.activeLogId);
      if (row) {
        scrollChildIntoContainerNearest(el, row, 8);
      }
    }
  }, [
    mode,
    isVisible,
    isCollapsed,
    suppressed,
    activity?.id,
    activity?.stdout,
    activity?.stderr,
    logEntries.length,
    lastLogId,
    activeLogId,
    terminalScroll.reconcile,
    terminalScroll.scrollElRef,
  ]);

  const handleFollowActiveReplayLog = useCallback(() => {
    replayLogManualLockRef.current = false;
    setReplayLogUserScrolled(false);
    const el = terminalScroll.scrollElRef.current;
    if (!el || !activeLogId) return;
    const row = logEntryElsRef.current.get(activeLogId);
    if (row) {
      scrollChildIntoContainerNearest(el, row, 8);
    }
  }, [activeLogId, terminalScroll.scrollElRef]);

  if (!isVisible) return null;

  const surface = activity?.surface ?? 'shell';
  const SurfaceIcon =
    activity && surface === 'code'
      ? Code2
      : activity && surface === 'file'
        ? FileCode2
        : TerminalIcon;
  const surfaceTag = activity
    ? surface === 'code'
      ? 'python'
      : surface === 'file'
        ? 'file'
        : 'shell'
    : 'console';
  const headerTitle = activity
    ? activity.title
    : mode === 'replay'
      ? isZh
        ? '执行终端日志'
        : 'Execution Terminal Log'
      : isZh
        ? '沙箱终端'
        : 'Sandbox Terminal';

  return (
    <section
      data-testid="activity-stage-overlay"
      data-surface={surface}
      data-full-height={fullHeight ? 'true' : 'false'}
      data-visible={isCollapsed ? 'collapsed' : 'true'}
      aria-label={isZh ? '实时终端输出' : 'Live Terminal Output'}
      className={cn(
        'flex flex-col bg-[#09090b] text-zinc-200 transition-[height] duration-150',
        fullHeight
          ? 'min-h-0 flex-1'
          : cn('shrink-0 border-t border-zinc-800/90', isCollapsed ? 'h-8' : 'h-[36%] min-h-[136px] max-h-[268px]'),
      )}
    >
      {/* Sleek Terminal Header Bar */}
      <div className="flex h-8 shrink-0 items-center justify-between gap-2 border-b border-zinc-800/80 bg-zinc-900/85 px-2.5">
        <div className="flex min-w-0 items-center gap-2">
          <span className="inline-flex shrink-0 items-center gap-1 font-mono text-[10.5px] font-medium text-zinc-300">
            <SurfaceIcon className="size-3 text-emerald-400" />
            <span>{surfaceTag}</span>
          </span>
          <span className="text-zinc-700">/</span>
          <span className="truncate text-[11px] font-medium text-zinc-200">{headerTitle}</span>
          {activity?.timeLabel && (
            <span className="hidden shrink-0 font-mono text-[10px] text-zinc-500 @[540px]:inline">
              {activity.timeLabel}
            </span>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          {activity ? (
            activity.status === 'running' ? (
              <span className="inline-flex items-center gap-1 font-mono text-[10px] text-emerald-400">
                <Loader2 className="size-2.5 animate-spin motion-reduce:animate-none" />
                <span>{mode === 'live' ? (isZh ? '运行中' : 'running') : (isZh ? '执行' : 'active')}</span>
              </span>
            ) : activity.status === 'failed' ? (
              <span className="inline-flex items-center gap-1 font-mono text-[10px] text-rose-400">
                <XCircle className="size-2.5" />
                <span>
                  {typeof activity.exitCode === 'number'
                    ? `exit ${activity.exitCode}`
                    : isZh
                      ? '失败'
                      : 'failed'}
                </span>
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 font-mono text-[10px] text-zinc-400">
                <CheckCircle2 className="size-2.5 text-emerald-500/80" />
                <span>
                  {typeof activity.exitCode === 'number'
                    ? `exit ${activity.exitCode}`
                    : isZh
                      ? '完成'
                      : 'done'}
                </span>
              </span>
            )
          ) : (
            <span className="font-mono text-[10px] text-zinc-500">
              {logEntries.length > 0
                ? isZh
                  ? `${logEntries.length} 条记录`
                  : `${logEntries.length} events`
                : isZh
                  ? '同步就绪'
                  : 'synced'}
            </span>
          )}

          {activity?.path && onOpenFile && (
            <Button
              type="button"
              size="xs"
              variant="ghost"
              className="h-5 gap-1 px-1.5 text-[10px] text-zinc-300 hover:bg-zinc-800 hover:text-white"
              onClick={() => onOpenFile(activity.path!)}
              title={isZh ? '在文件页签中打开' : 'Open in Files tab'}
            >
              <ExternalLink className="size-2.5" />
              <span className="hidden @[520px]:inline">{isZh ? '打开文件' : 'Open'}</span>
            </Button>
          )}

          {!fullHeight && (
            <Button
              type="button"
              size="icon-sm"
              variant="ghost"
              className="size-5 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
              onClick={() => setCollapsed((v) => !v)}
              title={isCollapsed ? (isZh ? '展开终端输出' : 'Expand terminal') : (isZh ? '折叠终端输出' : 'Collapse terminal')}
              aria-label={isCollapsed ? (isZh ? '展开终端输出' : 'Expand terminal') : (isZh ? '折叠终端输出' : 'Collapse terminal')}
            >
              {isCollapsed ? <ChevronUp className="size-3.5" /> : <ChevronDown className="size-3.5" />}
            </Button>
          )}
        </div>
      </div>

      {/* Authentic Monospace Terminal Stream Body */}
      {!isCollapsed && (
        <div className="relative flex min-h-0 flex-1 flex-col">
          <div
            ref={terminalScroll.scrollRef}
            tabIndex={-1}
            data-testid="activity-terminal-scroll"
            data-pinned={mode === 'live' ? (terminalScroll.pinned ? 'true' : 'false') : 'replay'}
            className="min-h-0 flex-1 overflow-y-auto overscroll-contain [overflow-anchor:none] px-3 py-2.5 font-mono text-[11.5px] leading-[1.6] outline-none"
          >
            <div ref={terminalScroll.contentRef} className="min-w-0 space-y-1.5">
          {activity ? (
            <>
              {activity.command && (
                <div className="whitespace-pre-wrap break-all text-zinc-100">
                  <span className="mr-1.5 select-none text-emerald-400">$</span>
                  <span>{activity.command}</span>
                </div>
              )}

              {activity.code && (
                <div className="space-y-0.5">
                  <div className="select-none text-zinc-400">
                    <span className="mr-1.5 text-emerald-400">$</span>
                    <span>python3 - &lt;&lt;&apos;PY&apos;</span>
                  </div>
                  <pre className="whitespace-pre-wrap wrap-anywhere border-l border-zinc-800 pl-2.5 text-[11px] text-zinc-300">
                    {activity.code}
                  </pre>
                </div>
              )}

              {activity.path && !activity.command && !activity.code && (
                <div className="whitespace-pre-wrap break-all text-zinc-200">
                  <span className="mr-1.5 select-none text-emerald-400">$</span>
                  <span className="text-zinc-400">file </span>
                  <span>{activity.path}</span>
                </div>
              )}

              {formattedStdout && formattedStdout.display && (
                formattedStdout.isJson && formattedStdout.compactSummary ? (
                  <div className="space-y-1">
                    {formattedStdout.prefixLine && (
                      <div className="text-[11px] text-zinc-300">{formattedStdout.prefixLine}</div>
                    )}
                    <details open={fullHeight || formattedStdout.display.length <= 700} className="rounded-lg border border-zinc-800/80 bg-zinc-900/50">
                      <summary className="cursor-pointer select-none px-2.5 py-1.5 text-[10.5px] font-medium text-zinc-300 hover:text-zinc-100">
                        {formattedStdout.compactSummary}
                      </summary>
                      <pre className="border-t border-zinc-800/70 px-2.5 py-2 whitespace-pre-wrap wrap-anywhere text-[11px] text-zinc-300">
                        {formattedStdout.display}
                      </pre>
                    </details>
                  </div>
                ) : (
                  <pre className="whitespace-pre-wrap wrap-anywhere text-[11px] text-zinc-300">
                    {formattedStdout.display}
                  </pre>
                )
              )}

              {activity.stderr && (
                <pre className="whitespace-pre-wrap wrap-anywhere text-[11px] text-rose-300/90">
                  {activity.stderr}
                </pre>
              )}

              {!activity.stdout && !activity.stderr && activity.status === 'running' && (
                <div className="flex items-center gap-1.5 text-[11px] text-zinc-500">
                  <span className="inline-block h-3.5 w-1.5 animate-pulse bg-emerald-400/80" />
                  <span>{isZh ? '等待命令输出…' : 'Waiting for output…'}</span>
                </div>
              )}
            </>
          ) : logEntries.length > 0 ? (
            <div className="space-y-1">
              {logEntries.map((entry) => (
                <div
                  key={entry.id}
                  ref={(node) => {
                    if (node) {
                      logEntryElsRef.current.set(entry.id, node);
                    } else {
                      logEntryElsRef.current.delete(entry.id);
                    }
                  }}
                  data-active-log={entry.isActive ? 'true' : undefined}
                  className={cn(
                    'flex items-start gap-2 rounded px-1.5 py-0.5 text-[11px]',
                    entry.isActive ? 'bg-zinc-900/90 text-zinc-100' : 'text-zinc-400',
                  )}
                >
                  <span className="shrink-0 text-zinc-500">[{entry.timeLabel}]</span>
                  <span
                    className={cn(
                      'shrink-0',
                      entry.isError ? 'text-rose-400' : entry.isActive ? 'text-emerald-400' : 'text-zinc-500',
                    )}
                  >
                    {entry.tag}
                  </span>
                  <span className="min-w-0 flex-1 whitespace-pre-wrap break-words">{entry.text}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="flex items-center gap-1.5 text-[11px] text-zinc-500">
              <span className="select-none text-emerald-400">$</span>
              <span>
                {mode === 'live'
                  ? isZh
                    ? '等待终端命令…'
                    : 'Waiting for shell commands…'
                  : isZh
                    ? '等待回放事件…'
                    : 'Waiting for replay events…'}
              </span>
            </div>
          )}
          {extraBody}
            </div>
          </div>

          {mode === 'live' && terminalScroll.showJumpToLatest && (
            <div className="pointer-events-none absolute inset-x-0 bottom-0 flex justify-end bg-gradient-to-t from-[#09090b] via-[#09090b]/85 to-transparent pt-5 pb-1.5 pr-2.5">
              <button
                type="button"
                data-testid="activity-terminal-jump-latest"
                onClick={() => terminalScroll.scrollToBottom()}
                className="pointer-events-auto inline-flex h-6 cursor-pointer items-center gap-1 rounded-full border border-zinc-700/90 bg-zinc-900/95 px-2.5 text-[10.5px] font-medium text-zinc-100 shadow-sm backdrop-blur-xs transition-colors hover:bg-zinc-800"
              >
                <ArrowDown className="size-3" />
                <span>{isZh ? '最新输出' : 'Latest'}</span>
              </button>
            </div>
          )}

          {mode === 'replay' && !activity && replayLogUserScrolled && activeLogId && (
            <div className="pointer-events-none absolute inset-x-0 bottom-0 flex justify-end bg-gradient-to-t from-[#09090b] via-[#09090b]/85 to-transparent pt-5 pb-1.5 pr-2.5">
              <button
                type="button"
                data-testid="activity-terminal-follow-active"
                onClick={handleFollowActiveReplayLog}
                className="pointer-events-auto inline-flex h-6 cursor-pointer items-center gap-1 rounded-full border border-zinc-700/90 bg-zinc-900/95 px-2.5 text-[10.5px] font-medium text-zinc-100 shadow-sm backdrop-blur-xs transition-colors hover:bg-zinc-800"
              >
                <ArrowDown className="size-3" />
                <span>{isZh ? '定位当前' : 'Current'}</span>
              </button>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
