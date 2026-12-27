"""Shared PostgreSQL runtime loop, profile-isolated connection pools, and timeout-safe transaction helpers.

Consolidates all concrete PostgreSQL adapters onto:
1. A single process-level `PostgresRuntimeLoop` (one daemon asyncio thread instead of per-store/per-tenant threads).
2. Profile-isolated connection pools (`runtime`, `schema_init`, `session_lock`, `nonce`) so DDL,
   session-scoped advisory locks, and anti-replay nonce checks cannot starve general runtime traffic.
3. Global `statement_timeout`, `lock_timeout`, and `idle_in_transaction_session_timeout` server settings.
4. Timeout-safe coroutine cancellation that waits for cancelled coroutine cleanup on the loop thread,
   executes shielded rollback or `conn.terminate()` on mid-transaction timeouts, and raises
   `PostgresCommitOutcomeUnknownError` (never blindly retryable) when `COMMIT` times out.

Zero mandatory external dependencies: `asyncpg` is strictly lazy-imported inside this adapter boundary.
"""

from __future__ import annotations

import asyncio
import atexit
import concurrent.futures
import contextlib
import inspect
import os
import threading
from typing import Any, Callable, Dict, Optional, Tuple

VALID_PG_POOL_PROFILES = frozenset(('runtime', 'schema_init', 'session_lock', 'nonce'))

DEFAULT_STATEMENT_TIMEOUT_MS = 30_000
DEFAULT_LOCK_TIMEOUT_MS = 10_000
DEFAULT_IDLE_IN_TX_TIMEOUT_MS = 60_000

_PROFILE_POOL_DEFAULTS: Dict[str, Tuple[int, int]] = {
    'runtime': (1, 16),
    'schema_init': (1, 2),
    'session_lock': (1, 8),
    'nonce': (1, 8),
}


class PostgresCommitOutcomeUnknownError(TimeoutError):
    """Raised when a transaction COMMIT times out or is cancelled mid-flight.

    Callers MUST NOT blindly retry the mutation because PostgreSQL may have already committed it.
    """

    outcome_unknown: bool = True
    retryable: bool = False

    def __init__(self, message: str = 'postgres-commit-outcome-unknown') -> None:
        super().__init__(message)


def _env_positive_int(name: str, default: int, *, minimum: int = 100) -> int:
    raw = os.environ.get(name, '').strip()
    if not raw:
        return default
    try:
        parsed = int(raw)
        return max(minimum, parsed)
    except ValueError:
        return default


def build_pg_server_settings(
    *,
    statement_timeout_ms: Optional[int] = None,
    lock_timeout_ms: Optional[int] = None,
    idle_in_transaction_session_timeout_ms: Optional[int] = None,
) -> Dict[str, str]:
    st_ms = (
        max(100, int(statement_timeout_ms))
        if statement_timeout_ms is not None
        else _env_positive_int('VERONICA_PG_STATEMENT_TIMEOUT_MS', DEFAULT_STATEMENT_TIMEOUT_MS)
    )
    lk_ms = (
        max(100, int(lock_timeout_ms))
        if lock_timeout_ms is not None
        else _env_positive_int('VERONICA_PG_LOCK_TIMEOUT_MS', DEFAULT_LOCK_TIMEOUT_MS)
    )
    idle_ms = (
        max(1000, int(idle_in_transaction_session_timeout_ms))
        if idle_in_transaction_session_timeout_ms is not None
        else _env_positive_int('VERONICA_PG_IDLE_IN_TX_TIMEOUT_MS', DEFAULT_IDLE_IN_TX_TIMEOUT_MS, minimum=1000)
    )
    return {
        'statement_timeout': str(st_ms),
        'lock_timeout': str(lk_ms),
        'idle_in_transaction_session_timeout': str(idle_ms),
    }


def _conn_is_in_transaction(conn: Any) -> bool:
    fn = getattr(conn, 'is_in_transaction', None)
    if callable(fn):
        try:
            return bool(fn())
        except Exception:
            return True
    return False


def _terminate_conn_nowait(conn: Any) -> None:
    term = getattr(conn, 'terminate', None)
    if callable(term):
        try:
            term()
        except Exception:
            pass


async def release_pool_connection_safely(
    pool: Any,
    conn: Any,
    *,
    terminate: bool = False,
    release_timeout: float = 2.0,
) -> None:
    """Release a connection back to `pool`, terminating it first if dirty or requested."""
    if conn is None:
        return
    if terminate or _conn_is_in_transaction(conn):
        _terminate_conn_nowait(conn)
    if pool is None:
        if not terminate:
            close_fn = getattr(conn, 'close', None)
            if callable(close_fn):
                try:
                    await asyncio.wait_for(asyncio.shield(close_fn()), timeout=release_timeout)
                except BaseException:
                    _terminate_conn_nowait(conn)
        return
    try:
        await asyncio.wait_for(asyncio.shield(pool.release(conn)), timeout=release_timeout)
    except BaseException:
        _terminate_conn_nowait(conn)
        try:
            await asyncio.wait_for(asyncio.shield(pool.release(conn)), timeout=1.0)
        except BaseException:
            pass


async def abort_transaction_safely(
    tx: Any,
    conn: Any,
    pool: Any,
    *,
    rollback_timeout: float = 2.0,
) -> None:
    """Roll back an aborted/timed-out transaction using a shielded rollback or `conn.terminate()`.

    Always ensures the connection is released cleanly back to `pool` with no leaked transaction state.
    """
    needs_terminate = False
    if tx is not None:
        try:
            await asyncio.wait_for(asyncio.shield(tx.rollback()), timeout=rollback_timeout)
        except BaseException:
            needs_terminate = True
    if conn is not None and _conn_is_in_transaction(conn):
        needs_terminate = True
    await release_pool_connection_safely(pool, conn, terminate=needs_terminate)


async def commit_transaction_safely(
    tx: Any,
    conn: Any,
    pool: Any,
) -> None:
    """Commit a transaction and release the connection; raise `PostgresCommitOutcomeUnknownError` on cancel/timeout."""
    try:
        await tx.commit()
    except (asyncio.CancelledError, TimeoutError) as exc:
        await release_pool_connection_safely(pool, conn, terminate=True)
        raise PostgresCommitOutcomeUnknownError('postgres-commit-outcome-unknown') from exc
    except BaseException:
        await release_pool_connection_safely(pool, conn, terminate=True)
        raise
    else:
        await release_pool_connection_safely(pool, conn, terminate=False)


def _callable_accepts_kwarg(fn: Any, kw: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return True
    for param in sig.parameters.values():
        if param.kind == inspect.Parameter.VAR_KEYWORD:
            return True
        if param.name == kw:
            return True
    return False


class _SingleConnAcquireCtx:
    """Dual awaitable + async-context-manager matching asyncpg's `PoolAcquireContext`."""

    def __init__(self, pool: '_SingleConnPoolFallback') -> None:
        self._pool = pool

    def __await__(self):
        return self._pool._acquire_raw().__await__()

    async def __aenter__(self) -> Any:
        return await self._pool._acquire_raw()

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self._pool.release(self._pool._conn)


class _SingleConnPoolFallback:
    """Minimal pool adapter used ONLY when a mocked test `asyncpg` module exposes `connect` without `create_pool`."""

    def __init__(self, conn: Any) -> None:
        self._conn = conn
        self._lock = asyncio.Lock()

    async def _acquire_raw(self) -> Any:
        await self._lock.acquire()
        return self._conn

    def acquire(self) -> _SingleConnAcquireCtx:
        return _SingleConnAcquireCtx(self)

    async def release(self, _conn: Any) -> None:
        if self._lock.locked():
            self._lock.release()

    async def close(self) -> None:
        close_fn = getattr(self._conn, 'close', None)
        if callable(close_fn):
            res = close_fn()
            if inspect.isawaitable(res):
                await res

    def terminate(self) -> None:
        _terminate_conn_nowait(self._conn)


class _SharedPoolEntry:
    __slots__ = (
        'key', 'pool', 'refcount', 'released', 'dsn', 'profile',
        'min_size', 'max_size', 'connect_timeout', 'command_timeout',
        'server_settings', 'async_lock',
    )

    def __init__(
        self,
        *,
        key: Tuple[str, str],
        dsn: str,
        profile: str,
        min_size: int,
        max_size: int,
        connect_timeout: float,
        command_timeout: float,
        server_settings: Dict[str, str],
    ) -> None:
        self.key = key
        self.dsn = dsn
        self.profile = profile
        self.min_size = min_size
        self.max_size = max_size
        self.connect_timeout = connect_timeout
        self.command_timeout = command_timeout
        self.server_settings = dict(server_settings)
        self.pool: Any = None
        self.refcount: int = 0
        self.released: bool = False
        self.async_lock: Optional[asyncio.Lock] = None


class PostgresPoolHandle:
    """Ref-counted handle to a profile-isolated pool (or isolated test `pool_factory` pool)."""

    def __init__(
        self,
        runtime_loop: 'PostgresRuntimeLoop',
        *,
        dsn: str,
        profile: str,
        shared_entry: Optional[_SharedPoolEntry] = None,
        pool_factory: Optional[Callable[[str], Any]] = None,
        command_timeout: float = 30.0,
    ) -> None:
        self._runtime_loop = runtime_loop
        self._dsn = dsn
        self._profile = profile
        self._shared_entry = shared_entry
        self._pool_factory = pool_factory
        self._command_timeout = float(command_timeout)
        self._local_pool: Any = None
        self._local_async_lock: Optional[asyncio.Lock] = None
        self._lock = threading.Lock()
        self._closed = False

    @property
    def profile(self) -> str:
        return self._profile

    @property
    def runtime_loop(self) -> 'PostgresRuntimeLoop':
        return self._runtime_loop

    @property
    def closed(self) -> bool:
        return self._closed

    async def get_pool(self) -> Any:
        if self._closed:
            raise RuntimeError('postgres-pool-handle-closed')
        if self._shared_entry is not None:
            return await self._runtime_loop._ensure_shared_pool_async(self._shared_entry)
        if self._local_pool is not None:
            return self._local_pool
        if self._local_async_lock is None:
            self._local_async_lock = asyncio.Lock()
        async with self._local_async_lock:
            if self._local_pool is not None:
                return self._local_pool
            assert self._pool_factory is not None
            self._local_pool = await self._pool_factory(self._dsn)
            return self._local_pool

    def run(
        self,
        coro: Any,
        *,
        timeout: Optional[float] = None,
        cleanup_grace: float = 5.0,
    ) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('postgres-pool-handle-closed')
        eff_timeout = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff_timeout, cleanup_grace=cleanup_grace)

    async def aclose(self) -> None:
        """Async close safe to call from coroutines running on `PostgresRuntimeLoop` (no self-deadlock)."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            shared_entry = self._shared_entry
            self._shared_entry = None
            local_pool = self._local_pool
            self._local_pool = None

        if shared_entry is not None:
            await self._runtime_loop._release_shared_pool_entry_async(shared_entry)
            return

        if local_pool is not None:
            try:
                await asyncio.wait_for(local_pool.close(), timeout=5.0)
            except BaseException:
                term = getattr(local_pool, 'terminate', None)
                if callable(term):
                    try:
                        term()
                    except Exception:
                        pass

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            shared_entry = self._shared_entry
            self._shared_entry = None
            local_pool = self._local_pool
            self._local_pool = None

        if shared_entry is not None:
            self._runtime_loop._release_shared_pool_entry(shared_entry)
            return

        if local_pool is not None:
            async def _close_local() -> None:
                try:
                    await asyncio.wait_for(local_pool.close(), timeout=5.0)
                except BaseException:
                    term = getattr(local_pool, 'terminate', None)
                    if callable(term):
                        try:
                            term()
                        except Exception:
                            pass

            if self._runtime_loop.is_loop_thread():
                try:
                    loop = asyncio.get_running_loop()
                    loop.create_task(_close_local())
                    return
                except Exception:
                    pass
            try:
                self._runtime_loop.run(_close_local(), timeout=6.0, cleanup_grace=2.0)
            except Exception:
                pass


class PostgresRuntimeLoop:
    """Process-level shared asyncio event loop and profile-isolated pool registry for PostgreSQL."""

    def __init__(self) -> None:
        self._guard = threading.RLock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._pools: Dict[Tuple[str, str], _SharedPoolEntry] = {}

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        with self._guard:
            if self._loop is not None and self._thread is not None and self._thread.is_alive() and not self._loop.is_closed():
                return self._loop
            loop = asyncio.new_event_loop()
            started = threading.Event()

            def _runner() -> None:
                asyncio.set_event_loop(loop)
                started.set()
                loop.run_forever()

            t = threading.Thread(target=_runner, name='veronica-pg-runtime', daemon=True)
            t.start()
            started.wait(timeout=5.0)
            self._loop = loop
            self._thread = t
            return loop

    @property
    def thread(self) -> Optional[threading.Thread]:
        with self._guard:
            return self._thread

    def is_loop_thread(self) -> bool:
        with self._guard:
            return self._thread is not None and threading.current_thread() is self._thread

    def active_pool_profiles(self) -> Tuple[Tuple[str, str], ...]:
        with self._guard:
            return tuple(self._pools.keys())

    def run(
        self,
        coro: Any,
        *,
        timeout: float = 30.0,
        cleanup_grace: float = 5.0,
    ) -> Any:
        """Execute `coro` on the shared PG loop and wait for cancelled cleanup on timeout."""
        loop = self._ensure_loop()
        if self.is_loop_thread():
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('postgres-runtime-loop-reentrant-run')
        done_event = threading.Event()
        state: Dict[str, Any] = {'task': None, 'started': False, 'cleanup_exc': None}

        async def _driver() -> Any:
            state['task'] = asyncio.current_task()
            state['started'] = True
            try:
                return await coro
            except PostgresCommitOutcomeUnknownError as exc:
                state['cleanup_exc'] = exc
                raise
            finally:
                done_event.set()

        fut: concurrent.futures.Future = asyncio.run_coroutine_threadsafe(_driver(), loop)
        fut.add_done_callback(lambda _f: done_event.set())
        try:
            return fut.result(timeout=float(timeout))
        except TimeoutError as exc:
            # In Python 3.11+, concurrent.futures.TimeoutError IS builtin TimeoutError.
            # If the future already completed, re-raise the coroutine's own TimeoutError untouched
            # (e.g., `TimeoutError('postgres-advisory-lock-timeout')` or `PostgresCommitOutcomeUnknownError`).
            if fut.done():
                raise
            def _cancel_on_loop() -> None:
                task = state.get('task')
                if task is not None and not task.done():
                    task.cancel()
                elif not fut.done():
                    fut.cancel()
                    if not state.get('started'):
                        try:
                            coro.close()
                        except Exception:
                            pass

            try:
                loop.call_soon_threadsafe(_cancel_on_loop)
            except Exception:
                fut.cancel()
            # CRITICAL (P1-02 / P1-04): Wait for cancelled coroutine cleanup (rollback/terminate/release)
            # before returning control to caller so connections and pool slots never leak.
            done_event.wait(timeout=max(0.5, float(cleanup_grace)))
            override = state.get('cleanup_exc')
            if isinstance(override, PostgresCommitOutcomeUnknownError):
                raise override from exc
            raise TimeoutError('postgres-operation-timeout') from exc
        except BaseException:
            def _cancel_on_loop_err() -> None:
                task = state.get('task')
                if task is not None and not task.done():
                    task.cancel()
                elif not fut.done():
                    fut.cancel()
                    if not state.get('started'):
                        try:
                            coro.close()
                        except Exception:
                            pass

            try:
                loop.call_soon_threadsafe(_cancel_on_loop_err)
            except Exception:
                fut.cancel()
            done_event.wait(timeout=max(0.5, float(cleanup_grace)))
            override = state.get('cleanup_exc')
            if isinstance(override, PostgresCommitOutcomeUnknownError):
                raise override
            raise

    @staticmethod
    async def _close_pool_obj_async(pool_obj: Any) -> None:
        try:
            await asyncio.wait_for(pool_obj.close(), timeout=5.0)
        except BaseException:
            term = getattr(pool_obj, 'terminate', None)
            if callable(term):
                try:
                    term()
                except Exception:
                    pass

    async def _ensure_shared_pool_async(self, entry: _SharedPoolEntry) -> Any:
        with self._guard:
            if entry.released:
                raise RuntimeError('postgres-pool-handle-closed')
            if entry.pool is not None:
                return entry.pool
        if entry.async_lock is None:
            entry.async_lock = asyncio.Lock()
        async with entry.async_lock:
            with self._guard:
                if entry.released:
                    raise RuntimeError('postgres-pool-handle-closed')
                if entry.pool is not None:
                    return entry.pool
            try:
                import asyncpg  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError('postgres-asyncpg-dependency-missing') from exc
            create_pool_fn = getattr(asyncpg, 'create_pool', None)
            if callable(create_pool_fn):
                kwargs: Dict[str, Any] = {
                    'dsn': entry.dsn,
                    'min_size': entry.min_size,
                    'max_size': entry.max_size,
                    'timeout': entry.connect_timeout,
                }
                if _callable_accepts_kwarg(create_pool_fn, 'command_timeout'):
                    kwargs['command_timeout'] = entry.command_timeout
                if _callable_accepts_kwarg(create_pool_fn, 'server_settings'):
                    kwargs['server_settings'] = entry.server_settings
                created_pool = await create_pool_fn(**kwargs)
            else:
                connect_fn = getattr(asyncpg, 'connect', None)
                if not callable(connect_fn):
                    raise RuntimeError('postgres-asyncpg-dependency-missing')
                c_kwargs: Dict[str, Any] = {'dsn': entry.dsn, 'timeout': entry.connect_timeout}
                if _callable_accepts_kwarg(connect_fn, 'command_timeout'):
                    c_kwargs['command_timeout'] = entry.command_timeout
                if _callable_accepts_kwarg(connect_fn, 'server_settings'):
                    c_kwargs['server_settings'] = entry.server_settings
                conn = await connect_fn(**c_kwargs)
                created_pool = _SingleConnPoolFallback(conn)
            with self._guard:
                if entry.released:
                    orphan = created_pool
                else:
                    entry.pool = created_pool
                    orphan = None
            if orphan is not None:
                await self._close_pool_obj_async(orphan)
                raise RuntimeError('postgres-pool-handle-closed')
            return created_pool

    def acquire_pool(
        self,
        dsn: str,
        *,
        profile: str = 'runtime',
        connect_timeout: float = 10.0,
        command_timeout: float = 30.0,
        min_size: Optional[int] = None,
        max_size: Optional[int] = None,
        statement_timeout_ms: Optional[int] = None,
        lock_timeout_ms: Optional[int] = None,
        idle_in_transaction_session_timeout_ms: Optional[int] = None,
        pool_factory: Optional[Callable[[str], Any]] = None,
    ) -> PostgresPoolHandle:
        if profile not in VALID_PG_POOL_PROFILES:
            raise ValueError(f'postgres-invalid-pool-profile:{profile}')
        if pool_factory is not None:
            return PostgresPoolHandle(
                self,
                dsn=dsn,
                profile=profile,
                pool_factory=pool_factory,
                command_timeout=command_timeout,
            )
        def_min, def_max = _PROFILE_POOL_DEFAULTS[profile]
        eff_min = max(1, int(min_size)) if min_size is not None else def_min
        eff_max = max(eff_min, int(max_size)) if max_size is not None else def_max
        settings = build_pg_server_settings(
            statement_timeout_ms=statement_timeout_ms,
            lock_timeout_ms=lock_timeout_ms,
            idle_in_transaction_session_timeout_ms=idle_in_transaction_session_timeout_ms,
        )
        key = (dsn.strip(), profile)
        with self._guard:
            entry = self._pools.get(key)
            if entry is None:
                entry = _SharedPoolEntry(
                    key=key,
                    dsn=dsn.strip(),
                    profile=profile,
                    min_size=eff_min,
                    max_size=eff_max,
                    connect_timeout=float(connect_timeout),
                    command_timeout=float(command_timeout),
                    server_settings=settings,
                )
                self._pools[key] = entry
            entry.refcount += 1
        return PostgresPoolHandle(
            self,
            dsn=dsn.strip(),
            profile=profile,
            shared_entry=entry,
            command_timeout=command_timeout,
        )

    def _detach_shared_pool_entry(self, entry: _SharedPoolEntry) -> Any:
        pool_to_close: Any = None
        with self._guard:
            entry.refcount = max(0, entry.refcount - 1)
            if entry.refcount == 0:
                entry.released = True
                if self._pools.get(entry.key) is entry:
                    self._pools.pop(entry.key, None)
                pool_to_close = entry.pool
                entry.pool = None
        return pool_to_close

    async def _release_shared_pool_entry_async(self, entry: _SharedPoolEntry) -> None:
        pool_to_close = self._detach_shared_pool_entry(entry)
        if pool_to_close is not None:
            await self._close_pool_obj_async(pool_to_close)

    def _release_shared_pool_entry(self, entry: _SharedPoolEntry) -> None:
        pool_to_close = self._detach_shared_pool_entry(entry)
        if pool_to_close is not None:
            if self.is_loop_thread():
                try:
                    loop = asyncio.get_running_loop()
                    loop.create_task(self._close_pool_obj_async(pool_to_close))
                    return
                except Exception:
                    pass
            try:
                self.run(self._close_pool_obj_async(pool_to_close), timeout=6.0, cleanup_grace=2.0)
            except Exception:
                pass

    async def connect_session_lock_async(
        self,
        dsn: str,
        *,
        connect_timeout: float = 10.0,
        command_timeout: float = 30.0,
        statement_timeout_ms: Optional[int] = None,
        lock_timeout_ms: Optional[int] = None,
        idle_in_transaction_session_timeout_ms: Optional[int] = None,
    ) -> Any:
        """Open a dedicated session-pinned connection (for session-level advisory locks) with global timeouts."""
        try:
            import asyncpg  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError('postgres-asyncpg-dependency-missing') from exc
        settings = build_pg_server_settings(
            statement_timeout_ms=statement_timeout_ms,
            lock_timeout_ms=lock_timeout_ms,
            idle_in_transaction_session_timeout_ms=idle_in_transaction_session_timeout_ms,
        )
        c_kwargs: Dict[str, Any] = {
            'dsn': dsn.strip(),
            'timeout': float(connect_timeout),
        }
        if _callable_accepts_kwarg(asyncpg.connect, 'command_timeout'):
            c_kwargs['command_timeout'] = float(command_timeout)
        if _callable_accepts_kwarg(asyncpg.connect, 'server_settings'):
            c_kwargs['server_settings'] = settings
        return await asyncpg.connect(**c_kwargs)

    def shutdown_all_for_exit(self) -> None:
        with self._guard:
            entries = list(self._pools.values())
            self._pools.clear()
            loop = self._loop
            thread = self._thread
            self._loop = None
            self._thread = None
        if loop is not None and not loop.is_closed():
            for entry in entries:
                if entry.pool is not None:
                    try:
                        fut = asyncio.run_coroutine_threadsafe(entry.pool.close(), loop)
                        fut.result(timeout=2.0)
                    except Exception:
                        term = getattr(entry.pool, 'terminate', None)
                        if callable(term):
                            try:
                                term()
                            except Exception:
                                pass
            try:
                loop.call_soon_threadsafe(loop.stop)
            except Exception:
                pass
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=2.0)
            try:
                loop.close()
            except Exception:
                pass


_SINGLETON_LOCK = threading.Lock()
_SINGLETON_LOOP: Optional[PostgresRuntimeLoop] = None


def get_postgres_runtime_loop() -> PostgresRuntimeLoop:
    global _SINGLETON_LOOP
    with _SINGLETON_LOCK:
        if _SINGLETON_LOOP is None:
            _SINGLETON_LOOP = PostgresRuntimeLoop()
            atexit.register(_SINGLETON_LOOP.shutdown_all_for_exit)
        return _SINGLETON_LOOP
