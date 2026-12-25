'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Archive,
  Blocks,
  FolderArchive,
  FolderKanban,
  MessageSquare,
  PanelRight,
  Pencil,
  Pin,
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
  pinned?: boolean;
  archived?: boolean;
  projectName?: string;
}

export interface CommandPaletteProjectItem {
  projectId: string;
  name: string;
  description?: string;
  sessionCount?: number;
}

export interface CommandPaletteDialogProps {
  open: boolean;
  onClose: () => void;
  locale: StudioLocale;
  sessions: CommandPaletteSessionItem[];
  projects?: CommandPaletteProjectItem[];
  skills: WorkspaceSkill[];
  canAccessAdmin: boolean;
  hasActiveSession?: boolean;
  currentSessionPinned?: boolean;
  currentSessionArchived?: boolean;
  onNewChat: () => void;
  onSelectSession: (sessionId: string) => void;
  onSelectProject?: (projectId: string) => void;
  onSelectSkill: (skill: WorkspaceSkill) => void;
  onNavigate: (href: string) => void;
  onOpenWorkspaceView?: (view: 'projects' | 'capabilities' | 'library') => void;
  onRenameCurrentSession?: () => void;
  onTogglePinCurrentSession?: () => void;
  onToggleArchiveCurrentSession?: () => void;
  onToggleInspectorPanel?: () => void;
  activeAppId?: string;
}

type PaletteGroup = 'actions' | 'projects' | 'skills' | 'sessions';

interface PaletteEntry {
  id: string;
  group: PaletteGroup;
  label: string;
  sublabel?: string;
  badge?: string;
  icon: React.ReactNode;
  onSelect: () => void;
}

/**
 * Global `⌘K` / `Ctrl+K` Command Palette unifying session search (with pin/archive/project metadata),
 * project navigation, entitled system & tenant skill launch, and current-session quick actions.
 */
export function CommandPaletteDialog({
  open,
  onClose,
  locale,
  sessions,
  projects = [],
  skills,
  canAccessAdmin,
  hasActiveSession = false,
  currentSessionPinned = false,
  currentSessionArchived = false,
  onNewChat,
  onSelectSession,
  onSelectProject,
  onSelectSkill,
  onNavigate,
  onOpenWorkspaceView,
  onRenameCurrentSession,
  onTogglePinCurrentSession,
  onToggleArchiveCurrentSession,
  onToggleInspectorPanel,
  activeAppId,
}: CommandPaletteDialogProps) {
  const { t } = useI18n();
  const zh = locale === 'zh-CN';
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
        id: 'act:projects',
        group: 'actions',
        label: t('cmdk.action.projects'),
        sublabel: onOpenWorkspaceView ? undefined : '/projects',
        icon: <FolderKanban className="size-3.5 text-muted-foreground" />,
        onSelect: () => {
          if (onOpenWorkspaceView) {
            onOpenWorkspaceView('projects');
          } else {
            onNavigate(`/projects${appQs}`);
          }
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
      ...(hasActiveSession && onRenameCurrentSession
        ? [
            {
              id: 'act:rename-session',
              group: 'actions' as const,
              label: t('cmdk.action.renameSession'),
              icon: <Pencil className="size-3.5 text-muted-foreground" />,
              onSelect: () => {
                onClose();
                onRenameCurrentSession();
              },
            },
          ]
        : []),
      ...(hasActiveSession && onTogglePinCurrentSession
        ? [
            {
              id: 'act:pin-session',
              group: 'actions' as const,
              label: currentSessionPinned
                ? zh
                  ? '取消置顶当前会话'
                  : 'Unpin Current Conversation'
                : zh
                  ? '置顶当前会话'
                  : 'Pin Current Conversation',
              icon: <Pin className="size-3.5 text-muted-foreground" />,
              onSelect: () => {
                onTogglePinCurrentSession();
                onClose();
              },
            },
          ]
        : []),
      ...(hasActiveSession && onToggleArchiveCurrentSession
        ? [
            {
              id: 'act:archive-session',
              group: 'actions' as const,
              label: currentSessionArchived
                ? zh
                  ? '取消归档当前会话'
                  : 'Unarchive Current Conversation'
                : zh
                  ? '归档当前会话'
                  : 'Archive Current Conversation',
              icon: <Archive className="size-3.5 text-muted-foreground" />,
              onSelect: () => {
                onToggleArchiveCurrentSession();
                onClose();
              },
            },
          ]
        : []),
      ...(onToggleInspectorPanel
        ? [
            {
              id: 'act:toggle-inspector',
              group: 'actions' as const,
              label: t('cmdk.action.toggleInspector'),
              icon: <PanelRight className="size-3.5 text-muted-foreground" />,
              onSelect: () => {
                onToggleInspectorPanel();
                onClose();
              },
            },
          ]
        : []),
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

    const projectItems: PaletteEntry[] = projects.map((p) => ({
      id: `project:${p.projectId}`,
      group: 'projects',
      label: p.name,
      sublabel: p.description || (typeof p.sessionCount === 'number' ? `${p.sessionCount} ${zh ? '会话' : 'sessions'}` : undefined),
      icon: <FolderKanban className="size-3.5 text-primary" />,
      onSelect: () => {
        if (onSelectProject) {
          onSelectProject(p.projectId);
        } else {
          onNavigate(`/projects/${encodeURIComponent(p.projectId)}${appQs}`);
        }
        onClose();
      },
    }));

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

    const sortedSessions = [...sessions].sort((a, b) => {
      if (Boolean(a.pinned) !== Boolean(b.pinned)) return a.pinned ? -1 : 1;
      if (Boolean(a.archived) !== Boolean(b.archived)) return a.archived ? 1 : -1;
      return 0;
    });

    const sessionItems: PaletteEntry[] = sortedSessions.map((s) => ({
      id: `session:${s.sessionId}`,
      group: 'sessions',
      label: s.title || s.sessionId,
      sublabel: s.projectName ? `${s.projectName} · ${s.sessionId}` : s.sessionId,
      badge: s.pinned ? (zh ? '置顶' : 'Pinned') : s.archived ? (zh ? '已归档' : 'Archived') : undefined,
      icon: s.pinned ? (
        <Pin className="size-3.5 text-amber-500" />
      ) : s.archived ? (
        <Archive className="size-3.5 text-muted-foreground/70" />
      ) : (
        <MessageSquare className="size-3.5 text-muted-foreground" />
      ),
      onSelect: () => {
        onSelectSession(s.sessionId);
        onClose();
      },
    }));

    if (!q) {
      return [
        ...actions,
        ...projectItems.slice(0, 6),
        ...skillItems.slice(0, 6),
        ...sessionItems.slice(0, 12),
      ].slice(0, 24);
    }
    const all = [...actions, ...projectItems, ...skillItems, ...sessionItems];
    return all
      .filter(
        (e) =>
          e.label.toLowerCase().includes(q) ||
          (e.sublabel ?? '').toLowerCase().includes(q) ||
          (e.badge ?? '').toLowerCase().includes(q),
      )
      .slice(0, 24);
  }, [
    query,
    activeAppId,
    canAccessAdmin,
    hasActiveSession,
    currentSessionPinned,
    currentSessionArchived,
    projects,
    skills,
    sessions,
    locale,
    zh,
    t,
    onNewChat,
    onNavigate,
    onOpenWorkspaceView,
    onSelectProject,
    onSelectSkill,
    onSelectSession,
    onRenameCurrentSession,
    onTogglePinCurrentSession,
    onToggleArchiveCurrentSession,
    onToggleInspectorPanel,
    onClose,
  ]);

  useEffect(() => {
    setSelectedIdx(0);
  }, [query]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing) return;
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

  useEffect(() => {
    if (!open || typeof document === 'undefined') return;
    const el = document.querySelector<HTMLElement>(`[data-cmdk-idx="${selectedIdx}"]`);
    el?.scrollIntoView({ block: 'nearest' });
  }, [open, selectedIdx]);

  if (!open) return null;

  const grouped: Array<{ group: PaletteGroup; items: Array<PaletteEntry & { flatIdx: number }> }> = [];
  let flat = 0;
  for (const g of ['actions', 'projects', 'skills', 'sessions'] as const) {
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

        <div className="max-h-[58vh] overflow-y-auto p-2">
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
                        data-cmdk-idx={item.flatIdx}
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
                          {item.badge && (
                            <span className="shrink-0 rounded border border-border/70 bg-muted/60 px-1.5 py-0.2 text-[9.5px] text-muted-foreground">
                              {item.badge}
                            </span>
                          )}
                        </span>
                        {item.sublabel && (
                          <span className="max-w-[45%] shrink-0 truncate font-mono text-[10px] text-muted-foreground">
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
