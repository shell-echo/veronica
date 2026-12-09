"""Check the current prerequisites for one selected Workspace merge action."""

from dataclasses import dataclass

from approval_use_r36.allocation import Identity

from . import endpoint_order as endpoint
from . import merge_admissions as merge


# The order is the fixture's encoding of the named predicate slots.
PREDICATES = (
    ('work-order-grant', merge.AUTHORIZATION, 'WorkOrderCapabilityGrant', 'current', False),
    ('run-grant', merge.AUTHORIZATION, 'AgentRunCapabilityGrant', 'current', False),
    ('policy', merge.AUTHORIZATION, 'operation-authorization-policy', 'current', False),
    ('purpose', None, 'WorkspacePurposePredicate', 'allowed', False),
    ('approval', 'Approval/Control Authority', 'ApprovalGrant', 'granted', True),
    ('credential', 'Credential Authority', 'CredentialGrant', 'granted', True),
    ('sharing', None, 'WorkspaceSharingPredicate', 'allowed', True),
    ('handling', merge.HANDLING, 'DataHandlingDecision', 'allowed', False),
)


@dataclass(frozen=True)
class AuthorizationSelection:
    decision: merge.Source
    applicability: merge.Source
    predicates: tuple


@dataclass(frozen=True)
class AuthorizationObservation:
    source: merge.Source
    action: endpoint.ActionObservation
    applicability: merge.Source
    predicates: tuple
    state: str
    outcome: str


@dataclass(frozen=True)
class ApplicabilityObservation:
    source: merge.Source
    action: endpoint.ActionObservation
    policy: merge.Source
    predicates: tuple
    state: str


@dataclass(frozen=True)
class PredicateObservation:
    source: merge.Source
    action: endpoint.ActionObservation
    state: str
    outcome: str


@dataclass(frozen=True)
class Contribution:
    cut: merge.Ref
    workspace: merge.Ref
    client_application: Identity
    tenant: Identity


@dataclass(frozen=True)
class ContextSelection:
    head: merge.Source
    coverage: merge.Source
    policy: merge.Source
    contributions: tuple


@dataclass(frozen=True)
class ContextObservation:
    action: endpoint.ActionObservation
    inputs: ContextSelection
    head_state: str
    coverage_state: str
    coverage_outcome: str
    policy_state: str
    policy_outcome: str


def _source(value, owner, kind):
    if type(value) is not merge.Source or not merge._ref(value.subject, owner, kind):
        return False
    return merge._source(value, value.subject.issuer, kind)


def _selections(values):
    return (
        type(values) is tuple and len(values) == len(PREDICATES)
        and all((source is None and optional) or _source(source, owner, kind)
                for (_, owner, kind, _, optional), source in zip(PREDICATES, values))
    )


def _predicate_source(selection, name):
    return next(source for (role, *_), source in zip(PREDICATES, selection.predicates) if role == name)


def _at_action(value, action):
    return endpoint._action(value, 'pending') and value.receipt is None and value == action


def _current(state):
    return type(state) is str and state == 'current'


def _decision(outcome, allowed, denied, reason):
    if type(outcome) is not str or outcome != allowed:
        state = 'blocked' if type(outcome) is str and outcome == denied else 'unresolved'
        return merge.Result(state, reason)
    return None


def _authorization(action, selected, decision, applicability, observed):
    if (type(selected) is not AuthorizationSelection
            or not _source(selected.decision, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
            or not _source(selected.applicability, merge.AUTHORIZATION, 'WorkspacePredicateApplicability')
            or not _selections(selected.predicates)):
        return merge.Result('unresolved', 'workspace-authorization-selection')
    if (type(applicability) is not ApplicabilityObservation
            or not _source(applicability.source, merge.AUTHORIZATION, 'WorkspacePredicateApplicability')
            or not _at_action(applicability.action, action) or not _current(applicability.state)
            or applicability.source != selected.applicability
            or not _selections(applicability.predicates) or applicability.predicates != selected.predicates
            or not _source(applicability.policy, merge.AUTHORIZATION, 'operation-authorization-policy')
            or applicability.policy != _predicate_source(selected, 'policy')):
        return merge.Result('unresolved', 'workspace-predicate-applicability')
    if (type(decision) is not AuthorizationObservation
            or not _source(decision.source, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
            or not _at_action(decision.action, action) or not _current(decision.state)
            or decision.source != selected.decision
            or not _source(decision.applicability, merge.AUTHORIZATION, 'WorkspacePredicateApplicability')
            or decision.applicability != selected.applicability
            or not _selections(decision.predicates) or decision.predicates != selected.predicates):
        return merge.Result('unresolved', 'workspace-authorization-observation')
    denied = _decision(decision.outcome, 'authorized', 'denied', 'workspace-authorization-outcome')
    if denied is not None:
        return denied
    if type(observed) is not tuple or len(observed) != len(PREDICATES):
        return merge.Result('unresolved', 'workspace-predicate-coverage')
    for (role, owner, kind, positive, _), expected, value in zip(PREDICATES, selected.predicates, observed):
        if expected is None and value is None:
            continue
        reason = 'workspace-predicate-' + role
        if (type(value) is not PredicateObservation or not _source(value.source, owner, kind)
                or value.source != expected or not _at_action(value.action, action) or not _current(value.state)):
            return merge.Result('unresolved', reason)
        denied = _decision(value.outcome, positive, 'denied', reason)
        if denied is not None:
            return denied
    return None


def _contribution(value):
    return (
        type(value) is Contribution
        and merge._ref(value.cut, merge.CONTEXT, 'WorkspaceSourceCut')
        and merge._ref(value.workspace, merge.CONTEXT, 'Workspace')
        and merge._canonical_identity(value.client_application, 'ClientApplication')
        and merge._canonical_identity(value.tenant, 'Tenant')
    )


def _context_inputs(value, request):
    return (
        type(value) is ContextSelection
        and _source(value.head, merge.CONTEXT, 'WorkspaceRevision') and value.head.subject == request.expected_head
        and _source(value.coverage, merge.CONTEXT, 'WorkspaceMergeCoverage')
        and _source(value.policy, None, 'WorkspaceMergePolicy') and value.policy.subject == request.policy
        and type(value.contributions) is tuple and all(_contribution(item) for item in value.contributions)
        and tuple(item.cut for item in value.contributions) == request.contribution_cuts
    )


def _context(action, selected, observed):
    request = action.merge.request
    if (not _context_inputs(selected, request) or type(observed) is not ContextObservation
            or not _at_action(observed.action, action) or not _context_inputs(observed.inputs, request)
            or selected != observed.inputs):
        return merge.Result('unresolved', 'workspace-context-inputs')
    if not _current(observed.head_state):
        return merge.Result('unresolved', 'workspace-context-head')
    for contribution in selected.contributions:
        if (contribution.client_application, contribution.tenant) != (
            request.boundary.client_application, request.boundary.tenant,
        ):
            return merge.Result('blocked', 'workspace-contribution-lineage')
    for state, outcome, positive, reason in (
        (observed.coverage_state, observed.coverage_outcome, 'complete', 'workspace-context-coverage'),
        (observed.policy_state, observed.policy_outcome, 'allowed', 'workspace-context-policy'),
    ):
        if not _current(state):
            return merge.Result('unresolved', reason)
        problem = _decision(outcome, positive, 'denied', reason)
        if problem is not None:
            return problem
    return None


def compare_merge_action(selected, observed, assignment, work, lease_use, *, fence, installations,
                         authorization, decision, applicability, predicates, context, context_observation):
    """Compare the prerequisites of one action without applying a Workspace change."""
    order = endpoint.compare_action(selected, observed, assignment, work, lease_use,
                                    fence=fence, installations=installations)
    if order.state != 'revalidated':
        return order
    problem = _authorization(selected, authorization, decision, applicability, predicates)
    if problem is not None:
        return problem
    problem = _context(selected, context, context_observation)
    if problem is not None:
        return problem
    if (_predicate_source(authorization, 'sharing') is None and
            any(item.workspace.identity != selected.merge.request.workspace.identity for item in context.contributions)):
        return merge.Result('unresolved', 'workspace-predicate-sharing')
    return merge.Result('revalidated', 'workspace-merge-preconditions')
