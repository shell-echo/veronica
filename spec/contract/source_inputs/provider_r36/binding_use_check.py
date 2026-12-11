"""Compare an explicit BP02 decision at a finite Binding use boundary."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import sqlite3

import binding_prerequisites as prerequisites
from binding_issuance import BINDING, BindingStore
from definition_issuance import Head
from projection_issuance import ProjectionStore
from projection_source_binding import ProjectionInput, _projection
import provider


DECISION_KIND = 'binding-lifecycle-decision'


@dataclass(frozen=True)
class Decision:
    ref: prerequisites.Ref
    binding: prerequisites.Ref
    binding_checkpoint: str
    prerequisite_checkpoint: str
    outcome: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    checkpoint: str | None = None
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ProjectionSelection:
    store: ProjectionStore
    head: Head
    issued: ProjectionInput
    selected: ProjectionInput
    observed: ProjectionInput


def _decision_error(decision):
    if (type(decision) is not Decision
            or not prerequisites._ref(decision.ref, DECISION_KIND, owner=prerequisites.AUTHORITY)
            or not prerequisites._ref(decision.binding, BINDING, owner=prerequisites.AUTHORITY)
            or not prerequisites._digest(decision.prerequisite_checkpoint)
            or not prerequisites._digest(decision.binding_checkpoint)
            or type(decision.outcome) is not str
            or decision.outcome not in {'use', 'revoked'}):
        return 'typed-binding-use-decision'
    try:
        content = asdict(decision)
        del content['ref']['digest']
        valid_digest = decision.ref.digest == provider.digest(provider.canonical(content))
    except (TypeError, ValueError):
        valid_digest = False
    return None if valid_digest else 'binding-use-decision-digest'


def compare_for_new_use(store, *, expected_head, selected_inputs, observed_inputs,
                        selected_decision, observed_decision, decision):
    """Recheck the local Binding and independent decision and prerequisite premises."""
    if type(store) is not BindingStore or type(selected_inputs) is not prerequisites.Inputs:
        return Result('unresolved', 'typed-binding-selection')
    try:
        binding = prerequisites._binding_body(selected_inputs.binding)
        binding_ref = prerequisites.Ref(BINDING, **binding['identity'],
                                        digest=provider.digest(selected_inputs.binding))
        local = store.compare_local_current(expected_head=expected_head,
                                            expected_fact_digest=binding_ref.digest)
    except (KeyError, RecursionError, TypeError, ValueError, sqlite3.Error):
        return Result('unresolved', 'binding-local-current')

    problem = _decision_error(decision)
    if problem is not None:
        return Result('unresolved', problem)

    for observation in (selected_decision, observed_decision):
        if (type(observation) is not prerequisites.Observation
                or not prerequisites._ref(observation.ref, DECISION_KIND, owner=prerequisites.AUTHORITY)
                or not prerequisites._digest(observation.cut_digest)
                or not prerequisites._digest(observation.context_digest)
                or type(observation.status) is not str
                or type(observation.applicability) is not str):
            return Result('unresolved', 'typed-binding-use-observation')
        if observation.status != 'current' or observation.applicability != 'applicable':
            return Result('blocked', 'binding-use-decision-not-current-applicable')
    if (selected_decision != observed_decision or observed_decision.ref != decision.ref
            or observed_decision.context_digest != local.checkpoint
            or decision.binding != binding_ref or decision.binding_checkpoint != local.checkpoint):
        return Result('blocked', 'binding-use-decision-drift')
    if decision.outcome == 'revoked':
        return Result('blocked', 'binding-use-revoked')

    key = provider.canonical(provider._fact_key(binding))
    checked = prerequisites.compare(selected_inputs, observed_inputs, expected_key=key)
    if checked.state != 'revalidated':
        return Result(checked.state, checked.reason)
    if checked.checkpoint != decision.prerequisite_checkpoint:
        return Result('blocked', 'binding-use-prerequisite-drift')
    checkpoint = provider.digest(provider.canonical({
        'decision_digest': decision.ref.digest,
        'decision_cut_digest': observed_decision.cut_digest,
    }))
    return Result('revalidated', 'binding-use-checkpoint-only', checkpoint)


def compare_with_projection(store, *, expected_head, selected_inputs, observed_inputs,
                            selected_decision, observed_decision, decision, projection):
    """Require the local projection and original-source cut used by the decision."""
    binding = compare_for_new_use(store, expected_head=expected_head, selected_inputs=selected_inputs,
                                  observed_inputs=observed_inputs, selected_decision=selected_decision,
                                  observed_decision=observed_decision, decision=decision)
    if binding.state != 'revalidated':
        return binding
    if type(projection) is not ProjectionSelection or type(projection.store) is not ProjectionStore:
        return Result('unresolved', 'typed-projection-selection')
    try:
        current = projection.store.compare_local_current(
            expected_head=projection.head, issued=projection.issued,
            expected=projection.selected, actual=projection.observed,
        )
        projection_raw = projection.selected.projection
        projection_fact = _projection(projection_raw)
        binding_fact = prerequisites._binding_body(selected_inputs.binding)
    except (KeyError, RecursionError, TypeError, ValueError, sqlite3.Error):
        return Result('unresolved', 'projection-local-current')

    ref = prerequisites.Ref(prerequisites.PROJECTION, **projection_fact['identity'],
                            digest=provider.digest(projection_raw))
    expected_ref = selected_inputs.basis.projection
    if ref != expected_ref or (projection_fact['lineage'], projection_fact['scope']) != (
            binding_fact['lineage'], binding_fact['scope']):
        return Result('blocked', 'binding-projection-drift')
    projection_observation = next(item for item in selected_inputs.observations if item.ref == expected_ref)
    if projection_observation.cut_digest != current.checkpoint:
        return Result('blocked', 'binding-projection-cut-drift')
    checkpoint = provider.digest(provider.canonical({
        'profile': 'provider-binding-use-with-projection-v1',
        'binding_use_checkpoint': binding.checkpoint,
        'projection_checkpoint': current.checkpoint,
    }))
    return Result('revalidated', 'binding-projection-checkpoint-only', checkpoint)
