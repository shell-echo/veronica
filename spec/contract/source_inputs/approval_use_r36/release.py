"""Explicit release content for a selected approval reservation."""

from dataclasses import asdict, dataclass
import hashlib
import json
import re

import allocation as a
from consumption import SUCCESSOR, read_ref


RELEASE = 'approval-release-decision'


@dataclass(frozen=True)
class Decision:
    ref: a.Ref
    reservation: a.Ref
    actor: a.Identity
    request_namespace: a.Identity
    request_identity: a.Identity
    payload_digest: str
    disposition: str


def _hash(body):
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def content_digest(value):
    body = asdict(value)
    del body['ref']['digest']
    return _hash(body)


def valid(value):
    return (
        type(value) is Decision and a._ref(value.ref, a.AUTHORIZATION, RELEASE)
        and a._ref(value.reservation, a.AUTHORIZATION, a.RESERVATION)
        and a._identity(value.actor) and a._identity(value.request_namespace) and a._identity(value.request_identity)
        and type(value.payload_digest) is str and re.fullmatch(r'sha256:[a-f0-9]{64}', value.payload_digest)
        and type(value.disposition) is str and value.disposition == 'released'
        and value.ref.digest == content_digest(value)
    )


def successor_digest(successor, reservation, decision):
    return _hash({
        'predecessor': asdict(reservation),
        'decision': asdict(decision),
        'identity': asdict(successor.identity),
        'revision': successor.revision,
        'state': 'released',
    })


def valid_successor(successor, reservation, decision):
    return (a._ref(successor, a.AUTHORIZATION, SUCCESSOR)
            and successor.identity == reservation.identity and successor.revision != reservation.revision
            and successor.digest == successor_digest(successor, reservation, decision))


def read_decision(raw):
    return Decision(**(raw | {
        'ref': read_ref(raw['ref']),
        'reservation': read_ref(raw['reservation']),
        'actor': a.Identity(**raw['actor']),
        'request_namespace': a.Identity(**raw['request_namespace']),
        'request_identity': a.Identity(**raw['request_identity']),
    }))
