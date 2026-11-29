"""Private OAD content for a selected non-finite-approval branch."""

from dataclasses import asdict, dataclass
import hashlib
import json

import allocation as a
import consumption as c
import nonpositive as n


APPLICABILITY = 'approval-applicability-observation'


@dataclass(frozen=True)
class Decision:
    authorization: c.Authorization
    applicability: a.Ref
    finite_approval_required: bool


@dataclass(frozen=True)
class NonpositiveDecision:
    disposition: n.Decision
    applicability: c.CurrentInput
    finite_approval_required: bool


def oad_content(value):
    if type(value) is NonpositiveDecision:
        return value.disposition
    return value.authorization


def content_digest(value):
    body = asdict(value)
    decision_field = 'disposition' if type(value) is NonpositiveDecision else 'authorization'
    del body[decision_field]['oad']['oad']['digest']
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def valid(value):
    if type(value) is NonpositiveDecision:
        decision = value.disposition
        return (
            value.finite_approval_required is False
            and c._current(value.applicability)
            and a._ref(value.applicability.subject, a.AUTHORIZATION, APPLICABILITY)
            and n._valid_content(decision)
            and decision.oad.grant is None and decision.oad.reservation is None
            and decision.oad.oad.digest == content_digest(value)
        )

    if (type(value) is not Decision or value.finite_approval_required is not False
            or not a._ref(value.applicability, a.AUTHORIZATION, APPLICABILITY)):
        return False
    decision = value.authorization
    if type(decision) is not c.Authorization or type(decision.oad) is not a.OADBinding:
        return False
    oad = decision.oad
    return (
        a._ref(oad.oad, a.AUTHORIZATION, a.OAD) and a._boundary(oad.boundary) and a._key(oad.key)
        and oad.grant is None and oad.reservation is None
        and a._identity(decision.actor) and a._identity(decision.request_namespace)
        and a._identity(decision.request_identity) and c._digest(decision.payload_digest)
        and type(decision.outcome) is str and decision.outcome == 'authorized'
        and a._ref(decision.policy, a.AUTHORIZATION, c.POLICY)
        and type(decision.current_inputs) is tuple and all(c._current(item) for item in decision.current_inputs)
        and len({(item.subject.kind, item.subject.issuer, item.subject.identity)
                 for item in decision.current_inputs}) == len(decision.current_inputs)
        and {decision.policy, value.applicability} <= {item.subject for item in decision.current_inputs}
        and a._ref(decision.source_order, a.AUTHORIZATION, c.SOURCE_ORDER)
        and type(decision.ordering) is str and decision.ordering == 'established'
        and type(decision.audit_required) is bool and oad.oad.digest == content_digest(value)
    )


def read_decision(raw):
    if 'disposition' in raw:
        applicability = raw['applicability']
        return NonpositiveDecision(**(raw | {
            'disposition': n.read_decision(raw['disposition']),
            'applicability': c.CurrentInput(**(applicability | {
                'subject': c.read_ref(applicability['subject']),
                'observation': c.read_ref(applicability['observation']),
            })),
        }))

    decision = raw['authorization']
    binding = decision['oad']
    return Decision(**(raw | {
        'applicability': c.read_ref(raw['applicability']),
        'authorization': c.Authorization(**(decision | {
            'oad': a.OADBinding(**(binding | {
                'oad': c.read_ref(binding['oad']),
                'boundary': c._read_boundary(binding['boundary']),
                'key': c._read_key(binding['key']),
            })),
            'actor': a.Identity(**decision['actor']),
            'request_namespace': a.Identity(**decision['request_namespace']),
            'request_identity': a.Identity(**decision['request_identity']),
            'policy': c.read_ref(decision['policy']),
            'source_order': c.read_ref(decision['source_order']),
            'current_inputs': tuple(c.CurrentInput(**(item | {
                'subject': c.read_ref(item['subject']), 'observation': c.read_ref(item['observation']),
            })) for item in decision['current_inputs']),
        })),
    }))
