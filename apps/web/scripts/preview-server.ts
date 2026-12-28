/**
 * Boundary 2: Stateless Dedicated Cookieless Frame Site.
 *
 * Serve ONLY on a dedicated, cross-site, cookieless HTTPS origin.
 * Never proxies arbitrary URLs, never reads storage, never accepts uploads,
 * and never accesses Veronica Control Plane.
 */
import { createServer as createHttpServer, type IncomingMessage, type ServerResponse } from 'node:http';
import { createServer as createHttpsServer } from 'node:https';
import { readFileSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import {
  areCrossSiteHosts,
  matchesAllowedParentSite,
  parseHostAndPort,
} from './siteNormalization.ts';

export interface PreviewServerOptions {
  /** Expected Host header (hostname or hostname:port). Required in production; mismatched Host returns 421. */
  expectedHost?: string;
  /** Optional narrow-only parent site allowlist (overrides env `PREVIEW_ALLOWED_PARENT_SITE`). */
  allowedParentSite?: string;
  /** Explicitly require `expectedHost` (defaults to true when `NODE_ENV === 'production'`). */
  requireExpectedHost?: boolean;
  /** Optional TLS cert & key PEM buffers/strings for native local full-isolation HTTPS mode. */
  tls?: {
    cert: string | Buffer;
    key: string | Buffer;
  };
  /** Maximum accepted HTML payload length (default 48 MiB). */
  maxPayloadChars?: number;
}

const DEFAULT_MAX_PAYLOAD_CHARS = 48 * 1024 * 1024;

function validateStudioOrigin(studio: string, requireHttps: boolean): URL {
  let parent: URL;
  try {
    parent = new URL(studio);
  } catch {
    throw new Error('invalid-studio-origin');
  }
  const allowedProtocols = requireHttps ? ['https:'] : ['https:', 'http:'];
  if (
    parent.origin !== studio ||
    !allowedProtocols.includes(parent.protocol) ||
    parent.username ||
    parent.password
  ) {
    throw new Error('invalid-studio-origin');
  }
  return parent;
}

function normalizeHostHeader(hostHeader: string | undefined): string {
  const parsed = parseHostAndPort(hostHeader);
  return parsed ? parsed.host : '';
}

export function previewServer(studio: string, options: PreviewServerOptions = {}) {
  const requireHttps = process.env.PREVIEW_REQUIRE_HTTPS_STUDIO === '1';
  const parent = validateStudioOrigin(studio, requireHttps);
  const rawExpectedHost = options.expectedHost?.trim() || '';
  const requireExpectedHost =
    options.requireExpectedHost ?? process.env.NODE_ENV === 'production';
  const maxChars = options.maxPayloadChars ?? DEFAULT_MAX_PAYLOAD_CHARS;

  if (requireExpectedHost && !rawExpectedHost) {
    throw new Error('preview-expected-host-required-in-production');
  }

  let expectedHost = '';
  if (rawExpectedHost) {
    const parsedExpected = parseHostAndPort(rawExpectedHost);
    if (!parsedExpected) {
      throw new Error('invalid-preview-expected-host');
    }
    expectedHost = parsedExpected.host;
    if (!areCrossSiteHosts(parsedExpected.hostname, parent.hostname)) {
      throw new Error('preview-host-must-be-cross-site-from-studio');
    }
  }

  // Narrow-only allowlist: restricts which Studio parent site is accepted without ever loosening cross-site isolation
  const rawAllowedParentSite =
    (options.allowedParentSite ?? process.env.PREVIEW_ALLOWED_PARENT_SITE ?? '').trim();
  if (rawAllowedParentSite) {
    if (!matchesAllowedParentSite(parent.hostname, rawAllowedParentSite)) {
      throw new Error('studio-origin-not-in-allowed-parent-site');
    }
    if (expectedHost && !areCrossSiteHosts(expectedHost, rawAllowedParentSite)) {
      throw new Error('preview-host-must-be-cross-site-from-studio');
    }
  }

  const handler = (req: IncomingMessage, res: ServerResponse) => {
    // Minimal stateless health probe BEFORE Host enforcement so Kubernetes/Docker probes pass
    if (req.url === '/healthz' && req.method === 'GET') {
      res
        .writeHead(200, {
          'Content-Type': 'application/json; charset=utf-8',
          'Cache-Control': 'no-store',
          'X-Content-Type-Options': 'nosniff',
        })
        .end(JSON.stringify({ ok: true, service: 'veronica-cookieless-frame', protocol: 2 }));
      return;
    }

    const reqHost = normalizeHostHeader(req.headers.host);
    if (expectedHost && reqHost !== expectedHost) {
      res.writeHead(421, { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' }).end();
      return;
    }

    // Strictly allow ONLY exact GET /frame with zero ambient credentials
    if (
      req.url !== '/frame' ||
      req.method !== 'GET' ||
      req.headers.cookie ||
      req.headers.authorization ||
      req.headers['proxy-authorization']
    ) {
      res.writeHead(403, { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' }).end();
      return;
    }

    const nonce = randomBytes(24).toString('base64');
    const challenge = randomBytes(24).toString('base64url');
    res.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store, private',
      Pragma: 'no-cache',
      'Content-Security-Policy':
        "default-src 'none'; sandbox allow-scripts; script-src 'nonce-" +
        nonce +
        "'; img-src data:; style-src 'unsafe-inline'; font-src data:; connect-src 'none'; " +
        "frame-src 'none'; object-src 'none'; media-src 'none'; base-uri 'none'; " +
        "form-action 'none'; worker-src 'none'; frame-ancestors " +
        parent.origin,
      'Referrer-Policy': 'no-referrer',
      'X-Content-Type-Options': 'nosniff',
      'Cross-Origin-Resource-Policy': 'cross-origin',
      'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=(), clipboard-read=(), clipboard-write=()',
    });

    // Only this application-owned nonce script runs inside the opaque-origin sandboxed frame.
    // Single-use MessageChannel handshake bound to a fresh server-generated challenge.
    res.end(`<!doctype html><meta charset="utf-8"><title>Isolated Preview</title><body><main></main><script nonce="${nonce}">
(() => {
  const EXPECTED_CHALLENGE = ${JSON.stringify(challenge)};
  const MAX_CHARS = ${JSON.stringify(maxChars)};
  const PARENT_ORIGIN = ${JSON.stringify(parent.origin)};
  const channel = new MessageChannel();
  const root = document.querySelector('main');
  let consumed = false;

  channel.port1.onmessage = event => {
    if (consumed) return;
    consumed = true;
    const data = event.data;
    // Strict Protocol v2 only: reject legacy raw-string payloads without challenge binding
    if (
      !data ||
      typeof data !== 'object' ||
      data.type !== 'veronica-preview-payload' ||
      data.protocol !== 2 ||
      data.challenge !== EXPECTED_CHALLENGE ||
      typeof data.html !== 'string'
    ) {
      channel.port1.close();
      return;
    }
    const html = data.html;
    if (html.length > MAX_CHARS) {
      channel.port1.close();
      return;
    }
    const doc = new DOMParser().parseFromString(html, 'text/html');
    for (const el of doc.querySelectorAll('script,iframe,frame,portal,object,embed,form,base,meta,link,template,animate,set,foreignObject')) {
      el.remove();
    }
    for (const el of doc.querySelectorAll('*')) {
      for (const attr of Array.from(el.attributes)) {
        if (/^on|href$|^ping$|^action$|^formaction$|^srcdoc$|^xlink:href$/i.test(attr.name)) {
          el.removeAttributeNode(attr);
        }
      }
    }
    root.replaceChildren(...doc.head.querySelectorAll('style'), ...doc.body.childNodes);
    root.addEventListener('click', ev => {
      const target = ev.target;
      if (!(target instanceof Element)) return;
      const button = target.closest('[data-toggle]');
      if (!button) return;
      const targetId = button.getAttribute('data-toggle');
      if (!targetId) return;
      const panel = document.getElementById(targetId);
      if (panel && root.contains(panel)) {
        panel.hidden = !panel.hidden;
        button.setAttribute('aria-expanded', String(!panel.hidden));
      }
    });
    try {
      channel.port1.postMessage({ type: 'veronica-preview-mounted', protocol: 2, challenge: EXPECTED_CHALLENGE });
    } catch {}
    channel.port1.close();
  };

  parent.postMessage(
    { type: 'veronica-preview-ready', protocol: 2, challenge: EXPECTED_CHALLENGE },
    PARENT_ORIGIN,
    [channel.port2]
  );
})();
</script></body>`);
  };

  if (options.tls) {
    return createHttpsServer({ cert: options.tls.cert, key: options.tls.key }, handler);
  }
  return createHttpServer(handler);
}

if (process.argv[1] && import.meta.url === new URL('file://' + process.argv[1]).href) {
  const studio = process.env.STUDIO_ORIGIN ?? '';
  const port = Number(process.env.PORT || 3101);
  const host = process.env.PREVIEW_BIND_HOST || '127.0.0.1';
  const expectedHost = process.env.PREVIEW_EXPECTED_HOST || undefined;
  const allowedParentSite = process.env.PREVIEW_ALLOWED_PARENT_SITE || undefined;
  const certPath = process.env.PREVIEW_TLS_CERT_FILE?.trim();
  const keyPath = process.env.PREVIEW_TLS_KEY_FILE?.trim();
  const tls =
    certPath && keyPath
      ? { cert: readFileSync(certPath), key: readFileSync(keyPath) }
      : undefined;
  const server = previewServer(studio, { expectedHost, allowedParentSite, tls });
  server.listen(port, host, () => {
    const proto = tls ? 'https' : 'http';
    console.log(`veronica-cookieless-frame listening on ${proto}://${host}:${port}/frame`);
  });
}
