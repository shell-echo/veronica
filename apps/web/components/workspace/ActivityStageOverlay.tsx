'use client';

import React, { useEffect, useRef, useState } from 'react';
import {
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
import type { ActivitySurface } from '@/lib/workspace/visualSession';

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
}: ActivityStageOverlayProps) {
  const { locale } = useI18n();
  const isZh = locale === 'zh-CN';
  const [collapsed, setCollapsed] = useState(false);
  const bodyRef = useRef<HTMLDivElement | null>(null);

  const lastLogId = logEntries.length > 0 ? logEntries[logEntries.length - 1]?.id : '';

  // Auto-scroll terminal output to bottom as live stdout/stderr or replay log advances
  useEffect(() => {
    const el = bodyRef.current;
    if (!el || collapsed) return;
    el.scrollTop = el.scrollHeight;
  }, [activity?.id, activity?.stdout, activity?.stderr, lastLogId, collapsed]);

  if (suppressed || (!activity && !alwaysVisible)) return null;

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
      data-visible={collapsed ? 'collapsed' : 'true'}
      aria-label={isZh ? '实时终端输出' : 'Live Terminal Output'}
      className={cn(
        'flex shrink-0 flex-col border-t border-zinc-800/90 bg-[#09090b] text-zinc-200 transition-[height] duration-150',
        collapsed ? 'h-8' : 'h-[36%] min-h-[136px] max-h-[268px]',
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

          <Button
            type="button"
            size="icon-sm"
            variant="ghost"
            className="size-5 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
            onClick={() => setCollapsed((v) => !v)}
            title={collapsed ? (isZh ? '展开终端输出' : 'Expand terminal') : (isZh ? '折叠终端输出' : 'Collapse terminal')}
            aria-label={collapsed ? (isZh ? '展开终端输出' : 'Expand terminal') : (isZh ? '折叠终端输出' : 'Collapse terminal')}
          >
            {collapsed ? <ChevronUp className="size-3.5" /> : <ChevronDown className="size-3.5" />}
          </Button>
        </div>
      </div>

      {/* Authentic Monospace Terminal Stream Body */}
      {!collapsed && (
        <div
          ref={bodyRef}
          className="min-h-0 flex-1 space-y-1.5 overflow-y-auto px-3 py-2.5 font-mono text-[11.5px] leading-[1.6]"
        >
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
                  <pre className="whitespace-pre-wrap break-words border-l border-zinc-800 pl-2.5 text-[11px] text-zinc-300">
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

              {activity.stdout && (
                <pre className="whitespace-pre-wrap break-words text-[11px] text-zinc-300">
                  {activity.stdout}
                </pre>
              )}

              {activity.stderr && (
                <pre className="whitespace-pre-wrap break-words text-[11px] text-rose-300/90">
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
      )}
    </section>
  );
}
