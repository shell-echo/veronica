"""Compare protected input premises for one r36 Workspace merge."""

from dataclasses import asdict, dataclass, field
import hashlib
import json

from approval_use_r36.allocation import Boundary, Ref, _boundary, _ref, _text


CONTEXT = 'Context Authority'
EXECUTION = 'Execution Authority'
RESOURCE = 'Resource Lifecycle Authority'
HANDLING = 'Data Handling Authority'
AUTHORIZATION = 'BP03 Authorization Authority'
ASSIGNMENT = 'WorkspaceWriterAssignment'
WORK = 'WorkspaceWorkAdmission'
USE = 'WorkspaceLeaseUseAdmission'
RECEIPT = 'WorkspaceMergeReceipt'


@dataclass(frozen=True)
class MergeRequest:
    boundary: Boundary
    actor: Ref
    purpose: str
    work_order: Ref
    originating_run: Ref
    ownership_generation: int
    workspace: Ref
    expected_head: Ref
    contribution_cuts: tuple
    policy: Ref
    idempotency: str


@dataclass(frozen=True)
class LeaseBinding:
    key: Ref
    allocation: Ref
    lease: Ref
    holder_binding: Ref
    holder: Ref
    generation: int
    fencing_token: str


@dataclass(frozen=True)
class Source:
    subject: Ref
    cut: Ref


@dataclass(frozen=True)
class MergeSelection:
    request: MergeRequest
    lease: LeaseBinding
    assignment: Source
    work: Source
    lease_use: Source
    execution_source: Ref


@dataclass(frozen=True)
class AssignmentObservation:
    source: Source
    request: MergeRequest
    lease: LeaseBinding
    state: str


@dataclass(frozen=True)
class WorkObservation:
    source: Source
    request: MergeRequest
    assignment: Ref
    execution_source: Ref
    state: str


@dataclass(frozen=True)
class LeaseUseObservation:
    source: Source
    request: MergeRequest
    assignment: Ref
    work: Ref
    lease: LeaseBinding
    state: str


@dataclass(frozen=True)
class HistoryRequest:
    source: Source
    merge: MergeRequest
    reader: Ref
    purpose: str
    handling: Ref
    authorization: Ref


@dataclass(frozen=True)
class HistoryAdmission:
    request: HistoryRequest
    state: str


@dataclass(frozen=True)
class MergeOutcome:
    merge: MergeRequest
    assignment: Ref
    work: Ref
    lease_use: Ref
    merged: Ref


@dataclass(frozen=True)
class MergeReceipt:
    source: Source
    outcome: MergeOutcome


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    historical_receipt: MergeReceipt | None = None
    mutation_granted: bool = field(default=False, init=False)


def _request(value):
    return (
        type(value) is MergeRequest and _boundary(value.boundary)
        and _ref(value.boundary.operation, kind='WorkspaceMergeCommand')
        and _ref(value.actor, kind='OperationActorRef') and _text(value.purpose)
        and _ref(value.work_order, EXECUTION, 'WorkOrder')
        and _ref(value.originating_run, EXECUTION, 'AgentRun')
        and type(value.ownership_generation) is int and value.ownership_generation > 0
        and _ref(value.workspace, CONTEXT, 'Workspace')
        and _ref(value.expected_head, CONTEXT, 'WorkspaceRevision')
        and type(value.contribution_cuts) is tuple and bool(value.contribution_cuts)
        and all(_ref(cut, CONTEXT, 'WorkspaceSourceCut') for cut in value.contribution_cuts)
        and _ref(value.policy, kind='WorkspaceMergePolicy') and _text(value.idempotency)
    )


def _lease(value):
    return (
        type(value) is LeaseBinding
        and _ref(value.key, RESOURCE, 'ResourceUseKey')
        and _ref(value.allocation, RESOURCE, 'ResourceLifecycleDecision')
        and _ref(value.lease, RESOURCE, 'Lease')
        and _ref(value.holder_binding, RESOURCE, 'ResourceHolderBinding')
        and _ref(value.holder, kind='OperationActorRef')
        and type(value.generation) is int and value.generation > 0
        and _text(value.fencing_token)
    )


def _source(value, owner, kind):
    return (
        type(value) is Source and _ref(value.subject, owner, kind)
        and _ref(value.cut, owner, 'SourceCut')
    )


def _selection(value):
    return (
        type(value) is MergeSelection and _request(value.request) and _lease(value.lease)
        and _source(value.assignment, CONTEXT, ASSIGNMENT)
        and _source(value.work, EXECUTION, WORK) and _source(value.lease_use, RESOURCE, USE)
        and _ref(value.execution_source, EXECUTION, 'ExecutionSourceCut')
    )


def compare_admissions(selected, assignment, work, lease_use):
    """Compare three selected, independently observed source premises."""
    if not _selection(selected):
        return Result('unresolved', 'workspace-selection')

    for observation, record_type, source, state, reason in (
        (assignment, AssignmentObservation, selected.assignment, 'active', 'workspace-assignment'),
        (work, WorkObservation, selected.work, 'admitted', 'workspace-work-admission'),
        (lease_use, LeaseUseObservation, selected.lease_use, 'admitted', 'workspace-lease-use'),
    ):
        if type(observation) is not record_type or not _source(
                observation.source, source.subject.issuer, source.subject.kind):
            return Result('unresolved', reason + '-source')
        if observation.source != source:
            return Result('unresolved', reason + '-cut')
        if type(observation.state) is not str or observation.state != state:
            return Result('unresolved', reason + '-state')
        if not _request(observation.request) or observation.request != selected.request:
            return Result('blocked', reason + '-merge')

    active = selected.assignment.subject
    if not _lease(assignment.lease) or assignment.lease != selected.lease:
        return Result('blocked', 'workspace-assignment-lease')
    if (not _ref(work.assignment, CONTEXT, ASSIGNMENT) or work.assignment != active
            or not _ref(work.execution_source, EXECUTION, 'ExecutionSourceCut')
            or work.execution_source != selected.execution_source):
        return Result('blocked', 'workspace-work-binding')
    if (not _ref(lease_use.assignment, CONTEXT, ASSIGNMENT) or lease_use.assignment != active
            or not _ref(lease_use.work, EXECUTION, WORK) or lease_use.work != selected.work.subject
            or not _lease(lease_use.lease) or lease_use.lease != selected.lease):
        return Result('blocked', 'workspace-lease-use-binding')
    return Result('revalidated', 'workspace-admission-references')


def _history_request(value):
    return (
        type(value) is HistoryRequest and _source(value.source, CONTEXT, RECEIPT)
        and _request(value.merge) and _ref(value.reader, kind='OperationActorRef')
        and _text(value.purpose) and _ref(value.handling, HANDLING, 'DataHandlingDecision')
        and _ref(value.authorization, AUTHORIZATION, 'OperationAuthorizationDecision')
    )


def _outcome(value):
    return (
        type(value) is MergeOutcome and _request(value.merge)
        and _ref(value.assignment, CONTEXT, ASSIGNMENT) and _ref(value.work, EXECUTION, WORK)
        and _ref(value.lease_use, RESOURCE, USE) and _ref(value.merged, CONTEXT, 'WorkspaceRevision')
        and value.merged != value.merge.expected_head
    )


def outcome_digest(outcome):
    """Digest the normalized fixture receipt payload."""
    payload = {'profile': 'r36-workspace-merge-receipt-fixture-v1', 'outcome': asdict(outcome)}
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('ascii')
    return 'sha256:' + hashlib.sha256(encoded).hexdigest()


def compare_history(request, admission, *, read_receipt):
    """Read an exact historical result under a separate current read premise."""
    if (not _history_request(request) or type(admission) is not HistoryAdmission
            or not _history_request(admission.request) or admission.request != request
            or type(admission.state) is not str or admission.state != 'allowed'
            or not callable(read_receipt)):
        return Result('unresolved', 'workspace-history-read-admission')
    try:
        receipt = read_receipt(request)
    except (LookupError, OSError, ValueError):
        return Result('unresolved', 'workspace-history-unavailable')
    if receipt is None:
        return Result('unresolved', 'workspace-history-unavailable')
    if (type(receipt) is not MergeReceipt or not _source(receipt.source, CONTEXT, RECEIPT)
            or receipt.source != request.source or not _outcome(receipt.outcome)
            or receipt.outcome.merge != request.merge
            or outcome_digest(receipt.outcome) != request.source.subject.digest):
        return Result('blocked', 'workspace-history-binding')
    return Result('historical', 'workspace-committed-merge', receipt)
