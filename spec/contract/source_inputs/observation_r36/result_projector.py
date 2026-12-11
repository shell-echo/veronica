"""Derived-only B18 cross-owner result observation, tree result convergence, and cut-based reconnect for r36.

Strictly read-only / derived-only:
- Zero SQLite writes and zero authoritative state mutation.
- Zero imports from data_handling_r36 (data_handling_r36 already depends on observation_r36).
- Enforces B13 data-handling redaction / denied / unresolved fail-closed boundaries on projected payloads.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional

from evidence_trust_r36.model import Ref, _ref, _token
from execution_lifecycle_r36.execution_store import (
    TERMINAL_PHASES,
    ExecutionLineage,
    _bp01_ref,
    _lineage_valid,
)
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from .projector import (
    OBSERVATION_FORMAT,
    ClientObservationSnapshot,
    ObservedRunNode,
    VisibilityPolicy,
    _require,
    _snapshot_digest,
    _validate_visibility,
)


RESULT_OBSERVATION_FORMAT = 'r36-b18-result-observation-v1'
ALLOWED_DATA_HANDLING_OUTCOMES = frozenset(('allowed', 'redacted', 'denied', 'unresolved'))
ALLOWED_CONVERGENCE_STATUSES = frozenset((
    'converged',
    'converged_with_redactions',
    'blocked_by_unresolved',
    'blocked_by_denied',
    'in_progress',
    'subtree_only',
))


def _valid_payload_value(value) -> bool:
    return value is None or type(value) in (str, int, bool)


def _validate_redacted_fields(redacted_fields, outcome: str):
    _require(type(redacted_fields) is tuple, 'result-redacted-fields-type')
    seen = set()
    for name in redacted_fields:
        _require(type(name) is str and _token(name), 'result-redacted-field-name')
        _require(name not in seen, 'result-redacted-field-duplicate')
        seen.add(name)
    if outcome == 'redacted':
        _require(len(redacted_fields) >= 1, 'result-redacted-fields-empty')
    elif outcome == 'allowed':
        _require(len(redacted_fields) == 0, 'result-allowed-has-redacted-fields')


def _validate_payload_fields(payload_fields):
    _require(type(payload_fields) is tuple, 'result-payload-fields-type')
    seen = set()
    for item in payload_fields:
        _require(type(item) is tuple and len(item) == 2, 'result-payload-entry-shape')
        key, val = item
        _require(type(key) is str and _token(key), 'result-payload-key')
        _require(key not in seen, 'result-payload-duplicate-key')
        _require(_valid_payload_value(val), 'result-payload-value-type')
        seen.add(key)


@dataclass(frozen=True)
class CrossOwnerResultRecord:
    result_identity: str
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    work_order_identity: str
    run_identity: str
    terminal_phase: str
    sequence: int
    cut_event_ref: Ref
    data_handling_ref: Ref
    data_handling_outcome: str
    artifact_eligibility_ref: Optional[Ref]
    redacted_fields: tuple
    payload_fields: tuple
    result_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ProjectedRunResult:
    format: str
    result_identity: str
    work_order_identity: str
    run_identity: str
    terminal_phase: str
    sequence: int
    cut_event_ref: Ref
    data_handling_ref: Ref
    status: str
    artifact_eligibility_ref: Optional[Ref]
    exposed_payload: tuple
    redacted_field_names: tuple
    source_result_digest: str
    projection_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class TreeResultObservation:
    format: str
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    client_application: Ref
    work_order_identity: str
    work_order_ref: Ref
    work_order_phase: str
    subtree_root_identity: str
    subtree_run_identities: tuple
    observed_results: tuple
    redacted_runs: tuple
    denied_runs: tuple
    unresolved_runs: tuple
    pending_runs: tuple
    work_order_convergence_status: str
    as_of_sequence: int
    latest_sequence: int
    after_sequence: int
    cut_event_ref: Ref
    source_head_ref: Ref
    is_current_cut: bool
    historical: bool
    observation_digest: str
    result_observation_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ResultCutCheckpoint:
    format: str
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    client_application: Ref
    work_order_identity: str
    subtree_root_identity: str
    as_of_sequence: int
    cut_event_ref: Ref
    observation_digest: str
    seen_result_digests: tuple
    checkpoint_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ResultCutResolution:
    format: str
    resumed_from_sequence: int
    as_of_sequence: int
    is_current_cut: bool
    historical: bool
    tree_result: TreeResultObservation
    delta_results: tuple
    checkpoint: ResultCutCheckpoint
    resolution_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


def _result_record_digest_body(
    *,
    result_identity: str,
    scope: Ref,
    authority: Ref,
    lineage: ExecutionLineage,
    work_order_identity: str,
    run_identity: str,
    terminal_phase: str,
    sequence: int,
    cut_event_ref: Ref,
    data_handling_ref: Ref,
    data_handling_outcome: str,
    artifact_eligibility_ref: Optional[Ref],
    redacted_fields: tuple,
    payload_fields: tuple,
):
    return {
        'format': RESULT_OBSERVATION_FORMAT,
        'kind': 'CrossOwnerResultRecord',
        'result_identity': result_identity,
        'scope': asdict(scope),
        'authority': asdict(authority),
        'lineage': asdict(lineage),
        'work_order_identity': work_order_identity,
        'run_identity': run_identity,
        'terminal_phase': terminal_phase,
        'sequence': sequence,
        'cut_event_ref': asdict(cut_event_ref),
        'data_handling_ref': asdict(data_handling_ref),
        'data_handling_outcome': data_handling_outcome,
        'artifact_eligibility_ref': asdict(artifact_eligibility_ref) if artifact_eligibility_ref is not None else None,
        'redacted_fields': list(redacted_fields),
        'payload_fields': [[k, v] for k, v in payload_fields],
    }


def result_record_digest(record: CrossOwnerResultRecord) -> str:
    return sha256_digest(canonical_json(_result_record_digest_body(
        result_identity=record.result_identity,
        scope=record.scope,
        authority=record.authority,
        lineage=record.lineage,
        work_order_identity=record.work_order_identity,
        run_identity=record.run_identity,
        terminal_phase=record.terminal_phase,
        sequence=record.sequence,
        cut_event_ref=record.cut_event_ref,
        data_handling_ref=record.data_handling_ref,
        data_handling_outcome=record.data_handling_outcome,
        artifact_eligibility_ref=record.artifact_eligibility_ref,
        redacted_fields=record.redacted_fields,
        payload_fields=record.payload_fields,
    )))


def seal_result_record(
    *,
    result_identity: str,
    scope: Ref,
    authority: Ref,
    lineage: ExecutionLineage,
    work_order_identity: str,
    run_identity: str,
    terminal_phase: str,
    sequence: int,
    cut_event_ref: Ref,
    data_handling_ref: Ref,
    data_handling_outcome: str,
    artifact_eligibility_ref: Optional[Ref] = None,
    redacted_fields: tuple = (),
    payload_fields: tuple = (),
) -> CrossOwnerResultRecord:
    """Validate inputs and build an immutable, self-digested CrossOwnerResultRecord."""
    _require(type(result_identity) is str and _token(result_identity), 'result-identity')
    _require(_ref(scope) and _ref(authority) and _lineage_valid(lineage), 'result-scope')
    _require(type(work_order_identity) is str and _token(work_order_identity), 'result-work-order')
    _require(type(run_identity) is str and _token(run_identity), 'result-run-identity')
    _require(type(terminal_phase) is str and terminal_phase in TERMINAL_PHASES, 'result-terminal-phase')
    _require(type(sequence) is int and sequence >= 1, 'result-sequence')
    _require(_bp01_ref(cut_event_ref), 'result-cut-ref')
    _require(_ref(data_handling_ref), 'result-data-handling-ref')
    _require(
        type(data_handling_outcome) is str and data_handling_outcome in ALLOWED_DATA_HANDLING_OUTCOMES,
        'result-data-handling-outcome',
    )
    _require(artifact_eligibility_ref is None or _ref(artifact_eligibility_ref), 'result-artifact-eligibility-ref')
    _validate_redacted_fields(redacted_fields, data_handling_outcome)
    _validate_payload_fields(payload_fields)
    digest = sha256_digest(canonical_json(_result_record_digest_body(
        result_identity=result_identity,
        scope=scope,
        authority=authority,
        lineage=lineage,
        work_order_identity=work_order_identity,
        run_identity=run_identity,
        terminal_phase=terminal_phase,
        sequence=sequence,
        cut_event_ref=cut_event_ref,
        data_handling_ref=data_handling_ref,
        data_handling_outcome=data_handling_outcome,
        artifact_eligibility_ref=artifact_eligibility_ref,
        redacted_fields=redacted_fields,
        payload_fields=payload_fields,
    )))
    return CrossOwnerResultRecord(
        result_identity=result_identity,
        scope=scope,
        authority=authority,
        lineage=lineage,
        work_order_identity=work_order_identity,
        run_identity=run_identity,
        terminal_phase=terminal_phase,
        sequence=sequence,
        cut_event_ref=cut_event_ref,
        data_handling_ref=data_handling_ref,
        data_handling_outcome=data_handling_outcome,
        artifact_eligibility_ref=artifact_eligibility_ref,
        redacted_fields=redacted_fields,
        payload_fields=payload_fields,
        result_digest=digest,
    )


def _validate_snapshot(snapshot: ClientObservationSnapshot):
    _require(type(snapshot) is ClientObservationSnapshot, 'result-snapshot-type')
    _require(snapshot.format == OBSERVATION_FORMAT, 'result-snapshot-format')
    _require(
        _ref(snapshot.scope) and _bp01_ref(snapshot.authority) and _lineage_valid(snapshot.lineage),
        'result-snapshot-scope',
    )
    _require(
        _ref(snapshot.client_application)
        and snapshot.client_application == snapshot.lineage.client_application,
        'result-snapshot-client',
    )
    _require(
        type(snapshot.work_order_identity) is str
        and _token(snapshot.work_order_identity)
        and _bp01_ref(snapshot.work_order_ref)
        and _bp01_ref(snapshot.cut_event_ref)
        and _bp01_ref(snapshot.source_head_ref)
        and type(snapshot.root_run_identity) is str
        and _token(snapshot.root_run_identity),
        'result-snapshot-refs',
    )
    _require(
        type(snapshot.as_of_sequence) is int and snapshot.as_of_sequence >= 1
        and type(snapshot.latest_sequence) is int and snapshot.as_of_sequence <= snapshot.latest_sequence
        and type(snapshot.after_sequence) is int and 0 <= snapshot.after_sequence <= snapshot.as_of_sequence
        and type(snapshot.work_order_cancellation_requested) is bool
        and type(snapshot.is_current_cut) is bool
        and type(snapshot.historical) is bool
        and snapshot.historical == (not snapshot.is_current_cut),
        'result-snapshot-sequence',
    )
    if snapshot.is_current_cut:
        _require(
            snapshot.as_of_sequence == snapshot.latest_sequence
            and snapshot.cut_event_ref == snapshot.source_head_ref,
            'result-snapshot-current-cut-mismatch',
        )
    _require(
        snapshot.authoritative_writer_created is False
        and snapshot.execution_mutated is False
        and snapshot.cleanup_settled is False
        and snapshot.billing_settled is False
        and snapshot.operation_authorization_created is False,
        'result-snapshot-maturity',
    )
    _require(
        type(snapshot.observation_digest) is str and snapshot.observation_digest == _snapshot_digest(snapshot),
        'result-snapshot-digest',
    )
    _require(type(snapshot.runs) is tuple and len(snapshot.runs) >= 1, 'result-snapshot-runs')
    runs_by_id = {}
    for node in snapshot.runs:
        _require(type(node) is ObservedRunNode, 'result-snapshot-run-node')
        _require(type(node.identity) is str and _token(node.identity), 'result-snapshot-run-id')
        _require(node.identity not in runs_by_id, 'result-snapshot-duplicate-run')
        _require(node.work_order_identity == snapshot.work_order_identity, 'result-snapshot-run-work-order')
        runs_by_id[node.identity] = node
    _require(snapshot.root_run_identity in runs_by_id, 'result-snapshot-missing-root')
    _require(runs_by_id[snapshot.root_run_identity].parent_identity is None, 'result-snapshot-root-has-parent')
    for node in runs_by_id.values():
        if node.identity != snapshot.root_run_identity:
            _require(
                node.parent_identity is not None and node.parent_identity in runs_by_id,
                'result-snapshot-orphan-run',
            )
    reachable = _collect_subtree(runs_by_id, snapshot.root_run_identity)
    _require(len(reachable) == len(runs_by_id), 'result-snapshot-disconnected-runs')
    return runs_by_id


def _validate_result_record(
    record: CrossOwnerResultRecord,
    snapshot: ClientObservationSnapshot,
    runs_by_id: dict,
):
    _require(type(record) is CrossOwnerResultRecord, 'result-record-type')
    _require(type(record.result_identity) is str and _token(record.result_identity), 'result-identity')
    _require(_ref(record.scope) and record.scope == snapshot.scope, 'result-scope-mismatch')
    _require(_ref(record.authority), 'result-authority')
    _require(_lineage_valid(record.lineage) and record.lineage == snapshot.lineage, 'result-lineage-mismatch')
    _require(
        type(record.work_order_identity) is str
        and record.work_order_identity == snapshot.work_order_identity,
        'result-work-order-mismatch',
    )
    _require(type(record.run_identity) is str and record.run_identity in runs_by_id, 'result-unknown-run')
    node = runs_by_id[record.run_identity]
    _require(node.phase in TERMINAL_PHASES, 'result-run-not-terminal')
    _require(
        type(record.terminal_phase) is str
        and record.terminal_phase in TERMINAL_PHASES
        and record.terminal_phase == node.phase,
        'result-phase-mismatch',
    )
    _require(
        type(record.sequence) is int and 1 <= record.sequence <= snapshot.as_of_sequence,
        'result-sequence-out-of-range',
    )
    _require(_bp01_ref(record.cut_event_ref), 'result-cut-ref')
    _require(_ref(record.data_handling_ref), 'result-data-handling-ref')
    _require(
        type(record.data_handling_outcome) is str
        and record.data_handling_outcome in ALLOWED_DATA_HANDLING_OUTCOMES,
        'result-data-handling-outcome',
    )
    _require(
        record.artifact_eligibility_ref is None or _ref(record.artifact_eligibility_ref),
        'result-artifact-eligibility-ref',
    )
    _validate_redacted_fields(record.redacted_fields, record.data_handling_outcome)
    _validate_payload_fields(record.payload_fields)
    _require(
        record.authoritative_writer_created is False
        and record.execution_mutated is False
        and record.cleanup_settled is False
        and record.billing_settled is False
        and record.operation_authorization_created is False,
        'result-record-maturity',
    )
    _require(
        type(record.result_digest) is str and record.result_digest == result_record_digest(record),
        'result-record-digest-mismatch',
    )


def _project_single_validated(record: CrossOwnerResultRecord) -> ProjectedRunResult:
    outcome = record.data_handling_outcome
    payload_keys = {k for k, _ in record.payload_fields}
    redacted_set = set(record.redacted_fields)

    if outcome in ('denied', 'unresolved'):
        exposed_payload = ()
        redacted_field_names = tuple(sorted(payload_keys | redacted_set))
    elif outcome == 'redacted':
        exposed_payload = tuple(
            (k, v)
            for k, v in sorted(record.payload_fields, key=lambda pair: pair[0])
            if k not in redacted_set
        )
        redacted_field_names = tuple(sorted(redacted_set))
    else:
        exposed_payload = tuple(sorted(record.payload_fields, key=lambda pair: pair[0]))
        redacted_field_names = ()

    body = {
        'format': RESULT_OBSERVATION_FORMAT,
        'kind': 'ProjectedRunResult',
        'result_identity': record.result_identity,
        'work_order_identity': record.work_order_identity,
        'run_identity': record.run_identity,
        'terminal_phase': record.terminal_phase,
        'sequence': record.sequence,
        'cut_event_ref': asdict(record.cut_event_ref),
        'data_handling_ref': asdict(record.data_handling_ref),
        'status': outcome,
        'artifact_eligibility_ref': (
            asdict(record.artifact_eligibility_ref) if record.artifact_eligibility_ref is not None else None
        ),
        'exposed_payload': [[k, v] for k, v in exposed_payload],
        'redacted_field_names': list(redacted_field_names),
        'source_result_digest': record.result_digest,
    }
    return ProjectedRunResult(
        format=RESULT_OBSERVATION_FORMAT,
        result_identity=record.result_identity,
        work_order_identity=record.work_order_identity,
        run_identity=record.run_identity,
        terminal_phase=record.terminal_phase,
        sequence=record.sequence,
        cut_event_ref=record.cut_event_ref,
        data_handling_ref=record.data_handling_ref,
        status=outcome,
        artifact_eligibility_ref=record.artifact_eligibility_ref,
        exposed_payload=exposed_payload,
        redacted_field_names=redacted_field_names,
        source_result_digest=record.result_digest,
        projection_digest=sha256_digest(canonical_json(body)),
    )


def project_result_observation(
    snapshot: ClientObservationSnapshot,
    result_record: CrossOwnerResultRecord,
    *,
    visibility: VisibilityPolicy,
) -> ProjectedRunResult:
    """Project a single run's cross-owner result under B13 data-handling & visibility boundaries."""
    runs_by_id = _validate_snapshot(snapshot)
    _validate_visibility(visibility, snapshot.lineage)
    _validate_result_record(result_record, snapshot, runs_by_id)
    return _project_single_validated(result_record)


def _collect_subtree(runs_by_id: dict, subtree_root_identity: str) -> tuple:
    _require(
        type(subtree_root_identity) is str and subtree_root_identity in runs_by_id,
        'result-subtree-root-unknown',
    )
    children_by_parent = {}
    for node in runs_by_id.values():
        if node.parent_identity is not None:
            children_by_parent.setdefault(node.parent_identity, []).append(node.identity)

    visited = set()
    stack = [subtree_root_identity]
    while stack:
        current = stack.pop()
        _require(current not in visited, 'result-subtree-cycle')
        visited.add(current)
        for child_id in children_by_parent.get(current, ()):
            stack.append(child_id)
    return tuple(sorted(visited))


def project_tree_result_observation(
    snapshot: ClientObservationSnapshot,
    result_records,
    *,
    visibility: VisibilityPolicy,
    subtree_root_identity: Optional[str] = None,
) -> TreeResultObservation:
    """Project whole-tree or subtree terminal result convergence from snapshot + cross-owner results."""
    runs_by_id = _validate_snapshot(snapshot)
    _validate_visibility(visibility, snapshot.lineage)
    _require(type(result_records) in (tuple, list), 'result-records-type')

    target_root = snapshot.root_run_identity if subtree_root_identity is None else subtree_root_identity
    subtree_ids = _collect_subtree(runs_by_id, target_root)
    subtree_set = frozenset(subtree_ids)

    seen_runs = set()
    seen_result_ids = set()
    projected_by_run = {}
    for record in result_records:
        _validate_result_record(record, snapshot, runs_by_id)
        _require(record.run_identity not in seen_runs, 'result-duplicate-run')
        _require(record.result_identity not in seen_result_ids, 'result-duplicate-identity')
        seen_runs.add(record.run_identity)
        seen_result_ids.add(record.result_identity)
        if record.run_identity in subtree_set:
            projected_by_run[record.run_identity] = _project_single_validated(record)

    observed_results = tuple(
        projected_by_run[run_id]
        for run_id in sorted(projected_by_run.keys())
    )
    redacted_runs = tuple(r.run_identity for r in observed_results if r.status == 'redacted')
    denied_runs = tuple(r.run_identity for r in observed_results if r.status == 'denied')
    unresolved_set = {
        run_id for run_id in subtree_ids if runs_by_id[run_id].phase == 'unresolved'
    } | {
        r.run_identity for r in observed_results if r.status == 'unresolved'
    }
    unresolved_runs = tuple(sorted(unresolved_set))
    pending_runs = tuple(
        run_id
        for run_id in subtree_ids
        if run_id not in projected_by_run and run_id not in unresolved_set
    )

    if target_root != snapshot.root_run_identity:
        convergence = 'subtree_only'
    elif unresolved_runs or snapshot.work_order_phase == 'unresolved':
        convergence = 'blocked_by_unresolved'
    elif denied_runs:
        convergence = 'blocked_by_denied'
    elif snapshot.work_order_phase not in TERMINAL_PHASES or pending_runs:
        convergence = 'in_progress'
    elif redacted_runs:
        convergence = 'converged_with_redactions'
    else:
        convergence = 'converged'

    body = {
        'format': RESULT_OBSERVATION_FORMAT,
        'kind': 'TreeResultObservation',
        'scope': asdict(snapshot.scope),
        'authority': asdict(snapshot.authority),
        'lineage': asdict(snapshot.lineage),
        'client_application': asdict(snapshot.client_application),
        'work_order_identity': snapshot.work_order_identity,
        'work_order_ref': asdict(snapshot.work_order_ref),
        'work_order_phase': snapshot.work_order_phase,
        'subtree_root_identity': target_root,
        'subtree_run_identities': list(subtree_ids),
        'observed_results': [asdict(item) for item in observed_results],
        'redacted_runs': list(redacted_runs),
        'denied_runs': list(denied_runs),
        'unresolved_runs': list(unresolved_runs),
        'pending_runs': list(pending_runs),
        'work_order_convergence_status': convergence,
        'as_of_sequence': snapshot.as_of_sequence,
        'latest_sequence': snapshot.latest_sequence,
        'after_sequence': snapshot.after_sequence,
        'cut_event_ref': asdict(snapshot.cut_event_ref),
        'source_head_ref': asdict(snapshot.source_head_ref),
        'is_current_cut': snapshot.is_current_cut,
        'historical': snapshot.historical,
        'observation_digest': snapshot.observation_digest,
    }
    return TreeResultObservation(
        format=RESULT_OBSERVATION_FORMAT,
        scope=snapshot.scope,
        authority=snapshot.authority,
        lineage=snapshot.lineage,
        client_application=snapshot.client_application,
        work_order_identity=snapshot.work_order_identity,
        work_order_ref=snapshot.work_order_ref,
        work_order_phase=snapshot.work_order_phase,
        subtree_root_identity=target_root,
        subtree_run_identities=subtree_ids,
        observed_results=observed_results,
        redacted_runs=redacted_runs,
        denied_runs=denied_runs,
        unresolved_runs=unresolved_runs,
        pending_runs=pending_runs,
        work_order_convergence_status=convergence,
        as_of_sequence=snapshot.as_of_sequence,
        latest_sequence=snapshot.latest_sequence,
        after_sequence=snapshot.after_sequence,
        cut_event_ref=snapshot.cut_event_ref,
        source_head_ref=snapshot.source_head_ref,
        is_current_cut=snapshot.is_current_cut,
        historical=snapshot.historical,
        observation_digest=snapshot.observation_digest,
        result_observation_digest=sha256_digest(canonical_json(body)),
    )


def _checkpoint_digest_body(
    *,
    scope: Ref,
    authority: Ref,
    lineage: ExecutionLineage,
    client_application: Ref,
    work_order_identity: str,
    subtree_root_identity: str,
    as_of_sequence: int,
    cut_event_ref: Ref,
    observation_digest: str,
    seen_result_digests: tuple,
):
    return {
        'format': RESULT_OBSERVATION_FORMAT,
        'kind': 'ResultCutCheckpoint',
        'scope': asdict(scope),
        'authority': asdict(authority),
        'lineage': asdict(lineage),
        'client_application': asdict(client_application),
        'work_order_identity': work_order_identity,
        'subtree_root_identity': subtree_root_identity,
        'as_of_sequence': as_of_sequence,
        'cut_event_ref': asdict(cut_event_ref),
        'observation_digest': observation_digest,
        'seen_result_digests': [[run_id, digest] for run_id, digest in seen_result_digests],
    }


def _checkpoint_digest(checkpoint: ResultCutCheckpoint) -> str:
    return sha256_digest(canonical_json(_checkpoint_digest_body(
        scope=checkpoint.scope,
        authority=checkpoint.authority,
        lineage=checkpoint.lineage,
        client_application=checkpoint.client_application,
        work_order_identity=checkpoint.work_order_identity,
        subtree_root_identity=checkpoint.subtree_root_identity,
        as_of_sequence=checkpoint.as_of_sequence,
        cut_event_ref=checkpoint.cut_event_ref,
        observation_digest=checkpoint.observation_digest,
        seen_result_digests=checkpoint.seen_result_digests,
    )))


def _validate_checkpoint(
    checkpoint: ResultCutCheckpoint,
    snapshot: ClientObservationSnapshot,
    target_root: str,
):
    _require(type(checkpoint) is ResultCutCheckpoint, 'result-cut-checkpoint-type')
    _require(checkpoint.format == RESULT_OBSERVATION_FORMAT, 'result-cut-checkpoint-format')
    _require(
        _ref(checkpoint.scope) and _bp01_ref(checkpoint.authority) and _lineage_valid(checkpoint.lineage)
        and _ref(checkpoint.client_application) and _bp01_ref(checkpoint.cut_event_ref),
        'result-cut-scope-mismatch',
    )
    _require(
        checkpoint.scope == snapshot.scope
        and checkpoint.authority == snapshot.authority
        and checkpoint.lineage == snapshot.lineage
        and checkpoint.client_application == snapshot.client_application
        and checkpoint.work_order_identity == snapshot.work_order_identity
        and checkpoint.subtree_root_identity == target_root,
        'result-cut-scope-mismatch',
    )
    _require(
        type(checkpoint.as_of_sequence) is int and checkpoint.as_of_sequence >= 1
        and type(checkpoint.observation_digest) is str and len(checkpoint.observation_digest) > 0,
        'result-cut-checkpoint-shape',
    )
    _require(type(checkpoint.seen_result_digests) is tuple, 'result-cut-checkpoint-shape')
    seen_ids = set()
    for entry in checkpoint.seen_result_digests:
        _require(type(entry) is tuple and len(entry) == 2, 'result-cut-checkpoint-shape')
        run_id, digest = entry
        _require(
            type(run_id) is str and _token(run_id) and run_id not in seen_ids
            and type(digest) is str and len(digest) > 0,
            'result-cut-checkpoint-shape',
        )
        seen_ids.add(run_id)
    _require(
        checkpoint.authoritative_writer_created is False
        and checkpoint.execution_mutated is False
        and checkpoint.cleanup_settled is False
        and checkpoint.billing_settled is False
        and checkpoint.operation_authorization_created is False,
        'result-cut-checkpoint-maturity',
    )
    _require(
        type(checkpoint.checkpoint_digest) is str
        and checkpoint.checkpoint_digest == _checkpoint_digest(checkpoint),
        'result-cut-digest-mismatch',
    )


def resolve_result_cut_reconnect(
    current_snapshot: ClientObservationSnapshot,
    result_records,
    *,
    visibility: VisibilityPolicy,
    prior_checkpoint: Optional[ResultCutCheckpoint] = None,
    subtree_root_identity: Optional[str] = None,
) -> ResultCutResolution:
    """Resolve an incremental result cut reconnect with fail-closed gap, reset, and tamper detection."""
    tree_result = project_tree_result_observation(
        current_snapshot,
        result_records,
        visibility=visibility,
        subtree_root_identity=subtree_root_identity,
    )
    current_by_run = {item.run_identity: item for item in tree_result.observed_results}

    if prior_checkpoint is not None:
        _validate_checkpoint(prior_checkpoint, current_snapshot, tree_result.subtree_root_identity)
        if current_snapshot.as_of_sequence < prior_checkpoint.as_of_sequence:
            raise ValueError('result-cut-reset-detected')
        if current_snapshot.as_of_sequence == prior_checkpoint.as_of_sequence:
            if (
                current_snapshot.cut_event_ref != prior_checkpoint.cut_event_ref
                or current_snapshot.observation_digest != prior_checkpoint.observation_digest
            ):
                raise ValueError('result-cut-reset-detected')
        if current_snapshot.after_sequence > prior_checkpoint.as_of_sequence:
            raise ValueError('result-cut-gap-detected')
        for prev_run_id, prev_digest in prior_checkpoint.seen_result_digests:
            cur_item = current_by_run.get(prev_run_id)
            if cur_item is None or cur_item.source_result_digest != prev_digest:
                raise ValueError('result-cut-reset-detected')
        resumed_from = prior_checkpoint.as_of_sequence
        prior_seen_runs = frozenset(run_id for run_id, _ in prior_checkpoint.seen_result_digests)
    else:
        resumed_from = 0
        prior_seen_runs = frozenset()

    delta_results = tuple(
        sorted(
            (item for item in tree_result.observed_results if item.run_identity not in prior_seen_runs),
            key=lambda item: (item.sequence, item.run_identity),
        )
    )
    seen_result_digests = tuple(
        (item.run_identity, item.source_result_digest)
        for item in tree_result.observed_results
    )
    checkpoint_body = _checkpoint_digest_body(
        scope=current_snapshot.scope,
        authority=current_snapshot.authority,
        lineage=current_snapshot.lineage,
        client_application=current_snapshot.client_application,
        work_order_identity=current_snapshot.work_order_identity,
        subtree_root_identity=tree_result.subtree_root_identity,
        as_of_sequence=current_snapshot.as_of_sequence,
        cut_event_ref=current_snapshot.cut_event_ref,
        observation_digest=current_snapshot.observation_digest,
        seen_result_digests=seen_result_digests,
    )
    checkpoint = ResultCutCheckpoint(
        format=RESULT_OBSERVATION_FORMAT,
        scope=current_snapshot.scope,
        authority=current_snapshot.authority,
        lineage=current_snapshot.lineage,
        client_application=current_snapshot.client_application,
        work_order_identity=current_snapshot.work_order_identity,
        subtree_root_identity=tree_result.subtree_root_identity,
        as_of_sequence=current_snapshot.as_of_sequence,
        cut_event_ref=current_snapshot.cut_event_ref,
        observation_digest=current_snapshot.observation_digest,
        seen_result_digests=seen_result_digests,
        checkpoint_digest=sha256_digest(canonical_json(checkpoint_body)),
    )
    resolution_body = {
        'format': RESULT_OBSERVATION_FORMAT,
        'kind': 'ResultCutResolution',
        'resumed_from_sequence': resumed_from,
        'as_of_sequence': current_snapshot.as_of_sequence,
        'is_current_cut': current_snapshot.is_current_cut,
        'historical': current_snapshot.historical,
        'result_observation_digest': tree_result.result_observation_digest,
        'delta_results': [asdict(item) for item in delta_results],
        'checkpoint_digest': checkpoint.checkpoint_digest,
    }
    return ResultCutResolution(
        format=RESULT_OBSERVATION_FORMAT,
        resumed_from_sequence=resumed_from,
        as_of_sequence=current_snapshot.as_of_sequence,
        is_current_cut=current_snapshot.is_current_cut,
        historical=current_snapshot.historical,
        tree_result=tree_result,
        delta_results=delta_results,
        checkpoint=checkpoint,
        resolution_digest=sha256_digest(canonical_json(resolution_body)),
    )
