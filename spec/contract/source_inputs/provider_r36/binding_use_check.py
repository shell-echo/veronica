"""Compare an explicit BP02 decision at a finite Binding use boundary."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import sqlite3

import binding_prerequisites as prerequisites
from binding_issuance import BINDING, BindingStore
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

    if (type(decision) is not Decision
            or not prerequisites._ref(decision.ref, DECISION_KIND, owner=prerequisites.AUTHORITY)
            or not prerequisites._ref(decision.binding, BINDING, owner=prerequisites.AUTHORITY)
            or not prerequisites._digest(decision.prerequisite_checkpoint)
            or not prerequisites._digest(decision.binding_checkpoint)
            or type(decision.outcome) is not str
            or decision.outcome not in {'use', 'revoked'}):
        return Result('unresolved', 'typed-binding-use-decision')

    try:
        content = asdict(decision)
        del content['ref']['digest']
        valid_digest = decision.ref.digest == provider.digest(provider.canonical(content))
    except (TypeError, ValueError):
        valid_digest = False
    if not valid_digest:
        return Result('unresolved', 'binding-use-decision-digest')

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
