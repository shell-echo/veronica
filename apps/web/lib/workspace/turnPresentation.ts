import type { LiveUsage } from './contextInsights.ts';
import type { StructuredStreamArtifact } from './structuredStream.ts';
import type { ExecutionStepItem, GroupedConversationItem, WorkspaceSessionMessage } from './toolPresentation.ts';

export type InterruptedTurn = {
  kind: 'interrupted';
  id: string;
  owner?: string;
  prompt: string;
  partial: string;
  copyablePartial?: string;
  preParsedStructuredArtifacts?: readonly StructuredStreamArtifact[];
  notice: string;
  usage: LiveUsage;
  steps: ExecutionStepItem[];
};

// Aborted turns have no persisted entries. Keep them in view only, never in
// branch mutations, model history, compaction, or artifact associations.
export function withInterruptions(
  history: GroupedConversationItem[], messages: WorkspaceSessionMessage[],
  session: string, attempts: InterruptedTurn[], owner?: string,
): (GroupedConversationItem | InterruptedTurn)[] {
  const result: (GroupedConversationItem | InterruptedTurn)[] = [];
  const byOrigin = new Map<string | null, InterruptedTurn[]>();
  for (const attempt of attempts) {
    if (attempt.usage.session !== session) continue;
    if (owner !== undefined && attempt.owner !== owner) continue;
    const key = attempt.usage.origin;
    const bucket = byOrigin.get(key) ?? [];
    bucket.push(attempt);
    byOrigin.set(key, bucket);
  }
  result.push(...byOrigin.get(null) ?? []);
  for (const item of history) {
    result.push(item);
    const end = item.kind === 'user' ? item.idx : item.lastIdx;
    const leaf = messages[end]?.entry_id;
    if (leaf) result.push(...byOrigin.get(leaf) ?? []);
  }
  return result;
}

export function stopSteps(steps: ExecutionStepItem[], stopped: string): ExecutionStepItem[] {
  return steps.map(step => step.status === 'running'
    ? { ...step, status: 'error', summary: stopped }
    : step);
}
