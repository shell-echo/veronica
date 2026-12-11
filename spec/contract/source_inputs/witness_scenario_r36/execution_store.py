"""BP05 Witness Execution Authority independent SQLite store (B19 witness_applicability_v1 & witness_execution_v1).

Zero circular dependencies (imports only stdlib, shared_store_r36, and evidence_trust_r36).
Zero bare SQLite BEGIN; zero cross-owner joint writes; immutable negative maturity flags.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import verify_current
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import (
    canonical_json,
    init_event_outbox_tables,
    load_event_outbox_rows,
    open_uri_transaction,
    sha256_digest,
)


WITNESS_EXECUTION_OWNER = 'BP05 Witness Execution Authority'
BP03_AUTH_OWNER = 'BP03 Authorization Authority'
LINEAGE_OWNER = 'BP01 Lineage Authority'
WITNESS_EXECUTION_FORMAT = 'r36-bp05-witness-execution-store-v1'
WITNESS_AUTH_CLASS = 'witness-execution-authorization'

APPLICABILITY_PURPOSE = 'bp05-witness-record-applicability'
OPEN_EXECUTION_PURPOSE = 'bp05-witness-open-execution'
SETTLE_EXECUTION_PURPOSE = 'bp05-witness-settle-execution'
READ_CURRENT_PURPOSE = 'bp05-witness-current-read'
RECOVER_PURPOSE = 'bp05-witness-history-read'

APPLICABILITY_DECISIONS = frozenset(('applicable', 'not_applicable', 'unresolved'))
EXECUTION_OUTCOMES = frozenset(('passed', 'failed', 'inconclusive'))
FORBIDDEN_ALIASES = frozenset(('latest', 'head', 'current', '*'))

MAX_EVENTS = 128
MAX_RECORD = 32768


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _tick(value) -> bool:
    return type(value) is int and 0 <= value <= 10**12


def _window(valid_from, expires_at) -> bool:
    return _tick(valid_from) and _tick(expires_at) and valid_from < expires_at


def _owner_ref(value, owner: str) -> bool:
    return _ref(value) and value.owner == owner


def _no_alias_ref(value) -> bool:
    return (
        _ref(value)
        and value.identity.lower() not in FORBIDDEN_ALIASES
        and value.revision.lower() not in FORBIDDEN_ALIASES
    )


def _content_digest(record) -> str:
    payload = asdict(record)
    payload['reference']['digest'] = ''
    return sha256_digest(canonical_json({'format': WITNESS_EXECUTION_FORMAT, 'record': payload}))


def _seal(record):
    return replace(record, reference=replace(record.reference, digest=_content_digest(record)))


def _decode_ref(obj) -> Ref:
    _require(type(obj) is dict and set(obj.keys()) == {'owner', 'identity', 'revision', 'digest'}, 'witness-record-content')
    out = Ref(obj['owner'], obj['identity'], obj['revision'], obj['digest'])
    _require(_ref(out), 'witness-record-content')
    return out


def _next_rev(reference: Ref) -> int:
    _require(type(reference.revision) is str and reference.revision.isdigit(), 'witness-revision-invalid')
    return int(reference.revision) + 1


@dataclass(frozen=True)
class WitnessLineage:
    business_application: Ref
    client_application: Ref
    tenant: Ref
    principal: Ref


def _lineage_valid(lineage) -> bool:
    return type(lineage) is WitnessLineage and all(
        _owner_ref(item, LINEAGE_OWNER)
        for item in (
            lineage.business_application,
            lineage.client_application,
            lineage.tenant,
            lineage.principal,
        )
    )


def _decode_lineage(obj) -> WitnessLineage:
    _require(
        type(obj) is dict
        and set(obj.keys()) == {'business_application', 'client_application', 'tenant', 'principal'},
        'witness-record-content',
    )
    out = WitnessLineage(
        _decode_ref(obj['business_application']),
        _decode_ref(obj['client_application']),
        _decode_ref(obj['tenant']),
        _decode_ref(obj['principal']),
    )
    _require(_lineage_valid(out), 'witness-record-content')
    return out


@dataclass(frozen=True)
class WitnessActionAuthorization:
    reference: Ref
    issuer: Ref
    command: Ref
    lineage: WitnessLineage
    observed_at: int
    expires_at: int
    outcome: str


def _auth_valid(auth) -> bool:
    return (
        type(auth) is WitnessActionAuthorization
        and _owner_ref(auth.reference, BP03_AUTH_OWNER)
        and _owner_ref(auth.issuer, BP03_AUTH_OWNER)
        and _ref(auth.command)
        and _lineage_valid(auth.lineage)
        and _window(auth.observed_at, auth.expires_at)
        and auth.outcome == 'allowed'
        and auth.reference.digest == _content_digest(auth)
    )


@dataclass(frozen=True)
class RecordWitnessApplicabilityCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: WitnessLineage
    execution_identity: str
    scenario_ref: Ref
    target_ref: Ref
    decision: str
    valid_from: int
    expires_at: int
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class OpenWitnessExecutionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: WitnessLineage
    execution_identity: str
    expected_previous: Ref
    scenario_ref: Ref
    branch_ref: Ref
    phase_cycle_detected: bool
    request: str
    issued_at: int


@dataclass(frozen=True)
class SettleWitnessExecutionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: WitnessLineage
    execution_identity: str
    expected_previous: Ref
    outcome: str
    evidence_bundle_ref: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class WitnessExecutionRecord:
    reference: Ref
    execution_identity: str
    scenario_ref: Ref
    target_ref: Ref
    lineage: WitnessLineage
    applicability_decision: str
    applicability_valid_from: int
    applicability_expires_at: int
    state: str
    branch_ref: Optional[Ref]
    evidence_bundle_ref: Optional[Ref]
    last_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class WitnessExecutionReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    entity: WitnessExecutionRecord
    publication: bytes
    historical: bool
    formal_gate_passed: bool = field(default=False, init=False)
    kernel_frozen: bool = field(default=False, init=False)
    scenario_mutated: bool = field(default=False, init=False)
    production_approved: bool = field(default=False, init=False)


def _command_valid(command) -> bool:
    if type(command) not in (
        RecordWitnessApplicabilityCommand,
        OpenWitnessExecutionCommand,
        SettleWitnessExecutionCommand,
    ):
        return False
    common = (
        _owner_ref(command.reference, WITNESS_EXECUTION_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and _owner_ref(command.authority, WITNESS_EXECUTION_OWNER)
        and _lineage_valid(command.lineage)
        and _token(command.execution_identity)
        and command.reference.identity != command.execution_identity
        and _token(command.request)
        and _tick(command.issued_at)
    )
    if not common:
        return False
    if type(command) is RecordWitnessApplicabilityCommand:
        ok = (
            _no_alias_ref(command.scenario_ref)
            and _no_alias_ref(command.target_ref)
            and type(command.decision) is str
            and command.decision in APPLICABILITY_DECISIONS
            and _window(command.valid_from, command.expires_at)
            and _token(command.reason)
        )
    elif type(command) is OpenWitnessExecutionCommand:
        ok = (
            _owner_ref(command.expected_previous, WITNESS_EXECUTION_OWNER)
            and command.expected_previous.identity == command.execution_identity
            and _no_alias_ref(command.scenario_ref)
            and _no_alias_ref(command.branch_ref)
            and type(command.phase_cycle_detected) is bool
        )
    else:
        ok = (
            _owner_ref(command.expected_previous, WITNESS_EXECUTION_OWNER)
            and command.expected_previous.identity == command.execution_identity
            and type(command.outcome) is str
            and command.outcome in EXECUTION_OUTCOMES
            and _no_alias_ref(command.evidence_bundle_ref)
            and _token(command.reason)
        )
    return ok and command.reference.digest == _content_digest(command)


def _encode_event(command, authorization: Ref) -> bytes:
    if type(command) is RecordWitnessApplicabilityCommand:
        kind = 'applicability'
    elif type(command) is OpenWitnessExecutionCommand:
        kind = 'open-execution'
    else:
        kind = 'settle-execution'
    return canonical_json({
        'format': WITNESS_EXECUTION_FORMAT,
        'kind': kind,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_event(raw: bytes):
    obj = json.loads(raw.decode('utf-8'))
    _require(type(obj) is dict and obj.get('format') == WITNESS_EXECUTION_FORMAT, 'witness-record-content')
    kind = obj.get('kind')
    c = obj['command']
    authorization = _decode_ref(obj['authorization'])
    if kind == 'applicability':
        command = RecordWitnessApplicabilityCommand(
            reference=_decode_ref(c['reference']),
            scope=_decode_ref(c['scope']),
            authority=_decode_ref(c['authority']),
            lineage=_decode_lineage(c['lineage']),
            execution_identity=c['execution_identity'],
            scenario_ref=_decode_ref(c['scenario_ref']),
            target_ref=_decode_ref(c['target_ref']),
            decision=c['decision'],
            valid_from=c['valid_from'],
            expires_at=c['expires_at'],
            reason=c['reason'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    elif kind == 'open-execution':
        command = OpenWitnessExecutionCommand(
            reference=_decode_ref(c['reference']),
            scope=_decode_ref(c['scope']),
            authority=_decode_ref(c['authority']),
            lineage=_decode_lineage(c['lineage']),
            execution_identity=c['execution_identity'],
            expected_previous=_decode_ref(c['expected_previous']),
            scenario_ref=_decode_ref(c['scenario_ref']),
            branch_ref=_decode_ref(c['branch_ref']),
            phase_cycle_detected=c['phase_cycle_detected'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    elif kind == 'settle-execution':
        command = SettleWitnessExecutionCommand(
            reference=_decode_ref(c['reference']),
            scope=_decode_ref(c['scope']),
            authority=_decode_ref(c['authority']),
            lineage=_decode_lineage(c['lineage']),
            execution_identity=c['execution_identity'],
            expected_previous=_decode_ref(c['expected_previous']),
            outcome=c['outcome'],
            evidence_bundle_ref=_decode_ref(c['evidence_bundle_ref']),
            reason=c['reason'],
            request=c['request'],
            issued_at=c['issued_at'],
        )
    else:
        raise ValueError('witness-record-content')
    return command, authorization


def _verify_frame(
    frame,
    artifact: Ref,
    artifact_class: str,
    issuer: Ref,
    *,
    policy: Ref,
    subject: Ref,
    execution: Ref,
    reader: Ref,
    lineage: Ref,
    now: int,
    purpose: str,
    verify,
    reason: str,
) -> None:
    _require(type(frame) is VerificationFrame and callable(verify), reason)
    ev = frame.observed_evidence
    req = frame.request
    _require(
        ev.artifact == artifact
        and ev.artifact_class == artifact_class
        and ev.issuer == issuer
        and ev.definition == policy
        and ev.subject == subject
        and ev.execution == execution
        and ev.scope == purpose
        and req.reader == reader
        and req.lineage == lineage
        and req.purpose == purpose,
        reason,
    )
    res = verify_current(
        frame.store,
        frame.policy,
        frame.selected_evidence,
        frame.observed_evidence,
        frame.cut,
        frame.tag,
        request=frame.request,
        expected_handling=frame.selected_handling,
        handling=frame.handling,
        expected_authorization=frame.selected_authorization,
        authorization=frame.authorization,
        now=now,
        verify=verify,
    )
    _require(res.state == 'revalidated', res.reason)


class WitnessExecutionStore:
    """Owner-local SQLite store for BP05 Witness Execution Authority (B19 applicability & execution)."""

    OWNER = WITNESS_EXECUTION_OWNER
    FORMAT = WITNESS_EXECUTION_FORMAT
    AUTH_CLASS = WITNESS_AUTH_CLASS

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: WitnessLineage, create: bool = False) -> None:
        _require(
            _ref(scope) and _owner_ref(authority, WITNESS_EXECUTION_OWNER)
            and _lineage_valid(lineage) and type(create) is bool,
            'witness-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = canonical_json({
            'format': WITNESS_EXECUTION_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        })
        with open_uri_transaction(
            self._uri, write=create, create=create,
            isolation_reason='witness-store-isolation',
            durability_reason='witness-store-durability',
            set_synchronous=True, read_commit=True,
        ) as db:
            if create:
                init_event_outbox_tables(db, self._binding, not_empty_reason='witness-store-not-empty')
            self._history(db)

    def _check_scope(self, command) -> None:
        _require(
            _command_valid(command)
            and (command.scope, command.authority) == (self._scope, self._authority)
            and command.lineage == self._lineage,
            'witness-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, records: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'witness-time-regression')
        _require(command.reference.identity not in claimed_identities, 'witness-identity-claimed')
        if type(command) is RecordWitnessApplicabilityCommand:
            _require(
                command.execution_identity not in records
                and command.execution_identity not in claimed_identities,
                'witness-already-exists',
            )
            entity = _seal(
                WitnessExecutionRecord(
                    reference=Ref(WITNESS_EXECUTION_OWNER, command.execution_identity, '1', ''),
                    execution_identity=command.execution_identity,
                    scenario_ref=command.scenario_ref,
                    target_ref=command.target_ref,
                    lineage=command.lineage,
                    applicability_decision=command.decision,
                    applicability_valid_from=command.valid_from,
                    applicability_expires_at=command.expires_at,
                    state='applicability_' + command.decision,
                    branch_ref=None,
                    evidence_bundle_ref=None,
                    last_reason=command.reason,
                    previous_ref=None,
                    source_command_ref=command.reference,
                ),
            )
            claimed_identities.update((command.reference.identity, command.execution_identity))
            kind = 'witness-applicability-recorded'
        elif type(command) is OpenWitnessExecutionCommand:
            prev = records.get(command.execution_identity)
            _require(prev is not None and prev.reference == command.expected_previous, 'witness-stale-previous')
            _require(prev.state == 'applicability_applicable', 'witness-applicability-blocks-execution')
            _require(prev.scenario_ref == command.scenario_ref, 'witness-scenario-mismatch')
            _require(
                prev.applicability_valid_from <= command.issued_at < prev.applicability_expires_at,
                'witness-applicability-expired',
            )
            _require(command.phase_cycle_detected is False, 'witness-phase-cycle-forbidden')
            entity = _seal(
                WitnessExecutionRecord(
                    reference=Ref(WITNESS_EXECUTION_OWNER, command.execution_identity, str(_next_rev(prev.reference)), ''),
                    execution_identity=prev.execution_identity,
                    scenario_ref=prev.scenario_ref,
                    target_ref=prev.target_ref,
                    lineage=prev.lineage,
                    applicability_decision=prev.applicability_decision,
                    applicability_valid_from=prev.applicability_valid_from,
                    applicability_expires_at=prev.applicability_expires_at,
                    state='running',
                    branch_ref=command.branch_ref,
                    evidence_bundle_ref=None,
                    last_reason=prev.last_reason,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                ),
            )
            claimed_identities.add(command.reference.identity)
            kind = 'witness-execution-opened'
        else:
            prev = records.get(command.execution_identity)
            _require(prev is not None and prev.reference == command.expected_previous, 'witness-stale-previous')
            _require(prev.state == 'running', 'witness-invalid-transition')
            entity = _seal(
                WitnessExecutionRecord(
                    reference=Ref(WITNESS_EXECUTION_OWNER, command.execution_identity, str(_next_rev(prev.reference)), ''),
                    execution_identity=prev.execution_identity,
                    scenario_ref=prev.scenario_ref,
                    target_ref=prev.target_ref,
                    lineage=prev.lineage,
                    applicability_decision=prev.applicability_decision,
                    applicability_valid_from=prev.applicability_valid_from,
                    applicability_expires_at=prev.applicability_expires_at,
                    state=command.outcome,
                    branch_ref=prev.branch_ref,
                    evidence_bundle_ref=command.evidence_bundle_ref,
                    last_reason=command.reason,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                ),
            )
            claimed_identities.add(command.reference.identity)
            kind = 'witness-execution-' + command.outcome

        records[command.execution_identity] = entity
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'witness-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(WITNESS_EXECUTION_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': WITNESS_EXECUTION_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'entity': asdict(entity.reference),
            'state': entity.state,
            'formal_gate_passed': False,
            'kernel_frozen': False,
            'scenario_mutated': False,
            'production_approved': False,
        })
        return WitnessExecutionReceipt(event_ref, kind, command, authorization, entity, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_event_outbox_rows(
            db, self._binding, max_record=MAX_RECORD, max_events=MAX_EVENTS,
            tables_reason='witness-store-tables', binding_reason='witness-store-binding',
            record_size_reason='witness-record-size', history_count_reason='witness-history-count',
        )
        records, receipts, claimed_identities = {}, {}, set()
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as exc:
                raise ValueError('witness-record-content') from exc
            self._check_scope(command)
            _require(
                _owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'witness-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, records, claimed_identities, last_issued_at)
            _require(message == head.publication, 'witness-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'witness-store-head')
        return head, records, receipts, claimed_identities, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref,
                now: int, verify) -> WitnessExecutionReceipt:
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(selected == command, 'witness-command-selection')
        _require(lineage_ref == self._lineage.principal, 'witness-lineage-mismatch')
        _require(
            _tick(now)
            and _auth_valid(authorization)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'witness-authorization',
        )
        _verify_frame(
            auth_frame, authorization.reference, WITNESS_AUTH_CLASS, authorization.issuer,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='witness-authorization-proof',
        )
        with open_uri_transaction(
            self._uri, write=True, create=False,
            isolation_reason='witness-store-isolation',
            durability_reason='witness-store-durability',
            set_synchronous=True, read_commit=True,
        ) as db:
            _, records, receipts, claimed_identities, last_issued_at = self._history(db)
            existing = receipts.get(command.request)
            if existing is not None:
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'witness-request-conflict',
                )
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'witness-history-count')
            raw = _encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'witness-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, records, claimed_identities, last_issued_at)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'witness-commit-integrity')
            return receipt

    def record_applicability(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                             now: int, verify) -> WitnessExecutionReceipt:
        _require(
            type(selected) is RecordWitnessApplicabilityCommand and type(observed) is RecordWitnessApplicabilityCommand,
            'witness-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=APPLICABILITY_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def open_execution(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                       now: int, verify) -> WitnessExecutionReceipt:
        _require(
            type(selected) is OpenWitnessExecutionCommand and type(observed) is OpenWitnessExecutionCommand,
            'witness-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=OPEN_EXECUTION_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def settle_execution(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                         now: int, verify) -> WitnessExecutionReceipt:
        _require(
            type(selected) is SettleWitnessExecutionCommand and type(observed) is SettleWitnessExecutionCommand,
            'witness-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=SETTLE_EXECUTION_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                     now: int, verify) -> WitnessExecutionRecord:
        _require(_owner_ref(expected, WITNESS_EXECUTION_OWNER) and _ref(reader), 'witness-read-input')
        _require(lineage_ref == self._lineage.principal, 'witness-lineage-mismatch')
        _verify_frame(
            frame, expected, 'witness-execution-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_CURRENT_PURPOSE,
            verify=verify, reason='witness-read-proof',
        )
        with open_uri_transaction(
            self._uri, write=False, create=False,
            isolation_reason='witness-store-isolation',
            durability_reason='witness-store-durability',
            set_synchronous=True, read_commit=True,
        ) as db:
            _, records, _, _, _ = self._history(db)
            current = records.get(expected.identity)
            _require(current is not None and current.reference == expected, 'witness-read-current')
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                now: int, verify) -> WitnessExecutionReceipt:
        self._check_scope(command)
        _require(_owner_ref(expected, WITNESS_EXECUTION_OWNER) and _ref(reader), 'witness-recover-input')
        _require(lineage_ref == self._lineage.principal, 'witness-lineage-mismatch')
        _verify_frame(
            frame, expected, 'witness-history-event', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=RECOVER_PURPOSE,
            verify=verify, reason='witness-recover-proof',
        )
        with open_uri_transaction(
            self._uri, write=False, create=False,
            isolation_reason='witness-store-isolation',
            durability_reason='witness-store-durability',
            set_synchronous=True, read_commit=True,
        ) as db:
            _, _, receipts, _, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(
                receipt is not None and receipt.command == command and receipt.reference == expected,
                'witness-recover-missing',
            )
            return replace(receipt, historical=True)
