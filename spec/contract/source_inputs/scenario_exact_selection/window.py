"""Private r36 window/use content relations, never trusted time or admission.

Window/profile declarations are NOT extracted from Scenario bytes here. Integers
are synthetic coordinates in an explicitly selected time domain, not timestamps
or a clock protocol. All inputs remain claims, including the independent side.
"""
from dataclasses import dataclass, field
import re

import selection as s

NEW_USE = ('assessment', 'execution', 'repetition', 'proof-consumption')
OTHER_PHASE = ('historical-comparison', 'in-flight-observation', 'stop', 'cleanup', 'recovery')
UNPROVEN = s.UNPROVEN + (
    'window_extraction_from_complete_native_scenario',
    'independent_selected_profile_authority_and_requirements',
    'governed_time_authenticity_freshness_and_independent_acquisition',
    'actual_boundary_original_domain_controls_and_history',
)


@dataclass(frozen=True)
class Scope:
    scenario: s.Ref
    profile: str
    profile_digest: str
    time_domain: str


@dataclass(frozen=True)
class Window:
    scope: Scope
    lower: int
    upper: int


@dataclass(frozen=True)
class Design:
    scope: Scope
    window_required: bool
    window: object  # Window or None; strict runtime checks precede comparison.


@dataclass(frozen=True)
class Use:
    scope: Scope
    consumer: str
    occurrence: str
    phase: str
    time_sample: str


@dataclass(frozen=True)
class TimeClaim:
    use: Use
    tick: int


@dataclass(frozen=True)
class Relation:
    selection: s.Comparison
    use: Use
    window_relation: str
    new_use_window_block: object  # bool for a new use; None for original-domain phases.
    unresolved: bool = field(default=True, init=False)
    source_authenticated: bool = field(default=False, init=False)
    source_current: bool = field(default=False, init=False)
    read_authorized: bool = field(default=False, init=False)
    use_authorized: bool = field(default=False, init=False)
    witness_execution: bool = field(default=False, init=False)
    witness_passed: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)
    original_domain_controls_required: bool = field(default=True, init=False)
    kernel_obligations_waived: bool = field(default=False, init=False)
    automatic_cancellation: bool = field(default=False, init=False)
    automatic_restoration: bool = field(default=False, init=False)
    historical_outcomes_rewritten: bool = field(default=False, init=False)
    other_owner_limits_overridden: bool = field(default=False, init=False)
    unproven: tuple = field(default=UNPROVEN, init=False)


def _scope(value):
    s.need(type(value) is Scope, 'scope-type')
    s._ref(value.scenario)
    s._text(value.profile)
    s._text(value.time_domain)
    s.need(type(value.profile_digest) is str and
           re.fullmatch('sha256:[0-9a-f]{64}', value.profile_digest) is not None,
           'profile-digest-format')


def _tick(value):
    # Private finite test domain, not a policy threshold or an OS hard limit.
    s.need(type(value) is int and -(2 ** 63) <= value < 2 ** 63, 'tick-domain')


def _design(value):
    s.need(type(value) is Design, 'design-type')
    _scope(value.scope)
    s.need(type(value.window_required) is bool, 'window-requirement-type')
    if value.window is not None:
        s.need(type(value.window) is Window, 'window-type')
        _scope(value.window.scope)
        s.need(value.window.scope == value.scope, 'window-design-scope')
        _tick(value.window.lower)
        _tick(value.window.upper)
        s.need(value.window.lower <= value.window.upper, 'window-order')


def _use(value):
    s.need(type(value) is Use, 'use-type')
    _scope(value.scope)
    for text in (value.consumer, value.occurrence, value.time_sample):
        s._text(text)
    s.need(type(value.phase) is str and value.phase in NEW_USE + OTHER_PHASE, 'use-phase')


def assess(actual, *, expected, expected_key, actual_key, known_claims,
           expected_design, actual_design, expected_use, actual_use, time_claim=None):
    """Join exact content selection, declared design and one preselected use.

    The expected content/design/use must be chosen independently before receiving
    actual inputs. Equality cannot establish that independence or authenticate
    any declaration. The sample label is bound to this occurrence and phase;
    replay within the same binding still cannot establish freshness. No prior
    Relation or caller-provided permission/trusted-time Boolean is accepted.
    """
    selection = s.compare(actual, expected=expected, expected_key=expected_key,
                          actual_key=actual_key, known_claims=known_claims)
    for design in (expected_design, actual_design):
        _design(design)
        s.need(design.scope.scenario == selection.ref, 'design-exact-scenario')
    s.need(actual_design == expected_design, 'independent-design')
    for use in (expected_use, actual_use):
        _use(use)
        s.need(use.scope == expected_design.scope, 'use-design-scope')
    s.need(actual_use == expected_use, 'independent-use')
    # Check all known claims before returning a missing-window/time result.
    if time_claim is not None:
        s.need(type(time_claim) is TimeClaim, 'time-claim-type')
        _use(time_claim.use)
        _tick(time_claim.tick)
        s.need(time_claim.use == expected_use, 'time-use-binding')

    window = expected_design.window
    if window is None:
        relation = 'missing-required-window' if expected_design.window_required else 'no-declared-window'
    elif time_claim is None:
        relation = 'missing-time'
    elif time_claim.tick < window.lower:
        relation = 'before-declared-window'
    elif time_claim.tick > window.upper:
        relation = 'after-declared-window'
    elif time_claim.tick in (window.lower, window.upper):
        # No endpoint inclusivity rule is issued by the selected Blueprint.
        relation = 'endpoint-unresolved'
    else:
        relation = 'inside-declared-window'
    block = None
    if expected_use.phase in NEW_USE:
        block = relation not in ('inside-declared-window', 'no-declared-window')
    return Relation(selection, expected_use, relation, block)
