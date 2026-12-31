/**
 * Pure TypeScript preview & edit contract mirroring `src/veronica/preview_contract.py`.
 *
 * Enforces fail-closed parsing for unknown enums, conflicting states, missing
 * authorization projections, and unknown higher `schema_version`.
 */

export const CURRENT_PREVIEW_SCHEMA_VERSION = 1 as const;

export const PREVIEW_SOURCE_KINDS = [
  'sandbox_file',
  'delivery_revision',
  'snippet',
  'object_storage',
  'cloud_fs',
  'share_snapshot',
] as const;
export type PreviewSourceKind = (typeof PREVIEW_SOURCE_KINDS)[number];

export const PREVIEW_FORMATS = [
  'code',
  'text',
  'markdown',
  'html',
  'svg',
  'json',
  'yaml',
  'csv',
  'tsv',
  'image',
  'pdf',
  'video',
  'audio',
  'docx',
  'pptx',
  'xlsx',
  'odt',
  'odp',
  'ods',
  'binary',
] as const;
export type PreviewFormat = (typeof PREVIEW_FORMATS)[number];

export const TRANSPORT_KINDS = ['inline', 'range_stream', 'derived_artifact'] as const;
export type TransportKind = (typeof TRANSPORT_KINDS)[number];

export const ISOLATION_TIERS = [
  'trusted_ui',
  'media_element',
  'static_sandbox_iframe',
  'isolated_origin_iframe',
  'office_engine_frame',
] as const;
export type IsolationTier = (typeof ISOLATION_TIERS)[number];

export const EDIT_MODES = [
  'none',
  'direct_text',
  'structured_or_source',
  'source_only',
  'office_session',
] as const;
export type EditMode = (typeof EDIT_MODES)[number];

export const EDITABLE_TEXT_FORMATS = [
  'code',
  'text',
  'markdown',
  'html',
  'svg',
  'json',
  'yaml',
  'csv',
  'tsv',
] as const;
export type EditableTextFormat = (typeof EDITABLE_TEXT_FORMATS)[number];

export const OFFICE_FORMATS = ['docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'] as const;
export const WRITABLE_OFFICE_FORMATS = ['docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'] as const;
export type OfficeFormat = (typeof OFFICE_FORMATS)[number];

export const READONLY_PREVIEW_FORMATS = [
  'image',
  'pdf',
  'video',
  'audio',
  'binary',
] as const;
export type ReadonlyPreviewFormat = (typeof READONLY_PREVIEW_FORMATS)[number];

export const DEFAULT_EDIT_MODE_BY_FORMAT: Readonly<Record<PreviewFormat, EditMode>> = {
  code: 'direct_text',
  text: 'direct_text',
  markdown: 'direct_text',
  json: 'structured_or_source',
  yaml: 'structured_or_source',
  csv: 'structured_or_source',
  tsv: 'structured_or_source',
  html: 'source_only',
  svg: 'source_only',
  image: 'none',
  pdf: 'none',
  video: 'none',
  audio: 'none',
  docx: 'none',
  pptx: 'none',
  xlsx: 'none',
  odt: 'none',
  odp: 'none',
  ods: 'none',
  binary: 'none',
};

export const OFFICE_ENGINE_PROVIDERS = [
  'minimal_local',
  'raster_worker',
  'collabora_wopi',
  'onlyoffice',
  'wps_weboffice',
] as const;
export type OfficeEngineProvider = (typeof OFFICE_ENGINE_PROVIDERS)[number];

export const OFFICE_FALLBACK_POLICIES = [
  'fallback_to_raster',
  'fallback_to_minimal',
  'fail_closed',
] as const;
export type OfficeFallbackPolicy = (typeof OFFICE_FALLBACK_POLICIES)[number];

export const OFFICE_SESSION_MODES = ['view', 'edit', 'present'] as const;
export type OfficeSessionMode = (typeof OFFICE_SESSION_MODES)[number];

export const SAVE_MODES = ['in_place_overwrite', 'save_as_new_revision', 'save_as_copy'] as const;
export type SaveMode = (typeof SAVE_MODES)[number];

export const PREVIEW_JOB_STATES = [
  'queued',
  'running',
  'completed',
  'failed',
  'cancelled',
  'revoked',
] as const;
export type PreviewJobState = (typeof PREVIEW_JOB_STATES)[number];

export const PREVIEW_REFRESH_STATES = ['refreshed', 'pending', 'unavailable', 'not_applicable'] as const;
export type PreviewRefreshState = (typeof PREVIEW_REFRESH_STATES)[number];

export const STORAGE_BACKEND_KINDS = ['object_storage', 'cloud_fs'] as const;
export type StorageBackendKind = (typeof STORAGE_BACKEND_KINDS)[number];

export const STORAGE_CONNECTION_STATES = [
  'draft',
  'verified',
  'active',
  'draining',
  'disabled',
  'archived',
] as const;
export type StorageConnectionState = (typeof STORAGE_CONNECTION_STATES)[number];

export const STORAGE_ALLOWED_OPERATIONS = ['read', 'overwrite', 'create_copy'] as const;
export type StorageAllowedOperation = (typeof STORAGE_ALLOWED_OPERATIONS)[number];

export type PreviewSource =
  | {
      schema_version?: number;
      kind: 'sandbox_file';
      session_id: string;
      path: string;
    }
  | {
      schema_version?: number;
      kind: 'delivery_revision';
      session_id: string;
      revision_id: string;
      asset_id?: string;
    }
  | {
      schema_version?: number;
      kind: 'snippet';
      session_id: string;
      branch_id?: string;
      message_id: string;
      snippet_index?: number;
    }
  | {
      schema_version?: number;
      kind: 'object_storage';
      tenant_id: string;
      connection_id: string;
      bucket?: string;
      object_key: string;
      version_id?: string;
    }
  | {
      schema_version?: number;
      kind: 'cloud_fs';
      tenant_id: string;
      connection_id: string;
      relative_path: string;
    }
  | {
      schema_version?: number;
      kind: 'share_snapshot';
      share_id: string;
      item_id: string;
    };

export interface AllowedActions {
  read: boolean;
  probe: boolean;
  convert: boolean;
  render: boolean;
  edit_in_place: boolean;
  save_as_new_revision: boolean;
  save_as_copy: boolean;
  download: boolean;
  interactive_html: boolean;
  present?: boolean;
}

export interface WatermarkPolicyConfigData {
  enabled: boolean;
  apply_to_workspace: boolean;
  apply_to_share: boolean;
  enforced: boolean;
  text_template: string;
  opacity: number;
  angle_deg: number;
  include_timestamp: boolean;
  include_viewer_id: boolean;
  include_share_id: boolean;
}

export interface DynamicWatermarkPayload {
  enabled: boolean;
  enforced: boolean;
  primary_text: string;
  secondary_text: string;
  opacity: number;
  angle_deg: number;
  issued_at: string;
}

export const ANNOTATION_ANCHOR_KINDS = ['document', 'page', 'line', 'cell'] as const;
export type AnnotationAnchorKind = (typeof ANNOTATION_ANCHOR_KINDS)[number];

export const ANNOTATION_STATES = ['open', 'resolved'] as const;
export type AnnotationState = (typeof ANNOTATION_STATES)[number];

export interface DocumentAnnotationRecord {
  schema_version: number;
  annotation_id: string;
  author_principal_id: string;
  anchor_kind: AnnotationAnchorKind;
  anchor: Record<string, unknown>;
  body: string;
  state: AnnotationState;
  version: number;
  version_token: string;
  created_at: number;
  updated_at: number;
  resolved_by: string | null;
  resolved_at: number | null;
}

export interface OfficeEngineConfigData {
  provider: OfficeEngineProvider;
  endpoint_url: string | null;
  public_frame_origin: string | null;
  logical_secret_id: string | null;
  wopi_host_base_url: string | null;
  fallback_policy: OfficeFallbackPolicy;
  allow_office_edit: boolean;
  allow_office_present: boolean;
  session_ttl_seconds: number;
}

export interface OfficeSessionInfo {
  engine_provider: OfficeEngineProvider;
  session_id?: string;
  mode?: OfficeSessionMode;
  launch_url?: string;
  frame_origin?: string;
  wopi_src?: string | null;
  access_token?: string;
  access_token_ttl?: number;
  expires_at?: number;
  readonly?: boolean;
  supports_present?: boolean;
  supports_edit?: boolean;
  supports_theme?: boolean;
  supports_compact_ui?: boolean;
  theme?: 'dark' | 'light';
  ui_mode?: 'compact' | 'tabbed';
  form_fields?: Record<string, string>;
  config?: Record<string, unknown> | null;
  degraded?: boolean;
  fallback_policy?: OfficeFallbackPolicy;
  degraded_reason?: string | null;
}

export type OfficePatchOperationKind =
  | 'xlsx_set_cell'
  | 'docx_set_paragraph'
  | 'pptx_set_text'
  | 'pptx_set_notes'
  | 'pptx_reorder_slides';

export interface OfficePatchCapability {
  schema_version: number;
  model_url: string;
  patch_url: string;
  operations: OfficePatchOperationKind[];
  save_modes: SaveMode[];
  max_source_bytes: number;
  max_patch_bytes: number;
  max_operations: number;
  requires_cas: boolean;
  version_token: string;
}

export interface XlsxEditCell {
  target_id: string;
  cell_ref: string;
  row: number;
  col: number;
  raw_type: 'string' | 'number' | 'boolean' | 'empty' | 'formula' | 'error' | 'merged';
  value: unknown;
  display: string;
  formula: string | null;
  editable: boolean;
  readonly_reason: string | null;
  expected_sha256: string;
}

export interface XlsxMergedRange {
  min_row: number;
  max_row: number;
  min_col: number;
  max_col: number;
}

export interface XlsxEditSheet {
  sheet_index: number;
  sheet_r_id: string;
  sheet_name: string;
  part_uri: string;
  max_row: number;
  max_col: number;
  merged_ranges: XlsxMergedRange[];
  cells: XlsxEditCell[];
}

export interface DocxEditParagraph {
  target_id: string;
  part_uri: string;
  p_idx: number;
  style: string;
  text: string;
  editable: boolean;
  readonly_reason: string | null;
  expected_sha256: string;
}

export interface PptxEditElement {
  target_id: string;
  slide_id: string;
  part_uri: string;
  shape_id: string;
  shape_name: string;
  placeholder_type: string;
  p_idx: number;
  text: string;
  editable: boolean;
  readonly_reason: string | null;
  expected_sha256: string;
}

export interface PptxEditNotes {
  target_id: string;
  part_uri: string;
  shape_id: string;
  text: string;
  editable: boolean;
  readonly_reason: string | null;
  expected_sha256: string;
}

export interface PptxEditSlide {
  slide_index: number;
  slide_id: string;
  part_uri: string;
  title: string;
  elements: PptxEditElement[];
  notes: PptxEditNotes | null;
}

export type OfficeEditModelPayload =
  | {
      format: 'xlsx';
      supported_operations: OfficePatchOperationKind[];
      empty_cell_sha256: string;
      truncated: boolean;
      sheets: XlsxEditSheet[];
    }
  | {
      format: 'docx';
      supported_operations: OfficePatchOperationKind[];
      part_uri: string;
      paragraphs: DocxEditParagraph[];
    }
  | {
      format: 'pptx';
      supported_operations: OfficePatchOperationKind[];
      can_reorder_slides: boolean;
      slides: PptxEditSlide[];
    };

export interface OfficeEditModelResponse {
  schema_version: number;
  descriptor_id: string;
  filename: string;
  version_token: string;
  etag: string;
  save_modes: SaveMode[];
  model: OfficeEditModelPayload;
}

export interface OfficePatchReceipt {
  ok: boolean;
  save_mode: SaveMode;
  descriptor_id: string | null;
  new_version_token: string;
  new_etag: string;
  new_revision_id: string | null;
  preview_refresh_status: PreviewRefreshState;
  preview_error: string | null;
  applied_count: number;
  modified_parts: string[];
  summary: Record<string, unknown>;
}

export interface EditCapability {
  edit_mode: EditMode;
  save_modes: SaveMode[];
  max_edit_bytes: number;
  requires_cas: boolean;
  version_token: string | null;
  readonly_reason: string | null;
}

export interface PreviewRepresentation {
  representation_id: string;
  role: 'source' | 'derived';
  format: PreviewFormat;
  mime_type: string;
  transport_kind: TransportKind;
  isolation_tier: IsolationTier;
  byte_length: number;
  version_token: string;
  etag: string;
  content_digest: string;
  truncated: boolean;
  size_limit_bytes: number;
  page_count: number | null;
  sheet_names: string[];
  media_metadata: Record<string, unknown>;
  closure_digest: string | null;
  converter_id: string | null;
  converter_version: string | null;
  degraded_reason: string | null;
}

export interface PreviewJobDescriptor {
  schema_version: number;
  job_id: string;
  descriptor_id: string;
  state: PreviewJobState;
  attempt: number;
  converter_id: string;
  source_version_token: string;
  policy_version: number;
  session_generation: number;
  created_at: number;
  updated_at: number;
  error_code: string | null;
  capability_mode: string;
}

export const STORAGE_BACKINGS = ['chunked_store', 'live_pinned_range'] as const;
export type StorageBacking = (typeof STORAGE_BACKINGS)[number];

export const RENDER_MODES = ['inline', 'windowed', 'stream_only', 'minimal'] as const;
export type RenderMode = (typeof RENDER_MODES)[number];

export const DIGEST_KINDS = ['scoped_content_digest', 'scoped_version_validator', 'unavailable'] as const;
export type DigestKind = (typeof DIGEST_KINDS)[number];

export const PRESENTATION_TRANSITION_KINDS = [
  'none',
  'fade',
  'push',
  'wipe',
  'split',
  'cover',
  'zoom',
  'morph',
  'cut',
] as const;
export type PresentationTransitionKind = (typeof PRESENTATION_TRANSITION_KINDS)[number];

export interface PresentationBoxPct {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface PresentationTransition {
  kind: PresentationTransitionKind;
  duration_ms: number;
  direction: string;
}

export interface PresentationAnimationEffect {
  spid: string;
  label: string;
  preset_class: 'entrance' | 'emphasis' | 'exit' | 'path';
  kind: string;
  preset_id: number;
  preset_subtype: number;
  duration_ms: number;
  delay_ms: number;
  trigger: 'on_click' | 'with_previous' | 'after_previous';
  box_pct: PresentationBoxPct | null;
}

export interface PresentationAnimationStep {
  step_index: number;
  trigger: 'on_click' | 'with_previous' | 'after_previous';
  effects: PresentationAnimationEffect[];
}

export interface PresentationHotspot {
  kind: 'slide_jump';
  target_page: number;
  box_pct: PresentationBoxPct;
  label: string;
}

export interface PresentationSlideScene {
  page: number;
  title: string;
  notes: string;
  transition: PresentationTransition;
  steps: PresentationAnimationStep[];
  hotspots: PresentationHotspot[];
  unsupported_features: string[];
}

export interface PresentationScenePayload {
  schema_version: number;
  slide_width_emu: number;
  slide_height_emu: number;
  aspect_ratio: number;
  slide_count: number;
  total_visible_slides: number;
  truncated: boolean;
  public_projection: boolean;
  hidden_slide_count?: number;
  unsupported_features: string[];
  slides: PresentationSlideScene[];
}

export interface PageSizeEntry {
  page: number;
  width_pt: number;
  height_pt: number;
}

export interface EffectiveEditLimits {
  max_source_bytes: number;
  max_output_bytes: number;
  max_uncompressed_bytes: number;
  max_patch_bytes: number;
  save_mode_limits: Record<string, number>;
}

export interface PreviewDescriptor {
  schema_version: number;
  descriptor_id: string;
  filename: string;
  source: PreviewSource;
  representation: PreviewRepresentation;
  allowed_actions: AllowedActions;
  edit_capability: EditCapability;
  inline_text?: string | null;
  outline?: Array<{ title: string; level?: number; page?: number }>;
  content_url: string;
  download_url: string;
  pages_url_template?: string | null;
  sheets_url_template?: string | null;
  poster_url?: string | null;
  presentation_scene_url?: string | null;
  text_window_url?: string | null;
  search_url?: string | null;
  edit_source_url?: string | null;
  storage_backing?: StorageBacking;
  render_mode?: RenderMode;
  digest_kind?: DigestKind;
  supports_page_thumbnails?: boolean;
  page_sizes?: PageSizeEntry[];
  edit_limits?: EffectiveEditLimits | null;
  structure_validated?: boolean;
  job?: PreviewJobDescriptor | null;
  policy_version: number;
  session_generation: number;
  capability_mode: string;
  degraded_reason?: string | null;
  office_engine_provider?: OfficeEngineProvider | null;
  office_session_url?: string | null;
  office_session?: OfficeSessionInfo | null;
  office_patch?: OfficePatchCapability | null;
  allow_fallback_to_pages?: boolean;
  watermark?: DynamicWatermarkPayload | null;
}

export interface EditResult {
  schema_version: number;
  ok: boolean;
  save_mode: SaveMode;
  descriptor_id: string;
  new_version_token: string;
  new_etag: string;
  content_digest: string;
  byte_length: number;
  preview_refresh_status: PreviewRefreshState;
  preview_error: string | null;
  new_revision_id: string | null;
  source_revision_id: string | null;
  target_source: PreviewSource | null;
  idempotent_replay: boolean;
}

export interface FormatPolicyRule {
  allow_preview: boolean;
  allow_edit: boolean;
  allow_download: boolean;
}

export interface TenantPreviewPolicyData {
  schema_version: number;
  max_file_bytes: number;
  max_edit_bytes: number;
  max_pages: number;
  allow_interactive_html: boolean;
  allow_external_save_as: boolean;
  allow_raw_pdf_inline: boolean;
  allow_external_share?: boolean;
  allow_public_link_share?: boolean;
  allow_share_download?: boolean;
  max_share_ttl_seconds?: number;
  max_active_shares_per_tenant?: number;
  max_share_total_bytes?: number;
  pdf_render_window_size?: number;
  enable_live_range_passthrough?: boolean;
  allow_share_pinned_ref?: boolean;
  office_engine?: OfficeEngineConfigData;
  watermark?: WatermarkPolicyConfigData;
  formats: Record<PreviewFormat, FormatPolicyRule>;
}

export interface StorageConnectionRecord {
  schema_version: number;
  connection_id: string;
  tenant_id: string;
  display_name: string;
  backend_kind: StorageBackendKind;
  provider: string;
  state: StorageConnectionState;
  version: number;
  logical_secret_id: string | null;
  allowed_operations: StorageAllowedOperation[];
  endpoint_url?: string | null;
  region?: string;
  allowed_buckets?: string[];
  allowed_prefixes?: string[];
  path_style?: boolean;
  supports_conditional_write?: boolean;
  allow_private_endpoint?: boolean;
  mount_root_id?: string | null;
  allowed_subpaths?: string[];
  supports_atomic_replace?: boolean;
  supports_exclusive_lock?: boolean;
}

const SOURCE_KIND_SET = new Set<string>(PREVIEW_SOURCE_KINDS);
const FORMAT_SET = new Set<string>(PREVIEW_FORMATS);
const TRANSPORT_SET = new Set<string>(TRANSPORT_KINDS);
const ISOLATION_SET = new Set<string>(ISOLATION_TIERS);
const EDIT_MODE_SET = new Set<string>(EDIT_MODES);
const SAVE_MODE_SET = new Set<string>(SAVE_MODES);
const OFFICE_PROVIDER_SET = new Set<string>(OFFICE_ENGINE_PROVIDERS);
const OFFICE_FALLBACK_SET = new Set<string>(OFFICE_FALLBACK_POLICIES);
const OFFICE_MODE_SET = new Set<string>(OFFICE_SESSION_MODES);

export class PreviewContractValidationError extends Error {
  readonly code: string;
  constructor(code: string, detail?: string) {
    super(detail ? `${code}:${detail}` : code);
    this.name = 'PreviewContractValidationError';
    this.code = code;
  }
}

function assertObject(val: unknown, code: string): Record<string, unknown> {
  if (!val || typeof val !== 'object' || Array.isArray(val)) {
    throw new PreviewContractValidationError(code);
  }
  return val as Record<string, unknown>;
}

function assertSchemaVersion(obj: Record<string, unknown>): number {
  const sv = obj.schema_version ?? CURRENT_PREVIEW_SCHEMA_VERSION;
  if (typeof sv !== 'number' || !Number.isInteger(sv) || sv < 1) {
    throw new PreviewContractValidationError('preview-invalid-schema-version');
  }
  if (sv > CURRENT_PREVIEW_SCHEMA_VERSION) {
    throw new PreviewContractValidationError('preview-unsupported-schema-version', String(sv));
  }
  return sv;
}

function assertBool(val: unknown, field: string): boolean {
  if (typeof val !== 'boolean') {
    throw new PreviewContractValidationError(`preview-invalid-bool:${field}`);
  }
  return val;
}

function assertRelativeApiUrl(val: unknown, field: string): string {
  if (
    typeof val !== 'string' ||
    (!val.startsWith('/api/tenant/') && !val.startsWith('/api/share/')) ||
    val.includes('..') ||
    /[\r\n]/.test(val)
  ) {
    throw new PreviewContractValidationError(`preview-unsafe-url:${field}`);
  }
  return val;
}

function assertOptionalStrictRelativeApiUrl(val: unknown, field: string, requiredSuffix?: string): string | null {
  if (val === null || val === undefined || val === '') return null;
  if (
    typeof val !== 'string' ||
    (!val.startsWith('/api/tenant/') && !val.startsWith('/api/share/')) ||
    val.startsWith('//') ||
    val.includes('..') ||
    val.includes('\\') ||
    /[\r\n]/.test(val)
  ) {
    throw new PreviewContractValidationError(`preview-unsafe-url:${field}`);
  }
  if (requiredSuffix) {
    const pathOnly = val.split('?', 1)[0] ?? '';
    if (!pathOnly.endsWith(requiredSuffix)) {
      throw new PreviewContractValidationError(`preview-unsafe-url:${field}`);
    }
  }
  return val;
}

const STORAGE_BACKING_SET = new Set<string>(STORAGE_BACKINGS);
const RENDER_MODE_SET = new Set<string>(RENDER_MODES);
const DIGEST_KIND_SET = new Set<string>(DIGEST_KINDS);
const PRESENTATION_TRANSITION_SET = new Set<string>(PRESENTATION_TRANSITION_KINDS);
const ANIM_CLASS_SET = new Set<string>(['entrance', 'emphasis', 'exit', 'path']);
const ANIM_TRIGGER_SET = new Set<string>(['on_click', 'with_previous', 'after_previous']);

function parsePresentationBoxPct(raw: unknown): PresentationBoxPct | null {
  if (raw === null || raw === undefined) return null;
  const o = assertObject(raw, 'preview-invalid-scene-box');
  const x = Number(o.x);
  const y = Number(o.y);
  const w = Number(o.w);
  const h = Number(o.h);
  if (
    !Number.isFinite(x) ||
    !Number.isFinite(y) ||
    !Number.isFinite(w) ||
    !Number.isFinite(h) ||
    x < 0 ||
    x > 100 ||
    y < 0 ||
    y > 100 ||
    w < 0 ||
    w > 100 ||
    h < 0 ||
    h > 100
  ) {
    throw new PreviewContractValidationError('preview-invalid-scene-box');
  }
  return { x, y, w, h };
}

export function parsePresentationScene(raw: unknown): PresentationScenePayload {
  const obj = assertObject(raw, 'preview-scene-must-be-object');
  const sv = assertSchemaVersion(obj);
  const slideWidthEmu = parseRequiredInt(obj.slide_width_emu, 'scene.slide_width_emu', 1, 1_000_000_000);
  const slideHeightEmu = parseRequiredInt(obj.slide_height_emu, 'scene.slide_height_emu', 1, 1_000_000_000);
  const aspectRatio = Number(obj.aspect_ratio);
  if (!Number.isFinite(aspectRatio) || aspectRatio <= 0 || aspectRatio > 20) {
    throw new PreviewContractValidationError('preview-invalid-scene-aspect-ratio');
  }
  const slideCount = parseRequiredInt(obj.slide_count, 'scene.slide_count', 0, 5000);
  const totalVisible = parseRequiredInt(obj.total_visible_slides, 'scene.total_visible_slides', 0, 5000);
  const truncated = assertBool(obj.truncated ?? false, 'scene.truncated');
  const publicProjection = assertBool(obj.public_projection ?? false, 'scene.public_projection');
  const unsupportedFeatures = Array.isArray(obj.unsupported_features)
    ? obj.unsupported_features.map(String)
    : [];
  if (!Array.isArray(obj.slides)) {
    throw new PreviewContractValidationError('preview-invalid-scene-slides');
  }

  const slides: PresentationSlideScene[] = obj.slides.map((sRaw) => {
    const sObj = assertObject(sRaw, 'preview-invalid-scene-slide');
    const page = parseRequiredInt(sObj.page, 'scene.slide.page', 1, 5000);
    const title = typeof sObj.title === 'string' ? sObj.title : '';
    const notes = typeof sObj.notes === 'string' ? sObj.notes : '';
    const tObj = assertObject(sObj.transition ?? { kind: 'none', duration_ms: 0, direction: '' }, 'preview-invalid-scene-transition');
    const tKind = String(tObj.kind ?? 'none');
    if (!PRESENTATION_TRANSITION_SET.has(tKind)) {
      throw new PreviewContractValidationError('preview-unknown-enum:transition.kind', tKind);
    }
    const transition: PresentationTransition = {
      kind: tKind as PresentationTransitionKind,
      duration_ms: parseOptionalInt(tObj.duration_ms, 'transition.duration_ms', 0, 10000, 0),
      direction: typeof tObj.direction === 'string' ? tObj.direction : '',
    };

    const rawSteps = Array.isArray(sObj.steps) ? sObj.steps : [];
    const steps: PresentationAnimationStep[] = rawSteps.map((stRaw) => {
      const stObj = assertObject(stRaw, 'preview-invalid-scene-step');
      const trig = String(stObj.trigger ?? 'on_click');
      if (!ANIM_TRIGGER_SET.has(trig)) {
        throw new PreviewContractValidationError('preview-unknown-enum:step.trigger', trig);
      }
      const rawEffs = Array.isArray(stObj.effects) ? stObj.effects : [];
      const effects: PresentationAnimationEffect[] = rawEffs.map((eRaw) => {
        const eObj = assertObject(eRaw, 'preview-invalid-scene-effect');
        const pClass = String(eObj.preset_class ?? 'entrance');
        const eTrig = String(eObj.trigger ?? trig);
        if (!ANIM_CLASS_SET.has(pClass)) {
          throw new PreviewContractValidationError('preview-unknown-enum:effect.preset_class', pClass);
        }
        if (!ANIM_TRIGGER_SET.has(eTrig)) {
          throw new PreviewContractValidationError('preview-unknown-enum:effect.trigger', eTrig);
        }
        return {
          spid: String(eObj.spid ?? ''),
          label: typeof eObj.label === 'string' ? eObj.label : '',
          preset_class: pClass as PresentationAnimationEffect['preset_class'],
          kind: typeof eObj.kind === 'string' ? eObj.kind : 'fade',
          preset_id: parseOptionalInt(eObj.preset_id, 'effect.preset_id', 0, 10000, 10),
          preset_subtype: parseOptionalInt(eObj.preset_subtype, 'effect.preset_subtype', 0, 10000, 0),
          duration_ms: parseOptionalInt(eObj.duration_ms, 'effect.duration_ms', 0, 30000, 500),
          delay_ms: parseOptionalInt(eObj.delay_ms, 'effect.delay_ms', 0, 30000, 0),
          trigger: eTrig as PresentationAnimationEffect['trigger'],
          box_pct: parsePresentationBoxPct(eObj.box_pct),
        };
      });
      return {
        step_index: parseRequiredInt(stObj.step_index, 'step.step_index', 1, 256),
        trigger: trig as PresentationAnimationStep['trigger'],
        effects,
      };
    });

    const rawHotspots = Array.isArray(sObj.hotspots) ? sObj.hotspots : [];
    const hotspots: PresentationHotspot[] = [];
    for (const hRaw of rawHotspots) {
      const hObj = assertObject(hRaw, 'preview-invalid-scene-hotspot');
      if (String(hObj.kind ?? '') !== 'slide_jump') {
        throw new PreviewContractValidationError('preview-unknown-enum:hotspot.kind', String(hObj.kind));
      }
      const box = parsePresentationBoxPct(hObj.box_pct);
      if (!box) {
        throw new PreviewContractValidationError('preview-invalid-scene-hotspot-box');
      }
      const targetPage = parseRequiredInt(hObj.target_page, 'hotspot.target_page', 1, Math.max(1, slideCount));
      hotspots.push({
        kind: 'slide_jump',
        target_page: targetPage,
        box_pct: box,
        label: typeof hObj.label === 'string' ? hObj.label : '',
      });
    }

    return {
      page,
      title,
      notes: publicProjection ? '' : notes,
      transition,
      steps,
      hotspots,
      unsupported_features: Array.isArray(sObj.unsupported_features)
        ? sObj.unsupported_features.map(String)
        : [],
    };
  });

  return {
    schema_version: sv,
    slide_width_emu: slideWidthEmu,
    slide_height_emu: slideHeightEmu,
    aspect_ratio: aspectRatio,
    slide_count: slideCount,
    total_visible_slides: totalVisible,
    truncated,
    public_projection: publicProjection,
    hidden_slide_count:
      !publicProjection && typeof obj.hidden_slide_count === 'number' && Number.isInteger(obj.hidden_slide_count)
        ? obj.hidden_slide_count
        : undefined,
    unsupported_features: unsupportedFeatures,
    slides,
  };
}

function parseOptionalInt(val: unknown, field: string, min: number, max: number, fallback: number): number {
  if (val === undefined) return fallback;
  if (typeof val !== 'number' || !Number.isInteger(val) || val < min || val > max) {
    throw new PreviewContractValidationError(`preview-invalid-range:${field}`);
  }
  return val;
}

function parseRequiredInt(val: unknown, field: string, min: number, max: number): number {
  if (typeof val !== 'number' || !Number.isInteger(val) || val < min || val > max) {
    throw new PreviewContractValidationError(`preview-invalid-range:${field}`);
  }
  return val;
}

function parseOptionalPageSizes(raw: unknown): PageSizeEntry[] | undefined {
  if (raw === undefined || raw === null) return undefined;
  if (!Array.isArray(raw)) {
    throw new PreviewContractValidationError('preview-invalid-page-sizes');
  }
  if (raw.length > 5000) {
    throw new PreviewContractValidationError('preview-invalid-page-sizes');
  }
  return raw.map((item) => {
    const o = assertObject(item, 'preview-invalid-page-size-entry');
    const page = parseRequiredInt(o.page, 'page_sizes.page', 1, 5000);
    const widthPt = o.width_pt;
    const heightPt = o.height_pt;
    if (
      typeof widthPt !== 'number' ||
      !Number.isFinite(widthPt) ||
      widthPt <= 0 ||
      widthPt > 20000 ||
      typeof heightPt !== 'number' ||
      !Number.isFinite(heightPt) ||
      heightPt <= 0 ||
      heightPt > 20000
    ) {
      throw new PreviewContractValidationError('preview-invalid-page-size-dims');
    }
    return { page, width_pt: widthPt, height_pt: heightPt };
  });
}

function parseOptionalEditLimits(raw: unknown): EffectiveEditLimits | null {
  if (raw === undefined || raw === null) return null;
  const o = assertObject(raw, 'preview-invalid-edit-limits');
  const maxSource = parseOptionalInt(o.max_source_bytes, 'edit_limits.max_source_bytes', 0, 4 * 1024 * 1024 * 1024, 0);
  const maxOutput = parseOptionalInt(o.max_output_bytes, 'edit_limits.max_output_bytes', 0, 4 * 1024 * 1024 * 1024, 0);
  const maxUncomp = parseOptionalInt(o.max_uncompressed_bytes, 'edit_limits.max_uncompressed_bytes', 0, 4 * 1024 * 1024 * 1024, 0);
  const maxPatch = parseOptionalInt(o.max_patch_bytes, 'edit_limits.max_patch_bytes', 0, 64 * 1024 * 1024, 0);
  const rawSaveLimits = assertObject(o.save_mode_limits ?? {}, 'preview-invalid-save-mode-limits');
  const saveModeLimits: Record<string, number> = {};
  for (const [k, v] of Object.entries(rawSaveLimits)) {
    if (!SAVE_MODE_SET.has(k) || typeof v !== 'number' || !Number.isInteger(v) || v < 0) {
      throw new PreviewContractValidationError('preview-invalid-save-mode-limits');
    }
    saveModeLimits[k] = v;
  }
  return {
    max_source_bytes: maxSource,
    max_output_bytes: maxOutput,
    max_uncompressed_bytes: maxUncomp,
    max_patch_bytes: maxPatch,
    save_mode_limits: saveModeLimits,
  };
}

function assertOptionalRelativeApiUrl(val: unknown): string | null {
  if (typeof val !== 'string' || !val) return null;
  if (
    (!val.startsWith('/api/tenant/') && !val.startsWith('/api/share/')) ||
    val.includes('..') ||
    /[\r\n]/.test(val)
  ) {
    return null;
  }
  return val;
}

export function parseOfficeSessionResponse(raw: unknown): OfficeSessionInfo {
  const obj = assertObject(raw, 'preview-invalid-office-session');
  const provider = String(obj.engine_provider ?? '');
  if (!OFFICE_PROVIDER_SET.has(provider)) {
    throw new PreviewContractValidationError('preview-unknown-enum:office_engine_provider', provider);
  }
  if (obj.degraded === true) {
    return {
      engine_provider: provider as OfficeEngineProvider,
      degraded: true,
      degraded_reason: typeof obj.degraded_reason === 'string' ? obj.degraded_reason : 'office-engine-degraded',
      fallback_policy:
        typeof obj.fallback_policy === 'string' && OFFICE_FALLBACK_SET.has(obj.fallback_policy)
          ? (obj.fallback_policy as OfficeFallbackPolicy)
          : undefined,
    };
  }
  const mode = String(obj.mode ?? '');
  if (!OFFICE_MODE_SET.has(mode)) {
    throw new PreviewContractValidationError('preview-unknown-enum:office_session_mode', mode);
  }
  const launchUrl = typeof obj.launch_url === 'string' ? obj.launch_url.trim() : '';
  const frameOrigin = typeof obj.frame_origin === 'string' ? obj.frame_origin.trim() : '';
  if (!launchUrl || !frameOrigin || /[\r\n]/.test(launchUrl) || !/^https?:\/\//.test(frameOrigin)) {
    throw new PreviewContractValidationError('preview-unsafe-office-launch-url');
  }
  const isSafeRelative = launchUrl.startsWith('/api/tenant/') || launchUrl.startsWith('/api/share/');
  let isSafeOriginMatch = false;
  if (!isSafeRelative && /^https?:\/\//.test(launchUrl)) {
    try {
      isSafeOriginMatch = new URL(launchUrl).origin === new URL(frameOrigin).origin;
    } catch {
      isSafeOriginMatch = false;
    }
  }
  if (!isSafeRelative && !isSafeOriginMatch) {
    throw new PreviewContractValidationError('preview-office-launch-origin-mismatch');
  }
  const rawFormFields =
    obj.form_fields && typeof obj.form_fields === 'object' && !Array.isArray(obj.form_fields)
      ? (obj.form_fields as Record<string, unknown>)
      : null;
  const formFields: Record<string, string> | undefined = rawFormFields
    ? Object.fromEntries(
        Object.entries(rawFormFields).filter(
          (kv): kv is [string, string] => typeof kv[0] === 'string' && typeof kv[1] === 'string',
        ),
      )
    : undefined;
  return {
    engine_provider: provider as OfficeEngineProvider,
    session_id: String(obj.session_id ?? ''),
    mode: mode as OfficeSessionMode,
    launch_url: launchUrl,
    frame_origin: frameOrigin,
    wopi_src: typeof obj.wopi_src === 'string' ? obj.wopi_src : null,
    access_token: typeof obj.access_token === 'string' ? obj.access_token : undefined,
    access_token_ttl: typeof obj.access_token_ttl === 'number' ? obj.access_token_ttl : undefined,
    expires_at: Number(obj.expires_at ?? 0),
    readonly: Boolean(obj.readonly ?? true),
    supports_present: Boolean(obj.supports_present ?? false),
    supports_edit: Boolean(obj.supports_edit ?? false),
    supports_theme: Boolean(obj.supports_theme ?? false),
    supports_compact_ui: Boolean(obj.supports_compact_ui ?? false),
    theme: obj.theme === 'dark' || obj.theme === 'light' ? obj.theme : undefined,
    ui_mode: obj.ui_mode === 'compact' || obj.ui_mode === 'tabbed' ? obj.ui_mode : undefined,
    form_fields: formFields,
    config:
      obj.config && typeof obj.config === 'object' && !Array.isArray(obj.config)
        ? (obj.config as Record<string, unknown>)
        : null,
    degraded_reason: typeof obj.degraded_reason === 'string' ? obj.degraded_reason : null,
  };
}

const OFFICE_PATCH_OP_SET = new Set<string>([
  'xlsx_set_cell',
  'docx_set_paragraph',
  'pptx_set_text',
  'pptx_set_notes',
  'pptx_reorder_slides',
]);

function parseOptionalOfficePatch(raw: unknown): OfficePatchCapability | null {
  if (raw === null || raw === undefined) return null;
  if (typeof raw !== 'object' || Array.isArray(raw)) return null;
  const obj = raw as Record<string, unknown>;
  const modelUrl = assertOptionalRelativeApiUrl(obj.model_url);
  const patchUrl = assertOptionalRelativeApiUrl(obj.patch_url);
  if (!modelUrl || !patchUrl) return null;
  const ops = Array.isArray(obj.operations)
    ? obj.operations.map(String).filter((op): op is OfficePatchOperationKind => OFFICE_PATCH_OP_SET.has(op))
    : [];
  const modes = Array.isArray(obj.save_modes)
    ? obj.save_modes.map(String).filter((m): m is SaveMode => SAVE_MODE_SET.has(m))
    : [];
  if (ops.length === 0 || modes.length === 0) return null;
  return {
    schema_version: Number(obj.schema_version ?? 1),
    model_url: modelUrl,
    patch_url: patchUrl,
    operations: ops,
    save_modes: modes,
    max_source_bytes: Number(obj.max_source_bytes ?? 0),
    max_patch_bytes: Number(obj.max_patch_bytes ?? 262144),
    max_operations: Number(obj.max_operations ?? 100),
    requires_cas: Boolean(obj.requires_cas ?? true),
    version_token: String(obj.version_token ?? ''),
  };
}

export function parseOptionalDynamicWatermark(raw: unknown): DynamicWatermarkPayload | null {
  if (raw === null || raw === undefined) return null;
  const o = assertObject(raw, 'preview-invalid-watermark');
  const enabled = assertBool(o.enabled ?? false, 'watermark.enabled');
  if (!enabled) return null;
  const enforced = assertBool(o.enforced ?? false, 'watermark.enforced');
  const primaryText = typeof o.primary_text === 'string' ? o.primary_text.trim().slice(0, 160) : '';
  if (!primaryText) {
    throw new PreviewContractValidationError('preview-invalid-watermark-text');
  }
  const secondaryText = typeof o.secondary_text === 'string' ? o.secondary_text.trim().slice(0, 160) : '';
  const rawOpacity = Number(o.opacity);
  if (!Number.isFinite(rawOpacity) || rawOpacity < 0.04 || rawOpacity > 0.35) {
    throw new PreviewContractValidationError('preview-invalid-watermark-opacity');
  }
  const rawAngle = Number(o.angle_deg);
  if (!Number.isFinite(rawAngle) || rawAngle < -60 || rawAngle > 60) {
    throw new PreviewContractValidationError('preview-invalid-watermark-angle');
  }
  const issuedAt = typeof o.issued_at === 'string' ? o.issued_at.trim().slice(0, 64) : '';
  return {
    enabled: true,
    enforced,
    primary_text: primaryText,
    secondary_text: secondaryText,
    opacity: Math.round(rawOpacity * 1000) / 1000,
    angle_deg: Math.round(rawAngle),
    issued_at: issuedAt,
  };
}

export function parseWatermarkPolicyConfig(raw: unknown): WatermarkPolicyConfigData {
  if (raw === null || raw === undefined) {
    return {
      enabled: false,
      apply_to_workspace: false,
      apply_to_share: true,
      enforced: false,
      text_template: '{tenant_id} · {viewer} · {timestamp}',
      opacity: 0.14,
      angle_deg: -28,
      include_timestamp: true,
      include_viewer_id: true,
      include_share_id: true,
    };
  }
  const o = assertObject(raw, 'preview-watermark-policy-must-be-object');
  const rawOpacity = o.opacity === undefined ? 0.14 : Number(o.opacity);
  if (!Number.isFinite(rawOpacity)) {
    throw new PreviewContractValidationError('preview-watermark-invalid-opacity');
  }
  const rawAngle = o.angle_deg === undefined ? -28 : Number(o.angle_deg);
  if (!Number.isFinite(rawAngle)) {
    throw new PreviewContractValidationError('preview-watermark-invalid-angle');
  }
  const rawTpl = o.text_template === undefined ? '{tenant_id} · {viewer} · {timestamp}' : o.text_template;
  if (typeof rawTpl !== 'string') {
    throw new PreviewContractValidationError('preview-watermark-invalid-template');
  }
  const sanitizedTpl = rawTpl.replace(/[\x00-\x1f\x7f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 160);
  return {
    enabled: assertBool(o.enabled ?? false, 'watermark.enabled'),
    apply_to_workspace: assertBool(o.apply_to_workspace ?? false, 'watermark.apply_to_workspace'),
    apply_to_share: assertBool(o.apply_to_share ?? true, 'watermark.apply_to_share'),
    enforced: assertBool(o.enforced ?? false, 'watermark.enforced'),
    text_template: sanitizedTpl || '{tenant_id} · {viewer} · {timestamp}',
    opacity: Math.round(Math.max(0.04, Math.min(0.35, rawOpacity)) * 1000) / 1000,
    angle_deg: Math.max(-60, Math.min(60, Math.round(rawAngle))),
    include_timestamp: assertBool(o.include_timestamp ?? true, 'watermark.include_timestamp'),
    include_viewer_id: assertBool(o.include_viewer_id ?? true, 'watermark.include_viewer_id'),
    include_share_id: assertBool(o.include_share_id ?? true, 'watermark.include_share_id'),
  };
}

function parseOptionalOfficeSession(raw: unknown): OfficeSessionInfo | null {
  if (raw === null || raw === undefined) return null;
  return parseOfficeSessionResponse(raw);
}

function parseStrictSource(sourceObj: Record<string, unknown>): PreviewSource {
  const sourceKind = String(sourceObj.kind ?? '');
  if (!SOURCE_KIND_SET.has(sourceKind)) {
    throw new PreviewContractValidationError('preview-unknown-enum:source.kind', sourceKind);
  }
  const reqStr = (k: string): string => {
    const v = sourceObj[k];
    if (typeof v !== 'string' || !v.trim()) {
      throw new PreviewContractValidationError(`preview-source-missing:${k}`);
    }
    return v.trim();
  };
  if (sourceKind === 'sandbox_file') {
    return { kind: 'sandbox_file', session_id: reqStr('session_id'), path: reqStr('path') };
  }
  if (sourceKind === 'delivery_revision') {
    return {
      kind: 'delivery_revision',
      session_id: reqStr('session_id'),
      revision_id: reqStr('revision_id'),
      ...(typeof sourceObj.asset_id === 'string' && sourceObj.asset_id.trim()
        ? { asset_id: sourceObj.asset_id.trim() }
        : {}),
    };
  }
  if (sourceKind === 'snippet') {
    return {
      kind: 'snippet',
      session_id: reqStr('session_id'),
      message_id: reqStr('message_id'),
      ...(typeof sourceObj.branch_id === 'string' && sourceObj.branch_id.trim()
        ? { branch_id: sourceObj.branch_id.trim() }
        : {}),
      ...(typeof sourceObj.snippet_index === 'number' ? { snippet_index: sourceObj.snippet_index } : {}),
    };
  }
  if (sourceKind === 'object_storage') {
    return {
      kind: 'object_storage',
      tenant_id: reqStr('tenant_id'),
      connection_id: reqStr('connection_id'),
      object_key: reqStr('object_key'),
      ...(typeof sourceObj.bucket === 'string' && sourceObj.bucket.trim() ? { bucket: sourceObj.bucket.trim() } : {}),
      ...(typeof sourceObj.version_id === 'string' && sourceObj.version_id.trim()
        ? { version_id: sourceObj.version_id.trim() }
        : {}),
    };
  }
  if (sourceKind === 'share_snapshot') {
    return {
      kind: 'share_snapshot',
      share_id: reqStr('share_id'),
      item_id: reqStr('item_id'),
    };
  }
  return {
    kind: 'cloud_fs',
    tenant_id: reqStr('tenant_id'),
    connection_id: reqStr('connection_id'),
    relative_path: reqStr('relative_path'),
  };
}

/**
 * Fail-closed validator for server-issued `PreviewDescriptor` payloads.
 * Rejects unknown enums, higher schema_version, weak ETags, external URLs,
 * missing authorization projections, missing source fields, and conflicting states.
 */
export function parsePreviewDescriptor(raw: unknown): PreviewDescriptor {
  const obj = assertObject(raw, 'preview-descriptor-must-be-object');
  const sv = assertSchemaVersion(obj);

  const descriptorId = typeof obj.descriptor_id === 'string' ? obj.descriptor_id.trim() : '';
  const filename = typeof obj.filename === 'string' ? obj.filename.trim() : '';
  if (!descriptorId || !filename) {
    throw new PreviewContractValidationError('preview-descriptor-missing-identity');
  }

  const sourceObj = assertObject(obj.source, 'preview-source-must-be-object');
  const parsedSource = parseStrictSource(sourceObj);
  const sourceKind = parsedSource.kind;

  const repObj = assertObject(obj.representation, 'preview-representation-must-be-object');
  const format = String(repObj.format ?? '');
  const transport = String(repObj.transport_kind ?? '');
  const isolation = String(repObj.isolation_tier ?? '');
  const role = String(repObj.role ?? '');
  if (!FORMAT_SET.has(format)) {
    throw new PreviewContractValidationError('preview-unknown-enum:format', format);
  }
  if (!TRANSPORT_SET.has(transport)) {
    throw new PreviewContractValidationError('preview-unknown-enum:transport_kind', transport);
  }
  if (!ISOLATION_SET.has(isolation)) {
    throw new PreviewContractValidationError('preview-unknown-enum:isolation_tier', isolation);
  }
  if (role !== 'source' && role !== 'derived') {
    throw new PreviewContractValidationError('preview-unknown-enum:role', role);
  }

  const etag = typeof repObj.etag === 'string' ? repObj.etag.trim() : '';
  if (!etag || etag.startsWith('W/') || etag.startsWith('w/') || !etag.startsWith('"') || !etag.endsWith('"')) {
    throw new PreviewContractValidationError('preview-weak-or-invalid-etag');
  }

  const truncated = assertBool(repObj.truncated ?? false, 'representation.truncated');
  if (truncated && (format === 'html' || format === 'svg') && isolation === 'isolated_origin_iframe') {
    throw new PreviewContractValidationError('preview-conflicting-isolation', 'truncated-markup-cannot-be-interactive');
  }

  const actionsObj = assertObject(obj.allowed_actions, 'preview-missing-allowed-actions');
  const allowedActions: AllowedActions = {
    read: assertBool(actionsObj.read, 'allowed_actions.read'),
    probe: assertBool(actionsObj.probe, 'allowed_actions.probe'),
    convert: assertBool(actionsObj.convert, 'allowed_actions.convert'),
    render: assertBool(actionsObj.render, 'allowed_actions.render'),
    edit_in_place: assertBool(actionsObj.edit_in_place, 'allowed_actions.edit_in_place'),
    save_as_new_revision: assertBool(actionsObj.save_as_new_revision, 'allowed_actions.save_as_new_revision'),
    save_as_copy: assertBool(actionsObj.save_as_copy, 'allowed_actions.save_as_copy'),
    download: assertBool(actionsObj.download, 'allowed_actions.download'),
    interactive_html: assertBool(actionsObj.interactive_html, 'allowed_actions.interactive_html'),
    present:
      actionsObj.present === undefined
        ? false
        : assertBool(actionsObj.present, 'allowed_actions.present'),
  };

  if (isolation === 'isolated_origin_iframe' && !allowedActions.interactive_html) {
    throw new PreviewContractValidationError('preview-conflicting-isolation', 'interactive-without-grant');
  }

  const editObj = assertObject(obj.edit_capability, 'preview-missing-edit-capability');
  const editMode = String(editObj.edit_mode ?? '');
  if (!EDIT_MODE_SET.has(editMode)) {
    throw new PreviewContractValidationError('preview-unknown-enum:edit_mode', editMode);
  }
  const rawSaveModes = Array.isArray(editObj.save_modes) ? editObj.save_modes : null;
  if (!rawSaveModes) {
    throw new PreviewContractValidationError('preview-invalid-save-modes');
  }
  const saveModes: SaveMode[] = [];
  for (const m of rawSaveModes) {
    const ms = String(m);
    if (!SAVE_MODE_SET.has(ms)) {
      throw new PreviewContractValidationError('preview-unknown-enum:save_mode', ms);
    }
    saveModes.push(ms as SaveMode);
  }
  if (editMode === 'none' && saveModes.length > 0) {
    throw new PreviewContractValidationError('preview-conflicting-edit-capability', 'none-with-save-modes');
  }
  if (sourceKind === 'delivery_revision' && saveModes.includes('in_place_overwrite')) {
    throw new PreviewContractValidationError('preview-immutable-delivery-overwrite-forbidden');
  }

  const contentUrl = assertRelativeApiUrl(obj.content_url, 'content_url');
  const downloadUrl = assertRelativeApiUrl(obj.download_url, 'download_url');

  return {
    schema_version: sv,
    descriptor_id: descriptorId,
    filename,
    source: parsedSource,
    representation: {
      representation_id: String(repObj.representation_id ?? ''),
      role: role as 'source' | 'derived',
      format: format as PreviewFormat,
      mime_type: String(repObj.mime_type ?? 'application/octet-stream'),
      transport_kind: transport as TransportKind,
      isolation_tier: isolation as IsolationTier,
      byte_length: Number(repObj.byte_length ?? 0),
      version_token: String(repObj.version_token ?? ''),
      etag,
      content_digest: String(repObj.content_digest ?? ''),
      truncated,
      size_limit_bytes: Number(repObj.size_limit_bytes ?? 0),
      page_count: typeof repObj.page_count === 'number' ? repObj.page_count : null,
      sheet_names: Array.isArray(repObj.sheet_names) ? repObj.sheet_names.map(String) : [],
      media_metadata:
        repObj.media_metadata && typeof repObj.media_metadata === 'object'
          ? (repObj.media_metadata as Record<string, unknown>)
          : {},
      closure_digest: typeof repObj.closure_digest === 'string' ? repObj.closure_digest : null,
      converter_id: typeof repObj.converter_id === 'string' ? repObj.converter_id : null,
      converter_version: typeof repObj.converter_version === 'string' ? repObj.converter_version : null,
      degraded_reason: typeof repObj.degraded_reason === 'string' ? repObj.degraded_reason : null,
    },
    allowed_actions: allowedActions,
    edit_capability: {
      edit_mode: editMode as EditMode,
      save_modes: saveModes,
      max_edit_bytes: Number(editObj.max_edit_bytes ?? 0),
      requires_cas: Boolean(editObj.requires_cas ?? true),
      version_token: typeof editObj.version_token === 'string' ? editObj.version_token : null,
      readonly_reason: typeof editObj.readonly_reason === 'string' ? editObj.readonly_reason : null,
    },
    inline_text: typeof obj.inline_text === 'string' ? obj.inline_text : null,
    outline: Array.isArray(obj.outline)
      ? (obj.outline as Array<{ title: string; level?: number; page?: number }>)
      : [],
    content_url: contentUrl,
    download_url: downloadUrl,
    pages_url_template: assertOptionalRelativeApiUrl(obj.pages_url_template),
    sheets_url_template: assertOptionalRelativeApiUrl(obj.sheets_url_template),
    poster_url: assertOptionalRelativeApiUrl(obj.poster_url),
    presentation_scene_url: assertOptionalStrictRelativeApiUrl(
      obj.presentation_scene_url,
      'presentation_scene_url',
      '/presentation-scene',
    ),
    text_window_url: assertOptionalStrictRelativeApiUrl(obj.text_window_url, 'text_window_url', '/text-window'),
    search_url: assertOptionalStrictRelativeApiUrl(obj.search_url, 'search_url', '/search'),
    edit_source_url: assertOptionalStrictRelativeApiUrl(obj.edit_source_url, 'edit_source_url', '/edit-source'),
    storage_backing: (() => {
      if (obj.storage_backing === undefined || obj.storage_backing === null) return undefined;
      if (typeof obj.storage_backing !== 'string' || !STORAGE_BACKING_SET.has(obj.storage_backing)) {
        throw new PreviewContractValidationError('preview-unknown-enum:storage_backing', String(obj.storage_backing));
      }
      return obj.storage_backing as StorageBacking;
    })(),
    render_mode: (() => {
      if (obj.render_mode === undefined || obj.render_mode === null) return undefined;
      if (typeof obj.render_mode !== 'string' || !RENDER_MODE_SET.has(obj.render_mode)) {
        throw new PreviewContractValidationError('preview-unknown-enum:render_mode', String(obj.render_mode));
      }
      return obj.render_mode as RenderMode;
    })(),
    digest_kind: (() => {
      if (obj.digest_kind === undefined || obj.digest_kind === null) return undefined;
      if (typeof obj.digest_kind !== 'string' || !DIGEST_KIND_SET.has(obj.digest_kind)) {
        throw new PreviewContractValidationError('preview-unknown-enum:digest_kind', String(obj.digest_kind));
      }
      return obj.digest_kind as DigestKind;
    })(),
    supports_page_thumbnails:
      obj.supports_page_thumbnails === undefined
        ? undefined
        : assertBool(obj.supports_page_thumbnails, 'supports_page_thumbnails'),
    page_sizes: parseOptionalPageSizes(obj.page_sizes),
    edit_limits: parseOptionalEditLimits(obj.edit_limits),
    structure_validated:
      obj.structure_validated === undefined || obj.structure_validated === null
        ? undefined
        : assertBool(obj.structure_validated, 'structure_validated'),
    job: (obj.job as PreviewJobDescriptor | null) ?? null,
    policy_version: Number(obj.policy_version ?? 0),
    session_generation: Number(obj.session_generation ?? 1),
    capability_mode: String(obj.capability_mode ?? 'minimal_local'),
    degraded_reason: typeof obj.degraded_reason === 'string' ? obj.degraded_reason : null,
    office_engine_provider:
      typeof obj.office_engine_provider === 'string' && OFFICE_PROVIDER_SET.has(obj.office_engine_provider)
        ? (obj.office_engine_provider as OfficeEngineProvider)
        : null,
    office_session_url:
      sourceKind === 'share_snapshot'
        ? (() => {
            if (obj.office_session_url !== null && obj.office_session_url !== undefined && obj.office_session_url !== '') {
              throw new PreviewContractValidationError('preview-share-office-session-forbidden');
            }
            return null;
          })()
        : assertOptionalRelativeApiUrl(obj.office_session_url),
    office_session: parseOptionalOfficeSession(obj.office_session),
    office_patch: parseOptionalOfficePatch(obj.office_patch),
    allow_fallback_to_pages: typeof obj.allow_fallback_to_pages === 'boolean' ? obj.allow_fallback_to_pages : true,
    watermark: parseOptionalDynamicWatermark(obj.watermark),
  };
}

/**
 * Compute the effective isolation tier as the strictest intersection of server descriptor,
 * browser capabilities (`credentialless` + dedicated cross-site HTTPS origin), and truncation guard.
 * Renderers may only narrow privilege, never widen it.
 */
export function resolveEffectiveIsolationTier(
  descriptor: PreviewDescriptor,
  opts: {
    hasDedicatedCrossSiteOrigin: boolean;
    supportsCredentiallessIframe: boolean;
  },
): IsolationTier {
  const { format, isolation_tier, truncated } = descriptor.representation;
  // Truncated HTML/SVG MUST fall back to source-only trusted_ui
  if (truncated && (format === 'html' || format === 'svg')) {
    return 'trusted_ui';
  }
  if (isolation_tier === 'isolated_origin_iframe') {
    if (
      descriptor.allowed_actions.interactive_html &&
      opts.hasDedicatedCrossSiteOrigin &&
      opts.supportsCredentiallessIframe
    ) {
      return 'isolated_origin_iframe';
    }
    return 'static_sandbox_iframe';
  }
  return isolation_tier;
}

/**
 * Compare two PreviewDescriptors for semantic content/policy equality (ignoring newly minted
 * descriptor_id) so background revalidation does not destroy and remount mounted iframes/viewers.
 */
export function isSamePreviewContent(a: PreviewDescriptor | null, b: PreviewDescriptor | null): boolean {
  if (!a || !b) return false;
  return (
    a.representation.version_token === b.representation.version_token &&
    a.representation.etag === b.representation.etag &&
    a.representation.byte_length === b.representation.byte_length &&
    a.policy_version === b.policy_version &&
    a.session_generation === b.session_generation &&
    a.allowed_actions.read === b.allowed_actions.read &&
    a.allowed_actions.render === b.allowed_actions.render &&
    a.allowed_actions.edit_in_place === b.allowed_actions.edit_in_place &&
    a.allowed_actions.interactive_html === b.allowed_actions.interactive_html &&
    (a.job?.state ?? null) === (b.job?.state ?? null) &&
    (a.inline_text ?? null) === (b.inline_text ?? null)
  );
}
