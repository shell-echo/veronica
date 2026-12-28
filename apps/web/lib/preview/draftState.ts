/**
 * Pure state-transition helpers for PreviewHost text draft & save coordination (P1-16).
 *
 * Protects against:
 * 1. Stale save callbacks clobbering edits made while a save request was in flight.
 * 2. Cross-file switches applying an older file's save response to a newly opened file.
 * 3. Descriptor refresh effects overwriting active unsaved user edits.
 * 4. `save_as_copy` accidentally advancing the original file's confirmed version baseline.
 */

export interface PreviewDraftBaseline {
  sourceIdentity: string;
  versionToken: string;
}

export interface SaveCallbackEvaluationInput {
  currentFileGen: number;
  capturedFileGen: number;
  currentSaveSeq: number;
  capturedSaveSeq: number;
  currentSourceIdentity: string;
  capturedSourceIdentity: string;
  currentDraftRevision: number;
  capturedDraftRevision: number;
  saveMode: 'in_place_overwrite' | 'save_as_new_revision' | 'save_as_copy';
  currentBaseline: PreviewDraftBaseline;
  returnedVersionToken?: string;
}

export interface SaveCallbackEvaluationResult {
  stale: boolean;
  draftMovedDuringSave: boolean;
  shouldExitEditMode: boolean;
  nextBaseline: PreviewDraftBaseline;
}

export function evaluateSaveCallback(input: SaveCallbackEvaluationInput): SaveCallbackEvaluationResult {
  const stale =
    input.currentFileGen !== input.capturedFileGen ||
    input.currentSaveSeq !== input.capturedSaveSeq ||
    input.currentSourceIdentity !== input.capturedSourceIdentity;

  if (stale) {
    return {
      stale: true,
      draftMovedDuringSave: false,
      shouldExitEditMode: false,
      nextBaseline: input.currentBaseline,
    };
  }

  const draftMovedDuringSave = input.currentDraftRevision !== input.capturedDraftRevision;

  // `save_as_copy` writes a distinct file and MUST NOT advance the original file's confirmed baseline
  const shouldAdvanceBaseline =
    input.saveMode === 'in_place_overwrite' &&
    Boolean(input.returnedVersionToken) &&
    input.currentBaseline.sourceIdentity === input.capturedSourceIdentity;

  const nextBaseline: PreviewDraftBaseline = shouldAdvanceBaseline
    ? {
        sourceIdentity: input.capturedSourceIdentity,
        versionToken: input.returnedVersionToken!,
      }
    : input.currentBaseline;

  return {
    stale: false,
    draftMovedDuringSave,
    shouldExitEditMode: !draftMovedDuringSave,
    nextBaseline,
  };
}

export interface DescriptorResetDecisionInput {
  sourceChanged: boolean;
  editing: boolean;
  hasSameSourceConflict: boolean;
  currentDraftRevision: number;
  lastSyncedDraftRevision: number;
  saveInFlight: boolean;
}

export function shouldResetDraftOnDescriptorChange(input: DescriptorResetDecisionInput): boolean {
  if (input.sourceChanged) return true;
  if (input.hasSameSourceConflict) return false;
  if (input.saveInFlight) return false;
  if (input.editing && input.currentDraftRevision !== input.lastSyncedDraftRevision) {
    return false;
  }
  return true;
}
