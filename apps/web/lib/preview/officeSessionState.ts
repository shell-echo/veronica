/**
 * Pure, deterministic state machine for Professional Office Engine sessions
 * (Collabora Online WOPI & ONLYOFFICE Docs).
 *
 * Enforces:
 * - Strict boolean parsing for Collabora PostMessage payloads (`Modified`, `success`)
 * - Separation between document modified flag (`Doc_ModifiedStatus`) and persistence
 *   confirmation (`Action_Save_Resp`), so save errors/uncertainty can never be cleared
 *   by a plain `Modified=false` notification
 * - Strict correlation safety when Collabora's protocol lacks save correlation IDs:
 *   once any save times out in the current iframe connection (`sessionSaveCorrelated = false`),
 *   no subsequent `Action_Save_Resp(success=true)` on that same connection can be proven not to
 *   belong to the timed-out save — preventing any N-save out-of-order false `'saved'` while
 *   never hanging in `'saving'`, and offering a clean reconnect-and-verify recovery path
 * - Unified unsaved-edit exit gating (`allow` | `confirm_dirty` | `block_saving`)
 * - Working-copy request freshness validation across descriptor/session switches
 */

export type OfficeSaveState = 'idle' | 'dirty' | 'saving' | 'saved';

export interface OfficeSaveMachineState {
  saveState: OfficeSaveState;
  saveError: string | null;
  modifySeq: number;
  inFlightSaveSeq: number | null;
  sessionSaveCorrelated: boolean;
  saveOutcomeUncertain: boolean;
}

export function createInitialOfficeSaveState(): OfficeSaveMachineState {
  return {
    saveState: 'idle',
    saveError: null,
    modifySeq: 0,
    inFlightSaveSeq: null,
    sessionSaveCorrelated: true,
    saveOutcomeUncertain: false,
  };
}

/**
 * Parse Collabora PostMessage booleans strictly.
 * Returns `null` for missing/unknown/malformed values so they are ignored
 * rather than falsely interpreted as "saved" or "unmodified".
 */
export function parseStrictCollaboraBool(value: unknown): boolean | null {
  if (value === true || value === 1) return true;
  if (value === false || value === 0) return false;
  if (typeof value === 'string') {
    const norm = value.trim().toLowerCase();
    if (norm === 'true' || norm === '1') return true;
    if (norm === 'false' || norm === '0') return false;
  }
  return null;
}

export function reduceDocModifiedStatus(
  state: OfficeSaveMachineState,
  rawModified: unknown,
): OfficeSaveMachineState {
  const parsed = parseStrictCollaboraBool(rawModified);
  if (parsed === null) {
    return state;
  }
  if (parsed === true) {
    return {
      ...state,
      modifySeq: state.modifySeq + 1,
      saveState: state.inFlightSaveSeq !== null ? 'saving' : 'dirty',
    };
  }
  // `Modified=false` NEVER grants `'saved'` while a save is in flight, after a save failure,
  // or once a save timeout has invalidated response correlation in this session.
  if (
    state.inFlightSaveSeq !== null ||
    state.saveError !== null ||
    !state.sessionSaveCorrelated ||
    state.saveOutcomeUncertain
  ) {
    return state;
  }
  return {
    ...state,
    saveState: 'saved',
  };
}

export function reduceSaveDispatched(state: OfficeSaveMachineState): OfficeSaveMachineState {
  return {
    ...state,
    saveState: 'saving',
    saveError: null,
    inFlightSaveSeq: state.modifySeq,
  };
}

export function reduceSaveDispatchFailed(
  state: OfficeSaveMachineState,
  errorMessage: string,
): OfficeSaveMachineState {
  return {
    ...state,
    saveState: 'dirty',
    saveError: errorMessage,
    inFlightSaveSeq: null,
    saveOutcomeUncertain: true,
  };
}

export function reduceSaveTimedOut(
  state: OfficeSaveMachineState,
  errorMessage: string,
): OfficeSaveMachineState {
  if (state.inFlightSaveSeq === null) {
    return state;
  }
  return {
    ...state,
    saveState: 'dirty',
    saveError: errorMessage,
    inFlightSaveSeq: null,
    sessionSaveCorrelated: false,
    saveOutcomeUncertain: true,
  };
}

export function reduceSaveResponse(
  state: OfficeSaveMachineState,
  rawSuccess: unknown,
  failureMessage: string,
  ambiguousMessage = 'A previous save timed out in this editor session; reconnect to verify persisted content cleanly.',
): OfficeSaveMachineState {
  const succeeded = parseStrictCollaboraBool(rawSuccess) === true;

  // Explicit failure ALWAYS surfaces immediately — never swallowed as a stale response!
  if (!succeeded) {
    return {
      ...state,
      saveState: 'dirty',
      saveError: failureMessage,
      inFlightSaveSeq: null,
      saveOutcomeUncertain: true,
    };
  }

  // Late success arriving when no save is currently in flight (e.g. after timeout or failed retry):
  // NEVER flip dirty/failed state to `'saved'`.
  if (state.inFlightSaveSeq === null) {
    return state;
  }

  // Once any save timed out on this iframe connection, Collabora's protocol lacks request IDs so
  // no later `success=true` can be proven NOT to belong to the timed-out save.
  // Settle out of `'saving'` immediately (never hang) while keeping `'dirty'` until reconnect.
  if (!state.sessionSaveCorrelated) {
    return {
      ...state,
      saveState: 'dirty',
      saveError: ambiguousMessage,
      inFlightSaveSeq: null,
      saveOutcomeUncertain: true,
    };
  }

  const savedAtSeq = state.inFlightSaveSeq;
  const modifiedWhileSaving = state.modifySeq > savedAtSeq;
  return {
    ...state,
    saveState: modifiedWhileSaving ? 'dirty' : 'saved',
    saveError: null,
    inFlightSaveSeq: null,
    saveOutcomeUncertain: false,
  };
}

export function reduceSessionClosed(state: OfficeSaveMachineState): OfficeSaveMachineState {
  return {
    ...state,
    inFlightSaveSeq: null,
    saveState: state.saveState === 'saving' ? 'dirty' : state.saveState,
    saveOutcomeUncertain: state.saveState === 'saving' ? true : state.saveOutcomeUncertain,
  };
}

export type OfficeExitDecision = 'allow' | 'confirm_dirty' | 'block_saving';

export function evaluateOfficeExitGuard(input: {
  inEditMode: boolean;
  saveState: OfficeSaveState;
}): OfficeExitDecision {
  if (!input.inEditMode) return 'allow';
  if (input.saveState === 'saving') return 'block_saving';
  if (input.saveState === 'dirty') return 'confirm_dirty';
  return 'allow';
}

export function canAcceptWorkingCopyResult(input: {
  requestSeq: number;
  currentSeq: number;
  originDescriptorId: string;
  currentDescriptorId: string;
  originSessionId: string;
  currentSessionId: string;
}): boolean {
  return (
    input.requestSeq === input.currentSeq &&
    input.originDescriptorId === input.currentDescriptorId &&
    input.originSessionId === input.currentSessionId
  );
}
