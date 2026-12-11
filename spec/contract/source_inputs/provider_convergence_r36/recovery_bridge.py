"""Derived-only B15 BP01 <-> BP04 recovery bridge evaluator for r36 (recovery_bridge_v1).

Strictly read-only / zero-writer:
- Zero SQLite writes and zero state mutation in either BP01 or BP04.
- Evaluates a sealed BP01 execution premise against a valid BP04 ProviderConvergenceRecord.
- Enforces monotonic lease fence tokens, irreversible terminal settlement, and control-prevails-over-late-success.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from contract_subject_r36.artifact_result_store import _require
from data_handling_r36.common import DataLineage, lineage_valid, owner_ref
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from .convergence_store import (
    CONVERGENCE_OWNER,
    CONVERGENCE_STATES,
    ProviderConvergenceRecord,
    _sha256_token,
    provider_convergence_record_valid,
)


RECOVERY_BRIDGE_FORMAT = 'r36-b15-recovery-bridge-v1'
BP01_EXECUTION_OWNER = 'BP01 Execution Authority'

BP01_BRIDGE_PHASES = frozenset((
    'running',
    'suspended',
    'cancelling',
    'unresolved',
    'succeeded',
    'failed',
    'cancelled',
))
BRIDGE_ACTIONS = frozenset((
    'await_convergence',
    'hold_unknown_block_reuse',
    'settle_succeeded',
    'settle_failed',
    'settle_cancelled_or_failed',
))
TERMINAL_BRIDGE_ACTIONS = frozenset((
    'settle_succeeded',
    'settle_failed',
    'settle_cancelled_or_failed',
))


@dataclass(frozen=True)
class Bp01ExecutionBridgePremise:
    premise_identity: str
    work_order_ref: Ref
    run_ref: Ref
    operation_ref: Ref
    attempt_ref: Ref
    lease_fence_token: int
    bp01_phase: str
    control_requested: bool
    lineage: DataLineage
    cut_event_ref: Ref
    premise_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    bp01_mutated: bool = field(default=False, init=False)
    bp04_mutated: bool = field(default=False, init=False)
    permission_restored: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class RecoveryBridgeDecision:
    format: str
    premise_identity: str
    work_order_ref: Ref
    run_ref: Ref
    operation_ref: Ref
    attempt_ref: Ref
    convergence_ref: Ref
    convergence_state: str
    lease_fence_token: int
    control_enforced: bool
    bridge_action: str
    reuse_blocked: bool
    lineage: DataLineage
    premise_digest: str
    decision_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    bp01_mutated: bool = field(default=False, init=False)
    bp04_mutated: bool = field(default=False, init=False)
    permission_restored: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


def _premise_digest_body(
    *,
    premise_identity: str,
    work_order_ref: Ref,
    run_ref: Ref,
    operation_ref: Ref,
    attempt_ref: Ref,
    lease_fence_token: int,
    bp01_phase: str,
    control_requested: bool,
    lineage: DataLineage,
    cut_event_ref: Ref,
):
    return {
        'format': RECOVERY_BRIDGE_FORMAT,
        'kind': 'Bp01ExecutionBridgePremise',
        'premise_identity': premise_identity,
        'work_order_ref': asdict(work_order_ref),
        'run_ref': asdict(run_ref),
        'operation_ref': asdict(operation_ref),
        'attempt_ref': asdict(attempt_ref),
        'lease_fence_token': lease_fence_token,
        'bp01_phase': bp01_phase,
        'control_requested': control_requested,
        'lineage': asdict(lineage),
        'cut_event_ref': asdict(cut_event_ref),
    }


def bridge_premise_digest(premise: Bp01ExecutionBridgePremise) -> str:
    return sha256_digest(canonical_json(_premise_digest_body(
        premise_identity=premise.premise_identity,
        work_order_ref=premise.work_order_ref,
        run_ref=premise.run_ref,
        operation_ref=premise.operation_ref,
        attempt_ref=premise.attempt_ref,
        lease_fence_token=premise.lease_fence_token,
        bp01_phase=premise.bp01_phase,
        control_requested=premise.control_requested,
        lineage=premise.lineage,
        cut_event_ref=premise.cut_event_ref,
    )))


def seal_bridge_premise(
    *,
    premise_identity: str,
    work_order_ref: Ref,
    run_ref: Ref,
    operation_ref: Ref,
    attempt_ref: Ref,
    lease_fence_token: int,
    bp01_phase: str,
    control_requested: bool,
    lineage: DataLineage,
    cut_event_ref: Ref,
) -> Bp01ExecutionBridgePremise:
    _require(type(premise_identity) is str and _token(premise_identity), 'bridge-premise-identity')
    _require(owner_ref(work_order_ref, BP01_EXECUTION_OWNER), 'bridge-work-order-ref')
    _require(owner_ref(run_ref, BP01_EXECUTION_OWNER), 'bridge-run-ref')
    _require(owner_ref(cut_event_ref, BP01_EXECUTION_OWNER), 'bridge-cut-ref')
    _require(_ref(operation_ref) and _ref(attempt_ref), 'bridge-operation-ref')
    _require(type(lease_fence_token) is int and lease_fence_token >= 1, 'bridge-fence-token')
    _require(type(bp01_phase) is str and bp01_phase in BP01_BRIDGE_PHASES, 'bridge-bp01-phase')
    _require(type(control_requested) is bool, 'bridge-control-requested')
    _require(
        not (bp01_phase in ('cancelling', 'cancelled') and not control_requested),
        'bridge-cancel-requires-control',
    )
    _require(lineage_valid(lineage), 'bridge-lineage')
    digest = sha256_digest(canonical_json(_premise_digest_body(
        premise_identity=premise_identity,
        work_order_ref=work_order_ref,
        run_ref=run_ref,
        operation_ref=operation_ref,
        attempt_ref=attempt_ref,
        lease_fence_token=lease_fence_token,
        bp01_phase=bp01_phase,
        control_requested=control_requested,
        lineage=lineage,
        cut_event_ref=cut_event_ref,
    )))
    return Bp01ExecutionBridgePremise(
        premise_identity=premise_identity,
        work_order_ref=work_order_ref,
        run_ref=run_ref,
        operation_ref=operation_ref,
        attempt_ref=attempt_ref,
        lease_fence_token=lease_fence_token,
        bp01_phase=bp01_phase,
        control_requested=control_requested,
        lineage=lineage,
        cut_event_ref=cut_event_ref,
        premise_digest=digest,
    )


def _validate_premise(premise: Bp01ExecutionBridgePremise):
    _require(type(premise) is Bp01ExecutionBridgePremise, 'bridge-premise-type')
    _require(type(premise.premise_identity) is str and _token(premise.premise_identity), 'bridge-premise-identity')
    _require(owner_ref(premise.work_order_ref, BP01_EXECUTION_OWNER), 'bridge-work-order-ref')
    _require(owner_ref(premise.run_ref, BP01_EXECUTION_OWNER), 'bridge-run-ref')
    _require(owner_ref(premise.cut_event_ref, BP01_EXECUTION_OWNER), 'bridge-cut-ref')
    _require(_ref(premise.operation_ref) and _ref(premise.attempt_ref), 'bridge-operation-ref')
    _require(type(premise.lease_fence_token) is int and premise.lease_fence_token >= 1, 'bridge-fence-token')
    _require(type(premise.bp01_phase) is str and premise.bp01_phase in BP01_BRIDGE_PHASES, 'bridge-bp01-phase')
    _require(type(premise.control_requested) is bool, 'bridge-control-requested')
    _require(
        not (premise.bp01_phase in ('cancelling', 'cancelled') and not premise.control_requested),
        'bridge-cancel-requires-control',
    )
    _require(lineage_valid(premise.lineage), 'bridge-lineage')
    _require(
        premise.authoritative_writer_created is False
        and premise.bp01_mutated is False
        and premise.bp04_mutated is False
        and premise.permission_restored is False
        and premise.cleanup_settled is False,
        'bridge-premise-maturity',
    )
    _require(
        type(premise.premise_digest) is str and premise.premise_digest == bridge_premise_digest(premise),
        'bridge-premise-digest-mismatch',
    )


def _decision_digest_body(
    *,
    premise_identity: str,
    work_order_ref: Ref,
    run_ref: Ref,
    operation_ref: Ref,
    attempt_ref: Ref,
    convergence_ref: Ref,
    convergence_state: str,
    lease_fence_token: int,
    control_enforced: bool,
    bridge_action: str,
    reuse_blocked: bool,
    lineage: DataLineage,
    premise_digest: str,
):
    return {
        'format': RECOVERY_BRIDGE_FORMAT,
        'kind': 'RecoveryBridgeDecision',
        'premise_identity': premise_identity,
        'work_order_ref': asdict(work_order_ref),
        'run_ref': asdict(run_ref),
        'operation_ref': asdict(operation_ref),
        'attempt_ref': asdict(attempt_ref),
        'convergence_ref': asdict(convergence_ref),
        'convergence_state': convergence_state,
        'lease_fence_token': lease_fence_token,
        'control_enforced': control_enforced,
        'bridge_action': bridge_action,
        'reuse_blocked': reuse_blocked,
        'lineage': asdict(lineage),
        'premise_digest': premise_digest,
    }


def _decision_digest(decision: RecoveryBridgeDecision) -> str:
    return sha256_digest(canonical_json(_decision_digest_body(
        premise_identity=decision.premise_identity,
        work_order_ref=decision.work_order_ref,
        run_ref=decision.run_ref,
        operation_ref=decision.operation_ref,
        attempt_ref=decision.attempt_ref,
        convergence_ref=decision.convergence_ref,
        convergence_state=decision.convergence_state,
        lease_fence_token=decision.lease_fence_token,
        control_enforced=decision.control_enforced,
        bridge_action=decision.bridge_action,
        reuse_blocked=decision.reuse_blocked,
        lineage=decision.lineage,
        premise_digest=decision.premise_digest,
    )))


def evaluate_recovery_bridge(
    premise: Bp01ExecutionBridgePremise,
    convergence_record: ProviderConvergenceRecord,
) -> RecoveryBridgeDecision:
    """Derive a zero-writer BP01 <-> BP04 recovery bridge decision from sealed inputs."""
    _validate_premise(premise)
    _require(provider_convergence_record_valid(convergence_record), 'bridge-convergence-invalid')
    _require(premise.lineage == convergence_record.lineage, 'bridge-lineage-mismatch')
    _require(
        premise.operation_ref == convergence_record.operation_ref
        and premise.attempt_ref == convergence_record.attempt_ref,
        'bridge-operation-mismatch',
    )
    _require(premise.lease_fence_token == convergence_record.lease_fence_token, 'bridge-fence-mismatch')

    control_enforced = bool(convergence_record.control_applied or premise.control_requested)
    state = convergence_record.state

    if convergence_record.pending_evidence:
        bridge_action = 'hold_unknown_block_reuse'
        reuse_blocked = True
    elif control_enforced:
        if state in ('control_stopped', 'reconciled_stopped', 'converged_failed', 'reconciled_failed'):
            bridge_action = 'settle_cancelled_or_failed'
            reuse_blocked = False
        else:
            # Includes pending, disagreement_unknown, or BP04 succeeded vs BP01 control_requested conflict
            bridge_action = 'hold_unknown_block_reuse'
            reuse_blocked = True
    else:
        if state in ('converged_succeeded', 'reconciled_succeeded'):
            bridge_action = 'settle_succeeded'
            reuse_blocked = False
        elif state in ('converged_failed', 'reconciled_failed'):
            bridge_action = 'settle_failed'
            reuse_blocked = False
        elif state in ('control_stopped', 'reconciled_stopped'):
            bridge_action = 'settle_cancelled_or_failed'
            reuse_blocked = False
        elif state == 'disagreement_unknown':
            bridge_action = 'hold_unknown_block_reuse'
            reuse_blocked = True
        else:
            bridge_action = 'await_convergence'
            reuse_blocked = True

    digest = sha256_digest(canonical_json(_decision_digest_body(
        premise_identity=premise.premise_identity,
        work_order_ref=premise.work_order_ref,
        run_ref=premise.run_ref,
        operation_ref=premise.operation_ref,
        attempt_ref=premise.attempt_ref,
        convergence_ref=convergence_record.reference,
        convergence_state=state,
        lease_fence_token=premise.lease_fence_token,
        control_enforced=control_enforced,
        bridge_action=bridge_action,
        reuse_blocked=reuse_blocked,
        lineage=premise.lineage,
        premise_digest=premise.premise_digest,
    )))
    return RecoveryBridgeDecision(
        format=RECOVERY_BRIDGE_FORMAT,
        premise_identity=premise.premise_identity,
        work_order_ref=premise.work_order_ref,
        run_ref=premise.run_ref,
        operation_ref=premise.operation_ref,
        attempt_ref=premise.attempt_ref,
        convergence_ref=convergence_record.reference,
        convergence_state=state,
        lease_fence_token=premise.lease_fence_token,
        control_enforced=control_enforced,
        bridge_action=bridge_action,
        reuse_blocked=reuse_blocked,
        lineage=premise.lineage,
        premise_digest=premise.premise_digest,
        decision_digest=digest,
    )


def _validate_decision(decision: RecoveryBridgeDecision):
    _require(type(decision) is RecoveryBridgeDecision, 'bridge-decision-type')
    _require(decision.format == RECOVERY_BRIDGE_FORMAT, 'bridge-decision-format')
    _require(type(decision.premise_identity) is str and _token(decision.premise_identity), 'bridge-decision-identity')
    _require(owner_ref(decision.work_order_ref, BP01_EXECUTION_OWNER), 'bridge-work-order-ref')
    _require(owner_ref(decision.run_ref, BP01_EXECUTION_OWNER), 'bridge-run-ref')
    _require(_ref(decision.operation_ref) and _ref(decision.attempt_ref), 'bridge-operation-ref')
    _require(owner_ref(decision.convergence_ref, CONVERGENCE_OWNER), 'bridge-convergence-ref')
    _require(
        type(decision.convergence_state) is str and decision.convergence_state in CONVERGENCE_STATES,
        'bridge-convergence-state',
    )
    _require(_sha256_token(decision.premise_digest), 'bridge-premise-digest-format')
    _require(type(decision.lease_fence_token) is int and decision.lease_fence_token >= 1, 'bridge-fence-token')
    _require(type(decision.control_enforced) is bool and type(decision.reuse_blocked) is bool, 'bridge-decision-flags')
    _require(type(decision.bridge_action) is str and decision.bridge_action in BRIDGE_ACTIONS, 'bridge-decision-action')
    _require(
        not (decision.control_enforced and decision.bridge_action == 'settle_succeeded'),
        'bridge-decision-inconsistent',
    )
    if decision.bridge_action in TERMINAL_BRIDGE_ACTIONS:
        _require(decision.reuse_blocked is False, 'bridge-decision-inconsistent')
    else:
        _require(decision.reuse_blocked is True, 'bridge-decision-inconsistent')
    _require(lineage_valid(decision.lineage), 'bridge-lineage')
    _require(
        decision.authoritative_writer_created is False
        and decision.bp01_mutated is False
        and decision.bp04_mutated is False
        and decision.permission_restored is False
        and decision.cleanup_settled is False,
        'bridge-decision-maturity',
    )
    _require(
        type(decision.decision_digest) is str and decision.decision_digest == _decision_digest(decision),
        'bridge-decision-digest-mismatch',
    )


def verify_recovery_bridge_transition(
    prior_decision: RecoveryBridgeDecision,
    current_decision: RecoveryBridgeDecision,
) -> bool:
    """Verify monotonic fence token, irreversible control, and irreversible terminal bridge settlement."""
    _validate_decision(prior_decision)
    _validate_decision(current_decision)
    _require(
        prior_decision.work_order_ref == current_decision.work_order_ref
        and prior_decision.run_ref == current_decision.run_ref
        and prior_decision.operation_ref == current_decision.operation_ref
        and prior_decision.attempt_ref == current_decision.attempt_ref
        and prior_decision.lineage == current_decision.lineage,
        'bridge-transition-scope-mismatch',
    )
    _require(
        current_decision.lease_fence_token >= prior_decision.lease_fence_token,
        'bridge-fence-regression',
    )
    if prior_decision.control_enforced:
        _require(current_decision.control_enforced, 'bridge-control-regression')
    if prior_decision.bridge_action in TERMINAL_BRIDGE_ACTIONS:
        _require(
            current_decision.bridge_action == prior_decision.bridge_action,
            'bridge-terminal-reversal',
        )
    return True
