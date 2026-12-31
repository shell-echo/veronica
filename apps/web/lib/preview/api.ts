/**
 * Unified Preview, Edit, Policy & Governed Storage API client.
 *
 * Talks exclusively to Studio same-origin BFF (`/api/tenant/...`).
 * Never touches external storage URLs or credentials directly.
 */

import { apiJson } from '@/lib/studioApi';
import {
  parseOfficeSessionResponse,
  parsePresentationScene,
  parsePreviewDescriptor,
  type AnnotationAnchorKind,
  type AnnotationState,
  type DocumentAnnotationRecord,
  type EditResult,
  type OfficeEditModelResponse,
  type OfficeEngineConfigData,
  type OfficePatchReceipt,
  type OfficeSessionInfo,
  type OfficeSessionMode,
  type PresentationScenePayload,
  type PreviewDescriptor,
  type PreviewJobDescriptor,
  type PreviewSource,
  type SaveMode,
  type StorageConnectionRecord,
  type TenantPreviewPolicyData,
} from './contract';
import {
  parsePublicShareView,
  type PublicShareView,
  type ShareGrantSummary,
  type ShareVisibility,
} from './shareContract';

export interface SheetPagePayload {
  sheet_name: string;
  headers: string[];
  rows: Array<Array<{ type: string; value: unknown; display: string }>>;
  total_rows: number;
  total_rows_exact?: boolean;
  has_more?: boolean;
  record_too_large?: boolean;
  offset: number;
  next_offset?: number;
  limit: number;
  truncated: boolean;
  has_formulas: boolean;
}

export interface TextWindowPayload {
  schema_version: number;
  mode: 'head' | 'tail' | 'window';
  start_byte: number;
  end_byte: number;
  total_bytes: number;
  prev_offset: number;
  next_offset: number;
  bof: boolean;
  eof: boolean;
  text: string;
  truncated_line: boolean;
  etag: string;
  structure_validated?: boolean | null;
}

export interface SearchMatchItem {
  byte_offset: number;
  byte_length: number;
  snippet: string;
}

export interface SearchTextPayload {
  schema_version: number;
  matches: SearchMatchItem[];
  start_offset: number;
  next_offset: number;
  scanned_bytes: number;
  total_bytes: number;
  case_sensitive: boolean;
  eof: boolean;
  etag: string;
}

export interface PreviewPolicyResponse {
  schema_version: number;
  tenant_id: string;
  app_id: string | null;
  can_manage: boolean;
  source: 'app_override' | 'tenant_default' | 'system_default';
  scope_version: number;
  inherited: boolean;
  effective: TenantPreviewPolicyData;
  tenant_policy?: {
    version: number;
    updated_by?: string;
    updated_at?: number;
    reason?: string;
  } | null;
  app_policy?: {
    version: number;
    inherited: boolean;
    updated_by?: string;
    updated_at?: number;
    reason?: string;
  } | null;
}

export interface StorageBrowseEntry {
  name: string;
  path: string;
  bucket?: string;
  is_dir: boolean;
  size: number;
  version_token?: string;
}

export function generateIdempotencyKey(prefix = 'pedit'): string {
  const rand =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID().replace(/-/g, '')
      : `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 12)}`;
  return `${prefix}_${rand}`;
}

const MAX_PREVIEW_DESCRIPTOR_CACHE = 48;
const PREVIEW_DESCRIPTOR_CACHE_TTL_MS = 120_000;
const previewDescriptorCache = new Map<string, { descriptor: PreviewDescriptor; expiresAt: number }>();

export function buildPreviewDescriptorCacheKey(source: PreviewSource, appId?: string): string {
  return `${appId ?? ''}:${JSON.stringify(source)}`;
}

export function getCachedPreviewDescriptor(
  source: PreviewSource,
  appId?: string,
): PreviewDescriptor | null {
  const key = buildPreviewDescriptorCacheKey(source, appId);
  const hit = previewDescriptorCache.get(key);
  if (!hit) return null;
  if (Date.now() > hit.expiresAt) {
    previewDescriptorCache.delete(key);
    return null;
  }
  return hit.descriptor;
}

export function setCachedPreviewDescriptor(
  source: PreviewSource,
  descriptor: PreviewDescriptor,
  appId?: string,
): void {
  const key = buildPreviewDescriptorCacheKey(source, appId);
  previewDescriptorCache.delete(key);
  previewDescriptorCache.set(key, {
    descriptor,
    expiresAt: Date.now() + PREVIEW_DESCRIPTOR_CACHE_TTL_MS,
  });
  while (previewDescriptorCache.size > MAX_PREVIEW_DESCRIPTOR_CACHE) {
    const oldest = previewDescriptorCache.keys().next().value;
    if (oldest !== undefined) previewDescriptorCache.delete(oldest);
    else break;
  }
}

export function invalidatePreviewDescriptorCache(source?: PreviewSource, appId?: string): void {
  if (!source) {
    previewDescriptorCache.clear();
    return;
  }
  previewDescriptorCache.delete(buildPreviewDescriptorCacheKey(source, appId));
}

export { isSamePreviewContent } from './contract';

export async function resolvePreviewDescriptor(
  source: PreviewSource,
  options?: { csrfToken?: string; appId?: string; asyncConversion?: boolean; signal?: AbortSignal },
): Promise<{ ok: true; descriptor: PreviewDescriptor } | { ok: false; status: number; error: string }> {
  const res = await apiJson<unknown>('/api/tenant/preview/resolve', {
    method: 'POST',
    csrfToken: options?.csrfToken,
    signal: options?.signal,
    body: {
      source,
      ...(options?.appId ? { app_id: options.appId } : {}),
      ...(options?.asyncConversion === true ? { async: true } : {}),
    },
  });
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `preview-resolve-${res.status}` };
  }
  try {
    const descriptor = parsePreviewDescriptor(res.data);
    if (!descriptor.job || descriptor.job.state === 'completed') {
      setCachedPreviewDescriptor(source, descriptor, options?.appId);
    }
    return { ok: true, descriptor };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      error: err instanceof Error ? err.message : 'preview-descriptor-invalid',
    };
  }
}

/** Poll an asynchronous preview conversion job (deliberately omits AbortSignal; caller guards stale responses). */
export async function getPreviewJob(
  jobId: string,
): Promise<{ ok: true; job: PreviewJobDescriptor } | { ok: false; status: number; error: string }> {
  const res = await apiJson<PreviewJobDescriptor>(
    `/api/tenant/preview/jobs/${encodeURIComponent(jobId)}`,
    { method: 'GET' },
  );
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `preview-job-${res.status}` };
  }
  return { ok: true, job: res.data };
}

/** Cancel an in-flight asynchronous preview conversion job (deliberately omits AbortSignal). */
export async function cancelPreviewJob(
  jobId: string,
  options?: { csrfToken?: string },
): Promise<{ ok: true; job: PreviewJobDescriptor } | { ok: false; status: number; error: string }> {
  const res = await apiJson<PreviewJobDescriptor>(
    `/api/tenant/preview/jobs/${encodeURIComponent(jobId)}/cancel`,
    { method: 'POST', csrfToken: options?.csrfToken, body: {} },
  );
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `preview-job-cancel-${res.status}` };
  }
  return { ok: true, job: res.data };
}

export async function fetchPreviewSheetByUrl(
  sheetUrl: string,
  options?: { offset?: number; limit?: number; signal?: AbortSignal },
) {
  const qs = new URLSearchParams();
  if (options?.offset !== undefined) qs.set('offset', String(options.offset));
  if (options?.limit !== undefined) qs.set('limit', String(options.limit));
  const sep = sheetUrl.includes('?') ? '&' : '?';
  const target = qs.toString() ? `${sheetUrl}${sep}${qs.toString()}` : sheetUrl;
  return apiJson<SheetPagePayload>(target, { signal: options?.signal });
}

export async function fetchPreviewSheet(
  descriptorId: string,
  sheetIndex: number,
  options?: { offset?: number; limit?: number; signal?: AbortSignal },
) {
  return fetchPreviewSheetByUrl(
    `/api/tenant/preview/descriptors/${encodeURIComponent(descriptorId)}/sheets/${sheetIndex}`,
    options,
  );
}

export async function fetchPreviewDescriptor(
  descriptorId: string,
  options?: { signal?: AbortSignal },
): Promise<{ ok: true; descriptor: PreviewDescriptor } | { ok: false; status: number; error: string }> {
  const res = await apiJson<unknown>(
    `/api/tenant/preview/descriptors/${encodeURIComponent(descriptorId)}`,
    { method: 'GET', signal: options?.signal },
  );
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `preview-fetch-${res.status}` };
  }
  try {
    return { ok: true, descriptor: parsePreviewDescriptor(res.data) };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      error: err instanceof Error ? err.message : 'preview-descriptor-contract-error',
    };
  }
}

export async function createOfficeSession(
  sessionUrl: string,
  mode: OfficeSessionMode,
  options?: { csrfToken?: string; signal?: AbortSignal; theme?: 'dark' | 'light'; uiMode?: 'compact' | 'tabbed' },
): Promise<{ ok: true; data: OfficeSessionInfo; status: number } | { ok: false; status: number; error: string }> {
  const res = await apiJson<unknown>(sessionUrl, {
    method: 'POST',
    csrfToken: options?.csrfToken,
    signal: options?.signal,
    body: {
      mode,
      ...(options?.theme ? { theme: options.theme } : {}),
      ...(options?.uiMode ? { ui_mode: options.uiMode } : {}),
    },
  });
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `office-session-${res.status}` };
  }
  try {
    return { ok: true, status: res.status, data: parseOfficeSessionResponse(res.data) };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      error: err instanceof Error ? err.message : 'office-session-contract-invalid',
    };
  }
}

export async function fetchOfficeEditModel(
  modelUrl: string,
): Promise<{ ok: true; data: OfficeEditModelResponse } | { ok: false; status: number; error: string }> {
  const res = await apiJson<OfficeEditModelResponse>(modelUrl, { method: 'GET' });
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `office-edit-model-${res.status}` };
  }
  return { ok: true, data: res.data };
}

/** Fetch interactive PPTX presentation scene (deliberately omits AbortSignal; caller guards stale responses). */
export async function fetchPresentationScene(
  sceneUrl: string,
): Promise<{ ok: true; scene: PresentationScenePayload } | { ok: false; status: number; error: string }> {
  const res = await apiJson<unknown>(sceneUrl, { method: 'GET' });
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `presentation-scene-${res.status}` };
  }
  try {
    return { ok: true, scene: parsePresentationScene(res.data) };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      error: err instanceof Error ? err.message : 'presentation-scene-contract-invalid',
    };
  }
}

export async function submitOfficeStructuredPatch(params: {
  patchUrl: string;
  operations: Array<Record<string, unknown>>;
  saveMode: SaveMode;
  expectedVersionToken: string;
  ifMatch?: string;
  idempotencyKey?: string;
  targetFilename?: string;
  csrfToken?: string;
}): Promise<
  | { ok: true; receipt: OfficePatchReceipt }
  | { ok: false; status: number; error: string; conflict: boolean }
> {
  const idemKey = params.idempotencyKey || generateIdempotencyKey('opatch');
  const headers: Record<string, string> = {
    'X-Veronica-Idempotency-Key': idemKey,
  };
  if (params.ifMatch) {
    headers['If-Match'] = params.ifMatch;
  }
  const res = await apiJson<OfficePatchReceipt>(params.patchUrl, {
    method: 'POST',
    csrfToken: params.csrfToken,
    headers,
    body: {
      save_mode: params.saveMode,
      expected_version_token: params.expectedVersionToken,
      idempotency_key: idemKey,
      operations: params.operations,
      ...(params.targetFilename ? { target_filename: params.targetFilename } : {}),
    },
  });
  if (!res.ok) {
    return {
      ok: false,
      status: res.status,
      error: res.error || `office-patch-${res.status}`,
      conflict: res.status === 409 || res.status === 412,
    };
  }
  return { ok: true, receipt: res.data };
}

export async function probeOfficeEngine(
  payload: { app_id?: string; office_engine?: Partial<OfficeEngineConfigData> },
  options?: { csrfToken?: string; signal?: AbortSignal },
) {
  return apiJson<{
    ok: boolean;
    provider: string;
    status_code?: number;
    endpoint_url?: string;
    discovery_valid?: boolean;
    worker_capability_mode?: string;
    detail?: string;
    error?: string;
  }>('/api/tenant/preview/office-engine/probe', {
    method: 'POST',
    csrfToken: options?.csrfToken,
    signal: options?.signal,
    body: payload,
  });
}

export async function fetchPreviewPageText(
  pagesUrlTemplate: string,
  page: number,
  options?: { signal?: AbortSignal },
) {
  const base = pagesUrlTemplate.replace('{page}', String(page));
  const sep = base.includes('?') ? '&' : '?';
  return apiJson<{ page: number; title?: string; text?: string; notes?: string; truncated?: boolean }>(
    `${base}${sep}format=text`,
    { method: 'GET', signal: options?.signal },
  );
}

export async function savePreviewEdit(params: {
  descriptorId: string;
  saveMode: SaveMode;
  contentUtf8: string;
  expectedVersionToken?: string | null;
  targetSource?: PreviewSource | null;
  idempotencyKey?: string;
  csrfToken?: string;
  title?: string;
  description?: string;
  reason?: string;
}): Promise<
  | { ok: true; result: EditResult & { descriptor?: PreviewDescriptor } }
  | { ok: false; status: number; error: string; conflict: boolean; currentVersionToken?: string }
> {
  const isSaveAs = params.saveMode !== 'in_place_overwrite';
  const endpoint = isSaveAs
    ? `/api/tenant/preview/descriptors/${encodeURIComponent(params.descriptorId)}/save-as`
    : `/api/tenant/preview/descriptors/${encodeURIComponent(params.descriptorId)}/edit`;
  const idemKey = params.idempotencyKey || generateIdempotencyKey();

  // P1-12: Send business baseline version token in JSON body (never masquerade non-ETag token as HTTP If-Match)
  const res = await apiJson<EditResult & { descriptor?: unknown; current_version_token?: string }>(endpoint, {
    method: isSaveAs ? 'POST' : 'PUT',
    csrfToken: params.csrfToken,
    headers: {
      'X-Veronica-Idempotency-Key': idemKey,
    },
    body: {
      schema_version: 1,
      save_mode: params.saveMode,
      content_utf8: params.contentUtf8,
      idempotency_key: idemKey,
      ...(params.expectedVersionToken ? { expected_version_token: params.expectedVersionToken } : {}),
      ...(params.targetSource ? { target_source: params.targetSource } : {}),
      ...(params.title ? { title: params.title } : {}),
      ...(params.description ? { description: params.description } : {}),
      ...(params.reason ? { reason: params.reason } : {}),
    },
  });

  if (!res.ok) {
    const conflict = res.status === 409 || res.status === 412;
    return {
      ok: false,
      status: res.status,
      error: res.error || `preview-save-${res.status}`,
      conflict,
      currentVersionToken: (res.data as { current_version_token?: string } | undefined)?.current_version_token,
    };
  }

  let parsedDesc: PreviewDescriptor | undefined;
  let refreshStatus = res.data.preview_refresh_status;
  let refreshErr = res.data.preview_error;
  if (res.data.descriptor) {
    try {
      parsedDesc = parsePreviewDescriptor(res.data.descriptor);
    } catch (err) {
      parsedDesc = undefined;
      refreshStatus = 'unavailable';
      refreshErr = err instanceof Error ? err.message : 'preview-descriptor-invalid';
    }
  }
  return {
    ok: true,
    result: {
      ...res.data,
      preview_refresh_status: refreshStatus,
      preview_error: refreshErr,
      descriptor: parsedDesc,
    },
  };
}

export async function listStorageConnections(includeArchived = false) {
  return apiJson<{
    items: StorageConnectionRecord[];
    can_manage: boolean;
    secrets: Array<{ logical_secret_id: string; service_identity: string; purpose: string; auth_mode: string }>;
  }>(`/api/tenant/storage/connections${includeArchived ? '?include_archived=1' : ''}`);
}

export async function browseStorageConnection(
  connectionId: string,
  options?: { bucket?: string; prefix?: string; signal?: AbortSignal },
) {
  const qs = new URLSearchParams();
  if (options?.bucket) qs.set('bucket', options.bucket);
  if (options?.prefix) qs.set('prefix', options.prefix);
  const query = qs.toString() ? `?${qs.toString()}` : '';
  return apiJson<{
    connection_id: string;
    backend_kind: 'object_storage' | 'cloud_fs';
    bucket?: string | null;
    prefix: string;
    entries: StorageBrowseEntry[];
  }>(`/api/tenant/storage/connections/${encodeURIComponent(connectionId)}/browse${query}`, {
    signal: options?.signal,
  });
}

// ── Governed Task & Artifact Sharing API ──────────────────────────────────────

export interface CreateSharePayload {
  session_id: string;
  title: string;
  description?: string;
  visibility: ShareVisibility;
  items: PreviewSource[];
  expires_in_seconds?: number;
  allow_download?: boolean;
  include_sanitized_transcript?: boolean;
  passcode?: string;
  allowed_principals?: string[];
  max_views?: number | null;
  app_id?: string;
}

export async function createPreviewShare(
  payload: CreateSharePayload,
  options?: { csrfToken?: string; signal?: AbortSignal },
) {
  return apiJson<ShareGrantSummary>('/api/tenant/preview/shares', {
    method: 'POST',
    csrfToken: options?.csrfToken,
    signal: options?.signal,
    body: {
      schema_version: 1,
      ...payload,
    },
  });
}

export async function listPreviewShares(options?: { sessionId?: string; limit?: number; signal?: AbortSignal }) {
  const qs = new URLSearchParams();
  if (options?.sessionId) qs.set('session_id', options.sessionId);
  if (options?.limit) qs.set('limit', String(options.limit));
  const query = qs.toString() ? `?${qs.toString()}` : '';
  return apiJson<{ items: ShareGrantSummary[] }>(`/api/tenant/preview/shares${query}`, {
    signal: options?.signal,
  });
}

export async function revokePreviewShare(
  shareId: string,
  options?: { reason?: string; csrfToken?: string; signal?: AbortSignal },
) {
  return apiJson<{ ok: boolean; share_id: string; state: string }>(
    `/api/tenant/preview/shares/${encodeURIComponent(shareId)}/revoke`,
    {
      method: 'POST',
      csrfToken: options?.csrfToken,
      signal: options?.signal,
      body: { reason: options?.reason || 'owner-revoked' },
    },
  );
}

export async function fetchPublicShareView(
  token: string,
  options?: { signal?: AbortSignal },
): Promise<{ ok: true; view: PublicShareView } | { ok: false; status: number; error: string }> {
  const res = await apiJson<unknown>(`/api/share/${encodeURIComponent(token)}`, {
    method: 'GET',
    signal: options?.signal,
  });
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `share-${res.status}` };
  }
  try {
    return { ok: true, view: parsePublicShareView(res.data) };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      error: err instanceof Error ? err.message : 'share-view-invalid',
    };
  }
}

export async function unlockPublicShare(
  token: string,
  passcode: string,
  options?: { signal?: AbortSignal },
) {
  return apiJson<{ ok: boolean; share_id: string; unlocked: boolean }>(
    `/api/share/${encodeURIComponent(token)}/unlock`,
    {
      method: 'POST',
      signal: options?.signal,
      body: { passcode },
    },
  );
}

export async function fetchSharedItemDescriptor(
  token: string,
  itemId: string,
  options?: { signal?: AbortSignal },
): Promise<{ ok: true; descriptor: PreviewDescriptor } | { ok: false; status: number; error: string }> {
  const res = await apiJson<unknown>(
    `/api/share/${encodeURIComponent(token)}/items/${encodeURIComponent(itemId)}/descriptor`,
    { method: 'GET', signal: options?.signal },
  );
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `share-item-${res.status}` };
  }
  try {
    return { ok: true, descriptor: parsePreviewDescriptor(res.data) };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      error: err instanceof Error ? err.message : 'share-descriptor-invalid',
    };
  }
}

/** Short request helper: deliberately omits AbortSignal; caller guards stale responses. */
export async function fetchTextWindow(
  windowUrl: string,
  params: { mode?: 'head' | 'tail' | 'window'; offset?: number; limit?: number },
) {
  const qs = new URLSearchParams();
  if (params.mode) qs.set('mode', params.mode);
  if (params.offset !== undefined) qs.set('offset', String(Math.max(0, Math.floor(params.offset))));
  if (params.limit !== undefined) qs.set('limit', String(Math.max(1024, Math.min(262144, Math.floor(params.limit)))));
  const sep = windowUrl.includes('?') ? '&' : '?';
  return apiJson<TextWindowPayload>(`${windowUrl}${sep}${qs.toString()}`, { method: 'GET' });
}

/** Bounded streaming literal search (POST body keeps query strings out of URL logs). */
export async function searchTextByUrl(
  searchUrl: string,
  payload: {
    query: string;
    offset?: number;
    case_sensitive?: boolean;
    max_matches?: number;
    scan_budget_bytes?: number;
  },
  csrfToken?: string,
) {
  return apiJson<SearchTextPayload>(searchUrl, {
    method: 'POST',
    csrfToken,
    body: {
      query: payload.query,
      offset: Math.max(0, Math.floor(payload.offset ?? 0)),
      case_sensitive: payload.case_sensitive ?? true,
      max_matches: payload.max_matches ?? 50,
      scan_budget_bytes: payload.scan_budget_bytes ?? 16 * 1024 * 1024,
    },
  });
}

/** Fetch full authorized editable UTF-8 text source (for files between inline 2 MiB and edit cap 4 MiB). */
export async function fetchEditSourceText(
  editSourceUrl: string,
): Promise<{ ok: true; text: string; versionToken?: string } | { ok: false; error: string }> {
  try {
    const res = await fetch(editSourceUrl, { method: 'GET', credentials: 'same-origin', cache: 'no-store' });
    if (!res.ok) return { ok: false, error: `edit-source-${res.status}` };
    const text = await res.text();
    const versionToken = res.headers.get('x-veronica-version-token') ?? undefined;
    return { ok: true, text, versionToken };
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : 'edit-source-failed' };
  }
}

// ── Share Access Audit Log & Anomaly Detection API (No AbortSignal) ──────────

export interface ShareAccessLogEntry {
  log_id: string;
  share_id: string;
  event_kind: string;
  outcome: string;
  reason_code: string;
  viewer_principal_id: string | null;
  client_ip_hash: string;
  user_agent_short: string;
  item_id: string | null;
  bytes_sent: number;
  anomaly_flags: string[];
  created_at: number;
}

export interface ShareAccessLogsResponse {
  schema_version: number;
  share_id: string;
  title: string;
  state: string;
  total_logs: number;
  limit: number;
  offset: number;
  summary: {
    view_manifest_count: number;
    view_item_count: number;
    download_item_count: number;
    denied_count: number;
    rate_limited_count: number;
    expired_hit_count: number;
    revoked_hit_count: number;
    last_erased_hit_at: number | null;
    distinct_clients: number;
    bytes_sent_total: number;
    active_anomalies: string[];
  };
  items: ShareAccessLogEntry[];
}

export interface TenantShareAuditSummaryResponse {
  schema_version: number;
  tenant_id: string;
  window_seconds: number;
  shares: {
    total: number;
    active: number;
    expired: number;
    revoked: number;
  };
  events: {
    total: number;
    by_kind: Record<string, number>;
    bytes_sent_total: number;
  };
  erased_counters: {
    revoked_hit_count: number;
    expired_hit_count: number;
  };
  anomalies: {
    counts_by_flag: Record<string, number>;
    anomalous_share_count: number;
    anomalous_shares: Array<{
      share_id: string;
      title: string;
      anomaly_flags: string[];
      anomalous_events: number;
      last_anomaly_at: number;
    }>;
  };
}

/** Fetch per-share access logs & anomaly summary (deliberately omits AbortSignal). */
export async function fetchShareAccessLogs(
  shareId: string,
  options?: { limit?: number; offset?: number },
) {
  const qs = new URLSearchParams();
  if (options?.limit !== undefined) qs.set('limit', String(Math.max(1, Math.min(200, Math.floor(options.limit)))));
  if (options?.offset !== undefined) qs.set('offset', String(Math.max(0, Math.floor(options.offset))));
  const query = qs.toString() ? `?${qs.toString()}` : '';
  return apiJson<ShareAccessLogsResponse>(
    `/api/tenant/preview/shares/${encodeURIComponent(shareId)}/access-logs${query}`,
    { method: 'GET' },
  );
}

/** Fetch tenant-wide share audit summary (admin-only; deliberately omits AbortSignal). */
export async function fetchTenantShareAuditSummary(options?: { windowSeconds?: number }) {
  const qs = new URLSearchParams();
  if (options?.windowSeconds !== undefined) {
    qs.set('window_seconds', String(Math.max(60, Math.floor(options.windowSeconds))));
  }
  const query = qs.toString() ? `?${qs.toString()}` : '';
  return apiJson<TenantShareAuditSummaryResponse>(
    `/api/tenant/preview/shares/audit-summary${query}`,
    { method: 'GET' },
  );
}

// ── Encrypted BP03R2 Document Annotations API (Workspace Only, No AbortSignal) ──

export interface DocumentAnnotationsListResponse {
  schema_version: number;
  descriptor_id: string;
  version_token: string;
  open_count: number;
  items: DocumentAnnotationRecord[];
}

export async function listDocumentAnnotations(descriptorId: string) {
  return apiJson<DocumentAnnotationsListResponse>(
    `/api/tenant/preview/descriptors/${encodeURIComponent(descriptorId)}/annotations`,
    { method: 'GET' },
  );
}

export async function createDocumentAnnotation(
  descriptorId: string,
  payload: {
    anchor_kind: AnnotationAnchorKind;
    anchor?: Record<string, unknown>;
    body: string;
  },
  options?: { csrfToken?: string },
) {
  return apiJson<DocumentAnnotationRecord>(
    `/api/tenant/preview/descriptors/${encodeURIComponent(descriptorId)}/annotations`,
    {
      method: 'POST',
      csrfToken: options?.csrfToken,
      body: payload,
    },
  );
}

export async function patchDocumentAnnotation(
  descriptorId: string,
  annotationId: string,
  payload: {
    expected_version: number;
    body?: string;
    state?: AnnotationState;
  },
  options?: { csrfToken?: string },
) {
  return apiJson<DocumentAnnotationRecord>(
    `/api/tenant/preview/descriptors/${encodeURIComponent(descriptorId)}/annotations/${encodeURIComponent(annotationId)}`,
    {
      method: 'PATCH',
      csrfToken: options?.csrfToken,
      body: payload,
    },
  );
}

export async function deleteDocumentAnnotation(
  descriptorId: string,
  annotationId: string,
  options: { expectedVersion: number; csrfToken?: string },
) {
  const qs = `?expected_version=${encodeURIComponent(String(options.expectedVersion))}`;
  return apiJson<{ ok: boolean; deleted: boolean; annotation_id: string }>(
    `/api/tenant/preview/descriptors/${encodeURIComponent(descriptorId)}/annotations/${encodeURIComponent(annotationId)}${qs}`,
    {
      method: 'DELETE',
      csrfToken: options.csrfToken,
      body: { expected_version: options.expectedVersion },
    },
  );
}

export const deletePreviewAnnotation = deleteDocumentAnnotation;
