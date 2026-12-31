import React from 'react';
import { AlertTriangle, CheckCircle2, Globe, Loader2, Sparkles } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { LiveHudAction } from '@/lib/workspace/visualSession';

export interface LiveActionHUDProps {
  action: LiveHudAction | null;
  humanControlActive: boolean;
  className?: string;
}

/**
 * Non-intrusive, pointer-events-none floating status pill overlaid on the live
 * Sandbox viewer so users can follow every agent browser/tool step in real time
 * without intercepting clicks, keyboard focus, or human takeover input.
 */
export function LiveActionHUD({ action, humanControlActive, className }: LiveActionHUDProps) {
  if (!action || humanControlActive) return null;

  const isHumanRequired = action.phase === 'human_required';
  const isFailed = action.phase === 'failed';
  const isCompleted = action.phase === 'completed';
  const isRunning = action.phase === 'running';

  return (
    <div
      className={cn(
        'pointer-events-none absolute inset-x-3 bottom-3 z-20 flex justify-center',
        className,
      )}
      aria-live="polite"
      data-testid="live-action-hud"
    >
      <div
        className={cn(
          'inline-flex max-w-[92%] items-center gap-2 rounded-full border px-3 py-1.5 text-[11.5px] font-medium shadow-lg backdrop-blur-md transition-[background-color,border-color,color,opacity] duration-200 motion-reduce:transition-none',
          isHumanRequired
            ? 'border-amber-400/60 bg-amber-950/90 text-amber-100'
            : isFailed
              ? 'border-rose-400/50 bg-rose-950/88 text-rose-100'
              : isCompleted
                ? 'border-emerald-400/40 bg-zinc-950/82 text-emerald-100'
                : 'border-sky-400/45 bg-zinc-950/86 text-zinc-100',
        )}
      >
        {isHumanRequired || isFailed ? (
          <AlertTriangle className="size-3.5 shrink-0 text-amber-300" />
        ) : isCompleted ? (
          <CheckCircle2 className="size-3.5 shrink-0 text-emerald-400" />
        ) : isRunning ? (
          <Loader2 className="size-3.5 shrink-0 animate-spin text-sky-400 motion-reduce:animate-none" />
        ) : action.isVisual ? (
          <Globe className="size-3.5 shrink-0 text-zinc-200" />
        ) : (
          <Sparkles className="size-3.5 shrink-0 text-zinc-200" />
        )}
        <span className="truncate">{action.label}</span>
      </div>
    </div>
  );
}
