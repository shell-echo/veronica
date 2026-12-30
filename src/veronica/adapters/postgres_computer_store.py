"""Multi-replica PostgreSQL 18 AI Computer Timeline, Frame Asset, Recording & Lease Store (P0-03/P0-06/P0-04).

Zero mandatory external dependencies (`asyncpg` imported lazily only when no `pool_factory` is supplied).

Design invariants:
  - All 6 core tables (`computer_sessions`, `computer_events`, `computer_assets`,
    `computer_recordings`, `computer_leases`, `computer_erasure_jobs`) use explicit
    `tenant_id` composite primary / unique keys for strict multi-tenant isolation.
  - Frame assets live in dedicated `computer_asset_blobs` (`BYTEA`) table, keeping metadata
    scans fast and multi-replica accessible without shared local disk.
  - WebM recordings (<= 512 MiB) use `RecordingBlobStorePort` (`EncryptedStreamingRecordingBlobStore`)
    providing encrypted streaming writes + `HEAD` / `ETag` / `Range` reads over shared object storage.
  - `upsert_lease` enforces conditional UPSERT (`WHERE status = 'active' AND auth_generation <= EXCLUDED.auth_generation`)
    so terminal leases (`revoked`, `released`, `superseded`, `expired`) can NEVER be resurrected.
  - Supports the 3 decoupled persistent state machines:
    `Recording` (with `UNKNOWN`), `Control` (with persistent `takeover_intent_active`), and `Archive`.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import struct
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Tuple
from urllib import parse as urlparse

from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.adapters.preview_derived_store import default_crypto_envelope
from veronica.computer_store import (
    MAX_ASSETS_PER_SESSION,
    MAX_ASSET_BYTES_PER_SESSION,
    MAX_RECORDING_BYTES,
    MAX_SINGLE_ASSET_BYTES,
    MAX_SUMMARY_CHARS,
    MAX_TIMELINE_PAGE_LIMIT,
    TERMINAL_LEASE_STATUSES,
    RecordingBlobStorePort,
    _redact_payload,
    _redact_text,
)
from veronica.sandbox_contract import format_uint64_text, parse_uint64_text


def _schema_lock_keys() -> Tuple[int, int]:
    digest = hashlib.sha256(b'veronica:computer_timeline:pg:schema:v1').digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_SCHEMA_LOCK_KEYS = _schema_lock_keys()


def validate_computer_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('computer-postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('computer-postgres-invalid-dsn')
    return cleaned


POSTGRES_COMPUTER_SCHEMA_STATEMENTS: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS computer_sessions (
        tenant_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        workspace_id TEXT NOT NULL,
        epoch BIGINT NOT NULL DEFAULT 1,
        next_seq BIGINT NOT NULL DEFAULT 0,
        erased INTEGER NOT NULL DEFAULT 0,
        takeover_intent_active INTEGER NOT NULL DEFAULT 0,
        takeover_intent_principal TEXT NOT NULL DEFAULT '',
        takeover_intent_updated_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        recording_epoch BIGINT NOT NULL DEFAULT 0,
        auth_generation BIGINT NOT NULL DEFAULT 1,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, session_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS computer_events (
        tenant_id TEXT NOT NULL,
        event_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        seq BIGINT NOT NULL,
        epoch BIGINT NOT NULL,
        branch_leaf_id TEXT NOT NULL DEFAULT '',
        turn_id TEXT NOT NULL DEFAULT '',
        run_id TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL,
        actor TEXT NOT NULL,
        summary TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        asset_id TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, event_id),
        UNIQUE (tenant_id, session_id, seq)
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_pg_computer_events_sess_seq ON computer_events (tenant_id, session_id, seq)',
    """
    CREATE TABLE IF NOT EXISTS computer_assets (
        tenant_id TEXT NOT NULL,
        asset_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        content_type TEXT NOT NULL,
        sha256 TEXT NOT NULL,
        byte_size BIGINT NOT NULL,
        width INTEGER NOT NULL DEFAULT 0,
        height INTEGER NOT NULL DEFAULT 0,
        surface TEXT NOT NULL DEFAULT '',
        slot TEXT NOT NULL DEFAULT '',
        frame_seq BIGINT NOT NULL DEFAULT 0,
        rel_path TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, asset_id)
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_pg_computer_assets_sess_created ON computer_assets (tenant_id, session_id, created_at)',
    """
    CREATE TABLE IF NOT EXISTS computer_asset_blobs (
        tenant_id TEXT NOT NULL,
        asset_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        data BYTEA NOT NULL,
        created_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, asset_id),
        FOREIGN KEY (tenant_id, asset_id) REFERENCES computer_assets(tenant_id, asset_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS computer_recordings (
        tenant_id TEXT NOT NULL,
        recording_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        workspace_id TEXT NOT NULL,
        epoch BIGINT NOT NULL DEFAULT 1,
        run_id TEXT NOT NULL DEFAULT '',
        turn_id TEXT NOT NULL DEFAULT '',
        slot TEXT NOT NULL DEFAULT 'full',
        surface TEXT NOT NULL DEFAULT 'desktop_display',
        state TEXT NOT NULL DEFAULT 'recording',
        op_id TEXT NOT NULL DEFAULT '',
        idempotency_key TEXT NOT NULL DEFAULT '',
        workspace_generation TEXT NOT NULL DEFAULT '0',
        slot_generation BIGINT NOT NULL DEFAULT 0,
        archive_state TEXT NOT NULL DEFAULT 'pending',
        storage_object_key TEXT NOT NULL DEFAULT '',
        mime_type TEXT NOT NULL DEFAULT 'video/webm',
        codec TEXT NOT NULL DEFAULT 'vp8',
        width INTEGER NOT NULL DEFAULT 0,
        height INTEGER NOT NULL DEFAULT 0,
        duration_ms BIGINT NOT NULL DEFAULT 0,
        size_bytes BIGINT NOT NULL DEFAULT 0,
        sha256 TEXT NOT NULL DEFAULT '',
        etag TEXT NOT NULL DEFAULT '',
        complete INTEGER NOT NULL DEFAULT 0,
        stop_reason TEXT NOT NULL DEFAULT '',
        started_at DOUBLE PRECISION NOT NULL,
        ended_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        media_started_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        rel_path TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, recording_id)
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_pg_computer_recordings_sess ON computer_recordings (tenant_id, session_id, started_at)',
    """
    CREATE TABLE IF NOT EXISTS computer_leases (
        tenant_id TEXT NOT NULL,
        lease_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        lease_kind TEXT NOT NULL,
        slot TEXT NOT NULL,
        access_mode TEXT NOT NULL,
        control_fence BIGINT NOT NULL DEFAULT 0,
        agent_grant_id TEXT NOT NULL DEFAULT '',
        auth_generation BIGINT NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'active',
        expires_at DOUBLE PRECISION NOT NULL,
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, lease_id)
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_pg_computer_leases_sess ON computer_leases (tenant_id, session_id, lease_kind, status)',
    'CREATE INDEX IF NOT EXISTS idx_pg_computer_leases_grant ON computer_leases (tenant_id, agent_grant_id, status)',
    """
    CREATE TABLE IF NOT EXISTS computer_erasure_jobs (
        tenant_id TEXT NOT NULL,
        job_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        workspace_id TEXT NOT NULL,
        status TEXT NOT NULL,
        pending_refs_json TEXT NOT NULL,
        last_error TEXT NOT NULL DEFAULT '',
        attempts INTEGER NOT NULL DEFAULT 0,
        max_attempts INTEGER NOT NULL DEFAULT 8,
        next_retry_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        claim_owner TEXT NOT NULL DEFAULT '',
        claim_epoch BIGINT NOT NULL DEFAULT 0,
        claim_expires_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        last_attempt_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, job_id)
    )
    """,
    'ALTER TABLE computer_erasure_jobs ADD COLUMN IF NOT EXISTS max_attempts INTEGER NOT NULL DEFAULT 8',
    'ALTER TABLE computer_erasure_jobs ADD COLUMN IF NOT EXISTS next_retry_at DOUBLE PRECISION NOT NULL DEFAULT 0',
    "ALTER TABLE computer_erasure_jobs ADD COLUMN IF NOT EXISTS claim_owner TEXT NOT NULL DEFAULT ''",
    'ALTER TABLE computer_erasure_jobs ADD COLUMN IF NOT EXISTS claim_epoch BIGINT NOT NULL DEFAULT 0',
    'ALTER TABLE computer_erasure_jobs ADD COLUMN IF NOT EXISTS claim_expires_at DOUBLE PRECISION NOT NULL DEFAULT 0',
    'ALTER TABLE computer_erasure_jobs ADD COLUMN IF NOT EXISTS last_attempt_at DOUBLE PRECISION NOT NULL DEFAULT 0',
    "ALTER TABLE computer_recordings ALTER COLUMN workspace_generation TYPE TEXT USING workspace_generation::text",
    "ALTER TABLE computer_recordings ALTER COLUMN workspace_generation SET DEFAULT '0'",
    'CREATE INDEX IF NOT EXISTS idx_pg_computer_erasure_jobs_due ON computer_erasure_jobs (status, next_retry_at, claim_expires_at)',
    """
    CREATE TABLE IF NOT EXISTS computer_erasure_dispatches (
        tenant_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        ref_kind TEXT NOT NULL,
        ref_id TEXT NOT NULL,
        state TEXT NOT NULL,
        dispatch_attempt_id TEXT NOT NULL DEFAULT '',
        job_id TEXT NOT NULL DEFAULT '',
        last_error TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, session_id, ref_kind, ref_id)
    )
    """,
)


class EncryptedStreamingRecordingBlobStore:
    """Encrypted chunked streaming shared-storage WebM recording blob store (<=512 MiB) with HEAD/ETag/Range (P0-03).

    Stores encrypted 1 MiB chunks + AEAD manifest under a shared root (or object-storage-backed
    mount / pluggable backend callback), verifying WebM magic (`0x1A45DFA3`) and SHA-256 on ingest
    and authenticating every chunk before emitting Range slices.
    """

    CHUNK_SIZE = 1024 * 1024  # 1 MiB streaming chunks

    def __init__(
        self,
        shared_root: Path,
        *,
        master_key: Optional[bytes] = None,
    ) -> None:
        self._root = Path(shared_root).resolve()
        self._root.mkdir(parents=True, mode=0o700, exist_ok=True)
        self._envelope = default_crypto_envelope()
        if master_key is not None and len(master_key) >= 32:
            self._master_key = bytes(master_key[:32])
        else:
            env_k = os.environ.get('VERONICA_RECORDING_ENCRYPTION_KEY', '').strip()
            if env_k:
                self._master_key = hashlib.sha256(b'veronica-rec-key-v1|' + env_k.encode('utf-8')).digest()
            else:
                self._master_key = hashlib.sha256(b'veronica-rec-key-local|' + str(self._root).encode('utf-8')).digest()

    def _derive_key(self, tenant_id: str, session_id: str, recording_id: str) -> bytes:
        return hashlib.sha256(
            self._master_key + f'|{tenant_id}|{session_id}|{recording_id}'.encode('utf-8')
        ).digest()

    def _obj_dir(self, storage_object_key: str) -> Path:
        safe = hashlib.sha256(storage_object_key.encode('utf-8')).hexdigest()
        return (self._root / safe[:2] / safe).resolve()

    def put_recording_stream(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        chunks: Iterator[bytes],
        max_bytes: int = MAX_RECORDING_BYTES,
    ) -> Dict[str, Any]:
        cap = min(int(max_bytes), MAX_RECORDING_BYTES)
        storage_object_key = f'rec/{tenant_id}/{session_id}/{recording_id}.webm'
        obj_dir = self._obj_dir(storage_object_key)
        tmp_dir = self._root / f'.tmp_{secrets.token_hex(8)}'
        tmp_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
        key = self._derive_key(tenant_id, session_id, recording_id)
        buf = bytearray()
        header = bytearray()
        total_bytes = 0
        total_hasher = hashlib.sha256()
        chunk_meta: List[Dict[str, Any]] = []
        chunk_idx = 0

        def _flush_chunk(raw_chunk: bytes) -> None:
            nonlocal chunk_idx
            c_sha = hashlib.sha256(raw_chunk).hexdigest()
            aad = f'rec_chunk|{tenant_id}|{session_id}|{recording_id}|{chunk_idx}|{len(raw_chunk)}|{c_sha}'.encode('utf-8')
            sealed = self._envelope.seal(key, aad=aad, plaintext=raw_chunk)
            c_path = tmp_dir / f'{chunk_idx:06d}.enc'
            c_path.write_bytes(sealed)
            chunk_meta.append({'idx': chunk_idx, 'size': len(raw_chunk), 'sha256': c_sha})
            chunk_idx += 1

        try:
            for piece in chunks:
                if not piece:
                    continue
                if len(header) < 4:
                    header.extend(piece[: 4 - len(header)])
                total_bytes += len(piece)
                if total_bytes > cap:
                    raise ValueError(f'recording-exceeds-max-bytes:{cap}')
                total_hasher.update(piece)
                buf.extend(piece)
                while len(buf) >= self.CHUNK_SIZE:
                    _flush_chunk(bytes(buf[: self.CHUNK_SIZE]))
                    del buf[: self.CHUNK_SIZE]
            if buf:
                _flush_chunk(bytes(buf))
                buf.clear()
            if total_bytes < 4 or bytes(header[:4]) != b'\x1a\x45\xdf\xa3':
                raise ValueError('recording-invalid-webm-magic')
            sha256_hex = total_hasher.hexdigest()
            etag = f'"{sha256_hex[:32]}"'
            manifest = {
                'tenant_id': tenant_id,
                'session_id': session_id,
                'recording_id': recording_id,
                'storage_object_key': storage_object_key,
                'content_type': 'video/webm',
                'size_bytes': total_bytes,
                'sha256': sha256_hex,
                'etag': etag,
                'chunk_size': self.CHUNK_SIZE,
                'chunks': chunk_meta,
            }
            m_aad = f'rec_manifest|{tenant_id}|{session_id}|{recording_id}'.encode('utf-8')
            m_sealed = self._envelope.seal(
                key,
                aad=m_aad,
                plaintext=json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode('utf-8'),
            )
            (tmp_dir / 'manifest.enc').write_bytes(m_sealed)
            obj_dir.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            if obj_dir.exists():
                shutil.rmtree(obj_dir, ignore_errors=True)
            os.replace(tmp_dir, obj_dir)
            tmp_dir = None  # type: ignore[assignment]
            return {
                'storage_object_key': storage_object_key,
                'content_type': 'video/webm',
                'size_bytes': total_bytes,
                'sha256': sha256_hex,
                'etag': etag,
            }
        finally:
            if tmp_dir is not None and tmp_dir.exists():
                shutil.rmtree(tmp_dir, ignore_errors=True)

    def _load_manifest(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        storage_object_key: str,
    ) -> Optional[Dict[str, Any]]:
        obj_dir = self._obj_dir(storage_object_key)
        m_path = obj_dir / 'manifest.enc'
        if not m_path.is_file():
            return None
        key = self._derive_key(tenant_id, session_id, recording_id)
        m_aad = f'rec_manifest|{tenant_id}|{session_id}|{recording_id}'.encode('utf-8')
        try:
            plain = self._envelope.unseal(key, aad=m_aad, ciphertext=m_path.read_bytes())
            doc = json.loads(plain.decode('utf-8'))
            if (
                doc.get('tenant_id') != tenant_id
                or doc.get('session_id') != session_id
                or doc.get('recording_id') != recording_id
            ):
                return None
            return doc
        except Exception:
            return None

    def head_recording(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        storage_object_key: str,
    ) -> Optional[Dict[str, Any]]:
        doc = self._load_manifest(
            tenant_id=tenant_id,
            session_id=session_id,
            recording_id=recording_id,
            storage_object_key=storage_object_key,
        )
        if doc is None:
            return None
        return {
            'storage_object_key': storage_object_key,
            'content_type': str(doc.get('content_type') or 'video/webm'),
            'size_bytes': int(doc['size_bytes']),
            'sha256': str(doc['sha256']),
            'etag': str(doc['etag']),
        }

    def open_recording_range(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        storage_object_key: str,
        start: int,
        end: int,
    ) -> Iterator[bytes]:
        doc = self._load_manifest(
            tenant_id=tenant_id,
            session_id=session_id,
            recording_id=recording_id,
            storage_object_key=storage_object_key,
        )
        if doc is None:
            raise KeyError('computer-recording-blob-not-found')
        total = int(doc['size_bytes'])
        if start < 0 or end < start or end >= total:
            raise ValueError('computer-recording-range-invalid')
        csize = int(doc['chunk_size'])
        key = self._derive_key(tenant_id, session_id, recording_id)
        obj_dir = self._obj_dir(storage_object_key)
        first_idx = start // csize
        last_idx = end // csize
        chunks = doc['chunks']
        for idx in range(first_idx, last_idx + 1):
            cinfo = chunks[idx]
            c_path = obj_dir / f'{idx:06d}.enc'
            aad = f"rec_chunk|{tenant_id}|{session_id}|{recording_id}|{idx}|{cinfo['size']}|{cinfo['sha256']}".encode('utf-8')
            plain = self._envelope.unseal(key, aad=aad, ciphertext=c_path.read_bytes())
            if len(plain) != int(cinfo['size']) or hashlib.sha256(plain).hexdigest() != str(cinfo['sha256']):
                raise RuntimeError('computer-recording-chunk-integrity-failed')
            chunk_start = idx * csize
            sl_start = max(0, start - chunk_start)
            sl_end = min(len(plain), end - chunk_start + 1)
            yield plain[sl_start:sl_end]

    def delete_recording_blob(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        storage_object_key: str,
    ) -> bool:
        obj_dir = self._obj_dir(storage_object_key)
        if obj_dir.exists():
            shutil.rmtree(obj_dir, ignore_errors=True)
        return not obj_dir.exists()


class PostgresComputerTimelineStore:
    """Multi-replica PostgreSQL 18 implementation of `ComputerTimelineStorePort` (P0-03)."""

    is_postgres: bool = True

    def __init__(
        self,
        dsn: str,
        tenant_id: str,
        *,
        recording_blob_store: Optional[RecordingBlobStorePort] = None,
        connect_timeout: float = 10.0,
        command_timeout: float = 30.0,
        pool_factory: Optional[Any] = None,
    ) -> None:
        self._dsn = validate_computer_postgres_dsn(dsn)
        self._tenant_id = str(tenant_id)
        self._recording_blob_store = recording_blob_store
        self._connect_timeout = float(connect_timeout)
        self._command_timeout = float(command_timeout)
        self._pool_factory = pool_factory
        if pool_factory is None:
            try:
                import asyncpg  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError('computer-postgres-store-requires-asyncpg') from exc
            self._asyncpg = asyncpg
        else:
            self._asyncpg = None

        self._lock = threading.RLock()
        self._closed = False
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            connect_timeout=self._connect_timeout,
            command_timeout=self._command_timeout,
            pool_factory=pool_factory,
        )
        self._pool: Any = None
        try:
            self._run(self._init_pool_and_schema())
        except BaseException:
            self.close()
            raise

    @property
    def recording_blob_store(self) -> Optional[RecordingBlobStorePort]:
        return self._recording_blob_store

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('computer-postgres-store-closed')
        eff = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff)

    async def _init_pool_and_schema(self) -> None:
        assert self._pool_handle is not None
        self._pool = await self._pool_handle.get_pool()
        if self._pool_factory is not None:
            schema_pool = self._pool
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
                    for stmt in POSTGRES_COMPUTER_SCHEMA_STATEMENTS:
                        await conn.execute(stmt)
                finally:
                    await conn.execute('SELECT pg_advisory_unlock($1, $2)', _SCHEMA_LOCK_KEYS[0], _SCHEMA_LOCK_KEYS[1])
        finally:
            if schema_handle is not None:
                await schema_handle.aclose()

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            pool_handle = self._pool_handle
            self._pool_handle = None
        self._pool = None
        if pool_handle is not None:
            try:
                pool_handle.close()
            except Exception:
                pass

    @staticmethod
    def _row_dict(rec: Any) -> Dict[str, Any]:
        out = {k: (bytes(rec[k]) if isinstance(rec[k], memoryview) else rec[k]) for k in rec.keys()}
        if 'workspace_generation' in out:
            raw_wg = out['workspace_generation']
            out['workspace_generation'] = 0 if (raw_wg is None or raw_wg == '') else parse_uint64_text(raw_wg)
        return out

    async def _ensure_session_locked(
        self,
        conn: Any,
        session_id: str,
        *,
        principal_id: str,
        workspace_id: str,
    ) -> Dict[str, Any]:
        now = time.time()
        await conn.execute(
            """
            INSERT INTO computer_sessions (
                tenant_id, session_id, principal_id, workspace_id,
                epoch, next_seq, erased, takeover_intent_active,
                takeover_intent_principal, takeover_intent_updated_at,
                recording_epoch, auth_generation, updated_at
            ) VALUES ($1, $2, $3, $4, 1, 0, 0, 0, '', 0, 0, 1, $5)
            ON CONFLICT (tenant_id, session_id) DO NOTHING
            """,
            self._tenant_id,
            session_id,
            principal_id,
            workspace_id,
            now,
        )
        row = await conn.fetchrow(
            'SELECT * FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
            self._tenant_id,
            session_id,
        )
        assert row is not None
        if int(row['erased']) != 0:
            raise PermissionError('computer-session-erased')
        return self._row_dict(row)

    def append_event(
        self,
        *,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        kind: str,
        actor: str,
        summary: str,
        payload: Optional[Dict[str, Any]] = None,
        branch_leaf_id: str = '',
        turn_id: str = '',
        run_id: str = '',
        asset_id: str = '',
    ) -> Dict[str, Any]:
        now = time.time()
        safe_summary = _redact_text(str(summary or kind or 'event').strip())[:MAX_SUMMARY_CHARS]
        safe_payload = _redact_payload(payload if isinstance(payload, dict) else {})
        event_id = f'cev-{secrets.token_hex(10)}'

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await self._ensure_session_locked(
                        conn, session_id, principal_id=principal_id, workspace_id=workspace_id
                    )
                    next_seq = int(sess['next_seq']) + 1
                    epoch = int(sess['epoch'])
                    await conn.execute(
                        'UPDATE computer_sessions SET next_seq = $1, updated_at = $2 WHERE tenant_id = $3 AND session_id = $4',
                        next_seq, now, self._tenant_id, session_id,
                    )
                    await conn.execute(
                        """
                        INSERT INTO computer_events (
                            tenant_id, event_id, session_id, seq, epoch,
                            branch_leaf_id, turn_id, run_id, kind, actor,
                            summary, payload_json, asset_id, created_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                        """,
                        self._tenant_id,
                        event_id,
                        session_id,
                        next_seq,
                        epoch,
                        str(branch_leaf_id or ''),
                        str(turn_id or ''),
                        str(run_id or ''),
                        str(kind or 'event'),
                        str(actor or 'system'),
                        safe_summary,
                        json.dumps(safe_payload, sort_keys=True, separators=(',', ':')),
                        str(asset_id or ''),
                        now,
                    )
                    return {
                        'event_id': event_id,
                        'session_id': session_id,
                        'tenant_id': self._tenant_id,
                        'seq': next_seq,
                        'epoch': epoch,
                        'branch_leaf_id': str(branch_leaf_id or ''),
                        'turn_id': str(turn_id or ''),
                        'run_id': str(run_id or ''),
                        'kind': str(kind or 'event'),
                        'actor': str(actor or 'system'),
                        'summary': safe_summary,
                        'payload': safe_payload,
                        'asset_id': str(asset_id or ''),
                        'created_at': now,
                    }

        return self._run(_op())

    def list_timeline(
        self,
        *,
        session_id: str,
        after_seq: int = 0,
        limit: int = 100,
    ) -> Dict[str, Any]:
        safe_limit = max(1, min(int(limit), MAX_TIMELINE_PAGE_LIMIT))
        safe_after = max(0, int(after_seq))

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                sess = await conn.fetchrow(
                    'SELECT epoch, next_seq, erased FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                if sess is not None and int(sess['erased']) != 0:
                    return {'events': [], 'has_more': False, 'epoch': int(sess['epoch']), 'erased': True}
                rows = await conn.fetch(
                    """
                    SELECT * FROM computer_events
                    WHERE tenant_id = $1 AND session_id = $2 AND seq > $3
                    ORDER BY seq ASC
                    LIMIT $4
                    """,
                    self._tenant_id,
                    session_id,
                    safe_after,
                    safe_limit + 1,
                )
                has_more = len(rows) > safe_limit
                items: List[Dict[str, Any]] = []
                for r in rows[:safe_limit]:
                    d = self._row_dict(r)
                    try:
                        d['payload'] = json.loads(d.pop('payload_json', '{}'))
                    except Exception:
                        d['payload'] = {}
                    items.append(d)
                return {
                    'events': items,
                    'has_more': has_more,
                    'epoch': int(sess['epoch']) if sess is not None else 1,
                    'erased': False,
                }

        return self._run(_op())

    def save_frame_asset(
        self,
        *,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        data_bytes: Optional[bytes] = None,
        raw_bytes: Optional[bytes] = None,
        content_type: str = 'image/png',
        kind: str = 'keyframe',
        width: int = 0,
        height: int = 0,
        surface: str = '',
        slot: str = '',
        frame_seq: int = 0,
    ) -> Dict[str, Any]:
        payload_bytes = data_bytes if data_bytes is not None else raw_bytes
        if not isinstance(payload_bytes, (bytes, bytearray)) or not payload_bytes:
            raise ValueError('computer-asset-empty')
        if len(payload_bytes) > MAX_SINGLE_ASSET_BYTES:
            raise ValueError('computer-asset-too-large')
        raw = bytes(payload_bytes)
        sha256_hex = hashlib.sha256(raw).hexdigest()
        asset_id = f'cas-{secrets.token_hex(10)}'
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._ensure_session_locked(
                        conn, session_id, principal_id=principal_id, workspace_id=workspace_id
                    )
                    await conn.execute(
                        """
                        INSERT INTO computer_assets (
                            tenant_id, asset_id, session_id, principal_id, kind, content_type,
                            sha256, byte_size, width, height, surface, slot, frame_seq, rel_path, created_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, '', $14)
                        """,
                        self._tenant_id, asset_id, session_id, principal_id,
                        kind, content_type, sha256_hex, len(raw),
                        int(width or 0), int(height or 0), surface, slot, int(frame_seq or 0), now,
                    )
                    await conn.execute(
                        """
                        INSERT INTO computer_asset_blobs (tenant_id, asset_id, session_id, data, created_at)
                        VALUES ($1, $2, $3, $4, $5)
                        """,
                        self._tenant_id, asset_id, session_id, raw, now,
                    )
                    # Enforce FIFO retention quotas per session
                    existing = await conn.fetch(
                        'SELECT asset_id, byte_size FROM computer_assets WHERE tenant_id = $1 AND session_id = $2 ORDER BY created_at ASC',
                        self._tenant_id, session_id,
                    )
                    total_bytes = sum(int(r['byte_size']) for r in existing)
                    count = len(existing)
                    for r in existing:
                        if count <= MAX_ASSETS_PER_SESSION and total_bytes <= MAX_ASSET_BYTES_PER_SESSION:
                            break
                        if str(r['asset_id']) == asset_id:
                            continue
                        await conn.execute(
                            'DELETE FROM computer_assets WHERE tenant_id = $1 AND asset_id = $2',
                            self._tenant_id, str(r['asset_id']),
                        )
                        count -= 1
                        total_bytes -= int(r['byte_size'])
                    return {
                        'asset_id': asset_id,
                        'session_id': session_id,
                        'tenant_id': self._tenant_id,
                        'kind': kind,
                        'content_type': content_type,
                        'sha256': sha256_hex,
                        'byte_size': len(raw),
                        'width': int(width or 0),
                        'height': int(height or 0),
                        'surface': surface,
                        'slot': slot,
                        'frame_seq': int(frame_seq or 0),
                        'created_at': now,
                    }

        return self._run(_op())

    def read_asset(self, session_id: str, asset_id: str) -> Tuple[bytes, Dict[str, Any]]:
        async def _op() -> Tuple[bytes, Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                sess = await conn.fetchrow(
                    'SELECT erased FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id, session_id,
                )
                if sess is not None and int(sess['erased']) != 0:
                    raise KeyError('computer-asset-not-found')
                meta = await conn.fetchrow(
                    'SELECT * FROM computer_assets WHERE tenant_id = $1 AND session_id = $2 AND asset_id = $3',
                    self._tenant_id, session_id, asset_id,
                )
                if meta is None:
                    raise KeyError('computer-asset-not-found')
                blob = await conn.fetchrow(
                    'SELECT data FROM computer_asset_blobs WHERE tenant_id = $1 AND asset_id = $2',
                    self._tenant_id, asset_id,
                )
                if blob is None:
                    raise KeyError('computer-asset-not-found')
                return bytes(blob['data']), self._row_dict(meta)

        return self._run(_op())

    def upsert_lease(
        self,
        *,
        lease_id: str,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        lease_kind: str,
        slot: str,
        access_mode: str,
        expires_at: float,
        control_fence: int = 0,
        agent_grant_id: str = '',
        auth_generation: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Conditional UPSERT guaranteeing terminal rows (`revoked`/`released`/`superseded`/`expired`) NEVER resurrect (P0-04)."""
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await self._ensure_session_locked(
                        conn, session_id, principal_id=principal_id, workspace_id=workspace_id
                    )
                    cur_auth_gen = int(sess['auth_generation'] or 1)
                    eff_auth_gen = cur_auth_gen if auth_generation is None else int(auth_generation)
                    if auth_generation is not None and eff_auth_gen < cur_auth_gen:
                        raise PermissionError('computer-lease-stale-auth-generation')

                    existing = await conn.fetchrow(
                        'SELECT status, auth_generation FROM computer_leases WHERE tenant_id = $1 AND lease_id = $2 FOR UPDATE',
                        self._tenant_id, lease_id,
                    )
                    if existing is not None:
                        if str(existing['status']) in TERMINAL_LEASE_STATUSES:
                            raise PermissionError(f"computer-lease-terminal-cannot-resurrect:{existing['status']}")
                        if int(existing['auth_generation'] or 0) > eff_auth_gen:
                            raise PermissionError('computer-lease-stale-auth-generation')

                    if lease_kind == 'control_lease':
                        await conn.execute(
                            """
                            UPDATE computer_leases
                            SET status = 'superseded', updated_at = $1
                            WHERE tenant_id = $2 AND session_id = $3 AND lease_kind = 'control_lease'
                              AND status = 'active' AND lease_id != $4
                            """,
                            now, self._tenant_id, session_id, lease_id,
                        )

                    row = await conn.fetchrow(
                        """
                        INSERT INTO computer_leases (
                            tenant_id, lease_id, session_id, principal_id, lease_kind,
                            slot, access_mode, control_fence, agent_grant_id, auth_generation,
                            status, expires_at, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 'active', $11, $12, $13)
                        ON CONFLICT (tenant_id, lease_id) DO UPDATE SET
                            slot = EXCLUDED.slot,
                            access_mode = EXCLUDED.access_mode,
                            control_fence = EXCLUDED.control_fence,
                            agent_grant_id = CASE WHEN EXCLUDED.agent_grant_id != '' THEN EXCLUDED.agent_grant_id ELSE computer_leases.agent_grant_id END,
                            auth_generation = GREATEST(computer_leases.auth_generation, EXCLUDED.auth_generation),
                            expires_at = EXCLUDED.expires_at,
                            updated_at = EXCLUDED.updated_at
                        WHERE computer_leases.status = 'active'
                          AND computer_leases.auth_generation <= EXCLUDED.auth_generation
                        RETURNING *
                        """,
                        self._tenant_id, lease_id, session_id, principal_id, lease_kind,
                        slot, access_mode, int(control_fence or 0), str(agent_grant_id or ''),
                        eff_auth_gen, float(expires_at), now, now,
                    )
                    if row is None:
                        raise PermissionError('computer-lease-terminal-cannot-resurrect')
                    return self._row_dict(row)

        return self._run(_op())

    def get_lease(self, lease_id: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM computer_leases WHERE tenant_id = $1 AND lease_id = $2',
                    self._tenant_id, lease_id,
                )
                return self._row_dict(row) if row is not None else None

        return self._run(_op())

    def mark_lease_status(self, lease_id: str, status: str) -> None:
        now = time.time()

        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        'UPDATE computer_leases SET status = $1, updated_at = $2 WHERE tenant_id = $3 AND lease_id = $4',
                        status, now, self._tenant_id, lease_id,
                    )

        self._run(_op())

    def list_active_leases(self, session_id: str, *, lease_kind: Optional[str] = None) -> List[Dict[str, Any]]:
        now = time.time()

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        UPDATE computer_leases
                        SET status = 'expired', updated_at = $1
                        WHERE tenant_id = $2 AND session_id = $3 AND status = 'active'
                          AND expires_at > 0 AND expires_at <= $4
                        """,
                        now, self._tenant_id, session_id, now,
                    )
                    if lease_kind:
                        rows = await conn.fetch(
                            """
                            SELECT * FROM computer_leases
                            WHERE tenant_id = $1 AND session_id = $2 AND lease_kind = $3 AND status = 'active'
                            ORDER BY updated_at DESC
                            """,
                            self._tenant_id, session_id, lease_kind,
                        )
                    else:
                        rows = await conn.fetch(
                            """
                            SELECT * FROM computer_leases
                            WHERE tenant_id = $1 AND session_id = $2 AND status = 'active'
                            ORDER BY updated_at DESC
                            """,
                            self._tenant_id, session_id,
                        )
                    return [self._row_dict(r) for r in rows]

        return self._run(_op())

    def get_active_control_lease(self, session_id: str) -> Optional[Dict[str, Any]]:
        leases = self.list_active_leases(session_id, lease_kind='control_lease')
        return leases[0] if leases else None

    def get_session_auth_generation(self, session_id: str) -> int:
        async def _op() -> int:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT auth_generation FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id, session_id,
                )
                return int(row['auth_generation']) if row is not None else 1

        return self._run(_op())

    def revoke_leases_for_agent_grant(
        self,
        agent_grant_id: str,
        *,
        reason: str = 'grant-revoked',
    ) -> List[Dict[str, Any]]:
        gid = str(agent_grant_id or '').strip()
        if not gid:
            return []
        now = time.time()

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    rows = await conn.fetch(
                        """
                        SELECT * FROM computer_leases
                        WHERE tenant_id = $1 AND agent_grant_id = $2 AND status = 'active'
                        FOR UPDATE
                        """,
                        self._tenant_id, gid,
                    )
                    revoked = [self._row_dict(r) for r in rows]
                    sids = sorted({str(r['session_id']) for r in revoked})
                    for sid in sids:
                        await conn.execute(
                            'UPDATE computer_sessions SET auth_generation = auth_generation + 1, updated_at = $1 WHERE tenant_id = $2 AND session_id = $3',
                            now, self._tenant_id, sid,
                        )
                    await conn.execute(
                        "UPDATE computer_leases SET status = 'revoked', updated_at = $1 WHERE tenant_id = $2 AND agent_grant_id = $3 AND status = 'active'",
                        now, self._tenant_id, gid,
                    )
                    return revoked

        return self._run(_op())

    def set_takeover_intent(
        self,
        session_id: str,
        *,
        principal_id: str,
        workspace_id: str,
        active: bool,
    ) -> int:
        now = time.time()

        async def _op() -> int:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await self._ensure_session_locked(
                        conn, session_id, principal_id=principal_id, workspace_id=workspace_id
                    )
                    next_rec_epoch = int(sess['recording_epoch'] or 0) + (1 if active else 0)
                    await conn.execute(
                        """
                        UPDATE computer_sessions
                        SET takeover_intent_active = $1,
                            takeover_intent_principal = $2,
                            takeover_intent_updated_at = $3,
                            recording_epoch = $4,
                            updated_at = $5
                        WHERE tenant_id = $6 AND session_id = $7
                        """,
                        1 if active else 0,
                        principal_id if active else '',
                        now,
                        next_rec_epoch,
                        now,
                        self._tenant_id,
                        session_id,
                    )
                    return next_rec_epoch

        return self._run(_op())

    def is_takeover_intent_active(self, session_id: str) -> bool:
        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT takeover_intent_active FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id, session_id,
                )
                return bool(row is not None and int(row['takeover_intent_active'] or 0) != 0)

        return self._run(_op())

    def begin_recording_operation(
        self,
        *,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        run_id: str = '',
        slot: str = 'full',
        surface: str = 'desktop_display',
        op_id: str,
        idempotency_key: str,
        workspace_generation: int = 0,
        slot_generation: int = 0,
    ) -> Tuple[bool, Optional[Dict[str, Any]], int]:
        now = time.time()

        async def _op() -> Tuple[bool, Optional[Dict[str, Any]], int]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await self._ensure_session_locked(
                        conn, session_id, principal_id=principal_id, workspace_id=workspace_id
                    )
                    rec_epoch = int(sess['recording_epoch'] or 0)
                    if int(sess['takeover_intent_active'] or 0) != 0:
                        return False, None, rec_epoch
                    ctrl = await conn.fetchrow(
                        """
                        SELECT lease_id FROM computer_leases
                        WHERE tenant_id = $1 AND session_id = $2 AND lease_kind = 'control_lease'
                          AND status = 'active' AND (expires_at = 0 OR expires_at > $3)
                        LIMIT 1
                        """,
                        self._tenant_id, session_id, now,
                    )
                    if ctrl is not None:
                        return False, None, rec_epoch
                    unresolved = await conn.fetchrow(
                        """
                        SELECT * FROM computer_recordings
                        WHERE tenant_id = $1 AND session_id = $2
                          AND state IN ('starting', 'recording', 'finalizing', 'unknown')
                        LIMIT 1
                        """,
                        self._tenant_id, session_id,
                    )
                    if unresolved is not None:
                        return False, self._row_dict(unresolved), rec_epoch
                    placeholder_rid = f'pending:{op_id}'
                    wg_text = format_uint64_text(parse_uint64_text(0 if workspace_generation is None else workspace_generation))
                    await conn.execute(
                        """
                        INSERT INTO computer_recordings (
                            tenant_id, recording_id, session_id, principal_id, workspace_id, epoch,
                            run_id, slot, surface, state, op_id, idempotency_key,
                            workspace_generation, slot_generation, archive_state,
                            started_at, media_started_at, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'starting', $10, $11, $12, $13, 'pending', $14, $15, $16, $17)
                        """,
                        self._tenant_id, placeholder_rid, session_id, principal_id, workspace_id,
                        int(sess['epoch']), run_id, slot, surface, op_id, idempotency_key,
                        wg_text, int(slot_generation or 0), now, now, now, now,
                    )
                    row = await conn.fetchrow(
                        'SELECT * FROM computer_recordings WHERE tenant_id = $1 AND recording_id = $2',
                        self._tenant_id, placeholder_rid,
                    )
                    return True, (self._row_dict(row) if row is not None else None), rec_epoch

        return self._run(_op())

    def attach_recording_id(
        self,
        *,
        session_id: str,
        op_id: str,
        recording_id: str,
        expected_recording_epoch: int,
        started_at: Optional[float] = None,
        media_started_at: Optional[float] = None,
    ) -> bool:
        now = time.time()
        placeholder_rid = f'pending:{op_id}'

        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await conn.fetchrow(
                        'SELECT erased, takeover_intent_active, recording_epoch FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        self._tenant_id, session_id,
                    )
                    ctrl = await conn.fetchrow(
                        """
                        SELECT lease_id FROM computer_leases
                        WHERE tenant_id = $1 AND session_id = $2 AND lease_kind = 'control_lease'
                          AND status = 'active' AND (expires_at = 0 OR expires_at > $3)
                        LIMIT 1
                        """,
                        self._tenant_id, session_id, now,
                    )
                    if (
                        sess is None
                        or int(sess['erased'] or 0) != 0
                        or int(sess['takeover_intent_active'] or 0) != 0
                        or int(sess['recording_epoch'] or 0) != int(expected_recording_epoch)
                        or ctrl is not None
                    ):
                        await conn.execute(
                            """
                            UPDATE computer_recordings
                            SET recording_id = $1, state = 'finalizing', updated_at = $2
                            WHERE tenant_id = $3 AND recording_id = $4 AND session_id = $5 AND state = 'starting'
                            """,
                            recording_id, now, self._tenant_id, placeholder_rid, session_id,
                        )
                        return False
                    status = await conn.execute(
                        """
                        UPDATE computer_recordings
                        SET recording_id = $1, state = 'recording',
                            started_at = $2, media_started_at = $3, updated_at = $4
                        WHERE tenant_id = $5 AND recording_id = $6 AND session_id = $7 AND state = 'starting'
                        """,
                        recording_id,
                        float(started_at if started_at is not None else now),
                        float(media_started_at if media_started_at is not None else now),
                        now,
                        self._tenant_id,
                        placeholder_rid,
                        session_id,
                    )
                    return str(status).endswith(' 1')

        return self._run(_op())

    def mark_recording_unknown(
        self,
        *,
        session_id: str,
        op_id: str = '',
        recording_id: str = '',
        reason: str = 'remote-outcome-unknown',
    ) -> None:
        now = time.time()
        target_rid = recording_id or (f'pending:{op_id}' if op_id else '')
        if not target_rid:
            return

        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        UPDATE computer_recordings
                        SET state = 'unknown', stop_reason = $1, updated_at = $2
                        WHERE tenant_id = $3 AND session_id = $4
                          AND (recording_id = $5 OR ($6 != '' AND op_id = $6))
                          AND state IN ('starting', 'recording', 'finalizing', 'unknown')
                        """,
                        str(reason or 'remote-outcome-unknown')[:160],
                        now,
                        self._tenant_id,
                        session_id,
                        target_rid,
                        op_id,
                    )

        self._run(_op())

    def adopt_unknown_recording_id(
        self,
        *,
        session_id: str,
        op_id: str,
        recording_id: str,
        new_state: str = 'finalizing',
        stop_reason: str = '',
    ) -> bool:
        now = time.time()
        placeholder_rid = f'pending:{op_id}'

        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    status = await conn.execute(
                        """
                        UPDATE computer_recordings
                        SET recording_id = $1, state = $2,
                            stop_reason = CASE WHEN $3 != '' THEN $3 ELSE stop_reason END,
                            updated_at = $4
                        WHERE tenant_id = $5 AND session_id = $6
                          AND (recording_id = $7 OR ($8 != '' AND op_id = $8))
                        """,
                        recording_id, new_state, stop_reason, now,
                        self._tenant_id, session_id, placeholder_rid, op_id,
                    )
                    return str(status).endswith(' 1')

        return self._run(_op())

    def list_unresolved_recordings(self, session_id: str) -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT * FROM computer_recordings
                    WHERE tenant_id = $1 AND session_id = $2
                      AND state IN ('starting', 'recording', 'finalizing', 'unknown')
                    ORDER BY created_at ASC
                    """,
                    self._tenant_id, session_id,
                )
                return [self._row_dict(r) for r in rows]

        return self._run(_op())

    def upsert_recording(
        self,
        *,
        recording_id: str,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        run_id: str = '',
        turn_id: str = '',
        slot: str = 'full',
        surface: str = 'desktop_display',
        state: str = 'recording',
        started_at: Optional[float] = None,
        media_started_at: Optional[float] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        s_ts = float(started_at if started_at is not None else now)
        m_ts = float(media_started_at if media_started_at is not None else s_ts)

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await self._ensure_session_locked(
                        conn, session_id, principal_id=principal_id, workspace_id=workspace_id
                    )
                    await conn.execute(
                        """
                        INSERT INTO computer_recordings (
                            tenant_id, recording_id, session_id, principal_id, workspace_id, epoch,
                            run_id, turn_id, slot, surface, state, started_at, media_started_at, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                        ON CONFLICT (tenant_id, recording_id) DO UPDATE SET
                            state = EXCLUDED.state,
                            media_started_at = CASE WHEN EXCLUDED.media_started_at > 0 THEN EXCLUDED.media_started_at ELSE computer_recordings.media_started_at END,
                            updated_at = EXCLUDED.updated_at
                        """,
                        self._tenant_id, recording_id, session_id, principal_id, workspace_id,
                        int(sess['epoch']), run_id, turn_id, slot, surface, state, s_ts, m_ts, now, now,
                    )
                    row = await conn.fetchrow(
                        'SELECT * FROM computer_recordings WHERE tenant_id = $1 AND recording_id = $2',
                        self._tenant_id, recording_id,
                    )
                    return self._row_dict(row)

        return self._run(_op())

    def update_recording_clock(self, *, recording_id: str, session_id: str, media_started_at: float) -> None:
        now = time.time()

        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        'UPDATE computer_recordings SET media_started_at = $1, updated_at = $2 WHERE tenant_id = $3 AND recording_id = $4 AND session_id = $5',
                        float(media_started_at), now, self._tenant_id, recording_id, session_id,
                    )

        self._run(_op())

    def archive_recording_stream(
        self,
        *,
        recording_id: str,
        session_id: str,
        chunks: Iterator[bytes],
        max_bytes: int = MAX_RECORDING_BYTES,
    ) -> Dict[str, Any]:
        """Stream a WebM recording into the configured shared `RecordingBlobStorePort` (fail-closed if missing)."""
        if self._recording_blob_store is None:
            raise PermissionError('computer-recording-shared-blob-store-unavailable')
        return self._recording_blob_store.put_recording_stream(
            tenant_id=self._tenant_id,
            session_id=session_id,
            recording_id=recording_id,
            chunks=chunks,
            max_bytes=max_bytes,
        )

    def mark_recording_ready(
        self,
        *,
        recording_id: str,
        session_id: str,
        rel_path: str = '',
        storage_object_key: str = '',
        mime_type: str = 'video/webm',
        codec: str = 'vp8',
        width: int = 0,
        height: int = 0,
        duration_ms: int = 0,
        size_bytes: int = 0,
        sha256: str = '',
        etag: str = '',
        complete: bool = True,
        stop_reason: str = '',
        ended_at: Optional[float] = None,
        media_started_at: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        now = time.time()
        safe_sha = str(sha256 or '').strip().lower()
        local_etag = etag or (f'"{safe_sha[:32]}"' if safe_sha else '')
        obj_key = storage_object_key or rel_path

        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await conn.fetchrow(
                        'SELECT erased FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        self._tenant_id, session_id,
                    )
                    if sess is not None and int(sess['erased']) != 0:
                        if self._recording_blob_store is not None and obj_key:
                            self._recording_blob_store.delete_recording_blob(
                                tenant_id=self._tenant_id,
                                session_id=session_id,
                                recording_id=recording_id,
                                storage_object_key=obj_key,
                            )
                        return None
                    await conn.execute(
                        """
                        UPDATE computer_recordings
                        SET state = 'ready',
                            archive_state = 'ready',
                            rel_path = $1,
                            storage_object_key = $2,
                            mime_type = 'video/webm',
                            codec = $3,
                            width = $4,
                            height = $5,
                            duration_ms = $6,
                            size_bytes = $7,
                            sha256 = $8,
                            etag = $9,
                            complete = $10,
                            stop_reason = $11,
                            ended_at = $12,
                            media_started_at = CASE WHEN $13 > 0 THEN $13 ELSE media_started_at END,
                            updated_at = $14
                        WHERE tenant_id = $15 AND recording_id = $16 AND session_id = $17
                        """,
                        rel_path, obj_key, codec or 'vp8', int(width or 0), int(height or 0),
                        int(duration_ms or 0), int(size_bytes or 0), safe_sha, local_etag,
                        1 if complete else 0, stop_reason or '',
                        float(ended_at if ended_at is not None else now),
                        float(media_started_at or 0.0), now,
                        self._tenant_id, recording_id, session_id,
                    )
                    row = await conn.fetchrow(
                        'SELECT * FROM computer_recordings WHERE tenant_id = $1 AND recording_id = $2 AND session_id = $3',
                        self._tenant_id, recording_id, session_id,
                    )
                    return self._row_dict(row) if row is not None else None

        return self._run(_op())

    def mark_recording_state(
        self,
        *,
        recording_id: str,
        session_id: str,
        state: str,
        stop_reason: str = '',
    ) -> None:
        now = time.time()

        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        UPDATE computer_recordings
                        SET state = $1,
                            stop_reason = CASE WHEN $2 != '' THEN $2 ELSE stop_reason END,
                            updated_at = $3
                        WHERE tenant_id = $4 AND recording_id = $5 AND session_id = $6
                        """,
                        state, stop_reason, now, self._tenant_id, recording_id, session_id,
                    )

        self._run(_op())

    def list_recordings(self, session_id: str) -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                sess = await conn.fetchrow(
                    'SELECT erased FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id, session_id,
                )
                if sess is not None and int(sess['erased']) != 0:
                    return []
                rows = await conn.fetch(
                    'SELECT * FROM computer_recordings WHERE tenant_id = $1 AND session_id = $2 ORDER BY started_at ASC, created_at ASC',
                    self._tenant_id, session_id,
                )
                return [self._row_dict(r) for r in rows]

        return self._run(_op())

    def head_recording_blob(self, session_id: str, recording_id: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Validate ownership & return `(head_meta, recording_row)` from shared `RecordingBlobStorePort`."""
        if self._recording_blob_store is None:
            raise PermissionError('computer-recording-shared-blob-store-unavailable')

        async def _get_meta() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                sess = await conn.fetchrow(
                    'SELECT erased FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id, session_id,
                )
                if sess is not None and int(sess['erased']) != 0:
                    raise KeyError('computer-recording-not-found')
                row = await conn.fetchrow(
                    'SELECT * FROM computer_recordings WHERE tenant_id = $1 AND recording_id = $2 AND session_id = $3',
                    self._tenant_id, recording_id, session_id,
                )
                if row is None:
                    raise KeyError('computer-recording-not-found')
                return self._row_dict(row)

        meta = self._run(_get_meta())
        obj_key = str(meta.get('storage_object_key') or meta.get('rel_path') or '')
        if meta.get('state') != 'ready' or not obj_key:
            raise ValueError('computer-recording-not-ready')
        head = self._recording_blob_store.head_recording(
            tenant_id=self._tenant_id,
            session_id=session_id,
            recording_id=recording_id,
            storage_object_key=obj_key,
        )
        if head is None:
            raise KeyError('computer-recording-not-found')
        return head, meta

    def open_recording_range(
        self,
        session_id: str,
        recording_id: str,
        *,
        start: int,
        end: int,
    ) -> Tuple[Iterator[bytes], Dict[str, Any]]:
        head, meta = self.head_recording_blob(session_id, recording_id)
        assert self._recording_blob_store is not None
        obj_key = str(head['storage_object_key'])
        stream = self._recording_blob_store.open_recording_range(
            tenant_id=self._tenant_id,
            session_id=session_id,
            recording_id=recording_id,
            storage_object_key=obj_key,
            start=start,
            end=end,
        )
        return stream, {**meta, **head}

    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        active_control = self.get_active_control_lease(session_id)
        active_conns = self.list_active_leases(session_id, lease_kind='connection')

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                sess = await conn.fetchrow(
                    'SELECT epoch, next_seq, erased FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id, session_id,
                )
                latest_asset = await conn.fetchrow(
                    """
                    SELECT asset_id, content_type, width, height, surface, slot, frame_seq, created_at
                    FROM computer_assets
                    WHERE tenant_id = $1 AND session_id = $2
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    self._tenant_id, session_id,
                )
                return {
                    'epoch': int(sess['epoch']) if sess is not None else 1,
                    'event_count': int(sess['next_seq']) if sess is not None else 0,
                    'erased': bool(int(sess['erased'])) if sess is not None else False,
                    'latest_frame': self._row_dict(latest_asset) if latest_asset is not None else None,
                    'active_control_lease': active_control,
                    'active_connections': active_conns,
                }

        return self._run(_op())

    def erase_session(
        self,
        session_id: str,
        *,
        workspace_id: str,
        persist_erasure_job: bool = False,
        extra_remote_refs: Optional[List[Dict[str, Any]]] = None,
        claim_owner: Optional[str] = None,
        lease_seconds: float = 60.0,
    ) -> Dict[str, Any]:
        now = time.time()

        async def _op() -> Tuple[Dict[str, Any], List[Tuple[str, str]]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sess = await conn.fetchrow(
                        'SELECT epoch FROM computer_sessions WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        self._tenant_id, session_id,
                    )
                    new_epoch = (int(sess['epoch']) + 1) if sess is not None else 2
                    if sess is not None:
                        await conn.execute(
                            """
                            UPDATE computer_sessions
                            SET erased = 1, epoch = $1, auth_generation = auth_generation + 1,
                                recording_epoch = recording_epoch + 1, updated_at = $2
                            WHERE tenant_id = $3 AND session_id = $4
                            """,
                            new_epoch, now, self._tenant_id, session_id,
                        )
                    else:
                        await conn.execute(
                            """
                            INSERT INTO computer_sessions (
                                tenant_id, session_id, principal_id, workspace_id,
                                epoch, next_seq, erased, updated_at
                            ) VALUES ($1, $2, '', $3, $4, 0, 1, $5)
                            """,
                            self._tenant_id, session_id, workspace_id, new_epoch, now,
                        )
                    tracked_leases = [
                        self._row_dict(r)
                        for r in await conn.fetch(
                            "SELECT lease_id, lease_kind, slot FROM computer_leases WHERE tenant_id = $1 AND session_id = $2 AND status = 'active'",
                            self._tenant_id, session_id,
                        )
                    ]
                    rec_rows = await conn.fetch(
                        'SELECT recording_id, storage_object_key FROM computer_recordings WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id, session_id,
                    )
                    rec_blobs = [
                        (str(r['recording_id']), str(r['storage_object_key'] or ''))
                        for r in rec_rows
                        if r['storage_object_key']
                    ]
                    erasure_job_id = ''
                    erasure_job_record: Optional[Dict[str, Any]] = None
                    if persist_erasure_job:
                        # Serialize per-(tenant, session) erasure queue deduplication across PG replicas!
                        await conn.execute(
                            'SELECT pg_advisory_xact_lock(hashtext($1), hashtext($2))',
                            f'cej:{self._tenant_id}', session_id,
                        )
                        manifest_refs: List[Dict[str, Any]] = []
                        seen_keys: set[Tuple[str, str]] = set()
                        # Pre-populate already-dispatched or already-queued refs across jobs!
                        for dr in await conn.fetch(
                            'SELECT ref_kind, ref_id FROM computer_erasure_dispatches WHERE tenant_id = $1 AND session_id = $2',
                            self._tenant_id, session_id,
                        ):
                            seen_keys.add((str(dr['ref_kind']), str(dr['ref_id'])))
                        for jr in await conn.fetch(
                            """
                            SELECT pending_refs_json FROM computer_erasure_jobs
                            WHERE tenant_id = $1 AND session_id = $2 AND status IN ('pending', 'retrying', 'quarantined')
                            """,
                            self._tenant_id, session_id,
                        ):
                            try:
                                for existing_ref in json.loads(str(jr['pending_refs_json'] or '[]')):
                                    if isinstance(existing_ref, dict):
                                        rk = str(existing_ref.get('kind') or '').strip()
                                        ri = str(existing_ref.get('id') or existing_ref.get('ref_id') or '').strip()
                                        if rk and ri:
                                            seen_keys.add((rk, ri))
                            except Exception:
                                pass
                        for lease in tracked_leases:
                            lk = str(lease.get('lease_kind') or '')
                            lid = str(lease.get('lease_id') or '').strip()
                            if not lid or lk not in ('connection', 'live_connection', 'control_lease', 'slot_grant'):
                                continue
                            norm_lk = 'connection' if lk == 'live_connection' else lk
                            key = (norm_lk, lid)
                            if key in seen_keys:
                                continue
                            seen_keys.add(key)
                            ref_item: Dict[str, Any] = {
                                'kind': norm_lk,
                                'id': lid,
                                'ref_id': lid,
                                'workspace_id': workspace_id,
                                'state': 'pending',
                                'dispatch_attempt_id': '',
                            }
                            if lease.get('slot'):
                                ref_item['slot'] = str(lease['slot'])
                            manifest_refs.append(ref_item)
                        for r in rec_rows:
                            rid = str(r['recording_id'] or '').strip()
                            if not rid or rid.startswith('pending:'):
                                continue
                            key = ('remote_recording', rid)
                            if key in seen_keys:
                                continue
                            seen_keys.add(key)
                            manifest_refs.append({
                                'kind': 'remote_recording',
                                'id': rid,
                                'ref_id': rid,
                                'workspace_id': workspace_id,
                                'state': 'pending',
                                'dispatch_attempt_id': '',
                            })
                        for extra in (extra_remote_refs or ()):
                            if not isinstance(extra, dict):
                                continue
                            ek = str(extra.get('kind') or '').strip()
                            erid = str(extra.get('id') or extra.get('ref_id') or '').strip()
                            if not ek or not erid:
                                continue
                            key = (ek, erid)
                            if key in seen_keys:
                                continue
                            seen_keys.add(key)
                            item = dict(extra)
                            item['kind'] = ek
                            item['id'] = erid
                            item['ref_id'] = erid
                            item.setdefault('workspace_id', workspace_id)
                            item.setdefault('state', 'pending')
                            item.setdefault('dispatch_attempt_id', '')
                            manifest_refs.append(item)
                        if manifest_refs:
                            erasure_job_id = f'cej-{secrets.token_hex(10)}'
                            eff_owner = str(claim_owner or '')[:128]
                            eff_status = 'retrying' if eff_owner else 'pending'
                            eff_epoch = 1 if eff_owner else 0
                            eff_exp = (now + max(5.0, float(lease_seconds))) if eff_owner else 0.0
                            await conn.execute(
                                """
                                INSERT INTO computer_erasure_jobs (
                                    tenant_id, job_id, session_id, workspace_id, status,
                                    pending_refs_json, last_error, attempts, max_attempts,
                                    next_retry_at, claim_owner, claim_epoch, claim_expires_at,
                                    last_attempt_at, created_at, updated_at
                                ) VALUES ($1, $2, $3, $4, $5, $6, '', 0, 8, $7, $8, $9, $10, $11, $11, $11)
                                """,
                                self._tenant_id, erasure_job_id, session_id, workspace_id, eff_status,
                                json.dumps(manifest_refs, sort_keys=True, separators=(',', ':')),
                                now, eff_owner, eff_epoch, eff_exp, now,
                            )
                            erasure_job_record = {
                                'job_id': erasure_job_id,
                                'session_id': session_id,
                                'tenant_id': self._tenant_id,
                                'workspace_id': workspace_id,
                                'status': eff_status,
                                'pending_refs': manifest_refs,
                                'attempts': 0,
                                'max_attempts': 8,
                                'claim_owner': eff_owner,
                                'claim_epoch': eff_epoch,
                                'claim_expires_at': eff_exp,
                            }
                    await conn.execute(
                        "UPDATE computer_leases SET status = 'revoked', updated_at = $1 WHERE tenant_id = $2 AND session_id = $3 AND status = 'active'",
                        now, self._tenant_id, session_id,
                    )
                    await conn.execute(
                        'DELETE FROM computer_events WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id, session_id,
                    )
                    await conn.execute(
                        'DELETE FROM computer_assets WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id, session_id,
                    )
                    await conn.execute(
                        'DELETE FROM computer_recordings WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id, session_id,
                    )
                    return {
                        'erased': True,
                        'epoch': new_epoch,
                        'tracked_leases': tracked_leases,
                        'tracked_recordings': [str(r['recording_id']) for r in rec_rows],
                        'tracked_recording_ids': [str(r['recording_id']) for r in rec_rows],
                        'failed_disk_paths': [],
                        'erasure_job_id': erasure_job_id,
                        'erasure_job': erasure_job_record,
                    }, rec_blobs

        result, rec_blobs = self._run(_op())
        failed_blobs: List[str] = []
        if self._recording_blob_store is not None:
            for rid, obj_key in rec_blobs:
                try:
                    deleted = self._recording_blob_store.delete_recording_blob(
                        tenant_id=self._tenant_id,
                        session_id=session_id,
                        recording_id=rid,
                        storage_object_key=obj_key,
                    )
                    if not deleted:
                        failed_blobs.append(obj_key)
                except Exception:
                    failed_blobs.append(obj_key)
        if failed_blobs:
            result['failed_recording_blobs'] = list(failed_blobs)
            result['failed_disk_paths'] = list(result.get('failed_disk_paths') or []) + [f'recording_blob:{k}' for k in failed_blobs]
        return result

    def reserve_remote_erasure_dispatch(
        self,
        *,
        session_id: str,
        ref_kind: str,
        ref_id: str,
        dispatch_attempt_id: str,
        job_id: str,
        tenant_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Atomically reserve cross-job single-dispatch slot for (tenant, session, ref_kind, ref_id) in PG18."""
        ts = time.time() if now is None else float(now)
        eff_tid = str(tenant_id or self._tenant_id)
        rk = str(ref_kind or '').strip()
        ri = str(ref_id or '').strip()

        async def _op() -> Tuple[bool, Optional[Dict[str, Any]]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    inserted = await conn.fetchrow(
                        """
                        INSERT INTO computer_erasure_dispatches (
                            tenant_id, session_id, ref_kind, ref_id, state,
                            dispatch_attempt_id, job_id, last_error, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, 'dispatched_unknown', $5, $6, '', $7, $7)
                        ON CONFLICT (tenant_id, session_id, ref_kind, ref_id) DO NOTHING
                        RETURNING ref_id
                        """,
                        eff_tid, session_id, rk, ri, str(dispatch_attempt_id or '')[:128], str(job_id or '')[:128], ts,
                    )
                    if inserted is not None:
                        return True, None
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM computer_erasure_dispatches
                        WHERE tenant_id = $1 AND session_id = $2 AND ref_kind = $3 AND ref_id = $4
                        """,
                        eff_tid, session_id, rk, ri,
                    )
                    return False, (self._row_dict(row) if row is not None else {'state': 'dispatched_unknown'})

        return self._run(_op())

    def update_remote_erasure_dispatch_state(
        self,
        *,
        session_id: str,
        ref_kind: str,
        ref_id: str,
        state: str,
        last_error: str = '',
        tenant_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> None:
        if state not in ('completed', 'quarantined'):
            return
        ts = time.time() if now is None else float(now)
        eff_tid = str(tenant_id or self._tenant_id)

        async def _op() -> None:
            async with self._pool.acquire() as conn:
                await conn.execute(
                    """
                    UPDATE computer_erasure_dispatches
                    SET state = $1, last_error = $2, updated_at = $3
                    WHERE tenant_id = $4 AND session_id = $5 AND ref_kind = $6 AND ref_id = $7
                      AND state = 'dispatched_unknown'
                    """,
                    state, str(last_error or '')[:256], ts, eff_tid, session_id, str(ref_kind or '').strip(), str(ref_id or '').strip(),
                )

        self._run(_op())

    def get_remote_erasure_dispatch(
        self,
        *,
        session_id: str,
        ref_kind: str,
        ref_id: str,
        tenant_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        eff_tid = str(tenant_id or self._tenant_id)

        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT * FROM computer_erasure_dispatches
                    WHERE tenant_id = $1 AND session_id = $2 AND ref_kind = $3 AND ref_id = $4
                    """,
                    eff_tid, session_id, str(ref_kind or '').strip(), str(ref_id or '').strip(),
                )
                return self._row_dict(row) if row is not None else None

        return self._run(_op())

    def record_erasure_job(
        self,
        *,
        session_id: str,
        workspace_id: str,
        pending_refs: List[Dict[str, Any]],
        last_error: str,
        max_attempts: int = 8,
        next_retry_at: Optional[float] = None,
        tenant_id: Optional[str] = None,
    ) -> str:
        now = time.time()
        eff_tid = str(tenant_id or self._tenant_id)
        job_id = f'cej-{secrets.token_hex(10)}'
        retry_ts = now if next_retry_at is None else float(next_retry_at)

        async def _op() -> str:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        'SELECT pg_advisory_xact_lock(hashtext($1), hashtext($2))',
                        f'cej:{eff_tid}', session_id,
                    )
                    seen_keys: set[Tuple[str, str]] = set()
                    for dr in await conn.fetch(
                        'SELECT ref_kind, ref_id FROM computer_erasure_dispatches WHERE tenant_id = $1 AND session_id = $2',
                        eff_tid, session_id,
                    ):
                        seen_keys.add((str(dr['ref_kind']), str(dr['ref_id'])))
                    existing_job_id = ''
                    for jr in await conn.fetch(
                        """
                        SELECT job_id, pending_refs_json FROM computer_erasure_jobs
                        WHERE tenant_id = $1 AND session_id = $2 AND status IN ('pending', 'retrying', 'quarantined')
                        ORDER BY created_at ASC
                        """,
                        eff_tid, session_id,
                    ):
                        if not existing_job_id:
                            existing_job_id = str(jr['job_id'])
                        try:
                            for er in json.loads(str(jr['pending_refs_json'] or '[]')):
                                if isinstance(er, dict):
                                    rk = str(er.get('kind') or '').strip()
                                    ri = str(er.get('id') or er.get('ref_id') or '').strip()
                                    if rk and ri:
                                        seen_keys.add((rk, ri))
                        except Exception:
                            pass
                    filtered_refs: List[Dict[str, Any]] = []
                    for ref in pending_refs:
                        if not isinstance(ref, dict):
                            continue
                        rk = str(ref.get('kind') or '').strip()
                        ri = str(ref.get('id') or ref.get('ref_id') or '').strip()
                        if rk and ri and (rk, ri) in seen_keys:
                            continue
                        if rk and ri:
                            seen_keys.add((rk, ri))
                        filtered_refs.append(ref)
                    if not filtered_refs:
                        return existing_job_id
                    await conn.execute(
                        """
                        INSERT INTO computer_erasure_jobs (
                            tenant_id, job_id, session_id, workspace_id, status,
                            pending_refs_json, last_error, attempts, max_attempts,
                            next_retry_at, claim_owner, claim_epoch, claim_expires_at,
                            last_attempt_at, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, 'pending', $5, $6, 1, $7, $8, '', 0, 0, $9, $9, $9)
                        """,
                        eff_tid,
                        job_id,
                        session_id,
                        workspace_id,
                        json.dumps(filtered_refs, sort_keys=True, separators=(',', ':')),
                        str(last_error or '')[:256],
                        max(1, int(max_attempts)),
                        retry_ts,
                        now,
                    )
                    return job_id

        return self._run(_op())

    def list_erasure_jobs(self, *, status: Optional[str] = None) -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                if status:
                    rows = await conn.fetch(
                        'SELECT * FROM computer_erasure_jobs WHERE tenant_id = $1 AND status = $2 ORDER BY created_at ASC',
                        self._tenant_id, status,
                    )
                else:
                    rows = await conn.fetch(
                        'SELECT * FROM computer_erasure_jobs WHERE tenant_id = $1 ORDER BY created_at ASC',
                        self._tenant_id,
                    )
                out: List[Dict[str, Any]] = []
                for r in rows:
                    d = self._row_dict(r)
                    try:
                        d['pending_refs'] = json.loads(d.pop('pending_refs_json', '[]'))
                    except Exception:
                        d['pending_refs'] = []
                    out.append(d)
                return out

        return self._run(_op())

    def claim_due_erasure_jobs(
        self,
        *,
        owner: str,
        now: Optional[float] = None,
        lease_seconds: float = 60.0,
        limit: int = 16,
        cross_tenant: bool = False,
    ) -> List[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, float(lease_seconds))
        lim = max(1, min(int(limit), 64))
        clean_owner = str(owner or 'worker')[:128]

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    if cross_tenant:
                        rows = await conn.fetch(
                            """
                            SELECT tenant_id, job_id, claim_epoch FROM computer_erasure_jobs
                            WHERE (status = 'pending' AND next_retry_at <= $1)
                               OR (status = 'retrying' AND claim_expires_at <= $1)
                            ORDER BY created_at ASC
                            LIMIT $2
                            FOR UPDATE SKIP LOCKED
                            """,
                            ts, lim,
                        )
                    else:
                        rows = await conn.fetch(
                            """
                            SELECT tenant_id, job_id, claim_epoch FROM computer_erasure_jobs
                            WHERE tenant_id = $1
                              AND ((status = 'pending' AND next_retry_at <= $2)
                                OR (status = 'retrying' AND claim_expires_at <= $2))
                            ORDER BY created_at ASC
                            LIMIT $3
                            FOR UPDATE SKIP LOCKED
                            """,
                            self._tenant_id, ts, lim,
                        )
                    claimed: List[Dict[str, Any]] = []
                    for r in rows:
                        tid = str(r['tenant_id'])
                        jid = str(r['job_id'])
                        prev_epoch = int(r['claim_epoch'] or 0)
                        next_epoch = prev_epoch + 1
                        updated = await conn.fetchrow(
                            """
                            UPDATE computer_erasure_jobs
                            SET status = 'retrying',
                                claim_owner = $1,
                                claim_epoch = $2,
                                claim_expires_at = $3,
                                last_attempt_at = $4,
                                updated_at = $4
                            WHERE tenant_id = $5 AND job_id = $6 AND claim_epoch = $7
                            RETURNING *
                            """,
                            clean_owner, next_epoch, exp, ts, tid, jid, prev_epoch,
                        )
                        if updated is not None:
                            d = self._row_dict(updated)
                            try:
                                d['pending_refs'] = json.loads(d.pop('pending_refs_json', '[]'))
                            except Exception:
                                d['pending_refs'] = []
                            claimed.append(d)
                    return claimed

        return self._run(_op())

    def update_erasure_job_progress(
        self,
        *,
        job_id: str,
        claim_owner: str,
        claim_epoch: int,
        pending_refs: List[Dict[str, Any]],
        status: Optional[str] = None,
        last_error: str = '',
        next_retry_at: Optional[float] = None,
        increment_attempts: bool = False,
        now: Optional[float] = None,
        tenant_id: Optional[str] = None,
        clock: Optional[Callable[[], float]] = None,
    ) -> bool:
        eff_tid = tenant_id or self._tenant_id

        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    cur_row = await conn.fetchrow(
                        'SELECT status, attempts, max_attempts, next_retry_at, claim_expires_at FROM computer_erasure_jobs WHERE tenant_id = $1 AND job_id = $2 AND claim_owner = $3 AND claim_epoch = $4 FOR UPDATE',
                        eff_tid, job_id, str(claim_owner), int(claim_epoch),
                    )
                    # Sample fresh comparison clock AFTER acquiring pool connection & FOR UPDATE row lock!
                    ts = (float(clock()) if clock is not None else time.time()) if now is None else float(now)
                    if cur_row is None or float(cur_row['claim_expires_at'] or 0.0) <= ts:
                        return False
                    next_attempts = int(cur_row['attempts'] or 0) + (1 if increment_attempts else 0)
                    max_att = int(cur_row['max_attempts'] or 8)
                    eff_status = status or str(cur_row['status'])
                    if eff_status == 'pending' and next_attempts >= max_att:
                        eff_status = 'quarantined'
                    eff_retry = float(cur_row['next_retry_at'] or 0.0) if next_retry_at is None else float(next_retry_at)
                    clear_claim = eff_status in ('pending', 'completed', 'quarantined')
                    updated = await conn.fetchrow(
                        """
                        UPDATE computer_erasure_jobs
                        SET status = $1,
                            pending_refs_json = $2,
                            last_error = $3,
                            attempts = $4,
                            next_retry_at = $5,
                            claim_owner = $6,
                            claim_expires_at = $7,
                            updated_at = $8
                        WHERE tenant_id = $9 AND job_id = $10 AND claim_owner = $11 AND claim_epoch = $12
                        RETURNING job_id
                        """,
                        eff_status,
                        json.dumps(pending_refs, sort_keys=True, separators=(',', ':')),
                        str(last_error or '')[:256],
                        next_attempts,
                        eff_retry,
                        '' if clear_claim else str(claim_owner),
                        0.0 if clear_claim else ts + 60.0,
                        ts,
                        eff_tid,
                        job_id,
                        str(claim_owner),
                        int(claim_epoch),
                    )
                    return updated is not None

        return self._run(_op())
