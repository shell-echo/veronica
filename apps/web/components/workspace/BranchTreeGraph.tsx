import React, { useMemo } from 'react';
import { GitFork } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { parseSkillTurnPromptForDisplay } from '@/lib/workspace/skillPromptDisplay';
import { formatToolResultHuman, getToolDisplayName } from '@/lib/workspace/toolPresentation';
import { cn } from '@/lib/utils';

export interface BranchTreeEntry {
  entry_id: string;
  parent_entry_id: string | null;
  role: string;
  content?: string;
  tool_name?: string;
  created_at?: string;
}

interface TreeNode {
  entry: BranchTreeEntry;
  depth: number;
  childCount: number;
  onActivePath: boolean;
}

export function BranchTreeGraph({
  entries,
  activeLeafId,
  canSwitch,
  onSwitchBranch,
}: {
  entries: BranchTreeEntry[];
  activeLeafId: string | null;
  canSwitch: boolean;
  onSwitchBranch: (entryId: string | null) => void;
}) {
  const { t, locale } = useI18n();
  const orderedNodes = useMemo<TreeNode[]>(() => {
    if (entries.length === 0) return [];
    const byId = new Map<string, BranchTreeEntry>();
    const childrenMap = new Map<string | null, BranchTreeEntry[]>();
    for (const e of entries) {
      byId.set(e.entry_id, e);
      const pid = e.parent_entry_id ?? null;
      const list = childrenMap.get(pid) ?? [];
      list.push(e);
      childrenMap.set(pid, list);
    }

    const activePath = new Set<string>();
    let cur = activeLeafId;
    while (cur && byId.has(cur) && !activePath.has(cur)) {
      activePath.add(cur);
      cur = byId.get(cur)?.parent_entry_id ?? null;
    }

    const out: TreeNode[] = [];
    const visited = new Set<string>();
    const walk = (parentId: string | null, depth: number) => {
      const kids = childrenMap.get(parentId) ?? [];
      for (const child of kids) {
        if (visited.has(child.entry_id)) continue;
        visited.add(child.entry_id);
        const subKids = childrenMap.get(child.entry_id) ?? [];
        out.push({
          entry: child,
          depth,
          childCount: subKids.length,
          onActivePath: activePath.has(child.entry_id),
        });
        walk(child.entry_id, Math.min(depth + 1, 5));
      }
    };
    walk(null, 0);
    for (const e of entries) {
      if (!visited.has(e.entry_id)) {
        out.push({ entry: e, depth: 0, childCount: 0, onActivePath: activePath.has(e.entry_id) });
      }
    }
    return out;
  }, [entries, activeLeafId]);

  if (orderedNodes.length === 0) {
    return (
      <div className="flex min-h-0 flex-1 items-center justify-center rounded-lg border border-dashed p-6 text-center text-xs text-muted-foreground">
        {t('tree.empty')}
      </div>
    );
  }

  return (
    <div className="min-h-0 flex-1 space-y-2 overflow-y-auto pr-0.5">
      {orderedNodes.map(({ entry, depth, childCount, onActivePath }) => {
        const isActiveLeaf = entry.entry_id === activeLeafId;
        const isForkPoint = childCount > 1;
        const roleLabel =
          entry.role === 'user'
            ? t('workspace.role.user')
            : entry.role === 'assistant'
              ? t('workspace.role.assistant')
              : entry.role === 'tool'
                ? entry.tool_name
                  ? getToolDisplayName(entry.tool_name, locale)
                  : t('workspace.role.tool')
                : entry.role;
        let previewText = (entry.content ?? '').trim();
        if (entry.role === 'user' && previewText) {
          const parsedUser = parseSkillTurnPromptForDisplay(previewText, { locale });
          if (parsedUser.isInternalAutoRepair) {
            const attemptTag =
              parsedUser.autoRepairMeta?.attempt && parsedUser.autoRepairMeta?.maxAttempts
                ? ` (${parsedUser.autoRepairMeta.attempt}/${parsedUser.autoRepairMeta.maxAttempts})`
                : '';
            previewText = `${parsedUser.autoRepairLabel || (locale === 'zh-CN' ? '自动校准交付' : 'Auto-repair delivery')}${attemptTag}`;
          } else {
            const cleanBody = parsedUser.userText || previewText;
            const prefix = parsedUser.slashCommand ? `${parsedUser.slashCommand} · ` : '';
            previewText = `${prefix}${cleanBody}`.trim();
          }
        } else if (entry.role === 'tool' && previewText) {
          let parsed: unknown = previewText;
          try {
            parsed = JSON.parse(previewText);
          } catch {
            // keep string
          }
          previewText = formatToolResultHuman(entry.tool_name || 'tool', parsed, locale).summary;
        }
        return (
          <div
            key={entry.entry_id}
            style={{ marginLeft: `${depth * 10}px` }}
            className={cn(
              'rounded-lg border p-2.5 text-xs transition-colors',
              isActiveLeaf
                ? 'border-foreground/35 bg-card shadow-2xs'
                : onActivePath
                  ? 'border-border bg-card/80'
                  : 'border-border/70 bg-muted/40 opacity-80',
            )}
          >
            <div className="flex items-center justify-between gap-1.5">
              <span className="inline-flex min-w-0 items-center gap-1.5 text-[11px] font-medium text-foreground">
                <span
                  className={cn(
                    'size-2 shrink-0 rounded-full',
                    isActiveLeaf
                      ? 'bg-emerald-500'
                      : onActivePath
                        ? 'bg-foreground/70'
                        : 'bg-muted-foreground/40',
                  )}
                />
                <span className="truncate">{roleLabel}</span>
                <span className="shrink-0 font-mono text-[10px] text-muted-foreground">
                  {entry.entry_id.slice(0, 8)}
                </span>
                {isForkPoint && (
                  <Badge variant="secondary" className="px-1 py-0 text-[10px]">
                    <GitFork className="size-2.5" />
                    {childCount}
                  </Badge>
                )}
              </span>
              {isActiveLeaf ? (
                <Badge variant="success" className="px-1.5 py-0 font-mono text-[10px]">
                  {t('tree.active')}
                </Badge>
              ) : (
                canSwitch && (
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    className="h-6 px-2 text-[10px]"
                    onClick={() => onSwitchBranch(entry.entry_id)}
                  >
                    {t('tree.forkSwitch')}
                  </Button>
                )
              )}
            </div>
            {previewText && (
              <div className="mt-1.5 line-clamp-2 text-[11px] leading-snug text-muted-foreground">
                {previewText}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
