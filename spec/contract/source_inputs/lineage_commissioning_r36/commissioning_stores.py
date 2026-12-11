"""Three independent SQLite authority stores for r36 B01 finite commissioning and service-account mapping."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional
import unicodedata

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
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


LINEAGE_OWNER = 'B01 Lineage Authority'
BP03_OWNER = BP03_AUTH_OWNER

LINEAGE_COMM_FORMAT = 'r36-b01-lineage-commissioning-store-v1'
BP03_COMM_FORMAT = 'r36-bp03-commissioning-seed-store-v1'
SA_MAPPING_FORMAT = 'r36-b01-service-account-mapping-store-v1'

COMMISSIONING_STATES = frozenset(('staged', 'closed_for_handoff', 'handed_off', 'revoked'))
COMMISSIONING_TERMINAL_STATES = frozenset(('handed_off', 'revoked'))
ALLOWED_ACTOR_BRANCH = 'veronica_service_actor'
ALLOWED_COMMISSIONING_BP03_ACTIONS = frozenset((
    'policy-install',
    'policy-read',
    'audit-metadata-append',
))
MAPPING_STATES = frozenset(('active', 'restricted'))
FORBIDDEN_SELECTOR_TOKENS = frozenset(('*', 'latest', 'current'))


@dataclass(frozen=True)
class CommissioningAuthorityReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    tenant_or_principal_created: bool = field(default=False, init=False)
    business_oad_issued: bool = field(default=False, init=False)
    credential_grant_issued: bool = field(default=False, init=False)
    reader_authenticated: bool = field(default=False, init=False)
    live_root_provisioned: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# Helpers & Self-Sealed State Records
# ---------------------------------------------------------------------------


def _sha256_token(value) -> bool:
    return (
        type(value) is str
        and value.startswith('sha256:')
        and len(value) == 71
        and all(ch in '0123456789abcdef' for ch in value[7:])
    )


def _exact_selector(value) -> bool:
    if type(value) is not str or not (1 <= len(value) <= 256):
        return False
    if value != value.strip() or unicodedata.normalize('NFC', value) != value:
        return False
    if value.lower() in FORBIDDEN_SELECTOR_TOKENS or '*' in value:
        return False
    if any(unicodedata.category(ch) == 'Cc' for ch in value):
        return False
    return True


@dataclass(frozen=True)
class LineageCommissioningRecord:
    reference: Ref
    claim_identity: str
    mandate_identity: str
    installation_ref: Ref
    state_allocation_ref: Ref
    actor_branch: str
    initial_actor_ref: Ref
    auth_source_ref: Ref
    lineage_seed_digest: str
    bp03_seed_digest: str
    state: str
    restriction_reason: Optional[str]
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class Bp03CommissioningSeedRecord:
    reference: Ref
    claim_identity: str
    mandate_identity: str
    installation_ref: Ref
    state_allocation_ref: Ref
    initial_policy_ref: Ref
    allowed_actions: tuple
    lineage_seed_digest: str
    bp03_seed_digest: str
    state: str
    restriction_reason: Optional[str]
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class ServiceAccountMappingRecord:
    reference: Ref
    mapping_identity: str
    business_application_ref: Ref
    client_application_ref: Ref
    service_principal_ref: Ref
    external_issuer: str
    external_subject: str
    external_client_id: str
    external_audience: str
    source_digest: str
    state: str
    restriction_reason: Optional[str]
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def lineage_commissioning_valid(record) -> bool:
    if type(record) is not LineageCommissioningRecord or not owner_ref(record.reference, LINEAGE_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.state == 'staged')
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, LINEAGE_OWNER)
            and record.previous_ref.identity == record.claim_identity
            and record.state in ('closed_for_handoff', 'handed_off', 'revoked')
        )
    )
    reason_ok = (
        (record.state == 'revoked' and _token(record.restriction_reason))
        or (record.state != 'revoked' and record.restriction_reason is None)
    )
    return (
        rev_ok
        and reason_ok
        and record.reference.identity == record.claim_identity
        and _token(record.claim_identity)
        and _token(record.mandate_identity)
        and _ref(record.installation_ref)
        and record.installation_ref.owner != LINEAGE_OWNER
        and _ref(record.state_allocation_ref)
        and record.state_allocation_ref.owner != LINEAGE_OWNER
        and record.actor_branch == ALLOWED_ACTOR_BRANCH
        and owner_ref(record.initial_actor_ref, LINEAGE_OWNER)
        and _ref(record.auth_source_ref)
        and record.auth_source_ref.owner != LINEAGE_OWNER
        and _sha256_token(record.lineage_seed_digest)
        and _sha256_token(record.bp03_seed_digest)
        and record.state in COMMISSIONING_STATES
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, LINEAGE_COMM_FORMAT)
    )


def bp03_commissioning_seed_valid(record) -> bool:
    if type(record) is not Bp03CommissioningSeedRecord or not owner_ref(record.reference, BP03_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.state == 'staged')
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, BP03_OWNER)
            and record.previous_ref.identity == record.claim_identity
            and record.state in ('closed_for_handoff', 'handed_off', 'revoked')
        )
    )
    reason_ok = (
        (record.state == 'revoked' and _token(record.restriction_reason))
        or (record.state != 'revoked' and record.restriction_reason is None)
    )
    return (
        rev_ok
        and reason_ok
        and record.reference.identity == record.claim_identity
        and _token(record.claim_identity)
        and _token(record.mandate_identity)
        and _ref(record.installation_ref)
        and record.installation_ref.owner != BP03_OWNER
        and _ref(record.state_allocation_ref)
        and record.state_allocation_ref.owner != BP03_OWNER
        and owner_ref(record.initial_policy_ref, BP03_OWNER)
        and token_tuple_valid(record.allowed_actions)
        and all(action in ALLOWED_COMMISSIONING_BP03_ACTIONS for action in record.allowed_actions)
        and _sha256_token(record.lineage_seed_digest)
        and _sha256_token(record.bp03_seed_digest)
        and record.state in COMMISSIONING_STATES
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, BP03_COMM_FORMAT)
    )


def service_account_mapping_valid(record) -> bool:
    if type(record) is not ServiceAccountMappingRecord or not owner_ref(record.reference, LINEAGE_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.state == 'active')
        or (
            record.reference.revision == '2'
            and owner_ref(record.previous_ref, LINEAGE_OWNER)
            and record.previous_ref.identity == record.mapping_identity
            and record.state == 'restricted'
        )
    )
    reason_ok = (
        (record.state == 'restricted' and _token(record.restriction_reason))
        or (record.state == 'active' and record.restriction_reason is None)
    )
    distinct_tuple = len({
        record.business_application_ref.identity,
        record.client_application_ref.identity,
        record.service_principal_ref.identity,
    }) == 3
    return (
        rev_ok
        and reason_ok
        and distinct_tuple
        and record.reference.identity == record.mapping_identity
        and _token(record.mapping_identity)
        and owner_ref(record.business_application_ref, LINEAGE_OWNER)
        and owner_ref(record.client_application_ref, LINEAGE_OWNER)
        and owner_ref(record.service_principal_ref, LINEAGE_OWNER)
        and _exact_selector(record.external_issuer)
        and _exact_selector(record.external_subject)
        and _exact_selector(record.external_client_id)
        and _exact_selector(record.external_audience)
        and _sha256_token(record.source_digest)
        and record.state in MAPPING_STATES
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, SA_MAPPING_FORMAT)
    )


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StageLineageCommissioningCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    claim_identity: str
    mandate_identity: str
    installation_ref: Ref
    state_allocation_ref: Ref
    actor_branch: str
    initial_actor_ref: Ref
    auth_source_ref: Ref
    lineage_seed_digest: str
    bp03_seed_digest: str
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class TransitionLineageCommissioningCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    claim_identity: str
    expected_previous: Ref
    target_state: str
    reason: Optional[str]
    issued_at: int


@dataclass(frozen=True)
class StageBp03SeedCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    claim_identity: str
    mandate_identity: str
    installation_ref: Ref
    state_allocation_ref: Ref
    initial_policy_ref: Ref
    allowed_actions: tuple
    lineage_seed_digest: str
    bp03_seed_digest: str
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class TransitionBp03SeedCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    claim_identity: str
    expected_previous: Ref
    target_state: str
    reason: Optional[str]
    issued_at: int


@dataclass(frozen=True)
class RecordServiceAccountMappingCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    mapping_identity: str
    business_application_ref: Ref
    client_application_ref: Ref
    service_principal_ref: Ref
    external_issuer: str
    external_subject: str
    external_client_id: str
    external_audience: str
    source_digest: str
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class RestrictServiceAccountMappingCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    mapping_identity: str
    expected_previous: Ref
    reason: str
    issued_at: int


# ---------------------------------------------------------------------------
# Internal Base SQLite Store
# ---------------------------------------------------------------------------


def _commissioning_transition_allowed(prev_state: str, target_state: str) -> bool:
    if prev_state in COMMISSIONING_TERMINAL_STATES:
        return False
    if target_state == 'revoked':
        return True
    if prev_state == 'staged' and target_state == 'closed_for_handoff':
        return True
    if prev_state == 'closed_for_handoff' and target_state == 'handed_off':
        return True
    return False


class _BaseCommissioningStore:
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

    def _output_identities(self, command, receipt: CommissioningAuthorityReceipt) -> set:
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
                      claimed_identities: set) -> CommissioningAuthorityReceipt:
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
            'tenant_or_principal_created': False,
            'business_oad_issued': False,
            'credential_grant_issued': False,
            'reader_authenticated': False,
            'live_root_provisioned': False,
        })
        return CommissioningAuthorityReceipt(
            event_ref, kind, command, authorization, target_kind, entity, publication, False
        )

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
            _, state, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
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
            receipt = self._apply_step(command, authorization.reference, raw, state, claimed_identities, last_issued_at)
            outputs = self._output_identities(command, receipt)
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
            stored, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, self.PREFIX + '-commit-integrity')
            return receipt

    def _validate_current_read(self, target_kind: str, current, now: int):
        raise NotImplementedError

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
# 1. LineageCommissioningStore (B01 Lineage Authority)
# ---------------------------------------------------------------------------


class LineageCommissioningStore(_BaseCommissioningStore):
    OWNER = LINEAGE_OWNER
    FORMAT = LINEAGE_COMM_FORMAT
    PREFIX = 'lineage-commissioning'
    AUTH_CLASS = 'b01-lineage-commissioning-authorization'
    READ_PURPOSE = 'b01-lineage-commissioning-handoff-read'
    RECOVER_PURPOSE = 'b01-lineage-commissioning-recover'
    ALLOWED_TARGET_KINDS = frozenset(('commissioning',))

    def _validate_current_read(self, target_kind: str, current: LineageCommissioningRecord, now: int):
        # Staged cannot be consumed; handed_off invalidates commissioning-only read credentials; revoked fails closed.
        _require(current.state == 'closed_for_handoff', self.PREFIX + '-not-handoff-readable')
        _require(window_active(current.valid_from, current.expires_at, now), self.PREFIX + '-expired')

    def _command_valid(self, command) -> bool:
        if type(command) is StageLineageCommissioningCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, LINEAGE_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.claim_identity)
                and _token(command.mandate_identity)
                and _ref(command.installation_ref)
                and command.installation_ref.owner != LINEAGE_OWNER
                and _ref(command.state_allocation_ref)
                and command.state_allocation_ref.owner != LINEAGE_OWNER
                and command.actor_branch == ALLOWED_ACTOR_BRANCH
                and owner_ref(command.initial_actor_ref, LINEAGE_OWNER)
                and _ref(command.auth_source_ref)
                and command.auth_source_ref.owner != LINEAGE_OWNER
                and _sha256_token(command.lineage_seed_digest)
                and _sha256_token(command.bp03_seed_digest)
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is TransitionLineageCommissioningCommand:
            reason_ok = (
                (command.target_state == 'revoked' and _token(command.reason))
                or (command.target_state in ('closed_for_handoff', 'handed_off') and command.reason is None)
            )
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, LINEAGE_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.claim_identity)
                and owner_ref(command.expected_previous, LINEAGE_OWNER)
                and command.expected_previous.identity == command.claim_identity
                and command.target_state in ('closed_for_handoff', 'handed_off', 'revoked')
                and reason_ok
                and _tick(command.issued_at)
            )
        return False

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == LINEAGE_COMM_FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'StageLineageCommissioningCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'claim_identity', 'mandate_identity', 'installation_ref',
                    'state_allocation_ref', 'actor_branch', 'initial_actor_ref',
                    'auth_source_ref', 'lineage_seed_digest', 'bp03_seed_digest',
                    'valid_from', 'expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return StageLineageCommissioningCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['claim_identity'],
                cmd['mandate_identity'],
                decode_ref(cmd['installation_ref']),
                decode_ref(cmd['state_allocation_ref']),
                cmd['actor_branch'],
                decode_ref(cmd['initial_actor_ref']),
                decode_ref(cmd['auth_source_ref']),
                cmd['lineage_seed_digest'],
                cmd['bp03_seed_digest'],
                cmd['valid_from'],
                cmd['expires_at'],
                cmd['issued_at'],
            ), authorization
        if kind == 'TransitionLineageCommissioningCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'claim_identity', 'expected_previous', 'target_state', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return TransitionLineageCommissioningCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['claim_identity'],
                decode_ref(cmd['expected_previous']),
                cmd['target_state'],
                cmd['reason'],
                cmd['issued_at'],
            ), authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is StageLineageCommissioningCommand:
            return (
                command.reference,
                command.installation_ref,
                command.state_allocation_ref,
                command.initial_actor_ref,
                command.auth_source_ref,
                authorization,
            )
        return (command.reference, authorization)

    def _output_identities(self, command, receipt: CommissioningAuthorityReceipt) -> set:
        return {receipt.reference.identity, receipt.entity.reference.identity}

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['commissioning']
        if type(command) is StageLineageCommissioningCommand:
            _require(command.claim_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.claim_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = LineageCommissioningRecord(
                reference=Ref(LINEAGE_OWNER, command.claim_identity, '1', 'sha256:' + ('0' * 64)),
                claim_identity=command.claim_identity,
                mandate_identity=command.mandate_identity,
                installation_ref=command.installation_ref,
                state_allocation_ref=command.state_allocation_ref,
                actor_branch=command.actor_branch,
                initial_actor_ref=command.initial_actor_ref,
                auth_source_ref=command.auth_source_ref,
                lineage_seed_digest=command.lineage_seed_digest,
                bp03_seed_digest=command.bp03_seed_digest,
                state='staged',
                restriction_reason=None,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, LINEAGE_COMM_FORMAT)
            _require(lineage_commissioning_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.claim_identity)
            bucket[command.claim_identity] = record
            return self._make_receipt(command, authorization, raw, 'stage_lineage_commissioning', 'commissioning', record, claimed_identities)
        prev = bucket.get(command.claim_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')
        _require(_commissioning_transition_allowed(prev.state, command.target_state), self.PREFIX + '-invalid-transition')
        if command.target_state != 'revoked':
            _require(window_active(prev.valid_from, prev.expires_at, command.issued_at), self.PREFIX + '-expired')
        draft = replace(
            prev,
            reference=Ref(LINEAGE_OWNER, prev.claim_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            state=command.target_state,
            restriction_reason=command.reason,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, LINEAGE_COMM_FORMAT)
        _require(lineage_commissioning_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.claim_identity] = record
        return self._make_receipt(command, authorization, raw, 'transition_lineage_commissioning', 'commissioning', record, claimed_identities)

    def stage(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is StageLineageCommissioningCommand and type(observed) is StageLineageCommissioningCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='b01-lineage-commissioning-stage', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def transition(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is TransitionLineageCommissioningCommand
            and type(observed) is TransitionLineageCommissioningCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='b01-lineage-commissioning-transition', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 2. Bp03CommissioningSeedStore (BP03 Authorization Authority — separate DB)
# ---------------------------------------------------------------------------


class Bp03CommissioningSeedStore(_BaseCommissioningStore):
    OWNER = BP03_OWNER
    FORMAT = BP03_COMM_FORMAT
    PREFIX = 'bp03-commissioning-seed'
    AUTH_CLASS = 'bp03-commissioning-seed-authorization'
    READ_PURPOSE = 'bp03-commissioning-seed-handoff-read'
    RECOVER_PURPOSE = 'bp03-commissioning-seed-recover'
    ALLOWED_TARGET_KINDS = frozenset(('seed',))

    def _validate_current_read(self, target_kind: str, current: Bp03CommissioningSeedRecord, now: int):
        _require(current.state == 'closed_for_handoff', self.PREFIX + '-not-handoff-readable')
        _require(window_active(current.valid_from, current.expires_at, now), self.PREFIX + '-expired')

    def _command_valid(self, command) -> bool:
        if type(command) is StageBp03SeedCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, BP03_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.claim_identity)
                and _token(command.mandate_identity)
                and _ref(command.installation_ref)
                and command.installation_ref.owner != BP03_OWNER
                and _ref(command.state_allocation_ref)
                and command.state_allocation_ref.owner != BP03_OWNER
                and owner_ref(command.initial_policy_ref, BP03_OWNER)
                and token_tuple_valid(command.allowed_actions)
                and all(action in ALLOWED_COMMISSIONING_BP03_ACTIONS for action in command.allowed_actions)
                and _sha256_token(command.lineage_seed_digest)
                and _sha256_token(command.bp03_seed_digest)
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is TransitionBp03SeedCommand:
            reason_ok = (
                (command.target_state == 'revoked' and _token(command.reason))
                or (command.target_state in ('closed_for_handoff', 'handed_off') and command.reason is None)
            )
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, BP03_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.claim_identity)
                and owner_ref(command.expected_previous, BP03_OWNER)
                and command.expected_previous.identity == command.claim_identity
                and command.target_state in ('closed_for_handoff', 'handed_off', 'revoked')
                and reason_ok
                and _tick(command.issued_at)
            )
        return False

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == BP03_COMM_FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'StageBp03SeedCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'claim_identity', 'mandate_identity', 'installation_ref',
                    'state_allocation_ref', 'initial_policy_ref', 'allowed_actions',
                    'lineage_seed_digest', 'bp03_seed_digest',
                    'valid_from', 'expires_at', 'issued_at',
                }
                and type(cmd['allowed_actions']) is list,
                self.PREFIX + '-cmd-shape',
            )
            return StageBp03SeedCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['claim_identity'],
                cmd['mandate_identity'],
                decode_ref(cmd['installation_ref']),
                decode_ref(cmd['state_allocation_ref']),
                decode_ref(cmd['initial_policy_ref']),
                tuple(cmd['allowed_actions']),
                cmd['lineage_seed_digest'],
                cmd['bp03_seed_digest'],
                cmd['valid_from'],
                cmd['expires_at'],
                cmd['issued_at'],
            ), authorization
        if kind == 'TransitionBp03SeedCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'claim_identity', 'expected_previous', 'target_state', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return TransitionBp03SeedCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['claim_identity'],
                decode_ref(cmd['expected_previous']),
                cmd['target_state'],
                cmd['reason'],
                cmd['issued_at'],
            ), authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is StageBp03SeedCommand:
            return (
                command.reference,
                command.installation_ref,
                command.state_allocation_ref,
                command.initial_policy_ref,
                authorization,
            )
        return (command.reference, authorization)

    def _output_identities(self, command, receipt: CommissioningAuthorityReceipt) -> set:
        return {receipt.reference.identity, receipt.entity.reference.identity}

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['seed']
        if type(command) is StageBp03SeedCommand:
            _require(command.claim_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.claim_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = Bp03CommissioningSeedRecord(
                reference=Ref(BP03_OWNER, command.claim_identity, '1', 'sha256:' + ('0' * 64)),
                claim_identity=command.claim_identity,
                mandate_identity=command.mandate_identity,
                installation_ref=command.installation_ref,
                state_allocation_ref=command.state_allocation_ref,
                initial_policy_ref=command.initial_policy_ref,
                allowed_actions=command.allowed_actions,
                lineage_seed_digest=command.lineage_seed_digest,
                bp03_seed_digest=command.bp03_seed_digest,
                state='staged',
                restriction_reason=None,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, BP03_COMM_FORMAT)
            _require(bp03_commissioning_seed_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.claim_identity)
            bucket[command.claim_identity] = record
            return self._make_receipt(command, authorization, raw, 'stage_bp03_seed', 'seed', record, claimed_identities)
        prev = bucket.get(command.claim_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')
        _require(_commissioning_transition_allowed(prev.state, command.target_state), self.PREFIX + '-invalid-transition')
        if command.target_state != 'revoked':
            _require(window_active(prev.valid_from, prev.expires_at, command.issued_at), self.PREFIX + '-expired')
        draft = replace(
            prev,
            reference=Ref(BP03_OWNER, prev.claim_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            state=command.target_state,
            restriction_reason=command.reason,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, BP03_COMM_FORMAT)
        _require(bp03_commissioning_seed_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.claim_identity] = record
        return self._make_receipt(command, authorization, raw, 'transition_bp03_seed', 'seed', record, claimed_identities)

    def stage(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is StageBp03SeedCommand and type(observed) is StageBp03SeedCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-commissioning-seed-stage', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def transition(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is TransitionBp03SeedCommand and type(observed) is TransitionBp03SeedCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-commissioning-seed-transition', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 3. ServiceAccountMappingStore (B01 Lineage Authority — separate DB)
# ---------------------------------------------------------------------------


class ServiceAccountMappingStore(_BaseCommissioningStore):
    OWNER = LINEAGE_OWNER
    FORMAT = SA_MAPPING_FORMAT
    PREFIX = 'service-account-mapping'
    AUTH_CLASS = 'b01-service-account-mapping-authorization'
    READ_PURPOSE = 'b01-service-account-mapping-current-read'
    RECOVER_PURPOSE = 'b01-service-account-mapping-recover'
    ALLOWED_TARGET_KINDS = frozenset(('mapping',))

    def _validate_current_read(self, target_kind: str, current: ServiceAccountMappingRecord, now: int):
        # Restricted mapping cannot be consumed as active; expired mapping fails closed.
        _require(current.state == 'active', self.PREFIX + '-restricted')
        _require(window_active(current.valid_from, current.expires_at, now), self.PREFIX + '-expired')

    def _command_valid(self, command) -> bool:
        if type(command) is RecordServiceAccountMappingCommand:
            distinct_tuple = (
                owner_ref(command.business_application_ref, LINEAGE_OWNER)
                and owner_ref(command.client_application_ref, LINEAGE_OWNER)
                and owner_ref(command.service_principal_ref, LINEAGE_OWNER)
                and len({
                    command.business_application_ref.identity,
                    command.client_application_ref.identity,
                    command.service_principal_ref.identity,
                }) == 3
            )
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, LINEAGE_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.mapping_identity)
                and distinct_tuple
                and _exact_selector(command.external_issuer)
                and _exact_selector(command.external_subject)
                and _exact_selector(command.external_client_id)
                and _exact_selector(command.external_audience)
                and _sha256_token(command.source_digest)
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is RestrictServiceAccountMappingCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, LINEAGE_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.mapping_identity)
                and owner_ref(command.expected_previous, LINEAGE_OWNER)
                and command.expected_previous.identity == command.mapping_identity
                and _token(command.reason)
                and _tick(command.issued_at)
            )
        return False

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == SA_MAPPING_FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'RecordServiceAccountMappingCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'mapping_identity', 'business_application_ref', 'client_application_ref',
                    'service_principal_ref', 'external_issuer', 'external_subject',
                    'external_client_id', 'external_audience', 'source_digest',
                    'valid_from', 'expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RecordServiceAccountMappingCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['mapping_identity'],
                decode_ref(cmd['business_application_ref']),
                decode_ref(cmd['client_application_ref']),
                decode_ref(cmd['service_principal_ref']),
                cmd['external_issuer'],
                cmd['external_subject'],
                cmd['external_client_id'],
                cmd['external_audience'],
                cmd['source_digest'],
                cmd['valid_from'],
                cmd['expires_at'],
                cmd['issued_at'],
            ), authorization
        if kind == 'RestrictServiceAccountMappingCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'mapping_identity', 'expected_previous', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RestrictServiceAccountMappingCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['mapping_identity'],
                decode_ref(cmd['expected_previous']),
                cmd['reason'],
                cmd['issued_at'],
            ), authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is RecordServiceAccountMappingCommand:
            return (
                command.reference,
                command.business_application_ref,
                command.client_application_ref,
                command.service_principal_ref,
                authorization,
            )
        return (command.reference, authorization)

    def _output_identities(self, command, receipt: CommissioningAuthorityReceipt) -> set:
        return {receipt.reference.identity, receipt.entity.reference.identity}

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['mapping']
        if type(command) is RecordServiceAccountMappingCommand:
            _require(command.mapping_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.mapping_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = ServiceAccountMappingRecord(
                reference=Ref(LINEAGE_OWNER, command.mapping_identity, '1', 'sha256:' + ('0' * 64)),
                mapping_identity=command.mapping_identity,
                business_application_ref=command.business_application_ref,
                client_application_ref=command.client_application_ref,
                service_principal_ref=command.service_principal_ref,
                external_issuer=command.external_issuer,
                external_subject=command.external_subject,
                external_client_id=command.external_client_id,
                external_audience=command.external_audience,
                source_digest=command.source_digest,
                state='active',
                restriction_reason=None,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, SA_MAPPING_FORMAT)
            _require(service_account_mapping_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.mapping_identity)
            bucket[command.mapping_identity] = record
            return self._make_receipt(command, authorization, raw, 'record_mapping', 'mapping', record, claimed_identities)
        prev = bucket.get(command.mapping_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')
        _require(prev.state == 'active', self.PREFIX + '-already-restricted')
        draft = replace(
            prev,
            reference=Ref(LINEAGE_OWNER, prev.mapping_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            state='restricted',
            restriction_reason=command.reason,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, SA_MAPPING_FORMAT)
        _require(service_account_mapping_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.mapping_identity] = record
        return self._make_receipt(command, authorization, raw, 'restrict_mapping', 'mapping', record, claimed_identities)

    def record_mapping(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is RecordServiceAccountMappingCommand
            and type(observed) is RecordServiceAccountMappingCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='b01-service-account-mapping-record', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def restrict_mapping(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is RestrictServiceAccountMappingCommand
            and type(observed) is RestrictServiceAccountMappingCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='b01-service-account-mapping-restrict', lineage_ref=lineage_ref, now=now, verify=verify,
        )
