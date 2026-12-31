/**
 * Pure-TypeScript Monotonic Async Export Generation & Cancellation Controller (CAP-05).
 *
 * Strictly separate from genesis document scope keys: binds every async export (rasterization,
 * ZIP packaging, governed server download) to a monotonic generation counter, an `AbortController`,
 * and an explicit `exportFingerprint` (which must include lineage `scopeKey`, `sessionId`,
 * `documentId`, `revision`, `theme`, and `canExportCommitted`).
 *
 * Guarantees:
 * - Fingerprint changes (including A -> B -> A toggles), explicit cancellation, starting a newer
 *   task, or component disposal immediately abort the active `AbortSignal` and permanently
 *   invalidate all prior task handles (`isCurrent() === false`).
 * - A stale task's `finish(generation)` call NEVER clears a newer task's `busy` state.
 */

export interface AsyncExportTaskHandle {
  readonly generation: number;
  readonly signal: AbortSignal;
  readonly isCurrent: () => boolean;
}

export class AsyncExportGenerationController {
  private generation = 0;
  private fingerprint: string;
  private controller: AbortController | null = null;
  private active = false;
  private disposed = false;
  private readonly onBusyChange?: (busy: boolean) => void;

  constructor(initialFingerprint: string, onBusyChange?: (busy: boolean) => void) {
    this.fingerprint = initialFingerprint;
    this.onBusyChange = onBusyChange;
  }

  get isBusy(): boolean {
    return this.active;
  }

  get currentGeneration(): number {
    return this.generation;
  }

  private setBusy(next: boolean): void {
    if (this.active !== next) {
      this.active = next;
      if (!this.disposed) {
        this.onBusyChange?.(next);
      }
    }
  }

  /**
   * Symmetric mount hook for React `<StrictMode>` compatibility: clears `disposed` when an
   * effect re-runs after a StrictMode simulated cleanup while keeping all prior generation
   * handles permanently invalidated (generation monotonically increased during `dispose()`).
   */
  mount(latestFingerprint?: string): void {
    this.disposed = false;
    if (latestFingerprint !== undefined && this.fingerprint !== latestFingerprint) {
      this.fingerprint = latestFingerprint;
      this.cancel();
    }
  }

  /**
   * Synchronize the controller with the latest export eligibility/revision/lineage fingerprint.
   * Any change immediately aborts in-flight tasks and invalidates their generation handles.
   */
  updateFingerprint(nextFingerprint: string): void {
    if (this.fingerprint !== nextFingerprint) {
      this.fingerprint = nextFingerprint;
      this.cancel();
    }
  }

  /**
   * Cancel any in-flight task, increment generation, and clear busy state.
   */
  cancel(): void {
    this.generation += 1;
    if (this.controller) {
      this.controller.abort();
      this.controller = null;
    }
    this.setBusy(false);
  }

  /**
   * Dispose on unmount: permanently aborts active tasks and marks future `isCurrent()` checks false.
   */
  dispose(): void {
    this.generation += 1;
    if (this.controller) {
      this.controller.abort();
      this.controller = null;
    }
    this.active = false;
    this.disposed = true;
  }

  /**
   * Start a new async export task, aborting any previous task atomically.
   */
  begin(): AsyncExportTaskHandle {
    if (this.disposed) {
      const dead = new AbortController();
      dead.abort();
      return {
        generation: -1,
        signal: dead.signal,
        isCurrent: () => false,
      };
    }
    if (this.controller) {
      this.controller.abort();
    }
    this.generation += 1;
    const generation = this.generation;
    const capturedFingerprint = this.fingerprint;
    const controller = new AbortController();
    this.controller = controller;
    this.setBusy(true);

    return {
      generation,
      signal: controller.signal,
      isCurrent: () =>
        !this.disposed &&
        this.generation === generation &&
        this.fingerprint === capturedFingerprint &&
        !controller.signal.aborted,
    };
  }

  /**
   * Release busy state ONLY if `generation` is still the active task generation.
   */
  finish(generation: number): void {
    if (this.generation === generation) {
      this.controller = null;
      this.setBusy(false);
    }
  }
}
