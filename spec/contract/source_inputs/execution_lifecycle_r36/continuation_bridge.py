"""Derived-only B04 execution continuation, result consumption, revocation/fencing, and checkpoint replay for r36.

Strictly zero-writer / derived-only:
- Zero SQLite writes and zero mutation of BP01 ExecutionLifecycleStore or any external owner.
- Covers 8 B04 capabilities:
  1. execution_result_consumption_v1 & 2. child_result_consumption_v1
  3. parent_result_continuation_v1 & 4. parent_terminal_continuation_v1
  5. parent_own_result_v1
  6. parent_revocation_suspension_v1
  7. parent_resource_fencing_v1
  8. execution_recovery_v1
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional

from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from .execution_store import (
    BP01_OWNER,
    OUTCOME_PHASES,
    TERMINAL_PHASES,
    AgentRunState,
    ExecutionLineage,
    ExecutionReceipt,
    WorkOrderState,
    _bp01_ref,
    _lineage_valid,
)


CONTINUATION_FORMAT = 'r36-b04-execution-continuation-v1'
DATA_HANDLING_OUTCOMES = frozenset(('allowed', 'redacted', 'denied', 'unresolved'))
CONSUMPTION_STATUSES = frozenset(('consumed', 'blocked_by_denied', 'blocked_by_unresolved'))
FAILURE_POLICIES = frozenset(('fail_fast', 'collect_all'))
CONTINUATION_ACTIONS = frozenset((
    'await_children',
    'resume_parent',
    'propagate_child_terminal',
    'fail_parent_from_child_terminal',
    'halt_cancelled',
    'block_denied',
    'block_unresolved',
))
CLEANUP_STATES = frozenset(('confirmed_clean', 'pending', 'unknown', 'failed'))
RUN_PHASES = frozenset(('pending', 'running', 'suspended', 'succeeded', 'failed', 'cancelled', 'unresolved'))


def _require(condition, reason: str):
    if not condition:
        raise ValueError(reason)


def _sha256_token(value) -> bool:
    return (
        type(value) is str
        and value.startswith('sha256:')
        and len(value) == 71
        and all(ch in '0123456789abcdef' for ch in value[7:])
    )


def _validate_run_state(run: AgentRunState):
    _require(type(run) is AgentRunState, 'b04-run-state-type')
    _require(_bp01_ref(run.reference), 'b04-run-ref')
    _require(type(run.identity) is str and _token(run.identity), 'b04-run-id')
    _require(type(run.work_order_identity) is str and _token(run.work_order_identity), 'b04-wo-id')
    _require(run.role in ('root', 'child'), 'b04-run-role')
    if run.role == 'root':
        _require(run.parent_identity is None, 'b04-root-has-parent')
    else:
        _require(type(run.parent_identity) is str and _token(run.parent_identity), 'b04-child-missing-parent')
    _require(type(run.phase) is str and run.phase in RUN_PHASES, 'b04-run-phase')
    _require(_lineage_valid(run.lineage), 'b04-run-lineage')
    _require(_ref(run.grant), 'b04-run-grant')
    _require(type(run.cancellation_requested) is bool, 'b04-run-cancel-flag')


@dataclass(frozen=True)
class RunResultEnvelope:
    format: str
    result_identity: str
    work_order_identity: str
    run_identity: str
    parent_identity: Optional[str]
    terminal_phase: str
    payload_digest: str
    data_handling_outcome: str
    artifact_eligibility_ref: Optional[Ref]
    lineage: ExecutionLineage
    envelope_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ConsumedRunResult:
    format: str
    result_identity: str
    work_order_identity: str
    run_identity: str
    parent_identity: Optional[str]
    terminal_phase: str
    payload_digest: str
    consumption_status: str
    consumable: bool
    lineage: ExecutionLineage
    source_envelope_digest: str
    consumption_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ParentContinuationDecision:
    format: str
    work_order_identity: str
    parent_identity: str
    child_identities: tuple
    child_failure_policy: str
    continuation_action: str
    consumed_child_digests: tuple
    failed_or_cancelled_children: tuple
    unresolved_children: tuple
    denied_children: tuple
    pending_children: tuple
    lineage: ExecutionLineage
    decision_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ParentOwnResult:
    format: str
    result_identity: str
    work_order_identity: str
    parent_identity: str
    terminal_phase: str
    payload_digest: str
    data_handling_outcome: str
    consumed_child_digests: tuple
    continuation_digest: str
    lineage: ExecutionLineage
    own_result_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class RevocationSuspensionPremise:
    work_order_identity: str
    parent_identity: str
    grant_revoked: bool
    admission_revoked: bool
    suspend_requested: bool
    cancel_requested: bool
    fence_epoch: int
    lineage: ExecutionLineage


@dataclass(frozen=True)
class ParentControlBridgeDecision:
    format: str
    work_order_identity: str
    parent_identity: str
    control_action: str
    resume_allowed: bool
    fence_epoch: int
    lineage: ExecutionLineage
    decision_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class B15FenceEvidence:
    format: str
    resource_key_ref: Ref
    fence_token: int
    cleanup_state: str
    has_unknown_effects: bool
    lineage: ExecutionLineage
    evidence_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ParentResourceFencingDecision:
    format: str
    work_order_identity: str
    parent_identity: str
    fencing_status: str
    reuse_and_settle_allowed: bool
    blocking_resource_keys: tuple
    checked_evidence_digests: tuple
    lineage: ExecutionLineage
    decision_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ExecutionRecoveryCheckpoint:
    format: str
    work_order_identity: str
    as_of_sequence: int
    last_event_ref: Ref
    work_order_phase: str
    run_phases: tuple
    lineage: ExecutionLineage
    checkpoint_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ExecutionRecoveryReplayResult:
    format: str
    work_order_identity: str
    resumed_from_sequence: int
    latest_sequence: int
    delta_receipts: tuple
    latest_checkpoint: ExecutionRecoveryCheckpoint
    replay_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


def _envelope_digest(env: RunResultEnvelope) -> str:
    return sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'RunResultEnvelope',
        'result_identity': env.result_identity,
        'work_order_identity': env.work_order_identity,
        'run_identity': env.run_identity,
        'parent_identity': env.parent_identity,
        'terminal_phase': env.terminal_phase,
        'payload_digest': env.payload_digest,
        'data_handling_outcome': env.data_handling_outcome,
        'artifact_eligibility_ref': (
            asdict(env.artifact_eligibility_ref) if env.artifact_eligibility_ref is not None else None
        ),
        'lineage': asdict(env.lineage),
    }))


def seal_result_envelope(
    *,
    result_identity: str,
    work_order_identity: str,
    run_identity: str,
    parent_identity: Optional[str],
    terminal_phase: str,
    payload_digest: str,
    data_handling_outcome: str,
    lineage: ExecutionLineage,
    artifact_eligibility_ref: Optional[Ref] = None,
) -> RunResultEnvelope:
    _require(type(result_identity) is str and _token(result_identity), 'b04-result-id')
    _require(type(work_order_identity) is str and _token(work_order_identity), 'b04-wo-id')
    _require(type(run_identity) is str and _token(run_identity), 'b04-run-id')
    _require(
        parent_identity is None or (type(parent_identity) is str and _token(parent_identity)),
        'b04-parent-id',
    )
    _require(type(terminal_phase) is str and terminal_phase in TERMINAL_PHASES, 'b04-terminal-phase')
    _require(_sha256_token(payload_digest), 'b04-payload-digest')
    _require(
        type(data_handling_outcome) is str and data_handling_outcome in DATA_HANDLING_OUTCOMES,
        'b04-data-handling-outcome',
    )
    _require(artifact_eligibility_ref is None or _ref(artifact_eligibility_ref), 'b04-artifact-ref')
    _require(_lineage_valid(lineage), 'b04-lineage')
    draft = RunResultEnvelope(
        format=CONTINUATION_FORMAT,
        result_identity=result_identity,
        work_order_identity=work_order_identity,
        run_identity=run_identity,
        parent_identity=parent_identity,
        terminal_phase=terminal_phase,
        payload_digest=payload_digest,
        data_handling_outcome=data_handling_outcome,
        artifact_eligibility_ref=artifact_eligibility_ref,
        lineage=lineage,
        envelope_digest='',
    )
    return RunResultEnvelope(
        format=CONTINUATION_FORMAT,
        result_identity=result_identity,
        work_order_identity=work_order_identity,
        run_identity=run_identity,
        parent_identity=parent_identity,
        terminal_phase=terminal_phase,
        payload_digest=payload_digest,
        data_handling_outcome=data_handling_outcome,
        artifact_eligibility_ref=artifact_eligibility_ref,
        lineage=lineage,
        envelope_digest=_envelope_digest(draft),
    )


def _consumed_digest(item: ConsumedRunResult) -> str:
    return sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'ConsumedRunResult',
        'result_identity': item.result_identity,
        'work_order_identity': item.work_order_identity,
        'run_identity': item.run_identity,
        'parent_identity': item.parent_identity,
        'terminal_phase': item.terminal_phase,
        'payload_digest': item.payload_digest,
        'consumption_status': item.consumption_status,
        'consumable': item.consumable,
        'lineage': asdict(item.lineage),
        'source_envelope_digest': item.source_envelope_digest,
    }))


def consume_run_result(
    run_state: AgentRunState,
    envelope: RunResultEnvelope,
    *,
    expected_parent_identity: Optional[str] = None,
) -> ConsumedRunResult:
    """Validate and consume a terminal run's cross-owner result (execution & child result consumption)."""
    _validate_run_state(run_state)
    _require(type(envelope) is RunResultEnvelope, 'b04-envelope-type')
    _require(envelope.format == CONTINUATION_FORMAT, 'b04-envelope-format')
    _require(
        envelope.authoritative_writer_created is False
        and envelope.execution_mutated is False
        and envelope.billing_settled is False
        and envelope.cleanup_settled is False
        and envelope.operation_authorization_created is False,
        'b04-envelope-maturity',
    )
    _require(
        _sha256_token(envelope.envelope_digest) and envelope.envelope_digest == _envelope_digest(envelope),
        'b04-envelope-digest-mismatch',
    )
    _require(type(envelope.result_identity) is str and _token(envelope.result_identity), 'b04-result-id')
    _require(_sha256_token(envelope.payload_digest), 'b04-payload-digest')
    _require(
        envelope.artifact_eligibility_ref is None or _ref(envelope.artifact_eligibility_ref),
        'b04-artifact-ref',
    )
    _require(
        type(envelope.data_handling_outcome) is str
        and envelope.data_handling_outcome in DATA_HANDLING_OUTCOMES,
        'b04-data-handling-outcome',
    )
    _require(run_state.phase in TERMINAL_PHASES, 'b04-run-not-terminal')
    _require(envelope.lineage == run_state.lineage, 'b04-result-lineage-mismatch')
    _require(envelope.work_order_identity == run_state.work_order_identity, 'b04-result-wo-mismatch')
    _require(envelope.run_identity == run_state.identity, 'b04-result-run-mismatch')
    _require(envelope.parent_identity == run_state.parent_identity, 'b04-result-parent-mismatch')
    if expected_parent_identity is not None:
        _require(run_state.parent_identity == expected_parent_identity, 'b04-child-parent-mismatch')
    _require(envelope.terminal_phase == run_state.phase, 'b04-result-phase-mismatch')

    if envelope.data_handling_outcome == 'denied':
        status = 'blocked_by_denied'
        consumable = False
    elif envelope.data_handling_outcome == 'unresolved':
        status = 'blocked_by_unresolved'
        consumable = False
    elif envelope.data_handling_outcome in ('allowed', 'redacted'):
        status = 'consumed'
        consumable = True
    else:
        raise ValueError('b04-data-handling-outcome')

    draft = ConsumedRunResult(
        format=CONTINUATION_FORMAT,
        result_identity=envelope.result_identity,
        work_order_identity=envelope.work_order_identity,
        run_identity=envelope.run_identity,
        parent_identity=envelope.parent_identity,
        terminal_phase=envelope.terminal_phase,
        payload_digest=envelope.payload_digest,
        consumption_status=status,
        consumable=consumable,
        lineage=envelope.lineage,
        source_envelope_digest=envelope.envelope_digest,
        consumption_digest='',
    )
    return ConsumedRunResult(
        format=CONTINUATION_FORMAT,
        result_identity=draft.result_identity,
        work_order_identity=draft.work_order_identity,
        run_identity=draft.run_identity,
        parent_identity=draft.parent_identity,
        terminal_phase=draft.terminal_phase,
        payload_digest=draft.payload_digest,
        consumption_status=status,
        consumable=consumable,
        lineage=draft.lineage,
        source_envelope_digest=draft.source_envelope_digest,
        consumption_digest=_consumed_digest(draft),
    )


def _continuation_digest(dec: ParentContinuationDecision) -> str:
    return sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'ParentContinuationDecision',
        'work_order_identity': dec.work_order_identity,
        'parent_identity': dec.parent_identity,
        'child_identities': list(dec.child_identities),
        'child_failure_policy': dec.child_failure_policy,
        'continuation_action': dec.continuation_action,
        'consumed_child_digests': [[k, v] for k, v in dec.consumed_child_digests],
        'failed_or_cancelled_children': list(dec.failed_or_cancelled_children),
        'unresolved_children': list(dec.unresolved_children),
        'denied_children': list(dec.denied_children),
        'pending_children': list(dec.pending_children),
        'lineage': asdict(dec.lineage),
    }))


def evaluate_parent_continuation(
    parent_state: AgentRunState,
    child_states,
    consumed_results,
    *,
    child_failure_policy: str = 'fail_fast',
) -> ParentContinuationDecision:
    """Evaluate parent continuation & terminal gating matrix over direct children and their consumed results."""
    _validate_run_state(parent_state)
    _require(parent_state.phase not in ('succeeded', 'failed'), 'b04-parent-already-terminal')
    _require(type(child_failure_policy) is str and child_failure_policy in FAILURE_POLICIES, 'b04-failure-policy')
    _require(type(child_states) in (tuple, list), 'b04-children-type')
    _require(type(consumed_results) in (tuple, list), 'b04-consumed-type')

    children_by_id = {}
    for child in child_states:
        _validate_run_state(child)
        _require(child.role == 'child' and child.parent_identity == parent_state.identity, 'b04-not-direct-child')
        _require(child.work_order_identity == parent_state.work_order_identity, 'b04-child-wo-mismatch')
        _require(child.lineage == parent_state.lineage, 'b04-child-lineage-mismatch')
        _require(child.identity not in children_by_id, 'b04-duplicate-child')
        children_by_id[child.identity] = child

    consumed_by_id = {}
    for item in consumed_results:
        _require(type(item) is ConsumedRunResult and item.format == CONTINUATION_FORMAT, 'b04-consumed-item')
        _require(
            _sha256_token(item.consumption_digest) and item.consumption_digest == _consumed_digest(item),
            'b04-consumed-digest-mismatch',
        )
        _require(item.consumption_status in CONSUMPTION_STATUSES, 'b04-consumed-status')
        _require(item.consumable == (item.consumption_status == 'consumed'), 'b04-consumed-inconsistent')
        _require(item.run_identity in children_by_id, 'b04-consumed-unknown-child')
        _require(item.run_identity not in consumed_by_id, 'b04-consumed-duplicate-child')
        child = children_by_id[item.run_identity]
        _require(
            item.terminal_phase in TERMINAL_PHASES and child.phase in TERMINAL_PHASES,
            'b04-consumed-non-terminal',
        )
        _require(
            item.lineage == parent_state.lineage
            and item.work_order_identity == parent_state.work_order_identity
            and item.parent_identity == parent_state.identity
            and item.terminal_phase == child.phase,
            'b04-consumed-child-mismatch',
        )
        consumed_by_id[item.run_identity] = item

    child_ids = tuple(sorted(children_by_id.keys()))
    unresolved = tuple(sorted(
        {cid for cid, c in children_by_id.items() if c.phase == 'unresolved'}
        | {cid for cid, r in consumed_by_id.items() if r.consumption_status == 'blocked_by_unresolved'}
    ))
    denied = tuple(sorted(cid for cid, r in consumed_by_id.items() if r.consumption_status == 'blocked_by_denied'))
    failed_or_cancelled = tuple(sorted(
        cid for cid, c in children_by_id.items() if c.phase in ('failed', 'cancelled')
    ))
    pending = tuple(sorted(
        cid for cid, c in children_by_id.items()
        if cid not in unresolved and (c.phase not in TERMINAL_PHASES or cid not in consumed_by_id)
    ))
    consumed_digests = tuple(
        (cid, consumed_by_id[cid].consumption_digest)
        for cid in sorted(consumed_by_id.keys())
        if consumed_by_id[cid].consumable
    )

    if unresolved or parent_state.phase == 'unresolved':
        action = 'block_unresolved'
    elif denied:
        action = 'block_denied'
    elif parent_state.cancellation_requested or parent_state.phase == 'cancelled':
        action = 'halt_cancelled'
    elif child_failure_policy == 'fail_fast' and failed_or_cancelled:
        action = 'fail_parent_from_child_terminal'
    elif pending:
        action = 'await_children'
    elif failed_or_cancelled:
        action = 'propagate_child_terminal'
    else:
        action = 'resume_parent'

    draft = ParentContinuationDecision(
        format=CONTINUATION_FORMAT,
        work_order_identity=parent_state.work_order_identity,
        parent_identity=parent_state.identity,
        child_identities=child_ids,
        child_failure_policy=child_failure_policy,
        continuation_action=action,
        consumed_child_digests=consumed_digests,
        failed_or_cancelled_children=failed_or_cancelled,
        unresolved_children=unresolved,
        denied_children=denied,
        pending_children=pending,
        lineage=parent_state.lineage,
        decision_digest='',
    )
    return ParentContinuationDecision(
        format=CONTINUATION_FORMAT,
        work_order_identity=draft.work_order_identity,
        parent_identity=draft.parent_identity,
        child_identities=draft.child_identities,
        child_failure_policy=draft.child_failure_policy,
        continuation_action=draft.continuation_action,
        consumed_child_digests=draft.consumed_child_digests,
        failed_or_cancelled_children=draft.failed_or_cancelled_children,
        unresolved_children=draft.unresolved_children,
        denied_children=draft.denied_children,
        pending_children=draft.pending_children,
        lineage=draft.lineage,
        decision_digest=_continuation_digest(draft),
    )


def build_parent_own_result(
    parent_state: AgentRunState,
    continuation: ParentContinuationDecision,
    *,
    result_identity: str,
    payload_digest: str,
    data_handling_outcome: str,
) -> ParentOwnResult:
    """Build a sealed parent own-result only when continuation resumed cleanly and handling allows it."""
    _validate_run_state(parent_state)
    _require(type(continuation) is ParentContinuationDecision and continuation.format == CONTINUATION_FORMAT,
             'b04-continuation-type')
    _require(
        _sha256_token(continuation.decision_digest)
        and continuation.decision_digest == _continuation_digest(continuation),
        'b04-continuation-digest-mismatch',
    )
    _require(
        continuation.work_order_identity == parent_state.work_order_identity
        and continuation.parent_identity == parent_state.identity
        and continuation.lineage == parent_state.lineage,
        'b04-continuation-parent-mismatch',
    )
    _require(continuation.continuation_action == 'resume_parent', 'b04-parent-continuation-not-resumed')
    _require(parent_state.phase == 'succeeded' and not parent_state.cancellation_requested,
             'b04-parent-not-succeeded')
    _require(type(result_identity) is str and _token(result_identity), 'b04-result-id')
    _require(_sha256_token(payload_digest), 'b04-payload-digest')
    _require(
        type(data_handling_outcome) is str and data_handling_outcome in ('allowed', 'redacted'),
        'b04-parent-own-result-blocked',
    )
    digest = sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'ParentOwnResult',
        'result_identity': result_identity,
        'work_order_identity': parent_state.work_order_identity,
        'parent_identity': parent_state.identity,
        'terminal_phase': parent_state.phase,
        'payload_digest': payload_digest,
        'data_handling_outcome': data_handling_outcome,
        'consumed_child_digests': [[k, v] for k, v in continuation.consumed_child_digests],
        'continuation_digest': continuation.decision_digest,
        'lineage': asdict(parent_state.lineage),
    }))
    return ParentOwnResult(
        format=CONTINUATION_FORMAT,
        result_identity=result_identity,
        work_order_identity=parent_state.work_order_identity,
        parent_identity=parent_state.identity,
        terminal_phase=parent_state.phase,
        payload_digest=payload_digest,
        data_handling_outcome=data_handling_outcome,
        consumed_child_digests=continuation.consumed_child_digests,
        continuation_digest=continuation.decision_digest,
        lineage=parent_state.lineage,
        own_result_digest=digest,
    )


def evaluate_parent_revocation_suspension(
    parent_state: AgentRunState,
    premise: RevocationSuspensionPremise,
) -> ParentControlBridgeDecision:
    """Evaluate monotonic parent revocation/cancellation vs reversible suspension."""
    _validate_run_state(parent_state)
    _require(parent_state.phase not in ('succeeded', 'failed', 'unresolved'), 'b04-parent-not-controllable')
    _require(type(premise) is RevocationSuspensionPremise, 'b04-control-premise-type')
    _require(
        type(premise.grant_revoked) is bool
        and type(premise.admission_revoked) is bool
        and type(premise.suspend_requested) is bool
        and type(premise.cancel_requested) is bool
        and type(premise.fence_epoch) is int and premise.fence_epoch >= 1,
        'b04-control-premise-fields',
    )
    _require(
        premise.work_order_identity == parent_state.work_order_identity
        and premise.parent_identity == parent_state.identity
        and premise.lineage == parent_state.lineage,
        'b04-control-premise-mismatch',
    )

    if (
        premise.grant_revoked
        or premise.admission_revoked
        or premise.cancel_requested
        or parent_state.cancellation_requested
        or parent_state.phase == 'cancelled'
    ):
        action = 'force_cancel_irreversible'
        resume_allowed = False
    elif premise.suspend_requested or parent_state.phase == 'suspended':
        action = 'hold_suspended'
        resume_allowed = True
    else:
        action = 'continue_active'
        resume_allowed = True

    digest = sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'ParentControlBridgeDecision',
        'work_order_identity': parent_state.work_order_identity,
        'parent_identity': parent_state.identity,
        'control_action': action,
        'resume_allowed': resume_allowed,
        'fence_epoch': premise.fence_epoch,
        'lineage': asdict(parent_state.lineage),
    }))
    return ParentControlBridgeDecision(
        format=CONTINUATION_FORMAT,
        work_order_identity=parent_state.work_order_identity,
        parent_identity=parent_state.identity,
        control_action=action,
        resume_allowed=resume_allowed,
        fence_epoch=premise.fence_epoch,
        lineage=parent_state.lineage,
        decision_digest=digest,
    )


def _fence_evidence_digest(ev: B15FenceEvidence) -> str:
    return sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'B15FenceEvidence',
        'resource_key_ref': asdict(ev.resource_key_ref),
        'fence_token': ev.fence_token,
        'cleanup_state': ev.cleanup_state,
        'has_unknown_effects': ev.has_unknown_effects,
        'lineage': asdict(ev.lineage),
    }))


def seal_b15_fence_evidence(
    *,
    resource_key_ref: Ref,
    fence_token: int,
    cleanup_state: str,
    has_unknown_effects: bool,
    lineage: ExecutionLineage,
) -> B15FenceEvidence:
    _require(_ref(resource_key_ref), 'b04-fence-resource-ref')
    _require(type(fence_token) is int and fence_token >= 1, 'b04-fence-token')
    _require(type(cleanup_state) is str and cleanup_state in CLEANUP_STATES, 'b04-fence-cleanup-state')
    _require(type(has_unknown_effects) is bool, 'b04-fence-unknown-flag')
    _require(_lineage_valid(lineage), 'b04-fence-lineage')
    draft = B15FenceEvidence(
        format=CONTINUATION_FORMAT,
        resource_key_ref=resource_key_ref,
        fence_token=fence_token,
        cleanup_state=cleanup_state,
        has_unknown_effects=has_unknown_effects,
        lineage=lineage,
        evidence_digest='',
    )
    return B15FenceEvidence(
        format=CONTINUATION_FORMAT,
        resource_key_ref=resource_key_ref,
        fence_token=fence_token,
        cleanup_state=cleanup_state,
        has_unknown_effects=has_unknown_effects,
        lineage=lineage,
        evidence_digest=_fence_evidence_digest(draft),
    )


def verify_parent_resource_fencing(
    parent_state: AgentRunState,
    fence_evidences,
) -> ParentResourceFencingDecision:
    """Wire B15 resource fencing & cleanup evidence into parent settle/reuse gating."""
    _validate_run_state(parent_state)
    _require(type(fence_evidences) in (tuple, list) and len(fence_evidences) >= 1, 'b04-fence-evidence-empty')

    seen_keys = set()
    blocking = []
    digests = []
    for ev in fence_evidences:
        _require(type(ev) is B15FenceEvidence and ev.format == CONTINUATION_FORMAT, 'b04-fence-evidence-type')
        _require(
            _sha256_token(ev.evidence_digest) and ev.evidence_digest == _fence_evidence_digest(ev),
            'b04-fence-evidence-digest-mismatch',
        )
        _require(_ref(ev.resource_key_ref), 'b04-fence-resource-ref')
        _require(type(ev.fence_token) is int and ev.fence_token >= 1, 'b04-fence-token')
        _require(type(ev.cleanup_state) is str and ev.cleanup_state in CLEANUP_STATES, 'b04-fence-cleanup-state')
        _require(type(ev.has_unknown_effects) is bool, 'b04-fence-unknown-flag')
        _require(ev.lineage == parent_state.lineage, 'b04-fence-lineage-mismatch')
        key = (ev.resource_key_ref.owner, ev.resource_key_ref.identity)
        _require(key not in seen_keys, 'b04-fence-duplicate-resource')
        seen_keys.add(key)
        digests.append(ev.evidence_digest)
        if ev.has_unknown_effects or ev.cleanup_state != 'confirmed_clean':
            blocking.append(ev.resource_key_ref.identity)

    blocking_tuple = tuple(sorted(blocking))
    digests_tuple = tuple(sorted(digests))
    if blocking_tuple:
        status = 'blocked_by_unfenced_or_unknown'
        allowed = False
    else:
        status = 'fenced_and_clean'
        allowed = True

    decision_digest = sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'ParentResourceFencingDecision',
        'work_order_identity': parent_state.work_order_identity,
        'parent_identity': parent_state.identity,
        'fencing_status': status,
        'reuse_and_settle_allowed': allowed,
        'blocking_resource_keys': list(blocking_tuple),
        'checked_evidence_digests': list(digests_tuple),
        'lineage': asdict(parent_state.lineage),
    }))
    return ParentResourceFencingDecision(
        format=CONTINUATION_FORMAT,
        work_order_identity=parent_state.work_order_identity,
        parent_identity=parent_state.identity,
        fencing_status=status,
        reuse_and_settle_allowed=allowed,
        blocking_resource_keys=blocking_tuple,
        checked_evidence_digests=digests_tuple,
        lineage=parent_state.lineage,
        decision_digest=decision_digest,
    )


def _recovery_checkpoint_digest(cp: ExecutionRecoveryCheckpoint) -> str:
    return sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'ExecutionRecoveryCheckpoint',
        'work_order_identity': cp.work_order_identity,
        'as_of_sequence': cp.as_of_sequence,
        'last_event_ref': asdict(cp.last_event_ref),
        'work_order_phase': cp.work_order_phase,
        'run_phases': [[rid, phase] for rid, phase in cp.run_phases],
        'lineage': asdict(cp.lineage),
    }))


def build_execution_recovery_checkpoint(
    receipts,
    *,
    work_order_identity: str,
    lineage: ExecutionLineage,
) -> ExecutionRecoveryCheckpoint:
    """Build a sealed checkpoint from a contiguous BP01 ExecutionReceipt history prefix."""
    _require(type(work_order_identity) is str and _token(work_order_identity), 'recovery-wo-id')
    _require(_lineage_valid(lineage), 'recovery-lineage')
    _require(type(receipts) in (tuple, list) and len(receipts) >= 1, 'recovery-empty-receipts')

    wo_phase = None
    runs = {}
    last_ref = None
    seen_event_ids = set()
    for receipt in receipts:
        _require(type(receipt) is ExecutionReceipt, 'recovery-receipt-type')
        _require(_bp01_ref(receipt.reference), 'recovery-receipt-ref')
        _require(receipt.reference.identity not in seen_event_ids, 'recovery-duplicate-event')
        seen_event_ids.add(receipt.reference.identity)
        _require(type(receipt.work_order) is WorkOrderState, 'recovery-wo-type')
        _require(receipt.work_order.lineage == lineage, 'recovery-lineage-mismatch')
        last_ref = receipt.reference
        if receipt.work_order.identity == work_order_identity:
            wo_phase = receipt.work_order.phase
            for r in receipt.affected_runs:
                _validate_run_state(r)
                _require(r.lineage == lineage and r.work_order_identity == work_order_identity,
                         'recovery-run-mismatch')
                runs[r.identity] = r.phase

    _require(wo_phase is not None and last_ref is not None, 'recovery-wo-not-found')
    run_phases = tuple(sorted(runs.items(), key=lambda pair: pair[0]))
    draft = ExecutionRecoveryCheckpoint(
        format=CONTINUATION_FORMAT,
        work_order_identity=work_order_identity,
        as_of_sequence=len(receipts),
        last_event_ref=last_ref,
        work_order_phase=wo_phase,
        run_phases=run_phases,
        lineage=lineage,
        checkpoint_digest='',
    )
    return ExecutionRecoveryCheckpoint(
        format=CONTINUATION_FORMAT,
        work_order_identity=draft.work_order_identity,
        as_of_sequence=draft.as_of_sequence,
        last_event_ref=draft.last_event_ref,
        work_order_phase=draft.work_order_phase,
        run_phases=draft.run_phases,
        lineage=draft.lineage,
        checkpoint_digest=_recovery_checkpoint_digest(draft),
    )


def verify_execution_recovery_replay(
    checkpoint: ExecutionRecoveryCheckpoint,
    receipts,
) -> ExecutionRecoveryReplayResult:
    """Verify full BP01 history replay matches a prior recovery checkpoint and return delta receipts."""
    _require(type(checkpoint) is ExecutionRecoveryCheckpoint and checkpoint.format == CONTINUATION_FORMAT,
             'recovery-checkpoint-type')
    _require(
        _sha256_token(checkpoint.checkpoint_digest)
        and checkpoint.checkpoint_digest == _recovery_checkpoint_digest(checkpoint),
        'recovery-checkpoint-digest-mismatch',
    )
    _require(type(receipts) in (tuple, list) and len(receipts) >= 1, 'recovery-empty-receipts')
    if len(receipts) < checkpoint.as_of_sequence:
        raise ValueError('recovery-history-truncated')

    prefix_cp = build_execution_recovery_checkpoint(
        receipts[:checkpoint.as_of_sequence],
        work_order_identity=checkpoint.work_order_identity,
        lineage=checkpoint.lineage,
    )
    if prefix_cp.checkpoint_digest != checkpoint.checkpoint_digest:
        raise ValueError('recovery-prefix-diverged')

    latest_cp = build_execution_recovery_checkpoint(
        receipts,
        work_order_identity=checkpoint.work_order_identity,
        lineage=checkpoint.lineage,
    )
    delta = tuple(receipts[checkpoint.as_of_sequence:])
    replay_digest = sha256_digest(canonical_json({
        'format': CONTINUATION_FORMAT,
        'kind': 'ExecutionRecoveryReplayResult',
        'work_order_identity': checkpoint.work_order_identity,
        'resumed_from_sequence': checkpoint.as_of_sequence,
        'latest_sequence': latest_cp.as_of_sequence,
        'prior_checkpoint_digest': checkpoint.checkpoint_digest,
        'latest_checkpoint_digest': latest_cp.checkpoint_digest,
        'delta_event_ids': [r.reference.identity for r in delta],
    }))
    return ExecutionRecoveryReplayResult(
        format=CONTINUATION_FORMAT,
        work_order_identity=checkpoint.work_order_identity,
        resumed_from_sequence=checkpoint.as_of_sequence,
        latest_sequence=latest_cp.as_of_sequence,
        delta_receipts=delta,
        latest_checkpoint=latest_cp,
        replay_digest=replay_digest,
    )
