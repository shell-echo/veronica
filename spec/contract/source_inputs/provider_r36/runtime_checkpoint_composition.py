"""Finite composition of Provider activation, dispatchability, and OAD checkpoints."""
from dataclasses import dataclass

from oad_source_current_composition import compose as compose_oad_source_current
from provider_activation import validate as validate_activation
from provider_dispatchability import validate as validate_dispatchability


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    activation_revalidated: bool = False
    dispatchability_revalidated: bool = False
    oad_source_current_revalidated: bool = False
    revalidated: bool = False
    unresolved: bool = True
    activation_authorized: bool = False
    dispatchable: bool = False
    final_authorized: bool = False
    authorized: bool = False
    credential_issued: bool = False
    attempt_created: bool = False
    effect_permitted: bool = False


def compose(activation_expected, activation_actual, dispatchability_expected,
            dispatchability_actual, oad_expected, oad_actual, *, source_cut_ref,
            source_expected, source_actual, source_refs, observation, request):
    activation = validate_activation(activation_expected, activation_actual)
    if activation.state != 'revalidated':
        return Result(activation.state, 'activation-' + activation.reason)
    if activation_expected.outcome != 'active':
        return Result('blocked', 'activation-outcome-not-active', activation_revalidated=True)

    dispatchability = validate_dispatchability(dispatchability_expected, dispatchability_actual)
    if dispatchability.state != 'revalidated':
        return Result(
            dispatchability.state, 'dispatchability-' + dispatchability.reason,
            activation_revalidated=True,
        )
    if dispatchability_expected.outcome != 'dispatchable':
        return Result(
            'blocked', 'dispatchability-outcome-not-dispatchable',
            activation_revalidated=True, dispatchability_revalidated=True,
        )

    oad_source_current = compose_oad_source_current(
        oad_expected, oad_actual, source_cut_ref=source_cut_ref,
        source_expected=source_expected, source_actual=source_actual,
        source_refs=source_refs, observation=observation, request=request,
    )
    if oad_source_current.state != 'revalidated':
        return Result(
            oad_source_current.state, 'oad-source-current-' + oad_source_current.reason,
            activation_revalidated=True, dispatchability_revalidated=True,
        )
    if (
        activation_expected.binding_ref != request.binding_ref
        or activation_expected.configuration_ref != request.configuration_ref
        or activation_expected.activation_ref != dispatchability_expected.activation_ref
        or activation_expected.activation_ref != oad_expected.activation_ref
        or dispatchability_expected.dispatchability_ref != oad_expected.dispatchability_ref
        or dispatchability_expected.operation_ref != oad_expected.operation_ref
        or dispatchability_expected.port_profile_ref != oad_expected.port_profile_ref
        or dispatchability_expected.scope_ref != oad_expected.scope_ref
        or activation_expected.scope != request.scope
        or activation_expected.purpose != request.purpose
        or activation_expected.expected_current != observation.decision_ref
    ):
        return Result(
            'unresolved', 'runtime-checkpoint-binding',
            activation_revalidated=True, dispatchability_revalidated=True,
            oad_source_current_revalidated=True,
        )
    return Result(
        'revalidated', 'runtime-checkpoint-only',
        activation_revalidated=True, dispatchability_revalidated=True,
        oad_source_current_revalidated=True, revalidated=True,
    )
