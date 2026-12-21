'use client';

import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  Box,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  FileCode2,
  FileText,
  FolderOpen,
  ListChecks,
  Loader2,
  Monitor,
  Terminal,
  Wrench,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import {
  getToolDisplayName,
  type ExecutionStepItem,
} from '@/lib/workspace/toolPresentation';

function ToolStepIcon({ toolName, className }: { toolName: string; className?: string }) {
  switch (toolName) {
    case 'sandbox_exec':
      return <Terminal className={className} />;
    case 'sandbox_python':
      return <Code2 className={className} />;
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
  onInspectStep,
}: {
  steps: ExecutionStepItem[];
  live?: boolean;
  defaultExpanded?: boolean;
  onInspectStep?: (step: ExecutionStepItem) => void;
}) {
  const { locale, t } = useI18n();
  const [expanded, setExpanded] = useState(live || defaultExpanded);
  const [openDetails, setOpenDetails] = useState<Record<string, boolean>>({});

  const stats = useMemo(() => {
    let running = 0;
    let failed = 0;
    let succeeded = 0;
    const distinctLabels: string[] = [];
    for (const s of steps) {
      if (s.status === 'running') running += 1;
      else if (s.status === 'error') failed += 1;
      else succeeded += 1;
      const label = getToolDisplayName(s.toolName, locale);
      if (!distinctLabels.includes(label)) distinctLabels.push(label);
    }
    const activeStep = [...steps].reverse().find((s) => s.status === 'running') ?? steps[steps.length - 1];
    return { running, failed, succeeded, distinctLabels, activeStep };
  }, [steps, locale]);

  if (steps.length === 0) return null;

  const isRunning = live && stats.running > 0;
  const labelSummary = stats.distinctLabels.slice(0, 3).join(locale === 'zh-CN' ? '、' : ', ');
  const isOpen = live ? true : expanded;

  const headerText = isRunning
    ? t('workspace.toolTrace.runningHeader', {
        tool: stats.activeStep ? getToolDisplayName(stats.activeStep.toolName, locale) : '',
        done: stats.succeeded + stats.failed,
        total: steps.length,
      })
    : stats.failed > 0
      ? t('workspace.toolTrace.completedWithErrors', {
          count: steps.length,
          failed: stats.failed,
          tools: labelSummary,
        })
      : t('workspace.toolTrace.completed', {
          count: steps.length,
          tools: labelSummary,
        });

  return (
    <div
      className={cn(
        'rounded-xl border text-xs transition-colors',
        isRunning
          ? 'border-sky-500/35 bg-sky-500/[0.04]'
          : stats.failed > 0
            ? 'border-amber-500/30 bg-amber-500/[0.03]'
            : 'border-border/70 bg-muted/25',
      )}
    >
      <button
        type="button"
        onClick={() => {
          if (!live) setExpanded((v) => !v);
        }}
        className={cn(
          'flex w-full items-center justify-between gap-2 px-3 py-2 text-left',
          !live && 'cursor-pointer hover:bg-muted/40',
          isOpen && 'border-b border-border/50',
        )}
      >
        <div className="flex min-w-0 items-center gap-2">
          {isRunning ? (
            <Loader2 className="size-3.5 shrink-0 animate-spin text-sky-500" />
          ) : stats.failed > 0 ? (
            <AlertTriangle className="size-3.5 shrink-0 text-amber-500" />
          ) : (
            <CheckCircle2 className="size-3.5 shrink-0 text-emerald-500" />
          )}
          <span className="truncate font-medium text-foreground/90">{headerText}</span>
        </div>
        {!live && (
          <span className="inline-flex shrink-0 items-center gap-1 text-[11px] text-muted-foreground">
            <span>{isOpen ? t('workspace.toolTrace.collapse') : t('workspace.toolTrace.expand')}</span>
            {isOpen ? <ChevronDown className="size-3" /> : <ChevronRight className="size-3" />}
          </span>
        )}
      </button>

      {isOpen && (
        <div className={cn('divide-y divide-border/40 px-3 py-1', live && 'max-h-[210px] overflow-y-auto')}>
          {steps.map((step) => {
            const label = getToolDisplayName(step.toolName, locale);
            const detailVisible = Boolean(openDetails[step.id]);
            const hasDetail = Boolean(step.detailText && step.detailText.trim());
            return (
              <div key={step.id} className="space-y-1 py-2">
                {step.narration && (
                  <p className="text-[11px] leading-relaxed text-muted-foreground">{step.narration}</p>
                )}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex min-w-0 items-start gap-2">
                    <div className="mt-0.5 shrink-0">
                      {step.status === 'running' ? (
                        <Loader2 className="size-3 animate-spin text-sky-500" />
                      ) : step.status === 'error' ? (
                        <AlertTriangle className="size-3 text-amber-500" />
                      ) : (
                        <CheckCircle2 className="size-3 text-emerald-500" />
                      )}
                    </div>
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="inline-flex items-center gap-1 font-medium text-foreground">
                          <ToolStepIcon toolName={step.toolName} className="size-3 text-muted-foreground" />
                          {label}
                        </span>
                        {step.argsPreview && (
                          <code className="max-w-[340px] truncate rounded bg-muted/70 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                            {step.argsPreview}
                          </code>
                        )}
                      </div>
                      <p
                        className={cn(
                          'text-[11px] leading-snug',
                          step.status === 'error'
                            ? 'text-amber-600 dark:text-amber-400'
                            : 'text-muted-foreground',
                        )}
                      >
                        {step.status === 'running' ? t('workspace.toolTrace.stepRunning') : step.summary}
                      </p>
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-1">
                    {onInspectStep && step.status !== 'running' && (
                      <button
                        type="button"
                        onClick={() => onInspectStep(step)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded px-1.5 py-0.5 text-[10px] text-sky-600 transition-colors hover:bg-sky-500/10 dark:text-sky-400"
                        title={t('workspace.toolTrace.inspectInComputer')}
                      >
                        <Monitor className="size-2.5" />
                        <span>{t('workspace.toolTrace.inspectInComputerShort')}</span>
                      </button>
                    )}
                    {hasDetail && step.status !== 'running' && (
                      <button
                        type="button"
                        onClick={() =>
                          setOpenDetails((prev) => ({
                            ...prev,
                            [step.id]: !prev[step.id],
                          }))
                        }
                        className="shrink-0 cursor-pointer rounded px-1.5 py-0.5 text-[10px] text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                      >
                        {detailVisible ? t('workspace.toolTrace.hideOutput') : t('workspace.toolTrace.viewOutput')}
                      </button>
                    )}
                  </div>
                </div>

                {detailVisible && step.detailText && (
                  <pre className="mt-1 max-h-40 overflow-auto rounded-lg border bg-background/80 p-2 font-mono text-[10px] leading-relaxed text-muted-foreground whitespace-pre-wrap break-words">
                    {step.detailText}
                  </pre>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
