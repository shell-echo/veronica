import { createHmac } from 'node:crypto';
import { readSessionFromRequest } from '../../../auth/session.ts';
import {
  DEVELOPER_SDK_SURFACES,
  SSE_STREAM_EVENTS,
  filterOpenApiSchemaByScope,
  resolveBffApiRoutes,
  type DevOpenApiResponse,
  type OpenApiScope,
} from '../../../standalone/bffApiCatalog.ts';
import { resolveConnectorChannelConfig } from '../../../standalone/connectorChannel.ts';
import { isPlatformApiEnabled } from '../../../standalone/runtimeConfig.ts';
import { getVeronicaBaseUrl } from '../../../veronica/client.ts';
import { resolveSignerFromEnv, signVeronicaV2Headers } from '../../../veronica/signer.ts';

const UPSTREAM_TIMEOUT_MS = 5000;
const NO_STORE_HEADERS = {
  'Cache-Control': 'no-store, private',
  'X-Content-Type-Options': 'nosniff',
};

export interface DevOpenApiRouteOptions {
  /** Override environment lookup (defaults to `process.env`). */
  env?: Record<string, string | undefined>;
  /** Explicit platform API gate override (defaults to `isPlatformApiEnabled(env)`). */
  platformApiEnabled?: boolean;
  /** Explicit connector channel enabled flag (defaults to `resolveConnectorChannelConfig({ env }).enabled`). */
  connectorChannelEnabled?: boolean;
  /** Upstream fetch timeout in ms (defaults to 5000 ms). */
  upstreamTimeoutMs?: number;
  /** Optional fetch implementation override for unit tests. */
  fetchImpl?: typeof fetch;
}

function resolveSessionSecretOverride(
  env: Record<string, string | undefined>,
): Buffer | undefined {
  if (env === process.env) return undefined;
  const raw = env.STUDIO_SESSION_SECRET?.trim() || env.VERONICA_INTERSERVICE_SECRET?.trim();
  if (!raw || raw.length < 16) return undefined;
  return createHmac('sha256', Buffer.from('veronica-studio-session-key-v1', 'utf8'))
    .update(Buffer.from(raw, 'utf8'))
    .digest();
}

function resolveUpstreamBaseUrl(env: Record<string, string | undefined>): string {
  const configured = env.VERONICA_API_BASE_URL?.trim();
  if (configured) return configured.replace(/\/+$/, '');
  return getVeronicaBaseUrl();
}

function resolveUpstreamSigner(env: Record<string, string | undefined>) {
  try {
    return resolveSignerFromEnv(env);
  } catch {
    if (env !== process.env) {
      return resolveSignerFromEnv(process.env);
    }
    throw new Error('veronica-signer-unconfigured');
  }
}

function buildBoundedSignal(
  requestSignal: AbortSignal | undefined,
  timeoutMs: number,
): AbortSignal {
  const timeoutSignal = AbortSignal.timeout(timeoutMs);
  if (!requestSignal) return timeoutSignal;
  return AbortSignal.any([requestSignal, timeoutSignal]);
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/**
 * Verify live platform RBAC permissions via Sig v2 `GET /v1/platform/whoami`.
 * Strictly fail-closed: any missing signer, network error, non-200 status, or empty
 * permissions array returns `false`.
 */
async function verifyLivePlatformAdmin(params: {
  baseUrl: string;
  principalId: string;
  env: Record<string, string | undefined>;
  fetchFn: typeof fetch;
  signal: AbortSignal;
}): Promise<boolean> {
  try {
    const signer = resolveUpstreamSigner(params.env);
    const signedHeaders = signVeronicaV2Headers(signer, {
      method: 'GET',
      path: '/v1/platform/whoami',
      body: Buffer.alloc(0),
      boundHeaders: {
        'X-Veronica-Principal-Id': params.principalId,
      },
    });
    const res = await params.fetchFn(`${params.baseUrl}/v1/platform/whoami`, {
      method: 'GET',
      headers: {
        ...signedHeaders,
        Accept: 'application/json',
      },
      cache: 'no-store',
      redirect: 'error',
      signal: params.signal,
    });
    if (!res.ok) return false;
    const data = (await res.json()) as unknown;
    if (!isPlainRecord(data)) return false;
    const perms = data.permissions;
    return Array.isArray(perms) && perms.some((p) => typeof p === 'string' && p.trim().length > 0);
  } catch {
    return false;
  }
}

/**
 * Fetch zero-PII public upstream `GET /openapi.json` without forwarding any secrets or cookies.
 */
async function fetchUpstreamOpenApi(params: {
  baseUrl: string;
  fetchFn: typeof fetch;
  signal: AbortSignal;
}): Promise<Record<string, unknown> | null> {
  try {
    const res = await params.fetchFn(`${params.baseUrl}/openapi.json`, {
      method: 'GET',
      headers: {
        Accept: 'application/json',
      },
      cache: 'no-store',
      redirect: 'error',
      signal: params.signal,
    });
    if (!res.ok) return null;
    const parsed = (await res.json()) as unknown;
    return isPlainRecord(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

/**
 * Authenticated `GET /api/dev/openapi` handler with fail-closed scope enforcement.
 *
 * - Rejects unauthenticated callers with `401`.
 * - Query param `?scope=tenant|platform|all` (defaults to `all` for authorized platform admins
 *   when `platformApiEnabled` is `true`, else `tenant`).
 * - Defense-in-depth fail-closed: forces `effective_scope = 'tenant'` whenever
 *   `!platformApiEnabled` OR caller does not hold live platform RBAC permissions,
 *   guaranteeing `/v1/platform/*` paths and schemas never leak to non-platform callers.
 */
export async function handleDevOpenApiRequest(
  request: Request,
  options?: DevOpenApiRouteOptions,
): Promise<Response> {
  const env = options?.env ?? process.env;
  const secretOverride = resolveSessionSecretOverride(env);
  const session = readSessionFromRequest(request, secretOverride);
  if (!session) {
    return Response.json(
      { error: 'studio-unauthenticated' },
      { status: 401, headers: NO_STORE_HEADERS },
    );
  }

  const platformApiEnabled =
    options?.platformApiEnabled !== undefined
      ? Boolean(options.platformApiEnabled)
      : isPlatformApiEnabled(env);
  const connectorChannelEnabled =
    options?.connectorChannelEnabled !== undefined
      ? Boolean(options.connectorChannelEnabled)
      : resolveConnectorChannelConfig({ env }).enabled;

  const url = new URL(request.url);
  const allScopeParams = url.searchParams.getAll('scope');
  const rawScope = allScopeParams.length === 1 ? allScopeParams[0].trim().toLowerCase() : '';
  const hasDuplicateScopeParam = allScopeParams.length > 1;
  const wantsPlatformScope =
    !hasDuplicateScopeParam && (rawScope === '' || rawScope === 'all' || rawScope === 'platform');

  const baseUrl = resolveUpstreamBaseUrl(env);
  const timeoutMs =
    typeof options?.upstreamTimeoutMs === 'number' && options.upstreamTimeoutMs > 0
      ? options.upstreamTimeoutMs
      : UPSTREAM_TIMEOUT_MS;
  const fetchFn = options?.fetchImpl ?? fetch;

  const openApiSignal = buildBoundedSignal(request.signal, timeoutMs);
  const shouldCheckPlatformAdmin = platformApiEnabled && wantsPlatformScope;

  const [rawOpenApi, isPlatformAdmin] = await Promise.all([
    fetchUpstreamOpenApi({
      baseUrl,
      fetchFn,
      signal: openApiSignal,
    }),
    shouldCheckPlatformAdmin
      ? verifyLivePlatformAdmin({
          baseUrl,
          principalId: session.principalId,
          env,
          fetchFn,
          signal: buildBoundedSignal(request.signal, timeoutMs),
        })
      : Promise.resolve(false),
  ]);

  if (!rawOpenApi) {
    return Response.json(
      { error: 'veronica-openapi-upstream-unavailable' },
      { status: 502, headers: NO_STORE_HEADERS },
    );
  }

  // Fail-closed defense-in-depth: never expose platform scope unless BOTH gate & live RBAC pass
  const effectiveScope: OpenApiScope =
    platformApiEnabled && wantsPlatformScope && isPlatformAdmin ? 'platform' : 'tenant';

  const payload: DevOpenApiResponse = {
    effective_scope: effectiveScope,
    platform_api_enabled: platformApiEnabled,
    connector_channel_enabled: connectorChannelEnabled,
    backend_openapi: filterOpenApiSchemaByScope(rawOpenApi, effectiveScope),
    bff_routes: resolveBffApiRoutes({
      platformApiEnabled,
      connectorChannelEnabled,
    }),
    sse_events: SSE_STREAM_EVENTS,
    developer_surfaces: DEVELOPER_SDK_SURFACES,
  };

  return Response.json(payload, {
    status: 200,
    headers: NO_STORE_HEADERS,
  });
}

export async function GET(request: Request): Promise<Response> {
  return handleDevOpenApiRequest(request);
}
