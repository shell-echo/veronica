"""Compose an exact local OAD check with the bounded BP04 attempt journal."""

from dataclasses import asdict
from functools import partial
import json
import sqlite3

import consumer
from dispatch import LINEAGE, Registry, Request
from reservation_store import ReservationRejected, ReservationStore


def _reference_text(value):
    return json.dumps(asdict(value), sort_keys=True, separators=(',', ':'))


class LocalOADRegistry(Registry):
    """Check the selected OAD before recording each fresh capability attempt."""

    def __init__(self, inputs, *, store, selected_use):
        super().__init__(inputs)
        if type(store) is not ReservationStore or not consumer.valid_use(selected_use):
            raise ValueError('typed-local-oad-selection')
        self._store = store
        self._selected_use = selected_use

    def begin(self, request, *, expected_observation=None, observed=None):
        return self.apply(request, expected_observation=expected_observation, observed=observed)

    def apply(self, request, *, expected_observation=None, observed=None):
        if type(request) is not Request:
            return self._result('malformed-dispatch-request')
        return self._apply(request, before_begin=partial(
            self._check_oad, request, expected_observation, observed,
        ))

    def _check_oad(self, request, expected_observation, observed):
        selected = self._selected_use
        lineage = tuple((name, _reference_text(getattr(selected.boundary, name))) for name in LINEAGE)
        if (request.operation_kind != 'capability-invocation'
                or request.operation_ref != _reference_text(selected.boundary.operation)
                or request.oad_ref != _reference_text(selected.oad)
                or request.actor_ref != _reference_text(selected.actor)
                or request.lineage != lineage
                or request.payload_digest != selected.payload_digest
                or (selected.handling_purpose is not None and request.purpose != selected.handling_purpose)):
            return self._result('dispatch-oad-binding-mismatch')
        try:
            check = self._store.check_oad_use(
                selected, expected_observation=expected_observation, observed=observed,
            )
        except (ReservationRejected, sqlite3.Error):
            return self._result('dispatch-oad-history-unavailable')
        if check.state != 'revalidated':
            return self._result(check.reason)
        if selected.handling_policy is None:
            return self._result('oad-handling-applicability')
        return None
