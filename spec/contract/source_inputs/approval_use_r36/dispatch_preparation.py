"""Compose an exact local OAD check with the bounded BP04 attempt journal."""

from dataclasses import asdict, dataclass
from functools import partial
import hashlib
import json
import sqlite3

import consumer
from allocation import AUTHORIZATION
from dispatch import LINEAGE, Registry, Request
from reservation_store import ReservationRejected, ReservationStore


def _reference_text(value):
    return json.dumps(asdict(value), sort_keys=True, separators=(',', ':'))


def _proof_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


@dataclass(frozen=True)
class SourceProofs:
    applicability: bytes
    handling: bytes


def source_proof_message(request, observation, role):
    """Encode a fixture assertion for one original owner and one exact begin request."""
    if role == 'applicability':
        assertion = observation.handling_applicability
    elif role == 'handling':
        assertion = observation.handling
    else:
        raise ValueError('dispatch-source-proof-role')
    data = {
        'profile': 'r36-dispatch-source-proof-fixture-v1',
        'role': role,
        'request_digest': hashlib.sha256(_proof_bytes(asdict(request))).hexdigest(),
        'use': asdict(observation.use),
        'source_order': asdict(observation.source_order),
        'assertion': asdict(assertion),
    }
    return _proof_bytes(data)


class LocalOADRegistry(Registry):
    """Check the selected OAD before recording each fresh capability attempt."""

    def __init__(self, inputs, *, store, selected_use, verify_source=None):
        super().__init__(inputs)
        if type(store) is not ReservationStore or not consumer.valid_use(selected_use):
            raise ValueError('typed-local-oad-selection')
        self._store = store
        self._selected_use = selected_use
        self._verify_source = verify_source
        self._checking_sources = False

    def begin(self, request, *, expected_observation=None, observed=None, source_proofs=None):
        return self.apply(request, expected_observation=expected_observation, observed=observed,
                          source_proofs=source_proofs)

    def apply(self, request, *, expected_observation=None, observed=None, source_proofs=None):
        if self._checking_sources:
            return self._result('dispatch-source-verification-in-progress')
        if type(request) is not Request:
            return self._result('malformed-dispatch-request')
        return self._apply(request, before_begin=partial(
            self._check_oad, request, expected_observation, observed, source_proofs,
        ))

    def _check_oad(self, request, expected_observation, observed, source_proofs):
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

        self._checking_sources = True
        try:
            problem = self._source_proof_problem(request, observed, source_proofs)
        finally:
            self._checking_sources = False
        if problem is not None:
            return self._result(problem)

        try:
            after = self._store.check_oad_use(
                selected, expected_observation=expected_observation, observed=observed,
            )
        except (ReservationRejected, sqlite3.Error):
            return self._result('dispatch-oad-history-unavailable')
        if after.state != 'revalidated' or after.cut_digest != check.cut_digest:
            return self._result('dispatch-oad-cut-changed')
        return None

    def _source_proof_problem(self, request, observed, source_proofs):
        if type(source_proofs) is not SourceProofs or not callable(self._verify_source):
            return 'dispatch-source-proof-unavailable'
        for role, owner, proof in (
            ('applicability', AUTHORIZATION, source_proofs.applicability),
            ('handling', consumer.HANDLING_AUTHORITY, source_proofs.handling),
        ):
            if type(proof) is not bytes or not proof:
                return 'dispatch-source-proof-unavailable'
            try:
                verified = self._verify_source(owner, source_proof_message(request, observed, role), proof)
            except (LookupError, OSError, ValueError):
                return 'dispatch-source-proof-unavailable'
            if verified is not True:
                return 'dispatch-source-proof-unverified'
        return None
