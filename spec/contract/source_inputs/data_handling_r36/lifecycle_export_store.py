"""Independent SQLite stores for BP03R2 Data Lifecycle and Export Governance authorities."""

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
from evidence_trust_r36.model import Ref, _ref, _token, _window
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from data_handling_r36.common import (
    BP03_AUTH_OWNER,
    DECISION_OUTCOMES,
    EXPORT_OWNER,
    HANDLING_OWNER,
    LIFECYCLE_OWNER,
    PRIVACY_OWNER,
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
    token_tuple_valid,
    verify_frame,
    window_active,
)
from data_handling_r36.handling_store import (
    DataHandlingDecision,
    PrivacyAccessDecision,
    handling_decision_valid,
    privacy_decision_valid,
)


LIFECYCLE_FORMAT = 'r36-bp03r2-data-lifecycle-store-v1'
EXPORT_FORMAT = 'r36-bp03r2-export-governance-store-v1'

LIFECYCLE_REGISTER_PURPOSE = 'data-lifecycle-retention-register'
LIFECYCLE_HOLD_PLACE_PURPOSE = 'data-lifecycle-hold-place'
LIFECYCLE_HOLD_RELEASE_PURPOSE = 'data-lifecycle-hold-release'
LIFECYCLE_DELETE_REQ_PURPOSE = 'data-lifecycle-deletion-request'
LIFECYCLE_DELETE_OUTCOME_PURPOSE = 'data-lifecycle-deletion-outcome'
LIFECYCLE_READ_PURPOSE = 'data-lifecycle-current-read'
LIFECYCLE_RECOVER_PURPOSE = 'data-lifecycle-history-read'

EXPORT_ISSUE_PURPOSE = 'export-governance-decision-issue'
EXPORT_REVOKE_PURPOSE = 'export-governance-decision-revoke'
EXPORT_COMPLETE_PURPOSE = 'export-governance-completion-record'
EXPORT_READ_PURPOSE = 'export-governance-current-read'
EXPORT_RECOVER_PURPOSE = 'export-governance-history-read'

DELETION_OUTCOMES = frozenset(('deleted', 'unresolved'))
EXPORT_COMPLETION_OUTCOMES = frozenset(('completed', 'unresolved'))


@dataclass(frozen=True)
class RegisterRetentionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    record_identity: str
    subject_ref: Ref
    retention_until: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class PlaceLegalHoldCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    record_identity: str
    hold_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class ReleaseLegalHoldCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    record_identity: str
    hold_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class RequestDeletionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    record_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class RecordDeletionOutcomeCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    record_identity: str
    proof_ref: Ref
    proof_sufficient: bool
    outcome: str
    request: str
    expected_previous: Ref
    issued_at: int


LIFECYCLE_STATES = frozenset(('active', 'deletion_pending', 'unresolved', 'deleted'))


@dataclass(frozen=True)
class DataLifecycleState:
    reference: Ref
    record_identity: str
    subject_ref: Ref
    lineage: DataLineage
    retention_until: int
    state: str
    legal_holds: tuple
    deletion_proof_ref: Optional[Ref]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def lifecycle_state_valid(record) -> bool:
    return (
        type(record) is DataLifecycleState
        and owner_ref(record.reference, LIFECYCLE_OWNER)
        and _token(record.record_identity)
        and record.reference.identity == record.record_identity
        and _ref(record.subject_ref)
        and lineage_valid(record.lineage)
        and _tick(record.retention_until)
        and type(record.state) is str
        and record.state in LIFECYCLE_STATES
        and token_tuple_valid(record.legal_holds, allow_empty=True)
        and (
            (record.state == 'deleted' and _ref(record.deletion_proof_ref)
             and record.deletion_proof_ref.owner != LIFECYCLE_OWNER and len(record.legal_holds) == 0)
            or (record.state != 'deleted' and record.deletion_proof_ref is None)
        )
        and (record.previous_ref is None or owner_ref(record.previous_ref, LIFECYCLE_OWNER))
        and owner_ref(record.source_command_ref, LIFECYCLE_OWNER)
        and record.reference.digest == content_digest(record, LIFECYCLE_FORMAT)
    )


@dataclass(frozen=True)
class LifecycleReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    lifecycle: DataLifecycleState
    publication: bytes
    historical: bool
    read_policy_issued: bool = field(default=False, init=False)
    oad_disposition_issued: bool = field(default=False, init=False)
    deletion_executed_locally: bool = field(default=False, init=False)
    export_transmitted_locally: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


def _lifecycle_command_valid(command) -> bool:
    if type(command) not in (
        RegisterRetentionCommand,
        PlaceLegalHoldCommand,
        ReleaseLegalHoldCommand,
        RequestDeletionCommand,
        RecordDeletionOutcomeCommand,
    ):
        return False
    common = (
        owner_ref(command.reference, LIFECYCLE_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, LIFECYCLE_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.record_identity)
        and _token(command.request)
        and _tick(command.issued_at)
        and command.reference.identity != command.record_identity
    )
    if not common:
        return False
    if type(command) is RegisterRetentionCommand:
        ok = _ref(command.subject_ref) and _tick(command.retention_until) and command.retention_until > command.issued_at
    elif type(command) in (PlaceLegalHoldCommand, ReleaseLegalHoldCommand):
        ok = (
            _token(command.hold_identity)
            and _token(command.reason)
            and owner_ref(command.expected_previous, LIFECYCLE_OWNER)
            and command.expected_previous.identity == command.record_identity
        )
    elif type(command) is RequestDeletionCommand:
        ok = (
            _token(command.reason)
            and owner_ref(command.expected_previous, LIFECYCLE_OWNER)
            and command.expected_previous.identity == command.record_identity
        )
    else:
        ok = (
            _ref(command.proof_ref)
            and command.proof_ref.owner != LIFECYCLE_OWNER
            and type(command.proof_sufficient) is bool
            and type(command.outcome) is str
            and command.outcome in DELETION_OUTCOMES
            and (command.outcome != 'deleted' or command.proof_sufficient is True)
            and (command.proof_sufficient is True or command.outcome == 'unresolved')
            and owner_ref(command.expected_previous, LIFECYCLE_OWNER)
            and command.expected_previous.identity == command.record_identity
        )
    return ok and command.reference.digest == content_digest(command, LIFECYCLE_FORMAT)


def _encode_lifecycle_event(command, authorization: Ref) -> bytes:
    return canonical_json({
        'format': LIFECYCLE_FORMAT,
        'kind': type(command).__name__,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_lifecycle_event(raw: bytes):
    doc = json.loads(raw.decode('ascii'))
    _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
             'lifecycle-record-content')
    _require(doc['format'] == LIFECYCLE_FORMAT, 'lifecycle-record-content')
    kind = doc['kind']
    cmd = dict(doc['command'])
    cmd['reference'] = decode_ref(cmd['reference'])
    cmd['scope'] = decode_ref(cmd['scope'])
    cmd['authority'] = decode_ref(cmd['authority'])
    cmd['lineage'] = decode_lineage(cmd['lineage'])
    if kind == 'RegisterRetentionCommand':
        cmd['subject_ref'] = decode_ref(cmd['subject_ref'])
        command = RegisterRetentionCommand(**cmd)
    elif kind == 'PlaceLegalHoldCommand':
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = PlaceLegalHoldCommand(**cmd)
    elif kind == 'ReleaseLegalHoldCommand':
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = ReleaseLegalHoldCommand(**cmd)
    elif kind == 'RequestDeletionCommand':
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = RequestDeletionCommand(**cmd)
    elif kind == 'RecordDeletionOutcomeCommand':
        cmd['proof_ref'] = decode_ref(cmd['proof_ref'])
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = RecordDeletionOutcomeCommand(**cmd)
    else:
        raise ValueError('lifecycle-record-kind')
    return command, decode_ref(doc['authorization'])


class DataLifecycleStore:
    """Authoritative local SQLite store for BP03R2 Data Lifecycle (retention, hold, deletion)."""

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False):
        _require(_ref(scope) and owner_ref(authority, LIFECYCLE_OWNER) and lineage_valid(lineage), 'lifecycle-store-init')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = sha256_digest(canonical_json({
            'format': LIFECYCLE_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        }))
        if create:
            with open_b13_tx(self._uri, write=True, create=True, prefix='lifecycle') as db:
                init_b13_tables(db, self._binding, prefix='lifecycle')
        else:
            with open_b13_tx(self._uri, prefix='lifecycle') as db:
                self._history(db)

    def _check_scope(self, command):
        _require(
            _lifecycle_command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            'lifecycle-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, records: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'lifecycle-time-regression')
        _require(command.reference.identity not in claimed_identities, 'lifecycle-identity-claimed')
        if type(command) is RegisterRetentionCommand:
            _require(
                command.record_identity not in records and command.record_identity not in claimed_identities,
                'lifecycle-identity-claimed',
            )
            lifecycle = seal_record(DataLifecycleState(
                reference=Ref(LIFECYCLE_OWNER, command.record_identity, '1', 'sha256:' + ('0' * 64)),
                record_identity=command.record_identity,
                subject_ref=command.subject_ref,
                lineage=command.lineage,
                retention_until=command.retention_until,
                state='active',
                legal_holds=(),
                deletion_proof_ref=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), LIFECYCLE_FORMAT)
            records[lifecycle.record_identity] = lifecycle
            claimed_identities.update((command.reference.identity, lifecycle.record_identity))
            kind = 'data-lifecycle-retention-registered'
        else:
            existing = records.get(command.record_identity)
            _require(existing is not None, 'lifecycle-unknown-record')
            _require(existing.reference == command.expected_previous, 'lifecycle-stale-head')
            _require(existing.state != 'deleted', 'lifecycle-deleted-immutable')
            if type(command) is PlaceLegalHoldCommand:
                _require(command.hold_identity not in existing.legal_holds, 'lifecycle-duplicate-hold')
                holds = tuple(sorted((*existing.legal_holds, command.hold_identity)))
                new_state = existing.state
                proof_ref = existing.deletion_proof_ref
                kind = 'data-lifecycle-hold-placed'
            elif type(command) is ReleaseLegalHoldCommand:
                _require(command.hold_identity in existing.legal_holds, 'lifecycle-unknown-hold')
                holds = tuple(h for h in existing.legal_holds if h != command.hold_identity)
                new_state = existing.state
                proof_ref = existing.deletion_proof_ref
                kind = 'data-lifecycle-hold-released'
            elif type(command) is RequestDeletionCommand:
                _require(len(existing.legal_holds) == 0, 'lifecycle-active-legal-hold')
                _require(existing.state == 'active', 'lifecycle-invalid-deletion-request')
                holds = existing.legal_holds
                new_state = 'deletion_pending'
                proof_ref = existing.deletion_proof_ref
                kind = 'data-lifecycle-deletion-requested'
            else:
                _require(len(existing.legal_holds) == 0, 'lifecycle-active-legal-hold')
                _require(existing.state in ('deletion_pending', 'unresolved'), 'lifecycle-deletion-not-pending')
                holds = existing.legal_holds
                new_state = command.outcome
                proof_ref = command.proof_ref if command.outcome == 'deleted' else None
                kind = 'data-lifecycle-deletion-outcome'
            lifecycle = seal_record(replace(
                existing,
                reference=Ref(
                    LIFECYCLE_OWNER,
                    existing.record_identity,
                    str(next_rev(existing.reference)),
                    'sha256:' + ('0' * 64),
                ),
                state=new_state,
                legal_holds=holds,
                deletion_proof_ref=proof_ref,
                previous_ref=existing.reference,
                source_command_ref=command.reference,
            ), LIFECYCLE_FORMAT)
            records[lifecycle.record_identity] = lifecycle
            claimed_identities.add(command.reference.identity)

        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'lifecycle-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(LIFECYCLE_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': LIFECYCLE_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'lifecycle': asdict(lifecycle.reference),
            'state': lifecycle.state,
            'legal_holds': list(lifecycle.legal_holds),
            'read_policy_issued': False,
            'oad_disposition_issued': False,
            'deletion_executed_locally': False,
            'export_transmitted_locally': False,
            'billing_settled': False,
        })
        return LifecycleReceipt(event_ref, kind, command, authorization, lifecycle, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='lifecycle')
        records, receipts, claimed_identities = {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_lifecycle_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('lifecycle-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_lifecycle_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'lifecycle-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, records, claimed_identities, last_issued_at)
            _require(message == head.publication, 'lifecycle-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = [command.scope, command.authority, authorization]
            if type(command) is RegisterRetentionCommand:
                in_refs.append(command.subject_ref)
            elif type(command) is RecordDeletionOutcomeCommand:
                in_refs.append(command.proof_ref)
            history_inputs.update(r.identity for r in in_refs if r.owner == LIFECYCLE_OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.lifecycle.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'lifecycle-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'lifecycle-store-head')
        return head, records, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(
            selected == observed and _tick(now) and command.issued_at == now
            and lineage_ref == self._lineage.principal,
            'lifecycle-command-selection',
        )
        _require(
            action_auth_valid(authorization, LIFECYCLE_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'lifecycle-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, 'data-lifecycle-authorization', authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='lifecycle-authorization-proof',
        )
        frames = (auth_frame,)
        with open_b13_tx(self._uri, write=True, prefix='lifecycle') as db:
            _, records, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'lifecycle-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref), now=now, prefix='lifecycle',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'lifecycle-history-count')
            raw = _encode_lifecycle_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'lifecycle-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, records, claimed_identities, last_issued_at)
            outputs = {command.reference.identity, receipt.reference.identity}
            if type(command) is RegisterRetentionCommand:
                outputs.add(command.record_identity)
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames),
            )))
            new_inputs = {r.identity for r in existing_refs if r.owner == LIFECYCLE_OWNER}
            if type(command) is RegisterRetentionCommand and command.subject_ref.owner == LIFECYCLE_OWNER:
                new_inputs.add(command.subject_ref.identity)
            _require(
                not outputs.intersection(new_inputs) and not claimed_identities.intersection(history_inputs | new_inputs),
                'lifecycle-output-identity-conflict',
            )
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.lifecycle.reference),
                now=now, prefix='lifecycle',
            )
            _require(problem is None, problem)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'lifecycle-commit-integrity')
            return receipt

    def register_retention(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RegisterRetentionCommand and type(selected) is RegisterRetentionCommand,
                 'lifecycle-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=LIFECYCLE_REGISTER_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def place_legal_hold(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is PlaceLegalHoldCommand and type(selected) is PlaceLegalHoldCommand,
                 'lifecycle-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=LIFECYCLE_HOLD_PLACE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def release_legal_hold(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is ReleaseLegalHoldCommand and type(selected) is ReleaseLegalHoldCommand,
                 'lifecycle-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=LIFECYCLE_HOLD_RELEASE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def request_deletion(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RequestDeletionCommand and type(selected) is RequestDeletionCommand,
                 'lifecycle-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=LIFECYCLE_DELETE_REQ_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def record_deletion_outcome(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RecordDeletionOutcomeCommand and type(selected) is RecordDeletionOutcomeCommand,
                 'lifecycle-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=LIFECYCLE_DELETE_OUTCOME_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> DataLifecycleState:
        _require(
            owner_ref(expected, LIFECYCLE_OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            'lifecycle-read-selection',
        )
        verify_frame(
            frame, expected, 'data-lifecycle-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=LIFECYCLE_READ_PURPOSE,
            verify=verify, reason='lifecycle-read-proof',
        )
        with open_b13_tx(self._uri, prefix='lifecycle') as db:
            _, records, _, _, _, history_refs, _ = self._history(db)
            current = records.get(expected.identity)
            _require(current is not None and current.reference == expected, 'lifecycle-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='lifecycle-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> LifecycleReceipt:
        self._check_scope(command)
        _require(
            owner_ref(expected, LIFECYCLE_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and lineage_ref == self._lineage.principal and _tick(now) and now >= command.issued_at,
            'lifecycle-recovery-selection',
        )
        verify_frame(
            frame, expected, 'data-lifecycle-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=LIFECYCLE_RECOVER_PURPOSE,
            verify=verify, reason='lifecycle-recovery-proof',
        )
        with open_b13_tx(self._uri, prefix='lifecycle') as db:
            _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'lifecycle-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='lifecycle-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)


# ---------------------------------------------------------------------------
# Independent BP03R2 Export Governance Authority Store
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IssueExportDecisionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    subject_ref: Ref
    purpose: str
    destination_ref: Ref
    handling_ref: Ref
    privacy_ref: Ref
    lifecycle_ref: Ref
    redaction_fields: tuple
    outcome: str
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeExportDecisionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class RecordExportCompletionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    proof_ref: Ref
    redaction_verified: bool
    proof_sufficient: bool
    outcome: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class ExportGovernanceDecision:
    reference: Ref
    decision_identity: str
    subject_ref: Ref
    purpose: str
    destination_ref: Ref
    handling_ref: Ref
    privacy_ref: Ref
    lifecycle_ref: Ref
    redaction_fields: tuple
    lineage: DataLineage
    outcome: str
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    export_completed: bool
    completion_outcome: Optional[str]
    completion_proof_ref: Optional[Ref]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def export_decision_valid(record) -> bool:
    return (
        type(record) is ExportGovernanceDecision
        and owner_ref(record.reference, EXPORT_OWNER)
        and _token(record.decision_identity)
        and record.reference.identity == record.decision_identity
        and _ref(record.subject_ref)
        and _token(record.purpose)
        and _ref(record.destination_ref)
        and owner_ref(record.handling_ref, HANDLING_OWNER)
        and owner_ref(record.privacy_ref, PRIVACY_OWNER)
        and owner_ref(record.lifecycle_ref, LIFECYCLE_OWNER)
        and token_tuple_valid(record.redaction_fields, allow_empty=True)
        and lineage_valid(record.lineage)
        and type(record.outcome) is str
        and record.outcome in DECISION_OUTCOMES
        and _window(record.valid_from, record.expires_at)
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and type(record.export_completed) is bool
        and (
            (record.export_completed is True and record.completion_outcome == 'completed'
             and _ref(record.completion_proof_ref) and record.completion_proof_ref.owner != EXPORT_OWNER)
            or (record.export_completed is False
                and record.completion_outcome in (None, 'unresolved')
                and record.completion_proof_ref is None)
        )
        and (record.previous_ref is None or owner_ref(record.previous_ref, EXPORT_OWNER))
        and owner_ref(record.source_command_ref, EXPORT_OWNER)
        and record.reference.digest == content_digest(record, EXPORT_FORMAT)
    )


@dataclass(frozen=True)
class ExportReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    decision: ExportGovernanceDecision
    publication: bytes
    historical: bool
    read_policy_issued: bool = field(default=False, init=False)
    oad_disposition_issued: bool = field(default=False, init=False)
    deletion_executed_locally: bool = field(default=False, init=False)
    export_transmitted_locally: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


def _export_command_valid(command) -> bool:
    if type(command) not in (
        IssueExportDecisionCommand,
        RevokeExportDecisionCommand,
        RecordExportCompletionCommand,
    ):
        return False
    common = (
        owner_ref(command.reference, EXPORT_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, EXPORT_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.decision_identity)
        and _token(command.request)
        and _tick(command.issued_at)
        and command.reference.identity != command.decision_identity
    )
    if not common:
        return False
    if type(command) is IssueExportDecisionCommand:
        ok = (
            _ref(command.subject_ref)
            and _token(command.purpose)
            and _ref(command.destination_ref)
            and owner_ref(command.handling_ref, HANDLING_OWNER)
            and owner_ref(command.privacy_ref, PRIVACY_OWNER)
            and owner_ref(command.lifecycle_ref, LIFECYCLE_OWNER)
            and token_tuple_valid(command.redaction_fields, allow_empty=True)
            and type(command.outcome) is str
            and command.outcome in DECISION_OUTCOMES
            and _window(command.valid_from, command.expires_at)
        )
    elif type(command) is RevokeExportDecisionCommand:
        ok = (
            _token(command.reason)
            and owner_ref(command.expected_previous, EXPORT_OWNER)
            and command.expected_previous.identity == command.decision_identity
        )
    else:
        ok = (
            _ref(command.proof_ref)
            and command.proof_ref.owner != EXPORT_OWNER
            and type(command.redaction_verified) is bool
            and type(command.proof_sufficient) is bool
            and type(command.outcome) is str
            and command.outcome in EXPORT_COMPLETION_OUTCOMES
            and (command.outcome != 'completed' or (command.proof_sufficient is True and command.redaction_verified is True))
            and ((command.proof_sufficient is True and command.redaction_verified is True) or command.outcome == 'unresolved')
            and owner_ref(command.expected_previous, EXPORT_OWNER)
            and command.expected_previous.identity == command.decision_identity
        )
    return ok and command.reference.digest == content_digest(command, EXPORT_FORMAT)


def _encode_export_event(command, authorization: Ref) -> bytes:
    return canonical_json({
        'format': EXPORT_FORMAT,
        'kind': type(command).__name__,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_export_event(raw: bytes):
    doc = json.loads(raw.decode('ascii'))
    _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
             'export-record-content')
    _require(doc['format'] == EXPORT_FORMAT, 'export-record-content')
    kind = doc['kind']
    cmd = dict(doc['command'])
    cmd['reference'] = decode_ref(cmd['reference'])
    cmd['scope'] = decode_ref(cmd['scope'])
    cmd['authority'] = decode_ref(cmd['authority'])
    cmd['lineage'] = decode_lineage(cmd['lineage'])
    if kind == 'IssueExportDecisionCommand':
        cmd['subject_ref'] = decode_ref(cmd['subject_ref'])
        cmd['destination_ref'] = decode_ref(cmd['destination_ref'])
        cmd['handling_ref'] = decode_ref(cmd['handling_ref'])
        cmd['privacy_ref'] = decode_ref(cmd['privacy_ref'])
        cmd['lifecycle_ref'] = decode_ref(cmd['lifecycle_ref'])
        cmd['redaction_fields'] = tuple(cmd['redaction_fields'])
        command = IssueExportDecisionCommand(**cmd)
    elif kind == 'RevokeExportDecisionCommand':
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = RevokeExportDecisionCommand(**cmd)
    elif kind == 'RecordExportCompletionCommand':
        cmd['proof_ref'] = decode_ref(cmd['proof_ref'])
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = RecordExportCompletionCommand(**cmd)
    else:
        raise ValueError('export-record-kind')
    return command, decode_ref(doc['authorization'])


class ExportGovernanceStore:
    """Authoritative local SQLite store for BP03R2 Export Governance decisions."""

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False):
        _require(_ref(scope) and owner_ref(authority, EXPORT_OWNER) and lineage_valid(lineage), 'export-store-init')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = sha256_digest(canonical_json({
            'format': EXPORT_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        }))
        if create:
            with open_b13_tx(self._uri, write=True, create=True, prefix='export') as db:
                init_b13_tables(db, self._binding, prefix='export')
        else:
            with open_b13_tx(self._uri, prefix='export') as db:
                self._history(db)

    def _check_scope(self, command):
        _require(
            _export_command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            'export-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, decisions: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'export-time-regression')
        _require(command.reference.identity not in claimed_identities, 'export-identity-claimed')
        if type(command) is IssueExportDecisionCommand:
            _require(
                command.decision_identity not in decisions and command.decision_identity not in claimed_identities,
                'export-identity-claimed',
            )
            decision = seal_record(ExportGovernanceDecision(
                reference=Ref(EXPORT_OWNER, command.decision_identity, '1', 'sha256:' + ('0' * 64)),
                decision_identity=command.decision_identity,
                subject_ref=command.subject_ref,
                purpose=command.purpose,
                destination_ref=command.destination_ref,
                handling_ref=command.handling_ref,
                privacy_ref=command.privacy_ref,
                lifecycle_ref=command.lifecycle_ref,
                redaction_fields=command.redaction_fields,
                lineage=command.lineage,
                outcome=command.outcome,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                export_completed=False,
                completion_outcome=None,
                completion_proof_ref=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), EXPORT_FORMAT)
            decisions[decision.decision_identity] = decision
            claimed_identities.update((command.reference.identity, decision.decision_identity))
            kind = 'export-governance-decision-issued'
        elif type(command) is RevokeExportDecisionCommand:
            existing = decisions.get(command.decision_identity)
            _require(existing is not None, 'export-unknown-decision')
            _require(existing.reference == command.expected_previous, 'export-stale-head')
            _require(not existing.revoked, 'export-already-revoked')
            _require(not existing.export_completed, 'export-already-completed')
            decision = seal_record(replace(
                existing,
                reference=Ref(
                    EXPORT_OWNER,
                    existing.decision_identity,
                    str(next_rev(existing.reference)),
                    'sha256:' + ('0' * 64),
                ),
                revoked=True,
                revocation_reason=command.reason,
                previous_ref=existing.reference,
                source_command_ref=command.reference,
            ), EXPORT_FORMAT)
            decisions[decision.decision_identity] = decision
            claimed_identities.add(command.reference.identity)
            kind = 'export-governance-decision-revoked'
        else:
            existing = decisions.get(command.decision_identity)
            _require(existing is not None, 'export-unknown-decision')
            _require(existing.reference == command.expected_previous, 'export-stale-head')
            _require(existing.outcome == 'permitted', 'export-not-permitted')
            _require(not existing.revoked, 'export-revoked')
            _require(not existing.export_completed, 'export-already-completed')
            _require(
                window_active(existing.valid_from, existing.expires_at, command.issued_at),
                'export-window-inactive',
            )
            completed = command.outcome == 'completed'
            proof_ref = command.proof_ref if completed else None
            decision = seal_record(replace(
                existing,
                reference=Ref(
                    EXPORT_OWNER,
                    existing.decision_identity,
                    str(next_rev(existing.reference)),
                    'sha256:' + ('0' * 64),
                ),
                export_completed=completed,
                completion_outcome=command.outcome,
                completion_proof_ref=proof_ref,
                previous_ref=existing.reference,
                source_command_ref=command.reference,
            ), EXPORT_FORMAT)
            decisions[decision.decision_identity] = decision
            claimed_identities.add(command.reference.identity)
            kind = 'export-governance-completion-recorded'

        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'export-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(EXPORT_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': EXPORT_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'decision': asdict(decision.reference),
            'outcome': decision.outcome,
            'revoked': decision.revoked,
            'export_completed': decision.export_completed,
            'completion_outcome': decision.completion_outcome,
            'read_policy_issued': False,
            'oad_disposition_issued': False,
            'deletion_executed_locally': False,
            'export_transmitted_locally': False,
            'billing_settled': False,
        })
        return ExportReceipt(event_ref, kind, command, authorization, decision, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='export')
        decisions, receipts, claimed_identities = {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_export_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('export-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_export_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'export-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, decisions, claimed_identities, last_issued_at)
            _require(message == head.publication, 'export-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = [command.scope, command.authority, authorization]
            if type(command) is IssueExportDecisionCommand:
                in_refs.extend((
                    command.subject_ref,
                    command.destination_ref,
                    command.handling_ref,
                    command.privacy_ref,
                    command.lifecycle_ref,
                ))
            elif type(command) is RecordExportCompletionCommand:
                in_refs.append(command.proof_ref)
            history_inputs.update(r.identity for r in in_refs if r.owner == EXPORT_OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.decision.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'export-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'export-store-head')
        return head, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify,
                extra_frames=(), extra_records=()):
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(
            selected == observed and _tick(now) and command.issued_at == now
            and lineage_ref == self._lineage.principal,
            'export-command-selection',
        )
        _require(
            action_auth_valid(authorization, EXPORT_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'export-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, 'export-governance-authorization', authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='export-authorization-proof',
        )
        frames = (auth_frame, *extra_frames)
        with open_b13_tx(self._uri, write=True, prefix='export') as db:
            _, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'export-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref, *extra_records),
                    now=now, prefix='export',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'export-history-count')
            raw = _encode_export_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'export-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, decisions, claimed_identities, last_issued_at)
            outputs = {command.reference.identity, receipt.reference.identity}
            if type(command) is IssueExportDecisionCommand:
                outputs.add(command.decision_identity)
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames), *extra_records,
            )))
            new_inputs = {r.identity for r in existing_refs if r.owner == EXPORT_OWNER}
            if type(command) is IssueExportDecisionCommand:
                for extra_ref in (command.subject_ref, command.destination_ref):
                    if extra_ref.owner == EXPORT_OWNER:
                        new_inputs.add(extra_ref.identity)
            _require(
                not outputs.intersection(new_inputs) and not claimed_identities.intersection(history_inputs | new_inputs),
                'export-output-identity-conflict',
            )
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.decision.reference),
                now=now, prefix='export',
            )
            _require(problem is None, problem)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'export-commit-integrity')
            return receipt

    def issue_decision(
        self,
        *,
        selected,
        observed,
        handling: DataHandlingDecision,
        handling_authority: Ref,
        handling_frame,
        privacy: PrivacyAccessDecision,
        privacy_authority: Ref,
        privacy_frame,
        lifecycle: DataLifecycleState,
        lifecycle_authority: Ref,
        lifecycle_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is IssueExportDecisionCommand and type(selected) is IssueExportDecisionCommand,
                 'export-command-selection')
        _require(
            handling_decision_valid(handling)
            and owner_ref(handling_authority, HANDLING_OWNER)
            and handling.reference == observed.handling_ref
            and handling.subject_ref == observed.subject_ref
            and handling.lineage == self._lineage,
            'export-handling-input',
        )
        _require(
            privacy_decision_valid(privacy)
            and owner_ref(privacy_authority, PRIVACY_OWNER)
            and privacy.reference == observed.privacy_ref
            and privacy.subject_ref == observed.subject_ref
            and privacy.purpose == observed.purpose
            and privacy.handling_ref == handling.reference
            and privacy.lineage == self._lineage,
            'export-privacy-input',
        )
        _require(
            lifecycle_state_valid(lifecycle)
            and owner_ref(lifecycle_authority, LIFECYCLE_OWNER)
            and lifecycle.reference == observed.lifecycle_ref
            and lifecycle.subject_ref == observed.subject_ref
            and lifecycle.lineage == self._lineage,
            'export-lifecycle-input',
        )
        verify_frame(
            handling_frame, handling.reference, 'data-handling-decision-current', handling_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=EXPORT_ISSUE_PURPOSE,
            verify=verify, reason='export-handling-proof',
        )
        verify_frame(
            privacy_frame, privacy.reference, 'privacy-access-decision-current', privacy_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=EXPORT_ISSUE_PURPOSE,
            verify=verify, reason='export-privacy-proof',
        )
        verify_frame(
            lifecycle_frame, lifecycle.reference, 'data-lifecycle-current', lifecycle_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=EXPORT_ISSUE_PURPOSE,
            verify=verify, reason='export-lifecycle-proof',
        )
        if observed.outcome == 'permitted':
            _require(
                handling.outcome == 'permitted'
                and not handling.revoked
                and observed.purpose in handling.allowed_purposes
                and window_active(handling.valid_from, handling.expires_at, now),
                'export-handling-blocks-permit',
            )
            _require(
                privacy.outcome == 'permitted'
                and not privacy.revoked
                and window_active(privacy.valid_from, privacy.expires_at, now),
                'export-privacy-blocks-permit',
            )
            _require(
                lifecycle.state == 'active' and len(lifecycle.legal_holds) == 0,
                'export-lifecycle-blocks-permit',
            )
            _require(
                set(handling.redaction_fields).issubset(set(observed.redaction_fields)),
                'export-redaction-weakened',
            )
            _require(
                observed.valid_from >= max(handling.valid_from, privacy.valid_from)
                and observed.expires_at <= min(handling.expires_at, privacy.expires_at)
                and window_active(observed.valid_from, observed.expires_at, now),
                'export-window-widened',
            )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=EXPORT_ISSUE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(handling_frame, privacy_frame, lifecycle_frame),
            extra_records=(handling, privacy, lifecycle),
        )

    def revoke_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeExportDecisionCommand and type(selected) is RevokeExportDecisionCommand,
                 'export-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=EXPORT_REVOKE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def record_completion(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RecordExportCompletionCommand and type(selected) is RecordExportCompletionCommand,
                 'export-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=EXPORT_COMPLETE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> ExportGovernanceDecision:
        _require(
            owner_ref(expected, EXPORT_OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            'export-read-selection',
        )
        verify_frame(
            frame, expected, 'export-governance-decision-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=EXPORT_READ_PURPOSE,
            verify=verify, reason='export-read-proof',
        )
        with open_b13_tx(self._uri, prefix='export') as db:
            _, decisions, _, _, _, history_refs, _ = self._history(db)
            current = decisions.get(expected.identity)
            _require(current is not None and current.reference == expected, 'export-read-current')
            _require(not current.revoked, 'export-read-revoked')
            _require(current.outcome == 'permitted', 'export-read-not-permitted')
            _require(window_active(current.valid_from, current.expires_at, now), 'export-read-window-inactive')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='export-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> ExportReceipt:
        self._check_scope(command)
        _require(
            owner_ref(expected, EXPORT_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and lineage_ref == self._lineage.principal and _tick(now) and now >= command.issued_at,
            'export-recovery-selection',
        )
        verify_frame(
            frame, expected, 'export-governance-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=EXPORT_RECOVER_PURPOSE,
            verify=verify, reason='export-recovery-proof',
        )
        with open_b13_tx(self._uri, prefix='export') as db:
            _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'export-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='export-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
