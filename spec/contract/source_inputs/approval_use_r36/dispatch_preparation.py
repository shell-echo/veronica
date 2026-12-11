"""Compose an exact local OAD check with the bounded BP04 attempt journal."""

from dataclasses import asdict
from functools import partial
import hashlib
import json
import sqlite3

import consumer
import dispatch_source_access
import dispatch_trust
from dispatch import LINEAGE, Registry, Request
from reservation_store import ReservationRejected, ReservationStore


def _reference_text(value):
    return json.dumps(asdict(value), sort_keys=True, separators=(',', ':'))


def _proof_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def _request_digest(request):
    return 'sha256:' + hashlib.sha256(_proof_bytes(asdict(request))).hexdigest()


def source_read_requests(request, observation, scope):
    """Bind the two reads to the actual independent inputs of this attempt."""
    digest = _request_digest(request)
    return tuple(dispatch_source_access.ReadRequest(scope, observation.use.boundary, target, digest) for target in (
        observation.handling_applicability.policy.observation, observation.handling.current.observation,
    ))


def source_proof_message(request, observation, role, trust_cut, admission):
    """Encode a fixture assertion for one original owner and one exact begin request."""
    if role == 'applicability':
        assertion = observation.handling_applicability
    elif role == 'handling':
        assertion = observation.handling
    else:
        raise ValueError('dispatch-source-proof-role')
    data = {
        'profile': 'r36-dispatch-source-proof-fixture-v4',
        'role': role,
        'request_digest': _request_digest(request),
        'use': asdict(observation.use),
        'source_order': asdict(observation.source_order),
        'assertion': asdict(assertion),
        'trust_cut': asdict(trust_cut),
        'read_admission': asdict(admission),
    }
    return _proof_bytes(data)


class LocalOADRegistry(Registry):
    """Check the selected OAD before recording each fresh capability attempt."""

    def __init__(self, inputs, *, store, selected_use, source_trust=None, read_trust=None,
                 read_scope=None, read_admission=None, admission_trust=None,
                 read_source=None, verify_source=None):
        super().__init__(inputs)
        if type(store) is not ReservationStore or not consumer.valid_use(selected_use):
            raise ValueError('typed-local-oad-selection')
        self._store = store
        self._selected_use = selected_use
        self._source_trust = source_trust
        self._read_trust = read_trust
        self._read_scope = read_scope
        self._read_admission = read_admission
        self._admission_trust = admission_trust
        self._read_source = read_source
        self._verify_source = verify_source
        self._checking_sources = False

    def begin(self, request, *, expected_observation=None, observed=None, admission_proofs=None):
        return self.apply(request, expected_observation=expected_observation, observed=observed,
                          admission_proofs=admission_proofs)

    def apply(self, request, *, expected_observation=None, observed=None, admission_proofs=None):
        if self._checking_sources:
            return self._result('dispatch-source-verification-in-progress')
        if type(request) is not Request:
            return self._result('malformed-dispatch-request')
        return self._apply(request, before_begin=partial(
            self._check_oad, request, expected_observation, observed, admission_proofs,
        ))

    def _check_oad(self, request, expected_observation, observed, admission_proofs):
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
            problem = self._source_proof_problem(request, observed, admission_proofs)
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

    def _source_proof_problem(self, request, observed, admission_proofs):
        if not callable(self._verify_source) or not callable(self._read_source):
            return 'dispatch-source-proof-unavailable'
        if (not callable(self._read_trust)
                or not dispatch_trust.valid_selection(self._source_trust, observed.use.boundary)):
            return 'dispatch-source-trust-unavailable'
        cuts = self._trust_cuts(self._source_trust, request.now)
        if cuts is None:
            return 'dispatch-source-trust-unavailable'
        if not callable(self._read_admission) or not dispatch_source_access.valid_scope(self._read_scope):
            return 'dispatch-source-read-unavailable'
        try:
            reads = source_read_requests(request, observed, self._read_scope)
        except ValueError:
            return 'dispatch-source-proof-unavailable'
        try:
            admissions = self._read_admissions(reads, request.now, observed)
        except (LookupError, OSError, ValueError, sqlite3.Error):
            return 'dispatch-source-read-unavailable'
        if not dispatch_source_access.distinct_admissions(admissions):
            return 'dispatch-source-read-unavailable'
        if not dispatch_source_access.valid_proofs(admission_proofs):
            return 'dispatch-read-proof-unavailable'
        if not dispatch_trust.valid_bindings(self._admission_trust, observed.use.boundary,
                                            dispatch_source_access.ADMISSION_OWNERS):
            return 'dispatch-read-trust-unavailable'
        admission_cuts = self._trust_cuts(self._admission_trust, request.now)
        if admission_cuts is None:
            return 'dispatch-read-trust-unavailable'
        problem = self._admission_proof_problem(admissions, admission_proofs, admission_cuts, cuts)
        if problem is not None:
            return problem
        for (role, owner), cut, admission in zip(dispatch_trust.SOURCE_ROLES, cuts, admissions):
            problem = self._source_drift(reads, request.now, observed, admissions, admission_cuts, cuts)
            if problem is not None:
                return problem
            try:
                message = source_proof_message(request, observed, role, cut, admission)
                response = self._read_source(admission.request, admission.disclosure.subject, cut.checkpoint)
                if response is None:
                    return 'dispatch-source-proof-unavailable'
                if not dispatch_source_access.valid_response(response, admission, cut.checkpoint, message):
                    return 'dispatch-source-response-mismatch'
                if self._verify_source(owner, cut.binding.material, response.payload, response.proof) is not True:
                    return 'dispatch-source-proof-unverified'
            except (LookupError, OSError, ValueError, sqlite3.Error):
                return 'dispatch-source-proof-unavailable'
        return self._source_drift(reads, request.now, observed, admissions, admission_cuts, cuts)

    def _source_drift(self, reads, now, observed, admissions, admission_cuts, cuts):
        try:
            reads_stable = self._read_admissions(reads, now, observed) == admissions
        except (LookupError, OSError, ValueError, sqlite3.Error):
            reads_stable = False
        if not reads_stable:
            return 'dispatch-source-read-changed'
        if self._trust_cuts(self._admission_trust, now) != admission_cuts:
            return 'dispatch-read-trust-changed'
        if self._trust_cuts(self._source_trust, now) != cuts:
            return 'dispatch-source-trust-changed'
        return None

    def _admission_proof_problem(self, admissions, proofs, admission_cuts, source_cuts):
        for admission, tags, source_cut in zip(admissions, proofs, source_cuts):
            for role, cut in zip(dispatch_source_access.ADMISSION_ROLES, (*admission_cuts, source_cut)):
                material = cut.binding.material
                try:
                    message = dispatch_source_access.admission_proof_message(admission, role, cut)
                    verified = self._verify_source(material.issuer, material, message, getattr(tags, role))
                except (LookupError, OSError, ValueError, sqlite3.Error):
                    return 'dispatch-read-proof-unavailable'
                if verified is not True:
                    return 'dispatch-read-proof-unverified'
        return None

    def _trust_cuts(self, bindings, now):
        try:
            cuts = tuple(dispatch_trust.read_current(binding, now, self._read_trust) for binding in bindings)
        except (LookupError, OSError, ValueError, sqlite3.Error):
            return None
        return cuts if None not in cuts else None

    def _read_admissions(self, reads, now, observed):
        return tuple(dispatch_source_access.read_current(
            request, now, observed.use, observed.handling.current.subject, self._read_admission,
        ) for request in reads)
