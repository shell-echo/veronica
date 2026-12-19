'use client';

import React, { useState } from 'react';
import {
  CheckCircle2,
  Circle,
  Loader2,
  AlertTriangle,
  ListChecks,
  ChevronDown,
  ChevronUp,
  Minimize2,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';

export interface SessionPlanStep {
  id: string;
  title: string;
  status: 'pending' | 'in_progress' | 'done' | 'blocked';
  note?: string;
}

export interface SessionPlanState {
  goal?: string;
  steps: SessionPlanStep[];
  updated_at?: number;
}

export interface PlanProgressCardProps {
  plan: SessionPlanState | null;
  compactedMessages?: number;
}

export function PlanProgressCard({ plan, compactedMessages = 0 }: PlanProgressCardProps) {
  const { t } = useI18n();
  const [collapsed, setCollapsed] = useState(false);

  if (!plan || !Array.isArray(plan.steps) || plan.steps.length === 0) {
    if (compactedMessages > 0) {
      return (
        <div className="mx-6 mt-2 flex items-center gap-1.5 rounded-lg border bg-muted/40 px-3 py-1.5 font-mono text-[11px] text-muted-foreground">
          <Minimize2 className="size-3" />
          {t('workspace.plan.compactedNotice', { count: compactedMessages })}
        </div>
      );
    }
    return null;
  }

  const total = plan.steps.length;
  const doneCount = plan.steps.filter((s) => s.status === 'done').length;
  const pct = Math.round((doneCount / Math.max(1, total)) * 100);

  return (
    <div className="mx-4 mt-2.5 rounded-xl border bg-card/95 shadow-2xs lg:mx-6">
      <button
        type="button"
        onClick={() => setCollapsed((v) => !v)}
        className="flex w-full items-center justify-between gap-2 px-3.5 py-2.5 text-left"
      >
        <div className="flex min-w-0 items-center gap-2">
          <ListChecks className="size-4 shrink-0 text-primary" />
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-foreground">{t('workspace.plan.title')}</span>
              <Badge variant={doneCount === total ? 'success' : 'secondary'} className="h-4 px-1.5 font-mono text-[10px]">
                {doneCount}/{total}
              </Badge>
              {compactedMessages > 0 && (
                <Badge variant="outline" className="h-4 gap-1 px-1.5 font-mono text-[9px]">
                  <Minimize2 className="size-2.5" />
                  {t('workspace.plan.compactedShort', { count: compactedMessages })}
                </Badge>
              )}
            </div>
            {plan.goal && <div className="mt-0.5 truncate text-[11px] text-muted-foreground">{plan.goal}</div>}
          </div>
        </div>
        {collapsed ? (
          <ChevronDown className="size-4 shrink-0 text-muted-foreground" />
        ) : (
          <ChevronUp className="size-4 shrink-0 text-muted-foreground" />
        )}
      </button>

      {!collapsed && (
        <div className="space-y-2 border-t px-3.5 py-2.5">
          <Progress value={pct} className="h-1.5" indicatorClassName={pct === 100 ? 'bg-emerald-600' : 'bg-primary'} />
          <div className="space-y-1.5">
            {plan.steps.map((step, idx) => (
              <div
                key={step.id || idx}
                className={cn(
                  'flex items-start gap-2 rounded-md px-2 py-1 text-xs',
                  step.status === 'in_progress' && 'bg-primary/5',
                )}
              >
                {step.status === 'done' ? (
                  <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                ) : step.status === 'in_progress' ? (
                  <Loader2 className="mt-0.5 size-3.5 shrink-0 animate-spin text-primary" />
                ) : step.status === 'blocked' ? (
                  <AlertTriangle className="mt-0.5 size-3.5 shrink-0 text-destructive" />
                ) : (
                  <Circle className="mt-0.5 size-3.5 shrink-0 text-muted-foreground/60" />
                )}
                <div className="min-w-0 flex-1">
                  <div
                    className={cn(
                      'text-[11px] leading-snug',
                      step.status === 'done'
                        ? 'text-muted-foreground line-through'
                        : step.status === 'in_progress'
                          ? 'font-medium text-foreground'
                          : 'text-foreground/85',
                    )}
                  >
                    {step.title}
                  </div>
                  {step.note && <div className="mt-0.5 text-[10px] text-muted-foreground">{step.note}</div>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
