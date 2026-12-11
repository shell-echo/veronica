"""BP03 Authorization Authority local SQLite store for r36 WorkOrder Admission Decisions."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from capability_grant_r36.grant_store import (
    COMMERCIAL_PROJECTION_OWNER,
    COMMERCIAL_STATUSES,
    GRANT_OWNER,
    CommercialGrantSnapshot,
    GrantBounds,
    _bounds_valid,
    _contracts,
    grant_digest,
)
from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick
from contract_subject_r36.kernel_freeze_decision_store import _access_records
from contract_subject_r36.kernel_freeze_predecessors import _frame_consistency_problem
from evidence_trust_r36.model import Ref, _ref, _token, _window
from shared_store_r36.sqlite_tx import canonical_json as _canonical, sha256_digest as digest_bytes
from technical_accounting_r36.common import (
    MAX_EVENTS,
    MAX_RECORD,
    AccountingLineage,
    content_digest,
    decode_lineage,
    init_store_tables,
    lineage_valid,
    load_store_rows,
    next_rev,
    open_sqlite_tx,
    owner_ref,
    state_ref,
    verify_protected_frame,
)


ADMISSION_OWNER = GRANT_OWNER
ADMISSION_FORMAT = 'r36-bp03-work-order-admission-fixture-v1'

EVALUATE_PURPOSE = 'admission-work-order-evaluate'
REVOKE_PURPOSE = 'admission-work-order-revoke'
READ_CURRENT_PURPOSE = 'admission-current-read'
READ_HISTORY_PURPOSE = 'admission-history-read'

ADMISSION_OUTCOMES = frozenset(('admitted', 'rejected', 'unresolved'))
POLICY_DECISIONS = frozenset(('allow', 'deny'))


@dataclass(frozen=True)
class CommercialIntentSnapshot:
    reference: Ref
    projection_authority: Ref
    commercial_issuer: Ref
    lineage: AccountingLineage
    requested_purpose: str
    bounds: GrantBounds
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class CommercialGrantStatusSnapshot:
    reference: Ref
    projection_authority: Ref
    commercial_issuer: Ref
    grant_snapshot: Ref
    lineage: AccountingLineage
    issuer_status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class AdmissionPolicyRecord:
    reference: Ref
    authority: Ref
    scope: Ref
    lineage: AccountingLineage
    allowed_bounds: GrantBounds
    policy_decision: str
    valid_from: int
    expires_at: int


@dataclass(frozen=True)
class AdmissionEvaluationAuthorization:
    reference: Ref
    issuer: Ref
    command: Ref
    lineage: AccountingLineage
    observed_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class WorkOrderAdmissionRequest:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    actor: Ref
    planned_work_order_identity: str
    decision_identity: str
    intent_snapshot: Ref
    grant_snapshot: Ref
    grant_status_snapshot: Ref
    policy: Ref
    requested_purpose: str
    requested_bounds: GrantBounds
    idempotency_key: str
    expected_previous: Optional[Ref]
    issued_at: int


@dataclass(frozen=True)
class RevokeAdmissionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    actor: Ref
    decision_identity: str
    expected_previous: Ref
    reason: str
    idempotency_key: str
    issued_at: int


@dataclass(frozen=True)
class WorkOrderAdmissionRecord:
    reference: Ref
    decision_identity: str
    planned_work_order_identity: str
    request_ref: Ref
    intent_snapshot: Ref
    grant_snapshot: Ref
    grant_status_snapshot: Ref
    policy: Ref
    requested_purpose: str
    requested_bounds: GrantBounds
    lineage: AccountingLineage
    outcome: str
    reason: str
    expires_at: int
    revoked: bool = False
    revocation_reason: Optional[str] = None


@dataclass(frozen=True)
class WorkOrderAdmissionReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    decision: WorkOrderAdmissionRecord
    publication: bytes
    historical: bool
    work_order_created: bool = field(default=False, init=False)
    execution_grant_created: bool = field(default=False, init=False)
    capacity_reservation_created: bool = field(default=False, init=False)
    credential_grant_created: bool = field(default=False, init=False)
    commercial_fact_mutated: bool = field(default=False, init=False)


def admission_digest(record):
    return content_digest(record, ADMISSION_FORMAT)


def _intent_snapshot_valid(snapshot):
    return (
        type(snapshot) is CommercialIntentSnapshot
        and owner_ref(snapshot.reference, COMMERCIAL_PROJECTION_OWNER)
        and owner_ref(snapshot.projection_authority, COMMERCIAL_PROJECTION_OWNER)
        and _ref(snapshot.commercial_issuer)
        and lineage_valid(snapshot.lineage)
        and _token(snapshot.requested_purpose)
        and _bounds_valid(snapshot.bounds)
        and _window(snapshot.observed_at, snapshot.expires_at)
        and snapshot.reference.digest == admission_digest(snapshot)
    )


def _grant_snapshot_valid(snapshot):
    return (
        type(snapshot) is CommercialGrantSnapshot
        and owner_ref(snapshot.reference, COMMERCIAL_PROJECTION_OWNER)
        and owner_ref(snapshot.projection_authority, COMMERCIAL_PROJECTION_OWNER)
        and _ref(snapshot.commercial_issuer)
        and lineage_valid(snapshot.lineage)
        and _bounds_valid(snapshot.bounds)
        and type(snapshot.issuer_status) is str and snapshot.issuer_status in COMMERCIAL_STATUSES
        and _window(snapshot.observed_at, snapshot.expires_at)
        and snapshot.reference.digest == grant_digest(snapshot)
    )


def _grant_status_valid(status):
    return (
        type(status) is CommercialGrantStatusSnapshot
        and owner_ref(status.reference, COMMERCIAL_PROJECTION_OWNER)
        and owner_ref(status.projection_authority, COMMERCIAL_PROJECTION_OWNER)
        and _ref(status.commercial_issuer)
        and owner_ref(status.grant_snapshot, COMMERCIAL_PROJECTION_OWNER)
        and lineage_valid(status.lineage)
        and type(status.issuer_status) is str and status.issuer_status in COMMERCIAL_STATUSES
        and _window(status.observed_at, status.expires_at)
        and status.reference.digest == admission_digest(status)
    )


def _policy_valid(policy):
    return (
        type(policy) is AdmissionPolicyRecord
        and owner_ref(policy.reference, ADMISSION_OWNER)
        and owner_ref(policy.authority, ADMISSION_OWNER)
        and _ref(policy.scope)
        and lineage_valid(policy.lineage)
        and _bounds_valid(policy.allowed_bounds)
        and type(policy.policy_decision) is str and policy.policy_decision in POLICY_DECISIONS
        and _window(policy.valid_from, policy.expires_at)
        and policy.reference.digest == admission_digest(policy)
    )


def _auth_valid(auth):
    return (
        type(auth) is AdmissionEvaluationAuthorization
        and owner_ref(auth.reference, ADMISSION_OWNER)
        and owner_ref(auth.issuer, ADMISSION_OWNER)
        and owner_ref(auth.command, ADMISSION_OWNER)
        and lineage_valid(auth.lineage)
        and _window(auth.observed_at, auth.expires_at)
        and auth.outcome == 'allowed'
        and auth.reference.digest == admission_digest(auth)
    )


def _request_valid(command):
    return (
        type(command) is WorkOrderAdmissionRequest
        and owner_ref(command.reference, ADMISSION_OWNER)
        and _ref(command.scope)
        and owner_ref(command.authority, ADMISSION_OWNER)
        and lineage_valid(command.lineage)
        and _ref(command.actor)
        and _token(command.planned_work_order_identity)
        and _token(command.decision_identity)
        and owner_ref(command.intent_snapshot, COMMERCIAL_PROJECTION_OWNER)
        and owner_ref(command.grant_snapshot, COMMERCIAL_PROJECTION_OWNER)
        and owner_ref(command.grant_status_snapshot, COMMERCIAL_PROJECTION_OWNER)
        and owner_ref(command.policy, ADMISSION_OWNER)
        and _token(command.requested_purpose)
        and _bounds_valid(command.requested_bounds)
        and _token(command.idempotency_key)
        and command.expected_previous is None
        and _tick(command.issued_at)
        and len({
            command.reference.identity,
            command.planned_work_order_identity,
            command.decision_identity,
        }) == 3
        and len({
            command.intent_snapshot.identity,
            command.grant_snapshot.identity,
            command.grant_status_snapshot.identity,
        }) == 3
        and command.reference.digest == admission_digest(command)
    )


def _revoke_valid(command):
    return (
        type(command) is RevokeAdmissionCommand
        and owner_ref(command.reference, ADMISSION_OWNER)
        and _ref(command.scope)
        and owner_ref(command.authority, ADMISSION_OWNER)
        and lineage_valid(command.lineage)
        and _ref(command.actor)
        and _token(command.decision_identity)
        and owner_ref(command.expected_previous, ADMISSION_OWNER)
        and command.expected_previous.identity == command.decision_identity
        and _token(command.reason)
        and _token(command.idempotency_key)
        and _tick(command.issued_at)
        and command.reference.identity != command.decision_identity
        and command.reference.digest == admission_digest(command)
    )


def _decode_bounds(raw):
    return GrantBounds(
        tuple(raw['capabilities']),
        tuple(raw['operations']),
        tuple(raw['targets']),
        raw['max_uses'],
        raw['valid_from'],
        raw['valid_until'],
    )


def _encode_event(command, authorization, *, outcome=None, reason=None, expires_at=None):
    return _canonical({
        'format': ADMISSION_FORMAT,
        'kind': type(command).__name__,
        'command': asdict(command),
        'authorization': asdict(authorization),
        'outcome': outcome,
        'reason': reason,
        'expires_at': expires_at,
    })


def _decode_event(raw):
    doc = json.loads(raw)
    _require(type(doc) is dict and doc.get('format') == ADMISSION_FORMAT, 'admission-record-content')
    kind = doc['kind']
    cmd = dict(doc['command'])
    cmd['lineage'] = decode_lineage(cmd['lineage'])
    for name in ('reference', 'scope', 'authority', 'actor'):
        cmd[name] = Ref(**cmd[name])
    if kind == 'WorkOrderAdmissionRequest':
        for name in ('intent_snapshot', 'grant_snapshot', 'grant_status_snapshot', 'policy'):
            cmd[name] = Ref(**cmd[name])
        cmd['requested_bounds'] = _decode_bounds(cmd['requested_bounds'])
        if cmd['expected_previous'] is not None:
            cmd['expected_previous'] = Ref(**cmd['expected_previous'])
        command = WorkOrderAdmissionRequest(**cmd)
    elif kind == 'RevokeAdmissionCommand':
        cmd['expected_previous'] = Ref(**cmd['expected_previous'])
        command = RevokeAdmissionCommand(**cmd)
    else:
        raise ValueError('admission-record-content')
    return command, Ref(**doc['authorization']), doc['outcome'], doc['reason'], doc['expires_at']


def _derive_outcome(request, intent_snapshot, grant_snapshot, grant_status, policy, now):
    status_set = {grant_snapshot.issuer_status, grant_status.issuer_status}
    decision_expires_at = min(
        intent_snapshot.expires_at,
        grant_snapshot.expires_at,
        grant_status.expires_at,
        policy.expires_at,
        request.requested_bounds.valid_until,
    )
    if 'unavailable' in status_set:
        return 'unresolved', 'commercial-status-unavailable', decision_expires_at
    if status_set.intersection(('revoked', 'expired', 'superseded')):
        return 'rejected', 'commercial-grant-inactive', decision_expires_at
    if policy.policy_decision == 'deny':
        return 'rejected', 'admission-policy-denied', decision_expires_at
    if not (
        _contracts(request.requested_bounds, intent_snapshot.bounds)
        and _contracts(request.requested_bounds, grant_snapshot.bounds)
        and _contracts(request.requested_bounds, policy.allowed_bounds)
    ):
        return 'rejected', 'requested-bounds-exceed-upstream', decision_expires_at
    if not (request.requested_bounds.valid_from <= now < decision_expires_at):
        return 'rejected', 'admission-window-not-active', decision_expires_at
    return 'admitted', 'all-prerequisites-satisfied', decision_expires_at


class WorkOrderAdmissionStore:
    """Owner-local BP03 SQLite store for r36 WorkOrder Admission Decisions."""

    def __init__(self, path, *, scope, authority, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, ADMISSION_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'admission-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = _canonical({
            'format': ADMISSION_FORMAT, 'owner': ADMISSION_OWNER,
            'scope': asdict(scope), 'authority': asdict(authority),
            'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='admission') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='admission')
            self._history(db)

    def _check_scope(self, command):
        _require(
            _request_valid(command) if type(command) is WorkOrderAdmissionRequest else _revoke_valid(command),
            'admission-command-selection',
        )
        _require(command.lineage == self._lineage, 'admission-lineage-mismatch')
        _require((command.scope, command.authority) == (self._scope, self._authority), 'admission-command-scope')

    @staticmethod
    def _apply_step(
        command, authorization, raw, *, outcome, reason, expires_at,
        decisions, admitted_work_orders, claimed_identities, last_issued_at,
    ):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'admission-time-regression')
        _require(command.reference.identity not in claimed_identities, 'admission-identity-claimed')
        if type(command) is WorkOrderAdmissionRequest:
            _require(
                outcome in ADMISSION_OUTCOMES and _token(reason) and _tick(expires_at),
                'admission-record-integrity',
            )
            _require(
                command.decision_identity not in decisions
                and command.decision_identity not in claimed_identities,
                'admission-identity-claimed',
            )
            if outcome == 'admitted':
                _require(
                    command.planned_work_order_identity not in admitted_work_orders,
                    'admission-planned-identity-claimed',
                )
            dec_ref = state_ref(ADMISSION_OWNER, command.decision_identity, 1, {
                'entity': 'WorkOrderAdmissionDecision',
                'decision_identity': command.decision_identity,
                'planned_work_order_identity': command.planned_work_order_identity,
                'request': asdict(command.reference),
                'outcome': outcome,
                'reason': reason,
                'expires_at': expires_at,
                'revoked': False,
            })
            record = WorkOrderAdmissionRecord(
                reference=dec_ref,
                decision_identity=command.decision_identity,
                planned_work_order_identity=command.planned_work_order_identity,
                request_ref=command.reference,
                intent_snapshot=command.intent_snapshot,
                grant_snapshot=command.grant_snapshot,
                grant_status_snapshot=command.grant_status_snapshot,
                policy=command.policy,
                requested_purpose=command.requested_purpose,
                requested_bounds=command.requested_bounds,
                lineage=command.lineage,
                outcome=outcome,
                reason=reason,
                expires_at=expires_at,
                revoked=False,
                revocation_reason=None,
            )
            decisions[record.decision_identity] = record
            if outcome == 'admitted':
                admitted_work_orders[command.planned_work_order_identity] = record.decision_identity
            claimed_identities.update((command.reference.identity, command.decision_identity))
            kind = 'work-order-admission-recorded'
        else:
            current = decisions.get(command.decision_identity)
            _require(current is not None, 'admission-unknown-decision')
            _require(current.reference == command.expected_previous, 'admission-stale-head')
            _require(current.outcome == 'admitted', 'admission-not-admitted')
            _require(not current.revoked, 'admission-already-revoked')
            dec_ref = state_ref(ADMISSION_OWNER, current.decision_identity, next_rev(current.reference), {
                'entity': 'WorkOrderAdmissionDecision',
                'decision_identity': current.decision_identity,
                'previous': asdict(current.reference),
                'revoked': True,
                'revocation_reason': command.reason,
                'command': asdict(command.reference),
            })
            record = replace(
                current,
                reference=dec_ref,
                revoked=True,
                revocation_reason=command.reason,
            )
            decisions[record.decision_identity] = record
            claimed_identities.add(command.reference.identity)
            kind = 'work-order-admission-revoked'

        event_identity = 'event-' + command.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'admission-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(ADMISSION_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': ADMISSION_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'decision': asdict(record.reference),
            'planned_work_order_identity': record.planned_work_order_identity,
            'outcome': record.outcome,
            'revoked': record.revoked,
            'work_order_created': False,
            'execution_grant_created': False,
            'capacity_reservation_created': False,
            'credential_grant_created': False,
            'commercial_fact_mutated': False,
        })
        return WorkOrderAdmissionReceipt(event_ref, kind, command, authorization, record, publication, False)

    def _history(self, db):
        stored, events, outbox = load_store_rows(db, self._binding, reason_prefix='admission')
        decisions, admitted_work_orders, receipts, claimed_identities = {}, {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization, outcome, reason, expires_at = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('admission-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, ADMISSION_OWNER)
                and raw == _encode_event(
                    command, authorization, outcome=outcome, reason=reason, expires_at=expires_at,
                )
                and sequence == msg_seq == ordinal
                and request == command.idempotency_key
                and request not in receipts,
                'admission-record-integrity',
            )
            receipt = self._apply_step(
                command, authorization, raw,
                outcome=outcome, reason=reason, expires_at=expires_at,
                decisions=decisions, admitted_work_orders=admitted_work_orders,
                claimed_identities=claimed_identities, last_issued_at=last_issued_at,
            )
            _require(message == receipt.publication, 'admission-publication-integrity')
            head, last_issued_at = receipt, command.issued_at
            receipts[request] = receipt
            input_refs = (
                command.scope, command.authority, command.actor, authorization,
                command.lineage.business_application, command.lineage.client_application,
                command.lineage.tenant, command.lineage.principal,
            )
            if type(command) is WorkOrderAdmissionRequest:
                input_refs += (
                    command.intent_snapshot, command.grant_snapshot,
                    command.grant_status_snapshot, command.policy,
                )
            history_inputs.update(ref.identity for ref in input_refs if ref.owner == ADMISSION_OWNER)
            history_refs.extend((*input_refs, *_references(command), receipt.reference, receipt.decision.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'admission-history-reference-conflict',
        )
        _require(
            stored[1:] == (len(events), head.reference.digest if head else None),
            'admission-store-head',
        )
        return decisions, admitted_work_orders, receipts, claimed_identities, history_inputs, history_refs, head, last_issued_at

    def evaluate_admission(
        self,
        *,
        selected,
        observed,
        authorization,
        authorization_frame,
        intent_snapshot,
        intent_frame,
        grant_snapshot,
        grant_frame,
        grant_status,
        grant_status_frame,
        policy,
        policy_frame,
        now,
        verify,
    ):
        _require(selected == observed and _tick(now), 'admission-command-selection')
        _require(type(observed) is WorkOrderAdmissionRequest, 'admission-command-selection')
        self._check_scope(observed)
        _require(observed.issued_at == now, 'admission-command-current')
        _require(
            _auth_valid(authorization)
            and authorization.command == observed.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'admission-authorization-invalid',
        )
        _require(
            _intent_snapshot_valid(intent_snapshot)
            and intent_snapshot.reference == observed.intent_snapshot
            and intent_snapshot.lineage == self._lineage
            and intent_snapshot.requested_purpose == observed.requested_purpose
            and intent_snapshot.observed_at <= now < intent_snapshot.expires_at,
            'admission-intent-snapshot-invalid',
        )
        _require(
            _grant_snapshot_valid(grant_snapshot)
            and grant_snapshot.reference == observed.grant_snapshot
            and grant_snapshot.lineage == self._lineage
            and grant_snapshot.commercial_issuer == intent_snapshot.commercial_issuer
            and grant_snapshot.observed_at <= now < grant_snapshot.expires_at,
            'admission-grant-snapshot-invalid',
        )
        _require(
            _grant_status_valid(grant_status)
            and grant_status.reference == observed.grant_status_snapshot
            and grant_status.grant_snapshot == grant_snapshot.reference
            and grant_status.commercial_issuer == grant_snapshot.commercial_issuer
            and grant_status.lineage == self._lineage
            and grant_status.observed_at <= now < grant_status.expires_at,
            'admission-grant-status-invalid',
        )
        _require(
            _policy_valid(policy)
            and policy.reference == observed.policy
            and policy.scope == self._scope
            and policy.lineage == self._lineage
            and policy.valid_from <= now < policy.expires_at,
            'admission-policy-invalid',
        )
        frames = (authorization_frame, intent_frame, grant_frame, grant_status_frame, policy_frame)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='admission') as db:
            verify_protected_frame(
                authorization_frame, authorization.reference, 'AdmissionEvaluationAuthorization',
                authorization.issuer, policy=self._scope, subject=observed.reference,
                execution=self._authority, reader=self._authority,
                lineage=self._lineage.principal, now=now, purpose=EVALUATE_PURPOSE,
                verify=verify, reason='admission-authorization-frame',
            )
            verify_protected_frame(
                intent_frame, intent_snapshot.reference, 'CommercialIntentSnapshot',
                intent_snapshot.projection_authority, policy=self._scope, subject=observed.reference,
                execution=self._authority, reader=self._authority,
                lineage=self._lineage.principal, now=now, purpose=EVALUATE_PURPOSE,
                verify=verify, reason='admission-intent-frame',
            )
            verify_protected_frame(
                grant_frame, grant_snapshot.reference, 'CommercialGrantSnapshot',
                grant_snapshot.projection_authority, policy=self._scope, subject=observed.reference,
                execution=self._authority, reader=self._authority,
                lineage=self._lineage.principal, now=now, purpose=EVALUATE_PURPOSE,
                verify=verify, reason='admission-grant-frame',
            )
            verify_protected_frame(
                grant_status_frame, grant_status.reference, 'CommercialGrantStatusSnapshot',
                grant_status.projection_authority, policy=self._scope, subject=observed.reference,
                execution=self._authority, reader=self._authority,
                lineage=self._lineage.principal, now=now, purpose=EVALUATE_PURPOSE,
                verify=verify, reason='admission-grant-status-frame',
            )
            verify_protected_frame(
                policy_frame, policy.reference, 'AdmissionPolicyRecord',
                policy.authority, policy=self._scope, subject=observed.reference,
                execution=self._authority, reader=self._authority,
                lineage=self._lineage.principal, now=now, purpose=EVALUATE_PURPOSE,
                verify=verify, reason='admission-policy-frame',
            )
            _require(
                _frame_consistency_problem(
                    frames,
                    (observed, authorization, intent_snapshot, grant_snapshot, grant_status, policy),
                    now=now,
                    prefix='admission',
                ) is None,
                'admission-frame-consistency',
            )

            (
                decisions, admitted_work_orders, receipts, claimed_identities,
                history_inputs, history_refs, _, last_issued_at,
            ) = self._history(db)
            outcome, reason, decision_expires_at = _derive_outcome(
                observed, intent_snapshot, grant_snapshot, grant_status, policy, now,
            )
            if observed.idempotency_key in receipts:
                existing = receipts[observed.idempotency_key]
                _require(
                    existing.command == observed
                    and existing.decision.outcome == outcome
                    and existing.decision.reason == reason
                    and existing.decision.expires_at == decision_expires_at,
                    'admission-request-conflict',
                )
                return replace(existing, historical=True)

            _require(len(receipts) < MAX_EVENTS, 'admission-history-count')
            raw = _encode_event(
                observed, authorization.reference,
                outcome=outcome, reason=reason, expires_at=decision_expires_at,
            )
            _require(len(raw) <= MAX_RECORD, 'admission-record-size')
            receipt = self._apply_step(
                observed, authorization.reference, raw,
                outcome=outcome, reason=reason, expires_at=decision_expires_at,
                decisions=decisions, admitted_work_orders=admitted_work_orders,
                claimed_identities=claimed_identities, last_issued_at=last_issued_at,
            )
            _require(len(receipt.publication) <= MAX_RECORD, 'admission-record-size')
            new_inputs = {
                ref.identity for ref in (
                    observed.scope, observed.authority, observed.actor, authorization.reference,
                    observed.lineage.business_application, observed.lineage.client_application,
                    observed.lineage.tenant, observed.lineage.principal,
                    observed.intent_snapshot, observed.grant_snapshot,
                    observed.grant_status_snapshot, observed.policy,
                ) if ref.owner == ADMISSION_OWNER
            }
            _require(
                not claimed_identities.intersection(history_inputs | new_inputs)
                and _consistent_versions((
                    *history_refs, *_references(observed), authorization.reference,
                    *_references(_access_records(frames)), receipt.reference, receipt.decision.reference,
                )),
                'admission-history-reference-conflict',
            )
            sequence = len(receipts) + 1
            db.execute(
                'INSERT INTO main.events VALUES (?, ?, ?)',
                (sequence, observed.idempotency_key, raw),
            )
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            db.execute(
                'UPDATE main.binding SET event_count = ?, head = ?',
                (sequence, receipt.reference.digest),
            )
            self._history(db)
            return receipt

    def revoke_admission(self, *, selected, observed, authorization, authorization_frame, now, verify):
        _require(selected == observed and _tick(now), 'admission-command-selection')
        _require(type(observed) is RevokeAdmissionCommand, 'admission-command-selection')
        self._check_scope(observed)
        _require(observed.issued_at == now, 'admission-command-current')
        _require(
            _auth_valid(authorization)
            and authorization.command == observed.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'admission-authorization-invalid',
        )
        with open_sqlite_tx(self._uri, write=True, reason_prefix='admission') as db:
            verify_protected_frame(
                authorization_frame, authorization.reference, 'AdmissionEvaluationAuthorization',
                authorization.issuer, policy=self._scope, subject=observed.reference,
                execution=self._authority, reader=self._authority,
                lineage=self._lineage.principal, now=now, purpose=REVOKE_PURPOSE,
                verify=verify, reason='admission-authorization-frame',
            )
            (
                decisions, admitted_work_orders, receipts, claimed_identities,
                history_inputs, history_refs, _, last_issued_at,
            ) = self._history(db)
            if observed.idempotency_key in receipts:
                existing = receipts[observed.idempotency_key]
                _require(existing.command == observed, 'admission-request-conflict')
                return replace(existing, historical=True)

            _require(len(receipts) < MAX_EVENTS, 'admission-history-count')
            raw = _encode_event(observed, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'admission-record-size')
            receipt = self._apply_step(
                observed, authorization.reference, raw,
                outcome=None, reason=None, expires_at=None,
                decisions=decisions, admitted_work_orders=admitted_work_orders,
                claimed_identities=claimed_identities, last_issued_at=last_issued_at,
            )
            _require(len(receipt.publication) <= MAX_RECORD, 'admission-record-size')
            new_inputs = {
                ref.identity for ref in (
                    observed.scope, observed.authority, observed.actor, authorization.reference,
                    observed.lineage.business_application, observed.lineage.client_application,
                    observed.lineage.tenant, observed.lineage.principal,
                ) if ref.owner == ADMISSION_OWNER
            }
            _require(
                not claimed_identities.intersection(history_inputs | new_inputs)
                and _consistent_versions((
                    *history_refs, *_references(observed), authorization.reference,
                    *_references(_access_records((authorization_frame,))),
                    receipt.reference, receipt.decision.reference,
                )),
                'admission-history-reference-conflict',
            )
            sequence = len(receipts) + 1
            db.execute(
                'INSERT INTO main.events VALUES (?, ?, ?)',
                (sequence, observed.idempotency_key, raw),
            )
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            db.execute(
                'UPDATE main.binding SET event_count = ?, head = ?',
                (sequence, receipt.reference.digest),
            )
            self._history(db)
            return receipt

    def read_current_admitted(self, decision_identity, *, reader, now, read_frame, verify):
        _require(_token(decision_identity) and _ref(reader) and _tick(now), 'admission-read-input')
        with open_sqlite_tx(self._uri, write=False, reason_prefix='admission') as db:
            decisions, _, _, _, _, history_refs, head, _ = self._history(db)
            _require(head is not None, 'admission-empty-store')
            verify_protected_frame(
                read_frame, head.reference, 'WorkOrderAdmissionReadProof',
                self._authority, policy=self._scope, subject=self._authority,
                execution=self._authority, reader=reader,
                lineage=self._lineage.principal, now=now, purpose=READ_CURRENT_PURPOSE,
                verify=verify, reason='admission-read-frame',
            )
            _require(
                _frame_consistency_problem(
                    (read_frame,), history_refs, now=now, prefix='admission-read',
                ) is None,
                'admission-read-frame-consistency',
            )
            record = decisions.get(decision_identity)
            _require(record is not None, 'admission-unknown-decision')
            _require(record.outcome == 'admitted', 'admission-not-admitted')
            _require(not record.revoked, 'admission-revoked')
            _require(record.requested_bounds.valid_from <= now < record.expires_at, 'admission-expired')
            return record

    def read_history(self, *, reader, now, read_frame, verify):
        _require(_ref(reader) and _tick(now), 'admission-read-input')
        with open_sqlite_tx(self._uri, write=False, reason_prefix='admission') as db:
            _, _, receipts, _, _, history_refs, head, _ = self._history(db)
            _require(head is not None, 'admission-empty-store')
            verify_protected_frame(
                read_frame, head.reference, 'WorkOrderAdmissionHistoryProof',
                self._authority, policy=self._scope, subject=self._authority,
                execution=self._authority, reader=reader,
                lineage=self._lineage.principal, now=now, purpose=READ_HISTORY_PURPOSE,
                verify=verify, reason='admission-read-frame',
            )
            _require(
                _frame_consistency_problem(
                    (read_frame,), history_refs, now=now, prefix='admission-read',
                ) is None,
                'admission-read-frame-consistency',
            )
            return tuple(replace(item, historical=True) for item in receipts.values())

    def recover(self, *, reader, now, read_frame, verify):
        return self.read_history(reader=reader, now=now, read_frame=read_frame, verify=verify)
