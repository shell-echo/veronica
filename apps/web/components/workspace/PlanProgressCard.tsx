'use client';

import React from 'react';
import { TraceCollapsible, TraceCollapsibleTrigger, TraceCollapsibleContent } from '@/components/ui/trace';
import {
  CheckCircle2,
  Circle,
  CircleDot,
  Loader2,
  AlertTriangle,
  ListChecks,
  Minimize2,
  SkipForward,
  RefreshCw,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';

export interface SessionPlanStep {
  id: string;
  title: string;
  status: 'pending' | 'in_progress' | 'done' | 'blocked' | 'skipped';
  note?: string;
  expected_deliverable?: string;
}

export interface SessionPlanRevision {
  revision: number;
  reason: string;
  updated_at?: number;
}

export interface SessionPlanState {
  goal?: string;
  steps: SessionPlanStep[];
  revision?: number;
  revision_reason?: string;
  revisions?: SessionPlanRevision[];
  updated_at?: number;
}

export interface PlanProgressCardProps {
  plan: SessionPlanState | null;
  compactedMessages?: number;
  inline?: boolean;
  defaultCollapsed?: boolean;
  /** True only while this exact plan revision is actively executing right now. */
  active?: boolean;
  /** Optional callback fired when user expands/collapses the plan card. */
  onOpenChange?: (open: boolean) => void;
}

export function PlanProgressCard({
  plan,
  compactedMessages = 0,
  inline = false,
  defaultCollapsed = false,
  active = false,
  onOpenChange,
}: PlanProgressCardProps) {
  const { t } = useI18n();

  if (!plan || !Array.isArray(plan.steps) || plan.steps.length === 0) {
    if (compactedMessages > 0 && !inline) {
      return (
        <div className="mx-4 my-2 flex items-center gap-1.5 rounded-lg border bg-muted/40 px-3 py-1.5 font-mono text-[11px] text-muted-foreground lg:mx-6">
          <Minimize2 className="size-3" />
          {t('workspace.plan.compactedNotice', { count: compactedMessages })}
        </div>
      );
    }
    return null;
  }

  const activeSteps = plan.steps.filter((s) => s.status !== 'skipped');
  const total = activeSteps.length > 0 ? activeSteps.length : plan.steps.length;
  const doneCount = activeSteps.filter((s) => s.status === 'done').length;
  const pct = Math.round((doneCount / Math.max(1, total)) * 100);
  const revision = typeof plan.revision === 'number' ? plan.revision : 1;
  const isAdapted = revision > 1;

  return (
    <TraceCollapsible defaultOpen={!defaultCollapsed} onOpenChange={onOpenChange}
      className={cn(
        'rounded-xl border shadow-2xs',
        inline ? 'border-border/70 bg-muted/20' : 'mx-4 mt-2.5 bg-card/95 lg:mx-6',
      )}
    >
      <TraceCollapsibleTrigger
        className={cn(
          'w-full justify-between gap-2 hover:bg-muted/35',
          inline ? 'px-3 py-2' : 'px-3.5 py-2.5',
        )}
      >
        <span className="flex min-w-0 items-center gap-2">
          <ListChecks className="size-3.5 shrink-0 text-primary" />
          <span className="min-w-0">
            <span className="flex flex-wrap items-center gap-1.5">
              <span className="text-xs font-semibold text-foreground">{t('workspace.plan.title')}</span>
              <Badge variant={doneCount === total ? 'success' : 'secondary'} className="h-4 px-1.5 font-mono text-[10px]">
                {doneCount}/{total}
              </Badge>
              {isAdapted && (
                <Badge
                  variant="outline"
                  className="h-4 gap-1 border-sky-500/35 bg-sky-500/10 px-1.5 text-[9.5px] font-medium text-sky-600 dark:text-sky-300"
                >
                  <RefreshCw className="size-2.5" />
                  {t('workspace.plan.adaptedBadge', { rev: revision })}
                </Badge>
              )}
              {compactedMessages > 0 && (
                <Badge variant="outline" className="h-4 gap-1 px-1.5 font-mono text-[9px]">
                  <Minimize2 className="size-2.5" />
                  {t('workspace.plan.compactedShort', { count: compactedMessages })}
                </Badge>
              )}
            </span>
            {plan.goal && <span className="mt-0.5 block truncate text-[11px] text-muted-foreground">{plan.goal}</span>}
          </span>
        </span>
      </TraceCollapsibleTrigger>
      <TraceCollapsibleContent className="m-0 space-y-2 border-t border-l-0 px-3.5 py-2.5">
        <Progress value={pct} className="h-1.5" indicatorClassName={pct === 100 ? 'bg-emerald-600' : 'bg-primary'} />
        {isAdapted && plan.revision_reason && (
          <div className="flex items-start gap-1.5 rounded-lg border border-sky-500/25 bg-sky-500/[0.06] px-2.5 py-1.5 text-[11px] leading-snug text-sky-700 dark:text-sky-300">
            <RefreshCw className="mt-0.5 size-3 shrink-0" />
            <span>
              <span className="font-medium">{t('workspace.plan.adaptedReasonLabel')}</span>
              {plan.revision_reason}
            </span>
          </div>
        )}
        <div className="space-y-1.5">
          {plan.steps.map((step, idx) => (
            <div
              key={step.id || idx}
              className={cn(
                'flex items-start gap-2 rounded-md px-2 py-1 text-xs',
                step.status === 'in_progress' && 'bg-primary/5',
                step.status === 'skipped' && 'opacity-65',
              )}
            >
              {step.status === 'done' ? (
                <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
              ) : step.status === 'in_progress' ? (
                active ? (
                  <Loader2 className="mt-0.5 size-3.5 shrink-0 animate-spin text-primary" />
                ) : (
                  <CircleDot className="mt-0.5 size-3.5 shrink-0 text-muted-foreground" />
                )
              ) : step.status === 'blocked' ? (
                <AlertTriangle className="mt-0.5 size-3.5 shrink-0 text-destructive" />
              ) : step.status === 'skipped' ? (
                <SkipForward className="mt-0.5 size-3.5 shrink-0 text-muted-foreground/70" />
              ) : (
                <Circle className="mt-0.5 size-3.5 shrink-0 text-muted-foreground/60" />
              )}
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span
                    className={cn(
                      'text-[11px] leading-snug',
                      step.status === 'done' || step.status === 'skipped'
                        ? 'text-muted-foreground line-through'
                        : step.status === 'in_progress'
                          ? 'font-medium text-foreground'
                          : 'text-foreground/85',
                    )}
                  >
                    {step.title}
                  </span>
                  {step.status === 'skipped' && (
                    <span className="rounded bg-muted px-1 py-0.5 text-[9px] text-muted-foreground">
                      {t('workspace.plan.stepSkipped')}
                    </span>
                  )}
                </div>
                {step.expected_deliverable && <div className="break-words text-xs">↳ {step.expected_deliverable}</div>}
                {step.note && <div className="mt-0.5 text-[10px] text-muted-foreground">{step.note}</div>}
              </div>
            </div>
          ))}
        </div>
      </TraceCollapsibleContent>
    </TraceCollapsible>
  );
}
