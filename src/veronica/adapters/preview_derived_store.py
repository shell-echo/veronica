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

from veronica.adapters.preview_postgres_store import acquire_preview_advisory_locks
from veronica.preview_contract import (
    PreviewJob,
)


DEFAULT_CHUNK_SIZE = 256 * 1024       # 256 KiB for <= 64 MiB objects
LARGE_CHUNK_SIZE = 1024 * 1024         # 1 MiB for > 64 MiB objects
LARGE_CHUNK_THRESHOLD = 64 * 1024 * 1024
MANIFEST_PAGE_ENTRIES = 256            # Segmented manifest page size (avoids full manifest parse on Range)
_ENVELOPE_MAGIC = b'VPCE01'            # Veronica Preview Chunk Envelope v1


def choose_chunk_size(expected_total_bytes: Optional[int] = None, default_size: int = DEFAULT_CHUNK_SIZE) -> int:
    if expected_total_bytes is not None and int(expected_total_bytes) > LARGE_CHUNK_THRESHOLD:
        return LARGE_CHUNK_SIZE
    return max(4096, int(default_size))


def _fast_xor(a: bytes, b: bytes) -> bytes:
    """Zero-dependency big-endian integer XOR (100% byte-identical to per-byte zip XOR, ~50x faster)."""
    n = len(a)
    if n == 0:
        return b''
    return (int.from_bytes(a, 'big') ^ int.from_bytes(b, 'big')).to_bytes(n, 'big')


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
        if length <= 0:
            return b''
        # Precompute RFC 2104 HMAC-SHA256 ipad/opad states with fixed `nonce` hashed once
        # (bit-for-bit identical to `hmac.new(enc_key, nonce + struct.pack('>Q', ctr), sha256)`).
        key_block = enc_key if len(enc_key) <= 64 else hashlib.sha256(enc_key).digest()
        key_block = key_block.ljust(64, b'\x00')
        inner_base = hashlib.sha256(bytes(b ^ 0x36 for b in key_block))
        inner_base.update(nonce)
        outer_base = hashlib.sha256(bytes(b ^ 0x5C for b in key_block))
        copy_in = inner_base.copy
        copy_out = outer_base.copy
        pack_q = struct.Struct('>Q').pack
        n_blocks = (length + 31) // 32
        blocks: List[bytes] = []
        append = blocks.append
        for ctr in range(n_blocks):
            h_in = copy_in()
            h_in.update(pack_q(ctr))
            h_out = copy_out()
            h_out.update(h_in.digest())
            append(h_out.digest())
        return b''.join(blocks)[:length]

    def seal(self, key: bytes, *, aad: bytes, plaintext: bytes) -> bytes:
        nonce = os.urandom(16)
        enc_key = _hkdf_sha256(key, nonce, b'veronica-preview-enc', 32)
        mac_key = _hkdf_sha256(key, nonce, b'veronica-preview-mac', 32)
        ks = self._keystream(enc_key, nonce, len(plaintext))
        ct = _fast_xor(plaintext, ks)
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
        return _fast_xor(ct, ks)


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
        lock: Optional[threading.RLock] = None,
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
        self._lock = lock if lock is not None else threading.RLock()
        self._is_pg = pg_conn is not None
        self._closed = False
        self._last_wal_checkpoint: Dict[str, Any] = {
            'attempted': False,
            'busy': -1,
            'log_frames': -1,
            'checkpointed_frames': -1,
            'clean': False,
        }
        self._physical_irreversibility_attested = False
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
                acquire_preview_advisory_locks(self._conn, [('scope', (tenant_id, scope_id))], is_pg=self._is_pg)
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
            already_in_tx = bool(getattr(self._conn, 'in_transaction', False))
            if not already_in_tx:
                self._conn.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(self._conn, [('scope', (tenant_id, scope_id))], is_pg=self._is_pg)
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
                if not already_in_tx:
                    self._conn.commit()
            except BaseException:
                if not already_in_tx and getattr(self._conn, 'in_transaction', False):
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

    def _checkpoint_sqlite_key_wal(self) -> Dict[str, Any]:
        """Run `PRAGMA wal_checkpoint(TRUNCATE)` on SQLite `keys.sqlite` and record busy status (P1-14)."""
        if self._is_pg:
            return {
                'attempted': False,
                'busy': -1,
                'log_frames': -1,
                'checkpointed_frames': -1,
                'clean': False,
            }
        try:
            with self._lock:
                row = self._conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
                if row is None:
                    res = {
                        'attempted': True,
                        'busy': 1,
                        'log_frames': -1,
                        'checkpointed_frames': -1,
                        'clean': False,
                    }
                else:
                    busy = int(row[0])
                    log_frames = int(row[1])
                    ckpt_frames = int(row[2])
                    res = {
                        'attempted': True,
                        'busy': busy,
                        'log_frames': log_frames,
                        'checkpointed_frames': ckpt_frames,
                        'clean': (busy == 0 and log_frames >= 0 and ckpt_frames >= log_frames),
                    }
                self._last_wal_checkpoint = res
                return dict(res)
        except Exception:
            res = {
                'attempted': True,
                'busy': 1,
                'log_frames': -1,
                'checkpointed_frames': -1,
                'clean': False,
            }
            self._last_wal_checkpoint = res
            return dict(res)

    def erase_scope(self, tenant_id: str, scope_id: str, *, reason: str = 'bp03r2-erasure') -> Dict[str, Any]:
        """Atomically block access, destroy generation keys, advance generation, and schedule/run physical cleanup."""
        now = time.time()
        clean_reason = str(reason or 'bp03r2-erasure').strip()[:200]
        obligation_id = 'erob_' + uuid4().hex

        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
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

        # P1-14: Truncate SQLite WAL on keys.sqlite and verify busy == 0
        self._checkpoint_sqlite_key_wal()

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
            if not self._is_pg:
                self._checkpoint_sqlite_key_wal()
            with self._lock:
                with self._conn:
                    acquire_preview_advisory_locks(
                        self._conn,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=self._is_pg,
                    )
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
                    acquire_preview_advisory_locks(
                        self._conn,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=self._is_pg,
                    )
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
                        acquire_preview_advisory_locks(
                            self._conn,
                            [('scope', (tid, sid))],
                            is_pg=self._is_pg,
                        )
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
            # P2-09 & P1-14: Read session_generations, true COUNT(*) pending_obligations,
            # key destruction state, and recent obligations in the SAME snapshot.
            with self._conn:
                row = self._conn.execute(
                    'SELECT * FROM session_generations WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                ).fetchone()
                pending_cnt = int(
                    self._conn.execute(
                        "SELECT COUNT(*) FROM erasure_obligations WHERE tenant_id = ? AND scope_id = ? AND state != 'verified_erased'",
                        (tenant_id, scope_id),
                    ).fetchone()[0]
                )
                obs = self._conn.execute(
                    'SELECT obligation_id, erased_generation, state, attempts, last_error, reason, updated_at '
                    'FROM erasure_obligations WHERE tenant_id = ? AND scope_id = ? ORDER BY created_at DESC LIMIT 20',
                    (tenant_id, scope_id),
                ).fetchall()
                erased_below = int(row['erased_below_generation']) if row is not None else 0
                undestroyed_keys = 0
                if erased_below > 0:
                    undestroyed_keys = int(
                        self._conn.execute(
                            'SELECT COUNT(*) FROM generation_keys WHERE tenant_id = ? AND scope_id = ? AND generation <= ? AND (destroyed = 0 OR key_material IS NOT NULL)',
                            (tenant_id, scope_id, erased_below),
                        ).fetchone()[0]
                    )
            ckpt = dict(self._last_wal_checkpoint)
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
                    'pending_obligations': 0,
                    'logical_key_destroyed': False,
                    'physical_irreversibility_verified': False,
                    'physical_irreversibility_reason': 'not-erased',
                    'deletion_completion_decision': 'incomplete',
                    'key_wal_checkpoint': ckpt,
                    'obligations': [],
                }
            st = str(row['erasure_state'])
            logical_key_destroyed = bool(erased_below > 0 and undestroyed_keys == 0)
            verified_erased = bool(erased_below > 0 and pending_cnt == 0 and st == 'verified_erased')
            # P1-14: Per Blueprint DECISIONS.md, logical key destruction + hook cleanup NEVER
            # falsely fabricates physical irreversibility across WAL/MVCC/unattested backups.
            if not logical_key_destroyed:
                phys_verified = False
                phys_reason = 'logical-key-not-destroyed'
            elif not verified_erased:
                phys_verified = False
                phys_reason = 'cleanup-obligations-pending'
            elif self._is_pg:
                phys_verified = False
                phys_reason = 'postgres-mvcc-wal-physical-irreversibility-unverified'
            elif not ckpt.get('clean', False):
                phys_verified = False
                phys_reason = 'sqlite-wal-checkpoint-busy-or-incomplete'
            elif not self._physical_irreversibility_attested:
                phys_verified = False
                phys_reason = 'sqlite-wal-checkpoint-truncated-backup-unattested'
            else:
                phys_verified = True
                phys_reason = 'verified'

            return {
                'tenant_id': tenant_id,
                'scope_id': scope_id,
                'current_generation': int(row['current_generation']),
                'erased_below_generation': erased_below,
                'state': st,
                'access_blocked': erased_below > 0,
                'cleanup_pending': pending_cnt > 0 or st == 'cleanup_pending',
                'verified_erased': verified_erased,
                'pending_obligations': pending_cnt,
                'logical_key_destroyed': logical_key_destroyed,
                'physical_irreversibility_verified': phys_verified,
                'physical_irreversibility_reason': phys_reason,
                'deletion_completion_decision': 'completed' if phys_verified else 'incomplete',
                'key_wal_checkpoint': ckpt,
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
        lock: Optional[threading.RLock] = None,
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
        self._lock = lock if lock is not None else threading.RLock()
        self._is_pg = pg_conn is not None
        self._closed = False
        self._last_wal_checkpoint: Dict[str, Any] = {
            'attempted': False,
            'busy': -1,
            'log_frames': -1,
            'checkpointed_frames': -1,
            'clean': False,
        }
        self._physical_irreversibility_attested = False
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
                    state TEXT NOT NULL DEFAULT 'ready',
                    invalidated INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL
                )
                """
            )
            co_cols = {r['name'] for r in self._conn.execute('PRAGMA table_info(chunked_objects)').fetchall()}
            if co_cols and 'state' not in co_cols:
                self._conn.execute("ALTER TABLE chunked_objects ADD COLUMN state TEXT NOT NULL DEFAULT 'ready'")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunked_manifest_pages (
                    object_id TEXT NOT NULL,
                    page_index INTEGER NOT NULL,
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    page_sealed BLOB NOT NULL,
                    PRIMARY KEY (object_id, page_index)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS derived_pages (
                    cache_key TEXT NOT NULL,
                    page_num INTEGER NOT NULL,
                    variant TEXT NOT NULL,
                    state TEXT NOT NULL DEFAULT 'ready',
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    source_key TEXT NOT NULL,
                    source_version_token TEXT NOT NULL DEFAULT '',
                    source_seq INTEGER NOT NULL DEFAULT 0,
                    render_profile TEXT NOT NULL DEFAULT '',
                    mime_type TEXT NOT NULL,
                    width INTEGER NOT NULL DEFAULT 0,
                    height INTEGER NOT NULL DEFAULT 0,
                    sha256 TEXT NOT NULL,
                    byte_length INTEGER NOT NULL,
                    storage_backend TEXT NOT NULL DEFAULT 'local_fs',
                    storage_location_id TEXT NOT NULL DEFAULT '',
                    storage_relpath TEXT,
                    inline_sealed BLOB,
                    invalidated INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (cache_key, page_num, variant)
                )
                """
            )
            self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_derived_pages_scope ON derived_pages (tenant_id, scope_id, generation)'
            )
            self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_derived_pages_source ON derived_pages (tenant_id, scope_id, source_key)'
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
                CREATE TABLE IF NOT EXISTS source_ingest_cache (
                    tenant_id TEXT NOT NULL,
                    scope_id TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    source_key TEXT NOT NULL,
                    content_key TEXT NOT NULL,
                    validation_profile TEXT NOT NULL,
                    object_id TEXT NOT NULL,
                    payload_sealed BLOB NOT NULL,
                    source_epoch INTEGER NOT NULL DEFAULT 1,
                    invalidated INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, scope_id, generation, source_key, content_key, validation_profile)
                )
                """
            )
            self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_ingest_cache_scope_source ON source_ingest_cache (tenant_id, scope_id, source_key)'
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
                    attempt_status TEXT NOT NULL DEFAULT '',
                    lease_until REAL NOT NULL DEFAULT 0,
                    source_epoch INTEGER NOT NULL DEFAULT 0,
                    policy_fingerprint TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            pj_cols = {r['name'] for r in self._conn.execute('PRAGMA table_info(preview_jobs)').fetchall()}
            if pj_cols and 'attempt_status' not in pj_cols:
                self._conn.execute("ALTER TABLE preview_jobs ADD COLUMN attempt_status TEXT NOT NULL DEFAULT ''")
            if pj_cols and 'lease_until' not in pj_cols:
                self._conn.execute('ALTER TABLE preview_jobs ADD COLUMN lease_until REAL NOT NULL DEFAULT 0')
            if pj_cols and 'source_epoch' not in pj_cols:
                self._conn.execute('ALTER TABLE preview_jobs ADD COLUMN source_epoch INTEGER NOT NULL DEFAULT 0')
            if pj_cols and 'policy_fingerprint' not in pj_cols:
                self._conn.execute("ALTER TABLE preview_jobs ADD COLUMN policy_fingerprint TEXT NOT NULL DEFAULT ''")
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
        csize = choose_chunk_size(len(data), self._chunk_size)

        def _slices() -> Iterator[bytes]:
            if not data:
                return
            for off in range(0, len(data), csize):
                yield data[off:off + csize]

        return self.put_chunked_stream(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=generation,
            object_key=object_key,
            chunks=_slices(),
            expected_total_bytes=len(data),
            metadata=metadata,
            chunk_size_override=csize,
        )

    def put_chunked_stream(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_key: str,
        chunks: Iterator[bytes],
        max_bytes: Optional[int] = None,
        expected_total_bytes: Optional[int] = None,
        metadata: Mapping[str, Any],
        chunk_size_override: Optional[int] = None,
        on_chunk_plaintext: Optional[Callable[[bytes], None]] = None,
        finalize_check: Optional[Callable[[int, str], Mapping[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Stream-encrypt an arbitrarily large object in O(chunk_size) RAM with segmented manifest pages."""
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            raise PermissionError('session-generation-erased')

        csize = (
            max(4096, int(chunk_size_override))
            if chunk_size_override is not None
            else choose_chunk_size(expected_total_bytes, self._chunk_size)
        )
        object_id = 'chk_' + uuid4().hex
        obj_dir = self._scope_dir(tenant_id, scope_id, generation) / object_id
        obj_dir.mkdir(parents=True, mode=0o700, exist_ok=True)

        total_hasher = hashlib.sha256()
        total_bytes = 0
        pending_buf = bytearray()
        manifest_pages: List[Tuple[int, bytes]] = []
        page_entries: List[Dict[str, Any]] = []
        offset = 0
        idx = 0

        def _flush_piece(piece: bytes) -> None:
            nonlocal offset, idx, page_entries
            if on_chunk_plaintext is not None and piece:
                on_chunk_plaintext(piece)
            total_hasher.update(piece)
            piece_sha = hashlib.sha256(piece).hexdigest()
            aad = f'chunk|{tenant_id}|{scope_id}|{generation}|{object_id}|{idx}|{len(piece)}|{piece_sha}'.encode('utf-8')
            sealed = self._key_store.seal(tenant_id, scope_id, generation, aad=aad, plaintext=piece)
            c_path = self._chunk_path(tenant_id, scope_id, generation, object_id, idx)
            fd = os.open(c_path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o400)
            with os.fdopen(fd, 'wb') as fp:
                fp.write(sealed)
                fp.flush()
                os.fsync(fd)
            entry = {
                'index': idx,
                'offset': offset,
                'length': len(piece),
                'sha256': piece_sha,
            }
            page_entries.append(entry)
            if len(page_entries) >= MANIFEST_PAGE_ENTRIES:
                p_idx = len(manifest_pages)
                p_aad = f'mpage|{tenant_id}|{scope_id}|{generation}|{object_id}|{p_idx}'.encode('utf-8')
                p_sealed = self._key_store.seal(
                    tenant_id,
                    scope_id,
                    generation,
                    aad=p_aad,
                    plaintext=json.dumps(page_entries, sort_keys=True, separators=(',', ':')).encode('utf-8'),
                )
                manifest_pages.append((p_idx, p_sealed))
                page_entries = []
            offset += len(piece)
            idx += 1

        try:
            for incoming in chunks:
                if not incoming:
                    continue
                if self._key_store.is_erased(tenant_id, scope_id, generation):
                    raise PermissionError('session-generation-erased')
                total_bytes += len(incoming)
                if max_bytes is not None and total_bytes > max_bytes:
                    raise ValueError('preview-file-exceeds-policy-limit')
                pending_buf.extend(incoming)
                while len(pending_buf) >= csize:
                    piece = bytes(pending_buf[:csize])
                    del pending_buf[:csize]
                    _flush_piece(piece)
            if pending_buf or idx == 0:
                _flush_piece(bytes(pending_buf))
                pending_buf.clear()

            if expected_total_bytes is not None and total_bytes != int(expected_total_bytes):
                raise ValueError('stream-length-mismatch')

            if page_entries:
                p_idx = len(manifest_pages)
                p_aad = f'mpage|{tenant_id}|{scope_id}|{generation}|{object_id}|{p_idx}'.encode('utf-8')
                p_sealed = self._key_store.seal(
                    tenant_id,
                    scope_id,
                    generation,
                    aad=p_aad,
                    plaintext=json.dumps(page_entries, sort_keys=True, separators=(',', ':')).encode('utf-8'),
                )
                manifest_pages.append((p_idx, p_sealed))
                page_entries = []

            total_sha = total_hasher.hexdigest()
            extra_meta: Dict[str, Any] = dict(metadata)
            if finalize_check is not None:
                extra_meta.update(dict(finalize_check(total_bytes, total_sha)))

            # Compact header manifest stores segmented page counts (keeps DB row tiny even for 4 GiB objects!)
            manifest_doc = {
                'object_id': object_id,
                'segmented': True,
                'page_entries': MANIFEST_PAGE_ENTRIES,
                'page_count': len(manifest_pages),
                'chunk_count': idx,
                'total_bytes': total_bytes,
                'total_sha256': total_sha,
                'chunk_size': csize,
            }
            manifest_aad = f'manifest|{tenant_id}|{scope_id}|{generation}|{object_id}'.encode('utf-8')
            manifest_sealed = self._key_store.seal(
                tenant_id,
                scope_id,
                generation,
                aad=manifest_aad,
                plaintext=json.dumps(manifest_doc, sort_keys=True, separators=(',', ':')).encode('utf-8'),
            )

            # Atomic cross-replica generation fence before committing object metadata (P1-02/P1-05)
            with self._lock:
                with self._conn:
                    acquire_preview_advisory_locks(
                        self._conn,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=self._is_pg,
                    )
                    if self._key_store.is_erased(tenant_id, scope_id, generation):
                        raise PermissionError('session-generation-erased')
                    self._conn.execute(
                        """
                        INSERT INTO chunked_objects (
                            object_id, tenant_id, scope_id, generation, source_key,
                            total_bytes, total_sha256, chunk_size, manifest_sealed, metadata_json,
                            state, invalidated, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ready', 0, ?)
                        """,
                        (
                            object_id,
                            tenant_id,
                            scope_id,
                            generation,
                            object_key,
                            total_bytes,
                            total_sha,
                            csize,
                            manifest_sealed,
                            json.dumps(extra_meta, sort_keys=True, separators=(',', ':')),
                            time.time(),
                        ),
                    )
                    for p_idx, p_sealed in manifest_pages:
                        self._conn.execute(
                            """
                            INSERT INTO chunked_manifest_pages (
                                object_id, page_index, tenant_id, scope_id, generation, page_sealed
                            ) VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (object_id, p_idx, tenant_id, scope_id, generation, p_sealed),
                        )
        except BaseException:
            shutil.rmtree(obj_dir, ignore_errors=True)
            raise

        return {
            'object_id': object_id,
            'total_bytes': total_bytes,
            'total_sha256': total_sha,
            'chunk_count': idx,
            'chunk_size': csize,
            'metadata': extra_meta,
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

    def _load_manifest_page(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_id: str,
        page_index: int,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            prow = self._conn.execute(
                """
                SELECT page_sealed FROM chunked_manifest_pages
                WHERE object_id = ? AND page_index = ? AND tenant_id = ? AND scope_id = ? AND generation = ?
                """,
                (object_id, page_index, tenant_id, scope_id, generation),
            ).fetchone()
        if prow is None:
            raise PermissionError('chunk-manifest-page-missing')
        p_aad = f'mpage|{tenant_id}|{scope_id}|{generation}|{object_id}|{page_index}'.encode('utf-8')
        raw = self._key_store.unseal(
            tenant_id, scope_id, generation, aad=p_aad, ciphertext=bytes(prow['page_sealed'])
        )
        parsed = json.loads(raw.decode('utf-8'))
        if not isinstance(parsed, list):
            raise PermissionError('chunk-manifest-page-invalid')
        return parsed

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
        """Stream `[start, end]` inclusive, decrypting and SHA-256 verifying every chunk before yielding.

        For segmented manifests, decrypts ONLY the manifest page(s) intersecting `[start, end]` (O(1) lookup).
        """
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            raise PermissionError('session-generation-erased')
        with self._lock:
            row = self._conn.execute(
                """
                SELECT total_bytes, chunk_size, manifest_sealed, invalidated, state FROM chunked_objects
                WHERE object_id = ? AND tenant_id = ? AND scope_id = ? AND generation = ?
                """,
                (object_id, tenant_id, scope_id, generation),
            ).fetchone()
        if row is None or int(row['invalidated']) != 0 or str(row['state'] or 'ready') != 'ready':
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

        def _emit_chunk(chunk_meta: Mapping[str, Any]) -> Optional[bytes]:
            nonlocal emitted
            c_off = int(chunk_meta['offset'])
            c_len = int(chunk_meta['length'])
            c_end = c_off + c_len - 1
            if c_end < start or c_off > end:
                return None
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
            return piece

        if manifest.get('segmented'):
            csize = max(1, int(manifest['chunk_size']))
            per_page = max(1, int(manifest.get('page_entries') or MANIFEST_PAGE_ENTRIES))
            first_chunk = start // csize
            last_chunk = end // csize
            first_page = first_chunk // per_page
            last_page = last_chunk // per_page
            for p_idx in range(first_page, last_page + 1):
                entries = self._load_manifest_page(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=generation,
                    object_id=object_id,
                    page_index=p_idx,
                )
                for chunk_meta in entries:
                    c_i = int(chunk_meta['index'])
                    if c_i < first_chunk:
                        continue
                    if c_i > last_chunk:
                        break
                    piece = _emit_chunk(chunk_meta)
                    if piece is not None:
                        yield piece
        else:
            for chunk_meta in manifest['chunks']:
                c_off = int(chunk_meta['offset'])
                c_len = int(chunk_meta['length'])
                if c_off + c_len - 1 < start:
                    continue
                if c_off > end:
                    break
                piece = _emit_chunk(chunk_meta)
                if piece is not None:
                    yield piece

        expected_len = (end - start) + 1
        if emitted != expected_len:
            raise PermissionError('chunk-short-read-violation')

    def stream_verified_to_file(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_id: str,
        dest_path: Path,
        max_bytes: Optional[int] = None,
    ) -> Tuple[int, str]:
        """Write an entire encrypted chunked object straight to `dest_path` in O(chunk_size) RAM."""
        info = self.get_chunked_object_info(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=generation,
            object_id=object_id,
        )
        total = int(info['total_bytes'])
        if max_bytes is not None and total > max_bytes:
            raise ValueError('preview-file-exceeds-policy-limit')
        h = hashlib.sha256()
        written = 0
        fd = os.open(dest_path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'wb') as fp:
            if total > 0:
                for piece in self.read_verified_range(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=generation,
                    object_id=object_id,
                    start=0,
                    end=total - 1,
                ):
                    fp.write(piece)
                    h.update(piece)
                    written += len(piece)
            fp.flush()
            os.fsync(fd)
        sha = h.hexdigest()
        if written != total or sha != str(info['total_sha256']):
            try:
                dest_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise PermissionError('chunk-integrity-violation')
        return written, sha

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
            with self._conn:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
                if self._key_store.is_erased(tenant_id, scope_id, generation):
                    return False
                if current_version_check is not None and not current_version_check():
                    return False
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

    # ── Two-Phase Per-Page Encrypted Derived Storage (`derived_pages`) ───────

    def _pages_dir(self, tenant_id: str, scope_id: str, generation: int, cache_key: str) -> Path:
        ck_tag = hashlib.sha256(cache_key.encode('utf-8')).hexdigest()[:24]
        return self._scope_dir(tenant_id, scope_id, generation) / f'pages_{ck_tag}'

    def put_derived_page(
        self,
        *,
        cache_key: str,
        page_num: int,
        variant: str,
        tenant_id: str,
        scope_id: str,
        generation: int,
        source_key: str,
        source_version_token: str,
        source_seq: int,
        render_profile: str,
        mime_type: str,
        data: bytes,
        width: int = 0,
        height: int = 0,
        current_version_check: Optional[Callable[[], bool]] = None,
    ) -> bool:
        """Two-phase sealed page publish: stage unique file -> seal/fsync -> DB fence -> atomic publish."""
        if variant not in ('full', 'thumb', 'text'):
            raise ValueError(f'invalid-derived-page-variant:{variant}')
        if page_num < 1:
            raise ValueError('invalid-derived-page-num')
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            return False
        sha = hashlib.sha256(data).hexdigest()
        aad = f'dpage|{tenant_id}|{scope_id}|{generation}|{cache_key}|{page_num}|{variant}|{render_profile}|{len(data)}|{sha}'.encode('utf-8')
        sealed = self._key_store.seal(tenant_id, scope_id, generation, aad=aad, plaintext=data)
        now = time.time()

        storage_relpath: Optional[str] = None
        inline_sealed: Optional[bytes] = None
        tmp_path: Optional[Path] = None
        final_path: Optional[Path] = None
        committed = False
        won_row = False
        try:
            if variant == 'text':
                inline_sealed = sealed
            else:
                pdir = self._pages_dir(tenant_id, scope_id, generation, cache_key)
                pdir.mkdir(parents=True, mode=0o700, exist_ok=True)
                nonce = uuid4().hex[:12]
                final_name = f'p_{page_num:05d}_{variant}_{nonce}.enc'
                final_path = pdir / final_name
                tmp_path = pdir / f'.stage_{page_num:05d}_{variant}_{nonce}.tmp'
                storage_relpath = str(final_path.relative_to(self._blobs_dir))
                fd = os.open(tmp_path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o400)
                with os.fdopen(fd, 'wb') as fp:
                    fp.write(sealed)
                    fp.flush()
                    os.fsync(fd)
                os.replace(tmp_path, final_path)
                tmp_path = None

            pending_won = False
            with self._lock:
                with self._conn:
                    acquire_preview_advisory_locks(
                        self._conn,
                        [('scope', (tenant_id, scope_id))],
                        is_pg=self._is_pg,
                    )
                    if self._key_store.is_erased(tenant_id, scope_id, generation):
                        return False
                    if current_version_check is not None and not current_version_check():
                        return False
                    # Replace row atomically ONLY when previously invalidated (`invalidated = 1`),
                    # allowing self-healing recovery after corruption/eviction without overwriting live peers (P1-07).
                    cur = self._conn.execute(
                        """
                        INSERT INTO derived_pages (
                            cache_key, page_num, variant, state, tenant_id, scope_id, generation,
                            source_key, source_version_token, source_seq, render_profile,
                            mime_type, width, height, sha256, byte_length,
                            storage_backend, storage_location_id, storage_relpath, inline_sealed,
                            invalidated, created_at, updated_at
                        ) VALUES (?, ?, ?, 'ready', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'local_fs', ?, ?, ?, 0, ?, ?)
                        ON CONFLICT (cache_key, page_num, variant) DO UPDATE SET
                            state = 'ready',
                            source_version_token = EXCLUDED.source_version_token,
                            source_seq = EXCLUDED.source_seq,
                            render_profile = EXCLUDED.render_profile,
                            mime_type = EXCLUDED.mime_type,
                            width = EXCLUDED.width,
                            height = EXCLUDED.height,
                            sha256 = EXCLUDED.sha256,
                            byte_length = EXCLUDED.byte_length,
                            storage_backend = EXCLUDED.storage_backend,
                            storage_location_id = EXCLUDED.storage_location_id,
                            storage_relpath = EXCLUDED.storage_relpath,
                            inline_sealed = EXCLUDED.inline_sealed,
                            invalidated = 0,
                            updated_at = EXCLUDED.updated_at
                        WHERE derived_pages.invalidated = 1
                        """,
                        (
                            cache_key,
                            int(page_num),
                            variant,
                            tenant_id,
                            scope_id,
                            generation,
                            source_key,
                            source_version_token,
                            int(source_seq),
                            render_profile,
                            mime_type,
                            int(width),
                            int(height),
                            sha,
                            len(data),
                            str(self._blobs_dir.name),
                            storage_relpath,
                            inline_sealed,
                            now,
                            now,
                        ),
                    )
                    if cur.rowcount == 1:
                        pending_won = True
                        committed = True
                    else:
                        existing = self._conn.execute(
                            """
                            SELECT invalidated FROM derived_pages
                            WHERE cache_key = ? AND page_num = ? AND variant = ? AND tenant_id = ? AND scope_id = ? AND generation = ?
                            """,
                            (cache_key, int(page_num), variant, tenant_id, scope_id, generation),
                        ).fetchone()
                        if existing is not None and int(existing['invalidated']) == 0:
                            committed = True
                # Only transfer file ownership AFTER `with self._conn:` committed cleanly (P1-06)
                won_row = pending_won
            return committed
        finally:
            if tmp_path is not None:
                try:
                    tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            if not won_row and final_path is not None:
                try:
                    final_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def get_derived_page(
        self,
        *,
        cache_key: str,
        page_num: int,
        variant: str,
        tenant_id: str,
        scope_id: str,
        generation: int,
    ) -> Optional[Dict[str, Any]]:
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            return None
        with self._lock:
            row = self._conn.execute(
                """
                SELECT mime_type, width, height, sha256, byte_length, render_profile, storage_relpath, inline_sealed
                FROM derived_pages
                WHERE cache_key = ? AND page_num = ? AND variant = ?
                  AND tenant_id = ? AND scope_id = ? AND generation = ?
                  AND invalidated = 0 AND state = 'ready'
                """,
                (cache_key, int(page_num), variant, tenant_id, scope_id, generation),
            ).fetchone()
        if row is None:
            return None
        if variant == 'text':
            sealed = bytes(row['inline_sealed'] or b'')
        else:
            rel = str(row['storage_relpath'] or '')
            if not rel or '..' in rel or rel.startswith('/'):
                return None
            target = (self._blobs_dir / rel).resolve()
            if not str(target).startswith(str(self._blobs_dir.resolve()) + os.sep):
                return None
            try:
                fd = os.open(target, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
                with os.fdopen(fd, 'rb') as fp:
                    sealed = fp.read()
            except OSError:
                with self._lock:
                    with self._conn:
                        acquire_preview_advisory_locks(self._conn, [('scope', (tenant_id, scope_id))], is_pg=self._is_pg)
                        self._conn.execute(
                            'UPDATE derived_pages SET invalidated = 1 WHERE cache_key = ? AND page_num = ? AND variant = ? AND tenant_id = ? AND scope_id = ? AND generation = ?',
                            (cache_key, int(page_num), variant, tenant_id, scope_id, generation),
                        )
                return None
        aad = f"dpage|{tenant_id}|{scope_id}|{generation}|{cache_key}|{page_num}|{variant}|{row['render_profile']}|{int(row['byte_length'])}|{row['sha256']}".encode('utf-8')
        try:
            plain = self._key_store.unseal(tenant_id, scope_id, generation, aad=aad, ciphertext=sealed)
        except PermissionError:
            with self._lock:
                with self._conn:
                    acquire_preview_advisory_locks(self._conn, [('scope', (tenant_id, scope_id))], is_pg=self._is_pg)
                    self._conn.execute(
                        'UPDATE derived_pages SET invalidated = 1 WHERE cache_key = ? AND page_num = ? AND variant = ? AND tenant_id = ? AND scope_id = ? AND generation = ?',
                        (cache_key, int(page_num), variant, tenant_id, scope_id, generation),
                    )
            return None
        if len(plain) != int(row['byte_length']) or hashlib.sha256(plain).hexdigest() != str(row['sha256']):
            with self._lock:
                with self._conn:
                    acquire_preview_advisory_locks(self._conn, [('scope', (tenant_id, scope_id))], is_pg=self._is_pg)
                    self._conn.execute(
                        'UPDATE derived_pages SET invalidated = 1 WHERE cache_key = ? AND page_num = ? AND variant = ? AND tenant_id = ? AND scope_id = ? AND generation = ?',
                        (cache_key, int(page_num), variant, tenant_id, scope_id, generation),
                    )
            return None
        return {
            'page': int(page_num),
            'variant': variant,
            'mime_type': str(row['mime_type']),
            'width': int(row['width']),
            'height': int(row['height']),
            'sha256': str(row['sha256']),
            'data': plain,
        }

    # ── AEAD-Sealed Verified Ingest Cache ────────────────────────────────────

    def put_verified_ingest_record(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        source_key: str,
        content_key: str,
        validation_profile: str,
        object_id: str,
        total_bytes: int,
        total_sha256: str,
        source_epoch: int,
        payload: Mapping[str, Any],
        current_epoch_check: Optional[Callable[[], bool]] = None,
    ) -> bool:
        """Persist an AEAD-sealed verified ingest record bound to `(tenant, scope, generation, source_key, content_key, profile)`.

        Never caches `scan_outcome == 'failed'` or `truncated == True`. Verifies referenced `chunked_objects`
        is `state == 'ready'` and matches `(total_bytes, total_sha256, generation)` under the scope fence.
        """
        if not content_key or not validation_profile or not object_id:
            return False
        if str(payload.get('scan_outcome') or '') == 'failed' or bool(payload.get('truncated', False)):
            return False
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            return False

        record_doc = dict(payload)
        record_doc['object_id'] = str(object_id)
        record_doc['total_bytes'] = int(total_bytes)
        record_doc['total_sha256'] = str(total_sha256)
        record_doc['source_epoch'] = int(source_epoch)
        record_doc['validation_profile'] = str(validation_profile)

        aad = (
            f'ingest_cache|{tenant_id}|{scope_id}|{generation}|{source_key}|{content_key}|{validation_profile}'
        ).encode('utf-8')
        sealed = self._key_store.seal(
            tenant_id,
            scope_id,
            generation,
            aad=aad,
            plaintext=json.dumps(record_doc, sort_keys=True, separators=(',', ':')).encode('utf-8'),
        )
        now = time.time()
        with self._lock:
            with self._conn:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
                if self._key_store.is_erased(tenant_id, scope_id, generation):
                    return False
                if current_epoch_check is not None and not current_epoch_check():
                    return False
                crow = self._conn.execute(
                    """
                    SELECT total_bytes, total_sha256, state, invalidated FROM chunked_objects
                    WHERE object_id = ? AND tenant_id = ? AND scope_id = ? AND generation = ?
                    """,
                    (object_id, tenant_id, scope_id, generation),
                ).fetchone()
                if (
                    crow is None
                    or int(crow['invalidated']) != 0
                    or str(crow['state'] or '') != 'ready'
                    or int(crow['total_bytes']) != int(total_bytes)
                    or str(crow['total_sha256']) != str(total_sha256)
                ):
                    return False
                self._conn.execute(
                    """
                    INSERT INTO source_ingest_cache (
                        tenant_id, scope_id, generation, source_key, content_key, validation_profile,
                        object_id, payload_sealed, source_epoch, invalidated, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    ON CONFLICT (tenant_id, scope_id, generation, source_key, content_key, validation_profile)
                    DO UPDATE SET
                        object_id = excluded.object_id,
                        payload_sealed = excluded.payload_sealed,
                        source_epoch = excluded.source_epoch,
                        invalidated = 0,
                        updated_at = excluded.updated_at
                    """,
                    (
                        tenant_id,
                        scope_id,
                        generation,
                        source_key,
                        content_key,
                        validation_profile,
                        object_id,
                        sealed,
                        int(source_epoch),
                        now,
                        now,
                    ),
                )
        return True

    def get_verified_ingest_record(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        source_key: str,
        content_key: str,
        validation_profile: str,
        expected_total_bytes: Optional[int] = None,
        expected_sha256: Optional[str] = None,
        expected_source_epoch: Optional[int] = None,
        min_source_epoch: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        """Fail-closed lookup of an AEAD-sealed verified ingest record + encrypted chunk manifest check."""
        if not content_key or not validation_profile:
            return None
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            return None
        with self._lock:
            row = self._conn.execute(
                """
                SELECT object_id, payload_sealed, source_epoch FROM source_ingest_cache
                WHERE tenant_id = ? AND scope_id = ? AND generation = ?
                  AND source_key = ? AND content_key = ? AND validation_profile = ?
                  AND invalidated = 0
                """,
                (tenant_id, scope_id, generation, source_key, content_key, validation_profile),
            ).fetchone()
        if row is None:
            return None
        row_epoch = int(row['source_epoch'])
        if min_source_epoch is not None and row_epoch < int(min_source_epoch):
            return None
        if expected_source_epoch is not None:
            if int(expected_source_epoch) == 0:
                if row_epoch not in (0, 1):
                    return None
            elif row_epoch != int(expected_source_epoch):
                return None

        aad = (
            f'ingest_cache|{tenant_id}|{scope_id}|{generation}|{source_key}|{content_key}|{validation_profile}'
        ).encode('utf-8')
        try:
            plain = self._key_store.unseal(
                tenant_id, scope_id, generation, aad=aad, ciphertext=bytes(row['payload_sealed'])
            )
            parsed = json.loads(plain.decode('utf-8'))
        except Exception:
            return None
        if not isinstance(parsed, dict):
            return None
        if str(parsed.get('scan_outcome') or '') == 'failed' or bool(parsed.get('truncated', False)):
            return None

        # P1-7: Explicitly verify AEAD-authenticated source_epoch against BOTH SQL row and expected epoch!
        raw_unsealed_epoch = parsed.get('source_epoch')
        if type(raw_unsealed_epoch) is not int or raw_unsealed_epoch != row_epoch:
            return None
        if expected_source_epoch is not None:
            if int(expected_source_epoch) == 0:
                if raw_unsealed_epoch not in (0, 1):
                    return None
            elif raw_unsealed_epoch != int(expected_source_epoch):
                return None
        if min_source_epoch is not None and raw_unsealed_epoch < int(min_source_epoch):
            return None

        obj_id = str(parsed.get('object_id') or '')
        if not obj_id or obj_id != str(row['object_id']):
            return None
        rec_bytes = int(parsed.get('total_bytes', -1))
        rec_sha = str(parsed.get('total_sha256') or '')
        if rec_bytes < 0 or len(rec_sha) != 64:
            return None
        if expected_total_bytes is not None and rec_bytes != int(expected_total_bytes):
            return None
        if expected_sha256 and rec_sha != str(expected_sha256):
            return None

        with self._lock:
            crow = self._conn.execute(
                """
                SELECT total_bytes, total_sha256, manifest_sealed, state, invalidated FROM chunked_objects
                WHERE object_id = ? AND tenant_id = ? AND scope_id = ? AND generation = ?
                """,
                (obj_id, tenant_id, scope_id, generation),
            ).fetchone()
        if crow is None or int(crow['invalidated']) != 0 or str(crow['state'] or '') != 'ready':
            return None
        if int(crow['total_bytes']) != rec_bytes or str(crow['total_sha256']) != rec_sha:
            return None

        manifest_aad = f'manifest|{tenant_id}|{scope_id}|{generation}|{obj_id}'.encode('utf-8')
        try:
            manifest_bytes = self._key_store.unseal(
                tenant_id, scope_id, generation, aad=manifest_aad, ciphertext=bytes(crow['manifest_sealed'])
            )
            manifest = json.loads(manifest_bytes.decode('utf-8'))
        except Exception:
            return None
        if (
            not isinstance(manifest, dict)
            or str(manifest.get('object_id') or '') != obj_id
            or int(manifest.get('total_bytes', -1)) != rec_bytes
            or str(manifest.get('total_sha256') or '') != rec_sha
        ):
            return None
        if self._key_store.is_erased(tenant_id, scope_id, generation):
            return None
        return parsed

    def purge_ingest_cache_for_source(self, *, tenant_id: str, scope_id: str, source_key: str) -> int:
        with self._lock:
            with self._conn:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
                cur = self._conn.execute(
                    'DELETE FROM source_ingest_cache WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                )
        return int(cur.rowcount or 0)

    def invalidate_object_id(self, *, tenant_id: str, scope_id: str, generation: int, object_id: str) -> None:
        """Roll back and physically remove a single newly ingested object without disturbing prior versions (P1-09)."""
        with self._lock:
            with self._conn:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
                self._conn.execute(
                    'DELETE FROM chunked_manifest_pages WHERE tenant_id = ? AND scope_id = ? AND generation = ? AND object_id = ?',
                    (tenant_id, scope_id, generation, object_id),
                )
                self._conn.execute(
                    'DELETE FROM chunked_objects WHERE tenant_id = ? AND scope_id = ? AND generation = ? AND object_id = ?',
                    (tenant_id, scope_id, generation, object_id),
                )
        obj_dir = self._scope_dir(tenant_id, scope_id, generation) / object_id
        shutil.rmtree(obj_dir, ignore_errors=True)

    def invalidate_scope_source(self, *, tenant_id: str, scope_id: str, source_key: str) -> int:
        with self._lock:
            with self._conn:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
                c1 = self._conn.execute(
                    'UPDATE chunked_objects SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).rowcount
                c2 = self._conn.execute(
                    'UPDATE derived_cache SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).rowcount
                c3 = self._conn.execute(
                    'UPDATE derived_pages SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).rowcount
                c4 = self._conn.execute(
                    'DELETE FROM source_ingest_cache WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                ).rowcount
        return int(c1) + int(c2) + int(c3) + int(c4)

    def purge_erased_generations(self, tenant_id: str, scope_id: str, erased_generation: int) -> None:
        """Physical cleanup hook called by `SessionGenerationKeyStore` on erasure & retry."""
        with self._lock:
            rows = self._conn.execute(
                'SELECT DISTINCT generation FROM chunked_objects WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                (tenant_id, scope_id, erased_generation),
            ).fetchall()
            dp_rows = self._conn.execute(
                'SELECT DISTINCT generation FROM derived_pages WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                (tenant_id, scope_id, erased_generation),
            ).fetchall()
            gens = {int(r['generation']) for r in rows} | {int(r['generation']) for r in dp_rows}
            gens.add(erased_generation)
            for g in gens:
                sdir = self._scope_dir(tenant_id, scope_id, g)
                if sdir.exists():
                    shutil.rmtree(sdir)
            with self._conn:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
                self._conn.execute(
                    'DELETE FROM chunked_manifest_pages WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._conn.execute(
                    'DELETE FROM derived_pages WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._conn.execute(
                    'DELETE FROM chunked_objects WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._conn.execute(
                    'DELETE FROM derived_cache WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._conn.execute(
                    'DELETE FROM source_ingest_cache WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, erased_generation),
                )
                self._conn.execute(
                    """
                    UPDATE preview_jobs SET state = 'revoked', error_code = 'session-erased', updated_at = ?
                    WHERE tenant_id = ? AND scope_id = ? AND session_generation <= ?
                      AND state IN ('queued', 'running', 'cancel_requested', 'publishing', 'completed')
                    """,
                    (time.time(), tenant_id, scope_id, erased_generation),
                )

    # ── PreviewJobPort Methods ───────────────────────────────────────────────

    def create_job(
        self,
        job: PreviewJob,
        *,
        tenant_id: str = '',
        scope_id: str = '',
        source_key: str = '',
        lease_until: float = 0.0,
        source_epoch: int = 0,
        policy_fingerprint: str = '',
    ) -> PreviewJob:
        with self._lock:
            with self._conn:
                locks: List[Tuple[str, Tuple[Any, ...]]] = [('job', (tenant_id, job.job_id))]
                if scope_id:
                    locks.append(('scope', (tenant_id, scope_id)))
                acquire_preview_advisory_locks(self._conn, locks, is_pg=self._is_pg)
                self._conn.execute(
                    """
                    INSERT INTO preview_jobs (
                        job_id, tenant_id, scope_id, source_key, descriptor_id,
                        state, attempt, converter_id, source_version_token,
                        policy_version, session_generation, error_code, capability_mode,
                        lease_until, source_epoch, policy_fingerprint,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                        float(lease_until),
                        int(source_epoch),
                        str(policy_fingerprint or ''),
                        job.created_at,
                        job.updated_at,
                    ),
                )
        return job

    def get_job_record(self, tenant_id: str, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM preview_jobs WHERE tenant_id = ? AND job_id = ?',
                (tenant_id, job_id),
            ).fetchone()
        if row is None:
            return None
        return {
            'job_id': str(row['job_id']),
            'tenant_id': str(row['tenant_id']),
            'scope_id': str(row['scope_id']),
            'source_key': str(row['source_key']),
            'descriptor_id': str(row['descriptor_id']),
            'state': str(row['state']),
            'attempt': int(row['attempt']),
            'converter_id': str(row['converter_id']),
            'source_version_token': str(row['source_version_token']),
            'policy_version': int(row['policy_version']),
            'session_generation': int(row['session_generation']),
            'error_code': row['error_code'],
            'capability_mode': str(row['capability_mode']),
            'lease_until': float(row['lease_until'] or 0.0),
            'source_epoch': int(row['source_epoch'] or 0),
            'policy_fingerprint': str(row['policy_fingerprint'] or ''),
            'created_at': float(row['created_at']),
            'updated_at': float(row['updated_at']),
        }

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
        lease_until: Optional[float] = None,
    ) -> Optional[PreviewJob]:
        now = time.time()
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('job', (tenant_id, job_id))],
                    is_pg=self._is_pg,
                )
                row = self._conn.execute(
                    'SELECT state, lease_until FROM preview_jobs WHERE tenant_id = ? AND job_id = ?',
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
                eff_lease = float(lease_until) if lease_until is not None else float(row['lease_until'] or 0.0)
                self._conn.execute(
                    'UPDATE preview_jobs SET state = ?, error_code = ?, lease_until = ?, updated_at = ? WHERE tenant_id = ? AND job_id = ?',
                    (state, error_code, eff_lease, now, tenant_id, job_id),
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
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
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
                acquire_preview_advisory_locks(
                    self._conn,
                    [('scope', (tenant_id, scope_id))],
                    is_pg=self._is_pg,
                )
                self._conn.execute(
                    """
                    UPDATE preview_jobs SET state = 'revoked', error_code = ?, updated_at = ?
                    WHERE tenant_id = ? AND scope_id = ? AND state IN ('queued', 'running')
                    """,
                    (reason[:120], time.time(), tenant_id, scope_id),
                )
        return job_ids
