"""Deterministic T1/T4 preflight model; it emits no TF00 disposition."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional, Tuple


DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")


class ModelError(ValueError):
    pass


class SimulatedCrash(RuntimeError):
    pass


class DispatchDisposition(str, Enum):
    NOT_DISPATCHED = "not_dispatched"
    POSSIBLY_DISPATCHED = "possibly_dispatched"
    DISPATCHED = "dispatched"


class NormalizedOutcome(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


class ConsumerFault(str, Enum):
    NONE = "none"
    CRASH_BEFORE_COMMIT = "crash_before_consumer_commit"
    CRASH_AFTER_COMMIT_BEFORE_RESPONSE = "commit_before_crash_response_loss"


def _identifier(value: str, label: str) -> None:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ModelError(f"{label}: invalid identifier")


def _digest(value: str, label: str) -> None:
    if not isinstance(value, str) or not DIGEST.fullmatch(value):
        raise ModelError(f"{label}: invalid Digest")


@dataclass(frozen=True)
class SourceRevision:
    source_id: str
    revision: int
    payload_digest: str


@dataclass(frozen=True)
class OutboxEntry:
    outbox_id: str
    message_id: str
    source: SourceRevision
    payload_digest: str


@dataclass(frozen=True)
class InboxAttempt:
    attempt_id: str
    message_id: str
    payload_digest: str


@dataclass(frozen=True)
class ConsumerCommit:
    message_id: str
    payload_digest: str
    receipt_id: str
    successor: SourceRevision
    source_watermark: str
    generated_outbox: OutboxEntry


@dataclass(frozen=True)
class DispatchRevision:
    operation_id: str
    revision: int
    payload_digest: str
    disposition: DispatchDisposition
    outcome: NormalizedOutcome
    predecessor_revision: Optional[int]
    evidence_id: str


@dataclass(frozen=True)
class ExternalIdempotencyContract:
    contract_id: str
    operation_id: str
    payload_digest: str

    def validate(self) -> None:
        _identifier(self.contract_id, "contract_id")
        _identifier(self.operation_id, "operation_id")
        _digest(self.payload_digest, "payload_digest")


class PublicationInboxModel:
    """Separates immutable publication/attempt facts from the atomic consumer commit."""

    def __init__(self) -> None:
        self._sources: Dict[str, SourceRevision] = {}
        self._outbox: Dict[str, OutboxEntry] = {}
        self._messages: Dict[str, OutboxEntry] = {}
        self._attempts: Dict[str, InboxAttempt] = {}
        self._commits: Dict[str, ConsumerCommit] = {}
        self._side_effect_counts: Dict[str, int] = {}
        self._consumer_revision = 0

    @property
    def attempts(self) -> Tuple[InboxAttempt, ...]:
        return tuple(self._attempts[key] for key in sorted(self._attempts))

    @property
    def commits(self) -> Tuple[ConsumerCommit, ...]:
        return tuple(self._commits[key] for key in sorted(self._commits))

    def side_effect_count(self, message_id: str) -> int:
        return self._side_effect_counts.get(message_id, 0)

    def outbox_entry(self, outbox_id: str) -> OutboxEntry:
        try:
            return self._outbox[outbox_id]
        except KeyError as error:
            raise ModelError("outbox: unknown identity") from error

    def commit_source_and_outbox(
        self,
        source_id: str,
        revision: int,
        payload_digest: str,
        outbox_id: str,
        message_id: str,
        expected_revision: Optional[int] = None,
    ) -> OutboxEntry:
        _identifier(source_id, "source_id")
        _identifier(outbox_id, "outbox_id")
        _identifier(message_id, "message_id")
        _digest(payload_digest, "payload_digest")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            raise ModelError("revision: positive integer required")
        if expected_revision is not None and (
            not isinstance(expected_revision, int)
            or isinstance(expected_revision, bool)
            or expected_revision < 1
        ):
            raise ModelError("expected_revision: positive integer or null required")
        source = SourceRevision(source_id, revision, payload_digest)
        entry = OutboxEntry(outbox_id, message_id, source, payload_digest)
        existing_source = self._sources.get(source_id)
        existing_entry = self._outbox.get(outbox_id)
        existing_message = self._messages.get(message_id)
        if existing_entry is not None or existing_message is not None:
            if existing_entry == entry and existing_message == entry:
                return entry
            raise ModelError("outbox/message identity conflict")
        if existing_source is None:
            if expected_revision is not None or revision != 1:
                raise ModelError("source: initial expected absence/revision violated")
        elif expected_revision != existing_source.revision or revision != existing_source.revision + 1:
            raise ModelError("source: stale or non-successive predecessor")
        # One assignment block represents source-current CAS plus immutable Outbox creation atomically.
        self._sources[source_id] = source
        self._outbox[outbox_id] = entry
        self._messages[message_id] = entry
        return entry

    def process_message(
        self,
        message_id: str,
        payload_digest: str,
        attempt_id: str,
        fault: ConsumerFault = ConsumerFault.NONE,
    ) -> ConsumerCommit:
        _identifier(message_id, "message_id")
        _identifier(attempt_id, "attempt_id")
        _digest(payload_digest, "payload_digest")
        if not isinstance(fault, ConsumerFault):
            raise ModelError("fault: invalid fixture")
        source_entry = self._messages.get(message_id)
        if source_entry is None:
            raise ModelError("message: unknown source")
        if source_entry.payload_digest != payload_digest:
            raise ModelError("message: payload Digest conflict")
        existing_commit = self._commits.get(message_id)
        if existing_commit is not None:
            return existing_commit
        attempt = InboxAttempt(attempt_id, message_id, payload_digest)
        existing_attempt = self._attempts.get(attempt_id)
        if existing_attempt is not None and existing_attempt != attempt:
            raise ModelError("attempt: identity conflict")
        self._attempts[attempt_id] = attempt
        if fault is ConsumerFault.CRASH_BEFORE_COMMIT:
            raise SimulatedCrash(fault.value)

        next_revision = self._consumer_revision + 1
        successor = SourceRevision("consumer-state", next_revision, payload_digest)
        generated_outbox = OutboxEntry(
            outbox_id=f"consumer-outbox-{message_id}",
            message_id=f"consumer-message-{message_id}",
            source=successor,
            payload_digest=payload_digest,
        )
        if (
            generated_outbox.outbox_id in self._outbox
            or generated_outbox.message_id in self._messages
        ):
            raise ModelError("consumer commit: generated Outbox identity conflict")
        commit = ConsumerCommit(
            message_id=message_id,
            payload_digest=payload_digest,
            receipt_id=f"receipt-{message_id}",
            successor=successor,
            source_watermark=message_id,
            generated_outbox=generated_outbox,
        )
        # No fault point exists inside this assignment block: receipt, successor, watermark and the
        # immutable generated Outbox become visible together or not at all.
        self._commits[message_id] = commit
        self._outbox[generated_outbox.outbox_id] = generated_outbox
        self._messages[generated_outbox.message_id] = generated_outbox
        self._consumer_revision = next_revision
        self._side_effect_counts[message_id] = 1
        if fault is ConsumerFault.CRASH_AFTER_COMMIT_BEFORE_RESPONSE:
            raise SimulatedCrash(fault.value)
        return commit


class DispatchModel:
    """Retains unknown dispatch knowledge and permits only exact CAS reconciliation."""

    def __init__(self) -> None:
        self._current: Dict[str, DispatchRevision] = {}
        self._history: Dict[str, Tuple[DispatchRevision, ...]] = {}

    def current(self, operation_id: str) -> DispatchRevision:
        try:
            return self._current[operation_id]
        except KeyError as error:
            raise ModelError("dispatch: unknown operation") from error

    def issue(
        self,
        operation_id: str,
        payload_digest: str,
        disposition: DispatchDisposition,
        outcome: NormalizedOutcome,
        evidence_id: str,
    ) -> DispatchRevision:
        _identifier(operation_id, "operation_id")
        _identifier(evidence_id, "evidence_id")
        _digest(payload_digest, "payload_digest")
        self._validate_pair(disposition, outcome)
        if operation_id in self._current:
            raise ModelError("dispatch: initial expected absence violated")
        revision = DispatchRevision(
            operation_id, 1, payload_digest, disposition, outcome, None, evidence_id
        )
        self._current[operation_id] = revision
        self._history[operation_id] = (revision,)
        return revision

    def retry_allowed(
        self,
        operation_id: str,
        external_idempotency_contract: Optional[ExternalIdempotencyContract] = None,
    ) -> bool:
        current = self.current(operation_id)
        if current.disposition is DispatchDisposition.NOT_DISPATCHED:
            return True
        if external_idempotency_contract is None:
            return False
        if not isinstance(external_idempotency_contract, ExternalIdempotencyContract):
            raise ModelError("dispatch: explicit external idempotency contract required")
        external_idempotency_contract.validate()
        return (
            external_idempotency_contract.operation_id == current.operation_id
            and external_idempotency_contract.payload_digest == current.payload_digest
        )

    def reconcile(
        self,
        operation_id: str,
        expected_revision: int,
        disposition: DispatchDisposition,
        outcome: NormalizedOutcome,
        evidence_id: str,
    ) -> DispatchRevision:
        _identifier(evidence_id, "evidence_id")
        self._validate_pair(disposition, outcome)
        if (
            not isinstance(expected_revision, int)
            or isinstance(expected_revision, bool)
            or expected_revision < 1
        ):
            raise ModelError("dispatch: expected_revision must be a positive integer")
        current = self.current(operation_id)
        if expected_revision != current.revision:
            raise ModelError("dispatch: stale reconciliation predecessor")
        if not (
            current.disposition is DispatchDisposition.POSSIBLY_DISPATCHED
            and current.outcome is NormalizedOutcome.UNKNOWN
        ):
            raise ModelError("dispatch: only possibly_dispatched unknown may be reconciled")
        if disposition is DispatchDisposition.POSSIBLY_DISPATCHED:
            raise ModelError("dispatch: reconciliation must establish a safe next action")
        successor = DispatchRevision(
            operation_id=operation_id,
            revision=current.revision + 1,
            payload_digest=current.payload_digest,
            disposition=disposition,
            outcome=outcome,
            predecessor_revision=current.revision,
            evidence_id=evidence_id,
        )
        self._current[operation_id] = successor
        self._history[operation_id] = self._history[operation_id] + (successor,)
        return successor

    @staticmethod
    def _validate_pair(disposition: DispatchDisposition, outcome: NormalizedOutcome) -> None:
        if not isinstance(disposition, DispatchDisposition) or not isinstance(outcome, NormalizedOutcome):
            raise ModelError("dispatch: enum values required")
        if disposition is DispatchDisposition.NOT_DISPATCHED and outcome is not NormalizedOutcome.UNKNOWN:
            raise ModelError("dispatch: not_dispatched cannot claim an operation outcome")
        if disposition is DispatchDisposition.POSSIBLY_DISPATCHED and outcome is not NormalizedOutcome.UNKNOWN:
            raise ModelError("dispatch: possibly_dispatched must retain unknown outcome")
