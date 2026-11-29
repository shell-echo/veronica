"""Private evidence for a recorded denied or unresolved OAD."""

from dataclasses import asdict, dataclass
import hashlib
import json
import re

import allocation as a
from consumption import _read_boundary, _read_key, read_ref


REASONS = {'denied': 'denial-reason', 'unresolved': 'unresolved-reason'}


@dataclass(frozen=True)
class Decision:
    oad: a.OADBinding
    actor: a.Identity
    request_namespace: a.Identity
    request_identity: a.Identity
    payload_digest: str
    outcome: str
    reason: a.Ref
    audit_required: bool


def content_digest(value):
    body = asdict(value)
    del body['oad']['oad']['digest']
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _valid_content(value):
    return (
        type(value) is Decision and type(value.oad) is a.OADBinding
        and a._ref(value.oad.oad, a.AUTHORIZATION, a.OAD)
        and a._boundary(value.oad.boundary) and a._key(value.oad.key)
        and a._identity(value.actor) and a._identity(value.request_namespace)
        and a._identity(value.request_identity) and type(value.payload_digest) is str
        and re.fullmatch(r'sha256:[a-f0-9]{64}', value.payload_digest) is not None
        and type(value.outcome) is str and value.outcome in REASONS
        and a._ref(value.reason, a.AUTHORIZATION, REASONS[value.outcome])
        and value.audit_required is False
    )


def valid(value):
    return (
        _valid_content(value)
        and a._ref(value.oad.grant, a.APPROVAL, a.GRANT)
        and a._ref(value.oad.reservation, a.AUTHORIZATION, a.RESERVATION)
        and value.oad.oad.digest == content_digest(value)
    )


def read_decision(raw):
    binding = raw['oad']
    return Decision(**(raw | {
        'oad': a.OADBinding(**(binding | {
            'oad': read_ref(binding['oad']),
            'boundary': _read_boundary(binding['boundary']),
            'key': _read_key(binding['key']),
            'grant': None if binding['grant'] is None else read_ref(binding['grant']),
            'reservation': None if binding['reservation'] is None else read_ref(binding['reservation']),
        })),
        'actor': a.Identity(**raw['actor']),
        'request_namespace': a.Identity(**raw['request_namespace']),
        'request_identity': a.Identity(**raw['request_identity']),
        'reason': read_ref(raw['reason']),
    }))
