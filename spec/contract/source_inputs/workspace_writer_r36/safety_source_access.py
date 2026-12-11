"""Protected reads of the two selected Workspace content-safety observations."""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
import hashlib
import json
import secrets
from typing import Callable

from . import endpoint_order as endpoint
from . import merge_admissions as merge


_reading_sources = ContextVar('workspace_reading_safety_sources', default=False)


@dataclass(frozen=True)
class ReadRequest:
    action: endpoint.ActionObservation
    environment: merge.Ref
    targets: tuple[merge.Source, ...]
    observed_at: int
    reader: merge.Ref
    destination: merge.Ref
    operation: str = field(default='read', init=False)
    purpose: str = field(default='verify workspace content safety', init=False)
    representation: str = field(default='workspace-source-observation', init=False)


@dataclass(frozen=True)
class ContextReadRequest(ReadRequest):
    representation: str = field(default='workspace-context-contributions', init=False)


@dataclass(frozen=True)
class Trust:
    material: merge.Ref
    checkpoint: merge.Ref
    observed_at: int
    state: str


@dataclass(frozen=True)
class Attestation:
    source: merge.Source
    predecessor: merge.Source | None
    outcome: str
    proof: bytes = field(compare=False)


@dataclass(frozen=True)
class CurrentAdmission:
    admission: merge.Source
    checkpoint: merge.Ref
    observed_at: int
    state: str
    proof: bytes = field(compare=False)


@dataclass(frozen=True)
class ReadResponse:
    disclosure: merge.Source
    admission_checkpoint: merge.Ref
    trust_checkpoint: merge.Ref
    payload: bytes
    proof: bytes


@dataclass(frozen=True)
class SourceCheck:
    request: ReadRequest
    disclosure: merge.Source
    admission_checkpoint: merge.Ref
    trust: Trust
    challenge: str


@dataclass(frozen=True)
class SourceConfirmation:
    payload_digest: str
    proof: bytes


@dataclass(frozen=True)
class ReadAccess:
    read_trust: Callable
    read_admission: Callable
    read_current: Callable
    read_source: Callable
    verify: Callable
    confirm_source: Callable[[SourceCheck], SourceConfirmation] | None = None


def _encode(kind, body):
    return json.dumps({'kind': kind, **body}, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':')).encode('utf-8')


def context_contribution_payload(context, state, contributions):
    """Encode the role inputs and the source records from one BP01 disclosure."""
    return _encode('workspace-bp01-context-contributions', {
        'context': asdict(context), 'state': state,
        'contributions': [asdict(item) for item in contributions],
    })


def expected_payloads(evidence, context_contributions=None):
    if context_contributions is None:
        context = _encode('workspace-bp01-context-observation', {
            'context': asdict(evidence.context), 'state': evidence.context_state,
        })
    else:
        context = context_contribution_payload(evidence.context, evidence.context_state, context_contributions)
    return (
        context,
        head_payload(evidence.head_cut, evidence.current_heads),
    )


def head_payload(cut, heads):
    return _encode('workspace-content-safety-head-observation', {
        'cut': asdict(cut), 'heads': [asdict(head) for head in heads],
    })


def admission_message(request, role, record, trust):
    return _encode('workspace-read-attestation', {
        'request': asdict(request), 'role': role, 'source': asdict(record.source),
        'predecessor': asdict(record.predecessor) if record.predecessor is not None else None,
        'outcome': record.outcome, 'trust': asdict(trust),
    })


def decision_digest(request, role, subject, predecessor, outcome):
    reference = asdict(subject)
    del reference['digest']
    encoded = _encode('workspace-read-decision', {
        'request': asdict(request), 'role': role, 'subject': reference,
        'predecessor': asdict(predecessor), 'outcome': outcome,
    })
    return 'sha256:' + hashlib.sha256(encoded).hexdigest()


def current_message(request, current, trust):
    return _encode('workspace-read-current', {
        'request': asdict(request), 'admission': asdict(current.admission),
        'checkpoint': asdict(current.checkpoint), 'observed_at': current.observed_at,
        'state': current.state, 'trust': asdict(trust),
    })


def source_message(request, response, trust):
    return _encode('workspace-protected-source-response', {
        'request': asdict(request), 'disclosure': asdict(response.disclosure),
        'admission_checkpoint': asdict(response.admission_checkpoint),
        'payload': response.payload.hex(), 'trust': asdict(trust),
    })


def source_confirmation_message(check, payload_digest):
    return _encode('workspace-source-current-confirmation', {
        'check': asdict(check), 'payload_digest': payload_digest,
    })


def _trust(value, owner, now):
    return (
        type(value) is Trust and merge._ref(value.material, owner, 'SourceVerificationMaterial')
        and merge._ref(value.checkpoint, merge.AUTHORIZATION, 'SourceTrustCheckpoint')
        and type(value.observed_at) is int and value.observed_at == now
        and type(value.state) is str and value.state == 'current'
    )


def _admission(request, owner, access, forbidden):
    roles = (
        ('reader', 'Lineage Authority', 'OperationActorRef', 'authenticated'),
        ('handling', merge.HANDLING, 'DataHandlingDecision', 'allowed'),
        ('authorization', merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'authorized'),
        ('disclosure', owner, 'SourceDisclosureDecision', 'allowed'),
    )
    records = access.read_admission(request)
    if type(records) is not tuple or len(records) != len(roles):
        return None
    predecessor = None
    cuts = []
    current_admissions = []
    for (role, issuer, kind, outcome), record in zip(roles, records):
        if (type(record) is not Attestation or not merge._source(record.source, issuer, kind)
                or type(record.outcome) is not str or record.outcome != outcome
                or type(record.proof) is not bytes or not record.proof):
            return None
        if predecessor is None:
            if record.predecessor is not None or record.source.subject != request.reader:
                return None
        elif (not merge._source(record.predecessor, predecessor.subject.issuer, predecessor.subject.kind)
              or record.predecessor != predecessor or record.source.subject.identity in forbidden
              or record.source.subject.digest != decision_digest(request, role, record.source.subject,
                                                                predecessor, outcome)):
            return None
        trust = access.read_trust(issuer, request)
        if (not _trust(trust, issuer, request.observed_at)
                or access.verify(trust.material, admission_message(request, role, record, trust), record.proof) is not True):
            return None
        current = access.read_current(request, record.source)
        if (type(current) is not CurrentAdmission or not merge._source(current.admission, issuer, kind)
                or current.admission != record.source or not merge._ref(current.checkpoint, issuer, 'ReadAdmissionCurrent')
                or type(current.observed_at) is not int or current.observed_at != request.observed_at
                or type(current.state) is not str or current.state != 'current'
                or type(current.proof) is not bytes or not current.proof
                or access.verify(trust.material, current_message(request, current, trust), current.proof) is not True):
            return None
        predecessor = record.source
        cuts.append(trust)
        current_admissions.append(current)
    return records, tuple(cuts), tuple(current_admissions)


def _snapshot(requests, access, forbidden):
    admissions = tuple(_admission(request, request.targets[0].subject.issuer, access, forbidden)
                       for request in requests)
    if any(item is None for item in admissions):
        return None
    first, second = admissions
    if any(first[0][index].source.subject.identity == second[0][index].source.subject.identity
           for index in (1, 2)):
        return None
    return admissions


def compare_reads(action, request, safety, evidence, access, *, operation_handling, operation_authorization,
                  context_contributions=None):
    if type(access) is not ReadAccess or _reading_sources.get():
        return False
    if context_contributions is not None and not callable(access.confirm_source):
        return False
    context_request = ReadRequest if context_contributions is None else ContextReadRequest
    context_targets = (evidence.context.precedence, *(role.source for role in evidence.context.roles))
    requests = (
        context_request(action, request.environment, context_targets, evidence.observed_at,
                        request.merge_request.actor, action.endpoint),
        ReadRequest(action, request.environment, (safety.selection.source,), evidence.observed_at,
                    request.merge_request.actor, action.endpoint),
    )
    forbidden = {operation_handling.identity, operation_authorization.identity}
    reading = _reading_sources.set(True)
    try:
        snapshot = _snapshot(requests, access, forbidden)
        if snapshot is None:
            return False
        payloads = expected_payloads(evidence, context_contributions)
        for query, payload, (records, cuts, current) in zip(requests, payloads, snapshot):
            if _snapshot(requests, access, forbidden) != snapshot:
                return False
            disclosure = records[-1].source
            admission_checkpoint = current[-1].checkpoint
            trust = cuts[-1]
            response = access.read_source(query, disclosure, admission_checkpoint, trust.checkpoint)
            if (type(response) is not ReadResponse
                    or not merge._source(response.disclosure, disclosure.subject.issuer, disclosure.subject.kind)
                    or response.disclosure != disclosure
                    or not merge._ref(response.admission_checkpoint, admission_checkpoint.issuer, admission_checkpoint.kind)
                    or response.admission_checkpoint != admission_checkpoint
                    or not merge._ref(response.trust_checkpoint, trust.checkpoint.issuer, trust.checkpoint.kind)
                    or response.trust_checkpoint != trust.checkpoint
                    or type(response.payload) is not bytes or response.payload != payload
                    or type(response.proof) is not bytes or not response.proof
                    or access.verify(trust.material, source_message(query, response, trust), response.proof) is not True):
                return False
        if context_contributions is not None:
            for query, payload, (records, cuts, current) in zip(requests, payloads, snapshot):
                if _snapshot(requests, access, forbidden) != snapshot:
                    return False
                check = SourceCheck(query, records[-1].source, current[-1].checkpoint, cuts[-1], secrets.token_hex(32))
                confirmation = access.confirm_source(check)
                expected_digest = 'sha256:' + hashlib.sha256(payload).hexdigest()
                if (type(confirmation) is not SourceConfirmation
                        or type(confirmation.payload_digest) is not str
                        or confirmation.payload_digest != expected_digest
                        or type(confirmation.proof) is not bytes or not confirmation.proof
                        or access.verify(check.trust.material,
                                         source_confirmation_message(check, expected_digest), confirmation.proof) is not True):
                    return False
        return _snapshot(requests, access, forbidden) == snapshot
    except (LookupError, OSError, ValueError, TypeError):
        return False
    finally:
        _reading_sources.reset(reading)
