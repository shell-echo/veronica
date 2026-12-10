"""Private premises and receipts for an owner-local OAD restriction."""

from __future__ import annotations

from dataclasses import dataclass, field

import allocation as a
import consumption as c


@dataclass(frozen=True)
class Command:
    oad: a.Ref
    boundary: a.Boundary
    reason: a.Ref


@dataclass(frozen=True)
class SuccessorCommand:
    oad: a.Ref
    boundary: a.Boundary
    successor: a.Ref
    successor_watermark: str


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


def valid_successor(value):
    return (
        type(value) is SuccessorCommand
        and a._ref(value.oad, a.AUTHORIZATION, a.OAD)
        and a._ref(value.successor, a.AUTHORIZATION, a.OAD)
        and value.oad.identity != value.successor.identity
        and a._boundary(value.boundary)
        and c._digest(value.successor_watermark)
    )


def read_successor(raw):
    return SuccessorCommand(**(raw | {
        'oad': c.read_ref(raw['oad']),
        'boundary': c._read_boundary(raw['boundary']),
        'successor': c.read_ref(raw['successor']),
    }))


@dataclass(frozen=True)
class LocalDisposition:
    state: str
    cut_digest: str
    watermark: str | None
    usable: bool = field(default=False, init=False)
