'use client';

import React, { useState } from 'react';
import {
  AlertTriangle,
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
}: {
  steps: ExecutionStepItem[];
  live?: boolean;
  defaultExpanded?: boolean;
  elapsedMs?: number;
  onInspectStep?: (step: ExecutionStepItem) => void;
}) {
  const { locale, t } = useI18n();
  const [expanded, setExpanded] = useState(live || defaultExpanded);
  // A manual toggle applies only to this phase. Finishing a call folds its details.
  const [overrides, setOverrides] = useState<Record<string, boolean>>({});
  if (!steps.length) return null;
  const active = steps.find(step => step.status === 'running');
  const failed = steps.filter(step => step.status === 'error').length;
  const zh = locale === 'zh-CN';
  const count = steps.length;
  const duration = elapsedMs != null && Number.isFinite(elapsedMs) && elapsedMs >= 0
    ? `${elapsedMs < 1000 ? '<1' : Math.round(elapsedMs / 1000)}${zh ? ' 秒' : 's'}` : null;

  return (
    <Trace className="text-xs text-muted-foreground">
      <TraceCollapsible open={expanded} onOpenChange={setExpanded}>
        <TraceCollapsibleTrigger className="flex-wrap gap-2 py-1">
          <span className="font-medium">{t(expanded ? 'workspace.toolTrace.collapse' : 'workspace.toolTrace.expand')}</span>
          <span>· {zh ? `${count} 项` : `${count} steps`}</span>
          {duration && <span>· {duration}</span>}
          {failed > 0 && <span className="text-amber-600 dark:text-amber-400">· {zh ? `${failed} 项未成功` : `${failed} failed`}</span>}
          {live && <span className="inline-flex min-w-0 items-center gap-1.5">
            <Loader2 className="size-3 shrink-0 animate-spin" />
            <span className="truncate">{active ? getToolDisplayName(active.toolName, locale) : t('workspace.streamingLabel')}</span>
          </span>}
        </TraceCollapsibleTrigger>
        <TraceCollapsibleContent className="space-y-3">
          <ol className="space-y-3">
            {steps.map((step, index) => {
              const running = step.status === 'running';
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
                      <PlanProgressCard plan={plan} inline defaultCollapsed={!live || hasLaterPlan} />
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
                          {onInspectStep && !running && step.toolName.startsWith('sandbox_') && (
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
        </TraceCollapsibleContent>
      </TraceCollapsible>
    </Trace>
  );
}
