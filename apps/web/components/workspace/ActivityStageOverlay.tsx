'use client';

import React, { useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  Code2,
  ExternalLink,
  FileCode2,
  Loader2,
  Maximize2,
  Minimize2,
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

export interface ActivityStageOverlayProps {
  /** Active shell/code/file activity to showcase smoothly over the desktop/browser canvas; null smoothly glides out. */
  activity: ActivityOverlayData | null;
  /** Suppress overlay completely during active human remote control. */
  suppressed?: boolean;
  /** Mode badge context ('live' vs 'replay'). */
  mode: 'live' | 'replay';
  /** Optional handler to open the referenced file in the Files preview tab. */
  onOpenFile?: (path: string) => void;
}

/**
 * Smooth translucent Terminal / Code / File stage overlay rendered above the
 * continuous Desktop/Chrome RFB stream or Seekable WebM `<video>`.
 *
 * Keeping the underlying Desktop/Chrome stream mounted while cross-fading this
 * frosted glass sheet eliminates hard-cuts, black flashes, and reconnect delays
 * during composite Browser <-> Shell/Python/File tasks (both live and replay).
 */
export function ActivityStageOverlay({
  activity,
  suppressed = false,
  mode,
  onOpenFile,
}: ActivityStageOverlayProps) {
  const { locale } = useI18n();
  const isZh = locale === 'zh-CN';
  const [minimized, setMinimized] = useState(false);
  // Retain last non-null activity briefly during CSS exit transition so content fades smoothly instead of flashing empty
  const retainedRef = useRef<ActivityOverlayData | null>(null);
  if (activity) {
    retainedRef.current = activity;
  }
  const display = activity ?? retainedRef.current;

  // Reset minimized state when leaving overlay or moving to a different activity step
  useEffect(() => {
    setMinimized(false);
  }, [activity?.id]);

  const visible = Boolean(activity) && !suppressed;
  if (!display) return null;

  const surface = display.surface;
  const accent =
    surface === 'code'
      ? {
          badge: 'border-violet-400/40 bg-violet-500/15 text-violet-200',
          border: 'border-violet-500/30',
          dot: 'bg-violet-400',
          icon: Code2,
          name: 'Python',
        }
      : surface === 'file'
        ? {
            badge: 'border-amber-400/40 bg-amber-500/15 text-amber-200',
            border: 'border-amber-500/30',
            dot: 'bg-amber-400',
            icon: FileCode2,
            name: isZh ? '文件' : 'File',
          }
        : {
            badge: 'border-emerald-400/40 bg-emerald-500/15 text-emerald-200',
            border: 'border-emerald-500/30',
            dot: 'bg-emerald-400',
            icon: TerminalIcon,
            name: 'Shell',
          };
  const SurfaceIcon = accent.icon;

  return (
    <>
      {/* Subtle frosted backdrop dimming the Desktop/Chrome canvas behind the terminal card */}
      <div
        aria-hidden="true"
        className={cn(
          'pointer-events-none absolute inset-0 z-10 bg-zinc-950/55 backdrop-blur-[2px] transition-opacity duration-300 ease-out motion-reduce:transition-none',
          visible && !minimized ? 'opacity-100' : 'opacity-0',
        )}
      />

      {/* Full Floating Terminal / Code / File Card */}
      <div
        data-testid="activity-stage-overlay"
        data-surface={surface}
        data-visible={visible && !minimized ? 'true' : 'false'}
        className={cn(
          'absolute inset-x-3 inset-y-3 z-20 flex items-center justify-center p-1 sm:inset-x-6 sm:inset-y-5 transition-all duration-300 ease-out motion-reduce:transition-none',
          visible && !minimized
            ? 'pointer-events-auto translate-y-0 scale-100 opacity-100'
            : 'pointer-events-none translate-y-3 scale-[0.97] opacity-0',
        )}
      >
        <div
          className={cn(
            'flex max-h-full w-full max-w-[760px] flex-col overflow-hidden rounded-xl border bg-zinc-950/94 shadow-2xl ring-1 ring-white/5 backdrop-blur-md',
            accent.border,
          )}
        >
          {/* Window Chrome Header */}
          <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-900/95 px-3 py-2">
            <div className="flex min-w-0 items-center gap-2">
              <span
                className={cn(
                  'inline-flex shrink-0 items-center gap-1 rounded-md border px-1.5 py-0.5 font-mono text-[10px] font-medium',
                  accent.badge,
                )}
              >
                <SurfaceIcon className="size-3" />
                <span>{accent.name}</span>
              </span>
              <span className="truncate text-xs font-medium text-zinc-100">{display.title}</span>
              {display.timeLabel && (
                <span className="hidden shrink-0 font-mono text-[10px] text-zinc-500 @[640px]:inline">
                  {display.timeLabel}
                </span>
              )}
            </div>

            <div className="flex shrink-0 items-center gap-1.5">
              {display.status === 'running' ? (
                <span className="inline-flex items-center gap-1 rounded-full border border-sky-500/35 bg-sky-500/12 px-2 py-0.5 text-[10px] text-sky-200">
                  <Loader2 className="size-2.5 animate-spin motion-reduce:animate-none" />
                  <span>{mode === 'live' ? (isZh ? '执行中' : 'Running') : (isZh ? '执行' : 'Active')}</span>
                </span>
              ) : display.status === 'failed' ? (
                <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[10px] text-rose-200">
                  <XCircle className="size-2.5" />
                  <span>
                    {typeof display.exitCode === 'number'
                      ? `exit ${display.exitCode}`
                      : isZh
                        ? '失败'
                        : 'Failed'}
                  </span>
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/35 bg-emerald-500/12 px-2 py-0.5 font-mono text-[10px] text-emerald-200">
                  <CheckCircle2 className="size-2.5" />
                  <span>
                    {typeof display.exitCode === 'number'
                      ? `exit ${display.exitCode}`
                      : isZh
                        ? '已完成'
                        : 'Done'}
                  </span>
                </span>
              )}

              {display.path && onOpenFile && (
                <Button
                  type="button"
                  size="xs"
                  variant="ghost"
                  className="h-6 gap-1 px-1.5 text-[10px] text-amber-200 hover:bg-zinc-800 hover:text-amber-100"
                  onClick={() => onOpenFile(display.path!)}
                  title={isZh ? '在文件页签中查看该文件' : 'Open file in Files tab'}
                >
                  <ExternalLink className="size-3" />
                  <span className="hidden @[600px]:inline">{isZh ? '查看文件' : 'Open'}</span>
                </Button>
              )}

              <Button
                type="button"
                size="xs"
                variant="ghost"
                className="h-6 gap-1 px-1.5 text-[10px] text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
                onClick={() => setMinimized(true)}
                title={isZh ? '收起以查看底层桌面画面' : 'Minimize to inspect Desktop behind'}
              >
                <Minimize2 className="size-3" />
                <span className="hidden @[600px]:inline">{isZh ? '看桌面' : 'Desktop'}</span>
              </Button>
            </div>
          </div>

          {/* Terminal / Code / File Body */}
          <div className="min-h-0 flex-1 space-y-2.5 overflow-y-auto p-3 font-mono text-[11.5px] leading-relaxed">
            {display.command && (
              <div className="rounded-lg border border-zinc-800/90 bg-zinc-900/80 px-3 py-2 text-zinc-100">
                <span className="mr-2 select-none text-emerald-400">$</span>
                <span className="whitespace-pre-wrap break-all">{display.command}</span>
              </div>
            )}

            {display.code && (
              <div className="overflow-hidden rounded-lg border border-zinc-800/90 bg-zinc-900/75">
                <div className="flex items-center justify-between border-b border-zinc-800/80 px-3 py-1 text-[10px] text-violet-300/90">
                  <span>python3</span>
                </div>
                <pre className="max-h-48 overflow-auto px-3 py-2 text-[11px] whitespace-pre-wrap break-words text-zinc-200">
                  {display.code}
                </pre>
              </div>
            )}

            {display.path && (
              <div className="flex items-center gap-2 rounded-lg border border-amber-500/25 bg-amber-500/8 px-3 py-2 text-[11px] text-amber-100">
                <FileCode2 className="size-3.5 shrink-0 text-amber-300" />
                <span className="truncate">{display.path}</span>
              </div>
            )}

            {display.stdout && (
              <div className="overflow-hidden rounded-lg border border-zinc-800/80 bg-black/70">
                <div className="border-b border-zinc-800/70 px-3 py-1 text-[10px] text-zinc-400">
                  {isZh ? '输出 (stdout)' : 'Output (stdout)'}
                </div>
                <pre className="max-h-52 overflow-auto px-3 py-2 text-[11px] whitespace-pre-wrap break-words text-emerald-200/95">
                  {display.stdout}
                </pre>
              </div>
            )}

            {display.stderr && (
              <div className="overflow-hidden rounded-lg border border-rose-500/30 bg-rose-950/30">
                <div className="border-b border-rose-500/20 px-3 py-1 text-[10px] text-rose-300">stderr</div>
                <pre className="max-h-40 overflow-auto px-3 py-2 text-[11px] whitespace-pre-wrap break-words text-rose-200">
                  {display.stderr}
                </pre>
              </div>
            )}

            {!display.stdout && !display.stderr && display.status === 'running' && (
              <div className="flex items-center gap-2 px-1 py-0.5 text-[11px] text-zinc-400">
                <span className={cn('inline-block h-3.5 w-1.5 animate-pulse rounded-xs', accent.dot)} />
                <span>{isZh ? '正在沙箱容器内运行，底层桌面保持同步连接…' : 'Running inside sandbox — desktop stream stays live underneath…'}</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Minimized Re-Expand Pill */}
      {visible && minimized && (
        <div className="absolute inset-x-3 bottom-3 z-20 flex justify-center">
          <button
            type="button"
            onClick={() => setMinimized(false)}
            className={cn(
              'inline-flex max-w-[92%] cursor-pointer items-center gap-2 rounded-full border px-3 py-1.5 text-[11px] font-medium shadow-lg backdrop-blur-md transition-colors hover:bg-zinc-900',
              accent.border,
              'bg-zinc-950/90 text-zinc-100',
            )}
          >
            <SurfaceIcon className="size-3.5 shrink-0" />
            <span className="truncate">{display.title}</span>
            <Maximize2 className="size-3 shrink-0 opacity-75" />
          </button>
        </div>
      )}
    </>
  );
}
