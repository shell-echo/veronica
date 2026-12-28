"""Unified Multi-Format Preview & Edit Application Service Façade (P2-01).

Composes `PreviewErasureMixin`, `PreviewIngestMixin`, and `PreviewOfficeFacadeMixin`
into the backward-compatible `PreviewService` Façade while preserving all legacy imports.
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



from veronica.preview_erasure import (
    PreviewErasureMixin,
    _PreviewWorkerHolderStore,
)
from veronica.preview_ingest import (
    PreviewIngestMixin,
    PreviewForbiddenError,
    PreviewNotFoundError,
    PreviewPreconditionFailedError,
    PreviewPreconditionRequiredError,
    PreviewMethodNotAllowedError,
    PreviewOverloadError,
    PreparedRangeStream,
    _source_key,
    _scope_id_for_source,
    _parse_etag_list,
    _if_match_satisfies,
    _if_none_match_matches,
)
from veronica.preview_office_facade import PreviewOfficeFacadeMixin


class PreviewService(
    PreviewErasureMixin,
    PreviewIngestMixin,
    PreviewOfficeFacadeMixin,
):
    """Unified Multi-Format Preview & Edit Application Service Façade."""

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
