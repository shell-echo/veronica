export type SessionUnreadStatus = 'done' | 'interrupted';

export interface PerSessionRunRecord<
  TMsg = unknown,
  TStep = unknown,
  TStage extends string = string,
  TPlan = unknown,
  TUsage = unknown,
  THud = unknown,
  TCard = unknown,
  TStruct = unknown,
> {
  sessionId: string;
  runId: string;
  pendingUserMessage: TMsg;
  streamingText: string;
  streamingStructuredArtifacts?: readonly TStruct[];
  steps: TStep[];
  stage: TStage;
  routeSummary: string | null;
  toolCount: number;
  loopWarning: boolean;
  plan: TPlan | null;
  usage: TUsage | null;
  compactedMessages: number;
  liveHudAction: THud | null;
  toolCards: TCard[];
}

export function startSessionRun<TRec extends { sessionId: string; runId: string }>(
  runs: Record<string, TRec>,
  next: TRec,
): Record<string, TRec> {
  return { ...runs, [next.sessionId]: next };
}

export function patchSessionRun<TRec extends { sessionId: string; runId: string }>(
  runs: Record<string, TRec>,
  sessionId: string,
  runId: string,
  updater: (cur: TRec) => TRec,
): Record<string, TRec> {
  const cur = runs[sessionId];
  if (!cur || cur.runId !== runId) return runs;
  const updated = updater(cur);
  if (updated === cur) return runs;
  return { ...runs, [sessionId]: updated };
}

export function finishSessionRun<TRec extends { sessionId: string; runId: string }>(
  runs: Record<string, TRec>,
  sessionId: string,
  runId: string,
): Record<string, TRec> {
  const cur = runs[sessionId];
  if (!cur || cur.runId !== runId) return runs;
  const next = { ...runs };
  delete next[sessionId];
  return next;
}

export function markSessionUnread(
  unread: Record<string, SessionUnreadStatus>,
  sessionId: string,
  status: SessionUnreadStatus,
): Record<string, SessionUnreadStatus> {
  if (!sessionId || unread[sessionId] === status) return unread;
  return { ...unread, [sessionId]: status };
}

export function clearSessionUnread(
  unread: Record<string, SessionUnreadStatus>,
  sessionId: string,
): Record<string, SessionUnreadStatus> {
  if (!sessionId || !(sessionId in unread)) return unread;
  const next = { ...unread };
  delete next[sessionId];
  return next;
}

/**
 * Determine whether an async on-demand session creation (`POST /sessions` + sidebar refresh)
 * still owns the blank New Chat view and may claim selection/composer state.
 * Returns false if the user started another New Chat, switched sessions, or changed identity
 * while creation was in flight.
 */
export function canClaimViewAfterAsyncCreate(
  currentNavEpoch: number,
  startNavEpoch: number,
  currentVisibleSessionId: string,
): boolean {
  return currentNavEpoch === startNavEpoch && !currentVisibleSessionId;
}

/**
 * Determine whether the user is currently viewing `targetSessionId`, including the brief window
 * right after an on-demand session creation before `visibleSession` flushes — strictly gated by
 * the navigation epoch so `popstate` / New Chat / session switches can never be clobbered by a
 * stale in-flight creation.
 */
export function isViewingSessionTarget(
  visibleSessionId: string,
  targetSessionId: string,
  justCreatedSessionId: string | null,
  justCreatedNavEpoch: number,
  currentNavEpoch: number,
): boolean {
  return (
    visibleSessionId === targetSessionId ||
    (!visibleSessionId &&
      justCreatedSessionId === targetSessionId &&
      justCreatedNavEpoch === currentNavEpoch)
  );
}

/**
 * Resolve the work order ID for a session turn without prematurely mutating the continuation map.
 * Call `consumeSessionContinuationOnAccept` only once the server accepts the request (`res.ok`).
 */
export function resolveSessionContinuationOrder(
  continuations: Readonly<Record<string, string>>,
  sessionId: string,
  continuing: boolean,
  fallbackOrder: string,
): { order: string; savedOrder: string | undefined } {
  const savedOrder = continuations[sessionId];
  const order = continuing && savedOrder ? savedOrder : fallbackOrder;
  return { order, savedOrder };
}

/**
 * Consume a previously stored continuation work order only after the server accepts the turn,
 * preserving the mapping if pre-accept submission fails (e.g. HTTP 429/500 or network error).
 */
export function consumeSessionContinuationOnAccept(
  continuations: Record<string, string>,
  sessionId: string,
  savedOrder: string | undefined,
): void {
  if (savedOrder !== undefined && continuations[sessionId] === savedOrder) {
    delete continuations[sessionId];
  }
}

/**
 * Pure controller map matching `useTurnStream`'s multi-session ownership invariants
 * (safe for unit tests without React runtime).
 */
export class SessionStreamControllerRegistry {
  private readonly controllers = new Map<string, AbortController>();

  begin(sessionId: string): AbortController {
    const existing = this.controllers.get(sessionId);
    const ac = new AbortController();
    if (existing && existing !== ac) {
      try {
        existing.abort();
      } catch {
        // ignore abort error
      }
    }
    this.controllers.set(sessionId, ac);
    return ac;
  }

  get(sessionId: string): AbortController | null {
    return this.controllers.get(sessionId) ?? null;
  }

  isOwned(sessionId: string, controller: AbortController): boolean {
    return this.controllers.get(sessionId) === controller;
  }

  release(sessionId: string, controller: AbortController): boolean {
    if (this.controllers.get(sessionId) !== controller) return false;
    this.controllers.delete(sessionId);
    return true;
  }

  abortSession(sessionId: string): AbortController | null {
    const ctrl = this.controllers.get(sessionId) ?? null;
    if (ctrl) {
      try {
        ctrl.abort();
      } catch {
        // ignore abort error
      }
    }
    return ctrl;
  }

  abortAll(): void {
    const all = Array.from(this.controllers.values());
    this.controllers.clear();
    for (const ctrl of all) {
      try {
        ctrl.abort();
      } catch {
        // ignore abort error
      }
    }
  }

  activeSessionIds(): string[] {
    return Array.from(this.controllers.keys());
  }
}
