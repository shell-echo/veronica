"""BP02 Formal Admission Authority independent SQLite store and zero-writer consumption guards.

Covers B08 `formal_admission_v1`, `formal_admission_consumption_v1`, `formal_lifecycle_consumption_v1`,
and `formal_activation_set_consumption_v1`. Zero bare SQLite BEGIN; zero cross-owner joint writes;
immutable negative maturity flags (never freezes kernel or approves production).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Iterable, Optional, Tuple

from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick, _window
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


FORMAL_ADMISSION_OWNER = 'BP02 Formal Admission Authority'
KERNEL_FREEZE_OWNER = 'BP05 Kernel Freeze Authority'
GATE_OWNER = 'BP05 Gate Authority'
FORMAL_ADMISSION_FORMAT = 'r36-bp02-formal-admission-store-v1'
FORMAL_ADMISSION_AUTH_CLASS = 'formal-admission-authorization'

ISSUE_ADMISSION_PURPOSE = 'bp02-formal-admission-issue'
TRANSITION_LIFECYCLE_PURPOSE = 'bp02-formal-lifecycle-transition'
READ_CURRENT_PURPOSE = 'bp02-formal-admission-current-read'
RECOVER_PURPOSE = 'bp02-formal-admission-history-read'

ADMISSION_OUTCOMES = frozenset(('admitted', 'rejected', 'unresolved'))
LIFECYCLE_TRANSITIONS = {
    'admitted': frozenset(('active', 'revoked')),
    'active': frozenset(('deprecated', 'revoked')),
    'deprecated': frozenset(('revoked',)),
}
ALL_STATES = frozenset(('admitted', 'rejected', 'unresolved', 'active', 'deprecated', 'revoked'))


def _ref_tuple_valid(refs, *, forbidden_identity: Optional[str] = None) -> bool:
    if type(refs) is not tuple:
        return False
    seen = set()
    for item in refs:
        if not _ref(item):
            return False
        if forbidden_identity is not None and item.identity == forbidden_identity:
            return False
        if item.identity in seen:
            return False
        seen.add(item.identity)
    return True


@dataclass(frozen=True)
class IssueFormalAdmissionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    admission_identity: str
    module_ref: Ref
    kernel_freeze_ref: Ref
    gate_decision_ref: Ref
    dependency_refs: Tuple[Ref, ...]
    outcome: str
    valid_from: int
    expires_at: int
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class TransitionFormalLifecycleCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    admission_identity: str
    expected_previous: Ref
    target_state: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class FormalAdmissionRecord:
    reference: Ref
    admission_identity: str
    module_ref: Ref
    kernel_freeze_ref: Ref
    gate_decision_ref: Ref
    dependency_refs: Tuple[Ref, ...]
    lineage: DataLineage
    outcome: str
    state: str
    valid_from: int
    expires_at: int
    last_reason: str
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class FormalAdmissionReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    entity: FormalAdmissionRecord
    publication: bytes
    historical: bool
    kernel_frozen_by_store: bool = field(default=False, init=False)
    formal_gate_executed: bool = field(default=False, init=False)
    production_approved: bool = field(default=False, init=False)
    public_extension_targets_created: bool = field(default=False, init=False)


def formal_admission_record_valid(record) -> bool:
    return (
        type(record) is FormalAdmissionRecord
        and owner_ref(record.reference, FORMAL_ADMISSION_OWNER)
        and _token(record.admission_identity)
        and record.reference.identity == record.admission_identity
        and _ref(record.module_ref)
        and owner_ref(record.kernel_freeze_ref, KERNEL_FREEZE_OWNER)
        and owner_ref(record.gate_decision_ref, GATE_OWNER)
        and _ref_tuple_valid(record.dependency_refs, forbidden_identity=record.module_ref.identity)
        and lineage_valid(record.lineage)
        and type(record.outcome) is str
        and record.outcome in ADMISSION_OUTCOMES
        and type(record.state) is str
        and record.state in ALL_STATES
        and (
            (record.outcome == 'admitted' and record.state in ('admitted', 'active', 'deprecated', 'revoked'))
            or (record.outcome in ('rejected', 'unresolved') and record.state == record.outcome and record.previous_ref is None)
        )
        and _window(record.valid_from, record.expires_at)
        and _token(record.last_reason)
        and (record.previous_ref is None or owner_ref(record.previous_ref, FORMAL_ADMISSION_OWNER))
        and owner_ref(record.source_command_ref, FORMAL_ADMISSION_OWNER)
        and record.reference.digest == content_digest(record, FORMAL_ADMISSION_FORMAT)
    )


def _command_valid(command) -> bool:
    if type(command) not in (IssueFormalAdmissionCommand, TransitionFormalLifecycleCommand):
        return False
    common = (
        owner_ref(command.reference, FORMAL_ADMISSION_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, FORMAL_ADMISSION_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.admission_identity)
        and command.reference.identity != command.admission_identity
        and _token(command.reason)
        and _token(command.request)
        and _tick(command.issued_at)
    )
    if not common:
        return False
    if type(command) is IssueFormalAdmissionCommand:
        ok = (
            _ref(command.module_ref)
            and owner_ref(command.kernel_freeze_ref, KERNEL_FREEZE_OWNER)
            and owner_ref(command.gate_decision_ref, GATE_OWNER)
            and _ref_tuple_valid(command.dependency_refs, forbidden_identity=command.module_ref.identity)
            and type(command.outcome) is str
            and command.outcome in ADMISSION_OUTCOMES
            and _window(command.valid_from, command.expires_at)
        )
    else:
        ok = (
            owner_ref(command.expected_previous, FORMAL_ADMISSION_OWNER)
            and command.expected_previous.identity == command.admission_identity
            and type(command.target_state) is str
            and command.target_state in ('active', 'deprecated', 'revoked')
        )
    return ok and command.reference.digest == content_digest(command, FORMAL_ADMISSION_FORMAT)


def _encode_event(command, authorization: Ref) -> bytes:
    kind = 'issue' if type(command) is IssueFormalAdmissionCommand else 'transition'
    return canonical_json({
        'format': FORMAL_ADMISSION_FORMAT,
        'kind': kind,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_event(raw: bytes):
    obj = json.loads(raw.decode('utf-8'))
    _require(type(obj) is dict and obj.get('format') == FORMAL_ADMISSION_FORMAT, 'formal-admission-record-content')
    kind = obj.get('kind')
    c = obj['command']
    authorization = decode_ref(obj['authorization'])
    if kind == 'issue':
        deps = c.get('dependency_refs')
        _require(type(deps) is list, 'formal-admission-record-content')
        command = IssueFormalAdmissionCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            admission_identity=c['admission_identity'],
            module_ref=decode_ref(c['module_ref']),
            kernel_freeze_ref=decode_ref(c['kernel_freeze_ref']),
            gate_decision_ref=decode_ref(c['gate_decision_ref']),
            dependency_refs=tuple(decode_ref(item) for item in deps),
            outcome=c['outcome'],
            valid_from=c['valid_from'],
            expires_at=c['expires_at'],
            reason=c['reason'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    elif kind == 'transition':
        command = TransitionFormalLifecycleCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            admission_identity=c['admission_identity'],
            expected_previous=decode_ref(c['expected_previous']),
            target_state=c['target_state'],
            reason=c['reason'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    else:
        raise ValueError('formal-admission-record-content')
    return command, authorization


def _external_input_refs(command, authorization: Ref):
    refs = [command.scope, command.authority, authorization]
    if type(command) is IssueFormalAdmissionCommand:
        refs.extend((command.module_ref, command.kernel_freeze_ref, command.gate_decision_ref, *command.dependency_refs))
    else:
        refs.append(command.expected_previous)
    return refs


# ---------------------------------------------------------------------------
# Zero-writer consumption guards (B08 formal_*_consumption_v1)
# ---------------------------------------------------------------------------
def verify_formal_admission_consumption(
    record: FormalAdmissionRecord,
    *,
    expected_module_ref: Ref,
    expected_freeze_ref: Ref,
    lineage: DataLineage,
    now: int,
) -> dict:
    """Zero-writer guard for `formal_admission_consumption_v1`."""
    _require(_tick(now) and _ref(expected_module_ref) and owner_ref(expected_freeze_ref, KERNEL_FREEZE_OWNER)
             and lineage_valid(lineage), 'formal-admission-consume-input')
    _require(formal_admission_record_valid(record), 'formal-admission-record-invalid')
    _require(record.lineage == lineage, 'formal-admission-lineage-mismatch')
    _require(record.module_ref == expected_module_ref, 'formal-admission-module-mismatch')
    _require(record.kernel_freeze_ref == expected_freeze_ref, 'formal-admission-freeze-mismatch')
    _require(record.outcome == 'admitted', 'formal-admission-not-admitted')
    _require(record.state in ('admitted', 'active', 'deprecated'), 'formal-admission-revoked')
    _require(window_active(record.valid_from, record.expires_at, now), 'formal-admission-window-inactive')
    return {
        'admitted': True,
        'admission_ref': record.reference,
        'module_ref': record.module_ref,
        'kernel_freeze_ref': record.kernel_freeze_ref,
        'state': record.state,
        'authoritative_writer_created': False,
    }


def verify_formal_lifecycle_consumption(
    record: FormalAdmissionRecord,
    *,
    required_states: Tuple[str, ...] = ('active',),
    lineage: DataLineage,
    now: int,
) -> dict:
    """Zero-writer guard for `formal_lifecycle_consumption_v1`."""
    _require(
        _tick(now) and lineage_valid(lineage)
        and type(required_states) is tuple and len(required_states) > 0
        and all(type(s) is str and s in ALL_STATES for s in required_states),
        'formal-lifecycle-consume-input',
    )
    _require(formal_admission_record_valid(record), 'formal-lifecycle-record-invalid')
    _require(record.lineage == lineage, 'formal-lifecycle-lineage-mismatch')
    _require(record.outcome == 'admitted', 'formal-lifecycle-not-admitted')
    _require(window_active(record.valid_from, record.expires_at, now), 'formal-lifecycle-window-inactive')
    _require(record.state in required_states, 'formal-lifecycle-state-blocked')
    return {
        'consumable': True,
        'admission_ref': record.reference,
        'state': record.state,
        'authoritative_writer_created': False,
    }


def verify_formal_activation_set_consumption(
    records: Iterable[FormalAdmissionRecord],
    *,
    lineage: DataLineage,
    now: int,
) -> dict:
    """Zero-writer guard for `formal_activation_set_consumption_v1` (closed, single-freeze, acyclic active set)."""
    rec_tuple = tuple(records)
    _require(_tick(now) and lineage_valid(lineage) and len(rec_tuple) > 0, 'formal-activation-set-empty')

    by_module_id = {}
    freeze_ref = None
    for rec in rec_tuple:
        verify_formal_lifecycle_consumption(rec, required_states=('active',), lineage=lineage, now=now)
        mod_id = rec.module_ref.identity
        _require(mod_id not in by_module_id, 'formal-activation-set-duplicate-module')
        if freeze_ref is None:
            freeze_ref = rec.kernel_freeze_ref
        else:
            _require(rec.kernel_freeze_ref == freeze_ref, 'formal-activation-set-freeze-mismatch')
        by_module_id[mod_id] = rec

    # Verify dependency closure (exact Ref match inside activation set)
    adj = {}
    for mod_id, rec in by_module_id.items():
        deps = []
        for dep in rec.dependency_refs:
            target = by_module_id.get(dep.identity)
            _require(target is not None and target.module_ref == dep, 'formal-activation-set-missing-dependency')
            deps.append(dep.identity)
        adj[mod_id] = tuple(deps)

    # Directed cycle detection (3-color DFS)
    color = {}
    for start in sorted(adj.keys()):
        if color.get(start, 0) != 0:
            continue
        stack = [(start, 0)]
        color[start] = 1
        while stack:
            node, idx = stack[-1]
            neighbors = adj[node]
            if idx < len(neighbors):
                stack[-1] = (node, idx + 1)
                nxt = neighbors[idx]
                c = color.get(nxt, 0)
                if c == 1:
                    raise ValueError('formal-activation-set-cycle')
                if c == 0:
                    color[nxt] = 1
                    stack.append((nxt, 0))
            else:
                color[node] = 2
                stack.pop()

    return {
        'activation_set_valid': True,
        'module_count': len(by_module_id),
        'kernel_freeze_ref': freeze_ref,
        'module_identities': tuple(sorted(by_module_id.keys())),
        'authoritative_writer_created': False,
    }


class FormalAdmissionStore:
    """Owner-local SQLite store for BP02 Formal Admission Authority (B08 formal_admission_v1)."""

    OWNER = FORMAL_ADMISSION_OWNER
    FORMAT = FORMAL_ADMISSION_FORMAT
    AUTH_CLASS = FORMAL_ADMISSION_AUTH_CLASS

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False) -> None:
        _require(
            _ref(scope) and owner_ref(authority, FORMAL_ADMISSION_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'formal-admission-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = canonical_json({
            'format': FORMAL_ADMISSION_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        })
        with open_b13_tx(self._uri, write=create, create=create, prefix='formal-admission') as db:
            if create:
                init_b13_tables(db, self._binding, prefix='formal-admission')
            self._history(db)

    def _check_scope(self, command) -> None:
        _require(
            _command_valid(command)
            and (command.scope, command.authority) == (self._scope, self._authority)
            and command.lineage == self._lineage,
            'formal-admission-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, records: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'formal-admission-time-regression')
        _require(command.reference.identity not in claimed_identities, 'formal-admission-identity-claimed')
        if type(command) is IssueFormalAdmissionCommand:
            _require(
                command.admission_identity not in records
                and command.admission_identity not in claimed_identities,
                'formal-admission-already-exists',
            )
            entity = seal_record(
                FormalAdmissionRecord(
                    reference=Ref(FORMAL_ADMISSION_OWNER, command.admission_identity, '1', ''),
                    admission_identity=command.admission_identity,
                    module_ref=command.module_ref,
                    kernel_freeze_ref=command.kernel_freeze_ref,
                    gate_decision_ref=command.gate_decision_ref,
                    dependency_refs=command.dependency_refs,
                    lineage=command.lineage,
                    outcome=command.outcome,
                    state=command.outcome,
                    valid_from=command.valid_from,
                    expires_at=command.expires_at,
                    last_reason=command.reason,
                    previous_ref=None,
                    source_command_ref=command.reference,
                ),
                FORMAL_ADMISSION_FORMAT,
            )
            claimed_identities.update((command.reference.identity, command.admission_identity))
            kind = 'formal-admission-' + command.outcome
        else:
            prev = records.get(command.admission_identity)
            _require(prev is not None and prev.reference == command.expected_previous, 'formal-admission-stale-previous')
            allowed_next = LIFECYCLE_TRANSITIONS.get(prev.state, frozenset())
            _require(command.target_state in allowed_next, 'formal-admission-invalid-transition')
            entity = seal_record(
                FormalAdmissionRecord(
                    reference=Ref(FORMAL_ADMISSION_OWNER, command.admission_identity, str(next_rev(prev.reference)), ''),
                    admission_identity=prev.admission_identity,
                    module_ref=prev.module_ref,
                    kernel_freeze_ref=prev.kernel_freeze_ref,
                    gate_decision_ref=prev.gate_decision_ref,
                    dependency_refs=prev.dependency_refs,
                    lineage=prev.lineage,
                    outcome=prev.outcome,
                    state=command.target_state,
                    valid_from=prev.valid_from,
                    expires_at=prev.expires_at,
                    last_reason=command.reason,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                ),
                FORMAL_ADMISSION_FORMAT,
            )
            claimed_identities.add(command.reference.identity)
            kind = 'formal-lifecycle-' + command.target_state

        records[command.admission_identity] = entity
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'formal-admission-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(FORMAL_ADMISSION_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': FORMAL_ADMISSION_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'entity': asdict(entity.reference),
            'state': entity.state,
            'kernel_frozen_by_store': False,
            'formal_gate_executed': False,
            'production_approved': False,
            'public_extension_targets_created': False,
        })
        return FormalAdmissionReceipt(event_ref, kind, command, authorization, entity, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='formal-admission')
        records, receipts, claimed_identities = {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as exc:
                raise ValueError('formal-admission-record-content') from exc
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'formal-admission-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, records, claimed_identities, last_issued_at)
            _require(message == head.publication, 'formal-admission-outbox-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            for ext in _external_input_refs(command, authorization):
                if ext.owner == FORMAL_ADMISSION_OWNER and ext.identity != command.admission_identity:
                    history_inputs.add(ext.identity)
            history_refs.extend((*_references(command), authorization, head.reference, head.entity.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'formal-admission-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'formal-admission-store-head')
        return head, records, receipts, claimed_identities, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref,
                now: int, verify) -> FormalAdmissionReceipt:
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(selected == command, 'formal-admission-command-selection')
        _require(lineage_ref == self._lineage.principal, 'formal-admission-lineage-mismatch')
        _require(
            _tick(now)
            and action_auth_valid(authorization, FORMAL_ADMISSION_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'formal-admission-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, FORMAL_ADMISSION_AUTH_CLASS, authorization.issuer,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='formal-admission-authorization-proof',
        )
        frames = (auth_frame,)
        with open_b13_tx(self._uri, write=True, create=False, prefix='formal-admission') as db:
            _, records, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            existing = receipts.get(command.request)
            if existing is not None:
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'formal-admission-request-conflict',
                )
                _require(
                    _frame_consistency_problem(
                        frames, (*history_refs, command, authorization, lineage_ref),
                        now=now, prefix='formal-admission',
                    ) is None,
                    'formal-admission-version-conflict',
                )
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'formal-admission-history-count')
            _require(
                _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref),
                    now=now, prefix='formal-admission',
                ) is None,
                'formal-admission-version-conflict',
            )
            raw = _encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'formal-admission-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, records, claimed_identities, last_issued_at)
            new_refs = [*history_refs, *_references(command), authorization.reference, receipt.reference, receipt.entity.reference]
            _require(_consistent_versions(new_refs), 'formal-admission-version-conflict')
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'formal-admission-commit-integrity')
            return receipt

    def issue_formal_admission(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                               now: int, verify) -> FormalAdmissionReceipt:
        _require(
            type(selected) is IssueFormalAdmissionCommand and type(observed) is IssueFormalAdmissionCommand,
            'formal-admission-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=ISSUE_ADMISSION_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def transition_formal_lifecycle(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                                    now: int, verify) -> FormalAdmissionReceipt:
        _require(
            type(selected) is TransitionFormalLifecycleCommand and type(observed) is TransitionFormalLifecycleCommand,
            'formal-admission-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=TRANSITION_LIFECYCLE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                     now: int, verify) -> FormalAdmissionRecord:
        _require(owner_ref(expected, FORMAL_ADMISSION_OWNER) and _ref(reader) and _tick(now), 'formal-admission-read-input')
        _require(lineage_ref == self._lineage.principal, 'formal-admission-lineage-mismatch')
        verify_frame(
            frame, expected, 'formal-admission-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_CURRENT_PURPOSE,
            verify=verify, reason='formal-admission-read-proof',
        )
        with open_b13_tx(self._uri, write=False, create=False, prefix='formal-admission') as db:
            _, records, _, _, history_refs, _ = self._history(db)
            current = records.get(expected.identity)
            _require(current is not None and current.reference == expected, 'formal-admission-read-current')
            _require(
                _frame_consistency_problem(
                    (frame,), (*history_refs, *_access_records((frame,)), lineage_ref),
                    now=now, prefix='formal-admission',
                ) is None,
                'formal-admission-read-version-conflict',
            )
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                now: int, verify) -> FormalAdmissionReceipt:
        self._check_scope(command)
        _require(owner_ref(expected, FORMAL_ADMISSION_OWNER) and _ref(reader) and _tick(now), 'formal-admission-recover-input')
        _require(lineage_ref == self._lineage.principal, 'formal-admission-lineage-mismatch')
        verify_frame(
            frame, expected, 'formal-admission-history-event', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=RECOVER_PURPOSE,
            verify=verify, reason='formal-admission-recover-proof',
        )
        with open_b13_tx(self._uri, write=False, create=False, prefix='formal-admission') as db:
            _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(
                receipt is not None and receipt.command == command and receipt.reference == expected,
                'formal-admission-recover-missing',
            )
            _require(
                _frame_consistency_problem(
                    (frame,), (*history_refs, *_access_records((frame,)), lineage_ref),
                    now=now, prefix='formal-admission',
                ) is None,
                'formal-admission-recover-version-conflict',
            )
            return replace(receipt, historical=True)
