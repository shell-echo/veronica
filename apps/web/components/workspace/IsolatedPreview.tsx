'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import { buildSandboxedPreviewDoc } from '@/lib/workspace/filePreview';
import { resolveWatermarkMediaContainment } from '@/lib/preview/watermarkContainment';
import { areCrossSiteHosts } from '@/scripts/siteNormalization';

const HANDSHAKE_TIMEOUT_MS = 3000;

let runtimePreviewOriginCache: string | null = null;
let runtimePreviewOriginPromise: Promise<string> | null = null;

function contentFingerprint(text: string): string {
  // Deterministic 64-bit split FNV-1a fingerprint so equal-length edits ALWAYS produce a fresh mount key
  let h1 = 0x811c9dc5;
  let h2 = 0x811c9dc5;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 0x01000193);
    h2 = Math.imul(h2 ^ ((ch + i) & 0xffff), 0x01000193);
  }
  return `${(h1 >>> 0).toString(16)}_${(h2 >>> 0).toString(16)}_${text.length}`;
}

/**
 * Validate a candidate Boundary-2 isolated preview origin against the current host.
 * Enforces HTTPS, exact origin (no path/query/hash/userinfo), and strict cross-site PSL separation.
 */
export function validateDedicatedPreviewOrigin(rawOrigin: string | undefined | null, currentHostname?: string): string {
  if (typeof rawOrigin !== 'string' || !rawOrigin.trim()) return '';
  const host = currentHostname ?? (typeof window !== 'undefined' ? window.location.hostname : '');
  if (!host) return '';
  try {
    const site = new URL(rawOrigin.trim());
    if (
      site.protocol !== 'https:' ||
      site.username ||
      site.password ||
      !areCrossSiteHosts(site.hostname, host) ||
      site.search ||
      site.hash ||
      site.pathname !== '/'
    ) {
      return '';
    }
    return site.origin;
  } catch {
    return '';
  }
}

/**
 * Set or reset the cached runtime isolated preview origin obtained from `GET /api/config`.
 */
export function setRuntimeIsolatedPreviewOrigin(origin: string | null): void {
  runtimePreviewOriginCache = origin === null ? null : origin.trim();
  runtimePreviewOriginPromise = null;
}

/**
 * Resolve the dedicated cross-site HTTPS preview origin.
 *
 * Precedence:
 * 1. Explicit `overrideOrigin` argument
 * 2. Runtime `GET /api/config` `isolatedPreviewOrigin` cache (when non-empty)
 * 3. Build-time `NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN` (with backward-compatible fallback to `NEXT_PUBLIC_PREVIEW_ORIGIN`)
 */
export function getDedicatedPreviewOrigin(overrideOrigin?: string): string {
  if (typeof window === 'undefined') return '';
  const metaEnv =
    typeof import.meta !== 'undefined'
      ? (import.meta as { env?: Record<string, string | undefined> }).env
      : undefined;
  const procEnv = typeof process !== 'undefined' && process.env ? process.env : undefined;
  const candidates = [
    overrideOrigin,
    runtimePreviewOriginCache ?? '',
    metaEnv?.VITE_ISOLATED_PREVIEW_ORIGIN || '',
    procEnv?.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN || '',
    procEnv?.NEXT_PUBLIC_PREVIEW_ORIGIN || '',
  ];
  for (const candidate of candidates) {
    const validated = validateDedicatedPreviewOrigin(candidate, window.location.hostname);
    if (validated) return validated;
  }
  return '';
}

/**
 * Load runtime `isolatedPreviewOrigin` from `GET /api/config` (single-flight cached) so
 * container images do not require build-time origin baking.
 */
export async function loadRuntimeIsolatedPreviewOrigin(options?: {
  force?: boolean;
  fetchImpl?: typeof fetch;
  signal?: AbortSignal;
}): Promise<string> {
  if (typeof window === 'undefined') return '';
  if (!options?.force && runtimePreviewOriginCache !== null) {
    return getDedicatedPreviewOrigin();
  }
  if (!options?.force && runtimePreviewOriginPromise) {
    return runtimePreviewOriginPromise;
  }
  const fetchFn = options?.fetchImpl ?? globalThis.fetch;
  if (typeof fetchFn !== 'function') {
    return getDedicatedPreviewOrigin();
  }

  const pending = (async () => {
    try {
      const res = await fetchFn('/api/config', {
        method: 'GET',
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
        signal: options?.signal,
      });
      if (res.ok) {
        const data = (await res.json()) as { isolatedPreviewOrigin?: unknown } | null;
        if (data && typeof data.isolatedPreviewOrigin === 'string') {
          runtimePreviewOriginCache = data.isolatedPreviewOrigin.trim();
        } else {
          runtimePreviewOriginCache = '';
        }
      }
    } catch {
      // Keep build-time fallback when runtime /api/config is unreachable
    }
    return getDedicatedPreviewOrigin();
  })();

  if (!options?.force) {
    runtimePreviewOriginPromise = pending;
    void pending.finally(() => {
      if (runtimePreviewOriginPromise === pending) {
        runtimePreviewOriginPromise = null;
      }
    });
  }
  return pending;
}

export function supportsCredentiallessIframe(): boolean {
  return typeof HTMLIFrameElement !== 'undefined' && 'credentialless' in HTMLIFrameElement.prototype;
}

export interface IsolatedPreviewProps {
  html: string;
  title: string;
  permitted: boolean;
  /**
   * Scope identity key (source + version + policy + principal + session).
   * Any change destroys the old iframe, MessageChannel port, and timers cleanly.
   */
  scopeKey?: string;
  /** Render transparent canvas + centered responsive SVG styling. */
  transparentCanvas?: boolean;
  /** Render image-style transparency checkerboard inside the sandboxed SVG canvas. */
  checkerboard?: boolean;
  /** When true, explicitly deny fullscreen inside embedded HTML/SVG iframes (P1-11). */
  enforcedWatermark?: boolean;
}

/**
 * Renders untrusted HTML/SVG safely:
 * - Default & fallback: static `sandbox=""` iframe (`srcDoc`) with zero scripts and zero network.
 * - Interactive mode (ONLY when explicitly permitted by server policy + dedicated cross-site
 *   HTTPS origin + browser `credentialless` support): single-use MessageChannel handshake
 *   verifying `event.source`, opaque origin `'null'`, protocol v2, and one-time challenge.
 * - Never falls back to Shadow DOM or `allow-scripts allow-forms` on `srcDoc`.
 */
export function IsolatedPreview({
  html,
  title,
  permitted,
  scopeKey = '',
  transparentCanvas = false,
  checkerboard = false,
  enforcedWatermark = false,
}: IsolatedPreviewProps) {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [frameSrc, setFrameSrc] = useState('');
  const [ready, setReady] = useState(false);
  const [timedOut, setTimedOut] = useState(false);
  const [dedicatedOrigin, setDedicatedOrigin] = useState<string>(() =>
    permitted ? getDedicatedPreviewOrigin() : '',
  );

  useEffect(() => {
    if (!permitted) {
      setDedicatedOrigin('');
      return undefined;
    }
    let cancelled = false;
    setDedicatedOrigin(getDedicatedPreviewOrigin());
    void loadRuntimeIsolatedPreviewOrigin().then((resolved) => {
      if (!cancelled) {
        setDedicatedOrigin(resolved);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [permitted]);

  const safe = useMemo(() => {
    if (!transparentCanvas) return buildSandboxedPreviewDoc(html);
    const isDark =
      typeof document !== 'undefined' && document.documentElement.classList.contains('dark');
    const baseBg = isDark ? '#09090b' : '#ffffff';
    const scheme = isDark ? 'dark' : 'light';
    const checkerCss = checkerboard
      ? 'background-image:linear-gradient(45deg,rgba(128,128,128,0.14) 25%,transparent 25%),linear-gradient(-45deg,rgba(128,128,128,0.14) 25%,transparent 25%),linear-gradient(45deg,transparent 75%,rgba(128,128,128,0.14) 75%),linear-gradient(-45deg,transparent 75%,rgba(128,128,128,0.14) 75%);background-size:16px 16px;background-position:0 0,0 8px,8px -8px,-8px 0;'
      : '';
    const doc = `<!doctype html><html><head><meta charset="utf-8"><meta name="color-scheme" content="${scheme}"><style>:root{color-scheme:${scheme}}html,body{margin:0;padding:16px;min-height:100%;width:100%;box-sizing:border-box;display:flex;align-items:center;justify-content:center;background-color:${baseBg};${checkerCss}}svg{max-width:100%;max-height:100%;height:auto;display:block}</style></head><body>${html}</body></html>`;
    return buildSandboxedPreviewDoc(doc);
  }, [html, transparentCanvas, checkerboard]);
  const mountKey = useMemo(
    () => `${scopeKey}:${permitted ? 'int' : 'static'}:${dedicatedOrigin}:${contentFingerprint(safe)}`,
    [scopeKey, permitted, dedicatedOrigin, safe],
  );

  useEffect(() => {
    setReady(false);
    setTimedOut(false);
    setFrameSrc('');

    const site = permitted ? dedicatedOrigin || getDedicatedPreviewOrigin() : '';
    if (!site || !supportsCredentiallessIframe()) {
      return undefined;
    }

    let disposed = false;
    let handshakeConsumed = false;
    let mountConfirmed = false;
    let activePort: MessagePort | null = null;

    const cleanupPort = () => {
      if (activePort) {
        try {
          activePort.onmessage = null;
          activePort.close();
        } catch {
          // ignore
        }
        activePort = null;
      }
    };

    // Timeout covers the ENTIRE handshake until `veronica-preview-mounted` is confirmed (P1-05)
    const timer = window.setTimeout(() => {
      if (!disposed && !mountConfirmed) {
        setTimedOut(true);
        setFrameSrc('');
        cleanupPort();
      }
    }, HANDSHAKE_TIMEOUT_MS);

    function onMessage(event: MessageEvent) {
      if (disposed || handshakeConsumed) return;
      const expectedWin = iframeRef.current?.contentWindow;
      if (!expectedWin || event.source !== expectedWin) return;
      // Sandboxed iframe without allow-same-origin MUST present opaque origin 'null'
      if (event.origin !== 'null') return;
      if (!event.ports || event.ports.length !== 1) return;

      const port = event.ports[0];
      const msg = event.data;

      // Support Protocol v2 (challenge-bound) and strict single-use verification
      const isV2Ready =
        msg &&
        typeof msg === 'object' &&
        (msg as { type?: unknown }).type === 'veronica-preview-ready' &&
        (msg as { protocol?: unknown }).protocol === 2 &&
        typeof (msg as { challenge?: unknown }).challenge === 'string' &&
        ((msg as { challenge: string }).challenge.length >= 16);

      if (!isV2Ready) {
        try {
          port.close();
        } catch {
          // ignore
        }
        return;
      }

      handshakeConsumed = true;
      window.removeEventListener('message', onMessage);
      activePort = port;
      const challenge = (msg as { challenge: string }).challenge;

      port.onmessage = (ackEvent: MessageEvent) => {
        if (disposed) return;
        const ack = ackEvent.data as { type?: unknown; protocol?: unknown; challenge?: unknown } | null;
        if (ack && ack.type === 'veronica-preview-mounted' && ack.protocol === 2 && ack.challenge === challenge) {
          mountConfirmed = true;
          window.clearTimeout(timer);
          setReady(true);
        }
        cleanupPort();
      };

      try {
        port.postMessage({
          type: 'veronica-preview-payload',
          protocol: 2,
          challenge,
          html: safe,
        });
      } catch {
        cleanupPort();
      }
    }

    window.addEventListener('message', onMessage);
    setFrameSrc(`${site}/frame`);

    return () => {
      disposed = true;
      window.clearTimeout(timer);
      window.removeEventListener('message', onMessage);
      cleanupPort();
      setReady(false);
      setFrameSrc('');
    };
  }, [mountKey, permitted, safe, dedicatedOrigin]);

  return (
    <>
      {(!ready || !permitted || timedOut) && (
        <iframe
          key={`static-${mountKey}`}
          title={title}
          sandbox=""
          referrerPolicy="no-referrer"
          allow={resolveWatermarkMediaContainment(enforcedWatermark).isolatedIframeAllow}
          srcDoc={safe}
          className={
            transparentCanvas
              ? 'h-full min-h-[240px] min-w-0 w-full flex-1 border-0 bg-transparent'
              : 'h-full min-h-[240px] min-w-0 w-full flex-1 border-0 bg-white'
          }
        />
      )}
      {frameSrc && permitted && !timedOut && (
        <iframe
          key={`isolated-${mountKey}`}
          ref={iframeRef}
          title={title}
          sandbox="allow-scripts"
          referrerPolicy="no-referrer"
          allow={resolveWatermarkMediaContainment(enforcedWatermark).isolatedIframeAllow}
          {...({ credentialless: true } as Record<string, unknown>)}
          src={frameSrc}
          className={
            ready
              ? transparentCanvas
                ? 'h-full min-h-[240px] min-w-0 w-full flex-1 border-0 bg-transparent'
                : 'h-full min-h-[240px] min-w-0 w-full flex-1 border-0 bg-white'
              : 'hidden'
          }
        />
      )}
    </>
  );
}
