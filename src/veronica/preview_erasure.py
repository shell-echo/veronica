"""BP03R2 preview plaintext tracking, worker holder tracking, and erasure orchestration (P2-01)."""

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



from veronica.preview_ingest import (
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


class PreviewErasureMixin:
    """Mixin encapsulating BP03R2 plaintext work obligations, worker purges, and session erasure."""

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
