/**
 * Pure TypeScript contract for Task & Artifact External Sharing (`PreviewShareService`).
 *
 * Mirrors `src/veronica/preview_share_contract.py` with fail-closed validation.
 */

import {
  CURRENT_PREVIEW_SCHEMA_VERSION,
  PreviewContractValidationError,
  parseOptionalDynamicWatermark,
  type DynamicWatermarkPayload,
  type PreviewFormat,
} from './contract.ts';

export const SHARE_VISIBILITIES = ['tenant_internal', 'invited_principals', 'public_link'] as const;
export type ShareVisibility = (typeof SHARE_VISIBILITIES)[number];

export const SHARE_STATES = ['active', 'revoked', 'expired', 'cascaded_revoked'] as const;
export type ShareState = (typeof SHARE_STATES)[number];

const VISIBILITY_SET = new Set<string>(SHARE_VISIBILITIES);
const STATE_SET = new Set<string>(SHARE_STATES);

export interface ShareGrantItemSummary {
  item_id: string;
  filename: string;
  format: PreviewFormat;
  byte_length: number;
  allow_download: boolean;
  descriptor_url: string;
}

export interface SanitizedTranscriptMessage {
  index: number;
  role: 'user' | 'assistant';
  content: string;
  truncated: boolean;
}

export interface ShareGrantSummary {
  schema_version: number;
  share_id: string;
  session_id: string;
  title: string;
  description: string;
  visibility: ShareVisibility;
  state: ShareState;
  has_passcode: boolean;
  allow_download: boolean;
  allow_interactive_html: boolean;
  include_sanitized_transcript: boolean;
  max_views: number | null;
  view_count: number;
  item_count: number;
  created_by: string;
  created_at: number;
  expires_at: number;
  revoked_at: number | null;
  revoked_reason: string;
  /** Returned ONLY once on creation, never persisted in plaintext or returned on subsequent reads. */
  share_token?: string;
  share_url?: string;
}

export interface PublicShareView {
  schema_version: number;
  share_id: string;
  title: string;
  description: string;
  visibility: ShareVisibility;
  requires_passcode: boolean;
  unlocked: boolean;
  expires_at: number;
  allow_download: boolean;
  items: ShareGrantItemSummary[];
  transcript: SanitizedTranscriptMessage[] | null;
  watermark?: DynamicWatermarkPayload | null;
}

function requireStrictBoolean(val: unknown, field: string): boolean {
  if (typeof val !== 'boolean') {
    throw new PreviewContractValidationError(`share-view-invalid-boolean:${field}`, String(val));
  }
  return val;
}

export function parsePublicShareView(raw: unknown): PublicShareView {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    throw new PreviewContractValidationError('share-view-must-be-object');
  }
  const obj = raw as Record<string, unknown>;
  const sv = obj.schema_version ?? CURRENT_PREVIEW_SCHEMA_VERSION;
  if (typeof sv !== 'number' || !Number.isInteger(sv) || sv < 1 || sv > CURRENT_PREVIEW_SCHEMA_VERSION) {
    throw new PreviewContractValidationError('share-unsupported-schema-version', String(sv));
  }
  const shareId = typeof obj.share_id === 'string' ? obj.share_id.trim() : '';
  const title = typeof obj.title === 'string' ? obj.title : '';
  const visibility = String(obj.visibility ?? '');
  if (!shareId || !title || !VISIBILITY_SET.has(visibility)) {
    throw new PreviewContractValidationError('share-view-invalid-metadata');
  }
  const requiresPasscode = requireStrictBoolean(obj.requires_passcode, 'requires_passcode');
  const unlocked = requireStrictBoolean(obj.unlocked, 'unlocked');
  const allowDownload = requireStrictBoolean(obj.allow_download, 'allow_download');
  const rawItems = Array.isArray(obj.items) ? obj.items : [];
  const items: ShareGrantItemSummary[] = [];
  for (const it of rawItems) {
    if (!it || typeof it !== 'object' || Array.isArray(it)) {
      throw new PreviewContractValidationError('share-view-invalid-item');
    }
    const io = it as Record<string, unknown>;
    const descUrl = typeof io.descriptor_url === 'string' ? io.descriptor_url : '';
    if (!descUrl.startsWith('/api/share/') || descUrl.includes('..') || /[\r\n]/.test(descUrl)) {
      throw new PreviewContractValidationError('share-view-unsafe-descriptor-url');
    }
    items.push({
      item_id: String(io.item_id ?? ''),
      filename: String(io.filename ?? ''),
      format: String(io.format ?? 'binary') as PreviewFormat,
      byte_length: Number(io.byte_length ?? 0),
      allow_download: requireStrictBoolean(io.allow_download, 'item.allow_download'),
      descriptor_url: descUrl,
    });
  }
  let transcript: SanitizedTranscriptMessage[] | null = null;
  if (obj.transcript !== null && obj.transcript !== undefined) {
    if (!Array.isArray(obj.transcript)) {
      throw new PreviewContractValidationError('share-view-invalid-transcript');
    }
    transcript = obj.transcript.map((m, i) => {
      if (!m || typeof m !== 'object' || Array.isArray(m)) {
        throw new PreviewContractValidationError('share-view-invalid-transcript-message');
      }
      const mo = m as Record<string, unknown>;
      if (mo.role !== 'user' && mo.role !== 'assistant') {
        throw new PreviewContractValidationError('share-view-invalid-transcript-role', String(mo.role));
      }
      return {
        index: typeof mo.index === 'number' ? mo.index : i,
        role: mo.role,
        content: typeof mo.content === 'string' ? mo.content : '',
        truncated: requireStrictBoolean(mo.truncated, 'transcript.truncated'),
      };
    });
  }

  return {
    schema_version: sv,
    share_id: shareId,
    title,
    description: typeof obj.description === 'string' ? obj.description : '',
    visibility: visibility as ShareVisibility,
    requires_passcode: requiresPasscode,
    unlocked,
    expires_at: Number(obj.expires_at ?? 0),
    allow_download: allowDownload,
    items,
    transcript,
    watermark: parseOptionalDynamicWatermark(obj.watermark),
  };
}

export function isValidShareState(val: unknown): val is ShareState {
  return typeof val === 'string' && STATE_SET.has(val);
}
