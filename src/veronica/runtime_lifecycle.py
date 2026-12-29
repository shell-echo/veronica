"""Unified runtime lifecycle and drain manager (P1-01).

Preserves the strict `RUNNING -> DRAINING -> CLOSED` state machine and idempotent,
non-throwing `close(drain_timeout_seconds=...) -> None` semantics across:
- synchronous operations / HTTP requests (re-entrant per thread)
- SSE / streaming slots
- background threads (recording clock/archive workers, upload expiry & companion workers)

Child stores are NEVER closed while any lease remains active. When the final active
lease exits after `close()` has been requested (or immediately if no leases are active),
a single finalizer runs OUTSIDE the lifecycle lock and transitions to `CLOSED` only
after finalization completes.
"""

from __future__ import annotations

import contextlib
import contextvars
import math
import threading
from typing import Callable, Dict, Iterator, List, Optional, Tuple


class BackgroundLease:
    """Idempotent release handle for a leased background thread or worker task."""

    __slots__ = ('_manager', '_interruptible', '_released', '_lock')

    def __init__(self, manager: 'RuntimeLifecycleManager', *, interruptible: bool = False) -> None:
        self._manager = manager
        self._interruptible = bool(interruptible)
        self._released = False
        self._lock = threading.Lock()

    def release(self) -> None:
        with self._lock:
            if self._released:
                return
            self._released = True
        self._manager._release_background_lease(interruptible=self._interruptible)


class RuntimeLifecycleManager:
    """Single source of truth for `RUNNING -> DRAINING -> CLOSED` lifecycle coordination."""

    def __init__(self, *, finalizer: Callable[[], None]) -> None:
        self._lock = threading.Lock()
        self._state: str = 'RUNNING'
        self._draining: bool = False
        self._close_requested: bool = False
        self._finalizer_claimed: bool = False
        self._drain_hooks_fired: bool = False
        self._foreground_leases: int = 0
        self._interruptible_leases: int = 0
        # Live outer-lease tokens bound to owner thread ID so copied ContextVars cannot bypass DRAINING/CLOSED.
        self._active_lease_tokens: Dict[object, int] = {}
        self._lease_tokens_var: contextvars.ContextVar[Tuple[object, ...]] = contextvars.ContextVar(
            f'veronica_lifecycle_lease_tokens_{id(self)}',
            default=(),
        )
        self._stop_event = threading.Event()
        self._closed_event = threading.Event()
        self._drain_hooks: List[Callable[[], None]] = []
        self._finalizer = finalizer

    @property
    def stop_event(self) -> threading.Event:
        """Signaled as soon as `close()` begins draining so sleep loops can exit immediately."""
        return self._stop_event

    @property
    def is_draining(self) -> bool:
        return self._draining or self._close_requested or self._state != 'RUNNING'

    def register_drain_hook(self, hook: Callable[[], None]) -> None:
        fire_now = False
        with self._lock:
            if self._drain_hooks_fired:
                fire_now = True
            else:
                self._drain_hooks.append(hook)
        if fire_now:
            try:
                hook()
            except Exception:
                pass

    def begin_drain(self) -> str:
        """Signal-safe lock-free transition to DRAINING so probes fail readiness and new work is rejected."""
        self._draining = True
        return 'CLOSED' if self._state == 'CLOSED' else 'DRAINING'

    def state(self) -> str:
        with self._lock:
            if self._state == 'RUNNING' and self._draining:
                self._state = 'DRAINING'
            return self._state

    def has_current_thread_lease(self) -> bool:
        tokens = self._lease_tokens_var.get()
        if not tokens:
            return False
        tid = threading.get_ident()
        with self._lock:
            return any(self._active_lease_tokens.get(tok) == tid for tok in tokens)

    def active_lease_count(self) -> int:
        with self._lock:
            return self._foreground_leases + self._interruptible_leases

    def _run_finalizer_outside_lock(self) -> None:
        try:
            self._finalizer()
        except Exception:
            pass
        finally:
            with self._lock:
                self._state = 'CLOSED'
                self._closed_event.set()

    def _fire_drain_hooks_if_needed(self) -> None:
        hooks: List[Callable[[], None]] = []
        with self._lock:
            if not self._drain_hooks_fired:
                self._drain_hooks_fired = True
                hooks = list(self._drain_hooks)
        self._stop_event.set()
        for hook in hooks:
            try:
                hook()
            except Exception:
                pass

    @contextlib.contextmanager
    def lease_operation(self) -> Iterator[None]:
        tid = threading.get_ident()
        tokens = self._lease_tokens_var.get()
        owned_token: Optional[object] = None
        with self._lock:
            is_live_nested = any(self._active_lease_tokens.get(tok) == tid for tok in tokens)
            if not is_live_nested:
                if self._draining or self._close_requested or self._state != 'RUNNING':
                    raise RuntimeError('multitenant-runtime-closed')
                owned_token = object()
                self._active_lease_tokens[owned_token] = tid
                self._foreground_leases += 1
        cv_tok = (
            self._lease_tokens_var.set((*tokens, owned_token))
            if owned_token is not None
            else None
        )
        try:
            yield
        finally:
            if cv_tok is not None:
                self._lease_tokens_var.reset(cv_tok)
            if owned_token is not None:
                run_finalizer = False
                with self._lock:
                    self._active_lease_tokens.pop(owned_token, None)
                    self._foreground_leases = max(0, self._foreground_leases - 1)
                    if (
                        self._close_requested
                        and not self._finalizer_claimed
                        and self._foreground_leases == 0
                        and self._interruptible_leases == 0
                    ):
                        self._finalizer_claimed = True
                        run_finalizer = True
                if run_finalizer:
                    self._run_finalizer_outside_lock()

    def acquire_stream_lease(self) -> None:
        with self._lock:
            if self._draining or self._close_requested or self._state != 'RUNNING':
                raise RuntimeError('multitenant-runtime-closed')
            self._foreground_leases += 1

    def release_stream_lease(self) -> None:
        run_finalizer = False
        with self._lock:
            self._foreground_leases = max(0, self._foreground_leases - 1)
            if (
                self._close_requested
                and not self._finalizer_claimed
                and self._foreground_leases == 0
                and self._interruptible_leases == 0
            ):
                self._finalizer_claimed = True
                run_finalizer = True
        if run_finalizer:
            self._run_finalizer_outside_lock()

    def try_acquire_background_lease(self, *, interruptible: bool = False) -> Optional[BackgroundLease]:
        """Acquire a lease BEFORE calling `Thread.start()` or `executor.submit()`.

        Returns `None` if the runtime is draining or closed so the caller must not start
        the background task.
        """
        with self._lock:
            if self._draining or self._close_requested or self._state != 'RUNNING':
                return None
            if interruptible:
                self._interruptible_leases += 1
            else:
                self._foreground_leases += 1
            return BackgroundLease(self, interruptible=interruptible)

    def _release_background_lease(self, *, interruptible: bool) -> None:
        run_finalizer = False
        with self._lock:
            if interruptible:
                self._interruptible_leases = max(0, self._interruptible_leases - 1)
            else:
                self._foreground_leases = max(0, self._foreground_leases - 1)
            if (
                self._close_requested
                and not self._finalizer_claimed
                and self._foreground_leases == 0
                and self._interruptible_leases == 0
            ):
                self._finalizer_claimed = True
                run_finalizer = True
        if run_finalizer:
            self._run_finalizer_outside_lock()

    def close(self, *, drain_timeout_seconds: float = 0.0) -> None:
        """Idempotently drain active work and run the single finalizer once all leases exit.

        Never raises. Preserves `DRAINING` without closing child stores if active leases
        remain past `drain_timeout_seconds`.
        """
        try:
            raw_t = float(drain_timeout_seconds)
            timeout = raw_t if (math.isfinite(raw_t) and raw_t > 0.0) else 0.0
        except Exception:
            timeout = 0.0

        with self._lock:
            self._draining = True
            self._close_requested = True
            if self._state == 'CLOSED':
                return
            if self._state == 'RUNNING':
                self._state = 'DRAINING'

        self._fire_drain_hooks_if_needed()

        run_finalizer = False
        wait_seconds = timeout
        with self._lock:
            if self._state == 'CLOSED':
                return
            if (
                not self._finalizer_claimed
                and self._foreground_leases == 0
                and self._interruptible_leases == 0
            ):
                self._finalizer_claimed = True
                run_finalizer = True
            elif self._foreground_leases == 0 and self._interruptible_leases > 0:
                # Only interruptible daemon sleepers remain; give them a short window to exit
                # after stop_event was signaled, while still never closing stores prematurely.
                wait_seconds = max(timeout, 1.0)

        if run_finalizer:
            self._run_finalizer_outside_lock()
            return

        if wait_seconds > 0.0:
            self._closed_event.wait(timeout=wait_seconds)
