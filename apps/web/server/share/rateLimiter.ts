/**
 * Bounded O(1)-eviction LRU sliding-window rate limiter for public share routes (P1-08).
 *
 * Splits quotas across four independent layers so cookie-less random-SID floods or
 * multi-token sprays cannot bypass limits or exhaust process memory:
 *   1. Per-visitor general / unlock quota
 *   2. Per-share-token aggregate general / unlock quota
 *   3. Process-wide hard cap (general & unlock)
 *   4. Hard map-size cap per table with explicit LRU refresh on every hit
 */

export interface ShareRateLimiterConfig {
  windowMs?: number;
  visitorMaxRequests?: number;
  tokenMaxRequests?: number;
  visitorMaxUnlocks?: number;
  tokenMaxUnlocks?: number;
  processMaxRequests?: number;
  processMaxUnlocks?: number;
  maxVisitorBuckets?: number;
  maxTokenBuckets?: number;
  nowFn?: () => number;
}

class BoundedLruWindowStore {
  private readonly buckets = new Map<string, number[]>();
  private readonly maxBuckets: number;
  private readonly windowMs: number;

  constructor(maxBuckets: number, windowMs: number) {
    this.maxBuckets = maxBuckets;
    this.windowMs = windowMs;
  }

  get size(): number {
    return this.buckets.size;
  }

  /**
   * Check whether adding 1 event at `now` stays within `limit` without mutating.
   * Refreshes LRU recency for existing keys.
   */
  canConsume(key: string, limit: number, now: number): boolean {
    const cutoff = now - this.windowMs;
    const prev = this.buckets.get(key);
    if (!prev) return limit > 0;
    const active = prev.filter((ts) => ts > cutoff);
    // Explicit LRU refresh (delete + re-insert moves key to most-recently-used tail)
    this.buckets.delete(key);
    if (active.length > 0) {
      this.buckets.set(key, active);
    }
    return active.length < limit;
  }

  /** Record 1 event at `now` with explicit LRU refresh and O(1) hard-cap eviction. */
  record(key: string, now: number): void {
    const cutoff = now - this.windowMs;
    const prev = this.buckets.get(key);
    const active = prev ? prev.filter((ts) => ts > cutoff) : [];
    active.push(now);
    this.buckets.delete(key);
    while (this.buckets.size >= this.maxBuckets) {
      const oldestKey = this.buckets.keys().next().value;
      if (oldestKey === undefined) break;
      this.buckets.delete(oldestKey);
    }
    this.buckets.set(key, active);
  }

  hasKey(key: string): boolean {
    return this.buckets.has(key);
  }

  clear(): void {
    this.buckets.clear();
  }
}

export class ShareRateLimiter {
  private readonly windowMs: number;
  private readonly visitorMaxRequests: number;
  private readonly tokenMaxRequests: number;
  private readonly visitorMaxUnlocks: number;
  private readonly tokenMaxUnlocks: number;
  private readonly processMaxRequests: number;
  private readonly processMaxUnlocks: number;
  private readonly nowFn: () => number;

  private readonly visitorGeneral: BoundedLruWindowStore;
  private readonly tokenGeneral: BoundedLruWindowStore;
  private readonly visitorUnlock: BoundedLruWindowStore;
  private readonly tokenUnlock: BoundedLruWindowStore;
  private processGeneralTs: number[] = [];
  private processUnlockTs: number[] = [];

  constructor(config: ShareRateLimiterConfig = {}) {
    this.windowMs = Math.max(1000, config.windowMs ?? 60_000);
    this.visitorMaxRequests = Math.max(1, config.visitorMaxRequests ?? 180);
    this.tokenMaxRequests = Math.max(1, config.tokenMaxRequests ?? 600);
    this.visitorMaxUnlocks = Math.max(1, config.visitorMaxUnlocks ?? 15);
    this.tokenMaxUnlocks = Math.max(1, config.tokenMaxUnlocks ?? 60);
    this.processMaxRequests = Math.max(1, config.processMaxRequests ?? 4000);
    this.processMaxUnlocks = Math.max(1, config.processMaxUnlocks ?? 300);
    const maxVisitor = Math.max(8, config.maxVisitorBuckets ?? 4000);
    const maxToken = Math.max(8, config.maxTokenBuckets ?? 2000);
    this.nowFn = config.nowFn ?? (() => Date.now());

    this.visitorGeneral = new BoundedLruWindowStore(maxVisitor, this.windowMs);
    this.tokenGeneral = new BoundedLruWindowStore(maxToken, this.windowMs);
    this.visitorUnlock = new BoundedLruWindowStore(maxVisitor, this.windowMs);
    this.tokenUnlock = new BoundedLruWindowStore(maxToken, this.windowMs);
  }

  checkAndConsume(params: {
    actorKey: string;
    tokenKey: string;
    isUnlock: boolean;
  }): { ok: true } | { ok: false; scope: 'process' | 'token' | 'visitor' } {
    const now = this.nowFn();
    const cutoff = now - this.windowMs;
    const { actorKey, tokenKey, isUnlock } = params;
    const visitorBucketKey = `${actorKey}:tok:${tokenKey}`;

    // 1. Process-wide hard cap
    if (isUnlock) {
      this.processUnlockTs = this.processUnlockTs.filter((ts) => ts > cutoff);
      if (this.processUnlockTs.length >= this.processMaxUnlocks) {
        return { ok: false, scope: 'process' };
      }
    } else {
      this.processGeneralTs = this.processGeneralTs.filter((ts) => ts > cutoff);
      if (this.processGeneralTs.length >= this.processMaxRequests) {
        return { ok: false, scope: 'process' };
      }
    }

    // 2. Per-token aggregate cap (blocks cookie-less random-SID floods targeting one share)
    const tokenStore = isUnlock ? this.tokenUnlock : this.tokenGeneral;
    const tokenLimit = isUnlock ? this.tokenMaxUnlocks : this.tokenMaxRequests;
    if (!tokenStore.canConsume(tokenKey, tokenLimit, now)) {
      return { ok: false, scope: 'token' };
    }

    // 3. Per-visitor cap
    const visitorStore = isUnlock ? this.visitorUnlock : this.visitorGeneral;
    const visitorLimit = isUnlock ? this.visitorMaxUnlocks : this.visitorMaxRequests;
    if (!visitorStore.canConsume(visitorBucketKey, visitorLimit, now)) {
      return { ok: false, scope: 'visitor' };
    }

    // All layers passed -> consume atomically across all 3 layers
    if (isUnlock) {
      this.processUnlockTs.push(now);
    } else {
      this.processGeneralTs.push(now);
    }
    tokenStore.record(tokenKey, now);
    visitorStore.record(visitorBucketKey, now);
    return { ok: true };
  }

  stats(): {
    visitorGeneralBuckets: number;
    tokenGeneralBuckets: number;
    visitorUnlockBuckets: number;
    tokenUnlockBuckets: number;
  } {
    return {
      visitorGeneralBuckets: this.visitorGeneral.size,
      tokenGeneralBuckets: this.tokenGeneral.size,
      visitorUnlockBuckets: this.visitorUnlock.size,
      tokenUnlockBuckets: this.tokenUnlock.size,
    };
  }

  hasVisitorKey(actorKey: string, tokenKey: string, isUnlock = false): boolean {
    const store = isUnlock ? this.visitorUnlock : this.visitorGeneral;
    return store.hasKey(`${actorKey}:tok:${tokenKey}`);
  }

  reset(): void {
    this.visitorGeneral.clear();
    this.tokenGeneral.clear();
    this.visitorUnlock.clear();
    this.tokenUnlock.clear();
    this.processGeneralTs = [];
    this.processUnlockTs = [];
  }
}

export const defaultShareRateLimiter = new ShareRateLimiter();
