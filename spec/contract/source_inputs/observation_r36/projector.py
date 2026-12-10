"""Derived-only B18 client execution observation, tree projection, and cut-based recovery for r36."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from typing import Optional

from evidence_trust_r36.model import Ref, _ref, _token
from execution_lifecycle_r36.execution_store import (
    BP01_OWNER,
    FORMAT as EXECUTION_FORMAT,
    AgentRunState,
    ExecutionLineage,
    ExecutionReceipt,
    WorkOrderState,
    _bp01_ref,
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


def _verify_publication_payload(receipt: ExecutionReceipt):
    _require(type(receipt.publication) is bytes and len(receipt.publication) > 0, 'observation-publication-shape')
    try:
        doc = json.loads(receipt.publication.decode('ascii'))
    except (UnicodeDecodeError, ValueError, TypeError) as error:
        raise ValueError('observation-publication-content') from error
    _require(type(doc) is dict, 'observation-publication-content')
    _require(
        doc.get('format') == EXECUTION_FORMAT
        and doc.get('kind') == receipt.kind
        and doc.get('event') == asdict(receipt.reference)
        and doc.get('work_order') == asdict(receipt.work_order.reference)
        and doc.get('work_order_phase') == receipt.work_order.phase
        and doc.get('work_order_cancellation_requested') is receipt.work_order.cancellation_requested
        and doc.get('billing_settled') is False
        and doc.get('artifact_delivered') is False
        and doc.get('cleanup_completed') is False
        and doc.get('operation_authorization_created') is False,
        'observation-publication-integrity',
    )
    expected_runs = [{
        'reference': asdict(item.reference),
        'phase': item.phase,
        'cancellation_requested': item.cancellation_requested,
    } for item in receipt.affected_runs]
    _require(doc.get('affected_runs') == expected_runs, 'observation-publication-integrity')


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
    last_issued_at = None
    wo_state: Optional[WorkOrderState] = None
    runs_by_id = {}
    protective_intents = []
    delta_events = []
    cut_event_ref = None
    latest_event_ref = None

    for seq, receipt in enumerate(receipts, 1):
        _require(type(receipt) is ExecutionReceipt, 'observation-receipt-type')
        _require(_bp01_ref(receipt.reference), 'observation-receipt-ref')
        _require(receipt.reference.identity not in seen_event_refs, 'observation-duplicate-event')
        seen_event_refs.add(receipt.reference.identity)
        _require(
            receipt.billing_settled is False
            and receipt.artifact_delivered is False
            and receipt.cleanup_completed is False
            and receipt.operation_authorization_created is False,
            'observation-receipt-maturity',
        )
        cmd = receipt.command
        _require(
            getattr(cmd, 'scope', None) == scope
            and getattr(cmd, 'authority', None) == authority
            and getattr(cmd, 'lineage', None) == lineage,
            'observation-receipt-scope-mismatch',
        )
        issued_at = getattr(cmd, 'issued_at', None)
        _require(type(issued_at) is int and issued_at >= 0, 'observation-receipt-time')
        _require(last_issued_at is None or last_issued_at <= issued_at, 'observation-time-regression')
        last_issued_at = issued_at

        _require(type(receipt.work_order) is WorkOrderState, 'observation-work-order-type')
        _require(receipt.work_order.lineage == lineage, 'observation-lineage-mismatch')
        _require(type(receipt.affected_runs) is tuple, 'observation-affected-runs-type')
        for run in receipt.affected_runs:
            _require(type(run) is AgentRunState and run.lineage == lineage, 'observation-run-lineage-mismatch')
        _verify_publication_payload(receipt)
        latest_event_ref = receipt.reference

        if seq > cut_sequence:
            continue

        cut_event_ref = receipt.reference
        if receipt.work_order.identity != work_order_identity:
            continue

        wo_state = receipt.work_order
        for run in receipt.affected_runs:
            _require(run.work_order_identity == work_order_identity, 'observation-run-work-order-mismatch')
            runs_by_id[run.identity] = run

        if receipt.kind in PROTECTIVE_KINDS:
            protective_intents.append(ProtectiveIntentObservation(
                sequence=seq,
                event_ref=receipt.reference,
                kind=receipt.kind,
                target_kind=getattr(cmd, 'target_kind', 'work_order'),
                target_identity=getattr(cmd, 'target_identity', work_order_identity),
                action=getattr(cmd, 'action', ''),
                reason=getattr(cmd, 'reason', None) if 'reason' in exposed else None,
                issued_at=issued_at,
            ))

        if seq > after_sequence:
            delta_events.append(ObservationDeltaEvent(
                sequence=seq,
                event_ref=receipt.reference,
                kind=receipt.kind,
                issued_at=issued_at,
                work_order_ref=receipt.work_order.reference,
                work_order_phase=receipt.work_order.phase,
                affected_run_identities=tuple(r.identity for r in receipt.affected_runs),
                authorization_ref=receipt.authorization if 'authorization_ref' in exposed else None,
            ))

    _require(wo_state is not None and cut_event_ref is not None and latest_event_ref is not None,
             'observation-work-order-not-found')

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
    is_current_cut = (
        cut_sequence == latest_sequence
        and current_head_ref is not None
        and current_head_ref == latest_event_ref
    )
    historical = not is_current_cut

    digest_body = {
        'format': OBSERVATION_FORMAT,
        'scope': asdict(scope),
        'authority': asdict(authority),
        'lineage': asdict(lineage),
        'client_application': asdict(visibility.client_application),
        'work_order_identity': wo_state.identity,
        'work_order_ref': asdict(wo_state.reference),
        'work_order_phase': wo_state.phase,
        'work_order_cancellation_requested': wo_state.cancellation_requested,
        'root_run_identity': wo_state.root_run_identity,
        'admission_ref': asdict(wo_state.admission) if 'admission_ref' in exposed else None,
        'work_order_grant_ref': asdict(wo_state.grant) if 'grant_ref' in exposed else None,
        'runs': [asdict(node) for node in observed_runs],
        'unresolved_runs': list(unresolved_runs),
        'protective_intents': [asdict(item) for item in protective_intents],
        'as_of_sequence': cut_sequence,
        'latest_sequence': latest_sequence,
        'after_sequence': after_sequence,
        'delta_events': [asdict(ev) for ev in delta_events],
        'source_head_ref': asdict(latest_event_ref),
        'cut_event_ref': asdict(cut_event_ref),
        'is_current_cut': is_current_cut,
        'historical': historical,
    }
    obs_digest = sha256_digest(canonical_json(digest_body))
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
        admission_ref=wo_state.admission if 'admission_ref' in exposed else None,
        work_order_grant_ref=wo_state.grant if 'grant_ref' in exposed else None,
        runs=observed_runs,
        unresolved_runs=unresolved_runs,
        protective_intents=tuple(protective_intents),
        as_of_sequence=cut_sequence,
        latest_sequence=latest_sequence,
        after_sequence=after_sequence,
        delta_events=tuple(delta_events),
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
    _require(client_application == snapshot.client_application, 'observation-ack-client-mismatch')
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
