"""Finite authorized OAD content and independent commit observations."""

from dataclasses import asdict, dataclass
import hashlib
import json
import re

import allocation as a


SOURCE_ORDER = 'source-commit-order'
SUCCESSOR = 'approval-use-successor'


@dataclass(frozen=True)
class Authorization:
    oad: a.OADBinding
    actor: a.Identity
    payload_digest: str
    outcome: str
    policy: a.Ref
    current_inputs: tuple[a.Ref, ...]
    source_order: a.Ref
    ordering: str
    audit_required: bool


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[a-f0-9]{64}', value) is not None


def content_digest(value):
    """Digest of this private complete decision value, excluding its own Digest."""
    body = asdict(value)
    del body['oad']['oad']['digest']
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def valid(value):
    return (
        type(value) is Authorization and type(value.oad) is a.OADBinding
        and a._ref(value.oad.oad, a.AUTHORIZATION, a.OAD)
        and a._boundary(value.oad.boundary) and a._key(value.oad.key)
        and a._ref(value.oad.grant, a.APPROVAL, a.GRANT)
        and a._ref(value.oad.reservation, a.AUTHORIZATION, a.RESERVATION)
        and a._identity(value.actor) and _digest(value.payload_digest)
        and type(value.outcome) is str and value.outcome == 'authorized'
        and a._ref(value.policy, a.AUTHORIZATION)
        and type(value.current_inputs) is tuple and bool(value.current_inputs)
        and all(a._ref(item) for item in value.current_inputs)
        and len(set(value.current_inputs)) == len(value.current_inputs)
        and a._ref(value.source_order, a.AUTHORIZATION, SOURCE_ORDER)
        and type(value.ordering) is str and value.ordering == 'established'
        and type(value.audit_required) is bool
        and value.oad.oad.digest == content_digest(value)
    )


def successor_digest(successor, reservation, decision):
    body = {'predecessor': asdict(reservation), 'decision': asdict(decision),
            'identity': asdict(successor.identity), 'revision': successor.revision, 'state': 'consumed'}
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def valid_successor(successor, reservation, decision):
    return (a._ref(successor, a.AUTHORIZATION, SUCCESSOR)
            and a._ref(reservation, a.AUTHORIZATION, a.RESERVATION)
            and successor.identity == reservation.identity
            and successor.revision != reservation.revision
            and successor.digest == successor_digest(successor, reservation, decision))
