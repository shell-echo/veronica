import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowDown,
  CheckCircle2,
  Loader2,
  Monitor,
  Moon,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Sun,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useStickyScroll } from '@/lib/workspace/useStickyScroll';
import { cn } from '@/lib/utils';
import type { StudioLocale } from '@/plugins/registry';

export interface LiveCanvasModeOption<TMode extends string = string> {
  id: TMode;
  label: string;
  disabled?: boolean;
}

export interface LiveCanvasComplianceIssue {
  ruleId: string;
  severity: 'error' | 'warning' | 'info';
  message: string;
}

export interface LiveCanvasComplianceSummary {
  status: 'passed' | 'warnings' | 'failed';
  statusLabel: string;
  budgetLabel?: string;
  budgetRatio?: number;
  extraBadges?: readonly string[];
  metaLabel?: string;
  emptyPassMessage?: string;
  issues: readonly LiveCanvasComplianceIssue[];
}

export interface LiveCanvasShellProps<TMode extends string = string> {
  locale: StudioLocale;
  status: 'idle' | 'streaming' | 'commit_received' | 'committed' | 'interrupted' | 'conflict' | 'invalid';
  revisionLabel?: string;
  /** Monotonic item/block counter driving the non-intrusive sticky-scroll "new items below" pill. */
  itemCount: number;
  /** Enable sticky bottom scrolling on the stage container (typically for live visual modes). */
  stickyScrollEnabled?: boolean;
  /** Optional extra controls placed on the left side of the top toolbar (e.g. theme selector). */
  toolbarLeftExtra?: React.ReactNode;
  modes?: readonly LiveCanvasModeOption<TMode>[];
  activeMode?: TMode;
  onModeChange?: (mode: TMode) => void;
  /** Optional two-width responsive toggle (e.g. 375px mobile vs 677px desktop). */
  viewportWidth?: number;
  onToggleViewport?: () => void;
  viewportToggleTitle?: string;
  isCompactViewport?: boolean;
  darkMode?: boolean;
  onToggleDarkMode?: () => void;
  darkModeToggleTitle?: string;
  /** Optional warning/conflict banner above the main stage. */
  alertMessage?: string | null;
  /** Optional inline action button rendered on the right edge of the alert banner. */
  alertAction?: React.ReactNode;
  /** Optional collapsible compliance & budget summary section at the bottom. */
  compliance?: LiveCanvasComplianceSummary | null;
  /** Optional footer actions row (e.g. copy/export/publish CTAs). */
  footerActions?: React.ReactNode;
  /** Stage content (rendered inside sticky-scroll viewport when `useStageScrollWrapper` is true). */
  useStageScrollWrapper?: boolean;
  children: React.ReactNode;
}

/**
 * Reusable live-streaming creative canvas shell shared across Studio domain plugins.
 *
 * Encapsulates status/revision pills, mode switching, viewport & dark-mode toggles,
 * sticky bottom auto-follow ("N new items below" without fighting manual user scroll),
 * diagnostics banners, and collapsible compliance & budget drawers.
 */
export function LiveCanvasShell<TMode extends string = string>({
  locale,
  status,
  revisionLabel,
  itemCount,
  stickyScrollEnabled = true,
  toolbarLeftExtra,
  modes,
  activeMode,
  onModeChange,
  viewportWidth,
  onToggleViewport,
  viewportToggleTitle,
  isCompactViewport,
  darkMode,
  onToggleDarkMode,
  darkModeToggleTitle,
  alertMessage,
  alertAction,
  compliance,
  footerActions,
  useStageScrollWrapper = true,
  children,
}: LiveCanvasShellProps<TMode>) {
  const zh = locale === 'zh-CN';
  const isStreaming = status === 'streaming' || status === 'commit_received';
  const [showComplianceDrawer, setShowComplianceDrawer] = useState(false);

  const stageScroll = useStickyScroll<HTMLDivElement, HTMLDivElement>({
    enabled: useStageScrollWrapper && stickyScrollEnabled,
    initialPinned: true,
    bottomThresholdPx: 32,
  });

  const prevCountRef = useRef(0);
  const [unseenNewItems, setUnseenNewItems] = useState(0);

  useEffect(() => {
    if (itemCount > prevCountRef.current) {
      const delta = itemCount - prevCountRef.current;
      if (stageScroll.pinned) {
        setUnseenNewItems(0);
      } else {
        setUnseenNewItems((n) => n + delta);
      }
    } else if (itemCount === 0) {
      setUnseenNewItems(0);
    }
    prevCountRef.current = itemCount;
  }, [itemCount, stageScroll.pinned]);

  useEffect(() => {
    if (stageScroll.pinned && unseenNewItems > 0) {
      setUnseenNewItems(0);
    }
  }, [stageScroll.pinned, unseenNewItems]);

  const budgetRatio =
    typeof compliance?.budgetRatio === 'number'
      ? Math.max(0, Math.min(100, Math.round(compliance.budgetRatio)))
      : null;

  return (
    <div className="flex h-full min-h-0 flex-col gap-2.5">
      {/* Top Status & View Toolbar */}
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 rounded-xl border border-border/80 bg-card/85 px-2.5 py-2">
        <div className="flex min-w-0 items-center gap-1.5">
          {isStreaming ? (
            <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10.5px] font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
              <Loader2 className="size-3 animate-spin" />
              {zh ? '实时生成中' : 'Streaming'}
            </span>
          ) : status === 'conflict' || status === 'interrupted' || status === 'invalid' ? (
            <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-amber-500/15 px-2 py-0.5 text-[10.5px] font-semibold tabular-nums text-amber-600 dark:text-amber-400">
              <AlertTriangle className="size-3" />
              {status === 'conflict'
                ? zh
                  ? '版本冲突'
                  : 'Conflict'
                : status === 'interrupted'
                  ? zh
                    ? '已中断（草稿保留）'
                    : 'Interrupted'
                  : zh
                    ? '含格式诊断'
                    : 'Diagnostics'}
            </span>
          ) : (
            <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-emerald-500/12 px-2 py-0.5 text-[10.5px] font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
              <CheckCircle2 className="size-3" />
              {revisionLabel || (zh ? '已就绪' : 'Ready')}
            </span>
          )}
          {toolbarLeftExtra}
        </div>

        <div className="flex items-center gap-1">
          {modes && modes.length > 0 && onModeChange && (
            <div className="inline-flex rounded-lg border border-border/70 bg-muted/40 p-0.5 text-[10.5px]">
              {modes.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  disabled={m.disabled}
                  onClick={() => onModeChange(m.id)}
                  className={cn(
                    'cursor-pointer rounded-md px-2 py-0.5 font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-45',
                    activeMode === m.id
                      ? 'bg-background text-foreground shadow-2xs'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  {m.label}
                </button>
              ))}
            </div>
          )}

          {onToggleViewport && (
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-6"
              title={
                viewportToggleTitle ||
                (viewportWidth ? `${viewportWidth}px` : zh ? '切换视口尺寸' : 'Toggle viewport')
              }
              onClick={onToggleViewport}
            >
              {isCompactViewport ? <Smartphone className="size-3.5" /> : <Monitor className="size-3.5" />}
            </Button>
          )}

          {onToggleDarkMode && (
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-6"
              title={
                darkModeToggleTitle ||
                (darkMode ? (zh ? '切换浅色模式' : 'Light mode') : (zh ? '切换暗黑模式' : 'Dark mode'))
              }
              onClick={onToggleDarkMode}
            >
              {darkMode ? <Sun className="size-3.5 text-foreground/80" /> : <Moon className="size-3.5" />}
            </Button>
          )}
        </div>
      </div>

      {/* Conflict / Diagnostics Banner */}
      {alertMessage && (
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/35 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-700 dark:text-amber-300">
          <span className="min-w-0 flex-1">{alertMessage}</span>
          {alertAction && <div className="shrink-0">{alertAction}</div>}
        </div>
      )}

      {/* Main Stage */}
      <div className="relative flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-border/80 bg-muted/30">
        {useStageScrollWrapper ? (
          <div ref={stageScroll.scrollRef} className="min-h-0 flex-1 overflow-y-auto p-3 [scrollbar-gutter:stable]">
            <div ref={stageScroll.contentRef} className="flex flex-col items-center">
              {children}
            </div>
          </div>
        ) : (
          children
        )}

        {useStageScrollWrapper && stickyScrollEnabled && !stageScroll.pinned && unseenNewItems > 0 && (
          <button
            type="button"
            onClick={() => {
              stageScroll.pin(true);
              setUnseenNewItems(0);
            }}
            className="absolute right-4 bottom-3 inline-flex cursor-pointer items-center gap-1 rounded-full border border-emerald-500/40 bg-background/95 px-3 py-1 text-[11px] font-medium text-emerald-600 shadow-md backdrop-blur dark:text-emerald-400"
          >
            <ArrowDown className="size-3" />
            <span>{zh ? `下方新增 ${unseenNewItems} 个模块` : `${unseenNewItems} new item(s) below`}</span>
          </button>
        )}
      </div>

      {/* Bottom Compliance Meter & Actions */}
      {(compliance || footerActions) && (
        <div className="shrink-0 space-y-2 rounded-xl border border-border/80 bg-card/85 p-2.5">
          {compliance && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <button
                  type="button"
                  onClick={() => setShowComplianceDrawer((v) => !v)}
                  className="inline-flex cursor-pointer items-center gap-1.5 font-medium text-foreground hover:opacity-80"
                >
                  <ShieldCheck
                    className={cn(
                      'size-3.5',
                      compliance.status === 'failed'
                        ? 'text-destructive'
                        : compliance.status === 'warnings'
                          ? 'text-amber-500'
                          : 'text-emerald-500',
                    )}
                  />
                  <span className="tabular-nums">{compliance.statusLabel}</span>
                  {compliance.budgetLabel && (
                    <span className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] tabular-nums text-muted-foreground">
                      {compliance.budgetLabel}
                    </span>
                  )}
                  {(compliance.extraBadges ?? []).map((badge, idx) => (
                    <span
                      key={`${badge}-${idx}`}
                      className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] tabular-nums text-muted-foreground"
                    >
                      {badge}
                    </span>
                  ))}
                </button>
                {compliance.metaLabel && (
                  <span className="font-mono text-[10px] tabular-nums text-muted-foreground">{compliance.metaLabel}</span>
                )}
              </div>

              {budgetRatio !== null && (
                <div className="h-1 w-full overflow-hidden rounded-full bg-muted">
                  <div
                    style={{ width: `${budgetRatio}%` }}
                    className={cn(
                      'h-full rounded-full transition-[width] duration-200',
                      budgetRatio >= 95 ? 'bg-destructive' : budgetRatio >= 80 ? 'bg-amber-500' : 'bg-emerald-500',
                    )}
                  />
                </div>
              )}

              {showComplianceDrawer && (
                <div className="max-h-32 space-y-1 overflow-y-auto rounded-lg border bg-background/80 p-2 text-[11px]">
                  {compliance.issues.length === 0 ? (
                    <div className="text-emerald-600 dark:text-emerald-400">
                      {compliance.emptyPassMessage ||
                        (zh ? '全部实时规范检查通过。' : 'All live compliance checks passed.')}
                    </div>
                  ) : (
                    compliance.issues.map((issue, idx) => (
                      <div key={`${issue.ruleId}-${idx}`} className="flex items-start gap-1.5">
                        <span
                          className={cn(
                            'mt-0.5 shrink-0 rounded px-1 font-mono text-[9.5px] uppercase',
                            issue.severity === 'error'
                              ? 'bg-destructive/15 text-destructive'
                              : issue.severity === 'warning'
                                ? 'bg-amber-500/15 text-amber-600 dark:text-amber-400'
                                : 'bg-sky-500/15 text-sky-600 dark:text-sky-400',
                          )}
                        >
                          {issue.severity}
                        </span>
                        <span className="text-muted-foreground">{issue.message}</span>
                      </div>
                    ))
                  )}
                </div>
              )}
            </>
          )}
          {footerActions}
        </div>
      )}
    </div>
  );
}

export function LiveCanvasEmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="flex h-full min-h-[280px] flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-border/80 bg-muted/20 p-6 text-center">
      <div className="flex size-10 items-center justify-center rounded-xl border bg-background shadow-2xs">
        <Sparkles className="size-5 text-foreground/80" />
      </div>
      <div className="space-y-1">
        <div className="text-xs font-semibold text-foreground">{title}</div>
        <p className="max-w-xs text-[11px] leading-relaxed text-muted-foreground">{description}</p>
      </div>
    </div>
  );
}
