'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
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
  getToolDisplayName,
  type ExecutionStepItem,
} from '@/lib/workspace/toolPresentation';
import { isComputerToolName } from '@/lib/workspace/turnScope';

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
  defaultExpanded = false,
  elapsedMs,
  onInspectStep,
  onReplayTurn,
}: {
  steps: ExecutionStepItem[];
  live?: boolean;
  defaultExpanded?: boolean;
  elapsedMs?: number;
  onInspectStep?: (step: ExecutionStepItem) => void;
  onReplayTurn?: () => void;
}) {
  const { locale, t } = useI18n();
  const [expanded, setExpanded] = useState(live || defaultExpanded);
  const [liveSec, setLiveSec] = useState(0);
  const prevLiveRef = useRef(live);
  const userPinnedOpenRef = useRef(false);
  // A manual toggle applies only to this phase. Finishing a call folds its details.
  const [overrides, setOverrides] = useState<Record<string, boolean>>({});
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const listRef = useRef<HTMLOListElement | null>(null);
  const pinnedToBottomRef = useRef(live);
  const [pinnedToBottom, setPinnedToBottom] = useState(live);
  const [showJumpToLatest, setShowJumpToLatest] = useState(false);
  const programmaticTargetRef = useRef<number | null>(null);
  const smoothToBottomRef = useRef(false);

  const BOTTOM_SNAP_PX = 24;

  const isNearBottom = (el: HTMLElement) =>
    el.scrollHeight - el.scrollTop - el.clientHeight <= BOTTOM_SNAP_PX;

  const hasOverflow = (el: HTMLElement) =>
    el.scrollHeight - el.clientHeight > 8;

  const syncScrollIndicators = useCallback((el: HTMLElement) => {
    const near = isNearBottom(el);
    const overflow = hasOverflow(el);
    pinnedToBottomRef.current = near;
    setPinnedToBottom(near);
    setShowJumpToLatest(!near && overflow);
  }, []);

  const snapToBottom = useCallback((smooth = false) => {
    const el = scrollRef.current;
    if (!el) return;
    const maxTop = Math.max(0, el.scrollHeight - el.clientHeight);
    pinnedToBottomRef.current = true;
    setPinnedToBottom(true);
    setShowJumpToLatest(false);
    if (smooth) {
      if (isNearBottom(el)) {
        smoothToBottomRef.current = false;
        programmaticTargetRef.current = null;
        return;
      }
      smoothToBottomRef.current = true;
      programmaticTargetRef.current = maxTop;
      el.scrollTo({ top: maxTop, behavior: 'smooth' });
      return;
    }
    smoothToBottomRef.current = false;
    if (Math.abs(el.scrollTop - maxTop) > 1) {
      programmaticTargetRef.current = maxTop;
      el.scrollTop = maxTop;
    }
  }, []);

  const handleTraceScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    if (smoothToBottomRef.current) {
      if (isNearBottom(el)) {
        smoothToBottomRef.current = false;
        programmaticTargetRef.current = null;
        pinnedToBottomRef.current = true;
        setPinnedToBottom(true);
        setShowJumpToLatest(false);
      }
      return;
    }
    if (programmaticTargetRef.current !== null) {
      if (Math.abs(el.scrollTop - programmaticTargetRef.current) <= 4 || isNearBottom(el)) {
        if (isNearBottom(el)) {
          programmaticTargetRef.current = null;
          pinnedToBottomRef.current = true;
          setPinnedToBottom(true);
          setShowJumpToLatest(false);
        }
        return;
      }
      programmaticTargetRef.current = null;
    }
    syncScrollIndicators(el);
  }, [syncScrollIndicators]);

  const unlockManualScroll = useCallback(() => {
    smoothToBottomRef.current = false;
    programmaticTargetRef.current = null;
  }, []);

  const handleTraceWheel = useCallback((e: React.WheelEvent<HTMLDivElement>) => {
    if (e.deltaY < 0) {
      unlockManualScroll();
      const el = scrollRef.current;
      if (el && hasOverflow(el)) {
        pinnedToBottomRef.current = false;
        setPinnedToBottom(false);
        setShowJumpToLatest(true);
      }
    }
  }, [unlockManualScroll]);

  // Auto-fold intermediate tool traces cleanly when live execution completes (unless user pinned open)
  useEffect(() => {
    if (!prevLiveRef.current && live) {
      pinnedToBottomRef.current = true;
      setPinnedToBottom(true);
    }
    if (prevLiveRef.current && !live && !userPinnedOpenRef.current) {
      setExpanded(false);
    }
    prevLiveRef.current = live;
  }, [live]);

  const lastStep = steps[steps.length - 1];
  const stepsTailSignature = `${steps.length}:${lastStep?.id ?? ''}:${lastStep?.status ?? ''}:${lastStep?.summary?.length ?? 0}:${lastStep?.detailText?.length ?? 0}`;

  // Keep trace stuck to latest step while pinned; update jump pill when manually scrolled up
  useEffect(() => {
    if (!expanded) {
      setShowJumpToLatest(false);
      return;
    }
    const el = scrollRef.current;
    const listEl = listRef.current;
    if (!el) return;

    const reconcile = () => {
      if (pinnedToBottomRef.current) {
        snapToBottom(false);
      } else {
        setShowJumpToLatest(hasOverflow(el) && !isNearBottom(el));
      }
    };

    const rafId = window.requestAnimationFrame(reconcile);
    if (typeof ResizeObserver === 'undefined' || !listEl) {
      return () => window.cancelAnimationFrame(rafId);
    }
    const observer = new ResizeObserver(reconcile);
    observer.observe(listEl);
    observer.observe(el);
    return () => {
      window.cancelAnimationFrame(rafId);
      observer.disconnect();
    };
  }, [expanded, live, stepsTailSignature, snapToBottom]);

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
  const failed = steps.filter(step => step.status === 'error').length;
  const zh = locale === 'zh-CN';
  const count = steps.length;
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
          if (!live && next) userPinnedOpenRef.current = true;
          setExpanded(next);
        }}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <TraceCollapsibleTrigger className="flex-wrap gap-2 py-1">
            {!live && failed === 0 && (
              <CheckCircle2 className="size-3.5 shrink-0 text-emerald-500" />
            )}
            <span className="font-medium text-foreground/85">
              {live
                ? (zh ? '执行过程' : 'Running steps')
                : duration
                  ? (zh ? `已工作 ${duration}` : `Worked for ${duration}`)
                  : t(expanded ? 'workspace.toolTrace.collapse' : 'workspace.toolTrace.expand')}
            </span>
            <span>· {zh ? `${count} 步` : `${count} steps`}</span>
            {live && duration && <span>· {duration}</span>}
            {failed > 0 && <span className="text-amber-600 dark:text-amber-400">· {zh ? `${failed} 项未成功` : `${failed} failed`}</span>}
            {live && <span className="inline-flex min-w-0 items-center gap-1.5">
              <Loader2 className="size-3 shrink-0 animate-spin" />
              <span className="truncate">{active ? getToolDisplayName(active.toolName, locale) : t('workspace.streamingLabel')}</span>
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
              ref={scrollRef}
              onScroll={handleTraceScroll}
              onWheel={handleTraceWheel}
              onPointerDown={unlockManualScroll}
              onTouchStart={unlockManualScroll}
              data-testid="tool-trace-scroll"
              data-pinned={pinnedToBottom ? 'true' : 'false'}
              className="max-h-[min(42vh,340px)] overflow-y-auto overscroll-contain pr-1.5"
            >
              <ol ref={listRef} className="space-y-3 pb-1">
            {steps.map((step, index) => {
              const running = Boolean(live && step.status === 'running');
              const phase = `${index}:${step.id}:${step.status}`;
              const failedStep = step.status === 'error';
              const plan = step.plan ?? (step.toolName === 'update_plan' ? extractPlanFromSteps([step]) : null);
              const showArgs = ['sandbox_write_file', 'sandbox_read_file', 'sandbox_str_replace', 'sandbox_list_files', 'web_search'].includes(step.toolName);
              const previous = steps.slice(0, index).findLast(other => other.toolName === step.toolName);
              const repeated = previous?.status === 'error';
              const hasLaterPlan = steps.slice(index + 1).some(
                (other) => other.plan || other.toolName === 'update_plan',
              );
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
                      />
                    </>
                  ) : (
                    <TraceCollapsible
                      open={overrides[phase] ?? running}
                      onOpenChange={open => setOverrides(prev => ({ ...prev, [phase]: open }))}
                    >
                      <TraceCollapsibleTrigger title={step.summary || undefined}>
                        <TraceLine className="text-xs" status={running ? 'running' : failedStep ? 'error' : undefined}>
                          <TraceIcon><ToolStepIcon toolName={step.toolName} /></TraceIcon>
                          <TraceTitle className="font-medium">{getToolDisplayName(step.toolName, locale)}</TraceTitle>
                          {showArgs && step.argsPreview && <span className="max-w-48 truncate text-muted-foreground">{step.argsPreview}</span>}
                          {repeated && <span>{zh ? '再次调用' : 'Called again'}</span>}
                          {running ? <Loader2 className="size-3 animate-spin" /> : failedStep
                            ? <AlertTriangle className="size-3" />
                            : <CheckCircle2 className="size-3 text-emerald-500" />}
                        </TraceLine>
                      </TraceCollapsibleTrigger>
                      <TraceCollapsibleContent className="space-y-1.5">
                        {step.narration && <p className="leading-relaxed">{step.narration}</p>}
                        {(showArgs || (step.toolName === 'spawn_subagent' && !live)) && step.argsPreview && <p>{step.argsPreview}</p>}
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
                          <TraceCollapsible defaultOpen={step.sources.length === 1}>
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
                          <TraceCollapsible>
                            <TraceCollapsibleTrigger>
                              {step.toolName === 'spawn_subagent'
                                ? (zh ? '查看审查结果' : 'View review')
                                : t('workspace.toolTrace.viewOutput')}
                            </TraceCollapsibleTrigger>
                            <TraceCollapsibleContent>
                              {step.toolName === 'spawn_subagent' ? (
                                <p className="max-h-64 overflow-auto whitespace-pre-wrap text-foreground">{step.detailText}</p>
                              ) : (
                                <CodeBlock size="sm" variant={failedStep ? 'destructive' : 'default'}>
                                  <CodeBlockContent wrap className="max-h-40">{step.detailText}</CodeBlockContent>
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
            {showJumpToLatest && (
              <div className="pointer-events-none absolute inset-x-0 bottom-0 flex justify-end bg-gradient-to-t from-background via-background/80 to-transparent pt-6 pb-1 pr-2">
                <button
                  type="button"
                  onClick={() => snapToBottom(true)}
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
