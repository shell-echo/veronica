/**
 * Per-target frame capture sequence & concurrency coordinator (P1-17).
 *
 * Binds every frame request and state update to `(session, slot, surface, seq)`
 * with a strict per-target in-flight concurrency cap so:
 * - Switching session, slot, or surface immediately invalidates in-flight frames
 * - Out-of-order responses never overwrite newer frames
 * - Polling loops cannot pile up unbounded concurrent `/computer/frame` requests
 */

export type FrameSurfaceTarget = 'desktop_display' | 'browser_page' | 'auto';

export interface FrameTarget {
  session: string;
  slot: string;
  surface: FrameSurfaceTarget;
}

export interface FrameCaptureTicket extends FrameTarget {
  readonly seq: number;
  readonly key: string;
}

export interface FrameCaptureCoordinatorOptions {
  /** Maximum concurrent normal captures per `(session, slot, surface)` target (default 1). */
  maxInflightPerTarget?: number;
  /** Maximum concurrent forced captures per `(session, slot, surface)` target (default 2). */
  maxForceInflightPerTarget?: number;
}

export function makeFrameTargetKey(target: FrameTarget): string {
  return `${target.session}\u0000${target.slot}\u0000${target.surface}`;
}

export class FrameCaptureCoordinator {
  private readonly maxNormal: number;
  private readonly maxForce: number;
  private activeTarget: FrameTarget = { session: '', slot: '', surface: 'auto' };
  private seqCounter = 0;
  private minValidSeq = 0;
  private minHydrationSeq = 0;
  private lastCommittedSeq = 0;
  private readonly inflightByKey = new Map<string, number>();

  constructor(options?: FrameCaptureCoordinatorOptions) {
    this.maxNormal = Math.max(1, options?.maxInflightPerTarget ?? 1);
    this.maxForce = Math.max(this.maxNormal, options?.maxForceInflightPerTarget ?? 2);
  }

  setActiveTarget(next: FrameTarget, options?: { explicit?: boolean }): boolean {
    const sessionChanged = this.activeTarget.session !== next.session;
    const changed =
      sessionChanged ||
      this.activeTarget.slot !== next.slot ||
      this.activeTarget.surface !== next.surface;
    this.activeTarget = { ...next };
    if (changed) {
      this.seqCounter += 1;
      this.minValidSeq = this.seqCounter;
      if (sessionChanged || options?.explicit) {
        this.minHydrationSeq = this.seqCounter;
      }
    } else if (options?.explicit) {
      this.seqCounter += 1;
      this.minHydrationSeq = this.seqCounter;
    }
    return changed;
  }

  getActiveTarget(): FrameTarget {
    return { ...this.activeTarget };
  }

  /** Advance sequence floor so any currently in-flight capture or stale load cannot commit. */
  invalidateAll(): number {
    this.seqCounter += 1;
    this.minValidSeq = this.seqCounter;
    this.minHydrationSeq = this.seqCounter;
    return this.seqCounter;
  }

  currentSeq(): number {
    return this.seqCounter;
  }

  inflightCount(target: FrameTarget): number {
    return this.inflightByKey.get(makeFrameTargetKey(target)) ?? 0;
  }

  tryBegin(target: FrameTarget, options?: { force?: boolean }): FrameCaptureTicket | null {
    if (!target.session || !target.slot) return null;
    const key = makeFrameTargetKey(target);
    const currentInflight = this.inflightByKey.get(key) ?? 0;
    const cap = options?.force ? this.maxForce : this.maxNormal;
    if (currentInflight >= cap) {
      return null;
    }
    this.seqCounter += 1;
    this.inflightByKey.set(key, currentInflight + 1);
    return {
      session: target.session,
      slot: target.slot,
      surface: target.surface,
      seq: this.seqCounter,
      key,
    };
  }

  finish(ticket: FrameCaptureTicket): void {
    const cur = this.inflightByKey.get(ticket.key) ?? 0;
    if (cur <= 1) {
      this.inflightByKey.delete(ticket.key);
    } else {
      this.inflightByKey.set(ticket.key, cur - 1);
    }
  }

  /** Check whether a ticket still matches the active `(session, slot, surface)` and is not superseded. */
  isCurrent(ticket: FrameCaptureTicket): boolean {
    if (ticket.seq < this.minValidSeq) return false;
    if (ticket.seq <= this.lastCommittedSeq) return false;
    return (
      this.activeTarget.session === ticket.session &&
      this.activeTarget.slot === ticket.slot &&
      this.activeTarget.surface === ticket.surface
    );
  }

  /** Commit a frame capture result iff the ticket is still current for the active target. */
  commit(ticket: FrameCaptureTicket): boolean {
    if (!this.isCurrent(ticket)) return false;
    this.lastCommittedSeq = ticket.seq;
    return true;
  }

  /** Guard non-capture snapshot hydration (e.g. initial `/computer` load) against overwriting newer captures or explicit surface switches. */
  canApplyHydratedFrame(session: string, capturedSeqBeforeLoad: number): boolean {
    return (
      this.activeTarget.session === session &&
      this.lastCommittedSeq <= capturedSeqBeforeLoad &&
      this.minHydrationSeq <= capturedSeqBeforeLoad
    );
  }
}
