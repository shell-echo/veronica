/**
 * Single-flight, generation-guarded page resource & ObjectURL cache (P1-17).
 *
 * Prevents both concurrent duplicate ObjectURL leaks and post-unmount/post-reset
 * ObjectURL leaks by deduplicating in-flight loads per page and immediately
 * revoking any ObjectURL whose load completes after a reset or dispose.
 */

export interface PageTextLayer {
  title?: string;
  text?: string;
  notes?: string;
}

export type PageContent =
  | {
      kind: 'image';
      url: string;
      naturalWidth?: number;
      naturalHeight?: number;
    }
  | {
      kind: 'text';
      title?: string;
      text: string;
      notes?: string;
    };

export interface PageCacheEntry {
  content: PageContent;
  textLayer: PageTextLayer | null;
  compressedBytes: number;
  decodedPixels: number;
}

export interface PageResourceCacheOptions {
  maxFullPages: number;
  maxCompressedBytes: number;
  maxDecodedPixels: number;
  revokeUrl?: (url: string) => void;
}

export class PageResourceCache {
  private readonly maxFullPages: number;
  private readonly maxCompressedBytes: number;
  private readonly maxDecodedPixels: number;
  private readonly revokeUrl: (url: string) => void;
  private readonly entries = new Map<number, PageCacheEntry>();
  private readonly inflight = new Map<number, Promise<PageCacheEntry | null>>();
  private generation = 0;
  private disposed = false;

  constructor(options: PageResourceCacheOptions) {
    this.maxFullPages = Math.max(1, options.maxFullPages);
    this.maxCompressedBytes = Math.max(1, options.maxCompressedBytes);
    this.maxDecodedPixels = Math.max(1, options.maxDecodedPixels);
    this.revokeUrl = options.revokeUrl ?? ((url: string) => URL.revokeObjectURL(url));
  }

  private safeRevoke(entry: PageCacheEntry | null | undefined): void {
    if (entry && entry.content.kind === 'image' && entry.content.url) {
      try {
        this.revokeUrl(entry.content.url);
      } catch {
        // ignore revoke errors
      }
    }
  }

  currentGeneration(): number {
    return this.generation;
  }

  isDisposed(): boolean {
    return this.disposed;
  }

  get(pageNum: number): PageCacheEntry | undefined {
    return this.entries.get(pageNum);
  }

  has(pageNum: number): boolean {
    return this.entries.has(pageNum);
  }

  size(): number {
    return this.entries.size;
  }

  inflightCount(): number {
    return this.inflight.size;
  }

  touch(pageNum: number): PageCacheEntry | undefined {
    const existing = this.entries.get(pageNum);
    if (!existing) return undefined;
    this.entries.delete(pageNum);
    this.entries.set(pageNum, existing);
    return existing;
  }

  attachTextLayer(pageNum: number, expectedGeneration: number, textLayer: PageTextLayer): boolean {
    if (this.disposed || this.generation !== expectedGeneration) return false;
    const entry = this.entries.get(pageNum);
    if (!entry) return false;
    entry.textLayer = textLayer;
    return true;
  }

  /**
   * Single-flight loader: concurrent requests for the same `pageNum` share one promise.
   * If `reset()` or `dispose()` runs while the loader is in flight, any image ObjectURL
   * returned by `loader` is immediately revoked and `null` is returned.
   */
  loadSingleFlight(
    pageNum: number,
    centerPage: number,
    loader: (ctx: { generation: number; isStale: () => boolean }) => Promise<PageCacheEntry | null>,
  ): Promise<PageCacheEntry | null> {
    if (this.disposed) {
      return Promise.resolve(null);
    }
    const existing = this.touch(pageNum);
    if (existing) {
      return Promise.resolve(existing);
    }
    const pending = this.inflight.get(pageNum);
    if (pending) {
      return pending;
    }

    const myGen = this.generation;
    const isStale = () => this.disposed || this.generation !== myGen;

    const task = (async (): Promise<PageCacheEntry | null> => {
      const entry = await loader({ generation: myGen, isStale });
      if (!entry) return null;

      if (isStale()) {
        this.safeRevoke(entry);
        return null;
      }

      const raced = this.entries.get(pageNum);
      if (raced) {
        if (
          entry.content.kind === 'image' &&
          (raced.content.kind !== 'image' || raced.content.url !== entry.content.url)
        ) {
          this.safeRevoke(entry);
        }
        return this.touch(pageNum) ?? raced;
      }

      this.entries.set(pageNum, entry);
      this.evictIfNeeded(pageNum, centerPage);
      return entry;
    })().finally(() => {
      if (this.inflight.get(pageNum) === task) {
        this.inflight.delete(pageNum);
      }
    });

    this.inflight.set(pageNum, task);
    return task;
  }

  evictIfNeeded(protectPage: number, visibleCenter: number): void {
    let totalBytes = 0;
    let totalPixels = 0;
    for (const e of this.entries.values()) {
      totalBytes += e.compressedBytes;
      totalPixels += e.decodedPixels;
    }

    // Pass 1: Evict oldest non-protected pages (preserve protectPage and visible viewport ±2)
    for (const key of Array.from(this.entries.keys())) {
      if (
        this.entries.size <= this.maxFullPages &&
        totalBytes <= this.maxCompressedBytes &&
        totalPixels <= this.maxDecodedPixels
      ) {
        return;
      }
      if (key === protectPage || Math.abs(key - visibleCenter) <= 2) continue;
      const entry = this.entries.get(key);
      if (!entry) continue;
      this.entries.delete(key);
      totalBytes -= entry.compressedBytes;
      totalPixels -= entry.decodedPixels;
      this.safeRevoke(entry);
    }

    // Pass 2: If byte/pixel budget is STILL exceeded, evict furthest non-active pages
    if (totalBytes > this.maxCompressedBytes || totalPixels > this.maxDecodedPixels) {
      const candidates = Array.from(this.entries.keys())
        .filter((k) => k !== protectPage && k !== visibleCenter)
        .sort((a, b) => Math.abs(b - visibleCenter) - Math.abs(a - visibleCenter));
      for (const key of candidates) {
        if (totalBytes <= this.maxCompressedBytes && totalPixels <= this.maxDecodedPixels) {
          break;
        }
        const entry = this.entries.get(key);
        if (!entry) continue;
        this.entries.delete(key);
        totalBytes -= entry.compressedBytes;
        totalPixels -= entry.decodedPixels;
        this.safeRevoke(entry);
      }
    }
  }

  reset(): void {
    this.generation += 1;
    for (const entry of this.entries.values()) {
      this.safeRevoke(entry);
    }
    this.entries.clear();
    this.inflight.clear();
  }

  dispose(): void {
    this.disposed = true;
    this.reset();
  }
}
