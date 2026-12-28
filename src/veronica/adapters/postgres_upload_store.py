"""Shared PostgreSQL chunked upload store over lazy Apache-2.0 `asyncpg` (P1-20).

Provides multi-replica persistence parity for `veronica.uploads.UploadStore`:
  - Stores upload metadata in `veronica_uploads` and raw chunk bytes in `veronica_upload_chunks`
    (`BYTEA`), scoped to `(tenant, sid, principal, request)`.
  - Uses an atomic `INSTALLING` owner-epoch claim (`install_owner`, `install_epoch`,
    `install_lease_until`) inside a row-locked PostgreSQL transaction (`SELECT ... FOR UPDATE`)
    to strictly prevent dual-replica duplicate sandbox installation on concurrent `/complete` calls.
  - Shares the consolidated `PostgresRuntimeLoop` and `schema_init` async-close lifecycle.
  - Zero mandatory external dependencies: `asyncpg` is imported lazily only when no custom
    `pool_factory` is supplied.
"""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import struct
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib import parse as urlparse
from uuid import uuid4

from veronica.adapters.document_conversion_boundary import FORMATS, convert
from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.uploads import CHUNK, LIMIT, put_file


def _upload_schema_lock_keys() -> Tuple[int, int]:
    digest = hashlib.sha256(b'veronica:uploads:pg:schema:v1').digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_SCHEMA_LOCK_KEYS = _upload_schema_lock_keys()


def validate_upload_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('upload-postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('upload-postgres-invalid-dsn')
    return cleaned


POSTGRES_UPLOAD_SCHEMA_STATEMENTS: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS veronica_uploads (
        id TEXT PRIMARY KEY,
        tenant TEXT NOT NULL,
        sid TEXT NOT NULL,
        principal TEXT NOT NULL,
        request TEXT NOT NULL,
        spec TEXT NOT NULL,
        expires BIGINT NOT NULL,
        state TEXT NOT NULL DEFAULT 'UPLOADING',
        install_owner TEXT NOT NULL DEFAULT '',
        install_epoch BIGINT NOT NULL DEFAULT 0,
        install_lease_until BIGINT NOT NULL DEFAULT 0,
        result TEXT,
        grant_id TEXT NOT NULL,
        UNIQUE (tenant, sid, principal, request)
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_veronica_uploads_owner ON veronica_uploads (tenant, sid, principal)',
    'CREATE INDEX IF NOT EXISTS idx_veronica_uploads_grant ON veronica_uploads (tenant, grant_id)',
    'CREATE INDEX IF NOT EXISTS idx_veronica_uploads_expires ON veronica_uploads (expires)',
    """
    CREATE TABLE IF NOT EXISTS veronica_upload_chunks (
        id TEXT NOT NULL REFERENCES veronica_uploads(id) ON DELETE CASCADE,
        idx INTEGER NOT NULL,
        data BYTEA NOT NULL,
        PRIMARY KEY (id, idx)
    )
    """,
)


def _enter_upload_lock(lock: Any) -> Any:
    """Support either a lock factory (re-acquiring from a ref-counted lock pool) or a direct context manager."""
    return lock() if callable(lock) else lock


class PostgresUploadStore:
    """Multi-replica PostgreSQL-backed chunked upload store with owner-epoch install fencing (P1-20)."""

    is_postgres: bool = True

    def __init__(
        self,
        dsn: str,
        *,
        clock: Callable[[], float] = time.time,
        lifecycle: Optional[Any] = None,
        replica_id: Optional[str] = None,
        install_lease_seconds: int = 120,
        connect_timeout: float = 10.0,
        command_timeout: float = 30.0,
        pool_factory: Optional[Any] = None,
    ) -> None:
        self._dsn = validate_upload_postgres_dsn(dsn)
        self.clock = clock
        self._lifecycle = lifecycle
        self._replica_id = str(replica_id).strip() if replica_id else f'uprep_{uuid4().hex}'
        self._install_lease_seconds = max(5, int(install_lease_seconds))
        self._connect_timeout = float(connect_timeout)
        self._command_timeout = float(command_timeout)
        self._pool_factory = pool_factory
        if pool_factory is None:
            try:
                import asyncpg  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError('upload-postgres-store-requires-asyncpg') from exc
            self._asyncpg = asyncpg
        else:
            self._asyncpg = None

        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix='pg-document')
        self.stop = threading.Event()
        self.guard = threading.Lock()
        self.worker: Optional[threading.Thread] = None
        self._closed = False
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            connect_timeout=self._connect_timeout,
            command_timeout=self._command_timeout,
            pool_factory=pool_factory,
        )
        self._pg_pool: Any = None

        if self._lifecycle is not None:
            self._lifecycle.register_drain_hook(self.signal_stop)
        try:
            self._run(self._init_pool_and_schema())
        except BaseException:
            self.close()
            raise

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('upload-postgres-store-closed')
        eff = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff)

    async def _init_pool_and_schema(self) -> None:
        assert self._pool_handle is not None
        self._pg_pool = await self._pool_handle.get_pool()
        if self._pool_factory is not None:
            schema_pool = self._pg_pool
            schema_handle: Optional[PostgresPoolHandle] = None
        else:
            schema_handle = self._runtime_loop.acquire_pool(
                self._dsn,
                profile='schema_init',
                connect_timeout=self._connect_timeout,
                command_timeout=self._command_timeout,
            )
            schema_pool = await schema_handle.get_pool()
        try:
            async with schema_pool.acquire() as conn:
                await conn.execute('SELECT pg_advisory_lock($1, $2)', _SCHEMA_LOCK_KEYS[0], _SCHEMA_LOCK_KEYS[1])
                try:
                    for stmt in POSTGRES_UPLOAD_SCHEMA_STATEMENTS:
                        await conn.execute(stmt)
                finally:
                    await conn.execute('SELECT pg_advisory_unlock($1, $2)', _SCHEMA_LOCK_KEYS[0], _SCHEMA_LOCK_KEYS[1])
        finally:
            if schema_handle is not None:
                await schema_handle.aclose()

    def signal_stop(self) -> None:
        self.stop.set()

    def _start(self) -> None:
        with self.guard:
            if self.worker is not None or self.stop.is_set() or self._closed:
                return
            lease = (
                self._lifecycle.try_acquire_background_lease(interruptible=True)
                if self._lifecycle is not None
                else None
            )
            if self._lifecycle is not None and lease is None:
                return

            def _sweep_entry() -> None:
                try:
                    self._sweep()
                finally:
                    if lease is not None:
                        lease.release()

            worker = threading.Thread(target=_sweep_entry, daemon=True, name='pg-upload-expiry')
            try:
                worker.start()
            except BaseException:
                if lease is not None:
                    lease.release()
                raise
            self.worker = worker

    async def _purge_expired_async(self, conn: Any, now: int) -> None:
        await conn.execute('DELETE FROM veronica_uploads WHERE expires <= $1', now)

    def _sweep(self) -> None:
        while not self.stop.wait(60):
            if self._closed:
                return
            try:
                now = int(self.clock())

                async def _do_sweep() -> None:
                    async with self._pg_pool.acquire() as conn:
                        async with conn.transaction():
                            await self._purge_expired_async(conn, now)

                self._run(_do_sweep())
            except Exception:
                continue

    def close(self) -> None:
        with self.guard:
            if self._closed:
                return
            self._closed = True
            self.stop.set()
            pool_handle = self._pool_handle
            self._pool_handle = None
        self.pool.shutdown(wait=False, cancel_futures=True)
        self._pg_pool = None
        if pool_handle is not None:
            try:
                pool_handle.close()
            except Exception:
                pass

    def erase(self, tenant: str, sid: str) -> None:
        async def _op() -> None:
            async with self._pg_pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('DELETE FROM veronica_uploads WHERE tenant = $1 AND sid = $2', tenant, sid)

        self._run(_op())

    def revoke(self, tenant: str, grant: str) -> None:
        async def _op() -> None:
            async with self._pg_pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('DELETE FROM veronica_uploads WHERE tenant = $1 AND grant_id = $2', tenant, grant)

        self._run(_op())

    def _create(self, owner: Tuple[str, str, str], payload: Dict[str, Any], grant: str) -> Dict[str, Any]:
        if set(payload) != {'filename', 'size', 'sha256', 'idempotency_key'}:
            raise ValueError('invalid-upload')
        name, size, digest, key = (payload[k] for k in ('filename', 'size', 'sha256', 'idempotency_key'))
        if (
            not isinstance(name, str)
            or not re.fullmatch(r'[\w.() -]+', name)
            or name in ('.', '..')
            or len(name.encode()) > 160
            or type(size) is not int
            or not 0 <= size <= LIMIT
            or not isinstance(key, str)
            or not re.fullmatch(r'[\w-]{1,100}', key)
            or not isinstance(digest, str)
            or not re.fullmatch('[a-f0-9]{64}', digest)
        ):
            raise ValueError('invalid-upload-spec')
        spec = json.dumps(payload, sort_keys=True)
        now = int(self.clock())
        tenant, sid, principal = owner

        async def _op() -> Dict[str, Any]:
            async with self._pg_pool.acquire() as conn:
                async with conn.transaction():
                    lock_digest = hashlib.sha256(f'veronica:uploads:owner:{tenant}:{sid}:{principal}'.encode('utf-8')).digest()
                    lk1, lk2 = struct.unpack('>ii', lock_digest[:8])
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', int(lk1), int(lk2))
                    await self._purge_expired_async(conn, now)
                    rows = await conn.fetch(
                        'SELECT id, request, spec, expires FROM veronica_uploads WHERE tenant = $1 AND sid = $2 AND principal = $3',
                        tenant,
                        sid,
                        principal,
                    )
                    for row in rows:
                        if str(row['request']) == key:
                            if str(row['spec']) != spec:
                                raise ValueError('upload-request-conflict')
                            return {'upload_id': str(row['id']), 'expires': int(row['expires']), 'chunk_size': CHUNK}
                    if len(rows) >= 64 or sum(int(json.loads(str(r['spec']))['size']) for r in rows) + size > (64 << 20):
                        raise ValueError('upload-quota')
                    uid = 'up_' + uuid4().hex
                    expires = now + 3600
                    await conn.execute(
                        """
                        INSERT INTO veronica_uploads (
                            id, tenant, sid, principal, request, spec, expires,
                            state, install_owner, install_epoch, install_lease_until, result, grant_id
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, 'UPLOADING', '', 0, 0, NULL, $8)
                        """,
                        uid,
                        tenant,
                        sid,
                        principal,
                        key,
                        spec,
                        expires,
                        grant,
                    )
                    return {'upload_id': uid, 'expires': expires, 'chunk_size': CHUNK}

        return self._run(_op())

    def dispatch(
        self,
        owner: Tuple[str, str, str],
        route: List[str],
        payload: Dict[str, Any],
        execute: Any,
        lock: Any,
        authorize: Callable[[], str],
        *,
        delete: bool = False,
    ) -> Dict[str, Any]:
        self._start()
        tenant, sid, principal = owner
        with _enter_upload_lock(lock):
            grant = authorize()
            if not route and not delete:
                return self._create(owner, payload, grant)
            uid = route[0]
            now = int(self.clock())

            # 1. Cancel / Delete upload
            if delete and len(route) == 1:
                async def _del_op() -> Dict[str, Any]:
                    async with self._pg_pool.acquire() as conn:
                        async with conn.transaction():
                            await self._purge_expired_async(conn, now)
                            row = await conn.fetchrow(
                                'SELECT grant_id, state, result FROM veronica_uploads WHERE id = $1 AND tenant = $2 AND sid = $3 AND principal = $4 FOR UPDATE',
                                uid, tenant, sid, principal,
                            )
                            if not row or str(row['grant_id']) != grant:
                                raise FileNotFoundError('upload-not-found')
                            if row['result'] or str(row['state']) in ('INSTALLING', 'READY'):
                                raise ValueError('upload-already-completed')
                            await conn.execute('DELETE FROM veronica_uploads WHERE id = $1', uid)
                            return {'cancelled': True}

                return self._run(_del_op())

            # 2. Upload chunk (BYTEA in veronica_upload_chunks)
            if route[1:] == ['chunks'] and not delete:
                if set(payload) != {'index', 'content_base64'}:
                    raise ValueError('invalid-upload-chunk')
                index = payload['index']
                encoded = payload['content_base64']
                if type(index) is not int or not isinstance(encoded, str):
                    raise ValueError('invalid-upload-index')
                raw = base64.b64decode(encoded, validate=True)
                if base64.b64encode(raw).decode() != encoded:
                    raise ValueError('invalid-upload-chunk-size')

                async def _chunk_op() -> Dict[str, Any]:
                    async with self._pg_pool.acquire() as conn:
                        async with conn.transaction():
                            await self._purge_expired_async(conn, now)
                            row = await conn.fetchrow(
                                'SELECT grant_id, spec, state, result FROM veronica_uploads WHERE id = $1 AND tenant = $2 AND sid = $3 AND principal = $4 FOR UPDATE',
                                uid, tenant, sid, principal,
                            )
                            if not row or str(row['grant_id']) != grant:
                                raise FileNotFoundError('upload-not-found')
                            if row['result'] or str(row['state']) != 'UPLOADING':
                                raise ValueError('invalid-upload-chunk')
                            spec = json.loads(str(row['spec']))
                            size = int(spec['size'])
                            if not (0 <= index * CHUNK < size):
                                raise ValueError('invalid-upload-index')
                            if len(raw) != min(CHUNK, size - index * CHUNK):
                                raise ValueError('invalid-upload-chunk-size')
                            await conn.execute(
                                'INSERT INTO veronica_upload_chunks (id, idx, data) VALUES ($1, $2, $3) ON CONFLICT (id, idx) DO NOTHING',
                                uid, index, raw,
                            )
                            existing = await conn.fetchrow(
                                'SELECT data FROM veronica_upload_chunks WHERE id = $1 AND idx = $2',
                                uid, index,
                            )
                            if existing is None or bytes(existing['data']) != raw:
                                raise ValueError('upload-chunk-conflict')
                            return {'upload_id': uid, 'index': index}

                return self._run(_chunk_op())

            if route[1:] != ['complete'] or payload or delete:
                raise ValueError('invalid-upload-operation')

            # 3. Complete: Atomically claim `INSTALLING` with owner-epoch fencing so dual replicas NEVER duplicate-install!
            async def _claim_install() -> Tuple[Optional[Dict[str, Any]], int, Dict[str, Any], bytes]:
                async with self._pg_pool.acquire() as conn:
                    async with conn.transaction():
                        await self._purge_expired_async(conn, now)
                        row = await conn.fetchrow(
                            """
                            SELECT grant_id, spec, state, install_owner, install_epoch, install_lease_until, result
                            FROM veronica_uploads
                            WHERE id = $1 AND tenant = $2 AND sid = $3 AND principal = $4
                            FOR UPDATE
                            """,
                            uid, tenant, sid, principal,
                        )
                        if not row or str(row['grant_id']) != grant:
                            raise FileNotFoundError('upload-not-found')
                        st = str(row['state'])
                        if row['result']:
                            saved = json.loads(str(row['result']))
                            if saved.get('installation') == 'ready':
                                return saved, 0, {}, b''
                        if st == 'INSTALLING' and int(row['install_lease_until'] or 0) > now:
                            # Another replica actively holds the install claim!
                            raise ValueError('upload-install-in-progress')
                        spec = json.loads(str(row['spec']))
                        size = int(spec['size'])
                        chunk_rows = await conn.fetch(
                            'SELECT data FROM veronica_upload_chunks WHERE id = $1 ORDER BY idx ASC',
                            uid,
                        )
                        data = b''.join(bytes(r['data']) for r in chunk_rows)
                        if len(data) != size or hashlib.sha256(data).hexdigest() != spec['sha256']:
                            raise ValueError('upload-incomplete-or-mismatch')
                        next_epoch = int(row['install_epoch'] or 0) + 1
                        lease_until = now + self._install_lease_seconds
                        await conn.execute(
                            """
                            UPDATE veronica_uploads
                            SET state = 'INSTALLING',
                                install_owner = $1,
                                install_epoch = $2,
                                install_lease_until = $3,
                                result = $4,
                                expires = $5
                            WHERE id = $6
                            """,
                            self._replica_id,
                            next_epoch,
                            lease_until,
                            json.dumps({'installation': 'installing', 'owner': self._replica_id, 'epoch': next_epoch}),
                            now + 3600,
                            uid,
                        )
                        return None, next_epoch, spec, data

            saved_ready, claimed_epoch, spec, data = self._run(_claim_install())
            if saved_ready is not None:
                return saved_ready

            size = int(spec['size'])
            name = uid + '-' + spec['filename']
            try:
                path = put_file(execute, name, data)
            except BaseException:
                # Release INSTALLING claim conditionally on (owner, epoch) so retries can proceed cleanly
                async def _release_claim() -> None:
                    async with self._pg_pool.acquire() as conn:
                        async with conn.transaction():
                            await conn.execute(
                                """
                                UPDATE veronica_uploads
                                SET state = 'VERIFIED', install_owner = '', install_lease_until = 0,
                                    result = $1
                                WHERE id = $2 AND state = 'INSTALLING' AND install_owner = $3 AND install_epoch = $4
                                """,
                                json.dumps({'installation': 'verified'}),
                                uid,
                                self._replica_id,
                                claimed_epoch,
                            )

                try:
                    self._run(_release_claim())
                except Exception:
                    pass
                raise

            fmt = Path(name).suffix.lower()
            result = {
                'upload_id': uid,
                'installation': 'ready',
                'deadline': int(self.clock()) + 300,
                'path': path,
                'byte_length': size,
                'sha256': spec['sha256'],
                'conversion': 'pending' if fmt in FORMATS else 'unsupported',
                'untrusted': True,
            }

            async def _finalize_ready() -> Dict[str, Any]:
                async with self._pg_pool.acquire() as conn:
                    async with conn.transaction():
                        row = await conn.fetchrow(
                            'SELECT state, install_owner, install_epoch, result FROM veronica_uploads WHERE id = $1 FOR UPDATE',
                            uid,
                        )
                        if row is None:
                            raise ValueError('upload-expired')
                        if row['result']:
                            parsed_r = json.loads(str(row['result']))
                            if parsed_r.get('installation') == 'ready':
                                return parsed_r
                        if (
                            str(row['state']) != 'INSTALLING'
                            or str(row['install_owner']) != self._replica_id
                            or int(row['install_epoch'] or 0) != claimed_epoch
                        ):
                            raise ValueError('upload-install-claim-lost')
                        await conn.execute(
                            """
                            UPDATE veronica_uploads
                            SET state = 'READY', result = $1, install_lease_until = 0
                            WHERE id = $2 AND install_owner = $3 AND install_epoch = $4
                            """,
                            json.dumps(result),
                            uid,
                            self._replica_id,
                            claimed_epoch,
                        )
                        await conn.execute('DELETE FROM veronica_upload_chunks WHERE id = $1', uid)
                        return result

            final_result = self._run(_finalize_ready())
            if fmt in FORMATS and final_result is result:
                lease = (
                    self._lifecycle.try_acquire_background_lease(interruptible=False)
                    if self._lifecycle is not None
                    else None
                )
                if self._lifecycle is None or lease is not None:
                    def _run_companion() -> None:
                        try:
                            if self.stop.is_set() or self._closed:
                                return
                            self._companion(fmt, data, name, execute, lock, authorize, dict(result))
                        finally:
                            if lease is not None:
                                lease.release()

                    try:
                        self.pool.submit(_run_companion)
                    except BaseException:
                        if lease is not None:
                            lease.release()
                        raise
            return final_result

    def _companion(
        self,
        fmt: str,
        data: bytes,
        name: str,
        execute: Any,
        lock: Any,
        authorize: Callable[[], str],
        result: Dict[str, Any],
    ) -> None:
        status, text = convert(data, fmt)
        uid = result['upload_id']
        with _enter_upload_lock(lock):
            if self.stop.is_set() or self._closed:
                return
            try:
                authorize()

                async def _check_pending() -> bool:
                    async with self._pg_pool.acquire() as conn:
                        row = await conn.fetchrow('SELECT result FROM veronica_uploads WHERE id = $1', uid)
                        if not row or not row['result']:
                            return False
                        return json.loads(str(row['result'])).get('conversion') == 'pending'

                if not self._run(_check_pending()):
                    return
                if text:
                    result['companion'] = put_file(execute, name + '.md', text)
            except Exception:
                status = 'failed'

            async def _save_conv() -> None:
                async with self._pg_pool.acquire() as conn:
                    async with conn.transaction():
                        await conn.execute(
                            'UPDATE veronica_uploads SET result = $1 WHERE id = $2',
                            json.dumps(dict(result, conversion=status)),
                            uid,
                        )

            try:
                self._run(_save_conv())
            except Exception:
                pass
