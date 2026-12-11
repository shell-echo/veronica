"""BP03-local OAD disposition SQLite authority store (register / restrict / supersede)."""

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


OAD_DISPOSITION_OWNER = BP03_AUTH_OWNER
OAD_DISPOSITION_FORMAT = 'r36-bp03-oad-local-disposition-store-v1'
OAD_DISPOSITION_STATES = frozenset(('active', 'restricted', 'superseded'))


def _sha256_token(value) -> bool:
    return (
        type(value) is str
        and value.startswith('sha256:')
        and len(value) == 71
        and all(ch in '0123456789abcdef' for ch in value[7:])
    )


@dataclass(frozen=True)
class OadDispositionReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    oad_issued: bool = field(default=False, init=False)
    operation_authorized: bool = field(default=False, init=False)
    caller_authenticated: bool = field(default=False, init=False)
    audit_appended: bool = field(default=False, init=False)
    outbox_delivered: bool = field(default=False, init=False)


@dataclass(frozen=True)
class OadDispositionRecord:
    reference: Ref
    disposition_identity: str
    context_digest: str
    oad_ref: Ref
    state: str
    restriction_reason: Optional[str]
    successor_oad_ref: Optional[Ref]
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def oad_disposition_valid(record) -> bool:
    if type(record) is not OadDispositionRecord or not owner_ref(record.reference, OAD_DISPOSITION_OWNER):
        return False
    if record.state == 'active':
        rev_ok = (
            record.reference.revision == '1'
            and record.previous_ref is None
            and record.restriction_reason is None
            and record.successor_oad_ref is None
        )
    elif record.state == 'restricted':
        rev_ok = (
            record.reference.revision == '2'
            and owner_ref(record.previous_ref, OAD_DISPOSITION_OWNER)
            and record.previous_ref.identity == record.disposition_identity
            and _token(record.restriction_reason)
            and record.successor_oad_ref is None
        )
    elif record.state == 'superseded':
        rev_ok = (
            record.reference.revision == '2'
            and owner_ref(record.previous_ref, OAD_DISPOSITION_OWNER)
            and record.previous_ref.identity == record.disposition_identity
            and record.restriction_reason is None
            and owner_ref(record.successor_oad_ref, OAD_DISPOSITION_OWNER)
            and record.successor_oad_ref.identity != record.oad_ref.identity
        )
    else:
        return False
    return (
        rev_ok
        and record.reference.identity == record.disposition_identity
        and _token(record.disposition_identity)
        and _sha256_token(record.context_digest)
        and owner_ref(record.oad_ref, OAD_DISPOSITION_OWNER)
        and record.oad_ref.identity != record.disposition_identity
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, OAD_DISPOSITION_FORMAT)
    )


@dataclass(frozen=True)
class RegisterOadDispositionCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    disposition_identity: str
    context_digest: str
    oad_ref: Ref
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class RestrictOadDispositionCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    disposition_identity: str
    expected_previous: Ref
    reason: str
    issued_at: int


@dataclass(frozen=True)
class SupersedeOadDispositionCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    disposition_identity: str
    expected_previous: Ref
    successor_oad_ref: Ref
    issued_at: int


class OadLocalDispositionStore:
    OWNER = OAD_DISPOSITION_OWNER
    FORMAT = OAD_DISPOSITION_FORMAT
    PREFIX = 'oad-local-disposition'
    AUTH_CLASS = 'bp03-oad-local-disposition-authorization'
    READ_PURPOSE = 'bp03-oad-local-disposition-current-read'
    RECOVER_PURPOSE = 'bp03-oad-local-disposition-recover'
    ALLOWED_TARGET_KINDS = frozenset(('disposition',))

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
        if type(command) is RegisterOadDispositionCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.disposition_identity)
                and _sha256_token(command.context_digest)
                and owner_ref(command.oad_ref, self.OWNER)
                and command.oad_ref.identity != command.disposition_identity
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is RestrictOadDispositionCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.disposition_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.disposition_identity
                and _token(command.reason)
                and _tick(command.issued_at)
            )
        if type(command) is SupersedeOadDispositionCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.disposition_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.disposition_identity
                and owner_ref(command.successor_oad_ref, self.OWNER)
                and command.successor_oad_ref.identity != command.disposition_identity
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
        if kind == 'RegisterOadDispositionCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'disposition_identity', 'context_digest', 'oad_ref',
                    'valid_from', 'expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RegisterOadDispositionCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['disposition_identity'],
                cmd['context_digest'],
                decode_ref(cmd['oad_ref']),
                cmd['valid_from'],
                cmd['expires_at'],
                cmd['issued_at'],
            ), authorization
        if kind == 'RestrictOadDispositionCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'disposition_identity', 'expected_previous', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RestrictOadDispositionCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['disposition_identity'],
                decode_ref(cmd['expected_previous']),
                cmd['reason'],
                cmd['issued_at'],
            ), authorization
        if kind == 'SupersedeOadDispositionCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'disposition_identity', 'expected_previous', 'successor_oad_ref', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return SupersedeOadDispositionCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['disposition_identity'],
                decode_ref(cmd['expected_previous']),
                decode_ref(cmd['successor_oad_ref']),
                cmd['issued_at'],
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
        if type(command) is RegisterOadDispositionCommand:
            return (command.reference, command.oad_ref, authorization)
        if type(command) is SupersedeOadDispositionCommand:
            return (command.reference, command.successor_oad_ref, authorization)
        return (command.reference, authorization)

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, entity,
                      claimed_identities: set) -> OadDispositionReceipt:
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': 'disposition',
            'entity': asdict(entity.reference),
            'oad_issued': False,
            'operation_authorized': False,
            'caller_authenticated': False,
            'audit_appended': False,
            'outbox_delivered': False,
        })
        return OadDispositionReceipt(
            event_ref, kind, command, authorization, 'disposition', entity, publication, False
        )

    def _apply_step(
        self, command, authorization: Ref, raw: bytes,
        state: dict, oad_to_disp: dict, claimed_successors: set,
        claimed_identities: set, last_issued_at,
    ):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['disposition']
        if type(command) is RegisterOadDispositionCommand:
            _require(command.disposition_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.disposition_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            _require(command.oad_ref.identity not in oad_to_disp, self.PREFIX + '-oad-already-registered')
            draft = OadDispositionRecord(
                reference=Ref(self.OWNER, command.disposition_identity, '1', 'sha256:' + ('0' * 64)),
                disposition_identity=command.disposition_identity,
                context_digest=command.context_digest,
                oad_ref=command.oad_ref,
                state='active',
                restriction_reason=None,
                successor_oad_ref=None,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(oad_disposition_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.disposition_identity)
            bucket[command.disposition_identity] = record
            oad_to_disp[command.oad_ref.identity] = command.disposition_identity
            return self._make_receipt(command, authorization, raw, 'register_oad_disposition', record, claimed_identities)
        prev = bucket.get(command.disposition_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')
        _require(prev.state == 'active', self.PREFIX + '-not-active')
        if type(command) is RestrictOadDispositionCommand:
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.disposition_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                state='restricted',
                restriction_reason=command.reason,
                successor_oad_ref=None,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(oad_disposition_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.disposition_identity] = record
            return self._make_receipt(command, authorization, raw, 'restrict_oad_disposition', record, claimed_identities)
        # SupersedeOadDispositionCommand: reject self-supersede, competing successor, or cycle into already superseded/restricted.
        _require(command.successor_oad_ref.identity != prev.oad_ref.identity, self.PREFIX + '-self-supersede')
        _require(command.successor_oad_ref.identity not in claimed_successors, self.PREFIX + '-competing-successor')
        succ_disp_id = oad_to_disp.get(command.successor_oad_ref.identity)
        if succ_disp_id is not None:
            succ_rec = bucket[succ_disp_id]
            _require(succ_rec.state == 'active', self.PREFIX + '-successor-not-active')
            _require(succ_rec.oad_ref == command.successor_oad_ref, self.PREFIX + '-successor-ref-mismatch')
            _require(
                window_active(succ_rec.valid_from, succ_rec.expires_at, command.issued_at),
                self.PREFIX + '-successor-expired',
            )
        _require(window_active(prev.valid_from, prev.expires_at, command.issued_at), self.PREFIX + '-expired')
        draft = replace(
            prev,
            reference=Ref(self.OWNER, prev.disposition_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            state='superseded',
            restriction_reason=None,
            successor_oad_ref=command.successor_oad_ref,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, self.FORMAT)
        _require(oad_disposition_valid(record), self.PREFIX + '-record-invalid')
        claimed_successors.add(command.successor_oad_ref.identity)
        bucket[command.disposition_identity] = record
        return self._make_receipt(command, authorization, raw, 'supersede_oad_disposition', record, claimed_identities)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        state = {'disposition': {}}
        oad_to_disp, claimed_successors = {}, set()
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
                command, authorization, raw, state, oad_to_disp, claimed_successors, claimed_identities, last_issued_at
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
        return head, state, oad_to_disp, claimed_successors, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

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
            (_, state, oad_to_disp, claimed_successors, receipts,
             claimed_identities, history_inputs, history_refs, last_issued_at) = self._history(db)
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
                command, authorization.reference, raw, state, oad_to_disp,
                claimed_successors, claimed_identities, last_issued_at,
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

    def register(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is RegisterOadDispositionCommand and type(observed) is RegisterOadDispositionCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-oad-local-disposition-register', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def restrict(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is RestrictOadDispositionCommand and type(observed) is RestrictOadDispositionCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-oad-local-disposition-restrict', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def supersede(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is SupersedeOadDispositionCommand and type(observed) is SupersedeOadDispositionCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-oad-local-disposition-supersede', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-disposition', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, state, _, _, _, _, _, history_refs, _ = self._history(db)
            current = state['disposition'].get(expected.identity)
            _require(current is not None and current.reference == expected, self.PREFIX + '-read-current')
            _require(current.state == 'active', self.PREFIX + '-not-active')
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
