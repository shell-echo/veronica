"""Private premises and receipts for an owner-local OAD restriction."""

from dataclasses import dataclass, field

import allocation as a
import consumption as c


@dataclass(frozen=True)
class Command:
    oad: a.Ref
    boundary: a.Boundary
    reason: a.Ref


def valid(value):
    return (
        type(value) is Command and a._ref(value.oad, a.AUTHORIZATION, a.OAD)
        and a._boundary(value.boundary)
        and a._ref(value.reason, a.AUTHORIZATION, 'oad-restriction-reason')
    )


def read_command(raw):
    return Command(**(raw | {
        'oad': c.read_ref(raw['oad']),
        'boundary': c._read_boundary(raw['boundary']),
        'reason': c.read_ref(raw['reason']),
    }))


@dataclass(frozen=True)
class LocalDisposition:
    state: str
    cut_digest: str
    watermark: str | None
    usable: bool = field(default=False, init=False)
