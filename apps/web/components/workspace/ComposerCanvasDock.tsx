'use client';

import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  Check,
  ChevronDown,
  Circle,
  CircleDot,
  Hand,
  Layers2,
  Loader2,
  SkipForward,
} from 'lucide-react';
import type { StudioLocale } from '@/plugins/registry';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { findActiveDockStepIndex } from '@/lib/workspace/stickyScroll';
import { useActiveItemAutoScroll } from '@/lib/workspace/useStickyScroll';

export interface ComposerDockStep {
  id: string;
  title: string;
  status: 'pending' | 'running' | 'done' | 'error' | 'skipped';
  toolName?: string;
  callId?: string;
}

export interface ComposerCanvasDockProps {
  visible: boolean;
  streaming: boolean;
  sessionId?: string | null;
  latestFrameAssetId?: string | null;
  sandboxAllowed: boolean;
  sandboxConnected: boolean;
  hasComputerActivity?: boolean;
  humanControl: boolean;
  liveActionLabel?: string | null;
  taskTitle?: string | null;
  steps?: readonly ComposerDockStep[];
  deliveriesCount: number;
  primaryPanelLabel?: string | null;
  primaryPanelTabId?: string | null;
  locale: StudioLocale;
  onOpenCanvas: (targetTab?: string) => void;
  onInspectStep?: (step: ComposerDockStep) => void;
  children: React.ReactNode;
}

/**
 * Integrated top tray hugging the composer input box when the right
 * Computer/Canvas pane is collapsed:
 * - Left: live or final mini computer screen thumbnail + status icon + active/completed task title
 * - Right: expandable `步骤 X/Y ⌄` progress drawer + clickable deliverables counter (`N 个创作`)
 * - Wraps the nested composer `<InputGroup>` inside one unified double-layered rounded shell
 *   when active; renders `children` untouched on empty / pure text chats.
 */
export function ComposerCanvasDock({
  visible,
  streaming,
  sessionId,
  latestFrameAssetId,
  sandboxAllowed,
  humanControl,
  liveActionLabel,
  taskTitle,
  steps = [],
  deliveriesCount,
  primaryPanelLabel,
  primaryPanelTabId,
  locale,
  onOpenCanvas,
  onInspectStep,
  children,
}: ComposerCanvasDockProps) {
  const { t } = useI18n();
  const [elapsedSec, setElapsedSec] = useState(0);
  const [stepsExpanded, setStepsExpanded] = useState(false);

  useEffect(() => {
    if (!streaming) {
      setElapsedSec(0);
      return;
    }
    const startedAt = Date.now();
    setElapsedSec(0);
    const id = window.setInterval(() => {
      setElapsedSec(Math.max(1, Math.floor((Date.now() - startedAt) / 1000)));
    }, 1000);
    return () => window.clearInterval(id);
  }, [streaming]);

  // Collapse inline step drawer cleanly when switching sessions
  useEffect(() => {
    setStepsExpanded(false);
  }, [sessionId]);

  const activeStepIndex = findActiveDockStepIndex(steps);
  const activeStepKey =
    activeStepIndex >= 0
      ? `${activeStepIndex}:${steps[activeStepIndex]?.id ?? ''}:${steps[activeStepIndex]?.status ?? ''}:${steps.length}`
      : null;
  const stepsListRef = useActiveItemAutoScroll<HTMLDivElement>({
    open: stepsExpanded,
    activeKey: activeStepKey,
    activeSelector: '[data-active-dock-step="true"]',
  });

  const hasContent =
    visible &&
    (streaming ||
      humanControl ||
      deliveriesCount > 0 ||
      Boolean(latestFrameAssetId) ||
      Boolean(primaryPanelLabel) ||
      steps.length > 0);

  if (!hasContent) {
    return <>{children}</>;
  }

  const zh = locale === 'zh-CN';
  const showComputerThumb = Boolean(sandboxAllowed && (latestFrameAssetId || streaming || humanControl || steps.length > 0));
  const pipFrameUrl =
    sandboxAllowed && sessionId && latestFrameAssetId
      ? `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/computer/assets/${encodeURIComponent(latestFrameAssetId)}`
      : null;

  const targetTab =
    streaming || humanControl || showComputerThumb
      ? sandboxAllowed
        ? 'screen'
        : 'tools'
      : deliveriesCount > 0
        ? 'artifacts'
        : primaryPanelTabId ?? (sandboxAllowed ? 'screen' : 'artifacts');

  const completedStepsCount = steps.filter((s) => s.status === 'done' || s.status === 'skipped').length;
  const hasErrorStep = !streaming && steps.some((s) => s.status === 'error');

  const displayTitle = streaming
    ? liveActionLabel || (zh ? `正在执行任务 · ${elapsedSec}s` : `Working · ${elapsedSec}s`)
    : humanControl
      ? t('workspace.dock.humanControl')
      : taskTitle ||
        (deliveriesCount > 0
          ? t('workspace.dock.deliveriesReady', { count: String(deliveriesCount) })
          : primaryPanelLabel
            ? t('workspace.dock.panelReady', { name: primaryPanelLabel })
            : zh
              ? '任务已完成'
              : 'Task completed');

  return (
    <div
      data-testid="composer-canvas-dock"
      className="rounded-[28px] border border-border/75 bg-muted/45 p-1 shadow-[0_6px_24px_rgba(0,0,0,0.09)] transition-colors dark:bg-zinc-900/90 dark:shadow-[0_8px_32px_rgba(0,0,0,0.38)]"
    >
      {/* Integrated Top Snapshot & Progress Bar */}
      <div className="flex items-center justify-between gap-2 px-2.5 py-1.5 text-xs">
        <button
          type="button"
          onClick={() => onOpenCanvas(targetTab)}
          title={zh ? '点击展开右侧电脑面板' : 'Click to open Computer panel'}
          className="group flex min-w-0 flex-1 cursor-pointer items-center gap-2 text-left transition-opacity hover:opacity-90"
        >
          {showComputerThumb && (
            <div className="relative h-7 w-11 shrink-0 overflow-hidden rounded-md border border-zinc-700/75 bg-zinc-950 shadow-2xs ring-1 ring-black/20">
              {pipFrameUrl ? (
                <img
                  src={pipFrameUrl}
                  alt={zh ? '电脑画面快照' : 'Computer screen snapshot'}
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="flex h-full w-full flex-col justify-start gap-0.5 bg-[#09090b] p-1">
                  <span className="h-[2px] w-4 rounded-full bg-emerald-400/80" />
                  <span className="h-[2px] w-6 rounded-full bg-zinc-500/70" />
                  <span className="h-[2px] w-3 rounded-full bg-zinc-600/60" />
                </div>
              )}
              {(streaming || humanControl) && (
                <span
                  className={cn(
                    'absolute right-0.5 bottom-0.5 size-1.5 rounded-full ring-1 ring-black/80',
                    humanControl ? 'animate-pulse bg-amber-400' : 'animate-pulse bg-emerald-400',
                  )}
                />
              )}
            </div>
          )}

          {streaming ? (
            <Loader2 className="size-3.5 shrink-0 animate-spin text-muted-foreground" />
          ) : humanControl ? (
            <Hand className="size-3.5 shrink-0 text-amber-500" />
          ) : hasErrorStep ? (
            <AlertCircle className="size-3.5 shrink-0 text-amber-500" />
          ) : (
            <Check className="size-3.5 shrink-0 text-emerald-500" />
          )}

          <span className="min-w-0 truncate text-[12.5px] font-medium text-foreground">
            {displayTitle}
          </span>
        </button>

        <div className="flex shrink-0 items-center gap-2.5 text-[11.5px] text-muted-foreground">
          {steps.length > 0 && (
            <button
              type="button"
              onClick={() => setStepsExpanded((v) => !v)}
              aria-expanded={stepsExpanded}
              className="inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 transition-colors hover:bg-accent/70 hover:text-foreground"
            >
              <span className="tabular-nums">
                {zh
                  ? `步骤 ${completedStepsCount}/${steps.length}`
                  : `Steps ${completedStepsCount}/${steps.length}`}
              </span>
              <ChevronDown
                className={cn('size-3.5 transition-transform duration-150', stepsExpanded && 'rotate-180')}
              />
            </button>
          )}

          {deliveriesCount > 0 && (
            <button
              type="button"
              onClick={() => onOpenCanvas('artifacts')}
              className="inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 font-medium text-foreground/85 transition-colors hover:bg-accent/70 hover:text-foreground"
            >
              <span className="tabular-nums">
                {zh
                  ? `${deliveriesCount} 个创作`
                  : `${deliveriesCount} ${deliveriesCount === 1 ? 'creation' : 'creations'}`}
              </span>
            </button>
          )}

          {primaryPanelLabel && primaryPanelTabId && !streaming && deliveriesCount === 0 && (
            <button
              type="button"
              onClick={() => onOpenCanvas(primaryPanelTabId)}
              className="inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 transition-colors hover:bg-accent/70 hover:text-foreground"
            >
              <Layers2 className="size-3" />
              <span className="max-w-[7rem] truncate">{primaryPanelLabel}</span>
            </button>
          )}
        </div>
      </div>

      {/* Expandable Inline Steps Checklist */}
      {stepsExpanded && steps.length > 0 && (
        <div
          ref={stepsListRef}
          tabIndex={-1}
          data-testid="composer-dock-steps-list"
          className="mx-1.5 mb-1.5 max-h-40 space-y-0.5 overflow-y-auto overscroll-contain rounded-xl border border-border/55 bg-background/70 p-1.5 text-[11.5px] outline-none"
        >
          {steps.map((st, idx) => {
            const clickable = Boolean(onInspectStep && (st.callId || st.toolName));
            return (
              <button
                key={st.id || `dock-step-${idx}`}
                type="button"
                data-active-dock-step={idx === activeStepIndex ? 'true' : undefined}
                disabled={!clickable}
                onClick={() => {
                  if (clickable) onInspectStep?.(st);
                }}
                className={cn(
                  'flex w-full items-center gap-2 rounded-lg px-2 py-1 text-left transition-colors',
                  clickable ? 'cursor-pointer hover:bg-accent/70' : 'cursor-default',
                )}
              >
                {st.status === 'done' ? (
                  <Check className="size-3.5 shrink-0 text-emerald-500" />
                ) : st.status === 'running' ? (
                  streaming ? (
                    <Loader2 className="size-3.5 shrink-0 animate-spin text-sky-400" />
                  ) : (
                    <CircleDot className="size-3.5 shrink-0 text-muted-foreground" />
                  )
                ) : st.status === 'error' ? (
                  <AlertCircle className="size-3.5 shrink-0 text-amber-500" />
                ) : st.status === 'skipped' ? (
                  <SkipForward className="size-3.5 shrink-0 text-muted-foreground" />
                ) : (
                  <Circle className="size-3 shrink-0 text-muted-foreground/60" />
                )}
                <span
                  className={cn(
                    'min-w-0 flex-1 truncate',
                    st.status === 'skipped'
                      ? 'text-muted-foreground line-through'
                      : st.status === 'done'
                        ? 'text-foreground/85'
                        : 'text-foreground',
                  )}
                >
                  {st.title}
                </span>
                <span className="shrink-0 font-mono text-[10px] text-muted-foreground/70">
                  {idx + 1}/{steps.length}
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* Nested Composer InputGroup */}
      {children}
    </div>
  );
}
