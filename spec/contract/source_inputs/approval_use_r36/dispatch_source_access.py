"""Ordinary read premises for one selected dispatch source observation."""

from dataclasses import dataclass, field

import allocation as a
import consumption as c
from consumer import HANDLING, HANDLING_AUTHORITY


READER = 'dispatch-fixture-reader'
DISCLOSURE = 'dispatch-fixture-source-disclosure'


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
    return admission


def distinct_admissions(admissions):
    first, second = admissions
    return (first is not None and second is not None
            and first.handling.subject.identity != second.handling.subject.identity
            and first.authorization.subject.identity != second.authorization.subject.identity)
