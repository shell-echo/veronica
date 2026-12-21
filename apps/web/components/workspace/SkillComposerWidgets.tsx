'use client';

import React, { useState } from 'react';
import {
  Sparkles,
  SlidersHorizontal,
  ChevronDown,
  ChevronUp,
  MessageSquarePlus,
  CornerDownRight,
  Check,
  Route,
  Wrench,
  Activity,
  CheckCircle2,
  X,
} from 'lucide-react';
import {
  resolveLocalizedText,
  type StudioLocale,
  type WorkspaceSkill,
} from '@/plugins/registry';
import type { FollowUpSuggestionBlock } from '@/lib/workspace/followups';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';

export interface SkillIntakeBarProps {
  skill: WorkspaceSkill;
  answers: Record<string, string[]>;
  locale: StudioLocale;
  onToggleAnswer: (questionId: string, optionValue: string, multiSelect?: boolean) => void;
  onClearAnswers: () => void;
}

export function SkillIntakeBar({
  skill,
  answers,
  locale,
  onToggleAnswer,
  onClearAnswers,
}: SkillIntakeBarProps) {
  const { t } = useI18n();
  const [collapsed, setCollapsed] = useState(false);
  const questions = skill.intakeQuestions ?? [];
  if (questions.length === 0) return null;

  const selectedCount = Object.values(answers).reduce((acc, arr) => acc + arr.length, 0);

  return (
    <div className="rounded-lg border bg-card/90 px-3 py-2 shadow-2xs">
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setCollapsed((v) => !v)}
          className="inline-flex items-center gap-1.5 text-[11px] font-medium text-foreground"
        >
          <SlidersHorizontal className="size-3 text-muted-foreground" />
          <span>
            {t('workspace.intakeTitle', { skill: resolveLocalizedText(skill.name, locale) })}
          </span>
          {selectedCount > 0 && (
            <Badge variant="secondary" className="h-4 px-1.5 font-mono text-[9px]">
              {selectedCount}
            </Badge>
          )}
          {collapsed ? <ChevronDown className="size-3 text-muted-foreground" /> : <ChevronUp className="size-3 text-muted-foreground" />}
        </button>
        {selectedCount > 0 && (
          <button
            type="button"
            onClick={onClearAnswers}
            className="text-[10px] text-muted-foreground hover:text-foreground"
          >
            {t('workspace.intakeReset')}
          </button>
        )}
      </div>

      {!collapsed && (
        <div className="mt-2 space-y-1.5">
          {questions.map((q) => {
            const picked = answers[q.id] ?? [];
            return (
              <div key={q.id} className="flex flex-wrap items-center gap-1.5 text-[11px]">
                <span className="shrink-0 font-medium text-muted-foreground">
                  {resolveLocalizedText(q.label, locale)}:
                </span>
                {q.options.map((opt) => {
                  const isSelected = picked.includes(opt.value);
                  return (
                    <button
                      key={opt.value}
                      type="button"
                      onClick={() => onToggleAnswer(q.id, opt.value, q.multiSelect)}
                      className={cn(
                        'inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] transition-colors',
                        isSelected
                          ? 'border-foreground/40 bg-primary text-primary-foreground'
                          : 'border-border bg-background text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                      )}
                    >
                      {isSelected && <Check className="size-2.5" />}
                      {resolveLocalizedText(opt.label, locale)}
                    </button>
                  );
                })}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export interface IntentDetectionBarProps {
  skills: WorkspaceSkill[];
  locale: StudioLocale;
  onActivateSkill: (skill: WorkspaceSkill) => void;
  onDismiss: () => void;
}

export function IntentDetectionBar({
  skills,
  locale,
  onActivateSkill,
  onDismiss,
}: IntentDetectionBarProps) {
  const { t } = useI18n();
  if (skills.length === 0) return null;

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-primary/25 bg-primary/5 px-3 py-1.5 text-xs">
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="inline-flex items-center gap-1 text-[11px] font-medium text-foreground">
          <Sparkles className="size-3.5 text-primary" />
          {t('workspace.intentDetectedLabel')}
        </span>
        {skills.map((skill) => (
          <Button
            key={skill.id}
            type="button"
            variant="secondary"
            size="xs"
            className="h-6 gap-1 px-2 text-[11px]"
            onClick={() => onActivateSkill(skill)}
          >
            <span>{resolveLocalizedText(skill.name, locale)}</span>
            <span className="font-mono text-[10px] text-muted-foreground">{skill.slashCommand}</span>
          </Button>
        ))}
      </div>
      <button
        type="button"
        onClick={onDismiss}
        className="text-muted-foreground hover:text-foreground"
        aria-label="dismiss"
      >
        <X className="size-3.5" />
      </button>
    </div>
  );
}

export interface SlashCommandPaletteProps {
  skills: WorkspaceSkill[];
  selectedIndex: number;
  locale: StudioLocale;
  onSelectSkill: (skill: WorkspaceSkill) => void;
}

export function SlashCommandPalette({
  skills,
  selectedIndex,
  locale,
  onSelectSkill,
}: SlashCommandPaletteProps) {
  const { t } = useI18n();
  if (skills.length === 0) return null;

  return (
    <div className="absolute right-0 bottom-full left-0 z-30 mb-2 overflow-hidden rounded-xl border bg-popover text-popover-foreground shadow-lg">
      <div className="flex items-center justify-between border-b bg-muted/40 px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
        <span>{t('workspace.slashPaletteTitle')}</span>
        <span className="font-mono">{t('workspace.slashPaletteHint')}</span>
      </div>
      <div className="max-h-80 overflow-y-auto p-1">
        {skills.map((skill, idx) => {
          const highlighted = idx === selectedIndex;
          return (
            <button
              key={skill.id}
              type="button"
              onMouseDown={(e) => {
                e.preventDefault();
                onSelectSkill(skill);
              }}
              className={cn(
                'flex w-full items-center justify-between gap-3 rounded-lg px-2.5 py-2 text-left transition-colors',
                highlighted ? 'bg-accent text-accent-foreground' : 'hover:bg-accent/60',
              )}
            >
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-primary/10 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-foreground">
                    {skill.slashCommand}
                  </span>
                  <span className="truncate text-xs font-medium">
                    {resolveLocalizedText(skill.name, locale)}
                  </span>
                </div>
                <div className="mt-0.5 truncate text-[11px] text-muted-foreground">
                  {resolveLocalizedText(skill.description, locale)}
                </div>
              </div>
              {skill.requiredSandboxCapabilities && skill.requiredSandboxCapabilities.length > 0 && (
                <Badge variant="outline" className="shrink-0 font-mono text-[9px]">
                  sandbox:{skill.requiredSandboxCapabilities[0]}
                </Badge>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export interface FollowUpBarProps {
  parsedFollowUps: FollowUpSuggestionBlock[];
  activeSkill: WorkspaceSkill | null;
  locale: StudioLocale;
  disabled: boolean;
  onSelectFollowUp: (text: string) => void;
}

export function FollowUpBar({
  parsedFollowUps,
  activeSkill,
  locale,
  disabled,
  onSelectFollowUp,
}: FollowUpBarProps) {
  const { t } = useI18n();
  const skillFollowUps = (activeSkill?.followUpSuggestions ?? [])
    .map((item) => resolveLocalizedText(item, locale))
    .filter(Boolean);

  if (parsedFollowUps.length === 0 && skillFollowUps.length === 0) {
    return null;
  }

  return (
    <div className="ml-10 space-y-2.5 rounded-xl border border-border/80 bg-muted/30 px-3.5 py-2.5">
      {parsedFollowUps.map((block, bIdx) => (
        <div key={bIdx} className="space-y-1.5">
          <div className="flex items-center gap-1.5 text-[11px] font-medium text-foreground">
            <MessageSquarePlus className="size-3.5 text-primary" />
            <span>{block.question || t('workspace.followUpClarificationTitle')}</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {block.options.map((opt, oIdx) => (
              <button
                key={oIdx}
                type="button"
                disabled={disabled}
                onClick={() => onSelectFollowUp(opt)}
                className="inline-flex items-center gap-1 rounded-full border bg-background px-2.5 py-1 text-[11px] text-foreground transition-colors hover:border-foreground/40 hover:bg-accent disabled:cursor-not-allowed disabled:opacity-50"
              >
                <CornerDownRight className="size-3 text-muted-foreground" />
                {opt}
              </button>
            ))}
          </div>
        </div>
      ))}

      {skillFollowUps.length > 0 && (
        <div className="space-y-1.5">
          <div className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            <Sparkles className="size-3" />
            <span>{t('workspace.followUpSuggestionsTitle')}</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {skillFollowUps.map((text, idx) => (
              <button
                key={idx}
                type="button"
                disabled={disabled}
                onClick={() => onSelectFollowUp(text)}
                className="inline-flex items-center gap-1 rounded-full border border-border/80 bg-card px-2.5 py-1 text-[11px] text-muted-foreground transition-colors hover:border-foreground/30 hover:text-foreground disabled:cursor-not-allowed disabled:opacity-50"
              >
                <CornerDownRight className="size-3" />
                {text}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export interface ExecutionTimelineBarProps {
  stage: 'idle' | 'routing' | 'tools' | 'streaming' | 'done';
  routeSummary: string | null;
  toolCallCount: number;
}

export function ExecutionTimelineBar({
  stage,
  routeSummary,
  toolCallCount,
}: ExecutionTimelineBarProps) {
  const { t } = useI18n();
  if (stage === 'idle') return null;

  const stepState = (step: 'routing' | 'tools' | 'streaming' | 'done') => {
    const order = { idle: 0, routing: 1, tools: 2, streaming: 3, done: 4 };
    const cur = order[stage];
    const target = order[step];
    if (cur > target || (stage === 'done' && step === 'done')) return 'complete';
    if (cur === target) return 'active';
    return 'pending';
  };

  const pillClass = (st: 'complete' | 'active' | 'pending') =>
    cn(
      'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[10px] transition-colors',
      st === 'active'
        ? 'border-primary/40 bg-primary/10 text-foreground'
        : st === 'complete'
          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
          : 'border-border/60 bg-muted/40 text-muted-foreground',
    );

  return (
    <div className="flex shrink-0 flex-nowrap items-center gap-1.5 overflow-x-auto whitespace-nowrap border-b border-border/60 bg-muted/15 px-3 py-1.5 text-[10px] @[540px]:px-5">
      <span className={cn(pillClass(stepState('routing')), 'shrink-0')}>
        <Route className="size-2.5" />
        {t('workspace.timeline.route')}
        {routeSummary ? `: ${routeSummary}` : ''}
      </span>
      <span className="shrink-0 text-muted-foreground/50">→</span>
      <span className={cn(pillClass(stepState('tools')), 'shrink-0')}>
        <Wrench className="size-2.5" />
        {t('workspace.timeline.tools', { count: toolCallCount })}
      </span>
      <span className="shrink-0 text-muted-foreground/50">→</span>
      <span className={cn(pillClass(stepState('streaming')), 'shrink-0')}>
        <Activity className={cn('size-2.5', stage === 'streaming' && 'animate-pulse')} />
        {t('workspace.timeline.stream')}
      </span>
      <span className="shrink-0 text-muted-foreground/50">→</span>
      <span className={cn(pillClass(stepState('done')), 'shrink-0')}>
        <CheckCircle2 className="size-2.5" />
        {t('workspace.timeline.done')}
      </span>
    </div>
  );
}
