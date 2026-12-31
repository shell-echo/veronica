import { useCallback, useRef, useState } from 'react';
import { toast } from '@/lib/toast';
import type { TenantSkillInvocationPayload } from '@/lib/capabilities/runtimeCatalog';
import type { LiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';

export interface HitlContinuationOptions {
  baseAccumulatedText?: string;
  initialAutoContinueAttempts?: number;
  hideOptimisticUserMessage?: boolean;
  originalUserPrompt?: string;
  continuingLeafEntryId?: string | null;
  overrideBranchLeafId?: string | null;
  overridePriorSnapshots?: readonly LiveArtifactSnapshot[];
  isRepairPass?: boolean;
  repairPassAttempt?: number;
  initialAutoRepairAttempts?: number;
  lastRepairDiagnosticFingerprint?: string | null;
}

export interface PendingHitlRequest {
  sessionId: string;
  prompt: string;
  model: string;
  grantId: string;
  tools: string[];
  gatedTools: string[];
  taskTag?: string;
  continuing?: boolean;
  skillInvocation?: TenantSkillInvocationPayload;
  forceAutonomous?: boolean;
  attachmentIds?: string[];
  continuationOpts?: HitlContinuationOptions;
}

export interface UseTurnRecoveryOptions {
  selectedSessionId: string;
  createSessionOnDemand: (opts?: { forceAutonomous?: boolean }) => Promise<string | null>;
  onBeforeApprovedExecute?: (targetSessionId: string, req: PendingHitlRequest) => Promise<string | null>;
  onApprovalBusyChange?: (busy: boolean) => void;
  executeStreamingTurn: (
    targetSessionId: string,
    userPrompt: string,
    model: string,
    toolsList: string[],
    hitlApproved?: boolean,
    taskTag?: string,
    continuing?: boolean,
    skillInvocation?: TenantSkillInvocationPayload,
    forceAutonomous?: boolean,
    continuationOpts?: HitlContinuationOptions,
  ) => Promise<void>;
  onRecordToolCard: (entry: {
    toolName: string;
    status: 'approved' | 'rejected';
    payload: Record<string, unknown>;
  }) => void;
  hitlSessionChangedMessage: string;
  formatHitlRejectedMessage: (tools: string) => string;
}

/**
 * Owns HITL approval recovery & interrupted-turn resumption flow
 * (extracted from WorkspaceClient — P2-01).
 */
export function useTurnRecovery({
  selectedSessionId,
  createSessionOnDemand,
  onBeforeApprovedExecute,
  onApprovalBusyChange,
  executeStreamingTurn,
  onRecordToolCard,
  hitlSessionChangedMessage,
  formatHitlRejectedMessage,
}: UseTurnRecoveryOptions) {
  const [pendingHitl, setPendingHitl] = useState<PendingHitlRequest | null>(null);
  const approvingRef = useRef(false);

  const approveHitl = useCallback(async () => {
    if (!pendingHitl || approvingRef.current) return;
    const req = pendingHitl;
    setPendingHitl(null);
    approvingRef.current = true;
    onApprovalBusyChange?.(true);
    try {
      let targetSessionId = req.sessionId;
      if (targetSessionId) {
        if (targetSessionId !== selectedSessionId) {
          toast.warning(hitlSessionChangedMessage);
          return;
        }
      } else {
        const created = await createSessionOnDemand(
          req.forceAutonomous ? { forceAutonomous: true } : undefined,
        );
        if (!created) return;
        targetSessionId = created;
      }
      let finalPrompt = req.prompt;
      if (onBeforeApprovedExecute && req.attachmentIds && req.attachmentIds.length > 0) {
        const prepared = await onBeforeApprovedExecute(targetSessionId, req);
        if (prepared === null) return;
        finalPrompt = prepared;
      }
      onRecordToolCard({
        toolName: req.gatedTools.join(', '),
        status: 'approved',
        payload: { decision: 'approved', session_id: targetSessionId, model: req.model, grant_id: req.grantId },
      });
      // Release approval busy guard before awaiting the long-running stream so users can switch
      // sessions or start another task while this approved turn executes in the background.
      approvingRef.current = false;
      onApprovalBusyChange?.(false);
      await executeStreamingTurn(
        targetSessionId,
        finalPrompt,
        req.model,
        req.tools,
        true,
        req.taskTag,
        req.continuing,
        req.skillInvocation,
        req.forceAutonomous,
        req.continuationOpts,
      );
    } finally {
      approvingRef.current = false;
      onApprovalBusyChange?.(false);
    }
  }, [
    pendingHitl,
    selectedSessionId,
    hitlSessionChangedMessage,
    createSessionOnDemand,
    onBeforeApprovedExecute,
    onApprovalBusyChange,
    onRecordToolCard,
    executeStreamingTurn,
  ]);

  const rejectHitl = useCallback(() => {
    if (!pendingHitl) return;
    const req = pendingHitl;
    setPendingHitl(null);
    onRecordToolCard({
      toolName: req.gatedTools.join(', '),
      status: 'rejected',
      payload: { decision: 'rejected', model: req.model, grant_id: req.grantId },
    });
    toast.info(formatHitlRejectedMessage(req.gatedTools.join(', ')));
  }, [pendingHitl, onRecordToolCard, formatHitlRejectedMessage]);

  return {
    pendingHitl,
    setPendingHitl,
    approveHitl,
    rejectHitl,
  };
}
