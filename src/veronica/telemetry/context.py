"""Frame-scoped ContextVar helpers and per-stream isolated iterator for non-LIFO SSE safety.

Guarantees:
- ContextVar bindings are NEVER held across a generator `yield`.
- Each opened stream runs inside its own exclusive `contextvars.Context` copy, isolating
  trace handles, pinned routes, and execution receipts even when multiple streams for the
  same tenant and cached runner are interleaved non-LIFO on a single thread.
- Pre-first-frame failure, early close, `GeneratorExit`, cancellation, and repeated `.close()`
  finalize the stream callback strictly ONCE.
"""

from __future__ import annotations

import contextlib
import contextvars
import threading
from typing import Any, Callable, Iterator, Optional, Sequence, Tuple, TypeVar

from veronica.telemetry.model import TraceHandle

T = TypeVar('T')

active_trace_handle: contextvars.ContextVar[Optional[TraceHandle]] = contextvars.ContextVar(
    'veronica_active_trace_handle',
    default=None,
)
active_telemetry_pipeline: contextvars.ContextVar[Optional[Any]] = contextvars.ContextVar(
    'veronica_active_telemetry_pipeline',
    default=None,
)


def current_trace_handle() -> Optional[TraceHandle]:
    return active_trace_handle.get()


def current_telemetry_pipeline() -> Optional[Any]:
    return active_telemetry_pipeline.get()


@contextlib.contextmanager
def bind_trace_handle(handle: Optional[TraceHandle]) -> Iterator[None]:
    """Bind `TraceHandle` strictly within a synchronous frame (NEVER across generator yield)."""
    token = active_trace_handle.set(handle)
    try:
        yield
    finally:
        active_trace_handle.reset(token)


@contextlib.contextmanager
def bind_telemetry_context(pipeline: Optional[Any], handle: Optional[TraceHandle]) -> Iterator[None]:
    """Bind both `TelemetryPipeline` and `TraceHandle` strictly within a synchronous frame."""
    p_tok = active_telemetry_pipeline.set(pipeline)
    h_tok = active_trace_handle.set(handle)
    try:
        yield
    finally:
        active_trace_handle.reset(h_tok)
        active_telemetry_pipeline.reset(p_tok)


class IsolatedStreamIterator(Iterator[T]):
    """Iterator wrapper running every generator step inside an exclusive per-stream `Context`.

    Supports custom `context_initializers` (e.g., binding per-stream immutable route stack and
    fresh receipt slot) which execute ONCE inside the stream's exclusive `Context`, so:
    - Caller's thread/task context is NEVER mutated across `yield`.
    - Route & receipt state persist across frames of THIS stream without leaking to sibling
      streams interleaved non-LIFO on the same thread.
    - `on_finalize(outcome, error)` is guaranteed to execute AT MOST ONCE.
    """

    def __init__(
        self,
        factory: Callable[[], Iterator[T]],
        *,
        trace_handle: Optional[TraceHandle] = None,
        telemetry_pipeline: Optional[Any] = None,
        context_initializers: Sequence[Callable[[], None]] = (),
        on_finalize: Optional[Callable[[str, Optional[BaseException]], None]] = None,
    ) -> None:
        self._ctx: contextvars.Context = contextvars.copy_context()
        self._on_finalize = on_finalize
        self._state_lock = threading.Lock()
        self._in_ctx = False
        self._close_pending = False
        self._finalized = False
        self._closed = False
        self._inner: Optional[Iterator[T]] = None

        def _init_in_ctx() -> Iterator[T]:
            # Explicitly bind both ContextVars (even when None) so streams never inherit an unrelated outer trace.
            active_telemetry_pipeline.set(telemetry_pipeline)
            active_trace_handle.set(trace_handle)
            for init_fn in context_initializers:
                init_fn()
            return factory()

        try:
            self._inner = self._ctx.run(_init_in_ctx)
        except BaseException as exc:
            self._finalize_in_owner_ctx('error', exc)
            raise

    @property
    def stream_context(self) -> contextvars.Context:
        return self._ctx

    def _finalize_in_owner_ctx(self, outcome: str, error: Optional[BaseException] = None) -> None:
        """Invoke `on_finalize` strictly ONCE when caller owns `_ctx` (never drops callback on concurrent close, P1-4)."""
        with self._state_lock:
            if self._finalized:
                return
            self._finalized = True
            cb = self._on_finalize
        if cb is not None:
            try:
                self._ctx.run(cb, outcome, error)
            except Exception:
                pass

    def _close_inner_in_owner_ctx(self) -> None:
        inner = self._inner
        self._inner = None
        if inner is None:
            return
        close_fn = getattr(inner, 'close', None)
        if callable(close_fn):
            try:
                self._ctx.run(close_fn)
            except Exception:
                pass

    def _enter_step(self) -> Optional[Iterator[T]]:
        with self._state_lock:
            if self._closed or self._close_pending or self._inner is None:
                return None
            if self._in_ctx:
                raise RuntimeError('isolated-stream-concurrent-iteration')
            self._in_ctx = True
            return self._inner

    def _finish_step(self, *, terminal_outcome: Optional[str] = None, error: Optional[BaseException] = None) -> bool:
        """Hold `_in_ctx=True` continuously through inner close & finalize so concurrent `close()` NEVER races (P1-4)."""
        do_close = False
        final_outcome: Optional[str] = None
        final_error: Optional[BaseException] = None
        with self._state_lock:
            if terminal_outcome is not None:
                self._closed = True
                do_close = (terminal_outcome != 'completed')
                final_outcome = terminal_outcome
                final_error = error
                # Keep self._in_ctx = True while closing & finalizing!
            elif self._close_pending:
                self._closed = True
                do_close = True
                final_outcome = 'closed'
                # Keep self._in_ctx = True while closing & finalizing!
            else:
                self._in_ctx = False
                return False
        try:
            if do_close:
                self._close_inner_in_owner_ctx()
            self._finalize_in_owner_ctx(final_outcome, final_error)
            return True
        finally:
            with self._state_lock:
                self._in_ctx = False

    def __iter__(self) -> 'IsolatedStreamIterator[T]':
        return self

    def __next__(self) -> T:
        inner = self._enter_step()
        if inner is None:
            raise StopIteration
        try:
            item = self._ctx.run(next, inner)
        except StopIteration:
            self._finish_step(terminal_outcome='completed')
            raise
        except GeneratorExit as exc:
            self._finish_step(terminal_outcome='cancelled', error=exc)
            raise
        except BaseException as exc:
            self._finish_step(terminal_outcome='error', error=exc)
            raise
        self._finish_step()
        return item

    def send(self, value: Any) -> T:
        inner = self._enter_step()
        if inner is None:
            raise StopIteration
        send_fn = getattr(inner, 'send', None)
        if not callable(send_fn):
            self._finish_step()
            if value is not None:
                raise TypeError('underlying-iterator-does-not-support-send')
            return self.__next__()
        try:
            item = self._ctx.run(send_fn, value)
        except StopIteration:
            self._finish_step(terminal_outcome='completed')
            raise
        except GeneratorExit as exc:
            self._finish_step(terminal_outcome='cancelled', error=exc)
            raise
        except BaseException as exc:
            self._finish_step(terminal_outcome='error', error=exc)
            raise
        self._finish_step()
        return item

    def throw(self, exc: BaseException) -> T:
        inner = self._enter_step()
        if inner is None:
            raise exc
        throw_fn = getattr(inner, 'throw', None)
        if not callable(throw_fn):
            self._finish_step(terminal_outcome='cancelled' if isinstance(exc, GeneratorExit) else 'error', error=exc)
            raise exc
        try:
            item = self._ctx.run(throw_fn, exc)
        except StopIteration:
            self._finish_step(terminal_outcome='completed')
            raise
        except GeneratorExit as gexc:
            self._finish_step(terminal_outcome='cancelled', error=gexc)
            raise
        except BaseException as thrown_exc:
            self._finish_step(terminal_outcome='error', error=thrown_exc)
            raise
        self._finish_step()
        return item

    def close(self) -> None:
        with self._state_lock:
            if self._in_ctx:
                # Owner is currently iterating, closing, or finalizing inside `_ctx`: defer cleanly!
                self._close_pending = True
                return
            if self._closed:
                return
            self._closed = True
            self._in_ctx = True
        try:
            self._close_inner_in_owner_ctx()
            self._finalize_in_owner_ctx('closed', None)
        finally:
            with self._state_lock:
                self._in_ctx = False

    def __del__(self) -> None:
        try:
            if not self._finalized:
                self.close()
        except Exception:
            pass
