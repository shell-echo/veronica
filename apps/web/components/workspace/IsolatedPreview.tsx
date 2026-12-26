'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';
import { buildSandboxedPreviewDoc } from '@/lib/workspace/filePreview';

const HANDSHAKE_TIMEOUT_MS = 3000;

function registrableSiteKey(hostname: string): string {
  const parts = hostname.toLowerCase().replace(/\.$/, '').split('.').filter(Boolean);
  if (parts.length <= 2) return parts.join('.');
  return parts.slice(-2).join('.');
}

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

export function getDedicatedPreviewOrigin(): string {
  if (typeof window === 'undefined') return '';
  try {
    const site = new URL(process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN || '');
    if (
      site.protocol !== 'https:' ||
      site.username ||
      site.password ||
      site.hostname.toLowerCase() === window.location.hostname.toLowerCase() ||
      registrableSiteKey(site.hostname) === registrableSiteKey(window.location.hostname) ||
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
    () => `${scopeKey}:${permitted ? 'int' : 'static'}:${contentFingerprint(safe)}`,
    [scopeKey, permitted, safe],
  );

  useEffect(() => {
    setReady(false);
    setTimedOut(false);
    setFrameSrc('');

    const site = permitted ? getDedicatedPreviewOrigin() : '';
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
  }, [mountKey, permitted, safe]);

  return (
    <>
      {(!ready || !permitted || timedOut) && (
        <iframe
          key={`static-${mountKey}`}
          title={title}
          sandbox=""
          referrerPolicy="no-referrer"
          allow={enforcedWatermark ? "fullscreen 'none'" : undefined}
          srcDoc={safe}
          className={transparentCanvas ? 'min-h-0 w-full flex-1 border-0 bg-transparent' : 'min-h-0 w-full flex-1 border-0 bg-white'}
        />
      )}
      {frameSrc && permitted && !timedOut && (
        <iframe
          key={`isolated-${mountKey}`}
          ref={iframeRef}
          title={title}
          sandbox="allow-scripts"
          referrerPolicy="no-referrer"
          allow={enforcedWatermark ? "fullscreen 'none'" : undefined}
          {...({ credentialless: true } as Record<string, unknown>)}
          src={frameSrc}
          className={
            ready
              ? transparentCanvas
                ? 'min-h-0 w-full flex-1 border-0 bg-transparent'
                : 'min-h-0 w-full flex-1 border-0 bg-white'
              : 'hidden'
          }
        />
      )}
    </>
  );
}
