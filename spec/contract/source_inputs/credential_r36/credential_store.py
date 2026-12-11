"""BP03 Credential Authority independent SQLite store (issue / reserve / resolve / reconcile / revoke)."""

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


CREDENTIAL_OWNER = 'BP03 Credential Authority'
RECONCILIATION_OWNER = 'BP04 Resource Lifecycle Authority'
CREDENTIAL_STORE_FORMAT = 'r36-bp03-credential-grant-store-v1'

CREDENTIAL_STATES = frozenset((
    'granted',
    'reserved',
    'unknown_quarantined',
    'consumed',
    'revoked',
))
TERMINAL_STATES = frozenset(('consumed', 'revoked'))
DIRECTIONS = frozenset(('outbound', 'inbound'))
RESOLVE_OUTCOMES = frozenset(('consumed', 'released', 'unknown'))
RECONCILE_OUTCOMES = frozenset(('consumed', 'released'))


@dataclass(frozen=True)
class CredentialStoreReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    secret_material_stored: bool = field(default=False, init=False)
    material_released: bool = field(default=False, init=False)
    attempt_created: bool = field(default=False, init=False)
    provider_invoked: bool = field(default=False, init=False)


@dataclass(frozen=True)
class CredentialGrantRecord:
    reference: Ref
    grant_identity: str
    credential_ref: Ref
    work_order_ref: Ref
    agent_run_ref: Ref
    provider_binding_ref: Ref
    purpose: str
    action: str
    protocol: str
    direction: str
    one_use: bool
    remaining_uses: int
    state: str
    active_reservation_id: Optional[str]
    active_operation_ref: Optional[Ref]
    revocation_reason: Optional[str]
    lineage: DataLineage
    valid_from: int
    expires_at: int
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def credential_grant_record_valid(record) -> bool:
    if type(record) is not CredentialGrantRecord or not owner_ref(record.reference, CREDENTIAL_OWNER):
        return False
    if type(record.one_use) is not bool or type(record.remaining_uses) is not int:
        return False
    if not (0 <= record.remaining_uses <= 1000):
        return False
    if record.one_use and record.remaining_uses > 1:
        return False
    if record.state not in CREDENTIAL_STATES or record.direction not in DIRECTIONS:
        return False
    if record.reference.revision == '1':
        if not (record.previous_ref is None and record.state == 'granted' and record.remaining_uses >= 1):
            return False
    else:
        if not (
            owner_ref(record.previous_ref, CREDENTIAL_OWNER)
            and record.previous_ref.identity == record.grant_identity
        ):
            return False
    if record.state in ('reserved', 'unknown_quarantined'):
        res_ok = _token(record.active_reservation_id) and _ref(record.active_operation_ref) and record.remaining_uses >= 1
    else:
        res_ok = record.active_reservation_id is None and record.active_operation_ref is None
    if record.state == 'consumed' and record.remaining_uses != 0:
        return False
    if record.state == 'granted' and record.remaining_uses < 1:
        return False
    rev_reason_ok = (
        (record.state == 'revoked' and _token(record.revocation_reason))
        or (record.state != 'revoked' and record.revocation_reason is None)
    )
    return (
        res_ok
        and rev_reason_ok
        and record.reference.identity == record.grant_identity
        and _token(record.grant_identity)
        and _ref(record.credential_ref)
        and record.credential_ref.owner != CREDENTIAL_OWNER
        and _ref(record.work_order_ref)
        and record.work_order_ref.owner != CREDENTIAL_OWNER
        and _ref(record.agent_run_ref)
        and record.agent_run_ref.owner != CREDENTIAL_OWNER
        and _ref(record.provider_binding_ref)
        and record.provider_binding_ref.owner != CREDENTIAL_OWNER
        and _token(record.purpose)
        and _token(record.action)
        and _token(record.protocol)
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, CREDENTIAL_STORE_FORMAT)
    )


@dataclass(frozen=True)
class IssueCredentialGrantCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    grant_identity: str
    credential_ref: Ref
    work_order_ref: Ref
    agent_run_ref: Ref
    provider_binding_ref: Ref
    purpose: str
    action: str
    protocol: str
    direction: str
    one_use: bool
    remaining_uses: int
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class ReserveCredentialUseCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    grant_identity: str
    expected_previous: Ref
    reservation_identity: str
    operation_ref: Ref
    issued_at: int


@dataclass(frozen=True)
class ResolveCredentialUseCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    grant_identity: str
    expected_previous: Ref
    reservation_identity: str
    outcome: str
    material_released_before_failure: bool
    release_authority_ref: Ref
    issued_at: int


@dataclass(frozen=True)
class ReconcileUnknownCredentialCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    grant_identity: str
    expected_previous: Ref
    reservation_identity: str
    outcome: str
    material_released_before_failure: bool
    reconciliation_proof_ref: Ref
    issued_at: int


@dataclass(frozen=True)
class RevokeCredentialGrantCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    grant_identity: str
    expected_previous: Ref
    reason: str
    issued_at: int


class CredentialGrantStore:
    OWNER = CREDENTIAL_OWNER
    FORMAT = CREDENTIAL_STORE_FORMAT
    PREFIX = 'credential-grant'
    AUTH_CLASS = 'bp03-credential-grant-authorization'
    READ_PURPOSE = 'bp03-credential-grant-current-read'
    RECOVER_PURPOSE = 'bp03-credential-grant-recover'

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
        if type(command) is IssueCredentialGrantCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.grant_identity)
                and _ref(command.credential_ref)
                and command.credential_ref.owner != self.OWNER
                and _ref(command.work_order_ref)
                and command.work_order_ref.owner != self.OWNER
                and _ref(command.agent_run_ref)
                and command.agent_run_ref.owner != self.OWNER
                and _ref(command.provider_binding_ref)
                and command.provider_binding_ref.owner != self.OWNER
                and _token(command.purpose)
                and _token(command.action)
                and _token(command.protocol)
                and command.direction in DIRECTIONS
                and type(command.one_use) is bool
                and type(command.remaining_uses) is int
                and 1 <= command.remaining_uses <= 1000
                and (not command.one_use or command.remaining_uses == 1)
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is ReserveCredentialUseCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.grant_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.grant_identity
                and _token(command.reservation_identity)
                and _ref(command.operation_ref)
                and command.operation_ref.owner != self.OWNER
                and _tick(command.issued_at)
            )
        if type(command) is ResolveCredentialUseCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.grant_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.grant_identity
                and _token(command.reservation_identity)
                and command.outcome in RESOLVE_OUTCOMES
                and type(command.material_released_before_failure) is bool
                and (command.outcome != 'released' or command.material_released_before_failure is False)
                and _ref(command.release_authority_ref)
                and command.release_authority_ref.owner != self.OWNER
                and _tick(command.issued_at)
            )
        if type(command) is ReconcileUnknownCredentialCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.grant_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.grant_identity
                and _token(command.reservation_identity)
                and command.outcome in RECONCILE_OUTCOMES
                and type(command.material_released_before_failure) is bool
                and (command.outcome != 'released' or command.material_released_before_failure is False)
                and owner_ref(command.reconciliation_proof_ref, RECONCILIATION_OWNER)
                and _tick(command.issued_at)
            )
        if type(command) is RevokeCredentialGrantCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, self.OWNER)
                and lineage_valid(command.lineage)
                and _token(command.grant_identity)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.grant_identity
                and _token(command.reason)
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
        if kind == 'IssueCredentialGrantCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'grant_identity', 'credential_ref', 'work_order_ref', 'agent_run_ref',
                    'provider_binding_ref', 'purpose', 'action', 'protocol', 'direction',
                    'one_use', 'remaining_uses', 'valid_from', 'expires_at', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return IssueCredentialGrantCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['grant_identity'], decode_ref(cmd['credential_ref']),
                decode_ref(cmd['work_order_ref']), decode_ref(cmd['agent_run_ref']),
                decode_ref(cmd['provider_binding_ref']), cmd['purpose'], cmd['action'],
                cmd['protocol'], cmd['direction'], cmd['one_use'], cmd['remaining_uses'],
                cmd['valid_from'], cmd['expires_at'], cmd['issued_at'],
            ), authorization
        if kind == 'ReserveCredentialUseCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'grant_identity', 'expected_previous', 'reservation_identity',
                    'operation_ref', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return ReserveCredentialUseCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['grant_identity'], decode_ref(cmd['expected_previous']),
                cmd['reservation_identity'], decode_ref(cmd['operation_ref']), cmd['issued_at'],
            ), authorization
        if kind == 'ResolveCredentialUseCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'grant_identity', 'expected_previous', 'reservation_identity',
                    'outcome', 'material_released_before_failure', 'release_authority_ref', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return ResolveCredentialUseCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['grant_identity'], decode_ref(cmd['expected_previous']),
                cmd['reservation_identity'], cmd['outcome'],
                cmd['material_released_before_failure'], decode_ref(cmd['release_authority_ref']),
                cmd['issued_at'],
            ), authorization
        if kind == 'ReconcileUnknownCredentialCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'grant_identity', 'expected_previous', 'reservation_identity',
                    'outcome', 'material_released_before_failure', 'reconciliation_proof_ref', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return ReconcileUnknownCredentialCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['grant_identity'], decode_ref(cmd['expected_previous']),
                cmd['reservation_identity'], cmd['outcome'],
                cmd['material_released_before_failure'], decode_ref(cmd['reconciliation_proof_ref']),
                cmd['issued_at'],
            ), authorization
        if kind == 'RevokeCredentialGrantCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'grant_identity', 'expected_previous', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            return RevokeCredentialGrantCommand(
                decode_ref(cmd['reference']), cmd['request'], decode_ref(cmd['scope']),
                decode_ref(cmd['authority']), decode_lineage(cmd['lineage']),
                cmd['grant_identity'], decode_ref(cmd['expected_previous']),
                cmd['reason'], cmd['issued_at'],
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
        if type(command) is IssueCredentialGrantCommand:
            return (
                command.reference, command.credential_ref, command.work_order_ref,
                command.agent_run_ref, command.provider_binding_ref, authorization,
            )
        if type(command) is ReserveCredentialUseCommand:
            return (command.reference, command.operation_ref, authorization)
        if type(command) is ResolveCredentialUseCommand:
            return (command.reference, command.release_authority_ref, authorization)
        if type(command) is ReconcileUnknownCredentialCommand:
            return (command.reference, command.reconciliation_proof_ref, authorization)
        return (command.reference, authorization)

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, entity,
                      claimed_identities: set) -> CredentialStoreReceipt:
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': 'credential_grant',
            'entity': asdict(entity.reference),
            'secret_material_stored': False,
            'material_released': False,
            'attempt_created': False,
            'provider_invoked': False,
        })
        return CredentialStoreReceipt(
            event_ref, kind, command, authorization, 'credential_grant', entity, publication, False
        )

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict,
                    used_reservations: set, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['credential_grant']
        if type(command) is IssueCredentialGrantCommand:
            _require(command.grant_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.grant_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = CredentialGrantRecord(
                reference=Ref(self.OWNER, command.grant_identity, '1', 'sha256:' + ('0' * 64)),
                grant_identity=command.grant_identity,
                credential_ref=command.credential_ref,
                work_order_ref=command.work_order_ref,
                agent_run_ref=command.agent_run_ref,
                provider_binding_ref=command.provider_binding_ref,
                purpose=command.purpose,
                action=command.action,
                protocol=command.protocol,
                direction=command.direction,
                one_use=command.one_use,
                remaining_uses=command.remaining_uses,
                state='granted',
                active_reservation_id=None,
                active_operation_ref=None,
                revocation_reason=None,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(credential_grant_record_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.grant_identity)
            bucket[command.grant_identity] = record
            return self._make_receipt(command, authorization, raw, 'issue_credential_grant', record, claimed_identities)

        prev = bucket.get(command.grant_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')

        if type(command) is ReserveCredentialUseCommand:
            _require(prev.state == 'granted' and prev.remaining_uses >= 1, self.PREFIX + '-not-reservable')
            _require(window_active(prev.valid_from, prev.expires_at, command.issued_at), self.PREFIX + '-expired')
            _require(command.reservation_identity not in used_reservations, self.PREFIX + '-reservation-reused')
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.grant_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                state='reserved',
                active_reservation_id=command.reservation_identity,
                active_operation_ref=command.operation_ref,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(credential_grant_record_valid(record), self.PREFIX + '-record-invalid')
            used_reservations.add(command.reservation_identity)
            bucket[command.grant_identity] = record
            return self._make_receipt(command, authorization, raw, 'reserve_credential_use', record, claimed_identities)

        if type(command) is ResolveCredentialUseCommand:
            _require(
                prev.state == 'reserved' and prev.active_reservation_id == command.reservation_identity,
                self.PREFIX + '-not-reserved',
            )
            if command.outcome == 'consumed':
                new_rem = prev.remaining_uses - 1
                new_state = 'consumed' if new_rem == 0 else 'granted'
                draft = replace(
                    prev,
                    reference=Ref(self.OWNER, prev.grant_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                    remaining_uses=new_rem,
                    state=new_state,
                    active_reservation_id=None,
                    active_operation_ref=None,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                )
            elif command.outcome == 'released':
                draft = replace(
                    prev,
                    reference=Ref(self.OWNER, prev.grant_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                    state='granted',
                    active_reservation_id=None,
                    active_operation_ref=None,
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                )
            else:
                draft = replace(
                    prev,
                    reference=Ref(self.OWNER, prev.grant_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                    state='unknown_quarantined',
                    previous_ref=prev.reference,
                    source_command_ref=command.reference,
                )
            record = seal_record(draft, self.FORMAT)
            _require(credential_grant_record_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.grant_identity] = record
            return self._make_receipt(command, authorization, raw, 'resolve_credential_use', record, claimed_identities)

        if type(command) is ReconcileUnknownCredentialCommand:
            _require(
                prev.state == 'unknown_quarantined' and prev.active_reservation_id == command.reservation_identity,
                self.PREFIX + '-not-quarantined',
            )
            if command.outcome == 'consumed':
                new_rem = prev.remaining_uses - 1
                new_state = 'consumed' if new_rem == 0 else 'granted'
            else:
                new_rem = prev.remaining_uses
                new_state = 'granted'
            draft = replace(
                prev,
                reference=Ref(self.OWNER, prev.grant_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
                remaining_uses=new_rem,
                state=new_state,
                active_reservation_id=None,
                active_operation_ref=None,
                previous_ref=prev.reference,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, self.FORMAT)
            _require(credential_grant_record_valid(record), self.PREFIX + '-record-invalid')
            bucket[command.grant_identity] = record
            return self._make_receipt(command, authorization, raw, 'reconcile_unknown_credential', record, claimed_identities)

        # RevokeCredentialGrantCommand
        _require(prev.state not in TERMINAL_STATES, self.PREFIX + '-already-terminal')
        draft = replace(
            prev,
            reference=Ref(self.OWNER, prev.grant_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            state='revoked',
            active_reservation_id=None,
            active_operation_ref=None,
            revocation_reason=command.reason,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, self.FORMAT)
        _require(credential_grant_record_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.grant_identity] = record
        return self._make_receipt(command, authorization, raw, 'revoke_credential_grant', record, claimed_identities)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        state = {'credential_grant': {}}
        used_reservations = set()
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
                command, authorization, raw, state, used_reservations, claimed_identities, last_issued_at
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
        return head, state, used_reservations, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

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
            (_, state, used_reservations, receipts, claimed_identities,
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
                command, authorization.reference, raw, state, used_reservations, claimed_identities, last_issued_at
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

    def issue_grant(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is IssueCredentialGrantCommand and type(observed) is IssueCredentialGrantCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-credential-grant-issue', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def reserve_use(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is ReserveCredentialUseCommand and type(observed) is ReserveCredentialUseCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-credential-grant-reserve', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def resolve_use(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is ResolveCredentialUseCommand and type(observed) is ResolveCredentialUseCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-credential-grant-resolve', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def reconcile_unknown(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is ReconcileUnknownCredentialCommand
            and type(observed) is ReconcileUnknownCredentialCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-credential-grant-reconcile', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_grant(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is RevokeCredentialGrantCommand and type(observed) is RevokeCredentialGrantCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp03-credential-grant-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-credential_grant', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, state, _, _, _, _, history_refs, _ = self._history(db)
            current = state['credential_grant'].get(expected.identity)
            _require(current is not None and current.reference == expected, self.PREFIX + '-read-current')
            _require(current.state == 'granted', self.PREFIX + '-not-usable')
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
