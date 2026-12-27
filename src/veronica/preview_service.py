"""Unified Multi-Format Preview & Edit Application Service.

Zero external dependencies (Python 3.14+ stdlib only).

Hardened orchestration invariants:
  - Per-operation authorization (read / probe / convert / render / download / edit / export / erase).
  - Never serves untrusted HTML/SVG/Office/unapproved PDF inline on Studio same-origin.
  - All descriptor payloads (including `inline_text`) are encrypted per `(tenant_id, scope_id, generation)`
    and physically purged on BP03R2 erasure along with idempotency receipts.
  - Persistent erasure barrier blocks implicit regeneration after session erasure.
  - Atomic idempotency reservation (`in_progress -> committed | failed`) prevents concurrent duplicate writes.
  - Persistent monotonic source-version table prevents late conversion resurrection.
  - Strict RFC 9110 single-range streaming (`If-Match`, `If-None-Match`, `If-Range`, `HEAD`, `200/206/304/412/416`)
    with explicitly closable revocable stream leases.
"""

from __future__ import annotations

import base64
import concurrent.futures
from contextlib import contextmanager
from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import socket
import sqlite3
import tempfile
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Set, Tuple
from urllib import parse as urlparse
from uuid import uuid4

from veronica.adapters.artifact_blob_boundary import MAX_BYTES as DELIVERY_MAX_BYTES
from veronica.adapters.office_engine_boundary import (
    MAX_OFFICE_CALLBACK_BYTES,
    OfficeEngineSessionManager,
)
from veronica.adapters.preview_annotations_store import (
    AnnotationConflictError,
    AnnotationForbiddenError,
    AnnotationNotFoundError,
    AnnotationPreconditionRequiredError,
    PreviewAnnotationsStore,
)
from veronica.adapters.preview_derived_store import (
    EncryptedChunkedDerivedStore,
    SessionGenerationKeyStore,
)
from veronica.adapters.preview_postgres_store import (
    PostgresPreviewConnection,
    SharedPostgresPreviewProxy,
    acquire_preview_advisory_locks,
)
from veronica.adapters.sandbox_boundary import (
    MAX_CHUNKED_FILE_WRITE_BYTES as SANDBOX_MAX_EDIT_BYTES,
    MAX_FILE_WRITE_BYTES as SANDBOX_MAX_FILE_WRITE_BYTES,
)
from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry
from veronica.adapters.storage_backends import (
    CloudFsAdapter,
    ObjectStorageAdapter,
    StorageConflictError,
    StoragePreconditionRequiredError,
)
from veronica.adapters.storage_connection_store import PreviewGovernanceStore
from veronica.adapters.watermark_rasterizer import (
    RASTERIZABLE_IMAGE_MIMES,
    ServerWatermarkRasterizer,
    WatermarkRasterizerError,
)
from veronica.computer_replay import parse_http_byte_range
from veronica.office_ooxml_patch import (
    OfficePatchError,
    OfficePatchLimits,
    SUPPORTED_PATCH_OPERATIONS,
    apply_office_patch,
    extract_office_edit_model,
)
from veronica.preview_contract import (
    CURRENT_PREVIEW_SCHEMA_VERSION,
    AllowedActions,
    DEFAULT_EDIT_MODE_BY_FORMAT,
    DEFAULT_RENDER_WINDOW_PAGES,
    EditCapability,
    EditRequest,
    EditResult,
    HARD_MAX_INLINE_BYTES,
    OFFICE_FORMATS,
    HARD_MAX_PAGES,
    PreviewContractError,
    PreviewJob,
    PreviewSource,
    Representation,
    SourceSnapshot,
    WRITABLE_OFFICE_FORMATS,
    authorize_representation_access,
    build_dynamic_watermark,
    can_access_presentation_scene,
)
from veronica.preview_presentation_scene import extract_presentation_scene
from veronica.preview_formats import (
    FormatDetectionResult,
    MIME_BY_FORMAT,
    StreamingContentScanner,
    align_utf8_window_slice,
    check_content_safety,
    default_representation_profile,
    detect_real_format,
    detect_real_format_from_header,
    inspect_zip_office_file,
    read_delimited_window_streaming,
    search_stream_literal,
    validate_png_bytes,
)
from veronica.preview_worker_service import (
    CONVERTER_VERSION,
    IsolatedLocalConversionWorker,
    RemotePreviewWorkerClient,
)


_FENCED_CODE_RE = re.compile(r'```([A-Za-z0-9_.+-]*)\n(.*?)```', re.DOTALL)
_SNIPPET_EXT_MAP: Mapping[str, str] = {
    'python': 'py', 'py': 'py', 'typescript': 'ts', 'ts': 'ts', 'tsx': 'tsx',
    'javascript': 'js', 'js': 'js', 'jsx': 'jsx', 'json': 'json', 'yaml': 'yaml',
    'yml': 'yaml', 'html': 'html', 'svg': 'svg', 'markdown': 'md', 'md': 'md',
    'csv': 'csv', 'tsv': 'tsv', 'sql': 'sql', 'bash': 'sh', 'sh': 'sh',
    'go': 'go', 'rust': 'rs', 'css': 'css', 'xml': 'xml', 'txt': 'txt',
}
# Formats allowed to be served inline on Studio same-origin content endpoint.
# HTML/SVG/Office/Binary MUST NEVER be served inline on Studio origin!
_SAFE_INLINE_STREAM_FORMATS = frozenset(('image', 'video', 'audio', 'code', 'text', 'markdown', 'json', 'yaml', 'csv', 'tsv'))


class PreviewForbiddenError(PermissionError):
    """Fail-closed authorization error (HTTP 403); hides resource existence, size, and validators."""


class PreviewNotFoundError(FileNotFoundError):
    """Resource not found (HTTP 404)."""


class PreviewPreconditionFailedError(ValueError):
    """HTTP 412 Precondition Failed or 409 Conflict."""

    def __init__(self, code: str, *, status_code: int = 412, current_version_token: Optional[str] = None) -> None:
        self.code = code
        self.status_code = status_code
        self.current_version_token = current_version_token
        super().__init__(code)


class PreviewPreconditionRequiredError(ValueError):
    """HTTP 428 Precondition Required when baseline version token is omitted on overwrite."""


class PreviewMethodNotAllowedError(ValueError):
    """HTTP 405 Method Not Allowed (e.g. attempting in-place overwrite on immutable delivery)."""


class PreviewOverloadError(RuntimeError):
    """HTTP 429 Too Many Requests when bounded async conversion capacity is saturated."""

    def __init__(self, code: str = 'preview-async-job-quota-exceeded', *, status_code: int = 429) -> None:
        self.code = code
        self.status_code = status_code
        super().__init__(code)


@dataclass
class PreparedRangeStream:
    """Prepared RFC 9110 streaming response with explicit lease cleanup."""

    status_code: int
    headers: Tuple[Tuple[str, str], ...]
    chunks: Optional[Iterator[bytes]] = None
    head_only: bool = False
    lease_id: Optional[str] = None
    _on_close: Optional[Callable[[], None]] = None

    def close(self) -> None:
        if self.chunks is not None:
            close_fn = getattr(self.chunks, 'close', None)
            if callable(close_fn):
                try:
                    close_fn()
                except Exception:
                    pass
        if self._on_close is not None:
            cb = self._on_close
            self._on_close = None
            try:
                cb()
            except Exception:
                pass


def _source_key(source: PreviewSource) -> str:
    if source.kind == 'sandbox_file':
        return f'sandbox:{source.session_id}:{source.path}'
    if source.kind == 'delivery_revision':
        return f'delivery:{source.session_id}:{source.revision_id}:{source.asset_id or ""}'
    if source.kind == 'snippet':
        return f'snippet:{source.session_id}:{source.branch_id or ""}:{source.message_id}:{source.snippet_index or 0}'
    if source.kind == 'object_storage':
        norm_bucket = (source.bucket or '').strip().lower()
        ver_part = f':v={source.version_id}' if source.version_id else ':latest'
        return f'obj:{source.tenant_id}:{source.connection_id}:{norm_bucket}:{source.object_key}{ver_part}'
    return f'cfs:{source.tenant_id}:{source.connection_id}:{source.relative_path}'


def _scope_id_for_source(source: PreviewSource, principal_id: str) -> str:
    if source.session_id:
        return f'session:{source.session_id}'
    return f'storage:{principal_id}:{source.connection_id or "default"}'


def _parse_etag_list(header_val: str) -> Tuple[bool, List[Tuple[bool, str]]]:
    """Parse RFC 9110 entity-tag list (`*` or comma-separated `W/"..."` / `"..."`)."""
    raw = str(header_val or '').strip()
    if raw == '*':
        return True, []
    tags: List[Tuple[bool, str]] = []
    pos = 0
    n = len(raw)
    while pos < n:
        while pos < n and raw[pos] in ' \t':
            pos += 1
        if pos >= n:
            break
        if tags:
            # P1-12: Strictly require a comma separator between entity-tags
            if raw[pos] != ',':
                return False, []
            pos += 1
            while pos < n and raw[pos] in ' \t':
                pos += 1
            if pos >= n:
                return False, []
        weak = False
        if raw[pos:pos + 2] in ('W/', 'w/'):
            weak = True
            pos += 2
        if pos >= n or raw[pos] != '"':
            return False, []
        end = raw.find('"', pos + 1)
        if end < 0:
            return False, []
        tags.append((weak, raw[pos:end + 1]))
        pos = end + 1
    return False, tags


def _if_match_satisfies(header_val: str, current_etag: str) -> bool:
    """RFC 9110 §13.1.1 If-Match requires strong comparison."""
    is_star, tags = _parse_etag_list(header_val)
    if is_star:
        return True
    if not tags:
        return False
    for weak, tag in tags:
        if not weak and tag == current_etag:
            return True
    return False


def _if_none_match_matches(header_val: str, current_etag: str) -> bool:
    """RFC 9110 §13.1.2 If-None-Match uses weak comparison."""
    is_star, tags = _parse_etag_list(header_val)
    if is_star:
        return True
    for _, tag in tags:
        if tag == current_etag:
            return True
    return False


class _PreviewWorkerHolderStore:
    """Durable open-holder registry (`preview_worker_holders`) for P0-02 remote worker BP03R2 erasure."""

    def __init__(self, db: Any, *, lock: threading.RLock, is_pg: bool) -> None:
        self._db = db
        self._lock = lock
        self._is_pg = is_pg

    def record_open_holder(
        self,
        *,
        worker_instance_id: str,
        worker_endpoint: str,
        job_id: str,
        attempt: int,
        tenant_id: str,
        scope_hash: str,
        scope_id: str,
        generation: int,
        state: str = 'active',
        stage_id: str = '',
    ) -> str:
        holder_id = 'whld_' + uuid4().hex
        now = time.time()
        with self._lock:
            with self._db:
                if scope_id:
                    acquire_preview_advisory_locks(
                        self._db,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=self._is_pg,
                    )
                self._db.execute(
                    """
                    INSERT INTO preview_worker_holders (
                        holder_id, worker_instance_id, worker_endpoint, job_id, attempt,
                        tenant_id, scope_hash, scope_id, generation, stage_id,
                        state, last_error, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                    """,
                    (
                        holder_id,
                        worker_instance_id,
                        worker_endpoint,
                        job_id,
                        int(attempt),
                        tenant_id,
                        scope_hash,
                        scope_id,
                        int(generation),
                        stage_id,
                        state,
                        now,
                        now,
                    ),
                )
        return holder_id

    def update_holder_state(
        self,
        *,
        holder_id: str,
        state: str,
        stage_id: Optional[str] = None,
        last_error: str = '',
    ) -> None:
        now = time.time()
        with self._lock:
            with self._db:
                if stage_id is not None:
                    self._db.execute(
                        """
                        UPDATE preview_worker_holders
                        SET state = ?, stage_id = ?, last_error = ?, updated_at = ?
                        WHERE holder_id = ? AND state != 'worker_cleaned'
                        """,
                        (state, stage_id, str(last_error or '')[:200], now, holder_id),
                    )
                else:
                    self._db.execute(
                        """
                        UPDATE preview_worker_holders
                        SET state = ?, last_error = ?, updated_at = ?
                        WHERE holder_id = ? AND state != 'worker_cleaned'
                        """,
                        (state, str(last_error or '')[:200], now, holder_id),
                    )

    def list_open_holders(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        erased_generation: int,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._db.execute(
                """
                SELECT holder_id, worker_instance_id, worker_endpoint, job_id, attempt,
                       tenant_id, scope_hash, scope_id, generation, stage_id, state
                FROM preview_worker_holders
                WHERE tenant_id = ? AND scope_id = ? AND generation <= ?
                  AND state IN ('active', 'staged', 'unconfirmed')
                """,
                (tenant_id, scope_id, int(erased_generation)),
            ).fetchall()
        return [dict(r) for r in rows]


class PreviewService:
    """Authoritative Preview & Edit orchestrator backed by Veronica's narrow ports."""

    def __init__(
        self,
        data_dir: Path,
        *,
        postgres_dsn: Optional[str] = None,
        pg_conn: Optional[Any] = None,
        secret_registry: Optional[LogicalSecretRegistry] = None,
        object_storage_adapter: Optional[ObjectStorageAdapter] = None,
        cloud_fs_adapter: Optional[CloudFsAdapter] = None,
        conversion_worker: Optional[Any] = None,
        chunk_size: int = 256 * 1024,
        stream_recheck_interval_seconds: float = 2.0,
        stream_recheck_byte_threshold: int = 256 * 1024,
        sandbox_resolver: Optional[Callable[..., Any]] = None,
        sandbox_writer: Optional[Callable[..., Dict[str, Any]]] = None,
        delivery_resolver: Optional[Callable[..., Tuple[Dict[str, Any], bytes]]] = None,
        delivery_validator: Optional[Callable[..., bool]] = None,
        delivery_publisher: Optional[Callable[..., Dict[str, Any]]] = None,
        snippet_resolver: Optional[Callable[..., Tuple[str, str, str]]] = None,
        action_authorizer: Optional[Callable[..., bool]] = None,
        app_id_resolver: Optional[Callable[..., Optional[str]]] = None,
        interactive_html_approver: Optional[Callable[..., bool]] = None,
        defer_startup_replay: bool = False,
        max_async_workers: int = 4,
        max_active_async_jobs: int = 16,
        replica_incarnation_id: Optional[str] = None,
        pod_uid: Optional[str] = None,
        storage_instance_id: Optional[str] = None,
        watermark_rasterizer: Optional[ServerWatermarkRasterizer] = None,
    ) -> None:
        self._owns_pg_conn = False
        self._pg_conn: Optional[Any] = pg_conn
        self._session_erasure_listeners: List[Callable[[str, str, str], None]] = []
        # P0-01: Per-replica incarnation & storage instance identity for honest cross-replica BP03R2 cleanup
        self._replica_incarnation_id: str = (
            str(replica_incarnation_id).strip()
            if replica_incarnation_id
            else f'rep_{uuid4().hex}'
        )
        self._pod_uid: str = (
            str(pod_uid).strip()
            if pod_uid
            else (
                os.environ.get('VERONICA_POD_UID', '').strip()
                or os.environ.get('POD_UID', '').strip()
                or socket.gethostname()
            )
        )
        self._storage_instance_id: str = (
            str(storage_instance_id).strip()
            if storage_instance_id
            else (
                os.environ.get('VERONICA_TEMP_STORAGE_INSTANCE_ID', '').strip()
                or (
                    f'pod:{self._pod_uid}:{self._replica_incarnation_id}'
                    if (self._pg_conn is not None or bool(postgres_dsn))
                    else f'local-root:{hashlib.sha256(str(Path(data_dir).resolve()).encode("utf-8")).hexdigest()[:24]}'
                )
            )
        )
        self._temp_root: Path = Path(tempfile.gettempdir()).resolve()
        if self._pg_conn is None and postgres_dsn:
            self._pg_conn = PostgresPreviewConnection(postgres_dsn)
            self._owns_pg_conn = True

        if os.environ.get('VERONICA_PREVIEW_REQUIRE_SHARED_PG', '').strip() == '1':
            if self._pg_conn is None:
                raise RuntimeError(
                    'preview-shared-postgres-adapter-required: SQLite WAL preview stores are forbidden in multi-replica production mode'
                )
            if not os.environ.get('VERONICA_SHARED_PREVIEW_DIR', '').strip():
                raise RuntimeError(
                    'preview-shared-dir-required-for-pg-replicas: VERONICA_SHARED_PREVIEW_DIR must be configured for shared encrypted chunks/pages'
                )

        self._root = Path(data_dir).resolve() / 'preview_service'
        self._root.mkdir(parents=True, mode=0o700, exist_ok=True)

        # P0-1 & P1-4: Single unified lock hierarchy across PreviewService, KeyStore, DerivedStore & ShareService
        # (`self._lock` -> optional PG advisory lock; NEVER reversed!)
        self._lock = threading.RLock()
        # P0-2: Dedicated leaf lock for BP03R2 active plaintext temp-dir & conversion task registry
        self._work_lock = threading.Lock()
        self._active_work: Dict[str, Dict[str, Any]] = {}
        self._pending_plaintext_cleanup: Dict[Tuple[str, str, int], Set[Path]] = {}
        # P1-12: Bounded async worker pool & active job quota
        self._closing = False
        self._async_max_workers = max(1, int(max_async_workers))
        self._async_max_active = max(1, int(max_active_async_jobs))
        self._async_job_sem = threading.BoundedSemaphore(self._async_max_active)
        self._async_executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=self._async_max_workers,
            thread_name_prefix='veronica-preview-async',
        )

        pg_proxy = SharedPostgresPreviewProxy(self._pg_conn) if self._pg_conn is not None else None
        self.secret_registry = secret_registry or LogicalSecretRegistry()
        self.governance = PreviewGovernanceStore(self._root / 'governance.sqlite', postgres_dsn=postgres_dsn, pg_conn=pg_proxy)
        self.keys = SessionGenerationKeyStore(self._root / 'keys.sqlite', pg_conn=pg_proxy, lock=self._lock)
        self.derived = EncryptedChunkedDerivedStore(
            self._root / 'derived',
            self.keys,
            chunk_size=chunk_size,
            pg_conn=pg_proxy,
            lock=self._lock,
        )
        self.object_storage = object_storage_adapter or ObjectStorageAdapter(
            secret_registry=self.secret_registry,
        )
        self.cloud_fs = cloud_fs_adapter or CloudFsAdapter()

        # P0-13: Never silently run host external conversion binaries inside the control plane.
        if conversion_worker is not None:
            self.worker: Any = conversion_worker
        else:
            worker_mode = os.environ.get('VERONICA_PREVIEW_WORKER_MODE', '').strip().lower()
            worker_url = os.environ.get('VERONICA_PREVIEW_WORKER_URL', '').strip()
            worker_secret = os.environ.get('VERONICA_PREVIEW_WORKER_SECRET', '').strip()
            if worker_mode not in ('', 'minimal_local', 'remote_required', 'local_full_dev'):
                raise RuntimeError(f'preview-invalid-worker-mode:{worker_mode}')
            if worker_mode == 'remote_required' or worker_url:
                if not worker_url or len(worker_secret) < 16:
                    raise RuntimeError('preview-remote-worker-misconfigured')
                self.worker = RemotePreviewWorkerClient(base_url=worker_url, shared_secret=worker_secret)
            elif worker_mode == 'local_full_dev':
                self.worker = IsolatedLocalConversionWorker(force_minimal=False)
            else:
                # Default safe mode: pure-Python minimal_local (no host LibreOffice/Poppler/FFmpeg discovery)
                self.worker = IsolatedLocalConversionWorker(force_minimal=True)

        self._stream_recheck_interval = max(0.05, float(stream_recheck_interval_seconds))
        self._stream_recheck_bytes = max(4096, int(stream_recheck_byte_threshold))

        self._sandbox_resolver = sandbox_resolver
        self._sandbox_writer = sandbox_writer
        self._delivery_resolver = delivery_resolver
        self._delivery_validator = delivery_validator
        self._delivery_publisher = delivery_publisher
        self._snippet_resolver = snippet_resolver
        self._action_authorizer = action_authorizer
        self._app_id_resolver = app_id_resolver
        self._interactive_html_approver = interactive_html_approver

        self._active_leases: Dict[str, Dict[str, Any]] = {}
        # Singleflight table strictly protects map access only (never held across I/O/DB/Worker waits)
        self._sf_lock = threading.Lock()
        self._sf_flights: Dict[Tuple[str, str, str, str, int, int], Dict[str, Any]] = {}
        self._worker_stages: Dict[Tuple[str, str, str], Dict[str, Any]] = {}

        if pg_proxy is not None:
            self._db: Any = pg_proxy
        else:
            self._db = sqlite3.connect(str(self._root / 'descriptors.sqlite'), timeout=30.0, check_same_thread=False)
            self._db.row_factory = sqlite3.Row
            self._db.execute('PRAGMA journal_mode=WAL')
            self._db.execute('PRAGMA synchronous=FULL')
            self._db.execute('PRAGMA busy_timeout=30000')
            # NEW-P0-05: Detect & purge legacy plaintext descriptor/idempotency schemas before serving
            legacy_purged = False
            desc_cols = {r['name'] for r in self._db.execute('PRAGMA table_info(preview_descriptors)').fetchall()}
            idem_cols = {r['name'] for r in self._db.execute('PRAGMA table_info(edit_idempotency)').fetchall()}
            with self._db:
                if desc_cols and ('descriptor_json' in desc_cols or 'descriptor_sealed' not in desc_cols):
                    self._db.execute('DROP TABLE preview_descriptors')
                    desc_cols = set()
                    legacy_purged = True
                if idem_cols and ('result_json' in idem_cols or 'receipt_json' not in idem_cols or 'scope_id' not in idem_cols):
                    self._db.execute('DROP TABLE edit_idempotency')
                    idem_cols = set()
                    legacy_purged = True
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_descriptors (
                        descriptor_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        principal_id TEXT NOT NULL,
                        scope_id TEXT NOT NULL,
                        session_generation INTEGER NOT NULL,
                        source_key TEXT NOT NULL,
                        source_version_token TEXT NOT NULL,
                        chunk_object_id TEXT NOT NULL,
                        opaque_etag TEXT NOT NULL,
                        descriptor_sealed BLOB NOT NULL,
                        derived_cache_key TEXT,
                        app_id TEXT,
                        policy_version INTEGER NOT NULL DEFAULT 0,
                        policy_fingerprint TEXT NOT NULL DEFAULT '',
                        connection_version INTEGER NOT NULL DEFAULT 0,
                        invalidated INTEGER NOT NULL DEFAULT 0,
                        created_at REAL NOT NULL
                    )
                    """
                )
                if desc_cols and 'policy_fingerprint' not in desc_cols:
                    self._db.execute("ALTER TABLE preview_descriptors ADD COLUMN policy_fingerprint TEXT NOT NULL DEFAULT ''")
                if desc_cols and 'connection_version' not in desc_cols:
                    self._db.execute('ALTER TABLE preview_descriptors ADD COLUMN connection_version INTEGER NOT NULL DEFAULT 0')
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS source_versions (
                        tenant_id TEXT NOT NULL,
                        scope_id TEXT NOT NULL,
                        source_key TEXT NOT NULL,
                        version_token TEXT NOT NULL,
                        seq INTEGER NOT NULL DEFAULT 1,
                        source_epoch INTEGER NOT NULL DEFAULT 1,
                        updated_at REAL NOT NULL,
                        PRIMARY KEY (tenant_id, scope_id, source_key)
                    )
                    """
                )
                sv_cols = {r['name'] for r in self._db.execute('PRAGMA table_info(source_versions)').fetchall()}
                if sv_cols and 'source_epoch' not in sv_cols:
                    self._db.execute('ALTER TABLE source_versions ADD COLUMN source_epoch INTEGER NOT NULL DEFAULT 1')
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS edit_idempotency (
                        tenant_id TEXT NOT NULL,
                        principal_id TEXT NOT NULL,
                        idempotency_key TEXT NOT NULL,
                        scope_id TEXT NOT NULL,
                        request_digest TEXT NOT NULL,
                        state TEXT NOT NULL,
                        attempt_token TEXT NOT NULL DEFAULT '',
                        receipt_json TEXT NOT NULL DEFAULT '{}',
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL,
                        PRIMARY KEY (tenant_id, principal_id, idempotency_key)
                    )
                    """
                )
                if idem_cols and 'attempt_token' not in idem_cols:
                    self._db.execute("ALTER TABLE edit_idempotency ADD COLUMN attempt_token TEXT NOT NULL DEFAULT ''")
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_range_leases (
                        lease_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        scope_id TEXT NOT NULL,
                        source_key TEXT NOT NULL,
                        session_generation INTEGER NOT NULL,
                        revoked INTEGER NOT NULL DEFAULT 0,
                        expires_at REAL NOT NULL,
                        created_at REAL NOT NULL
                    )
                    """
                )
                pclean_cols = {
                    r['name'] for r in self._db.execute('PRAGMA table_info(pending_plaintext_cleanup)').fetchall()
                }
                legacy_pclean_rows: List[Tuple[str, str, int, str, float]] = []
                if pclean_cols and 'cleanup_id' not in pclean_cols:
                    # Preserve legacy pending obligations while migrating to Wave 3 replica-scoped barrier schema
                    legacy_pclean_rows = [
                        (
                            str(r['tenant_id']),
                            str(r['scope_id']),
                            int(r['generation']),
                            str(r['temp_path']),
                            float(r['created_at']),
                        )
                        for r in self._db.execute(
                            'SELECT tenant_id, scope_id, generation, temp_path, created_at FROM pending_plaintext_cleanup'
                        ).fetchall()
                    ]
                    self._db.execute('DROP TABLE pending_plaintext_cleanup')
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS pending_plaintext_cleanup (
                        cleanup_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        scope_id TEXT NOT NULL,
                        generation INTEGER NOT NULL,
                        replica_incarnation_id TEXT NOT NULL DEFAULT '',
                        pod_uid TEXT NOT NULL DEFAULT '',
                        storage_instance_id TEXT NOT NULL DEFAULT '',
                        rel_path TEXT NOT NULL DEFAULT '',
                        temp_path TEXT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'active',
                        fencing_token INTEGER NOT NULL DEFAULT 0,
                        claimed_by TEXT NOT NULL DEFAULT '',
                        claimed_at REAL NOT NULL DEFAULT 0,
                        last_error TEXT NOT NULL DEFAULT '',
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL DEFAULT 0
                    )
                    """
                )
                for l_tid, l_sid, l_gen, l_path, l_created in legacy_pclean_rows:
                    mig_cid = 'ptcln_mig_' + hashlib.sha256(
                        f'{l_tid}|{l_sid}|{l_gen}|{l_path}'.encode('utf-8')
                    ).hexdigest()[:24]
                    self._db.execute(
                        """
                        INSERT INTO pending_plaintext_cleanup (
                            cleanup_id, tenant_id, scope_id, generation,
                            replica_incarnation_id, pod_uid, storage_instance_id,
                            rel_path, temp_path, status, fencing_token,
                            claimed_by, claimed_at, last_error, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'cleanup_pending', 0, '', 0, 'migrated-legacy-obligation', ?, ?)
                        ON CONFLICT (cleanup_id) DO NOTHING
                        """,
                        (
                            mig_cid,
                            l_tid,
                            l_sid,
                            l_gen,
                            self._replica_incarnation_id,
                            self._pod_uid,
                            self._storage_instance_id,
                            self._compute_temp_rel_path(Path(l_path)),
                            l_path,
                            l_created,
                            time.time(),
                        ),
                    )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_plaintext_cleanup_scope ON pending_plaintext_cleanup (tenant_id, scope_id, generation, status)'
                )
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_worker_holders (
                        holder_id TEXT PRIMARY KEY,
                        worker_instance_id TEXT NOT NULL,
                        worker_endpoint TEXT NOT NULL DEFAULT '',
                        job_id TEXT NOT NULL,
                        attempt INTEGER NOT NULL,
                        tenant_id TEXT NOT NULL,
                        scope_hash TEXT NOT NULL,
                        scope_id TEXT NOT NULL,
                        generation INTEGER NOT NULL,
                        stage_id TEXT NOT NULL DEFAULT '',
                        state TEXT NOT NULL,
                        last_error TEXT NOT NULL DEFAULT '',
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL
                    )
                    """
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_worker_holders_scope ON preview_worker_holders (tenant_id, scope_id, generation, state)'
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_worker_holders_stage ON preview_worker_holders (stage_id)'
                )
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_source_write_coords (
                        coord_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        source_key TEXT NOT NULL,
                        scope_id TEXT NOT NULL DEFAULT '',
                        writer_kind TEXT NOT NULL,
                        owner_id TEXT NOT NULL,
                        lock_id TEXT NOT NULL DEFAULT '',
                        lock_generation INTEGER NOT NULL DEFAULT 0,
                        expected_version_token TEXT NOT NULL DEFAULT '',
                        target_version_token TEXT NOT NULL DEFAULT '',
                        state TEXT NOT NULL,
                        lease_until REAL NOT NULL DEFAULT 0,
                        last_error TEXT NOT NULL DEFAULT '',
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL
                    )
                    """
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_source_write_coords_key ON preview_source_write_coords (tenant_id, source_key, state)'
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_desc_scope_source ON preview_descriptors (tenant_id, scope_id, source_key)'
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_idem_scope ON edit_idempotency (tenant_id, scope_id)'
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_range_lease_scope ON preview_range_leases (tenant_id, scope_id, source_key)'
                )
            if legacy_purged:
                self._db.execute('VACUUM')
                self._db.execute('PRAGMA wal_checkpoint(TRUNCATE)')

        # Boundary-4 Office engine session & standard WOPI Host coordinator
        self.office_sessions = OfficeEngineSessionManager(self, secret_registry=self.secret_registry)
        # BP03R2 encrypted document annotations store (shares DB, lock & generation key store)
        self.annotations = PreviewAnnotationsStore(
            self._db,
            self.keys,
            lock=self._lock,
            is_pg=(self._pg_conn is not None),
        )
        # P0-02: Durable open-holder store wired into RemotePreviewWorkerClient
        self._worker_holder_store = _PreviewWorkerHolderStore(
            self._db,
            lock=self._lock,
            is_pg=(self._pg_conn is not None),
        )
        if hasattr(self.worker, 'set_holder_store'):
            self.worker.set_holder_store(self._worker_holder_store)
        # P1-15: Per-user isolated server-side raster watermark adapter (optional Pillow isolated in adapters/)
        self.watermark_rasterizer = watermark_rasterizer or ServerWatermarkRasterizer()

        # Register physical descriptor & idempotency purge hook alongside chunk/cache purge
        self.keys.add_cleanup_hook(self._purge_erased_scope_records)
        # BP03R2 startup recovery: replay persisted erasure dispositions after all hooks are registered
        if not defer_startup_replay:
            self.keys.replay_erasure_dispositions()

    @property
    def storage_backend(self) -> str:
        return 'postgresql' if self._pg_conn is not None else 'sqlite'

    # ── BP03R2 Cross-Replica Plaintext Temp-File & Active Conversion Barrier (P0-01) ──

    @property
    def replica_incarnation_id(self) -> str:
        return self._replica_incarnation_id

    @property
    def storage_instance_id(self) -> str:
        return self._storage_instance_id

    def _compute_temp_rel_path(self, path: Path) -> str:
        try:
            return str(path.resolve().relative_to(self._temp_root))
        except Exception:
            return path.name or str(path)

    def _register_plaintext_obligation_atomic(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        path: Path,
        cancel_event: Optional[threading.Event] = None,
    ) -> str:
        """Atomically verify `not is_erased()` AND persist cleanup obligation inside ONE tx & scope lock.

        P0-01 fail-closed invariant: if the scope is erased, cancelled, closed, or DB registration fails,
        immediately delete `path` and raise so no unregistered plaintext temp dir can ever be populated.
        """
        p = Path(path)
        if getattr(self.derived, '_closed', False) or self._closing:
            shutil.rmtree(p, ignore_errors=True)
            raise PreviewForbiddenError('preview-service-closed')
        cleanup_id = 'ptcln_' + uuid4().hex
        rel_path = self._compute_temp_rel_path(p)
        now = time.time()
        try:
            with self._lock:
                self._db.execute('BEGIN IMMEDIATE')
                try:
                    acquire_preview_advisory_locks(
                        self._db,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=(self._pg_conn is not None),
                    )
                    if (
                        self.keys.is_erased(tenant_id, scope_id, int(generation))
                        or (cancel_event is not None and cancel_event.is_set())
                    ):
                        self._db.rollback()
                        shutil.rmtree(p, ignore_errors=True)
                        raise PreviewForbiddenError('preview-scope-erased')
                    self._db.execute(
                        """
                        INSERT INTO pending_plaintext_cleanup (
                            cleanup_id, tenant_id, scope_id, generation,
                            replica_incarnation_id, pod_uid, storage_instance_id,
                            rel_path, temp_path, status, fencing_token,
                            claimed_by, claimed_at, last_error, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', 0, '', 0, '', ?, ?)
                        """,
                        (
                            cleanup_id,
                            tenant_id,
                            scope_id,
                            int(generation),
                            self._replica_incarnation_id,
                            self._pod_uid,
                            self._storage_instance_id,
                            rel_path,
                            str(p),
                            now,
                            now,
                        ),
                    )
                    self._db.commit()
                except BaseException:
                    if getattr(self._db, 'in_transaction', False):
                        self._db.rollback()
                    raise
        except PreviewForbiddenError:
            shutil.rmtree(p, ignore_errors=True)
            raise
        except BaseException:
            shutil.rmtree(p, ignore_errors=True)
            raise
        return cleanup_id

    def _persist_pending_plaintext_path(
        self,
        tenant_id: str,
        scope_id: str,
        generation: int,
        path: Path,
    ) -> str:
        """Backwards-compatible alias delegating to atomic P0-01 obligation registration."""
        return self._register_plaintext_obligation_atomic(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=generation,
            path=Path(path),
        )

    def _claim_and_verify_local_plaintext_removal(
        self,
        *,
        cleanup_id: str,
        tenant_id: str,
        scope_id: str,
        path: Path,
        storage_instance_id: str,
    ) -> Tuple[bool, str]:
        """Claim a cleanup obligation with fencing token CAS and distinguish true ENOENT vs storage unavailable."""
        if storage_instance_id != self._storage_instance_id:
            # Cross-replica honesty: NEVER probe local disk or fabricate completion for another replica's storage!
            now = time.time()
            with self._lock:
                with self._db:
                    acquire_preview_advisory_locks(
                        self._db,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=(self._pg_conn is not None),
                    )
                    self._db.execute(
                        """
                        UPDATE pending_plaintext_cleanup
                        SET status = 'cleanup_pending',
                            last_error = 'foreign-replica-storage-unverified',
                            updated_at = ?
                        WHERE cleanup_id = ? AND status NOT IN ('cleaned', 'audited_recovered')
                        """,
                        (now, cleanup_id),
                    )
            return False, 'foreign-replica-storage-unverified'

        now = time.time()
        fencing_token = 0
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=(self._pg_conn is not None),
                )
                row = self._db.execute(
                    'SELECT status, fencing_token FROM pending_plaintext_cleanup WHERE cleanup_id = ?',
                    (cleanup_id,),
                ).fetchone()
                if row is None or str(row['status']) in ('cleaned', 'audited_recovered'):
                    self._db.commit()
                    return True, ''
                prev_tok = int(row['fencing_token'] or 0)
                fencing_token = prev_tok + 1
                cur = self._db.execute(
                    """
                    UPDATE pending_plaintext_cleanup
                    SET status = 'claiming',
                        fencing_token = ?,
                        claimed_by = ?,
                        claimed_at = ?,
                        updated_at = ?
                    WHERE cleanup_id = ? AND fencing_token = ? AND status NOT IN ('cleaned', 'audited_recovered')
                    """,
                    (fencing_token, self._replica_incarnation_id, now, now, cleanup_id, prev_tok),
                )
                if cur.rowcount != 1:
                    self._db.rollback()
                    return False, 'claim-cas-lost'
                self._db.commit()
            except BaseException:
                if getattr(self._db, 'in_transaction', False):
                    self._db.rollback()
                raise

        # Distinguish true ENOENT vs storage unavailable by verifying parent directory accessibility first
        p = Path(path)
        parent = p.parent
        try:
            parent_stat = os.stat(parent)
            if not os.path.isdir(parent) or parent_stat is None:
                raise OSError(errno.ENOTDIR, 'parent-temp-root-not-dir')
        except OSError as exc:
            err = f'storage-unavailable:{exc.errno or type(exc).__name__}'
            self._cas_update_plaintext_cleanup_status(
                cleanup_id=cleanup_id,
                tenant_id=tenant_id,
                scope_id=scope_id,
                fencing_token=fencing_token,
                next_status='storage_unavailable',
                last_error=err,
            )
            return False, err

        # Inspect target with os.lstat so we separate true ENOENT from EIO/EACCES/ESTALE
        true_enoent = False
        err_detail = ''
        try:
            os.lstat(p)
        except FileNotFoundError:
            true_enoent = True
        except OSError as exc:
            err_detail = f'lstat-failed:{exc.errno or type(exc).__name__}'
        else:
            try:
                shutil.rmtree(p)
            except FileNotFoundError:
                true_enoent = True
            except OSError as exc:
                err_detail = f'rmtree-failed:{exc.errno or type(exc).__name__}'
            if not true_enoent and not err_detail:
                try:
                    os.lstat(p)
                    err_detail = 'target-still-exists-after-rmtree'
                except FileNotFoundError:
                    true_enoent = True
                except OSError as exc:
                    err_detail = f'post-delete-lstat-failed:{exc.errno or type(exc).__name__}'

        if true_enoent:
            cas_ok = self._cas_update_plaintext_cleanup_status(
                cleanup_id=cleanup_id,
                tenant_id=tenant_id,
                scope_id=scope_id,
                fencing_token=fencing_token,
                next_status='cleaned',
                last_error='',
            )
            return (True, '') if cas_ok else (False, 'finalize-cas-lost')

        self._cas_update_plaintext_cleanup_status(
            cleanup_id=cleanup_id,
            tenant_id=tenant_id,
            scope_id=scope_id,
            fencing_token=fencing_token,
            next_status='cleanup_pending',
            last_error=err_detail or 'cleanup-unverified',
        )
        return False, err_detail or 'cleanup-unverified'

    def _cas_update_plaintext_cleanup_status(
        self,
        *,
        cleanup_id: str,
        tenant_id: str,
        scope_id: str,
        fencing_token: int,
        next_status: str,
        last_error: str,
    ) -> bool:
        if getattr(self.derived, '_closed', False):
            return False
        now = time.time()
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=(self._pg_conn is not None),
                )
                cur = self._db.execute(
                    """
                    UPDATE pending_plaintext_cleanup
                    SET status = ?, last_error = ?, updated_at = ?
                    WHERE cleanup_id = ? AND fencing_token = ? AND claimed_by = ?
                    """,
                    (
                        next_status,
                        str(last_error or '')[:200],
                        now,
                        cleanup_id,
                        int(fencing_token),
                        self._replica_incarnation_id,
                    ),
                )
                return cur.rowcount == 1

    def _list_open_plaintext_obligations(
        self,
        tenant_id: str,
        scope_id: str,
        erased_generation: int,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._db.execute(
                """
                SELECT cleanup_id, tenant_id, scope_id, generation,
                       replica_incarnation_id, pod_uid, storage_instance_id,
                       rel_path, temp_path, status, fencing_token, last_error
                FROM pending_plaintext_cleanup
                WHERE tenant_id = ? AND scope_id = ? AND generation <= ?
                  AND status NOT IN ('cleaned', 'audited_recovered')
                """,
                (tenant_id, scope_id, int(erased_generation)),
            ).fetchall()
        return [dict(r) for r in rows]

    def acknowledge_orphaned_plaintext_cleanup(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        cleanup_id: str,
        actor_principal_id: str,
        reason: str,
    ) -> Dict[str, Any]:
        """Explicit audited operator recovery for an orphaned foreign-replica plaintext obligation (P0-01)."""
        clean_reason = str(reason or '').strip()[:200]
        if not clean_reason:
            raise PreviewContractError('plaintext-recovery-reason-required')
        now = time.time()
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=(self._pg_conn is not None),
                )
                row = self._db.execute(
                    'SELECT * FROM pending_plaintext_cleanup WHERE cleanup_id = ? AND tenant_id = ? AND scope_id = ?',
                    (cleanup_id, tenant_id, scope_id),
                ).fetchone()
                if row is None:
                    self._db.rollback()
                    raise PreviewNotFoundError('plaintext-cleanup-obligation-not-found')
                cur = self._db.execute(
                    """
                    UPDATE pending_plaintext_cleanup
                    SET status = 'audited_recovered',
                        claimed_by = ?,
                        claimed_at = ?,
                        last_error = ?,
                        updated_at = ?
                    WHERE cleanup_id = ? AND tenant_id = ? AND scope_id = ?
                      AND status NOT IN ('cleaned', 'audited_recovered')
                    """,
                    (
                        f'operator:{actor_principal_id}',
                        now,
                        f'audited_recovered:{clean_reason}',
                        now,
                        cleanup_id,
                        tenant_id,
                        scope_id,
                    ),
                )
                self._db.commit()
            except BaseException:
                if getattr(self._db, 'in_transaction', False):
                    self._db.rollback()
                raise
        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='preview.erasure.plaintext_audited_recovery',
            source_kind='plaintext_cleanup',
            source_ref=cleanup_id,
            target_ref=scope_id,
            auth_decision='allowed',
            outcome='ok' if cur.rowcount == 1 else 'already_resolved',
            detail={
                'origin_replica_incarnation_id': str(row['replica_incarnation_id']),
                'origin_pod_uid': str(row['pod_uid']),
                'origin_storage_instance_id': str(row['storage_instance_id']),
                'reason': clean_reason,
            },
        )
        retry_res = self.keys.retry_pending_cleanups(tenant_id=tenant_id)
        return {
            'ok': True,
            'cleanup_id': cleanup_id,
            'status': 'audited_recovered',
            'retry_result': retry_res,
            'erasure_status': self.keys.erasure_status(tenant_id, scope_id),
        }

    @contextmanager
    def _track_plaintext_work(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        kind: str,
        job_id: Optional[str] = None,
    ) -> Iterator[Dict[str, Any]]:
        """Register active plaintext temp dirs / conversion tasks inside the BP03R2 erasure barrier."""
        if self.keys.is_erased(tenant_id, scope_id, generation):
            raise PreviewForbiddenError('preview-scope-erased')
        work_id = uuid4().hex
        entry: Dict[str, Any] = {
            'work_id': work_id,
            'tenant_id': tenant_id,
            'scope_id': scope_id,
            'generation': int(generation),
            'kind': kind,
            'job_id': job_id,
            'cancel_event': threading.Event(),
            'done_event': threading.Event(),
            'temp_paths': set(),
            'cleanup_ids': {},
        }

        def _register_temp_dir(path: Path) -> str:
            p = Path(path)
            cleanup_id = self._register_plaintext_obligation_atomic(
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=int(generation),
                path=p,
                cancel_event=entry['cancel_event'],
            )
            with self._work_lock:
                entry['temp_paths'].add(p)
                entry['cleanup_ids'][p] = cleanup_id
            return cleanup_id

        def _cleanup_temp_dir(path: Path) -> None:
            p = Path(path)
            with self._work_lock:
                cleanup_id = entry['cleanup_ids'].get(p)
            if cleanup_id:
                ok_clean, _ = self._claim_and_verify_local_plaintext_removal(
                    cleanup_id=cleanup_id,
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    path=p,
                    storage_instance_id=self._storage_instance_id,
                )
            else:
                ok_clean = True
                if p.exists():
                    try:
                        shutil.rmtree(p)
                    except OSError:
                        ok_clean = not p.exists()
            with self._work_lock:
                entry['temp_paths'].discard(p)
                entry['cleanup_ids'].pop(p, None)
                if not ok_clean:
                    self._pending_plaintext_cleanup.setdefault((tenant_id, scope_id, int(generation)), set()).add(p)

        entry['register_temp_dir'] = _register_temp_dir
        entry['cleanup_temp_dir'] = _cleanup_temp_dir

        with self._work_lock:
            self._active_work[work_id] = entry
        try:
            yield entry
        finally:
            with self._work_lock:
                remaining = list(entry['temp_paths'])
            for p in remaining:
                _cleanup_temp_dir(p)
            with self._work_lock:
                self._active_work.pop(work_id, None)
                entry['done_event'].set()

    def _drain_and_purge_plaintext_work(
        self,
        tenant_id: str,
        scope_id: str,
        erased_generation: int,
        *,
        wait_timeout_seconds: float = 1.5,
    ) -> None:
        """Cancel active tasks, drain briefly, verify local & cross-replica plaintext obligations, or stay cleanup_pending."""
        with self._work_lock:
            matching = [
                e for e in self._active_work.values()
                if e['tenant_id'] == tenant_id
                and e['scope_id'] == scope_id
                and int(e['generation']) <= int(erased_generation)
            ]
            for e in matching:
                e['cancel_event'].set()
            job_ids = [str(e['job_id']) for e in matching if e.get('job_id')]
        if job_ids:
            self._propagate_worker_cancel(tenant_id, job_ids)

        deadline = time.monotonic() + max(0.05, float(wait_timeout_seconds))
        for e in matching:
            rem = deadline - time.monotonic()
            if rem > 0:
                e['done_event'].wait(timeout=rem)

        still_active = 0
        mem_paths: Dict[Tuple[Tuple[str, str, int], str], Path] = {}
        with self._work_lock:
            for e in self._active_work.values():
                if (
                    e['tenant_id'] == tenant_id
                    and e['scope_id'] == scope_id
                    and int(e['generation']) <= int(erased_generation)
                ):
                    still_active += 1
                    g_val = int(e['generation'])
                    for p in list(e['temp_paths']):
                        self._pending_plaintext_cleanup.setdefault((tenant_id, scope_id, g_val), set()).add(p)
            for key, paths in list(self._pending_plaintext_cleanup.items()):
                if key[0] == tenant_id and key[1] == scope_id and key[2] <= int(erased_generation):
                    for p in list(paths):
                        mem_paths[(key, str(p))] = p

        open_rows = self._list_open_plaintext_obligations(tenant_id, scope_id, erased_generation)
        uncleaned = 0
        foreign_pending = 0
        storage_unavail = 0
        for row in open_rows:
            cid = str(row['cleanup_id'])
            row_storage_id = str(row['storage_instance_id'] or '')
            p = Path(str(row['temp_path']))
            key = (tenant_id, scope_id, int(row['generation']))
            ok_clean, err = self._claim_and_verify_local_plaintext_removal(
                cleanup_id=cid,
                tenant_id=tenant_id,
                scope_id=scope_id,
                path=p,
                storage_instance_id=row_storage_id,
            )
            if ok_clean:
                with self._work_lock:
                    s = self._pending_plaintext_cleanup.get(key)
                    if s is not None:
                        s.discard(p)
                        if not s:
                            self._pending_plaintext_cleanup.pop(key, None)
                mem_paths.pop((key, str(p)), None)
            elif err == 'foreign-replica-storage-unverified':
                foreign_pending += 1
            elif err.startswith('storage-unavailable:'):
                storage_unavail += 1
            else:
                uncleaned += 1

        for (key, _), p in list(mem_paths.items()):
            try:
                os.lstat(p)
            except FileNotFoundError:
                with self._work_lock:
                    s = self._pending_plaintext_cleanup.get(key)
                    if s is not None:
                        s.discard(p)
                        if not s:
                            self._pending_plaintext_cleanup.pop(key, None)
                continue
            except OSError:
                uncleaned += 1
                continue
            try:
                shutil.rmtree(p)
                try:
                    os.lstat(p)
                    uncleaned += 1
                except FileNotFoundError:
                    with self._work_lock:
                        s = self._pending_plaintext_cleanup.get(key)
                        if s is not None:
                            s.discard(p)
                            if not s:
                                self._pending_plaintext_cleanup.pop(key, None)
            except OSError:
                uncleaned += 1

        if still_active > 0:
            raise RuntimeError(f'preview-erasure-active-tasks-pending:{still_active}')
        if foreign_pending > 0:
            raise RuntimeError(f'preview-erasure-foreign-replica-plaintext-pending:{foreign_pending}')
        if storage_unavail > 0:
            raise RuntimeError(f'preview-erasure-plaintext-storage-unavailable:{storage_unavail}')
        if uncleaned > 0:
            raise RuntimeError(f'preview-erasure-plaintext-temp-pending:{uncleaned}')

    def _purge_worker_holders_and_stages(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        erased_generation: int,
    ) -> None:
        """Purge open remote worker holders and discovered instances with strict generation fence (P0-02)."""
        purge_fn = getattr(self.worker, 'purge_scope', None)
        if not callable(purge_fn):
            return
        with self._lock:
            holder_rows = self._db.execute(
                """
                SELECT holder_id, worker_instance_id, worker_endpoint, state
                FROM preview_worker_holders
                WHERE tenant_id = ? AND scope_id = ? AND generation <= ?
                  AND state IN ('active', 'staged', 'unconfirmed')
                """,
                (tenant_id, scope_id, int(erased_generation)),
            ).fetchall()
        open_holders = [dict(r) for r in holder_rows]
        if open_holders and hasattr(self.worker, 'purge_scope_with_holders'):
            purge_res = self.worker.purge_scope_with_holders(
                tenant_id=tenant_id,
                scope_id=scope_id,
                erased_generation=int(erased_generation),
                open_holders=open_holders,
            )
            cleaned_ids = set(purge_res.get('cleaned_instance_ids') or [])
            if cleaned_ids:
                now = time.time()
                with self._lock:
                    with self._db:
                        acquire_preview_advisory_locks(
                            self._db,
                            [('scope', (tenant_id, scope_id))],
                            is_pg=(self._pg_conn is not None),
                        )
                        for h in open_holders:
                            if str(h['worker_instance_id']) in cleaned_ids:
                                self._db.execute(
                                    """
                                    UPDATE preview_worker_holders
                                    SET state = 'worker_cleaned', last_error = '', updated_at = ?
                                    WHERE holder_id = ?
                                    """,
                                    (now, str(h['holder_id'])),
                                )
            if not purge_res.get('ok', False):
                reason = str(purge_res.get('reason') or 'cleanup_unknown')
                raise RuntimeError(f'preview-worker-stage-purge-pending:{reason}')
            return

        # Strict generation-fenced purge: NEVER swallow TypeError to fall back to generation-less purge!
        ok_purge = purge_fn(
            tenant_id=tenant_id,
            scope_id=scope_id,
            erased_generation=int(erased_generation),
        )
        if not ok_purge:
            raise RuntimeError('preview-worker-stage-purge-pending')
        if open_holders:
            now = time.time()
            with self._lock:
                with self._db:
                    acquire_preview_advisory_locks(
                        self._db,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=(self._pg_conn is not None),
                    )
                    for h in open_holders:
                        self._db.execute(
                            "UPDATE preview_worker_holders SET state = 'worker_cleaned', updated_at = ? WHERE holder_id = ?",
                            (now, str(h['holder_id'])),
                        )

    def _purge_erased_scope_records(self, tenant_id: str, scope_id: str, erased_generation: int) -> None:
        """Physically remove encrypted descriptors, source versions, leases, Office sessions, worker stages & receipts."""
        self.office_sessions.revoke_for_scope(tenant_id, scope_id)
        with self._sf_lock:
            stale_keys = [k for k in self._worker_stages if k[0] == tenant_id and k[1] == scope_id]
            for k in stale_keys:
                self._worker_stages.pop(k, None)
        # P0-01: Cancel and confirm cleanup of all local & cross-replica plaintext temp dirs & tasks before verified_erased
        self._drain_and_purge_plaintext_work(tenant_id, scope_id, erased_generation)
        # P1-15: Purge per-user server-side watermarked raster cache entries for erased scope
        self.watermark_rasterizer.purge_scope(tenant_id, scope_id, erased_generation)
        # P0-02: Confirm remote worker open-holder & discovered-instance purge with strict generation fence
        self._purge_worker_holders_and_stages(
            tenant_id=tenant_id,
            scope_id=scope_id,
            erased_generation=int(erased_generation),
        )
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    'DELETE FROM preview_descriptors WHERE tenant_id = ? AND scope_id = ? AND session_generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._db.execute(
                    'DELETE FROM edit_idempotency WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                )
                self._db.execute(
                    'DELETE FROM source_versions WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                )
                self._db.execute(
                    'DELETE FROM preview_range_leases WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                )
                self._db.execute(
                    'DELETE FROM preview_office_sessions WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                )
                # P0-04 #1: Purge preview_share_access_logs directly inside PreviewService before WAL
                # checkpoint so startup erasure replay cleans logs even before PreviewShareService inits.
                has_share_logs = (
                    self._pg_conn is not None
                    or self._db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'preview_share_access_logs'"
                    ).fetchone()
                    is not None
                )
                if has_share_logs:
                    if scope_id.startswith('share:'):
                        sid = scope_id[len('share:'):]
                        self._db.execute(
                            'DELETE FROM preview_share_access_logs WHERE tenant_id = ? AND (share_id = ? OR (share_scope_id = ? AND generation <= ?))',
                            (tenant_id, sid, scope_id, int(erased_generation)),
                        )
                    elif scope_id.startswith('session:'):
                        origin_sid = scope_id[len('session:'):]
                        has_share_grants = (
                            self._pg_conn is not None
                            or self._db.execute(
                                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'preview_share_grants'"
                            ).fetchone()
                            is not None
                        )
                        if has_share_grants:
                            self._db.execute(
                                """
                                DELETE FROM preview_share_access_logs
                                WHERE tenant_id = ?
                                  AND share_id IN (
                                      SELECT share_id FROM preview_share_grants
                                      WHERE tenant_id = ? AND session_id = ?
                                  )
                                """,
                                (tenant_id, tenant_id, origin_sid),
                            )
            # BP03R2: Purge encrypted annotation rows before WAL checkpoint; any failure keeps cleanup_pending
            self.annotations.purge_scope(tenant_id, scope_id, erased_generation)
            if self._pg_conn is None:
                # P0-03: Surface SQLite WAL checkpoint failures so erasure obligation stays cleanup_pending for retry
                chk = self._db.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
                if chk is not None and int(chk[0]) != 0:
                    raise RuntimeError('preview-descriptors-wal-checkpoint-busy')

    def close(self) -> None:
        # P1-12: Stop accepting new async jobs, signal active work, and drain bounded pool BEFORE closing DBs
        self._closing = True
        with self._work_lock:
            for e in self._active_work.values():
                e['cancel_event'].set()
        self._async_executor.shutdown(wait=True, cancel_futures=True)
        with self._lock:
            self._active_leases.clear()
            if self._pg_conn is None:
                self._db.close()
        self.derived.close()
        self.keys.close()
        self.governance.close()
        if self._owns_pg_conn and self._pg_conn is not None:
            self._pg_conn.close()
            self._pg_conn = None

    # ── Persistent Source Version & Monotonic Epoch Registry ─────────────────

    def _get_source_epoch_and_seq(self, tenant_id: str, scope_id: str, source_key: str) -> Tuple[int, int]:
        with self._lock:
            row = self._db.execute(
                'SELECT source_epoch, seq FROM source_versions WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                (tenant_id, scope_id, source_key),
            ).fetchone()
        if row is None:
            return 0, 0
        return int(row['source_epoch']), int(row['seq'])

    def _get_source_epoch(self, tenant_id: str, scope_id: str, source_key: str) -> int:
        epoch, _ = self._get_source_epoch_and_seq(tenant_id, scope_id, source_key)
        return epoch

    def _is_source_epoch_valid(
        self,
        tenant_id: str,
        scope_id: str,
        source_key: str,
        start_epoch: int,
        generation: int,
    ) -> bool:
        if self.keys.is_erased(tenant_id, scope_id, generation):
            return False
        cur_epoch = self._get_source_epoch(tenant_id, scope_id, source_key)
        if start_epoch == 0:
            return cur_epoch in (0, 1)
        return cur_epoch == start_epoch

    def _record_source_version(
        self,
        tenant_id: str,
        scope_id: str,
        source_key: str,
        version_token: str,
    ) -> int:
        seq, _ = self._record_source_version_fenced(
            tenant_id, scope_id, source_key, version_token, bump_epoch=False
        )
        return seq

    def _record_source_version_fenced(
        self,
        tenant_id: str,
        scope_id: str,
        source_key: str,
        version_token: str,
        *,
        bump_epoch: bool = False,
        expected_start_epoch: Optional[int] = None,
        expected_start_seq: Optional[int] = None,
        generation: Optional[int] = None,
    ) -> Tuple[int, int]:
        """Record version_token and enforce/advance monotonic `(source_epoch, seq)` CAS.

        P1-5: Reads pass `(expected_start_epoch, expected_start_seq)` captured BEFORE reading
        the external source. If a write bumped `source_epoch` OR a faster newer read already
        advanced `seq` with a different `version_token`, the stale read fails closed!
        """
        now = time.time()
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id)), ('source', (tenant_id, scope_id, source_key))],
                    is_pg=(self._pg_conn is not None),
                )
                if generation is not None and self.keys.is_erased(tenant_id, scope_id, generation):
                    self._db.rollback()
                    raise PreviewForbiddenError('preview-scope-erased')
                row = self._db.execute(
                    'SELECT version_token, seq, source_epoch FROM source_versions WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).fetchone()
                if bump_epoch:
                    if row is None:
                        seq = 1
                        epoch = 2
                        self._db.execute(
                            'INSERT INTO source_versions (tenant_id, scope_id, source_key, version_token, seq, source_epoch, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
                            (tenant_id, scope_id, source_key, version_token, seq, epoch, now),
                        )
                    else:
                        seq = int(row['seq']) + 1
                        epoch = int(row['source_epoch']) + 1
                        self._db.execute(
                            'UPDATE source_versions SET version_token = ?, seq = ?, source_epoch = ?, updated_at = ? WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                            (version_token, seq, epoch, now, tenant_id, scope_id, source_key),
                        )
                    self._db.commit()
                    return seq, epoch

                if row is None:
                    if expected_start_epoch is not None and expected_start_epoch != 0:
                        self._db.rollback()
                        raise PreviewForbiddenError('preview-stale-or-erased-before-publish')
                    if expected_start_seq is not None and expected_start_seq != 0:
                        self._db.rollback()
                        raise PreviewForbiddenError('preview-stale-read-cas-conflict')
                    seq = 1
                    epoch = 1
                    self._db.execute(
                        'INSERT INTO source_versions (tenant_id, scope_id, source_key, version_token, seq, source_epoch, updated_at) VALUES (?, ?, ?, ?, 1, 1, ?)',
                        (tenant_id, scope_id, source_key, version_token, now),
                    )
                else:
                    cur_epoch = int(row['source_epoch'])
                    cur_seq = int(row['seq'])
                    cur_vt = str(row['version_token'])
                    if expected_start_epoch is not None:
                        if expected_start_epoch == 0:
                            if cur_epoch > 1:
                                self._db.rollback()
                                raise PreviewForbiddenError('preview-stale-or-erased-before-publish')
                        elif cur_epoch != expected_start_epoch:
                            self._db.rollback()
                            raise PreviewForbiddenError('preview-stale-or-erased-before-publish')
                    epoch = cur_epoch
                    if cur_vt == version_token:
                        seq = cur_seq
                    else:
                        # P1-5: CAS on seq prevents a slower older read from overwriting a newer observed version!
                        if expected_start_seq is not None and cur_seq != expected_start_seq:
                            self._db.rollback()
                            raise PreviewForbiddenError('preview-stale-read-cas-conflict')
                        seq = cur_seq + 1
                        self._db.execute(
                            'UPDATE source_versions SET version_token = ?, seq = ?, updated_at = ? WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                            (version_token, seq, now, tenant_id, scope_id, source_key),
                        )
                self._db.commit()
                return seq, epoch
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

    def _insert_descriptor_if_current(
        self,
        *,
        descriptor_id: str,
        tenant_id: str,
        principal_id: str,
        scope_id: str,
        generation: int,
        source_key: str,
        version_token: str,
        expected_seq: int,
        expected_epoch: int,
        chunk_object_id: str,
        opaque_etag: str,
        desc_sealed: bytes,
        derived_cache_key: Optional[str],
        app_id: Optional[str],
        policy_ver: int,
        policy_fp: str,
        conn_version: int,
    ) -> bool:
        """P0-1: Atomically verify generation + `(version_token, seq, source_epoch)` AND insert descriptor in one tx."""
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id)), ('source', (tenant_id, scope_id, source_key))],
                    is_pg=(self._pg_conn is not None),
                )
                if self.keys.is_erased(tenant_id, scope_id, generation):
                    self._db.rollback()
                    return False
                row = self._db.execute(
                    'SELECT version_token, seq, source_epoch FROM source_versions WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).fetchone()
                if (
                    row is None
                    or str(row['version_token']) != version_token
                    or int(row['seq']) != int(expected_seq)
                    or int(row['source_epoch']) != int(expected_epoch)
                ):
                    self._db.rollback()
                    return False
                self._db.execute(
                    """
                    INSERT INTO preview_descriptors (
                        descriptor_id, tenant_id, principal_id, scope_id, session_generation,
                        source_key, source_version_token, chunk_object_id, opaque_etag,
                        descriptor_sealed, derived_cache_key, app_id, policy_version,
                        policy_fingerprint, connection_version, invalidated, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (
                        descriptor_id,
                        tenant_id,
                        principal_id,
                        scope_id,
                        generation,
                        source_key,
                        version_token,
                        chunk_object_id,
                        opaque_etag,
                        desc_sealed,
                        derived_cache_key,
                        app_id,
                        policy_ver,
                        policy_fp,
                        conn_version,
                        time.time(),
                    ),
                )
                self._db.commit()
                return True
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

    def _is_source_version_current(
        self,
        tenant_id: str,
        scope_id: str,
        source_key: str,
        version_token: str,
        generation: int,
        *,
        expected_seq: Optional[int] = None,
        expected_epoch: Optional[int] = None,
    ) -> bool:
        if self.keys.is_erased(tenant_id, scope_id, generation):
            return False
        with self._lock:
            row = self._db.execute(
                'SELECT version_token, seq, source_epoch FROM source_versions WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                (tenant_id, scope_id, source_key),
            ).fetchone()
        if row is None or str(row['version_token']) != version_token:
            return False
        if expected_seq is not None and int(row['seq']) != expected_seq:
            return False
        if expected_epoch is not None and int(row['source_epoch']) != expected_epoch:
            return False
        return True

    # ── Authorization Helper ─────────────────────────────────────────────────

    def _authorize(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        action: str,
        source: Optional[PreviewSource] = None,
        app_id: Optional[str] = None,
    ) -> bool:
        if self._action_authorizer is None:
            return True
        try:
            return bool(
                self._action_authorizer(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    action=action,
                    source=source,
                    app_id=app_id,
                )
            )
        except PermissionError:
            return False

    def _require_auth(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        action: str,
        source: Optional[PreviewSource] = None,
        app_id: Optional[str] = None,
    ) -> None:
        if not self._authorize(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action=action,
            source=source,
            app_id=app_id,
        ):
            raise PreviewForbiddenError(f'preview-forbidden:{action}')

    @staticmethod
    def _build_policy_fingerprint(
        policy_source: str,
        tenant_rec: Optional[Mapping[str, Any]],
        app_rec: Optional[Mapping[str, Any]],
    ) -> str:
        """NEW-P0-02: Bind tenant version, app version, and inheritance state so tenant edits invalidate inherited apps."""
        t_ver = int(tenant_rec['version']) if tenant_rec is not None else 0
        a_ver = int(app_rec['version']) if app_rec is not None else 0
        inh = int(bool(app_rec['inherited'])) if app_rec is not None else 1
        return f'src={policy_source}|t={t_ver}|a={a_ver}|inh={inh}'

    def _resolve_authoritative_app_id(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        source: PreviewSource,
        requested_app_id: Optional[str],
    ) -> Optional[str]:
        """Resolve authoritative app_id server-side when bound to a session (never trust client app_id for sessions)."""
        if self._app_id_resolver is not None:
            server_app = self._app_id_resolver(
                tenant_id=tenant_id,
                principal_id=principal_id,
                source=source,
                requested_app_id=requested_app_id,
            )
            # NEW-P0-01: For session-scoped sources, authoritative resolver result (including None) always wins
            if getattr(source, 'session_id', None):
                return server_app
            if server_app is not None:
                return server_app
        return requested_app_id

    # ── Policy & Storage Connection Governance Facades ───────────────────────

    def get_preview_policy(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        app_id: Optional[str] = None,
        can_manage: bool = False,
    ) -> Dict[str, Any]:
        eff, source, scope_ver, tenant_rec, app_rec = self.governance.resolve_effective_policy(
            tenant_id, app_id=app_id
        )
        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'tenant_id': tenant_id,
            'app_id': app_id,
            'can_manage': bool(can_manage),
            'source': source,
            'scope_version': scope_ver,
            'inherited': bool(app_rec['inherited']) if app_rec is not None else (app_id is not None),
            'effective': eff.to_dict(),
            'tenant_policy': (
                {
                    'version': tenant_rec['version'],
                    'updated_by': tenant_rec['updated_by'],
                    'updated_at': tenant_rec['updated_at'],
                    'reason': tenant_rec['reason'],
                }
                if tenant_rec
                else None
            ),
            'app_policy': (
                {
                    'version': app_rec['version'],
                    'inherited': app_rec['inherited'],
                    'updated_by': app_rec['updated_by'],
                    'updated_at': app_rec['updated_at'],
                    'reason': app_rec['reason'],
                }
                if app_rec
                else None
            ),
        }

    def put_preview_policy(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        app_id = payload.get('app_id')
        if app_id is not None and not str(app_id).strip():
            app_id = None
        expected_version = payload.get('expected_version', 0)
        inherit = bool(payload.get('inherit', False))
        reason = str(payload.get('reason') or '')
        policy_obj = payload.get('policy')
        self.governance.upsert_policy(
            tenant_id=tenant_id,
            app_id=app_id,
            expected_version=expected_version,
            policy_payload=policy_obj if not inherit else None,
            inherit=inherit,
            actor_principal_id=principal_id,
            reason=reason,
        )
        # Immediately revoke active external share Range leases & Office sessions so policy tightening applies immediately
        self.revoke_active_share_leases(tenant_id)
        self.revoke_active_office_sessions(tenant_id)
        return self.get_preview_policy(
            tenant_id=tenant_id,
            principal_id=principal_id,
            app_id=app_id,
            can_manage=True,
        )

    def revoke_active_office_sessions(self, tenant_id: str) -> None:
        """Immediately revoke all Boundary-4 Office engine session tokens & WOPI locks for `tenant_id`."""
        self.office_sessions.revoke_for_tenant(tenant_id)

    def revoke_active_share_leases(self, tenant_id: str) -> None:
        """Immediately revoke all in-flight external share Range leases for `tenant_id` across replicas."""
        with self._lock:
            for lease in self._active_leases.values():
                if lease['tenant_id'] == tenant_id and str(lease.get('scope_id', '')).startswith('share:'):
                    lease['revoked'] = True
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('share_quota', (tenant_id,))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    "UPDATE preview_range_leases SET revoked = 1 WHERE tenant_id = ? AND scope_id LIKE 'share:%'",
                    (tenant_id,),
                )

    def probe_storage_connection(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        connection_id: str,
    ) -> Dict[str, Any]:
        spec = self.governance.get_connection(tenant_id, connection_id)
        probed_version = spec.version
        probed_digest = self.governance.connection_config_digest(spec)
        if spec.backend_kind == 'object_storage':
            probe_res = self.object_storage.probe(spec)
        else:
            probe_res = self.cloud_fs.probe(spec)
        updated = self.governance.record_probe_result(
            tenant_id=tenant_id,
            connection_id=connection_id,
            probe_result=probe_res,
            actor_principal_id=principal_id,
            expected_version=probed_version,
            expected_config_digest=probed_digest,
            auto_verify=True,
        )
        return {'connection': updated, 'probe': probe_res}

    def browse_storage_connection(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        connection_id: str,
        bucket: Optional[str] = None,
        prefix: str = '',
    ) -> Dict[str, Any]:
        self._require_auth(tenant_id=tenant_id, principal_id=principal_id, action='storage_browse')
        spec = self.governance.get_connection(tenant_id, connection_id)
        if spec.tenant_id != tenant_id:
            raise PreviewForbiddenError('storage-cross-tenant-forbidden')
        if not spec.can_read():
            raise PreviewForbiddenError('storage-connection-not-readable')
        if spec.backend_kind == 'object_storage':
            entries = self.object_storage.list_entries(spec, bucket=bucket, prefix=prefix)
        else:
            entries = self.cloud_fs.list_entries(spec, prefix=prefix)
        return {
            'connection_id': connection_id,
            'backend_kind': spec.backend_kind,
            'bucket': bucket or (spec.allowed_buckets[0] if spec.allowed_buckets else None),
            'prefix': prefix,
            'entries': entries,
        }

    # ── Source Snapshot Resolution ───────────────────────────────────────────

    def _resolve_snapshot(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        source: PreviewSource,
        max_bytes: int,
        pinned_stat: Optional[Mapping[str, Any]] = None,
    ) -> SourceSnapshot:
        if source.kind == 'object_storage':
            if source.tenant_id != tenant_id:
                raise PreviewForbiddenError('storage-cross-tenant-forbidden')
            conn = self.governance.get_connection(tenant_id, source.connection_id or '')
            if pinned_stat is not None:
                return self.object_storage.read_snapshot(conn, source, max_bytes=max_bytes, pinned_stat=pinned_stat)
            return self.object_storage.read_snapshot(conn, source, max_bytes=max_bytes)

        if source.kind == 'cloud_fs':
            if source.tenant_id != tenant_id:
                raise PreviewForbiddenError('storage-cross-tenant-forbidden')
            conn = self.governance.get_connection(tenant_id, source.connection_id or '')
            return self.cloud_fs.read_snapshot(conn, source, max_bytes=max_bytes)

        if source.kind == 'sandbox_file':
            if self._sandbox_resolver is None:
                raise PreviewForbiddenError('sandbox-resolver-unavailable')
            snap = self._sandbox_resolver(
                tenant_id=tenant_id,
                principal_id=principal_id,
                session_id=source.session_id,
                path=source.path,
                max_bytes=max_bytes,
            )
            if isinstance(snap, SourceSnapshot):
                return snap
            raw = snap['raw_bytes']
            digest = hashlib.sha256(raw).hexdigest()
            vt = str(snap.get('version_token') or f'sbx:{digest[:32]}:{len(raw)}')
            return SourceSnapshot(
                source=source,
                filename=PurePosixPath(source.path or 'file').name,
                declared_mime=snap.get('declared_mime'),
                byte_length=len(raw),
                version_token=vt,
                sha256=digest,
                raw_bytes=raw,
                truncated=bool(snap.get('truncated', False)),
                supports_in_place_write=bool(snap.get('supports_in_place_write', True)),
                immutable_source=False,
                metadata=dict(snap.get('metadata') or {}),
            )

        if source.kind == 'delivery_revision':
            if self._delivery_resolver is None:
                raise PreviewForbiddenError('delivery-resolver-unavailable')
            meta, raw = self._delivery_resolver(
                tenant_id=tenant_id,
                principal_id=principal_id,
                session_id=source.session_id,
                revision_id=source.revision_id,
                asset_id=source.asset_id,
            )
            if len(raw) > max_bytes:
                raise ValueError('preview-file-exceeds-policy-limit')
            digest = hashlib.sha256(raw).hexdigest()
            return SourceSnapshot(
                source=source,
                filename=str(meta.get('filename') or 'artifact'),
                declared_mime=meta.get('media_type'),
                byte_length=len(raw),
                version_token=f'rev:{source.revision_id}:{digest[:24]}',
                sha256=digest,
                raw_bytes=raw,
                truncated=False,
                supports_in_place_write=False,
                immutable_source=True,
                metadata=dict(meta),
            )

        if self._snippet_resolver is None:
            raise PreviewForbiddenError('snippet-resolver-unavailable')
        lang, content_str, msg_digest = self._snippet_resolver(
            tenant_id=tenant_id,
            principal_id=principal_id,
            session_id=source.session_id,
            branch_id=source.branch_id,
            message_id=source.message_id,
            snippet_index=source.snippet_index or 0,
        )
        raw = content_str.encode('utf-8')
        ext = _SNIPPET_EXT_MAP.get(lang.lower(), 'txt')
        digest = hashlib.sha256(raw).hexdigest()
        return SourceSnapshot(
            source=source,
            filename=f'snippet-{source.message_id}-{source.snippet_index or 0}.{ext}',
            declared_mime=None,
            byte_length=len(raw),
            version_token=f'snip:{msg_digest[:16]}:{digest[:16]}',
            sha256=digest,
            raw_bytes=raw,
            truncated=False,
            supports_in_place_write=False,
            immutable_source=True,
            metadata={'language': lang},
        )

    @staticmethod
    def extract_snippet_from_text(message_text: str, snippet_index: int) -> Tuple[str, str]:
        matches = list(_FENCED_CODE_RE.finditer(message_text or ''))
        if snippet_index < 0 or snippet_index >= len(matches):
            raise PreviewNotFoundError('snippet-not-found')
        m = matches[snippet_index]
        lang = (m.group(1) or 'txt').strip().lower()
        return lang, m.group(2)

    # ── Resolve / Create Unified Preview Descriptor ──────────────────────────

    def resolve_preview(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        source_payload: Mapping[str, Any],
        app_id: Optional[str] = None,
        async_conversion: bool = False,
    ) -> Dict[str, Any]:
        """Resolve any PreviewSource into an authorized, encrypted, scope-bound PreviewDescriptor."""
        source = PreviewSource.from_payload(source_payload)
        effective_app_id = self._resolve_authoritative_app_id(
            tenant_id=tenant_id,
            principal_id=principal_id,
            source=source,
            requested_app_id=app_id,
        )
        # Stage 1 Authorization (P0-A3): full action + source-specific + policy checks BEFORE consulting cache
        self._require_auth(
            tenant_id=tenant_id, principal_id=principal_id, action='read', source=source, app_id=effective_app_id
        )
        self._require_auth(
            tenant_id=tenant_id, principal_id=principal_id, action='probe', source=source, app_id=effective_app_id
        )

        scope_id = _scope_id_for_source(source, principal_id)
        if self.keys.is_erased(tenant_id, scope_id):
            raise PreviewForbiddenError('preview-scope-erased')
        gen = self.keys.current_generation(tenant_id, scope_id)

        policy, policy_src, policy_ver, tenant_rec, app_rec = self.governance.resolve_effective_policy(
            tenant_id, app_id=effective_app_id
        )
        policy_fp = self._build_policy_fingerprint(policy_src, tenant_rec, app_rec)
        conn_version = 0
        canonical_source = source
        obj_conn = None
        if source.kind == 'object_storage':
            if source.tenant_id != tenant_id:
                raise PreviewForbiddenError('storage-cross-tenant-forbidden')
            obj_conn = self.governance.get_connection(tenant_id, source.connection_id or '')
            if not obj_conn.can_read():
                raise PermissionError('storage-connection-read-forbidden')
            chosen_bucket, norm_key = self.object_storage._select_bucket_and_key(
                obj_conn, bucket=source.bucket, object_key=source.object_key or '', allow_empty_key=False
            )
            canonical_source = PreviewSource(
                kind='object_storage',
                tenant_id=source.tenant_id,
                connection_id=source.connection_id,
                bucket=chosen_bucket,
                object_key=norm_key,
                version_id=source.version_id,
            )
            conn_version = int(obj_conn.version)
        elif source.kind == 'cloud_fs':
            if source.tenant_id != tenant_id:
                raise PreviewForbiddenError('storage-cross-tenant-forbidden')
            cfs_conn = self.governance.get_connection(tenant_id, source.connection_id or '')
            if not cfs_conn.can_read():
                raise PermissionError('storage-connection-read-forbidden')
            self.cloud_fs._resolve_root(cfs_conn)
            norm_rel = self.cloud_fs._check_subpath_allowed(cfs_conn, source.relative_path or '')
            if not norm_rel:
                raise PreviewContractError('cloudfs-empty-relative-path')
            canonical_source = PreviewSource(
                kind='cloud_fs',
                tenant_id=source.tenant_id,
                connection_id=source.connection_id,
                relative_path=norm_rel,
            )
            conn_version = int(cfs_conn.version)
        elif source.kind == 'delivery_revision' and self._delivery_validator is not None:
            try:
                active = self._delivery_validator(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    session_id=source.session_id,
                    revision_id=source.revision_id,
                )
            except Exception as exc:
                raise PreviewForbiddenError('preview-delivery-no-longer-active') from exc
            if not active:
                raise PreviewForbiddenError('preview-delivery-no-longer-active')

        src_key = _source_key(canonical_source)
        # P0-A4/P1-5: Capture monotonic (source_epoch, seq) BEFORE metadata/HEAD/ingest
        start_epoch, start_seq = self._get_source_epoch_and_seq(tenant_id, scope_id, src_key)

        borrowed_chunk_object = False
        cached_ingest: Optional[Dict[str, Any]] = None
        ingest_content_key = ''
        validation_profile = ''
        pinned_obj_stat: Optional[Dict[str, Any]] = None
        snapshot: Optional[SourceSnapshot] = None

        # Fast-path HEAD for object_storage: enables 0-byte warm Verified Ingest Cache hits!
        if canonical_source.kind == 'object_storage' and obj_conn is not None and hasattr(self.object_storage, 'stat_object'):
            pinned_obj_stat = self.object_storage.stat_object(obj_conn, canonical_source)
            if pinned_obj_stat.get('supported'):
                head_len = pinned_obj_stat.get('content_length')
                if head_len is not None and int(head_len) > policy.max_file_bytes:
                    raise ValueError('preview-file-exceeds-policy-limit')
                s_etag = pinned_obj_stat.get('etag')
                s_vid = str(pinned_obj_stat.get('version_id') or '')
                s_gen = str(pinned_obj_stat.get('generation') or '')
                s_sha = str(pinned_obj_stat.get('checksum_sha256') or '')
                if head_len is not None:
                    validation_profile = 'full_inline_v1' if int(head_len) <= HARD_MAX_INLINE_BYTES else 'streamed_v1'
                    if obj_conn.provider == 'gcs' and s_gen:
                        ingest_content_key = f'gcsgen:{s_gen}:len:{int(head_len)}'
                    elif s_sha and s_etag:
                        ingest_content_key = f's3sha256:{s_sha}:etag:{s_etag}:vid:{s_vid}:len:{int(head_len)}'
                    elif s_etag:
                        ingest_content_key = f's3etag:{s_etag}:vid:{s_vid}:len:{int(head_len)}'
                if ingest_content_key and validation_profile:
                    cached_ingest = self.derived.get_verified_ingest_record(
                        tenant_id=tenant_id,
                        scope_id=scope_id,
                        generation=gen,
                        source_key=src_key,
                        content_key=ingest_content_key,
                        validation_profile=validation_profile,
                        expected_total_bytes=int(head_len) if head_len is not None else None,
                        expected_source_epoch=start_epoch,
                    )
                    if cached_ingest is not None:
                        is_hist = bool(canonical_source.version_id)
                        snapshot = SourceSnapshot(
                            source=canonical_source,
                            filename=PurePosixPath(canonical_source.object_key or '').name,
                            declared_mime=pinned_obj_stat.get('content_type'),
                            byte_length=int(cached_ingest['total_bytes']),
                            version_token=str(
                                cached_ingest.get('source_version_token')
                                or pinned_obj_stat.get('version_token')
                                or f"sha256:{str(cached_ingest['total_sha256'])[:32]}"
                            ),
                            sha256=str(cached_ingest['total_sha256']),
                            raw_bytes=None,
                            stream_handle=None,
                            truncated=False,
                            supports_in_place_write=(obj_conn.can_overwrite() and not is_hist),
                            immutable_source=is_hist,
                            metadata={
                                'bucket': canonical_source.bucket,
                                'object_key': canonical_source.object_key,
                                'etag': s_etag or '',
                                'generation': s_gen,
                                'version_id': s_vid,
                                'cache_hit': True,
                            },
                        )
                        borrowed_chunk_object = True

        if snapshot is None:
            snapshot = self._resolve_snapshot(
                tenant_id=tenant_id,
                principal_id=principal_id,
                source=canonical_source,
                max_bytes=policy.max_file_bytes,
                pinned_stat=pinned_obj_stat,
            )
            if snapshot.stream_handle is not None:
                st_total = snapshot.stream_handle.total_bytes
                validation_profile = (
                    'full_inline_v1'
                    if (st_total is not None and int(st_total) <= HARD_MAX_INLINE_BYTES)
                    else 'streamed_v1'
                )
            else:
                validation_profile = 'full_inline_v1'
            if not ingest_content_key and snapshot.sha256 and not snapshot.truncated:
                ingest_content_key = f'sha256:{snapshot.sha256}:len:{int(snapshot.byte_length)}'
            if ingest_content_key and not snapshot.truncated:
                cached_ingest = self.derived.get_verified_ingest_record(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=gen,
                    source_key=src_key,
                    content_key=ingest_content_key,
                    validation_profile=validation_profile,
                    expected_total_bytes=int(snapshot.byte_length) if snapshot.sha256 else None,
                    expected_sha256=snapshot.sha256 or None,
                    expected_source_epoch=start_epoch,
                )
                if cached_ingest is not None:
                    # Warm verified cache hit: NEVER open the stream handle (0 range RPCs!)
                    if snapshot.stream_handle is not None:
                        snapshot.stream_handle.close()
                    if str(snapshot.version_token or '').startswith(('fs-pending:', 'sbxfs:')) or not snapshot.version_token:
                        cached_vt = str(cached_ingest.get('source_version_token') or '')
                        if cached_vt:
                            snapshot = SourceSnapshot(**{**snapshot.__dict__, 'version_token': cached_vt})
                    borrowed_chunk_object = True

        assert snapshot is not None
        subject_tag = f'{tenant_id}|{scope_id}|{gen}|{src_key}|{snapshot.version_token}'

        raw = b''
        structure_validated: Optional[bool] = None
        zip_checked = False
        is_streamed_large = False
        tee_dir_path: Optional[Path] = None
        tee_file_path: Optional[Path] = None
        async_sem_acquired = False

        with self._track_plaintext_work(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
            kind='resolve_ingest',
        ) as work_ctx:
            try:
                if cached_ingest is not None:
                    # Reconstruct exact verified metadata & tri-state BP03R3 scan result (never upgrade unresolved -> passed!)
                    det = FormatDetectionResult(
                        format=str(cached_ingest['format']),
                        mime_type=str(cached_ingest['mime_type']),
                        is_text=bool(cached_ingest.get('is_text', False)),
                        safe_for_preview=bool(cached_ingest.get('safe_for_preview', True)),
                        safety_reason=str(cached_ingest.get('safety_reason') or 'ok'),
                        conflict_detected=bool(cached_ingest.get('conflict_detected', False)),
                        media_metadata=dict(cached_ingest.get('media_metadata') or {}),
                    )
                    fmt = det.format
                    fmt_rule = policy.rule_for(fmt)
                    chunk_object_id = str(cached_ingest['object_id'])
                    total_byte_len = int(cached_ingest['total_bytes'])
                    final_raw_sha = str(cached_ingest['total_sha256'])
                    scan_outcome = str(cached_ingest.get('scan_outcome') or 'unresolved')
                    scan_reason = str(cached_ingest.get('scan_reason') or 'unresolved')
                    closure_digest = str(cached_ingest.get('closure_digest') or '')
                    structure_validated = cached_ingest.get('structure_validated')
                    zip_checked = bool(cached_ingest.get('zip_checked', False))
                    is_streamed_large = (validation_profile == 'streamed_v1') or (total_byte_len > HARD_MAX_INLINE_BYTES)

                    static_safe = det.safe_for_preview and scan_outcome != 'failed'
                    if fmt in ('code', 'text', 'markdown', 'yaml', 'csv', 'tsv'):
                        static_safe = det.safe_for_preview and scan_outcome == 'passed'
                    elif fmt == 'json':
                        static_safe = det.safe_for_preview and (
                            scan_outcome == 'passed' or scan_reason == 'large-json-structure-unvalidated'
                        )
                    can_preview = (
                        fmt_rule.allow_preview
                        and static_safe
                        and self._authorize(
                            tenant_id=tenant_id, principal_id=principal_id, action='render', source=canonical_source, app_id=effective_app_id
                        )
                    )
                    can_download = (
                        fmt_rule.allow_download
                        and scan_outcome != 'failed'
                        and not snapshot.truncated
                        and self._authorize(
                            tenant_id=tenant_id, principal_id=principal_id, action='download', source=canonical_source, app_id=effective_app_id
                        )
                    )
                    if not can_preview and not can_download:
                        # P1-A3: Borrowed shared chunk object MUST NEVER be invalidated on caller denial!
                        raise PreviewForbiddenError('preview-and-download-forbidden')
                    snap_seq, effective_epoch = self._record_source_version_fenced(
                        tenant_id,
                        scope_id,
                        src_key,
                        snapshot.version_token,
                        bump_epoch=False,
                        expected_start_epoch=start_epoch,
                        expected_start_seq=start_seq,
                        generation=gen,
                    )
                else:
                    # Cold miss: if a lazy stream handle covers <= HARD_MAX_INLINE_BYTES, materialize once for full inline parity
                    materialized_raw: Optional[bytes] = None
                    if (
                        snapshot.stream_handle is not None
                        and snapshot.stream_handle.total_bytes is not None
                        and int(snapshot.stream_handle.total_bytes) <= HARD_MAX_INLINE_BYTES
                    ):
                        sh_inline = snapshot.stream_handle
                        try:
                            ram_cap = min(int(policy.max_file_bytes), HARD_MAX_INLINE_BYTES)
                            buf = bytearray()
                            for piece in sh_inline.open_stream():
                                if not piece:
                                    continue
                                buf.extend(piece)
                                if len(buf) > ram_cap:
                                    raise ValueError('preview-file-exceeds-policy-limit')
                            if sh_inline.verify_after_eof is not None:
                                sh_inline.verify_after_eof()
                            if len(buf) != int(sh_inline.total_bytes):
                                raise ValueError('source_changed')
                            materialized_raw = bytes(buf)
                            m_sha = hashlib.sha256(materialized_raw).hexdigest()
                            if snapshot.sha256 and m_sha != snapshot.sha256:
                                raise ValueError('source_changed')
                            snapshot = SourceSnapshot(
                                **{
                                    **snapshot.__dict__,
                                    'raw_bytes': materialized_raw,
                                    'stream_handle': None,
                                    'sha256': m_sha,
                                    'byte_length': len(materialized_raw),
                                }
                            )
                        finally:
                            sh_inline.close()

                    if snapshot.stream_handle is not None:
                        is_streamed_large = True
                        sh = snapshot.stream_handle
                        chunk_object_id = ''
                        try:
                            det = detect_real_format_from_header(
                                snapshot.filename,
                                sh.header_bytes,
                                int(sh.total_bytes if sh.total_bytes is not None else snapshot.byte_length),
                                declared_mime=snapshot.declared_mime,
                            )
                            fmt = det.format
                            fmt_rule = policy.rule_for(fmt)
                            if not fmt_rule.allow_preview and not fmt_rule.allow_download:
                                raise PreviewForbiddenError('preview-and-download-forbidden')

                            scanner = StreamingContentScanner(fmt, subject=subject_tag)

                            # Single-pass plaintext tee into a BP03R2-tracked 0700 temp dir on cold miss (P0-2)
                            needs_disk_tee = (
                                (fmt in OFFICE_FORMATS)
                                or (
                                    not async_conversion
                                    and fmt in ('pdf', 'video', 'audio')
                                    and hasattr(self.worker, 'probe_file')
                                )
                            )
                            tee_fp = None
                            tee_fd = -1
                            tee_bytes = 0
                            tee_hasher = hashlib.sha256()
                            if needs_disk_tee:
                                tee_dir_path = Path(tempfile.mkdtemp(prefix='veronica_tee_'))
                                os.chmod(tee_dir_path, 0o700)
                                work_ctx['register_temp_dir'](tee_dir_path)
                                tee_file_path = tee_dir_path / f'input.{fmt}'
                                tee_fd = os.open(
                                    tee_file_path,
                                    os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY,
                                    0o600,
                                )
                                tee_fp = os.fdopen(tee_fd, 'wb')

                            def _on_chunk(piece: bytes) -> None:
                                nonlocal tee_bytes
                                if work_ctx['cancel_event'].is_set():
                                    raise PreviewForbiddenError('preview-scope-erased')
                                scanner.feed(piece)
                                if tee_fp is not None and piece:
                                    tee_fp.write(piece)
                                    tee_hasher.update(piece)
                                    tee_bytes += len(piece)

                            def _finalize_stream(total_len: int, _total_sha: str) -> Dict[str, Any]:
                                if sh.verify_after_eof is not None:
                                    sh.verify_after_eof()
                                so, sr, cl, _ = scanner.finalize(expected_bytes=sh.total_bytes if sh.total_bytes is not None else total_len)
                                return {'scan_outcome': so, 'scan_reason': sr, 'closure_digest': cl}

                            try:
                                chunk_info = self.derived.put_chunked_stream(
                                    tenant_id=tenant_id,
                                    scope_id=scope_id,
                                    generation=gen,
                                    object_key=src_key,
                                    chunks=sh.open_stream(),
                                    max_bytes=policy.max_file_bytes,
                                    expected_total_bytes=sh.total_bytes,
                                    metadata={
                                        'filename': snapshot.filename,
                                        'format': fmt,
                                        'mime_type': det.mime_type,
                                        'source_version': snapshot.version_token,
                                    },
                                    on_chunk_plaintext=_on_chunk,
                                    finalize_check=_finalize_stream,
                                )
                            finally:
                                if tee_fp is not None:
                                    try:
                                        tee_fp.flush()
                                        os.fsync(tee_fp.fileno())
                                    except OSError:
                                        pass
                                    tee_fp.close()

                            chunk_object_id = chunk_info['object_id']
                            total_byte_len = int(chunk_info['total_bytes'])
                            final_raw_sha = str(chunk_info['total_sha256'])
                            if snapshot.sha256 and final_raw_sha != snapshot.sha256:
                                self.derived.invalidate_object_id(
                                    tenant_id=tenant_id, scope_id=scope_id, generation=gen, object_id=chunk_object_id
                                )
                                raise ValueError('source_changed')
                            if tee_file_path is not None:
                                if tee_bytes != total_byte_len or tee_hasher.hexdigest() != final_raw_sha:
                                    self.derived.invalidate_object_id(
                                        tenant_id=tenant_id, scope_id=scope_id, generation=gen, object_id=chunk_object_id
                                    )
                                    raise PermissionError('preview-tee-integrity-mismatch')

                            scan_outcome = str(chunk_info['metadata'].get('scan_outcome') or 'unresolved')
                            scan_reason = str(chunk_info['metadata'].get('scan_reason') or 'unresolved')
                            closure_digest = str(chunk_info['metadata'].get('closure_digest') or '')
                            if fmt == 'json' and scan_reason == 'large-json-structure-unvalidated':
                                structure_validated = False
                            vt_cur = str(snapshot.version_token or '')
                            if vt_cur.startswith('fs-pending:'):
                                parts_vt = vt_cur.split(':')
                                upgraded_vt = f'fs:{parts_vt[1]}:{parts_vt[2]}:{parts_vt[3]}:{total_byte_len}:{final_raw_sha[:16]}'
                                snapshot = SourceSnapshot(**{**snapshot.__dict__, 'version_token': upgraded_vt, 'sha256': final_raw_sha, 'byte_length': total_byte_len})
                            elif vt_cur.startswith('sbxfs:'):
                                upgraded_vt = f'sbx:{final_raw_sha[:32]}:{total_byte_len}'
                                snapshot = SourceSnapshot(**{**snapshot.__dict__, 'version_token': upgraded_vt, 'sha256': final_raw_sha, 'byte_length': total_byte_len})
                            elif not vt_cur:
                                upgraded_vt = f'sha256:{final_raw_sha[:32]}'
                                snapshot = SourceSnapshot(**{**snapshot.__dict__, 'version_token': upgraded_vt, 'sha256': final_raw_sha, 'byte_length': total_byte_len})
                            if fmt in OFFICE_FORMATS:
                                assert tee_file_path is not None
                                real_fmt, real_mime, zip_err = inspect_zip_office_file(tee_file_path)
                                zip_checked = True
                                if zip_err is not None:
                                    scan_outcome = 'failed'
                                    scan_reason = zip_err
                                    closure_digest = ''
                                elif real_fmt is None or real_fmt not in OFFICE_FORMATS:
                                    scan_outcome = 'failed'
                                    scan_reason = 'archive-unrecognized-office-package'
                                    closure_digest = ''
                                elif real_fmt != fmt or (real_mime and real_mime != det.mime_type):
                                    # P0-08: Re-evaluate full format policy, closure digest, and cache metadata on real container format.
                                    # Never upgrade BP03R3 `unresolved` to `passed` solely from container validity.
                                    fmt = real_fmt
                                    det = FormatDetectionResult(
                                        **{
                                            **det.__dict__,
                                            'format': real_fmt,
                                            'mime_type': real_mime or MIME_BY_FORMAT.get(real_fmt, det.mime_type),
                                            'conflict_detected': True,
                                        }
                                    )
                                    fmt_rule = policy.rule_for(fmt)
                                    closure_digest = hashlib.sha256(
                                        fmt.encode('utf-8') + b'\0' + bytes.fromhex(final_raw_sha)
                                    ).hexdigest()
                                    if tee_dir_path is not None and tee_file_path.exists():
                                        new_tee_path = tee_dir_path / f'input.{real_fmt}'
                                        if new_tee_path != tee_file_path:
                                            os.replace(tee_file_path, new_tee_path)
                                            tee_file_path = new_tee_path
                        finally:
                            sh.close()

                        static_safe = det.safe_for_preview and scan_outcome != 'failed'
                        if fmt in ('code', 'text', 'markdown', 'yaml', 'csv', 'tsv'):
                            static_safe = det.safe_for_preview and scan_outcome == 'passed'
                        elif fmt == 'json':
                            static_safe = det.safe_for_preview and scan_outcome != 'failed' and scan_reason == 'large-json-structure-unvalidated'
                        can_preview = (
                            fmt_rule.allow_preview
                            and static_safe
                            and self._authorize(
                                tenant_id=tenant_id, principal_id=principal_id, action='render', source=canonical_source, app_id=effective_app_id
                            )
                        )
                        can_download = (
                            fmt_rule.allow_download
                            and scan_outcome != 'failed'
                            and not snapshot.truncated
                            and self._authorize(
                                tenant_id=tenant_id, principal_id=principal_id, action='download', source=canonical_source, app_id=effective_app_id
                            )
                        )
                        if not can_preview and not can_download:
                            self.derived.invalidate_object_id(
                                tenant_id=tenant_id, scope_id=scope_id, generation=gen, object_id=chunk_object_id
                            )
                            raise PreviewForbiddenError('preview-and-download-forbidden')
                        try:
                            snap_seq, effective_epoch = self._record_source_version_fenced(
                                tenant_id,
                                scope_id,
                                src_key,
                                snapshot.version_token,
                                bump_epoch=False,
                                expected_start_epoch=start_epoch,
                                expected_start_seq=start_seq,
                                generation=gen,
                            )
                        except BaseException:
                            self.derived.invalidate_object_id(
                                tenant_id=tenant_id, scope_id=scope_id, generation=gen, object_id=chunk_object_id
                            )
                            raise
                    else:
                        raw = snapshot.raw_bytes if snapshot.raw_bytes is not None else b''
                        total_byte_len = len(raw)
                        final_raw_sha = snapshot.sha256 or hashlib.sha256(raw).hexdigest()
                        det = detect_real_format(snapshot.filename, raw, declared_mime=snapshot.declared_mime)
                        fmt = det.format
                        fmt_rule = policy.rule_for(fmt)

                        scan_outcome, scan_reason, closure_digest = check_content_safety(raw, fmt, subject=subject_tag)
                        if fmt in OFFICE_FORMATS:
                            zip_checked = True
                        if fmt == 'json' and scan_reason == 'large-json-structure-unvalidated':
                            structure_validated = False
                        elif fmt == 'json' and scan_outcome == 'passed':
                            structure_validated = True

                        static_safe = det.safe_for_preview and scan_outcome != 'failed'
                        if fmt in ('code', 'text', 'markdown', 'yaml', 'csv', 'tsv'):
                            static_safe = det.safe_for_preview and scan_outcome == 'passed'
                        elif fmt == 'json':
                            static_safe = det.safe_for_preview and (
                                scan_outcome == 'passed' or scan_reason == 'large-json-structure-unvalidated'
                            )

                        can_preview = (
                            fmt_rule.allow_preview
                            and static_safe
                            and self._authorize(
                                tenant_id=tenant_id, principal_id=principal_id, action='render', source=canonical_source, app_id=effective_app_id
                            )
                        )
                        can_download = (
                            fmt_rule.allow_download
                            and scan_outcome != 'failed'
                            and not snapshot.truncated
                            and self._authorize(
                                tenant_id=tenant_id, principal_id=principal_id, action='download', source=canonical_source, app_id=effective_app_id
                            )
                        )
                        if not can_preview and not can_download:
                            raise PreviewForbiddenError('preview-and-download-forbidden')

                        snap_seq, effective_epoch = self._record_source_version_fenced(
                            tenant_id,
                            scope_id,
                            src_key,
                            snapshot.version_token,
                            bump_epoch=False,
                            expected_start_epoch=start_epoch,
                            expected_start_seq=start_seq,
                            generation=gen,
                        )
                        chunk_info = self.derived.put_chunked_object(
                            tenant_id=tenant_id,
                            scope_id=scope_id,
                            generation=gen,
                            object_key=src_key,
                            data=raw,
                            metadata={
                                'filename': snapshot.filename,
                                'format': fmt,
                                'mime_type': det.mime_type,
                                'source_version': snapshot.version_token,
                            },
                        )
                        chunk_object_id = chunk_info['object_id']

                    # Populate AEAD-sealed Verified Ingest Cache on cold miss (never failed or truncated; epoch-fenced!)
                    cache_key_to_store = ingest_content_key
                    if not cache_key_to_store and canonical_source.kind != 'object_storage' and not snapshot.truncated:
                        cache_key_to_store = f'sha256:{final_raw_sha}:len:{total_byte_len}'
                    if cache_key_to_store and scan_outcome != 'failed' and not snapshot.truncated:
                        # P1-4: Unified lock hierarchy (self._lock == derived._lock); P1-6: surrender exclusive ownership on publish!
                        published_cache = self.derived.put_verified_ingest_record(
                            tenant_id=tenant_id,
                            scope_id=scope_id,
                            generation=gen,
                            source_key=src_key,
                            content_key=cache_key_to_store,
                            validation_profile=validation_profile or ('streamed_v1' if is_streamed_large else 'full_inline_v1'),
                            object_id=chunk_object_id,
                            total_bytes=total_byte_len,
                            total_sha256=final_raw_sha,
                            source_epoch=effective_epoch,
                            payload={
                                'format': fmt,
                                'mime_type': det.mime_type,
                                'is_text': det.is_text,
                                'safe_for_preview': det.safe_for_preview,
                                'safety_reason': det.safety_reason,
                                'conflict_detected': det.conflict_detected,
                                'media_metadata': dict(det.media_metadata),
                                'scan_outcome': scan_outcome,
                                'scan_reason': scan_reason,
                                'closure_digest': closure_digest,
                                'structure_validated': structure_validated,
                                'zip_checked': zip_checked,
                                'source_version_token': snapshot.version_token,
                                'truncated': False,
                            },
                            current_epoch_check=lambda: self._is_source_epoch_valid(
                                tenant_id, scope_id, src_key, effective_epoch, gen
                            ),
                        )
                        if published_cache:
                            borrowed_chunk_object = True

                # 4. Scope-bound opaque representation ID, ETag, and scoped digest (prevents cross-session probing)
                opaque_tag = self.keys.derive_scope_hmac(
                    tenant_id,
                    scope_id,
                    gen,
                    f'rep|{src_key}|{fmt}|{snapshot.version_token}|{final_raw_sha}|{policy_ver}',
                )
                scoped_digest = self.keys.derive_scope_hmac(tenant_id, scope_id, gen, f'digest|{final_raw_sha}')
                descriptor_id = 'pdesc_' + uuid4().hex
                rep_id = 'prep_' + opaque_tag[:24]
                opaque_etag = f'"{opaque_tag[:32]}"'

                transport_kind, isolation_tier, base_edit_mode = default_representation_profile(fmt)
                interactive_permitted = False
                if fmt == 'html' and not snapshot.truncated and policy.allow_interactive_html and scan_outcome == 'passed':
                    if self._interactive_html_approver is not None:
                        interactive_permitted = bool(
                            self._interactive_html_approver(
                                tenant_id=tenant_id,
                                principal_id=principal_id,
                                source=canonical_source,
                                closure_digest=closure_digest or final_raw_sha,
                            )
                        )
                    elif canonical_source.kind in ('delivery_revision', 'sandbox_file'):
                        interactive_permitted = bool(closure_digest) and scan_reason == 'inspected'

                if fmt in ('html', 'svg'):
                    if snapshot.truncated:
                        isolation_tier = 'trusted_ui'
                        interactive_permitted = False
                    elif fmt == 'html' and interactive_permitted:
                        isolation_tier = 'isolated_origin_iframe'
                    else:
                        isolation_tier = 'static_sandbox_iframe'

                # 5. Derived conversion / probing (with atomic version + epoch + generation anti-resurrection guard)
                derived_cache_key: Optional[str] = None
                derived_payload: Optional[Dict[str, Any]] = None
                job_obj: Optional[PreviewJob] = None
                converter_id: Optional[str] = None
                converter_ver: Optional[str] = None
                degraded_reason: Optional[str] = None
                page_count: Optional[int] = None
                page_sizes: List[Dict[str, Any]] = []
                render_pdf_object_id: Optional[str] = None
                supports_page_thumbs = False
                sheet_names: Tuple[str, ...] = ()
                outline: List[Dict[str, Any]] = []
                media_meta: Dict[str, Any] = dict(det.media_metadata)
                capability_mode = getattr(self.worker, 'capability_mode', 'minimal_local')

                needs_conversion = fmt in ('docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods', 'pdf', 'video', 'audio')
                pending_async_job: Optional[Dict[str, Any]] = None
                if needs_conversion and can_preview:
                    self._require_auth(
                        tenant_id=tenant_id, principal_id=principal_id, action='convert', source=canonical_source, app_id=effective_app_id
                    )
                    derived_cache_key = self.derived.build_cache_key(
                        tenant_id=tenant_id,
                        scope_id=scope_id,
                        session_generation=gen,
                        source_kind=canonical_source.kind,
                        immutable_source_version=snapshot.version_token,
                        content_and_closure_digest=closure_digest or final_raw_sha,
                        converter_id=f'worker-{fmt}',
                        converter_version=CONVERTER_VERSION,
                        font_locale_profile='C.UTF-8',
                        output_spec=f'pages:{policy.max_pages}',
                        policy_version=policy_ver,
                        auth_projection=f'dl:{int(can_download)}',
                    )
                    cached = self.derived.get_derived_payload(
                        cache_key=derived_cache_key,
                        tenant_id=tenant_id,
                        scope_id=scope_id,
                        generation=gen,
                    )
                    if cached is not None:
                        derived_payload = cached
                        if isinstance(cached.get('page_sizes'), list):
                            page_sizes = list(cached['page_sizes'])
                        if isinstance(cached.get('render_pdf_object_id'), str):
                            render_pdf_object_id = str(cached['render_pdf_object_id'])
                            supports_page_thumbs = True
                    elif is_streamed_large or (fmt == 'pdf' and total_byte_len > HARD_MAX_INLINE_BYTES):
                        now = time.time()
                        job_id = 'pjob_' + uuid4().hex
                        can_stream_probe = fmt in ('pdf', 'video', 'audio') and hasattr(self.worker, 'probe_file')
                        can_stream_office = (
                            fmt in ('docx', 'pptx', 'odt', 'odp')
                            and (
                                hasattr(self.worker, 'convert_to_pdf_file')
                                or hasattr(self.worker, 'convert_office_to_pdf_file')
                            )
                            and hasattr(self.worker, 'probe_file')
                        )
                        if async_conversion and (can_stream_probe or can_stream_office):
                            # P1-12: Enforce bounded active-job semaphore before creating async job
                            if self._closing or not self._async_job_sem.acquire(blocking=False):
                                raise PreviewOverloadError('preview-async-job-quota-exceeded', status_code=429)
                            async_sem_acquired = True
                            job_obj = PreviewJob(
                                job_id=job_id,
                                descriptor_id=descriptor_id,
                                state='running',
                                attempt=1,
                                converter_id=f'worker-{fmt}',
                                source_version_token=snapshot.version_token,
                                policy_version=policy_ver,
                                session_generation=gen,
                                created_at=now,
                                updated_at=now,
                                capability_mode=capability_mode,
                            )
                            self.derived.create_job(
                                job_obj,
                                tenant_id=tenant_id,
                                scope_id=scope_id,
                                source_key=src_key,
                                lease_until=now + 120.0,
                                source_epoch=effective_epoch,
                                policy_fingerprint=policy_fp,
                            )
                            pending_async_job = {
                                'mode': 'streamed_probe' if can_stream_probe else 'streamed_office_pdf',
                                'job_id': job_id,
                                'cache_key': derived_cache_key,
                                'chunk_object_id': chunk_object_id,
                                'raw_sha256': final_raw_sha,
                                'max_file_bytes': policy.max_file_bytes,
                                'filename': snapshot.filename,
                                'fmt': fmt,
                                'max_pages': policy.max_pages,
                                'session_id': canonical_source.session_id or scope_id,
                                'source': canonical_source,
                                'app_id': effective_app_id,
                                'policy_fp': policy_fp,
                                'conn_version': conn_version,
                                'source_epoch': effective_epoch,
                                'subject_tag': subject_tag,
                                'office_cfg': policy.office_engine,
                            }
                        else:
                            job_obj = PreviewJob(
                                job_id=job_id,
                                descriptor_id=descriptor_id,
                                state='running',
                                attempt=1,
                                converter_id=f'worker-{fmt}',
                                source_version_token=snapshot.version_token,
                                policy_version=policy_ver,
                                session_generation=gen,
                                created_at=now,
                                updated_at=now,
                                capability_mode=capability_mode,
                            )
                            self.derived.create_job(
                                job_obj,
                                tenant_id=tenant_id,
                                scope_id=scope_id,
                                source_key=src_key,
                                lease_until=now + 120.0,
                                source_epoch=effective_epoch,
                                policy_fingerprint=policy_fp,
                            )

                            def _still_current_probe() -> bool:
                                cur_job = self.derived.get_job(tenant_id, job_id)
                                if cur_job is not None and cur_job.state in ('cancelled', 'revoked'):
                                    return False
                                return self._is_source_version_current(
                                    tenant_id, scope_id, src_key, snapshot.version_token, gen,
                                    expected_seq=snap_seq, expected_epoch=effective_epoch,
                                )

                            if can_stream_probe:
                                tmp_probe_path: Optional[Path] = None
                                if tee_file_path is not None and tee_file_path.is_file():
                                    tmp_src = tee_file_path
                                else:
                                    tmp_probe_path = Path(tempfile.mkdtemp(prefix='veronica_ctrl_probe_'))
                                    os.chmod(tmp_probe_path, 0o700)
                                    work_ctx['register_temp_dir'](tmp_probe_path)
                                    tmp_src = tmp_probe_path / f'input.{fmt}'
                                    self.derived.stream_verified_to_file(
                                        tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                                        object_id=chunk_object_id, dest_path=tmp_src, max_bytes=policy.max_file_bytes,
                                    )
                                try:
                                    try:
                                        if isinstance(self.worker, RemotePreviewWorkerClient):
                                            probe_res = self.worker.probe_file(
                                                tenant_id=tenant_id, job_id=job_id, attempt=1, policy_version=policy_ver,
                                                filename=snapshot.filename, file_path=tmp_src, detected_format=fmt, input_sha256=final_raw_sha,
                                                scope_id=scope_id, session_generation=gen,
                                            )
                                        else:
                                            probe_res = self.worker.probe_file(
                                                tenant_id=tenant_id, job_id=job_id, attempt=1,
                                                filename=snapshot.filename, file_path=tmp_src, detected_format=fmt,
                                            )
                                    except Exception as exc:
                                        probe_res = {'ok': False, 'error': str(exc)[:120]}
                                finally:
                                    if tmp_probe_path is not None:
                                        work_ctx['cleanup_temp_dir'](tmp_probe_path)
                                if probe_res.get('ok'):
                                    if fmt == 'pdf' and int(probe_res.get('page_count') or 0) > 0:
                                        render_pdf_object_id = chunk_object_id
                                        supports_page_thumbs = True
                                        probe_res['render_pdf_object_id'] = chunk_object_id
                                        probe_res['render_pdf_sha256'] = final_raw_sha
                                        page_sizes = list(probe_res.get('page_sizes') or [])
                                    stored = self.derived.put_derived_payload(
                                        cache_key=derived_cache_key, tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                                        source_key=src_key, source_version_token=snapshot.version_token, payload=probe_res,
                                        current_version_check=_still_current_probe,
                                    )
                                    if not stored:
                                        self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code='stale-or-erased')
                                        raise PreviewForbiddenError('preview-stale-or-erased-during-probe')
                                    job_obj = self.derived.update_job_state(tenant_id, job_id, 'completed')
                                    derived_payload = probe_res
                                else:
                                    job_obj = self.derived.update_job_state(tenant_id, job_id, 'failed', error_code=str(probe_res.get('error') or 'probe-failed'))
                                    degraded_reason = str(probe_res.get('error') or 'probe-failed')
                            elif can_stream_office:
                                otmp_path = Path(tempfile.mkdtemp(prefix='veronica_ctrl_lo2pdf_'))
                                os.chmod(otmp_path, 0o700)
                                work_ctx['register_temp_dir'](otmp_path)
                                try:
                                    tmp_pdf = otmp_path / 'normalized.pdf'
                                    if tee_file_path is not None and tee_file_path.is_file():
                                        tmp_office = tee_file_path
                                    else:
                                        tmp_office = otmp_path / f'input.{fmt}'
                                        self.derived.stream_verified_to_file(
                                            tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                                            object_id=chunk_object_id, dest_path=tmp_office, max_bytes=policy.max_file_bytes,
                                        )
                                    conv_ok = False
                                    conv_err = 'libreoffice-unavailable'
                                    try:
                                        if isinstance(self.worker, RemotePreviewWorkerClient):
                                            conv_ok, _, conv_err = self.worker.convert_to_pdf_file(
                                                tenant_id=tenant_id, job_id=job_id, attempt=1, policy_version=policy_ver,
                                                detected_format=fmt, input_sha256=final_raw_sha, src_path=tmp_office, dest_pdf=tmp_pdf,
                                                scope_id=scope_id, session_generation=gen,
                                            )
                                        else:
                                            conv_ok, conv_err = self.worker.convert_office_to_pdf_file(
                                                tenant_id=tenant_id, job_id=job_id, attempt=1,
                                                src_path=tmp_office, ext=fmt, dest_pdf=tmp_pdf,
                                            )
                                    except Exception as exc:
                                        conv_ok = False
                                        conv_err = str(exc)[:120]
                                    if conv_ok and tmp_pdf.is_file():
                                        pdf_scanner = StreamingContentScanner('pdf', subject=f'{subject_tag}|converted-pdf')

                                        def _pdf_chunks() -> Iterator[bytes]:
                                            with open(tmp_pdf, 'rb') as fp:
                                                while True:
                                                    b = fp.read(256 * 1024)
                                                    if not b:
                                                        break
                                                    yield b

                                        pdf_size = int(os.path.getsize(tmp_pdf))

                                        def _fin_pdf(actual_len: int, _sha: str) -> Dict[str, Any]:
                                            so, sr, cl, _ = pdf_scanner.finalize(expected_bytes=actual_len)
                                            return {'scan_outcome': so, 'scan_reason': sr, 'closure_digest': cl}

                                        pdf_obj = self.derived.put_chunked_stream(
                                            tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                                            object_key=f'{src_key}:normalized_pdf',
                                            chunks=_pdf_chunks(), max_bytes=policy.max_file_bytes,
                                            expected_total_bytes=pdf_size,
                                            metadata={'format': 'pdf', 'mime_type': 'application/pdf', 'source_version': snapshot.version_token},
                                            on_chunk_plaintext=pdf_scanner.feed,
                                            finalize_check=_fin_pdf,
                                        )
                                        pdf_scan_out = str(pdf_obj['metadata'].get('scan_outcome') or 'unresolved')
                                        if pdf_scan_out == 'failed':
                                            self.derived.invalidate_object_id(
                                                tenant_id=tenant_id, scope_id=scope_id, generation=gen, object_id=str(pdf_obj['object_id'])
                                            )
                                            job_obj = self.derived.update_job_state(tenant_id, job_id, 'failed', error_code='converted-pdf-bp03r3-failed')
                                            degraded_reason = 'converted-pdf-bp03r3-failed'
                                        else:
                                            pdf_sha = str(pdf_obj['total_sha256'])
                                            if isinstance(self.worker, RemotePreviewWorkerClient):
                                                probe_res = self.worker.probe_file(
                                                    tenant_id=tenant_id, job_id=job_id, attempt=1, policy_version=policy_ver,
                                                    filename=f'{snapshot.filename}.pdf', file_path=tmp_pdf, detected_format='pdf', input_sha256=pdf_sha,
                                                    scope_id=scope_id, session_generation=gen,
                                                )
                                            else:
                                                probe_res = self.worker.probe_file(
                                                    tenant_id=tenant_id, job_id=job_id, attempt=1,
                                                    filename=f'{snapshot.filename}.pdf', file_path=tmp_pdf, detected_format='pdf',
                                                )
                                            if probe_res.get('ok') and int(probe_res.get('page_count') or 0) > 0:
                                                render_pdf_object_id = str(pdf_obj['object_id'])
                                                supports_page_thumbs = True
                                                probe_res['render_pdf_object_id'] = render_pdf_object_id
                                                probe_res['render_pdf_sha256'] = pdf_sha
                                                probe_res['converter_id'] = 'isolated-libreoffice-windowed'
                                                page_sizes = list(probe_res.get('page_sizes') or [])
                                                stored = self.derived.put_derived_payload(
                                                    cache_key=derived_cache_key, tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                                                    source_key=src_key, source_version_token=snapshot.version_token, payload=probe_res,
                                                    current_version_check=_still_current_probe,
                                                )
                                                if not stored:
                                                    self.derived.invalidate_object_id(
                                                        tenant_id=tenant_id, scope_id=scope_id, generation=gen, object_id=str(pdf_obj['object_id'])
                                                    )
                                                    self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code='stale-or-erased')
                                                    raise PreviewForbiddenError('preview-stale-or-erased-during-probe')
                                                job_obj = self.derived.update_job_state(tenant_id, job_id, 'completed')
                                                derived_payload = probe_res
                                            else:
                                                job_obj = self.derived.update_job_state(tenant_id, job_id, 'completed')
                                                degraded_reason = str(probe_res.get('error') or 'office-pdf-probe-failed')
                                    else:
                                        job_obj = self.derived.update_job_state(tenant_id, job_id, 'completed')
                                        degraded_reason = conv_err or 'large-binary-download-or-stream-only'
                                finally:
                                    work_ctx['cleanup_temp_dir'](otmp_path)
                            else:
                                job_obj = self.derived.update_job_state(tenant_id, job_id, 'completed')
                                degraded_reason = 'large-binary-download-or-stream-only'
                    else:
                        if not raw and total_byte_len > 0:
                            raw = b''.join(
                                self.derived.read_verified_range(
                                    tenant_id=tenant_id,
                                    scope_id=scope_id,
                                    generation=gen,
                                    object_id=chunk_object_id,
                                    start=0,
                                    end=total_byte_len - 1,
                                )
                            )
                        if async_conversion:
                            if self._closing or not self._async_job_sem.acquire(blocking=False):
                                raise PreviewOverloadError('preview-async-job-quota-exceeded', status_code=429)
                            async_sem_acquired = True
                        now = time.time()
                        job_id = 'pjob_' + uuid4().hex
                        init_state = 'running'
                        job_obj = PreviewJob(
                            job_id=job_id,
                            descriptor_id=descriptor_id,
                            state=init_state,
                            attempt=1,
                            converter_id=f'worker-{fmt}',
                            source_version_token=snapshot.version_token,
                            policy_version=policy_ver,
                            session_generation=gen,
                            created_at=now,
                            updated_at=now,
                            capability_mode=capability_mode,
                        )
                        self.derived.create_job(
                            job_obj,
                            tenant_id=tenant_id,
                            scope_id=scope_id,
                            source_key=src_key,
                            lease_until=now + 120.0,
                            source_epoch=effective_epoch,
                            policy_fingerprint=policy_fp,
                        )
                        if async_conversion:
                            pending_async_job = {
                                'mode': 'inline',
                                'job_id': job_id,
                                'cache_key': derived_cache_key,
                                'raw': raw,
                                'chunk_object_id': chunk_object_id,
                                'raw_sha256': final_raw_sha,
                                'max_file_bytes': policy.max_file_bytes,
                                'filename': snapshot.filename,
                                'fmt': fmt,
                                'max_pages': policy.max_pages,
                                'session_id': canonical_source.session_id or scope_id,
                                'source': canonical_source,
                                'app_id': effective_app_id,
                                'policy_fp': policy_fp,
                                'conn_version': conn_version,
                                'source_epoch': effective_epoch,
                                'subject_tag': subject_tag,
                                'office_cfg': policy.office_engine,
                            }
                        else:
                            pending_async_job = None
                            try:
                                if isinstance(self.worker, RemotePreviewWorkerClient):
                                    conv_res = self.worker.probe_and_convert(
                                        tenant_id=tenant_id,
                                        session_id=scope_id,
                                        job_id=job_id,
                                        attempt=1,
                                        source_version=snapshot.version_token,
                                        policy_version=policy_ver,
                                        filename=snapshot.filename,
                                        data=raw,
                                        detected_format=fmt,
                                        max_pages=policy.max_pages,
                                        session_generation=gen,
                                    )
                                else:
                                    conv_res = self.worker.probe_and_convert(
                                        tenant_id=tenant_id,
                                        session_id=canonical_source.session_id or scope_id,
                                        job_id=job_id,
                                        attempt=1,
                                        source_version=snapshot.version_token,
                                        policy_version=policy_ver,
                                        filename=snapshot.filename,
                                        data=raw,
                                        detected_format=fmt,
                                        max_pages=policy.max_pages,
                                    )
                            except Exception as exc:
                                job_obj = self.derived.update_job_state(tenant_id, job_id, 'failed', error_code=str(exc)[:120])
                                conv_res = {'ok': False, 'error': str(exc)[:120]}

                            if conv_res.get('ok'):
                                def _still_current() -> bool:
                                    cur_job = self.derived.get_job(tenant_id, job_id)
                                    if cur_job is not None and cur_job.state in ('cancelled', 'revoked'):
                                        return False
                                    return self._is_source_version_current(
                                        tenant_id, scope_id, src_key, snapshot.version_token, gen,
                                        expected_seq=snap_seq, expected_epoch=effective_epoch,
                                    )

                                stored = self.derived.put_derived_payload(
                                    cache_key=derived_cache_key,
                                    tenant_id=tenant_id,
                                    scope_id=scope_id,
                                    generation=gen,
                                    source_key=src_key,
                                    source_version_token=snapshot.version_token,
                                    payload=conv_res,
                                    current_version_check=_still_current,
                                )
                                if not stored:
                                    self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code='stale-or-erased')
                                    raise PreviewForbiddenError('preview-stale-or-erased-during-conversion')
                                job_obj = self.derived.update_job_state(tenant_id, job_id, 'completed')
                                derived_payload = conv_res
                            else:
                                job_obj = self.derived.update_job_state(
                                    tenant_id, job_id, 'failed', error_code=str(conv_res.get('error') or 'conversion-failed')
                                )
                                degraded_reason = str(conv_res.get('error') or 'conversion-failed')
                else:
                    pending_async_job = None
            except BaseException:
                if async_sem_acquired:
                    async_sem_acquired = False
                    self._async_job_sem.release()
                raise
            finally:
                if tee_dir_path is not None:
                    work_ctx['cleanup_temp_dir'](tee_dir_path)

        if derived_payload is not None:
            converter_id = derived_payload.get('converter_id')
            converter_ver = derived_payload.get('converter_version')
            capability_mode = str(derived_payload.get('capability_mode') or capability_mode)
            degraded_reason = derived_payload.get('degraded_reason')
            if isinstance(derived_payload.get('page_count'), int):
                # Enforce policy.max_pages & HARD_MAX_PAGES ceiling for all PDFs including windowed probes (P1-10)
                page_count = min(int(derived_payload['page_count']), int(policy.max_pages), HARD_MAX_PAGES)
            if isinstance(derived_payload.get('sheet_names'), list):
                sheet_names = tuple(str(s) for s in derived_payload['sheet_names'])
            if isinstance(derived_payload.get('outline'), list):
                outline = list(derived_payload['outline'])
            if isinstance(derived_payload.get('media_metadata'), dict):
                media_meta.update(derived_payload['media_metadata'])

        # 5b. Boundary-4 Office engine routing, degradation & fail-closed enforcement
        office_cfg = policy.office_engine
        has_remote_office_engine = (
            fmt in OFFICE_FORMATS
            and office_cfg.provider in ('collabora_wopi', 'onlyoffice', 'wps_weboffice')
            and bool(office_cfg.endpoint_url)
        )
        office_engine_provider: Optional[str] = office_cfg.provider if fmt in OFFICE_FORMATS else None
        # P1-E: Only block page/sheet fallback when a REMOTE Office engine is configured with fail_closed;
        # `raster_worker` uses pages/sheets as its primary render path when healthy!
        allow_fallback_to_pages = not (has_remote_office_engine and office_cfg.fallback_policy == 'fail_closed')
        is_office_fail_closed_pending = False
        is_office_fail_closed_blocked = False
        if fmt in OFFICE_FORMATS and can_preview:
            if office_cfg.fallback_policy == 'fail_closed':
                if office_cfg.provider in ('collabora_wopi', 'onlyoffice', 'wps_weboffice') and not office_cfg.endpoint_url:
                    can_preview = False
                    is_office_fail_closed_blocked = True
                    degraded_reason = 'office-engine-fail-closed'
                elif office_cfg.provider == 'raster_worker' and pending_async_job is not None:
                    # P1-11: While Office fail_closed async conversion is in flight, withhold all edit capabilities!
                    is_office_fail_closed_pending = True
                elif (
                    office_cfg.provider == 'raster_worker'
                    and pending_async_job is None
                    and (derived_payload is None or capability_mode == 'minimal_local')
                ):
                    can_preview = False
                    is_office_fail_closed_blocked = True
                    degraded_reason = 'office-raster-worker-unavailable-fail-closed'
            if can_preview and has_remote_office_engine and not is_office_fail_closed_pending:
                isolation_tier = 'office_engine_frame'
                # P1-04 & P1-09: Only OOXML formats with full BP03R3 scan + full writeback providers support editing
                if (
                    office_cfg.provider in ('collabora_wopi', 'onlyoffice')
                    and office_cfg.allow_office_edit
                    and fmt in WRITABLE_OFFICE_FORMATS
                    and fmt_rule.allow_edit
                ):
                    base_edit_mode = 'office_session'
        elif fmt in OFFICE_FORMATS and office_cfg.fallback_policy == 'fail_closed' and not can_preview:
            is_office_fail_closed_blocked = True

        # 6. Compute inline representation & truncation BEFORE EditCapability (NEW-P1-12, P1-17)
        inline_text: Optional[str] = None
        truncated_rep = snapshot.truncated
        if det.is_text and can_preview:
            if total_byte_len <= HARD_MAX_INLINE_BYTES and not snapshot.truncated:
                if snapshot.stream_handle is None and (raw or total_byte_len == 0):
                    inline_text = raw.decode('utf-8-sig', errors='replace')
                elif total_byte_len > 0:
                    full_inline_bytes = b''.join(
                        self.derived.read_verified_range(
                            tenant_id=tenant_id,
                            scope_id=scope_id,
                            generation=gen,
                            object_id=chunk_object_id,
                            start=0,
                            end=total_byte_len - 1,
                        )
                    )
                    inline_text = full_inline_bytes.decode('utf-8-sig', errors='replace')
                else:
                    inline_text = ''
            else:
                if total_byte_len > 0:
                    def _head_slice(s: int, e: int) -> bytes:
                        return b''.join(
                            self.derived.read_verified_range(
                                tenant_id=tenant_id,
                                scope_id=scope_id,
                                generation=gen,
                                object_id=chunk_object_id,
                                start=s,
                                end=e,
                            )
                        )
                    try:
                        head_win = align_utf8_window_slice(
                            _head_slice, total_byte_len, offset=0, limit=min(HARD_MAX_INLINE_BYTES, 256 * 1024), mode='head'
                        )
                        inline_text = head_win['text']
                    except ValueError:
                        inline_text = ''
                else:
                    inline_text = ''
                truncated_rep = True
                if fmt in ('html', 'svg'):
                    isolation_tier = 'trusted_ui'
                    interactive_permitted = False
                if fmt == 'json' and structure_validated is False:
                    degraded_reason = degraded_reason or 'large-json-windowed-readonly'

        # 7. Compute unified effective EditCapability & per-save-mode ceilings (P1-09, P1-10, P1-17)
        office_patch_limits = OfficePatchLimits()
        effective_max_edit_bytes = (
            min(policy.max_file_bytes, MAX_OFFICE_CALLBACK_BYTES)
            if base_edit_mode == 'office_session'
            else policy.max_edit_bytes
        )
        if source.kind == 'sandbox_file' and base_edit_mode != 'office_session':
            effective_max_edit_bytes = min(effective_max_edit_bytes, SANDBOX_MAX_EDIT_BYTES)
        elif source.kind == 'delivery_revision' and base_edit_mode != 'office_session':
            effective_max_edit_bytes = min(effective_max_edit_bytes, DELIVERY_MAX_BYTES)

        can_edit_size = total_byte_len <= effective_max_edit_bytes
        if fmt == 'json' and structure_validated is False:
            can_edit_size = False

        # Complete sources up to effective_max_edit_bytes (<= 4 MiB API) are editable via GET /edit-source + PUT /edit;
        # browser inline UI still gates on `!rep.truncated` (<= 2 MiB) so > 2 MiB stays read-only in LargeTextWindowViewer.
        eligible_edit_mode = (
            base_edit_mode
            if (
                fmt_rule.allow_edit
                and can_preview
                and not is_office_fail_closed_blocked
                and not snapshot.truncated
                and can_edit_size
            )
            else 'none'
        )
        eligible_save_modes: List[str] = []
        eligible_readonly_reason: Optional[str] = None

        if is_office_fail_closed_blocked:
            eligible_readonly_reason = degraded_reason or 'office-fail-closed-edit-blocked'
        elif base_edit_mode == 'none':
            eligible_readonly_reason = 'format-readonly'
        elif not fmt_rule.allow_edit:
            eligible_readonly_reason = 'policy-edit-disabled'
        elif fmt == 'json' and structure_validated is False:
            eligible_readonly_reason = 'large-json-windowed-readonly'
        elif snapshot.truncated or (truncated_rep and not can_edit_size):
            eligible_readonly_reason = 'truncated-preview-readonly'
        elif total_byte_len > effective_max_edit_bytes:
            eligible_readonly_reason = (
                'exceeds-sandbox-write-limit'
                if source.kind == 'sandbox_file' and SANDBOX_MAX_EDIT_BYTES < policy.max_edit_bytes
                else 'exceeds-edit-size-limit'
            )

        if eligible_edit_mode != 'none':
            if snapshot.immutable_source:
                if source.kind == 'delivery_revision' and self._authorize(
                    tenant_id=tenant_id, principal_id=principal_id, action='save_as_new_revision', source=source, app_id=effective_app_id
                ):
                    eligible_save_modes.append('save_as_new_revision')
                if self._authorize(
                    tenant_id=tenant_id, principal_id=principal_id, action='save_as_copy', source=source, app_id=effective_app_id
                ):
                    eligible_save_modes.append('save_as_copy')
                eligible_readonly_reason = 'immutable-source-save-as-only'
            else:
                if snapshot.supports_in_place_write and self._authorize(
                    tenant_id=tenant_id, principal_id=principal_id, action='edit_in_place', source=source, app_id=effective_app_id
                ):
                    eligible_save_modes.append('in_place_overwrite')
                else:
                    eligible_readonly_reason = 'backend-in-place-overwrite-unavailable'
                if self._authorize(
                    tenant_id=tenant_id, principal_id=principal_id, action='save_as_copy', source=source, app_id=effective_app_id
                ):
                    eligible_save_modes.append('save_as_copy')
            if not eligible_save_modes:
                eligible_edit_mode = 'none'
                eligible_readonly_reason = eligible_readonly_reason or 'no-permitted-save-mode'

        eligible_can_present = bool(
            fmt in ('pptx', 'odp')
            and office_cfg.allow_office_present
            and can_preview
            and not is_office_fail_closed_blocked
        )
        # P1-11: Withhold edit capabilities while an Office fail_closed async job is pending,
        # but preserve eligible capabilities internally so verified `completed` restores them atomically!
        edit_mode = 'none' if is_office_fail_closed_pending else eligible_edit_mode
        save_modes: List[str] = [] if is_office_fail_closed_pending else list(eligible_save_modes)
        readonly_reason: Optional[str] = (
            'office-async-conversion-pending' if is_office_fail_closed_pending else eligible_readonly_reason
        )
        can_present = False if is_office_fail_closed_pending else eligible_can_present

        allowed_actions = AllowedActions(
            read=can_preview or can_download,
            probe=True,
            convert=needs_conversion and can_preview,
            render=can_preview,
            edit_in_place='in_place_overwrite' in save_modes,
            save_as_new_revision='save_as_new_revision' in save_modes,
            save_as_copy='save_as_copy' in save_modes,
            download=can_download,
            interactive_html=interactive_permitted,
            present=can_present,
        )
        # P1-D: Only advertise >4 MiB Office edit ceiling when effective edit_mode is actually 'office_session'!
        advertised_max_edit = (
            effective_max_edit_bytes
            if edit_mode == 'office_session'
            else min(effective_max_edit_bytes, policy.max_edit_bytes)
        )
        edit_cap = EditCapability(
            edit_mode=edit_mode,
            save_modes=tuple(save_modes),
            max_edit_bytes=advertised_max_edit,
            requires_cas=True,
            version_token=snapshot.version_token,
            readonly_reason=readonly_reason if edit_mode == 'none' or not allowed_actions.edit_in_place else None,
        )
        deferred_advertised_max_edit = (
            effective_max_edit_bytes
            if eligible_edit_mode == 'office_session'
            else min(effective_max_edit_bytes, policy.max_edit_bytes)
        )
        deferred_edit_cap = EditCapability(
            edit_mode=eligible_edit_mode,
            save_modes=tuple(eligible_save_modes),
            max_edit_bytes=deferred_advertised_max_edit,
            requires_cas=True,
            version_token=snapshot.version_token,
            readonly_reason=(
                eligible_readonly_reason
                if eligible_edit_mode == 'none' or 'in_place_overwrite' not in eligible_save_modes
                else None
            ),
        )

        if fmt in ('csv', 'tsv') and not sheet_names:
            sheet_names = ('Sheet1',)

        rep = Representation(
            representation_id=rep_id,
            role='derived' if derived_payload is not None else 'source',
            format=fmt,
            mime_type=det.mime_type,
            transport_kind=transport_kind,
            isolation_tier=isolation_tier,
            byte_length=total_byte_len,
            version_token=snapshot.version_token,
            etag=opaque_etag,
            content_digest=scoped_digest,
            truncated=truncated_rep,
            size_limit_bytes=policy.max_file_bytes,
            page_count=page_count,
            sheet_names=sheet_names,
            media_metadata=media_meta,
            closure_digest=closure_digest or None,
            converter_id=converter_id,
            converter_version=converter_ver,
            degraded_reason=degraded_reason or (None if can_preview else (scan_reason if scan_outcome == 'failed' else det.safety_reason)),
        )

        base_api = f'/api/tenant/preview/descriptors/{urlparse.quote(descriptor_id, safe="")}'

        # Backwards-compatible Native Office Structured Patch capability with honest per-destination ceilings (P1-10)
        eligible_office_patch_cap: Optional[Dict[str, Any]] = None
        eligible_save_mode_limits: Dict[str, int] = {}
        office_max_src = min(policy.max_file_bytes, office_patch_limits.max_source_bytes, MAX_OFFICE_CALLBACK_BYTES)
        if (
            fmt in WRITABLE_OFFICE_FORMATS
            and fmt in SUPPORTED_PATCH_OPERATIONS
            and can_preview
            and not is_office_fail_closed_blocked
            and fmt_rule.allow_edit
            and not truncated_rep
            and source.kind != 'share_snapshot'
            and total_byte_len <= office_max_src
        ):
            patch_save_modes: List[str] = []
            if snapshot.immutable_source:
                if (
                    source.kind == 'delivery_revision'
                    and self._delivery_publisher is not None
                    and total_byte_len <= min(office_max_src, DELIVERY_MAX_BYTES)
                    and self._authorize(
                        tenant_id=tenant_id, principal_id=principal_id, action='save_as_new_revision', source=source, app_id=effective_app_id
                    )
                ):
                    patch_save_modes.append('save_as_new_revision')
                    eligible_save_mode_limits['save_as_new_revision'] = min(office_max_src, DELIVERY_MAX_BYTES)
            else:
                if snapshot.supports_in_place_write and self._authorize(
                    tenant_id=tenant_id, principal_id=principal_id, action='edit_in_place', source=source, app_id=effective_app_id
                ):
                    in_place_cap = min(office_max_src, SANDBOX_MAX_EDIT_BYTES) if source.kind == 'sandbox_file' else office_max_src
                    if total_byte_len <= in_place_cap:
                        patch_save_modes.append('in_place_overwrite')
                        eligible_save_mode_limits['in_place_overwrite'] = in_place_cap
                if source.kind == 'sandbox_file' and total_byte_len <= min(office_max_src, SANDBOX_MAX_EDIT_BYTES) and self._authorize(
                    tenant_id=tenant_id, principal_id=principal_id, action='save_as_copy', source=source, app_id=effective_app_id
                ):
                    patch_save_modes.append('save_as_copy')
                    eligible_save_mode_limits['save_as_copy'] = min(office_max_src, SANDBOX_MAX_EDIT_BYTES)
                elif (
                    source.kind in ('cloud_fs', 'object_storage')
                    and policy.allow_external_save_as
                    and self._authorize(
                        tenant_id=tenant_id, principal_id=principal_id, action='save_as_copy', source=source, app_id=effective_app_id
                    )
                    and self._authorize(
                        tenant_id=tenant_id, principal_id=principal_id, action='export', source=source, app_id=effective_app_id
                    )
                ):
                    patch_save_modes.append('save_as_copy')
                    eligible_save_mode_limits['save_as_copy'] = office_max_src
            if patch_save_modes:
                effective_patch_src_cap = max(eligible_save_mode_limits.values())
                eligible_office_patch_cap = {
                    'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
                    'model_url': f'{base_api}/office-edit-model',
                    'patch_url': f'{base_api}/office-patch',
                    'operations': list(SUPPORTED_PATCH_OPERATIONS[fmt]),
                    'save_modes': patch_save_modes,
                    'max_source_bytes': effective_patch_src_cap,
                    'max_patch_bytes': office_patch_limits.max_patch_bytes,
                    'max_operations': office_patch_limits.max_operations,
                    'requires_cas': True,
                    'version_token': snapshot.version_token,
                }

        office_patch_cap: Optional[Dict[str, Any]] = None if is_office_fail_closed_pending else eligible_office_patch_cap
        save_mode_limits: Dict[str, int] = {} if is_office_fail_closed_pending else dict(eligible_save_mode_limits)
        eligible_office_session_url = f'{base_api}/office-session' if (can_preview and has_remote_office_engine and not is_office_fail_closed_blocked) else None
        eligible_presentation_scene_url = (
            f'{base_api}/presentation-scene'
            if (
                fmt == 'pptx'
                and can_preview
                and eligible_can_present
                and allow_fallback_to_pages
                and not snapshot.truncated
                and not is_office_fail_closed_blocked
            )
            else None
        )

        is_windowed_text = det.is_text and can_preview and (truncated_rep or total_byte_len > HARD_MAX_INLINE_BYTES)
        can_text_window = det.is_text and can_preview and (scan_outcome == 'passed' or (fmt == 'json' and scan_reason == 'large-json-structure-unvalidated') or fmt in ('html', 'svg'))
        render_mode = (
            'windowed'
            if (is_windowed_text or supports_page_thumbs)
            else ('stream_only' if fmt in ('video', 'audio') else ('inline' if det.is_text else 'minimal'))
        )
        edit_limits_doc = {
            'max_source_bytes': int(office_patch_cap['max_source_bytes']) if office_patch_cap else int(effective_max_edit_bytes),
            'max_output_bytes': int(office_patch_cap['max_source_bytes']) if office_patch_cap else int(effective_max_edit_bytes),
            'max_uncompressed_bytes': int(office_patch_limits.max_total_uncompressed),
            'max_patch_bytes': int(office_patch_limits.max_patch_bytes),
            'save_mode_limits': save_mode_limits if save_mode_limits else {m: int(effective_max_edit_bytes) for m in save_modes},
        }
        deferred_office_caps: Optional[Dict[str, Any]] = None
        if is_office_fail_closed_pending:
            deferred_office_caps = {
                'edit_capability': deferred_edit_cap.to_dict(),
                'office_patch': eligible_office_patch_cap,
                'office_session_url': eligible_office_session_url,
                'presentation_scene_url': eligible_presentation_scene_url,
                'edit_limits': {
                    'max_source_bytes': int(eligible_office_patch_cap['max_source_bytes']) if eligible_office_patch_cap else int(effective_max_edit_bytes),
                    'max_output_bytes': int(eligible_office_patch_cap['max_source_bytes']) if eligible_office_patch_cap else int(effective_max_edit_bytes),
                    'max_uncompressed_bytes': int(office_patch_limits.max_total_uncompressed),
                    'max_patch_bytes': int(office_patch_limits.max_patch_bytes),
                    'save_mode_limits': (
                        dict(eligible_save_mode_limits)
                        if eligible_save_mode_limits
                        else {m: int(effective_max_edit_bytes) for m in eligible_save_modes}
                    ),
                },
                'allowed_actions_patch': {
                    'edit_in_place': 'in_place_overwrite' in eligible_save_modes,
                    'save_as_new_revision': 'save_as_new_revision' in eligible_save_modes,
                    'save_as_copy': 'save_as_copy' in eligible_save_modes,
                    'present': eligible_can_present,
                },
            }

        descriptor_doc: Dict[str, Any] = {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'descriptor_id': descriptor_id,
            'filename': snapshot.filename,
            'source': snapshot.source.to_dict(),
            'representation': rep.to_dict(),
            'allowed_actions': allowed_actions.to_dict(),
            'edit_capability': edit_cap.to_dict(),
            'inline_text': inline_text,
            'outline': outline,
            'content_url': f'{base_api}/content',
            'download_url': f'{base_api}/content?download=1',
            'pages_url_template': f'{base_api}/pages/{{page}}' if (can_preview and allow_fallback_to_pages and (page_count or fmt in ('pdf', 'docx', 'pptx', 'odt', 'odp'))) else None,
            'sheets_url_template': f'{base_api}/sheets/{{sheet}}' if (can_preview and allow_fallback_to_pages and (sheet_names or fmt in ('xlsx', 'ods', 'csv', 'tsv'))) else None,
            'poster_url': f'{base_api}/poster' if (can_preview and derived_payload and derived_payload.get('poster_png_base64')) else None,
            'presentation_scene_url': None if is_office_fail_closed_pending else eligible_presentation_scene_url,
            'text_window_url': f'{base_api}/text-window' if can_text_window else None,
            'search_url': f'{base_api}/search' if can_text_window else None,
            'edit_source_url': f'{base_api}/edit-source' if (edit_mode != 'none' and edit_mode != 'office_session') else None,
            'storage_backing': 'chunked_store',
            'render_mode': render_mode,
            'digest_kind': 'scoped_content_digest',
            'supports_page_thumbnails': supports_page_thumbs,
            'page_sizes': page_sizes if page_sizes else None,
            'edit_limits': edit_limits_doc,
            'office_engine_provider': office_engine_provider,
            'office_session_url': None if is_office_fail_closed_pending else eligible_office_session_url,
            'office_patch': office_patch_cap,
            'allow_fallback_to_pages': allow_fallback_to_pages,
            'job': job_obj.to_dict() if job_obj else None,
            'policy_version': policy_ver,
            'session_generation': gen,
            'capability_mode': capability_mode,
            'degraded_reason': rep.degraded_reason,
            '_scan_outcome': scan_outcome,
            '_scan_reason': scan_reason,
            '_raw_sha256': final_raw_sha,
            '_source_truncated': bool(snapshot.truncated),
            '_render_pdf_object_id': render_pdf_object_id,
            '_render_pdf_sha256': (derived_payload or {}).get('render_pdf_sha256') or (final_raw_sha if fmt == 'pdf' else None),
            '_pdf_window_size': policy.pdf_render_window_size,
            '_source_seq': snap_seq,
            '_office_fail_closed_pending': bool(is_office_fail_closed_pending),
            '_office_fail_closed_blocked': bool(is_office_fail_closed_blocked),
            '_deferred_office_capabilities': deferred_office_caps,
        }
        # Only emit `structure_validated` on JSON descriptors (P0-01)
        if structure_validated is not None:
            descriptor_doc['structure_validated'] = bool(structure_validated)

        # Encrypt descriptor payload under per-generation key (P0-03) and atomically check + insert (P0-1)
        try:
            desc_aad = f'descriptor|{tenant_id}|{principal_id}|{scope_id}|{gen}|{descriptor_id}'.encode('utf-8')
            desc_sealed = self.keys.seal(
                tenant_id,
                scope_id,
                gen,
                aad=desc_aad,
                plaintext=json.dumps(descriptor_doc, sort_keys=True, separators=(',', ':')).encode('utf-8'),
            )
            inserted = self._insert_descriptor_if_current(
                descriptor_id=descriptor_id,
                tenant_id=tenant_id,
                principal_id=principal_id,
                scope_id=scope_id,
                generation=gen,
                source_key=src_key,
                version_token=snapshot.version_token,
                expected_seq=snap_seq,
                expected_epoch=effective_epoch,
                chunk_object_id=chunk_object_id,
                opaque_etag=opaque_etag,
                desc_sealed=desc_sealed,
                derived_cache_key=derived_cache_key,
                app_id=effective_app_id,
                policy_ver=policy_ver,
                policy_fp=policy_fp,
                conn_version=conn_version,
            )
            if not inserted:
                if pending_async_job is not None:
                    try:
                        self.derived.update_job_state(
                            tenant_id,
                            str(pending_async_job['job_id']),
                            'revoked',
                            error_code='stale-or-erased-before-publish',
                        )
                    except Exception:
                        pass
                if not borrowed_chunk_object:
                    self.derived.invalidate_object_id(
                        tenant_id=tenant_id, scope_id=scope_id, generation=gen, object_id=chunk_object_id
                    )
                raise PreviewForbiddenError('preview-stale-or-erased-before-publish')
        except BaseException:
            if async_sem_acquired:
                async_sem_acquired = False
                self._async_job_sem.release()
            raise

        if pending_async_job is not None:
            owns_sem = async_sem_acquired
            async_sem_acquired = False
            self._spawn_async_conversion_job(
                tenant_id=tenant_id,
                principal_id=principal_id,
                scope_id=scope_id,
                generation=gen,
                src_key=src_key,
                source_version=snapshot.version_token,
                snap_seq=snap_seq,
                policy_ver=policy_ver,
                descriptor_id=descriptor_id,
                descriptor_doc=dict(descriptor_doc),
                job_spec=pending_async_job,
                owns_async_sem=owns_sem,
            )

        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action='preview.resolved',
            source_kind=source.kind,
            source_ref=src_key,
            after_version=snapshot.version_token,
            auth_decision='allowed',
            scan_decision=f'{scan_outcome}:{scan_reason}',
            outcome='ok' if can_preview else 'restricted',
            detail={'format': fmt, 'isolation_tier': isolation_tier, 'descriptor_id': descriptor_id},
        )
        watermark = build_dynamic_watermark(
            policy.watermark,
            surface='workspace',
            tenant_id=tenant_id,
            viewer_principal_id=principal_id,
        )
        return self._public_descriptor(descriptor_doc, watermark=watermark)

    @staticmethod
    def _public_descriptor(
        doc: Mapping[str, Any],
        *,
        watermark: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        out = {k: v for k, v in doc.items() if not str(k).startswith('_')}
        if watermark is not None:
            out['watermark'] = watermark
        else:
            out.pop('watermark', None)
        return out

    # ── Descriptor Lookup & Complete Live Re-Authorization (P0-10 & P2-01) ───

    def _load_authorized_descriptor(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        action: str = 'read',
    ) -> Tuple[sqlite3.Row, Dict[str, Any], PreviewSource]:
        """Load encrypted descriptor & re-verify tenant, principal, generation, live policy, storage & delivery branch."""
        with self._lock:
            row = self._db.execute(
                'SELECT * FROM preview_descriptors WHERE descriptor_id = ?',
                (descriptor_id,),
            ).fetchone()
        # P2-01: Uniform external denial error code hides descriptor existence
        if row is None or row['tenant_id'] != tenant_id or row['principal_id'] != principal_id:
            raise PreviewForbiddenError('preview-descriptor-unavailable')
        if int(row['invalidated']) != 0:
            raise PreviewForbiddenError('preview-descriptor-unavailable')
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        if self.keys.is_erased(tenant_id, scope_id, gen):
            raise PreviewForbiddenError('preview-descriptor-unavailable')

        desc_aad = f'descriptor|{tenant_id}|{principal_id}|{scope_id}|{gen}|{descriptor_id}'.encode('utf-8')
        try:
            plain = self.keys.unseal(tenant_id, scope_id, gen, aad=desc_aad, ciphertext=bytes(row['descriptor_sealed']))
            doc = json.loads(plain.decode('utf-8'))
        except Exception as exc:
            raise PreviewForbiddenError('preview-descriptor-unavailable') from exc

        source = PreviewSource.from_payload(doc['source'])
        app_id = row['app_id']

        # Re-check live action authorization
        self._require_auth(
            tenant_id=tenant_id, principal_id=principal_id, action=action, source=source, app_id=app_id
        )

        # Re-check live policy fingerprint (NEW-P0-02: fail closed if stored fingerprint is empty or mismatched)
        _, live_src, live_policy_ver, live_t_rec, live_a_rec = self.governance.resolve_effective_policy(
            tenant_id, app_id=app_id
        )
        live_fp = self._build_policy_fingerprint(live_src, live_t_rec, live_a_rec)
        stored_fp = str(row['policy_fingerprint'] or '')
        if live_policy_ver != int(row['policy_version']) or not stored_fp or live_fp != stored_fp:
            raise PreviewForbiddenError('preview-policy-changed-re-resolve-required')

        # Re-check external storage connection is still active/draining and unchanged in security config
        if source.kind in ('object_storage', 'cloud_fs'):
            conn = self.governance.get_connection(tenant_id, source.connection_id or '')
            if not conn.can_read():
                raise PreviewForbiddenError('preview-storage-connection-revoked')
            if int(row['connection_version'] or 0) != int(conn.version):
                raise PreviewForbiddenError('preview-storage-connection-changed-re-resolve-required')

        # Re-check delivery revision is still live & on active branch
        if source.kind == 'delivery_revision' and self._delivery_validator is not None:
            try:
                active = self._delivery_validator(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    session_id=source.session_id,
                    revision_id=source.revision_id,
                )
            except Exception as exc:
                raise PreviewForbiddenError('preview-delivery-no-longer-active') from exc
            if not active:
                raise PreviewForbiddenError('preview-delivery-no-longer-active')

        return row, doc, source

    def get_descriptor(self, *, tenant_id: str, principal_id: str, descriptor_id: str) -> Dict[str, Any]:
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='read'
        )
        live_policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=row['app_id'])
        watermark = build_dynamic_watermark(
            live_policy.watermark,
            surface='workspace',
            tenant_id=tenant_id,
            viewer_principal_id=principal_id,
        )
        return self._public_descriptor(doc, watermark=watermark)

    # ── Encrypted BP03R2 Document Annotations (Workspace Only) ───────────────

    def _resolve_annotation_target(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
    ) -> Tuple[Any, Dict[str, Any], PreviewSource]:
        row, doc, source = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='read'
        )
        scope_id = str(row['scope_id'])
        if source.kind == 'share_snapshot' or scope_id.startswith('share:'):
            raise PreviewForbiddenError('annotations-not-allowed-on-share')
        return row, doc, source

    def list_annotations(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
    ) -> Dict[str, Any]:
        row, _, _ = self._resolve_annotation_target(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id
        )
        items = self.annotations.list_annotations(
            tenant_id=tenant_id,
            scope_id=str(row['scope_id']),
            generation=int(row['session_generation']),
            source_key=str(row['source_key']),
            version_token=str(row['source_version_token']),
        )
        open_count = sum(1 for it in items if it.get('state') == 'open')
        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'descriptor_id': descriptor_id,
            'version_token': str(row['source_version_token']),
            'open_count': open_count,
            'items': items,
        }

    def create_annotation(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise PreviewContractError('annotation-payload-must-be-object')
        row, _, _ = self._resolve_annotation_target(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id
        )
        return self.annotations.create_annotation(
            tenant_id=tenant_id,
            scope_id=str(row['scope_id']),
            generation=int(row['session_generation']),
            descriptor_id=descriptor_id,
            source_key=str(row['source_key']),
            version_token=str(row['source_version_token']),
            author_principal_id=principal_id,
            anchor_kind=payload.get('anchor_kind', 'document'),
            anchor=payload.get('anchor'),
            body=payload.get('body'),
        )

    def patch_annotation(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        annotation_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise PreviewContractError('annotation-payload-must-be-object')
        row, _, _ = self._resolve_annotation_target(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id
        )
        return self.annotations.patch_annotation(
            tenant_id=tenant_id,
            scope_id=str(row['scope_id']),
            generation=int(row['session_generation']),
            descriptor_id=descriptor_id,
            source_key=str(row['source_key']),
            version_token=str(row['source_version_token']),
            annotation_id=annotation_id,
            caller_principal_id=principal_id,
            expected_version=payload.get('expected_version'),
            new_body=payload.get('body'),
            new_state=payload.get('state'),
            has_body=('body' in payload),
            has_state=('state' in payload),
        )

    def delete_annotation(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        annotation_id: str,
        expected_version: Optional[Any] = None,
        is_admin: bool = False,
    ) -> Dict[str, Any]:
        row, _, _ = self._resolve_annotation_target(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id
        )
        return self.annotations.delete_annotation(
            tenant_id=tenant_id,
            scope_id=str(row['scope_id']),
            generation=int(row['session_generation']),
            descriptor_id=descriptor_id,
            source_key=str(row['source_key']),
            version_token=str(row['source_version_token']),
            annotation_id=annotation_id,
            caller_principal_id=principal_id,
            is_admin=is_admin,
            expected_version=expected_version,
        )

    def get_job(self, *, tenant_id: str, principal_id: str, job_id: str) -> Dict[str, Any]:
        job = self.derived.get_job(tenant_id, job_id)
        if job is None:
            raise PreviewNotFoundError('preview-job-not-found')
        self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=job.descriptor_id, action='read'
        )
        return job.to_dict()

    def _spawn_async_conversion_job(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        scope_id: str,
        generation: int,
        src_key: str,
        source_version: str,
        snap_seq: int,
        policy_ver: int,
        descriptor_id: str,
        descriptor_doc: Dict[str, Any],
        job_spec: Mapping[str, Any],
        owns_async_sem: bool = False,
    ) -> None:
        job_id = str(job_spec['job_id'])
        cache_key = str(job_spec['cache_key'])
        mode = str(job_spec.get('mode') or 'inline')
        src_obj: PreviewSource = job_spec['source']
        app_id = job_spec.get('app_id')
        expected_policy_fp = str(job_spec.get('policy_fp') or '')
        expected_conn_ver = int(job_spec.get('conn_version') or 0)
        expected_epoch = int(job_spec.get('source_epoch') or 0)
        office_cfg = job_spec.get('office_cfg')

        def _reauthorize_async_job(cancel_event: Optional[threading.Event] = None) -> Tuple[bool, str]:
            # Fail closed if service/store is closed, cancelled, lease expired, or job row is missing/revoked
            if self._closing or getattr(self.derived, '_closed', False) or getattr(self.keys, '_closed', False):
                return False, 'service-closed'
            if cancel_event is not None and cancel_event.is_set():
                return False, 'job-cancelled-or-erased'
            try:
                jrec = self.derived.get_job_record(tenant_id, job_id)
            except sqlite3.ProgrammingError:
                return False, 'service-closed'
            if jrec is None or jrec['state'] in ('cancelled', 'revoked', 'completed', 'failed'):
                return False, 'job-cancelled-or-missing'
            lease_u = float(jrec.get('lease_until') or 0.0)
            if lease_u > 0.0 and lease_u <= time.time():
                return False, 'job-lease-expired'
            if self.keys.is_erased(tenant_id, scope_id, generation):
                return False, 'session-erased'
            if not self._is_source_version_current(
                tenant_id, scope_id, src_key, source_version, generation,
                expected_seq=snap_seq,
                expected_epoch=expected_epoch if expected_epoch > 0 else None,
            ):
                return False, 'stale-or-epoch-changed'
            # Live re-authorization of read + render + convert (always outside DB/store lock: P1-4)
            for act in ('read', 'render', 'convert'):
                if not self._authorize(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    action=act,
                    source=src_obj,
                    app_id=app_id,
                ):
                    return False, f'auth-revoked:{act}'
            # Live policy fingerprint check
            _, live_src, live_ver, live_t, live_a = self.governance.resolve_effective_policy(
                tenant_id, app_id=app_id
            )
            live_fp = self._build_policy_fingerprint(live_src, live_t, live_a)
            if live_ver != policy_ver or (expected_policy_fp and live_fp != expected_policy_fp):
                return False, 'policy-changed'
            # External storage connection liveness & version check
            if src_obj.kind in ('object_storage', 'cloud_fs'):
                try:
                    conn = self.governance.get_connection(tenant_id, src_obj.connection_id or '')
                except Exception:
                    return False, 'storage-connection-unavailable'
                if not conn.can_read() or int(conn.version) != expected_conn_ver:
                    return False, 'storage-connection-changed'
            # Delivery branch / eligibility re-check
            if src_obj.kind == 'delivery_revision' and self._delivery_validator is not None:
                try:
                    active = self._delivery_validator(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=src_obj.session_id,
                        revision_id=src_obj.revision_id,
                    )
                except Exception:
                    return False, 'delivery-validation-inconclusive'
                if not active:
                    return False, 'delivery-no-longer-active'
            return True, ''

        def _build_updated_descriptor_doc(
            *,
            conv_res: Mapping[str, Any],
            job_state: str,
            job_error: Optional[str],
            now_ts: float,
            render_pdf_obj_id: Optional[str] = None,
            render_pdf_sha: Optional[str] = None,
            fail_closed_reason: Optional[str] = None,
        ) -> Dict[str, Any]:
            updated_doc = dict(descriptor_doc)
            rep_d = dict(updated_doc['representation'])
            if fail_closed_reason:
                # P1-11: Revoke ALL render AND edit capabilities on fail_closed failure!
                actions_d = dict(updated_doc['allowed_actions'])
                actions_d['render'] = False
                actions_d['convert'] = False
                actions_d['edit_in_place'] = False
                actions_d['save_as_new_revision'] = False
                actions_d['save_as_copy'] = False
                actions_d['present'] = False
                updated_doc['allowed_actions'] = actions_d
                edit_d = dict(updated_doc.get('edit_capability') or {})
                edit_d['edit_mode'] = 'none'
                edit_d['save_modes'] = []
                edit_d['readonly_reason'] = fail_closed_reason
                updated_doc['edit_capability'] = edit_d
                updated_doc['office_patch'] = None
                updated_doc['office_session_url'] = None
                updated_doc['edit_source_url'] = None
                updated_doc['_office_fail_closed_pending'] = False
                updated_doc['_office_fail_closed_blocked'] = True
                updated_doc.pop('_deferred_office_capabilities', None)
                rep_d['degraded_reason'] = fail_closed_reason
                updated_doc['degraded_reason'] = fail_closed_reason
                updated_doc['pages_url_template'] = None
                updated_doc['sheets_url_template'] = None
                updated_doc['presentation_scene_url'] = None
            elif job_state in ('failed', 'revoked', 'cancelled'):
                updated_doc.pop('_deferred_office_capabilities', None)
                if job_error:
                    rep_d['degraded_reason'] = job_error
                    updated_doc['degraded_reason'] = job_error
            else:
                updated_doc['_office_fail_closed_pending'] = False
                updated_doc['_office_fail_closed_blocked'] = False
                # P1-11: Restore deferred Office edit/patch/session capabilities upon verified `completed` commit!
                deferred = updated_doc.pop('_deferred_office_capabilities', None)
                if isinstance(deferred, Mapping):
                    mode_action = {
                        'in_place_overwrite': 'edit_in_place',
                        'save_as_new_revision': 'save_as_new_revision',
                        'save_as_copy': 'save_as_copy',
                    }
                    # Re-filter deferred save modes against live authorization before restoring!
                    d_edit = dict(deferred.get('edit_capability') or {})
                    live_save_modes = [
                        m for m in (d_edit.get('save_modes') or ())
                        if m in mode_action and self._authorize(
                            tenant_id=tenant_id, principal_id=principal_id, action=mode_action[m], source=src_obj, app_id=app_id
                        )
                    ]
                    d_edit['save_modes'] = live_save_modes
                    if not live_save_modes:
                        d_edit['edit_mode'] = 'none'
                    updated_doc['edit_capability'] = d_edit
                    d_patch = deferred.get('office_patch')
                    if isinstance(d_patch, Mapping):
                        p_copy = dict(d_patch)
                        live_patch_modes = [
                            m for m in (p_copy.get('save_modes') or ())
                            if m in mode_action and self._authorize(
                                tenant_id=tenant_id, principal_id=principal_id, action=mode_action[m], source=src_obj, app_id=app_id
                            )
                        ]
                        if live_patch_modes:
                            p_copy['save_modes'] = live_patch_modes
                            updated_doc['office_patch'] = p_copy
                        else:
                            updated_doc['office_patch'] = None
                    if deferred.get('office_session_url') is not None:
                        updated_doc['office_session_url'] = deferred['office_session_url']
                    if deferred.get('presentation_scene_url') is not None:
                        updated_doc['presentation_scene_url'] = deferred['presentation_scene_url']
                    if isinstance(deferred.get('edit_limits'), Mapping):
                        updated_doc['edit_limits'] = dict(deferred['edit_limits'])
                    a_patch = deferred.get('allowed_actions_patch')
                    if isinstance(a_patch, Mapping):
                        actions_d = dict(updated_doc['allowed_actions'])
                        actions_d['edit_in_place'] = bool(a_patch.get('edit_in_place')) and ('in_place_overwrite' in live_save_modes)
                        actions_d['save_as_new_revision'] = bool(a_patch.get('save_as_new_revision')) and ('save_as_new_revision' in live_save_modes)
                        actions_d['save_as_copy'] = bool(a_patch.get('save_as_copy')) and ('save_as_copy' in live_save_modes)
                        actions_d['present'] = bool(a_patch.get('present'))
                        updated_doc['allowed_actions'] = actions_d
                rep_d['role'] = 'derived'
                if conv_res.get('converter_id'):
                    rep_d['converter_id'] = conv_res['converter_id']
                if conv_res.get('converter_version'):
                    rep_d['converter_version'] = conv_res['converter_version']
                if isinstance(conv_res.get('page_count'), int):
                    rep_d['page_count'] = min(int(conv_res['page_count']), int(job_spec['max_pages']), HARD_MAX_PAGES)
                if isinstance(conv_res.get('page_sizes'), list):
                    updated_doc['page_sizes'] = list(conv_res['page_sizes'])
                if isinstance(conv_res.get('sheet_names'), list):
                    rep_d['sheet_names'] = [str(s) for s in conv_res['sheet_names']]
                if isinstance(conv_res.get('media_metadata'), dict):
                    mm = dict(rep_d.get('media_metadata') or {})
                    mm.update(conv_res['media_metadata'])
                    rep_d['media_metadata'] = mm
                if isinstance(conv_res.get('outline'), list):
                    updated_doc['outline'] = list(conv_res['outline'])
                if conv_res.get('poster_png_base64'):
                    base_api = f'/api/tenant/preview/descriptors/{urlparse.quote(descriptor_id, safe="")}'
                    updated_doc['poster_url'] = f'{base_api}/poster'
                if render_pdf_obj_id:
                    updated_doc['_render_pdf_object_id'] = render_pdf_obj_id
                    updated_doc['_render_pdf_sha256'] = render_pdf_sha
                    updated_doc['supports_page_thumbnails'] = True
                    updated_doc['render_mode'] = 'windowed'
                if conv_res.get('capability_mode'):
                    updated_doc['capability_mode'] = str(conv_res['capability_mode'])
                if conv_res.get('degraded_reason'):
                    rep_d['degraded_reason'] = str(conv_res['degraded_reason'])
                    updated_doc['degraded_reason'] = str(conv_res['degraded_reason'])
            updated_doc['representation'] = rep_d
            prev_job_d = dict(updated_doc.get('job') or {})
            prev_job_d['state'] = job_state
            prev_job_d['updated_at'] = now_ts
            prev_job_d['error_code'] = job_error
            updated_doc['job'] = prev_job_d
            return updated_doc

        def _commit_async_terminal_state(
            *,
            cancel_event: threading.Event,
            store_derived: bool,
            conv_res: Mapping[str, Any],
            target_job_state: str,
            job_error: Optional[str] = None,
            render_pdf_obj_id: Optional[str] = None,
            render_pdf_sha: Optional[str] = None,
            fail_closed_reason: Optional[str] = None,
        ) -> Tuple[bool, str]:
            """P1-4 & P1-10: Commit derived_cache + preview_descriptors + preview_jobs atomically under unified lock.

            Runs all external re-authorization and AEAD sealing BEFORE acquiring `self._lock`, then checks
            only pure in-DB invariants inside the lock (single ACID tx on PG, locked descriptor-first commit on SQLite).
            Never leaves `preview_jobs` in `completed` if descriptor update fails or returns rowcount == 0.
            """
            ok_pre, pre_deny = _reauthorize_async_job(cancel_event)
            if not ok_pre:
                return False, pre_deny

            now_ts = time.time()
            updated_doc = _build_updated_descriptor_doc(
                conv_res=conv_res,
                job_state=target_job_state,
                job_error=job_error,
                now_ts=now_ts,
                render_pdf_obj_id=render_pdf_obj_id,
                render_pdf_sha=render_pdf_sha,
                fail_closed_reason=fail_closed_reason,
            )
            desc_aad = f'descriptor|{tenant_id}|{principal_id}|{scope_id}|{generation}|{descriptor_id}'.encode('utf-8')
            try:
                desc_sealed = self.keys.seal(
                    tenant_id,
                    scope_id,
                    generation,
                    aad=desc_aad,
                    plaintext=json.dumps(updated_doc, sort_keys=True, separators=(',', ':')).encode('utf-8'),
                )
                derived_sealed: Optional[bytes] = None
                if store_derived:
                    d_aad = f'derived|{tenant_id}|{scope_id}|{generation}|{cache_key}'.encode('utf-8')
                    derived_sealed = self.keys.seal(
                        tenant_id,
                        scope_id,
                        generation,
                        aad=d_aad,
                        plaintext=json.dumps(dict(conv_res), sort_keys=True, separators=(',', ':')).encode('utf-8'),
                    )
            except Exception as exc:
                return False, f'descriptor-seal-failed:{str(exc)[:80]}'

            with self._lock:
                if self._closing or getattr(self.derived, '_closed', False) or getattr(self.keys, '_closed', False):
                    return False, 'service-closed'
                if cancel_event.is_set() or self.keys.is_erased(tenant_id, scope_id, generation):
                    return False, 'session-erased'
                if self._pg_conn is not None:
                    self._db.execute('BEGIN IMMEDIATE')
                    try:
                        acquire_preview_advisory_locks(
                            self._db,
                            [
                                ('scope', (tenant_id, scope_id)),
                                ('source', (tenant_id, scope_id, src_key)),
                                ('job', (tenant_id, job_id)),
                            ],
                            is_pg=True,
                        )
                        if self.keys.is_erased(tenant_id, scope_id, generation):
                            self._db.rollback()
                            return False, 'session-erased'
                        jrow = self._db.execute(
                            'SELECT state, lease_until FROM preview_jobs WHERE tenant_id = ? AND job_id = ?',
                            (tenant_id, job_id),
                        ).fetchone()
                        if jrow is None or str(jrow['state']) in ('cancelled', 'revoked', 'completed', 'failed'):
                            self._db.rollback()
                            return False, 'job-cancelled-or-missing'
                        if float(jrow['lease_until'] or 0.0) > 0.0 and float(jrow['lease_until']) <= now_ts:
                            self._db.rollback()
                            return False, 'job-lease-expired'
                        svrow = self._db.execute(
                            'SELECT version_token, seq, source_epoch FROM source_versions WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                            (tenant_id, scope_id, src_key),
                        ).fetchone()
                        if (
                            svrow is None
                            or str(svrow['version_token']) != source_version
                            or int(svrow['seq']) != int(snap_seq)
                            or (expected_epoch > 0 and int(svrow['source_epoch']) != int(expected_epoch))
                        ):
                            self._db.rollback()
                            return False, 'stale-or-epoch-changed'
                        if store_derived and derived_sealed is not None:
                            self._db.execute(
                                """
                                INSERT INTO derived_cache (
                                    cache_key, tenant_id, scope_id, generation, source_key,
                                    source_version_token, payload_sealed, invalidated, created_at
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                                ON CONFLICT (cache_key) DO UPDATE SET
                                    tenant_id = excluded.tenant_id,
                                    scope_id = excluded.scope_id,
                                    generation = excluded.generation,
                                    source_key = excluded.source_key,
                                    source_version_token = excluded.source_version_token,
                                    payload_sealed = excluded.payload_sealed,
                                    invalidated = 0,
                                    created_at = excluded.created_at
                                """,
                                (cache_key, tenant_id, scope_id, generation, src_key, source_version, derived_sealed, now_ts),
                            )
                        dcur = self._db.execute(
                            'UPDATE preview_descriptors SET descriptor_sealed = ? WHERE descriptor_id = ? AND tenant_id = ? AND invalidated = 0',
                            (desc_sealed, descriptor_id, tenant_id),
                        )
                        if dcur.rowcount != 1:
                            self._db.rollback()
                            return False, 'descriptor-unavailable-or-invalidated'
                        jcur = self._db.execute(
                            """
                            UPDATE preview_jobs SET state = ?, error_code = ?, updated_at = ?
                            WHERE tenant_id = ? AND job_id = ? AND state NOT IN ('cancelled', 'revoked')
                            """,
                            (target_job_state, job_error, now_ts, tenant_id, job_id),
                        )
                        if jcur.rowcount != 1:
                            self._db.rollback()
                            return False, 'job-cancelled-or-missing'
                        self._db.commit()
                        return True, ''
                    except BaseException as exc:
                        if self._db.in_transaction:
                            self._db.rollback()
                        return False, f'descriptor-commit-error:{str(exc)[:80]}'
                else:
                    # SQLite: single shared `self._lock` prevents any concurrent reader/writer/erasure interleaving;
                    # P1-10: verify job + version + descriptor first, commit `derived_cache` FIRST (before
                    # updating `preview_descriptors` to `completed`), then update `preview_descriptors` & `preview_jobs`!
                    jrow = self.derived._conn.execute(
                        'SELECT state, lease_until FROM preview_jobs WHERE tenant_id = ? AND job_id = ?',
                        (tenant_id, job_id),
                    ).fetchone()
                    if jrow is None or str(jrow['state']) in ('cancelled', 'revoked', 'completed', 'failed'):
                        return False, 'job-cancelled-or-missing'
                    if float(jrow['lease_until'] or 0.0) > 0.0 and float(jrow['lease_until']) <= now_ts:
                        return False, 'job-lease-expired'
                    svrow = self._db.execute(
                        'SELECT version_token, seq, source_epoch FROM source_versions WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                        (tenant_id, scope_id, src_key),
                    ).fetchone()
                    if (
                        svrow is None
                        or str(svrow['version_token']) != source_version
                        or int(svrow['seq']) != int(snap_seq)
                        or (expected_epoch > 0 and int(svrow['source_epoch']) != int(expected_epoch))
                    ):
                        return False, 'stale-or-epoch-changed'
                    drow = self._db.execute(
                        'SELECT invalidated FROM preview_descriptors WHERE descriptor_id = ? AND tenant_id = ?',
                        (descriptor_id, tenant_id),
                    ).fetchone()
                    if drow is None or int(drow['invalidated']) != 0:
                        return False, 'descriptor-unavailable-or-invalidated'
                    try:
                        if store_derived:
                            stored = self.derived.put_derived_payload(
                                cache_key=cache_key,
                                tenant_id=tenant_id,
                                scope_id=scope_id,
                                generation=generation,
                                source_key=src_key,
                                source_version_token=source_version,
                                payload=conv_res,
                            )
                            if not stored:
                                return False, 'derived-cache-commit-rejected'
                    except Exception as exc:
                        return False, f'derived-cache-commit-error:{str(exc)[:80]}'
                    try:
                        with self._db:
                            dcur = self._db.execute(
                                'UPDATE preview_descriptors SET descriptor_sealed = ? WHERE descriptor_id = ? AND tenant_id = ? AND invalidated = 0',
                                (desc_sealed, descriptor_id, tenant_id),
                            )
                        if dcur.rowcount != 1:
                            if store_derived:
                                try:
                                    with self.derived._conn:
                                        self.derived._conn.execute(
                                            'UPDATE derived_cache SET invalidated = 1 WHERE cache_key = ?',
                                            (cache_key,),
                                        )
                                except Exception:
                                    pass
                            return False, 'descriptor-unavailable-or-invalidated'
                        with self.derived._conn:
                            jcur = self.derived._conn.execute(
                                """
                                UPDATE preview_jobs SET state = ?, error_code = ?, updated_at = ?
                                WHERE tenant_id = ? AND job_id = ? AND state NOT IN ('cancelled', 'revoked')
                                """,
                                (target_job_state, job_error, now_ts, tenant_id, job_id),
                            )
                            if jcur.rowcount != 1:
                                raise RuntimeError('job-cancelled-or-missing')
                        return True, ''
                    except Exception as exc:
                        return False, f'descriptor-commit-error:{str(exc)[:80]}'

        def _worker_run() -> None:
            try:
                with self._track_plaintext_work(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=generation,
                    kind='async_job',
                    job_id=job_id,
                ) as job_ctx:
                    cancel_ev: threading.Event = job_ctx['cancel_event']
                    # Phase 1: Re-authorize BEFORE worker dispatch!
                    ok_dispatch, deny_reason = _reauthorize_async_job(cancel_ev)
                    if not ok_dispatch:
                        if deny_reason != 'service-closed':
                            try:
                                self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code=deny_reason)
                            except sqlite3.ProgrammingError:
                                pass
                        return
                    try:
                        self.derived.update_job_state(tenant_id, job_id, 'running', lease_until=time.time() + 120.0)
                    except sqlite3.ProgrammingError:
                        return

                    fmt = str(job_spec['fmt'])
                    conv_res: Dict[str, Any] = {'ok': False, 'error': 'conversion-failed'}
                    new_pdf_obj_id: Optional[str] = None
                    new_pdf_sha: Optional[str] = None

                    try:
                        if mode == 'streamed_probe':
                            ptmp = Path(tempfile.mkdtemp(prefix='veronica_async_probe_'))
                            os.chmod(ptmp, 0o700)
                            job_ctx['register_temp_dir'](ptmp)
                            try:
                                tmp_src = ptmp / f'input.{fmt}'
                                self.derived.stream_verified_to_file(
                                    tenant_id=tenant_id, scope_id=scope_id, generation=generation,
                                    object_id=str(job_spec['chunk_object_id']), dest_path=tmp_src,
                                    max_bytes=int(job_spec['max_file_bytes']),
                                )
                                # P1-9: Re-authorize IMMEDIATELY BEFORE worker dispatch!
                                ok_pre_probe, deny_pre_probe = _reauthorize_async_job(cancel_ev)
                                if not ok_pre_probe:
                                    if deny_pre_probe != 'service-closed':
                                        self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code=deny_pre_probe)
                                    return
                                if isinstance(self.worker, RemotePreviewWorkerClient):
                                    conv_res = self.worker.probe_file(
                                        tenant_id=tenant_id, job_id=job_id, attempt=1, policy_version=policy_ver,
                                        filename=str(job_spec['filename']), file_path=tmp_src, detected_format=fmt,
                                        input_sha256=str(job_spec['raw_sha256']),
                                        scope_id=scope_id, session_generation=generation,
                                    )
                                else:
                                    conv_res = self.worker.probe_file(
                                        tenant_id=tenant_id, job_id=job_id, attempt=1,
                                        filename=str(job_spec['filename']), file_path=tmp_src, detected_format=fmt,
                                    )
                                if conv_res.get('ok') and fmt == 'pdf' and int(conv_res.get('page_count') or 0) > 0:
                                    new_pdf_obj_id = str(job_spec['chunk_object_id'])
                                    new_pdf_sha = str(job_spec['raw_sha256'])
                                    conv_res['render_pdf_object_id'] = new_pdf_obj_id
                                    conv_res['render_pdf_sha256'] = new_pdf_sha
                            finally:
                                job_ctx['cleanup_temp_dir'](ptmp)
                        elif mode == 'streamed_office_pdf':
                            otmp = Path(tempfile.mkdtemp(prefix='veronica_async_lo2pdf_'))
                            os.chmod(otmp, 0o700)
                            job_ctx['register_temp_dir'](otmp)
                            try:
                                tmp_office = otmp / f'input.{fmt}'
                                tmp_pdf = otmp / 'normalized.pdf'
                                self.derived.stream_verified_to_file(
                                    tenant_id=tenant_id, scope_id=scope_id, generation=generation,
                                    object_id=str(job_spec['chunk_object_id']), dest_path=tmp_office,
                                    max_bytes=int(job_spec['max_file_bytes']),
                                )
                                # P1-9: Re-authorize IMMEDIATELY BEFORE first worker dispatch (Office -> PDF)!
                                ok_pre_conv, deny_pre_conv = _reauthorize_async_job(cancel_ev)
                                if not ok_pre_conv:
                                    if deny_pre_conv != 'service-closed':
                                        self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code=deny_pre_conv)
                                    return
                                if isinstance(self.worker, RemotePreviewWorkerClient):
                                    conv_ok, _, conv_err = self.worker.convert_to_pdf_file(
                                        tenant_id=tenant_id, job_id=job_id, attempt=1, policy_version=policy_ver,
                                        detected_format=fmt, input_sha256=str(job_spec['raw_sha256']),
                                        src_path=tmp_office, dest_pdf=tmp_pdf,
                                        scope_id=scope_id, session_generation=generation,
                                    )
                                else:
                                    conv_ok, conv_err = self.worker.convert_office_to_pdf_file(
                                        tenant_id=tenant_id, job_id=job_id, attempt=1,
                                        src_path=tmp_office, ext=fmt, dest_pdf=tmp_pdf,
                                    )
                                if not conv_ok or not tmp_pdf.is_file():
                                    conv_res = {'ok': False, 'error': conv_err or 'libreoffice-unavailable'}
                                else:
                                    pdf_scanner = StreamingContentScanner('pdf', subject=f"{job_spec.get('subject_tag', '')}|converted-pdf")

                                    def _pdf_chunks() -> Iterator[bytes]:
                                        with open(tmp_pdf, 'rb') as fp:
                                            while True:
                                                b = fp.read(256 * 1024)
                                                if not b:
                                                    break
                                                yield b

                                    pdf_size = int(os.path.getsize(tmp_pdf))

                                    def _fin_pdf(actual_len: int, _sha: str) -> Dict[str, Any]:
                                        so, sr, cl, _ = pdf_scanner.finalize(expected_bytes=actual_len)
                                        return {'scan_outcome': so, 'scan_reason': sr, 'closure_digest': cl}

                                    pdf_obj = self.derived.put_chunked_stream(
                                        tenant_id=tenant_id, scope_id=scope_id, generation=generation,
                                        object_key=f'{src_key}:normalized_pdf',
                                        chunks=_pdf_chunks(), max_bytes=int(job_spec['max_file_bytes']),
                                        expected_total_bytes=pdf_size,
                                        metadata={'format': 'pdf', 'mime_type': 'application/pdf', 'source_version': source_version},
                                        on_chunk_plaintext=pdf_scanner.feed,
                                        finalize_check=_fin_pdf,
                                    )
                                    new_pdf_obj_id = str(pdf_obj['object_id'])
                                    new_pdf_sha = str(pdf_obj['total_sha256'])
                                    if str(pdf_obj['metadata'].get('scan_outcome') or 'unresolved') == 'failed':
                                        self.derived.invalidate_object_id(
                                            tenant_id=tenant_id, scope_id=scope_id, generation=generation, object_id=new_pdf_obj_id
                                        )
                                        new_pdf_obj_id = None
                                        conv_res = {'ok': False, 'error': 'converted-pdf-bp03r3-failed'}
                                    else:
                                        # P1-9: Re-authorize IMMEDIATELY BEFORE second worker dispatch (PDF probe_file)!
                                        ok_pre_probe2, deny_pre_probe2 = _reauthorize_async_job(cancel_ev)
                                        if not ok_pre_probe2:
                                            self.derived.invalidate_object_id(
                                                tenant_id=tenant_id, scope_id=scope_id, generation=generation, object_id=new_pdf_obj_id
                                            )
                                            new_pdf_obj_id = None
                                            if deny_pre_probe2 != 'service-closed':
                                                self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code=deny_pre_probe2)
                                            return
                                        if isinstance(self.worker, RemotePreviewWorkerClient):
                                            probe_res = self.worker.probe_file(
                                                tenant_id=tenant_id, job_id=job_id, attempt=1, policy_version=policy_ver,
                                                filename=f"{job_spec['filename']}.pdf", file_path=tmp_pdf, detected_format='pdf',
                                                input_sha256=new_pdf_sha,
                                                scope_id=scope_id, session_generation=generation,
                                            )
                                        else:
                                            probe_res = self.worker.probe_file(
                                                tenant_id=tenant_id, job_id=job_id, attempt=1,
                                                filename=f"{job_spec['filename']}.pdf", file_path=tmp_pdf, detected_format='pdf',
                                            )
                                        if probe_res.get('ok') and int(probe_res.get('page_count') or 0) > 0:
                                            probe_res['render_pdf_object_id'] = new_pdf_obj_id
                                            probe_res['render_pdf_sha256'] = new_pdf_sha
                                            probe_res['converter_id'] = 'isolated-libreoffice-windowed'
                                            conv_res = probe_res
                                        else:
                                            conv_res = {'ok': False, 'error': str(probe_res.get('error') or 'office-pdf-probe-failed')}
                            finally:
                                job_ctx['cleanup_temp_dir'](otmp)
                        else:
                            # P1-9: Re-authorize IMMEDIATELY BEFORE inline worker dispatch!
                            ok_pre_inline, deny_pre_inline = _reauthorize_async_job(cancel_ev)
                            if not ok_pre_inline:
                                if deny_pre_inline != 'service-closed':
                                    self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code=deny_pre_inline)
                                return
                            if isinstance(self.worker, RemotePreviewWorkerClient):
                                conv_res = self.worker.probe_and_convert(
                                    tenant_id=tenant_id,
                                    session_id=scope_id,
                                    job_id=job_id,
                                    attempt=1,
                                    source_version=source_version,
                                    policy_version=policy_ver,
                                    filename=str(job_spec['filename']),
                                    data=bytes(job_spec['raw']),
                                    detected_format=fmt,
                                    max_pages=int(job_spec['max_pages']),
                                    session_generation=generation,
                                )
                            else:
                                conv_res = self.worker.probe_and_convert(
                                    tenant_id=tenant_id,
                                    session_id=str(job_spec['session_id']),
                                    job_id=job_id,
                                    attempt=1,
                                    source_version=source_version,
                                    policy_version=policy_ver,
                                    filename=str(job_spec['filename']),
                                    data=bytes(job_spec['raw']),
                                    detected_format=fmt,
                                    max_pages=int(job_spec['max_pages']),
                                )
                    except Exception as exc:
                        if new_pdf_obj_id and mode == 'streamed_office_pdf':
                            try:
                                self.derived.invalidate_object_id(
                                    tenant_id=tenant_id, scope_id=scope_id, generation=generation, object_id=new_pdf_obj_id
                                )
                            except Exception:
                                pass
                        err_code = str(exc)[:120]
                        if (
                            fmt in OFFICE_FORMATS
                            and office_cfg is not None
                            and office_cfg.provider == 'raster_worker'
                            and office_cfg.fallback_policy == 'fail_closed'
                        ):
                            ok_fc, fc_err = _commit_async_terminal_state(
                                cancel_event=cancel_ev,
                                store_derived=False,
                                conv_res={},
                                target_job_state='failed',
                                job_error=err_code,
                                fail_closed_reason='office-raster-worker-unavailable-fail-closed',
                            )
                            if not ok_fc and fc_err != 'service-closed':
                                try:
                                    self.derived.update_job_state(tenant_id, job_id, 'failed', error_code=err_code)
                                except Exception:
                                    pass
                        else:
                            try:
                                self.derived.update_job_state(tenant_id, job_id, 'failed', error_code=err_code)
                            except Exception:
                                pass
                        return

                    # Phase 2: Atomic commit (re-auth + derived_cache + descriptor update + job terminal state)
                    if not conv_res.get('ok'):
                        if new_pdf_obj_id and mode == 'streamed_office_pdf':
                            try:
                                self.derived.invalidate_object_id(
                                    tenant_id=tenant_id, scope_id=scope_id, generation=generation, object_id=new_pdf_obj_id
                                )
                            except Exception:
                                pass
                        err_code = str(conv_res.get('error') or 'conversion-failed')[:120]
                        is_office_fc = (
                            fmt in OFFICE_FORMATS
                            and office_cfg is not None
                            and office_cfg.provider == 'raster_worker'
                            and office_cfg.fallback_policy == 'fail_closed'
                        )
                        if is_office_fc:
                            ok_fc, fc_err = _commit_async_terminal_state(
                                cancel_event=cancel_ev,
                                store_derived=False,
                                conv_res={},
                                target_job_state='failed',
                                job_error=err_code,
                                fail_closed_reason='office-raster-worker-unavailable-fail-closed',
                            )
                            if not ok_fc and fc_err != 'service-closed':
                                term_state = 'revoked' if fc_err in (
                                    'session-erased', 'stale-or-epoch-changed', 'job-cancelled-or-missing',
                                    'descriptor-unavailable-or-invalidated', 'policy-changed',
                                    'storage-connection-changed', 'delivery-no-longer-active',
                                ) or fc_err.startswith('auth-revoked:') else 'failed'
                                try:
                                    self.derived.update_job_state(tenant_id, job_id, term_state, error_code=err_code)
                                except Exception:
                                    pass
                        else:
                            ok_c, c_deny = _reauthorize_async_job(cancel_ev)
                            if not ok_c:
                                if c_deny != 'service-closed':
                                    try:
                                        self.derived.update_job_state(tenant_id, job_id, 'revoked', error_code=c_deny)
                                    except Exception:
                                        pass
                            else:
                                try:
                                    self.derived.update_job_state(tenant_id, job_id, 'failed', error_code=err_code)
                                except Exception:
                                    pass
                        return

                    eff_cap_mode = str(conv_res.get('capability_mode') or descriptor_doc.get('capability_mode') or 'minimal_local')
                    fail_closed_reason: Optional[str] = None
                    if (
                        fmt in OFFICE_FORMATS
                        and office_cfg is not None
                        and office_cfg.provider == 'raster_worker'
                        and office_cfg.fallback_policy == 'fail_closed'
                        and eff_cap_mode == 'minimal_local'
                    ):
                        fail_closed_reason = 'office-raster-worker-unavailable-fail-closed'

                    ok_commit, commit_err = _commit_async_terminal_state(
                        cancel_event=cancel_ev,
                        store_derived=True,
                        conv_res=conv_res,
                        target_job_state='completed',
                        job_error=None,
                        render_pdf_obj_id=new_pdf_obj_id,
                        render_pdf_sha=new_pdf_sha,
                        fail_closed_reason=fail_closed_reason,
                    )
                    if not ok_commit:
                        if new_pdf_obj_id and mode == 'streamed_office_pdf':
                            try:
                                self.derived.invalidate_object_id(
                                    tenant_id=tenant_id, scope_id=scope_id, generation=generation, object_id=new_pdf_obj_id
                                )
                            except Exception:
                                pass
                        if commit_err != 'service-closed':
                            # P1-10: NEVER report `completed` on derived_cache or descriptor commit failure —
                            # transition BOTH job AND descriptor cleanly to `failed`/`revoked`!
                            is_commit_fail = commit_err.startswith((
                                'derived-cache-commit-error:',
                                'derived-cache-commit-rejected',
                                'descriptor-seal-failed:',
                                'descriptor-commit-error:',
                            ))
                            term_state = 'failed' if is_commit_fail else 'revoked'
                            is_office_fc_err = (
                                fmt in OFFICE_FORMATS
                                and office_cfg is not None
                                and office_cfg.provider == 'raster_worker'
                                and office_cfg.fallback_policy == 'fail_closed'
                            )
                            synced, _ = _commit_async_terminal_state(
                                cancel_event=cancel_ev,
                                store_derived=False,
                                conv_res={},
                                target_job_state=term_state,
                                job_error=commit_err[:120],
                                fail_closed_reason='office-raster-worker-unavailable-fail-closed' if (is_commit_fail and is_office_fc_err) else None,
                            )
                            if not synced:
                                try:
                                    self.derived.update_job_state(tenant_id, job_id, term_state, error_code=commit_err[:120])
                                except Exception:
                                    pass
            finally:
                if owns_async_sem:
                    self._async_job_sem.release()

        try:
            self._async_executor.submit(_worker_run)
        except Exception:
            if owns_async_sem:
                self._async_job_sem.release()
            try:
                self.derived.update_job_state(tenant_id, job_id, 'failed', error_code='async-executor-unavailable')
            except Exception:
                pass
            raise

    def _propagate_worker_cancel(self, tenant_id: str, job_ids: Sequence[str]) -> None:
        cancel_fn = getattr(self.worker, 'cancel_job', None)
        if not callable(cancel_fn):
            return
        for jid in job_ids:
            try:
                cancel_fn(tenant_id=tenant_id, job_id=str(jid))
            except Exception:
                pass

    def cancel_job(self, *, tenant_id: str, principal_id: str, job_id: str) -> Dict[str, Any]:
        job = self.derived.get_job(tenant_id, job_id)
        if job is None:
            raise PreviewNotFoundError('preview-job-not-found')
        self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=job.descriptor_id, action='read'
        )
        updated = self.derived.update_job_state(tenant_id, job_id, 'cancelled', error_code='cancelled-by-user')
        self._propagate_worker_cancel(tenant_id, (job_id,))
        return (updated or job).to_dict()

    def _apply_server_watermark_if_needed(
        self,
        *,
        policy: Any,
        surface: str,
        tenant_id: str,
        scope_id: str,
        generation: int,
        viewer_principal_id: Optional[str],
        viewer_identity: str,
        mime_type: str,
        data: bytes,
        etag: str,
        share_id: Optional[str] = None,
        client_ip_hash: Optional[str] = None,
    ) -> Tuple[str, bytes, str, str]:
        """Apply server-side raster watermark when policy.watermark.mode == 'server_rasterized' (P1-15).

        Returns `(out_mime, out_bytes, out_etag, effective_watermark_mode)`.
        Fails closed (`PreviewForbiddenError`) when `server_rasterized` is `enforced=True` and
        optional Pillow dependency (or injected rasterizer) is unavailable.
        """
        wm_cfg = getattr(policy, 'watermark', None)
        if wm_cfg is None or not getattr(wm_cfg, 'enabled', False):
            return mime_type, data, etag, 'none'
        if surface == 'workspace' and not getattr(wm_cfg, 'apply_to_workspace', False):
            return mime_type, data, etag, 'none'
        if surface == 'share' and not getattr(wm_cfg, 'apply_to_share', True):
            return mime_type, data, etag, 'none'
        mode = str(getattr(wm_cfg, 'mode', 'client_overlay_deterrent'))
        if mode != 'server_rasterized':
            return mime_type, data, etag, 'client_overlay_deterrent'
        norm_mime = mime_type.strip().lower().split(';', 1)[0]
        if norm_mime not in RASTERIZABLE_IMAGE_MIMES:
            return mime_type, data, etag, 'client_overlay_deterrent'
        wm_doc = build_dynamic_watermark(
            wm_cfg,
            surface=surface,
            tenant_id=tenant_id,
            viewer_principal_id=viewer_principal_id,
            share_id=share_id,
            client_ip_hash=client_ip_hash,
        )
        if wm_doc is None:
            return mime_type, data, etag, 'none'
        try:
            out_mime, out_bytes, wm_tag = self.watermark_rasterizer.rasterize(
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=int(generation),
                viewer_identity=viewer_identity,
                image_bytes=data,
                mime_type=norm_mime,
                watermark=wm_doc,
            )
        except WatermarkRasterizerError as exc:
            if bool(getattr(wm_cfg, 'enforced', False)):
                raise PreviewForbiddenError(f'preview-server-watermark-unavailable:{exc.code}') from exc
            return mime_type, data, etag, 'client_overlay_deterrent'
        clean_etag = etag.strip('"')
        out_etag = f'"{clean_etag}-wm-{wm_tag}"'
        return out_mime, out_bytes, out_etag, 'server_rasterized'

    # ── RFC 9110 Single-Range Streaming with Safe Inline Guard & Lease Cleanup ─

    def open_content_stream(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        method: str,
        range_header: Optional[str] = None,
        if_range: Optional[str] = None,
        if_match: Optional[str] = None,
        if_none_match: Optional[str] = None,
        download: bool = False,
    ) -> PreparedRangeStream:
        """Strictly execute: Authorize -> Format/Isolation Guard -> Preconditions -> RFC 9110 Range."""
        m = method.upper()
        if m not in ('GET', 'HEAD'):
            raise PreviewMethodNotAllowedError('preview-method-not-allowed')

        # 1. Authorize FIRST (hides size & validators on denial)
        row, doc, source = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action='download' if download else 'render',
        )
        actions = doc.get('allowed_actions') or {}
        rep = doc['representation']
        fmt = str(rep['format'])
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')

        policy_eff, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=row['app_id'])

        # Check source completeness (not inline preview window truncation) for full downloads (P1-17)
        source_truncated = bool(doc.get('_source_truncated', rep.get('truncated', False)))
        auth_ok, auth_reason = authorize_representation_access(
            action='download' if download else 'raw_inline',
            fmt=fmt,
            scan_outcome=scan_outcome,
            truncated=source_truncated if download else bool(rep.get('truncated', False)),
            allowed_actions=actions,
            allow_raw_pdf_inline=bool(policy_eff.allow_raw_pdf_inline) if policy_eff else False,
        )
        if not auth_ok:
            raise PreviewForbiddenError(auth_reason or 'preview-content-forbidden')
        if not download and fmt != 'pdf' and fmt not in _SAFE_INLINE_STREAM_FORMATS:
            raise PreviewForbiddenError('preview-inline-content-forbidden-for-format')

        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        obj_id = str(row['chunk_object_id'])
        src_key = str(row['source_key'])
        etag = str(row['opaque_etag'])
        total_size = int(rep['byte_length'])
        mime_type = str(rep['mime_type'])
        filename = str(doc['filename'])

        # P1-15: Server-side raster watermark for image content/download exits with per-user cache isolation
        if (
            policy_eff.watermark.enabled
            and policy_eff.watermark.apply_to_workspace
            and policy_eff.watermark.mode == 'server_rasterized'
            and mime_type.strip().lower().split(';', 1)[0] in RASTERIZABLE_IMAGE_MIMES
            and total_size > 0
            and total_size <= 32 * 1024 * 1024
        ):
            raw_img = b''.join(
                self.derived.read_verified_range(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=gen,
                    object_id=obj_id,
                    start=0,
                    end=total_size - 1,
                )
            )
            wm_mime, wm_bytes, wm_etag, wm_mode = self._apply_server_watermark_if_needed(
                policy=policy_eff,
                surface='workspace',
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=gen,
                viewer_principal_id=principal_id,
                viewer_identity=f'ws:{tenant_id}:{principal_id}',
                mime_type=mime_type,
                data=raw_img,
                etag=etag,
            )
            if if_match is not None and str(if_match).strip() and not _if_match_satisfies(if_match, wm_etag):
                raise PreviewPreconditionFailedError('preview-if-match-failed', status_code=412)
            if if_none_match is not None and str(if_none_match).strip() and _if_none_match_matches(if_none_match, wm_etag):
                return PreparedRangeStream(
                    status_code=304,
                    headers=(
                        ('etag', wm_etag),
                        ('cache-control', 'no-store, private'),
                        ('vary', 'Authorization, Cookie'),
                        ('x-veronica-watermark-mode', wm_mode),
                        ('x-content-type-options', 'nosniff'),
                    ),
                    chunks=None,
                    head_only=(m == 'HEAD'),
                )
            disp_type = 'attachment' if download else 'inline'
            safe_fn = re.sub(r'[^A-Za-z0-9._-]', '_', filename)[:120] or 'file'
            wm_headers: List[Tuple[str, str]] = [
                ('content-type', wm_mime),
                ('content-disposition', f'{disp_type}; filename="{safe_fn}"'),
                ('etag', wm_etag),
                ('accept-ranges', 'bytes'),
                ('cache-control', 'no-store, private'),
                ('vary', 'Authorization, Cookie'),
                ('x-veronica-watermark-mode', wm_mode),
                ('x-content-type-options', 'nosniff'),
                ('cross-origin-resource-policy', 'same-origin'),
            ]
            if m == 'HEAD':
                wm_headers.append(('content-length', str(len(wm_bytes))))
                return PreparedRangeStream(status_code=200, headers=tuple(wm_headers), chunks=None, head_only=True)
            kind, r_start, r_end = parse_http_byte_range(range_header, len(wm_bytes), if_range=if_range, etag=wm_etag)
            if kind == 'unsatisfiable':
                return PreparedRangeStream(
                    status_code=416,
                    headers=(('content-range', f'bytes */{len(wm_bytes)}'), ('content-length', '0'), ('etag', wm_etag)),
                    chunks=iter(()),
                    head_only=False,
                )
            sliced = wm_bytes[r_start:r_end + 1] if kind == 'partial' else wm_bytes
            wm_headers.append(('content-length', str(len(sliced))))
            if kind == 'partial':
                wm_headers.append(('content-range', f'bytes {r_start}-{r_end}/{len(wm_bytes)}'))
            return PreparedRangeStream(
                status_code=206 if kind == 'partial' else 200,
                headers=tuple(wm_headers),
                chunks=iter((sliced,)),
                head_only=False,
            )

        # 2. RFC 9110 Preconditions (If-Match -> 412; If-None-Match -> 304)
        if if_match is not None and str(if_match).strip():
            if not _if_match_satisfies(if_match, etag):
                raise PreviewPreconditionFailedError('preview-if-match-failed', status_code=412)
        if if_none_match is not None and str(if_none_match).strip():
            if _if_none_match_matches(if_none_match, etag):
                return PreparedRangeStream(
                    status_code=304,
                    headers=(
                        ('etag', etag),
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                        ('cross-origin-resource-policy', 'same-origin'),
                    ),
                    chunks=None,
                    head_only=True,
                )

        # 3. Safe response headers
        base_headers: List[Tuple[str, str]] = [
            ('content-type', 'application/octet-stream' if download else mime_type),
            ('accept-ranges', 'bytes'),
            ('etag', etag),
            ('cache-control', 'no-store, private'),
            ('x-content-type-options', 'nosniff'),
            ('cross-origin-resource-policy', 'same-origin'),
        ]
        if download:
            quoted_name = urlparse.quote(filename, safe='')
            base_headers.append(('content-disposition', f"attachment; filename*=UTF-8''{quoted_name}"))
        else:
            base_headers.append(('content-disposition', 'inline'))

        if m == 'HEAD':
            base_headers.append(('content-length', str(total_size)))
            return PreparedRangeStream(status_code=200, headers=tuple(base_headers), chunks=None, head_only=True)

        # 4. Single-range parsing
        kind, r_start, r_end = parse_http_byte_range(
            range_header, total_size, if_range=if_range, etag=etag
        )
        if kind == 'unsatisfiable':
            return PreparedRangeStream(
                status_code=416,
                headers=(
                    ('content-range', f'bytes */{total_size}'),
                    ('content-length', '0'),
                    ('etag', etag),
                    ('cache-control', 'no-store, private'),
                    ('x-content-type-options', 'nosniff'),
                    ('cross-origin-resource-policy', 'same-origin'),
                ),
                chunks=iter(()),
                head_only=False,
            )

        length = 0 if total_size == 0 else max(0, (r_end - r_start) + 1)
        base_headers.append(('content-length', str(length)))
        if kind == 'partial':
            base_headers.append(('content-range', f'bytes {r_start}-{r_end}/{total_size}'))

        if total_size == 0:
            return PreparedRangeStream(status_code=200, headers=tuple(base_headers), chunks=iter(()), head_only=False)

        lease_id = 'lease_' + uuid4().hex
        now_lease = time.time()
        lease_entry = {
            'lease_id': lease_id,
            'tenant_id': tenant_id,
            'principal_id': principal_id,
            'scope_id': scope_id,
            'source_key': src_key,
            'descriptor_id': descriptor_id,
            'generation': gen,
            'revoked': False,
        }
        with self._lock:
            self._active_leases[lease_id] = lease_entry
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    """
                    INSERT INTO preview_range_leases
                        (lease_id, tenant_id, scope_id, source_key, session_generation, revoked, expires_at, created_at)
                    VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (lease_id, tenant_id, scope_id, src_key, gen, now_lease + 3600.0, now_lease),
                )

        def _release_lease() -> None:
            with self._lock:
                self._active_leases.pop(lease_id, None)
                try:
                    with self._db:
                        acquire_preview_advisory_locks(
                            self._db,
                            [('scope', (tenant_id, scope_id))],
                            is_pg=(self._pg_conn is not None),
                        )
                        self._db.execute('DELETE FROM preview_range_leases WHERE lease_id = ?', (lease_id,))
                except Exception:
                    pass

        def _guarded_generator() -> Iterator[bytes]:
            last_check_ts = time.monotonic()
            last_check_bytes = 0

            def _lease_check(emitted_bytes: int) -> None:
                nonlocal last_check_ts, last_check_bytes
                with self._lock:
                    cur = self._active_leases.get(lease_id)
                    if cur is None or cur.get('revoked'):
                        raise PermissionError('stream-lease-revoked')
                now_m = time.monotonic()
                if (now_m - last_check_ts) >= self._stream_recheck_interval or (emitted_bytes - last_check_bytes) >= self._stream_recheck_bytes:
                    last_check_ts = now_m
                    last_check_bytes = emitted_bytes
                    # Check durable cross-replica lease revocation table
                    with self._lock:
                        lrow = self._db.execute(
                            'SELECT revoked, expires_at FROM preview_range_leases WHERE lease_id = ?',
                            (lease_id,),
                        ).fetchone()
                    if lrow is None or int(lrow['revoked']) != 0 or time.time() >= float(lrow['expires_at']):
                        raise PermissionError('stream-lease-revoked')
                    self._load_authorized_descriptor(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        descriptor_id=descriptor_id,
                        action='download' if download else 'render',
                    )

            try:
                yield from self.derived.read_verified_range(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=gen,
                    object_id=obj_id,
                    start=r_start,
                    end=r_end,
                    lease_check=_lease_check,
                )
            finally:
                _release_lease()

        return PreparedRangeStream(
            status_code=206 if kind == 'partial' else 200,
            headers=tuple(base_headers),
            chunks=_guarded_generator(),
            head_only=False,
            lease_id=lease_id,
            _on_close=_release_lease,
        )

    # ── Paginated Sub-Resources, Singleflight Window Rendering & Text Windows ─

    def _render_pdf_window_singleflight(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        cache_key: str,
        source_key: str,
        source_version_token: str,
        source_seq: int,
        policy_version: int,
        pdf_object_id: str,
        pdf_sha256: str,
        page_num: int,
        total_pages: int,
        window_size: int,
        variant: str,
    ) -> Optional[Dict[str, Any]]:
        """Render aligned page window `[w_start, w_end]` with map-only Singleflight coalescing."""
        dpi = 48 if variant == 'thumb' else 144
        w_sz = max(1, min(int(window_size or DEFAULT_RENDER_WINDOW_PAGES), 16))
        w_start = ((page_num - 1) // w_sz) * w_sz + 1
        w_end = min(total_pages, w_start + w_sz - 1)
        render_profile = f'dpi={dpi}'
        sf_key = (tenant_id, scope_id, cache_key, variant, w_start, w_end)

        is_leader = False
        with self._sf_lock:
            flight = self._sf_flights.get(sf_key)
            if flight is None:
                flight = {'event': threading.Event(), 'error': None}
                self._sf_flights[sf_key] = flight
                is_leader = True

        if not is_leader:
            flight['event'].wait(timeout=45.0)
            return self.derived.get_derived_page(
                cache_key=cache_key, page_num=page_num, variant=variant,
                tenant_id=tenant_id, scope_id=scope_id, generation=generation,
            )

        try:
            def _still_current() -> bool:
                return self._is_source_version_current(
                    tenant_id, scope_id, source_key, source_version_token, generation, expected_seq=source_seq
                )

            if self.keys.is_erased(tenant_id, scope_id, generation):
                return None

            import tempfile as _tf
            job_id = 'pwin_' + uuid4().hex
            rendered_pages: List[Tuple[int, bytes, Dict[str, Any]]] = []
            with self._track_plaintext_work(
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=generation,
                kind='window_render',
                job_id=job_id,
            ) as win_ctx:
                if isinstance(self.worker, RemotePreviewWorkerClient):
                    stage_key = (tenant_id, scope_id, pdf_sha256)
                    stage_info = self._worker_stages.get(stage_key)
                    stage_id = str(stage_info['stage_id']) if (stage_info and time.time() < float(stage_info.get('expires_at', 0)) - 10) else None
                    tried_stage = bool(stage_id)
                    if stage_id:
                        try:
                            _, rendered_pages = self.worker.render_pdf_window(
                                tenant_id=tenant_id, scope_id=scope_id, job_id=job_id, attempt=1,
                                policy_version=policy_version, input_sha256=pdf_sha256,
                                page_start=w_start, page_end=w_end, dpi=dpi, stage_id=stage_id,
                                session_generation=generation,
                            )
                        except FileNotFoundError:
                            self._worker_stages.pop(stage_key, None)
                            stage_id = None
                    if not stage_id and (not tried_stage or not rendered_pages):
                        wtmp = Path(_tf.mkdtemp(prefix='veronica_ctrl_win_'))
                        os.chmod(wtmp, 0o700)
                        win_ctx['register_temp_dir'](wtmp)
                        try:
                            tmp_pdf = wtmp / 'doc.pdf'
                            self.derived.stream_verified_to_file(
                                tenant_id=tenant_id, scope_id=scope_id, generation=generation,
                                object_id=pdf_object_id, dest_path=tmp_pdf,
                            )
                            try:
                                stg = self.worker.stage_pdf_stream(
                                    tenant_id=tenant_id, scope_id=scope_id, job_id=job_id, attempt=1,
                                    policy_version=policy_version, input_sha256=pdf_sha256, file_path=tmp_pdf,
                                    session_generation=generation,
                                )
                                if not self.keys.is_erased(tenant_id, scope_id, generation):
                                    self._worker_stages[stage_key] = stg
                                    stage_id = str(stg['stage_id'])
                                else:
                                    stage_id = None
                            except Exception:
                                stage_id = None
                            try:
                                _, rendered_pages = self.worker.render_pdf_window(
                                    tenant_id=tenant_id, scope_id=scope_id, job_id=job_id, attempt=1,
                                    policy_version=policy_version, input_sha256=pdf_sha256,
                                    page_start=w_start, page_end=w_end, dpi=dpi,
                                    pdf_path=None if stage_id else tmp_pdf,
                                    stage_id=stage_id,
                                    session_generation=generation,
                                )
                            except FileNotFoundError:
                                # LB routed render to a peer replica without the newly staged file: fall back once to direct upload (P1-11)
                                self._worker_stages.pop(stage_key, None)
                                _, rendered_pages = self.worker.render_pdf_window(
                                    tenant_id=tenant_id, scope_id=scope_id, job_id=job_id, attempt=1,
                                    policy_version=policy_version, input_sha256=pdf_sha256,
                                    page_start=w_start, page_end=w_end, dpi=dpi,
                                    pdf_path=tmp_pdf,
                                    stage_id=None,
                                    session_generation=generation,
                                )
                        finally:
                            win_ctx['cleanup_temp_dir'](wtmp)
                elif hasattr(self.worker, 'render_pdf_window_from_file'):
                    wtmp = Path(_tf.mkdtemp(prefix='veronica_ctrl_win_'))
                    os.chmod(wtmp, 0o700)
                    win_ctx['register_temp_dir'](wtmp)
                    try:
                        tmp_pdf = wtmp / 'doc.pdf'
                        self.derived.stream_verified_to_file(
                            tenant_id=tenant_id, scope_id=scope_id, generation=generation,
                            object_id=pdf_object_id, dest_path=tmp_pdf,
                        )
                        ok, rendered_pages, err = self.worker.render_pdf_window_from_file(
                            tenant_id=tenant_id, job_id=job_id, attempt=1, pdf_path=tmp_pdf,
                            page_start=w_start, page_end=w_end, dpi=dpi,
                        )
                        if not ok:
                            raise RuntimeError(err or 'window-render-failed')
                    finally:
                        win_ctx['cleanup_temp_dir'](wtmp)
                else:
                    return None

            for pno, png_bytes, pmeta in rendered_pages:
                if not validate_png_bytes(png_bytes):
                    raise PermissionError('window-render-invalid-png')
                self.derived.put_derived_page(
                    cache_key=cache_key, page_num=int(pno), variant=variant,
                    tenant_id=tenant_id, scope_id=scope_id, generation=generation,
                    source_key=source_key, source_version_token=source_version_token, source_seq=source_seq,
                    render_profile=render_profile, mime_type='image/png', data=png_bytes,
                    width=int(pmeta.get('width') or 0), height=int(pmeta.get('height') or 0),
                    current_version_check=_still_current if source_seq > 0 else None,
                )
            return self.derived.get_derived_page(
                cache_key=cache_key, page_num=page_num, variant=variant,
                tenant_id=tenant_id, scope_id=scope_id, generation=generation,
            )
        except Exception as exc:
            flight['error'] = str(exc)[:120]
            return None
        finally:
            with self._sf_lock:
                self._sf_flights.pop(sf_key, None)
            flight['event'].set()

    def get_page_resource(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        page_index: int,
        prefer_text: bool = False,
        thumb: bool = False,
    ) -> Tuple[str, bytes, Dict[str, Any]]:
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='render'
        )
        if not doc.get('allowed_actions', {}).get('render'):
            raise PreviewForbiddenError('preview-render-forbidden')
        if doc.get('allow_fallback_to_pages') is False:
            raise PreviewForbiddenError('preview-office-fallback-forbidden-fail-closed')
        if page_index < 1:
            raise PreviewNotFoundError('preview-page-not-found')
        total_pages = int((doc.get('representation') or {}).get('page_count') or 0)
        if total_pages > 0 and page_index > total_pages:
            raise PreviewNotFoundError('preview-page-not-found')
        cache_key = row['derived_cache_key']
        if not cache_key:
            raise PreviewNotFoundError('preview-pages-unavailable')
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        variant = 'text' if prefer_text else ('thumb' if thumb else 'full')
        live_pol, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=row['app_id'])

        def _maybe_wm_page(out_mime: str, out_bytes: bytes, meta: Dict[str, Any]) -> Tuple[str, bytes, Dict[str, Any]]:
            wm_mime, wm_bytes, wm_etag, wm_mode = self._apply_server_watermark_if_needed(
                policy=live_pol,
                surface='workspace',
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=gen,
                viewer_principal_id=principal_id,
                viewer_identity=f'ws:{tenant_id}:{principal_id}',
                mime_type=out_mime,
                data=out_bytes,
                etag=str(meta.get('etag') or row['opaque_etag']),
            )
            out_meta = dict(meta)
            out_meta['etag'] = wm_etag
            out_meta['watermark_mode'] = wm_mode
            return wm_mime, wm_bytes, out_meta

        # 1. Fast O(1) lookup in per-page sealed derived_pages store
        if not prefer_text:
            dp = self.derived.get_derived_page(
                cache_key=cache_key, page_num=page_index, variant=variant,
                tenant_id=tenant_id, scope_id=scope_id, generation=gen,
            )
            if dp is not None:
                return _maybe_wm_page(
                    str(dp['mime_type']),
                    bytes(dp['data']),
                    {'etag': str(row['opaque_etag']), 'page': page_index, 'variant': variant},
                )

        # 2. Legacy whole-payload derived_cache lookup (backward compatible with small/mock workers)
        derived = self.derived.get_derived_payload(
            cache_key=cache_key,
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
        )
        if derived:
            if prefer_text:
                for tp in derived.get('text_pages') or []:
                    if int(tp.get('page') or 0) == page_index:
                        return 'application/json; charset=utf-8', json.dumps(tp, ensure_ascii=False).encode('utf-8'), {'etag': str(row['opaque_etag']), 'page': page_index}
                raise PreviewNotFoundError('preview-page-text-not-found')
            for pg in derived.get('rendered_pages') or []:
                if int(pg.get('page') or 0) == page_index and pg.get('data_base64'):
                    return _maybe_wm_page(
                        'image/png',
                        base64.b64decode(pg['data_base64'], validate=True),
                        {'etag': str(row['opaque_etag']), 'page': page_index},
                    )

        # 3. On-demand Singleflight windowed render for large PDF / normalized Office PDF
        pdf_obj_id = doc.get('_render_pdf_object_id') or (derived or {}).get('render_pdf_object_id')
        pdf_sha = doc.get('_render_pdf_sha256') or (derived or {}).get('render_pdf_sha256') or doc.get('_raw_sha256')
        if not prefer_text and isinstance(pdf_obj_id, str) and isinstance(pdf_sha, str) and total_pages > 0:
            rendered = self._render_pdf_window_singleflight(
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=gen,
                cache_key=cache_key,
                source_key=str(row['source_key']),
                source_version_token=str(row['source_version_token']),
                source_seq=int(doc.get('_source_seq') or 0),
                policy_version=int(row['policy_version']),
                pdf_object_id=pdf_obj_id,
                pdf_sha256=pdf_sha,
                page_num=page_index,
                total_pages=total_pages,
                window_size=int(doc.get('_pdf_window_size') or DEFAULT_RENDER_WINDOW_PAGES),
                variant=variant,
            )
            if rendered is not None:
                return _maybe_wm_page(
                    str(rendered['mime_type']),
                    bytes(rendered['data']),
                    {'etag': str(row['opaque_etag']), 'page': page_index, 'variant': variant},
                )

        if derived:
            for tp in derived.get('text_pages') or []:
                if int(tp.get('page') or 0) == page_index:
                    return 'application/json; charset=utf-8', json.dumps(tp, ensure_ascii=False).encode('utf-8'), {'etag': str(row['opaque_etag']), 'page': page_index}
        raise PreviewNotFoundError('preview-page-not-found')

    def get_presentation_scene(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
    ) -> Dict[str, Any]:
        """Extract & cache a scope-bound interactive presentation scene for an authorized PPTX descriptor."""
        row, doc, source = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action='render',
        )
        self._require_auth(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action='read',
            source=source,
            app_id=row['app_id'],
        )
        if doc.get('_office_fail_closed_pending') or doc.get('_office_fail_closed_blocked'):
            raise PreviewForbiddenError('preview-office-fail-closed-blocked')

        rep = doc.get('representation') or {}
        fmt = str(rep.get('format') or '')
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')
        is_truncated = bool(doc.get('_source_truncated') or rep.get('truncated'))
        ok_scene, deny_reason = can_access_presentation_scene(
            fmt=fmt,
            scan_outcome=scan_outcome,
            truncated=is_truncated,
            allowed_actions=doc.get('allowed_actions') or {},
            allow_fallback_to_pages=doc.get('allow_fallback_to_pages', True),
        )
        if not ok_scene:
            raise PreviewForbiddenError(deny_reason or 'preview-presentation-scene-forbidden')

        policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=row['app_id'])
        if not policy.office_engine.allow_office_present:
            raise PreviewForbiddenError('preview-present-forbidden')
        eff_max_pages = min(int(rep.get('page_count') or policy.max_pages), int(policy.max_pages), HARD_MAX_PAGES)
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        src_key = str(row['source_key'])
        ver_token = str(row['source_version_token'])
        policy_ver = int(row['policy_version'])
        source_seq = int(doc.get('_source_seq') or 0)
        closure_or_sha = str(rep.get('closure_digest') or doc.get('_raw_sha256') or '')
        sk_tag = hashlib.sha256(src_key.encode('utf-8')).hexdigest()[:16]

        scene_cache_key = self.derived.build_cache_key(
            tenant_id=tenant_id,
            scope_id=scope_id,
            session_generation=gen,
            source_kind=source.kind,
            immutable_source_version=ver_token,
            content_and_closure_digest=closure_or_sha,
            converter_id='presentation-scene-v1',
            converter_version='1',
            font_locale_profile='C.UTF-8',
            output_spec=f'pages:{eff_max_pages}:proj:ws:sk:{sk_tag}',
            policy_version=policy_ver,
            auth_projection='render:1',
        )
        cached = self.derived.get_derived_payload(
            cache_key=scene_cache_key,
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
        )
        if cached is not None:
            return cached

        raw = self._read_descriptor_raw_bytes(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
            object_id=str(row['chunk_object_id']),
            max_bytes=int(policy.max_file_bytes),
        )
        scene = extract_presentation_scene(raw, max_pages=eff_max_pages, public_projection=False)

        def _still_current() -> bool:
            return self._is_source_version_current(
                tenant_id, scope_id, src_key, ver_token, gen, expected_seq=source_seq
            )

        self.derived.put_derived_payload(
            cache_key=scene_cache_key,
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
            source_key=src_key,
            source_version_token=ver_token,
            payload=scene,
            current_version_check=_still_current,
        )
        return scene

    def get_text_window(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        mode: str = 'window',
        offset: int = 0,
        limit: int = 65536,
    ) -> Dict[str, Any]:
        """Return a strictly half-open `[start_byte, end_byte)` UTF-8 text slice from encrypted chunks."""
        safe_mode = str(mode or 'window').strip().lower()
        if safe_mode not in ('head', 'tail', 'window'):
            raise PreviewContractError('preview-invalid-window-mode', safe_mode)
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='render'
        )
        rep = doc['representation']
        fmt = str(rep['format'])
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')
        scan_reason = str(doc.get('_scan_reason') or '')
        effective_scan = 'passed' if (fmt == 'json' and scan_reason == 'large-json-structure-unvalidated' and scan_outcome != 'failed') else scan_outcome
        ok, reason = authorize_representation_access(
            action='text_window', fmt=fmt, scan_outcome=effective_scan,
            truncated=bool(rep.get('truncated', False)), allowed_actions=doc.get('allowed_actions') or {},
        )
        if not ok:
            raise PreviewForbiddenError(reason or 'preview-window-forbidden')

        total = int(rep['byte_length'])
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        obj_id = str(row['chunk_object_id'])

        def _read_slice(s: int, e: int) -> bytes:
            return b''.join(
                self.derived.read_verified_range(
                    tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                    object_id=obj_id, start=s, end=e,
                )
            )

        res = align_utf8_window_slice(_read_slice, total, offset=offset, limit=limit, mode=safe_mode)
        res.update({
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'descriptor_id': descriptor_id,
            'etag': str(row['opaque_etag']),
            'structure_validated': doc.get('structure_validated'),
        })
        return res

    def search_text(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        query: str,
        offset: int = 0,
        case_sensitive: bool = True,
        max_matches: int = 50,
        scan_budget_bytes: int = 16 * 1024 * 1024,
        time_budget_ms: int = 1500,
    ) -> Dict[str, Any]:
        """Bounded streaming literal search over encrypted chunks (sensitive query stays in POST body)."""
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='render'
        )
        rep = doc['representation']
        fmt = str(rep['format'])
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')
        scan_reason = str(doc.get('_scan_reason') or '')
        effective_scan = 'passed' if (fmt == 'json' and scan_reason == 'large-json-structure-unvalidated' and scan_outcome != 'failed') else scan_outcome
        ok, reason = authorize_representation_access(
            action='search', fmt=fmt, scan_outcome=effective_scan,
            truncated=bool(rep.get('truncated', False)), allowed_actions=doc.get('allowed_actions') or {},
        )
        if not ok:
            raise PreviewForbiddenError(reason or 'preview-search-forbidden')

        total = int(rep['byte_length'])
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        obj_id = str(row['chunk_object_id'])

        def _iter_range(s: int, e: int) -> Iterator[bytes]:
            return self.derived.read_verified_range(
                tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                object_id=obj_id, start=s, end=e,
            )

        def _cancel_check() -> None:
            if self.keys.is_erased(tenant_id, scope_id, gen):
                raise PreviewForbiddenError('preview-scope-erased')

        res = search_stream_literal(
            _iter_range,
            total,
            query=query,
            start_offset=offset,
            case_sensitive=case_sensitive,
            max_matches=max_matches,
            scan_budget_bytes=scan_budget_bytes,
            time_budget_ms=time_budget_ms,
            cancel_check=_cancel_check,
        )
        res.update({
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'descriptor_id': descriptor_id,
            'etag': str(row['opaque_etag']),
        })
        return res

    def get_edit_source(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
    ) -> Tuple[bytes, str, str]:
        """Return full UTF-8 editable bytes (`<= edit_capability.max_edit_bytes`) only when authorized."""
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='read'
        )
        rep = doc['representation']
        edit_cap = doc.get('edit_capability') or {}
        if edit_cap.get('edit_mode') in (None, 'none', 'office_session'):
            raise PreviewForbiddenError('preview-edit-source-not-editable')
        ok, reason = authorize_representation_access(
            action='edit_source', fmt=str(rep['format']), scan_outcome=str(doc.get('_scan_outcome') or 'unresolved'),
            truncated=bool(doc.get('_source_truncated', rep.get('truncated', False))), allowed_actions=doc.get('allowed_actions') or {},
        )
        if not ok:
            raise PreviewForbiddenError(reason or 'preview-edit-source-forbidden')
        max_edit = int(edit_cap.get('max_edit_bytes') or 0)
        total = int(rep['byte_length'])
        if total > max_edit:
            raise PreviewForbiddenError('preview-edit-source-exceeds-limit')
        raw = self._read_descriptor_raw_bytes(
            tenant_id=tenant_id, scope_id=str(row['scope_id']), generation=int(row['session_generation']),
            object_id=str(row['chunk_object_id']), max_bytes=max_edit,
        )
        return raw, str(row['opaque_etag']), str(row['source_version_token'])

    def _read_csv_with_checkpoints(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        source_key: str,
        source_version_token: str,
        source_seq: int,
        object_id: str,
        fmt: str,
        total_bytes: int,
        offset: int,
        limit: int,
    ) -> Dict[str, Any]:
        """Serve deep CSV/TSV pages using scope-encrypted checkpoints persisted in `derived_cache`."""
        cp_cache_key = self.derived.build_cache_key(
            tenant_id=tenant_id,
            scope_id=scope_id,
            session_generation=generation,
            source_kind='csv_checkpoints',
            immutable_source_version=source_version_token,
            content_and_closure_digest=object_id,
            converter_id=f'csv-cp-{fmt}',
            converter_version='v1',
            font_locale_profile='C.UTF-8',
            output_spec='checkpoints',
            policy_version=0,
            auth_projection='csv',
        )
        cp_doc = self.derived.get_derived_payload(
            cache_key=cp_cache_key,
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=generation,
        )
        headers_hint: List[str] = list(cp_doc.get('headers') or []) if isinstance(cp_doc, dict) else []
        cp_map: Dict[int, int] = {}
        if isinstance(cp_doc, dict) and isinstance(cp_doc.get('checkpoints'), list):
            for item in cp_doc['checkpoints']:
                if isinstance(item, dict):
                    rn = item.get('record_number')
                    bo = item.get('next_record_byte_offset')
                    if type(rn) is int and type(bo) is int and rn > 0 and 0 < bo < total_bytes:
                        cp_map[rn] = bo

        def _iter_range(s: int, e: int) -> Iterator[bytes]:
            return self.derived.read_verified_range(
                tenant_id=tenant_id, scope_id=scope_id, generation=generation,
                object_id=object_id, start=s, end=e,
            )

        delimiter = '\t' if fmt == 'tsv' else ','
        target_rec = offset + 1  # data row `offset` lives at record index `offset + 1` (record 0 = headers)
        overall_deadline = time.monotonic() + 3.0
        dirty = False
        result: Optional[Dict[str, Any]] = None

        # Up to 4 bounded 16 MiB checkpoint-advancing hops per request (handles deep jumps cleanly)
        for _ in range(4):
            if self.keys.is_erased(tenant_id, scope_id, generation):
                raise PreviewForbiddenError('preview-scope-erased')
            # Pick highest known checkpoint with `record_number <= target_rec`
            best_rec = 0
            best_off = 0
            if headers_hint:
                for rn, bo in cp_map.items():
                    if rn <= target_rec and rn > best_rec:
                        best_rec = rn
                        best_off = bo
            rem_ms = max(250, int((overall_deadline - time.monotonic()) * 1000))
            step = read_delimited_window_streaming(
                _iter_range,
                total_bytes,
                delimiter=delimiter,
                offset=offset,
                limit=limit,
                checkpoint_offset=best_off,
                checkpoint_record=best_rec,
                headers_hint=headers_hint if best_rec > 0 else None,
                max_scan_bytes=16 * 1024 * 1024,
                time_budget_ms=min(2000, rem_ms),
            )
            result = step
            if not headers_hint and step.get('headers'):
                headers_hint = list(step['headers'])
                dirty = True
            for cp in step.get('checkpoints') or []:
                rn = cp.get('record_number')
                bo = cp.get('next_record_byte_offset')
                if type(rn) is int and type(bo) is int and rn > 0 and 0 < bo < total_bytes:
                    if cp_map.get(rn) != bo:
                        cp_map[rn] = bo
                        dirty = True
            # Stop once target rows are returned, EOF/error hit, budget exhausted, or no forward progress toward target_rec
            progressed = any(best_rec < rn <= target_rec for rn in cp_map)
            if step['rows'] or not step['has_more'] or step.get('record_too_large') or time.monotonic() >= overall_deadline or not progressed:
                break

        if dirty and headers_hint:
            # Cap stored checkpoints to <= 4096 entries by thinning evenly if needed
            sorted_cps = sorted(cp_map.items())
            if len(sorted_cps) > 4096:
                stride = max(2, len(sorted_cps) // 2048)
                sorted_cps = sorted_cps[::stride] + ([sorted_cps[-1]] if sorted_cps[-1] not in sorted_cps[::stride] else [])
            def _ver_chk() -> bool:
                if source_seq <= 0:
                    return not self.keys.is_erased(tenant_id, scope_id, generation)
                return self._is_source_version_current(
                    tenant_id, scope_id, source_key, source_version_token, generation, expected_seq=source_seq
                )
            self.derived.put_derived_payload(
                cache_key=cp_cache_key,
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=generation,
                source_key=source_key,
                source_version_token=source_version_token,
                payload={
                    'headers': headers_hint,
                    'checkpoints': [{'record_number': r, 'next_record_byte_offset': o} for r, o in sorted_cps],
                },
                current_version_check=_ver_chk,
            )

        assert result is not None
        # Do not expose internal raw byte-offset checkpoint table in public sheet API response
        out = dict(result)
        out.pop('checkpoints', None)
        return out

    def get_sheet_resource(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        sheet_index: int,
        offset: int = 0,
        limit: int = 200,
    ) -> Dict[str, Any]:
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='render'
        )
        if not doc.get('allowed_actions', {}).get('render'):
            raise PreviewForbiddenError('preview-render-forbidden')
        if doc.get('allow_fallback_to_pages') is False:
            raise PreviewForbiddenError('preview-office-fallback-forbidden-fail-closed')
        fmt = doc['representation']['format']
        safe_offset = max(0, int(offset))
        safe_limit = max(1, min(int(limit), 500))

        if fmt in ('csv', 'tsv'):
            if sheet_index != 0:
                raise PreviewNotFoundError('preview-sheet-not-found')
            return self._read_csv_with_checkpoints(
                tenant_id=tenant_id,
                scope_id=str(row['scope_id']),
                generation=int(row['session_generation']),
                source_key=str(row['source_key']),
                source_version_token=str(row['source_version_token']),
                source_seq=int(doc.get('_source_seq') or 0),
                object_id=str(row['chunk_object_id']),
                fmt=fmt,
                total_bytes=int(doc['representation']['byte_length']),
                offset=safe_offset,
                limit=safe_limit,
            )

        cache_key = row['derived_cache_key']
        if not cache_key:
            raise PreviewNotFoundError('preview-sheets-unavailable')
        derived = self.derived.get_derived_payload(
            cache_key=cache_key,
            tenant_id=tenant_id,
            scope_id=str(row['scope_id']),
            generation=int(row['session_generation']),
        )
        sheets = (derived or {}).get('sheets') or []
        if sheet_index < 0 or sheet_index >= len(sheets):
            raise PreviewNotFoundError('preview-sheet-not-found')
        sheet = dict(sheets[sheet_index])
        rows = sheet.get('rows') or []
        sheet['rows'] = rows[safe_offset:safe_offset + safe_limit]
        sheet['offset'] = safe_offset
        sheet['limit'] = safe_limit
        return sheet

    def get_poster_resource(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
    ) -> Tuple[str, bytes, str]:
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id, principal_id=principal_id, descriptor_id=descriptor_id, action='render'
        )
        if not doc.get('allowed_actions', {}).get('render'):
            raise PreviewForbiddenError('preview-render-forbidden')
        cache_key = row['derived_cache_key']
        if not cache_key:
            raise PreviewNotFoundError('preview-poster-unavailable')
        derived = self.derived.get_derived_payload(
            cache_key=cache_key,
            tenant_id=tenant_id,
            scope_id=str(row['scope_id']),
            generation=int(row['session_generation']),
        )
        b64 = (derived or {}).get('poster_png_base64')
        if not b64:
            raise PreviewNotFoundError('preview-poster-unavailable')
        raw_poster = base64.b64decode(b64, validate=True)
        live_pol, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=row['app_id'])
        wm_mime, wm_bytes, wm_etag, _ = self._apply_server_watermark_if_needed(
            policy=live_pol,
            surface='workspace',
            tenant_id=tenant_id,
            scope_id=str(row['scope_id']),
            generation=int(row['session_generation']),
            viewer_principal_id=principal_id,
            viewer_identity=f'ws:{tenant_id}:{principal_id}',
            mime_type='image/png',
            data=raw_poster,
            etag=str(row['opaque_etag']),
        )
        return wm_mime, wm_bytes, wm_etag

    # ── Online Editing, Atomic Idempotency Reservation, CAS & Post-Save Loop ─

    def _revoke_source_leases(self, tenant_id: str, scope_id: str, source_key: str) -> int:
        count = 0
        with self._lock:
            for lease in self._active_leases.values():
                if lease['tenant_id'] == tenant_id and lease['scope_id'] == scope_id and lease['source_key'] == source_key:
                    lease['revoked'] = True
                    count += 1
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id)), ('source', (tenant_id, scope_id, source_key))],
                    is_pg=(self._pg_conn is not None),
                )
                cur = self._db.execute(
                    'UPDATE preview_range_leases SET revoked = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                )
                if cur.rowcount and cur.rowcount > count:
                    count = int(cur.rowcount)
        return count

    def _invalidate_source_state(self, tenant_id: str, scope_id: str, source_key: str, *, new_version_token: str) -> None:
        # Atomically bump monotonic source_epoch + seq FIRST so concurrent readers/writers fail their fence (P0-A4/P0-A5)
        self._record_source_version_fenced(
            tenant_id, scope_id, source_key, new_version_token, bump_epoch=True
        )
        self._revoke_source_leases(tenant_id, scope_id, source_key)
        cancelled_jobs = self.derived.cancel_for_source(tenant_id, scope_id, source_key)
        if cancelled_jobs:
            self._propagate_worker_cancel(tenant_id, cancelled_jobs)
        self.derived.invalidate_scope_source(tenant_id=tenant_id, scope_id=scope_id, source_key=source_key)
        # Also invalidate any normalized PDF derived object for large Office sources (P1-08)
        self.derived.invalidate_scope_source(tenant_id=tenant_id, scope_id=scope_id, source_key=f'{source_key}:normalized_pdf')
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id)), ('source', (tenant_id, scope_id, source_key))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    'UPDATE preview_descriptors SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                )

    def _reserve_idempotency(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        scope_id: str,
        idempotency_key: str,
        request_digest: str,
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """Atomically reserve an idempotency slot with a per-attempt token (zero cross-store lock inversion)."""
        # Check erasure barrier BEFORE starting BEGIN IMMEDIATE / PG advisory write tx to guarantee lock order
        if self.keys.is_erased(tenant_id, scope_id):
            raise PreviewForbiddenError('preview-scope-erased')
        now = time.time()
        attempt_token = uuid4().hex
        existing_scope: Optional[str] = None
        replay_receipt: Optional[Dict[str, Any]] = None
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('idempotency', (tenant_id, principal_id, idempotency_key))],
                    is_pg=(self._pg_conn is not None),
                )
                row = self._db.execute(
                    'SELECT scope_id, request_digest, state, receipt_json FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                    (tenant_id, principal_id, idempotency_key),
                ).fetchone()
                if row is not None:
                    existing_scope = str(row['scope_id'])
                    if row['request_digest'] != request_digest:
                        self._db.rollback()
                        raise PreviewPreconditionFailedError('preview-edit-idempotency-conflict', status_code=409)
                    state = str(row['state'])
                    if state == 'in_progress':
                        self._db.rollback()
                        raise PreviewPreconditionFailedError('preview-edit-in-progress', status_code=409)
                    if state == 'needs_reconciliation':
                        self._db.rollback()
                        raise PreviewPreconditionFailedError('preview-edit-needs-reconciliation', status_code=409)
                    if state == 'committed':
                        self._db.rollback()
                        replay_receipt = json.loads(row['receipt_json'])
                        replay_receipt['idempotent_replay'] = True
                    elif state == 'failed':
                        # Conditionally claim failed -> in_progress with a fresh per-attempt fencing token
                        cur = self._db.execute(
                            "UPDATE edit_idempotency SET state = 'in_progress', attempt_token = ?, updated_at = ? WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ? AND state = 'failed'",
                            (attempt_token, now, tenant_id, principal_id, idempotency_key),
                        )
                        if cur.rowcount != 1:
                            self._db.rollback()
                            raise PreviewPreconditionFailedError('preview-edit-in-progress', status_code=409)
                        self._db.commit()
                    else:
                        self._db.rollback()
                        raise PreviewPreconditionFailedError(f'preview-edit-idempotency-state:{state}', status_code=409)
                else:
                    self._db.execute(
                        """
                        INSERT INTO edit_idempotency
                            (tenant_id, principal_id, idempotency_key, scope_id, request_digest, state, attempt_token, receipt_json, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, 'in_progress', ?, '{}', ?, ?)
                        """,
                        (tenant_id, principal_id, idempotency_key, scope_id, request_digest, attempt_token, now, now),
                    )
                    self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        if existing_scope and existing_scope != scope_id and self.keys.is_erased(tenant_id, existing_scope):
            raise PreviewForbiddenError('preview-scope-erased')
        return replay_receipt, attempt_token

    def _finalize_idempotency(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        idempotency_key: str,
        attempt_token: str,
        state: str,
        receipt: Optional[Mapping[str, Any]] = None,
    ) -> None:
        # P0-03: Conditional on state='in_progress' AND matching attempt_token so stale requests never clobber retries/reconciliations
        minimal = {k: v for k, v in (receipt or {}).items() if k not in ('descriptor', 'inline_text', 'content_utf8')}
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('idempotency', (tenant_id, principal_id, idempotency_key))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    "UPDATE edit_idempotency SET state = ?, receipt_json = ?, updated_at = ? WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ? AND state = 'in_progress' AND attempt_token = ?",
                    (
                        state,
                        json.dumps(minimal, sort_keys=True, separators=(',', ':')),
                        time.time(),
                        tenant_id,
                        principal_id,
                        idempotency_key,
                        attempt_token,
                    ),
                )

    def apply_edit(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        payload: Mapping[str, Any],
        header_if_match: Optional[str] = None,
        header_idempotency: Optional[str] = None,
        force_save_as: bool = False,
    ) -> Dict[str, Any]:
        """Execute CAS-guarded in-place overwrite, save-as new revision, or cross-source save-as copy."""
        # P1-12: Reject conflicting body expected_version_token vs If-Match header
        if (
            isinstance(payload, Mapping)
            and payload.get('expected_version_token') is not None
            and header_if_match is not None
            and str(header_if_match).strip()
        ):
            hdr_clean = str(header_if_match).strip().strip('"')
            if str(payload['expected_version_token']).strip() != hdr_clean:
                raise PreviewContractError('preview-conflicting-expected-version-header-and-body')

        req = EditRequest.from_payload(
            payload,
            header_if_match=header_if_match,
            header_idempotency=header_idempotency,
        )
        if force_save_as and req.save_mode == 'in_place_overwrite':
            raise PreviewContractError('preview-save-as-cannot-overwrite-in-place')

        req_digest = hashlib.sha256(
            json.dumps(
                {
                    'descriptor_id': descriptor_id,
                    'save_mode': req.save_mode,
                    'content_sha256': hashlib.sha256(req.content_utf8.encode('utf-8')).hexdigest(),
                    'expected_version_token': req.expected_version_token,
                    'target_source': req.target_source.to_dict() if req.target_source else None,
                    'title': req.title,
                    'description': req.description,
                },
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
        ).hexdigest()

        # Check for committed replay first (verified against erasure barrier & current tenant/principal)
        with self._lock:
            existing_idem = self._db.execute(
                'SELECT scope_id, request_digest, state, receipt_json FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                (tenant_id, principal_id, req.idempotency_key),
            ).fetchone()
        if existing_idem is not None:
            if existing_idem['request_digest'] != req_digest:
                raise PreviewPreconditionFailedError('preview-edit-idempotency-conflict', status_code=409)
            if self.keys.is_erased(tenant_id, str(existing_idem['scope_id'])):
                raise PreviewForbiddenError('preview-scope-erased')
            if str(existing_idem['state']) == 'in_progress':
                raise PreviewPreconditionFailedError('preview-edit-in-progress', status_code=409)
            if str(existing_idem['state']) == 'needs_reconciliation':
                raise PreviewPreconditionFailedError('preview-edit-needs-reconciliation', status_code=409)
            if str(existing_idem['state']) == 'committed':
                receipt = json.loads(existing_idem['receipt_json'])
                # P0-03: Re-authorize replay against the actual target/source context (never bare read)
                t_src_dict = receipt.get('target_source')
                replay_src = PreviewSource.from_payload(t_src_dict) if isinstance(t_src_dict, Mapping) else None
                replay_app = self._resolve_authoritative_app_id(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    source=replay_src,
                    requested_app_id=None,
                ) if replay_src is not None else None
                self._require_auth(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    action='read',
                    source=replay_src,
                    app_id=replay_app,
                )
                receipt['idempotent_replay'] = True
                return receipt

        action_name = {
            'in_place_overwrite': 'edit_in_place',
            'save_as_new_revision': 'save_as_new_revision',
            'save_as_copy': 'save_as_copy',
        }[req.save_mode]

        row, doc, source = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action=action_name,
        )
        app_id = row['app_id']
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        src_key = str(row['source_key'])
        before_version = str(row['source_version_token'])
        rep = doc['representation']
        fmt = str(rep['format'])
        edit_cap = doc.get('edit_capability') or {}

        # P1-06: Strictly enforce descriptor-issued edit_mode and save_modes intersection
        if source.kind == 'delivery_revision' and req.save_mode == 'in_place_overwrite':
            raise PreviewMethodNotAllowedError('preview-immutable-delivery-cannot-overwrite-in-place')
        if req.save_mode == 'save_as_new_revision' and source.kind != 'delivery_revision':
            raise PreviewMethodNotAllowedError('preview-save-as-new-revision-requires-delivery-source')
        if doc.get('_source_truncated', rep.get('truncated')):
            raise PreviewPreconditionFailedError('preview-cannot-write-truncated-content', status_code=409)
        if DEFAULT_EDIT_MODE_BY_FORMAT.get(fmt, 'none') == 'none' or edit_cap.get('edit_mode') == 'none':
            raise PreviewMethodNotAllowedError('preview-format-readonly')
        if req.save_mode not in (edit_cap.get('save_modes') or ()):
            raise PreviewForbiddenError('preview-save-mode-not-granted')

        policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        if not policy.rule_for(fmt).allow_edit:
            raise PreviewForbiddenError('preview-policy-edit-disabled')

        data = req.content_utf8.encode('utf-8')
        effective_edit_cap = min(policy.max_edit_bytes, int(edit_cap.get('max_edit_bytes') or policy.max_edit_bytes))
        if req.save_mode == 'in_place_overwrite' and source.kind == 'sandbox_file':
            effective_edit_cap = min(effective_edit_cap, SANDBOX_MAX_EDIT_BYTES)
        if req.save_mode == 'save_as_new_revision':
            effective_edit_cap = min(effective_edit_cap, DELIVERY_MAX_BYTES)
        if req.save_mode == 'save_as_copy' and req.target_source and req.target_source.kind == 'sandbox_file':
            effective_edit_cap = min(effective_edit_cap, SANDBOX_MAX_EDIT_BYTES)
        if len(data) > effective_edit_cap:
            raise PreviewContractError('preview-edit-exceeds-policy-limit')

        # Validate target filename & format (P1-06: for save_as_copy use target filename & target format policy)
        target_filename = doc['filename']
        if req.save_mode == 'save_as_copy' and req.target_source is not None:
            t_path = req.target_source.path or req.target_source.object_key or req.target_source.relative_path or target_filename
            target_filename = PurePosixPath(t_path).name or target_filename

        new_det = detect_real_format(target_filename, data)
        if not new_det.is_text or not new_det.safe_for_preview:
            raise PreviewContractError('preview-edit-unsafe-or-invalid-format', new_det.safety_reason)
        if not policy.rule_for(new_det.format).allow_edit:
            raise PreviewForbiddenError('preview-target-format-edit-disabled')

        # BP03R3 content check BEFORE writing (failed or unresolved on strict text blocks write)
        scan_outcome, scan_reason, _ = check_content_safety(
            data, new_det.format, subject=f'edit|{tenant_id}|{principal_id}|{src_key}'
        )
        strict_write_ok = scan_outcome == 'passed' or (
            new_det.format in ('html', 'svg') and scan_outcome == 'unresolved' and scan_reason == 'unverified-resource'
        )
        if not strict_write_ok:
            self.governance.append_audit(
                tenant_id=tenant_id,
                principal_id=principal_id,
                action='preview.edit.rejected',
                source_kind=source.kind,
                source_ref=src_key,
                before_version=before_version,
                auth_decision='allowed',
                scan_decision=f'{scan_outcome}:{scan_reason}',
                outcome='blocked',
                detail={'save_mode': req.save_mode},
            )
            raise PreviewForbiddenError(f'preview-edit-bp03r3-blocked:{scan_reason}')

        # Pre-validate mandatory baseline before reserving idempotency
        if req.save_mode == 'in_place_overwrite' and not req.expected_version_token:
            raise PreviewPreconditionRequiredError('preview-overwrite-requires-expected-version')

        # Atomically reserve idempotency slot with per-attempt fencing token before any external write side effect (P0-11)
        replayed, attempt_token = self._reserve_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            scope_id=scope_id,
            idempotency_key=req.idempotency_key,
            request_digest=req_digest,
        )
        if replayed is not None:
            return replayed

        new_version_token = ''
        new_revision_id: Optional[str] = None
        target_source_obj = source
        source_revision_id = source.revision_id if source.kind == 'delivery_revision' else None
        raw_src_sha = str(doc.get('_raw_sha256') or rep['content_digest'])

        try:
            # ── Mode A: In-Place Overwrite with Mandatory CAS ────────────────
            if req.save_mode == 'in_place_overwrite':
                if req.expected_version_token != before_version:
                    raise PreviewPreconditionFailedError(
                        'preview-cas-version-mismatch', status_code=409, current_version_token=before_version
                    )
                if source.kind == 'object_storage':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.object_storage.write_conditional(
                            conn,
                            source,
                            data,
                            expected_version_token=req.expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    # P1-09: Always refresh latest writable object (clear stale historical version_id)
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=w_res.get('bucket') or source.bucket,
                        object_key=w_res.get('object_key') or source.object_key,
                        version_id=None,
                    )
                elif source.kind == 'cloud_fs':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.cloud_fs.write_conditional(
                            conn,
                            source,
                            data,
                            expected_version_token=req.expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                elif source.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=source.session_id,
                        path=source.path,
                        data=data,
                        expected_version_token=req.expected_version_token,
                        create_only=False,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(data).hexdigest()[:32]}:{len(data)}'
                    )
                else:
                    raise PreviewMethodNotAllowedError('preview-source-not-writable-in-place')

                self._invalidate_source_state(tenant_id, scope_id, src_key, new_version_token=new_version_token)

            # ── Mode B: Save As New Delivery Revision ────────────────────────
            elif req.save_mode == 'save_as_new_revision':
                if self._delivery_publisher is None:
                    raise PreviewForbiddenError('delivery-publisher-unavailable')
                pub_res = self._delivery_publisher(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    session_id=source.session_id,
                    filename=doc['filename'],
                    data=data,
                    idempotency_key=req.idempotency_key,
                    source_revision_id=source_revision_id,
                    source_sha256=raw_src_sha,
                    title=req.title or doc['filename'],
                    description=req.description or f'Edited from {source_revision_id or doc["filename"]}',
                )
                new_revision_id = str(pub_res['revision_id'])
                new_version_token = f'rev:{new_revision_id}:{hashlib.sha256(data).hexdigest()[:24]}'
                target_source_obj = PreviewSource(
                    kind='delivery_revision',
                    session_id=source.session_id,
                    revision_id=new_revision_id,
                )

            # ── Mode C: Save As Copy (Create-Only Cross-Source Export) ───────
            else:
                assert req.target_source is not None
                target_source_obj = req.target_source
                if target_source_obj.kind in ('object_storage', 'cloud_fs') and not policy.allow_external_save_as:
                    raise PreviewForbiddenError('preview-policy-external-save-as-disabled')
                self._require_auth(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    action='export',
                    source=target_source_obj,
                    app_id=app_id,
                )
                if target_source_obj.kind == 'object_storage':
                    if target_source_obj.tenant_id != tenant_id:
                        raise PreviewForbiddenError('storage-cross-tenant-forbidden')
                    conn = self.governance.get_connection(tenant_id, target_source_obj.connection_id or '')
                    try:
                        w_res = self.object_storage.write_conditional(
                            conn, target_source_obj, data, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                        )
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=target_source_obj.tenant_id,
                        connection_id=target_source_obj.connection_id,
                        bucket=w_res.get('bucket') or target_source_obj.bucket,
                        object_key=w_res.get('object_key') or target_source_obj.object_key,
                        version_id=None,
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif target_source_obj.kind == 'cloud_fs':
                    if target_source_obj.tenant_id != tenant_id:
                        raise PreviewForbiddenError('storage-cross-tenant-forbidden')
                    conn = self.governance.get_connection(tenant_id, target_source_obj.connection_id or '')
                    try:
                        w_res = self.cloud_fs.write_conditional(
                            conn, target_source_obj, data, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                        )
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif target_source_obj.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    # P1-06: Re-resolve target session's authoritative app & verify target format edit policy
                    target_app_id = self._resolve_authoritative_app_id(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        source=target_source_obj,
                        requested_app_id=app_id,
                    )
                    target_policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=target_app_id)
                    if not target_policy.rule_for(new_det.format).allow_edit:
                        raise PreviewForbiddenError('preview-target-app-policy-edit-disabled')
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=target_source_obj.session_id,
                        path=target_source_obj.path,
                        data=data,
                        expected_version_token=None,
                        create_only=True,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(data).hexdigest()[:32]}:{len(data)}'
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                else:
                    raise PreviewContractError('preview-save-as-copy-invalid-target-kind')
        except (PreviewPreconditionFailedError, PreviewForbiddenError, PreviewContractError, PreviewMethodNotAllowedError, PreviewNotFoundError, StorageConflictError):
            # Clean deterministic pre-commit failure -> safe to mark failed & allow retry
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=req.idempotency_key,
                attempt_token=attempt_token,
                state='failed',
            )
            raise
        except BaseException:
            # NEW-P1-04: Ambiguous/unknown storage or transport failure -> do NOT blindly allow duplicate commit
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=req.idempotency_key,
                attempt_token=attempt_token,
                state='needs_reconciliation',
            )
            raise

        # P1-23: Always scope-bind fallback ETag & digest (never leak raw SHA-256 prefix on refresh failure)
        raw_new_sha = hashlib.sha256(data).hexdigest()
        scoped_new_digest = self.keys.derive_scope_hmac(tenant_id, scope_id, gen, f'digest|{raw_new_sha}')
        fallback_etag = f'"{self.keys.derive_scope_hmac(tenant_id, scope_id, gen, f"etag|{new_version_token}|{raw_new_sha}")[:32]}"'

        new_descriptor_id = descriptor_id
        new_etag = fallback_etag
        refresh_status = 'refreshed'
        preview_error: Optional[str] = None
        new_descriptor_doc: Optional[Dict[str, Any]] = None
        try:
            new_descriptor_doc = self.resolve_preview(
                tenant_id=tenant_id,
                principal_id=principal_id,
                source_payload=target_source_obj.to_dict(),
                app_id=app_id,
            )
            new_descriptor_id = str(new_descriptor_doc['descriptor_id'])
            new_etag = str(new_descriptor_doc['representation']['etag'])
            new_version_token = str(new_descriptor_doc['representation']['version_token'])
        except Exception as exc:
            refresh_status = 'unavailable'
            preview_error = str(exc)[:160]

        result = EditResult(
            ok=True,
            save_mode=req.save_mode,
            descriptor_id=new_descriptor_id,
            new_version_token=new_version_token,
            new_etag=new_etag,
            content_digest=scoped_new_digest,
            byte_length=len(data),
            preview_refresh_status=refresh_status,
            preview_error=preview_error,
            new_revision_id=new_revision_id,
            source_revision_id=source_revision_id,
            target_source=target_source_obj.to_dict(),
            idempotent_replay=False,
        ).to_dict()

        # Persist minimal non-content receipt (P0-03)
        self._finalize_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            idempotency_key=req.idempotency_key,
            attempt_token=attempt_token,
            state='committed',
            receipt=result,
        )
        if new_descriptor_doc is not None:
            result['descriptor'] = new_descriptor_doc

        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action=f'preview.edit.{req.save_mode}',
            source_kind=source.kind,
            source_ref=src_key,
            target_ref=_source_key(target_source_obj),
            before_version=before_version,
            after_version=new_version_token,
            auth_decision='allowed',
            scan_decision=f'{scan_outcome}:{scan_reason}',
            outcome='ok',
            detail={
                'preview_refresh_status': refresh_status,
                'source_revision_id': source_revision_id,
                'new_revision_id': new_revision_id,
            },
        )
        return result

    def _read_descriptor_raw_bytes(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_id: str,
        max_bytes: int,
    ) -> bytes:
        info = self.derived.get_chunked_object_info(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=generation,
            object_id=object_id,
        )
        total = int(info['total_bytes'])
        if total <= 0:
            return b''
        if total > max_bytes:
            raise PreviewContractError('office-patch-source-size-exceeded')
        chunks = list(
            self.derived.read_verified_range(
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=generation,
                object_id=object_id,
                start=0,
                end=total - 1,
            )
        )
        return b''.join(chunks)

    def get_office_edit_model(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
    ) -> Dict[str, Any]:
        """Extract version-bound, stable-locator OOXML edit model directly from encrypted stored source bytes."""
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action='read',
        )
        if doc.get('_office_fail_closed_pending') or doc.get('_office_fail_closed_blocked'):
            raise PreviewForbiddenError('office-fail-closed-edit-blocked')
        patch_cap = doc.get('office_patch')
        if not isinstance(patch_cap, Mapping):
            raise PreviewForbiddenError('office-native-patch-not-enabled')
        fmt = str(doc['representation']['format'])
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        chunk_obj_id = str(row['chunk_object_id'])
        max_src = int(patch_cap.get('max_source_bytes') or MAX_OFFICE_CALLBACK_BYTES)
        raw = self._read_descriptor_raw_bytes(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
            object_id=chunk_obj_id,
            max_bytes=max_src,
        )
        limits = OfficePatchLimits(max_source_bytes=max_src)
        model = extract_office_edit_model(raw, fmt, limits=limits)
        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'descriptor_id': descriptor_id,
            'filename': doc['filename'],
            'version_token': str(row['source_version_token']),
            'etag': str(row['opaque_etag']),
            'save_modes': list(patch_cap.get('save_modes') or ()),
            'model': model,
        }

    def apply_office_structured_patch(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        operations: Sequence[Mapping[str, Any]],
        save_mode: str = 'in_place_overwrite',
        expected_version_token: Optional[str] = None,
        if_match: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        target_filename: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Apply atomic structural OOXML edits with CAS, WOPI write-lock mutual exclusion, BP03R3 & idempotency."""
        if save_mode not in ('in_place_overwrite', 'save_as_new_revision', 'save_as_copy'):
            raise PreviewContractError('office-invalid-save-mode', save_mode)
        action_name = {
            'in_place_overwrite': 'edit_in_place',
            'save_as_new_revision': 'save_as_new_revision',
            'save_as_copy': 'save_as_copy',
        }[save_mode]
        if target_filename is not None:
            cleaned_fn = target_filename.strip()
            if not cleaned_fn or '/' in cleaned_fn or '\\' in cleaned_fn or cleaned_fn in ('.', '..') or any(ord(c) < 32 for c in cleaned_fn):
                raise PreviewContractError('office-invalid-target-filename', cleaned_fn)
            target_filename = cleaned_fn

        # Allow authorized idempotent replay even after the original descriptor was invalidated by a successful commit
        idem_clean = (idempotency_key or '').strip()[:128] or None
        patch_req_digest = hashlib.sha256(
            json.dumps(
                {
                    'descriptor_id': descriptor_id,
                    'save_mode': save_mode,
                    'expected_version_token': expected_version_token,
                    'target_filename': target_filename,
                    'operations': list(operations),
                },
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
        ).hexdigest()

        try:
            row, doc, source = self._load_authorized_descriptor(
                tenant_id=tenant_id,
                principal_id=principal_id,
                descriptor_id=descriptor_id,
                action=action_name,
            )
        except PreviewForbiddenError:
            if idem_clean:
                with self._lock:
                    d_row = self._db.execute(
                        'SELECT tenant_id, principal_id, scope_id, session_generation FROM preview_descriptors WHERE descriptor_id = ?',
                        (descriptor_id,),
                    ).fetchone()
                    i_row = self._db.execute(
                        'SELECT scope_id, request_digest, state, receipt_json FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                        (tenant_id, principal_id, idem_clean),
                    ).fetchone()
                if (
                    d_row is not None
                    and i_row is not None
                    and d_row['tenant_id'] == tenant_id
                    and d_row['principal_id'] == principal_id
                    and i_row['scope_id'] == d_row['scope_id']
                    and not self.keys.is_erased(tenant_id, str(d_row['scope_id']), int(d_row['session_generation']))
                    and i_row['state'] == 'committed'
                    and i_row['request_digest'] == patch_req_digest
                    and i_row['receipt_json']
                ):
                    return {**json.loads(i_row['receipt_json']), 'idempotent_replay': True}
            raise

        if doc.get('_office_fail_closed_pending') or doc.get('_office_fail_closed_blocked'):
            raise PreviewForbiddenError('office-fail-closed-edit-blocked')
        patch_cap = doc.get('office_patch')
        if not isinstance(patch_cap, Mapping):
            raise PreviewForbiddenError('office-native-patch-not-enabled')
        if save_mode not in (patch_cap.get('save_modes') or ()):
            raise PreviewForbiddenError('preview-save-mode-not-granted')

        # Enforce If-Match ETag check when provided
        stored_etag = str(row['opaque_etag'] or '')
        if if_match is not None and if_match.strip() and if_match.strip() != stored_etag:
            raise PreviewPreconditionFailedError(
                'preview-etag-mismatch',
                status_code=412,
                current_version_token=str(row['source_version_token']),
            )

        fmt = str(doc['representation']['format'])
        scope_id = str(row['scope_id'])
        src_key = str(row['source_key'])
        gen = int(row['session_generation'])
        chunk_obj_id = str(row['chunk_object_id'])
        max_src = int(patch_cap.get('max_source_bytes') or MAX_OFFICE_CALLBACK_BYTES)

        raw_before = self._read_descriptor_raw_bytes(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
            object_id=chunk_obj_id,
            max_bytes=max_src,
        )
        # Dual BP03R3 safety gate: verify input passes before patching (output verified again inside commit)
        in_outcome, in_reason, _ = check_content_safety(
            raw_before, fmt, subject=f'office_patch_in|{tenant_id}|{principal_id}|{src_key}'
        )
        if in_outcome != 'passed':
            raise PreviewForbiddenError(f'office-patch-input-bp03r3-blocked:{in_reason}')

        limits = OfficePatchLimits(max_source_bytes=max_src, max_output_bytes=max_src)
        patched = apply_office_patch(raw_before, fmt, operations, limits=limits)

        coord_id: Optional[str] = None

        def _lock_and_erasure_fence() -> None:
            if self.keys.is_erased(tenant_id, scope_id, gen):
                raise PreviewForbiddenError('preview-scope-erased')
            if save_mode == 'in_place_overwrite' and self.office_sessions.has_active_write_lock(
                tenant_id, src_key, exclude_coord_id=coord_id
            ):
                raise PreviewPreconditionFailedError(
                    'office-active-wopi-lock-conflict',
                    status_code=409,
                    current_version_token=str(row['source_version_token']),
                )

        # Hold shared per-source write mutex + persistent P0-07 coordination (`reserved -> dispatching -> committed/definitively_failed/outcome_unknown`)
        with self.office_sessions.source_write_lock(tenant_id, src_key):
            dispatched = False
            if save_mode == 'in_place_overwrite':
                try:
                    coord_id, _ = self.office_sessions.reserve_source_write(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        scope_id=scope_id,
                        writer_kind='ooxml_patch',
                        owner_id=principal_id,
                        expected_version_token=str(expected_version_token or row['source_version_token']),
                    )
                except Exception as exc:
                    if type(exc).__name__ == 'OfficeEngineError' and getattr(exc, 'status_code', None) == 409:
                        raise PreviewPreconditionFailedError(
                            getattr(exc, 'code', 'office-active-wopi-lock-conflict'),
                            status_code=409,
                            current_version_token=str(row['source_version_token']),
                        ) from exc
                    raise

            def _patch_on_dispatch() -> None:
                nonlocal dispatched
                if coord_id is not None:
                    self.office_sessions.mark_source_write_dispatching(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        coord_id=coord_id,
                    )
                    dispatched = True

            def _patch_on_outcome(final_state: str, target_ver: str, err_msg: str) -> None:
                if coord_id is not None:
                    self.office_sessions.finalize_source_write(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        coord_id=coord_id,
                        state=final_state,
                        target_version_token=target_ver,
                        last_error=err_msg,
                    )

            try:
                receipt = self.commit_office_binary_write(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    descriptor_id=descriptor_id,
                    raw_bytes=patched.raw_bytes,
                    save_mode=save_mode,
                    expected_version_token=expected_version_token,
                    target_filename=target_filename,
                    idempotency_key=idem_clean,
                    pre_commit_fence=_lock_and_erasure_fence,
                    on_storage_dispatch=_patch_on_dispatch if coord_id is not None else None,
                    on_storage_outcome=_patch_on_outcome if coord_id is not None else None,
                    allow_native_patch=True,
                    override_request_digest=patch_req_digest,
                    extra_receipt_fields={
                        'applied_count': patched.applied_count,
                        'modified_parts': list(patched.modified_parts),
                        'summary': patched.summary,
                    },
                )
            except BaseException as exc:
                if coord_id is not None and not dispatched:
                    self.office_sessions.finalize_source_write(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        coord_id=coord_id,
                        state='definitively_failed',
                        last_error=str(exc)[:160],
                    )
                raise
        return receipt

    def commit_office_binary_write(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        raw_bytes: bytes,
        save_mode: str,
        expected_version_token: Optional[str] = None,
        target_filename: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        pre_commit_fence: Optional[Callable[[], None]] = None,
        on_storage_dispatch: Optional[Callable[[], None]] = None,
        on_storage_outcome: Optional[Callable[[str, str, str], None]] = None,
        allow_native_patch: bool = False,
        override_request_digest: Optional[str] = None,
        extra_receipt_fields: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Commit an Office binary writeback (WOPI/ONLYOFFICE or Native OOXML Patch) with CAS + BP03R3 + Idempotency."""
        if save_mode not in ('in_place_overwrite', 'save_as_new_revision', 'save_as_copy'):
            raise PreviewContractError('office-invalid-save-mode', save_mode)
        action_name = {
            'in_place_overwrite': 'edit_in_place',
            'save_as_new_revision': 'save_as_new_revision',
            'save_as_copy': 'save_as_copy',
        }[save_mode]
        row, doc, source = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action=action_name,
        )
        app_id = row['app_id']
        scope_id = str(row['scope_id'])
        src_key = str(row['source_key'])
        before_version = str(row['source_version_token'])
        rep = doc['representation']
        edit_cap = doc.get('edit_capability') or {}
        patch_cap = doc.get('office_patch') if isinstance(doc.get('office_patch'), Mapping) else None

        # P1-02 & P1-11: Enforce fail-closed state, truncation, immutability, edit_mode & save_modes!
        if doc.get('_office_fail_closed_pending') or doc.get('_office_fail_closed_blocked'):
            raise PreviewForbiddenError('office-fail-closed-edit-blocked')
        if source.kind == 'delivery_revision' and save_mode == 'in_place_overwrite':
            raise PreviewMethodNotAllowedError('preview-immutable-delivery-cannot-overwrite-in-place')
        if save_mode == 'save_as_new_revision' and source.kind != 'delivery_revision':
            raise PreviewMethodNotAllowedError('preview-save-as-new-revision-requires-delivery-source')
        if doc.get('_source_truncated', rep.get('truncated')):
            raise PreviewPreconditionFailedError('preview-cannot-write-truncated-content', status_code=409)
        if allow_native_patch:
            if patch_cap is None:
                raise PreviewMethodNotAllowedError('office-native-patch-not-enabled')
            if save_mode not in (patch_cap.get('save_modes') or ()):
                raise PreviewForbiddenError('preview-save-mode-not-granted')
        else:
            if save_mode == 'in_place_overwrite' and edit_cap.get('edit_mode') != 'office_session':
                raise PreviewMethodNotAllowedError('office-descriptor-not-editable')
            if save_mode not in (edit_cap.get('save_modes') or ()):
                raise PreviewForbiddenError('preview-save-mode-not-granted')

        policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        max_bytes = min(policy.max_file_bytes, MAX_OFFICE_CALLBACK_BYTES)
        if allow_native_patch:
            max_bytes = min(max_bytes, OfficePatchLimits().max_output_bytes)
        if save_mode == 'in_place_overwrite' and source.kind == 'sandbox_file':
            max_bytes = min(max_bytes, SANDBOX_MAX_EDIT_BYTES)
        elif save_mode == 'save_as_new_revision':
            max_bytes = min(max_bytes, DELIVERY_MAX_BYTES)
        elif save_mode == 'save_as_copy' and source.kind == 'sandbox_file':
            max_bytes = min(max_bytes, SANDBOX_MAX_EDIT_BYTES)
        if len(raw_bytes) > max_bytes:
            raise PreviewContractError('office-write-exceeds-policy-limit')

        eff_filename = (target_filename or doc['filename']).strip() or doc['filename']
        if '/' in eff_filename or '\\' in eff_filename or eff_filename in ('.', '..') or any(ord(c) < 32 for c in eff_filename):
            raise PreviewContractError('office-invalid-target-filename', eff_filename)
        if save_mode == 'save_as_copy' and source.kind in ('cloud_fs', 'object_storage'):
            if not policy.allow_external_save_as:
                raise PreviewForbiddenError('preview-external-save-as-disabled')
            self._require_auth(
                tenant_id=tenant_id, principal_id=principal_id, action='export', source=source, app_id=app_id
            )
        new_det = detect_real_format(eff_filename, raw_bytes)
        if new_det.format not in WRITABLE_OFFICE_FORMATS or not new_det.safe_for_preview:
            raise PreviewForbiddenError(f'office-write-unsafe-or-invalid-format:{new_det.safety_reason or new_det.format}')
        if not policy.rule_for(new_det.format).allow_edit:
            raise PreviewForbiddenError('office-write-policy-disabled')
        if not allow_native_patch and not policy.office_engine.allow_office_edit:
            raise PreviewForbiddenError('office-write-policy-disabled')

        scan_outcome, scan_reason, _ = check_content_safety(
            raw_bytes, new_det.format, subject=f'office_write|{tenant_id}|{principal_id}|{src_key}'
        )
        if scan_outcome != 'passed':
            self.governance.append_audit(
                tenant_id=tenant_id,
                principal_id=principal_id,
                action='preview.office.write.rejected',
                source_kind=source.kind,
                source_ref=src_key,
                before_version=before_version,
                auth_decision='allowed',
                scan_decision=f'{scan_outcome}:{scan_reason}',
                outcome='blocked',
                detail={'save_mode': save_mode, 'format': new_det.format},
            )
            raise PreviewForbiddenError(f'office-write-bp03r3-blocked:{scan_reason}')

        if save_mode == 'in_place_overwrite' and not expected_version_token:
            raise PreviewPreconditionRequiredError('preview-overwrite-requires-expected-version')

        # P1-03: Governed atomic idempotency reservation (prevents duplicate writes on retries!)
        idem = (idempotency_key or f'office_{uuid4().hex}')[:128]
        req_digest = override_request_digest or hashlib.sha256(
            json.dumps(
                {
                    'descriptor_id': descriptor_id,
                    'save_mode': save_mode,
                    'target_filename': eff_filename,
                    'expected_version_token': expected_version_token,
                    'bytes_sha256': hashlib.sha256(raw_bytes).hexdigest(),
                },
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
        ).hexdigest()
        replayed, attempt_token = self._reserve_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            scope_id=scope_id,
            idempotency_key=idem,
            request_digest=req_digest,
        )
        if replayed is not None:
            if on_storage_outcome is not None:
                on_storage_outcome(
                    'committed',
                    str(replayed.get('new_version_token') or replayed.get('version_token') or ''),
                    'idempotent-replay',
                )
            return replayed

        new_version_token = ''
        new_revision_id: Optional[str] = None
        target_source_obj = source
        raw_src_sha = str(doc.get('_raw_sha256') or rep['content_digest'])

        storage_dispatched = False
        try:
            # P0-06 & P1-01: Execute caller-provided lock/erasure fence right before storage side effect!
            if pre_commit_fence is not None:
                pre_commit_fence()

            if save_mode == 'in_place_overwrite':
                if expected_version_token != before_version:
                    raise PreviewPreconditionFailedError(
                        'preview-cas-version-mismatch', status_code=409, current_version_token=before_version
                    )
                # P0-07: Persist `dispatching` state BEFORE initiating external storage write!
                if on_storage_dispatch is not None:
                    on_storage_dispatch()
                    storage_dispatched = True
                if source.kind == 'object_storage':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.object_storage.write_conditional(
                            conn,
                            source,
                            raw_bytes,
                            expected_version_token=expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=w_res.get('bucket') or source.bucket,
                        object_key=w_res.get('object_key') or source.object_key,
                        version_id=None,
                    )
                elif source.kind == 'cloud_fs':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.cloud_fs.write_conditional(
                            conn,
                            source,
                            raw_bytes,
                            expected_version_token=expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                elif source.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=source.session_id,
                        path=source.path,
                        data=raw_bytes,
                        expected_version_token=expected_version_token,
                        create_only=False,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(raw_bytes).hexdigest()[:32]}:{len(raw_bytes)}'
                    )
                else:
                    raise PreviewMethodNotAllowedError('preview-source-not-writable-in-place')

                self._invalidate_source_state(tenant_id, scope_id, src_key, new_version_token=new_version_token)

            elif save_mode == 'save_as_new_revision':
                if self._delivery_publisher is None:
                    raise PreviewForbiddenError('delivery-publisher-unavailable')
                pub_res = self._delivery_publisher(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    session_id=source.session_id,
                    filename=eff_filename,
                    data=raw_bytes,
                    idempotency_key=idem,
                    source_revision_id=source.revision_id,
                    source_sha256=raw_src_sha,
                    title=eff_filename,
                    description=f'Edited via Office engine from {source.revision_id or doc["filename"]}',
                )
                new_revision_id = str(pub_res['revision_id'])
                new_version_token = f'rev:{new_revision_id}:{hashlib.sha256(raw_bytes).hexdigest()[:24]}'
                target_source_obj = PreviewSource(
                    kind='delivery_revision',
                    session_id=source.session_id,
                    revision_id=new_revision_id,
                )

            else:
                if source.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    parent = str(PurePosixPath(source.path or '/').parent)
                    new_path = str(PurePosixPath(parent) / eff_filename)
                    target_source_obj = PreviewSource(kind='sandbox_file', session_id=source.session_id, path=new_path)
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=source.session_id,
                        path=new_path,
                        data=raw_bytes,
                        expected_version_token=None,
                        create_only=True,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(raw_bytes).hexdigest()[:32]}:{len(raw_bytes)}'
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif source.kind == 'cloud_fs':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    parent = str(PurePosixPath(source.relative_path or '').parent)
                    rel = eff_filename if parent in ('', '.') else f'{parent}/{eff_filename}'
                    target_source_obj = PreviewSource(
                        kind='cloud_fs', tenant_id=source.tenant_id, connection_id=source.connection_id, relative_path=rel
                    )
                    w_res = self.cloud_fs.write_conditional(
                        conn, target_source_obj, raw_bytes, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                    )
                    new_version_token = str(w_res['version_token'])
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif source.kind == 'object_storage':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    parent = str(PurePosixPath(source.object_key or '').parent)
                    key = eff_filename if parent in ('', '.') else f'{parent}/{eff_filename}'
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=source.bucket,
                        object_key=key,
                    )
                    w_res = self.object_storage.write_conditional(
                        conn, target_source_obj, raw_bytes, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                    )
                    new_version_token = str(w_res['version_token'])
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=w_res.get('bucket') or source.bucket,
                        object_key=w_res.get('object_key') or key,
                        version_id=None,
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                else:
                    raise PreviewContractError('office-save-as-copy-unsupported-source')
        except (
            PreviewPreconditionFailedError,
            PreviewPreconditionRequiredError,
            PreviewForbiddenError,
            PreviewContractError,
            PreviewMethodNotAllowedError,
            PreviewNotFoundError,
            StorageConflictError,
            RuntimeError,
        ) as exc:
            # Deterministic pre-commit rejection (including OfficeEngineError lock/erasure fence) -> mark failed
            if isinstance(exc, RuntimeError) and type(exc).__name__ != 'OfficeEngineError':
                if on_storage_outcome is not None:
                    on_storage_outcome('outcome_unknown' if storage_dispatched else 'definitively_failed', '', str(exc)[:160])
                self._finalize_idempotency(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    idempotency_key=idem,
                    attempt_token=attempt_token,
                    state='needs_reconciliation',
                )
                raise
            if on_storage_outcome is not None:
                on_storage_outcome('definitively_failed', '', str(exc)[:160])
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=idem,
                attempt_token=attempt_token,
                state='failed',
            )
            raise
        except BaseException as exc:
            if on_storage_outcome is not None:
                on_storage_outcome('outcome_unknown' if storage_dispatched else 'definitively_failed', '', str(exc)[:160])
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=idem,
                attempt_token=attempt_token,
                state='needs_reconciliation',
            )
            raise

        if on_storage_outcome is not None:
            on_storage_outcome('committed', new_version_token, '')

        # P1-C: Storage write already committed; refresh preview safely without ever leaving idempotency in_progress!
        # Never return the old/stale source descriptor_id if preview refresh fails.
        gen = int(row['session_generation'])
        raw_new_sha = hashlib.sha256(raw_bytes).hexdigest()
        fallback_etag = f'"{self.keys.derive_scope_hmac(tenant_id, scope_id, gen, f"etag|{new_version_token}|{raw_new_sha}")[:32]}"'
        new_descriptor_id: Optional[str] = None
        new_etag = fallback_etag
        final_version = new_version_token
        refresh_status = 'refreshed'
        preview_error: Optional[str] = None
        try:
            new_desc = self.resolve_preview(
                tenant_id=tenant_id,
                principal_id=principal_id,
                source_payload=target_source_obj.to_dict(),
                app_id=app_id,
            )
            new_descriptor_id = str(new_desc['descriptor_id'])
            final_version = str(new_desc['representation']['version_token'])
            new_etag = str(new_desc['representation']['etag'])
        except Exception as exc:
            refresh_status = 'unavailable'
            preview_error = str(exc)[:160]

        receipt = {
            'ok': True,
            'save_mode': save_mode,
            'descriptor_id': new_descriptor_id,
            'new_version_token': final_version,
            'new_etag': new_etag,
            'new_revision_id': new_revision_id,
            'preview_refresh_status': refresh_status,
            'preview_error': preview_error,
            **(dict(extra_receipt_fields) if extra_receipt_fields else {}),
        }
        self._finalize_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            idempotency_key=idem,
            attempt_token=attempt_token,
            state='committed',
            receipt=receipt,
        )
        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action=f'preview.office.write.{save_mode}',
            source_kind=source.kind,
            source_ref=src_key,
            target_ref=_source_key(target_source_obj),
            before_version=before_version,
            after_version=final_version,
            auth_decision='allowed',
            scan_decision=f'{scan_outcome}:{scan_reason}',
            outcome='ok',
            detail={
                'format': new_det.format,
                'new_revision_id': new_revision_id,
                'preview_refresh_status': refresh_status,
            },
        )
        return receipt

    # ── Governed Idempotency Reconciliation (`needs_reconciliation` Recovery) ─

    def list_pending_reconciliations(self, *, tenant_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 500))
        with self._lock:
            rows = self._db.execute(
                """
                SELECT tenant_id, principal_id, idempotency_key, scope_id, request_digest, state, created_at, updated_at
                FROM edit_idempotency
                WHERE tenant_id = ? AND state IN ('needs_reconciliation', 'in_progress')
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (tenant_id, safe_limit),
            ).fetchall()
        return [
            {
                'tenant_id': r['tenant_id'],
                'principal_id': r['principal_id'],
                'idempotency_key': r['idempotency_key'],
                'scope_id': r['scope_id'],
                'request_digest': r['request_digest'],
                'state': r['state'],
                'created_at': float(r['created_at']),
                'updated_at': float(r['updated_at']),
            }
            for r in rows
        ]

    def reconcile_edit_idempotency(
        self,
        *,
        tenant_id: str,
        target_principal_id: str,
        idempotency_key: str,
        resolution: str,
        actor_principal_id: str,
        reason: str = '',
        stale_in_progress_seconds: float = 300.0,
    ) -> Dict[str, Any]:
        """Explicit admin reconciliation for uncertain (`needs_reconciliation` / timed-out `in_progress`) edits."""
        if resolution not in ('mark_failed_retryable', 'mark_aborted'):
            raise PreviewContractError(f'preview-invalid-reconciliation-resolution:{resolution}')
        next_state = 'failed' if resolution == 'mark_failed_retryable' else 'aborted'
        now = time.time()
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('idempotency', (tenant_id, target_principal_id, idempotency_key))],
                    is_pg=(self._pg_conn is not None),
                )
                row = self._db.execute(
                    'SELECT scope_id, state, updated_at FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                    (tenant_id, target_principal_id, idempotency_key),
                ).fetchone()
                if row is None:
                    self._db.rollback()
                    raise PreviewNotFoundError('preview-idempotency-not-found')
                cur_state = str(row['state'])
                if cur_state == 'in_progress' and (now - float(row['updated_at'])) < float(stale_in_progress_seconds):
                    self._db.rollback()
                    raise PreviewPreconditionFailedError('preview-idempotency-still-active-in-progress', status_code=409)
                if cur_state not in ('needs_reconciliation', 'in_progress'):
                    self._db.rollback()
                    raise PreviewPreconditionFailedError(f'preview-idempotency-not-reconcilable:{cur_state}', status_code=409)
                cur = self._db.execute(
                    'UPDATE edit_idempotency SET state = ?, updated_at = ? WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ? AND state = ?',
                    (next_state, now, tenant_id, target_principal_id, idempotency_key, cur_state),
                )
                if cur.rowcount != 1:
                    self._db.rollback()
                    raise PreviewPreconditionFailedError('preview-idempotency-concurrent-state-change', status_code=409)
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise
        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='preview.edit.reconciled',
            source_kind='idempotency',
            source_ref=idempotency_key,
            before_version=cur_state,
            after_version=next_state,
            auth_decision='allowed',
            outcome='ok',
            detail={'target_principal_id': target_principal_id, 'resolution': resolution, 'reason': str(reason or '')[:160]},
        )
        return {
            'ok': True,
            'tenant_id': tenant_id,
            'principal_id': target_principal_id,
            'idempotency_key': idempotency_key,
            'previous_state': cur_state,
            'state': next_state,
        }

    # ── BP03R2 Erasure & Revocation Closure (User-Authorized vs Internal) ────

    def erase_session_previews(
        self,
        *,
        tenant_id: str,
        session_id: str,
        actor_principal_id: str,
        reason: str = 'bp03r2-session-erasure',
    ) -> Dict[str, Any]:
        """User/API-triggered erasure: enforces session ownership / erasure authorization (P0-02)."""
        self._require_auth(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='erase_session',
            source=PreviewSource(kind='sandbox_file', session_id=session_id, path='/__session__'),
        )
        return self.erase_session_previews_internal(
            tenant_id=tenant_id, session_id=session_id, actor_principal_id=actor_principal_id, reason=reason
        )

    def add_session_erasure_listener(self, listener: Callable[[str, str, str], None]) -> None:
        """Register a durable BP03R2 cascade hook invoked inside `keys.erase_scope` for session scopes.

        Running inside `SessionGenerationKeyStore`'s obligation executor ensures any cascade failure
        persists as `cleanup_pending` (never falsely reporting `verified_erased=True`) and retries
        automatically via `keys.retry_pending_cleanups()`.
        """
        with self._lock:
            if listener in self._session_erasure_listeners:
                return
            self._session_erasure_listeners.append(listener)

            def _obligation_hook(tenant_id: str, scope_id: str, _erased_gen: int) -> None:
                if scope_id.startswith('session:'):
                    listener(tenant_id, scope_id[len('session:'):], 'bp03r2-session-erasure')

            self.keys.add_cleanup_hook(_obligation_hook)

    def erase_session_previews_internal(
        self,
        *,
        tenant_id: str,
        session_id: str,
        actor_principal_id: str = 'system:erasure',
        reason: str = 'bp03r2-session-erasure',
    ) -> Dict[str, Any]:
        """System-internal erasure invoked from session teardown / compliance deletion."""
        scope_id = f'session:{session_id}'
        self.office_sessions.revoke_for_scope(tenant_id, scope_id)
        cancelled_jobs = self.derived.cancel_for_scope(tenant_id, scope_id, reason=reason)
        if cancelled_jobs:
            self._propagate_worker_cancel(tenant_id, cancelled_jobs)
        with self._lock:
            for lease in self._active_leases.values():
                if lease['tenant_id'] == tenant_id and lease['scope_id'] == scope_id:
                    lease['revoked'] = True
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    'UPDATE preview_range_leases SET revoked = 1 WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                )
                self._db.execute(
                    'UPDATE preview_descriptors SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                )
        status = self.keys.erase_scope(tenant_id, scope_id, reason=reason)
        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='preview.session.erased',
            source_kind='session',
            source_ref=session_id,
            auth_decision='allowed',
            outcome=status.get('state', 'access_blocked'),
            detail={
                'reason': reason[:160],
                'verified_erased': status.get('verified_erased', False),
                'pending_obligations': status.get('pending_obligations', 0),
            },
        )
        return status

    def get_session_erasure_status(
        self,
        *,
        tenant_id: str,
        session_id: str,
        actor_principal_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Query erasure status; enforces session ownership / audit permission when called via API (P0-02)."""
        if actor_principal_id is not None:
            self._require_auth(
                tenant_id=tenant_id,
                principal_id=actor_principal_id,
                action='erasure_status',
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path='/__session__'),
            )
        return self.keys.erasure_status(tenant_id, f'session:{session_id}')
