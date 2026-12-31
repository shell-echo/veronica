"""Pure contract, policy validation, and narrow port interfaces for Veronica Preview & Edit.

Zero external dependencies (Python 3.14+ stdlib only).

Architecture authority:
  Blueprint -> Contract -> Application -> Adapters / Dedicated Services

Honesty boundary:
  This module encodes candidate preview, multi-storage, and edit semantics derived from
  BP01, BP02, BP03, BP03R2, BP03R3, and BP04. Formal upstream Blueprint revision acceptance
  and production qualification gates (`ContractArtifactGate`, `PlatformIntegrationGate`,
  `ProductionApproval`) have NOT been executed. High-risk production features (interactive
  cross-origin HTML, raw inline PDF, external save-as) default to fail-closed (`False`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import re
import time
from typing import Any, Dict, FrozenSet, Iterator, Mapping, Optional, Protocol, Sequence, Tuple, runtime_checkable

from veronica.capability_policy import validate_policy_identifier


CURRENT_PREVIEW_SCHEMA_VERSION = 1
TENANT_DEFAULT_SCOPE_KEY = '__tenant__'

# ── Orthogonal Contract Enums ────────────────────────────────────────────────

PREVIEW_SOURCE_KINDS: Tuple[str, ...] = (
    'sandbox_file',
    'delivery_revision',
    'snippet',
    'object_storage',
    'cloud_fs',
    'share_snapshot',
)

PREVIEW_FORMATS: Tuple[str, ...] = (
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
)

TRANSPORT_KINDS: Tuple[str, ...] = (
    'inline',
    'range_stream',
    'derived_artifact',
)

ISOLATION_TIERS: Tuple[str, ...] = (
    'trusted_ui',
    'media_element',
    'static_sandbox_iframe',
    'isolated_origin_iframe',
    'office_engine_frame',
)

EDIT_MODES: Tuple[str, ...] = (
    'none',
    'direct_text',
    'structured_or_source',
    'source_only',
    'office_session',
)

OFFICE_FORMATS: Tuple[str, ...] = (
    'docx',
    'pptx',
    'xlsx',
    'odt',
    'odp',
    'ods',
)

# OOXML & ODF formats backed by full pure-stdlib pre-write content safety inspection
# (blocking macros, scripts, event listeners, encryption, OLE/DDE/external links, XXE, and unknown members).
WRITABLE_OFFICE_FORMATS: Tuple[str, ...] = (
    'docx',
    'pptx',
    'xlsx',
    'odt',
    'odp',
    'ods',
)

OFFICE_ENGINE_PROVIDERS: Tuple[str, ...] = (
    'minimal_local',
    'raster_worker',
    'collabora_wopi',
    'onlyoffice',
    'wps_weboffice',
)

OFFICE_FALLBACK_POLICIES: Tuple[str, ...] = (
    'fallback_to_raster',
    'fallback_to_minimal',
    'fail_closed',
)

OFFICE_SESSION_MODES: Tuple[str, ...] = (
    'view',
    'edit',
    'present',
)

SAVE_MODES: Tuple[str, ...] = (
    'in_place_overwrite',
    'save_as_new_revision',
    'save_as_copy',
)

PREVIEW_JOB_STATES: Tuple[str, ...] = (
    'queued',
    'running',
    'completed',
    'failed',
    'cancelled',
    'revoked',
)

PREVIEW_REFRESH_STATES: Tuple[str, ...] = (
    'refreshed',
    'pending',
    'unavailable',
    'not_applicable',
)

STORAGE_BACKEND_KINDS: Tuple[str, ...] = (
    'object_storage',
    'cloud_fs',
)

OBJECT_STORAGE_PROVIDERS: Tuple[str, ...] = (
    's3',
    'oss',
    'gcs',
    'minio',
    's3_compatible',
)

CLOUD_FS_PROVIDERS: Tuple[str, ...] = (
    'nfs',
    'efs',
    'cfs',
    'managed_drive',
    'local_fixture',
)

STORAGE_CONNECTION_STATES: Tuple[str, ...] = (
    'draft',
    'verified',
    'active',
    'draining',
    'disabled',
    'archived',
)

STORAGE_ALLOWED_OPERATIONS: Tuple[str, ...] = (
    'read',
    'overwrite',
    'create_copy',
)

ERASURE_STATES: Tuple[str, ...] = (
    'active',
    'access_blocked',
    'cleanup_pending',
    'verified_erased',
)

DEFAULT_EDIT_MODE_BY_FORMAT: Mapping[str, str] = {
    'code': 'direct_text',
    'text': 'direct_text',
    'markdown': 'direct_text',
    'json': 'structured_or_source',
    'yaml': 'structured_or_source',
    'csv': 'structured_or_source',
    'tsv': 'structured_or_source',
    'html': 'source_only',
    'svg': 'source_only',
    'image': 'none',
    'pdf': 'none',
    'video': 'none',
    'audio': 'none',
    'docx': 'none',
    'pptx': 'none',
    'xlsx': 'none',
    'odt': 'none',
    'odp': 'none',
    'ods': 'none',
    'binary': 'none',
}

DEFAULT_ISOLATION_TIER_BY_FORMAT: Mapping[str, str] = {
    'code': 'trusted_ui',
    'text': 'trusted_ui',
    'markdown': 'trusted_ui',
    'json': 'trusted_ui',
    'yaml': 'trusted_ui',
    'csv': 'trusted_ui',
    'tsv': 'trusted_ui',
    'html': 'static_sandbox_iframe',
    'svg': 'static_sandbox_iframe',
    'image': 'media_element',
    'pdf': 'trusted_ui',
    'video': 'media_element',
    'audio': 'media_element',
    'docx': 'trusted_ui',
    'pptx': 'trusted_ui',
    'xlsx': 'trusted_ui',
    'odt': 'trusted_ui',
    'odp': 'trusted_ui',
    'ods': 'trusted_ui',
    'binary': 'trusted_ui',
}

DEFAULT_TRANSPORT_BY_FORMAT: Mapping[str, str] = {
    'code': 'inline',
    'text': 'inline',
    'markdown': 'inline',
    'json': 'inline',
    'yaml': 'inline',
    'csv': 'inline',
    'tsv': 'inline',
    'html': 'inline',
    'svg': 'inline',
    'image': 'derived_artifact',
    'pdf': 'derived_artifact',
    'video': 'range_stream',
    'audio': 'range_stream',
    'docx': 'derived_artifact',
    'pptx': 'derived_artifact',
    'xlsx': 'derived_artifact',
    'odt': 'derived_artifact',
    'odp': 'derived_artifact',
    'ods': 'derived_artifact',
    'binary': 'derived_artifact',
}

# Hard safety ceilings (cannot be exceeded by tenant or app policy overrides)
HARD_MAX_FILE_BYTES = 4 * 1024 * 1024 * 1024   # 4 GiB for streamed/chunked sources
HARD_MAX_INLINE_BYTES = 2 * 1024 * 1024        # 2 MiB inline text cap
HARD_MAX_EDIT_BYTES = 4 * 1024 * 1024          # 4 MiB text/source edit payload cap
HARD_MAX_OFFICE_EDIT_BYTES = 50 * 1024 * 1024  # 50 MiB Boundary-4 Office binary writeback cap
HARD_MAX_PAGES = 5000
HARD_MAX_RENDER_WINDOW_PAGES = 16
DEFAULT_RENDER_WINDOW_PAGES = 4
HARD_MAX_SHEETS = 64
HARD_MAX_SHEET_ROWS = 50_000
HARD_MAX_SHEET_COLS = 256
MAX_REASON_LEN = 240

DEFAULT_MAX_FILE_BYTES = 64 * 1024 * 1024      # 64 MiB default per-file cap
DEFAULT_MAX_EDIT_BYTES = 1 * 1024 * 1024       # 1 MiB default edit cap
DEFAULT_MAX_PAGES = 100
DEFAULT_MAX_SHARE_TOTAL_BYTES = 256 * 1024 * 1024  # 256 MiB default per-share total bytes cap

STORAGE_BACKINGS: Tuple[str, ...] = (
    'chunked_store',
    'live_pinned_range',
)

RENDER_MODES: Tuple[str, ...] = (
    'inline',
    'windowed',
    'stream_only',
    'minimal',
)

DIGEST_KINDS: Tuple[str, ...] = (
    'scoped_content_digest',
    'scoped_version_validator',
    'unavailable',
)

_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z')
_SAFE_BUCKET_RE = re.compile(r'^[a-z0-9][a-z0-9._-]{1,62}\Z')
_SAFE_DIGEST_RE = re.compile(r'^[a-f0-9]{64}\Z')
_SAFE_VERSION_TOKEN_RE = re.compile(r'^[A-Za-z0-9._:~+=-]{8,256}\Z')
_SAFE_IDEMPOTENCY_RE = re.compile(r'^[A-Za-z0-9._:-]{8,128}\Z')


class PreviewContractError(ValueError):
    """Fail-closed contract validation error with stable machine error code."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}:{detail}' if detail else code)


# ── Primitive Validators ─────────────────────────────────────────────────────

def _require_schema_version(payload: Mapping[str, Any], prefix: str = 'preview') -> int:
    raw = payload.get('schema_version', CURRENT_PREVIEW_SCHEMA_VERSION)
    if type(raw) is not int or raw < 1:
        raise PreviewContractError(f'{prefix}-invalid-schema-version')
    if raw > CURRENT_PREVIEW_SCHEMA_VERSION:
        raise PreviewContractError(f'{prefix}-unsupported-schema-version', str(raw))
    return raw


def _require_enum(value: Any, allowed: Tuple[str, ...], field_name: str) -> str:
    if not isinstance(value, str):
        raise PreviewContractError(f'preview-invalid-enum:{field_name}')
    cleaned = value.strip().lower()
    if cleaned not in allowed:
        raise PreviewContractError(f'preview-unknown-enum:{field_name}', cleaned)
    return cleaned


def _require_bool(value: Any, field_name: str) -> bool:
    if type(value) is not bool:
        raise PreviewContractError(f'preview-invalid-bool:{field_name}')
    return value


def _require_int_range(value: Any, low: int, high: int, field_name: str) -> int:
    if type(value) is not int or value < low or value > high:
        raise PreviewContractError(f'preview-invalid-range:{field_name}')
    return value


def _require_id(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PreviewContractError(f'preview-missing-id:{field_name}')
    cleaned = value.strip()
    if '..' in cleaned or _SAFE_ID_RE.fullmatch(cleaned) is None:
        raise PreviewContractError(f'preview-invalid-id:{field_name}')
    return cleaned


def normalize_relative_path(path: Any, *, field_name: str = 'relative_path', allow_empty: bool = False) -> str:
    """Normalize a POSIX relative path and fail-closed on traversal, null bytes, or backslashes."""
    if not isinstance(path, str):
        raise PreviewContractError(f'preview-invalid-path:{field_name}')
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in path) or '\\' in path:
        raise PreviewContractError(f'preview-unsafe-path:{field_name}')
    cleaned = path.strip()
    if cleaned.startswith('/'):
        raise PreviewContractError(f'preview-absolute-path-forbidden:{field_name}')
    if not cleaned:
        if allow_empty:
            return ''
        raise PreviewContractError(f'preview-empty-path:{field_name}')
    parts = [p for p in cleaned.split('/') if p]
    if not parts:
        if allow_empty:
            return ''
        raise PreviewContractError(f'preview-empty-path:{field_name}')
    for seg in parts:
        if seg in ('.', '..'):
            raise PreviewContractError(f'preview-path-traversal:{field_name}')
    return '/'.join(parts)


def normalize_sandbox_path(path: Any) -> str:
    """Validate an absolute sandbox workspace path without traversal or control characters."""
    if not isinstance(path, str) or not path.startswith('/'):
        raise PreviewContractError('preview-invalid-sandbox-path')
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in path) or '\\' in path:
        raise PreviewContractError('preview-unsafe-sandbox-path')
    parts = [p for p in path.split('/') if p]
    if not parts or any(p in ('.', '..') for p in parts):
        raise PreviewContractError('preview-sandbox-path-traversal')
    return '/' + '/'.join(parts)


def validate_version_token(token: Any, *, field_name: str = 'version_token') -> str:
    if not isinstance(token, str) or _SAFE_VERSION_TOKEN_RE.fullmatch(token.strip()) is None:
        raise PreviewContractError(f'preview-invalid-{field_name}')
    return token.strip()


def validate_idempotency_key(key: Any) -> str:
    if not isinstance(key, str) or _SAFE_IDEMPOTENCY_RE.fullmatch(key.strip()) is None:
        raise PreviewContractError('preview-invalid-idempotency-key')
    return key.strip()


def scope_key_for_app(app_id: Optional[str]) -> Tuple[str, Optional[str]]:
    if app_id is None:
        return TENANT_DEFAULT_SCOPE_KEY, None
    if not isinstance(app_id, str) or not app_id.strip():
        raise PreviewContractError('preview-invalid-app-id')
    norm = validate_policy_identifier(app_id.strip(), 'app_id')
    return f'app:{norm}', norm


# ── PreviewSource ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class PreviewSource:
    """Strictly typed source locator separating the five supported storage domains."""

    kind: str
    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION
    session_id: Optional[str] = None
    # sandbox_file
    path: Optional[str] = None
    # delivery_revision
    revision_id: Optional[str] = None
    asset_id: Optional[str] = None
    # snippet (server re-locates by session/branch/message; client text is untrusted)
    branch_id: Optional[str] = None
    message_id: Optional[str] = None
    snippet_index: Optional[int] = None
    # object_storage
    tenant_id: Optional[str] = None
    connection_id: Optional[str] = None
    bucket: Optional[str] = None
    object_key: Optional[str] = None
    version_id: Optional[str] = None
    # cloud_fs
    relative_path: Optional[str] = None
    # share_snapshot (read-only isolated external share projection)
    share_id: Optional[str] = None
    item_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            'schema_version': self.schema_version,
            'kind': self.kind,
        }
        for key in (
            'session_id',
            'path',
            'revision_id',
            'asset_id',
            'branch_id',
            'message_id',
            'snippet_index',
            'tenant_id',
            'connection_id',
            'bucket',
            'object_key',
            'version_id',
            'relative_path',
            'share_id',
            'item_id',
        ):
            val = getattr(self, key)
            if val is not None:
                out[key] = val
        return out

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> 'PreviewSource':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-source-must-be-object')
        sv = _require_schema_version(payload, 'preview-source')
        kind = _require_enum(payload.get('kind'), PREVIEW_SOURCE_KINDS, 'source.kind')

        if kind == 'sandbox_file':
            session_id = _require_id(payload.get('session_id'), 'session_id')
            path = normalize_sandbox_path(payload.get('path'))
            return cls(schema_version=sv, kind=kind, session_id=session_id, path=path)

        if kind == 'delivery_revision':
            session_id = _require_id(payload.get('session_id'), 'session_id')
            revision_id = _require_id(payload.get('revision_id'), 'revision_id')
            raw_asset = payload.get('asset_id')
            asset_id = _require_id(raw_asset, 'asset_id') if raw_asset is not None and str(raw_asset).strip() else None
            return cls(
                schema_version=sv,
                kind=kind,
                session_id=session_id,
                revision_id=revision_id,
                asset_id=asset_id,
            )

        if kind == 'snippet':
            session_id = _require_id(payload.get('session_id'), 'session_id')
            message_id = _require_id(payload.get('message_id'), 'message_id')
            raw_branch = payload.get('branch_id')
            branch_id = _require_id(raw_branch, 'branch_id') if raw_branch is not None and str(raw_branch).strip() else None
            raw_idx = payload.get('snippet_index', 0)
            snippet_index = _require_int_range(raw_idx, 0, 256, 'snippet_index')
            return cls(
                schema_version=sv,
                kind=kind,
                session_id=session_id,
                branch_id=branch_id,
                message_id=message_id,
                snippet_index=snippet_index,
            )

        if kind == 'object_storage':
            tenant_id = _require_id(payload.get('tenant_id'), 'tenant_id')
            connection_id = _require_id(payload.get('connection_id'), 'connection_id')
            raw_bucket = payload.get('bucket')
            bucket: Optional[str] = None
            if raw_bucket is not None and str(raw_bucket).strip():
                b_str = str(raw_bucket).strip()
                if _SAFE_BUCKET_RE.fullmatch(b_str) is None:
                    raise PreviewContractError('preview-invalid-bucket')
                bucket = b_str
            object_key = normalize_relative_path(payload.get('object_key') or payload.get('key'), field_name='object_key')
            raw_vid = payload.get('version_id')
            version_id = str(raw_vid).strip() if isinstance(raw_vid, str) and raw_vid.strip() else None
            if version_id is not None and (len(version_id) > 256 or any(ord(c) < 32 for c in version_id)):
                raise PreviewContractError('preview-invalid-version-id')
            return cls(
                schema_version=sv,
                kind=kind,
                tenant_id=tenant_id,
                connection_id=connection_id,
                bucket=bucket,
                object_key=object_key,
                version_id=version_id,
            )

        if kind == 'share_snapshot':
            share_id = _require_id(payload.get('share_id'), 'share_id')
            item_id = _require_id(payload.get('item_id'), 'item_id')
            return cls(
                schema_version=sv,
                kind=kind,
                share_id=share_id,
                item_id=item_id,
            )

        # cloud_fs
        tenant_id = _require_id(payload.get('tenant_id'), 'tenant_id')
        connection_id = _require_id(payload.get('connection_id'), 'connection_id')
        relative_path = normalize_relative_path(payload.get('relative_path'), field_name='relative_path')
        return cls(
            schema_version=sv,
            kind=kind,
            tenant_id=tenant_id,
            connection_id=connection_id,
            relative_path=relative_path,
        )


# ── AllowedActions, EditCapability, Representation, Job & Error ──────────────

@dataclass(frozen=True)
class AllowedActions:
    """Explicit per-operation authorization projection (BP03 + BP03R2 + policy)."""

    read: bool = False
    probe: bool = False
    convert: bool = False
    render: bool = False
    edit_in_place: bool = False
    save_as_new_revision: bool = False
    save_as_copy: bool = False
    download: bool = False
    interactive_html: bool = False
    present: bool = False

    def to_dict(self) -> Dict[str, bool]:
        return {
            'read': self.read,
            'probe': self.probe,
            'convert': self.convert,
            'render': self.render,
            'edit_in_place': self.edit_in_place,
            'save_as_new_revision': self.save_as_new_revision,
            'save_as_copy': self.save_as_copy,
            'download': self.download,
            'interactive_html': self.interactive_html,
            'present': self.present,
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> 'AllowedActions':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-allowed-actions-must-be-object')
        return cls(
            read=_require_bool(payload.get('read', False), 'allowed_actions.read'),
            probe=_require_bool(payload.get('probe', False), 'allowed_actions.probe'),
            convert=_require_bool(payload.get('convert', False), 'allowed_actions.convert'),
            render=_require_bool(payload.get('render', False), 'allowed_actions.render'),
            edit_in_place=_require_bool(payload.get('edit_in_place', False), 'allowed_actions.edit_in_place'),
            save_as_new_revision=_require_bool(payload.get('save_as_new_revision', False), 'allowed_actions.save_as_new_revision'),
            save_as_copy=_require_bool(payload.get('save_as_copy', False), 'allowed_actions.save_as_copy'),
            download=_require_bool(payload.get('download', False), 'allowed_actions.download'),
            interactive_html=_require_bool(payload.get('interactive_html', False), 'allowed_actions.interactive_html'),
            present=_require_bool(payload.get('present', False), 'allowed_actions.present'),
        )


@dataclass(frozen=True)
class EditCapability:
    """Server-authoritative edit eligibility & concurrency contract."""

    edit_mode: str = 'none'
    save_modes: Tuple[str, ...] = ()
    max_edit_bytes: int = DEFAULT_MAX_EDIT_BYTES
    requires_cas: bool = True
    version_token: Optional[str] = None
    readonly_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'edit_mode': self.edit_mode,
            'save_modes': list(self.save_modes),
            'max_edit_bytes': self.max_edit_bytes,
            'requires_cas': self.requires_cas,
            'version_token': self.version_token,
            'readonly_reason': self.readonly_reason,
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> 'EditCapability':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-edit-capability-must-be-object')
        edit_mode = _require_enum(payload.get('edit_mode', 'none'), EDIT_MODES, 'edit_mode')
        raw_modes = payload.get('save_modes', ())
        if not isinstance(raw_modes, (list, tuple)):
            raise PreviewContractError('preview-invalid-save-modes')
        modes = tuple(_require_enum(m, SAVE_MODES, 'save_mode') for m in raw_modes)
        if edit_mode == 'none' and modes:
            raise PreviewContractError('preview-conflicting-edit-capability', 'none-with-save-modes')
        max_cap = HARD_MAX_OFFICE_EDIT_BYTES if edit_mode == 'office_session' else HARD_MAX_EDIT_BYTES
        max_edit = _require_int_range(payload.get('max_edit_bytes', DEFAULT_MAX_EDIT_BYTES), 0, max_cap, 'max_edit_bytes')
        requires_cas = _require_bool(payload.get('requires_cas', True), 'requires_cas')
        raw_vt = payload.get('version_token')
        vt = validate_version_token(raw_vt) if raw_vt is not None else None
        raw_rr = payload.get('readonly_reason')
        rr = str(raw_rr).strip()[:160] if isinstance(raw_rr, str) and raw_rr.strip() else None
        return cls(
            edit_mode=edit_mode,
            save_modes=modes,
            max_edit_bytes=max_edit,
            requires_cas=requires_cas,
            version_token=vt,
            readonly_reason=rr,
        )


@dataclass(frozen=True)
class Representation:
    """Immutable descriptor of a source or derived representation."""

    representation_id: str
    role: str  # 'source' | 'derived'
    format: str
    mime_type: str
    transport_kind: str
    isolation_tier: str
    byte_length: int
    version_token: str
    etag: str
    content_digest: str
    truncated: bool = False
    size_limit_bytes: int = DEFAULT_MAX_FILE_BYTES
    page_count: Optional[int] = None
    sheet_names: Tuple[str, ...] = ()
    media_metadata: Dict[str, Any] = field(default_factory=dict)
    closure_digest: Optional[str] = None
    converter_id: Optional[str] = None
    converter_version: Optional[str] = None
    degraded_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'representation_id': self.representation_id,
            'role': self.role,
            'format': self.format,
            'mime_type': self.mime_type,
            'transport_kind': self.transport_kind,
            'isolation_tier': self.isolation_tier,
            'byte_length': self.byte_length,
            'version_token': self.version_token,
            'etag': self.etag,
            'content_digest': self.content_digest,
            'truncated': self.truncated,
            'size_limit_bytes': self.size_limit_bytes,
            'page_count': self.page_count,
            'sheet_names': list(self.sheet_names),
            'media_metadata': dict(self.media_metadata),
            'closure_digest': self.closure_digest,
            'converter_id': self.converter_id,
            'converter_version': self.converter_version,
            'degraded_reason': self.degraded_reason,
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> 'Representation':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-representation-must-be-object')
        rep_id = _require_id(payload.get('representation_id'), 'representation_id')
        role = _require_enum(payload.get('role', 'source'), ('source', 'derived'), 'role')
        fmt = _require_enum(payload.get('format'), PREVIEW_FORMATS, 'format')
        mime = str(payload.get('mime_type') or '').strip().lower()
        if not mime or '/' not in mime or any(ord(c) < 32 for c in mime):
            raise PreviewContractError('preview-invalid-mime-type')
        transport = _require_enum(payload.get('transport_kind'), TRANSPORT_KINDS, 'transport_kind')
        isolation = _require_enum(payload.get('isolation_tier'), ISOLATION_TIERS, 'isolation_tier')
        byte_len = _require_int_range(payload.get('byte_length', 0), 0, HARD_MAX_FILE_BYTES, 'byte_length')
        version_token = validate_version_token(payload.get('version_token'))
        etag = str(payload.get('etag') or '').strip()
        if not etag or etag.startswith('W/') or etag.startswith('w/') or not (etag.startswith('"') and etag.endswith('"')):
            raise PreviewContractError('preview-weak-or-invalid-etag')
        digest = str(payload.get('content_digest') or '').strip().lower()
        if _SAFE_DIGEST_RE.fullmatch(digest) is None:
            raise PreviewContractError('preview-invalid-content-digest')
        truncated = _require_bool(payload.get('truncated', False), 'truncated')
        size_limit = _require_int_range(payload.get('size_limit_bytes', DEFAULT_MAX_FILE_BYTES), 0, HARD_MAX_FILE_BYTES, 'size_limit_bytes')

        # Enforce safety invariant: truncated HTML/SVG must never escalate to interactive iframe
        if truncated and fmt in ('html', 'svg') and isolation == 'isolated_origin_iframe':
            raise PreviewContractError('preview-conflicting-isolation', 'truncated-markup-cannot-be-interactive')

        raw_pages = payload.get('page_count')
        page_count = _require_int_range(raw_pages, 0, HARD_MAX_PAGES, 'page_count') if raw_pages is not None else None
        raw_sheets = payload.get('sheet_names', ())
        if not isinstance(raw_sheets, (list, tuple)) or len(raw_sheets) > HARD_MAX_SHEETS:
            raise PreviewContractError('preview-invalid-sheet-names')
        sheet_names = tuple(str(s)[:120] for s in raw_sheets)
        raw_media = payload.get('media_metadata', {})
        if not isinstance(raw_media, Mapping):
            raise PreviewContractError('preview-invalid-media-metadata')
        raw_closure = payload.get('closure_digest')
        closure_digest = str(raw_closure).strip().lower() if isinstance(raw_closure, str) and raw_closure.strip() else None
        return cls(
            representation_id=rep_id,
            role=role,
            format=fmt,
            mime_type=mime,
            transport_kind=transport,
            isolation_tier=isolation,
            byte_length=byte_len,
            version_token=version_token,
            etag=etag,
            content_digest=digest,
            truncated=truncated,
            size_limit_bytes=size_limit,
            page_count=page_count,
            sheet_names=sheet_names,
            media_metadata=dict(raw_media),
            closure_digest=closure_digest,
            converter_id=str(payload['converter_id']) if payload.get('converter_id') else None,
            converter_version=str(payload['converter_version']) if payload.get('converter_version') else None,
            degraded_reason=str(payload['degraded_reason']) if payload.get('degraded_reason') else None,
        )


@dataclass(frozen=True)
class EditRequest:
    """Validated online edit or save-as write request."""

    save_mode: str
    content_utf8: str
    idempotency_key: str
    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION
    expected_version_token: Optional[str] = None
    target_source: Optional[PreviewSource] = None
    title: str = ''
    description: str = ''
    reason: str = ''

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': self.schema_version,
            'save_mode': self.save_mode,
            'content_utf8': self.content_utf8,
            'idempotency_key': self.idempotency_key,
            'expected_version_token': self.expected_version_token,
            'target_source': self.target_source.to_dict() if self.target_source else None,
            'title': self.title,
            'description': self.description,
            'reason': self.reason,
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any], *, header_if_match: Optional[str] = None, header_idempotency: Optional[str] = None) -> 'EditRequest':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-edit-request-must-be-object')
        sv = _require_schema_version(payload, 'preview-edit')
        save_mode = _require_enum(payload.get('save_mode', 'in_place_overwrite'), SAVE_MODES, 'save_mode')
        content = payload.get('content_utf8')
        if not isinstance(content, str):
            raise PreviewContractError('preview-edit-content-must-be-string')
        raw_bytes = content.encode('utf-8')
        if len(raw_bytes) > HARD_MAX_EDIT_BYTES:
            raise PreviewContractError('preview-edit-content-too-large')
        raw_idem = payload.get('idempotency_key') or header_idempotency
        idempotency_key = validate_idempotency_key(raw_idem)

        raw_expected = payload.get('expected_version_token')
        if raw_expected is None and header_if_match:
            cleaned_im = header_if_match.strip().strip('"')
            if cleaned_im and not header_if_match.strip().startswith(('W/', 'w/')):
                raw_expected = cleaned_im
        expected_vt = validate_version_token(raw_expected, field_name='expected_version_token') if raw_expected is not None else None

        target_source: Optional[PreviewSource] = None
        if payload.get('target_source') is not None:
            target_source = PreviewSource.from_payload(payload['target_source'])
        if save_mode == 'save_as_copy' and target_source is None:
            raise PreviewContractError('preview-save-as-copy-requires-target')

        title = str(payload.get('title') or '').strip()[:256]
        description = str(payload.get('description') or '').strip()[:512]
        reason = str(payload.get('reason') or '').strip()[:MAX_REASON_LEN]
        return cls(
            schema_version=sv,
            save_mode=save_mode,
            content_utf8=content,
            idempotency_key=idempotency_key,
            expected_version_token=expected_vt,
            target_source=target_source,
            title=title,
            description=description,
            reason=reason,
        )


@dataclass(frozen=True)
class EditResult:
    """Authoritative result of a committed edit or save-as transaction."""

    ok: bool
    save_mode: str
    descriptor_id: str
    new_version_token: str
    new_etag: str
    content_digest: str
    byte_length: int
    preview_refresh_status: str = 'refreshed'
    preview_error: Optional[str] = None
    new_revision_id: Optional[str] = None
    source_revision_id: Optional[str] = None
    target_source: Optional[Dict[str, Any]] = None
    idempotent_replay: bool = False
    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': self.schema_version,
            'ok': self.ok,
            'save_mode': self.save_mode,
            'descriptor_id': self.descriptor_id,
            'new_version_token': self.new_version_token,
            'new_etag': self.new_etag,
            'content_digest': self.content_digest,
            'byte_length': self.byte_length,
            'preview_refresh_status': self.preview_refresh_status,
            'preview_error': self.preview_error,
            'new_revision_id': self.new_revision_id,
            'source_revision_id': self.source_revision_id,
            'target_source': self.target_source,
            'idempotent_replay': self.idempotent_replay,
        }


@dataclass(frozen=True)
class PreviewJob:
    """Asynchronous isolated conversion / probing job state."""

    job_id: str
    descriptor_id: str
    state: str
    attempt: int
    converter_id: str
    source_version_token: str
    policy_version: int
    session_generation: int
    created_at: float
    updated_at: float
    error_code: Optional[str] = None
    capability_mode: str = 'minimal_local'
    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': self.schema_version,
            'job_id': self.job_id,
            'descriptor_id': self.descriptor_id,
            'state': self.state,
            'attempt': self.attempt,
            'converter_id': self.converter_id,
            'source_version_token': self.source_version_token,
            'policy_version': self.policy_version,
            'session_generation': self.session_generation,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'error_code': self.error_code,
            'capability_mode': self.capability_mode,
        }


@dataclass(frozen=True)
class PreviewError:
    """Normalized non-leaking error envelope."""

    code: str
    status_code: int
    message: str
    retryable: bool = False
    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': self.schema_version,
            'error': self.code,
            'status_code': self.status_code,
            'message': self.message,
            'retryable': self.retryable,
        }


# ── Tenant / App Preview Policy ──────────────────────────────────────────────

@dataclass(frozen=True)
class FormatPolicyRule:
    allow_preview: bool = True
    allow_edit: bool = False
    allow_download: bool = True

    def to_dict(self) -> Dict[str, bool]:
        return {
            'allow_preview': self.allow_preview,
            'allow_edit': self.allow_edit,
            'allow_download': self.allow_download,
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any], *, fmt: str) -> 'FormatPolicyRule':
        if not isinstance(payload, Mapping):
            raise PreviewContractError(f'preview-invalid-format-rule:{fmt}')
        allow_preview = _require_bool(payload.get('allow_preview', True), f'formats.{fmt}.allow_preview')
        allow_edit = _require_bool(payload.get('allow_edit', False), f'formats.{fmt}.allow_edit')
        allow_download = _require_bool(payload.get('allow_download', True), f'formats.{fmt}.allow_download')
        # Never permit enabling editing for formats that lack full edit & BP03R3 writeback support
        if allow_edit and DEFAULT_EDIT_MODE_BY_FORMAT.get(fmt, 'none') == 'none' and fmt not in WRITABLE_OFFICE_FORMATS:
            raise PreviewContractError('preview-format-edit-unsupported', fmt)
        return cls(
            allow_preview=allow_preview,
            allow_edit=allow_edit,
            allow_download=allow_download,
        )


def _default_format_rules() -> Dict[str, FormatPolicyRule]:
    rules: Dict[str, FormatPolicyRule] = {}
    for fmt in PREVIEW_FORMATS:
        editable = DEFAULT_EDIT_MODE_BY_FORMAT.get(fmt, 'none') != 'none'
        rules[fmt] = FormatPolicyRule(
            allow_preview=True,
            allow_edit=editable,
            allow_download=True,
        )
    return rules


DEFAULT_MAX_SHARE_TTL_SECONDS = 7 * 86400
HARD_MAX_SHARE_TTL_SECONDS = 30 * 86400
DEFAULT_MAX_ACTIVE_SHARES = 500
HARD_MAX_ACTIVE_SHARES = 10_000
DEFAULT_OFFICE_SESSION_TTL_SECONDS = 1800
HARD_MAX_OFFICE_SESSION_TTL_SECONDS = 4 * 3600

DEFAULT_WATERMARK_TEMPLATE = '{tenant_id} · {viewer} · {timestamp}'
MAX_WATERMARK_TEMPLATE_LEN = 160
MIN_WATERMARK_OPACITY = 0.04
MAX_WATERMARK_OPACITY = 0.35
MIN_WATERMARK_ANGLE_DEG = -60
MAX_WATERMARK_ANGLE_DEG = 60

_SAFE_HTTP_URL_RE = re.compile(r'^https?://[A-Za-z0-9.\-:]+(?:/[^\s"\'<>]*)?\Z')
_SAFE_ORIGIN_RE = re.compile(r'^https?://[A-Za-z0-9.\-]+(?::\d{1,5})?\Z')


def sanitize_watermark_text(raw: Any, *, max_len: int = MAX_WATERMARK_TEMPLATE_LEN) -> str:
    """Strictly plain-text sanitize watermark templates/lines (strip controls, tags/angle brackets, newlines)."""
    if not isinstance(raw, str):
        return ''
    cleaned_chars = []
    for ch in raw:
        code = ord(ch)
        if code < 32 or code == 127:
            cleaned_chars.append(' ')
        elif ch in ('<', '>'):
            continue
        else:
            cleaned_chars.append(ch)
    collapsed = re.sub(r'\s+', ' ', ''.join(cleaned_chars)).strip()
    return collapsed[:max_len]


VALID_WATERMARK_MODES: Tuple[str, ...] = ('client_overlay_deterrent', 'server_rasterized')


@dataclass(frozen=True)
class WatermarkPolicyConfig:
    """Policy-controlled dynamic anti-leak watermark settings (backward-compatible defaults)."""

    enabled: bool = False
    apply_to_workspace: bool = False
    apply_to_share: bool = True
    enforced: bool = False
    mode: str = 'client_overlay_deterrent'
    text_template: str = DEFAULT_WATERMARK_TEMPLATE
    opacity: float = 0.14
    angle_deg: int = -28
    include_timestamp: bool = True
    include_viewer_id: bool = True
    include_share_id: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            'enabled': self.enabled,
            'apply_to_workspace': self.apply_to_workspace,
            'apply_to_share': self.apply_to_share,
            'enforced': self.enforced,
            'mode': self.mode,
            'text_template': self.text_template,
            'opacity': round(float(self.opacity), 3),
            'angle_deg': int(self.angle_deg),
            'include_timestamp': self.include_timestamp,
            'include_viewer_id': self.include_viewer_id,
            'include_share_id': self.include_share_id,
        }

    @classmethod
    def default(cls) -> 'WatermarkPolicyConfig':
        return cls()

    @classmethod
    def from_payload(
        cls,
        payload: Optional[Mapping[str, Any]],
        *,
        base: Optional['WatermarkPolicyConfig'] = None,
    ) -> 'WatermarkPolicyConfig':
        seed = base if base is not None else cls.default()
        if payload is None:
            return seed
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-watermark-must-be-object')
        enabled = _require_bool(payload.get('enabled', seed.enabled), 'watermark.enabled')
        apply_to_workspace = _require_bool(
            payload.get('apply_to_workspace', seed.apply_to_workspace), 'watermark.apply_to_workspace'
        )
        apply_to_share = _require_bool(
            payload.get('apply_to_share', seed.apply_to_share), 'watermark.apply_to_share'
        )
        enforced = _require_bool(payload.get('enforced', seed.enforced), 'watermark.enforced')
        raw_mode = payload.get('mode', seed.mode)
        if not isinstance(raw_mode, str) or raw_mode.strip() not in VALID_WATERMARK_MODES:
            raise PreviewContractError('preview-watermark-invalid-mode', str(raw_mode))
        mode = raw_mode.strip()
        raw_tpl = payload.get('text_template', seed.text_template)
        if not isinstance(raw_tpl, str):
            raise PreviewContractError('preview-watermark-invalid-template')
        text_template = sanitize_watermark_text(raw_tpl, max_len=MAX_WATERMARK_TEMPLATE_LEN) or DEFAULT_WATERMARK_TEMPLATE

        raw_opacity = payload.get('opacity', seed.opacity)
        if type(raw_opacity) is bool or not isinstance(raw_opacity, (int, float)) or not math.isfinite(float(raw_opacity)):
            raise PreviewContractError('preview-watermark-invalid-opacity')
        opacity = round(max(MIN_WATERMARK_OPACITY, min(MAX_WATERMARK_OPACITY, float(raw_opacity))), 3)

        raw_angle = payload.get('angle_deg', seed.angle_deg)
        if type(raw_angle) is bool or not isinstance(raw_angle, (int, float)) or not math.isfinite(float(raw_angle)):
            raise PreviewContractError('preview-watermark-invalid-angle')
        angle_deg = int(max(MIN_WATERMARK_ANGLE_DEG, min(MAX_WATERMARK_ANGLE_DEG, round(float(raw_angle)))))

        include_timestamp = _require_bool(
            payload.get('include_timestamp', seed.include_timestamp), 'watermark.include_timestamp'
        )
        include_viewer_id = _require_bool(
            payload.get('include_viewer_id', seed.include_viewer_id), 'watermark.include_viewer_id'
        )
        include_share_id = _require_bool(
            payload.get('include_share_id', seed.include_share_id), 'watermark.include_share_id'
        )
        return cls(
            enabled=enabled,
            apply_to_workspace=apply_to_workspace,
            apply_to_share=apply_to_share,
            enforced=enforced,
            mode=mode,
            text_template=text_template,
            opacity=opacity,
            angle_deg=angle_deg,
            include_timestamp=include_timestamp,
            include_viewer_id=include_viewer_id,
            include_share_id=include_share_id,
        )


def build_dynamic_watermark(
    policy: WatermarkPolicyConfig,
    *,
    surface: str,
    tenant_id: str,
    viewer_principal_id: Optional[str] = None,
    share_id: Optional[str] = None,
    client_ip_hash: Optional[str] = None,
    issued_at: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """Compute a per-request dynamic watermark descriptor (NEVER persisted or cached across viewers)."""
    if not policy.enabled:
        return None
    if surface == 'workspace' and not policy.apply_to_workspace:
        return None
    if surface == 'share' and not policy.apply_to_share:
        return None

    now = time.time() if issued_at is None else float(issued_at)
    ts_iso = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now))
    ts_display = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(now)) if policy.include_timestamp else ''

    clean_tenant = sanitize_watermark_text(tenant_id, max_len=48)
    clean_share_short = sanitize_watermark_text((share_id or '')[:10], max_len=16) if policy.include_share_id else ''
    clean_ip_short = sanitize_watermark_text((client_ip_hash or '')[:8], max_len=16)

    if viewer_principal_id:
        viewer_label = (
            sanitize_watermark_text(viewer_principal_id, max_len=64)
            if policy.include_viewer_id
            else 'Authorized Viewer'
        )
    elif surface == 'share':
        parts = ['Public']
        if clean_share_short:
            parts.append(clean_share_short)
        if clean_ip_short:
            parts.append(clean_ip_short)
        viewer_label = ' · '.join(parts)
    else:
        viewer_label = 'Authorized Viewer'

    # Non-format-string literal placeholder substitution prevents format-string injection
    rendered = policy.text_template
    rendered = rendered.replace('{tenant_id}', clean_tenant if surface == 'workspace' or viewer_principal_id else '')
    rendered = rendered.replace('{viewer}', viewer_label)
    rendered = rendered.replace('{timestamp}', ts_display)
    rendered = rendered.replace('{share_id}', clean_share_short)
    # Collapse dangling bullet separators when optional tokens are omitted
    segments = [seg.strip() for seg in rendered.split('·') if seg.strip()]
    primary_text = sanitize_watermark_text(' · '.join(segments), max_len=MAX_WATERMARK_TEMPLATE_LEN)
    if not primary_text:
        primary_text = sanitize_watermark_text(
            ' · '.join(p for p in (viewer_label, ts_display) if p),
            max_len=MAX_WATERMARK_TEMPLATE_LEN,
        ) or 'CONFIDENTIAL'

    sec_parts: list[str] = []
    if surface == 'share' and clean_share_short and clean_share_short not in primary_text:
        sec_parts.append(f'Share {clean_share_short}')
    if clean_ip_short and clean_ip_short not in primary_text:
        sec_parts.append(f'ID {clean_ip_short}')
    if ts_display and ts_display not in primary_text:
        sec_parts.append(ts_display)
    elif surface == 'workspace' and clean_tenant and clean_tenant not in primary_text:
        sec_parts.append(clean_tenant)
    secondary_text = sanitize_watermark_text(' · '.join(sec_parts), max_len=MAX_WATERMARK_TEMPLATE_LEN)

    return {
        'enabled': True,
        'enforced': bool(policy.enforced),
        'mode': policy.mode,
        'enforcement_tier': policy.mode,
        'primary_text': primary_text,
        'secondary_text': secondary_text,
        'opacity': round(float(policy.opacity), 3),
        'angle_deg': int(policy.angle_deg),
        'issued_at': ts_iso,
    }


def _validate_optional_http_url(val: Any, field_name: str) -> Optional[str]:
    if val is None or (isinstance(val, str) and not val.strip()):
        return None
    if not isinstance(val, str):
        raise PreviewContractError(f'preview-invalid-url:{field_name}')
    s = val.strip().rstrip('/')
    if '@' in s.split('://', 1)[-1].split('/', 1)[0]:
        raise PreviewContractError(f'preview-url-credentials-forbidden:{field_name}')
    if _SAFE_HTTP_URL_RE.fullmatch(s) is None or '..' in s:
        raise PreviewContractError(f'preview-invalid-url:{field_name}')
    return s


def _validate_optional_origin(val: Any, field_name: str) -> Optional[str]:
    if val is None or (isinstance(val, str) and not val.strip()):
        return None
    if not isinstance(val, str):
        raise PreviewContractError(f'preview-invalid-origin:{field_name}')
    s = val.strip().rstrip('/')
    if _SAFE_ORIGIN_RE.fullmatch(s) is None:
        raise PreviewContractError(f'preview-invalid-origin:{field_name}')
    return s


@dataclass(frozen=True)
class OfficeEngineConfig:
    """Tenant/app pluggable Boundary-4 Office engine configuration (WOPI / ONLYOFFICE / WPS)."""

    provider: str = 'minimal_local'
    endpoint_url: Optional[str] = None
    public_frame_origin: Optional[str] = None
    logical_secret_id: Optional[str] = None
    wopi_host_base_url: Optional[str] = None
    fallback_policy: str = 'fallback_to_minimal'
    allow_office_edit: bool = False
    allow_office_present: bool = True
    session_ttl_seconds: int = DEFAULT_OFFICE_SESSION_TTL_SECONDS

    def to_dict(self) -> Dict[str, Any]:
        return {
            'provider': self.provider,
            'endpoint_url': self.endpoint_url,
            'public_frame_origin': self.public_frame_origin,
            'logical_secret_id': self.logical_secret_id,
            'wopi_host_base_url': self.wopi_host_base_url,
            'fallback_policy': self.fallback_policy,
            'allow_office_edit': self.allow_office_edit,
            'allow_office_present': self.allow_office_present,
            'session_ttl_seconds': self.session_ttl_seconds,
        }

    @classmethod
    def default(cls) -> 'OfficeEngineConfig':
        return cls()

    @classmethod
    def from_payload(
        cls,
        payload: Optional[Mapping[str, Any]],
        *,
        base: Optional['OfficeEngineConfig'] = None,
    ) -> 'OfficeEngineConfig':
        seed = base if base is not None else cls.default()
        if payload is None:
            return seed
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-office-engine-must-be-object')
        provider = _require_enum(payload.get('provider', seed.provider), OFFICE_ENGINE_PROVIDERS, 'office_engine.provider')
        fallback_policy = _require_enum(
            payload.get('fallback_policy', seed.fallback_policy),
            OFFICE_FALLBACK_POLICIES,
            'office_engine.fallback_policy',
        )
        endpoint_url = _validate_optional_http_url(
            payload.get('endpoint_url', seed.endpoint_url), 'office_engine.endpoint_url'
        )
        public_frame_origin = _validate_optional_origin(
            payload.get('public_frame_origin', seed.public_frame_origin), 'office_engine.public_frame_origin'
        )
        wopi_host_base_url = _validate_optional_http_url(
            payload.get('wopi_host_base_url', seed.wopi_host_base_url), 'office_engine.wopi_host_base_url'
        )
        raw_secret = payload.get('logical_secret_id', seed.logical_secret_id)
        logical_secret_id = (
            _require_id(raw_secret, 'office_engine.logical_secret_id')
            if isinstance(raw_secret, str) and raw_secret.strip()
            else None
        )
        allow_office_edit = _require_bool(
            payload.get('allow_office_edit', seed.allow_office_edit), 'office_engine.allow_office_edit'
        )
        allow_office_present = _require_bool(
            payload.get('allow_office_present', seed.allow_office_present), 'office_engine.allow_office_present'
        )
        session_ttl_seconds = _require_int_range(
            payload.get('session_ttl_seconds', seed.session_ttl_seconds),
            60,
            HARD_MAX_OFFICE_SESSION_TTL_SECONDS,
            'office_engine.session_ttl_seconds',
        )
        if provider in ('collabora_wopi', 'onlyoffice', 'wps_weboffice') and not endpoint_url:
            raise PreviewContractError('preview-office-engine-endpoint-required', provider)
        if provider in ('onlyoffice', 'wps_weboffice') and not logical_secret_id:
            raise PreviewContractError('preview-office-engine-secret-required', provider)
        return cls(
            provider=provider,
            endpoint_url=endpoint_url,
            public_frame_origin=public_frame_origin,
            logical_secret_id=logical_secret_id,
            wopi_host_base_url=wopi_host_base_url,
            fallback_policy=fallback_policy,
            allow_office_edit=allow_office_edit,
            allow_office_present=allow_office_present,
            session_ttl_seconds=session_ttl_seconds,
        )


@dataclass(frozen=True)
class TenantPreviewPolicy:
    """Tenant default or application override preview/edit governance policy."""

    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES
    max_edit_bytes: int = DEFAULT_MAX_EDIT_BYTES
    max_pages: int = DEFAULT_MAX_PAGES
    allow_interactive_html: bool = False
    allow_external_save_as: bool = False
    allow_raw_pdf_inline: bool = False
    allow_external_share: bool = False
    allow_public_link_share: bool = False
    allow_share_download: bool = False
    max_share_ttl_seconds: int = DEFAULT_MAX_SHARE_TTL_SECONDS
    max_active_shares_per_tenant: int = DEFAULT_MAX_ACTIVE_SHARES
    max_share_total_bytes: int = DEFAULT_MAX_SHARE_TOTAL_BYTES
    pdf_render_window_size: int = DEFAULT_RENDER_WINDOW_PAGES
    # Reserved fail-closed governance switches (deferred until upstream opaque-transfer/ref ADRs)
    enable_live_range_passthrough: bool = False
    allow_share_pinned_ref: bool = False
    office_engine: OfficeEngineConfig = field(default_factory=OfficeEngineConfig.default)
    watermark: WatermarkPolicyConfig = field(default_factory=WatermarkPolicyConfig.default)
    formats: Mapping[str, FormatPolicyRule] = field(default_factory=_default_format_rules)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': self.schema_version,
            'max_file_bytes': self.max_file_bytes,
            'max_edit_bytes': self.max_edit_bytes,
            'max_pages': self.max_pages,
            'allow_interactive_html': self.allow_interactive_html,
            'allow_external_save_as': self.allow_external_save_as,
            'allow_raw_pdf_inline': self.allow_raw_pdf_inline,
            'allow_external_share': self.allow_external_share,
            'allow_public_link_share': self.allow_public_link_share,
            'allow_share_download': self.allow_share_download,
            'max_share_ttl_seconds': self.max_share_ttl_seconds,
            'max_active_shares_per_tenant': self.max_active_shares_per_tenant,
            'max_share_total_bytes': self.max_share_total_bytes,
            'pdf_render_window_size': self.pdf_render_window_size,
            'enable_live_range_passthrough': self.enable_live_range_passthrough,
            'allow_share_pinned_ref': self.allow_share_pinned_ref,
            'office_engine': self.office_engine.to_dict(),
            'watermark': self.watermark.to_dict(),
            'formats': {k: self.formats[k].to_dict() for k in PREVIEW_FORMATS if k in self.formats},
        }

    def rule_for(self, fmt: str) -> FormatPolicyRule:
        if fmt not in PREVIEW_FORMATS:
            return FormatPolicyRule(allow_preview=False, allow_edit=False, allow_download=False)
        return self.formats.get(fmt, FormatPolicyRule(allow_preview=False, allow_edit=False, allow_download=False))

    @classmethod
    def default(cls) -> 'TenantPreviewPolicy':
        return cls()

    @classmethod
    def from_payload(
        cls,
        payload: Mapping[str, Any],
        *,
        base: Optional['TenantPreviewPolicy'] = None,
    ) -> 'TenantPreviewPolicy':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('preview-policy-must-be-object')
        sv = _require_schema_version(payload, 'preview-policy')
        seed = base if base is not None else cls.default()

        max_file_bytes = _require_int_range(
            payload.get('max_file_bytes', seed.max_file_bytes),
            1024,
            HARD_MAX_FILE_BYTES,
            'max_file_bytes',
        )
        max_edit_bytes = _require_int_range(
            payload.get('max_edit_bytes', seed.max_edit_bytes),
            1024,
            min(HARD_MAX_EDIT_BYTES, max_file_bytes),
            'max_edit_bytes',
        )
        max_pages = _require_int_range(
            payload.get('max_pages', seed.max_pages),
            1,
            HARD_MAX_PAGES,
            'max_pages',
        )
        allow_interactive_html = _require_bool(
            payload.get('allow_interactive_html', seed.allow_interactive_html),
            'allow_interactive_html',
        )
        allow_external_save_as = _require_bool(
            payload.get('allow_external_save_as', seed.allow_external_save_as),
            'allow_external_save_as',
        )
        allow_raw_pdf_inline = _require_bool(
            payload.get('allow_raw_pdf_inline', seed.allow_raw_pdf_inline),
            'allow_raw_pdf_inline',
        )
        allow_external_share = _require_bool(
            payload.get('allow_external_share', seed.allow_external_share),
            'allow_external_share',
        )
        allow_public_link_share = _require_bool(
            payload.get('allow_public_link_share', seed.allow_public_link_share),
            'allow_public_link_share',
        )
        if allow_public_link_share and not allow_external_share:
            raise PreviewContractError('preview-policy-public-share-requires-external-share')
        allow_share_download = _require_bool(
            payload.get('allow_share_download', seed.allow_share_download),
            'allow_share_download',
        )
        max_share_ttl_seconds = _require_int_range(
            payload.get('max_share_ttl_seconds', seed.max_share_ttl_seconds),
            60,
            HARD_MAX_SHARE_TTL_SECONDS,
            'max_share_ttl_seconds',
        )
        max_active_shares_per_tenant = _require_int_range(
            payload.get('max_active_shares_per_tenant', seed.max_active_shares_per_tenant),
            1,
            HARD_MAX_ACTIVE_SHARES,
            'max_active_shares_per_tenant',
        )
        max_share_total_bytes = _require_int_range(
            payload.get('max_share_total_bytes', seed.max_share_total_bytes),
            1024,
            HARD_MAX_FILE_BYTES,
            'max_share_total_bytes',
        )
        pdf_render_window_size = _require_int_range(
            payload.get('pdf_render_window_size', seed.pdf_render_window_size),
            1,
            HARD_MAX_RENDER_WINDOW_PAGES,
            'pdf_render_window_size',
        )
        enable_live_range_passthrough = _require_bool(
            payload.get('enable_live_range_passthrough', seed.enable_live_range_passthrough),
            'enable_live_range_passthrough',
        )
        allow_share_pinned_ref = _require_bool(
            payload.get('allow_share_pinned_ref', seed.allow_share_pinned_ref),
            'allow_share_pinned_ref',
        )
        # Keep deferred high-risk capabilities fail-closed in this architecture phase
        if enable_live_range_passthrough:
            raise PreviewContractError('preview-live-range-passthrough-not-enabled')
        if allow_share_pinned_ref:
            raise PreviewContractError('preview-share-pinned-ref-not-enabled')

        office_engine = OfficeEngineConfig.from_payload(
            payload.get('office_engine'),
            base=seed.office_engine,
        )
        watermark = WatermarkPolicyConfig.from_payload(
            payload.get('watermark'),
            base=seed.watermark,
        )

        rules: Dict[str, FormatPolicyRule] = dict(seed.formats)
        raw_formats = payload.get('formats')
        if raw_formats is not None:
            if not isinstance(raw_formats, Mapping):
                raise PreviewContractError('preview-policy-formats-must-be-object')
            for raw_fmt, raw_rule in raw_formats.items():
                fmt = _require_enum(raw_fmt, PREVIEW_FORMATS, 'formats.key')
                rules[fmt] = FormatPolicyRule.from_payload(raw_rule, fmt=fmt)

        return cls(
            schema_version=sv,
            max_file_bytes=max_file_bytes,
            max_edit_bytes=max_edit_bytes,
            max_pages=max_pages,
            allow_interactive_html=allow_interactive_html,
            allow_external_save_as=allow_external_save_as,
            allow_raw_pdf_inline=allow_raw_pdf_inline,
            allow_external_share=allow_external_share,
            allow_public_link_share=allow_public_link_share,
            allow_share_download=allow_share_download,
            max_share_ttl_seconds=max_share_ttl_seconds,
            max_active_shares_per_tenant=max_active_shares_per_tenant,
            max_share_total_bytes=max_share_total_bytes,
            pdf_render_window_size=pdf_render_window_size,
            enable_live_range_passthrough=enable_live_range_passthrough,
            allow_share_pinned_ref=allow_share_pinned_ref,
            office_engine=office_engine,
            watermark=watermark,
            formats=rules,
        )


def build_office_suite_product_preset(
    *,
    provider: str = 'collabora_wopi',
    endpoint_url: Optional[str] = None,
    public_frame_origin: Optional[str] = None,
    wopi_host_base_url: Optional[str] = None,
    logical_secret_id: Optional[str] = None,
    watermark_mode: str = 'server_rasterized',
    max_share_ttl_seconds: int = 86400,
) -> Dict[str, Any]:
    """Build a governed tenant preview policy preset enabling default Office preview,
    professional WYSIWYG editing, and controlled tenant/external watermarked sharing.

    `TenantPreviewPolicy.default()` remains strictly fail-closed; this preset is applied
    explicitly during governed tenant onboarding or local development bootstrap.
    """
    safe_mode = watermark_mode if watermark_mode in VALID_WATERMARK_MODES else 'server_rasterized'
    preset: Dict[str, Any] = {
        'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
        'allow_external_share': True,
        'allow_public_link_share': True,
        'allow_share_download': False,
        'max_share_ttl_seconds': max(60, min(int(max_share_ttl_seconds), HARD_MAX_SHARE_TTL_SECONDS)),
        'watermark': {
            'enabled': True,
            'apply_to_workspace': False,
            'apply_to_share': True,
            'enforced': True,
            'mode': safe_mode,
            'include_timestamp': True,
            'include_viewer_id': True,
            'include_share_id': True,
        },
        'formats': {
            fmt: {'allow_preview': True, 'allow_edit': True, 'allow_download': True}
            for fmt in WRITABLE_OFFICE_FORMATS
        },
    }
    if endpoint_url:
        preset['office_engine'] = {
            'provider': provider,
            'endpoint_url': endpoint_url,
            'public_frame_origin': public_frame_origin,
            'wopi_host_base_url': wopi_host_base_url,
            'logical_secret_id': logical_secret_id,
            'fallback_policy': 'fallback_to_minimal',
            'allow_office_edit': True,
            'allow_office_present': True,
        }
    return preset


# ── Storage Connection Governance Contract ───────────────────────────────────

STORAGE_LIFECYCLE_TRANSITIONS: Mapping[str, FrozenSet[str]] = {
    'draft': frozenset(('verified', 'disabled', 'archived')),
    'verified': frozenset(('active', 'draft', 'disabled', 'archived')),
    'active': frozenset(('draining', 'disabled')),
    'draining': frozenset(('active', 'disabled', 'archived')),
    'disabled': frozenset(('verified', 'active', 'archived')),
    'archived': frozenset(),
}


@dataclass(frozen=True)
class StorageConnectionSpec:
    """Tenant-governed external Object Storage or Cloud FS connection specification.

    Credentials are NEVER stored inline; only `logical_secret_id` is referenced and
    resolved server-side against deployment-bound secret metadata.
    """

    connection_id: str
    tenant_id: str
    display_name: str
    backend_kind: str  # 'object_storage' | 'cloud_fs'
    provider: str
    state: str = 'draft'
    version: int = 1
    logical_secret_id: Optional[str] = None
    allowed_operations: Tuple[str, ...] = ('read',)
    # object_storage settings
    endpoint_url: Optional[str] = None
    region: str = 'us-east-1'
    allowed_buckets: Tuple[str, ...] = ()
    allowed_prefixes: Tuple[str, ...] = ()
    path_style: bool = True
    supports_conditional_write: bool = True
    allow_private_endpoint: bool = False
    # cloud_fs settings
    mount_root_id: Optional[str] = None
    allowed_subpaths: Tuple[str, ...] = ()
    supports_atomic_replace: bool = True
    supports_exclusive_lock: bool = True
    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION

    def to_public_dict(self) -> Dict[str, Any]:
        """Safe control-plane representation (never exposes host paths or raw credentials)."""
        return {
            'schema_version': self.schema_version,
            'connection_id': self.connection_id,
            'tenant_id': self.tenant_id,
            'display_name': self.display_name,
            'backend_kind': self.backend_kind,
            'provider': self.provider,
            'state': self.state,
            'version': self.version,
            'logical_secret_id': self.logical_secret_id,
            'allowed_operations': list(self.allowed_operations),
            'endpoint_url': self.endpoint_url,
            'region': self.region,
            'allowed_buckets': list(self.allowed_buckets),
            'allowed_prefixes': list(self.allowed_prefixes),
            'path_style': self.path_style,
            'supports_conditional_write': self.supports_conditional_write,
            'allow_private_endpoint': self.allow_private_endpoint,
            'mount_root_id': self.mount_root_id,
            'allowed_subpaths': list(self.allowed_subpaths),
            'supports_atomic_replace': self.supports_atomic_replace,
            'supports_exclusive_lock': self.supports_exclusive_lock,
        }

    def can_read(self) -> bool:
        return self.state in ('active', 'draining') and 'read' in self.allowed_operations

    def can_overwrite(self) -> bool:
        if self.state != 'active' or 'overwrite' not in self.allowed_operations:
            return False
        if self.backend_kind == 'object_storage':
            if self.provider == 'oss':
                return False
            return self.supports_conditional_write
        return self.supports_atomic_replace and self.supports_exclusive_lock

    def can_create_copy(self) -> bool:
        if self.backend_kind == 'object_storage' and self.provider == 'oss':
            return False
        return self.state == 'active' and 'create_copy' in self.allowed_operations

    @classmethod
    def from_payload(cls, tenant_id: str, payload: Mapping[str, Any], *, version: int = 1, state: str = 'draft') -> 'StorageConnectionSpec':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('storage-connection-must-be-object')
        sv = _require_schema_version(payload, 'storage-connection')
        t_id = _require_id(tenant_id, 'tenant_id')
        conn_id = _require_id(payload.get('connection_id'), 'connection_id')
        display_name = str(payload.get('display_name') or conn_id).strip()[:128]
        if not display_name:
            raise PreviewContractError('storage-connection-invalid-display-name')

        backend_kind = _require_enum(payload.get('backend_kind'), STORAGE_BACKEND_KINDS, 'backend_kind')
        if backend_kind == 'object_storage':
            provider = _require_enum(payload.get('provider'), OBJECT_STORAGE_PROVIDERS, 'provider')
        else:
            provider = _require_enum(payload.get('provider'), CLOUD_FS_PROVIDERS, 'provider')

        norm_state = _require_enum(state, STORAGE_CONNECTION_STATES, 'state')
        raw_ops = payload.get('allowed_operations', ['read'])
        if not isinstance(raw_ops, (list, tuple)) or not raw_ops:
            raise PreviewContractError('storage-connection-invalid-allowed-operations')
        ops = tuple(dict.fromkeys(_require_enum(op, STORAGE_ALLOWED_OPERATIONS, 'allowed_operation') for op in raw_ops))

        raw_secret = payload.get('logical_secret_id')
        logical_secret_id: Optional[str] = None
        if raw_secret is not None and str(raw_secret).strip():
            s = str(raw_secret).strip()
            low = s.lower()
            if any(low.startswith(p) for p in ('env://', 'file://', 'http://', 'https://', '/', '\\', '~')) or '..' in s:
                raise PreviewContractError('storage-connection-forbidden-secret-scheme')
            if re.fullmatch(r'^[a-z0-9][a-z0-9._-]{2,63}\Z', s) is None:
                raise PreviewContractError('storage-connection-invalid-logical-secret-id')
            logical_secret_id = s

        if backend_kind == 'object_storage':
            endpoint_url = str(payload.get('endpoint_url') or '').strip()
            if not endpoint_url or not endpoint_url.startswith(('https://', 'http://')):
                raise PreviewContractError('storage-connection-invalid-endpoint-url')
            if any(ord(c) < 32 for c in endpoint_url):
                raise PreviewContractError('storage-connection-invalid-endpoint-url')
            region = str(payload.get('region') or 'us-east-1').strip()[:64] or 'us-east-1'
            raw_buckets = payload.get('allowed_buckets', [])
            if not isinstance(raw_buckets, (list, tuple)) or not raw_buckets:
                raise PreviewContractError('storage-connection-buckets-required')
            buckets: list[str] = []
            for b in raw_buckets:
                bs = str(b).strip()
                if _SAFE_BUCKET_RE.fullmatch(bs) is None:
                    raise PreviewContractError('storage-connection-invalid-bucket', bs)
                buckets.append(bs)
            raw_prefixes = payload.get('allowed_prefixes', [''])
            if not isinstance(raw_prefixes, (list, tuple)):
                raise PreviewContractError('storage-connection-invalid-prefixes')
            prefixes = tuple(normalize_relative_path(p, field_name='allowed_prefix', allow_empty=True) for p in raw_prefixes)
            requested_cond_write = _require_bool(
                payload.get('supports_conditional_write', provider != 'oss'),
                'supports_conditional_write',
            )
            # P1-21: Alibaba Cloud OSS conditional overwrite / unverified create-write fail closed until
            # dedicated OSS native conditional semantics (`x-oss-forbid-overwrite` / versioned CAS) are verified.
            effective_cond_write = False if provider == 'oss' else requested_cond_write
            return cls(
                schema_version=sv,
                connection_id=conn_id,
                tenant_id=t_id,
                display_name=display_name,
                backend_kind=backend_kind,
                provider=provider,
                state=norm_state,
                version=version,
                logical_secret_id=logical_secret_id,
                allowed_operations=ops,
                endpoint_url=endpoint_url,
                region=region,
                allowed_buckets=tuple(dict.fromkeys(buckets)),
                allowed_prefixes=prefixes or ('',),
                path_style=_require_bool(payload.get('path_style', True), 'path_style'),
                supports_conditional_write=effective_cond_write,
                allow_private_endpoint=_require_bool(
                    payload.get('allow_private_endpoint', False), 'allow_private_endpoint',
                ),
            )

        # cloud_fs
        mount_root_id = _require_id(payload.get('mount_root_id'), 'mount_root_id')
        raw_subpaths = payload.get('allowed_subpaths', [''])
        if not isinstance(raw_subpaths, (list, tuple)):
            raise PreviewContractError('storage-connection-invalid-subpaths')
        subpaths = tuple(normalize_relative_path(p, field_name='allowed_subpath', allow_empty=True) for p in raw_subpaths)
        return cls(
            schema_version=sv,
            connection_id=conn_id,
            tenant_id=t_id,
            display_name=display_name,
            backend_kind=backend_kind,
            provider=provider,
            state=norm_state,
            version=version,
            logical_secret_id=logical_secret_id,
            allowed_operations=ops,
            mount_root_id=mount_root_id,
            allowed_subpaths=subpaths or ('',),
            supports_atomic_replace=_require_bool(
                payload.get('supports_atomic_replace', True), 'supports_atomic_replace',
            ),
            supports_exclusive_lock=_require_bool(
                payload.get('supports_exclusive_lock', True), 'supports_exclusive_lock',
            ),
        )


# ── Narrow Application Ports ─────────────────────────────────────────────────

@dataclass(frozen=True)
class StreamedSourceHandle:
    """Lazy, closeable byte-stream handle avoiding full-file materialization in memory."""

    total_bytes: Optional[int]
    header_bytes: bytes
    stream_factory: Any  # Callable[[], Iterator[bytes]]
    verify_after_eof: Optional[Any] = None  # Callable[[], None]
    close_fn: Optional[Any] = None          # Callable[[], None]

    def open_stream(self) -> Iterator[bytes]:
        return self.stream_factory()

    def close(self) -> None:
        if callable(self.close_fn):
            try:
                self.close_fn()
            except Exception:
                pass


@dataclass(frozen=True)
class SourceSnapshot:
    """Consistent immutable snapshot bound to an exact source version."""

    source: PreviewSource
    filename: str
    declared_mime: Optional[str]
    byte_length: int
    version_token: str
    sha256: str
    raw_bytes: Optional[bytes] = None
    chunk_object_id: Optional[str] = None
    stream_handle: Optional[StreamedSourceHandle] = None
    truncated: bool = False
    supports_in_place_write: bool = False
    immutable_source: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


def authorize_representation_access(
    *,
    action: str,
    fmt: str,
    scan_outcome: str,
    truncated: bool,
    allowed_actions: Mapping[str, Any],
    allow_raw_pdf_inline: bool = False,
) -> Tuple[bool, Optional[str]]:
    """Single authoritative representation access gate aligned with BP03R3 ADR-002/004.

    Ensures `unresolved` never silently escalates to interpreted text/JSON/CSV/interactive HTML
    or public/invited external sharing, while keeping already-confirmed `failed` denials sticky.
    """
    if scan_outcome == 'failed':
        return False, 'bp03r3-failed'
    if action == 'download':
        if not allowed_actions.get('download'):
            return False, 'preview-download-forbidden'
        if truncated:
            return False, 'preview-truncated-download-forbidden'
        return True, None
    if action == 'edit_source':
        if truncated or not allowed_actions.get('render'):
            return False, 'preview-edit-source-forbidden'
        if not (
            allowed_actions.get('edit_in_place')
            or allowed_actions.get('save_as_new_revision')
            or allowed_actions.get('save_as_copy')
        ):
            return False, 'preview-edit-source-forbidden'
        if scan_outcome != 'passed' and fmt not in ('html', 'svg'):
            return False, 'preview-edit-source-scan-unresolved'
        return True, None
    if not allowed_actions.get('render'):
        return False, 'preview-render-forbidden'
    if action in ('text_window', 'search'):
        if fmt not in ('code', 'text', 'markdown', 'html', 'svg', 'json', 'yaml', 'csv', 'tsv'):
            return False, 'preview-window-unsupported-format'
        if fmt in ('code', 'text', 'markdown', 'json', 'yaml', 'csv', 'tsv') and scan_outcome != 'passed':
            return False, 'preview-window-scan-unresolved'
        return True, None
    if action == 'raw_inline':
        if fmt == 'pdf':
            if not (allow_raw_pdf_inline and scan_outcome == 'passed'):
                return False, 'preview-raw-pdf-inline-forbidden'
            return True, None
        if fmt in ('code', 'text', 'markdown', 'json', 'yaml', 'csv', 'tsv') and scan_outcome != 'passed':
            return False, 'preview-inline-scan-unresolved'
        return True, None
    if action in ('page', 'sheet', 'poster'):
        return True, None
    if action == 'presentation_scene':
        return can_access_presentation_scene(
            fmt=fmt,
            scan_outcome=scan_outcome,
            truncated=truncated,
            allowed_actions=allowed_actions,
        )
    return False, f'preview-unknown-action:{action}'


def can_access_presentation_scene(
    *,
    fmt: str,
    scan_outcome: str,
    truncated: bool,
    allowed_actions: Mapping[str, Any],
    allow_fallback_to_pages: bool = True,
) -> Tuple[bool, Optional[str]]:
    """Fail-closed representation access helper for interactive PPTX presentation scenes."""
    if scan_outcome == 'failed':
        return False, 'bp03r3-failed'
    if fmt != 'pptx':
        return False, 'preview-presentation-scene-unsupported-format'
    if truncated:
        return False, 'preview-presentation-scene-truncated-forbidden'
    if allow_fallback_to_pages is False:
        return False, 'preview-office-fallback-forbidden-fail-closed'
    if not allowed_actions.get('render'):
        return False, 'preview-render-forbidden'
    if not allowed_actions.get('present'):
        return False, 'preview-present-forbidden'
    return True, None


@runtime_checkable
class StorageBackendPort(Protocol):
    """Port for governed external storage read, browse, probe, and atomic conditional write."""

    def probe(self, conn: StorageConnectionSpec) -> Dict[str, Any]:
        ...

    def list_entries(self, conn: StorageConnectionSpec, *, bucket: Optional[str] = None, prefix: str = '') -> list[Dict[str, Any]]:
        ...

    def read_snapshot(
        self,
        conn: StorageConnectionSpec,
        source: PreviewSource,
        *,
        max_bytes: int,
    ) -> SourceSnapshot:
        ...

    def write_conditional(
        self,
        conn: StorageConnectionSpec,
        source: PreviewSource,
        data: bytes,
        *,
        expected_version_token: Optional[str],
        create_only: bool = False,
        content_type: str = 'application/octet-stream',
    ) -> Dict[str, Any]:
        ...


@runtime_checkable
class SourceSnapshotPort(Protocol):
    """Port resolving any PreviewSource into an immutable SourceSnapshot."""

    def resolve_snapshot(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        source: PreviewSource,
        max_bytes: int,
    ) -> SourceSnapshot:
        ...


@runtime_checkable
class KeyErasurePort(Protocol):
    """Port managing per-session-generation erasable cryptographic boundaries (BP03R2)."""

    def current_generation(self, tenant_id: str, scope_id: str) -> int:
        ...

    def is_erased(self, tenant_id: str, scope_id: str, generation: int) -> bool:
        ...

    def seal(self, tenant_id: str, scope_id: str, generation: int, *, aad: bytes, plaintext: bytes) -> bytes:
        ...

    def unseal(self, tenant_id: str, scope_id: str, generation: int, *, aad: bytes, ciphertext: bytes) -> bytes:
        ...

    def erase_scope(self, tenant_id: str, scope_id: str, *, reason: str) -> Dict[str, Any]:
        ...

    def erasure_status(self, tenant_id: str, scope_id: str) -> Dict[str, Any]:
        ...


@runtime_checkable
class DerivedStorePort(Protocol):
    """Port for scope-bound encrypted chunked objects & derived preview artifacts."""

    def put_chunked_object(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_key: str,
        data: bytes,
        metadata: Mapping[str, Any],
    ) -> Dict[str, Any]:
        ...

    def read_verified_range(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_id: str,
        start: int,
        end: int,
    ) -> Iterator[bytes]:
        ...

    def invalidate_scope_source(self, *, tenant_id: str, scope_id: str, source_key: str) -> int:
        ...


@runtime_checkable
class PreviewJobPort(Protocol):
    """Port tracking asynchronous isolated conversion job state."""

    def create_job(self, job: PreviewJob) -> PreviewJob:
        ...

    def get_job(self, tenant_id: str, job_id: str) -> Optional[PreviewJob]:
        ...

    def update_job_state(self, tenant_id: str, job_id: str, state: str, *, error_code: Optional[str] = None) -> Optional[PreviewJob]:
        ...

    def cancel_for_source(self, tenant_id: str, scope_id: str, source_key: str) -> int:
        ...


@runtime_checkable
class ConversionWorkerPort(Protocol):
    """Port delegating untrusted document/media probing and rendering to isolated workers."""

    def probe_and_convert(
        self,
        *,
        tenant_id: str,
        session_id: str,
        job_id: str,
        attempt: int,
        source_version: str,
        policy_version: int,
        filename: str,
        data: bytes,
        detected_format: str,
        max_pages: int,
    ) -> Dict[str, Any]:
        ...
