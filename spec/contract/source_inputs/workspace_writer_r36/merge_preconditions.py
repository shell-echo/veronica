"""Check the current prerequisites for one selected Workspace merge action."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json

from approval_use_r36.allocation import APPROVAL, Identity
from credential_r36.credential import CREDENTIAL_AUTHORITY

from . import endpoint_authority
from . import endpoint_order as endpoint
from . import handling_coverage as handling
from . import merge_admissions as merge


# The order is the fixture's encoding of the named predicate slots.
PREDICATES = (
    ('work-order-grant', merge.AUTHORIZATION, 'WorkOrderCapabilityGrant', 'current', False),
    ('run-grant', merge.AUTHORIZATION, 'AgentRunCapabilityGrant', 'current', False),
    ('policy', merge.AUTHORIZATION, 'operation-authorization-policy', 'current', False),
    ('purpose', None, 'WorkspacePurposePredicate', 'allowed', False),
    ('approval', APPROVAL, 'ApprovalGrant', 'granted', True),
    ('credential', CREDENTIAL_AUTHORITY, 'CredentialGrant', 'granted', True),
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
    required: tuple
    state: str


@dataclass(frozen=True)
class PredicateObservation:
    source: merge.Source
    action: endpoint.ActionObservation
    state: str
    outcome: str


@dataclass(frozen=True)
class CredentialObservation(PredicateObservation):
    authorization: merge.Source
    approval: merge.Source | None


@dataclass(frozen=True)
class HandlingObservation(PredicateObservation):
    request: handling.HandlingRequest


@dataclass(frozen=True)
class Contribution:
    cut: merge.Ref
    workspace: merge.Ref
    head: merge.Ref
    business_application: Identity
    client_application: Identity
    tenant: Identity
    principal: Identity
    visibility: merge.Ref
    provenance: merge.Ref


@dataclass(frozen=True)
class ContextSelection:
    head: merge.Source
    coverage: merge.Source
    policy: merge.Source
    contributions: tuple
    compatibility: merge.Source | None = None


@dataclass(frozen=True)
class ContextObservation:
    action: endpoint.ActionObservation
    inputs: ContextSelection
    head_state: str
    coverage_state: str
    coverage_outcome: str
    policy_state: str
    policy_outcome: str
    compatibility_state: str
    compatibility: str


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


def _oad_sources(predicates):
    return tuple(source for (role, *_), source in zip(PREDICATES, predicates) if role != 'credential')


def _match_oad_sources(observed, selected):
    expected = _oad_sources(selected)
    return (
        type(observed) is tuple and len(observed) == len(expected)
        and all(actual is None if source is None else
                _source(actual, source.subject.issuer, source.subject.kind) and actual == source
                for actual, source in zip(observed, expected))
    )


def _at_action(value, action):
    return endpoint._action(value, 'pending') and value.receipt is None and value == action


def _current(state):
    return type(state) is str and state == 'current'


def _decision(outcome, allowed, denied, reason):
    if type(outcome) is not str or outcome != allowed:
        state = 'blocked' if type(outcome) is str and outcome == denied else 'unresolved'
        return merge.Result(state, reason)
    return None


def _authorization(action, selected, decision, applicability, observed, handling_selection, classifications,
                   handling_predicates, safety_evidence, safety_reads, context_contributions):
    if (type(selected) is not AuthorizationSelection
            or not _source(selected.decision, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
            or not _source(selected.applicability, merge.AUTHORIZATION, 'WorkspacePredicateApplicability')
            or not _selections(selected.predicates)):
        return merge.Result('unresolved', 'workspace-authorization-selection')
    if (type(applicability) is not ApplicabilityObservation
            or not _source(applicability.source, merge.AUTHORIZATION, 'WorkspacePredicateApplicability')
            or not _at_action(applicability.action, action) or not _current(applicability.state)
            or applicability.source != selected.applicability
            or type(applicability.required) is not tuple
            or not all(type(required) is bool for required in applicability.required)
            or applicability.required != tuple(source is not None for source in selected.predicates)
            or not _source(applicability.policy, merge.AUTHORIZATION, 'operation-authorization-policy')
            or applicability.policy != _predicate_source(selected, 'policy')):
        return merge.Result('unresolved', 'workspace-predicate-applicability')
    if (type(decision) is not AuthorizationObservation
            or not _source(decision.source, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
            or not _at_action(decision.action, action) or not _current(decision.state)
            or decision.source != selected.decision
            or not _source(decision.applicability, merge.AUTHORIZATION, 'WorkspacePredicateApplicability')
            or decision.applicability != selected.applicability
            or not _match_oad_sources(decision.predicates, selected.predicates)):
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
        record_type = {'credential': CredentialObservation, 'handling': HandlingObservation}.get(role, PredicateObservation)
        if (type(value) is not record_type or not _source(value.source, owner, kind)
                or value.source != expected or not _at_action(value.action, action) or not _current(value.state)):
            return merge.Result('unresolved', reason)
        if role == 'handling':
            problem = handling.compare_handling(
                action, selection=handling_selection, handling=value.source, content=value.request,
                outcome=value.outcome, classifications=classifications, predicates=handling_predicates,
                safety_evidence=safety_evidence, safety_reads=safety_reads, operation_authorization=decision.source.subject,
                context_contributions=context_contributions,
            )
            if problem is not None:
                return problem
            continue
        denied = _decision(value.outcome, positive, 'denied', reason)
        if denied is not None:
            return denied
        if role == 'credential':
            approval = _predicate_source(selected, 'approval')
            if (not _source(value.authorization, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
                    or value.authorization != selected.decision
                    or (value.approval is not None and not _source(value.approval, APPROVAL, 'ApprovalGrant'))
                    or value.approval != approval):
                return merge.Result('blocked', 'workspace-credential-authorization')
    return None


def contribution_digest(value):
    """Digest the fixture's immutable contribution content."""
    fields = asdict(value)
    del fields['cut']['digest']
    raw = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _contribution(value):
    return (
        type(value) is Contribution
        and merge._ref(value.cut, merge.CONTEXT, 'WorkspaceSourceCut')
        and merge._ref(value.workspace, merge.CONTEXT, 'Workspace')
        and merge._ref(value.head, merge.CONTEXT, 'WorkspaceRevision')
        and merge._canonical_identity(value.business_application, 'BusinessApplication')
        and merge._canonical_identity(value.client_application, 'ClientApplication')
        and merge._canonical_identity(value.tenant, 'Tenant')
        and merge._canonical_identity(value.principal, 'Principal')
        and merge._ref(value.visibility, kind='WorkspaceVisibility')
        and merge._ref(value.provenance, kind='WorkspaceContributionProvenance')
        and contribution_digest(value) == value.cut.digest
    )


def _context_inputs(value, request):
    return (
        type(value) is ContextSelection
        and _source(value.head, merge.CONTEXT, 'WorkspaceRevision') and value.head.subject == request.expected_head
        and _source(value.coverage, merge.CONTEXT, 'WorkspaceMergeCoverage')
        and _source(value.policy, None, 'WorkspaceMergePolicy') and value.policy.subject == request.policy
        and type(value.contributions) is tuple and all(_contribution(item) for item in value.contributions)
        and tuple(item.cut for item in value.contributions) == request.contribution_cuts
        and len({(item.cut.identity, item.cut.revision) for item in value.contributions}) == len(value.contributions)
        and (value.compatibility is None or _source(
            value.compatibility, merge.CONTEXT, 'WorkspaceLineageCompatibility',
        ))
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
    if any(item.workspace.identity != request.workspace.identity for item in selected.contributions):
        if selected.compatibility is None or not _current(observed.compatibility_state):
            return merge.Result('unresolved', 'workspace-contribution-compatibility')
        return _decision(observed.compatibility, 'compatible', 'incompatible', 'workspace-contribution-compatibility')
    return None


def compare_merge_action(selected, observed, assignment, work, lease_use, *, fence, installations,
                         authorization, decision, applicability, predicates, context, context_observation,
                         handling_selection=None, classifications=None, handling_predicates=None, safety_evidence=None,
                         safety_reads=None, require_context_disclosure=False, endpoint_access=None):
    """Compare the prerequisites of one action without applying a Workspace change."""
    order = endpoint.compare_action(selected, observed, assignment, work, lease_use,
                                    fence=fence, installations=installations)
    if order.state != 'revalidated':
        return order
    if type(require_context_disclosure) is not bool:
        return merge.Result('unresolved', 'workspace-context-disclosure-selection')
    if endpoint_access is not None and not require_context_disclosure:
        return merge.Result('unresolved', 'workspace-endpoint-source-profile')
    context_contributions = None
    if require_context_disclosure:
        if not _context_inputs(context, selected.merge.request):
            return merge.Result('unresolved', 'workspace-context-inputs')
        context_contributions = context.contributions
    problem = _authorization(selected, authorization, decision, applicability, predicates,
                             handling_selection, classifications, handling_predicates, safety_evidence, safety_reads,
                             context_contributions)
    if problem is not None:
        return problem
    problem = _context(selected, context, context_observation)
    if problem is not None:
        return problem
    if (_predicate_source(authorization, 'sharing') is None and
            any(item.workspace.identity != selected.merge.request.workspace.identity for item in context.contributions)):
        return merge.Result('unresolved', 'workspace-predicate-sharing')
    if endpoint_access is not None:
        installation = next(item for item in installations if item.endpoint == selected.endpoint)
        if not endpoint_authority.compare_authorities(selected, assignment, work, lease_use, installation,
                                                      endpoint_access):
            return merge.Result('unresolved', 'workspace-endpoint-authority')
    return merge.Result('revalidated', 'workspace-merge-preconditions')
