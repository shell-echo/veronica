/**
 * Browser-Side Scriptless Static SVG -> High-Resolution PNG Rasterizer (CAP-05).
 *
 * Intentionally separated from pure-TS SDK exports (`apps/web/sdk/index.ts`) because it
 * operates on browser `DOMParser`, `Image`, `HTMLCanvasElement`, `Blob`, and `URL`.
 *
 * Security & lifecycle invariants:
 * - Always runs `prepareSafeSvgForRasterization` first (non-relaxable static SVG contract).
 * - Re-verifies strict XML well-formedness and SVG namespace via `DOMParser('image/svg+xml')`
 *   before creating any object URL or decoding into `HTMLImageElement`.
 * - Enforces explicit timeout, `AbortSignal` cancellation, canvas taint/error catching,
 *   non-empty PNG blob validation, immediate canvas zeroing, and `URL.revokeObjectURL` cleanup.
 * - Batch rasterization runs strictly sequentially (one canvas at a time, atomic fail-closed).
 */

import {
  SVG_XML_NAMESPACE,
  prepareSafeSvgForRasterization,
  type StaticSvgRasterPrepareOptions,
} from './staticSvgPolicy.ts';
import type { CompilerOutputPolicy } from './compilerOutputGuard.ts';

export interface SvgRasterizeOptions extends StaticSvgRasterPrepareOptions {
  /** Abort signal for cancelling in-flight rasterization on scope/revision change or unmount. */
  signal?: AbortSignal;
  /** Maximum time in milliseconds to wait for SVG image decoding (default 10,000 ms). */
  timeoutMs?: number;
}

export interface SvgBatchRasterItem {
  filename: string;
  svg: string;
  width: number;
  height: number;
  backgroundColor?: string;
}

export interface RasterizedPngItem {
  filename: string;
  blob: Blob;
  bytes: Uint8Array;
  width: number;
  height: number;
}

function assertNotAborted(signal?: AbortSignal): void {
  if (signal?.aborted) {
    throw new Error('svg-rasterize-aborted');
  }
}

function verifyStaticSvgInBrowserXmlDom(
  svgMarkup: string,
  policy: CompilerOutputPolicy,
): { safe: boolean; reasons: string[] } {
  if (typeof DOMParser === 'undefined') {
    return { safe: false, reasons: ['svg-domparser-unavailable'] };
  }
  const reasons: string[] = [];
  const add = (r: string) => {
    if (!reasons.includes(r)) reasons.push(r);
  };

  const doc = new DOMParser().parseFromString(svgMarkup, 'image/svg+xml');
  if (doc.getElementsByTagName('parsererror').length > 0) {
    add('svg-xml-parse-error');
    return { safe: false, reasons };
  }

  const root = doc.documentElement;
  if (!root || root.localName.toLowerCase() !== 'svg' || root.namespaceURI !== SVG_XML_NAMESPACE) {
    add('svg-dom-invalid-root');
    return { safe: false, reasons };
  }

  const maxDepth = policy.maxDomDepth ?? 16;
  const walk = (el: Element, depth: number) => {
    if (depth > maxDepth) {
      add(`svg-dom-depth-exceeded:${depth}`);
      return;
    }
    if (el.namespaceURI !== SVG_XML_NAMESPACE) {
      add(`svg-dom-foreign-namespace:${el.namespaceURI ?? 'null'}`);
      return;
    }
    const tag = el.localName.toLowerCase();
    if (!policy.allowedTags.has(tag)) {
      add(`svg-dom-disallowed-tag:${tag}`);
      return;
    }
    const attrMap = new Map<string, string>();
    for (let i = 0; i < el.attributes.length; i += 1) {
      const attr = el.attributes[i];
      const name = attr.name.toLowerCase();
      if (name.startsWith('on') || name === 'href' || name === 'xlink:href' || name === 'style') {
        add(`svg-dom-forbidden-attr:${name}`);
        continue;
      }
      if (policy.allowedAttributes && !policy.allowedAttributes.has(name)) {
        add(`svg-dom-disallowed-attr:${name}`);
        continue;
      }
      attrMap.set(name, attr.value);
    }
    policy.validateElement?.({ tagName: tag, attrs: attrMap, addReason: add });

    for (let i = 0; i < el.children.length; i += 1) {
      walk(el.children[i], depth + 1);
    }
  };

  walk(root, 1);
  return { safe: reasons.length === 0, reasons };
}

/**
 * Rasterize a validated scriptless static SVG string to a crisp `image/png` Blob at exact
 * target dimensions (`options.width` x `options.height`).
 */
export async function rasterizeScriptlessSvgToPngBlob(
  svg: string,
  options: SvgRasterizeOptions,
): Promise<Blob> {
  assertNotAborted(options.signal);
  if (
    typeof document === 'undefined' ||
    typeof Image === 'undefined' ||
    typeof Blob === 'undefined' ||
    typeof URL === 'undefined' ||
    typeof URL.createObjectURL !== 'function'
  ) {
    throw new Error('svg-rasterize-browser-required');
  }

  const prepared = prepareSafeSvgForRasterization(svg, options);
  if (!prepared.safe || !prepared.svg) {
    throw new Error(`svg-rasterize-rejected:${prepared.reasons.join(',')}`);
  }

  const xmlCheck = verifyStaticSvgInBrowserXmlDom(prepared.svg, prepared.effectivePolicy);
  if (!xmlCheck.safe) {
    throw new Error(`svg-rasterize-xml-rejected:${xmlCheck.reasons.join(',')}`);
  }

  assertNotAborted(options.signal);

  const svgBlob = new Blob([prepared.svg], { type: 'image/svg+xml;charset=utf-8' });
  const objectUrl = URL.createObjectURL(svgBlob);
  const timeoutMs = Math.max(50, Math.min(30_000, Math.floor(options.timeoutMs ?? 10_000)));
  const deadline = Date.now() + timeoutMs;
  let canvas: HTMLCanvasElement | null = null;
  const img = new Image();

  try {
    await new Promise<void>((resolve, reject) => {
      let settled = false;
      let timer: ReturnType<typeof setTimeout> | null = null;
      const cleanup = () => {
        if (timer !== null) {
          clearTimeout(timer);
          timer = null;
        }
        img.onload = null;
        img.onerror = null;
        options.signal?.removeEventListener('abort', onAbort);
      };
      const finish = (err?: Error) => {
        if (settled) return;
        settled = true;
        cleanup();
        if (err) reject(err);
        else resolve();
      };
      const onAbort = () => finish(new Error('svg-rasterize-aborted'));
      const remainingMs = Math.max(10, deadline - Date.now());
      timer = setTimeout(() => finish(new Error('svg-rasterize-decode-timeout')), remainingMs);

      if (options.signal) {
        if (options.signal.aborted) {
          finish(new Error('svg-rasterize-aborted'));
          return;
        }
        options.signal.addEventListener('abort', onAbort, { once: true });
      }

      img.decoding = 'async';
      img.crossOrigin = 'anonymous';
      img.onload = () => finish();
      img.onerror = () => finish(new Error('svg-rasterize-image-decode-failed'));
      img.src = objectUrl;
    });

    assertNotAborted(options.signal);

    canvas = document.createElement('canvas');
    canvas.width = prepared.width;
    canvas.height = prepared.height;
    const ctx = canvas.getContext('2d');
    if (!ctx) {
      throw new Error('svg-rasterize-canvas-context-unavailable');
    }

    if (prepared.backgroundColor) {
      ctx.fillStyle = prepared.backgroundColor;
      ctx.fillRect(0, 0, prepared.width, prepared.height);
    }
    ctx.drawImage(img, 0, 0, prepared.width, prepared.height);

    const pngBlob = await new Promise<Blob>((resolve, reject) => {
      let done = false;
      let encodeTimer: ReturnType<typeof setTimeout> | null = null;
      const cleanup = () => {
        if (encodeTimer !== null) {
          clearTimeout(encodeTimer);
          encodeTimer = null;
        }
        options.signal?.removeEventListener('abort', onAbort);
      };
      const finish = (err?: Error, blob?: Blob) => {
        if (done) return;
        done = true;
        cleanup();
        if (err) reject(err);
        else resolve(blob!);
      };
      const onAbort = () => finish(new Error('svg-rasterize-aborted'));

      const encodeRemainingMs = deadline - Date.now();
      if (encodeRemainingMs <= 0) {
        finish(new Error('svg-rasterize-encode-timeout'));
        return;
      }
      encodeTimer = setTimeout(
        () => finish(new Error('svg-rasterize-encode-timeout')),
        encodeRemainingMs,
      );

      if (options.signal) {
        if (options.signal.aborted) {
          onAbort();
          return;
        }
        options.signal.addEventListener('abort', onAbort, { once: true });
      }
      try {
        canvas!.toBlob((blob) => {
          if (!blob || blob.size === 0) {
            finish(new Error('svg-rasterize-empty-png-blob'));
            return;
          }
          finish(undefined, blob);
        }, 'image/png');
      } catch (err) {
        finish(err instanceof Error ? err : new Error('svg-rasterize-canvas-tainted'));
      }
    });

    assertNotAborted(options.signal);
    return pngBlob;
  } finally {
    img.src = '';
    if (canvas) {
      canvas.width = 0;
      canvas.height = 0;
    }
    URL.revokeObjectURL(objectUrl);
  }
}

/**
 * Rasterize a batch of scriptless SVGs strictly sequentially (one canvas at a time),
 * returning all PNG bytes atomically or failing closed on error/abort.
 */
export async function rasterizeScriptlessSvgBatchToPngs(
  items: readonly SvgBatchRasterItem[],
  options: {
    signal?: AbortSignal;
    timeoutMs?: number;
    narrowPolicy?: StaticSvgRasterPrepareOptions['narrowPolicy'];
    onProgress?: (completed: number, total: number) => void;
  } = {},
): Promise<RasterizedPngItem[]> {
  assertNotAborted(options.signal);
  const results: RasterizedPngItem[] = [];
  for (let i = 0; i < items.length; i += 1) {
    assertNotAborted(options.signal);
    const item = items[i];
    const blob = await rasterizeScriptlessSvgToPngBlob(item.svg, {
      width: item.width,
      height: item.height,
      backgroundColor: item.backgroundColor,
      narrowPolicy: options.narrowPolicy,
      signal: options.signal,
      timeoutMs: options.timeoutMs,
    });
    assertNotAborted(options.signal);
    const buf = await blob.arrayBuffer();
    assertNotAborted(options.signal);
    results.push({
      filename: item.filename,
      blob,
      bytes: new Uint8Array(buf),
      width: item.width,
      height: item.height,
    });
    options.onProgress?.(i + 1, items.length);
  }
  return results;
}
