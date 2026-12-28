"""Bounded reference-counted keyed lock pool (zero external dependencies).

Eliminates unbounded growth of per-tenant / per-session / per-source lock
dictionaries by creating per-key locks on demand, tracking active waiters and
holders via reference counting, and evicting idle entries as soon as the last
holder exits.

Every ``with pool.lock(key):`` entry re-acquires the active lock entry from the
pool by key, so passing a ``KeyedLockHandle`` across threads (e.g. background
upload companion workers) never holds a stale evicted lock instance.
"""

from __future__ import annotations

import contextlib
import threading
from typing import Any, Callable, Dict, Generic, Hashable, Iterator, List, Optional, Tuple, TypeVar


K = TypeVar('K', bound=Hashable)


class KeyedLockHandle(Generic[K]):
    """Reusable thread-safe context manager that re-acquires a key from its ``RefCountedLockPool``."""

    __slots__ = ('_pool', '_key', '_local')

    def __init__(self, pool: 'RefCountedLockPool[K]', key: K) -> None:
        self._pool = pool
        self._key = key
        self._local = threading.local()

    def _stack(self) -> List[Tuple[List[Any], Any]]:
        stack = getattr(self._local, 'stack', None)
        if stack is None:
            stack = []
            self._local.stack = stack
        return stack

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        entry, raw_lock = self._pool._retain(self._key)
        acquired = False
        try:
            if not blocking:
                acquired = bool(raw_lock.acquire(blocking=False))
            elif timeout is not None and timeout >= 0:
                acquired = bool(raw_lock.acquire(blocking=True, timeout=float(timeout)))
            else:
                acquired = bool(raw_lock.acquire(blocking=True))
            if not acquired:
                self._pool._release_ref(self._key, entry)
                return False
            self._stack().append((entry, raw_lock))
            return True
        except BaseException:
            if acquired:
                raw_lock.release()
            self._pool._release_ref(self._key, entry)
            raise

    def release(self) -> None:
        stack = self._stack()
        if not stack:
            raise RuntimeError('cannot release un-acquired keyed lock')
        entry, raw_lock = stack.pop()
        try:
            raw_lock.release()
        finally:
            self._pool._release_ref(self._key, entry)

    def __enter__(self) -> 'KeyedLockHandle[K]':
        self.acquire()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.release()


class RefCountedLockPool(Generic[K]):
    """Thread-safe keyed lock pool that evicts idle keys once refcount hits 0."""

    def __init__(self, *, lock_factory: Callable[[], Any] = threading.Lock) -> None:
        self._lock_factory = lock_factory
        self._guard = threading.Lock()
        self._entries: Dict[K, List[Any]] = {}

    def _retain(self, key: K) -> Tuple[List[Any], Any]:
        with self._guard:
            entry = self._entries.get(key)
            if entry is None:
                entry = [self._lock_factory(), 0]
                self._entries[key] = entry
            entry[1] += 1
            return entry, entry[0]

    def _release_ref(self, key: K, entry: List[Any]) -> None:
        with self._guard:
            entry[1] -= 1
            if entry[1] <= 0 and self._entries.get(key) is entry:
                self._entries.pop(key, None)

    def lock(self, key: K) -> KeyedLockHandle[K]:
        """Return a reusable handle that re-acquires ``key`` from this pool on every entry."""
        return KeyedLockHandle(self, key)

    @contextlib.contextmanager
    def acquire(
        self,
        key: K,
        *,
        timeout: Optional[float] = None,
        timeout_error: str = 'lock-pool-acquire-timeout',
    ) -> Iterator[None]:
        entry, raw_lock = self._retain(key)
        acquired = False
        try:
            if timeout is None:
                acquired = bool(raw_lock.acquire())
            else:
                acquired = bool(raw_lock.acquire(timeout=max(0.0, float(timeout))))
            if not acquired:
                raise TimeoutError(timeout_error)
            yield
        finally:
            if acquired:
                raw_lock.release()
            self._release_ref(key, entry)

    def clear(self) -> None:
        """Evict any entries whose refcount is already <= 0 (safe during shutdown)."""
        with self._guard:
            idle_keys = [k for k, entry in self._entries.items() if entry[1] <= 0]
            for k in idle_keys:
                self._entries.pop(k, None)

    def active_keys(self) -> Tuple[K, ...]:
        with self._guard:
            return tuple(self._entries.keys())

    def __len__(self) -> int:
        with self._guard:
            return len(self._entries)

    def __contains__(self, key: object) -> bool:
        with self._guard:
            return key in self._entries


__all__ = ['KeyedLockHandle', 'RefCountedLockPool']
