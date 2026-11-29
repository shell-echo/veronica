"""Bounded inputs for rechecking one committed OAD at a local read boundary."""

from dataclasses import dataclass, field

import allocation as a
import consumption as c


@dataclass(frozen=True)
class Use:
    oad: a.Ref
    boundary: a.Boundary
    actor: a.Identity
    payload_digest: str


def valid_use(value):
    return (
        type(value) is Use and a._ref(value.oad, a.AUTHORIZATION, a.OAD)
        and a._boundary(value.boundary) and a._identity(value.actor)
        and c._digest(value.payload_digest)
    )


@dataclass(frozen=True)
class Observation:
    use: Use
    current: tuple[c.CurrentInput, ...]
    source_order: a.Ref
    ordering: str


def valid_observation(value, use):
    return (
        type(value) is Observation and valid_use(value.use) and value.use == use
        and type(value.current) is tuple and all(c._current(item) for item in value.current)
        and a._ref(value.source_order, a.AUTHORIZATION, c.SOURCE_ORDER)
        and type(value.ordering) is str and value.ordering == 'established'
    )


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    cut_digest: str | None = None
    usable: bool = field(default=False, init=False)
    effect_permitted: bool = field(default=False, init=False)
