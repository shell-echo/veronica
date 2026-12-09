"""Ordinary read premises for one selected dispatch source observation."""

from dataclasses import asdict, dataclass, field
import hashlib
import json

import allocation as a
import consumption as c
from consumer import HANDLING, HANDLING_AUTHORITY


READER = 'dispatch-fixture-reader'
DISCLOSURE = 'dispatch-fixture-source-disclosure'
ADMISSION_OWNERS = ('Lineage Authority', HANDLING_AUTHORITY, a.AUTHORIZATION)
ADMISSION_ROLES = ('reader', 'handling', 'authorization', 'disclosure')


@dataclass(frozen=True)
class ReadScope:
    reader: a.Ref
    purpose: str
    representation: str
    destination: str
    environment: a.Ref


@dataclass(frozen=True)
class ReadRequest:
    scope: ReadScope
    boundary: a.Boundary
    target: a.Ref
    dispatch_digest: str
    action: str = field(default='read', init=False)


@dataclass(frozen=True)
class ReadAdmission:
    request: ReadRequest
    reader: c.CurrentInput
    handling: c.CurrentInput
    authorization: c.CurrentInput
    disclosure: c.CurrentInput
    authorized_handling: a.Ref
    disclosed_authorization: a.Ref
    observed_at: int
    handling_outcome: str
    authorization_outcome: str
    disclosure_outcome: str


@dataclass(frozen=True)
class AdmissionProofs:
    reader: bytes
    handling: bytes
    authorization: bytes
    disclosure: bytes


@dataclass(frozen=True)
class SourceResponse:
    request: ReadRequest
    disclosure: a.Ref
    trust_checkpoint: a.Ref
    payload: bytes
    proof: bytes


def valid_response(response, admission, checkpoint, payload):
    return (type(response) is SourceResponse and _matches_request(response.request, admission.request)
            and a._ref(response.disclosure) and response.disclosure == admission.disclosure.subject
            and a._ref(response.trust_checkpoint) and response.trust_checkpoint == checkpoint
            and type(response.payload) is bytes and response.payload == payload
            and type(response.proof) is bytes and bool(response.proof))


def valid_proofs(proofs):
    return (type(proofs) is tuple and len(proofs) == 2
            and all(type(bundle) is AdmissionProofs and all(type(getattr(bundle, role)) is bytes
                    and getattr(bundle, role) for role in ADMISSION_ROLES) for bundle in proofs))


def admission_proof_message(admission, role, trust_cut):
    """Encode only the selected authority's assertion and its read context."""
    if role not in ADMISSION_ROLES:
        raise ValueError('dispatch-read-proof-role')
    predecessors = {
        'reader': None,
        'handling': admission.reader.observation,
        'authorization': admission.authorized_handling,
        'disclosure': admission.disclosed_authorization,
    }
    predecessor = predecessors[role]
    return _encode('r36-dispatch-read-attestation-fixture-v1', {
        'role': role,
        'request': asdict(admission.request),
        'observation': asdict(getattr(admission, role)),
        'observed_at': admission.observed_at,
        'outcome': getattr(admission, role + '_outcome', None),
        'predecessor': asdict(predecessor) if predecessor is not None else None,
        'trust_cut': asdict(trust_cut),
    })


def valid_scope(scope):
    return (
        type(scope) is ReadScope and a._ref(scope.reader, 'Lineage Authority', READER)
        and all(a._text(value) for value in (scope.purpose, scope.representation, scope.destination))
        and a._ref(scope.environment)
    )


def _matches_request(observed, request):
    return (
        type(observed) is ReadRequest and valid_scope(observed.scope)
        and a._boundary(observed.boundary) and a._ref(observed.target)
        and type(observed.action) is str and observed.action == 'read'
        and c._digest(observed.dispatch_digest) and observed == request
    )


def _encode(profile, content):
    return json.dumps({'profile': profile, **content}, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':')).encode('utf-8')


def _digest(profile, content):
    return 'sha256:' + hashlib.sha256(_encode(profile, content)).hexdigest()


def _reference_content(reference):
    content = asdict(reference)
    del content['digest']
    return content


def decision_digest(request, subject, predecessor, outcome):
    return _digest('r36-dispatch-read-decision-fixture-v1', {
        'request': asdict(request), 'subject': _reference_content(subject),
        'predecessor': asdict(predecessor), 'outcome': outcome,
    })


def observation_digest(observation, now):
    return _digest('r36-dispatch-read-current-fixture-v1', {
        'subject': asdict(observation.subject), 'observation': _reference_content(observation.observation),
        'disposition': observation.disposition, 'observed_at': now,
    })


def read_current(request, now, use, operation_handling, read_admission):
    """Compare trusted fixture observations before using an obtained proof."""
    admission = read_admission(request, now)
    if (type(admission) is not ReadAdmission or not _matches_request(admission.request, request)
            or type(admission.observed_at) is not int or admission.observed_at != now):
        return None
    handling, authorization, disclosure = admission.handling, admission.authorization, admission.disclosure
    if not (
        all(c._current(item) for item in (admission.reader, handling, authorization, disclosure))
        and admission.reader.subject == request.scope.reader
        and a._ref(handling.subject, HANDLING_AUTHORITY, HANDLING)
        and a._ref(authorization.subject, a.AUTHORIZATION, a.OAD)
        and a._ref(disclosure.subject, request.target.issuer, DISCLOSURE)
        and a._ref(admission.authorized_handling, HANDLING_AUTHORITY, HANDLING)
        and admission.authorized_handling == handling.subject
        and a._ref(admission.disclosed_authorization, a.AUTHORIZATION, a.OAD)
        and admission.disclosed_authorization == authorization.subject
        and all(type(outcome) is str and outcome == expected for outcome, expected in (
            (admission.handling_outcome, 'allowed'),
            (admission.authorization_outcome, 'authorized'),
            (admission.disclosure_outcome, 'allowed'),
        ))
        and handling.subject.identity != operation_handling.identity
        and authorization.subject.identity != use.oad.identity
    ):
        return None
    for observation, predecessor, outcome in (
        (handling, admission.reader.observation, admission.handling_outcome),
        (authorization, handling.subject, admission.authorization_outcome),
        (disclosure, authorization.subject, admission.disclosure_outcome),
    ):
        if (observation.subject.digest != decision_digest(request, observation.subject, predecessor, outcome)
                or observation.observation.digest != observation_digest(observation, now)):
            return None
    return admission


def distinct_admissions(admissions):
    first, second = admissions
    return (first is not None and second is not None
            and first.handling.subject.identity != second.handling.subject.identity
            and first.authorization.subject.identity != second.authorization.subject.identity)
