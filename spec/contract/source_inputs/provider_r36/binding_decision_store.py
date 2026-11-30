"""Owner-local fixture for applied BP02 Binding lifecycle decisions."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import sqlite3

import binding_prerequisites as prerequisites
from binding_issuance import BINDING
from binding_use_check import DECISION_KIND, Decision, Result, _decision_error, compare_with_projection
from definition_issuance import AUTHORITY, _LocalIssuanceStore, _check_head
import provider


@dataclass(frozen=True)
class LocalRead:
    decision: Decision
    observation: prerequisites.Observation
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


def _identity(ref):
    return dict(space=ref.space, namespace_owner=ref.namespace_owner, local_identity=ref.local_identity)


class BindingDecisionStore(_LocalIssuanceStore):
    """Store a selected applied decision family for one immutable Binding subject."""

    _kind = DECISION_KIND
    _profile = 'provider-binding-decision-local-v1'

    def __init__(self, connection, *, binding, identity, create=False):
        provider.need(prerequisites._ref(binding, BINDING, owner=AUTHORITY), 'binding-decision-subject')
        self._binding = binding
        key = dict(kind=DECISION_KIND, authority=AUTHORITY, allocation=_identity(binding), identity=identity)
        super().__init__(connection, key, create=create)

    def _store_binding(self):
        return provider.canonical({'key': json.loads(self._key), 'subject': asdict(self._binding)})

    def _encode(self, decision):
        problem = _decision_error(decision)
        provider.need(problem is None, problem)
        provider.need(decision.binding == self._binding, 'binding-decision-subject')
        identity = _identity(decision.ref)
        return provider.canonical({
            'kind': DECISION_KIND,
            'allocation': _identity(self._binding),
            'identity': dict(identity, revision=decision.ref.revision),
            'decision': asdict(decision),
        })

    @staticmethod
    def _decision(record):
        content = dict(record['decision'])
        content['ref'] = prerequisites.Ref(**content['ref'])
        content['binding'] = prerequisites.Ref(**content['binding'])
        return Decision(**content)

    def _encode_fact(self, record):
        return self._encode(self._decision(record))

    @staticmethod
    def _check_scope(previous, actual):
        provider.need(previous['decision']['binding'] == actual['decision']['binding'],
                      'binding-decision-subject')

    def apply(self, request, *, selected, observed, predecessor):
        """Record an already selected applied decision and its publication intent."""
        raw = self._encode(observed)
        provider.need(self._encode(selected) == raw, 'binding-decision-input-drift')
        return self._issue(request, observed.binding_checkpoint, raw, predecessor)

    def recover(self, request, *, decision, predecessor, expected_head):
        """Return the original receipt as history from the selected journal head."""
        raw = self._encode(decision)
        return self._recover(request, decision.binding_checkpoint, raw, predecessor, expected_head)

    def read_current(self, *, expected_ref, expected_head):
        """Read a separately selected decision from the owner-local journal cut."""
        _check_head(expected_head)
        provider.need(expected_head is not None, 'binding-decision-current-selection')
        provider.need(prerequisites._ref(expected_ref, DECISION_KIND, owner=AUTHORITY),
                      'binding-decision-current-reference')
        with self._transaction(write=False):
            head, record, _ = self._snapshot()
            provider.need(head == expected_head, 'binding-decision-current-head')
            decision = self._decision(record)
            provider.need(decision.ref == expected_ref, 'binding-decision-current-reference')
            observation = prerequisites.Observation(decision.ref, head.event_digest,
                                                     decision.binding_checkpoint, 'current', 'applicable')
            return LocalRead(decision, observation)

    def compare_current_for_new_use(self, binding, *, expected_binding_head, selected_inputs,
                                    observed_inputs, selected_decision, decision_head, projection):
        """Read the selected decision from its journal before checking the use premises."""
        if type(selected_decision) is not prerequisites.Observation:
            return Result('unresolved', 'typed-binding-use-observation')
        try:
            current = self.read_current(expected_ref=selected_decision.ref, expected_head=decision_head)
        except (KeyError, RecursionError, TypeError, ValueError, sqlite3.Error):
            return Result('unresolved', 'binding-decision-local-current')
        return compare_with_projection(
            binding, expected_head=expected_binding_head, selected_inputs=selected_inputs,
            observed_inputs=observed_inputs, selected_decision=selected_decision,
            observed_decision=current.observation, decision=current.decision, projection=projection,
        )
