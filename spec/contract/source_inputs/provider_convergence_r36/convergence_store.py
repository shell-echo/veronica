"""BP04 Provider Convergence Authority independent SQLite store (open / observe / control / reconcile)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick
from contract_subject_r36.kernel_freeze_decision_store import _access_records
from contract_subject_r36.kernel_freeze_predecessors import _frame_consistency_problem
from data_handling_r36.common import (
    BP03_AUTH_OWNER,
    DataLineage,
    MAX_EVENTS,
    MAX_RECORD,
    action_auth_valid,
    content_digest,
    decode_lineage,
    decode_ref,
    init_b13_tables,
    lineage_valid,
    load_b13_rows,
    next_rev,
    open_b13_tx,
    owner_ref,
    seal_record,
    verify_frame,
    window_active,
)
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


CONVERGENCE_OWNER = 'BP04 Provider Convergence Authority'
CONVERGENCE_STORE_FORMAT = 'r36-bp04-provider-convergence-store-v1'

CONVERGENCE_STATES = frozenset((
    'pending',
    'converged_succeeded',
    'converged_failed',
    'disagreement_unknown',
    'control_stopped',
    'reconciled_succeeded',
    'reconciled_failed',
    'reconciled_stopped',
))
CHANNELS = frozenset(('callback', 'poll'))
REPORTED_OUTCOMES = frozenset(('succeeded', 'failed', 'unknown'))
CONTROL_KINDS = frozenset(('cancel', 'revoke', 'disconnect'))
RECONCILE_TARGETS = frozenset(('reconciled_succeeded', 'reconciled_failed', 'reconciled_stopped'))


def _sha256_token(value) -> bool:
    return (
        type(value) is str
        and value.startswith('sha256:')
        and len(value) == 71
        and all(ch in '0123456789abcdef' for ch in value[7:])
    )


@dataclass(frozen=True)
class ConvergenceStoreReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    bp02_completed: bool = field(default=False, init=False)
    resource_settled: bool = field(default=False, init=False)
    dispatch_mutated: bool = field(default=False, init=False)
    permission_restored: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ProviderConvergenceRecord:
    reference: Ref
    convergence_identity: str
    operation_ref: Ref
    attempt_ref: Ref
    provider_binding_ref: Ref
    lease_fence_token: int
    state: str
    control_applied: bool
    pending_evidence: bool
    observation_count: int
    control_count: int
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def provider_convergence_record_valid(record) -> bool:
    if type(record) is not ProviderConvergenceRecord or not owner_ref(record.reference, CONVERGENCE_OWNER):
        return False
    if (
        type(record.lease_fence_token) is not int or record.lease_fence_token < 1
        or type(record.control_applied) is not bool
        or type(record.pending_evidence) is not bool
        or type(record.observation_count) is not int or record.observation_count < 0
        or type(record.control_count) is not int or record.control_count < 0
    ):
        return False
    if record.state not in CONVERGENCE_STATES:
        return False
    # Control applied can never converge or reconcile to succeeded.
    if record.control_applied and record.state in ('converged_succeeded', 'reconciled_succeeded'):
        return False
    if record.reference.revision == '1':
        if not (
            record.previous_ref is None
            and record.state == 'pending'
            and record.control_applied is False
            and record.pending_evidence is False
            and record.observation_count == 0
            and record.control_count == 0
        ):
            return False
    else:
        if not (
            owner_ref(record.previous_ref, CONVERGENCE_OWNER)
            and record.previous_ref.identity == record.convergence_identity
        ):
            return False
    return (
        record.reference.identity == record.convergence_identity
        and _token(record.convergence_identity)
        and _ref(record.operation_ref)
        and record.operation_ref.owner != CONVERGENCE_OWNER
        and _ref(record.attempt_ref)
        and record.attempt_ref.owner != CONVERGENCE_OWNER
        and _ref(record.provider_binding_ref)
        and record.provider_binding_ref.owner != CONVERGENCE_OWNER
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, CONVERGENCE_STORE_FORMAT)
    )


@dataclass(frozen=True)
class OpenConvergenceCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    convergence_identity: str
    operation_ref: Ref
    attempt_ref: Ref
    provider_binding_ref: Ref
    lease_fence_token: int
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class RecordConvergenceObservationCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    convergence_identity: str
    expected_previous: Ref
    channel: str
    source_ref: Ref
    source_sequence: int
    payload_digest: str
    reported_outcome: str
    observed_at: int
    issued_at: int


@dataclass(frozen=True)
class ApplyConvergenceControlCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    convergence_identity: str
    expected_previous: Ref
    control_ref: Ref
    control_kind: str
    reason: str
    issued_at: int


@dataclass(frozen=True)
class ReconcileConvergenceCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    convergence_identity: str
    expected_previous: Ref
    expected_observation_count: int
    expected_control_count: int
    target_state: str
    issued_at: int


class ProviderConvergenceStore:
    OWNER = CONVERGENCE_OWNER
    FORMAT = CONVERGENCE_STORE_FORMAT
    PREFIX = 'provider-convergence'
    AUTH_CLASS = 'bp04-provider-convergence-authorization'
    READ_PURPOSE = 'bp04-provider-convergence-current-read'
    RECOVER_PURPOSE = 'bp04-provider-convergence-recover'

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False):
        _require(_ref(scope) and owner_ref(authority, self.OWNER) and lineage_valid(lineage),
                 self.PREFIX + '-store-init')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = sha256_digest(canonical_json({
            'format': self.FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        }))
        if create:
            with open_b13_tx(self._uri, write=True, create=True, prefix=self.PREFIX) as db:
                init_b13_tables(db, self._binding, prefix=self.PREFIX)
        else:
            with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
                self._history(db)

    def _command_valid(self, command) -> bool:
        if type(command) is OpenConvergenceCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.convergence_identity)
                and _ref(command.operation_ref)
                and command.operation_ref.owner != self.OWNER
                and _ref(command.attempt_ref)
                and command.attempt_ref.owner != self.OWNER
                and _ref(command.provider_binding_ref)
                and command.provider_binding_ref.owner != self.OWNER
                and type(command.lease_fence_token) is int
                and command.lease_fence_token >= 1
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is RecordConvergenceObservationCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.convergence_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.convergence_identity
                and command.channel in CHANNELS
                and _ref(command.source_ref)
                and command.source_ref.owner != self.OWNER
                and type(command.source_sequence) is int
                and command.source_sequence >= 1
                and _sha256_token(command.payload_digest)
                and command.reported_outcome in REPORTED_OUTCOMES
                and _tick(command.observed_at)
                and _tick(command.issued_at)
            )
        if type(command) is ApplyConvergenceControlCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.convergence_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.convergence_identity
                and _ref(command.control_ref)
                and command.control_ref.owner != self.OWNER
                and command.control_kind in CONTROL_KINDS
                and _token(command.reason)
                and _tick(command.issued_at)
            )
        if type(command) is ReconcileConvergenceCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.convergence_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.convergence_identity
                and type(command.expected_observation_count) is int
                and command.expected_observation_count >= 0
                and type(command.expected_control_count) is int
                and command.expected_control_count >= 0
                and command.target_state in RECONCILE_TARGETS
                and _tick(command.issued_at)
            )
        return False

    def _encode_event(self, command, authorization: Ref) -> bytes:
        return canonical_json({
            'format': self.FORMAT,
            'kind': type(command).__name__,
            'command': asdict(command),
            'authorization': asdict(authorization),
        })

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == self.FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'OpenConvergenceCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'convergence_identity', 'operation_ref', 'attempt_ref',
                    'provider_binding_ref', 'lease_fence_token',
                    'valid_from', 'expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return OpenConvergenceCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['convergence_identity'], decode_ref(cmd['operation_ref']),
                decode_ref(cmd['attempt_ref']), decode_ref(cmd['provider_binding_ref']),
                cmd['lease_fence_token'], cmd['valid_from'], cmd['expires_at'], cmd['issued_at'],
            ), authorization
        if kind == 'RecordConvergenceObservationCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'convergence_identity', 'expected_previous', 'channel',
                    'source_ref', 'source_sequence', 'payload_digest',
                    'reported_outcome', 'observed_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RecordConvergenceObservationCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['convergence_identity'], decode_ref(cmd['expected_previous']),
                cmd['channel'], decode_ref(cmd['source_ref']), cmd['source_sequence'],
                cmd['payload_digest'], cmd['reported_outcome'], cmd['observed_at'], cmd['issued_at'],
            ), authorization
        if kind == 'ApplyConvergenceControlCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'convergence_identity', 'expected_previous',
                    'control_ref', 'control_kind', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return ApplyConvergenceControlCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['convergence_identity'], decode_ref(cmd['expected_previous']),
                decode_ref(cmd['control_ref']), cmd['control_kind'], cmd['reason'], cmd['issued_at'],
            ), authorization
        if kind == 'ReconcileConvergenceCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'convergence_identity', 'expected_previous',
                    'expected_observation_count', 'expected_control_count',
                    'target_state', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return ReconcileConvergenceCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['convergence_identity'], decode_ref(cmd['expected_previous']),
                cmd['expected_observation_count'], cmd['expected_control_count'],
                cmd['target_state'], cmd['issued_at'],
            ), authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _check_scope(self, command):
        _require(
            self._command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            self.PREFIX + '-command-scope',
        )

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is OpenConvergenceCommand:
            return (
                command.reference, command.operation_ref, command.attempt_ref,
                command.provider_binding_ref, authorization,
            )
        if type(command) is RecordConvergenceObservationCommand:
            return (command.reference, command.source_ref, authorization)
        if type(command) is ApplyConvergenceControlCommand:
            return (command.reference, command.control_ref, authorization)
        return (command.reference, authorization)

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, entity,
                      claimed_identities: set) -> ConvergenceStoreReceipt:
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': 'convergence',
            'entity': asdict(entity.reference),
            'bp02_completed': False,
            'resource_settled': False,
            'dispatch_mutated': False,
            'permission_restored': False,
        })
        return ConvergenceStoreReceipt(
            event_ref, kind, command, authorization, 'convergence', entity, publication, False
        )

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict,
                    seq_map: dict, outcome_sets: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['convergence']
        if type(command) is OpenConvergenceCommand:
            _require(command.convergence_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.convergence_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = ProviderConvergenceRecord(
                reference=Ref(self.OWNER, command.convergence_identity, '1', 'sha256:' + ('0' * 64)),
                convergence_identity=command.convergence_identity,
                operation_ref=command.operation_ref,
                attempt_ref=command.attempt_ref,
                provider_binding_ref=command.provider_binding_ref,
                lease_fence_token=command.lease_fence_token,
                state='pending',
                control_applied=False,
                pending_evidence=False,
                observation_count=0,
                control_count=0,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(provider_convergence_record_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.convergence_identity)
            bucket[command.convergence_identity] = record
            seq_map[command.convergence_identity] = {}
            outcome_sets[command.convergence_identity] = set()
            return self._make_receipt(command, authorization, raw, 'open_convergence', record, claimed_identities)

        prev = bucket.get(command.convergence_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')

        if type(command) is RecordConvergenceObservationCommand:
            s_key = (command.source_ref.owner, command.source_ref.identity, command.source_sequence)
            existing_obs = seq_map[command.convergence_identity].get(s_key)
            obs_val = (command.channel, command.payload_digest, command.reported_outcome)
            if existing_obs is not None:
                _require(existing_obs == obs_val, self.PREFIX + '-source-seq-conflict')
            else:
                seq_map[command.convergence_identity][s_key] = obs_val
            outcomes = set(outcome_sets[command.convergence_identity])
            outcomes.add(command.reported_outcome)
            outcome_sets[command.convergence_identity] = outcomes

            if prev.control_applied:
                # Late observation after cancel/revoke/disconnect NEVER restores permission or succeeded state.
                new_state = 'control_stopped'
                new_pending = True
            elif 'unknown' in outcomes or ('succeeded' in outcomes and 'failed' in outcomes):
                new_state = 'disagreement_unknown'
                new_pending = True
            elif prev.state.startswith('reconciled_'):
                new_state = prev.state
                new_pending = True
            elif outcomes == {'succeeded'}:
                new_state = 'converged_succeeded'
                new_pending = False
            else:
                new_state = 'converged_failed'
                new_pending = False

            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.convergence_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                state=new_state,
                pending_evidence=new_pending,
                observation_count=prev.observation_count + 1,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(provider_convergence_record_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.convergence_identity] = record
            return self._make_receipt(command, authorization, raw, 'record_convergence_observation', record, claimed_identities)

        if type(command) is ApplyConvergenceControlCommand:
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.convergence_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                state='control_stopped',
                control_applied=True,
                pending_evidence=True,
                control_count=prev.control_count + 1,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(provider_convergence_record_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.convergence_identity] = record
            return self._make_receipt(command, authorization, raw, 'apply_convergence_control', record, claimed_identities)

        # ReconcileConvergenceCommand
        _require(
            command.expected_observation_count == prev.observation_count
            and command.expected_control_count == prev.control_count,
            self.PREFIX + '-cut-mismatch',
        )
        if prev.control_applied:
            _require(command.target_state != 'reconciled_succeeded', self.PREFIX + '-control-blocks-succeeded')
        draft = replace(
            prev,
            reference=Ref(self.OWNER, prev.convergence_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            state=command.target_state,
            pending_evidence=False,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, self.FORMAT)
        _require(provider_convergence_record_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.convergence_identity] = record
        return self._make_receipt(command, authorization, raw, 'reconcile_convergence', record, claimed_identities)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        state = {'convergence': {}}
        seq_map, outcome_sets = {}, {}
        receipts, claimed_identities = {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = self._decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError(self.PREFIX + '-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == self._encode_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                self.PREFIX + '-record-integrity',
            )
            head = self._apply_step(
                command, authorization, raw, state, seq_map, outcome_sets, claimed_identities, last_issued_at
            )
            _require(message == head.publication, self.PREFIX + '-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = self._external_input_refs(command, authorization)
            history_inputs.update(r.identity for r in in_refs if r.owner == self.OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.entity.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            self.PREFIX + '-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None),
                 self.PREFIX + '-store-head')
        return head, state, seq_map, outcome_sets, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(
            selected == observed and _tick(now) and command.issued_at == now
            and lineage_ref == self._lineage.principal,
            self.PREFIX + '-command-selection',
        )
        _require(
            action_auth_valid(authorization, self.FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            self.PREFIX + '-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, self.AUTH_CLASS, authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason=self.PREFIX + '-authorization-proof',
        )
        frames = (auth_frame,)
        with open_b13_tx(self._uri, write=True, prefix=self.PREFIX) as db:
            (_, state, seq_map, outcome_sets, receipts, claimed_identities,
             history_inputs, history_refs, last_issued_at) = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    self.PREFIX + '-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref), now=now, prefix=self.PREFIX,
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, self.PREFIX + '-history-count')
            raw = self._encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, self.PREFIX + '-record-size')
            receipt = self._apply_step(
                command, authorization.reference, raw, state, seq_map, outcome_sets, claimed_identities, last_issued_at
            )
            outputs = {receipt.reference.identity, receipt.entity.reference.identity}
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames),
            )))
            new_inputs = {r.identity for r in existing_refs if r.owner == self.OWNER}
            for ext_ref in self._external_input_refs(command, authorization.reference):
                if ext_ref.owner == self.OWNER:
                    new_inputs.add(ext_ref.identity)
            _require(
                not outputs.intersection(new_inputs) and not claimed_identities.intersection(history_inputs | new_inputs),
                self.PREFIX + '-output-identity-conflict',
            )
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.entity.reference),
                now=now, prefix=self.PREFIX,
            )
            _require(problem is None, problem)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, _, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, self.PREFIX + '-commit-integrity')
            return receipt

    def open_convergence(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is OpenConvergenceCommand and type(observed) is OpenConvergenceCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-provider-convergence-open', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def record_observation(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is RecordConvergenceObservationCommand
            and type(observed) is RecordConvergenceObservationCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-provider-convergence-observe', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def apply_control(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is ApplyConvergenceControlCommand
            and type(observed) is ApplyConvergenceControlCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-provider-convergence-control', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def reconcile(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is ReconcileConvergenceCommand
            and type(observed) is ReconcileConvergenceCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-provider-convergence-reconcile', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-convergence', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, state, _, _, _, _, _, history_refs, _ = self._history(db)
            current = state['convergence'].get(expected.identity)
            _require(current is not None and current.reference == expected, self.PREFIX + '-read-current')
            _require(not current.pending_evidence, self.PREFIX + '-pending-evidence')
            _require(window_active(current.valid_from, current.expires_at, now), self.PREFIX + '-expired')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix=self.PREFIX + '-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        self._check_scope(command)
        _require(
            owner_ref(expected, self.OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and lineage_ref == self._lineage.principal and _tick(now) and now >= command.issued_at,
            self.PREFIX + '-recovery-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.RECOVER_PURPOSE,
            verify=verify, reason=self.PREFIX + '-recovery-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, _, _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     self.PREFIX + '-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix=self.PREFIX + '-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
