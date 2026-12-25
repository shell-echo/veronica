'use client';

import React, { useMemo, useState } from 'react';
import {
  Box,
  ArrowUpRight,
  Check,
  SquareTerminal,
  BookOpen,
  NotepadText,
  ChartNoAxesColumn,
  ShieldCheck,
  Layers2,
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
import { Empty, EmptyHeader, EmptyTitle, EmptyDescription, EmptyContent } from '@/components/ui/empty';

function categoryIcon(category: SkillCategory) {
  switch (category) {
    case 'document':
      return <NotepadText className="size-3.5" />;
    case 'research':
      return <BookOpen className="size-3.5" />;
    case 'data':
      return <ChartNoAxesColumn className="size-3.5" />;
    case 'governance':
      return <ShieldCheck className="size-3.5" />;
    case 'engineering':
      return <SquareTerminal className="size-3.5" />;
    default:
      return <Layers2 className="size-3.5" />;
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
    <Empty className="gap-7 border-0 px-0 py-4 md:px-2 md:py-[clamp(1rem,5vh,4rem)]">
      <EmptyHeader className="max-w-xl gap-2.5">
        <EmptyTitle className="text-2xl font-semibold tracking-tight @[560px]:text-3xl">
          {t('workspace.launchpadTitle')}
        </EmptyTitle>
        <EmptyDescription>{hasSession ? t('workspace.launchpadDesc') : t('workspace.launchpadDescAutoSession')}</EmptyDescription>
      </EmptyHeader>
      <EmptyContent className="grid max-w-2xl grid-cols-1 gap-3 text-left @[500px]:grid-cols-2"
        aria-label={t('workspace.launchpadBadge', { plugins: pluginCount, skills: skills.length })}>
        {skills.map((skill, index) => {
          const active = skill.id === activeSkillId;
          const starter = skill.starterPrompts?.[0];
          const text = starter && resolveLocalizedText(starter, locale);
          const desc = resolveLocalizedText(skill.description, locale);
          const subtitle = text || desc;
          const handleCardClick = () => {
            if (text && canExecute) {
              onRunStarterPrompt(skill, text);
            } else {
              onSelectSkill(skill);
            }
          };
          return (
            <button
              key={skill.id}
              type="button"
              onClick={handleCardClick}
              aria-pressed={active}
              title={subtitle}
              className={cn(
                'group flex min-w-0 cursor-pointer flex-col gap-2.5 rounded-xl border p-3.5 text-left transition-all outline-none focus-visible:ring-2 focus-visible:ring-ring',
                index === skills.length - 1 && skills.length % 2 === 1 && '@[500px]:col-span-2',
                active
                  ? 'border-foreground/45 bg-accent/70 shadow-xs ring-1 ring-foreground/15'
                  : 'border-border/80 bg-card/80 hover:border-foreground/25 hover:bg-accent/50 hover:shadow-xs',
              )}
            >
              <div className="flex w-full items-center gap-2.5">
                <span
                  className={cn(
                    'inline-flex size-7 shrink-0 items-center justify-center rounded-lg border transition-transform group-hover:scale-[1.03]',
                    categoryBadgeStyle(skill.category),
                  )}
                >
                  {categoryIcon(skill.category)}
                </span>
                <span className="truncate text-sm font-medium text-foreground">
                  {resolveLocalizedText(skill.name, locale)}
                </span>
                <div className="ml-auto flex shrink-0 items-center gap-1.5">
                  <span className="font-mono text-xs text-muted-foreground">{skill.slashCommand}</span>
                  {active && (
                    <span className="inline-flex size-4 items-center justify-center rounded-full bg-primary text-primary-foreground">
                      <Check className="size-2.5" strokeWidth={2.5} />
                    </span>
                  )}
                </div>
              </div>
              {subtitle && (
                <div className="flex w-full items-center justify-between gap-2 text-xs text-muted-foreground">
                  <span className="truncate transition-colors group-hover:text-foreground/85">{subtitle}</span>
                  <ArrowUpRight
                    className={cn(
                      'size-3.5 shrink-0 transition-transform duration-150',
                      active
                        ? 'text-foreground'
                        : 'text-muted-foreground/70 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-foreground',
                    )}
                  />
                </div>
              )}
            </button>
          );
        })}
      </EmptyContent>
    </Empty>
  );
}
