import fs from 'node:fs';
import { resolve } from 'node:path';
import { handleDevOpenApiRequest } from '../api/dev/openapi/route.ts';
import {
  createConnectorChannelHandler,
  isConnectorChannelPath,
  resolveConnectorChannelConfig,
  type ConnectorChannelOptions,
} from './connectorChannel.ts';
import {
  buildRuntimeConfigResponse,
  buildUiCapabilitiesManifestResponse,
  isPlatformApiEnabled,
} from './runtimeConfig.ts';
import { applySecurityHeaders, type SecurityHeaderOptions } from './securityHeaders.ts';
import { ensureWebTsAliasHooks } from './tsAliasLoader.ts';

const WEB_ROOT = resolve(import.meta.dirname, '..', '..');
const VALID_BASE64_RE = /^[A-Za-z0-9+/]+=*$/;
const MAX_DIAGRAM_LIBRARY_CACHE_ENTRIES = 16;

export interface DiagramLibraryCacheEntry {
  data: string;
  byteLength: number;
  mtimeMs: number;
  size: number;
}

const diagramLibraryCache = new Map<string, DiagramLibraryCacheEntry>();

function setDiagramLibraryCache(filePath: string, entry: DiagramLibraryCacheEntry): void {
  diagramLibraryCache.delete(filePath);
  diagramLibraryCache.set(filePath, entry);
  if (diagramLibraryCache.size > MAX_DIAGRAM_LIBRARY_CACHE_ENTRIES) {
    const oldestKey = diagramLibraryCache.keys().next().value;
    if (oldestKey !== undefined) {
      diagramLibraryCache.delete(oldestKey);
    }
  }
}

function readCachedDiagramLibrary(
  filePath: string,
  mode: 'base64-text' | 'raw-binary',
): DiagramLibraryCacheEntry | null {
  let st: fs.Stats;
  try {
    st = fs.lstatSync(filePath);
  } catch {
    diagramLibraryCache.delete(filePath);
    return null;
  }
  if (!st.isFile()) {
    diagramLibraryCache.delete(filePath);
    return null;
  }
  const cached = diagramLibraryCache.get(filePath);
  if (cached && cached.mtimeMs === st.mtimeMs && cached.size === st.size) {
    return cached;
  }
  try {
    const content =
      mode === 'base64-text'
        ? fs.readFileSync(filePath, 'utf8').trim()
        : fs.readFileSync(filePath).toString('base64');
    if (content.length > 0 && VALID_BASE64_RE.test(content)) {
      const entry: DiagramLibraryCacheEntry = {
        data: content,
        byteLength: Buffer.byteLength(content, 'utf8'),
        mtimeMs: st.mtimeMs,
        size: st.size,
      };
      setDiagramLibraryCache(filePath, entry);
      return entry;
    }
  } catch {
    // unreadable candidate
  }
  diagramLibraryCache.delete(filePath);
  return null;
}

export function resolveDiagramLibraryBase64(
  explicitPath: string | undefined,
  env: Record<string, string | undefined>,
): DiagramLibraryCacheEntry | null {
  const configured = explicitPath ?? env.BFF_DIAGRAM_LIBRARY_PATH;
  const textCandidates = [
    configured ? resolve(configured) : null,
    resolve(WEB_ROOT, 'public/diagram-library'),
    resolve(WEB_ROOT, 'dist/studio/diagram-library'),
  ].filter((p): p is string => Boolean(p));

  for (const candidate of textCandidates) {
    const hit = readCachedDiagramLibrary(candidate, 'base64-text');
    if (hit) return hit;
  }

  const mermaidFallback = resolve(WEB_ROOT, 'node_modules/mermaid/dist/mermaid.min.js');
  return readCachedDiagramLibrary(mermaidFallback, 'raw-binary');
}

type NoParamHandler = (request: Request) => Promise<Response> | Response;
type ParamHandler<P> = (request: Request, context: { params: Promise<P> }) => Promise<Response> | Response;

export interface RouteHandlerModule<P = Record<string, never>> {
  GET?: P extends Record<string, never> ? NoParamHandler : ParamHandler<P>;
  HEAD?: P extends Record<string, never> ? NoParamHandler : ParamHandler<P>;
  POST?: P extends Record<string, never> ? NoParamHandler : ParamHandler<P>;
  PUT?: P extends Record<string, never> ? NoParamHandler : ParamHandler<P>;
  PATCH?: P extends Record<string, never> ? NoParamHandler : ParamHandler<P>;
  DELETE?: P extends Record<string, never> ? NoParamHandler : ParamHandler<P>;
}

export interface StandaloneBffRouteHandlers {
  authLogin: RouteHandlerModule;
  authLogout: RouteHandlerModule;
  authSession: RouteHandlerModule;
  authOidcStart: RouteHandlerModule;
  authOidcCallback: RouteHandlerModule;
  platform: RouteHandlerModule<{ path: string[] }>;
  tenant: RouteHandlerModule<{ path: string[] }>;
  stream: RouteHandlerModule<{ path: string[] }>;
  share: RouteHandlerModule<{ token: string; path?: string[] }>;
  handoffToken: RouteHandlerModule<{ token: string }>;
  handoffPrepare: RouteHandlerModule<{ token: string }>;
  handoffMedia: RouteHandlerModule<{ cap: string; filename: string }>;
  config?: RouteHandlerModule;
  uiCapabilities?: RouteHandlerModule;
  devOpenapi?: RouteHandlerModule;
}

export interface StandaloneBffRouterOptions {
  /** Override environment lookup (defaults to `process.env`). */
  env?: Record<string, string | undefined>;
  /**
   * Enterprise split-origin security gate (`BFF_ENABLE_PLATFORM_API`, default `true`).
   * When `false`, `/api/platform` and `/api/platform/*` are hard-blocked at the edge with 403.
   */
  platformApiEnabled?: boolean;
  /** Optional explicit path to pure-JSON `ui-capabilities.manifest.json`. */
  uiCapabilitiesManifestPath?: string;
  /** Optional explicit inline JSON string for `ui-capabilities.manifest.json`. */
  uiCapabilitiesManifestJson?: string;
  /** Optional explicit path to the prebuilt base64 Mermaid `/diagram-library` asset. */
  diagramLibraryPath?: string;
  /** Optional security header customization. */
  securityHeaders?: SecurityHeaderOptions;
  /**
   * Optional configuration for the opt-in, default-OFF `/api/connector/*` browser connector channel.
   * Inherits `env` from `StandaloneBffRouterOptions` unless overridden here.
   */
  connectorChannel?: ConnectorChannelOptions;
  /** Optional injected handlers (defaults to lazy-loading all 13 real `server/api/**` handlers). */
  handlers?: Partial<StandaloneBffRouteHandlers>;
  /**
   * Optional fallback handler for non-API routes (e.g. static SPA serving).
   * When omitted, unmatched non-API paths return 404 JSON.
   */
  fallbackHandler?: (request: Request, pathname: string) => Promise<Response> | Response;
}

export type WebFetchHandler = (request: Request) => Promise<Response>;

const NO_STORE_HEADERS = {
  'Cache-Control': 'no-store, private',
  'X-Content-Type-Options': 'nosniff',
};

let defaultHandlersPromise: Promise<StandaloneBffRouteHandlers> | null = null;

/**
 * Dynamically load all 13 `server/api/**` route handlers using native Node 26 TypeScript
 * execution and `tsAliasLoader`. (`/api/config`, `/api/config/ui-capabilities`, and
 * `/api/dev/openapi` receive live router options unless overridden in `options.handlers`.)
 */
export async function loadDefaultBffRouteHandlers(): Promise<StandaloneBffRouteHandlers> {
  if (!defaultHandlersPromise) {
    defaultHandlersPromise = (async () => {
      ensureWebTsAliasHooks();
      const [
        authLogin,
        authLogout,
        authSession,
        authOidcStart,
        authOidcCallback,
        platform,
        tenant,
        stream,
        share,
        handoffToken,
        handoffPrepare,
        handoffMedia,
        devOpenapi,
      ] = await Promise.all([
        import('../api/auth/login/route.ts'),
        import('../api/auth/logout/route.ts'),
        import('../api/auth/session/route.ts'),
        import('../api/auth/oidc/start/route.ts'),
        import('../api/auth/oidc/callback/route.ts'),
        import('../api/platform/[...path]/route.ts'),
        import('../api/tenant/[...path]/route.ts'),
        import('../api/stream/[...path]/route.ts'),
        import('../api/share/[token]/[[...path]]/route.ts'),
        import('../api/handoff/[token]/route.ts'),
        import('../api/handoff/[token]/prepare/route.ts'),
        import('../api/handoff/media/[cap]/[filename]/route.ts'),
        import('../api/dev/openapi/route.ts'),
      ]);
      return {
        authLogin: authLogin as RouteHandlerModule,
        authLogout: authLogout as RouteHandlerModule,
        authSession: authSession as RouteHandlerModule,
        authOidcStart: authOidcStart as RouteHandlerModule,
        authOidcCallback: authOidcCallback as RouteHandlerModule,
        platform: platform as RouteHandlerModule<{ path: string[] }>,
        tenant: tenant as RouteHandlerModule<{ path: string[] }>,
        stream: stream as RouteHandlerModule<{ path: string[] }>,
        share: share as RouteHandlerModule<{ token: string; path?: string[] }>,
        handoffToken: handoffToken as RouteHandlerModule<{ token: string }>,
        handoffPrepare: handoffPrepare as RouteHandlerModule<{ token: string }>,
        handoffMedia: handoffMedia as RouteHandlerModule<{ cap: string; filename: string }>,
        devOpenapi: devOpenapi as RouteHandlerModule,
      };
    })();
    defaultHandlersPromise.catch(() => {
      defaultHandlersPromise = null;
    });
  }
  return defaultHandlersPromise;
}

/**
 * Inspect raw URL path (before or after URL parsing) for traversal attempts, repeated slashes,
 * encoded slashes, backslashes, NUL/control bytes, or malformed percent-encoding.
 */
export function hasUnsafePathEncoding(rawPath: string): boolean {
  if (
    !rawPath ||
    rawPath.startsWith('//') ||
    rawPath.includes('//') ||
    rawPath.includes('\0') ||
    rawPath.includes('\\') ||
    /[\u0000-\u001f\u007f]/.test(rawPath)
  ) {
    return true;
  }
  if (/%00|%5c/i.test(rawPath)) return true;

  const rawSegments = rawPath.split('/');
  for (const seg of rawSegments) {
    if (seg === '.' || seg === '..') return true;
    let decoded = seg;
    for (let pass = 0; pass < 2; pass += 1) {
      let next: string;
      try {
        next = decodeURIComponent(decoded);
      } catch {
        return true;
      }
      if (next === '.' || next === '..' || next.includes('/') || next.includes('\\') || next.includes('\0')) {
        return true;
      }
      if (next === decoded) break;
      decoded = next;
    }
  }
  return false;
}

function decodePathSegments(pathname: string): { ok: true; segments: string[] } | { ok: false } {
  if (!pathname.startsWith('/') || pathname.includes('//')) {
    return { ok: false };
  }
  const trimmed = pathname.length > 1 && pathname.endsWith('/') ? pathname.slice(1, -1) : pathname.slice(1);
  if (!trimmed) {
    return { ok: true, segments: [] };
  }
  const rawSegments = trimmed.split('/');
  const decoded: string[] = [];
  for (const seg of rawSegments) {
    if (!seg) return { ok: false };
    let val: string;
    try {
      val = decodeURIComponent(seg);
    } catch {
      return { ok: false };
    }
    if (!val || val === '.' || val === '..' || val.includes('/') || val.includes('\\') || val.includes('\0')) {
      return { ok: false };
    }
    decoded.push(val);
  }
  return { ok: true, segments: decoded };
}

function methodNotAllowedResponse(allowed: readonly string[]): Response {
  return Response.json(
    { error: 'method-not-allowed' },
    {
      status: 405,
      headers: {
        ...NO_STORE_HEADERS,
        Allow: allowed.join(', '),
      },
    },
  );
}

async function dispatchNoParamRoute(
  request: Request,
  mod: RouteHandlerModule,
  allowedMethods: readonly ('GET' | 'HEAD' | 'POST' | 'PUT' | 'PATCH' | 'DELETE')[],
): Promise<Response> {
  const method = request.method.toUpperCase() as 'GET' | 'HEAD' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  if (!allowedMethods.includes(method)) {
    return methodNotAllowedResponse(allowedMethods);
  }
  if (method === 'HEAD' && !mod.HEAD && mod.GET) {
    const res = await mod.GET(request);
    try {
      await res.body?.cancel();
    } catch {
      // ignore cancel errors
    }
    return new Response(null, { status: res.status, headers: res.headers });
  }
  const fn = mod[method];
  if (!fn) {
    return methodNotAllowedResponse(allowedMethods);
  }
  return await fn(request);
}

async function dispatchParamRoute<P>(
  request: Request,
  mod: RouteHandlerModule<P>,
  params: P,
  allowedMethods: readonly ('GET' | 'HEAD' | 'POST' | 'PUT' | 'PATCH' | 'DELETE')[],
): Promise<Response> {
  const method = request.method.toUpperCase() as 'GET' | 'HEAD' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  if (!allowedMethods.includes(method)) {
    return methodNotAllowedResponse(allowedMethods);
  }
  const fn = mod[method];
  if (!fn) {
    return methodNotAllowedResponse(allowedMethods);
  }
  return await fn(request, { params: Promise.resolve(params) });
}

/**
 * Create a pure Web Fetch `(request: Request) => Promise<Response>` router for the standalone
 * Veronica BFF. Mounts all 13 Next-free route handlers plus `/api/config`,
 * `/api/config/ui-capabilities`, `/api/dev/openapi`, `/healthz`, and the strictly default-OFF
 * opt-in `/api/connector/*` browser connector channel, enforces the `BFF_ENABLE_PLATFORM_API`
 * gate, preserves raw streaming bodies and SSE cancellation signals, and applies security headers.
 */
export function createStandaloneBffRouter(options?: StandaloneBffRouterOptions): WebFetchHandler {
  const connectorHandler = createConnectorChannelHandler({
    ...options?.connectorChannel,
    env: options?.connectorChannel?.env ?? options?.env,
  });

  const resolveHandlers = async (): Promise<StandaloneBffRouteHandlers> => {
    const defaults = await loadDefaultBffRouteHandlers();
    if (!options?.handlers) return defaults;
    return { ...defaults, ...options.handlers };
  };

  return async function handleRequest(request: Request): Promise<Response> {
    let url: URL;
    try {
      url = new URL(request.url);
    } catch {
      return applySecurityHeaders(
        Response.json({ error: 'invalid-request-url' }, { status: 400, headers: NO_STORE_HEADERS }),
        '/',
        options?.securityHeaders,
      );
    }

    const pathname = url.pathname;
    if (hasUnsafePathEncoding(pathname)) {
      return applySecurityHeaders(
        Response.json({ error: 'invalid-path' }, { status: 400, headers: NO_STORE_HEADERS }),
        pathname,
        options?.securityHeaders,
      );
    }

    const method = request.method.toUpperCase();
    const env = options?.env ?? process.env;
    const platformEnabled =
      options?.platformApiEnabled !== undefined ? options.platformApiEnabled : isPlatformApiEnabled(env);

    const finalize = (res: Response): Response =>
      applySecurityHeaders(res, pathname, {
        env,
        ...options?.securityHeaders,
      });

    // 1. Standalone BFF liveness probe: GET / HEAD /healthz
    if (pathname === '/healthz') {
      if (method !== 'GET' && method !== 'HEAD') {
        return finalize(methodNotAllowedResponse(['GET', 'HEAD']));
      }
      if (method === 'HEAD') {
        return finalize(
          new Response(null, {
            status: 200,
            headers: {
              ...NO_STORE_HEADERS,
              'Content-Type': 'application/json; charset=utf-8',
            },
          }),
        );
      }
      return finalize(
        Response.json(
          { ok: true, service: 'veronica-bff', platformApiEnabled: platformEnabled },
          { status: 200, headers: NO_STORE_HEADERS },
        ),
      );
    }

    // 1b. Static base64 Mermaid diagram library for sandboxed RichContent rendering: GET / HEAD /diagram-library
    if (pathname === '/diagram-library') {
      if (method !== 'GET' && method !== 'HEAD') {
        return finalize(methodNotAllowedResponse(['GET', 'HEAD']));
      }
      const asset = resolveDiagramLibraryBase64(options?.diagramLibraryPath, env);
      if (!asset) {
        return finalize(
          Response.json(
            { error: 'diagram-library-unavailable' },
            { status: 404, headers: NO_STORE_HEADERS },
          ),
        );
      }
      const headers = new Headers({
        'Content-Type': 'text/plain; charset=utf-8',
        'Content-Length': String(asset.byteLength),
        'Cache-Control': 'public, max-age=31536000, immutable',
        'X-Content-Type-Options': 'nosniff',
      });
      return finalize(new Response(method === 'HEAD' ? null : asset.data, { status: 200, headers }));
    }

    // 2. Runtime non-secret config: GET / HEAD /api/config
    if (pathname === '/api/config') {
      if (method !== 'GET' && method !== 'HEAD') {
        return finalize(methodNotAllowedResponse(['GET', 'HEAD']));
      }
      const hasOverrides =
        options?.env !== undefined || options?.platformApiEnabled !== undefined;
      let res: Response;
      if (hasOverrides || !options?.handlers?.config) {
        res = buildRuntimeConfigResponse({
          env,
          platformApiEnabled: platformEnabled,
        });
      } else {
        res = await dispatchNoParamRoute(request, options.handlers.config, ['GET', 'HEAD']);
      }
      if (method === 'HEAD') {
        try {
          await res.body?.cancel();
        } catch {
          // ignore
        }
        return finalize(new Response(null, { status: res.status, headers: res.headers }));
      }
      return finalize(res);
    }

    // 3. App UI Capability Manifest: GET / HEAD /api/config/ui-capabilities
    if (pathname === '/api/config/ui-capabilities') {
      if (method !== 'GET' && method !== 'HEAD') {
        return finalize(methodNotAllowedResponse(['GET', 'HEAD']));
      }
      const hasOverrides =
        options?.env !== undefined ||
        options?.uiCapabilitiesManifestPath !== undefined ||
        options?.uiCapabilitiesManifestJson !== undefined;
      let res: Response;
      if (hasOverrides || !options?.handlers?.uiCapabilities) {
        res = buildUiCapabilitiesManifestResponse({
          env,
          manifestPath: options?.uiCapabilitiesManifestPath,
          manifestJson: options?.uiCapabilitiesManifestJson,
        });
      } else {
        res = await dispatchNoParamRoute(request, options.handlers.uiCapabilities, ['GET', 'HEAD']);
      }
      if (method === 'HEAD') {
        try {
          await res.body?.cancel();
        } catch {
          // ignore
        }
        return finalize(new Response(null, { status: res.status, headers: res.headers }));
      }
      return finalize(res);
    }

    // 3b. Authenticated Developer OpenAPI & BFF Catalog: GET / HEAD /api/dev/openapi
    if (pathname === '/api/dev/openapi') {
      if (method !== 'GET' && method !== 'HEAD') {
        return finalize(methodNotAllowedResponse(['GET', 'HEAD']));
      }
      let res: Response;
      if (options?.handlers?.devOpenapi) {
        res = await dispatchNoParamRoute(request, options.handlers.devOpenapi, ['GET', 'HEAD']);
      } else {
        const connectorCfg = resolveConnectorChannelConfig({
          env: options?.connectorChannel?.env ?? env,
          enabled: options?.connectorChannel?.enabled,
          allowedExtensionIds: options?.connectorChannel?.allowedExtensionIds,
        });
        res = await handleDevOpenApiRequest(request, {
          env,
          platformApiEnabled: platformEnabled,
          connectorChannelEnabled: connectorCfg.enabled,
        });
        if (method === 'HEAD') {
          try {
            await res.body?.cancel();
          } catch {
            // ignore
          }
          res = new Response(null, { status: res.status, headers: res.headers });
        }
      }
      return finalize(res);
    }

    // 4. Enterprise Split-Origin Security Gate: hard-block /api/platform/* at edge when disabled
    if (pathname === '/api/platform' || pathname.startsWith('/api/platform/')) {
      if (!platformEnabled) {
        return finalize(
          Response.json(
            { error: 'platform-api-disabled' },
            { status: 403, headers: NO_STORE_HEADERS },
          ),
        );
      }
    }

    // 4b. Isolated opt-in Browser Connector channel (/api/connector and /api/connector/*, strictly default-OFF)
    if (isConnectorChannelPath(pathname)) {
      return finalize(await connectorHandler(request));
    }

    // 5. All `/api/*` routes (never fall through to SPA index.html)
    if (pathname === '/api' || pathname.startsWith('/api/')) {
      const decoded = decodePathSegments(pathname);
      if (!decoded.ok) {
        return finalize(
          Response.json({ error: 'invalid-path' }, { status: 400, headers: NO_STORE_HEADERS }),
        );
      }
      const segs = decoded.segments; // starts with 'api'
      const handlers = await resolveHandlers();

      // /api/auth/*
      if (segs[1] === 'auth') {
        if (segs.length === 3 && segs[2] === 'login') {
          return finalize(await dispatchNoParamRoute(request, handlers.authLogin, ['POST']));
        }
        if (segs.length === 3 && segs[2] === 'logout') {
          return finalize(await dispatchNoParamRoute(request, handlers.authLogout, ['POST']));
        }
        if (segs.length === 3 && segs[2] === 'session') {
          return finalize(await dispatchNoParamRoute(request, handlers.authSession, ['GET']));
        }
        if (segs.length === 4 && segs[2] === 'oidc' && segs[3] === 'start') {
          return finalize(await dispatchNoParamRoute(request, handlers.authOidcStart, ['GET']));
        }
        if (segs.length === 4 && segs[2] === 'oidc' && segs[3] === 'callback') {
          return finalize(await dispatchNoParamRoute(request, handlers.authOidcCallback, ['GET']));
        }
        return finalize(
          Response.json({ error: 'api-route-not-found' }, { status: 404, headers: NO_STORE_HEADERS }),
        );
      }

      // /api/platform/[...path] (defense-in-depth gate checked on parsed segment too)
      if (segs[1] === 'platform') {
        if (!platformEnabled) {
          return finalize(
            Response.json(
              { error: 'platform-api-disabled' },
              { status: 403, headers: NO_STORE_HEADERS },
            ),
          );
        }
        if (segs.length >= 3) {
          return finalize(
            await dispatchParamRoute(
              request,
              handlers.platform,
              { path: segs.slice(2) },
              ['GET', 'POST', 'PATCH', 'PUT', 'DELETE'],
            ),
          );
        }
      }

      // /api/tenant/[...path] (raw streaming request body preserved untouched)
      if (segs[1] === 'tenant' && segs.length >= 3) {
        return finalize(
          await dispatchParamRoute(
            request,
            handlers.tenant,
            { path: segs.slice(2) },
            ['GET', 'HEAD', 'POST', 'PUT', 'PATCH', 'DELETE'],
          ),
        );
      }

      // /api/stream/[...path] (zero-buffer SSE ReadableStream + AbortSignal propagation)
      if (segs[1] === 'stream' && segs.length >= 3) {
        return finalize(
          await dispatchParamRoute(
            request,
            handlers.stream,
            { path: segs.slice(2) },
            ['POST'],
          ),
        );
      }

      // /api/share/[token]/[[...path]]
      if (segs[1] === 'share' && segs.length >= 3) {
        return finalize(
          await dispatchParamRoute(
            request,
            handlers.share,
            { token: segs[2], path: segs.slice(3) },
            ['GET', 'HEAD', 'POST'],
          ),
        );
      }

      // /api/handoff/* (match /media/[cap]/[filename] BEFORE /[token]!)
      if (segs[1] === 'handoff') {
        if (segs.length === 5 && segs[2] === 'media') {
          return finalize(
            await dispatchParamRoute(
              request,
              handlers.handoffMedia,
              { cap: segs[3], filename: segs[4] },
              ['GET', 'HEAD'],
            ),
          );
        }
        if (segs.length === 4 && segs[3] === 'prepare') {
          return finalize(
            await dispatchParamRoute(
              request,
              handlers.handoffPrepare,
              { token: segs[2] },
              ['POST'],
            ),
          );
        }
        if (segs.length === 3) {
          return finalize(
            await dispatchParamRoute(
              request,
              handlers.handoffToken,
              { token: segs[2] },
              ['GET'],
            ),
          );
        }
      }

      return finalize(
        Response.json({ error: 'api-route-not-found' }, { status: 404, headers: NO_STORE_HEADERS }),
      );
    }

    // 6. Non-API routes -> delegate to SPA/static fallback if configured
    if (options?.fallbackHandler) {
      return finalize(await options.fallbackHandler(request, pathname));
    }

    return finalize(
      Response.json({ error: 'not-found' }, { status: 404, headers: NO_STORE_HEADERS }),
    );
  };
}
