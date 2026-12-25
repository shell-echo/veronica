"""Scope-bound encrypted chunked object store, derived preview cache & BP03R2 erasure boundary.

Zero mandatory external dependencies (Python 3.14+ stdlib).

Security & compliance invariants:
  - Derived storage and key sovereignty belong exclusively to Veronica (never the worker).
  - Zero cross-tenant or cross-session deduplication: every chunk, manifest, derived artifact,
    opaque representation ID, and strong ETag is cryptographically bound to
    `(tenant_id, scope_id, session_generation, ...)`.
  - Large objects and media streams are stored in immutable verified chunks (default 256 KiB);
    each chunk is independently authenticated and SHA-256 verified before emission to a client,
    detecting truncation, chunk swap, reordering, or wrong-object substitution.
  - BP03R2 per-session-generation erasable cryptographic boundary:
    - Erasing a session immediately increments generation (blocking all reads, writes,
      in-flight streams, cache hits, and late worker commits), destroys the generation key,
      records persistent retryable cleanup obligations, and distinguishes
      `access_blocked`, `cleanup_pending`, and `verified_erased`.
    - Backup/restart recovery replays persisted erasure dispositions before serving any data.
  - Pluggable `CryptoEnvelopePort`: uses optional `cryptography` AES-256-GCM when installed
    and explicitly enabled, or a stdlib HKDF-SHA256 + Encrypt-then-MAC (HMAC-SHA256) envelope
    adapter without inventing non-standard primitives (honestly reported via `crypto_backend`).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Protocol, Tuple
from uuid import uuid4

from veronica.preview_contract import (
    PreviewJob,
)


DEFAULT_CHUNK_SIZE = 256 * 1024  # 256 KiB immutable verified chunks
_ENVELOPE_MAGIC = b'VPCE01'      # Veronica Preview Chunk Envelope v1


# ── Pluggable Cryptographic Envelope Port ────────────────────────────────────

class CryptoEnvelopePort(Protocol):
    backend_name: str

    def seal(self, key: bytes, *, aad: bytes, plaintext: bytes) -> bytes:
        ...

    def unseal(self, key: bytes, *, aad: bytes, ciphertext: bytes) -> bytes:
        ...


def _hkdf_sha256(ikm: bytes, salt: bytes, info: bytes, length: int) -> bytes:
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    okm = bytearray()
    t = b''
    counter = 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([counter]), hashlib.sha256).digest()
        okm.extend(t)
        counter += 1
    return bytes(okm[:length])


class StdlibEtMCryptoEnvelope:
    """Zero-dependency HKDF-SHA256 + SHA-256-CTR + HMAC-SHA256 Encrypt-then-MAC adapter."""

    backend_name = 'stdlib-hkdf-sha256-etm'

    @staticmethod
    def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
        out = bytearray()
        ctr = 0
        while len(out) < length:
            block = hmac.new(enc_key, nonce + struct.pack('>Q', ctr), hashlib.sha256).digest()
            out.extend(block)
            ctr += 1
        return bytes(out[:length])

    def seal(self, key: bytes, *, aad: bytes, plaintext: bytes) -> bytes:
        nonce = os.urandom(16)
        enc_key = _hkdf_sha256(key, nonce, b'veronica-preview-enc', 32)
        mac_key = _hkdf_sha256(key, nonce, b'veronica-preview-mac', 32)
        ks = self._keystream(enc_key, nonce, len(plaintext))
        ct = bytes(a ^ b for a, b in zip(plaintext, ks))
        tag = hmac.new(mac_key, _ENVELOPE_MAGIC + nonce + struct.pack('>I', len(aad)) + aad + ct, hashlib.sha256).digest()
        return _ENVELOPE_MAGIC + nonce + tag + ct

    def unseal(self, key: bytes, *, aad: bytes, ciphertext: bytes) -> bytes:
        header_len = len(_ENVELOPE_MAGIC) + 16 + 32
        if len(ciphertext) < header_len or not ciphertext.startswith(_ENVELOPE_MAGIC):
            raise PermissionError('crypto-envelope-malformed')
        nonce = ciphertext[len(_ENVELOPE_MAGIC):len(_ENVELOPE_MAGIC) + 16]
        tag = ciphertext[len(_ENVELOPE_MAGIC) + 16:header_len]
        ct = ciphertext[header_len:]
        enc_key = _hkdf_sha256(key, nonce, b'veronica-preview-enc', 32)
        mac_key = _hkdf_sha256(key, nonce, b'veronica-preview-mac', 32)
        expected_tag = hmac.new(
            mac_key, _ENVELOPE_MAGIC + nonce + struct.pack('>I', len(aad)) + aad + ct, hashlib.sha256
        ).digest()
        if not hmac.compare_digest(tag, expected_tag):
            raise PermissionError('crypto-envelope-auth-failed')
        ks = self._keystream(enc_key, nonce, len(ct))
        return bytes(a ^ b for a, b in zip(ct, ks))


class AesGcmCryptoEnvelope:
    """Optional AES-256-GCM adapter when `cryptography` is installed."""

    backend_name = 'cryptography-aes-256-gcm'

    def __init__(self) -> None:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore[import-not-found]
        self._aesgcm_cls = AESGCM

    def seal(self, key: bytes, *, aad: bytes, plaintext: bytes) -> bytes:
        nonce = os.urandom(12)
        aes = self._aesgcm_cls(key[:32])
        ct = aes.encrypt(nonce, plaintext, aad)
        return _ENVELOPE_MAGIC + b'G' + nonce + ct

    def unseal(self, key: bytes, *, aad: bytes, ciphertext: bytes) -> bytes:
        prefix_len = len(_ENVELOPE_MAGIC) + 1 + 12
        if len(ciphertext) < prefix_len or not ciphertext.startswith(_ENVELOPE_MAGIC + b'G'):
            raise PermissionError('crypto-envelope-malformed')
        nonce = ciphertext[len(_ENVELOPE_MAGIC) + 1:prefix_len]
        ct = ciphertext[prefix_len:]
        aes = self._aesgcm_cls(key[:32])
        try:
            return aes.decrypt(nonce, ct, aad)
        except Exception as exc:
            raise PermissionError('crypto-envelope-auth-failed') from exc


def default_crypto_envelope() -> CryptoEnvelopePort:
    if os.environ.get('VERONICA_PREVIEW_USE_AESGCM', '').strip() == '1':
        try:
            return AesGcmCryptoEnvelope()
        except ImportError as exc:
            raise RuntimeError('preview-aesgcm-requested-but-cryptography-missing') from exc
    return StdlibEtMCryptoEnvelope()


# ── BP03R2 Per-Session-Generation Erasable Key Store ─────────────────────────

class SessionGenerationKeyStore:
    """Persistent per-(tenant, scope, generation) key & erasure disposition authority."""

    def __init__(
        self,
        db_path: Path,
        *,
        envelope: Optional[CryptoEnvelopePort] = None,
        cleanup_hook: Optional[Callable[[str, str, int], None]] = None,
        pg_conn: Optional[Any] = None,
    ) -> None:
        raw_p = Path(db_path)
        if raw_p.is_symlink():
            raise ValueError('key-store-symlink-rejected')
        self._db_path = raw_p.resolve()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._envelope = envelope or default_crypto_envelope()
        self._cleanup_hooks: List[Callable[[str, str, int], None]] = []
        if cleanup_hook is not None:
            self._cleanup_hooks.append(cleanup_hook)
        self._lock = threading.RLock()
        self._closed = False
        if pg_conn is not None:
            self._conn: Any = pg_conn
        else:
            self._conn = sqlite3.connect(str(self._db_path), timeout=30.0, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            try:
                self._conn.execute('PRAGMA journal_mode=WAL')
                self._conn.execute('PRAGMA synchronous=FULL')
                self._conn.execute('PRAGMA busy_timeout=30000')
                self._init_schema()
            except BaseException:
                self._conn.close()
                raise

    @property
    def crypto_backend(self) -> str:
        return self._envelope.backend_name

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS session_generations (
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    current_generation INTEGER NOT NULL DEFAULT 1,
                    erasure_state TEXT NOT NULL DEFAULT 'active',
                    erased_below_generation INTEGER NOT NULL DEFAULT 0,
                    last_reason TEXT NOT NULL DEFAULT '',
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, scope_id)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS generation_keys (
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    key_material BLOB,
                    destroyed INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    destroyed_at REAL,
                    PRIMARY KEY (tenant_id, scope_id, generation)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS erasure_obligations (
                    obligation_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    erased_generation INTEGER NOT NULL,
                    state TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT NOT NULL DEFAULT '',
                    reason TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )

    def set_cleanup_hook(self, hook: Callable[[str, str, int], None]) -> None:
        self._cleanup_hooks = [hook]

    def add_cleanup_hook(self, hook: Callable[[str, str, int], None]) -> None:
        if hook not in self._cleanup_hooks:
            self._cleanup_hooks.append(hook)

    def _run_cleanup_hooks(self, tenant_id: str, scope_id: str, erased_gen: int) -> None:
        for hook in list(self._cleanup_hooks):
            hook(tenant_id, scope_id, erased_gen)

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()

    def current_generation(self, tenant_id: str, scope_id: str) -> int:
        with self._lock:
            row = self._conn.execute(
                'SELECT current_generation FROM session_generations WHERE tenant_id = ? AND scope_id = ?',
                (tenant_id, scope_id),
            ).fetchone()
            if row is not None:
                return int(row['current_generation'])
            now = time.time()
            with self._conn:
                self._conn.execute(
                    """
                    INSERT INTO session_generations
                        (tenant_id, scope_id, current_generation, erasure_state, erased_below_generation, last_reason, updated_at)
                    VALUES (?, ?, 1, 'active', 0, '', ?)
                    ON CONFLICT (tenant_id, scope_id) DO NOTHING
                    """,
                    (tenant_id, scope_id, now),
                )
            return 1

    def is_erased(self, tenant_id: str, scope_id: str, generation: Optional[int] = None) -> bool:
        with self._lock:
            row = self._conn.execute(
                'SELECT current_generation, erasure_state, erased_below_generation FROM session_generations WHERE tenant_id = ? AND scope_id = ?',
                (tenant_id, scope_id),
            ).fetchone()
            if row is None:
                return False
            # Persistent erasure barrier: once a scope enters erased states, reject ALL access including current_generation
            if str(row['erasure_state']) in ('access_blocked', 'cleanup_pending', 'verified_erased'):
                return True
            if generation is not None:
                if generation <= int(row['erased_below_generation']):
                    return True
                if generation != int(row['current_generation']):
                    return True
                k_row = self._conn.execute(
                    'SELECT destroyed FROM generation_keys WHERE tenant_id = ? AND scope_id = ? AND generation = ?',
                    (tenant_id, scope_id, generation),
                ).fetchone()
                if k_row is not None and int(k_row['destroyed']) == 1:
                    return True
            return False

    def _get_or_create_key(self, tenant_id: str, scope_id: str, generation: int) -> bytes:
        with self._lock:
            if self.is_erased(tenant_id, scope_id, generation):
                raise PermissionError('session-generation-erased')
            row = self._conn.execute(
                'SELECT key_material, destroyed FROM generation_keys WHERE tenant_id = ? AND scope_id = ? AND generation = ?',
                (tenant_id, scope_id, generation),
            ).fetchone()
            if row is not None:
                if int(row['destroyed']) == 1 or not row['key_material']:
                    raise PermissionError('session-generation-key-destroyed')
                return bytes(row['key_material'])
            raw_key = os.urandom(32)
            now = time.time()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                if self.is_erased(tenant_id, scope_id, generation):
                    raise PermissionError('session-generation-erased')
                self._conn.execute(
                    """
                    INSERT INTO session_generations
                        (tenant_id, scope_id, current_generation, erasure_state, erased_below_generation, last_reason, updated_at)
                    VALUES (?, ?, ?, 'active', 0, '', ?)
                    ON CONFLICT (tenant_id, scope_id) DO NOTHING
                    """,
                    (tenant_id, scope_id, generation, now),
                )
                self._conn.execute(
                    """
                    INSERT INTO generation_keys
                        (tenant_id, scope_id, generation, key_material, destroyed, created_at, destroyed_at)
                    VALUES (?, ?, ?, ?, 0, ?, NULL)
                    ON CONFLICT (tenant_id, scope_id, generation) DO NOTHING
                    """,
                    (tenant_id, scope_id, generation, raw_key, now),
                )
                final_row = self._conn.execute(
                    'SELECT key_material, destroyed FROM generation_keys WHERE tenant_id = ? AND scope_id = ? AND generation = ?',
                    (tenant_id, scope_id, generation),
                ).fetchone()
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise
            if final_row is None or int(final_row['destroyed']) == 1 or not final_row['key_material']:
                raise PermissionError('session-generation-key-destroyed')
            return bytes(final_row['key_material'])

    def derive_scope_hmac(self, tenant_id: str, scope_id: str, generation: int, label: str) -> str:
        """Derive a scope-private opaque token/ETag that prevents cross-session equality probing."""
        key = self._get_or_create_key(tenant_id, scope_id, generation)
        return hmac.new(key, f'{tenant_id}|{scope_id}|{generation}|{label}'.encode('utf-8'), hashlib.sha256).hexdigest()

    def seal(self, tenant_id: str, scope_id: str, generation: int, *, aad: bytes, plaintext: bytes) -> bytes:
        key = self._get_or_create_key(tenant_id, scope_id, generation)
        return self._envelope.seal(key, aad=aad, plaintext=plaintext)

    def unseal(self, tenant_id: str, scope_id: str, generation: int, *, aad: bytes, ciphertext: bytes) -> bytes:
        key = self._get_or_create_key(tenant_id, scope_id, generation)
        return self._envelope.unseal(key, aad=aad, ciphertext=ciphertext)

    def erase_scope(self, tenant_id: str, scope_id: str, *, reason: str = 'bp03r2-erasure') -> Dict[str, Any]:
        """Atomically block access, destroy generation keys, advance generation, and schedule/run physical cleanup."""
        now = time.time()
        clean_reason = str(reason or 'bp03r2-erasure').strip()[:200]
        obligation_id = 'erob_' + uuid4().hex

        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                row = self._conn.execute(
                    'SELECT current_generation, erased_below_generation FROM session_generations WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                ).fetchone()
                cur_gen = int(row['current_generation']) if row is not None else 1
                next_gen = cur_gen + 1

                # Immediately advance generation & record access_blocked + cleanup_pending
                self._conn.execute(
                    """
                    INSERT INTO session_generations
                        (tenant_id, scope_id, current_generation, erasure_state, erased_below_generation, last_reason, updated_at)
                    VALUES (?, ?, ?, 'access_blocked', ?, ?, ?)
                    ON CONFLICT(tenant_id, scope_id) DO UPDATE SET
                        current_generation = excluded.current_generation,
                        erasure_state = 'access_blocked',
                        erased_below_generation = excluded.erased_below_generation,
                        last_reason = excluded.last_reason,
                        updated_at = excluded.updated_at
                    """,
                    (tenant_id, scope_id, next_gen, cur_gen, clean_reason, now),
                )
                # Cryptographically destroy all keys <= cur_gen
                self._conn.execute(
                    """
                    UPDATE generation_keys
                    SET key_material = NULL, destroyed = 1, destroyed_at = ?
                    WHERE tenant_id = ? AND scope_id = ? AND generation <= ?
                    """,
                    (now, tenant_id, scope_id, cur_gen),
                )
                self._conn.execute(
                    """
                    INSERT INTO erasure_obligations
                        (obligation_id, tenant_id, scope_id, erased_generation, state, attempts, last_error, reason, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 'cleanup_pending', 0, '', ?, ?, ?)
                    """,
                    (obligation_id, tenant_id, scope_id, cur_gen, clean_reason, now, now),
                )
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise

        # Attempt immediate physical cleanup; failures persist as retryable `cleanup_pending`
        self._execute_obligation(obligation_id, tenant_id, scope_id, cur_gen)
        return self.erasure_status(tenant_id, scope_id)

    def _execute_obligation(self, obligation_id: str, tenant_id: str, scope_id: str, erased_gen: int) -> bool:
        now = time.time()
        try:
            with self._lock:
                has_hooks = bool(self._cleanup_hooks)
            if not has_hooks:
                # NEW-P0-03: Never falsely mark verified_erased when no physical cleanup hooks are registered
                raise RuntimeError('erasure-cleanup-hooks-unregistered')
            self._run_cleanup_hooks(tenant_id, scope_id, erased_gen)
            with self._lock:
                with self._conn:
                    self._conn.execute(
                        """
                        UPDATE erasure_obligations
                        SET state = 'verified_erased', attempts = attempts + 1, last_error = '', updated_at = ?
                        WHERE obligation_id = ?
                        """,
                        (now, obligation_id),
                    )
                    pending = self._conn.execute(
                        "SELECT COUNT(*) FROM erasure_obligations WHERE tenant_id = ? AND scope_id = ? AND state != 'verified_erased'",
                        (tenant_id, scope_id),
                    ).fetchone()[0]
                    next_scope_state = 'verified_erased' if int(pending) == 0 else 'cleanup_pending'
                    self._conn.execute(
                        'UPDATE session_generations SET erasure_state = ?, updated_at = ? WHERE tenant_id = ? AND scope_id = ?',
                        (next_scope_state, now, tenant_id, scope_id),
                    )
            return True
        except Exception as exc:
            err_msg = str(exc)[:200]
            with self._lock:
                with self._conn:
                    self._conn.execute(
                        """
                        UPDATE erasure_obligations
                        SET state = 'cleanup_pending', attempts = attempts + 1, last_error = ?, updated_at = ?
                        WHERE obligation_id = ?
                        """,
                        (err_msg, now, obligation_id),
                    )
                    self._conn.execute(
                        "UPDATE session_generations SET erasure_state = 'cleanup_pending', updated_at = ? WHERE tenant_id = ? AND scope_id = ?",
                        (now, tenant_id, scope_id),
                    )
            return False

    def retry_pending_cleanups(self, *, tenant_id: Optional[str] = None) -> Dict[str, int]:
        with self._lock:
            if tenant_id is not None:
                rows = self._conn.execute(
                    "SELECT obligation_id, tenant_id, scope_id, erased_generation FROM erasure_obligations WHERE tenant_id = ? AND state != 'verified_erased'",
                    (tenant_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT obligation_id, tenant_id, scope_id, erased_generation FROM erasure_obligations WHERE state != 'verified_erased'"
                ).fetchall()
        succeeded = 0
        failed = 0
        for r in rows:
            if self._execute_obligation(r['obligation_id'], r['tenant_id'], r['scope_id'], int(r['erased_generation'])):
                succeeded += 1
            else:
                failed += 1
        return {'retried': len(rows), 'succeeded': succeeded, 'failed': failed}

    def replay_erasure_dispositions(self) -> Dict[str, int]:
        """Replay all recorded erasure dispositions on startup or backup restore before serving reads."""
        with self._lock:
            rows = self._conn.execute(
                'SELECT tenant_id, scope_id, erased_below_generation FROM session_generations WHERE erased_below_generation > 0'
            ).fetchall()
        replayed = 0
        replay_failed = 0
        for r in rows:
            tid = str(r['tenant_id'])
            sid = str(r['scope_id'])
            gen = int(r['erased_below_generation'])
            try:
                self._run_cleanup_hooks(tid, sid, gen)
            except Exception as exc:
                replay_failed += 1
                now = time.time()
                err_msg = str(exc)[:200]
                ob_id = f'eob_replay_{uuid4().hex}'
                with self._lock:
                    with self._conn:
                        self._conn.execute(
                            """
                            INSERT INTO erasure_obligations
                                (obligation_id, tenant_id, scope_id, erased_generation, state, attempts, last_error, reason, created_at, updated_at)
                            VALUES (?, ?, ?, ?, 'cleanup_pending', 1, ?, 'startup-replay-failure', ?, ?)
                            """,
                            (ob_id, tid, sid, gen, err_msg, now, now),
                        )
                        self._conn.execute(
                            "UPDATE session_generations SET erasure_state = 'cleanup_pending', updated_at = ? WHERE tenant_id = ? AND scope_id = ?",
                            (now, tid, sid),
                        )
            replayed += 1
        retry_res = self.retry_pending_cleanups()
        return {
            'dispositions_replayed': replayed,
            'replay_failed': replay_failed,
            **retry_res,
        }

    def erasure_status(self, tenant_id: str, scope_id: str) -> Dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM session_generations WHERE tenant_id = ? AND scope_id = ?',
                (tenant_id, scope_id),
            ).fetchone()
            obs = self._conn.execute(
                'SELECT obligation_id, erased_generation, state, attempts, last_error, reason, updated_at '
                'FROM erasure_obligations WHERE tenant_id = ? AND scope_id = ? ORDER BY created_at DESC LIMIT 20',
                (tenant_id, scope_id),
            ).fetchall()
            if row is None:
                return {
                    'tenant_id': tenant_id,
                    'scope_id': scope_id,
                    'current_generation': 1,
                    'erased_below_generation': 0,
                    'state': 'active',
                    'access_blocked': False,
                    'cleanup_pending': False,
                    'verified_erased': False,
                    'obligations': [],
                }
            st = str(row['erasure_state'])
            pending_cnt = sum(1 for o in obs if o['state'] != 'verified_erased')
            return {
                'tenant_id': tenant_id,
                'scope_id': scope_id,
                'current_generation': int(row['current_generation']),
                'erased_below_generation': int(row['erased_below_generation']),
                'state': st,
                'access_blocked': int(row['erased_below_generation']) > 0,
                'cleanup_pending': pending_cnt > 0 or st == 'cleanup_pending',
                'verified_erased': int(row['erased_below_generation']) > 0 and pending_cnt == 0 and st == 'verified_erased',
                'last_reason': row['last_reason'],
                'updated_at': float(row['updated_at']),
                'obligations': [dict(o) for o in obs],
            }


# ── Encrypted Chunked Object Store, Derived Cache & Job Store ────────────────

class EncryptedChunkedDerivedStore:
    """Scope-isolated, encrypted, per-chunk verified object & derived artifact store."""

    def __init__(
        self,
        root_dir: Path,
        key_store: SessionGenerationKeyStore,
        *,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        pg_conn: Optional[Any] = None,
    ) -> None:
        raw_root = Path(root_dir)
        if raw_root.is_symlink():
            raise ValueError('derived-store-symlink-rejected')
        self._root = raw_root.resolve()
        self._root.mkdir(parents=True, mode=0o700, exist_ok=True)
        self._blobs_dir = self._root / 'chunks'
        self._blobs_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
        self._key_store = key_store
        self._chunk_size = max(4096, int(chunk_size))
        self._lock = threading.RLock()
        self._closed = False
        if pg_conn is not None:
            self._conn: Any = pg_conn
        else:
            self._conn = sqlite3.connect(str(self._root / 'derived_index.sqlite'), timeout=30.0, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            try:
                self._conn.execute('PRAGMA journal_mode=WAL')
                self._conn.execute('PRAGMA synchronous=FULL')
                self._conn.execute('PRAGMA busy_timeout=30000')
                self._init_schema()
            except BaseException:
                self._conn.close()
                raise
        self._key_store.add_cleanup_hook(self.purge_erased_generations)

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunked_objects (
                    object_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    source_key TEXT NOT NULL,
                    total_bytes INTEGER NOT NULL,
                    total_sha256 TEXT NOT NULL,
                    chunk_size INTEGER NOT NULL,
                    manifest_sealed BLOB NOT NULL,
                    metadata_json TEXT NOT NULL,
                    invalidated INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS derived_cache (
                    cache_key TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    source_key TEXT NOT NULL,
                    source_version_token TEXT NOT NULL,
                    payload_sealed BLOB NOT NULL,
                    invalidated INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS preview_jobs (
                    job_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    source_key TEXT NOT NULL,
                    descriptor_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    attempt INTEGER NOT NULL,
                    converter_id TEXT NOT NULL,
                    source_version_token TEXT NOT NULL,
                    policy_version INTEGER NOT NULL,
                    session_generation INTEGER NOT NULL,
                    error_code TEXT,
                    capability_mode TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_chunked_scope ON chunked_objects (tenant_id, scope_id, generation)'
            )
            self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_derived_scope ON derived_cache (tenant_id, scope_id, source_key)'
            )

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()

    def _scope_dir(self, tenant_id: str, scope_id: str, generation: int) -> Path:
        tag = hashlib.sha256(f'{tenant_id}\0{scope_id}\0{generation}'.encode('utf-8')).hexdigest()[:32]
        return self._blobs_dir / tag

    def _chunk_path(self, tenant_id: str, scope_id: str, generation: int, object_id: str, idx: int) -> Path:
        return self._scope_dir(tenant_id, scope_id, generation) / object_id / f'chunk_{idx:06d}.enc'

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
        """Store an immutable encrypted chunked object with per-chunk SHA-256 manifest."""
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            raise PermissionError('session-generation-erased')

        object_id = 'chk_' + uuid4().hex
        obj_dir = self._scope_dir(tenant_id, scope_id, generation) / object_id
        obj_dir.mkdir(parents=True, mode=0o700, exist_ok=True)

        total_sha = hashlib.sha256(data).hexdigest()
        chunks_meta: List[Dict[str, Any]] = []
        offset = 0
        idx = 0
        try:
            while offset < len(data) or (len(data) == 0 and idx == 0):
                piece = data[offset:offset + self._chunk_size]
                piece_sha = hashlib.sha256(piece).hexdigest()
                aad = f'chunk|{tenant_id}|{scope_id}|{generation}|{object_id}|{idx}|{len(piece)}|{piece_sha}'.encode('utf-8')
                sealed = self._key_store.seal(tenant_id, scope_id, generation, aad=aad, plaintext=piece)
                c_path = self._chunk_path(tenant_id, scope_id, generation, object_id, idx)
                fd = os.open(c_path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o400)
                with os.fdopen(fd, 'wb') as fp:
                    fp.write(sealed)
                    fp.flush()
                    os.fsync(fd)
                chunks_meta.append({
                    'index': idx,
                    'offset': offset,
                    'length': len(piece),
                    'sha256': piece_sha,
                })
                offset += len(piece)
                idx += 1
                if len(data) == 0:
                    break

            manifest_doc = {
                'object_id': object_id,
                'total_bytes': len(data),
                'total_sha256': total_sha,
                'chunk_size': self._chunk_size,
                'chunks': chunks_meta,
            }
            manifest_aad = f'manifest|{tenant_id}|{scope_id}|{generation}|{object_id}'.encode('utf-8')
            manifest_sealed = self._key_store.seal(
                tenant_id,
                scope_id,
                generation,
                aad=manifest_aad,
                plaintext=json.dumps(manifest_doc, sort_keys=True, separators=(',', ':')).encode('utf-8'),
            )

            # Atomic generation check before committing object metadata (blocks late commit after erasure)
            with self._lock:
                if self._key_store.is_erased(tenant_id, scope_id, generation):
                    raise PermissionError('session-generation-erased')
                with self._conn:
                    self._conn.execute(
                        """
                        INSERT INTO chunked_objects (
                            object_id, tenant_id, scope_id, generation, source_key,
                            total_bytes, total_sha256, chunk_size, manifest_sealed, metadata_json,
                            invalidated, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                        """,
                        (
                            object_id,
                            tenant_id,
                            scope_id,
                            generation,
                            object_key,
                            len(data),
                            total_sha,
                            self._chunk_size,
                            manifest_sealed,
                            json.dumps(dict(metadata), sort_keys=True, separators=(',', ':')),
                            time.time(),
                        ),
                    )
        except BaseException:
            shutil.rmtree(obj_dir, ignore_errors=True)
            raise

        return {
            'object_id': object_id,
            'total_bytes': len(data),
            'total_sha256': total_sha,
            'chunk_count': len(chunks_meta),
        }

    def get_chunked_object_info(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_id: str,
    ) -> Dict[str, Any]:
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            raise PermissionError('session-generation-erased')
        with self._lock:
            row = self._conn.execute(
                """
                SELECT * FROM chunked_objects
                WHERE object_id = ? AND tenant_id = ? AND scope_id = ? AND generation = ? AND invalidated = 0
                """,
                (object_id, tenant_id, scope_id, generation),
            ).fetchone()
        if row is None:
            raise FileNotFoundError('chunked-object-not-found')
        return {
            'object_id': row['object_id'],
            'total_bytes': int(row['total_bytes']),
            'total_sha256': row['total_sha256'],
            'chunk_size': int(row['chunk_size']),
            'metadata': json.loads(row['metadata_json'] or '{}'),
        }

    def read_verified_range(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_id: str,
        start: int,
        end: int,
        lease_check: Optional[Callable[[int], None]] = None,
    ) -> Iterator[bytes]:
        """Stream `[start, end]` inclusive, decrypting and SHA-256 verifying every chunk before yielding."""
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            raise PermissionError('session-generation-erased')
        with self._lock:
            row = self._conn.execute(
                """
                SELECT total_bytes, manifest_sealed, invalidated FROM chunked_objects
                WHERE object_id = ? AND tenant_id = ? AND scope_id = ? AND generation = ?
                """,
                (object_id, tenant_id, scope_id, generation),
            ).fetchone()
        if row is None or int(row['invalidated']) != 0:
            raise PermissionError('chunked-object-invalidated')

        manifest_aad = f'manifest|{tenant_id}|{scope_id}|{generation}|{object_id}'.encode('utf-8')
        manifest_bytes = self._key_store.unseal(
            tenant_id, scope_id, generation, aad=manifest_aad, ciphertext=bytes(row['manifest_sealed'])
        )
        manifest = json.loads(manifest_bytes.decode('utf-8'))
        total_bytes = int(manifest['total_bytes'])
        if total_bytes == 0:
            return
        if start < 0 or end < start or end >= total_bytes:
            raise ValueError('chunk-range-out-of-bounds')

        emitted = 0
        for chunk_meta in manifest['chunks']:
            c_off = int(chunk_meta['offset'])
            c_len = int(chunk_meta['length'])
            c_end = c_off + c_len - 1
            if c_end < start:
                continue
            if c_off > end:
                break

            # Re-verify erasure & revocation lease before every chunk
            if self._key_store.is_erased(tenant_id, scope_id, generation):
                raise PermissionError('session-generation-erased-mid-stream')
            if lease_check is not None:
                lease_check(emitted)

            c_idx = int(chunk_meta['index'])
            c_sha = str(chunk_meta['sha256'])
            c_path = self._chunk_path(tenant_id, scope_id, generation, object_id, c_idx)
            try:
                fd = os.open(c_path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
                with os.fdopen(fd, 'rb') as fp:
                    sealed = fp.read()
            except OSError as exc:
                raise PermissionError('chunk-missing-or-unreadable') from exc

            aad = f'chunk|{tenant_id}|{scope_id}|{generation}|{object_id}|{c_idx}|{c_len}|{c_sha}'.encode('utf-8')
            plain = self._key_store.unseal(tenant_id, scope_id, generation, aad=aad, ciphertext=sealed)
            if len(plain) != c_len or hashlib.sha256(plain).hexdigest() != c_sha:
                raise PermissionError('chunk-integrity-violation')

            slice_start = max(0, start - c_off)
            slice_end = min(c_len, (end - c_off) + 1)
            piece = plain[slice_start:slice_end]
            emitted += len(piece)
            yield piece

        expected_len = (end - start) + 1
        if emitted != expected_len:
            raise PermissionError('chunk-short-read-violation')

    # ── Scope-Bound Derived Preview Cache (Zero Cross-Session Dedup) ─────────

    @staticmethod
    def build_cache_key(
        *,
        tenant_id: str,
        scope_id: str,
        session_generation: int,
        source_kind: str,
        immutable_source_version: str,
        content_and_closure_digest: str,
        converter_id: str,
        converter_version: str,
        font_locale_profile: str,
        output_spec: str,
        policy_version: int,
        auth_projection: str = '',
    ) -> str:
        parts = [
            tenant_id,
            scope_id,
            str(session_generation),
            source_kind,
            immutable_source_version,
            content_and_closure_digest,
            converter_id,
            converter_version,
            font_locale_profile,
            output_spec,
            str(policy_version),
            auth_projection,
        ]
        return 'pcache_' + hashlib.sha256('|'.join(parts).encode('utf-8')).hexdigest()

    def put_derived_payload(
        self,
        *,
        cache_key: str,
        tenant_id: str,
        scope_id: str,
        generation: int,
        source_key: str,
        source_version_token: str,
        payload: Mapping[str, Any],
        current_version_check: Optional[Callable[[], bool]] = None,
    ) -> bool:
        """Atomically persist derived payload only if generation and source version are still current."""
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            return False
        aad = f'derived|{tenant_id}|{scope_id}|{generation}|{cache_key}'.encode('utf-8')
        sealed = self._key_store.seal(
            tenant_id,
            scope_id,
            generation,
            aad=aad,
            plaintext=json.dumps(dict(payload), sort_keys=True, separators=(',', ':')).encode('utf-8'),
        )
        with self._lock:
            if self._key_store.is_erased(tenant_id, scope_id, generation):
                return False
            if current_version_check is not None and not current_version_check():
                return False
            with self._conn:
                self._conn.execute(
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
                    (
                        cache_key,
                        tenant_id,
                        scope_id,
                        generation,
                        source_key,
                        source_version_token,
                        sealed,
                        time.time(),
                    ),
                )
        return True

    def get_derived_payload(
        self,
        *,
        cache_key: str,
        tenant_id: str,
        scope_id: str,
        generation: int,
    ) -> Optional[Dict[str, Any]]:
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            return None
        with self._lock:
            row = self._conn.execute(
                """
                SELECT payload_sealed FROM derived_cache
                WHERE cache_key = ? AND tenant_id = ? AND scope_id = ? AND generation = ? AND invalidated = 0
                """,
                (cache_key, tenant_id, scope_id, generation),
            ).fetchone()
        if row is None:
            return None
        aad = f'derived|{tenant_id}|{scope_id}|{generation}|{cache_key}'.encode('utf-8')
        raw = self._key_store.unseal(tenant_id, scope_id, generation, aad=aad, ciphertext=bytes(row['payload_sealed']))
        return json.loads(raw.decode('utf-8'))

    def invalidate_scope_source(self, *, tenant_id: str, scope_id: str, source_key: str) -> int:
        with self._lock:
            with self._conn:
                c1 = self._conn.execute(
                    'UPDATE chunked_objects SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).rowcount
                c2 = self._conn.execute(
                    'UPDATE derived_cache SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).rowcount
        return int(c1) + int(c2)

    def purge_erased_generations(self, tenant_id: str, scope_id: str, erased_generation: int) -> None:
        """Physical cleanup hook called by `SessionGenerationKeyStore` on erasure & retry."""
        with self._lock:
            rows = self._conn.execute(
                'SELECT DISTINCT generation FROM chunked_objects WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                (tenant_id, scope_id, erased_generation),
            ).fetchall()
            gens = {int(r['generation']) for r in rows}
            gens.add(erased_generation)
            for g in gens:
                sdir = self._scope_dir(tenant_id, scope_id, g)
                if sdir.exists():
                    shutil.rmtree(sdir)
            with self._conn:
                self._conn.execute(
                    'DELETE FROM chunked_objects WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._conn.execute(
                    'DELETE FROM derived_cache WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._conn.execute(
                    """
                    UPDATE preview_jobs SET state = 'revoked', error_code = 'session-erased', updated_at = ?
                    WHERE tenant_id = ? AND scope_id = ? AND session_generation <= ?
                      AND state IN ('queued', 'running', 'completed')
                    """,
                    (time.time(), tenant_id, scope_id, erased_generation),
                )

    # ── PreviewJobPort Methods ───────────────────────────────────────────────

    def create_job(self, job: PreviewJob, *, tenant_id: str = '', scope_id: str = '', source_key: str = '') -> PreviewJob:
        with self._lock:
            with self._conn:
                self._conn.execute(
                    """
                    INSERT INTO preview_jobs (
                        job_id, tenant_id, scope_id, source_key, descriptor_id,
                        state, attempt, converter_id, source_version_token,
                        policy_version, session_generation, error_code, capability_mode,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job.job_id,
                        tenant_id,
                        scope_id,
                        source_key,
                        job.descriptor_id,
                        job.state,
                        job.attempt,
                        job.converter_id,
                        job.source_version_token,
                        job.policy_version,
                        job.session_generation,
                        job.error_code,
                        job.capability_mode,
                        job.created_at,
                        job.updated_at,
                    ),
                )
        return job

    def get_job(self, tenant_id: str, job_id: str) -> Optional[PreviewJob]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM preview_jobs WHERE tenant_id = ? AND job_id = ?',
                (tenant_id, job_id),
            ).fetchone()
        if row is None:
            return None
        return PreviewJob(
            job_id=row['job_id'],
            descriptor_id=row['descriptor_id'],
            state=row['state'],
            attempt=int(row['attempt']),
            converter_id=row['converter_id'],
            source_version_token=row['source_version_token'],
            policy_version=int(row['policy_version']),
            session_generation=int(row['session_generation']),
            created_at=float(row['created_at']),
            updated_at=float(row['updated_at']),
            error_code=row['error_code'],
            capability_mode=row['capability_mode'],
        )

    def update_job_state(
        self,
        tenant_id: str,
        job_id: str,
        state: str,
        *,
        error_code: Optional[str] = None,
    ) -> Optional[PreviewJob]:
        now = time.time()
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                row = self._conn.execute(
                    'SELECT state FROM preview_jobs WHERE tenant_id = ? AND job_id = ?',
                    (tenant_id, job_id),
                ).fetchone()
                if row is None:
                    self._conn.rollback()
                    return None
                cur_state = str(row['state'])
                # Terminal cancelled/revoked states MUST NEVER be overwritten by late completed/failed transitions
                if cur_state in ('cancelled', 'revoked') and state not in ('revoked',):
                    self._conn.rollback()
                    return self.get_job(tenant_id, job_id)
                self._conn.execute(
                    'UPDATE preview_jobs SET state = ?, error_code = ?, updated_at = ? WHERE tenant_id = ? AND job_id = ?',
                    (state, error_code, now, tenant_id, job_id),
                )
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise
        return self.get_job(tenant_id, job_id)

    def active_job_ids_for_scope(
        self,
        tenant_id: str,
        scope_id: str,
        source_key: Optional[str] = None,
    ) -> List[str]:
        with self._lock:
            if source_key is not None:
                rows = self._conn.execute(
                    "SELECT job_id FROM preview_jobs WHERE tenant_id = ? AND scope_id = ? AND source_key = ? AND state IN ('queued', 'running')",
                    (tenant_id, scope_id, source_key),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT job_id FROM preview_jobs WHERE tenant_id = ? AND scope_id = ? AND state IN ('queued', 'running')",
                    (tenant_id, scope_id),
                ).fetchall()
        return [str(r['job_id']) for r in rows]

    def cancel_for_source(self, tenant_id: str, scope_id: str, source_key: str) -> List[str]:
        job_ids = self.active_job_ids_for_scope(tenant_id, scope_id, source_key=source_key)
        with self._lock:
            with self._conn:
                self._conn.execute(
                    """
                    UPDATE preview_jobs SET state = 'cancelled', error_code = 'source-updated', updated_at = ?
                    WHERE tenant_id = ? AND scope_id = ? AND source_key = ? AND state IN ('queued', 'running')
                    """,
                    (time.time(), tenant_id, scope_id, source_key),
                )
        return job_ids

    def cancel_for_scope(self, tenant_id: str, scope_id: str, *, reason: str = 'scope-erased') -> List[str]:
        job_ids = self.active_job_ids_for_scope(tenant_id, scope_id)
        with self._lock:
            with self._conn:
                self._conn.execute(
                    """
                    UPDATE preview_jobs SET state = 'revoked', error_code = ?, updated_at = ?
                    WHERE tenant_id = ? AND scope_id = ? AND state IN ('queued', 'running')
                    """,
                    (reason[:120], time.time(), tenant_id, scope_id),
                )
        return job_ids
