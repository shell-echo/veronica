/**
 * Unified Preview, Edit, Policy & Governed Storage API client.
 *
 * Talks exclusively to Studio same-origin BFF (`/api/tenant/...`).
 * Never touches external storage URLs or credentials directly.
 */

import { apiJson } from '@/lib/studioApi';
import {
  parsePreviewDescriptor,
  type EditResult,
  type PreviewDescriptor,
  type PreviewSource,
  type SaveMode,
  type StorageConnectionRecord,
  type TenantPreviewPolicyData,
} from './contract';

export interface SheetPagePayload {
  sheet_name: string;
  headers: string[];
  rows: Array<Array<{ type: string; value: unknown; display: string }>>;
  total_rows: number;
  offset: number;
  limit: number;
  truncated: boolean;
  has_formulas: boolean;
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

export async function resolvePreviewDescriptor(
  source: PreviewSource,
  options?: { csrfToken?: string; appId?: string; signal?: AbortSignal },
): Promise<{ ok: true; descriptor: PreviewDescriptor } | { ok: false; status: number; error: string }> {
  const res = await apiJson<unknown>('/api/tenant/preview/resolve', {
    method: 'POST',
    csrfToken: options?.csrfToken,
    signal: options?.signal,
    body: {
      source,
      ...(options?.appId ? { app_id: options.appId } : {}),
    },
  });
  if (!res.ok) {
    return { ok: false, status: res.status, error: res.error || `preview-resolve-${res.status}` };
  }
  try {
    const descriptor = parsePreviewDescriptor(res.data);
    return { ok: true, descriptor };
  } catch (err) {
    return {
      ok: false,
      status: 502,
      error: err instanceof Error ? err.message : 'preview-descriptor-invalid',
    };
  }
}

export async function fetchPreviewSheet(
  descriptorId: string,
  sheetIndex: number,
  options?: { offset?: number; limit?: number; signal?: AbortSignal },
) {
  const qs = new URLSearchParams();
  if (options?.offset !== undefined) qs.set('offset', String(options.offset));
  if (options?.limit !== undefined) qs.set('limit', String(options.limit));
  const query = qs.toString() ? `?${qs.toString()}` : '';
  return apiJson<SheetPagePayload>(
    `/api/tenant/preview/descriptors/${encodeURIComponent(descriptorId)}/sheets/${sheetIndex}${query}`,
    { signal: options?.signal },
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
