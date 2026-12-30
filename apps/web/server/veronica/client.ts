import { createHmac } from 'node:crypto';
import { resolveSignerFromEnv, signVeronicaV2Headers, type VeronicaSignerConfig } from './signer.ts';
import type { BoundTenantIdentity } from './identityBinding.ts';

export interface VeronicaUpstreamResult<T = unknown> {
  status: number;
  ok: boolean;
  data: T;
  headers: Headers;
}

export interface VeronicaRawUpstreamResult {
  status: number;
  ok: boolean;
  contentType: string;
  body: ArrayBuffer;
  headers: Headers;
}

export function getVeronicaBaseUrl(): string {
  const raw = process.env.VERONICA_API_BASE_URL?.trim() || 'http://127.0.0.1:8080';
  return raw.replace(/\/+$/, '');
}

function getSigner(): VeronicaSignerConfig {
  return resolveSignerFromEnv(process.env);
}

async function parseJsonSafe(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch {
    return { raw: text };
  }
}

export async function veronicaPublicFetch<T = unknown>(
  path: string,
  options?: { signal?: AbortSignal },
): Promise<VeronicaUpstreamResult<T>> {
  const url = `${getVeronicaBaseUrl()}${path}`;
  const res = await fetch(url, {
    method: 'GET',
    cache: 'no-store',
    signal: options?.signal,
  });
  return {
    status: res.status,
    ok: res.ok,
    data: (await parseJsonSafe(res)) as T,
    headers: res.headers,
  };
}

export async function veronicaTenantRequest<T = unknown>(
  identity: BoundTenantIdentity,
  method: string,
  subPathWithQuery: string,
  body?: unknown,
  options?: { signal?: AbortSignal; extraHeaders?: Record<string, string>; rawBodyText?: string },
): Promise<VeronicaUpstreamResult<T>> {
  const normalizedSub = subPathWithQuery.startsWith('/') ? subPathWithQuery : `/${subPathWithQuery}`;
  const upstreamPath = `/v1/tenants/${encodeURIComponent(identity.tenantId)}${normalizedSub}`;
  const rawBody =
    options?.rawBodyText !== undefined
      ? options.rawBodyText
      : body !== undefined && body !== null
        ? JSON.stringify(body)
        : '';
  const bodyBuf = Buffer.from(rawBody, 'utf8');

  const safeExtra: Record<string, string> = {};
  for (const [k, v] of Object.entries(options?.extraHeaders ?? {})) {
    const lk = k.trim().toLowerCase();
    if (lk === 'x-veronica-tenant-id' || lk === 'x-veronica-principal-id') continue;
    safeExtra[k] = String(v).trim();
  }
  const boundHeaders: Record<string, string> = {
    ...safeExtra,
    'X-Veronica-Tenant-Id': identity.tenantId,
    'X-Veronica-Principal-Id': identity.principalId,
  };
  if (rawBody) {
    boundHeaders['Content-Type'] = 'application/json; charset=utf-8';
  }
  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });

  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: 'application/json',
  };
  if (rawBody && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json; charset=utf-8';
  }

  const res = await fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method: method.toUpperCase(),
    headers,
    body: rawBody || undefined,
    cache: 'no-store',
    signal: options?.signal,
  });

  return {
    status: res.status,
    ok: res.ok,
    data: (await parseJsonSafe(res)) as T,
    headers: res.headers,
  };
}

export async function veronicaTenantRawRequest(
  identity: BoundTenantIdentity,
  method: string,
  subPathWithQuery: string,
  options?: { signal?: AbortSignal; accept?: string; extraHeaders?: Record<string, string> },
): Promise<VeronicaRawUpstreamResult> {
  const normalizedSub = subPathWithQuery.startsWith('/') ? subPathWithQuery : `/${subPathWithQuery}`;
  const upstreamPath = `/v1/tenants/${encodeURIComponent(identity.tenantId)}${normalizedSub}`;
  const bodyBuf = Buffer.alloc(0);

  const safeExtra: Record<string, string> = {};
  for (const [k, v] of Object.entries(options?.extraHeaders ?? {})) {
    const lk = k.trim().toLowerCase();
    if (lk === 'x-veronica-tenant-id' || lk === 'x-veronica-principal-id') continue;
    safeExtra[k] = String(v).trim();
  }
  const boundHeaders: Record<string, string> = {
    ...safeExtra,
    'X-Veronica-Tenant-Id': identity.tenantId,
    'X-Veronica-Principal-Id': identity.principalId,
  };
  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });

  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: options?.accept || 'image/png, image/webp, application/json',
  };

  const res = await fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method: method.toUpperCase(),
    headers,
    cache: 'no-store',
    signal: options?.signal,
  });

  return {
    status: res.status,
    ok: res.ok,
    contentType: (res.headers.get('content-type') || 'application/octet-stream').split(';')[0].trim().toLowerCase(),
    body: await res.arrayBuffer(),
    headers: res.headers,
  };
}

/**
 * Zero-buffer streaming proxy for HTTP Range video playback (`200 / 206 / 416`, `GET / HEAD`).
 * Never reads the entire video file into Node memory.
 */
export async function veronicaTenantStreamRequest(
  identity: BoundTenantIdentity,
  method: 'GET' | 'HEAD',
  subPathWithQuery: string,
  options?: {
    signal?: AbortSignal;
    range?: string | null;
    ifRange?: string | null;
    ifMatch?: string | null;
    ifNoneMatch?: string | null;
    accept?: string;
    extraHeaders?: Record<string, string>;
  },
): Promise<Response> {
  const normalizedSub = subPathWithQuery.startsWith('/') ? subPathWithQuery : `/${subPathWithQuery}`;
  const upstreamPath = `/v1/tenants/${encodeURIComponent(identity.tenantId)}${normalizedSub}`;
  const bodyBuf = Buffer.alloc(0);

  const safeExtra: Record<string, string> = {};
  for (const [k, v] of Object.entries(options?.extraHeaders ?? {})) {
    const lk = k.trim().toLowerCase();
    if (lk === 'x-veronica-tenant-id' || lk === 'x-veronica-principal-id') continue;
    safeExtra[k] = String(v).trim();
  }
  const boundHeaders: Record<string, string> = {
    ...safeExtra,
    'X-Veronica-Tenant-Id': identity.tenantId,
    'X-Veronica-Principal-Id': identity.principalId,
  };
  // Bind range & precondition headers BEFORE Sig v2 signing so intermediaries cannot tamper with them
  if (options?.range) boundHeaders.Range = options.range.trim();
  if (options?.ifRange) boundHeaders['If-Range'] = options.ifRange.trim();
  if (options?.ifMatch) boundHeaders['If-Match'] = options.ifMatch.trim();
  if (options?.ifNoneMatch) boundHeaders['If-None-Match'] = options.ifNoneMatch.trim();

  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });

  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: options?.accept || 'video/webm, application/octet-stream, application/json',
    'Accept-Encoding': 'identity',
  };

  return fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method,
    headers,
    cache: 'no-store',
    redirect: 'error',
    signal: options?.signal,
  });
}

export async function veronicaPlatformRequest<T = unknown>(
  actorPrincipalId: string,
  method: string,
  subPathWithQuery: string,
  body?: unknown,
  options?: { signal?: AbortSignal },
): Promise<VeronicaUpstreamResult<T>> {
  const normalizedSub = subPathWithQuery.startsWith('/') ? subPathWithQuery : `/${subPathWithQuery}`;
  const upstreamPath = `/v1/platform${normalizedSub}`;
  const rawBody = body !== undefined && body !== null ? JSON.stringify(body) : '';
  const bodyBuf = Buffer.from(rawBody, 'utf8');

  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders: {
      'X-Veronica-Principal-Id': actorPrincipalId,
    },
  });

  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: 'application/json',
  };
  if (rawBody) {
    headers['Content-Type'] = 'application/json; charset=utf-8';
  }

  const res = await fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method: method.toUpperCase(),
    headers,
    body: rawBody || undefined,
    cache: 'no-store',
    signal: options?.signal,
  });

  return {
    status: res.status,
    ok: res.ok,
    data: (await parseJsonSafe(res)) as T,
    headers: res.headers,
  };
}

export interface PublicShareVisitorContext {
  visitorTenantId?: string | null;
  visitorPrincipalId?: string | null;
  visitorSessionId?: string | null;
  passcodeVerified?: boolean;
  clientIp?: string | null;
  userAgent?: string | null;
}

export function buildPublicShareBoundHeaders(
  ctx: PublicShareVisitorContext | undefined,
  extra?: {
    range?: string | null;
    ifRange?: string | null;
    ifMatch?: string | null;
    ifNoneMatch?: string | null;
  },
): Record<string, string> {
  const bound: Record<string, string> = {
    'X-Veronica-Share-Access': 'public',
  };
  const vTenant = ctx?.visitorTenantId && ctx?.visitorPrincipalId ? ctx.visitorTenantId.trim() : '';
  const vPrincipal = ctx?.visitorTenantId && ctx?.visitorPrincipalId ? ctx.visitorPrincipalId.trim() : '';
  const vSession = ctx?.visitorSessionId ? ctx.visitorSessionId.trim() : '';
  const vClientIp = ctx?.clientIp ? ctx.clientIp.trim().slice(0, 128) : '';
  const vUserAgent = ctx?.userAgent
    ? ctx.userAgent.replace(/[\r\n\x00-\x1f\x7f]+/g, ' ').trim().slice(0, 120)
    : '';

  if (vTenant && vPrincipal) {
    bound['X-Veronica-Visitor-Tenant-Id'] = vTenant;
    bound['X-Veronica-Visitor-Principal-Id'] = vPrincipal;
  }
  if (vSession) {
    bound['X-Veronica-Visitor-Session-Id'] = vSession;
  }
  if (ctx?.passcodeVerified) {
    bound['X-Veronica-Share-Passcode-Verified'] = '1';
  }
  if (vClientIp) {
    bound['X-Veronica-Visitor-Client-Ip'] = vClientIp;
    const hmacSecret = process.env.VERONICA_INTERSERVICE_SECRET?.trim() ?? '';
    if (hmacSecret.length >= 16) {
      const canonical = `v1|${vTenant}|${vPrincipal}|${vSession}|${vClientIp}`;
      bound['X-Veronica-Share-Visitor-Sig'] = createHmac('sha256', Buffer.from(hmacSecret, 'utf8'))
        .update(Buffer.from(canonical, 'utf8'))
        .digest('hex');
    }
  }
  if (vUserAgent) {
    bound['X-Veronica-Visitor-User-Agent'] = vUserAgent;
  }
  if (extra?.range) bound.Range = extra.range.trim();
  if (extra?.ifRange) bound['If-Range'] = extra.ifRange.trim();
  if (extra?.ifMatch) bound['If-Match'] = extra.ifMatch.trim();
  if (extra?.ifNoneMatch) bound['If-None-Match'] = extra.ifNoneMatch.trim();
  return bound;
}

/**
 * Signed Sig v2 request for isolated `/v1/public/shares/<token>/...` JSON endpoints.
 * Decoupled from tenant caller headers; binds optional visitor identity and passcode state.
 */
export async function veronicaPublicShareRequest<T = unknown>(
  method: 'GET' | 'POST',
  token: string,
  subPathWithQuery: string,
  body?: unknown,
  options?: {
    signal?: AbortSignal;
    visitor?: PublicShareVisitorContext;
  },
): Promise<VeronicaUpstreamResult<T>> {
  const suffix = subPathWithQuery ? (subPathWithQuery.startsWith('/') || subPathWithQuery.startsWith('?') ? subPathWithQuery : `/${subPathWithQuery}`) : '';
  const upstreamPath = `/v1/public/shares/${encodeURIComponent(token)}${suffix}`;
  const rawBody = body !== undefined && body !== null ? JSON.stringify(body) : '';
  const bodyBuf = Buffer.from(rawBody, 'utf8');

  const boundHeaders = buildPublicShareBoundHeaders(options?.visitor);
  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });

  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: 'application/json',
  };
  if (rawBody) {
    headers['Content-Type'] = 'application/json; charset=utf-8';
  }

  const res = await fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method,
    headers,
    body: rawBody || undefined,
    cache: 'no-store',
    redirect: 'error',
    signal: options?.signal,
  });

  return {
    status: res.status,
    ok: res.ok,
    data: (await parseJsonSafe(res)) as T,
    headers: res.headers,
  };
}

/**
 * Zero-buffer Sig v2 streaming proxy for `/v1/public/shares/<token>/items/...` resources.
 */
export async function veronicaPublicShareStreamRequest(
  method: 'GET' | 'HEAD',
  token: string,
  subPathWithQuery: string,
  options?: {
    signal?: AbortSignal;
    visitor?: PublicShareVisitorContext;
    range?: string | null;
    ifRange?: string | null;
    ifMatch?: string | null;
    ifNoneMatch?: string | null;
    accept?: string;
  },
): Promise<Response> {
  const suffix = subPathWithQuery.startsWith('/') ? subPathWithQuery : `/${subPathWithQuery}`;
  const upstreamPath = `/v1/public/shares/${encodeURIComponent(token)}${suffix}`;
  const bodyBuf = Buffer.alloc(0);

  const boundHeaders = buildPublicShareBoundHeaders(options?.visitor, {
    range: options?.range,
    ifRange: options?.ifRange,
    ifMatch: options?.ifMatch,
    ifNoneMatch: options?.ifNoneMatch,
  });
  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });

  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: options?.accept || '*/*',
    'Accept-Encoding': 'identity',
  };

  return fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method,
    headers,
    cache: 'no-store',
    redirect: 'error',
    signal: options?.signal,
  });
}

/**
 * Sig v2 binary POST proxy (used for governed multi-artifact ZIP downloads).
 */
export async function veronicaTenantBinaryPostRequest(
  identity: BoundTenantIdentity,
  subPathWithQuery: string,
  body: unknown,
  options?: { signal?: AbortSignal; accept?: string; extraHeaders?: Record<string, string>; rawBodyText?: string },
): Promise<Response> {
  const normalizedSub = subPathWithQuery.startsWith('/') ? subPathWithQuery : `/${subPathWithQuery}`;
  const upstreamPath = `/v1/tenants/${encodeURIComponent(identity.tenantId)}${normalizedSub}`;
  const rawBody =
    options?.rawBodyText !== undefined
      ? options.rawBodyText
      : body !== undefined && body !== null
        ? JSON.stringify(body)
        : '{}';
  const bodyBuf = Buffer.from(rawBody, 'utf8');

  const safeExtra: Record<string, string> = {};
  for (const [k, v] of Object.entries(options?.extraHeaders ?? {})) {
    const lk = k.trim().toLowerCase();
    if (lk === 'x-veronica-tenant-id' || lk === 'x-veronica-principal-id') continue;
    safeExtra[k] = String(v).trim();
  }
  const boundHeaders: Record<string, string> = {
    ...safeExtra,
    'X-Veronica-Tenant-Id': identity.tenantId,
    'X-Veronica-Principal-Id': identity.principalId,
    'Content-Type': 'application/json; charset=utf-8',
  };
  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method: 'POST',
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });
  const headers: Record<string, string> = {
    ...signedHeaders,
    'Content-Type': 'application/json; charset=utf-8',
    Accept: options?.accept || 'application/zip, application/json',
    'Accept-Encoding': 'identity',
  };
  return fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method: 'POST',
    headers,
    body: rawBody,
    cache: 'no-store',
    redirect: 'error',
    signal: options?.signal,
  });
}

/**
 * Signed Sig v2 request for isolated `/v1/public/handoff/...` JSON endpoints (`auth_tier = 'public_handoff'`).
 */
export async function veronicaPublicHandoffRequest<T = unknown>(
  method: 'GET' | 'POST',
  token: string,
  subPath: '' | '/prepare' = '',
  options?: { signal?: AbortSignal },
): Promise<VeronicaUpstreamResult<T>> {
  const upstreamPath = `/v1/public/handoff/${encodeURIComponent(token)}${subPath}`;
  const rawBody = method === 'POST' ? '{}' : '';
  const bodyBuf = Buffer.from(rawBody, 'utf8');
  const boundHeaders: Record<string, string> = {
    'X-Veronica-Handoff-Access': 'public',
  };
  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });
  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: 'application/json',
  };
  if (rawBody) {
    headers['Content-Type'] = 'application/json; charset=utf-8';
  }
  const res = await fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method,
    headers,
    body: rawBody || undefined,
    cache: 'no-store',
    redirect: 'error',
    signal: options?.signal,
  });
  return {
    status: res.status,
    ok: res.ok,
    data: (await parseJsonSafe(res)) as T,
    headers: res.headers,
  };
}

/**
 * Signed Sig v2 media stream proxy for `/v1/public/handoff/media/<cap>/<filename>`.
 */
export async function veronicaPublicHandoffMediaStream(
  method: 'GET' | 'HEAD',
  cap: string,
  filename: string,
  options?: { signal?: AbortSignal; range?: string | null },
): Promise<Response> {
  const upstreamPath = `/v1/public/handoff/media/${encodeURIComponent(cap)}/${encodeURIComponent(filename)}`;
  const bodyBuf = Buffer.alloc(0);
  const boundHeaders: Record<string, string> = {
    'X-Veronica-Handoff-Access': 'public',
  };
  if (options?.range) {
    boundHeaders.Range = options.range.trim();
  }
  const signedHeaders = signVeronicaV2Headers(getSigner(), {
    method,
    path: upstreamPath,
    body: bodyBuf,
    boundHeaders,
  });
  const headers: Record<string, string> = {
    ...signedHeaders,
    Accept: 'image/png, image/jpeg, application/json',
    'Accept-Encoding': 'identity',
  };
  return fetch(`${getVeronicaBaseUrl()}${upstreamPath}`, {
    method,
    headers,
    cache: 'no-store',
    redirect: 'error',
    signal: options?.signal,
  });
}
