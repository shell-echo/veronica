"""Framework-free cryptographic signature verification & anti-replay nonce ports.

Isolates request authentication behind `SignatureVerifierPort` and replay protection
behind `NonceStorePort` so HMAC-SHA256 and Ed25519 verifiers can plug into in-memory,
shared SQLite WAL, or distributed PostgreSQL (WAL-logged by default, optional UNLOGGED) nonce stores without modifying
domain or routing code.
"""

from __future__ import annotations

import heapq
from pathlib import Path
import sqlite3
import threading
import time
from typing import Callable, Dict, List, Mapping, Protocol, Sequence, Tuple, runtime_checkable

from veronica.multi_process_topology import InterserviceAuthVerifier


class SignatureVerificationError(PermissionError):
    """Raised when request signature verification fails (maps to HTTP 401)."""


class NonceStoreCapacityError(RuntimeError):
    """Raised fail-closed when a nonce store reaches capacity with active unexpired entries."""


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
    """Thread-safe bounded fail-closed nonce store with min-heap expiry cleanup (zero external deps).

    Each nonce tracks its own independent `expires_at = max(now, timestamp) + ttl_seconds`.
    Expired entries are evicted in amortized O(log N) via a min-heap; if the store is full
    of unexpired entries, `NonceStoreCapacityError` is raised fail-closed instead of evicting
    active nonces (preserving anti-replay guarantees).
    """

    def __init__(self, *, max_entries: int = 100_000, clock: Callable[[], float] = time.time) -> None:
        if type(max_entries) is not int or max_entries <= 0:
            raise ValueError('nonce-store-invalid-max-entries')
        self._max_entries = max_entries
        self._clock = clock
        self._lock = threading.Lock()
        self._seen: Dict[str, int] = {}
        self._expiry_heap: List[Tuple[int, str]] = []

    def _purge_expired_locked(self, now_sec: int) -> None:
        heap = self._expiry_heap
        seen = self._seen
        while heap and heap[0][0] < now_sec:
            exp, key = heapq.heappop(heap)
            if seen.get(key) == exp:
                del seen[key]

    def check_and_record(self, nonce_key: str, timestamp: int, *, ttl_seconds: int) -> bool:
        _validate_nonce_args(nonce_key, timestamp, ttl_seconds)
        now_sec = int(self._clock())
        with self._lock:
            self._purge_expired_locked(now_sec)
            existing_exp = self._seen.get(nonce_key)
            if existing_exp is not None:
                if existing_exp >= now_sec:
                    return False
                del self._seen[nonce_key]
            if len(self._seen) >= self._max_entries:
                raise NonceStoreCapacityError('nonce-store-capacity-exceeded')
            expires_at = max(now_sec, timestamp) + ttl_seconds
            self._seen[nonce_key] = expires_at
            heapq.heappush(self._expiry_heap, (expires_at, nonce_key))
            if len(self._expiry_heap) > self._max_entries * 2 + 64:
                self._expiry_heap = [(exp, k) for k, exp in self._seen.items()]
                heapq.heapify(self._expiry_heap)
            return True

    def close(self) -> None:
        with self._lock:
            self._seen.clear()
            self._expiry_heap.clear()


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

    sig_scheme: str = 'hmac'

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
