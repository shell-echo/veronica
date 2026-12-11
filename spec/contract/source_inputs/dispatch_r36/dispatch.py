"""Finite r36 BP04 dispatch knowledge model; no transport or physical effect."""

from dataclasses import dataclass, replace
import hashlib
import re


LINEAGE = ('business_application', 'client_application', 'tenant', 'principal')
CURRENT = 'current'
STALE = {'stale', 'revoked', 'unknown', 'expired', 'conflicting'}
COMMANDS = {'begin', 'observe', 'reconcile'}
OUTCOMES = {'succeeded', 'failed', 'cancelled', 'unknown'}
DISPOSITIONS = {'not_dispatched', 'possibly_dispatched', 'dispatched'}
SOURCES = {
    'transport': ('Protected Transport Authority', {'not_sent', 'accepted', 'response_lost'}),
    'provider': ('BP04 Provider Convergence Authority', {'succeeded', 'failed', 'cancelled'}),
    'control': ('BP03 Control Authority', {'cancel_requested', 'cancel_ack', 'user_stop', 'disconnect', 'revoked'}),
}


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '\x00' not in value


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None


def _lineage(value):
    return (
        type(value) is tuple and len(value) == len(LINEAGE)
        and tuple(item[0] for item in value if type(item) is tuple and len(item) == 2) == LINEAGE
        and all(_text(item[1]) for item in value)
    )


def _scope(value):
    return type(value) is tuple and len(value) == 2 and all(_text(item) for item in value)


@dataclass(frozen=True)
class AuthorityInputs:
    operation_ref: str
    operation_kind: str
    payload_digest: str
    actor_ref: str
    scope: tuple
    lineage: tuple
    purpose: str
    provider_ref: str
    binding_ref: str
    configuration_ref: str
    authentication_ref: str
    cursor_ref: str
    runtime_ref: str
    oad_ref: str
    grant_ref: str
    lease_ref: str
    runtime_status: str
    oad_status: str
    grant_status: str
    lease_status: str
    lease_generation: int
    lease_token: str


@dataclass(frozen=True)
class Observation:
    observation_ref: str
    source: str
    issuer: str
    source_identity: str
    sequence: int
    attempt_ref: str
    operation_ref: str
    payload_digest: str
    provider_ref: str
    binding_ref: str
    configuration_ref: str
    authentication_ref: str
    cursor_ref: str
    observed_at: int
    lease_generation: int
    lease_token: str
    signal: str


@dataclass(frozen=True)
class Reconciliation:
    reconciliation_ref: str
    issuer: str
    head_ref: str
    attempt_ref: str
    observation_refs: tuple
    disposition: str
    outcome: str
    policy_ref: str
    reason: str
    safe_action: str
    operation_ref: str
    payload_digest: str


@dataclass(frozen=True)
class Request:
    command: str
    request_ref: str
    idempotency: str
    expected_current: object
    operation_ref: str
    operation_kind: str
    payload_digest: str
    actor_ref: str
    scope: tuple
    lineage: tuple
    purpose: str
    provider_ref: str
    binding_ref: str
    configuration_ref: str
    authentication_ref: str
    cursor_ref: str
    runtime_ref: str
    oad_ref: str
    grant_ref: str
    lease_ref: str
    lease_generation: int
    lease_token: str
    now: int
    attempt_ref: object = None
    observation: object = None
    reconciliation: object = None


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    current: object = None
    attempt_ref: object = None
    disposition: object = None
    outcome: object = None
    reconciliation_created: bool = False
    attempt_created: bool = False
    physical_call: bool = False
    physical_effect: bool = False
    semantic_completion: bool = False
    retry_permitted: bool = False


def _valid_inputs(value):
    if not isinstance(value, AuthorityInputs):
        return False
    refs = ('operation_ref', 'actor_ref', 'purpose', 'provider_ref', 'binding_ref',
            'configuration_ref', 'authentication_ref', 'cursor_ref', 'runtime_ref', 'oad_ref',
            'grant_ref', 'lease_ref')
    return (
        all(_text(getattr(value, field)) for field in refs)
        and value.operation_kind in {'capability-invocation', 'platform-technical-operation'}
        and _digest(value.payload_digest) and _scope(value.scope) and _lineage(value.lineage)
        and value.runtime_status in {CURRENT} | STALE and value.oad_status in {CURRENT} | STALE
        and value.grant_status in {CURRENT} | STALE and value.lease_status in {CURRENT} | STALE
        and type(value.lease_generation) is int and value.lease_generation > 0
        and _text(value.lease_token)
    )


def _valid_observation(value):
    if not isinstance(value, Observation):
        return False
    issuer, signals = SOURCES.get(value.source, (None, set()))
    return (
        all(_text(getattr(value, field)) for field in
            ('observation_ref', 'issuer', 'source_identity', 'attempt_ref', 'operation_ref',
             'provider_ref', 'binding_ref', 'configuration_ref', 'authentication_ref', 'cursor_ref',
             'lease_token'))
        and value.issuer == issuer and value.signal in signals
        and type(value.sequence) is int and value.sequence > 0
        and _digest(value.payload_digest)
        and type(value.observed_at) is int and value.observed_at >= 0
        and type(value.lease_generation) is int and value.lease_generation > 0
    )


def _valid_reconciliation(value):
    return (
        isinstance(value, Reconciliation)
        and all(_text(getattr(value, field)) for field in
                ('reconciliation_ref', 'issuer', 'head_ref', 'attempt_ref', 'policy_ref', 'reason',
                 'safe_action', 'operation_ref'))
        and value.issuer == 'BP04 Dispatch Reliability Authority'
        and type(value.observation_refs) is tuple and all(_text(ref) for ref in value.observation_refs)
        and value.disposition in DISPOSITIONS and value.outcome in OUTCOMES
        and value.safe_action in {'hold', 'retry', 'complete'}
        and _digest(value.payload_digest)
    )


def _key(*values):
    raw = '|'.join(str(value) for value in values).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


class Registry:
    """Serial bounded authority journal. Inputs are protected fixture premises."""

    def __init__(self, inputs):
        if not _valid_inputs(inputs):
            raise ValueError('malformed-authority-inputs')
        self.inputs = inputs
        self._head = None
        self._head_payload = None
        self._attempts = {}
        self._observations = {}
        self._observation_keys = {}
        self._reconciliations = {}
        self._requests = {}
        self._retry_grants = set()
        self._pending_evidence = False
        self._lease_highwater = (inputs.lease_generation, inputs.lease_token)

    def _input_matches(self, request):
        i = self.inputs
        fields = ('operation_ref', 'operation_kind', 'payload_digest', 'actor_ref', 'scope', 'lineage',
                  'purpose', 'provider_ref', 'binding_ref', 'configuration_ref', 'runtime_ref', 'oad_ref',
                  'authentication_ref', 'cursor_ref', 'grant_ref', 'lease_ref', 'lease_generation',
                  'lease_token')
        return all(getattr(request, field) == getattr(i, field) for field in fields)

    def _valid_request(self, request):
        return (
            isinstance(request, Request) and request.command in COMMANDS
            and all(_text(getattr(request, field)) for field in
                    ('request_ref', 'idempotency', 'operation_ref', 'actor_ref', 'purpose', 'provider_ref',
                     'binding_ref', 'configuration_ref', 'authentication_ref', 'cursor_ref', 'runtime_ref',
                     'oad_ref', 'grant_ref', 'lease_ref',
                     'lease_token'))
            and _text(request.operation_kind) and _digest(request.payload_digest)
            and _scope(request.scope) and _lineage(request.lineage)
            and type(request.lease_generation) is int and request.lease_generation > 0
            and type(request.now) is int and request.now >= 0
            and (request.expected_current is None or _text(request.expected_current))
            and (request.attempt_ref is None or _text(request.attempt_ref))
            and self._input_matches(request)
        )

    def _result(self, reason, **kwargs):
        return Result('unresolved', reason, current=self._head, **kwargs)

    def _check_request(self, request):
        if not self._valid_request(request):
            return self._result('malformed-dispatch-request')
        if any(getattr(self.inputs, field) != CURRENT for field in
               ('runtime_status', 'oad_status', 'grant_status', 'lease_status')):
            return self._result('authority-input-not-current')
        if request.lease_generation < self._lease_highwater[0]:
            return self._result('stale-lease-generation')
        if (request.lease_generation == self._lease_highwater[0]
                and request.lease_token != self._lease_highwater[1]):
            return self._result('lease-token-conflict')
        if request.expected_current != self._head:
            return self._result('expected-current-drift')
        return None

    def _replay(self, request):
        previous = self._requests.get(request.idempotency)
        if previous is None:
            return None
        if previous[0] != request:
            return self._result('idempotency-payload-conflict')
        return replace(previous[1], attempt_created=False, reconciliation_created=False,
                       retry_permitted=(previous[1].current in self._retry_grants and not self._pending_evidence))

    def _head_value(self, disposition, outcome, attempt_ref, observations, reconciliation=None):
        ref = 'outcome/' + str(len(self._attempts)) + '/' + str(len(self._observations)) + '/' + str(len(self._reconciliations) + 1)
        self._head = ref
        self._head_payload = {
            'ref': ref,
            'operation_ref': self.inputs.operation_ref,
            'payload_digest': self.inputs.payload_digest,
            'attempt_ref': attempt_ref,
            'observation_refs': tuple(observations),
            'disposition': disposition,
            'outcome': outcome,
            'reconciliation_ref': reconciliation,
        }
        return ref

    def _derive(self, attempt_ref):
        rows = [row for row in self._observations.values() if row.attempt_ref == attempt_ref]
        signals = [row.signal for row in rows]
        terminals = [signal for signal in signals if signal in {'succeeded', 'failed', 'cancelled'}]
        if len(set(terminals)) > 1:
            return 'possibly_dispatched', 'unknown'
        if 'not_sent' in signals and (terminals or any(signal in signals for signal in ('accepted', 'response_lost'))):
            return 'possibly_dispatched', 'unknown'
        if terminals:
            return 'dispatched', terminals[0]
        if 'accepted' in signals or 'response_lost' in signals:
            return 'dispatched', 'unknown'
        if 'not_sent' in signals and not any(signal in signals for signal in ('accepted', 'response_lost')):
            return 'not_dispatched', 'failed'
        return 'possibly_dispatched', 'unknown'

    def begin(self, request):
        return self.apply(request)

    def observe(self, request):
        return self.apply(request)

    def reconcile(self, request):
        return self.apply(request)

    def apply(self, request):
        return self._apply(request)

    def _apply(self, request, *, before_begin=None):
        replay = self._replay(request)
        if replay is not None:
            return replay
        invalid = self._check_request(request)
        if invalid is not None:
            return invalid
        if request.command == 'begin':
            if request.attempt_ref is not None or request.observation is not None or request.reconciliation is not None:
                result = self._result('begin-fields')
            elif self._pending_evidence:
                result = self._result('late-evidence-requires-reconciliation')
            elif self._head_payload is not None and self._head_payload['outcome'] == 'succeeded':
                result = self._result('known-success-cannot-retry')
            elif self._head_payload is not None and self._head not in self._retry_grants:
                result = self._result('retry-requires-reconciliation')
            elif len(self._attempts) >= 4:
                result = self._result('attempt-limit')
            else:
                if before_begin is not None:
                    blocked = before_begin()
                    if blocked is not None:
                        return blocked
                attempt = 'attempt/' + str(len(self._attempts) + 1)
                self._attempts[attempt] = {
                    'ref': attempt, 'operation_ref': self.inputs.operation_ref,
                    'payload_digest': self.inputs.payload_digest,
                    'lease_generation': self.inputs.lease_generation,
                    'lease_token': self.inputs.lease_token,
                }
                self._retry_grants.discard(self._head)
                head = self._head_value('possibly_dispatched', 'unknown', attempt, tuple(self._observations))
                result = Result('revalidated', 'attempt-created', current=head, attempt_ref=attempt,
                                disposition='possibly_dispatched', outcome='unknown', attempt_created=True)
        elif request.command == 'observe':
            observation = request.observation
            if not _valid_observation(observation):
                result = self._result('malformed-observation')
            elif observation.observation_ref in self._observations:
                prior = self._observations[observation.observation_ref]
                if prior == observation:
                    result = self._result('observation-replay', attempt_ref=observation.attempt_ref)
                elif prior.payload_digest != observation.payload_digest:
                    result = self._result('observation-payload-conflict', attempt_ref=observation.attempt_ref)
                else:
                    result = self._result('observation-identity-conflict', attempt_ref=observation.attempt_ref)
            elif observation.attempt_ref not in self._attempts or request.attempt_ref != observation.attempt_ref:
                result = self._result('unknown-attempt')
            elif (observation.operation_ref != self.inputs.operation_ref
                  or observation.payload_digest != self.inputs.payload_digest
                  or observation.provider_ref != self.inputs.provider_ref
                  or observation.binding_ref != self.inputs.binding_ref
                  or observation.configuration_ref != self.inputs.configuration_ref
                  or observation.authentication_ref != self.inputs.authentication_ref
                  or observation.cursor_ref != self.inputs.cursor_ref
                  or observation.observed_at != request.now
                  or observation.lease_generation != self.inputs.lease_generation
                  or observation.lease_token != self.inputs.lease_token):
                result = self._result('observation-binding')
            elif observation.source == 'provider' and observation.source_identity != self.inputs.provider_ref:
                result = self._result('provider-source-identity')
            else:
                key = (observation.source, observation.source_identity, observation.sequence)
                prior = self._observation_keys.get(key)
                if prior is not None and prior != observation.observation_ref:
                    result = self._result('observation-identity-conflict')
                else:
                    self._observation_keys[key] = observation.observation_ref
                    self._observations[observation.observation_ref] = observation
                    if (self._pending_evidence or self._head_payload is not None and (
                            self._head_payload['attempt_ref'] != observation.attempt_ref
                            or self._head_payload['reconciliation_ref'] is not None)):
                        self._pending_evidence = True
                        self._retry_grants.clear()
                        result = Result('unresolved', 'late-observation-retained', current=self._head,
                                        attempt_ref=observation.attempt_ref)
                    else:
                        disposition, outcome = self._derive(observation.attempt_ref)
                        refs = tuple(self._observations)
                        head = self._head_value(disposition, outcome, observation.attempt_ref, refs)
                        result = Result('revalidated', 'observation-recorded', current=head,
                                        attempt_ref=observation.attempt_ref, disposition=disposition,
                                        outcome=outcome)
        else:
            reconciliation = request.reconciliation
            if not _valid_reconciliation(reconciliation):
                result = self._result('malformed-reconciliation')
            elif reconciliation.reconciliation_ref in self._reconciliations:
                prior = self._reconciliations[reconciliation.reconciliation_ref]
                result = self._result(
                    'reconciliation-replay' if prior == reconciliation else 'reconciliation-identity-conflict',
                    attempt_ref=reconciliation.attempt_ref,
                )
            elif self._head_payload is None or (self._head_payload['outcome'] != 'unknown'
                                                and not self._pending_evidence):
                result = self._result('reconciliation-requires-unknown')
            elif self._head in {row.head_ref for row in self._reconciliations.values()}:
                result = self._result('reconciliation-already-issued')
            elif (reconciliation.head_ref != self._head
                  or reconciliation.attempt_ref != request.attempt_ref
                  or reconciliation.attempt_ref != self._head_payload['attempt_ref']
                  or reconciliation.attempt_ref not in self._attempts
                  or reconciliation.operation_ref != self.inputs.operation_ref
                  or reconciliation.payload_digest != self.inputs.payload_digest):
                result = self._result('reconciliation-binding')
            elif reconciliation.observation_refs != tuple(self._observations):
                result = self._result('reconciliation-cut')
            elif reconciliation.disposition != self._head_payload['disposition']:
                result = self._result('reconciliation-disposition')
            elif reconciliation.disposition == 'possibly_dispatched' and reconciliation.outcome != 'unknown':
                result = self._result('possibly-dispatched-must-remain-unknown')
            elif reconciliation.disposition == 'not_dispatched' and reconciliation.outcome == 'succeeded':
                result = self._result('not-dispatched-cannot-succeed')
            elif reconciliation.safe_action == 'retry' and reconciliation.outcome != 'unknown':
                result = self._result('retry-successor-must-remain-unknown')
            else:
                self._reconciliations[reconciliation.reconciliation_ref] = reconciliation
                head = self._head_value(reconciliation.disposition, reconciliation.outcome,
                                        reconciliation.attempt_ref, reconciliation.observation_refs,
                                        reconciliation.reconciliation_ref)
                self._pending_evidence = False
                self._retry_grants.clear()
                if reconciliation.safe_action == 'retry':
                    self._retry_grants.add(head)
                result = Result('revalidated', 'reconciliation-recorded', current=head,
                                attempt_ref=reconciliation.attempt_ref,
                                disposition=reconciliation.disposition, outcome=reconciliation.outcome,
                                reconciliation_created=True,
                                retry_permitted=reconciliation.safe_action == 'retry')
        self._requests[request.idempotency] = (request, result)
        return result

    def knowledge(self):
        return {
            'current': self._head,
            'outcome': None if self._head_payload is None else dict(self._head_payload),
            'attempts': tuple(self._attempts),
            'observations': tuple(self._observations),
            'reconciliations': tuple(self._reconciliations),
            'pending_evidence': self._pending_evidence,
            'physical_call': False,
            'physical_effect': False,
            'semantic_completion': False,
            'retry_permitted': bool(self._retry_grants),
        }
