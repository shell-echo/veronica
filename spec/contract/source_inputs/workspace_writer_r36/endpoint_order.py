"""Compare the endpoint observations for one scoped Workspace mutation."""

from __future__ import annotations

from dataclasses import dataclass

from . import merge_admissions as admissions


@dataclass(frozen=True)
class EndpointScope:
    reference: admissions.Ref
    workspace: admissions.Ref
    resource_key: admissions.Ref
    endpoints: tuple


@dataclass(frozen=True)
class FenceSelection:
    scope: EndpointScope
    generation: int
    token: str
    acknowledgements: tuple


@dataclass(frozen=True)
class Acknowledgement:
    source: admissions.Source
    sequence: int


@dataclass(frozen=True)
class Installation:
    source: admissions.Source
    endpoint: admissions.Ref
    scope: EndpointScope
    generation: int
    token: str
    sequence: int
    state: str


@dataclass(frozen=True)
class ActionObservation:
    source: admissions.Source
    endpoint: admissions.Ref
    scope: EndpointScope
    merge: admissions.MergeSelection
    submitting_holder: admissions.Ref
    sequence: int
    state: str
    receipt: admissions.Source | None = None


def _scope(value):
    return (
        type(value) is EndpointScope
        and admissions._ref(value.reference, admissions.RESOURCE, 'WorkspaceEndpointSet')
        and admissions._ref(value.workspace, admissions.CONTEXT, 'Workspace')
        and admissions._ref(value.resource_key, admissions.RESOURCE, 'ResourceUseKey')
        and type(value.endpoints) is tuple and bool(value.endpoints)
        and all(admissions._ref(endpoint, kind='ProtectedMutationEndpoint') for endpoint in value.endpoints)
        and len({endpoint.identity for endpoint in value.endpoints}) == len(value.endpoints)
    )


def _fence(value):
    return (
        type(value) is FenceSelection and _scope(value.scope)
        and type(value.generation) is int and value.generation > 0
        and admissions._canonical_text(value.token)
        and type(value.acknowledgements) is tuple and len(value.acknowledgements) == len(value.scope.endpoints)
    )


def _sequence(value):
    return type(value) is int and value > 0


def _acknowledgement(value, endpoint):
    return (
        type(value) is Acknowledgement
        and admissions._source(value.source, endpoint.issuer, 'ScopedFenceInstallation')
        and _sequence(value.sequence)
    )


def _installation(value, fence, selected):
    return (
        type(value) is Installation
        and admissions._ref(value.endpoint, kind='ProtectedMutationEndpoint')
        and admissions._source(value.source, value.endpoint.issuer, 'ScopedFenceInstallation')
        and _acknowledgement(selected, value.endpoint)
        and value.source == selected.source
        and _sequence(value.sequence) and value.sequence == selected.sequence
        and _scope(value.scope) and value.scope == fence.scope
        and type(value.generation) is int and value.generation == fence.generation
        and admissions._canonical_text(value.token) and value.token == fence.token
        and type(value.state) is str and value.state == 'installed'
    )


def _installations(fence, observed):
    if not _fence(fence) or type(observed) is not tuple or len(observed) != len(fence.scope.endpoints):
        return None
    expected = dict(zip(fence.scope.endpoints, fence.acknowledgements))
    if not all(_acknowledgement(ack, endpoint) for endpoint, ack in expected.items()):
        return None
    if len({ack.source.subject.identity for ack in expected.values()}) != len(expected):
        return None
    for value in observed:
        if type(value) is not Installation or not admissions._ref(value.endpoint, kind='ProtectedMutationEndpoint'):
            return None
        if not _installation(value, fence, expected.get(value.endpoint)):
            return None
    by_endpoint = {value.endpoint: value for value in observed}
    if len(by_endpoint) != len(fence.scope.endpoints):
        return None
    return by_endpoint


def compare_fence_coverage(fence, installations):
    """Check one exact installation from every selected endpoint."""
    if _installations(fence, installations) is None:
        return admissions.Result('unresolved', 'workspace-fence-coverage')
    return admissions.Result('revalidated', 'workspace-fence-installations')


def _action(value, state):
    return (
        type(value) is ActionObservation and _scope(value.scope) and admissions._selection(value.merge)
        and admissions._ref(value.endpoint, kind='ProtectedMutationEndpoint')
        and value.endpoint in value.scope.endpoints
        and admissions._source(value.source, value.endpoint.issuer, 'WorkspaceMutationOrder')
        and (value.merge.request.workspace, value.merge.lease.key) == (value.scope.workspace, value.scope.resource_key)
        and admissions._ref(value.submitting_holder, kind='OperationActorRef')
        and value.submitting_holder == value.merge.lease.holder
        and _sequence(value.sequence) and type(value.state) is str and value.state == state
    )


def _same_order_basis(action, installation):
    return (action.scope == installation.scope and action.endpoint == installation.endpoint
            and action.source.cut == installation.source.cut and action.sequence != installation.sequence)


def compare_action(selected, observed, assignment, work, lease_use, *, fence, installations):
    """Compare a new merge at the selected endpoint after its installed fence."""
    if (not _action(selected, 'pending') or not _action(observed, 'pending')
            or selected.receipt is not None or observed.receipt is not None or observed != selected):
        return admissions.Result('unresolved', 'workspace-action-observation')
    verified = admissions.compare_admissions(selected.merge, assignment, work, lease_use)
    if verified.state != 'revalidated':
        return verified
    by_endpoint = _installations(fence, installations)
    if by_endpoint is None or observed.endpoint not in by_endpoint:
        return admissions.Result('unresolved', 'workspace-fence-coverage')
    installation = by_endpoint[observed.endpoint]
    if not _same_order_basis(observed, installation):
        return admissions.Result('unresolved', 'workspace-fence-order')
    lease = observed.merge.lease
    if lease.generation < fence.generation or observed.sequence < installation.sequence:
        return admissions.Result('blocked', 'workspace-fenced-action')
    if lease.generation != fence.generation or lease.fencing_token != fence.token:
        return admissions.Result('blocked', 'workspace-fence-lease')
    return admissions.Result('revalidated', 'workspace-action-order')


def compare_prior_commit(selected, observed, assignment, work, lease_use, *,
                         fence, installation, request, admission, read_receipt):
    """Compare one earlier commit with a later fence at the same endpoint."""
    if (not _action(selected, 'committed') or not _action(observed, 'committed')
            or not admissions._source(selected.receipt, admissions.CONTEXT, admissions.RECEIPT)
            or not admissions._source(observed.receipt, admissions.CONTEXT, admissions.RECEIPT)
            or observed != selected):
        return admissions.Result('unresolved', 'workspace-commit-observation')
    if not _fence(fence):
        return admissions.Result('unresolved', 'workspace-fence-order')
    expected = dict(zip(fence.scope.endpoints, fence.acknowledgements))
    if (not _installation(installation, fence, expected.get(observed.endpoint))
            or not _same_order_basis(observed, installation)):
        return admissions.Result('unresolved', 'workspace-fence-order')
    merge = observed.merge
    if observed.sequence >= installation.sequence:
        return admissions.Result('blocked', 'workspace-commit-order')
    if merge.lease.generation > fence.generation:
        return admissions.Result('unresolved', 'workspace-fence-generation-regression')
    original = admissions.compare_admissions(merge, assignment, work, lease_use)
    if original.state != 'revalidated':
        return original
    if (not admissions._history_request(request) or request.source != observed.receipt
            or request.merge != merge.request):
        return admissions.Result('blocked', 'workspace-commit-receipt')
    result = admissions.compare_history(request, admission, read_receipt=read_receipt)
    if result.state != 'historical':
        return result
    outcome = result.historical_receipt.outcome
    if (outcome.assignment, outcome.work, outcome.lease_use) != (merge.assignment, merge.work, merge.lease_use):
        return admissions.Result('blocked', 'workspace-commit-receipt')
    return result
