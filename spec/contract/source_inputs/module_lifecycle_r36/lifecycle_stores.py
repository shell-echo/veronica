"""Three independent SQLite authority stores for r36 B08 Module/Skill Lifecycle and Test Admission."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from capability_governance_r36.definitions import (
    CAPABILITY_GOV_OWNER,
    SkillDefinition,
    skill_definition_valid,
)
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


MODULE_LIFECYCLE_OWNER = 'BP02 Module Lifecycle Authority'
SKILL_LIFECYCLE_OWNER = 'BP02 Skill Lifecycle Authority'
TEST_ADMISSION_OWNER = 'BP02 Test Admission Authority'

MODULE_LIFECYCLE_FORMAT = 'r36-bp02-module-lifecycle-store-v1'
SKILL_LIFECYCLE_FORMAT = 'r36-bp02-skill-lifecycle-store-v1'
TEST_ADMISSION_FORMAT = 'r36-bp02-test-admission-store-v1'

MODULE_STATES = frozenset(('registered', 'restricted_test', 'suspended', 'retired'))
MODULE_TRANSITIONS = {
    'registered': frozenset(('restricted_test', 'retired')),
    'restricted_test': frozenset(('suspended', 'retired')),
    'suspended': frozenset(('restricted_test', 'retired')),
    'retired': frozenset(),
}

SKILL_STATES = frozenset(('registered', 'active', 'deprecated', 'retired'))
SKILL_TRANSITIONS = {
    'registered': frozenset(('active', 'retired')),
    'active': frozenset(('deprecated', 'retired')),
    'deprecated': frozenset(('retired',)),
    'retired': frozenset(),
}

TEST_ADMISSION_OUTCOMES = frozenset(('admitted', 'denied', 'unresolved'))


@dataclass(frozen=True)
class LifecycleAuthorityReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    formal_admission_granted: bool = field(default=False, init=False)
    public_extension_target_qualified: bool = field(default=False, init=False)
    kernel_frozen: bool = field(default=False, init=False)
    production_ready: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# State Records & Self-Sealed Validators
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ModuleLifecycleState:
    reference: Ref
    module_identity: str
    package_digest_ref: Ref
    lineage: DataLineage
    state: str
    reason: str
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class SkillLifecycleState:
    reference: Ref
    skill_identity: str
    skill_definition_ref: Ref
    module_ref: Ref
    lineage: DataLineage
    state: str
    reason: str
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class MinimumTestAdmissionDecision:
    reference: Ref
    decision_identity: str
    module_ref: Ref
    witness_evidence_ref: Ref
    lineage: DataLineage
    outcome: str
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def module_lifecycle_valid(record) -> bool:
    if type(record) is not ModuleLifecycleState or not owner_ref(record.reference, MODULE_LIFECYCLE_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.state == 'registered')
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, MODULE_LIFECYCLE_OWNER)
            and record.previous_ref.identity == record.module_identity
        )
    )
    return (
        _token(record.module_identity)
        and record.reference.identity == record.module_identity
        and _ref(record.package_digest_ref)
        and lineage_valid(record.lineage)
        and type(record.state) is str and record.state in MODULE_STATES
        and _token(record.reason)
        and rev_ok
        and owner_ref(record.source_command_ref, MODULE_LIFECYCLE_OWNER)
        and record.reference.digest == content_digest(record, MODULE_LIFECYCLE_FORMAT)
    )


def skill_lifecycle_valid(record) -> bool:
    if type(record) is not SkillLifecycleState or not owner_ref(record.reference, SKILL_LIFECYCLE_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.state == 'registered')
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, SKILL_LIFECYCLE_OWNER)
            and record.previous_ref.identity == record.skill_identity
        )
    )
    return (
        _token(record.skill_identity)
        and record.reference.identity == record.skill_identity
        and owner_ref(record.skill_definition_ref, CAPABILITY_GOV_OWNER)
        and owner_ref(record.module_ref, MODULE_LIFECYCLE_OWNER)
        and lineage_valid(record.lineage)
        and type(record.state) is str and record.state in SKILL_STATES
        and _token(record.reason)
        and rev_ok
        and owner_ref(record.source_command_ref, SKILL_LIFECYCLE_OWNER)
        and record.reference.digest == content_digest(record, SKILL_LIFECYCLE_FORMAT)
    )


def test_admission_valid(record) -> bool:
    if type(record) is not MinimumTestAdmissionDecision or not owner_ref(record.reference, TEST_ADMISSION_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, TEST_ADMISSION_OWNER)
            and record.previous_ref.identity == record.decision_identity
            and record.revoked is True
        )
    )
    return (
        _token(record.decision_identity)
        and record.reference.identity == record.decision_identity
        and owner_ref(record.module_ref, MODULE_LIFECYCLE_OWNER)
        and _ref(record.witness_evidence_ref)
        and record.witness_evidence_ref.owner != TEST_ADMISSION_OWNER
        and lineage_valid(record.lineage)
        and type(record.outcome) is str and record.outcome in TEST_ADMISSION_OUTCOMES
        and type(record.valid_from) is int and type(record.expires_at) is int
        and 0 <= record.valid_from < record.expires_at
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and rev_ok
        and owner_ref(record.source_command_ref, TEST_ADMISSION_OWNER)
        and record.reference.digest == content_digest(record, TEST_ADMISSION_FORMAT)
    )


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RegisterModuleCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    module_identity: str
    package_digest_ref: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class TransitionModuleCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    module_identity: str
    target_state: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class RegisterSkillLifecycleCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    skill_identity: str
    skill_definition_ref: Ref
    module_ref: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class TransitionSkillLifecycleCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    skill_identity: str
    module_ref: Ref
    target_state: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class IssueTestAdmissionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    module_ref: Ref
    witness_evidence_ref: Ref
    outcome: str
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeTestAdmissionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


# ---------------------------------------------------------------------------
# Shared Base Store for Independent B08 Authorities
# ---------------------------------------------------------------------------


class _BaseB08Store:
    OWNER: str = ''
    FORMAT: str = ''
    PREFIX: str = ''
    AUTH_CLASS: str = ''
    READ_PURPOSE: str = ''
    RECOVER_PURPOSE: str = ''
    TARGET_KIND: str = ''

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
        raise NotImplementedError

    def _decode_event(self, raw: bytes):
        raise NotImplementedError

    def _apply_step(self, command, authorization: Ref, raw: bytes, records: dict, claimed_identities: set, last_issued_at):
        raise NotImplementedError

    def _external_input_refs(self, command, authorization: Ref):
        raise NotImplementedError

    def _output_identities(self, command, receipt: LifecycleAuthorityReceipt) -> set:
        raise NotImplementedError

    def _encode_event(self, command, authorization: Ref) -> bytes:
        return canonical_json({
            'format': self.FORMAT,
            'kind': type(command).__name__,
            'command': asdict(command),
            'authorization': asdict(authorization),
        })

    def _check_scope(self, command):
        _require(
            self._command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            self.PREFIX + '-command-scope',
        )

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, entity, claimed_identities: set):
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': self.TARGET_KIND,
            'entity': asdict(entity.reference),
            'formal_admission_granted': False,
            'public_extension_target_qualified': False,
            'kernel_frozen': False,
            'production_ready': False,
            'billing_settled': False,
        })
        return LifecycleAuthorityReceipt(
            event_ref, kind, command, authorization, self.TARGET_KIND, entity, publication, False,
        )

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        records, receipts, claimed_identities = {}, {}, set()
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
            head = self._apply_step(command, authorization, raw, records, claimed_identities, last_issued_at)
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
        return head, records, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify,
                extra_frames=(), extra_records=()):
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
        frames = (auth_frame, *extra_frames)
        with open_b13_tx(self._uri, write=True, prefix=self.PREFIX) as db:
            _, records, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    self.PREFIX + '-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref, *extra_records),
                    now=now, prefix=self.PREFIX,
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, self.PREFIX + '-history-count')
            raw = self._encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, self.PREFIX + '-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, records, claimed_identities, last_issued_at)
            outputs = self._output_identities(command, receipt)
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames), *extra_records,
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
            stored, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, self.PREFIX + '-commit-integrity')
            return receipt

    def _validate_current_read(self, current, now: int):
        pass

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-' + self.TARGET_KIND, self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, records, _, _, _, history_refs, _ = self._history(db)
            current = records.get(expected.identity)
            _require(current is not None and current.reference == expected, self.PREFIX + '-read-current')
            self._validate_current_read(current, now)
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
            _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     self.PREFIX + '-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix=self.PREFIX + '-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)


# ---------------------------------------------------------------------------
# 1. BP02 Module Lifecycle Authority Store
# ---------------------------------------------------------------------------


class ModuleLifecycleStore(_BaseB08Store):
    OWNER = MODULE_LIFECYCLE_OWNER
    FORMAT = MODULE_LIFECYCLE_FORMAT
    PREFIX = 'modlc'
    AUTH_CLASS = 'module-lifecycle-authorization'
    READ_PURPOSE = 'module-lifecycle-current-read'
    RECOVER_PURPOSE = 'module-lifecycle-history-read'
    TARGET_KIND = 'module'

    def _command_valid(self, command) -> bool:
        if type(command) not in (RegisterModuleCommand, TransitionModuleCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.module_identity)
            and command.reference.identity != command.module_identity
            and _token(command.reason) and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is RegisterModuleCommand:
            ok = _ref(command.package_digest_ref)
        else:
            ok = (
                type(command.target_state) is str and command.target_state in MODULE_STATES
                and command.target_state != 'registered'
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.module_identity
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'modlc-record-content')
        _require(doc['format'] == self.FORMAT, 'modlc-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'RegisterModuleCommand':
            cmd['package_digest_ref'] = decode_ref(cmd['package_digest_ref'])
            command = RegisterModuleCommand(**cmd)
        elif kind == 'TransitionModuleCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = TransitionModuleCommand(**cmd)
        else:
            raise ValueError('modlc-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, records, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'modlc-time-regression')
        _require(command.reference.identity not in claimed_identities, 'modlc-identity-claimed')
        if type(command) is RegisterModuleCommand:
            _require(
                command.module_identity not in records and command.module_identity not in claimed_identities,
                'modlc-identity-claimed',
            )
            entity = seal_record(ModuleLifecycleState(
                reference=Ref(self.OWNER, command.module_identity, '1', 'sha256:' + ('0' * 64)),
                module_identity=command.module_identity,
                package_digest_ref=command.package_digest_ref,
                lineage=command.lineage,
                state='registered',
                reason=command.reason,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            records[entity.module_identity] = entity
            claimed_identities.update((command.reference.identity, entity.module_identity))
            return self._make_receipt(command, authorization, raw, 'module-registered', entity, claimed_identities)
        existing = records.get(command.module_identity)
        _require(existing is not None, 'modlc-unknown-module')
        _require(existing.reference == command.expected_previous, 'modlc-stale-head')
        _require(command.target_state in MODULE_TRANSITIONS[existing.state], 'modlc-invalid-transition')
        entity = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.module_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            state=command.target_state,
            reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        records[entity.module_identity] = entity
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'module-transitioned', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization]
        if type(command) is RegisterModuleCommand:
            refs.append(command.package_digest_ref)
        return refs

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is RegisterModuleCommand:
            outputs.add(command.module_identity)
        return outputs

    def register_module(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RegisterModuleCommand and type(selected) is RegisterModuleCommand,
                 'modlc-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='module-register', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def transition_module(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is TransitionModuleCommand and type(selected) is TransitionModuleCommand,
                 'modlc-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='module-transition', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 2. BP02 Skill Lifecycle Authority Store
# ---------------------------------------------------------------------------


class SkillLifecycleStore(_BaseB08Store):
    OWNER = SKILL_LIFECYCLE_OWNER
    FORMAT = SKILL_LIFECYCLE_FORMAT
    PREFIX = 'skilllc'
    AUTH_CLASS = 'skill-lifecycle-authorization'
    READ_PURPOSE = 'skill-lifecycle-current-read'
    RECOVER_PURPOSE = 'skill-lifecycle-history-read'
    TARGET_KIND = 'skill'

    def _command_valid(self, command) -> bool:
        if type(command) not in (RegisterSkillLifecycleCommand, TransitionSkillLifecycleCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.skill_identity)
            and command.reference.identity != command.skill_identity
            and owner_ref(command.module_ref, MODULE_LIFECYCLE_OWNER)
            and _token(command.reason) and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is RegisterSkillLifecycleCommand:
            ok = owner_ref(command.skill_definition_ref, CAPABILITY_GOV_OWNER)
        else:
            ok = (
                type(command.target_state) is str and command.target_state in SKILL_STATES
                and command.target_state != 'registered'
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.skill_identity
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'skilllc-record-content')
        _require(doc['format'] == self.FORMAT, 'skilllc-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        cmd['module_ref'] = decode_ref(cmd['module_ref'])
        if kind == 'RegisterSkillLifecycleCommand':
            cmd['skill_definition_ref'] = decode_ref(cmd['skill_definition_ref'])
            command = RegisterSkillLifecycleCommand(**cmd)
        elif kind == 'TransitionSkillLifecycleCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = TransitionSkillLifecycleCommand(**cmd)
        else:
            raise ValueError('skilllc-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, records, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'skilllc-time-regression')
        _require(command.reference.identity not in claimed_identities, 'skilllc-identity-claimed')
        if type(command) is RegisterSkillLifecycleCommand:
            _require(
                command.skill_identity not in records and command.skill_identity not in claimed_identities,
                'skilllc-identity-claimed',
            )
            entity = seal_record(SkillLifecycleState(
                reference=Ref(self.OWNER, command.skill_identity, '1', 'sha256:' + ('0' * 64)),
                skill_identity=command.skill_identity,
                skill_definition_ref=command.skill_definition_ref,
                module_ref=command.module_ref,
                lineage=command.lineage,
                state='registered',
                reason=command.reason,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            records[entity.skill_identity] = entity
            claimed_identities.update((command.reference.identity, entity.skill_identity))
            return self._make_receipt(command, authorization, raw, 'skill-lifecycle-registered', entity, claimed_identities)
        existing = records.get(command.skill_identity)
        _require(existing is not None, 'skilllc-unknown-skill')
        _require(existing.reference == command.expected_previous, 'skilllc-stale-head')
        _require(existing.module_ref.identity == command.module_ref.identity, 'skilllc-module-mismatch')
        _require(command.target_state in SKILL_TRANSITIONS[existing.state], 'skilllc-invalid-transition')
        entity = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.skill_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            module_ref=command.module_ref,
            state=command.target_state,
            reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        records[entity.skill_identity] = entity
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'skill-lifecycle-transitioned', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization, command.module_ref]
        if type(command) is RegisterSkillLifecycleCommand:
            refs.append(command.skill_definition_ref)
        return refs

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is RegisterSkillLifecycleCommand:
            outputs.add(command.skill_identity)
        return outputs

    def register_skill(
        self,
        *,
        selected,
        observed,
        skill_definition: SkillDefinition,
        skill_def_authority: Ref,
        skill_def_frame,
        module_state: ModuleLifecycleState,
        module_authority: Ref,
        module_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is RegisterSkillLifecycleCommand and type(selected) is RegisterSkillLifecycleCommand,
                 'skilllc-command-selection')
        _require(
            skill_definition_valid(skill_definition)
            and owner_ref(skill_def_authority, CAPABILITY_GOV_OWNER)
            and skill_definition.reference == observed.skill_definition_ref
            and skill_definition.lineage == self._lineage,
            'skilllc-skill-def-input',
        )
        _require(
            module_lifecycle_valid(module_state)
            and owner_ref(module_authority, MODULE_LIFECYCLE_OWNER)
            and module_state.reference == observed.module_ref
            and module_state.lineage == self._lineage
            and module_state.state != 'retired',
            'skilllc-module-input',
        )
        verify_frame(
            skill_def_frame, skill_definition.reference, 'capgov-current-skill', skill_def_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='skill-lifecycle-register',
            verify=verify, reason='skilllc-skill-def-proof',
        )
        verify_frame(
            module_frame, module_state.reference, 'modlc-current-module', module_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='skill-lifecycle-register',
            verify=verify, reason='skilllc-module-proof',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='skill-lifecycle-register', lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(skill_def_frame, module_frame), extra_records=(skill_definition, module_state),
        )

    def transition_skill(
        self,
        *,
        selected,
        observed,
        module_state: ModuleLifecycleState,
        module_authority: Ref,
        module_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is TransitionSkillLifecycleCommand and type(selected) is TransitionSkillLifecycleCommand,
                 'skilllc-command-selection')
        _require(
            module_lifecycle_valid(module_state)
            and owner_ref(module_authority, MODULE_LIFECYCLE_OWNER)
            and module_state.reference == observed.module_ref
            and module_state.lineage == self._lineage,
            'skilllc-module-input',
        )
        verify_frame(
            module_frame, module_state.reference, 'modlc-current-module', module_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='skill-lifecycle-transition',
            verify=verify, reason='skilllc-module-proof',
        )
        if observed.target_state == 'active':
            _require(module_state.state == 'restricted_test', 'skilllc-module-not-test-active')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='skill-lifecycle-transition', lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(module_frame,), extra_records=(module_state,),
        )


# ---------------------------------------------------------------------------
# 3. BP02 Test Admission Authority Store (test_qualification_v1)
# ---------------------------------------------------------------------------


class TestAdmissionQualificationStore(_BaseB08Store):
    OWNER = TEST_ADMISSION_OWNER
    FORMAT = TEST_ADMISSION_FORMAT
    PREFIX = 'testadm'
    AUTH_CLASS = 'test-admission-authorization'
    READ_PURPOSE = 'test-admission-current-read'
    RECOVER_PURPOSE = 'test-admission-history-read'
    TARGET_KIND = 'decision'

    def _command_valid(self, command) -> bool:
        if type(command) not in (IssueTestAdmissionCommand, RevokeTestAdmissionCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.decision_identity)
            and command.reference.identity != command.decision_identity
            and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is IssueTestAdmissionCommand:
            ok = (
                owner_ref(command.module_ref, MODULE_LIFECYCLE_OWNER)
                and _ref(command.witness_evidence_ref)
                and command.witness_evidence_ref.owner != self.OWNER
                and type(command.outcome) is str and command.outcome in TEST_ADMISSION_OUTCOMES
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        else:
            ok = (
                _token(command.reason)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.decision_identity
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'testadm-record-content')
        _require(doc['format'] == self.FORMAT, 'testadm-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'IssueTestAdmissionCommand':
            cmd['module_ref'] = decode_ref(cmd['module_ref'])
            cmd['witness_evidence_ref'] = decode_ref(cmd['witness_evidence_ref'])
            command = IssueTestAdmissionCommand(**cmd)
        elif kind == 'RevokeTestAdmissionCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = RevokeTestAdmissionCommand(**cmd)
        else:
            raise ValueError('testadm-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, records, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'testadm-time-regression')
        _require(command.reference.identity not in claimed_identities, 'testadm-identity-claimed')
        if type(command) is IssueTestAdmissionCommand:
            _require(
                command.decision_identity not in records and command.decision_identity not in claimed_identities,
                'testadm-identity-claimed',
            )
            entity = seal_record(MinimumTestAdmissionDecision(
                reference=Ref(self.OWNER, command.decision_identity, '1', 'sha256:' + ('0' * 64)),
                decision_identity=command.decision_identity,
                module_ref=command.module_ref,
                witness_evidence_ref=command.witness_evidence_ref,
                lineage=command.lineage,
                outcome=command.outcome,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            records[entity.decision_identity] = entity
            claimed_identities.update((command.reference.identity, entity.decision_identity))
            return self._make_receipt(command, authorization, raw, 'test-admission-issued', entity, claimed_identities)
        existing = records.get(command.decision_identity)
        _require(existing is not None, 'testadm-unknown-decision')
        _require(existing.reference == command.expected_previous, 'testadm-stale-head')
        _require(not existing.revoked, 'testadm-already-revoked')
        entity = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.decision_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        records[entity.decision_identity] = entity
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'test-admission-revoked', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization]
        if type(command) is IssueTestAdmissionCommand:
            refs.extend((command.module_ref, command.witness_evidence_ref))
        return refs

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is IssueTestAdmissionCommand:
            outputs.add(command.decision_identity)
        return outputs

    def _validate_current_read(self, current, now):
        _require(not current.revoked, 'testadm-read-revoked')
        _require(current.outcome == 'admitted', 'testadm-read-not-admitted')
        _require(window_active(current.valid_from, current.expires_at, now), 'testadm-read-window-inactive')

    def issue_decision(
        self,
        *,
        selected,
        observed,
        module_state: ModuleLifecycleState,
        module_authority: Ref,
        module_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is IssueTestAdmissionCommand and type(selected) is IssueTestAdmissionCommand,
                 'testadm-command-selection')
        _require(
            module_lifecycle_valid(module_state)
            and owner_ref(module_authority, MODULE_LIFECYCLE_OWNER)
            and module_state.reference == observed.module_ref
            and module_state.lineage == self._lineage,
            'testadm-module-input',
        )
        verify_frame(
            module_frame, module_state.reference, 'modlc-current-module', module_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='test-admission-issue',
            verify=verify, reason='testadm-module-proof',
        )
        if observed.outcome == 'admitted':
            _require(module_state.state == 'restricted_test', 'testadm-module-not-test-eligible')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='test-admission-issue', lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(module_frame,), extra_records=(module_state,),
        )

    def revoke_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeTestAdmissionCommand and type(selected) is RevokeTestAdmissionCommand,
                 'testadm-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='test-admission-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )
