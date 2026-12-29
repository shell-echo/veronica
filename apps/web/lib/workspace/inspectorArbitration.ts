/**
 * Centralized right-pane auto-open, dismissal, and focus arbitration for Workspace.
 *
 * Priority hierarchy (highest to lowest):
 *   1. User explicit manual dismiss (blocks all automatic opens until user manually reopens)
 *   2. User explicit manual open (always succeeds and clears dismissal for that session)
 *   3. Active live structured artifact stream (opens once per run; never preempted by background sandbox discovery)
 *   4. Active computer tool execution (opens once per session when right pane is closed)
 *   5. Background sandbox discovery (opens `files` once per session ONLY if no live artifact or active panel owns focus)
 */

export type RightPaneTriggerKind =
  | 'manual_open'
  | 'manual_close'
  | 'live_structured_stream'
  | 'computer_tool'
  | 'background_sandbox_discovery';

export interface RightPaneArbitrationState {
  dismissedSessions: ReadonlySet<string>;
  autoOpenedSessions: ReadonlySet<string>;
  autoOpenedLiveRuns: ReadonlySet<string>;
}

export interface RightPaneArbitrationRequest {
  kind: RightPaneTriggerKind;
  sessionId: string;
  targetTab: string;
  isDesktopLayout: boolean;
  sessionErased: boolean;
  rightPaneCurrentlyOpen: boolean;
  hasActiveLiveStructuredStream: boolean;
  runKey?: string;
}

export interface RightPaneArbitrationDecision {
  action: 'open' | 'close' | 'noop';
  nextTab?: string;
  nextState: RightPaneArbitrationState;
}

export function createRightPaneArbitrationState(): RightPaneArbitrationState {
  return {
    dismissedSessions: new Set<string>(),
    autoOpenedSessions: new Set<string>(),
    autoOpenedLiveRuns: new Set<string>(),
  };
}

export function arbitrateRightPaneTransition(
  state: RightPaneArbitrationState,
  req: RightPaneArbitrationRequest,
): RightPaneArbitrationDecision {
  const { kind, sessionId, targetTab, isDesktopLayout, sessionErased } = req;
  if (!sessionId) {
    return { action: 'noop', nextState: state };
  }

  if (kind === 'manual_close') {
    const dismissed = new Set(state.dismissedSessions);
    dismissed.add(sessionId);
    return {
      action: 'close',
      nextState: {
        ...state,
        dismissedSessions: dismissed,
      },
    };
  }

  if (kind === 'manual_open') {
    const dismissed = new Set(state.dismissedSessions);
    dismissed.delete(sessionId);
    return {
      action: 'open',
      nextTab: targetTab,
      nextState: {
        ...state,
        dismissedSessions: dismissed,
      },
    };
  }

  // Automatic triggers apply only on desktop for non-erased, non-dismissed sessions
  if (!isDesktopLayout || sessionErased || state.dismissedSessions.has(sessionId)) {
    return { action: 'noop', nextState: state };
  }

  if (kind === 'live_structured_stream') {
    const runKey = req.runKey || `${sessionId}::live`;
    if (state.autoOpenedLiveRuns.has(runKey)) {
      return { action: 'noop', nextState: state };
    }
    const nextRuns = new Set(state.autoOpenedLiveRuns);
    nextRuns.add(runKey);
    const nextSessions = new Set(state.autoOpenedSessions);
    nextSessions.add(sessionId);
    return {
      action: 'open',
      nextTab: targetTab,
      nextState: {
        ...state,
        autoOpenedSessions: nextSessions,
        autoOpenedLiveRuns: nextRuns,
      },
    };
  }

  if (kind === 'computer_tool') {
    if (req.rightPaneCurrentlyOpen || req.hasActiveLiveStructuredStream) {
      return { action: 'noop', nextState: state };
    }
    if (state.autoOpenedSessions.has(sessionId)) {
      return { action: 'noop', nextState: state };
    }
    const nextSessions = new Set(state.autoOpenedSessions);
    nextSessions.add(sessionId);
    return {
      action: 'open',
      nextTab: targetTab,
      nextState: {
        ...state,
        autoOpenedSessions: nextSessions,
      },
    };
  }

  // background_sandbox_discovery: lowest priority; NEVER preempt an active live stream or open pane
  if (req.hasActiveLiveStructuredStream || req.rightPaneCurrentlyOpen || state.autoOpenedSessions.has(sessionId)) {
    return { action: 'noop', nextState: state };
  }
  const nextSessions = new Set(state.autoOpenedSessions);
  nextSessions.add(sessionId);
  return {
    action: 'open',
    nextTab: targetTab,
    nextState: {
      ...state,
      autoOpenedSessions: nextSessions,
    },
  };
}
