"""BP01 Conversation Authority independent SQLite store with B13 PrivacyAccessDecision consumption.

Covers B06 `conversation_v1` (governed ConversationThread & immutable ConversationTurn revisions
bound to exact MemorySourceCut refs) and `conversation_governance_v1` (protected B13
PrivacyAccessDecision consumption with fail-closed rejection on denied/unresolved/revoked/expired/
cross-lineage decisions). Zero bare SQLite BEGIN; zero cross-owner joint writes.
"""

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
from data_handling_r36.handling_store import (
    PRIVACY_OWNER,
    PrivacyAccessDecision,
    privacy_decision_valid,
)
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


CONVERSATION_OWNER = 'BP01 Conversation Authority'
CONVERSATION_FORMAT = 'r36-bp01-conversation-store-v1'
CONVERSATION_AUTH_CLASS = 'conversation-authority-authorization'
PRIVACY_DECISION_CLASS = 'privacy-access-decision-current'

OPEN_CONVERSATION_PURPOSE = 'bp01-conversation-open'
APPEND_TURN_PURPOSE = 'bp01-conversation-append-turn'
GOVERN_READ_PURPOSE = 'bp01-conversation-govern-read'
READ_CURRENT_PURPOSE = 'bp01-conversation-current-read'
RECOVER_PURPOSE = 'bp01-conversation-history-read'

TURN_ROLES = frozenset(('user', 'assistant', 'system', 'tool'))
FORBIDDEN_SOURCE_OWNERS = frozenset(('Search Index', 'Vector Store', 'Search Projection'))


@dataclass(frozen=True)
class OpenConversationCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    conversation_identity: str
    work_order_ref: Ref
    subject_ref: Ref
    request: str
    issued_at: int


@dataclass(frozen=True)
class AppendConversationTurnCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    conversation_identity: str
    expected_previous: Ref
    turn_identity: str
    role: str
    content_ref: Ref
    source_cut_ref: Ref
    request: str
    issued_at: int


@dataclass(frozen=True)
class GovernConversationReadCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    conversation_identity: str
    expected_previous: Ref
    purpose: str
    privacy_decision_ref: Ref
    request: str
    issued_at: int


@dataclass(frozen=True)
class ConversationState:
    reference: Ref
    conversation_identity: str
    work_order_ref: Ref
    subject_ref: Ref
    lineage: DataLineage
    turn_count: int
    last_turn_ref: Optional[Ref]
    last_source_cut_ref: Optional[Ref]
    last_governed_read_ref: Optional[Ref]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class ConversationReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    entity: ConversationState
    publication: bytes
    historical: bool
    memory_record_mutated: bool = field(default=False, init=False)
    privacy_policy_issued: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


def _command_valid(command) -> bool:
    if type(command) not in (
        OpenConversationCommand,
        AppendConversationTurnCommand,
        GovernConversationReadCommand,
    ):
        return False
    common = (
        owner_ref(command.reference, CONVERSATION_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, CONVERSATION_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.conversation_identity)
        and command.reference.identity != command.conversation_identity
        and _token(command.request)
        and _tick(command.issued_at)
    )
    if not common:
        return False
    if type(command) is OpenConversationCommand:
        ok = _ref(command.work_order_ref) and _ref(command.subject_ref)
    elif type(command) is AppendConversationTurnCommand:
        ok = (
            owner_ref(command.expected_previous, CONVERSATION_OWNER)
            and command.expected_previous.identity == command.conversation_identity
            and _token(command.turn_identity)
            and command.turn_identity != command.conversation_identity
            and command.turn_identity != command.reference.identity
            and type(command.role) is str
            and command.role in TURN_ROLES
            and _ref(command.content_ref)
            and _ref(command.source_cut_ref)
            and command.source_cut_ref.owner not in FORBIDDEN_SOURCE_OWNERS
        )
    else:
        ok = (
            owner_ref(command.expected_previous, CONVERSATION_OWNER)
            and command.expected_previous.identity == command.conversation_identity
            and _token(command.purpose)
            and owner_ref(command.privacy_decision_ref, PRIVACY_OWNER)
        )
    return ok and command.reference.digest == content_digest(command, CONVERSATION_FORMAT)


def _encode_event(command, authorization: Ref) -> bytes:
    if type(command) is OpenConversationCommand:
        kind = 'open'
    elif type(command) is AppendConversationTurnCommand:
        kind = 'append-turn'
    else:
        kind = 'govern-read'
    return canonical_json({
        'format': CONVERSATION_FORMAT,
        'kind': kind,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_event(raw: bytes):
    obj = json.loads(raw.decode('utf-8'))
    _require(type(obj) is dict and obj.get('format') == CONVERSATION_FORMAT, 'conversation-record-content')
    kind = obj.get('kind')
    c = obj['command']
    authorization = decode_ref(obj['authorization'])
    if kind == 'open':
        command = OpenConversationCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            conversation_identity=c['conversation_identity'],
            work_order_ref=decode_ref(c['work_order_ref']),
            subject_ref=decode_ref(c['subject_ref']),
            request=c['request'],
            issued_at=c['issued_at'],
        )
    elif kind == 'append-turn':
        command = AppendConversationTurnCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            conversation_identity=c['conversation_identity'],
            expected_previous=decode_ref(c['expected_previous']),
            turn_identity=c['turn_identity'],
            role=c['role'],
            content_ref=decode_ref(c['content_ref']),
            source_cut_ref=decode_ref(c['source_cut_ref']),
            request=c['request'],
            issued_at=c['issued_at'],
        )
    elif kind == 'govern-read':
        command = GovernConversationReadCommand(
            reference=decode_ref(c['reference']),
            scope=decode_ref(c['scope']),
            authority=decode_ref(c['authority']),
            lineage=decode_lineage(c['lineage']),
            conversation_identity=c['conversation_identity'],
            expected_previous=decode_ref(c['expected_previous']),
            purpose=c['purpose'],
            privacy_decision_ref=decode_ref(c['privacy_decision_ref']),
            request=c['request'],
            issued_at=c['issued_at'],
        )
    else:
        raise ValueError('conversation-record-content')
    return command, authorization


def _external_input_refs(command, authorization: Ref):
    refs = [command.scope, command.authority, authorization]
    if type(command) is OpenConversationCommand:
        refs.extend((command.work_order_ref, command.subject_ref))
    elif type(command) is AppendConversationTurnCommand:
        refs.extend((command.expected_previous, command.content_ref, command.source_cut_ref))
    else:
        refs.extend((command.expected_previous, command.privacy_decision_ref))
    return refs


class ConversationStore:
    """Owner-local SQLite store for BP01 Conversation Authority (B06 conversation + B13 governance consumer)."""

    OWNER = CONVERSATION_OWNER
    FORMAT = CONVERSATION_FORMAT
    AUTH_CLASS = CONVERSATION_AUTH_CLASS

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False) -> None:
        _require(
            _ref(scope) and owner_ref(authority, CONVERSATION_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'conversation-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = canonical_json({
            'format': CONVERSATION_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        })
        with open_b13_tx(self._uri, write=create, create=create, prefix='conversation') as db:
            if create:
                init_b13_tables(db, self._binding, prefix='conversation')
            self._history(db)

    def _check_scope(self, command) -> None:
        _require(
            _command_valid(command)
            and (command.scope, command.authority) == (self._scope, self._authority)
            and command.lineage == self._lineage,
            'conversation-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, states: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'conversation-time-regression')
        _require(command.reference.identity not in claimed_identities, 'conversation-identity-claimed')
        if type(command) is OpenConversationCommand:
            _require(
                command.conversation_identity not in states
                and command.conversation_identity not in claimed_identities,
                'conversation-already-exists',
            )
            entity = seal_record(
                ConversationState(
                    reference=Ref(CONVERSATION_OWNER, command.conversation_identity, '1', ''),
                    conversation_identity=command.conversation_identity,
                    work_order_ref=command.work_order_ref,
                    subject_ref=command.subject_ref,
                    lineage=command.lineage,
                    turn_count=0,
                    last_turn_ref=None,
                    last_source_cut_ref=None,
                    last_governed_read_ref=None,
                    previous_ref=None,
                    source_command_ref=command.reference,
                ),
                CONVERSATION_FORMAT,
            )
            claimed_identities.update((command.reference.identity, command.conversation_identity))
            kind = 'conversation-opened'
        elif type(command) is AppendConversationTurnCommand:
            prev = states.get(command.conversation_identity)
            _require(prev is not None and prev.reference == command.expected_previous, 'conversation-stale-previous')
            _require(command.turn_identity not in claimed_identities, 'conversation-identity-claimed')
            turn_ref = Ref(
                CONVERSATION_OWNER,
                command.turn_identity,
                '1',
                sha256_digest(canonical_json({
                    'format': CONVERSATION_FORMAT,
                    'conversation': command.conversation_identity,
                    'turn_index': prev.turn_count + 1,
                    'role': command.role,
                    'content_ref': asdict(command.content_ref),
                    'source_cut_ref': asdict(command.source_cut_ref),
                })),
            )
            entity = seal_record(
                ConversationState(
                    reference=Ref(CONVERSATION_OWNER, command.conversation_identity, str(next_rev(prev.reference)), ''),
                    conversation_identity=prev.conversation_identity,
                    work_order_ref=prev.work_order_ref,
                    subject_ref=prev.subject_ref,
                    lineage=prev.lineage,
                    turn_count=prev.turn_count + 1,
                    last_turn_ref=turn_ref,
                    last_source_cut_ref=command.source_cut_ref,
                    last_governed_read_ref=prev.last_governed_read_ref,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                ),
                CONVERSATION_FORMAT,
            )
            claimed_identities.update((command.reference.identity, command.turn_identity))
            kind = 'conversation-turn-appended'
        else:
            prev = states.get(command.conversation_identity)
            _require(prev is not None and prev.reference == command.expected_previous, 'conversation-stale-previous')
            entity = seal_record(
                ConversationState(
                    reference=Ref(CONVERSATION_OWNER, command.conversation_identity, str(next_rev(prev.reference)), ''),
                    conversation_identity=prev.conversation_identity,
                    work_order_ref=prev.work_order_ref,
                    subject_ref=prev.subject_ref,
                    lineage=prev.lineage,
                    turn_count=prev.turn_count,
                    last_turn_ref=prev.last_turn_ref,
                    last_source_cut_ref=prev.last_source_cut_ref,
                    last_governed_read_ref=command.privacy_decision_ref,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                ),
                CONVERSATION_FORMAT,
            )
            claimed_identities.add(command.reference.identity)
            kind = 'conversation-read-governed'

        states[command.conversation_identity] = entity
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'conversation-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(CONVERSATION_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': CONVERSATION_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'entity': asdict(entity.reference),
            'turn_count': entity.turn_count,
            'memory_record_mutated': False,
            'privacy_policy_issued': False,
            'execution_mutated': False,
            'billing_settled': False,
        })
        return ConversationReceipt(event_ref, kind, command, authorization, entity, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='conversation')
        states, receipts, claimed_identities = {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as exc:
                raise ValueError('conversation-record-content') from exc
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'conversation-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, states, claimed_identities, last_issued_at)
            _require(message == head.publication, 'conversation-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            for ext in _external_input_refs(command, authorization):
                if ext.owner == CONVERSATION_OWNER and ext.identity != command.conversation_identity:
                    history_inputs.add(ext.identity)
            history_refs.extend((*_references(command), authorization, head.reference, head.entity.reference))
            if head.entity.last_turn_ref is not None:
                history_refs.append(head.entity.last_turn_ref)
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'conversation-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'conversation-store-head')
        return head, states, receipts, claimed_identities, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref,
                now: int, verify, extra_frames=(), extra_records=(),
                expected_subject_ref: Optional[Ref] = None) -> ConversationReceipt:
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(selected == command, 'conversation-command-selection')
        _require(lineage_ref == self._lineage.principal, 'conversation-lineage-mismatch')
        _require(
            action_auth_valid(authorization, CONVERSATION_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'conversation-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, CONVERSATION_AUTH_CLASS, authorization.issuer,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='conversation-authorization-proof',
        )
        frames = (auth_frame, *extra_frames)
        with open_b13_tx(self._uri, write=True, create=False, prefix='conversation') as db:
            _, states, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            existing = receipts.get(command.request)
            if existing is not None:
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'conversation-request-conflict',
                )
                _require(
                    _frame_consistency_problem(
                        frames, (*history_refs, command, authorization, lineage_ref, *extra_records),
                        now=now, prefix='conversation',
                    ) is None,
                    'conversation-version-conflict',
                )
                return replace(existing, historical=True)
            if expected_subject_ref is not None:
                prev_state = states.get(command.conversation_identity)
                _require(prev_state is not None, 'conversation-stale-previous')
                _require(prev_state.subject_ref == expected_subject_ref, 'conversation-privacy-subject-mismatch')
            _require(len(receipts) < MAX_EVENTS, 'conversation-history-count')
            _require(
                _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref, *extra_records),
                    now=now, prefix='conversation',
                ) is None,
                'conversation-version-conflict',
            )
            raw = _encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'conversation-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, states, claimed_identities, last_issued_at)
            new_refs = [*history_refs, *_references(command), authorization.reference, receipt.reference, receipt.entity.reference]
            if receipt.entity.last_turn_ref is not None:
                new_refs.append(receipt.entity.last_turn_ref)
            _require(_consistent_versions(new_refs), 'conversation-version-conflict')
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'conversation-commit-integrity')
            return receipt

    def open_conversation(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                          now: int, verify) -> ConversationReceipt:
        _require(
            type(selected) is OpenConversationCommand and type(observed) is OpenConversationCommand,
            'conversation-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=OPEN_CONVERSATION_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def append_turn(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref,
                    now: int, verify) -> ConversationReceipt:
        _require(
            type(selected) is AppendConversationTurnCommand and type(observed) is AppendConversationTurnCommand,
            'conversation-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=APPEND_TURN_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def govern_conversation_read(
        self,
        *,
        selected,
        observed,
        privacy_decision: PrivacyAccessDecision,
        privacy_authority: Ref,
        privacy_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ) -> ConversationReceipt:
        _require(
            type(selected) is GovernConversationReadCommand and type(observed) is GovernConversationReadCommand,
            'conversation-command-selection',
        )
        _require(lineage_ref == self._lineage.principal, 'conversation-lineage-mismatch')
        _require(
            privacy_decision_valid(privacy_decision)
            and owner_ref(privacy_authority, PRIVACY_OWNER)
            and privacy_decision.reference == observed.privacy_decision_ref
            and privacy_decision.lineage == self._lineage,
            'conversation-privacy-input',
        )
        verify_frame(
            privacy_frame, privacy_decision.reference, PRIVACY_DECISION_CLASS, privacy_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=GOVERN_READ_PURPOSE,
            verify=verify, reason='conversation-privacy-proof',
        )
        _require(
            privacy_decision.outcome == 'permitted'
            and not privacy_decision.revoked
            and privacy_decision.purpose == observed.purpose
            and window_active(privacy_decision.valid_from, privacy_decision.expires_at, now),
            'conversation-privacy-blocks-read',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=GOVERN_READ_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(privacy_frame,), extra_records=(privacy_decision,),
            expected_subject_ref=privacy_decision.subject_ref,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                     now: int, verify) -> ConversationState:
        _require(owner_ref(expected, CONVERSATION_OWNER) and _ref(reader), 'conversation-read-input')
        _require(lineage_ref == self._lineage.principal, 'conversation-lineage-mismatch')
        verify_frame(
            frame, expected, 'conversation-state-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_CURRENT_PURPOSE,
            verify=verify, reason='conversation-read-proof',
        )
        with open_b13_tx(self._uri, write=False, create=False, prefix='conversation') as db:
            _, states, _, _, history_refs, _ = self._history(db)
            current = states.get(expected.identity)
            _require(current is not None and current.reference == expected, 'conversation-read-current')
            _require(
                _frame_consistency_problem(
                    (frame,), (*history_refs, *_access_records((frame,)), lineage_ref),
                    now=now, prefix='conversation',
                ) is None,
                'conversation-read-version-conflict',
            )
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref,
                now: int, verify) -> ConversationReceipt:
        self._check_scope(command)
        _require(owner_ref(expected, CONVERSATION_OWNER) and _ref(reader), 'conversation-recover-input')
        _require(lineage_ref == self._lineage.principal, 'conversation-lineage-mismatch')
        verify_frame(
            frame, expected, 'conversation-history-event', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=RECOVER_PURPOSE,
            verify=verify, reason='conversation-recover-proof',
        )
        with open_b13_tx(self._uri, write=False, create=False, prefix='conversation') as db:
            _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(
                receipt is not None and receipt.command == command and receipt.reference == expected,
                'conversation-recover-missing',
            )
            _require(
                _frame_consistency_problem(
                    (frame,), (*history_refs, *_access_records((frame,)), lineage_ref),
                    now=now, prefix='conversation',
                ) is None,
                'conversation-recover-version-conflict',
            )
            return replace(receipt, historical=True)
