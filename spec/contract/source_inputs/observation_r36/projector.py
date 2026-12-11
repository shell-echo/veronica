"""Derived-only B18 client execution observation, tree projection, and cut-based recovery for r36."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Optional

from evidence_trust_r36.model import Ref, _ref, _token
from execution_lifecycle_r36.execution_store import (
    BP01_OWNER,
    BP03_POLICY_OWNER,
    TERMINAL_PHASES,
    AgentRunState,
    ControlCommand,
    ExecutionLifecycleStore,
    ExecutionLineage,
    ExecutionReceipt,
    WorkOrderState,
    _bp01_ref,
    _command_valid,
    _encode_event,
    _lineage_valid,
)
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


OBSERVATION_FORMAT = 'r36-b18-client-execution-observation-v1'
PROTECTIVE_KINDS = frozenset(('execution-control-cancel', 'execution-control-suspend', 'execution-control-resume'))
ALLOWED_VISIBILITY_FIELDS = frozenset((
    'grant_ref',
    'admission_ref',
    'authorization_ref',
    'reason',
))


@dataclass(frozen=True)
class VisibilityPolicy:
    client_application: Ref
    lineage: ExecutionLineage
    exposed_fields: tuple = ()


@dataclass(frozen=True)
class ObservedRunNode:
    identity: str
    reference: Ref
    work_order_identity: str
    role: str
    parent_identity: Optional[str]
    phase: str
    cancellation_requested: bool
    grant_ref: Optional[Ref] = None


@dataclass(frozen=True)
class ProtectiveIntentObservation:
    sequence: int
    event_ref: Ref
    kind: str
    target_kind: str
    target_identity: str
    action: str
    reason: Optional[str]
    issued_at: int


@dataclass(frozen=True)
class ObservationDeltaEvent:
    sequence: int
    event_ref: Ref
    kind: str
    issued_at: int
    work_order_ref: Ref
    work_order_phase: str
    affected_run_identities: tuple
    authorization_ref: Optional[Ref] = None


@dataclass(frozen=True)
class ClientObservationSnapshot:
    format: str
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    client_application: Ref
    work_order_identity: str
    work_order_ref: Ref
    work_order_phase: str
    work_order_cancellation_requested: bool
    root_run_identity: str
    admission_ref: Optional[Ref]
    work_order_grant_ref: Optional[Ref]
    runs: tuple
    unresolved_runs: tuple
    protective_intents: tuple
    as_of_sequence: int
    latest_sequence: int
    after_sequence: int
    delta_events: tuple
    source_head_ref: Ref
    cut_event_ref: Ref
    is_current_cut: bool
    historical: bool
    observation_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ClientAckRecord:
    ack_identity: str
    client_application: Ref
    lineage: ExecutionLineage
    work_order_identity: str
    acknowledged_sequence: int
    cut_event_ref: Ref
    observation_digest: str
    ack_digest: str
    fact_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    authoritative_writer_created: bool = field(default=False, init=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _validate_visibility(policy: VisibilityPolicy, lineage: ExecutionLineage):
    _require(type(policy) is VisibilityPolicy, 'observation-visibility-policy')
    _require(_ref(policy.client_application), 'observation-visibility-client')
    _require(_lineage_valid(policy.lineage) and policy.lineage == lineage, 'observation-visibility-lineage')
    _require(policy.client_application == lineage.client_application, 'observation-visibility-client-mismatch')
    _require(
        type(policy.exposed_fields) is tuple
        and all(type(name) is str and name in ALLOWED_VISIBILITY_FIELDS for name in policy.exposed_fields)
        and len(set(policy.exposed_fields)) == len(policy.exposed_fields),
        'observation-visibility-fields',
    )


def _strict_receipt_types(receipt: ExecutionReceipt):
    _require(type(receipt) is ExecutionReceipt, 'observation-receipt-type')
    _require(_bp01_ref(receipt.reference), 'observation-receipt-ref')
    _require(type(receipt.kind) is str and _token(receipt.kind), 'observation-receipt-kind')
    _require(_ref(receipt.authorization) and receipt.authorization.owner == BP03_POLICY_OWNER,
             'observation-receipt-authorization')
    _require(type(receipt.work_order) is WorkOrderState, 'observation-work-order-type')
    _require(type(receipt.work_order.cancellation_requested) is bool, 'observation-work-order-cancel-type')
    _require(type(receipt.affected_runs) is tuple, 'observation-affected-runs-type')
    for run in receipt.affected_runs:
        _require(type(run) is AgentRunState, 'observation-run-type')
        _require(type(run.cancellation_requested) is bool, 'observation-run-cancel-type')
    _require(type(receipt.publication) is bytes and len(receipt.publication) > 0, 'observation-publication-shape')
    _require(type(receipt.historical) is bool, 'observation-receipt-historical-type')
    _require(
        receipt.billing_settled is False
        and receipt.artifact_delivered is False
        and receipt.cleanup_completed is False
        and receipt.operation_authorization_created is False,
        'observation-receipt-maturity',
    )


def _snapshot_digest_body(
    *,
    scope: Ref,
    authority: Ref,
    lineage: ExecutionLineage,
    client_application: Ref,
    work_order_identity: str,
    work_order_ref: Ref,
    work_order_phase: str,
    work_order_cancellation_requested: bool,
    root_run_identity: str,
    admission_ref: Optional[Ref],
    work_order_grant_ref: Optional[Ref],
    runs: tuple,
    unresolved_runs: tuple,
    protective_intents: tuple,
    as_of_sequence: int,
    latest_sequence: int,
    after_sequence: int,
    delta_events: tuple,
    source_head_ref: Ref,
    cut_event_ref: Ref,
    is_current_cut: bool,
    historical: bool,
):
    return {
        'format': OBSERVATION_FORMAT,
        'scope': asdict(scope),
        'authority': asdict(authority),
        'lineage': asdict(lineage),
        'client_application': asdict(client_application),
        'work_order_identity': work_order_identity,
        'work_order_ref': asdict(work_order_ref),
        'work_order_phase': work_order_phase,
        'work_order_cancellation_requested': work_order_cancellation_requested,
        'root_run_identity': root_run_identity,
        'admission_ref': asdict(admission_ref) if admission_ref is not None else None,
        'work_order_grant_ref': asdict(work_order_grant_ref) if work_order_grant_ref is not None else None,
        'runs': [asdict(node) for node in runs],
        'unresolved_runs': list(unresolved_runs),
        'protective_intents': [asdict(item) for item in protective_intents],
        'as_of_sequence': as_of_sequence,
        'latest_sequence': latest_sequence,
        'after_sequence': after_sequence,
        'delta_events': [asdict(ev) for ev in delta_events],
        'source_head_ref': asdict(source_head_ref),
        'cut_event_ref': asdict(cut_event_ref),
        'is_current_cut': is_current_cut,
        'historical': historical,
    }


def _snapshot_digest(snapshot: ClientObservationSnapshot) -> str:
    return sha256_digest(canonical_json(_snapshot_digest_body(
        scope=snapshot.scope,
        authority=snapshot.authority,
        lineage=snapshot.lineage,
        client_application=snapshot.client_application,
        work_order_identity=snapshot.work_order_identity,
        work_order_ref=snapshot.work_order_ref,
        work_order_phase=snapshot.work_order_phase,
        work_order_cancellation_requested=snapshot.work_order_cancellation_requested,
        root_run_identity=snapshot.root_run_identity,
        admission_ref=snapshot.admission_ref,
        work_order_grant_ref=snapshot.work_order_grant_ref,
        runs=snapshot.runs,
        unresolved_runs=snapshot.unresolved_runs,
        protective_intents=snapshot.protective_intents,
        as_of_sequence=snapshot.as_of_sequence,
        latest_sequence=snapshot.latest_sequence,
        after_sequence=snapshot.after_sequence,
        delta_events=snapshot.delta_events,
        source_head_ref=snapshot.source_head_ref,
        cut_event_ref=snapshot.cut_event_ref,
        is_current_cut=snapshot.is_current_cut,
        historical=snapshot.historical,
    )))


def project_execution_observation(
    receipts,
    *,
    scope: Ref,
    authority: Ref,
    lineage: ExecutionLineage,
    work_order_identity: str,
    visibility: VisibilityPolicy,
    after_sequence: int = 0,
    as_of_sequence: Optional[int] = None,
    current_head_ref: Optional[Ref] = None,
) -> ClientObservationSnapshot:
    """Derive a read-only client observation snapshot and reconnect delta from BP01 receipts."""
    _require(_ref(scope) and _bp01_ref(authority) and _lineage_valid(lineage), 'observation-input-scope')
    _require(_token(work_order_identity), 'observation-input-work-order')
    _validate_visibility(visibility, lineage)
    _require(type(after_sequence) is int and after_sequence >= 0, 'observation-after-sequence')
    _require(
        as_of_sequence is None or (type(as_of_sequence) is int and as_of_sequence >= 1),
        'observation-as-of-sequence',
    )
    _require(current_head_ref is None or _bp01_ref(current_head_ref), 'observation-current-head')
    _require(type(receipts) in (tuple, list) and len(receipts) > 0, 'observation-empty-history')

    exposed = frozenset(visibility.exposed_fields)
    latest_sequence = len(receipts)
    cut_sequence = latest_sequence if as_of_sequence is None else as_of_sequence
    _require(cut_sequence <= latest_sequence, 'observation-as-of-out-of-range')
    _require(after_sequence <= cut_sequence, 'observation-after-out-of-range')

    seen_event_refs = set()
    seen_requests = set()
    replayed_work_orders = {}
    replayed_runs = {}
    claimed_identities = set()
    last_issued_at = None
    wo_state: Optional[WorkOrderState] = None
    runs_by_id = {}
    protective_intents = []
    delta_events = []
    cut_event_ref = None
    latest_event_ref = None

    for seq, receipt in enumerate(receipts, 1):
        _strict_receipt_types(receipt)
        _require(receipt.reference.identity not in seen_event_refs, 'observation-duplicate-event')
        seen_event_refs.add(receipt.reference.identity)

        cmd = receipt.command
        _require(_command_valid(cmd), 'observation-receipt-command-invalid')
        _require(
            cmd.scope == scope and cmd.authority == authority and cmd.lineage == lineage,
            'observation-receipt-scope-mismatch',
        )
        _require(cmd.request not in seen_requests, 'observation-duplicate-request')
        seen_requests.add(cmd.request)

        raw = _encode_event(cmd, receipt.authorization)
        try:
            expected_receipt = ExecutionLifecycleStore._apply_step(
                cmd,
                receipt.authorization,
                raw,
                replayed_work_orders,
                replayed_runs,
                claimed_identities,
                last_issued_at,
            )
        except ValueError as error:
            raise ValueError('observation-history-replay:' + str(error)) from error
        last_issued_at = cmd.issued_at

        _require(
            replace(receipt, historical=False) == expected_receipt
            and receipt.publication == expected_receipt.publication,
            'observation-receipt-integrity',
        )
        for run in receipt.affected_runs:
            _require(
                run.lineage == lineage and run.work_order_identity == receipt.work_order.identity,
                'observation-run-work-order-mismatch',
            )
        latest_event_ref = receipt.reference

        if seq > cut_sequence:
            continue

        cut_event_ref = receipt.reference
        if receipt.work_order.identity != work_order_identity:
            continue

        wo_state = receipt.work_order
        for run in receipt.affected_runs:
            runs_by_id[run.identity] = run

        if receipt.kind in PROTECTIVE_KINDS:
            _require(type(cmd) is ControlCommand, 'observation-protective-command')
            protective_intents.append(ProtectiveIntentObservation(
                sequence=seq,
                event_ref=receipt.reference,
                kind=receipt.kind,
                target_kind=cmd.target_kind,
                target_identity=cmd.target_identity,
                action=cmd.action,
                reason=cmd.reason if 'reason' in exposed else None,
                issued_at=cmd.issued_at,
            ))

        if seq > after_sequence:
            delta_events.append(ObservationDeltaEvent(
                sequence=seq,
                event_ref=receipt.reference,
                kind=receipt.kind,
                issued_at=cmd.issued_at,
                work_order_ref=receipt.work_order.reference,
                work_order_phase=receipt.work_order.phase,
                affected_run_identities=tuple(r.identity for r in receipt.affected_runs),
                authorization_ref=receipt.authorization if 'authorization_ref' in exposed else None,
            ))

    _require(wo_state is not None and cut_event_ref is not None and latest_event_ref is not None,
             'observation-work-order-not-found')
    _require(wo_state.root_run_identity in runs_by_id, 'observation-missing-root-run')
    for run in runs_by_id.values():
        if run.role == 'child':
            _require(run.parent_identity in runs_by_id, 'observation-missing-parent-run')

    observed_runs = tuple(
        ObservedRunNode(
            identity=run.identity,
            reference=run.reference,
            work_order_identity=run.work_order_identity,
            role=run.role,
            parent_identity=run.parent_identity,
            phase=run.phase,
            cancellation_requested=run.cancellation_requested,
            grant_ref=run.grant if 'grant_ref' in exposed else None,
        )
        for _, run in sorted(runs_by_id.items(), key=lambda pair: pair[0])
    )
    unresolved_runs = tuple(node.identity for node in observed_runs if node.phase == 'unresolved')
    if wo_state.phase in TERMINAL_PHASES:
        _require(
            not unresolved_runs and all(node.phase in TERMINAL_PHASES for node in observed_runs),
            'observation-terminal-consistency',
        )
    is_current_cut = (
        cut_sequence == latest_sequence
        and current_head_ref is not None
        and current_head_ref == latest_event_ref
    )
    historical = not is_current_cut

    admission_ref = wo_state.admission if 'admission_ref' in exposed else None
    work_order_grant_ref = wo_state.grant if 'grant_ref' in exposed else None
    protective_tuple = tuple(protective_intents)
    delta_tuple = tuple(delta_events)
    obs_digest = sha256_digest(canonical_json(_snapshot_digest_body(
        scope=scope,
        authority=authority,
        lineage=lineage,
        client_application=visibility.client_application,
        work_order_identity=wo_state.identity,
        work_order_ref=wo_state.reference,
        work_order_phase=wo_state.phase,
        work_order_cancellation_requested=wo_state.cancellation_requested,
        root_run_identity=wo_state.root_run_identity,
        admission_ref=admission_ref,
        work_order_grant_ref=work_order_grant_ref,
        runs=observed_runs,
        unresolved_runs=unresolved_runs,
        protective_intents=protective_tuple,
        as_of_sequence=cut_sequence,
        latest_sequence=latest_sequence,
        after_sequence=after_sequence,
        delta_events=delta_tuple,
        source_head_ref=latest_event_ref,
        cut_event_ref=cut_event_ref,
        is_current_cut=is_current_cut,
        historical=historical,
    )))
    return ClientObservationSnapshot(
        format=OBSERVATION_FORMAT,
        scope=scope,
        authority=authority,
        lineage=lineage,
        client_application=visibility.client_application,
        work_order_identity=wo_state.identity,
        work_order_ref=wo_state.reference,
        work_order_phase=wo_state.phase,
        work_order_cancellation_requested=wo_state.cancellation_requested,
        root_run_identity=wo_state.root_run_identity,
        admission_ref=admission_ref,
        work_order_grant_ref=work_order_grant_ref,
        runs=observed_runs,
        unresolved_runs=unresolved_runs,
        protective_intents=protective_tuple,
        as_of_sequence=cut_sequence,
        latest_sequence=latest_sequence,
        after_sequence=after_sequence,
        delta_events=delta_tuple,
        source_head_ref=latest_event_ref,
        cut_event_ref=cut_event_ref,
        is_current_cut=is_current_cut,
        historical=historical,
        observation_digest=obs_digest,
    )


def record_client_ack(
    snapshot: ClientObservationSnapshot,
    *,
    ack_identity: str,
    client_application: Ref,
) -> ClientAckRecord:
    """Create an immutable non-settling client acknowledgement for an observed cut."""
    _require(type(snapshot) is ClientObservationSnapshot, 'observation-ack-snapshot')
    _require(_token(ack_identity) and _ref(client_application), 'observation-ack-input')
    _require(snapshot.format == OBSERVATION_FORMAT, 'observation-ack-format')
    _require(
        _ref(snapshot.scope) and _bp01_ref(snapshot.authority) and _lineage_valid(snapshot.lineage),
        'observation-ack-scope',
    )
    _require(
        _ref(snapshot.client_application)
        and snapshot.client_application == snapshot.lineage.client_application
        and client_application == snapshot.client_application,
        'observation-ack-client-mismatch',
    )
    _require(
        _token(snapshot.work_order_identity)
        and _bp01_ref(snapshot.work_order_ref)
        and _bp01_ref(snapshot.cut_event_ref)
        and _bp01_ref(snapshot.source_head_ref),
        'observation-ack-refs',
    )
    _require(
        type(snapshot.as_of_sequence) is int and snapshot.as_of_sequence >= 1
        and type(snapshot.latest_sequence) is int and snapshot.as_of_sequence <= snapshot.latest_sequence
        and type(snapshot.after_sequence) is int and 0 <= snapshot.after_sequence <= snapshot.as_of_sequence
        and type(snapshot.work_order_cancellation_requested) is bool
        and type(snapshot.is_current_cut) is bool
        and type(snapshot.historical) is bool
        and snapshot.historical == (not snapshot.is_current_cut),
        'observation-ack-sequence',
    )
    _require(
        snapshot.authoritative_writer_created is False
        and snapshot.execution_mutated is False
        and snapshot.cleanup_settled is False
        and snapshot.billing_settled is False
        and snapshot.operation_authorization_created is False,
        'observation-ack-maturity',
    )
    _require(
        type(snapshot.observation_digest) is str and snapshot.observation_digest == _snapshot_digest(snapshot),
        'observation-ack-digest',
    )
    body = {
        'format': OBSERVATION_FORMAT,
        'kind': 'ClientAckRecord',
        'ack_identity': ack_identity,
        'client_application': asdict(client_application),
        'lineage': asdict(snapshot.lineage),
        'work_order_identity': snapshot.work_order_identity,
        'acknowledged_sequence': snapshot.as_of_sequence,
        'cut_event_ref': asdict(snapshot.cut_event_ref),
        'observation_digest': snapshot.observation_digest,
        'fact_settled': False,
        'cleanup_settled': False,
        'billing_settled': False,
        'authoritative_writer_created': False,
    }
    return ClientAckRecord(
        ack_identity=ack_identity,
        client_application=client_application,
        lineage=snapshot.lineage,
        work_order_identity=snapshot.work_order_identity,
        acknowledged_sequence=snapshot.as_of_sequence,
        cut_event_ref=snapshot.cut_event_ref,
        observation_digest=snapshot.observation_digest,
        ack_digest=sha256_digest(canonical_json(body)),
    )
