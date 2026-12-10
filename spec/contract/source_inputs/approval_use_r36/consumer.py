"""Bounded inputs for rechecking one committed OAD at a local read boundary."""

from __future__ import annotations

from dataclasses import dataclass, field

import allocation as a
import consumption as c


HANDLING = 'DataHandlingDecision'
HANDLING_AUTHORITY = 'Data Handling Authority'


@dataclass(frozen=True)
class Use:
    oad: a.Ref
    boundary: a.Boundary
    actor: a.Identity
    payload_digest: str
    required_current_subjects: tuple[a.Ref, ...] = ()
    handling_purpose: str | None = None
    handling_policy: a.Ref | None = None


def valid_use(value):
    return (
        type(value) is Use and a._ref(value.oad, a.AUTHORIZATION, a.OAD)
        and a._boundary(value.boundary) and a._identity(value.actor)
        and c._digest(value.payload_digest)
        and type(value.required_current_subjects) is tuple
        and all(a._ref(subject) for subject in value.required_current_subjects)
        and len({(subject.kind, subject.issuer, subject.identity)
                 for subject in value.required_current_subjects}) == len(value.required_current_subjects)
        and (value.handling_purpose is None or a._text(value.handling_purpose))
        and (value.handling_policy is None or a._ref(value.handling_policy, a.AUTHORIZATION, c.POLICY))
    )


@dataclass(frozen=True)
class HandlingObservation:
    current: c.CurrentInput
    boundary: a.Boundary
    actor: a.Identity
    payload_digest: str
    purpose: str
    outcome: str


@dataclass(frozen=True)
class HandlingApplicability:
    use: Use
    policy: c.CurrentInput
    outcome: str
    handling: a.Ref | None


@dataclass(frozen=True)
class Observation:
    use: Use
    current: tuple[c.CurrentInput, ...]
    source_order: a.Ref
    ordering: str
    handling: HandlingObservation | None = None
    handling_applicability: HandlingApplicability | None = None


def _valid_handling(value, observation, use):
    return (
        type(value) is HandlingObservation and c._current(value.current)
        and a._ref(value.current.subject, HANDLING_AUTHORITY, HANDLING)
        and value.current in observation.current
        and a._boundary(value.boundary) and value.boundary == use.boundary
        and a._identity(value.actor) and value.actor == use.actor
        and c._digest(value.payload_digest) and value.payload_digest == use.payload_digest
        and a._text(value.purpose) and value.purpose == use.handling_purpose
        and type(value.outcome) is str and value.outcome in {'allowed', 'denied', 'unresolved'}
    )


def _valid_handling_applicability(value, observation, use):
    return (
        type(value) is HandlingApplicability and valid_use(value.use) and value.use == use
        and c._current(value.policy)
        and value.policy.subject == use.handling_policy and value.policy in observation.current
        and type(value.outcome) is str
        and ((value.outcome == 'required' and a._ref(value.handling, HANDLING_AUTHORITY, HANDLING))
             or (value.outcome == 'unresolved' and value.handling is None))
    )


def valid_observation(value, use):
    return (
        type(value) is Observation and valid_use(value.use) and value.use == use
        and type(value.current) is tuple and all(c._current(item) for item in value.current)
        and a._ref(value.source_order, a.AUTHORIZATION, c.SOURCE_ORDER)
        and type(value.ordering) is str and value.ordering == 'established'
        and (value.handling is None or _valid_handling(value.handling, value, use))
        and (value.handling_applicability is None
             or _valid_handling_applicability(value.handling_applicability, value, use))
    )


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    cut_digest: str | None = None
    usable: bool = field(default=False, init=False)
    effect_permitted: bool = field(default=False, init=False)
