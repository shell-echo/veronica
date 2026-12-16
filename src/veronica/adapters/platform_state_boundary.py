"""Framework-free shared multi-replica state store port for WorkOrders & Governed Modules.

Eliminates multi-replica split-brain on ephemeral local storage by persisting canonical
WorkOrder SQLite bundles and BP02 Governed Module admission stores behind a narrow,
integrity-verified `PlatformStateStorePort` Protocol.

Pure Python standard library (`sqlite3`, `gzip`, `base64`, `hashlib`, `json`); optional
PostgreSQL (`asyncpg`) implementation lives in `postgres_store_boundary.py`.
"""

from __future__ import annotations

import base64
import contextlib
try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None  # type: ignore[assignment]
import gzip
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
from typing import Dict, Iterator, List, Optional, Protocol, Sequence, Tuple, runtime_checkable


_SQLITE_HEADER_MAGIC = b'SQLite format 3\x00'


def _sha256_hex(raw: bytes) -> str:
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def checkpoint_sqlite_file(db_path: Path, *, busy_timeout_ms: int = 30000) -> Tuple[int, int, int]:
    """Flush SQLite WAL frames into the primary `.sqlite` file and fail closed if checkpoint is incomplete."""
    p = Path(db_path)
    if p.is_symlink() or not p.is_file():
        raise ValueError(f'platform-state-missing-store:{p.name}')
    timeout_s = max(0.001, float(busy_timeout_ms) / 1000.0)
    conn = sqlite3.connect(str(p), timeout=timeout_s)
    try:
        conn.execute(f'PRAGMA busy_timeout={int(busy_timeout_ms)}')
        row = conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
        if row is None or len(row) != 3:
            raise RuntimeError(f'platform-state-wal-checkpoint-failed:{p.name}')
        busy, log_frames, checkpointed = int(row[0]), int(row[1]), int(row[2])
        if busy != 0 or checkpointed < log_frames:
            raise RuntimeError(
                f'platform-state-wal-checkpoint-incomplete:{p.name}:'
                f'busy={busy},log={log_frames},checkpointed={checkpointed}'
            )
        return busy, log_frames, checkpointed
    finally:
        conn.close()


def _verify_sqlite_file_integrity(db_path: Path, label: str) -> None:
    """Verify a materialized SQLite file has a valid 16-byte SQLite header (non-empty) and passes `quick_check`."""
    with db_path.open('rb') as f:
        raw_head = f.read(len(_SQLITE_HEADER_MAGIC))
    if len(raw_head) < len(_SQLITE_HEADER_MAGIC) or raw_head != _SQLITE_HEADER_MAGIC:
        raise ValueError(f'platform-state-sqlite-corrupted:{label}')
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    try:
        rows = conn.execute('PRAGMA quick_check').fetchall()
        if rows != [('ok',)]:
            raise ValueError(f'platform-state-sqlite-corrupted:{label}')
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f'platform-state-sqlite-corrupted:{label}') from exc
    finally:
        conn.close()


def snapshot_sqlite_file_bytes(db_path: Path, *, checkpoint_timeout_ms: int = 200) -> bytes:
    """Capture a self-contained, integrity-verified SQLite snapshot.

    Attempts a verified `PRAGMA wal_checkpoint(TRUNCATE)` and holds a SQLite `SHARED`
    read transaction (`BEGIN DEFERRED` + `sqlite_master` read) across raw byte capture
    so uncontended snapshots are protected from torn writes while preserving exact
    byte-identity with the live store (for deterministic cross-replica audit digests).
    If any concurrent reader or writer prevents a complete WAL truncation or mutates
    the file/WAL, falls back atomically to the SQLite Online Backup API
    (`sqlite3.Connection.backup`) into a private temporary file, verifying
    `PRAGMA quick_check` before returning bytes.
    """
    p = Path(db_path)
    if p.is_symlink() or not p.is_file():
        raise ValueError(f'platform-state-missing-store:{p.name}')
    # Reject symlinked WAL/SHM sidecars before opening.
    for suffix in ('-wal', '-shm'):
        sidecar = Path(str(p) + suffix)
        if sidecar.is_symlink():
            raise ValueError(f'platform-state-symlink-forbidden:{sidecar.name}')
    with p.open('rb') as f:
        head = f.read(len(_SQLITE_HEADER_MAGIC))
    if len(head) < len(_SQLITE_HEADER_MAGIC) or head != _SQLITE_HEADER_MAGIC:
        raise ValueError(f'platform-state-sqlite-corrupted:{p.name}')

    wal_path = Path(str(p) + '-wal')
    fast_conn: Optional[sqlite3.Connection] = None
    try:
        fast_conn = sqlite3.connect(
            str(p),
            timeout=max(0.05, float(checkpoint_timeout_ms) / 1000.0),
            isolation_level=None,
        )
        fast_conn.execute(f'PRAGMA busy_timeout={int(checkpoint_timeout_ms)}')
        row = fast_conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
        if row is not None and len(row) == 3 and int(row[0]) == 0 and int(row[2]) >= int(row[1]):
            qc = fast_conn.execute('PRAGMA quick_check').fetchall()
            if qc != [('ok',)]:
                raise ValueError(f'platform-state-sqlite-corrupted:{p.name}')
            # Acquire a SHARED read lock while reading the checkpointed primary file.
            fast_conn.execute('BEGIN DEFERRED')
            try:
                fast_conn.execute('SELECT 1 FROM sqlite_master LIMIT 1').fetchone()
                st_before = p.stat()
                wal_empty_before = (not wal_path.exists()) or (wal_path.stat().st_size == 0)
                if wal_empty_before:
                    raw = p.read_bytes()
                    st_after = p.stat()
                    wal_empty_after = (not wal_path.exists()) or (wal_path.stat().st_size == 0)
                    stat_unchanged = (
                        st_before.st_ino == st_after.st_ino
                        and st_before.st_size == st_after.st_size
                        and st_before.st_mtime_ns == st_after.st_mtime_ns
                        and len(raw) == st_after.st_size
                        and len(raw) >= 28
                    )
                    header_unchanged = False
                    if stat_unchanged:
                        with p.open('rb') as vf:
                            hdr_after = vf.read(28)
                        header_unchanged = (hdr_after == raw[:28])
                    if wal_empty_after and stat_unchanged and header_unchanged:
                        return raw
            finally:
                try:
                    fast_conn.execute('ROLLBACK')
                except Exception:
                    pass
    except ValueError:
        raise
    except (sqlite3.OperationalError, OSError):
        pass
    except Exception as exc:
        raise ValueError(f'platform-state-sqlite-corrupted:{p.name}') from exc
    finally:
        if fast_conn is not None:
            fast_conn.close()

    with tempfile.TemporaryDirectory(prefix='veronica-sqlite-snap-') as td:
        snap_path = Path(td) / 'snapshot.sqlite'
        src_conn: Optional[sqlite3.Connection] = None
        dst_conn: Optional[sqlite3.Connection] = None
        try:
            src_conn = sqlite3.connect(str(p), timeout=30.0)
            src_conn.execute('PRAGMA busy_timeout=30000')
            dst_conn = sqlite3.connect(str(snap_path), timeout=30.0)
            src_conn.backup(dst_conn)
            chk = dst_conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
            if chk is None or len(chk) != 3 or int(chk[0]) != 0 or int(chk[2]) < int(chk[1]):
                raise RuntimeError(f'platform-state-backup-checkpoint-incomplete:{p.name}')
            qc = dst_conn.execute('PRAGMA quick_check').fetchall()
            if qc != [('ok',)]:
                raise ValueError(f'platform-state-sqlite-corrupted:{p.name}')
        except (ValueError, RuntimeError):
            raise
        except Exception as exc:
            raise ValueError(f'platform-state-sqlite-snapshot-failed:{p.name}') from exc
        finally:
            if dst_conn is not None:
                dst_conn.close()
            if src_conn is not None:
                src_conn.close()
        return snap_path.read_bytes()


def _remove_wal_sidecars(db_path: Path) -> None:
    for suffix in ('-wal', '-shm'):
        sidecar = Path(str(db_path) + suffix)
        if sidecar.is_symlink():
            raise ValueError(f'platform-state-symlink-forbidden:{sidecar.name}')
        if sidecar.exists():
            try:
                sidecar.unlink()
            except OSError:
                pass


def pack_workorder_stores(wo_dir: Path, expected_files: Sequence[str]) -> Tuple[str, str]:
    """Deterministically pack and hash consistent online-backup snapshots for a WorkOrder."""
    root = Path(wo_dir)
    payload: Dict[str, str] = {}
    for name in sorted(expected_files):
        if '/' in name or '\\' in name or '..' in name:
            raise ValueError(f'platform-state-invalid-store-name:{name}')
        db_path = root / name
        if db_path.is_symlink() or not db_path.is_file():
            raise ValueError(f'platform-state-missing-store:{name}')
        snap_bytes = snapshot_sqlite_file_bytes(db_path)
        payload[name] = base64.b64encode(snap_bytes).decode('ascii')
    raw_json = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    digest = _sha256_hex(raw_json)
    compressed = gzip.compress(raw_json, compresslevel=6, mtime=0)
    return base64.b64encode(compressed).decode('ascii'), digest


def unpack_workorder_stores(
    wo_dir: Path,
    stores_bundle_b64: str,
    expected_bundle_sha256: str,
    expected_files: Sequence[str],
) -> None:
    """Fail-closed verify and atomically materialize a WorkOrder SQLite store bundle."""
    root = Path(wo_dir)
    root.mkdir(parents=True, exist_ok=True)
    try:
        compressed = base64.b64decode(stores_bundle_b64.encode('ascii'), validate=True)
        raw_json = gzip.decompress(compressed)
    except Exception as exc:
        raise ValueError('platform-state-workorder-bundle-corrupted') from exc
    if _sha256_hex(raw_json) != expected_bundle_sha256:
        raise ValueError('platform-state-workorder-bundle-tampered')
    try:
        payload = json.loads(raw_json.decode('utf-8'))
    except Exception as exc:
        raise ValueError('platform-state-workorder-bundle-corrupted') from exc
    expected_set = set(expected_files)
    if type(payload) is not dict or set(payload.keys()) != expected_set:
        raise ValueError('platform-state-workorder-store-set-mismatch')

    decoded: Dict[str, bytes] = {}
    for name in sorted(expected_set):
        val = payload[name]
        if not isinstance(val, str):
            raise ValueError(f'platform-state-workorder-store-invalid:{name}')
        try:
            decoded[name] = base64.b64decode(val.encode('ascii'), validate=True)
        except Exception as exc:
            raise ValueError(f'platform-state-workorder-store-invalid:{name}') from exc

    # Pre-check every destination file and WAL sidecar for symlinks BEFORE writing any file.
    for name in decoded:
        dst = root / name
        if dst.is_symlink():
            raise ValueError(f'platform-state-symlink-forbidden:{name}')
        for suffix in ('-wal', '-shm'):
            sidecar = Path(str(dst) + suffix)
            if sidecar.is_symlink():
                raise ValueError(f'platform-state-symlink-forbidden:{sidecar.name}')

    staged: List[Tuple[Path, Path]] = []
    try:
        # Stage and verify SQLite integrity of ALL files before replacing ANY destination file.
        for name in sorted(decoded.keys()):
            raw_bytes = decoded[name]
            dst = root / name
            with tempfile.NamedTemporaryFile(
                mode='wb',
                dir=str(root),
                prefix=f'.{name}.sync.',
                delete=False,
            ) as tf:
                tf.write(raw_bytes)
                tmp = Path(tf.name)
            staged.append((tmp, dst))
            _verify_sqlite_file_integrity(tmp, name)
        for tmp, dst in staged:
            _remove_wal_sidecars(dst)
            os.replace(tmp, dst)
        staged.clear()
    finally:
        for tmp, _ in staged:
            try:
                tmp.unlink()
            except OSError:
                pass


def pack_module_bp02_store(db_path: Path) -> Tuple[str, str]:
    """Capture a consistent online-backup snapshot, compress, and hash a tenant's BP02 store."""
    p = Path(db_path)
    if p.is_symlink() or not p.is_file():
        raise ValueError('platform-state-module-store-missing')
    raw = snapshot_sqlite_file_bytes(p)
    digest = _sha256_hex(raw)
    compressed = gzip.compress(raw, compresslevel=6, mtime=0)
    return base64.b64encode(compressed).decode('ascii'), digest


def unpack_module_bp02_store(db_path: Path, bp02_db_b64: str, expected_sha256: str) -> None:
    """Fail-closed verify and atomically materialize a tenant's BP02 SQLite store."""
    p = Path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.is_symlink():
        raise ValueError('platform-state-symlink-forbidden:bp02_formal_admission.sqlite')
    for suffix in ('-wal', '-shm'):
        sidecar = Path(str(p) + suffix)
        if sidecar.is_symlink():
            raise ValueError(f'platform-state-symlink-forbidden:{sidecar.name}')
    try:
        compressed = base64.b64decode(bp02_db_b64.encode('ascii'), validate=True)
        raw = gzip.decompress(compressed)
    except Exception as exc:
        raise ValueError('platform-state-module-store-corrupted') from exc
    if _sha256_hex(raw) != expected_sha256:
        raise ValueError('platform-state-module-store-tampered')
    tmp: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='wb',
            dir=str(p.parent),
            prefix=f'.{p.name}.sync.',
            delete=False,
        ) as tf:
            tf.write(raw)
            tmp = Path(tf.name)
        _verify_sqlite_file_integrity(tmp, 'bp02_formal_admission.sqlite')
        _remove_wal_sidecars(p)
        os.replace(tmp, p)
        tmp = None
    finally:
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass


@runtime_checkable
class PlatformStateStorePort(Protocol):
    """Shared multi-replica state store port for WorkOrders and Governed Modules."""

    def workorder_lock(self, tenant_id: str, work_order_id: str) -> contextlib.AbstractContextManager:
        ...

    def module_lock(self, tenant_id: str) -> contextlib.AbstractContextManager:
        ...

    def list_work_orders(self, tenant_id: str, principal_id: str) -> List[str]:
        ...

    def get_work_order_owner(self, tenant_id: str, work_order_id: str) -> Optional[str]:
        ...

    def get_work_order_version(self, tenant_id: str, work_order_id: str) -> Optional[int]:
        ...

    def load_work_order_state(self, tenant_id: str, work_order_id: str) -> Optional[dict]:
        ...

    def save_work_order_state(
        self,
        *,
        tenant_id: str,
        work_order_id: str,
        principal_id: str,
        owner_metadata_json: str,
        owner_digest: str,
        stores_bundle_b64: str,
        bundle_sha256: str,
        expected_version: Optional[int] = None,
    ) -> int:
        ...

    def get_module_state_version(self, tenant_id: str) -> Optional[int]:
        ...

    def load_module_state(self, tenant_id: str) -> Optional[dict]:
        ...

    def save_module_state(
        self,
        *,
        tenant_id: str,
        clock_value: int,
        pointers_json: str,
        bp02_db_b64: str,
        bp02_db_sha256: str,
        expected_version: Optional[int] = None,
    ) -> int:
        ...

    def close(self) -> None:
        ...


_GLOBAL_SQLITE_LOCK_GUARD = threading.Lock()
_GLOBAL_SQLITE_SCOPE_LOCKS: Dict[Tuple[str, str], threading.RLock] = {}


class SqliteSharedPlatformStateStore:
    """Pure-stdlib shared SQLite WAL implementation of `PlatformStateStorePort`."""

    def __init__(self, db_path: Path) -> None:
        raw_p = Path(db_path)
        if raw_p.is_symlink():
            raise ValueError('platform-state-symlink-forbidden')
        p = raw_p.resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        self._db_path = p
        self._lock = threading.RLock()
        self._held_flock_depth: Dict[str, int] = {}
        self._closed = False
        self._conn = sqlite3.connect(str(p), timeout=30.0, check_same_thread=False)
        self._conn.execute('PRAGMA journal_mode=WAL')
        self._conn.execute('PRAGMA synchronous=FULL')
        self._conn.execute('PRAGMA busy_timeout=30000')
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS veronica_workorder_state (
                    tenant_id TEXT NOT NULL,
                    work_order_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    owner_metadata_json TEXT NOT NULL,
                    owner_digest TEXT NOT NULL,
                    stores_bundle_b64 TEXT NOT NULL,
                    bundle_sha256 TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1,
                    PRIMARY KEY (tenant_id, work_order_id)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS veronica_module_state (
                    tenant_id TEXT NOT NULL PRIMARY KEY,
                    clock_value INTEGER NOT NULL,
                    pointers_json TEXT NOT NULL,
                    bp02_db_b64 TEXT NOT NULL,
                    bp02_db_sha256 TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1
                )
                """
            )

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError('platform-state-store-closed')

    @contextlib.contextmanager
    def _scoped_lock(self, scope: str) -> Iterator[None]:
        self._require_open()
        proc_key = (str(self._db_path), scope)
        with _GLOBAL_SQLITE_LOCK_GUARD:
            rlock = _GLOBAL_SQLITE_SCOPE_LOCKS.get(proc_key)
            if rlock is None:
                rlock = threading.RLock()
                _GLOBAL_SQLITE_SCOPE_LOCKS[proc_key] = rlock
        with rlock:
            lock_fd = None
            depth = self._held_flock_depth.get(scope, 0)
            if depth == 0 and fcntl is not None:
                scope_hash = hashlib.sha256(scope.encode('utf-8')).hexdigest()[:16]
                lock_file = self._db_path.parent / f'.{self._db_path.name}.{scope_hash}.lock'
                if lock_file.is_symlink():
                    raise ValueError('platform-state-symlink-forbidden')
                lock_fd = os.open(str(lock_file), os.O_CREAT | os.O_RDWR, 0o600)
                try:
                    fcntl.flock(lock_fd, fcntl.LOCK_EX)
                except Exception:
                    os.close(lock_fd)
                    raise
            self._held_flock_depth[scope] = depth + 1
            try:
                yield
            finally:
                new_depth = self._held_flock_depth.get(scope, 1) - 1
                if new_depth <= 0:
                    self._held_flock_depth.pop(scope, None)
                else:
                    self._held_flock_depth[scope] = new_depth
                if lock_fd is not None:
                    try:
                        fcntl.flock(lock_fd, fcntl.LOCK_UN)
                    finally:
                        os.close(lock_fd)

    @contextlib.contextmanager
    def workorder_lock(self, tenant_id: str, work_order_id: str) -> Iterator[None]:
        with self._scoped_lock(f'wo:{tenant_id}:{work_order_id}'):
            yield

    @contextlib.contextmanager
    def module_lock(self, tenant_id: str) -> Iterator[None]:
        with self._scoped_lock(f'mod:{tenant_id}'):
            yield

    def list_work_orders(self, tenant_id: str, principal_id: str) -> List[str]:
        with self._lock:
            self._require_open()
            rows = self._conn.execute(
                """
                SELECT work_order_id FROM veronica_workorder_state
                WHERE tenant_id = ? AND principal_id = ?
                ORDER BY work_order_id ASC
                """,
                (tenant_id, principal_id),
            ).fetchall()
            return [str(r[0]) for r in rows]

    def get_work_order_owner(self, tenant_id: str, work_order_id: str) -> Optional[str]:
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT principal_id FROM veronica_workorder_state
                WHERE tenant_id = ? AND work_order_id = ?
                """,
                (tenant_id, work_order_id),
            ).fetchone()
            return None if row is None else str(row[0])

    def get_work_order_version(self, tenant_id: str, work_order_id: str) -> Optional[int]:
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT version FROM veronica_workorder_state
                WHERE tenant_id = ? AND work_order_id = ?
                """,
                (tenant_id, work_order_id),
            ).fetchone()
            return None if row is None else int(row[0])

    def load_work_order_state(self, tenant_id: str, work_order_id: str) -> Optional[dict]:
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT principal_id, owner_metadata_json, owner_digest,
                       stores_bundle_b64, bundle_sha256, version
                FROM veronica_workorder_state
                WHERE tenant_id = ? AND work_order_id = ?
                """,
                (tenant_id, work_order_id),
            ).fetchone()
            if row is None:
                return None
            return {
                'tenant_id': tenant_id,
                'work_order_id': work_order_id,
                'principal_id': str(row[0]),
                'owner_metadata_json': str(row[1]),
                'owner_digest': str(row[2]),
                'stores_bundle_b64': str(row[3]),
                'bundle_sha256': str(row[4]),
                'version': int(row[5]),
            }

    def save_work_order_state(
        self,
        *,
        tenant_id: str,
        work_order_id: str,
        principal_id: str,
        owner_metadata_json: str,
        owner_digest: str,
        stores_bundle_b64: str,
        bundle_sha256: str,
        expected_version: Optional[int] = None,
    ) -> int:
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                cur = self._conn.execute(
                    """
                    SELECT principal_id, version FROM veronica_workorder_state
                    WHERE tenant_id = ? AND work_order_id = ?
                    """,
                    (tenant_id, work_order_id),
                ).fetchone()
                cur_ver = 0 if cur is None else int(cur[1])
                if expected_version is not None and cur_ver != expected_version:
                    raise RuntimeError('platform-state-version-conflict')
                if cur is None:
                    new_ver = 1
                    self._conn.execute(
                        """
                        INSERT INTO veronica_workorder_state (
                            tenant_id, work_order_id, principal_id, owner_metadata_json,
                            owner_digest, stores_bundle_b64, bundle_sha256, version
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            tenant_id,
                            work_order_id,
                            principal_id,
                            owner_metadata_json,
                            owner_digest,
                            stores_bundle_b64,
                            bundle_sha256,
                            new_ver,
                        ),
                    )
                else:
                    if str(cur[0]) != principal_id:
                        raise PermissionError('cross-principal-access-denied')
                    new_ver = cur_ver + 1
                    self._conn.execute(
                        """
                        UPDATE veronica_workorder_state
                        SET owner_metadata_json = ?, owner_digest = ?,
                            stores_bundle_b64 = ?, bundle_sha256 = ?, version = ?
                        WHERE tenant_id = ? AND work_order_id = ?
                        """,
                        (
                            owner_metadata_json,
                            owner_digest,
                            stores_bundle_b64,
                            bundle_sha256,
                            new_ver,
                            tenant_id,
                            work_order_id,
                        ),
                    )
                self._conn.commit()
                return new_ver
            except Exception:
                self._conn.rollback()
                raise

    def get_module_state_version(self, tenant_id: str) -> Optional[int]:
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                'SELECT version FROM veronica_module_state WHERE tenant_id = ?',
                (tenant_id,),
            ).fetchone()
            return None if row is None else int(row[0])

    def load_module_state(self, tenant_id: str) -> Optional[dict]:
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT clock_value, pointers_json, bp02_db_b64, bp02_db_sha256, version
                FROM veronica_module_state
                WHERE tenant_id = ?
                """,
                (tenant_id,),
            ).fetchone()
            if row is None:
                return None
            return {
                'tenant_id': tenant_id,
                'clock_value': int(row[0]),
                'pointers_json': str(row[1]),
                'bp02_db_b64': str(row[2]),
                'bp02_db_sha256': str(row[3]),
                'version': int(row[4]),
            }

    def save_module_state(
        self,
        *,
        tenant_id: str,
        clock_value: int,
        pointers_json: str,
        bp02_db_b64: str,
        bp02_db_sha256: str,
        expected_version: Optional[int] = None,
    ) -> int:
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                cur = self._conn.execute(
                    'SELECT version FROM veronica_module_state WHERE tenant_id = ?',
                    (tenant_id,),
                ).fetchone()
                cur_ver = 0 if cur is None else int(cur[0])
                if expected_version is not None and cur_ver != expected_version:
                    raise RuntimeError('platform-state-version-conflict')
                if cur is None:
                    new_ver = 1
                    self._conn.execute(
                        """
                        INSERT INTO veronica_module_state (
                            tenant_id, clock_value, pointers_json, bp02_db_b64, bp02_db_sha256, version
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (tenant_id, clock_value, pointers_json, bp02_db_b64, bp02_db_sha256, new_ver),
                    )
                else:
                    new_ver = cur_ver + 1
                    self._conn.execute(
                        """
                        UPDATE veronica_module_state
                        SET clock_value = ?, pointers_json = ?, bp02_db_b64 = ?,
                            bp02_db_sha256 = ?, version = ?
                        WHERE tenant_id = ?
                        """,
                        (clock_value, pointers_json, bp02_db_b64, bp02_db_sha256, new_ver, tenant_id),
                    )
                self._conn.commit()
                return new_ver
            except Exception:
                self._conn.rollback()
                raise

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()
