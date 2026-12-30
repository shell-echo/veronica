'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowDown,
  Box,
  CheckCircle2,
  Bot,
  Code2,
  FileCode2,
  FileText,
  FolderOpen,
  ListChecks,
  Loader2,
  Monitor,
  Play,
  Search,
  Globe,
  Terminal,
  Wrench,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { PlanProgressCard } from './PlanProgressCard';
import { CodeBlock, CodeBlockContent } from '@/components/ui/code-block';
import {
  Trace, TraceLine, TraceTitle, TraceIcon, TraceCollapsible,
  TraceCollapsibleTrigger, TraceCollapsibleContent,
} from '@/components/ui/trace';
import { cn } from '@/lib/utils';
import {
  extractPlanFromSteps,
  formatTerminalStdout,
  getSemanticStepTitle,
  resolveTraceSummaryState,
  type ExecutionStepItem,
} from '@/lib/workspace/toolPresentation';
import { isComputerToolName } from '@/lib/workspace/turnScope';
import { computeStepsScrollSignature } from '@/lib/workspace/stickyScroll';
import { useStickyScroll } from '@/lib/workspace/useStickyScroll';

function ToolStepIcon({ toolName, className }: { toolName: string; className?: string }) {
  switch (toolName) {
    case 'spawn_subagent':
      return <Bot className={className} />;
    case 'web_search':
      return <Search className={className} />;
    case 'web_fetch':
      return <Globe className={className} />;
    case 'sandbox_exec':
      return <Terminal className={className} />;
    case 'sandbox_python':
      return <Code2 className={className} />;
    case 'sandbox_str_replace':
    case 'sandbox_write_file':
      return <FileCode2 className={className} />;
    case 'sandbox_read_file':
      return <FileText className={className} />;
    case 'sandbox_glob':
    case 'sandbox_grep':
      return <Search className={className} />;
    case 'sandbox_verify_artifact':
      return <ListChecks className={className} />;
    case 'sandbox_list_files':
      return <FolderOpen className={className} />;
    case 'sandbox_ensure_capability':
      return <Box className={className} />;
    case 'update_plan':
      return <ListChecks className={className} />;
    default:
      return <Wrench className={className} />;
  }
}

export function ToolExecutionTrace({
  steps,
  live = false,
  interrupted = false,
  defaultExpanded = false,
  elapsedMs,
  onInspectStep,
  onReplayTurn,
  onUserInteract,
}: {
  steps: ExecutionStepItem[];
  live?: boolean;
  interrupted?: boolean;
  defaultExpanded?: boolean;
  elapsedMs?: number;
  onInspectStep?: (step: ExecutionStepItem) => void;
  onReplayTurn?: () => void;
  onUserInteract?: (keepExpanded: boolean) => void;
}) {
  const { locale, t } = useI18n();
  const [expanded, setExpanded] = useState(live || defaultExpanded);
  const [liveSec, setLiveSec] = useState(0);
  const prevLiveRef = useRef(live);
  const userPinnedOpenRef = useRef(defaultExpanded && !live);
  const onUserInteractRef = useRef(onUserInteract);
  onUserInteractRef.current = onUserInteract;
  // A manual toggle applies only to this phase. Finishing a call folds its details.
  const [overrides, setOverrides] = useState<Record<string, boolean>>({});

  const markUserKeptOpen = useCallback(() => {
    userPinnedOpenRef.current = true;
    onUserInteractRef.current?.(true);
  }, []);

  const handleUserScrollUnpin = useCallback(() => {
    if (live) {
      markUserKeptOpen();
    }
  }, [live, markUserKeptOpen]);

  const traceScroll = useStickyScroll<HTMLDivElement, HTMLOListElement>({
    enabled: expanded,
    initialPinned: live,
    bottomThresholdPx: 24,
    overflowThresholdPx: 8,
    onUserUnpin: handleUserScrollUnpin,
  });

  // Preserve expanded state if parent promotes defaultExpanded after live -> committed handoff
  useEffect(() => {
    if (defaultExpanded && !live) {
      userPinnedOpenRef.current = true;
      setExpanded(true);
    }
  }, [defaultExpanded, live]);

  // Auto-fold intermediate tool traces cleanly when live execution completes (unless user inspected/scrolled)
  useEffect(() => {
    if (!prevLiveRef.current && live) {
      userPinnedOpenRef.current = false;
      setExpanded(true);
      traceScroll.pin(true);
    }
    if (prevLiveRef.current && !live && !userPinnedOpenRef.current) {
      setExpanded(false);
    }
    prevLiveRef.current = live;
  }, [live, traceScroll.pin]);

  const stepsSignature = useMemo(() => computeStepsScrollSignature(steps), [steps]);

  // Reconcile scroll position on any step update (including parallel updates to earlier indices)
  useEffect(() => {
    if (!expanded) return;
    const rafId = window.requestAnimationFrame(() => traceScroll.reconcile());
    return () => window.cancelAnimationFrame(rafId);
  }, [expanded, live, stepsSignature, traceScroll.reconcile]);

  useEffect(() => {
    if (!live) {
      setLiveSec(0);
      return;
    }
    const start = Date.now();
    const timer = window.setInterval(() => {
      setLiveSec(Math.max(1, Math.floor((Date.now() - start) / 1000)));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [live]);

  if (!steps.length) return null;
  const active = steps.find(step => step.status === 'running');
  const zh = locale === 'zh-CN';
  const summaryState = resolveTraceSummaryState({ steps, live, interrupted, locale });
  const duration = elapsedMs != null && Number.isFinite(elapsedMs) && elapsedMs >= 0
    ? `${elapsedMs < 1000 ? '<1' : Math.round(elapsedMs / 1000)}${zh ? 's' : 's'}`
    : live && liveSec > 0
      ? `${liveSec}s`
      : null;

  const hasComputerSteps = steps.some((step) => isComputerToolName(step.toolName));

  return (
    <Trace className="text-xs text-muted-foreground">
      <TraceCollapsible
        open={expanded}
        onOpenChange={(next) => {
          userPinnedOpenRef.current = next;
          onUserInteractRef.current?.(next);
          setExpanded(next);
        }}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <TraceCollapsibleTrigger className="flex-wrap gap-2 py-1">
            {summaryState.tone === 'completed' && (
              <CheckCircle2 className="size-3.5 shrink-0 text-emerald-500" />
            )}
            {summaryState.tone === 'interrupted' && (
              <AlertTriangle className="size-3.5 shrink-0 text-amber-500" />
            )}
            {summaryState.tone === 'warning' && (
              <AlertTriangle className="size-3.5 shrink-0 text-amber-500/80" />
            )}
            <span
              className={cn(
                'font-medium',
                summaryState.tone === 'interrupted'
                  ? 'text-amber-600 dark:text-amber-400'
                  : 'text-foreground/85',
              )}
            >
              {summaryState.label}
            </span>
            {!live && duration && <span className="tabular-nums">· {zh ? `用时 ${duration}` : duration}</span>}
            <span className="tabular-nums">· {summaryState.stepCountLabel}</span>
            {live && duration && <span className="tabular-nums">· {duration}</span>}
            {summaryState.failedLabel && (
              <span className="tabular-nums text-amber-600 dark:text-amber-400">· {summaryState.failedLabel}</span>
            )}
            {live && <span className="inline-flex min-w-0 items-center gap-1.5">
              <Loader2 className="size-3 shrink-0 animate-spin" />
              <span className="truncate">{active ? getSemanticStepTitle(active, locale) : t('workspace.streamingLabel')}</span>
            </span>}
          </TraceCollapsibleTrigger>
          {!live && onReplayTurn && hasComputerSteps && (
            <button
              type="button"
              onClick={onReplayTurn}
              className="inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md border border-border/70 bg-muted/40 px-2 text-[11px] font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
              title={zh ? '在右侧电脑中回放本任务执行过程' : 'Replay this task in Computer panel'}
            >
              <Play className="size-2.5 fill-current" />
              <span>{zh ? '回放过程' : 'Replay'}</span>
            </button>
          )}
        </div>
        <TraceCollapsibleContent className="space-y-3">
          <div className="relative">
            <div
              ref={traceScroll.scrollRef}
              tabIndex={-1}
              data-testid="tool-trace-scroll"
              data-pinned={traceScroll.pinned ? 'true' : 'false'}
              className="app-scroll-viewport max-h-[min(42vh,340px)] overflow-y-auto overflow-x-hidden overscroll-contain [overflow-anchor:none] pr-1.5 outline-none"
            >
              <ol ref={traceScroll.contentRef} className="space-y-3 pb-1">
            {steps.map((step, index) => {
              const running = Boolean(live && step.status === 'running');
              const phase = `${index}:${step.id}:${step.status}`;
              const failedStep = step.status === 'error' || (!live && step.status === 'running');
              const plan = step.plan ?? (step.toolName === 'update_plan' ? extractPlanFromSteps([step]) : null);
              const showArgs = ['sandbox_write_file', 'sandbox_read_file', 'sandbox_str_replace', 'sandbox_list_files', 'web_search'].includes(step.toolName);
              const previous = steps.slice(0, index).findLast(other => other.toolName === step.toolName);
              const repeated = previous?.status === 'error';
              const hasLaterPlan = steps.slice(index + 1).some(
                (other) => other.plan || other.toolName === 'update_plan',
              );
              const semanticTitle = getSemanticStepTitle(step, locale);
              const showInlineArgs =
                ['sandbox_list_files', 'web_search'].includes(step.toolName) &&
                Boolean(step.argsPreview) &&
                !semanticTitle.includes(step.argsPreview.slice(0, 16));
              const formattedDetail =
                !running && step.detailText?.trim() && step.toolName !== 'spawn_subagent'
                  ? formatTerminalStdout(step.detailText, locale)
                  : null;
              return (
                <li key={step.id + ':' + index} className="space-y-1.5 [overflow-wrap:anywhere]">
                  {plan ? (
                    <>
                      {step.narration && <p className="leading-relaxed">{step.narration}</p>}
                      <PlanProgressCard
                        plan={plan}
                        inline
                        defaultCollapsed={!live || hasLaterPlan}
                        active={Boolean(live && !hasLaterPlan)}
                        onOpenChange={(open) => {
                          if (!open) return;
                          if (live) markUserKeptOpen();
                          if (index < steps.length - 1) {
                            traceScroll.unpin();
                          }
                        }}
                      />
                    </>
                  ) : (
                    <TraceCollapsible
                      open={overrides[phase] ?? running}
                      onOpenChange={(open) => {
                        setOverrides((prev) => ({ ...prev, [phase]: open }));
                        if (open) {
                          if (live) markUserKeptOpen();
                          if (index < steps.length - 1) {
                            traceScroll.unpin();
                          }
                        }
                      }}
                    >
                      <TraceCollapsibleTrigger title={step.summary || undefined}>
                        <TraceLine className="text-xs" status={running ? 'running' : failedStep ? 'error' : undefined}>
                          <TraceIcon><ToolStepIcon toolName={step.toolName} /></TraceIcon>
                          <TraceTitle className="font-medium">{semanticTitle}</TraceTitle>
                          {showInlineArgs && <span className="max-w-48 truncate text-muted-foreground">{step.argsPreview}</span>}
                          {repeated && <span>{zh ? '再次调用' : 'Called again'}</span>}
                          {running ? <Loader2 className="size-3 animate-spin" /> : failedStep
                            ? <AlertTriangle className="size-3" />
                            : <CheckCircle2 className="size-3 text-emerald-500" />}
                        </TraceLine>
                      </TraceCollapsibleTrigger>
                      <TraceCollapsibleContent className="space-y-1.5">
                        {step.narration && <p className="leading-relaxed">{step.narration}</p>}
                        {(showArgs || (step.toolName === 'spawn_subagent' && !live)) && step.argsPreview && <p className="font-mono text-[11px] text-muted-foreground/90">{step.argsPreview}</p>}
                        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                          <span className={cn('leading-relaxed', failedStep && 'text-destructive')}>
                            {running ? t('workspace.toolTrace.statusCalling') : step.summary}
                          </span>
                          {onInspectStep && !running && isComputerToolName(step.toolName) && (
                            <button type="button" onClick={() => onInspectStep(step)}
                              className="inline-flex cursor-pointer items-center gap-1 hover:text-foreground"
                              title={t('workspace.toolTrace.inspectInComputer')}>
                              <Monitor className="size-3" />{t('workspace.toolTrace.inspectInComputerShort')}
                            </button>
                          )}
                        </div>
                        {!!step.sources?.length && (
                          <TraceCollapsible
                            defaultOpen={step.sources.length === 1}
                            onOpenChange={(open) => {
                              if (!open) return;
                              if (live) markUserKeptOpen();
                              if (index < steps.length - 1) traceScroll.unpin();
                            }}
                          >
                            <TraceCollapsibleTrigger>{zh ? '查看来源' : 'View sources'}</TraceCollapsibleTrigger>
                            <TraceCollapsibleContent className="space-y-3">
                              {step.sources.map(source => (
                                <div key={source.source_id} className="space-y-0.5 leading-relaxed">
                                  <a className="text-foreground underline underline-offset-2" href={source.url}
                                    target="_blank" rel="noopener noreferrer">{source.title}</a>
                                  <p>{new URL(source.url).hostname}</p>
                                  {source.snippet && <p className="line-clamp-3">{source.snippet}</p>}
                                </div>
                              ))}
                            </TraceCollapsibleContent>
                          </TraceCollapsible>
                        )}
                        {!running && step.detailText?.trim() && (
                          <TraceCollapsible
                            onOpenChange={(open) => {
                              if (!open) return;
                              if (live) markUserKeptOpen();
                              if (index < steps.length - 1) traceScroll.unpin();
                            }}
                          >
                            <TraceCollapsibleTrigger>
                              {step.toolName === 'spawn_subagent'
                                ? (zh ? '查看审查结果' : 'View review')
                                : formattedDetail?.compactSummary
                                  ? `${t('workspace.toolTrace.viewOutput')} · ${formattedDetail.compactSummary}`
                                  : t('workspace.toolTrace.viewOutput')}
                            </TraceCollapsibleTrigger>
                            <TraceCollapsibleContent>
                              {step.toolName === 'spawn_subagent' ? (
                                <p className="max-h-64 overflow-auto whitespace-pre-wrap text-foreground">{step.detailText}</p>
                              ) : (
                                <CodeBlock size="sm" variant={failedStep ? 'destructive' : 'default'}>
                                  <CodeBlockContent wrap className="max-h-48">
                                    {formattedDetail ? formattedDetail.display : step.detailText}
                                  </CodeBlockContent>
                                </CodeBlock>
                              )}
                            </TraceCollapsibleContent>
                          </TraceCollapsible>
                        )}
                      </TraceCollapsibleContent>
                    </TraceCollapsible>
                  )}
                </li>
              );
            })}
              </ol>
            </div>
            {traceScroll.showJumpToLatest && (
              <div className="pointer-events-none absolute inset-x-0 bottom-0 flex justify-end bg-gradient-to-t from-background via-background/80 to-transparent pt-6 pb-1 pr-2">
                <button
                  type="button"
                  onClick={() => traceScroll.scrollToBottom()}
                  className="pointer-events-auto inline-flex h-6 cursor-pointer items-center gap-1 rounded-full border border-border/80 bg-card/95 px-2.5 text-[11px] font-medium text-foreground shadow-sm backdrop-blur-xs transition-colors hover:bg-accent"
                >
                  <ArrowDown className="size-3" />
                  <span>{live ? (zh ? '最新步骤' : 'Latest') : (zh ? '回到底部' : 'Bottom')}</span>
                </button>
              </div>
            )}
          </div>
        </TraceCollapsibleContent>
      </TraceCollapsible>
    </Trace>
  );
}
