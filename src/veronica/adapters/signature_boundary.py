"""Framework-free cryptographic signature verification & anti-replay nonce ports.

Isolates request authentication behind `SignatureVerifierPort` and replay protection
behind `NonceStorePort` so HMAC-SHA256 and Ed25519 verifiers can plug into in-memory,
shared SQLite WAL, or distributed PostgreSQL (WAL-logged by default, optional UNLOGGED) nonce stores without modifying
domain or routing code.
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
import threading
import time
from typing import Dict, Mapping, Protocol, Sequence, runtime_checkable

from veronica.multi_process_topology import InterserviceAuthVerifier


class SignatureVerificationError(PermissionError):
    """Raised when request signature verification fails (maps to HTTP 401)."""


@runtime_checkable
class NonceStorePort(Protocol):
    """Pluggable anti-replay nonce store (in-memory, SQLite WAL, or distributed PostgreSQL)."""

    def check_and_record(self, nonce_key: str, timestamp: int, *, ttl_seconds: int) -> bool:
        """Atomically record `nonce_key` if unseen or expired. Returns False on replay."""
        ...

    def close(self) -> None:
        ...


def _validate_nonce_args(nonce_key: str, timestamp: int, ttl_seconds: int) -> None:
    if not isinstance(nonce_key, str) or not nonce_key.strip():
        raise ValueError('nonce-store-invalid-key')
    if type(timestamp) is not int:
        raise ValueError('nonce-store-invalid-timestamp')
    if type(ttl_seconds) is not int or ttl_seconds <= 0:
        raise ValueError('nonce-store-invalid-ttl')


class InMemoryNonceStore:
    """Thread-safe bounded FIFO sliding-window nonce store (zero external dependencies)."""

    def __init__(self, *, max_entries: int = 100_000) -> None:
        if type(max_entries) is not int or max_entries <= 0:
            raise ValueError('nonce-store-invalid-max-entries')
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._seen: Dict[str, int] = {}

    def check_and_record(self, nonce_key: str, timestamp: int, *, ttl_seconds: int) -> bool:
        _validate_nonce_args(nonce_key, timestamp, ttl_seconds)
        now_sec = int(time.time())
        cutoff = now_sec - ttl_seconds
        with self._lock:
            stale = [k for k, seen_ts in self._seen.items() if seen_ts < cutoff]
            for k in stale:
                del self._seen[k]
            if nonce_key in self._seen:
                return False
            if len(self._seen) >= self._max_entries:
                del self._seen[next(iter(self._seen))]
            self._seen[nonce_key] = timestamp
            return True

    def close(self) -> None:
        with self._lock:
            self._seen.clear()


class SqliteNonceStore:
    """Pure-stdlib shared SQLite WAL anti-replay nonce store across local processes/replicas."""

    def __init__(self, db_path: Path, *, sweep_interval: int = 256) -> None:
        raw_p = Path(db_path)
        if raw_p.is_symlink():
            raise ValueError('nonce-store-symlink-rejected')
        p = raw_p.resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._closed = False
        self._ops = 0
        self._sweep_interval = max(1, int(sweep_interval))
        self._conn = sqlite3.connect(str(p), timeout=30.0, check_same_thread=False)
        try:
            self._conn.execute('PRAGMA journal_mode=WAL')
            self._conn.execute('PRAGMA synchronous=NORMAL')
            self._conn.execute('PRAGMA busy_timeout=30000')
            with self._conn:
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_replay_nonces (
                        nonce_key TEXT PRIMARY KEY,
                        expires_at INTEGER NOT NULL
                    )
                    """
                )
                self._conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_replay_nonces_exp ON veronica_replay_nonces (expires_at)'
                )
        except BaseException:
            self._conn.close()
            raise

    def check_and_record(self, nonce_key: str, timestamp: int, *, ttl_seconds: int) -> bool:
        _validate_nonce_args(nonce_key, timestamp, ttl_seconds)
        now_sec = int(time.time())
        expires_at = max(now_sec, timestamp) + ttl_seconds
        with self._lock:
            if self._closed:
                raise RuntimeError('nonce-store-closed')
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                self._ops += 1
                if self._ops % self._sweep_interval == 0:
                    self._conn.execute('DELETE FROM veronica_replay_nonces WHERE expires_at < ?', (now_sec,))
                else:
                    self._conn.execute(
                        'DELETE FROM veronica_replay_nonces WHERE nonce_key = ? AND expires_at < ?',
                        (nonce_key, now_sec),
                    )
                cur = self._conn.execute(
                    'INSERT OR IGNORE INTO veronica_replay_nonces (nonce_key, expires_at) VALUES (?, ?)',
                    (nonce_key, expires_at),
                )
                accepted = cur.rowcount == 1
                self._conn.commit()
                return accepted
            except Exception:
                self._conn.rollback()
                raise

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()


@runtime_checkable
class SignatureVerifierPort(Protocol):
    """Normalized request signature verification port."""

    def verify_request(
        self,
        method: str,
        path: str,
        headers: Mapping[str, str],
        body: bytes,
        *,
        extra_signed_headers: Sequence[str] = (),
    ) -> None:
        ...


class HmacSignatureAdapter:
    """Adapter wrapping Veronica's dual-secret HMAC-SHA256 request verifier."""

    def __init__(self, verifier: InterserviceAuthVerifier) -> None:
        self._verifier = verifier

    def verify_startup(self) -> None:
        self._verifier.verify_startup()

    def close(self) -> None:
        self._verifier.close()

    def verify_request(
        self,
        method: str,
        path: str,
        headers: Mapping[str, str],
        body: bytes,
        *,
        extra_signed_headers: Sequence[str] = (),
        require_v2: bool = False,
    ) -> None:
        try:
            self._verifier.verify(
                method,
                path,
                headers,
                body,
                extra_signed_headers=tuple(extra_signed_headers),
                require_v2=require_v2,
            )
        except PermissionError as exc:
            raise SignatureVerificationError(str(exc)) from exc
