"""BP04 Capacity Authority independent SQLite store (admit / attach / renew / revoke-or-expire / release)."""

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
    window_active,
)
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


CAPACITY_OWNER = 'BP04 Capacity Authority'
CAPACITY_STORE_FORMAT = 'r36-bp04-capacity-reservation-store-v1'

RESERVATION_STATES = frozenset(('admitted', 'attached', 'denied', 'revoked', 'expired', 'released'))
ACTIVE_STATES = frozenset(('admitted', 'attached'))
RELEASABLE_STATES = frozenset(('admitted', 'attached', 'revoked', 'expired'))
TERMINAL_STATES = frozenset(('denied', 'released'))


@dataclass(frozen=True)
class CapacityStoreReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    lease_issued: bool = field(default=False, init=False)
    fencing_token_issued: bool = field(default=False, init=False)
    budget_settled: bool = field(default=False, init=False)
    provider_executed: bool = field(default=False, init=False)


@dataclass(frozen=True)
class CapacityReservationRecord:
    reference: Ref
    reservation_identity: str
    bucket_id: str
    bucket_limit: int
    requested_units: int
    held_units: int
    state: str
    execution_ref: Optional[Ref]
    release_cut_ref: Optional[Ref]
    status_reason: Optional[str]
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def capacity_reservation_valid(record) -> bool:
    if type(record) is not CapacityReservationRecord or not owner_ref(record.reference, CAPACITY_OWNER):
        return False
    if not (
        type(record.bucket_limit) is int and 1 <= record.bucket_limit <= 1_000_000
        and type(record.requested_units) is int and 1 <= record.requested_units <= 1_000_000
        and type(record.held_units) is int and 0 <= record.held_units <= record.bucket_limit
    ):
        return False
    if record.state not in RESERVATION_STATES:
        return False
    if record.reference.revision == '1':
        if not (record.previous_ref is None and record.state in ('admitted', 'denied')):
            return False
    else:
        if not (
            owner_ref(record.previous_ref, CAPACITY_OWNER)
            and record.previous_ref.identity == record.reservation_identity
        ):
            return False
    if record.state in ('denied', 'released'):
        held_ok = record.held_units == 0
    else:
        # admitted, attached, revoked, expired all retain held_units until protected release_cut_ref!
        held_ok = record.held_units == record.requested_units
    if record.state == 'attached':
        exec_ok = _ref(record.execution_ref) and record.execution_ref.owner != CAPACITY_OWNER
    elif record.state in ('revoked', 'expired', 'released'):
        exec_ok = record.execution_ref is None or (
            _ref(record.execution_ref) and record.execution_ref.owner != CAPACITY_OWNER
        )
    else:
        exec_ok = record.execution_ref is None
    if record.state == 'released':
        rel_ok = _ref(record.release_cut_ref) and record.release_cut_ref.owner != CAPACITY_OWNER
    else:
        rel_ok = record.release_cut_ref is None
    reason_ok = (
        (record.state in ('denied', 'revoked', 'expired') and _token(record.status_reason))
        or (record.state in ('admitted', 'attached', 'released') and record.status_reason is None)
    )
    return (
        held_ok
        and exec_ok
        and rel_ok
        and reason_ok
        and record.reference.identity == record.reservation_identity
        and _token(record.reservation_identity)
        and _token(record.bucket_id)
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, CAPACITY_STORE_FORMAT)
    )


@dataclass(frozen=True)
class AdmitCapacityCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    reservation_identity: str
    bucket_id: str
    bucket_limit: int
    requested_units: int
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class AttachCapacityCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    reservation_identity: str
    expected_previous: Ref
    execution_ref: Ref
    issued_at: int


@dataclass(frozen=True)
class RenewCapacityCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    reservation_identity: str
    expected_previous: Ref
    new_expires_at: int
    issued_at: int


@dataclass(frozen=True)
class RevokeOrExpireCapacityCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    reservation_identity: str
    expected_previous: Ref
    target_state: str
    reason: str
    issued_at: int


@dataclass(frozen=True)
class ReleaseCapacityCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    reservation_identity: str
    expected_previous: Ref
    release_cut_ref: Ref
    issued_at: int


class CapacityReservationStore:
    OWNER = CAPACITY_OWNER
    FORMAT = CAPACITY_STORE_FORMAT
    PREFIX = 'capacity-reservation'
    AUTH_CLASS = 'bp04-capacity-reservation-authorization'
    READ_PURPOSE = 'bp04-capacity-reservation-current-read'
    RECOVER_PURPOSE = 'bp04-capacity-reservation-recover'

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False):
        _require(_ref(scope) and owner_ref(authority, self.OWNER) and lineage_valid(lineage),
                 self.PREFIX + '-store-init')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = sha256_digest(canonical_json({
            'format': self.FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        }))
        if create:
            with open_b13_tx(self._uri, write=True, create=True, prefix=self.PREFIX) as db:
                init_b13_tables(db, self._binding, prefix=self.PREFIX)
        else:
            with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
                self._history(db)

    def _command_valid(self, command) -> bool:
        if type(command) is AdmitCapacityCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.reservation_identity)
                and _token(command.bucket_id)
                and type(command.bucket_limit) is int
                and 1 <= command.bucket_limit <= 1_000_000
                and type(command.requested_units) is int
                and 1 <= command.requested_units <= 1_000_000
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is AttachCapacityCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.reservation_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.reservation_identity
                and _ref(command.execution_ref)
                and command.execution_ref.owner != self.OWNER
                and _tick(command.issued_at)
            )
        if type(command) is RenewCapacityCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.reservation_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.reservation_identity
                and _tick(command.new_expires_at)
                and _tick(command.issued_at)
                and command.new_expires_at > command.issued_at
            )
        if type(command) is RevokeOrExpireCapacityCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.reservation_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.reservation_identity
                and command.target_state in ('revoked', 'expired')
                and _token(command.reason)
                and _tick(command.issued_at)
            )
        if type(command) is ReleaseCapacityCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.reservation_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.reservation_identity
                and _ref(command.release_cut_ref)
                and command.release_cut_ref.owner != self.OWNER
                and _tick(command.issued_at)
            )
        return False

    def _encode_event(self, command, authorization: Ref) -> bytes:
        return canonical_json({
            'format': self.FORMAT,
            'kind': type(command).__name__,
            'command': asdict(command),
            'authorization': asdict(authorization),
        })

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == self.FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'AdmitCapacityCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'reservation_identity', 'bucket_id', 'bucket_limit',
                    'requested_units', 'valid_from', 'expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return AdmitCapacityCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['reservation_identity'], cmd['bucket_id'], cmd['bucket_limit'],
                cmd['requested_units'], cmd['valid_from'], cmd['expires_at'], cmd['issued_at'],
            ), authorization
        if kind == 'AttachCapacityCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'reservation_identity', 'expected_previous', 'execution_ref', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return AttachCapacityCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['reservation_identity'], decode_ref(cmd['expected_previous']),
                decode_ref(cmd['execution_ref']), cmd['issued_at'],
            ), authorization
        if kind == 'RenewCapacityCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'reservation_identity', 'expected_previous', 'new_expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RenewCapacityCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['reservation_identity'], decode_ref(cmd['expected_previous']),
                cmd['new_expires_at'], cmd['issued_at'],
            ), authorization
        if kind == 'RevokeOrExpireCapacityCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'reservation_identity', 'expected_previous', 'target_state', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RevokeOrExpireCapacityCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['reservation_identity'], decode_ref(cmd['expected_previous']),
                cmd['target_state'], cmd['reason'], cmd['issued_at'],
            ), authorization
        if kind == 'ReleaseCapacityCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'reservation_identity', 'expected_previous', 'release_cut_ref', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return ReleaseCapacityCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['reservation_identity'], decode_ref(cmd['expected_previous']),
                decode_ref(cmd['release_cut_ref']), cmd['issued_at'],
            ), authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _check_scope(self, command):
        _require(
            self._command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            self.PREFIX + '-command-scope',
        )

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is AttachCapacityCommand:
            return (command.reference, command.execution_ref, authorization)
        if type(command) is ReleaseCapacityCommand:
            return (command.reference, command.release_cut_ref, authorization)
        return (command.reference, authorization)

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, entity,
                      claimed_identities: set) -> CapacityStoreReceipt:
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': 'reservation',
            'entity': asdict(entity.reference),
            'lease_issued': False,
            'fencing_token_issued': False,
            'budget_settled': False,
            'provider_executed': False,
        })
        return CapacityStoreReceipt(
            event_ref, kind, command, authorization, 'reservation', entity, publication, False
        )

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict,
                    bucket_limits: dict, bucket_used: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['reservation']
        if type(command) is AdmitCapacityCommand:
            _require(command.reservation_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.reservation_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            existing_limit = bucket_limits.get(command.bucket_id)
            if existing_limit is not None:
                _require(existing_limit == command.bucket_limit, self.PREFIX + '-bucket-limit-mismatch')
            else:
                bucket_limits[command.bucket_id] = command.bucket_limit
                bucket_used[command.bucket_id] = 0
            used = bucket_used[command.bucket_id]
            if used + command.requested_units <= command.bucket_limit:
                new_state, held, reason = 'admitted', command.requested_units, None
                bucket_used[command.bucket_id] = used + command.requested_units
            else:
                new_state, held, reason = 'denied', 0, 'bucket-capacity-exhausted'
            draft = CapacityReservationRecord(
                reference=Ref(self.OWNER, command.reservation_identity, '1', 'sha256:' + ('0' * 64)),
                reservation_identity=command.reservation_identity,
                bucket_id=command.bucket_id,
                bucket_limit=command.bucket_limit,
                requested_units=command.requested_units,
                held_units=held,
                state=new_state,
                execution_ref=None,
                release_cut_ref=None,
                status_reason=reason,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(capacity_reservation_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.reservation_identity)
            bucket[command.reservation_identity] = record
            return self._make_receipt(command, authorization, raw, 'admit_capacity', record, claimed_identities)

        prev = bucket.get(command.reservation_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')

        if type(command) is AttachCapacityCommand:
            _require(prev.state == 'admitted', self.PREFIX + '-not-attachable')
            _require(window_active(prev.valid_from, prev.expires_at, command.issued_at), self.PREFIX + '-expired')
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.reservation_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                state='attached',
                execution_ref=command.execution_ref,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(capacity_reservation_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.reservation_identity] = record
            return self._make_receipt(command, authorization, raw, 'attach_capacity', record, claimed_identities)

        if type(command) is RenewCapacityCommand:
            _require(prev.state in ACTIVE_STATES, self.PREFIX + '-not-renewable')
            _require(window_active(prev.valid_from, prev.expires_at, command.issued_at), self.PREFIX + '-expired')
            _require(command.new_expires_at > prev.expires_at, self.PREFIX + '-renew-not-extending')
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.reservation_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                expires_at=command.new_expires_at,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(capacity_reservation_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.reservation_identity] = record
            return self._make_receipt(command, authorization, raw, 'renew_capacity', record, claimed_identities)

        if type(command) is RevokeOrExpireCapacityCommand:
            _require(prev.state in ACTIVE_STATES, self.PREFIX + '-not-active')
            if command.target_state == 'expired':
                _require(command.issued_at >= prev.expires_at, self.PREFIX + '-not-yet-expired')
            # Retain held_units in bucket until protected release_cut_ref!
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.reservation_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                state=command.target_state,
                status_reason=command.reason,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(capacity_reservation_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.reservation_identity] = record
            return self._make_receipt(command, authorization, raw, 'revoke_or_expire_capacity', record, claimed_identities)

        # ReleaseCapacityCommand
        _require(prev.state in RELEASABLE_STATES, self.PREFIX + '-not-releasable')
        bucket_used[prev.bucket_id] -= prev.held_units
        _require(bucket_used[prev.bucket_id] >= 0, self.PREFIX + '-bucket-underflow')
        draft = replace(
            prev,
            reference=Ref(self.OWNER, prev.reservation_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            held_units=0,
            state='released',
            release_cut_ref=command.release_cut_ref,
            status_reason=None,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, self.FORMAT)
        _require(capacity_reservation_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.reservation_identity] = record
        return self._make_receipt(command, authorization, raw, 'release_capacity', record, claimed_identities)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        state = {'reservation': {}}
        bucket_limits, bucket_used = {}, {}
        receipts, claimed_identities = {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = self._decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError(self.PREFIX + '-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == self._encode_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                self.PREFIX + '-record-integrity',
            )
            head = self._apply_step(
                command, authorization, raw, state, bucket_limits, bucket_used, claimed_identities, last_issued_at
            )
            _require(message == head.publication, self.PREFIX + '-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = self._external_input_refs(command, authorization)
            history_inputs.update(r.identity for r in in_refs if r.owner == self.OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.entity.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            self.PREFIX + '-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None),
                 self.PREFIX + '-store-head')
        return head, state, bucket_limits, bucket_used, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(
            selected == observed and _tick(now) and command.issued_at == now
            and lineage_ref == self._lineage.principal,
            self.PREFIX + '-command-selection',
        )
        _require(
            action_auth_valid(authorization, self.FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            self.PREFIX + '-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, self.AUTH_CLASS, authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason=self.PREFIX + '-authorization-proof',
        )
        frames = (auth_frame,)
        with open_b13_tx(self._uri, write=True, prefix=self.PREFIX) as db:
            (_, state, bucket_limits, bucket_used, receipts, claimed_identities,
             history_inputs, history_refs, last_issued_at) = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    self.PREFIX + '-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref), now=now, prefix=self.PREFIX,
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, self.PREFIX + '-history-count')
            raw = self._encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, self.PREFIX + '-record-size')
            receipt = self._apply_step(
                command, authorization.reference, raw, state, bucket_limits, bucket_used,
                claimed_identities, last_issued_at,
            )
            outputs = {receipt.reference.identity, receipt.entity.reference.identity}
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames),
            )))
            new_inputs = {r.identity for r in existing_refs if r.owner == self.OWNER}
            for ext_ref in self._external_input_refs(command, authorization.reference):
                if ext_ref.owner == self.OWNER:
                    new_inputs.add(ext_ref.identity)
            _require(
                not outputs.intersection(new_inputs) and not claimed_identities.intersection(history_inputs | new_inputs),
                self.PREFIX + '-output-identity-conflict',
            )
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.entity.reference),
                now=now, prefix=self.PREFIX,
            )
            _require(problem is None, problem)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, _, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, self.PREFIX + '-commit-integrity')
            return receipt

    def admit(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is AdmitCapacityCommand and type(observed) is AdmitCapacityCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-capacity-admit', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def attach(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is AttachCapacityCommand and type(observed) is AttachCapacityCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-capacity-attach', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def renew(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is RenewCapacityCommand and type(observed) is RenewCapacityCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-capacity-renew', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_or_expire(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is RevokeOrExpireCapacityCommand and type(observed) is RevokeOrExpireCapacityCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-capacity-revoke-or-expire', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def release(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is ReleaseCapacityCommand and type(observed) is ReleaseCapacityCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-capacity-release', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-reservation', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, state, _, _, _, _, _, history_refs, _ = self._history(db)
            current = state['reservation'].get(expected.identity)
            _require(current is not None and current.reference == expected, self.PREFIX + '-read-current')
            _require(current.state in ACTIVE_STATES, self.PREFIX + '-not-active')
            _require(window_active(current.valid_from, current.expires_at, now), self.PREFIX + '-expired')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix=self.PREFIX + '-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        self._check_scope(command)
        _require(
            owner_ref(expected, self.OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and lineage_ref == self._lineage.principal and _tick(now) and now >= command.issued_at,
            self.PREFIX + '-recovery-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.RECOVER_PURPOSE,
            verify=verify, reason=self.PREFIX + '-recovery-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, _, _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     self.PREFIX + '-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix=self.PREFIX + '-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
