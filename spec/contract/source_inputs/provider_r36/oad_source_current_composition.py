"""Finite composition of Provider OAD content and source/current checkpoints."""
from dataclasses import dataclass

from provider_authorization_content import validate as validate_oad
from source_current_composition import compose as compose_source_current


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    oad_revalidated: bool = False
    source_current_revalidated: bool = False
    revalidated: bool = False
    unresolved: bool = True
    authorized: bool = False
    credential_issued: bool = False
    attempt_created: bool = False
    effect_permitted: bool = False


def compose(oad_expected, oad_actual, *, source_cut_ref, source_expected,
            source_actual, source_refs, observation, request):
    oad = validate_oad(oad_expected, oad_actual)
    if oad.state != 'revalidated':
        return Result(oad.state, 'oad-' + oad.reason)
    if oad_expected.outcome != 'authorized':
        return Result('blocked', 'oad-outcome-not-authorized', oad_revalidated=True)

    source_current = compose_source_current(
        source_expected, source_actual, source_refs, observation, request,
    )
    if source_current.state != 'revalidated':
        return Result(
            source_current.state, 'source-current-' + source_current.reason,
            oad_revalidated=True,
        )
    if (
        oad_expected.binding_ref != request.binding_ref
        or oad_expected.configuration_ref != request.configuration_ref
        or oad_expected.lineage_refs != request.lineage
        or oad_expected.purpose_ref != request.purpose
        or oad_expected.source_cut_ref != source_cut_ref
        or oad_expected.expected_current_ref != observation.decision_ref
    ):
        return Result(
            'unresolved', 'oad-source-current-binding',
            oad_revalidated=True, source_current_revalidated=True,
        )
    return Result(
        'revalidated', 'oad-source-current-checkpoint-only',
        oad_revalidated=True, source_current_revalidated=True, revalidated=True,
    )
