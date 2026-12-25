'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Blocks,
  FolderArchive,
  MessageSquare,
  Plus,
  Search,
  Settings,
  Sparkles,
} from 'lucide-react';
import { resolveLocalizedText, type StudioLocale, type WorkspaceSkill } from '@/plugins/registry';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';

export interface CommandPaletteSessionItem {
  sessionId: string;
  title: string;
  messageCount?: number;
}

export interface CommandPaletteDialogProps {
  open: boolean;
  onClose: () => void;
  locale: StudioLocale;
  sessions: CommandPaletteSessionItem[];
  skills: WorkspaceSkill[];
  canAccessAdmin: boolean;
  onNewChat: () => void;
  onSelectSession: (sessionId: string) => void;
  onSelectSkill: (skill: WorkspaceSkill) => void;
  onNavigate: (href: string) => void;
  onOpenWorkspaceView?: (view: 'capabilities' | 'library') => void;
  activeAppId?: string;
}

interface PaletteEntry {
  id: string;
  group: 'actions' | 'skills' | 'sessions';
  label: string;
  sublabel?: string;
  icon: React.ReactNode;
  onSelect: () => void;
}

/**
 * Global `⌘K` / `Ctrl+K` Command Palette (DeerFlow-inspired) unifying session search,
 * entitled system & tenant skill launch, and quick navigation.
 */
export function CommandPaletteDialog({
  open,
  onClose,
  locale,
  sessions,
  skills,
  canAccessAdmin,
  onNewChat,
  onSelectSession,
  onSelectSkill,
  onNavigate,
  onOpenWorkspaceView,
  activeAppId,
}: CommandPaletteDialogProps) {
  const { t } = useI18n();
  const [query, setQuery] = useState('');
  const [selectedIdx, setSelectedIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open) return;
    setQuery('');
    setSelectedIdx(0);
    const id = window.setTimeout(() => inputRef.current?.focus(), 0);
    return () => window.clearTimeout(id);
  }, [open]);

  const entries = useMemo<PaletteEntry[]>(() => {
    const q = query.trim().toLowerCase();
    const appQs = activeAppId ? `?app=${encodeURIComponent(activeAppId)}` : '';
    const actions: PaletteEntry[] = [
      {
        id: 'act:new-chat',
        group: 'actions',
        label: t('cmdk.action.newChat'),
        icon: <Plus className="size-3.5 text-primary" />,
        onSelect: () => {
          onNewChat();
          onClose();
        },
      },
      {
        id: 'act:capabilities',
        group: 'actions',
        label: t('cmdk.action.capabilities'),
        sublabel: onOpenWorkspaceView ? undefined : '/capabilities',
        icon: <Blocks className="size-3.5 text-muted-foreground" />,
        onSelect: () => {
          if (onOpenWorkspaceView) {
            onOpenWorkspaceView('capabilities');
          } else {
            onNavigate(`/capabilities${appQs}`);
          }
          onClose();
        },
      },
      {
        id: 'act:library',
        group: 'actions',
        label: t('cmdk.action.library'),
        sublabel: onOpenWorkspaceView ? undefined : '/library',
        icon: <FolderArchive className="size-3.5 text-muted-foreground" />,
        onSelect: () => {
          if (onOpenWorkspaceView) {
            onOpenWorkspaceView('library');
          } else {
            onNavigate(`/library${appQs}`);
          }
          onClose();
        },
      },
      ...(canAccessAdmin
        ? [
            {
              id: 'act:admin',
              group: 'actions' as const,
              label: t('cmdk.action.admin'),
              sublabel: '/admin',
              icon: <Settings className="size-3.5 text-muted-foreground" />,
              onSelect: () => {
                onNavigate('/admin');
                onClose();
              },
            },
          ]
        : []),
    ];

    const skillItems: PaletteEntry[] = skills.map((sk) => ({
      id: `skill:${sk.id}`,
      group: 'skills',
      label: resolveLocalizedText(sk.name, locale),
      sublabel: sk.tenantRuntime ? `${sk.slashCommand} · ${sk.tenantRuntime.revisionId}` : sk.slashCommand,
      icon: <Sparkles className="size-3.5 text-primary" />,
      onSelect: () => {
        onSelectSkill(sk);
        onClose();
      },
    }));

    const sessionItems: PaletteEntry[] = sessions.slice(0, 20).map((s) => ({
      id: `session:${s.sessionId}`,
      group: 'sessions',
      label: s.title || s.sessionId,
      sublabel: s.sessionId,
      icon: <MessageSquare className="size-3.5 text-muted-foreground" />,
      onSelect: () => {
        onSelectSession(s.sessionId);
        onClose();
      },
    }));

    const all = [...actions, ...skillItems, ...sessionItems];
    if (!q) return all.slice(0, 18);
    return all
      .filter((e) => e.label.toLowerCase().includes(q) || (e.sublabel ?? '').toLowerCase().includes(q))
      .slice(0, 18);
  }, [query, activeAppId, canAccessAdmin, skills, sessions, locale, t, onNewChat, onNavigate, onOpenWorkspaceView, onSelectSkill, onSelectSession, onClose]);

  useEffect(() => {
    setSelectedIdx(0);
  }, [query]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedIdx((i) => (entries.length > 0 ? (i + 1) % entries.length : 0));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedIdx((i) => (entries.length > 0 ? (i - 1 + entries.length) % entries.length : 0));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        entries[selectedIdx]?.onSelect();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, entries, selectedIdx, onClose]);

  if (!open) return null;

  const grouped: Array<{ group: 'actions' | 'skills' | 'sessions'; items: Array<PaletteEntry & { flatIdx: number }> }> = [];
  let flat = 0;
  for (const g of ['actions', 'skills', 'sessions'] as const) {
    const groupItems = entries
      .filter((e) => e.group === g)
      .map((item) => ({ ...item, flatIdx: flat++ }));
    if (groupItems.length > 0) {
      grouped.push({ group: g, items: groupItems });
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/50 px-4 pt-[12vh] backdrop-blur-xs"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-2xl border border-border bg-background shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2.5 border-b border-border px-4 py-3">
          <Search className="size-4 shrink-0 text-muted-foreground" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t('cmdk.placeholder')}
            className="w-full bg-transparent text-sm text-foreground outline-none placeholder:text-muted-foreground"
          />
          <kbd className="hidden rounded border border-border bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground sm:inline">
            ESC
          </kbd>
        </div>

        <div className="max-h-[55vh] overflow-y-auto p-2">
          {grouped.length === 0 ? (
            <div className="py-10 text-center text-xs text-muted-foreground">{t('cmdk.empty')}</div>
          ) : (
            grouped.map(({ group, items }) => (
              <div key={group} className="mb-2 last:mb-0">
                <div className="px-2.5 py-1 text-[10px] font-semibold tracking-wider text-muted-foreground uppercase">
                  {t(`cmdk.group.${group}` as Parameters<typeof t>[0])}
                </div>
                <div className="space-y-0.5">
                  {items.map((item) => {
                    const active = item.flatIdx === selectedIdx;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onMouseEnter={() => setSelectedIdx(item.flatIdx)}
                        onClick={item.onSelect}
                        className={cn(
                          'flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-xs transition-colors',
                          active ? 'bg-accent text-foreground' : 'text-foreground/85 hover:bg-accent/50',
                        )}
                      >
                        <span className="flex min-w-0 items-center gap-2">
                          {item.icon}
                          <span className="truncate font-medium">{item.label}</span>
                        </span>
                        {item.sublabel && (
                          <span className="shrink-0 truncate font-mono text-[10px] text-muted-foreground">
                            {item.sublabel}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="border-t border-border bg-muted/20 px-4 py-2 text-[11px] text-muted-foreground">
          {t('cmdk.hint')}
        </div>
      </div>
    </div>
  );
}
