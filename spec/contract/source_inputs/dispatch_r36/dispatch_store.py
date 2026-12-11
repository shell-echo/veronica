"""BP04 Dispatch Reliability Authority independent SQLite store (begin / observe / reconcile)."""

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


DISPATCH_OWNER = 'BP04 Dispatch Reliability Authority'
DISPATCH_STORE_FORMAT = 'r36-bp04-dispatch-knowledge-store-v1'

KNOWLEDGE_STATES = frozenset(('not_dispatched', 'possibly_dispatched', 'dispatched'))
OUTCOME_STATES = frozenset(('unknown', 'resolved_not_dispatched', 'resolved_dispatched'))
OBSERVATION_KINDS = frozenset(('not_dispatched', 'dispatched', 'response_loss', 'conflict'))
SAFE_ACTIONS = frozenset(('hold', 'retry', 'abort', 'complete_observation'))
RECONCILE_ACTIONS = frozenset(('retry', 'abort', 'complete_observation'))


@dataclass(frozen=True)
class DispatchStoreReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    network_called: bool = field(default=False, init=False)
    provider_invoked: bool = field(default=False, init=False)
    semantic_completed: bool = field(default=False, init=False)
    resource_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class DispatchAttemptRecord:
    reference: Ref
    attempt_identity: str
    attempt_number: int
    invocation_ref: Ref
    oad_ref: Ref
    credential_ref: Ref
    lease_ref: Ref
    knowledge: str
    outcome: str
    safe_action: str
    pending_evidence: bool
    observation_refs: tuple
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def dispatch_attempt_record_valid(record) -> bool:
    if type(record) is not DispatchAttemptRecord or not owner_ref(record.reference, DISPATCH_OWNER):
        return False
    if type(record.attempt_number) is not int or not (1 <= record.attempt_number <= 100):
        return False
    if type(record.pending_evidence) is not bool:
        return False
    if (
        record.knowledge not in KNOWLEDGE_STATES
        or record.outcome not in OUTCOME_STATES
        or record.safe_action not in SAFE_ACTIONS
    ):
        return False
    if record.safe_action == 'retry' and (
        record.knowledge != 'not_dispatched'
        or record.outcome != 'resolved_not_dispatched'
        or record.pending_evidence
    ):
        return False
    if not (
        type(record.observation_refs) is tuple
        and len(record.observation_refs) <= 64
        and all(_ref(r) and r.owner != DISPATCH_OWNER for r in record.observation_refs)
    ):
        return False
    if record.reference.revision == '1':
        if not (
            record.previous_ref is None
            and record.knowledge == 'possibly_dispatched'
            and record.outcome == 'unknown'
            and record.safe_action == 'hold'
            and record.pending_evidence is False
            and record.observation_refs == ()
        ):
            return False
    else:
        if not (
            owner_ref(record.previous_ref, DISPATCH_OWNER)
            and record.previous_ref.identity == record.attempt_identity
        ):
            return False
    return (
        record.reference.identity == record.attempt_identity
        and _token(record.attempt_identity)
        and _ref(record.invocation_ref)
        and record.invocation_ref.owner != DISPATCH_OWNER
        and _ref(record.oad_ref)
        and record.oad_ref.owner != DISPATCH_OWNER
        and _ref(record.credential_ref)
        and record.credential_ref.owner != DISPATCH_OWNER
        and _ref(record.lease_ref)
        and record.lease_ref.owner != DISPATCH_OWNER
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, DISPATCH_STORE_FORMAT)
    )


@dataclass(frozen=True)
class BeginDispatchAttemptCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    attempt_identity: str
    attempt_number: int
    invocation_ref: Ref
    oad_ref: Ref
    credential_ref: Ref
    lease_ref: Ref
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class ObserveDispatchCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    attempt_identity: str
    expected_previous: Ref
    observation_ref: Ref
    observation_kind: str
    issued_at: int


@dataclass(frozen=True)
class ReconcileDispatchCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    attempt_identity: str
    expected_previous: Ref
    expected_observation_refs: tuple
    safe_action: str
    issued_at: int


class DispatchKnowledgeStore:
    OWNER = DISPATCH_OWNER
    FORMAT = DISPATCH_STORE_FORMAT
    PREFIX = 'dispatch-knowledge'
    AUTH_CLASS = 'bp04-dispatch-knowledge-authorization'
    READ_PURPOSE = 'bp04-dispatch-knowledge-current-read'
    RECOVER_PURPOSE = 'bp04-dispatch-knowledge-recover'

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
        if type(command) is BeginDispatchAttemptCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.attempt_identity)
                and type(command.attempt_number) is int
                and 1 <= command.attempt_number <= 100
                and _ref(command.invocation_ref)
                and command.invocation_ref.owner != self.OWNER
                and _ref(command.oad_ref)
                and command.oad_ref.owner != self.OWNER
                and _ref(command.credential_ref)
                and command.credential_ref.owner != self.OWNER
                and _ref(command.lease_ref)
                and command.lease_ref.owner != self.OWNER
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is ObserveDispatchCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.attempt_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.attempt_identity
                and _ref(command.observation_ref)
                and command.observation_ref.owner != self.OWNER
                and command.observation_kind in OBSERVATION_KINDS
                and _tick(command.issued_at)
            )
        if type(command) is ReconcileDispatchCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.attempt_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.attempt_identity
                and type(command.expected_observation_refs) is tuple
                and len(command.expected_observation_refs) <= 64
                and all(_ref(r) and r.owner != self.OWNER for r in command.expected_observation_refs)
                and command.safe_action in RECONCILE_ACTIONS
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
        if kind == 'BeginDispatchAttemptCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'attempt_identity', 'attempt_number', 'invocation_ref',
                    'oad_ref', 'credential_ref', 'lease_ref',
                    'valid_from', 'expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return BeginDispatchAttemptCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['attempt_identity'], cmd['attempt_number'],
                decode_ref(cmd['invocation_ref']), decode_ref(cmd['oad_ref']),
                decode_ref(cmd['credential_ref']), decode_ref(cmd['lease_ref']),
                cmd['valid_from'], cmd['expires_at'], cmd['issued_at'],
            ), authorization
        if kind == 'ObserveDispatchCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'attempt_identity', 'expected_previous',
                    'observation_ref', 'observation_kind', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return ObserveDispatchCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['attempt_identity'], decode_ref(cmd['expected_previous']),
                decode_ref(cmd['observation_ref']), cmd['observation_kind'], cmd['issued_at'],
            ), authorization
        if kind == 'ReconcileDispatchCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'attempt_identity', 'expected_previous',
                    'expected_observation_refs', 'safe_action', 'issued_at',
                }
                and type(cmd['expected_observation_refs']) is list,
                self.PREFIX + '-cmd-shape',
            )
            return ReconcileDispatchCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['attempt_identity'], decode_ref(cmd['expected_previous']),
                tuple(decode_ref(item) for item in cmd['expected_observation_refs']),
                cmd['safe_action'], cmd['issued_at'],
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
        if type(command) is BeginDispatchAttemptCommand:
            return (
                command.reference, command.invocation_ref, command.oad_ref,
                command.credential_ref, command.lease_ref, authorization,
            )
        if type(command) is ObserveDispatchCommand:
            return (command.reference, command.observation_ref, authorization)
        return (command.reference, *command.expected_observation_refs, authorization)

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, entity,
                      claimed_identities: set) -> DispatchStoreReceipt:
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': 'dispatch_attempt',
            'entity': asdict(entity.reference),
            'network_called': False,
            'provider_invoked': False,
            'semantic_completed': False,
            'resource_settled': False,
        })
        return DispatchStoreReceipt(
            event_ref, kind, command, authorization, 'dispatch_attempt', entity, publication, False
        )

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict,
                    obs_kinds_by_attempt: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['dispatch_attempt']
        if type(command) is BeginDispatchAttemptCommand:
            _require(command.attempt_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.attempt_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = DispatchAttemptRecord(
                reference=Ref(self.OWNER, command.attempt_identity, '1', 'sha256:' + ('0' * 64)),
                attempt_identity=command.attempt_identity,
                attempt_number=command.attempt_number,
                invocation_ref=command.invocation_ref,
                oad_ref=command.oad_ref,
                credential_ref=command.credential_ref,
                lease_ref=command.lease_ref,
                knowledge='possibly_dispatched',
                outcome='unknown',
                safe_action='hold',
                pending_evidence=False,
                observation_refs=(),
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(dispatch_attempt_record_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.attempt_identity)
            bucket[command.attempt_identity] = record
            obs_kinds_by_attempt[command.attempt_identity] = set()
            return self._make_receipt(command, authorization, raw, 'begin_dispatch_attempt', record, claimed_identities)

        prev = bucket.get(command.attempt_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')

        if type(command) is ObserveDispatchCommand:
            _require(len(prev.observation_refs) < 64, self.PREFIX + '-observation-limit')
            _require(command.observation_ref not in prev.observation_refs, self.PREFIX + '-dup-observation')
            kinds = set(obs_kinds_by_attempt[command.attempt_identity])
            kinds.add(command.observation_kind)
            if 'response_loss' in kinds or 'conflict' in kinds or (
                'not_dispatched' in kinds and 'dispatched' in kinds
            ):
                new_knowledge, new_outcome = 'possibly_dispatched', 'unknown'
            elif kinds == {'not_dispatched'}:
                new_knowledge, new_outcome = 'not_dispatched', 'resolved_not_dispatched'
            else:
                new_knowledge, new_outcome = 'dispatched', 'resolved_dispatched'
            # Late evidence invalidates any prior safe_action (including retry) and keeps pending_evidence sticky until reconcile.
            new_pending = prev.pending_evidence or prev.safe_action != 'hold' or (new_outcome == 'unknown')
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.attempt_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                knowledge=new_knowledge,
                outcome=new_outcome,
                safe_action='hold',
                pending_evidence=new_pending,
                observation_refs=(*prev.observation_refs, command.observation_ref),
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(dispatch_attempt_record_valid(record), self.PREFIX + '-record-invalid')
            obs_kinds_by_attempt[command.attempt_identity] = kinds
            bucket[command.attempt_identity] = record
            return self._make_receipt(command, authorization, raw, 'observe_dispatch', record, claimed_identities)

        # ReconcileDispatchCommand: must consume full observation cut.
        _require(command.expected_observation_refs == prev.observation_refs, self.PREFIX + '-observation-cut-mismatch')
        if command.safe_action == 'retry':
            _require(
                prev.knowledge == 'not_dispatched' and prev.outcome == 'resolved_not_dispatched',
                self.PREFIX + '-retry-requires-not-dispatched',
            )
        draft = replace(
            prev,
            reference=Ref(self.OWNER, prev.attempt_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            safe_action=command.safe_action,
            pending_evidence=False,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, self.FORMAT)
        _require(dispatch_attempt_record_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.attempt_identity] = record
        return self._make_receipt(command, authorization, raw, 'reconcile_dispatch', record, claimed_identities)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        state = {'dispatch_attempt': {}}
        obs_kinds_by_attempt = {}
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
                command, authorization, raw, state, obs_kinds_by_attempt, claimed_identities, last_issued_at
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
        return head, state, obs_kinds_by_attempt, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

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
            (_, state, obs_kinds_by_attempt, receipts, claimed_identities,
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
                command, authorization.reference, raw, state, obs_kinds_by_attempt, claimed_identities, last_issued_at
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
            stored, _, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, self.PREFIX + '-commit-integrity')
            return receipt

    def begin_attempt(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is BeginDispatchAttemptCommand and type(observed) is BeginDispatchAttemptCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-dispatch-begin', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def observe(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is ObserveDispatchCommand and type(observed) is ObserveDispatchCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-dispatch-observe', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def reconcile(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is ReconcileDispatchCommand and type(observed) is ReconcileDispatchCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp04-dispatch-reconcile', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-dispatch_attempt', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, state, _, _, _, _, history_refs, _ = self._history(db)
            current = state['dispatch_attempt'].get(expected.identity)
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
            _, _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     self.PREFIX + '-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix=self.PREFIX + '-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
