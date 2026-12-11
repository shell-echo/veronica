"""BP04 Publication Authority independent SQLite store (B16 publication_v1 & completion_publication_v1).

Covers protected generic domain event publication and dual-route completion publication,
monotonic delivery acknowledgment / dead-letter / bounded republish state machine, strict
lineage_ref binding, and immutable negative boundary flags. Zero bare SQLite BEGIN.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick
from contract_subject_r36.kernel_freeze_decision_store import _access_records
from contract_subject_r36.kernel_freeze_predecessors import _frame_consistency_problem
from data_handling_r36.common import (
    BP03_AUTH_OWNER,
    DataLineage,
    MAX_EVENTS,
    MAX_RECORD,
    action_auth_valid,
    content_digest,
    decode_lineage,
    decode_ref,
    init_b13_tables,
    lineage_valid,
    load_b13_rows,
    next_rev,
    open_b13_tx,
    owner_ref,
    seal_record,
    verify_frame,
)
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


PUBLICATION_OWNER = 'BP04 Publication Authority'
PUBLICATION_FORMAT = 'r36-bp04-publication-store-v1'
PUBLICATION_AUTH_CLASS = 'publication-authority-authorization'

PUBLISH_EVENT_PURPOSE = 'bp04-publication-publish'
DELIVERY_ACK_PURPOSE = 'bp04-publication-delivery-ack'
REPUBLISH_PURPOSE = 'bp04-publication-republish'
READ_CURRENT_PURPOSE = 'bp04-publication-current-read'
RECOVER_PURPOSE = 'bp04-publication-history-read'

PUBLICATION_KINDS = frozenset(('domain_event', 'completion_publication'))
DELIVERY_ROUTES = frozenset(('primary_outbox', 'dual_route_completion'))
DELIVERY_OUTCOMES = frozenset(('acknowledged', 'dead_lettered'))
FORBIDDEN_SOURCE_OWNERS = frozenset(('Observation View', 'Derived Projection', 'Search Index', 'Cache'))
_HEX_CHARS = frozenset('0123456789abcdef')


def _sha256_valid(value) -> bool:
    return (
        type(value) is str
        and value.startswith('sha256:')
        and len(value) == 71
        and all(ch in _HEX_CHARS for ch in value[7:])
    )


@dataclass(frozen=True)
class PublishEventCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    publication_identity: str
    publication_kind: str
    delivery_route: str
    channel: str
    source_fact_ref: Ref
    completion_fact_ref: Optional[Ref]
    payload_digest: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class RecordDeliveryAckCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    publication_identity: str
    expected_previous: Ref
    consumer_ref: Ref
    outcome: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class RepublishDeadLetterCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    publication_identity: str
    expected_previous: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class PublicationRecord:
    reference: Ref
    publication_identity: str
    publication_kind: str
    delivery_route: str
    channel: str
    source_fact_ref: Ref
    completion_fact_ref: Optional[Ref]
    payload_digest: str
    lineage: DataLineage
    state: str
    attempt_count: int
    last_consumer_ref: Optional[Ref]
    last_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class PublicationReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    entity: PublicationRecord
    publication: bytes
    historical: bool
    source_fact_mutated: bool = field(default=False, init=False)
    consumer_settled: bool = field(default=False, init=False)
    operation_authorized: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


def _command_valid(command) -> bool:
    if type(command) not in (
        PublishEventCommand,
        RecordDeliveryAckCommand,
        RepublishDeadLetterCommand,
    ):
        return False
    common = (
        owner_ref(command.reference, PUBLICATION_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, PUBLICATION_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.publication_identity)
        and command.reference.identity != command.publication_identity
        and _token(command.request)
        and _tick(command.issued_at)
    )
    if not common:
        return False
    if type(command) is PublishEventCommand:
        comp_ok = (
            (command.publication_kind == 'completion_publication'
             and _ref(command.completion_fact_ref)
             and command.completion_fact_ref.owner not in FORBIDDEN_SOURCE_OWNERS
             and command.delivery_route == 'dual_route_completion')
            or (command.publication_kind == 'domain_event'
                and command.completion_fact_ref is None
                and command.delivery_route == 'primary_outbox')
        )
        ok = (
            type(command.publication_kind) is str
            and command.publication_kind in PUBLICATION_KINDS
            and type(command.delivery_route) is str
            and command.delivery_route in DELIVERY_ROUTES
            and _token(command.channel)
            and _ref(command.source_fact_ref)
            and command.source_fact_ref.owner not in FORBIDDEN_SOURCE_OWNERS
            and _sha256_valid(command.payload_digest)
            and comp_ok
        )
    elif type(command) is RecordDeliveryAckCommand:
        ok = (
            owner_ref(command.expected_previous, PUBLICATION_OWNER)
            and command.expected_previous.identity == command.publication_identity
            and _ref(command.consumer_ref)
            and type(command.outcome) is str
            and command.outcome in DELIVERY_OUTCOMES
            and _token(command.reason)
        )
    else:
        ok = (
            owner_ref(command.expected_previous, PUBLICATION_OWNER)
            and command.expected_previous.identity == command.publication_identity
            and _token(command.reason)
        )
    return ok and command.reference.digest == content_digest(command, PUBLICATION_FORMAT)


def _encode_event(command, authorization: Ref) -> bytes:
    if type(command) is PublishEventCommand:
        kind = 'publish'
    elif type(command) is RecordDeliveryAckCommand:
        kind = 'delivery-ack'
    else:
        kind = 'republish'
    return canonical_json({
        'format': PUBLICATION_FORMAT,
        'kind': kind,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_event(raw: bytes):
    obj = json.loads(raw.decode('utf-8'))
    _require(type(obj) is dict and obj.get('format') == PUBLICATION_FORMAT, 'publication-record-content')
    kind = obj.get('kind')
    c = obj['command']
    authorization = decode_ref(obj['authorization'])
    if kind == 'publish':
        comp = c.get('completion_fact_ref')
        command = PublishEventCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            publication_identity=c['publication_identity'],
            publication_kind=c['publication_kind'],
            delivery_route=c['delivery_route'],
            channel=c['channel'],
            source_fact_ref=decode_ref(c['source_fact_ref']),
            completion_fact_ref=None if comp is None else decode_ref(comp),
            payload_digest=c['payload_digest'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    elif kind == 'delivery-ack':
        command = RecordDeliveryAckCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            publication_identity=c['publication_identity'],
            expected_previous=decode_ref(c['expected_previous']),
            consumer_ref=decode_ref(c['consumer_ref']),
            outcome=c['outcome'],
            reason=c['reason'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    elif kind == 'republish':
        command = RepublishDeadLetterCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            publication_identity=c['publication_identity'],
            expected_previous=decode_ref(c['expected_previous']),
            reason=c['reason'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    else:
        raise ValueError('publication-record-content')
    return command, authorization


def _external_input_refs(command, authorization: Ref):
    refs = [command.scope, command.authority, authorization]
    if type(command) is PublishEventCommand:
        refs.append(command.source_fact_ref)
        if command.completion_fact_ref is not None:
            refs.append(command.completion_fact_ref)
    elif type(command) is RecordDeliveryAckCommand:
        refs.extend((command.expected_previous, command.consumer_ref))
    else:
        refs.append(command.expected_previous)
    return refs


class PublicationStore:
    """Owner-local SQLite store for BP04 Publication Authority (B16 generic & completion publication)."""

    OWNER = PUBLICATION_OWNER
    FORMAT = PUBLICATION_FORMAT
    AUTH_CLASS = PUBLICATION_AUTH_CLASS

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False) -> None:
        _require(
            _ref(scope) and owner_ref(authority, PUBLICATION_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'publication-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = canonical_json({
            'format': PUBLICATION_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        })
        with open_b13_tx(self._uri, write=create, create=create, prefix='publication') as db:
            if create:
                init_b13_tables(db, self._binding, prefix='publication')
            self._history(db)

    def _check_scope(self, command) -> None:
        _require(
            _command_valid(command)
            and (command.scope, command.authority) == (self._scope, self._authority)
            and command.lineage == self._lineage,
            'publication-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, records: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'publication-time-regression')
        _require(command.reference.identity not in claimed_identities, 'publication-identity-claimed')
        if type(command) is PublishEventCommand:
            _require(
                command.publication_identity not in records
                and command.publication_identity not in claimed_identities,
                'publication-already-exists',
            )
            entity = seal_record(
                PublicationRecord(
                    reference=Ref(PUBLICATION_OWNER, command.publication_identity, '1', ''),
                    publication_identity=command.publication_identity,
                    publication_kind=command.publication_kind,
                    delivery_route=command.delivery_route,
                    channel=command.channel,
                    source_fact_ref=command.source_fact_ref,
                    completion_fact_ref=command.completion_fact_ref,
                    payload_digest=command.payload_digest,
                    lineage=command.lineage,
                    state='published',
                    attempt_count=1,
                    last_consumer_ref=None,
                    last_reason=None,
                    previous_ref=None,
                    source_command_ref=command.reference,
                ),
                PUBLICATION_FORMAT,
            )
            claimed_identities.update((command.reference.identity, command.publication_identity))
            kind = 'publication-published'
        elif type(command) is RecordDeliveryAckCommand:
            prev = records.get(command.publication_identity)
            _require(prev is not None and prev.reference == command.expected_previous, 'publication-stale-previous')
            _require(prev.state == 'published', 'publication-invalid-transition')
            entity = seal_record(
                PublicationRecord(
                    reference=Ref(PUBLICATION_OWNER, command.publication_identity, str(next_rev(prev.reference)), ''),
                    publication_identity=prev.publication_identity,
                    publication_kind=prev.publication_kind,
                    delivery_route=prev.delivery_route,
                    channel=prev.channel,
                    source_fact_ref=prev.source_fact_ref,
                    completion_fact_ref=prev.completion_fact_ref,
                    payload_digest=prev.payload_digest,
                    lineage=prev.lineage,
                    state=command.outcome,
                    attempt_count=prev.attempt_count,
                    last_consumer_ref=command.consumer_ref,
                    last_reason=command.reason,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                ),
                PUBLICATION_FORMAT,
            )
            claimed_identities.add(command.reference.identity)
            kind = 'publication-' + command.outcome
        else:
            prev = records.get(command.publication_identity)
            _require(prev is not None and prev.reference == command.expected_previous, 'publication-stale-previous')
            _require(prev.state == 'dead_lettered', 'publication-invalid-transition')
            entity = seal_record(
                PublicationRecord(
                    reference=Ref(PUBLICATION_OWNER, command.publication_identity, str(next_rev(prev.reference)), ''),
                    publication_identity=prev.publication_identity,
                    publication_kind=prev.publication_kind,
                    delivery_route=prev.delivery_route,
                    channel=prev.channel,
                    source_fact_ref=prev.source_fact_ref,
                    completion_fact_ref=prev.completion_fact_ref,
                    payload_digest=prev.payload_digest,
                    lineage=prev.lineage,
                    state='published',
                    attempt_count=prev.attempt_count + 1,
                    last_consumer_ref=prev.last_consumer_ref,
                    last_reason=command.reason,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                ),
                PUBLICATION_FORMAT,
            )
            claimed_identities.add(command.reference.identity)
            kind = 'publication-republished'

        records[command.publication_identity] = entity
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'publication-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(PUBLICATION_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': PUBLICATION_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'entity': asdict(entity.reference),
            'state': entity.state,
            'attempt_count': entity.attempt_count,
            'source_fact_mutated': False,
            'consumer_settled': False,
            'operation_authorized': False,
            'billing_settled': False,
        })
        return PublicationReceipt(event_ref, kind, command, authorization, entity, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='publication')
        records, receipts, claimed_identities = {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as exc:
                raise ValueError('publication-record-content') from exc
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'publication-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, records, claimed_identities, last_issued_at)
            _require(message == head.publication, 'publication-outbox-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            for ext in _external_input_refs(command, authorization):
                if ext.owner == PUBLICATION_OWNER and ext.identity != command.publication_identity:
                    history_inputs.add(ext.identity)
            history_refs.extend((*_references(command), authorization, head.reference, head.entity.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'publication-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'publication-store-head')
        return head, records, receipts, claimed_identities, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref,
                now: int, verify) -> PublicationReceipt:
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(selected == command, 'publication-command-selection')
        _require(lineage_ref == self._lineage.principal, 'publication-lineage-mismatch')
        _require(
            action_auth_valid(authorization, PUBLICATION_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'publication-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, PUBLICATION_AUTH_CLASS, authorization.issuer,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='publication-authorization-proof',
        )
        frames = (auth_frame,)
        with open_b13_tx(self._uri, write=True, create=False, prefix='publication') as db:
            _, records, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            existing = receipts.get(command.request)
            if existing is not None:
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'publication-request-conflict',
                )
                _require(
                    _frame_consistency_problem(
                        frames, (*history_refs, command, authorization, lineage_ref),
                        now=now, prefix='publication',
                    ) is None,
                    'publication-version-conflict',
                )
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'publication-history-count')
            _require(
                _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref),
                    now=now, prefix='publication',
                ) is None,
                'publication-version-conflict',
            )
            raw = _encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'publication-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, records, claimed_identities, last_issued_at)
            new_refs = [*history_refs, *_references(command), authorization.reference, receipt.reference, receipt.entity.reference]
            _require(_consistent_versions(new_refs), 'publication-version-conflict')
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'publication-commit-integrity')
            return receipt

    def publish_event(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                      now: int, verify) -> PublicationReceipt:
        _require(
            type(selected) is PublishEventCommand and type(observed) is PublishEventCommand,
            'publication-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=PUBLISH_EVENT_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def record_delivery_ack(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                            now: int, verify) -> PublicationReceipt:
        _require(
            type(selected) is RecordDeliveryAckCommand and type(observed) is RecordDeliveryAckCommand,
            'publication-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=DELIVERY_ACK_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def republish_after_dead_letter(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                                    now: int, verify) -> PublicationReceipt:
        _require(
            type(selected) is RepublishDeadLetterCommand and type(observed) is RepublishDeadLetterCommand,
            'publication-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=REPUBLISH_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                     now: int, verify) -> PublicationRecord:
        _require(owner_ref(expected, PUBLICATION_OWNER) and _ref(reader), 'publication-read-input')
        _require(lineage_ref == self._lineage.principal, 'publication-lineage-mismatch')
        verify_frame(
            frame, expected, 'publication-record-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_CURRENT_PURPOSE,
            verify=verify, reason='publication-read-proof',
        )
        with open_b13_tx(self._uri, write=False, create=False, prefix='publication') as db:
            _, records, _, _, history_refs, _ = self._history(db)
            current = records.get(expected.identity)
            _require(current is not None and current.reference == expected, 'publication-read-current')
            _require(
                _frame_consistency_problem(
                    (frame,), (*history_refs, *_access_records((frame,)), lineage_ref),
                    now=now, prefix='publication',
                ) is None,
                'publication-read-version-conflict',
            )
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                now: int, verify) -> PublicationReceipt:
        self._check_scope(command)
        _require(owner_ref(expected, PUBLICATION_OWNER) and _ref(reader), 'publication-recover-input')
        _require(lineage_ref == self._lineage.principal, 'publication-lineage-mismatch')
        verify_frame(
            frame, expected, 'publication-history-event', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=RECOVER_PURPOSE,
            verify=verify, reason='publication-recover-proof',
        )
        with open_b13_tx(self._uri, write=False, create=False, prefix='publication') as db:
            _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(
                receipt is not None and receipt.command == command and receipt.reference == expected,
                'publication-recover-missing',
            )
            _require(
                _frame_consistency_problem(
                    (frame,), (*history_refs, *_access_records((frame,)), lineage_ref),
                    now=now, prefix='publication',
                ) is None,
                'publication-recover-version-conflict',
            )
            return replace(receipt, historical=True)
