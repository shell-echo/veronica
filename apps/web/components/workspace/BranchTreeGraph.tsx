'use client';

import React, { useMemo } from 'react';
import { GitFork } from 'lucide-react';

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
        walk(child.entry_id, Math.min(depth + 1, 6));
      }
    };
    walk(null, 0);
    // Append any orphan nodes defensively
    for (const e of entries) {
      if (!visited.has(e.entry_id)) {
        out.push({ entry: e, depth: 0, childCount: 0, onActivePath: activePath.has(e.entry_id) });
      }
    }
    return out;
  }, [entries, activeLeafId]);

  if (orderedNodes.length === 0) {
    return <div className="text-xs text-slate-500">No tree entries yet. Send a message to start a branch.</div>;
  }

  return (
    <div className="max-h-72 space-y-1.5 overflow-y-auto pr-0.5">
      {orderedNodes.map(({ entry, depth, childCount, onActivePath }) => {
        const isActiveLeaf = entry.entry_id === activeLeafId;
        const isForkPoint = childCount > 1;
        return (
          <div
            key={entry.entry_id}
            style={{ marginLeft: `${depth * 12}px` }}
            className={`relative rounded-lg border p-2 text-xs transition ${
              isActiveLeaf
                ? 'border-sky-400/70 bg-sky-500/15'
                : onActivePath
                  ? 'border-emerald-500/35 bg-emerald-500/5'
                  : 'border-slate-800 bg-slate-950/70 opacity-80'
            }`}
          >
            <div className="flex items-center justify-between gap-1 font-mono text-[10px]">
              <span className="inline-flex items-center gap-1 truncate text-slate-200">
                <span
                  className={`h-2 w-2 shrink-0 rounded-full ${
                    isActiveLeaf ? 'bg-sky-400' : onActivePath ? 'bg-emerald-400' : 'bg-slate-600'
                  }`}
                />
                {entry.role} · {entry.entry_id.slice(0, 10)}
                {isForkPoint && (
                  <span className="inline-flex items-center gap-0.5 rounded bg-violet-500/20 px-1 text-[9px] text-violet-300">
                    <GitFork className="h-2.5 w-2.5" />
                    {childCount}
                  </span>
                )}
              </span>
              {isActiveLeaf ? (
                <span className="rounded bg-sky-500/20 px-1 text-sky-300">ACTIVE</span>
              ) : (
                canSwitch && (
                  <button
                    type="button"
                    onClick={() => onSwitchBranch(entry.entry_id)}
                    className="rounded border border-slate-700 px-1.5 py-0.5 text-slate-300 hover:border-sky-400 hover:text-sky-200"
                  >
                    Fork / Switch
                  </button>
                )
              )}
            </div>
            {entry.content && (
              <div className="mt-1 truncate text-[11px] text-slate-400">{entry.content}</div>
            )}
          </div>
        );
      })}
    </div>
  );
}
