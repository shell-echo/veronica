'use client';

import { useCallback, useState } from 'react';
import { toast } from '@/lib/toast';
import type { TenantSkillInvocationPayload } from '@/lib/capabilities/runtimeCatalog';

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
}

export interface UseTurnRecoveryOptions {
  selectedSessionId: string;
  createSessionOnDemand: () => Promise<string | null>;
  executeStreamingTurn: (
    targetSessionId: string,
    userPrompt: string,
    model: string,
    toolsList: string[],
    hitlApproved?: boolean,
    taskTag?: string,
    continuing?: boolean,
    skillInvocation?: TenantSkillInvocationPayload,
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
  executeStreamingTurn,
  onRecordToolCard,
  hitlSessionChangedMessage,
  formatHitlRejectedMessage,
}: UseTurnRecoveryOptions) {
  const [pendingHitl, setPendingHitl] = useState<PendingHitlRequest | null>(null);

  const approveHitl = useCallback(async () => {
    if (!pendingHitl) return;
    const req = pendingHitl;
    setPendingHitl(null);
    let targetSessionId = req.sessionId;
    if (targetSessionId) {
      if (targetSessionId !== selectedSessionId) {
        toast.warning(hitlSessionChangedMessage);
        return;
      }
    } else {
      const created = await createSessionOnDemand();
      if (!created) return;
      targetSessionId = created;
    }
    onRecordToolCard({
      toolName: req.gatedTools.join(', '),
      status: 'approved',
      payload: { decision: 'approved', session_id: targetSessionId, model: req.model, grant_id: req.grantId },
    });
    await executeStreamingTurn(
      targetSessionId,
      req.prompt,
      req.model,
      req.tools,
      true,
      req.taskTag,
      req.continuing,
      req.skillInvocation,
    );
  }, [
    pendingHitl,
    selectedSessionId,
    hitlSessionChangedMessage,
    createSessionOnDemand,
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
