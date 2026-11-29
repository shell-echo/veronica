"""Finite authorized OAD content and independent commit observations."""

from dataclasses import asdict, dataclass
import hashlib
import json
import re

import allocation as a


SOURCE_ORDER = 'source-commit-order'
POLICY = 'operation-authorization-policy'
CURRENT_INPUT = 'current-input-observation'
SUCCESSOR = 'approval-use-successor'


@dataclass(frozen=True)
class CurrentInput:
    subject: a.Ref
    observation: a.Ref
    disposition: str


@dataclass(frozen=True)
class Authorization:
    oad: a.OADBinding
    actor: a.Identity
    request_namespace: a.Identity
    request_identity: a.Identity
    payload_digest: str
    outcome: str
    policy: a.Ref
    current_inputs: tuple[CurrentInput, ...]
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


def _current(value):
    return (
        type(value) is CurrentInput and a._ref(value.subject)
        and a._ref(value.observation, value.subject.issuer, CURRENT_INPUT)
        and type(value.disposition) is str and value.disposition == 'current'
    )


def valid(value):
    return (
        type(value) is Authorization and type(value.oad) is a.OADBinding
        and a._ref(value.oad.oad, a.AUTHORIZATION, a.OAD)
        and a._boundary(value.oad.boundary) and a._key(value.oad.key)
        and a._ref(value.oad.grant, a.APPROVAL, a.GRANT)
        and a._ref(value.oad.reservation, a.AUTHORIZATION, a.RESERVATION)
        and a._identity(value.actor) and a._identity(value.request_namespace)
        and a._identity(value.request_identity) and _digest(value.payload_digest)
        and type(value.outcome) is str and value.outcome == 'authorized'
        and a._ref(value.policy, a.AUTHORIZATION, POLICY)
        and type(value.current_inputs) is tuple and bool(value.current_inputs)
        and all(_current(item) for item in value.current_inputs)
        and len({(item.subject.kind, item.subject.issuer, item.subject.identity)
                 for item in value.current_inputs}) == len(value.current_inputs)
        and {value.oad.grant, value.policy} <= {item.subject for item in value.current_inputs}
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


def read_ref(raw):
    return a.Ref(**(raw | {'identity': a.Identity(**raw['identity'])}))


def _read_boundary(raw):
    return a.Boundary(**{
        name: read_ref(value) if name == 'operation' else a.Identity(**value)
        for name, value in raw.items()
    })


def _read_key(raw):
    return a.AuthorityKey(**(raw | {'authority': a.Identity(**raw['authority']),
                                    'allocation': a.Identity(**raw['allocation'])}))


def read_reservation(raw):
    return a.ReservationBinding(**(raw | {
        'reservation': read_ref(raw['reservation']),
        'grant': read_ref(raw['grant']),
        'key': _read_key(raw['key']),
        'boundary': _read_boundary(raw['boundary']),
    }))


def read_authorization(raw):
    binding = raw['oad']
    return Authorization(**(raw | {
        'oad': a.OADBinding(**(binding | {
            'oad': read_ref(binding['oad']),
            'boundary': _read_boundary(binding['boundary']),
            'key': _read_key(binding['key']),
            'grant': read_ref(binding['grant']),
            'reservation': read_ref(binding['reservation']),
        })),
        'actor': a.Identity(**raw['actor']),
        'request_namespace': a.Identity(**raw['request_namespace']),
        'request_identity': a.Identity(**raw['request_identity']),
        'policy': read_ref(raw['policy']),
        'source_order': read_ref(raw['source_order']),
        'current_inputs': tuple(CurrentInput(**(item | {
            'subject': read_ref(item['subject']), 'observation': read_ref(item['observation']),
        })) for item in raw['current_inputs']),
    }))
