import type { Delivery } from './artifacts';
import type { GroupedConversationItem, WorkspaceSessionMessage } from './toolPresentation';

export interface ReplayChapterLike {
  event_id: string;
  call_id?: string;
  offset_ms: number;
  end_offset_ms?: number;
  tool_name?: string;
}

export interface TimelineEventLike {
  event_id: string;
  payload?: Record<string, unknown>;
}

export interface TurnReplayScope {
  turnLabel: string;
  rangeStartMs: number | null;
  rangeEndMs: number | null;
  startEventIndex: number | null;
  endEventIndex: number | null;
  matchedChapterCount: number;
  matchedEventCount: number;
}

export interface SingleStepSeekTarget {
  offsetMs: number | null;
  eventIndex: number | null;
}

export interface TurnDeliveryGroup {
  key: string;
  turnNumber: number;
  label: string;
  promptPreview?: string;
  anchorKey?: string;
  files: Delivery[];
}

export interface SessionTurnMeta {
  turnNumber: number;
  label: string;
  shortLabel: string;
  callIds: string[];
}

export interface TaskTimelineMarker {
  turnNumber: number;
  label: string;
  shortLabel: string;
  startMs: number | null;
  endMs: number | null;
  startEventIndex: number | null;
  endEventIndex: number | null;
}

/**
 * Extract ordered per-turn computer call metadata from the current conversation branch.
 */
export function extractSessionTurnMetas(
  groupedConversation: ReadonlyArray<GroupedConversationItem | { kind: string }>,
  locale: 'zh-CN' | 'en',
): SessionTurnMeta[] {
  const isZh = locale === 'zh-CN';
  const metas: SessionTurnMeta[] = [];
  let turnNum = 0;
  let lastUserPrompt = '';

  for (const item of groupedConversation) {
    if (item.kind === 'user' && 'message' in item) {
      lastUserPrompt = (item.message.content || '').trim().replace(/\s+/g, ' ');
      continue;
    }
    if (item.kind !== 'assistant_turn' || !('steps' in item) || !Array.isArray(item.steps)) continue;
    turnNum += 1;
    const callIds = Array.from(
      new Set(
        item.steps
          .filter((s) => isComputerToolName(s.toolName) && typeof s.callId === 'string' && s.callId.trim())
          .map((s) => s.callId!.trim()),
      ),
    );
    if (callIds.length === 0) continue;
    const shortLabel = isZh ? `任务 ${turnNum}` : `Task ${turnNum}`;
    const label = lastUserPrompt
      ? `${shortLabel} · ${lastUserPrompt.slice(0, 18)}${lastUserPrompt.length > 18 ? '…' : ''}`
      : shortLabel;
    metas.push({ turnNumber: turnNum, label, shortLabel, callIds });
  }
  return metas;
}

/**
 * Map per-turn metadata onto exact video [startMs, endMs] and timeline [startEventIndex, endEventIndex] markers
 * so scrubber tracks can draw crisp task boundary dividers and hover previews can identify each task.
 */
export function buildSessionTaskMarkers(params: {
  turnMetas: readonly SessionTurnMeta[];
  chapters: readonly ReplayChapterLike[];
  timelineEvents: readonly TimelineEventLike[];
  videoDurationMs?: number;
}): TaskTimelineMarker[] {
  const markers: TaskTimelineMarker[] = [];
  for (const meta of params.turnMetas) {
    const scope = resolveTurnReplayScope({
      turnLabel: meta.label,
      callIds: meta.callIds,
      chapters: params.chapters,
      timelineEvents: params.timelineEvents,
      videoDurationMs: params.videoDurationMs,
    });
    if (!scope) continue;
    markers.push({
      turnNumber: meta.turnNumber,
      label: meta.label,
      shortLabel: meta.shortLabel,
      startMs: scope.rangeStartMs,
      endMs: scope.rangeEndMs,
      startEventIndex: scope.startEventIndex,
      endEventIndex: scope.endEventIndex,
    });
  }
  return markers;
}

export function isComputerToolName(toolName: string | undefined): boolean {
  if (!toolName) return false;
  return (
    toolName.startsWith('sandbox_') ||
    toolName.startsWith('browser_') ||
    toolName.startsWith('desktop_')
  );
}

function getEventCallId(ev: TimelineEventLike): string {
  const raw = ev.payload?.call_id;
  return typeof raw === 'string' ? raw.trim() : '';
}

function getEventToolName(ev: TimelineEventLike): string {
  const raw = ev.payload?.tool_name;
  return typeof raw === 'string' ? raw.trim() : '';
}

/**
 * Resolve exact video time span [rangeStartMs, rangeEndMs] and event index span
 * [startEventIndex, endEventIndex] for a single conversation turn using its exact tool call IDs.
 * Never falls back to unrelated turns' events by tool name.
 */
export function resolveTurnReplayScope(params: {
  turnLabel: string;
  callIds: readonly string[];
  chapters: readonly ReplayChapterLike[];
  timelineEvents: readonly TimelineEventLike[];
  videoDurationMs?: number;
}): TurnReplayScope | null {
  const normalizedIds = Array.from(new Set(params.callIds.map((c) => c.trim()).filter(Boolean)));
  if (normalizedIds.length === 0) return null;
  const callIdSet = new Set(normalizedIds);

  const matchedEventIndices: number[] = [];
  const matchedEventIds = new Set<string>();
  for (let i = 0; i < params.timelineEvents.length; i += 1) {
    const ev = params.timelineEvents[i];
    const cid = getEventCallId(ev);
    if (cid && callIdSet.has(cid)) {
      matchedEventIndices.push(i);
      if (ev.event_id) matchedEventIds.add(ev.event_id);
    }
  }

  const matchedChapters: ReplayChapterLike[] = [];
  for (const ch of params.chapters) {
    if ((ch.call_id && callIdSet.has(ch.call_id)) || (ch.event_id && matchedEventIds.has(ch.event_id))) {
      matchedChapters.push(ch);
    }
  }

  if (matchedChapters.length === 0 && matchedEventIndices.length === 0) {
    return null;
  }

  let rangeStartMs: number | null = null;
  let rangeEndMs: number | null = null;
  if (matchedChapters.length > 0) {
    let minStart = Infinity;
    let maxEnd = 0;
    for (const ch of matchedChapters) {
      const s = Math.max(0, Math.round(ch.offset_ms));
      const e = Math.max(s + 400, Math.round(ch.end_offset_ms ?? s + 1200));
      if (s < minStart) minStart = s;
      if (e > maxEnd) maxEnd = e;
    }
    const maxDur =
      typeof params.videoDurationMs === 'number' && params.videoDurationMs > 0
        ? params.videoDurationMs
        : maxEnd;
    rangeStartMs = Math.max(0, Math.min(minStart, maxDur));
    rangeEndMs = Math.max(rangeStartMs + 300, Math.min(maxEnd, maxDur));
  }

  return {
    turnLabel: params.turnLabel,
    rangeStartMs,
    rangeEndMs,
    startEventIndex: matchedEventIndices.length > 0 ? matchedEventIndices[0] : null,
    endEventIndex: matchedEventIndices.length > 0 ? matchedEventIndices[matchedEventIndices.length - 1] : null,
    matchedChapterCount: matchedChapters.length,
    matchedEventCount: matchedEventIndices.length,
  };
}

/**
 * Resolve exact video offset and timeline event index for clicking a single tool step.
 * When `callId` is provided, never falls back to a different turn's call with the same `toolName`.
 */
export function resolveSingleStepSeekTarget(params: {
  callId?: string;
  toolName?: string;
  chapters: readonly ReplayChapterLike[];
  timelineEvents: readonly TimelineEventLike[];
}): SingleStepSeekTarget {
  const cid = params.callId?.trim() || '';
  const tName = params.toolName?.trim() || '';

  let eventIndex: number | null = null;
  const matchedEventIds = new Set<string>();

  if (cid) {
    for (let i = params.timelineEvents.length - 1; i >= 0; i -= 1) {
      if (getEventCallId(params.timelineEvents[i]) === cid) {
        if (eventIndex === null) eventIndex = i;
        if (params.timelineEvents[i].event_id) {
          matchedEventIds.add(params.timelineEvents[i].event_id);
        }
      }
    }
  } else if (tName) {
    for (let i = params.timelineEvents.length - 1; i >= 0; i -= 1) {
      if (getEventToolName(params.timelineEvents[i]) === tName) {
        eventIndex = i;
        if (params.timelineEvents[i].event_id) {
          matchedEventIds.add(params.timelineEvents[i].event_id);
        }
        break;
      }
    }
  }

  let offsetMs: number | null = null;
  if (cid) {
    const exactCh =
      params.chapters.find((ch) => ch.call_id === cid) ??
      params.chapters.find((ch) => ch.event_id && matchedEventIds.has(ch.event_id));
    if (exactCh) {
      offsetMs = Math.max(0, Math.round(exactCh.offset_ms));
    }
  } else if (tName) {
    for (let i = params.chapters.length - 1; i >= 0; i -= 1) {
      if (params.chapters[i].tool_name === tName) {
        offsetMs = Math.max(0, Math.round(params.chapters[i].offset_ms));
        break;
      }
    }
  }

  return { offsetMs, eventIndex };
}

/**
 * Group session deliveries by their originating conversation turn (`Delivery.entry_id`),
 * matching the exact slice attribution used for inline chat delivery cards.
 */
export function groupDeliveriesByTurn(
  deliveries: readonly Delivery[],
  groupedConversation: ReadonlyArray<GroupedConversationItem | { kind: string }>,
  messages: readonly WorkspaceSessionMessage[],
  locale: 'zh-CN' | 'en',
): TurnDeliveryGroup[] {
  if (deliveries.length === 0) return [];
  const isZh = locale === 'zh-CN';
  const assigned = new Set<string>();
  const groups: TurnDeliveryGroup[] = [];
  let turnNum = 0;
  let lastUserPrompt = '';

  for (const item of groupedConversation) {
    if (item.kind === 'user' && 'message' in item) {
      lastUserPrompt = (item.message.content || '').trim();
      continue;
    }
    if (item.kind !== 'assistant_turn' || !('idx' in item) || !('lastIdx' in item)) continue;
    turnNum += 1;
    const entryIds = new Set<string>();
    for (const msg of messages.slice(item.idx, item.lastIdx + 1)) {
      if (msg.entry_id) entryIds.add(msg.entry_id);
    }
    const turnFiles = deliveries.filter((f) => {
      if (assigned.has(f.delivery_id)) return false;
      return Boolean(f.entry_id && entryIds.has(f.entry_id));
    });
    if (turnFiles.length > 0) {
      for (const f of turnFiles) assigned.add(f.delivery_id);
      const compactPrompt = lastUserPrompt.replace(/\s+/g, ' ').slice(0, 28);
      const fullCompactPrompt = lastUserPrompt.replace(/\s+/g, ' ').slice(0, 64);
      const baseTitle = isZh ? `任务 ${turnNum}` : `Task ${turnNum}`;
      groups.push({
        key: `turn-${turnNum}-${item.idx}`,
        turnNumber: turnNum,
        label: compactPrompt ? `${baseTitle} · ${compactPrompt}${lastUserPrompt.length > 28 ? '…' : ''}` : baseTitle,
        promptPreview: fullCompactPrompt
          ? `${fullCompactPrompt}${lastUserPrompt.replace(/\s+/g, ' ').length > 64 ? '…' : ''}`
          : undefined,
        anchorKey: `assistant-turn-${item.idx}`,
        files: turnFiles,
      });
    }
  }

  const remaining = deliveries.filter((f) => !assigned.has(f.delivery_id));
  if (remaining.length > 0) {
    groups.push({
      key: 'turn-other',
      turnNumber: groups.length + 1,
      label: isZh ? '其他交付文件' : 'Other deliverables',
      files: remaining,
    });
  }

  return groups;
}
