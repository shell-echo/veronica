"""Compare selected classification coverage for one Workspace merge fixture."""

from dataclasses import asdict, dataclass
import hashlib
import json

from . import endpoint_order as endpoint
from . import merge_admissions as merge


CLASSIFIER = 'Data Classification Authority'


@dataclass(frozen=True)
class ClassifiedSource:
    decision: merge.Source
    outputs: tuple


@dataclass(frozen=True)
class Coverage:
    source: merge.Ref
    classifications: tuple


@dataclass(frozen=True)
class HandlingRequest:
    merge_request: merge.MergeRequest
    representation: str
    destination: merge.Ref
    environment: merge.Ref
    policy: merge.Ref
    coverage: tuple


@dataclass(frozen=True)
class ClassificationObservation:
    classification: ClassifiedSource
    source: merge.Ref
    representation: str
    action: endpoint.ActionObservation
    state: str
    outcome: str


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


def _request(value, request):
    if (type(value) is not HandlingRequest or not merge._request(value.merge_request)
            or value.merge_request != request or not merge._canonical_text(value.representation)
            or not merge._ref(value.destination, merge.CONTEXT, 'Workspace')
            or value.destination != request.workspace or not merge._ref(value.environment, kind='EnvironmentRevision')
            or not merge._ref(value.policy, kind='DataHandlingPolicyRevision')
            or type(value.coverage) is not tuple or not all(_coverage(item) for item in value.coverage)):
        return False
    sources = tuple(item.source for item in value.coverage)
    decisions = tuple(binding.decision.subject.identity for item in value.coverage for binding in item.classifications)
    return (sources == request.contribution_cuts and len(set(sources)) == len(sources)
            and len(set(decisions)) == len(decisions))


def handling_digest(request, outcome):
    """Digest the immutable fixture body independently of any consuming endpoint observation."""
    content = dict(request=asdict(request), outcome=outcome)
    raw = json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def compare_coverage(action, *, selection, handling, content, outcome, observations):
    request = action.merge.request
    if not _request(selection, request):
        return merge.Result('unresolved', 'workspace-handling-selection')
    if (not _request(content, request) or content != selection
            or handling.subject.digest != handling_digest(content, outcome)):
        return merge.Result('unresolved', 'workspace-handling-content')
    expected = tuple((item.source, classification) for item in selection.coverage
                     for classification in item.classifications)
    if type(observations) is not tuple or len(observations) != len(expected):
        return merge.Result('unresolved', 'workspace-classification-coverage')
    for (source, classification), observed in zip(expected, observations):
        if (type(observed) is not ClassificationObservation or not _classification(observed.classification)
                or observed.classification != classification or not merge._ref(observed.source, merge.CONTEXT, 'WorkspaceSourceCut')
                or observed.source != source or not merge._canonical_text(observed.representation)
                or observed.representation != selection.representation
                or not endpoint._action(observed.action, 'pending') or observed.action.receipt is not None
                or observed.action != action
                or type(observed.state) is not str or observed.state != 'current'
                or type(observed.outcome) is not str or observed.outcome != 'classified'):
            return merge.Result('unresolved', 'workspace-classification-observation')
    return None
