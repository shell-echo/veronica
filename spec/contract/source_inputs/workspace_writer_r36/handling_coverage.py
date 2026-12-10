"""Compare the selected Handling inputs for one Workspace merge fixture."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json

from . import endpoint_order as endpoint
from . import merge_admissions as merge
from . import safety_source_access


CLASSIFIER = 'Data Classification Authority'
PREDICATE_SOURCES = {
    'privacy': ('Privacy Access Authority', 'PrivacyBasisDecision'),
    'lifecycle': ('Data Lifecycle Authority', 'DataRetentionDecision'),
    'export': ('Export Governance Authority', 'ExportEligibilityDecision'),
    'content-safety': ('Content Safety Authority', 'ContentSafetyDecision'),
}
OUTCOMES = ('allowed', 'denied', 'unresolved')
CONTENT_SAFETY_OUTCOMES = ('satisfied', 'denied', 'unresolved')


@dataclass(frozen=True)
class ClassifiedSource:
    decision: merge.Source
    outputs: tuple


@dataclass(frozen=True)
class Coverage:
    source: merge.Ref
    classifications: tuple


@dataclass(frozen=True)
class PredicateSelection:
    role: str
    rule: merge.Ref
    source: merge.Source | None


@dataclass(frozen=True)
class HandlingRequest:
    merge_request: merge.MergeRequest
    representation: str
    destination: merge.Ref
    environment: merge.Ref
    policy: merge.Ref
    coverage: tuple
    predicates: tuple


@dataclass(frozen=True)
class ClassificationObservation:
    classification: ClassifiedSource
    source: merge.Ref
    representation: str
    action: endpoint.ActionObservation
    state: str
    outcome: str


@dataclass(frozen=True)
class PredicateObservation:
    selection: PredicateSelection
    action: endpoint.ActionObservation
    representation: str
    destination: merge.Ref
    environment: merge.Ref
    coverage: tuple
    state: str
    outcome: str


@dataclass(frozen=True)
class DeclaredContentRole:
    source: merge.Source
    contribution: merge.Ref
    role: str


@dataclass(frozen=True)
class ContentSafetyContext:
    roles: tuple
    precedence: merge.Source


@dataclass(frozen=True)
class ContentSafetyObservation(PredicateObservation):
    upstream: tuple
    context: ContentSafetyContext
    issued_at: int
    expires_at: int


@dataclass(frozen=True)
class ContentSafetyEvidence:
    action: endpoint.ActionObservation
    context: ContentSafetyContext
    context_state: str
    observed_at: int
    head_cut: merge.Ref
    current_heads: tuple


def _classification(value):
    return (
        type(value) is ClassifiedSource
        and merge._source(value.decision, CLASSIFIER, 'DataClassificationDecision')
        and type(value.outputs) is tuple and bool(value.outputs)
        and all(merge._canonical_identity(output, 'DataClassRef') for output in value.outputs)
        and len(set(value.outputs)) == len(value.outputs)
    )


def _coverage(value):
    return (
        type(value) is Coverage
        and merge._ref(value.source, merge.CONTEXT, 'WorkspaceSourceCut')
        and type(value.classifications) is tuple and bool(value.classifications)
        and all(_classification(item) for item in value.classifications)
    )


def _predicate(value, role):
    if (type(value) is not PredicateSelection or type(value.role) is not str or value.role != role
            or not merge._ref(value.rule, kind='HandlingPredicateRule')):
        return False
    if value.source is None:
        return role == 'content-safety'
    return merge._source(value.source, *PREDICATE_SOURCES[role])


def _predicate_selections(values):
    if (type(values) is not tuple or len(values) != len(PREDICATE_SOURCES)
            or not all(_predicate(value, role) for value, role in zip(values, PREDICATE_SOURCES))):
        return False
    identities = tuple(value.source.subject.identity for value in values if value.source is not None)
    return len(set(identities)) == len(identities)


def _request(value, request):
    if (type(value) is not HandlingRequest or not merge._request(value.merge_request)
            or value.merge_request != request or not merge._canonical_text(value.representation)
            or not merge._ref(value.destination, merge.CONTEXT, 'Workspace')
            or value.destination != request.workspace or not merge._ref(value.environment, kind='EnvironmentRevision')
            or not merge._ref(value.policy, kind='DataHandlingPolicyRevision')
            or type(value.coverage) is not tuple or not all(_coverage(item) for item in value.coverage)
            or not _predicate_selections(value.predicates)):
        return False
    sources = tuple(item.source for item in value.coverage)
    decisions = tuple(binding.decision.subject.identity for item in value.coverage for binding in item.classifications)
    return (sources == request.contribution_cuts and len(set(sources)) == len(sources)
            and len(set(decisions)) == len(decisions))


def _encode(content):
    return json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def _digest(content):
    return 'sha256:' + hashlib.sha256(_encode(content)).hexdigest()


def handling_digest(request, outcome):
    """Digest the immutable fixture body independently of any consuming endpoint observation."""
    return _digest(dict(request=asdict(request), outcome=outcome))


def _predicate_content(request, role, rule, outcome):
    return dict(
        role=role, rule=asdict(rule), outcome=outcome, merge_request=asdict(request.merge_request),
        representation=request.representation, destination=asdict(request.destination),
        environment=asdict(request.environment), coverage=[asdict(item) for item in request.coverage],
    )


def predicate_digest(request, role, rule, outcome):
    """Bind an upstream predicate's own scope and coverage."""
    return _digest(_predicate_content(request, role, rule, outcome))


def content_role_digest(contribution, role):
    return _digest(dict(contribution=asdict(contribution), role=role))


def content_safety_payload(request, value):
    """Bind the selected fields of the original content safety decision."""
    subject = value.selection.source.subject
    content = _predicate_content(request, 'content-safety', value.selection.rule, value.outcome)
    content.update(kind=subject.kind, issuer=subject.issuer, identity=asdict(subject.identity),
                   revision=subject.revision, upstream=[asdict(source) for source in value.upstream],
                   context=asdict(value.context), issued_at=value.issued_at, expires_at=value.expires_at)
    return _encode(content)


def content_safety_digest(request, value):
    return 'sha256:' + hashlib.sha256(content_safety_payload(request, value)).hexdigest()


def _at_action(observed, action):
    return endpoint._action(observed, 'pending') and observed.receipt is None and observed == action


def _content_role(value, contribution):
    return (
        type(value) is DeclaredContentRole and merge._source(value.source, merge.CONTEXT, 'ContextContentRole')
        and merge._ref(value.contribution, merge.CONTEXT, 'WorkspaceSourceCut')
        and value.contribution == contribution and merge._canonical_text(value.role)
        and value.source.subject.digest == content_role_digest(value.contribution, value.role)
    )


def _content_context(value, cuts):
    return (
        type(value) is ContentSafetyContext
        and merge._source(value.precedence, merge.CONTEXT, 'InstructionPrecedence')
        and type(value.roles) is tuple and len(value.roles) == len(cuts)
        and all(_content_role(role, cut) for role, cut in zip(value.roles, cuts))
        and len({role.source.subject.identity for role in value.roles}) == len(cuts)
    )


def _current_content_safety(value, evidence, action, cuts):
    if (type(evidence) is not ContentSafetyEvidence or not _at_action(evidence.action, action)
            or type(evidence.context_state) is not str or evidence.context_state != 'current'
            or not _content_context(evidence.context, cuts) or evidence.context != value.context):
        return False
    selected = value.selection.source
    return (
        type(evidence.observed_at) is int and value.issued_at <= evidence.observed_at < value.expires_at
        and merge._ref(evidence.head_cut, selected.subject.issuer, 'SourceCut')
        and evidence.head_cut == selected.cut
        and type(evidence.current_heads) is tuple and len(evidence.current_heads) == 1
        and merge._ref(evidence.current_heads[0], selected.subject.issuer, 'ContentSafetyDecision')
        and evidence.current_heads[0] == selected.subject
    )


def _compare_classifications(action, request, observations):
    expected = tuple((item.source, classification) for item in request.coverage
                     for classification in item.classifications)
    if type(observations) is not tuple or len(observations) != len(expected):
        return merge.Result('unresolved', 'workspace-classification-coverage')
    for (source, classification), observed in zip(expected, observations):
        if (type(observed) is not ClassificationObservation or not _classification(observed.classification)
                or observed.classification != classification or not merge._ref(observed.source, merge.CONTEXT, 'WorkspaceSourceCut')
                or observed.source != source or not merge._canonical_text(observed.representation)
                or observed.representation != request.representation or not _at_action(observed.action, action)
                or type(observed.state) is not str or observed.state != 'current'
                or type(observed.outcome) is not str or observed.outcome != 'classified'):
            return merge.Result('unresolved', 'workspace-classification-observation')
    return None


def _observes_predicate(value, selected, action, request):
    expected_type = ContentSafetyObservation if selected.role == 'content-safety' else PredicateObservation
    if not (
        type(value) is expected_type and _predicate(value.selection, selected.role)
        and value.selection == selected and _at_action(value.action, action)
        and merge._canonical_text(value.representation) and value.representation == request.representation
        and merge._ref(value.destination, merge.CONTEXT, 'Workspace') and value.destination == request.destination
        and merge._ref(value.environment, kind='EnvironmentRevision') and value.environment == request.environment
        and type(value.coverage) is tuple and all(_coverage(item) for item in value.coverage)
        and value.coverage == request.coverage and type(value.state) is str and value.state == 'current'
        and type(value.outcome) is str
    ):
        return False
    if expected_type is ContentSafetyObservation:
        upstream = request.predicates[:-1]
        return (
            value.outcome in CONTENT_SAFETY_OUTCOMES
            and type(value.upstream) is tuple and len(value.upstream) == len(upstream)
            and all(merge._source(source, *PREDICATE_SOURCES[choice.role]) and source == choice.source
                    for source, choice in zip(value.upstream, upstream))
            and type(value.issued_at) is int and type(value.expires_at) is int
            and 0 <= value.issued_at < value.expires_at < 2**63
            and _content_context(value.context, request.merge_request.contribution_cuts)
            and selected.source.subject.digest == content_safety_digest(request, value)
        )
    return (value.outcome in OUTCOMES
            and selected.source.subject.digest == predicate_digest(request, selected.role, selected.rule, value.outcome))


def compare_handling(action, *, selection, handling, content, outcome, classifications, predicates,
                     safety_evidence, safety_reads, operation_authorization, context_contributions=None):
    request = action.merge.request
    if not _request(selection, request):
        return merge.Result('unresolved', 'workspace-handling-selection')
    if (not _request(content, request) or content != selection or type(outcome) is not str
            or outcome not in OUTCOMES or handling.subject.digest != handling_digest(content, outcome)):
        return merge.Result('unresolved', 'workspace-handling-content')
    if outcome == 'unresolved':
        return merge.Result('unresolved', 'workspace-predicate-handling')
    problem = _compare_classifications(action, selection, classifications)
    if problem is not None:
        return problem
    if type(predicates) is not tuple or len(predicates) != len(selection.predicates):
        return merge.Result('unresolved', 'workspace-handling-predicate-coverage')
    denied = False
    for selected, observed in zip(selection.predicates, predicates):
        if selected.source is None and observed is None:
            if safety_evidence is not None or safety_reads is not None or context_contributions is not None:
                return merge.Result('unresolved', 'workspace-handling-content-safety')
            continue
        if (selected.source is None or not _observes_predicate(observed, selected, action, selection)
                or observed.outcome == 'unresolved'):
            return merge.Result('unresolved', 'workspace-handling-' + selected.role)
        if selected.role == 'content-safety':
            if not _current_content_safety(observed, safety_evidence, action, request.contribution_cuts):
                return merge.Result('unresolved', 'workspace-handling-content-safety')
            if (safety_reads is not None or context_contributions is not None) and not safety_source_access.compare_reads(
                action, selection, observed, safety_evidence, safety_reads,
                operation_handling=handling.subject, operation_authorization=operation_authorization,
                context_contributions=context_contributions,
            ):
                return merge.Result('unresolved', 'workspace-safety-source-reads')
        denied |= observed.outcome == 'denied'
    if denied != (outcome == 'denied'):
        return merge.Result('unresolved', 'workspace-handling-outcome-conflict')
    if denied:
        return merge.Result('blocked', 'workspace-predicate-handling')
    return None
