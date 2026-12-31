import { createReadStream, existsSync, lstatSync, realpathSync } from 'node:fs';
import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http';
import { extname, resolve, sep } from 'node:path';
import { Readable } from 'node:stream';
import { fileURLToPath } from 'node:url';
import {
  createStandaloneBffRouter,
  hasUnsafePathEncoding,
  type StandaloneBffRouterOptions,
  type WebFetchHandler,
} from './router.ts';
import { applySecurityHeaders } from './securityHeaders.ts';

export interface StandaloneSpaDirectories {
  /** Primary Studio App SPA build directory (`/` and app routes). */
  studioDir?: string;
  /** Independent Control Plane SPA build directory (`/admin`, `/admin/*`). */
  controlPlaneDir?: string;
  /** Independent Tenant Console SPA build directory (`/tenant`, `/tenant/*`). */
  tenantConsoleDir?: string;
  /** Lightweight Public Surfaces SPA build directory (`/share/*`, `/p/*`). */
  publicSurfacesDir?: string;
}

export interface StandaloneBffCloseOptions {
  /**
   * Maximum milliseconds to wait for active requests/streams to finish after aborting
   * in-flight controllers before invoking `server.closeAllConnections()`. Defaults to `5000` ms.
   */
  forceTimeoutMs?: number;
}

export interface AutoManifestDiscoveryOptions {
  env?: Record<string, string | undefined>;
  manifestPath?: string;
  manifestJson?: string;
  studioDir?: string;
  fallbackStudioDir?: string;
}

export interface StandaloneBffServerOptions extends StandaloneBffRouterOptions, StandaloneSpaDirectories {
  /**
   * Optional error logger for unhandled internal request errors (`500 bff-internal-error`).
   * Defaults to writing a single sanitized line to `process.stderr`.
   * Pass `false` or `null` to suppress output, or a callback `(line: string) => void` to capture it.
   */
  onInternalError?: ((line: string) => void) | false | null;
  /** Default timeout (ms) used by `close()` before calling `server.closeAllConnections()`. Defaults to `5000`. */
  shutdownForceTimeoutMs?: number;
}

export interface StandaloneBffServerHandle {
  server: Server;
  fetchHandler: WebFetchHandler;
  close: (options?: StandaloneBffCloseOptions) => Promise<void>;
}

const DEFAULT_SHUTDOWN_FORCE_TIMEOUT_MS = 5000;

/**
 * Auto-discover a built `ui-capabilities.manifest.json` file when no explicit manifest
 * option or environment variable (`VERONICA_UI_CAPABILITIES_MANIFEST_*` /
 * `BFF_UI_CAPABILITIES_MANIFEST_*`) is configured.
 * Rejects symlinks (`lstatSync().isFile()`) to match `loadUiCapabilityManifest()` fail-closed rules.
 */
export function resolveAutoUiCapabilitiesManifestPath(
  options?: AutoManifestDiscoveryOptions,
): string | undefined {
  const env = options?.env ?? process.env;
  const hasExplicitManifest = Boolean(
    options?.manifestPath !== undefined ||
      options?.manifestJson !== undefined ||
      env.VERONICA_UI_CAPABILITIES_MANIFEST_JSON?.trim() ||
      env.BFF_UI_CAPABILITIES_MANIFEST_JSON?.trim() ||
      env.VERONICA_UI_CAPABILITIES_MANIFEST_PATH?.trim() ||
      env.BFF_UI_CAPABILITIES_MANIFEST_PATH?.trim(),
  );
  if (hasExplicitManifest) return undefined;

  const candidateDirs = [options?.studioDir, options?.fallbackStudioDir].filter(
    (dir): dir is string => Boolean(dir && dir.trim()),
  );
  for (const dir of candidateDirs) {
    const candidate = resolve(dir.trim(), 'ui-capabilities.manifest.json');
    try {
      if (existsSync(candidate) && lstatSync(candidate).isFile()) {
        return candidate;
      }
    } catch {
      // ignore unreadable fallback
    }
  }
  return undefined;
}

function sanitizeLogSegment(raw: string, maxLen: number): string {
  return raw
    .replace(/[\u0000-\u001f\u007f]+/g, ' ')
    .replace(/(Bearer\s+)\S+/gi, '$1[REDACTED]')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, maxLen);
}

function formatSanitizedInternalErrorLine(method: string, pathname: string, err: unknown): string {
  const safeMethod =
    method
      .toUpperCase()
      .replace(/[^A-Z0-9_-]/g, '')
      .slice(0, 16) || 'UNKNOWN';
  const safePathname = sanitizeLogSegment(pathname || '/', 256) || '/';
  let errName = 'Error';
  let errMessage = '';
  if (err instanceof Error) {
    errName = sanitizeLogSegment(err.name || 'Error', 64) || 'Error';
    errMessage = sanitizeLogSegment(err.message || '', 256);
  } else {
    errName = 'NonError';
    errMessage = sanitizeLogSegment(String(err), 256);
  }
  return errMessage
    ? `[veronica-bff] 500 ${safeMethod} ${safePathname} ${errName}: ${errMessage}`
    : `[veronica-bff] 500 ${safeMethod} ${safePathname} ${errName}`;
}

const STATIC_MIME_TYPES: Readonly<Record<string, string>> = {
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.gif': 'image/gif',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf',
  '.txt': 'text/plain; charset=utf-8',
  '.wasm': 'application/wasm',
  '.webmanifest': 'application/manifest+json; charset=utf-8',
};

const ASSET_EXTENSIONS = new Set([
  '.js',
  '.mjs',
  '.css',
  '.map',
  '.svg',
  '.png',
  '.jpg',
  '.jpeg',
  '.webp',
  '.gif',
  '.ico',
  '.woff',
  '.woff2',
  '.ttf',
  '.otf',
  '.wasm',
  '.webmanifest',
]);

const METHODS_WITHOUT_BODY = new Set(['GET', 'HEAD']);

function resolveRealRoot(dirPath: string | undefined): string | null {
  if (!dirPath || !dirPath.trim()) return null;
  const abs = resolve(dirPath.trim());
  try {
    const st = lstatSync(abs);
    if (!st.isDirectory()) return null;
    return realpathSync(abs);
  } catch {
    return null;
  }
}

function isInsideRealRoot(realRoot: string, candidateRealPath: string): boolean {
  const prefix = realRoot.endsWith(sep) ? realRoot : `${realRoot}${sep}`;
  return candidateRealPath === realRoot || candidateRealPath.startsWith(prefix);
}

/**
 * Safely resolve a relative file path inside a canonical SPA build directory.
 * Rejects path traversal and symlinks escaping `realRoot` (`realpath` + prefix check).
 */
function resolveSafeStaticFile(
  realRoot: string,
  relativePath: string,
): { status: 'found'; filePath: string; size: number } | { status: 'forbidden' } | { status: 'not-found' } {
  const trimmed = relativePath.replace(/^\/+/, '');
  if (!trimmed) return { status: 'not-found' };
  const candidate = resolve(realRoot, trimmed);
  if (!isInsideRealRoot(realRoot, candidate)) {
    return { status: 'forbidden' };
  }
  if (!existsSync(candidate)) {
    return { status: 'not-found' };
  }
  let realCandidate: string;
  try {
    realCandidate = realpathSync(candidate);
  } catch {
    return { status: 'not-found' };
  }
  if (!isInsideRealRoot(realRoot, realCandidate)) {
    return { status: 'forbidden' };
  }
  try {
    const st = lstatSync(realCandidate);
    if (!st.isFile()) return { status: 'not-found' };
    return { status: 'found', filePath: realCandidate, size: st.size };
  } catch {
    return { status: 'not-found' };
  }
}

function createFileResponse(
  filePath: string,
  size: number,
  method: string,
  options?: { isIndexHtml?: boolean; isHashedAsset?: boolean },
): Response {
  const ext = extname(filePath).toLowerCase();
  const contentType = STATIC_MIME_TYPES[ext] ?? 'application/octet-stream';
  const cacheControl = options?.isIndexHtml
    ? 'no-cache'
    : options?.isHashedAsset
      ? 'public, max-age=31536000, immutable'
      : 'public, max-age=300';

  const headers = new Headers({
    'Content-Type': contentType,
    'Content-Length': String(size),
    'Cache-Control': cacheControl,
  });

  if (method === 'HEAD') {
    return new Response(null, { status: 200, headers });
  }
  const stream = Readable.toWeb(createReadStream(filePath)) as ReadableStream<Uint8Array>;
  return new Response(stream, { status: 200, headers });
}

interface SpaMountMatch {
  realRoot: string;
  strippedSubpath: string;
  literalSubpath: string;
}

function selectSpaMount(
  pathname: string,
  roots: {
    studio: string | null;
    controlPlane: string | null;
    tenantConsole: string | null;
    publicSurfaces: string | null;
  },
): SpaMountMatch | null {
  // 1. Control Plane: /admin and /admin/*
  if (pathname === '/admin' || pathname.startsWith('/admin/')) {
    if (roots.controlPlane) {
      return {
        realRoot: roots.controlPlane,
        strippedSubpath: pathname === '/admin' ? '' : pathname.slice('/admin/'.length),
        literalSubpath: pathname.slice(1),
      };
    }
  }

  // 2. Tenant Console: /tenant and /tenant/* (remains accessible even when BFF_ENABLE_PLATFORM_API=0)
  if (pathname === '/tenant' || pathname.startsWith('/tenant/')) {
    if (roots.tenantConsole) {
      return {
        realRoot: roots.tenantConsole,
        strippedSubpath: pathname === '/tenant' ? '' : pathname.slice('/tenant/'.length),
        literalSubpath: pathname.slice(1),
      };
    }
  }

  // 3. Public Surfaces: /share/*, /p/*, and dedicated static asset base /_public/*
  if (pathname === '/_public' || pathname.startsWith('/_public/')) {
    if (roots.publicSurfaces) {
      return {
        realRoot: roots.publicSurfaces,
        strippedSubpath: pathname === '/_public' ? '' : pathname.slice('/_public/'.length),
        literalSubpath: pathname.slice(1),
      };
    }
  }
  if (pathname === '/share' || pathname.startsWith('/share/')) {
    if (roots.publicSurfaces) {
      return {
        realRoot: roots.publicSurfaces,
        strippedSubpath: pathname === '/share' ? '' : pathname.slice('/share/'.length),
        literalSubpath: pathname.slice(1),
      };
    }
  }
  if (pathname === '/p' || pathname.startsWith('/p/')) {
    if (roots.publicSurfaces) {
      return {
        realRoot: roots.publicSurfaces,
        strippedSubpath: pathname === '/p' ? '' : pathname.slice('/p/'.length),
        literalSubpath: pathname.slice(1),
      };
    }
  }

  // 4. Primary Studio App SPA (also serves single-SPA fallback when optional split dirs are unset)
  if (roots.studio) {
    return {
      realRoot: roots.studio,
      strippedSubpath: pathname.replace(/^\/+/, ''),
      literalSubpath: pathname.replace(/^\/+/, ''),
    };
  }

  // 5. Split-origin standalone fallback when only tenantConsoleDir (or only controlPlaneDir) is mounted
  if (roots.tenantConsole && !roots.controlPlane) {
    return {
      realRoot: roots.tenantConsole,
      strippedSubpath: pathname.replace(/^\/+/, ''),
      literalSubpath: pathname.replace(/^\/+/, ''),
    };
  }

  if (roots.controlPlane && !roots.tenantConsole) {
    return {
      realRoot: roots.controlPlane,
      strippedSubpath: pathname.replace(/^\/+/, ''),
      literalSubpath: pathname.replace(/^\/+/, ''),
    };
  }

  return null;
}

/**
 * Create a safe multi-SPA static file + HTML5 history fallback handler.
 */
export function createMultiSpaStaticHandler(dirs: StandaloneSpaDirectories) {
  const roots = {
    studio: resolveRealRoot(dirs.studioDir),
    controlPlane: resolveRealRoot(dirs.controlPlaneDir),
    tenantConsole: resolveRealRoot(dirs.tenantConsoleDir),
    publicSurfaces: resolveRealRoot(dirs.publicSurfacesDir),
  };

  return async function serveSpa(request: Request, pathname: string): Promise<Response> {
    const method = request.method.toUpperCase();
    if (method !== 'GET' && method !== 'HEAD') {
      return Response.json(
        { error: 'method-not-allowed' },
        {
          status: 405,
          headers: {
            Allow: 'GET, HEAD',
            'Cache-Control': 'no-store, private',
          },
        },
      );
    }

    if (hasUnsafePathEncoding(pathname)) {
      return Response.json(
        { error: 'invalid-path' },
        { status: 400, headers: { 'Cache-Control': 'no-store, private' } },
      );
    }

    const mount = selectSpaMount(pathname, roots);
    if (!mount) {
      return Response.json(
        { error: 'not-found' },
        { status: 404, headers: { 'Cache-Control': 'no-store, private' } },
      );
    }

    // Try direct static file lookup (stripped mount subpath first, then literal subpath)
    const lookupCandidates: string[] = [];
    if (mount.strippedSubpath) lookupCandidates.push(mount.strippedSubpath);
    if (mount.literalSubpath && mount.literalSubpath !== mount.strippedSubpath) {
      lookupCandidates.push(mount.literalSubpath);
    }

    for (const rel of lookupCandidates) {
      let decodedRel: string;
      try {
        decodedRel = rel
          .split('/')
          .map((seg) => decodeURIComponent(seg))
          .join('/');
      } catch {
        return Response.json(
          { error: 'invalid-path' },
          { status: 400, headers: { 'Cache-Control': 'no-store, private' } },
        );
      }
      const hit = resolveSafeStaticFile(mount.realRoot, decodedRel);
      if (hit.status === 'forbidden') {
        return Response.json(
          { error: 'forbidden-path' },
          { status: 403, headers: { 'Cache-Control': 'no-store, private' } },
        );
      }
      if (hit.status === 'found') {
        const isHashedAsset = decodedRel.startsWith('assets/') || decodedRel.includes('/assets/');
        return createFileResponse(hit.filePath, hit.size, method, {
          isIndexHtml: decodedRel === 'index.html',
          isHashedAsset,
        });
      }
    }

    // Missing explicit static asset files should return 404 instead of SPA index.html
    const ext = extname(mount.strippedSubpath).toLowerCase();
    if (ext && ASSET_EXTENSIONS.has(ext)) {
      return Response.json(
        { error: 'asset-not-found' },
        { status: 404, headers: { 'Cache-Control': 'no-store, private' } },
      );
    }

    // SPA history fallback -> <mount>/index.html
    const indexHit = resolveSafeStaticFile(mount.realRoot, 'index.html');
    if (indexHit.status === 'found') {
      return createFileResponse(indexHit.filePath, indexHit.size, method, { isIndexHtml: true });
    }

    return Response.json(
      { error: 'not-found' },
      { status: 404, headers: { 'Cache-Control': 'no-store, private' } },
    );
  };
}

function resolveRequestOrigin(req: IncomingMessage, env: Record<string, string | undefined>): string {
  const trustProxy = env.VERONICA_TRUST_PROXY_HEADERS === '1';
  const rawFwdProto = trustProxy
    ? String(req.headers['x-forwarded-proto'] ?? '')
        .split(',')[0]
        ?.trim()
        .toLowerCase()
    : '';
  const proto =
    rawFwdProto === 'https' || rawFwdProto === 'http'
      ? `${rawFwdProto}:`
      : (req.socket as { encrypted?: boolean }).encrypted
        ? 'https:'
        : 'http:';

  const rawHost = String(req.headers.host ?? '').trim();
  const safeHost =
    rawHost && !/[\s/?#@\\\u0000-\u001f\u007f]/.test(rawHost) ? rawHost : '127.0.0.1';
  return `${proto}//${safeHost}`;
}

function incomingMessageToWebRequest(
  req: IncomingMessage,
  signal: AbortSignal,
  env: Record<string, string | undefined>,
): Request {
  const origin = resolveRequestOrigin(req, env);
  const rawUrl = req.url || '/';
  if (!rawUrl.startsWith('/') || rawUrl.startsWith('//')) {
    throw new Error('invalid-request-path');
  }
  const fullUrl = new URL(`${origin}${rawUrl}`).toString();
  const method = (req.method || 'GET').toUpperCase();

  const headers = new Headers();
  for (const [name, value] of Object.entries(req.headers)) {
    if (value === undefined) continue;
    if (Array.isArray(value)) {
      if (name.toLowerCase() === 'cookie') {
        headers.set(name, value.join('; '));
      } else {
        for (const item of value) {
          headers.append(name, item);
        }
      }
    } else {
      headers.set(name, value);
    }
  }

  if (METHODS_WITHOUT_BODY.has(method)) {
    return new Request(fullUrl, { method, headers, signal });
  }

  const bodyStream = Readable.toWeb(req) as ReadableStream<Uint8Array>;
  const init: RequestInit & { duplex: 'half' } = {
    method,
    headers,
    body: bodyStream,
    signal,
    duplex: 'half',
  };
  return new Request(fullUrl, init);
}

async function writeWebResponseToServerResponse(
  webRes: Response,
  res: ServerResponse,
  requestMethod: string,
  signal?: AbortSignal,
): Promise<void> {
  if (res.destroyed || res.writableEnded || signal?.aborted) {
    try {
      await webRes.body?.cancel();
    } catch {
      // ignore
    }
    if (!res.destroyed && !res.writableEnded) {
      res.end();
    }
    return;
  }

  res.statusCode = webRes.status;

  // Preserve multiple Set-Cookie headers verbatim (Headers.forEach collapses them)
  const setCookies =
    typeof webRes.headers.getSetCookie === 'function' ? webRes.headers.getSetCookie() : [];
  webRes.headers.forEach((value, key) => {
    if (key.toLowerCase() === 'set-cookie') return;
    res.setHeader(key, value);
  });
  if (setCookies.length > 0) {
    res.setHeader('set-cookie', setCookies);
  }

  const method = requestMethod.toUpperCase();
  if (method === 'HEAD' || webRes.status === 204 || webRes.status === 304 || !webRes.body) {
    try {
      await webRes.body?.cancel();
    } catch {
      // ignore
    }
    res.end();
    return;
  }

  const contentType = (webRes.headers.get('content-type') ?? '').toLowerCase();
  if (contentType.includes('text/event-stream')) {
    res.flushHeaders();
  }

  const reader = webRes.body.getReader();
  const cancelReader = () => {
    void reader.cancel().catch(() => {
      // ignore cancel error
    });
  };
  const onResClose = () => {
    if (!res.writableEnded) {
      cancelReader();
    }
  };
  const onSignalAbort = () => {
    cancelReader();
  };
  res.once('close', onResClose);
  res.once('error', onResClose);
  signal?.addEventListener('abort', onSignalAbort, { once: true });

  try {
    while (true) {
      if (res.destroyed || res.writableEnded || signal?.aborted) {
        await reader.cancel().catch(() => {
          // ignore
        });
        break;
      }
      const { done, value } = await reader.read();
      if (done) break;
      if (!value || value.byteLength === 0) continue;
      if (res.destroyed || res.writableEnded || signal?.aborted) {
        await reader.cancel().catch(() => {
          // ignore
        });
        break;
      }
      const ok = res.write(value);
      if (!ok) {
        await new Promise<void>((resolveDrain) => {
          const doneDrain = () => {
            res.off('drain', doneDrain);
            res.off('close', doneDrain);
            res.off('error', doneDrain);
            signal?.removeEventListener('abort', doneDrain);
            resolveDrain();
          };
          res.once('drain', doneDrain);
          res.once('close', doneDrain);
          res.once('error', doneDrain);
          if (signal?.aborted) {
            doneDrain();
            return;
          }
          signal?.addEventListener('abort', doneDrain, { once: true });
        });
      }
    }
  } catch (err) {
    if (!signal?.aborted && !res.destroyed) {
      throw err;
    }
  } finally {
    res.off('close', onResClose);
    res.off('error', onResClose);
    signal?.removeEventListener('abort', onSignalAbort);
    try {
      reader.releaseLock();
    } catch {
      // ignore
    }
    if (!res.destroyed && !res.writableEnded) {
      res.end();
    }
  }
}

/**
 * Create a standalone Node 26 `node:http` BFF server backed by the pure Web Fetch router
 * and optional co-hosted multi-SPA static directories (`studioDir`, `controlPlaneDir`, `tenantConsoleDir`, `publicSurfacesDir`).
 */
export function createStandaloneBffServer(options?: StandaloneBffServerOptions): StandaloneBffServerHandle {
  const env = options?.env ?? process.env;
  const hasSpaDirs = Boolean(
    options?.studioDir ||
      options?.controlPlaneDir ||
      options?.tenantConsoleDir ||
      options?.publicSurfacesDir,
  );
  const fallbackHandler =
    options?.fallbackHandler ??
    (hasSpaDirs
      ? createMultiSpaStaticHandler({
          studioDir: options?.studioDir,
          controlPlaneDir: options?.controlPlaneDir,
          tenantConsoleDir: options?.tenantConsoleDir,
          publicSurfacesDir: options?.publicSurfacesDir,
        })
      : undefined);

  // Auto-locate built `<studioDir>/ui-capabilities.manifest.json` when no explicit manifest source is set
  const autoManifestPath = resolveAutoUiCapabilitiesManifestPath({
    env,
    manifestPath: options?.uiCapabilitiesManifestPath,
    manifestJson: options?.uiCapabilitiesManifestJson,
    studioDir: options?.studioDir,
  });

  const fetchHandler = createStandaloneBffRouter({
    ...options,
    ...(autoManifestPath ? { uiCapabilitiesManifestPath: autoManifestPath } : {}),
    env,
    fallbackHandler,
  });

  const logInternalError = (method: string, pathname: string, err: unknown) => {
    if (options?.onInternalError === false || options?.onInternalError === null) return;
    const line = formatSanitizedInternalErrorLine(method, pathname, err);
    if (typeof options?.onInternalError === 'function') {
      try {
        options.onInternalError(line);
      } catch {
        // never let a custom logger break error handling
      }
      return;
    }
    process.stderr.write(`${line}\n`);
  };

  const activeControllers = new Set<AbortController>();
  let isClosing = false;
  let closePromise: Promise<void> | null = null;

  const server = createServer((req, res) => {
    const rawUrl = req.url || '/';
    const qIdx = rawUrl.indexOf('?');
    const hIdx = rawUrl.indexOf('#');
    const endIdx = qIdx === -1 ? (hIdx === -1 ? rawUrl.length : hIdx) : hIdx === -1 ? qIdx : Math.min(qIdx, hIdx);
    const rawPath = rawUrl.slice(0, endIdx);

    // Check raw wire path BEFORE WHATWG URL normalization collapses `/../` or protocol-relative `//host`
    if (!rawPath.startsWith('/') || rawPath.startsWith('//') || hasUnsafePathEncoding(rawPath)) {
      const badRes = applySecurityHeaders(
        Response.json(
          { error: 'invalid-path-traversal' },
          { status: 400, headers: { 'Cache-Control': 'no-store, private' } },
        ),
        '/',
        options?.securityHeaders,
      );
      void writeWebResponseToServerResponse(badRes, res, req.method || 'GET');
      return;
    }

    const abortController = new AbortController();
    activeControllers.add(abortController);
    if (isClosing && !abortController.signal.aborted) {
      abortController.abort('server-shutdown');
    }

    const onAborted = () => {
      if (!abortController.signal.aborted) {
        abortController.abort('client-aborted');
      }
    };
    const onResClose = () => {
      // Only abort when the client disconnects before response finishes streaming
      if (!res.writableEnded && !abortController.signal.aborted) {
        abortController.abort('client-disconnected');
      }
    };
    req.once('aborted', onAborted);
    res.once('close', onResClose);

    void (async () => {
      try {
        const webReq = incomingMessageToWebRequest(req, abortController.signal, env);
        const webRes = await fetchHandler(webReq);
        await writeWebResponseToServerResponse(webRes, res, req.method || 'GET', abortController.signal);
      } catch (err) {
        if (abortController.signal.aborted) {
          if (!res.destroyed && !res.writableEnded) {
            if (res.headersSent) res.end();
            else res.destroy();
          }
          return;
        }
        logInternalError(req.method || 'GET', rawPath, err);
        if (!res.destroyed && !res.writableEnded) {
          if (!res.headersSent) {
            const errRes = applySecurityHeaders(
              Response.json(
                { error: 'bff-internal-error' },
                { status: 500, headers: { 'Cache-Control': 'no-store, private' } },
              ),
              rawPath,
              options?.securityHeaders,
            );
            await writeWebResponseToServerResponse(errRes, res, req.method || 'GET');
          } else {
            res.destroy();
          }
        }
      } finally {
        activeControllers.delete(abortController);
        req.off('aborted', onAborted);
        res.off('close', onResClose);
        if (isClosing) {
          server.closeIdleConnections();
        }
      }
    })();
  });

  const close = (closeOptions?: StandaloneBffCloseOptions) => {
    if (closePromise) return closePromise;
    isClosing = true;

    const rawTimeout =
      closeOptions?.forceTimeoutMs ??
      options?.shutdownForceTimeoutMs ??
      DEFAULT_SHUTDOWN_FORCE_TIMEOUT_MS;
    const forceTimeoutMs =
      typeof rawTimeout === 'number' && !Number.isNaN(rawTimeout)
        ? rawTimeout
        : DEFAULT_SHUTDOWN_FORCE_TIMEOUT_MS;

    for (const controller of Array.from(activeControllers)) {
      if (!controller.signal.aborted) {
        controller.abort('server-shutdown');
      }
    }

    closePromise = new Promise<void>((resolveClose, rejectClose) => {
      if (!server.listening) {
        resolveClose();
        return;
      }

      let closed = false;
      let forceTimer: ReturnType<typeof setTimeout> | null = null;
      const clearForceTimer = () => {
        if (forceTimer !== null) {
          clearTimeout(forceTimer);
          forceTimer = null;
        }
      };

      server.close((err) => {
        closed = true;
        clearForceTimer();
        if (err && (err as NodeJS.ErrnoException).code !== 'ERR_SERVER_NOT_RUNNING') {
          rejectClose(err);
        } else {
          resolveClose();
        }
      });

      server.closeIdleConnections();

      if (!closed && Number.isFinite(forceTimeoutMs) && forceTimeoutMs >= 0) {
        forceTimer = setTimeout(() => {
          forceTimer = null;
          server.closeAllConnections();
        }, forceTimeoutMs);
        forceTimer.unref?.();
      }
    });

    return closePromise;
  };

  return { server, fetchHandler, close };
}

/**
 * Start the standalone BFF server on the configured host/port (returns bound address + close handle).
 */
export async function startStandaloneBffServer(
  options?: StandaloneBffServerOptions & { host?: string; port?: number },
): Promise<StandaloneBffServerHandle & { host: string; port: number; baseUrl: string }> {
  const env = options?.env ?? process.env;
  const host = options?.host ?? env.BFF_HOST?.trim() ?? '127.0.0.1';
  const envPort = env.BFF_PORT ?? env.PORT;
  const port = options?.port ?? (envPort !== undefined ? Number.parseInt(envPort, 10) : 3000);
  const handle = createStandaloneBffServer({
    ...options,
    studioDir: options?.studioDir ?? env.BFF_STUDIO_DIST_DIR,
    controlPlaneDir: options?.controlPlaneDir ?? env.BFF_CONTROL_PLANE_DIST_DIR,
    tenantConsoleDir: options?.tenantConsoleDir ?? env.BFF_TENANT_CONSOLE_DIST_DIR,
    publicSurfacesDir: options?.publicSurfacesDir ?? env.BFF_PUBLIC_SURFACES_DIST_DIR,
  });

  await new Promise<void>((resolveListen, rejectListen) => {
    const onError = (err: Error) => {
      handle.server.off('listening', onListening);
      rejectListen(err);
    };
    const onListening = () => {
      handle.server.off('error', onError);
      resolveListen();
    };
    handle.server.once('error', onError);
    handle.server.once('listening', onListening);
    handle.server.listen(port, host);
  });

  const addr = handle.server.address();
  const boundPort = typeof addr === 'object' && addr ? addr.port : port;
  const urlHost = host.includes(':') ? `[${host}]` : host;
  return {
    ...handle,
    host,
    port: boundPort,
    baseUrl: `http://${urlHost}:${boundPort}`,
  };
}

// Allow direct CLI execution: `node apps/web/server/standalone/server.ts`
const isDirectMain =
  typeof process !== 'undefined' &&
  Array.isArray(process.argv) &&
  process.argv[1] !== undefined &&
  resolve(process.argv[1]) === resolve(fileURLToPath(import.meta.url));

if (isDirectMain) {
  void startStandaloneBffServer().then(({ baseUrl }) => {
    process.stdout.write(`veronica standalone bff listening on ${baseUrl}\n`);
  });
}
