"""Derived-only B04 <-> Workspace execution work admission & completion settlement bridge for r36.

Strictly zero-writer / derived-only:
- Zero SQLite writes and zero state mutation in BP01 or Workspace Resource Lifecycle Authority.
- Covers the final 2 B04 Workspace integration candidates:
  1. workspace_work_v1: verify_workspace_work_admission
  2. execution_completion_v1: verify_execution_completion_settlement
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from approval_use_r36.allocation import Boundary, Ref, _boundary
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from . import merge_admissions as merge
from . import workspace_lease_store as wls


EXECUTION_BRIDGE_FORMAT = 'r36-b04-workspace-execution-bridge-v1'
BP01_WORK_PHASES = frozenset(('pending', 'running', 'suspended', 'cancelling', 'succeeded', 'failed', 'cancelled', 'unresolved'))
WORKSPACE_COMPLETION_OUTCOMES = frozenset(('committed', 'aborted', 'revoked'))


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


def _verify_allocation_record(alloc: wls.WorkspaceAllocationRecord):
    _require(type(alloc) is wls.WorkspaceAllocationRecord and alloc.format == wls.LEASE_STORE_FORMAT,
             'work-allocation-type')
    expected = wls._allocation_digest(
        workspace=alloc.workspace,
        lease_binding=alloc.lease_binding,
        boundary=alloc.boundary,
        allowed_scope_prefixes=alloc.allowed_scope_prefixes,
        valid_from=alloc.valid_from,
        expires_at=alloc.expires_at,
        state=alloc.state,
        issued_at=alloc.issued_at,
        released_at=alloc.released_at,
        release_reason=alloc.release_reason,
    )
    _require(alloc.record_digest == expected, 'work-allocation-digest-mismatch')


def _verify_use_record(use: wls.WorkspaceLeaseUseRecord):
    _require(type(use) is wls.WorkspaceLeaseUseRecord and use.format == wls.LEASE_STORE_FORMAT, 'work-use-type')
    expected = wls._use_digest(
        use_ref=use.use_ref,
        workspace=use.workspace,
        allocation_ref=use.allocation_ref,
        lease_ref=use.lease_ref,
        holder_ref=use.holder_ref,
        generation=use.generation,
        fencing_token=use.fencing_token,
        boundary=use.boundary,
        work_order=use.work_order,
        originating_run=use.originating_run,
        assignment_ref=use.assignment_ref,
        claimed_resource_paths=use.claimed_resource_paths,
        state=use.state,
        admitted_at=use.admitted_at,
        settled_at=use.settled_at,
    )
    _require(use.record_digest == expected, 'work-use-digest-mismatch')


@dataclass(frozen=True)
class Bp01WorkspaceWorkPremise:
    format: str
    work_order: Ref
    originating_run: Ref
    assignment_ref: Ref
    bp01_phase: str
    cancellation_requested: bool
    boundary: Boundary
    execution_cut_ref: Ref
    premise_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class WorkspaceWorkAdmissionDecision:
    format: str
    workspace: Ref
    allocation_ref: Ref
    use_ref: Ref
    work_order: Ref
    originating_run: Ref
    assignment_ref: Ref
    generation: int
    fencing_token: str
    boundary: Boundary
    checked_at: int
    admitted: bool
    decision_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class Bp01CompletionSettlementPremise:
    format: str
    work_order: Ref
    originating_run: Ref
    assignment_ref: Ref
    use_ref: Ref
    merge_receipt_ref: Ref
    workspace_outcome: str
    boundary: Boundary
    premise_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ExecutionCompletionBridgeDecision:
    format: str
    workspace: Ref
    use_ref: Ref
    work_order: Ref
    originating_run: Ref
    assignment_ref: Ref
    merge_receipt_ref: Ref
    workspace_outcome: str
    bp01_settlement_action: str
    boundary: Boundary
    decision_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


def _work_premise_digest(p: Bp01WorkspaceWorkPremise) -> str:
    return sha256_digest(canonical_json({
        'format': EXECUTION_BRIDGE_FORMAT,
        'kind': 'Bp01WorkspaceWorkPremise',
        'work_order': asdict(p.work_order),
        'originating_run': asdict(p.originating_run),
        'assignment_ref': asdict(p.assignment_ref),
        'bp01_phase': p.bp01_phase,
        'cancellation_requested': p.cancellation_requested,
        'boundary': asdict(p.boundary),
        'execution_cut_ref': asdict(p.execution_cut_ref),
    }))


def seal_workspace_work_premise(
    *,
    work_order: Ref,
    originating_run: Ref,
    assignment_ref: Ref,
    bp01_phase: str,
    cancellation_requested: bool,
    boundary: Boundary,
    execution_cut_ref: Ref,
) -> Bp01WorkspaceWorkPremise:
    _require(merge._ref(work_order, merge.EXECUTION), 'work-bp01-wo-ref')
    _require(merge._ref(originating_run, merge.EXECUTION), 'work-bp01-run-ref')
    _require(merge._ref(execution_cut_ref, merge.EXECUTION), 'work-bp01-cut-ref')
    _require(merge._ref(assignment_ref, merge.CONTEXT), 'work-assignment-ref')
    _require(type(bp01_phase) is str and bp01_phase in BP01_WORK_PHASES, 'work-bp01-phase')
    _require(type(cancellation_requested) is bool, 'work-cancel-flag')
    _require(_boundary(boundary), 'work-boundary')
    draft = Bp01WorkspaceWorkPremise(
        format=EXECUTION_BRIDGE_FORMAT,
        work_order=work_order,
        originating_run=originating_run,
        assignment_ref=assignment_ref,
        bp01_phase=bp01_phase,
        cancellation_requested=cancellation_requested,
        boundary=boundary,
        execution_cut_ref=execution_cut_ref,
        premise_digest='',
    )
    return Bp01WorkspaceWorkPremise(
        format=EXECUTION_BRIDGE_FORMAT,
        work_order=work_order,
        originating_run=originating_run,
        assignment_ref=assignment_ref,
        bp01_phase=bp01_phase,
        cancellation_requested=cancellation_requested,
        boundary=boundary,
        execution_cut_ref=execution_cut_ref,
        premise_digest=_work_premise_digest(draft),
    )


def verify_workspace_work_admission(
    premise: Bp01WorkspaceWorkPremise,
    allocation: wls.WorkspaceAllocationRecord,
    lease_use: wls.WorkspaceLeaseUseRecord,
    *,
    now: int,
) -> WorkspaceWorkAdmissionDecision:
    """Zero-writer BP01 <-> Workspace work admission verification (workspace_work_v1)."""
    _require(type(premise) is Bp01WorkspaceWorkPremise and premise.format == EXECUTION_BRIDGE_FORMAT,
             'work-premise-type')
    _require(
        _sha256_token(premise.premise_digest) and premise.premise_digest == _work_premise_digest(premise),
        'work-premise-digest-mismatch',
    )
    _require(merge._ref(premise.execution_cut_ref, merge.EXECUTION), 'work-bp01-cut-ref')
    _require(wls._valid_tick(now), 'work-window-inactive')
    _verify_allocation_record(allocation)
    _verify_use_record(lease_use)

    _require(allocation.state == 'active', 'work-allocation-inactive')
    _require(allocation.valid_from <= now < allocation.expires_at, 'work-window-inactive')
    _require(lease_use.state == 'admitted', 'work-use-not-admitted')
    _require(
        lease_use.allocation_ref == allocation.lease_binding.allocation
        and lease_use.lease_ref == allocation.lease_binding.lease
        and lease_use.holder_ref == allocation.lease_binding.holder
        and lease_use.generation == allocation.lease_binding.generation
        and lease_use.fencing_token == allocation.lease_binding.fencing_token
        and lease_use.workspace == allocation.workspace,
        'work-allocation-use-mismatch',
    )
    _require(
        premise.boundary == allocation.boundary and premise.boundary == lease_use.boundary,
        'work-boundary-mismatch',
    )
    _require(
        premise.work_order == lease_use.work_order
        and premise.originating_run == lease_use.originating_run
        and premise.assignment_ref == lease_use.assignment_ref,
        'work-causal-mismatch',
    )
    _require(
        premise.bp01_phase == 'running' and premise.cancellation_requested is False,
        'work-bp01-not-runnable',
    )

    digest = sha256_digest(canonical_json({
        'format': EXECUTION_BRIDGE_FORMAT,
        'kind': 'WorkspaceWorkAdmissionDecision',
        'workspace': asdict(allocation.workspace),
        'allocation_ref': asdict(allocation.lease_binding.allocation),
        'use_ref': asdict(lease_use.use_ref),
        'work_order': asdict(premise.work_order),
        'originating_run': asdict(premise.originating_run),
        'assignment_ref': asdict(premise.assignment_ref),
        'generation': lease_use.generation,
        'fencing_token': lease_use.fencing_token,
        'boundary': asdict(premise.boundary),
        'checked_at': now,
        'admitted': True,
    }))
    return WorkspaceWorkAdmissionDecision(
        format=EXECUTION_BRIDGE_FORMAT,
        workspace=allocation.workspace,
        allocation_ref=allocation.lease_binding.allocation,
        use_ref=lease_use.use_ref,
        work_order=premise.work_order,
        originating_run=premise.originating_run,
        assignment_ref=premise.assignment_ref,
        generation=lease_use.generation,
        fencing_token=lease_use.fencing_token,
        boundary=premise.boundary,
        checked_at=now,
        admitted=True,
        decision_digest=digest,
    )


def _completion_premise_digest(p: Bp01CompletionSettlementPremise) -> str:
    return sha256_digest(canonical_json({
        'format': EXECUTION_BRIDGE_FORMAT,
        'kind': 'Bp01CompletionSettlementPremise',
        'work_order': asdict(p.work_order),
        'originating_run': asdict(p.originating_run),
        'assignment_ref': asdict(p.assignment_ref),
        'use_ref': asdict(p.use_ref),
        'merge_receipt_ref': asdict(p.merge_receipt_ref),
        'workspace_outcome': p.workspace_outcome,
        'boundary': asdict(p.boundary),
    }))


def seal_completion_premise(
    *,
    work_order: Ref,
    originating_run: Ref,
    assignment_ref: Ref,
    use_ref: Ref,
    merge_receipt_ref: Ref,
    workspace_outcome: str,
    boundary: Boundary,
) -> Bp01CompletionSettlementPremise:
    _require(merge._ref(work_order, merge.EXECUTION), 'completion-wo-ref')
    _require(merge._ref(originating_run, merge.EXECUTION), 'completion-run-ref')
    _require(merge._ref(assignment_ref, merge.CONTEXT), 'completion-assignment-ref')
    _require(merge._ref(use_ref, merge.RESOURCE), 'completion-use-ref')
    _require(merge._ref(merge_receipt_ref, merge.CONTEXT), 'completion-receipt-ref')
    _require(
        type(workspace_outcome) is str and workspace_outcome in WORKSPACE_COMPLETION_OUTCOMES,
        'completion-outcome',
    )
    _require(_boundary(boundary), 'completion-boundary')
    draft = Bp01CompletionSettlementPremise(
        format=EXECUTION_BRIDGE_FORMAT,
        work_order=work_order,
        originating_run=originating_run,
        assignment_ref=assignment_ref,
        use_ref=use_ref,
        merge_receipt_ref=merge_receipt_ref,
        workspace_outcome=workspace_outcome,
        boundary=boundary,
        premise_digest='',
    )
    return Bp01CompletionSettlementPremise(
        format=EXECUTION_BRIDGE_FORMAT,
        work_order=work_order,
        originating_run=originating_run,
        assignment_ref=assignment_ref,
        use_ref=use_ref,
        merge_receipt_ref=merge_receipt_ref,
        workspace_outcome=workspace_outcome,
        boundary=boundary,
        premise_digest=_completion_premise_digest(draft),
    )


def verify_execution_completion_settlement(
    premise: Bp01CompletionSettlementPremise,
    lease_use: wls.WorkspaceLeaseUseRecord,
) -> ExecutionCompletionBridgeDecision:
    """Zero-writer BP01 <-> Workspace completion settlement bridge (execution_completion_v1)."""
    _require(
        type(premise) is Bp01CompletionSettlementPremise and premise.format == EXECUTION_BRIDGE_FORMAT,
        'completion-premise-type',
    )
    _require(
        _sha256_token(premise.premise_digest)
        and premise.premise_digest == _completion_premise_digest(premise),
        'completion-premise-digest-mismatch',
    )
    _require(merge._ref(premise.merge_receipt_ref, merge.CONTEXT), 'completion-receipt-ref')
    _verify_use_record(lease_use)
    _require(lease_use.state in ('settled', 'revoked'), 'completion-use-not-settled')
    _require(premise.boundary == lease_use.boundary, 'completion-boundary-mismatch')
    _require(
        premise.use_ref == lease_use.use_ref
        and premise.work_order == lease_use.work_order
        and premise.originating_run == lease_use.originating_run
        and premise.assignment_ref == lease_use.assignment_ref,
        'completion-causal-mismatch',
    )
    if lease_use.state == 'settled':
        _require(premise.workspace_outcome in ('committed', 'aborted'), 'completion-outcome-use-mismatch')
        action = (
            'record_workspace_committed'
            if premise.workspace_outcome == 'committed'
            else 'record_workspace_aborted'
        )
    else:
        _require(premise.workspace_outcome == 'revoked', 'completion-outcome-use-mismatch')
        action = 'record_workspace_revoked'

    digest = sha256_digest(canonical_json({
        'format': EXECUTION_BRIDGE_FORMAT,
        'kind': 'ExecutionCompletionBridgeDecision',
        'workspace': asdict(lease_use.workspace),
        'use_ref': asdict(lease_use.use_ref),
        'work_order': asdict(premise.work_order),
        'originating_run': asdict(premise.originating_run),
        'assignment_ref': asdict(premise.assignment_ref),
        'merge_receipt_ref': asdict(premise.merge_receipt_ref),
        'workspace_outcome': premise.workspace_outcome,
        'bp01_settlement_action': action,
        'boundary': asdict(premise.boundary),
    }))
    return ExecutionCompletionBridgeDecision(
        format=EXECUTION_BRIDGE_FORMAT,
        workspace=lease_use.workspace,
        use_ref=lease_use.use_ref,
        work_order=premise.work_order,
        originating_run=premise.originating_run,
        assignment_ref=premise.assignment_ref,
        merge_receipt_ref=premise.merge_receipt_ref,
        workspace_outcome=premise.workspace_outcome,
        bp01_settlement_action=action,
        boundary=premise.boundary,
        decision_digest=digest,
    )
