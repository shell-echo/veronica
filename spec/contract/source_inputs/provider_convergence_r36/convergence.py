"""Finite r36 Provider convergence observation model; no network or physical delivery."""

from dataclasses import dataclass, replace
import re


CURRENT = 'current'
STALE = {'stale', 'revoked', 'unknown', 'expired', 'conflicting'}
CHANNELS = {'callback', 'poll'}
SIGNALS = {'succeeded', 'failed', 'cancelled'}
CONTROLS = {'cancel', 'revoked', 'disconnect'}
OUTCOMES = SIGNALS | {'unknown'}


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '\x00' not in value


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None


@dataclass(frozen=True)
class Inputs:
    operation_ref: str
    payload_digest: str
    attempt_ref: str
    provider_ref: str
    binding_ref: str
    configuration_ref: str
    provider_identity_ref: str
    callback_endpoint_ref: str
    poll_cursor_ref: str
    authentication_ref: str
    runtime_status: str
    oad_status: str
    lease_status: str
    lease_generation: int
    lease_token: str


@dataclass(frozen=True)
class Attempt:
    attempt_ref: str
    operation_ref: str
    payload_digest: str
    provider_ref: str
    binding_ref: str
    configuration_ref: str
    lease_generation: int
    lease_token: str


@dataclass(frozen=True)
class Observation:
    observation_ref: str
    channel: str
    provider_identity_ref: str
    locator_ref: str
    authentication_ref: str
    source_identity: str
    sequence: int
    observed_at: int
    attempt_ref: str
    operation_ref: str
    payload_digest: str
    provider_ref: str
    binding_ref: str
    configuration_ref: str
    lease_generation: int
    lease_token: str
    signal: str


@dataclass(frozen=True)
class Control:
    control_ref: str
    event: str
    attempt_ref: str
    operation_ref: str
    payload_digest: str
    previous_ref: object
    provider_ref: str
    binding_ref: str
    configuration_ref: str
    authentication_ref: str
    lease_generation: int
    lease_token: str


@dataclass(frozen=True)
class Reconciliation:
    reconciliation_ref: str
    head_ref: str
    attempt_ref: str
    observation_refs: tuple
    control_refs: tuple
    outcome: str
    reason: str
    safe_action: str
    operation_ref: str
    payload_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    current: object = None
    outcome: object = None
    observation_ref: object = None
    pending: bool = False
    reconciliation_created: bool = False
    physical_delivery: bool = False
    dispatch_outcome: bool = False
    semantic_completion: bool = False
    bp01_recovery: bool = False


def _valid_inputs(value):
    return (
        isinstance(value, Inputs)
        and all(_text(getattr(value, field)) for field in (
            'operation_ref', 'attempt_ref', 'provider_ref', 'binding_ref', 'configuration_ref',
            'provider_identity_ref', 'callback_endpoint_ref', 'poll_cursor_ref',
            'authentication_ref', 'lease_token'))
        and _digest(value.payload_digest)
        and value.runtime_status in {CURRENT} | STALE
        and value.oad_status in {CURRENT} | STALE
        and value.lease_status in {CURRENT} | STALE
        and type(value.lease_generation) is int and value.lease_generation > 0
    )


def _valid_attempt(value):
    return (
        isinstance(value, Attempt)
        and all(_text(getattr(value, field)) for field in (
            'attempt_ref', 'operation_ref', 'provider_ref', 'binding_ref', 'configuration_ref', 'lease_token'))
        and _digest(value.payload_digest)
        and type(value.lease_generation) is int and value.lease_generation > 0
    )


def _valid_observation(value):
    return (
        isinstance(value, Observation)
        and value.channel in CHANNELS
        and all(_text(getattr(value, field)) for field in (
            'observation_ref', 'provider_identity_ref', 'locator_ref', 'authentication_ref',
            'source_identity', 'attempt_ref', 'operation_ref', 'provider_ref', 'binding_ref',
            'configuration_ref', 'lease_token'))
        and type(value.sequence) is int and value.sequence > 0
        and type(value.observed_at) is int and value.observed_at >= 0
        and _digest(value.payload_digest)
        and type(value.lease_generation) is int and value.lease_generation > 0
        and value.signal in SIGNALS
    )


def _valid_control(value):
    return (
        isinstance(value, Control)
        and value.event in CONTROLS
        and all(_text(getattr(value, field)) for field in
                ('control_ref', 'attempt_ref', 'operation_ref', 'provider_ref', 'binding_ref',
                 'configuration_ref', 'authentication_ref', 'lease_token'))
        and _digest(value.payload_digest)
        and type(value.lease_generation) is int and value.lease_generation > 0
        and (value.previous_ref is None or _text(value.previous_ref))
    )


def _valid_reconciliation(value):
    return (
        isinstance(value, Reconciliation)
        and all(_text(getattr(value, field)) for field in
                ('reconciliation_ref', 'head_ref', 'attempt_ref', 'reason', 'safe_action', 'operation_ref'))
        and type(value.observation_refs) is tuple and all(_text(ref) for ref in value.observation_refs)
        and type(value.control_refs) is tuple and all(_text(ref) for ref in value.control_refs)
        and value.outcome in OUTCOMES and value.safe_action in {'hold', 'retry', 'complete'}
        and _digest(value.payload_digest)
    )


class Registry:
    """Serial bounded Provider convergence owner over protected input premises."""

    def __init__(self, inputs):
        if not _valid_inputs(inputs):
            raise ValueError('malformed-provider-convergence-inputs')
        self.inputs = inputs
        self._attempt = None
        self._pending = {}
        self._observations = {}
        self._source_keys = {}
        self._controls = {}
        self._control_head = None
        self._reconciliations = {}
        self._head = None
        self._head_payload = None
        self._pending_evidence = False
        self._requests = {}

    def _result(self, reason, **kwargs):
        return Result('unresolved', reason, current=self._head, **kwargs)

    def _current_inputs(self):
        return all(getattr(self.inputs, field) == CURRENT for field in ('runtime_status', 'oad_status', 'lease_status'))

    def _head_value(self, outcome, observation_refs, control_refs, reconciliation_ref=None):
        ref = 'convergence/' + str(len(self._observations)) + '/' + str(len(self._controls)) + '/' + str(len(self._reconciliations) + 1)
        self._head = ref
        self._head_payload = {
            'ref': ref, 'attempt_ref': self.inputs.attempt_ref, 'operation_ref': self.inputs.operation_ref,
            'payload_digest': self.inputs.payload_digest, 'observation_refs': tuple(observation_refs),
            'control_refs': tuple(control_refs), 'outcome': outcome, 'reconciliation_ref': reconciliation_ref,
        }
        return ref

    def _derive(self):
        if self._controls:
            return 'unknown'
        rows = [row for row in self._observations.values() if row.attempt_ref == self.inputs.attempt_ref]
        terminal = [row.signal for row in rows]
        if len(set(terminal)) > 1:
            return 'unknown'
        return terminal[0] if terminal else 'unknown'

    def _check_common(self):
        if not self._current_inputs():
            return self._result('authority-input-not-current')
        return None

    def register_attempt(self, attempt):
        invalid = self._check_common()
        if invalid is not None:
            return invalid
        if not _valid_attempt(attempt):
            return self._result('malformed-attempt')
        i = self.inputs
        expected = (attempt.attempt_ref == i.attempt_ref and attempt.operation_ref == i.operation_ref
                    and attempt.payload_digest == i.payload_digest and attempt.provider_ref == i.provider_ref
                    and attempt.binding_ref == i.binding_ref and attempt.configuration_ref == i.configuration_ref
                    and attempt.lease_generation == i.lease_generation and attempt.lease_token == i.lease_token)
        if not expected:
            return self._result('attempt-binding')
        if self._attempt is not None:
            return self._result('attempt-replay' if self._attempt == attempt else 'attempt-identity-conflict')
        self._attempt = attempt
        if self._pending:
            refs = tuple(ref for ref, value in self._observations.items()
                         if value.attempt_ref == self.inputs.attempt_ref)
            self._pending.clear()
            current = self._head_value(self._derive(), refs, tuple(self._controls))
            return Result('revalidated', 'attempt-registered-with-pending-observations', current=current,
                          outcome=self._head_payload['outcome'])
        return Result('revalidated', 'attempt-registered', current=self._head)

    def _observation_binding(self, row):
        i = self.inputs
        locator = i.callback_endpoint_ref if row.channel == 'callback' else i.poll_cursor_ref
        return (
            row.provider_identity_ref == i.provider_identity_ref and row.locator_ref == locator
            and row.authentication_ref == i.authentication_ref and row.operation_ref == i.operation_ref
            and row.attempt_ref == i.attempt_ref and row.payload_digest == i.payload_digest
            and row.provider_ref == i.provider_ref and row.binding_ref == i.binding_ref
            and row.configuration_ref == i.configuration_ref
            and row.lease_generation == i.lease_generation and row.lease_token == i.lease_token
        )

    def observe(self, row):
        invalid = self._check_common()
        if invalid is not None:
            return invalid
        if not _valid_observation(row):
            return self._result('malformed-observation')
        if row.observation_ref in self._observations:
            prior = self._observations[row.observation_ref]
            return self._result('observation-replay' if prior == row else 'observation-identity-conflict',
                                observation_ref=row.observation_ref)
        if not self._observation_binding(row):
            return self._result('observation-binding')
        key = (row.channel, row.provider_identity_ref, row.source_identity, row.sequence)
        prior = self._source_keys.get(key)
        if prior is not None:
            return self._result('observation-identity-conflict' if prior != row.observation_ref
                                else 'observation-replay', observation_ref=row.observation_ref)
        if self._attempt is None:
            self._pending[row.observation_ref] = row
            self._observations[row.observation_ref] = row
            self._source_keys[key] = row.observation_ref
            return self._result('pending-before-registration', observation_ref=row.observation_ref, pending=True)
        self._observations[row.observation_ref] = row
        self._source_keys[key] = row.observation_ref
        if self._head_payload is not None and self._head_payload['reconciliation_ref'] is not None:
            self._pending_evidence = True
            return Result('unresolved', 'late-observation-retained', current=self._head,
                          observation_ref=row.observation_ref)
        refs = tuple(ref for ref, value in self._observations.items() if value.attempt_ref == self.inputs.attempt_ref)
        current = self._head_value(self._derive(), refs, tuple(self._controls))
        return Result('revalidated', 'observation-recorded', current=current, outcome=self._head_payload['outcome'],
                      observation_ref=row.observation_ref)

    def control(self, row):
        invalid = self._check_common()
        if invalid is not None:
            return invalid
        if not _valid_control(row):
            return self._result('malformed-control')
        if self._attempt is None or row.attempt_ref != self.inputs.attempt_ref:
            return self._result('control-attempt-binding')
        if (row.operation_ref != self.inputs.operation_ref or row.payload_digest != self.inputs.payload_digest
                or row.provider_ref != self.inputs.provider_ref or row.binding_ref != self.inputs.binding_ref
                or row.configuration_ref != self.inputs.configuration_ref
                or row.authentication_ref != self.inputs.authentication_ref
                or row.lease_generation != self.inputs.lease_generation or row.lease_token != self.inputs.lease_token):
            return self._result('control-binding')
        if row.control_ref in self._controls:
            return self._result('control-replay' if self._controls[row.control_ref] == row else 'control-conflict')
        if row.previous_ref != self._control_head:
            return self._result('control-current-drift')
        self._controls[row.control_ref] = row
        self._control_head = row.control_ref
        if self._head_payload is not None and self._head_payload['reconciliation_ref'] is not None:
            self._pending_evidence = True
            return self._result('late-control-retained')
        refs = tuple(ref for ref, value in self._observations.items() if value.attempt_ref == self.inputs.attempt_ref)
        current = self._head_value('unknown', refs, tuple(self._controls))
        return Result('revalidated', 'control-recorded', current=current, outcome='unknown')

    def reconcile(self, row):
        invalid = self._check_common()
        if invalid is not None:
            return invalid
        if not _valid_reconciliation(row):
            return self._result('malformed-reconciliation')
        if row.reconciliation_ref in self._reconciliations:
            prior = self._reconciliations[row.reconciliation_ref]
            return self._result('reconciliation-replay' if prior == row else 'reconciliation-identity-conflict')
        if self._head_payload is None or (self._head_payload['outcome'] != 'unknown' and not self._pending_evidence):
            return self._result('reconciliation-requires-unknown')
        if (row.head_ref != self._head or row.attempt_ref != self.inputs.attempt_ref
                or row.operation_ref != self.inputs.operation_ref
                or row.payload_digest != self.inputs.payload_digest):
            return self._result('reconciliation-binding')
        expected_obs = tuple(self._observations)
        expected_controls = tuple(self._controls)
        if row.observation_refs != expected_obs or row.control_refs != expected_controls:
            return self._result('reconciliation-cut')
        if self._head in {value.head_ref for value in self._reconciliations.values()}:
            return self._result('reconciliation-already-issued')
        if row.safe_action == 'retry' and row.outcome != 'unknown':
            return self._result('retry-successor-must-remain-unknown')
        self._reconciliations[row.reconciliation_ref] = row
        current = self._head_value(row.outcome, row.observation_refs, row.control_refs, row.reconciliation_ref)
        self._pending_evidence = False
        return Result('revalidated', 'reconciliation-recorded', current=current, outcome=row.outcome,
                      reconciliation_created=True)

    def knowledge(self):
        return {
            'current': self._head,
            'outcome': None if self._head_payload is None else dict(self._head_payload),
            'pending': tuple(self._pending), 'observations': tuple(self._observations),
            'controls': tuple(self._controls), 'reconciliations': tuple(self._reconciliations),
            'pending_evidence': self._pending_evidence,
            'physical_delivery': False, 'dispatch_outcome': False,
            'semantic_completion': False, 'bp01_recovery': False,
        }
