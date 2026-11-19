"""Finite r36 Capacity authority; no clock, scheduler, Budget, Lease or physical service."""

from copy import deepcopy
from dataclasses import asdict, dataclass
import hashlib
import json
import re


CURRENT = 'current'
STALE = {'stale', 'revoked', 'unknown', 'conflicting'}
OUTCOMES = {'allowed', 'denied', 'unresolved'}
STATES = {'reserved', 'attached', 'renewed', 'expired', 'revoked', 'released'}


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '\x00' not in value


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None


def _canonical_digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    return 'sha256:' + hashlib.sha256(payload).hexdigest()


def _reservation_ref(request_ref, revision):
    return 'reservation/' + json.dumps([request_ref, revision], ensure_ascii=True, separators=(',', ':'))


@dataclass(frozen=True)
class Bucket:
    bucket_ref: str
    tenant_ref: str
    resource_class: str
    region: str
    failure_domain: str
    policy_ref: str
    limit: int


@dataclass(frozen=True)
class Request:
    request_ref: str
    subject_ref: str
    tenant_ref: str
    capability_ref: str
    product_ref: str
    operation_ref: str
    profile_ref: str
    binding_ref: str
    resource_class: str
    region: str
    failure_domain: str
    priority: str
    fairness: str
    quantities: tuple
    duration: int
    authorization_ref: str
    authorization_status: str
    budget_ref: str
    idempotency: str
    payload_digest: str


@dataclass(frozen=True)
class UseObservation:
    observation_ref: str
    request_ref: str
    execution_ref: str
    state: str
    payload_digest: str


@dataclass(frozen=True)
class Clearance:
    clearance_ref: str
    request_ref: str
    execution_ref: str
    observation_refs: tuple
    quiescent: bool
    payload_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    current: object = None
    outcome: object = None
    reservation_state: object = None
    allocated: bool = False
    physical_capacity: bool = False
    lease_issued: bool = False
    budget_available: bool = False
    provider_success: bool = False
    completion: bool = False


def _valid_bucket(value):
    return (
        isinstance(value, Bucket)
        and all(_text(getattr(value, field)) for field in
                ('bucket_ref', 'tenant_ref', 'resource_class', 'region', 'failure_domain', 'policy_ref'))
        and type(value.limit) is int and value.limit > 0
    )


def _valid_request(value):
    return (
        isinstance(value, Request)
        and all(_text(getattr(value, field)) for field in
                ('request_ref', 'subject_ref', 'tenant_ref', 'capability_ref', 'product_ref', 'operation_ref',
                 'profile_ref', 'binding_ref', 'resource_class', 'region', 'failure_domain', 'priority', 'fairness',
                 'authorization_ref', 'budget_ref',
                 'idempotency'))
        and value.fairness == 'fifo-per-tenant'
        and type(value.quantities) is tuple and len(value.quantities) > 0
        and all(type(pair) is tuple and len(pair) == 2 and _text(pair[0])
                and type(pair[1]) is int and pair[1] > 0 for pair in value.quantities)
        and len({pair[0] for pair in value.quantities}) == len(value.quantities)
        and type(value.duration) is int and value.duration > 0
        and _text(value.authorization_status) and value.authorization_status in {'authorized', 'denied', 'unresolved'}
        and _digest(value.payload_digest)
    )


def _valid_observation(value):
    return (
        isinstance(value, UseObservation)
        and all(_text(getattr(value, field)) for field in
                ('observation_ref', 'request_ref', 'execution_ref'))
        and _text(value.state) and value.state in {'running', 'quiescent', 'unknown'}
        and _digest(value.payload_digest)
    )


def _valid_clearance(value):
    return (
        isinstance(value, Clearance)
        and all(_text(getattr(value, field)) for field in
                ('clearance_ref', 'request_ref', 'execution_ref'))
        and type(value.observation_refs) is tuple and all(_text(ref) for ref in value.observation_refs)
        and type(value.quiescent) is bool and _digest(value.payload_digest)
    )


class Registry:
    """Serial finite Capacity Authority with atomic in-memory bucket updates."""

    def __init__(self, buckets, policy_ref='capacity-policy/1'):
        if (type(buckets) is not tuple or not buckets or not all(_valid_bucket(b) for b in buckets)
                or len({b.bucket_ref for b in buckets}) != len(buckets) or not _text(policy_ref)):
            raise ValueError('malformed-capacity-buckets')
        self.buckets = buckets
        self.policy_ref = policy_ref
        self._used = {b.bucket_ref: 0 for b in buckets}
        self._requests = {}
        self._queue = []
        self._reservations = {}
        self._reservation_history = {}
        self._heads = {}
        self._attachments = {}
        self._observations = {}
        self._reconciliations = {}
        self._reconciliation_operations = {}
        self._reconciliation_idempotency = {}
        self._blocked = set()
        self._blocked_buckets = set()
        self._idempotency = {}
        self._admission_operations = {}
        self._submit_idempotency = {}
        self._lifecycle_idempotency = {}
        self._lifecycle_operations = {}

    def _result(self, reason, **kwargs):
        return Result('unresolved', reason, **kwargs)

    def _bucket(self, ref):
        return next((bucket for bucket in self.buckets if bucket.bucket_ref == ref), None)

    def _request_ok(self, request):
        if not _valid_request(request):
            return False
        if request.request_ref in self._requests:
            return False
        return all(self._bucket(ref) is not None for ref, _ in request.quantities)

    def _tenant_queue(self, tenant):
        return [ref for ref in self._queue if self._requests[ref].tenant_ref == tenant]

    def submit(self, request):
        if not _valid_request(request):
            return self._result('malformed-or-duplicate-request')
        prior = self._submit_idempotency.get(request.idempotency)
        if prior is not None:
            return prior[1] if prior[0] == request else self._result('idempotency-payload-conflict')
        if not self._request_ok(request):
            return self._result('malformed-or-duplicate-request')
        if request.priority != 'normal':
            return self._result('priority-policy-binding')
        for ref, _ in request.quantities:
            bucket = self._bucket(ref)
            if (bucket.tenant_ref != request.tenant_ref or bucket.resource_class != request.resource_class
                    or bucket.region != request.region or bucket.failure_domain != request.failure_domain):
                return self._result('bucket-request-binding')
            if bucket.policy_ref != self.policy_ref:
                return self._result('bucket-policy-binding')
        self._requests[request.request_ref] = request
        self._queue.append(request.request_ref)
        result = Result('revalidated', 'submitted', current=request.request_ref)
        self._submit_idempotency[request.idempotency] = (request, result)
        return result

    def admit(self, request_ref, *, authorization_status=None, policy_status=CURRENT,
              expected_current=None):
        if (not _text(request_ref) or (authorization_status is not None and not _text(authorization_status))
                or not _text(policy_status) or (expected_current is not None and not _text(expected_current))):
            return self._result('malformed-admission')
        request = self._requests.get(request_ref)
        if request is None:
            return self._result('request-not-pending')
        operation = (request_ref, authorization_status, policy_status, expected_current)
        prior = self._admission_operations.get(operation)
        if prior is not None:
            return prior
        if request_ref not in self._queue:
            return self._result('request-not-pending')
        if expected_current is not None and expected_current != self._heads.get(request_ref):
            return self._result('expected-current-drift')
        terminal = False
        if authorization_status is None:
            result = self._result('authorization-current-required', outcome='unresolved')
        elif policy_status != CURRENT:
            result = self._result('policy-not-current')
        else:
            same_tenant = self._tenant_queue(request.tenant_ref)
            if not same_tenant or same_tenant[0] != request_ref:
                result = Result('denied', 'fairness-order', outcome='denied')
            elif authorization_status not in {'authorized', 'denied', 'unresolved'}:
                result = self._result('authorization-not-current', outcome='unresolved')
            elif authorization_status == 'unresolved':
                result = self._result('authorization-unresolved', outcome='unresolved')
            elif authorization_status == 'denied':
                result = Result('denied', 'authorization-denied', outcome='denied')
            elif any(ref in self._blocked_buckets for ref, _ in request.quantities):
                result = self._result('release-cut-invalidated', outcome='unresolved')
            elif any(self._used[ref] + amount > self._bucket(ref).limit for ref, amount in request.quantities):
                result = Result('denied', 'capacity-exhausted', outcome='denied')
            else:
                for ref, amount in request.quantities:
                    self._used[ref] += amount
                reservation = {
                    'ref': _reservation_ref(request_ref, 1), 'request_ref': request_ref,
                    'state': 'reserved', 'execution_ref': None, 'duration': request.duration,
                    'revision': 1, 'previous': None, 'previous_revision': None, 'previous_digest': None,
                    'request_digest': request.payload_digest, 'request': asdict(request),
                }
                reservation['payload_digest'] = _canonical_digest(reservation)
                self._reservations[request_ref] = reservation
                self._reservation_history[request_ref] = [dict(reservation)]
                self._heads[request_ref] = reservation['ref']
                result = Result('revalidated', 'allowed', current=self._heads[request_ref], outcome='allowed',
                                reservation_state='reserved', allocated=True)
            terminal = result.outcome in {'allowed', 'denied'}
            if terminal:
                self._queue.remove(request_ref)
        if terminal:
            self._admission_operations[operation] = result
            self._idempotency[request.idempotency] = result
        return result

    def _current(self, request_ref):
        return self._reservations.get(request_ref)

    def _lifecycle_replay(self, idempotency, operation, fingerprint):
        if idempotency is not None:
            if not _text(idempotency):
                return self._result('malformed-idempotency')
            prior = self._lifecycle_idempotency.get(idempotency)
            if prior is not None:
                if prior[:2] != (operation, fingerprint):
                    return self._result('idempotency-payload-conflict')
                return prior[2]
        previous = self._lifecycle_operations.get((operation, fingerprint))
        if previous is not None and idempotency is not None:
            self._lifecycle_idempotency[idempotency] = (operation, fingerprint, previous)
        return previous

    def _record_lifecycle(self, idempotency, operation, fingerprint, result):
        self._lifecycle_operations[(operation, fingerprint)] = result
        if idempotency is not None:
            self._lifecycle_idempotency[idempotency] = (operation, fingerprint, result)
        return result

    def _successor(self, request_ref, **updates):
        prior = self._current(request_ref)
        successor = dict(prior, **updates, previous=prior['ref'],
                         previous_revision=prior['revision'], previous_digest=prior['payload_digest'],
                         revision=prior['revision'] + 1,
                         ref=_reservation_ref(request_ref, prior['revision'] + 1))
        del successor['payload_digest']
        successor['payload_digest'] = _canonical_digest(successor)
        self._reservations[request_ref] = successor
        self._heads[request_ref] = successor['ref']
        self._reservation_history[request_ref].append(dict(successor))
        return successor

    def attach(self, request_ref, execution_ref, *, expected_current=None,
               authorization_status=None, idempotency=None):
        if not all(_text(v) for v in (request_ref, execution_ref, expected_current, authorization_status)):
            return self._result('malformed-attach')
        replay = self._lifecycle_replay(idempotency, 'attach',
                                        (request_ref, execution_ref, expected_current, authorization_status))
        if replay is not None:
            return replay
        if not _text(execution_ref):
            return self._result('malformed-execution')
        if expected_current != self._heads.get(request_ref):
            return self._result('expected-current-drift')
        reservation = self._current(request_ref)
        if (reservation is None or reservation['state'] not in {'reserved', 'renewed'}
                or reservation['execution_ref'] is not None):
            return self._result('reservation-not-attachable')
        if authorization_status != 'authorized':
            return self._result('authorization-not-current')
        if any(ref in self._blocked_buckets for ref, _ in self._requests[request_ref].quantities):
            return self._result('release-cut-invalidated')
        owner = self._attachments.get(execution_ref)
        if owner is not None and owner != request_ref:
            return self._result('execution-identity-conflict')
        reservation = self._successor(request_ref, state='attached', execution_ref=execution_ref)
        self._attachments[execution_ref] = request_ref
        result = Result('revalidated', 'attached', current=reservation['ref'], reservation_state='attached', allocated=True)
        return self._record_lifecycle(idempotency, 'attach',
            (request_ref, execution_ref, expected_current, authorization_status), result)

    def renew(self, request_ref, duration, *, authorization_status=None, expected_current=None,
              idempotency=None):
        if (not all(_text(v) for v in (request_ref, expected_current, authorization_status))
                or type(duration) is not int or duration <= 0):
            return self._result('malformed-renew')
        replay = self._lifecycle_replay(idempotency, 'renew', (request_ref, duration, expected_current, authorization_status))
        if replay is not None:
            return replay
        reservation = self._current(request_ref)
        if reservation is None or reservation['state'] not in {'attached', 'renewed'}:
            return self._result('reservation-not-renewable')
        if expected_current != self._heads.get(request_ref) or authorization_status != 'authorized':
            return self._result('renew-current-or-authorization')
        if any(ref in self._blocked_buckets for ref, _ in self._requests[request_ref].quantities):
            return self._result('release-cut-invalidated')
        if type(duration) is not int or duration <= 0:
            return self._result('malformed-duration')
        reservation = self._successor(request_ref, state='renewed', duration=duration)
        result = Result('revalidated', 'renewed', current=reservation['ref'], reservation_state='renewed', allocated=True)
        return self._record_lifecycle(idempotency, 'renew',
            (request_ref, duration, expected_current, authorization_status), result)

    def _terminal_lifecycle(self, request_ref, state, *, expected_current=None,
                            authorization_status=None, idempotency=None):
        if not all(_text(v) for v in (request_ref, expected_current, authorization_status)):
            return self._result('malformed-lifecycle')
        replay = self._lifecycle_replay(idempotency, state, (request_ref, expected_current, authorization_status))
        if replay is not None:
            return replay
        reservation = self._current(request_ref)
        if reservation is None or reservation['state'] not in {'reserved', 'attached', 'renewed'}:
            return self._result('reservation-not-' + ('expirable' if state == 'expired' else 'revocable'))
        if expected_current != self._heads.get(request_ref) or authorization_status != 'authorized':
            return self._result(state + '-current-or-authorization')
        successor = self._successor(request_ref, state=state)
        result = Result('revalidated', state, current=successor['ref'], reservation_state=state, allocated=True)
        return self._record_lifecycle(idempotency, state,
            (request_ref, expected_current, authorization_status), result)

    def expire(self, request_ref, *, expected_current=None, authorization_status=None, idempotency=None):
        return self._terminal_lifecycle(request_ref, 'expired', expected_current=expected_current,
                                        authorization_status=authorization_status, idempotency=idempotency)

    def revoke(self, request_ref, *, expected_current=None, authorization_status=None, idempotency=None):
        return self._terminal_lifecycle(request_ref, 'revoked', expected_current=expected_current,
                                        authorization_status=authorization_status, idempotency=idempotency)

    def observe(self, observation):
        if not _valid_observation(observation):
            return self._result('malformed-observation')
        reservation = self._current(observation.request_ref)
        if reservation is None or reservation['execution_ref'] != observation.execution_ref:
            return self._result('observation-binding')
        if observation.payload_digest != self._requests[observation.request_ref].payload_digest:
            return self._result('observation-payload-binding')
        prior = self._observations.get(observation.observation_ref)
        if prior is not None:
            return self._result('observation-replay' if prior == observation else 'observation-conflict')
        self._observations[observation.observation_ref] = observation
        if reservation['state'] == 'released':
            self._blocked.add(observation.request_ref)
            self._blocked_buckets.update(ref for ref, _ in self._requests[observation.request_ref].quantities)
        return Result('revalidated', 'observation-recorded', current=self._heads[observation.request_ref])

    def release(self, request_ref, clearance=None, *, expected_current=None,
                authorization_status=None, idempotency=None):
        if (not all(_text(v) for v in (request_ref, expected_current, authorization_status))
                or (clearance is not None and not _valid_clearance(clearance))):
            return self._result('malformed-release')
        replay = self._lifecycle_replay(idempotency, 'release',
                                        (request_ref, clearance, expected_current, authorization_status))
        if replay is not None:
            return replay
        if expected_current != self._heads.get(request_ref):
            return self._result('expected-current-drift')
        reservation = self._current(request_ref)
        if reservation is None or reservation['state'] not in {'reserved', 'attached', 'renewed', 'expired', 'revoked'}:
            return self._result('reservation-not-releasable')
        if authorization_status != 'authorized':
            return self._result('authorization-not-current')
        refs = tuple(ref for ref, row in self._observations.items() if row.request_ref == request_ref)
        if reservation['execution_ref'] is None:
            if clearance is not None or refs:
                return self._result('unexpected-clearance-or-observation')
        else:
            if (not _valid_clearance(clearance) or clearance.request_ref != request_ref
                    or clearance.execution_ref != reservation['execution_ref']
                    or clearance.payload_digest != self._requests[request_ref].payload_digest):
                return self._result('clearance-binding')
            if clearance.observation_refs != refs or not clearance.quiescent:
                return self._result('clearance-cut')
        for ref, amount in self._requests[request_ref].quantities:
            self._used[ref] -= amount
        if reservation['execution_ref'] is not None:
            self._attachments.pop(reservation['execution_ref'], None)
        released = self._successor(request_ref, state='released')
        result = Result('revalidated', 'released', current=released['ref'], reservation_state='released')
        return self._record_lifecycle(idempotency, 'release',
            (request_ref, clearance, expected_current, authorization_status), result)

    def reconcile(self, request_ref, reason, *, expected_current, payload_digest=None, idempotency=None):
        if (not all(_text(v) for v in (request_ref, reason, expected_current))
                or not _digest(payload_digest) or (idempotency is not None and not _text(idempotency))):
            return self._result('reconciliation-binding')
        operation = (request_ref, reason, expected_current, payload_digest)
        if idempotency is not None:
            claimed = self._reconciliation_idempotency.get(idempotency)
            if claimed is not None:
                if claimed[0] != operation:
                    return self._result('idempotency-payload-conflict')
                return claimed[1]
        prior = self._reconciliation_operations.get(operation)
        if prior is not None:
            if idempotency is not None:
                self._reconciliation_idempotency[idempotency] = (operation, prior)
            return prior
        request = self._requests.get(request_ref)
        if (request_ref not in self._reservations or request is None
                or expected_current != self._heads.get(request_ref) or payload_digest != request.payload_digest):
            return self._result('reconciliation-binding')
        ref = 'reconciliation/' + request_ref + '/' + str(len(self._reconciliations) + 1)
        result = Result('revalidated', 'reconciliation-recorded', current=expected_current)
        self._reconciliations[ref] = {'request_ref': request_ref, 'reason': reason,
                                      'reservation': expected_current, 'payload_digest': payload_digest}
        self._reconciliation_operations[operation] = result
        if idempotency is not None:
            self._reconciliation_idempotency[idempotency] = (operation, result)
        return result

    def knowledge(self, request_ref):
        reservation = self._current(request_ref)
        return {
            'head': self._heads.get(request_ref),
            'reservation_history': tuple(deepcopy(row) for row in self._reservation_history.get(request_ref, ())),
            'reconciliations': tuple(deepcopy(row) for row in self._reconciliations.values()
                                     if row['request_ref'] == request_ref),
            'reservation_state': None if reservation is None else reservation['state'],
            'used': dict(self._used), 'blocked': request_ref in self._blocked,
            'blocked_buckets': tuple(sorted(self._blocked_buckets)),
            'physical_capacity': False, 'lease_issued': False, 'budget_available': False,
            'provider_success': False, 'completion': False,
        }
