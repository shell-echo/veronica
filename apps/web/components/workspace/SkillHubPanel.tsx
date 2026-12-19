'use client';

import React, { useMemo, useState } from 'react';
import {
  Sparkles,
  Blocks,
  Box,
  ArrowUpRight,
  Check,
  Terminal,
  BookOpen,
  FileText,
  BarChart3,
  ShieldCheck,
  Layers,
} from 'lucide-react';
import {
  resolveLocalizedText,
  type SkillCategory,
  type StudioLocale,
  type WorkspaceSkill,
} from '@/plugins/registry';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';

function categoryIcon(category: SkillCategory) {
  switch (category) {
    case 'document':
      return <FileText className="size-3.5" />;
    case 'research':
      return <BookOpen className="size-3.5" />;
    case 'data':
      return <BarChart3 className="size-3.5" />;
    case 'governance':
      return <ShieldCheck className="size-3.5" />;
    case 'engineering':
      return <Terminal className="size-3.5" />;
    default:
      return <Layers className="size-3.5" />;
  }
}

function categoryBadgeStyle(category: SkillCategory): string {
  switch (category) {
    case 'document':
      return 'border-sky-500/25 bg-sky-500/10 text-sky-700 dark:text-sky-300';
    case 'research':
      return 'border-indigo-500/25 bg-indigo-500/10 text-indigo-700 dark:text-indigo-300';
    case 'engineering':
      return 'border-amber-500/25 bg-amber-500/10 text-amber-700 dark:text-amber-300';
    case 'data':
      return 'border-violet-500/25 bg-violet-500/10 text-violet-700 dark:text-violet-300';
    case 'governance':
      return 'border-emerald-500/25 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300';
    default:
      return 'border-border bg-muted text-muted-foreground';
  }
}

export interface SkillHubSidebarProps {
  skills: WorkspaceSkill[];
  activeSkillId: string | null;
  locale: StudioLocale;
  onSelectSkill: (skill: WorkspaceSkill) => void;
  onClearSkill: () => void;
}

export function SkillHubSidebar({
  skills,
  activeSkillId,
  locale,
  onSelectSkill,
  onClearSkill,
}: SkillHubSidebarProps) {
  const { t } = useI18n();
  const [selectedCategory, setSelectedCategory] = useState<'all' | SkillCategory>('all');

  const categories = useMemo(() => {
    const uniq = new Set<SkillCategory>();
    for (const s of skills) uniq.add(s.category);
    return Array.from(uniq);
  }, [skills]);

  const visibleSkills = useMemo(
    () => (selectedCategory === 'all' ? skills : skills.filter((s) => s.category === selectedCategory)),
    [skills, selectedCategory],
  );

  const categoryLabel = (cat: 'all' | SkillCategory): string => {
    switch (cat) {
      case 'all':
        return t('workspace.skillCategory.all');
      case 'document':
        return t('workspace.skillCategory.document');
      case 'research':
        return t('workspace.skillCategory.research');
      case 'data':
        return t('workspace.skillCategory.data');
      case 'governance':
        return t('workspace.skillCategory.governance');
      case 'engineering':
        return t('workspace.skillCategory.engineering');
      default:
        return t('workspace.skillCategory.custom');
    }
  };

  return (
    <div className="flex flex-1 flex-col gap-2.5 overflow-hidden">
      <div className="flex flex-wrap gap-1">
        {(['all', ...categories] as Array<'all' | SkillCategory>).map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setSelectedCategory(cat)}
            className={cn(
              'rounded-md border px-2 py-0.5 text-[11px] font-medium transition-colors',
              selectedCategory === cat
                ? 'border-foreground/30 bg-primary text-primary-foreground'
                : 'border-border bg-background text-muted-foreground hover:bg-accent hover:text-accent-foreground',
            )}
          >
            {categoryLabel(cat)}
          </button>
        ))}
      </div>

      <div className="max-h-[580px] flex-1 space-y-1.5 overflow-y-auto pr-0.5">
        {visibleSkills.length === 0 ? (
          <div className="rounded-lg border border-dashed p-5 text-center text-xs text-muted-foreground">
            {t('workspace.skillsEmpty')}
          </div>
        ) : (
          visibleSkills.map((skill) => {
            const active = skill.id === activeSkillId;
            return (
              <div
                key={skill.id}
                role="button"
                tabIndex={0}
                onClick={() => (active ? onClearSkill() : onSelectSkill(skill))}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    if (active) onClearSkill();
                    else onSelectSkill(skill);
                  }
                }}
                className={cn(
                  'group cursor-pointer rounded-lg border p-2.5 transition-all',
                  active
                    ? 'border-foreground/35 bg-card shadow-xs ring-1 ring-foreground/10'
                    : 'border-border/70 bg-card/60 hover:border-foreground/20 hover:bg-card',
                )}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-1.5">
                    <span
                      className={cn(
                        'inline-flex size-6 shrink-0 items-center justify-center rounded-md border',
                        categoryBadgeStyle(skill.category),
                      )}
                    >
                      {categoryIcon(skill.category)}
                    </span>
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold text-foreground">
                        {resolveLocalizedText(skill.name, locale)}
                      </div>
                      <div className="font-mono text-[10px] text-muted-foreground">{skill.slashCommand}</div>
                    </div>
                  </div>
                  {active && (
                    <Badge variant="default" className="shrink-0 gap-0.5 px-1.5 py-0 text-[9px]">
                      <Check className="size-2.5" />
                      {t('workspace.skillActiveBadge')}
                    </Badge>
                  )}
                </div>

                <p className="mt-1.5 line-clamp-2 text-[11px] leading-relaxed text-muted-foreground">
                  {resolveLocalizedText(skill.description, locale)}
                </p>

                {((skill.requiredSandboxCapabilities && skill.requiredSandboxCapabilities.length > 0) ||
                  skill.routingHint?.taskTag) && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {skill.requiredSandboxCapabilities?.map((cap) => (
                      <span
                        key={cap}
                        className="inline-flex items-center gap-0.5 rounded border border-border/80 bg-muted/60 px-1.5 py-0.5 font-mono text-[9px] text-muted-foreground"
                      >
                        <Box className="size-2.5" />
                        sandbox:{cap}
                      </span>
                    ))}
                    {skill.routingHint?.taskTag && (
                      <span className="rounded border border-border/80 bg-muted/60 px-1.5 py-0.5 font-mono text-[9px] text-muted-foreground">
                        route:{skill.routingHint.taskTag}
                      </span>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}

export interface SkillLaunchpadProps {
  skills: WorkspaceSkill[];
  pluginCount: number;
  activeSkillId: string | null;
  hasSession: boolean;
  canExecute: boolean;
  locale: StudioLocale;
  onSelectSkill: (skill: WorkspaceSkill) => void;
  onRunStarterPrompt: (skill: WorkspaceSkill, starterPrompt: string) => void;
}

export function SkillLaunchpad({
  skills,
  pluginCount,
  activeSkillId,
  hasSession,
  canExecute,
  locale,
  onSelectSkill,
  onRunStarterPrompt,
}: SkillLaunchpadProps) {
  const { t } = useI18n();

  return (
    <div className="mx-auto max-w-3xl space-y-6 py-4">
      <div className="space-y-2 text-center">
        <div className="inline-flex items-center gap-1.5 rounded-full border bg-muted/60 px-3 py-1 text-[11px] font-medium text-muted-foreground">
          <Blocks className="size-3.5 text-foreground" />
          {t('workspace.launchpadBadge', { plugins: pluginCount, skills: skills.length })}
        </div>
        <h2 className="text-xl font-semibold tracking-tight text-foreground">{t('workspace.launchpadTitle')}</h2>
        <p className="mx-auto max-w-xl text-xs leading-relaxed text-muted-foreground">
          {hasSession ? t('workspace.launchpadDesc') : t('workspace.launchpadDescAutoSession')}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 @[600px]:grid-cols-2">
        {skills.map((skill) => {
          const active = skill.id === activeSkillId;
          const starters = skill.starterPrompts ?? [];
          return (
            <div
              key={skill.id}
              className={cn(
                'flex min-w-0 flex-col justify-between rounded-xl border bg-card p-4 transition-all',
                active
                  ? 'border-foreground/40 shadow-sm ring-1 ring-foreground/15'
                  : 'border-border hover:border-foreground/25 hover:shadow-2xs',
              )}
            >
              <div>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => onSelectSkill(skill)}
                    className="flex min-w-0 flex-1 items-center gap-2 text-left"
                  >
                    <span
                      className={cn(
                        'inline-flex size-8 shrink-0 items-center justify-center rounded-lg border',
                        categoryBadgeStyle(skill.category),
                      )}
                    >
                      {categoryIcon(skill.category)}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-sm font-semibold text-foreground">
                        {resolveLocalizedText(skill.name, locale)}
                      </div>
                      <div className="mt-0.5 flex flex-wrap items-center gap-1.5 font-mono text-[10px] text-muted-foreground">
                        <span>{skill.slashCommand}</span>
                        {skill.requiredSandboxCapabilities && skill.requiredSandboxCapabilities.length > 0 && (
                          <span className="rounded border border-border/80 bg-muted/60 px-1 py-0 text-[9px]">
                            sandbox:{skill.requiredSandboxCapabilities.join('+')}
                          </span>
                        )}
                      </div>
                    </div>
                  </button>
                  <Button
                    type="button"
                    variant={active ? 'default' : 'outline'}
                    size="xs"
                    className="h-6 shrink-0 px-2 text-[10px]"
                    onClick={() => onSelectSkill(skill)}
                  >
                    {active ? (
                      <>
                        <Check className="size-3" />
                        {t('workspace.skillActiveBadge')}
                      </>
                    ) : (
                      <>
                        <Sparkles className="size-3" />
                        {t('workspace.useSkill')}
                      </>
                    )}
                  </Button>
                </div>

                <p className="mt-2.5 text-xs leading-relaxed text-muted-foreground">
                  {resolveLocalizedText(skill.description, locale)}
                </p>
              </div>

              {starters.length > 0 && (
                <div className="mt-3 space-y-1.5 border-t pt-2.5">
                  <div className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                    {t('workspace.starterPromptsLabel')}
                  </div>
                  {starters.slice(0, 2).map((sp, i) => {
                    const text = resolveLocalizedText(sp, locale);
                    return (
                      <button
                        key={i}
                        type="button"
                        disabled={!canExecute}
                        onClick={() => onRunStarterPrompt(skill, text)}
                        className="flex w-full items-center justify-between gap-2 rounded-md border border-transparent bg-muted/50 px-2.5 py-1.5 text-left text-[11px] text-foreground/90 transition-colors hover:border-border hover:bg-accent disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        <span className="line-clamp-1">{text}</span>
                        <ArrowUpRight className="size-3 shrink-0 text-muted-foreground" />
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
