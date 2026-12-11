"""Five independent SQLite authority stores for r36 B07 capability governance."""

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
    token_tuple_valid,
    verify_frame,
    window_active,
)
from evidence_trust_r36.model import Ref, _ref, _token, _window
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from capability_governance_r36.definitions import (
    CAPABILITY_GOV_FORMAT,
    CAPABILITY_GOV_OWNER,
    CAPABILITY_OP_FORMAT,
    CAPABILITY_OP_OWNER,
    COMPLETION_OUTCOMES,
    OFFERING_FORMAT,
    OFFERING_OWNER,
    SELECTION_FORMAT,
    SELECTION_OUTCOMES,
    SELECTION_OWNER,
    TRANSFORMATION_FORMAT,
    TRANSFORMATION_OWNER,
    CapabilityCompletionRecord,
    CapabilityDefinition,
    OfferingDeclaration,
    SelectionDecision,
    SkillDefinition,
    TransformationDefinition,
    canonical_ref_tuple,
    capability_definition_valid,
    choose_deterministic_offering,
    offering_declaration_valid,
    selection_decision_valid,
    verify_selection_consumption,
)


@dataclass(frozen=True)
class AuthorityReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    public_extension_activated: bool = field(default=False, init=False)
    lifecycle_mutated: bool = field(default=False, init=False)
    artifact_mutated: bool = field(default=False, init=False)
    provider_invoked: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RegisterCapabilityCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    capability_identity: str
    operations: tuple
    discoverable: bool
    resolvable: bool
    request: str
    issued_at: int


@dataclass(frozen=True)
class RegisterSkillCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    skill_identity: str
    capability_ref: Ref
    declared_operations: tuple
    request: str
    issued_at: int


@dataclass(frozen=True)
class RegisterTransformationCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    transformation_identity: str
    input_schema_ref: Ref
    output_schema_ref: Ref
    deterministic: bool
    request: str
    issued_at: int


@dataclass(frozen=True)
class RegisterOfferingCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    offering_identity: str
    capability_ref: Ref
    provider_binding_ref: Ref
    priority: int
    valid_from: int
    expires_at: int
    active: bool
    request: str
    issued_at: int


@dataclass(frozen=True)
class IssueSelectionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    capability_ref: Ref
    selected_offering_ref: Optional[Ref]
    candidate_offering_refs: tuple
    outcome: str
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeSelectionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class RecordCompletionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    completion_identity: str
    selection_ref: Ref
    capability_ref: Ref
    offering_ref: Ref
    operation: str
    has_unknown_effects: bool
    outcome: str
    result_ref: Optional[Ref]
    request: str
    issued_at: int


# ---------------------------------------------------------------------------
# Shared Base Store for Independent B07 Authorities
# ---------------------------------------------------------------------------


class _BaseB07Store:
    OWNER: str = ''
    FORMAT: str = ''
    PREFIX: str = ''
    AUTH_CLASS: str = ''
    READ_PURPOSE: str = ''
    RECOVER_PURPOSE: str = ''
    ALLOWED_TARGET_KINDS: frozenset = frozenset()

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

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict, claimed_identities: set, last_issued_at):
        raise NotImplementedError

    def _external_input_refs(self, command, authorization: Ref):
        raise NotImplementedError

    def _output_identities(self, command, receipt: AuthorityReceipt) -> set:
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

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, target_kind: str, entity,
                      claimed_identities: set) -> AuthorityReceipt:
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': target_kind,
            'entity': asdict(entity.reference),
            'public_extension_activated': False,
            'lifecycle_mutated': False,
            'artifact_mutated': False,
            'provider_invoked': False,
            'billing_settled': False,
        })
        return AuthorityReceipt(event_ref, kind, command, authorization, target_kind, entity, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        state = {kind: {} for kind in self.ALLOWED_TARGET_KINDS}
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
            head = self._apply_step(command, authorization, raw, state, claimed_identities, last_issued_at)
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
        return head, state, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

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
            _, state, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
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
            receipt = self._apply_step(command, authorization.reference, raw, state, claimed_identities, last_issued_at)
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

    def _validate_current_read(self, target_kind: str, current, now: int):
        pass

    def read_current(self, *, target_kind: str, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            type(target_kind) is str and target_kind in self.ALLOWED_TARGET_KINDS
            and owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-' + target_kind, self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, state, _, _, _, history_refs, _ = self._history(db)
            current = state[target_kind].get(expected.identity)
            _require(current is not None and current.reference == expected, self.PREFIX + '-read-current')
            self._validate_current_read(target_kind, current, now)
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix=self.PREFIX + '-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> AuthorityReceipt:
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
# 1. Capability Governance Authority Store (capability_v1 + skill_v1)
# ---------------------------------------------------------------------------


class CapabilityRegistryStore(_BaseB07Store):
    OWNER = CAPABILITY_GOV_OWNER
    FORMAT = CAPABILITY_GOV_FORMAT
    PREFIX = 'capgov'
    AUTH_CLASS = 'capability-governance-authorization'
    READ_PURPOSE = 'capability-governance-current-read'
    RECOVER_PURPOSE = 'capability-governance-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('capability', 'skill'))

    def _command_valid(self, command) -> bool:
        if type(command) not in (RegisterCapabilityCommand, RegisterSkillCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage) and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is RegisterCapabilityCommand:
            ok = (
                _token(command.capability_identity)
                and command.reference.identity != command.capability_identity
                and token_tuple_valid(command.operations, allow_empty=False)
                and type(command.discoverable) is bool and type(command.resolvable) is bool
            )
        else:
            ok = (
                _token(command.skill_identity)
                and command.reference.identity != command.skill_identity
                and owner_ref(command.capability_ref, self.OWNER)
                and token_tuple_valid(command.declared_operations, allow_empty=False)
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'capgov-record-content')
        _require(doc['format'] == self.FORMAT, 'capgov-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'RegisterCapabilityCommand':
            cmd['operations'] = tuple(cmd['operations'])
            command = RegisterCapabilityCommand(**cmd)
        elif kind == 'RegisterSkillCommand':
            cmd['capability_ref'] = decode_ref(cmd['capability_ref'])
            cmd['declared_operations'] = tuple(cmd['declared_operations'])
            command = RegisterSkillCommand(**cmd)
        else:
            raise ValueError('capgov-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'capgov-time-regression')
        _require(command.reference.identity not in claimed_identities, 'capgov-identity-claimed')
        if type(command) is RegisterCapabilityCommand:
            _require(
                command.capability_identity not in state['capability']
                and command.capability_identity not in claimed_identities,
                'capgov-identity-claimed',
            )
            entity = seal_record(CapabilityDefinition(
                reference=Ref(self.OWNER, command.capability_identity, '1', 'sha256:' + ('0' * 64)),
                capability_identity=command.capability_identity,
                scope_ref=command.scope,
                lineage=command.lineage,
                operations=command.operations,
                discoverable=command.discoverable,
                resolvable=command.resolvable,
                source_command_ref=command.reference,
            ), self.FORMAT)
            state['capability'][entity.capability_identity] = entity
            claimed_identities.update((command.reference.identity, entity.capability_identity))
            return self._make_receipt(command, authorization, raw, 'capability-registered', 'capability', entity, claimed_identities)
        cap = state['capability'].get(command.capability_ref.identity)
        _require(cap is not None and cap.reference == command.capability_ref, 'capgov-unknown-capability')
        _require(set(command.declared_operations).issubset(set(cap.operations)), 'capgov-skill-operations-out-of-scope')
        _require(
            command.skill_identity not in state['skill']
            and command.skill_identity not in claimed_identities,
            'capgov-identity-claimed',
        )
        entity = seal_record(SkillDefinition(
            reference=Ref(self.OWNER, command.skill_identity, '1', 'sha256:' + ('0' * 64)),
            skill_identity=command.skill_identity,
            capability_ref=command.capability_ref,
            lineage=command.lineage,
            declared_operations=command.declared_operations,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['skill'][entity.skill_identity] = entity
        claimed_identities.update((command.reference.identity, entity.skill_identity))
        return self._make_receipt(command, authorization, raw, 'skill-registered', 'skill', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        return [command.scope, command.authority, authorization]

    def _output_identities(self, command, receipt):
        ident = command.capability_identity if type(command) is RegisterCapabilityCommand else command.skill_identity
        return {command.reference.identity, receipt.reference.identity, ident}

    def register_capability(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RegisterCapabilityCommand and type(selected) is RegisterCapabilityCommand,
                 'capgov-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='capability-register', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def register_skill(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RegisterSkillCommand and type(selected) is RegisterSkillCommand,
                 'capgov-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='skill-register', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 2. Transformation Semantics Authority Store (transformation_v1)
# ---------------------------------------------------------------------------


class TransformationAuthorityStore(_BaseB07Store):
    OWNER = TRANSFORMATION_OWNER
    FORMAT = TRANSFORMATION_FORMAT
    PREFIX = 'transform'
    AUTH_CLASS = 'transformation-authority-authorization'
    READ_PURPOSE = 'transformation-current-read'
    RECOVER_PURPOSE = 'transformation-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('transformation',))

    def _command_valid(self, command) -> bool:
        if type(command) is not RegisterTransformationCommand:
            return False
        ok = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.transformation_identity)
            and command.reference.identity != command.transformation_identity
            and _ref(command.input_schema_ref) and _ref(command.output_schema_ref)
            and command.input_schema_ref != command.output_schema_ref
            and type(command.deterministic) is bool
            and _token(command.request) and _tick(command.issued_at)
        )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'transform-record-content')
        _require(doc['format'] == self.FORMAT and doc['kind'] == 'RegisterTransformationCommand',
                 'transform-record-content')
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        cmd['input_schema_ref'] = decode_ref(cmd['input_schema_ref'])
        cmd['output_schema_ref'] = decode_ref(cmd['output_schema_ref'])
        return RegisterTransformationCommand(**cmd), decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'transform-time-regression')
        _require(
            command.reference.identity not in claimed_identities
            and command.transformation_identity not in state['transformation']
            and command.transformation_identity not in claimed_identities,
            'transform-identity-claimed',
        )
        entity = seal_record(TransformationDefinition(
            reference=Ref(self.OWNER, command.transformation_identity, '1', 'sha256:' + ('0' * 64)),
            transformation_identity=command.transformation_identity,
            lineage=command.lineage,
            input_schema_ref=command.input_schema_ref,
            output_schema_ref=command.output_schema_ref,
            deterministic=command.deterministic,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['transformation'][entity.transformation_identity] = entity
        claimed_identities.update((command.reference.identity, entity.transformation_identity))
        return self._make_receipt(command, authorization, raw, 'transformation-registered', 'transformation', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        return [command.scope, command.authority, authorization, command.input_schema_ref, command.output_schema_ref]

    def _output_identities(self, command, receipt):
        return {command.reference.identity, receipt.reference.identity, command.transformation_identity}

    def register_transformation(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RegisterTransformationCommand and type(selected) is RegisterTransformationCommand,
                 'transform-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='transformation-register', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 3. Offering Authority Store (offering_selection_v1 supply side)
# ---------------------------------------------------------------------------


class OfferingStore(_BaseB07Store):
    OWNER = OFFERING_OWNER
    FORMAT = OFFERING_FORMAT
    PREFIX = 'offering'
    AUTH_CLASS = 'offering-authority-authorization'
    READ_PURPOSE = 'offering-current-read'
    RECOVER_PURPOSE = 'offering-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('offering',))

    def _command_valid(self, command) -> bool:
        if type(command) is not RegisterOfferingCommand:
            return False
        ok = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.offering_identity)
            and command.reference.identity != command.offering_identity
            and owner_ref(command.capability_ref, CAPABILITY_GOV_OWNER)
            and _ref(command.provider_binding_ref)
            and type(command.priority) is int and 0 <= command.priority <= 10_000
            and window_active(command.valid_from, command.expires_at, command.issued_at)
            and type(command.active) is bool
            and _token(command.request) and _tick(command.issued_at)
        )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'offering-record-content')
        _require(doc['format'] == self.FORMAT and doc['kind'] == 'RegisterOfferingCommand',
                 'offering-record-content')
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        cmd['capability_ref'] = decode_ref(cmd['capability_ref'])
        cmd['provider_binding_ref'] = decode_ref(cmd['provider_binding_ref'])
        return RegisterOfferingCommand(**cmd), decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'offering-time-regression')
        _require(
            command.reference.identity not in claimed_identities
            and command.offering_identity not in state['offering']
            and command.offering_identity not in claimed_identities,
            'offering-identity-claimed',
        )
        entity = seal_record(OfferingDeclaration(
            reference=Ref(self.OWNER, command.offering_identity, '1', 'sha256:' + ('0' * 64)),
            offering_identity=command.offering_identity,
            capability_ref=command.capability_ref,
            provider_binding_ref=command.provider_binding_ref,
            lineage=command.lineage,
            priority=command.priority,
            valid_from=command.valid_from,
            expires_at=command.expires_at,
            active=command.active,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['offering'][entity.offering_identity] = entity
        claimed_identities.update((command.reference.identity, entity.offering_identity))
        return self._make_receipt(command, authorization, raw, 'offering-registered', 'offering', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        return [command.scope, command.authority, authorization, command.capability_ref, command.provider_binding_ref]

    def _output_identities(self, command, receipt):
        return {command.reference.identity, receipt.reference.identity, command.offering_identity}

    def _validate_current_read(self, target_kind, current, now):
        _require(current.active and window_active(current.valid_from, current.expires_at, now),
                 'offering-read-inactive')

    def register_offering(
        self,
        *,
        selected,
        observed,
        capability: CapabilityDefinition,
        capability_authority: Ref,
        capability_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is RegisterOfferingCommand and type(selected) is RegisterOfferingCommand,
                 'offering-command-selection')
        _require(
            capability_definition_valid(capability)
            and owner_ref(capability_authority, CAPABILITY_GOV_OWNER)
            and capability.reference == observed.capability_ref
            and capability.scope_ref == self._scope
            and capability.lineage == self._lineage,
            'offering-capability-input',
        )
        verify_frame(
            capability_frame, capability.reference, 'capgov-current-capability', capability_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='offering-register',
            verify=verify, reason='offering-capability-proof',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='offering-register', lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(capability_frame,), extra_records=(capability,),
        )


# ---------------------------------------------------------------------------
# 4. Selection Authority Store (offering_selection_v1 + selection_consumption_v1)
# ---------------------------------------------------------------------------


class SelectionStore(_BaseB07Store):
    OWNER = SELECTION_OWNER
    FORMAT = SELECTION_FORMAT
    PREFIX = 'selection'
    AUTH_CLASS = 'selection-authority-authorization'
    READ_PURPOSE = 'selection-current-read'
    RECOVER_PURPOSE = 'selection-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('selection',))

    def _command_valid(self, command) -> bool:
        if type(command) not in (IssueSelectionCommand, RevokeSelectionCommand):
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
        if type(command) is IssueSelectionCommand:
            sel_ok = (
                (
                    command.outcome == 'selected'
                    and owner_ref(command.selected_offering_ref, OFFERING_OWNER)
                    and command.selected_offering_ref in command.candidate_offering_refs
                )
                or (command.outcome in ('denied', 'unresolved') and command.selected_offering_ref is None)
            )
            ok = (
                owner_ref(command.capability_ref, CAPABILITY_GOV_OWNER)
                and canonical_ref_tuple(command.candidate_offering_refs, expected_owner=OFFERING_OWNER, allow_empty=True)
                and type(command.outcome) is str and command.outcome in SELECTION_OUTCOMES
                and sel_ok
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
                 'selection-record-content')
        _require(doc['format'] == self.FORMAT, 'selection-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'IssueSelectionCommand':
            cmd['capability_ref'] = decode_ref(cmd['capability_ref'])
            cmd['selected_offering_ref'] = (
                None if cmd['selected_offering_ref'] is None else decode_ref(cmd['selected_offering_ref'])
            )
            cmd['candidate_offering_refs'] = tuple(decode_ref(item) for item in cmd['candidate_offering_refs'])
            command = IssueSelectionCommand(**cmd)
        elif kind == 'RevokeSelectionCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = RevokeSelectionCommand(**cmd)
        else:
            raise ValueError('selection-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'selection-time-regression')
        _require(command.reference.identity not in claimed_identities, 'selection-identity-claimed')
        if type(command) is IssueSelectionCommand:
            _require(
                command.decision_identity not in state['selection']
                and command.decision_identity not in claimed_identities,
                'selection-identity-claimed',
            )
            entity = seal_record(SelectionDecision(
                reference=Ref(self.OWNER, command.decision_identity, '1', 'sha256:' + ('0' * 64)),
                decision_identity=command.decision_identity,
                capability_ref=command.capability_ref,
                selected_offering_ref=command.selected_offering_ref,
                candidate_offering_refs=command.candidate_offering_refs,
                lineage=command.lineage,
                outcome=command.outcome,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            state['selection'][entity.decision_identity] = entity
            claimed_identities.update((command.reference.identity, entity.decision_identity))
            return self._make_receipt(command, authorization, raw, 'selection-issued', 'selection', entity, claimed_identities)
        existing = state['selection'].get(command.decision_identity)
        _require(existing is not None, 'selection-unknown-decision')
        _require(existing.reference == command.expected_previous, 'selection-stale-head')
        _require(not existing.revoked, 'selection-already-revoked')
        entity = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.decision_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['selection'][entity.decision_identity] = entity
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'selection-revoked', 'selection', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization]
        if type(command) is IssueSelectionCommand:
            refs.append(command.capability_ref)
            refs.extend(command.candidate_offering_refs)
        return refs

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is IssueSelectionCommand:
            outputs.add(command.decision_identity)
        return outputs

    def _validate_current_read(self, target_kind, current, now):
        _require(not current.revoked, 'selection-read-revoked')
        _require(current.outcome == 'selected', 'selection-read-not-selected')
        _require(window_active(current.valid_from, current.expires_at, now), 'selection-read-window-inactive')

    def issue_selection(
        self,
        *,
        selected,
        observed,
        capability: CapabilityDefinition,
        capability_authority: Ref,
        capability_frame,
        offerings: tuple,
        offering_authority: Ref,
        offering_frames: tuple,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is IssueSelectionCommand and type(selected) is IssueSelectionCommand,
                 'selection-command-selection')
        _require(
            capability_definition_valid(capability)
            and owner_ref(capability_authority, CAPABILITY_GOV_OWNER)
            and capability.reference == observed.capability_ref
            and capability.scope_ref == self._scope
            and capability.lineage == self._lineage,
            'selection-capability-input',
        )
        verify_frame(
            capability_frame, capability.reference, 'capgov-current-capability', capability_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='selection-issue',
            verify=verify, reason='selection-capability-proof',
        )
        _require(
            type(offerings) is tuple and type(offering_frames) is tuple
            and len(offerings) == len(offering_frames)
            and owner_ref(offering_authority, OFFERING_OWNER),
            'selection-offerings-input',
        )
        for off, oframe in zip(offerings, offering_frames):
            _require(offering_declaration_valid(off), 'selection-offering-invalid')
            _require(
                off.lineage == self._lineage and off.capability_ref == capability.reference,
                'selection-offering-scope-mismatch',
            )
            verify_frame(
                oframe, off.reference, 'offering-current-offering', offering_authority,
                policy=self._authority, subject=self._scope, execution=observed.reference,
                reader=self._authority, lineage=lineage_ref, now=now, purpose='selection-issue',
                verify=verify, reason='selection-offering-proof',
            )
        provided_refs = tuple(sorted((off.reference for off in offerings), key=lambda r: (r.owner, r.identity, r.revision, r.digest)))
        _require(provided_refs == observed.candidate_offering_refs, 'selection-candidates-mismatch')
        winner = choose_deterministic_offering(capability, offerings, lineage=self._lineage, now=now)
        if observed.outcome == 'selected':
            _require(winner is not None and observed.selected_offering_ref == winner.reference,
                     'selection-nondeterministic-winner')
            _require(
                observed.valid_from >= winner.valid_from
                and observed.expires_at <= winner.expires_at
                and window_active(observed.valid_from, observed.expires_at, now),
                'selection-window-widened',
            )
        else:
            _require(winner is None, 'selection-unexpected-denial')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='selection-issue', lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(capability_frame, *offering_frames), extra_records=(capability, *offerings),
        )

    def revoke_selection(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeSelectionCommand and type(selected) is RevokeSelectionCommand,
                 'selection-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='selection-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 5. Capability Operation Authority Store (capability_completion_v1)
# ---------------------------------------------------------------------------


class CapabilityOperationStore(_BaseB07Store):
    OWNER = CAPABILITY_OP_OWNER
    FORMAT = CAPABILITY_OP_FORMAT
    PREFIX = 'capop'
    AUTH_CLASS = 'capability-operation-authorization'
    READ_PURPOSE = 'capability-operation-current-read'
    RECOVER_PURPOSE = 'capability-operation-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('completion',))

    def _command_valid(self, command) -> bool:
        if type(command) is not RecordCompletionCommand:
            return False
        ok = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.completion_identity)
            and command.reference.identity != command.completion_identity
            and owner_ref(command.selection_ref, SELECTION_OWNER)
            and owner_ref(command.capability_ref, CAPABILITY_GOV_OWNER)
            and owner_ref(command.offering_ref, OFFERING_OWNER)
            and _token(command.operation)
            and type(command.has_unknown_effects) is bool
            and type(command.outcome) is str and command.outcome in COMPLETION_OUTCOMES
            and (not command.has_unknown_effects or command.outcome == 'unresolved')
            and (command.result_ref is None or _ref(command.result_ref))
            and _token(command.request) and _tick(command.issued_at)
        )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'capop-record-content')
        _require(doc['format'] == self.FORMAT and doc['kind'] == 'RecordCompletionCommand',
                 'capop-record-content')
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        cmd['selection_ref'] = decode_ref(cmd['selection_ref'])
        cmd['capability_ref'] = decode_ref(cmd['capability_ref'])
        cmd['offering_ref'] = decode_ref(cmd['offering_ref'])
        cmd['result_ref'] = None if cmd['result_ref'] is None else decode_ref(cmd['result_ref'])
        return RecordCompletionCommand(**cmd), decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'capop-time-regression')
        _require(
            command.reference.identity not in claimed_identities
            and command.completion_identity not in state['completion']
            and command.completion_identity not in claimed_identities,
            'capop-identity-claimed',
        )
        entity = seal_record(CapabilityCompletionRecord(
            reference=Ref(self.OWNER, command.completion_identity, '1', 'sha256:' + ('0' * 64)),
            completion_identity=command.completion_identity,
            selection_ref=command.selection_ref,
            capability_ref=command.capability_ref,
            offering_ref=command.offering_ref,
            operation=command.operation,
            lineage=command.lineage,
            has_unknown_effects=command.has_unknown_effects,
            outcome=command.outcome,
            result_ref=command.result_ref,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['completion'][entity.completion_identity] = entity
        claimed_identities.update((command.reference.identity, entity.completion_identity))
        return self._make_receipt(command, authorization, raw, 'capability-completion-recorded', 'completion', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization, command.selection_ref, command.capability_ref, command.offering_ref]
        if command.result_ref is not None:
            refs.append(command.result_ref)
        return refs

    def _output_identities(self, command, receipt):
        return {command.reference.identity, receipt.reference.identity, command.completion_identity}

    def record_completion(
        self,
        *,
        selected,
        observed,
        capability: CapabilityDefinition,
        capability_authority: Ref,
        capability_frame,
        selection: SelectionDecision,
        selection_authority: Ref,
        selection_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is RecordCompletionCommand and type(selected) is RecordCompletionCommand,
                 'capop-command-selection')
        _require(
            capability_definition_valid(capability)
            and owner_ref(capability_authority, CAPABILITY_GOV_OWNER)
            and capability.reference == observed.capability_ref
            and capability.scope_ref == self._scope
            and capability.lineage == self._lineage,
            'capop-capability-input',
        )
        _require(observed.operation in capability.operations, 'capop-operation-not-declared')
        verify_frame(
            capability_frame, capability.reference, 'capgov-current-capability', capability_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='capability-completion-record',
            verify=verify, reason='capop-capability-proof',
        )
        _require(owner_ref(selection_authority, SELECTION_OWNER), 'capop-selection-authority')
        verify_selection_consumption(
            selection,
            expected_capability=observed.capability_ref,
            expected_offering=observed.offering_ref,
            lineage=self._lineage,
            now=now,
        )
        _require(selection.reference == observed.selection_ref, 'capop-selection-mismatch')
        verify_frame(
            selection_frame, selection.reference, 'selection-current-selection', selection_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='capability-completion-record',
            verify=verify, reason='capop-selection-proof',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='capability-completion-record', lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(selection_frame, capability_frame), extra_records=(selection, capability),
        )
