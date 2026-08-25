"""Deterministic T2/T3 boundary model; it emits no TF00 disposition."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional, Tuple


IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


class ModelError(ValueError):
    pass


class LifecycleState(str, Enum):
    WAITING = "waiting"
    READY = "ready"
    RUNNING = "running"
    CANCEL_REQUESTED = "cancel_requested"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class StreamState(str, Enum):
    OPEN = "open"
    DISCONNECTED = "disconnected"
    STOP_REQUESTED = "stop_requested"
    CANCEL_PENDING = "cancel_pending"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class UsageOwner(str, Enum):
    BEFORE_CANCEL = "before_cancel"
    PROVIDER_LATE = "provider_late"


class CancelOrigin(str, Enum):
    USER = "user"
    PROVIDER = "provider"


def _identifier(value: str, label: str) -> None:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ModelError(f"{label}: invalid identifier")


def _strict_int(value: int, label: str, minimum: int = 0) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ModelError(f"{label}: integer >= {minimum} required")


def _digest(value: str, label: str) -> None:
    if not isinstance(value, str) or not DIGEST.fullmatch(value):
        raise ModelError(f"{label}: invalid Digest")


@dataclass(frozen=True)
class LifecycleDecision:
    execution_id: str
    revision: int
    generation: int
    fence_token: str
    state: LifecycleState
    logical_deadline: int
    logical_watermark: int
    migration: int
    predecessor_revision: Optional[int]


class DurableExecutionModel:
    """Harness-local lifecycle facts independent from workflow history and wall time."""

    def __init__(self) -> None:
        self._current: Dict[str, LifecycleDecision] = {}
        self._history: Dict[str, Tuple[LifecycleDecision, ...]] = {}
        self._effects: Dict[str, Tuple[str, int, str]] = {}

    def current(self, execution_id: str) -> LifecycleDecision:
        try:
            return self._current[execution_id]
        except KeyError as error:
            raise ModelError("execution: unknown identity") from error

    def history(self, execution_id: str) -> Tuple[LifecycleDecision, ...]:
        return self._history.get(execution_id, ())

    def start(
        self, execution_id: str, fence_token: str, logical_deadline: int
    ) -> LifecycleDecision:
        _identifier(execution_id, "execution_id")
        _identifier(fence_token, "fence_token")
        _strict_int(logical_deadline, "logical_deadline", 1)
        if execution_id in self._current:
            raise ModelError("execution: initial expected absence violated")
        decision = LifecycleDecision(
            execution_id, 1, 1, fence_token, LifecycleState.WAITING,
            logical_deadline, 0, 0, None
        )
        return self._append(decision)

    def observe_time(
        self, execution_id: str, expected_revision: int, logical_time: int
    ) -> LifecycleDecision:
        current = self._cas(execution_id, expected_revision)
        _strict_int(logical_time, "logical_time")
        if logical_time < current.logical_watermark:
            raise ModelError("logical time: backward observation rejected")
        if current.state not in (LifecycleState.WAITING, LifecycleState.READY):
            raise ModelError("logical time: lifecycle state is not waiting")
        state = (
            LifecycleState.READY
            if logical_time >= current.logical_deadline
            else LifecycleState.WAITING
        )
        return self._successor(current, state=state, logical_watermark=logical_time)

    def renew(
        self,
        execution_id: str,
        expected_revision: int,
        expected_generation: int,
        fence_token: str,
        new_deadline: int,
    ) -> LifecycleDecision:
        current = self._cas_generation(
            execution_id, expected_revision, expected_generation, fence_token
        )
        _strict_int(new_deadline, "new_deadline", 1)
        if current.state is not LifecycleState.WAITING:
            raise ModelError("renew: expiry or cancellation already won")
        if new_deadline <= max(current.logical_watermark, current.logical_deadline):
            raise ModelError("renew: deadline must extend the current unexpired lease")
        return self._successor(current, logical_deadline=new_deadline)

    def resume_after_crash(
        self,
        execution_id: str,
        expected_revision: int,
        expected_generation: int,
        prior_fence_token: str,
        new_fence_token: str,
    ) -> LifecycleDecision:
        current = self._cas_generation(
            execution_id, expected_revision, expected_generation, prior_fence_token
        )
        _identifier(new_fence_token, "new_fence_token")
        if new_fence_token == current.fence_token:
            raise ModelError("resume: fresh fence token required")
        if current.state in (
            LifecycleState.CANCEL_REQUESTED,
            LifecycleState.CANCELLED,
            LifecycleState.COMPLETED,
        ):
            raise ModelError("resume: terminal or cancelling lifecycle")
        state = LifecycleState.RUNNING if current.state is LifecycleState.READY else current.state
        return self._successor(
            current,
            generation=current.generation + 1,
            fence_token=new_fence_token,
            state=state,
        )

    def migrate(
        self,
        execution_id: str,
        expected_revision: int,
        expected_generation: int,
        prior_fence_token: str,
        new_fence_token: str,
    ) -> LifecycleDecision:
        current = self._cas_generation(
            execution_id, expected_revision, expected_generation, prior_fence_token
        )
        _identifier(new_fence_token, "new_fence_token")
        if new_fence_token == current.fence_token:
            raise ModelError("migration: fresh fence token required")
        if current.state in (
            LifecycleState.CANCEL_REQUESTED,
            LifecycleState.CANCELLED,
            LifecycleState.COMPLETED,
        ):
            raise ModelError("migration: terminal or cancelling lifecycle")
        state = LifecycleState.RUNNING if current.state is LifecycleState.READY else current.state
        return self._successor(
            current,
            generation=current.generation + 1,
            fence_token=new_fence_token,
            state=state,
            migration=current.migration + 1,
        )

    def request_cancel(
        self, execution_id: str, expected_revision: int
    ) -> LifecycleDecision:
        current = self._cas(execution_id, expected_revision)
        if current.state in (LifecycleState.CANCELLED, LifecycleState.COMPLETED):
            raise ModelError("cancel: terminal lifecycle")
        if current.state is LifecycleState.CANCEL_REQUESTED:
            return current
        return self._successor(current, state=LifecycleState.CANCEL_REQUESTED)

    def confirm_cancel(
        self, execution_id: str, expected_revision: int
    ) -> LifecycleDecision:
        current = self._cas(execution_id, expected_revision)
        if current.state is not LifecycleState.CANCEL_REQUESTED:
            raise ModelError("cancel: request not current")
        return self._successor(current, state=LifecycleState.CANCELLED)

    def complete(
        self,
        execution_id: str,
        expected_revision: int,
        expected_generation: int,
        fence_token: str,
    ) -> LifecycleDecision:
        current = self._cas_generation(
            execution_id, expected_revision, expected_generation, fence_token
        )
        if current.state is not LifecycleState.RUNNING:
            raise ModelError("complete: execution is not running")
        return self._successor(current, state=LifecycleState.COMPLETED)

    def record_effect(
        self,
        execution_id: str,
        expected_generation: int,
        fence_token: str,
        effect_id: str,
    ) -> None:
        current = self.current(execution_id)
        _identifier(effect_id, "effect_id")
        self._require_generation(current, expected_generation, fence_token)
        if current.state is not LifecycleState.RUNNING:
            raise ModelError("effect: execution is not running")
        binding = (execution_id, expected_generation, fence_token)
        existing = self._effects.get(effect_id)
        if existing is not None and existing != binding:
            raise ModelError("effect: identity conflict")
        self._effects[effect_id] = binding

    def _cas(self, execution_id: str, expected_revision: int) -> LifecycleDecision:
        _strict_int(expected_revision, "expected_revision", 1)
        current = self.current(execution_id)
        if current.revision != expected_revision:
            raise ModelError("lifecycle: stale predecessor")
        return current

    def _cas_generation(
        self,
        execution_id: str,
        expected_revision: int,
        expected_generation: int,
        fence_token: str,
    ) -> LifecycleDecision:
        current = self._cas(execution_id, expected_revision)
        self._require_generation(current, expected_generation, fence_token)
        return current

    @staticmethod
    def _require_generation(
        current: LifecycleDecision, expected_generation: int, fence_token: str
    ) -> None:
        _strict_int(expected_generation, "expected_generation", 1)
        _identifier(fence_token, "fence_token")
        if (
            current.generation != expected_generation
            or current.fence_token != fence_token
        ):
            raise ModelError("lifecycle: stale generation or fence token")

    def _successor(self, current: LifecycleDecision, **changes: object) -> LifecycleDecision:
        values = {
            "execution_id": current.execution_id,
            "revision": current.revision + 1,
            "generation": current.generation,
            "fence_token": current.fence_token,
            "state": current.state,
            "logical_deadline": current.logical_deadline,
            "logical_watermark": current.logical_watermark,
            "migration": current.migration,
            "predecessor_revision": current.revision,
        }
        values.update(changes)
        return self._append(LifecycleDecision(**values))

    def _append(self, decision: LifecycleDecision) -> LifecycleDecision:
        self._current[decision.execution_id] = decision
        self._history[decision.execution_id] = self.history(decision.execution_id) + (decision,)
        return decision


@dataclass(frozen=True)
class DeliveryFact:
    stream_id: str
    sequence: int
    generation: int
    effect_id: str
    payload_digest: str
    final: bool


@dataclass(frozen=True)
class UsageFact:
    usage_id: str
    stream_id: str
    sequence: int
    producer_generation: int
    owner: UsageOwner


@dataclass(frozen=True)
class StreamDecision:
    stream_id: str
    revision: int
    generation: int
    state: StreamState
    cursor: int
    credits: int
    cancel_boundary: Optional[int]
    cancel_origin: Optional[CancelOrigin]
    predecessor_revision: Optional[int]


class StreamingLifecycleModel:
    """Harness-local stream convergence with exact cursor and usage ownership."""

    def __init__(self) -> None:
        self._current: Dict[str, StreamDecision] = {}
        self._deliveries: Dict[Tuple[str, int], DeliveryFact] = {}
        self._effects: Dict[str, DeliveryFact] = {}
        self._usage: Dict[str, UsageFact] = {}

    def current(self, stream_id: str) -> StreamDecision:
        try:
            return self._current[stream_id]
        except KeyError as error:
            raise ModelError("stream: unknown identity") from error

    @property
    def deliveries(self) -> Tuple[DeliveryFact, ...]:
        return tuple(self._deliveries[key] for key in sorted(self._deliveries))

    @property
    def usage(self) -> Tuple[UsageFact, ...]:
        return tuple(self._usage[key] for key in sorted(self._usage))

    def start(self, stream_id: str, credits: int) -> StreamDecision:
        _identifier(stream_id, "stream_id")
        _strict_int(credits, "credits")
        if stream_id in self._current:
            raise ModelError("stream: initial expected absence violated")
        return self._append(
            StreamDecision(stream_id, 1, 1, StreamState.OPEN, 0, credits, None, None, None)
        )

    def grant_credit(
        self, stream_id: str, expected_revision: int, amount: int
    ) -> StreamDecision:
        current = self._cas(stream_id, expected_revision)
        _strict_int(amount, "amount", 1)
        if current.state is not StreamState.OPEN:
            raise ModelError("backpressure: stream is not open")
        return self._successor(current, credits=current.credits + amount)

    def deliver(
        self,
        stream_id: str,
        expected_revision: int,
        expected_generation: int,
        sequence: int,
        effect_id: str,
        payload_digest: str,
        final: bool = False,
    ) -> DeliveryFact:
        current = self._cas_generation(stream_id, expected_revision, expected_generation)
        _strict_int(sequence, "sequence", 1)
        _identifier(effect_id, "effect_id")
        _digest(payload_digest, "payload_digest")
        existing = self._deliveries.get((stream_id, sequence))
        if sequence <= current.cursor:
            if (
                existing is not None
                and existing.effect_id == effect_id
                and existing.payload_digest == payload_digest
                and existing.final == final
            ):
                return existing
            raise ModelError("delivery: replay conflicts with retained fact")
        if current.state is not StreamState.OPEN:
            raise ModelError("delivery: stream is not open")
        if current.credits < 1:
            raise ModelError("delivery: backpressure credit exhausted")
        if sequence != current.cursor + 1:
            raise ModelError("delivery: non-successive or conflicting cursor")
        fact = DeliveryFact(
            stream_id, sequence, current.generation, effect_id, payload_digest, final
        )
        existing_effect = self._effects.get(effect_id)
        if existing_effect is not None and existing_effect != fact:
            raise ModelError("delivery: duplicate effect identity conflict")
        self._deliveries[(stream_id, sequence)] = fact
        self._effects[effect_id] = fact
        state = StreamState.COMPLETED if final else StreamState.OPEN
        self._successor(current, cursor=sequence, credits=current.credits - 1, state=state)
        return fact

    def disconnect(self, stream_id: str, expected_revision: int) -> StreamDecision:
        current = self._cas(stream_id, expected_revision)
        if current.state is not StreamState.OPEN:
            raise ModelError("disconnect: stream is not open")
        return self._successor(current, state=StreamState.DISCONNECTED)

    def resume(
        self,
        stream_id: str,
        expected_revision: int,
        expected_generation: int,
        cursor: int,
    ) -> StreamDecision:
        current = self._cas_generation(stream_id, expected_revision, expected_generation)
        _strict_int(cursor, "cursor")
        if current.state is not StreamState.DISCONNECTED:
            raise ModelError("resume: stream is not disconnected")
        if cursor != current.cursor:
            raise ModelError("resume: exact current cursor required")
        return self._successor(current, generation=current.generation + 1, state=StreamState.OPEN)

    def user_stop(self, stream_id: str, expected_revision: int) -> StreamDecision:
        current = self._cas(stream_id, expected_revision)
        if current.state not in (StreamState.OPEN, StreamState.DISCONNECTED):
            raise ModelError("stop: stream cannot accept user stop")
        return self._successor(
            current,
            state=StreamState.STOP_REQUESTED,
            cancel_boundary=current.cursor,
            cancel_origin=CancelOrigin.USER,
        )

    def provider_cancel(
        self, stream_id: str, expected_revision: int
    ) -> StreamDecision:
        current = self._cas(stream_id, expected_revision)
        if current.state not in (StreamState.OPEN, StreamState.DISCONNECTED):
            raise ModelError("cancel: provider cannot initiate from current state")
        return self._successor(
            current,
            state=StreamState.CANCEL_PENDING,
            cancel_boundary=current.cursor,
            cancel_origin=CancelOrigin.PROVIDER,
        )

    def provider_cancel_sent(
        self, stream_id: str, expected_revision: int
    ) -> StreamDecision:
        current = self._cas(stream_id, expected_revision)
        if current.state is not StreamState.STOP_REQUESTED:
            raise ModelError("cancel: user stop is not current")
        return self._successor(current, state=StreamState.CANCEL_PENDING)

    def provider_cancelled(
        self, stream_id: str, expected_revision: int
    ) -> StreamDecision:
        current = self._cas(stream_id, expected_revision)
        if current.state is not StreamState.CANCEL_PENDING:
            raise ModelError("cancel: provider cancellation is not pending")
        return self._successor(current, state=StreamState.CANCELLED)

    def record_usage(
        self,
        stream_id: str,
        usage_id: str,
        sequence: int,
        producer_generation: int,
    ) -> UsageFact:
        current = self.current(stream_id)
        _identifier(usage_id, "usage_id")
        _strict_int(sequence, "sequence", 1)
        _strict_int(producer_generation, "producer_generation", 1)
        if producer_generation > current.generation:
            raise ModelError("usage: unknown future producer generation")
        boundary = current.cancel_boundary
        if boundary is None or sequence <= boundary:
            delivery = self._deliveries.get((stream_id, sequence))
            if delivery is None:
                raise ModelError("usage: no normalized delivery fact")
            if delivery.generation != producer_generation:
                raise ModelError("usage: producer generation conflicts with delivery")
            owner = UsageOwner.BEFORE_CANCEL
        else:
            if current.state not in (StreamState.CANCEL_PENDING, StreamState.CANCELLED):
                raise ModelError("usage: late provider ownership is not established")
            if producer_generation != current.generation:
                raise ModelError("usage: late provider generation is not current at cancellation")
            owner = UsageOwner.PROVIDER_LATE
        fact = UsageFact(usage_id, stream_id, sequence, producer_generation, owner)
        existing = self._usage.get(usage_id)
        if existing is not None and existing != fact:
            raise ModelError("usage: identity conflict")
        self._usage[usage_id] = fact
        return fact

    def _cas(self, stream_id: str, expected_revision: int) -> StreamDecision:
        _strict_int(expected_revision, "expected_revision", 1)
        current = self.current(stream_id)
        if current.revision != expected_revision:
            raise ModelError("stream: stale predecessor")
        return current

    def _cas_generation(
        self, stream_id: str, expected_revision: int, expected_generation: int
    ) -> StreamDecision:
        current = self._cas(stream_id, expected_revision)
        _strict_int(expected_generation, "expected_generation", 1)
        if current.generation != expected_generation:
            raise ModelError("stream: stale generation")
        return current

    def _successor(self, current: StreamDecision, **changes: object) -> StreamDecision:
        values = {
            "stream_id": current.stream_id,
            "revision": current.revision + 1,
            "generation": current.generation,
            "state": current.state,
            "cursor": current.cursor,
            "credits": current.credits,
            "cancel_boundary": current.cancel_boundary,
            "cancel_origin": current.cancel_origin,
            "predecessor_revision": current.revision,
        }
        values.update(changes)
        return self._append(StreamDecision(**values))

    def _append(self, decision: StreamDecision) -> StreamDecision:
        self._current[decision.stream_id] = decision
        return decision
