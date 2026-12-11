"""Immutable route entries for a selected Context completion transaction."""

from dataclasses import asdict, dataclass
import hashlib

from . import merge_admissions as merge
from .handling_coverage import _digest, _encode


PUBLICATION = 'Publication Reliability Authority'
PUBLICATION_READ_PURPOSE = 'publish Workspace completion'


@dataclass(frozen=True)
class OutboxRoute:
    destination: merge.Ref
    purpose: str
    authorization: merge.Ref
    handling: merge.Ref


@dataclass(frozen=True)
class OutboxEntry:
    route: OutboxRoute
    source: merge.Source
    admission: merge.Source
    source_transaction: str
    ordering_key: str
    idempotency: str
    payload_digest: str
    byte_length: int

    @property
    def identity(self):
        return _digest({'kind': 'workspace-context-outbox-v1', 'entry': asdict(self)})


@dataclass(frozen=True)
class OutboxAdmission:
    entry: OutboxEntry
    state: str


@dataclass(frozen=True)
class CompletionOutbox:
    routes: tuple[OutboxEntry, OutboxEntry]

    @property
    def identity(self):
        return _digest({'kind': 'workspace-context-completion-outbox-v1', 'routes': asdict(self)['routes']})

    def message_identity(self, entry):
        return _digest({'outbox': self.identity, 'route': entry.identity})


@dataclass(frozen=True)
class OutboxReadAdmission:
    message_identity: str
    history: merge.HistoryAdmission


def completion_projection(source, destination, admission):
    return {
        'kind': 'workspace-merge-completed',
        'source': asdict(source),
        'destination': asdict(destination),
        'admission': asdict(admission),
    }


def completion_payload(source, destination, admission):
    return _encode(completion_projection(source, destination, admission))


def source_transaction(source, command):
    return _digest({'kind': 'workspace-context-merge-transaction', 'source': asdict(source),
                    'merge': asdict(command)})


def outbox_entry(receipt, route):
    if (type(route) is not OutboxRoute
            or not merge._ref(route.destination, kind='WorkspaceCompletionEndpoint')
            or route.destination.issuer not in (merge.EXECUTION, merge.RESOURCE)
            or not merge._canonical_text(route.purpose)
            or not merge._ref(route.authorization, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
            or not merge._ref(route.handling, merge.HANDLING, 'DataHandlingDecision')):
        raise ValueError('workspace-context-outbox-route')
    outcome = receipt.outcome
    scope = outcome.merge.boundary
    admission = outcome.work if route.destination.issuer == merge.EXECUTION else outcome.lease_use
    payload = completion_payload(receipt.source, route.destination, admission)
    transaction = source_transaction(receipt.source, outcome.merge)
    ordering = _digest({'kind': 'workspace-context-completion-stream',
                        'workspace': asdict(outcome.merge.workspace.identity),
                        'tenant': asdict(scope.tenant), 'principal': asdict(scope.principal),
                        'destination': asdict(route.destination.identity), 'purpose': route.purpose})
    idempotency = _digest({'kind': 'workspace-context-completion-idempotency', 'transaction': transaction,
                           'ordering': ordering})
    return OutboxEntry(route, receipt.source, admission, transaction, ordering, idempotency,
                       'sha256:' + hashlib.sha256(payload).hexdigest(), len(payload))


def completion_outbox(receipt, routes):
    if type(routes) is not tuple or len(routes) != 2:
        raise ValueError('workspace-context-outbox-destinations')
    entries = tuple(outbox_entry(receipt, route) for route in routes)
    owners = {entry.route.destination.issuer: entry for entry in entries}
    if set(owners) != {merge.EXECUTION, merge.RESOURCE}:
        raise ValueError('workspace-context-outbox-destinations')
    execution, resource = owners[merge.EXECUTION], owners[merge.RESOURCE]
    if (execution.route.authorization.identity == resource.route.authorization.identity
            or execution.route.handling.identity == resource.route.handling.identity):
        raise ValueError('workspace-context-outbox-route-admissions')
    return CompletionOutbox((execution, resource))
