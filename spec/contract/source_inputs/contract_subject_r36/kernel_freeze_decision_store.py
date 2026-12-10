"""Commit one zero-target freeze decision and its local publication intent."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import sqlite3
from typing import Optional

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import BP03_POLICY_OWNER, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, _ref, _token, _window

from .artifact_assessment import _canonical
from .artifact_result_store import _require
from .baseline_predecessors import _references
from .dependency_lock_predecessor import _consistent_versions
from .gate_policy import _tick
from .kernel_freeze_predecessors import (
    FREEZE_DECISION_OWNER, FreezeDecisionGateBinding, _decision_binding, _frame_consistency_problem,
    _source_frames, compare_freeze_decision_inputs,
)
from .subject import digest_bytes


FORMAT = 'r36-kernel-freeze-decision-fixture-v1'
ISSUE_PURPOSE = 'kernel-freeze-decision-issuance'
HISTORY_PURPOSE = 'kernel-freeze-decision-history'
PUBLICATION_READ_PURPOSE = 'kernel-freeze-publication-read'
REVOKE_PURPOSE = 'kernel-freeze-revocation'
USE_PURPOSE = 'kernel-freeze-current-use'
MAX_EVENTS = 128
MAX_RECORD = 32_768


@dataclass(frozen=True)
class FreezePolicy:
    reference: Ref
    authority: Ref
    scope: Ref
    actor: Ref
    authorization_issuer: Ref
    support: Ref
    valid_from: int
    expires_at: int


@dataclass(frozen=True)
class FreezePolicyObservation:
    reference: Ref
    policy: Ref
    command: Ref
    observed_at: int
    expires_at: int
    state: str


@dataclass(frozen=True)
class FreezeCommand:
    reference: Ref
    binding: FreezeDecisionGateBinding
    scope: Ref
    authority: Ref
    actor: Ref
    policy: Ref
    support: Ref
    decision_identity: str
    request: str
    reason: str
    expected_previous: Optional[Ref]
    issued_at: int
    expires_at: int

    @property
    def kernel(self):
        return self.binding.kernel


@dataclass(frozen=True)
class RevokeCommand:
    reference: Ref
    kernel: Ref
    scope: Ref
    authority: Ref
    actor: Ref
    policy: Ref
    support: Ref
    revocation_identity: str
    request: str
    reason: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class FreezeAuthorization:
    reference: Ref
    issuer: Ref
    command: Ref
    observed_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class DecisionProofs:
    selected_policy: FreezePolicy
    policy: FreezePolicy
    policy_frame: VerificationFrame
    selected_policy_observation: Ref
    policy_observation: FreezePolicyObservation
    policy_observation_frame: VerificationFrame
    selected_authorization: FreezeAuthorization
    authorization: FreezeAuthorization
    authorization_frame: VerificationFrame


@dataclass(frozen=True)
class FreezeReceipt:
    reference: Ref
    command: FreezeCommand
    policy_observation: Ref
    authorization: Ref
    publication: bytes
    historical: bool
    outcome: str = field(default='frozen', init=False)
    activations: tuple = field(default=(), init=False)
    domain_operation_granted: bool = field(default=False, init=False)


@dataclass(frozen=True)
class RevocationReceipt:
    reference: Ref
    command: RevokeCommand
    publication: bytes


@dataclass(frozen=True)
class PublicationIntent:
    reference: Ref
    scope: Ref
    authority: Ref
    kind: str
    kernel: Ref
    decision: Ref
    payload: bytes
    activations: tuple = field(default=(), init=False)
    domain_operation_granted: bool = field(default=False, init=False)


@dataclass(frozen=True)
class CurrentUseProofs:
    policy: FreezePolicy
    selected_policy_observation: Ref
    policy_observation: FreezePolicyObservation
    policy_observation_frame: VerificationFrame
    receipt_frame: VerificationFrame


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'format': FORMAT, 'kind': type(record).__name__, 'content': content}))


def _owned(ref):
    return _ref(ref) and ref.owner == FREEZE_DECISION_OWNER


def _policy(policy):
    return (type(policy) is FreezePolicy and _owned(policy.reference) and _owned(policy.authority)
            and all(_ref(ref) for ref in (policy.scope, policy.actor, policy.authorization_issuer, policy.support))
            and policy.authorization_issuer.owner == BP03_POLICY_OWNER
            and _window(policy.valid_from, policy.expires_at) and _tick(policy.expires_at)
            and policy.reference.digest == content_digest(policy))


def _authorization(authorization):
    return (type(authorization) is FreezeAuthorization
            and all(_ref(ref) for ref in (authorization.reference, authorization.issuer, authorization.command))
            and authorization.reference.owner == authorization.issuer.owner == BP03_POLICY_OWNER
            and _window(authorization.observed_at, authorization.expires_at) and _tick(authorization.expires_at)
            and type(authorization.outcome) is str and authorization.outcome == 'allowed'
            and authorization.reference.digest == content_digest(authorization))


def _policy_observation(observation):
    return (type(observation) is FreezePolicyObservation
            and all(_owned(ref) for ref in (observation.reference, observation.policy, observation.command))
            and _window(observation.observed_at, observation.expires_at) and _tick(observation.expires_at)
            and type(observation.state) is str and observation.state == 'current'
            and observation.reference.digest == content_digest(observation))


def _command(command):
    return (type(command) is FreezeCommand and _decision_binding(command.binding)
            and all(_owned(ref) for ref in (command.reference, command.authority, command.policy))
            and all(_ref(ref) for ref in (command.scope, command.actor, command.support))
            and (command.expected_previous is None or _owned(command.expected_previous))
            and all(_token(value) for value in (command.decision_identity, command.request, command.reason))
            and _owned(Ref(command.authority.owner, command.decision_identity, '1', command.reference.digest))
            and len({command.decision_identity, command.reference.identity, command.binding.reference.identity}) == 3
            and _window(command.issued_at, command.expires_at) and _tick(command.expires_at)
            and command.reference.digest == content_digest(command))


def _revoke_command(command):
    return (type(command) is RevokeCommand
            and all(_owned(ref) for ref in (command.reference, command.authority, command.policy,
                                            command.expected_previous))
            and all(_ref(ref) for ref in (command.kernel, command.scope, command.actor, command.support))
            and all(_token(value) for value in (command.revocation_identity, command.request, command.reason))
            and _owned(Ref(command.authority.owner, command.revocation_identity, '1', command.reference.digest))
            and command.revocation_identity != command.reference.identity and _tick(command.issued_at)
            and command.reference.digest == content_digest(command))


def _encoded_decision(command, policy_observation, authorization):
    if type(command) is RevokeCommand:
        return _canonical({
            'format': FORMAT, 'outcome': 'revoked', 'command': asdict(command),
            'policy_observation': asdict(policy_observation), 'authorization': asdict(authorization),
        })
    return _canonical({
        'format': FORMAT, 'outcome': 'frozen', 'command': asdict(command),
        'policy_observation': asdict(policy_observation), 'authorization': asdict(authorization), 'activations': [],
    })


def _receipt(command, policy_observation, authorization, payload, *, historical):
    if type(command) is RevokeCommand:
        reference = Ref(command.authority.owner, command.revocation_identity, '1', digest_bytes(payload))
        publication = _canonical({
            'format': FORMAT, 'kind': 'kernel-freeze-decision-revoked', 'revocation': asdict(reference),
            'decision': asdict(command.expected_previous), 'kernel': asdict(command.kernel), 'activations': [],
        })
        return RevocationReceipt(reference, command, publication)
    reference = Ref(command.authority.owner, command.decision_identity, '1', digest_bytes(payload))
    publication = _canonical({
        'format': FORMAT, 'kind': 'kernel-freeze-decision-recorded', 'decision': asdict(reference),
        'kernel': asdict(command.binding.kernel), 'qualification': asdict(command.binding.qualification),
        'activations': [],
    })
    return FreezeReceipt(reference, command, policy_observation, authorization, publication, historical)


def _decode(payload):
    data = json.loads(payload)
    document = data['command']
    if data['outcome'] == 'revoked':
        document['kernel'] = Ref(**document['kernel'])
        command_type = RevokeCommand
    else:
        binding = document.pop('binding')
        document['binding'] = FreezeDecisionGateBinding(
            Ref(**binding['reference']), Ref(**binding['kernel']), tuple(Ref(**ref) for ref in binding['predecessors']),
            Ref(**binding['freeze_result']), Ref(**binding['qualification']),
        )
        command_type = FreezeCommand
    for name in ('reference', 'scope', 'authority', 'actor', 'policy', 'support'):
        document[name] = Ref(**document[name])
    if document['expected_previous'] is not None:
        document['expected_previous'] = Ref(**document['expected_previous'])
    return command_type(**document), Ref(**data['policy_observation']), Ref(**data['authorization'])


def _verify_proof(frame, artifact, artifact_class, issuer, command, *, reader, lineage, now, purpose, verify):
    evidence = Evidence(artifact, artifact_class, issuer, command.policy, command.kernel,
                        command.reference, purpose)
    _require(type(frame) is VerificationFrame and _request(frame.request)
             and frame.selected_evidence == frame.observed_evidence == evidence
             and (frame.request.reader, frame.request.lineage, frame.request.purpose) == (reader, lineage, purpose),
             'freeze-decision-proof-context')
    checked = verify_current(
        frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence, frame.cut, frame.tag,
        request=frame.request, expected_handling=frame.selected_handling, handling=frame.handling,
        expected_authorization=frame.selected_authorization, authorization=frame.authorization,
        now=now, verify=verify,
    )
    _require(checked.state == 'revalidated', checked.reason)


def _selected_policy(command, policy, selected_observation, observation, now):
    _require(_policy(policy) and (policy.reference, policy.authority, policy.scope, policy.actor, policy.support) == (
        command.policy, command.authority, command.scope, command.actor, command.support
    ) and policy.valid_from <= now < policy.expires_at, 'freeze-decision-policy-context')
    _require(_policy_observation(observation) and observation.reference == selected_observation
             and (observation.policy, observation.command, observation.observed_at) == (
                 policy.reference, command.reference, now), 'freeze-decision-policy-current')


def _verify_write_authority(command, proofs, *, lineage, now, purpose, verify):
    policy, observation, authorization = proofs.policy, proofs.policy_observation, proofs.authorization
    for frame, artifact, kind, issuer in (
        (proofs.policy_frame, policy.reference, 'freeze-decision-policy', policy.authority),
        (proofs.policy_observation_frame, observation.reference, 'freeze-decision-policy-current', command.authority),
        (proofs.authorization_frame, authorization.reference, 'freeze-decision-authorization', authorization.issuer),
    ):
        _verify_proof(frame, artifact, kind, issuer, command, reader=command.authority, lineage=lineage,
                      now=now, purpose=purpose, verify=verify)


def _write_authorization(command, proofs, now):
    authorization = proofs.authorization
    _require(_authorization(authorization) and authorization == proofs.selected_authorization
             and authorization.issuer == proofs.policy.authorization_issuer
             and authorization.command == command.reference and authorization.observed_at == now,
             'freeze-decision-authorization-selection')
    return authorization


def _access_records(frames):
    # The proof execution is an intentional back-reference to the checked command.
    return tuple((
        frame.policy, frame.cut, frame.request.reference, frame.request.reader, frame.request.lineage,
        frame.request.environment, frame.request.verification, frame.handling.reference,
        frame.authorization.reference, frame.authorization.policy,
    ) for frame in frames)


class FreezeDecisionStore:
    """File-backed decision history for one selected BP05 scope and authority."""

    def __init__(self, path, *, scope, authority, create=False):
        _require(_ref(scope) and _owned(authority) and type(create) is bool, 'freeze-decision-store-input')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._binding = _canonical({'format': FORMAT, 'scope': asdict(scope), 'authority': asdict(authority)})
        with self._transaction(write=create, create=create) as db:
            if create:
                _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(),
                         'freeze-decision-store-not-empty')
                db.execute('CREATE TABLE main.binding (content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT)')
                db.execute('''CREATE TABLE main.events (sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE,
                                                        content BLOB NOT NULL)''')
                db.execute('CREATE TABLE main.outbox (sequence INTEGER PRIMARY KEY, message BLOB NOT NULL)')
                db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (self._binding,))
            self._history(db)

    @contextmanager
    def _transaction(self, *, write=False, create=False):
        mode = 'rwc' if create else ('rw' if write else 'ro')
        db = sqlite3.connect(f'{self._uri}?mode={mode}', uri=True, isolation_level=None)
        try:
            _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'freeze-decision-store-isolation')
            if write:
                db.execute('PRAGMA main.synchronous=FULL')
            db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            if write:
                _require(db.execute('PRAGMA main.journal_mode').fetchone()[0] in ('delete', 'truncate', 'persist', 'wal')
                         and db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3),
                         'freeze-decision-store-durability')
            yield db
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                try:
                    db.execute('ROLLBACK')
                except sqlite3.Error:
                    pass
            raise
        finally:
            db.close()

    def _command_scope(self, command):
        _require(_command(command) and (command.scope, command.authority) == (self._scope, self._authority),
                 'freeze-decision-command-selection')

    def _revoke_scope(self, command):
        _require(_revoke_command(command) and (command.scope, command.authority) == (self._scope, self._authority),
                 'freeze-revocation-command-selection')

    def _history(self, db):
        stored = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
        _require(len(stored) == 1 and stored[0][0] == self._binding, 'freeze-decision-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.events WHERE typeof(content) <> 'blob'
                                  OR length(content) > ? LIMIT 1''', (MAX_RECORD,)).fetchone()
                 and not db.execute('''SELECT 1 FROM main.outbox WHERE typeof(message) <> 'blob'
                                      OR length(message) > ? LIMIT 1''', (MAX_RECORD,)).fetchone(),
                 'freeze-decision-record-size')
        events = db.execute('SELECT sequence, request, content FROM main.events ORDER BY sequence LIMIT ?',
                            (MAX_EVENTS + 2,)).fetchall()
        outbox = db.execute('SELECT sequence, message FROM main.outbox ORDER BY sequence LIMIT ?',
                            (MAX_EVENTS + 2,)).fetchall()
        _require(len(events) == len(outbox) <= MAX_EVENTS + 1, 'freeze-decision-history-count')
        receipts, identities, kernel_versions = {}, set(), set()
        history_inputs, history_refs, gate_results = set(), [], {}
        head = None
        for ordinal, ((sequence, request, payload), (message_sequence, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, policy_observation, authorization = _decode(payload)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('freeze-decision-record-content') from error
            revoked = type(command) is RevokeCommand
            if revoked:
                self._revoke_scope(command)
            else:
                self._command_scope(command)
                _require(ordinal <= MAX_EVENTS, 'freeze-decision-history-count')
            _require(_owned(policy_observation) and _ref(authorization) and authorization.owner == BP03_POLICY_OWNER
                     and payload == _encoded_decision(command, policy_observation, authorization)
                     and sequence == message_sequence == ordinal and request == command.request and request not in receipts,
                     'freeze-decision-record-integrity')
            self._transition(command, head, identities, kernel_versions)
            head = _receipt(command, policy_observation, authorization, payload, historical=False)
            input_refs = (command.scope, command.authority, command.actor, command.policy, command.support,
                          command.kernel, policy_observation, authorization)
            if not revoked:
                results = (*command.binding.predecessors, command.binding.freeze_result)
                input_refs += (*results, command.binding.qualification)
                for result in results:
                    _require(gate_results.setdefault((result.owner, result.identity), result) == result,
                             'freeze-decision-history-reference-conflict')
                kernel_versions.add(self._kernel_version(command))
            history_inputs.update(ref.identity for ref in input_refs if ref.owner == command.authority.owner)
            history_refs.extend((*input_refs, *_references(command), head.reference))
            _require(message == head.publication, 'freeze-decision-publication-integrity')
            receipts[request] = head
            identities.update(self._output_identities(command))
        _require(not identities.intersection(history_inputs) and _consistent_versions(history_refs),
                 'freeze-decision-history-reference-conflict')
        _require(stored[0][1:] == (len(events), head.reference.digest if head else None), 'freeze-decision-store-head')
        return head, receipts, identities, kernel_versions, history_refs, gate_results

    @staticmethod
    def _kernel_version(command):
        kernel = command.kernel
        return kernel.owner, kernel.identity, kernel.revision

    @staticmethod
    def _output_identities(command):
        if type(command) is RevokeCommand:
            return {command.reference.identity, command.revocation_identity}
        return {command.reference.identity, command.binding.reference.identity, command.decision_identity}

    @classmethod
    def _transition(cls, command, head, identities, kernel_versions):
        _require(command.expected_previous == (head.reference if head else None), 'freeze-decision-expected-head')
        _require(head is None or head.command.issued_at <= command.issued_at, 'freeze-decision-time-regression')
        _require(not cls._output_identities(command).intersection(identities),
                 'freeze-decision-identity-claimed')
        if type(command) is RevokeCommand:
            _require(type(head) is FreezeReceipt and (command.kernel, command.support) == (
                head.command.kernel, head.command.support), 'freeze-revocation-current-decision')
        else:
            _require(cls._kernel_version(command) not in kernel_versions, 'freeze-decision-identity-claimed')

    def commit(self, *, selected, observed, proofs, gate, selected_kernel, kernel, inputs, freeze_result,
               lineage, now, root, verify):
        self._command_scope(selected)
        self._command_scope(observed)
        command = observed
        _require(selected == observed and _tick(now) and _ref(lineage), 'freeze-decision-command-selection')
        _require(command.issued_at == now, 'freeze-decision-command-current')
        _require(type(proofs) is DecisionProofs and _policy(proofs.selected_policy) and _policy(proofs.policy)
                 and proofs.policy == proofs.selected_policy, 'freeze-decision-policy-selection')
        policy = proofs.policy
        observation = proofs.policy_observation
        _selected_policy(command, policy, proofs.selected_policy_observation, observation, now)
        _require(now < command.expires_at <= policy.expires_at, 'freeze-decision-policy-context')
        authorization = _write_authorization(command, proofs, now)

        with self._transaction(write=True) as db:
            _verify_write_authority(command, proofs, lineage=lineage, now=now, purpose=ISSUE_PURPOSE, verify=verify)
            head, receipts, identities, kernel_versions, history_refs, gate_results = self._history(db)
            if command.request in receipts:
                _require(receipts[command.request].command == command, 'freeze-decision-request-conflict')
                raise ValueError('freeze-decision-use-history-read')
            _require(len(receipts) < MAX_EVENTS, 'freeze-decision-history-count')
            self._transition(command, head, identities, kernel_versions)
            for result in (*command.binding.predecessors, command.binding.freeze_result):
                _require(gate_results.get((result.owner, result.identity), result) == result,
                         'freeze-decision-history-reference-conflict')

            checked = compare_freeze_decision_inputs(
                gate, selected_kernel, kernel, inputs, freeze_result, command.binding, command.binding,
                reader=command.authority, lineage=lineage, now=now, root=root, verify=verify,
            )
            _require(checked.state == 'revalidated', checked.reason)
            _require(command.support == kernel.support_policy, 'freeze-decision-support-binding')
            _require(head is None or kernel.supported_predecessor == head.command.kernel,
                     'freeze-decision-predecessor-kernel')
            _require(all(command.expires_at <= source.result.expires_at for source in (*inputs, freeze_result)),
                     'freeze-decision-result-expiry')
            outputs = self._output_identities(command)
            _require(not any(ref.owner == command.authority.owner and ref.identity in outputs
                             for ref in _references(kernel)), 'freeze-decision-output-cycle')
            issuance_frames = (proofs.policy_frame, proofs.policy_observation_frame, proofs.authorization_frame)
            existing_refs = tuple(_references((
                kernel, gate, inputs, freeze_result, command.scope, command.authority, command.actor, command.policy,
                command.support, command.expected_previous, policy, observation.reference, observation.policy,
                authorization.reference, authorization.issuer, _access_records(issuance_frames),
            )))
            _require(not any(ref.owner == command.authority.owner and ref.identity in outputs for ref in existing_refs),
                     'freeze-decision-output-identity-conflict')
            gate_frames = tuple(frame for source in (*inputs, freeze_result) for frame in _source_frames(source))
            problem = _frame_consistency_problem(
                (*issuance_frames, *gate_frames),
                (*history_refs, *existing_refs, command, policy, observation, authorization),
                now=now, prefix='freeze-decision',
            )
            _require(problem is None, problem)

            return self._append(db, command, observation.reference, authorization.reference, len(receipts) + 1)

    def revoke(self, *, selected, observed, proofs, lineage, now, verify):
        """Append the selected revocation and its publication intent."""
        self._revoke_scope(selected)
        self._revoke_scope(observed)
        command = observed
        _require(selected == observed and _tick(now) and command.issued_at == now and _ref(lineage),
                 'freeze-revocation-command-selection')
        _require(type(proofs) is DecisionProofs and _policy(proofs.selected_policy)
                 and proofs.policy == proofs.selected_policy, 'freeze-decision-policy-selection')
        observation = proofs.policy_observation
        _selected_policy(command, proofs.policy, proofs.selected_policy_observation, observation, now)
        authorization = _write_authorization(command, proofs, now)
        with self._transaction(write=True) as db:
            _verify_write_authority(command, proofs, lineage=lineage, now=now, purpose=REVOKE_PURPOSE, verify=verify)
            head, receipts, identities, kernel_versions, history_refs, _ = self._history(db)
            if command.request in receipts:
                _require(receipts[command.request].command == command, 'freeze-decision-request-conflict')
                raise ValueError('freeze-revocation-already-recorded')
            _require(len(receipts) <= MAX_EVENTS, 'freeze-decision-history-count')
            self._transition(command, head, identities, kernel_versions)
            frames = (proofs.policy_frame, proofs.policy_observation_frame, proofs.authorization_frame)
            known = (
                command.kernel, command.scope, command.authority, command.actor, command.policy, command.support,
                command.expected_previous, proofs.policy, observation.reference, authorization.reference,
                authorization.issuer, _access_records(frames),
            )
            outputs = self._output_identities(command)
            _require(not any(ref.owner == command.authority.owner and ref.identity in outputs
                             for ref in _references(known)), 'freeze-decision-output-identity-conflict')
            problem = _frame_consistency_problem(frames, (*history_refs, *known, command, observation, authorization),
                                                 now=now, prefix='freeze-revocation')
            _require(problem is None, problem)
            return self._append(db, command, observation.reference, authorization.reference, len(receipts) + 1)

    def read_current(self, *, command, expected, proofs, gate, selected_kernel, kernel, inputs, freeze_result,
                     reader, lineage, now, root, verify):
        """Revalidate a selected local decision at the new-use read boundary."""
        self._command_scope(command)
        _require(_owned(expected) and expected.identity == command.decision_identity
                 and _ref(reader) and _ref(lineage) and _tick(now), 'freeze-current-selection')
        _require(command.issued_at <= now < command.expires_at, 'freeze-current-validity')
        _require(type(proofs) is CurrentUseProofs, 'freeze-current-proofs')
        observation = proofs.policy_observation
        _selected_policy(command, proofs.policy, proofs.selected_policy_observation, observation, now)
        with self._transaction(write=True) as db:
            _verify_proof(proofs.receipt_frame, expected, 'freeze-decision-current', command.authority, command,
                          reader=reader, lineage=lineage, now=now, purpose=USE_PURPOSE, verify=verify)
            _verify_proof(proofs.policy_observation_frame, observation.reference, 'freeze-decision-policy-current',
                          command.authority, command, reader=reader, lineage=lineage, now=now,
                          purpose=USE_PURPOSE, verify=verify)
            head, _, _, _, history_refs, _ = self._history(db)
            _require(type(head) is FreezeReceipt and (head.command, head.reference) == (command, expected),
                     'freeze-current-head')
            checked = compare_freeze_decision_inputs(
                gate, selected_kernel, kernel, inputs, freeze_result, command.binding, command.binding,
                reader=command.authority, lineage=lineage, now=now, root=root, verify=verify,
            )
            _require(checked.state == 'revalidated', checked.reason)
            gate_frames = tuple(frame for source in (*inputs, freeze_result) for frame in _source_frames(source))
            problem = _frame_consistency_problem(
                (proofs.receipt_frame, proofs.policy_observation_frame, *gate_frames),
                (*history_refs, proofs.policy, observation, kernel, gate, inputs, freeze_result),
                now=now, prefix='freeze-current',
            )
            _require(problem is None, problem)
            return head

    def _append(self, db, command, observation, authorization, sequence):
        payload = _encoded_decision(command, observation, authorization)
        _require(len(payload) <= MAX_RECORD, 'freeze-decision-record-size')
        receipt = _receipt(command, observation, authorization, payload, historical=False)
        db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, command.request, payload))
        db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
        db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
        stored, written, _, _, _, _ = self._history(db)
        _require(stored == receipt and len(written) == sequence, 'freeze-decision-commit-integrity')
        return receipt

    def recover(self, *, command, expected, frame, reader, lineage, now, verify):
        """Read one exact historical receipt under its own protected proof."""
        self._command_scope(command)
        _require(_owned(expected) and expected.identity == command.decision_identity
                 and _ref(reader) and _ref(lineage) and _tick(now), 'freeze-decision-recovery-selection')
        _require(now >= command.issued_at, 'freeze-decision-recovery-time')
        _verify_proof(frame, expected, 'freeze-decision-history', command.authority, command,
                      reader=reader, lineage=lineage, now=now, purpose=HISTORY_PURPOSE, verify=verify)
        with self._transaction() as db:
            _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'freeze-decision-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='freeze-decision')
            _require(problem is None, problem)
            return FreezeReceipt(receipt.reference, command, receipt.policy_observation, receipt.authorization,
                                 receipt.publication, True)

    def read_publication(self, *, command, expected, frame, reader, lineage, now, verify):
        """Read one committed publication or invalidation intent under protected proof."""
        revoked = type(command) is RevokeCommand
        if revoked:
            self._revoke_scope(command)
            expected_identity = command.revocation_identity
        else:
            self._command_scope(command)
            expected_identity = command.decision_identity
        _require(_owned(expected) and expected.identity == expected_identity
                 and _ref(reader) and _ref(lineage) and _tick(now), 'freeze-publication-read-selection')
        _require(now >= command.issued_at, 'freeze-publication-read-time')
        _verify_proof(frame, expected, 'freeze-decision-publication', command.authority, command,
                      reader=reader, lineage=lineage, now=now, purpose=PUBLICATION_READ_PURPOSE, verify=verify)
        with self._transaction() as db:
            _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'freeze-publication-read-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='freeze-publication')
            _require(problem is None, problem)
            kind = 'kernel-freeze-decision-revoked' if revoked else 'kernel-freeze-decision-recorded'
            decision = command.expected_previous if revoked else receipt.reference
            return PublicationIntent(receipt.reference, command.scope, command.authority,
                                     kind, command.kernel, decision, receipt.publication)
