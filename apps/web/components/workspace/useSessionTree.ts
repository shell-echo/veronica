import { useCallback, useState } from 'react';
import { apiJson } from '@/lib/studioApi';
import { toast } from '@/lib/toast';
import { reconcileBranch } from '@/lib/workspace/artifacts';
import type { BranchTreeEntry } from '@/components/workspace/BranchTreeGraph';

export interface SessionTreeReloadResult {
  activeLeafId: string | null;
  consistent?: boolean;
}

export interface UseSessionTreeOptions {
  selectedSessionId: string;
  visibleSessionRef: React.MutableRefObject<string>;
  streaming: boolean;
  compactingContext: boolean;
  csrf: string;
  locale: string;
  onClearBeforeSwitch: () => void;
  onReloadSession: (sid: string) => Promise<SessionTreeReloadResult | null | void>;
  onError: (msg: string | null) => void;
  formatSwitchedInfo: (target: string) => string;
}

/**
 * Owns branching session tree state (`treeEntries`, `activeLeafId`, `treeVersion`)
 * and CAS-guarded branch switching (extracted from WorkspaceClient — P2-01).
 */
export function useSessionTree({
  selectedSessionId,
  visibleSessionRef,
  streaming,
  compactingContext,
  csrf,
  locale,
  onClearBeforeSwitch,
  onReloadSession,
  onError,
  formatSwitchedInfo,
}: UseSessionTreeOptions) {
  const [treeEntries, setTreeEntries] = useState<BranchTreeEntry[]>([]);
  const [activeLeafId, setActiveLeafId] = useState<string | null>(null);
  const [treeVersion, setTreeVersion] = useState<number>(1);

  const resetTree = useCallback(() => {
    setTreeEntries([]);
    setActiveLeafId(null);
    setTreeVersion(1);
  }, []);

  const handleSwitchBranch = useCallback(
    async (entryId: string | null, options?: { silentInfo?: boolean }): Promise<boolean> => {
      if (!selectedSessionId || streaming || compactingContext) return false;
      onError(null);
      const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(selectedSessionId)}/branch`, {
        method: 'POST',
        csrfToken: csrf,
        body: {
          target_entry_id: entryId,
          expected_version: treeVersion,
        },
      }).catch(() => ({ ok: false, status: 0, error: 'offline' }));
      if (visibleSessionRef.current !== selectedSessionId) return false;
      const reloadResultRef: { current: SessionTreeReloadResult | null | void } = { current: null };
      const switched = await reconcileBranch(
        res,
        () => {
          onClearBeforeSwitch();
          setActiveLeafId(null);
          setTreeEntries([]);
        },
        async () => {
          reloadResultRef.current = await onReloadSession(selectedSessionId);
        },
      );
      if (visibleSessionRef.current !== selectedSessionId) return false;
      const reloadResult = reloadResultRef.current;
      const reloadVerified =
        switched &&
        reloadResult != null &&
        reloadResult.consistent !== false &&
        (reloadResult.activeLeafId ?? null) === (entryId ?? null);
      if (!reloadVerified) {
        toast.error(
          !switched
            ? locale === 'zh-CN'
              ? `切换分支失败 (${res.status}): ${res.error}`
              : `Branch switch failed (${res.status}): ${res.error}`
            : locale === 'zh-CN'
              ? '分支已请求切换，但会话状态未能一致刷新，已中止后续操作。'
              : 'Branch switch could not be verified after reload; follow-up action aborted.',
        );
        return false;
      }
      if (!options?.silentInfo) {
        toast.info(formatSwitchedInfo(entryId ?? 'root'));
      }
      return true;
    },
    [
      selectedSessionId,
      streaming,
      compactingContext,
      onError,
      csrf,
      treeVersion,
      visibleSessionRef,
      onClearBeforeSwitch,
      onReloadSession,
      locale,
      formatSwitchedInfo,
    ],
  );

  return {
    treeEntries,
    setTreeEntries,
    activeLeafId,
    setActiveLeafId,
    treeVersion,
    setTreeVersion,
    resetTree,
    handleSwitchBranch,
  };
}
