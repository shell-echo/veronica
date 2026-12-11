"""Four independent SQLite authority stores for r36 B15/B16/B17 resource handoff, reliability, observability, operability."""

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
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


HANDOFF_OWNER = 'BP04 Resource Lifecycle Authority'
RELIABILITY_OWNER = 'BP04 Reliability Profile Authority'
OBSERVABILITY_OWNER = 'BP04 Observability Policy Authority'
OPERABILITY_OWNER = 'BP04 Platform Event and Operability Authority'

HANDOFF_FORMAT = 'r36-bp04-resource-handoff-store-v1'
RELIABILITY_FORMAT = 'r36-bp04-reliability-profile-store-v1'
OBSERVABILITY_FORMAT = 'r36-bp04-observability-policy-store-v1'
OPERABILITY_FORMAT = 'r36-bp04-platform-operability-store-v1'

HANDOFF_STATES = frozenset(('proposed', 'accepted', 'aborted'))
DELIVERY_GUARANTEES = frozenset(('at_least_once', 'idempotent_at_least_once', 'bounded_best_effort'))
STREAM_CLASSES = frozenset(('audit', 'recording', 'platform_event', 'metrics'))
EVENT_SEVERITIES = frozenset(('info', 'warning', 'error', 'critical'))


@dataclass(frozen=True)
class OpsAuthorityReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    domain_fact_mutated: bool = field(default=False, init=False)
    authorization_written: bool = field(default=False, init=False)
    transport_executed: bool = field(default=False, init=False)
    production_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# State Records & Self-Sealed Validators
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResourceHandoffRecord:
    reference: Ref
    handoff_identity: str
    resource_ref: Ref
    lease_ref: Ref
    from_holder_ref: Ref
    to_holder_ref: Ref
    fence_token: int
    lineage: DataLineage
    state: str
    reason: str
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class ReliabilityProfile:
    reference: Ref
    profile_identity: str
    source_route: str
    destination_route: str
    delivery_guarantee: str
    max_attempts: int
    retry_budget_ms: int
    dead_letter_required: bool
    lineage: DataLineage
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class ObservabilityPolicy:
    reference: Ref
    policy_identity: str
    stream_class: str
    sampling_bps: int
    redacted_fields: tuple
    retention_days: int
    lineage: DataLineage
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class PlatformEventRecord:
    reference: Ref
    event_identity: str
    sequence: int
    event_class: str
    severity: str
    source_fact_ref: Ref
    lineage: DataLineage
    source_command_ref: Ref


@dataclass(frozen=True)
class OperabilityProcedureRecord:
    reference: Ref
    procedure_identity: str
    target_component: str
    requires_approval: bool
    dry_run_supported: bool
    lineage: DataLineage
    source_command_ref: Ref


def handoff_record_valid(record) -> bool:
    if type(record) is not ResourceHandoffRecord or not owner_ref(record.reference, HANDOFF_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.state == 'proposed')
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, HANDOFF_OWNER)
            and record.previous_ref.identity == record.handoff_identity
            and record.state in ('accepted', 'aborted')
        )
    )
    return (
        _token(record.handoff_identity)
        and record.reference.identity == record.handoff_identity
        and _ref(record.resource_ref) and _ref(record.lease_ref)
        and _ref(record.from_holder_ref) and _ref(record.to_holder_ref)
        and record.from_holder_ref.identity != record.to_holder_ref.identity
        and type(record.fence_token) is int and record.fence_token >= 1
        and lineage_valid(record.lineage)
        and type(record.state) is str and record.state in HANDOFF_STATES
        and _token(record.reason)
        and rev_ok
        and owner_ref(record.source_command_ref, HANDOFF_OWNER)
        and record.reference.digest == content_digest(record, HANDOFF_FORMAT)
    )


def reliability_profile_valid(record) -> bool:
    if type(record) is not ReliabilityProfile or not owner_ref(record.reference, RELIABILITY_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, RELIABILITY_OWNER)
            and record.previous_ref.identity == record.profile_identity
            and record.revoked is True
        )
    )
    return (
        _token(record.profile_identity)
        and record.reference.identity == record.profile_identity
        and _token(record.source_route) and _token(record.destination_route)
        and record.source_route != record.destination_route
        and type(record.delivery_guarantee) is str and record.delivery_guarantee in DELIVERY_GUARANTEES
        and type(record.max_attempts) is int and 1 <= record.max_attempts <= 100
        and type(record.retry_budget_ms) is int and 1 <= record.retry_budget_ms <= 3_600_000
        and type(record.dead_letter_required) is bool
        and lineage_valid(record.lineage)
        and type(record.valid_from) is int and type(record.expires_at) is int
        and 0 <= record.valid_from < record.expires_at
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and rev_ok
        and owner_ref(record.source_command_ref, RELIABILITY_OWNER)
        and record.reference.digest == content_digest(record, RELIABILITY_FORMAT)
    )


def observability_policy_valid(record) -> bool:
    if type(record) is not ObservabilityPolicy or not owner_ref(record.reference, OBSERVABILITY_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, OBSERVABILITY_OWNER)
            and record.previous_ref.identity == record.policy_identity
            and record.revoked is True
        )
    )
    return (
        _token(record.policy_identity)
        and record.reference.identity == record.policy_identity
        and type(record.stream_class) is str and record.stream_class in STREAM_CLASSES
        and type(record.sampling_bps) is int and 0 <= record.sampling_bps <= 10_000
        and token_tuple_valid(record.redacted_fields, allow_empty=True)
        and type(record.retention_days) is int and 1 <= record.retention_days <= 3650
        and lineage_valid(record.lineage)
        and type(record.valid_from) is int and type(record.expires_at) is int
        and 0 <= record.valid_from < record.expires_at
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and rev_ok
        and owner_ref(record.source_command_ref, OBSERVABILITY_OWNER)
        and record.reference.digest == content_digest(record, OBSERVABILITY_FORMAT)
    )


def platform_event_valid(record) -> bool:
    return (
        type(record) is PlatformEventRecord
        and owner_ref(record.reference, OPERABILITY_OWNER)
        and record.reference.revision == '1'
        and _token(record.event_identity)
        and record.reference.identity == record.event_identity
        and type(record.sequence) is int and record.sequence >= 1
        and _token(record.event_class)
        and type(record.severity) is str and record.severity in EVENT_SEVERITIES
        and _ref(record.source_fact_ref)
        and record.source_fact_ref.owner != OPERABILITY_OWNER
        and lineage_valid(record.lineage)
        and owner_ref(record.source_command_ref, OPERABILITY_OWNER)
        and record.reference.digest == content_digest(record, OPERABILITY_FORMAT)
    )


def operability_procedure_valid(record) -> bool:
    return (
        type(record) is OperabilityProcedureRecord
        and owner_ref(record.reference, OPERABILITY_OWNER)
        and record.reference.revision == '1'
        and _token(record.procedure_identity)
        and record.reference.identity == record.procedure_identity
        and _token(record.target_component)
        and type(record.requires_approval) is bool
        and type(record.dry_run_supported) is bool
        and lineage_valid(record.lineage)
        and owner_ref(record.source_command_ref, OPERABILITY_OWNER)
        and record.reference.digest == content_digest(record, OPERABILITY_FORMAT)
    )


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProposeHandoffCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    handoff_identity: str
    resource_ref: Ref
    lease_ref: Ref
    from_holder_ref: Ref
    to_holder_ref: Ref
    fence_token: int
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class ResolveHandoffCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    handoff_identity: str
    target_state: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class IssueReliabilityProfileCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    profile_identity: str
    source_route: str
    destination_route: str
    delivery_guarantee: str
    max_attempts: int
    retry_budget_ms: int
    dead_letter_required: bool
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeReliabilityProfileCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    profile_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class IssueObservabilityPolicyCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    policy_identity: str
    stream_class: str
    sampling_bps: int
    redacted_fields: tuple
    retention_days: int
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeObservabilityPolicyCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    policy_identity: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class AppendPlatformEventCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    event_identity: str
    event_class: str
    severity: str
    source_fact_ref: Ref
    request: str
    issued_at: int


@dataclass(frozen=True)
class RegisterProcedureCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    procedure_identity: str
    target_component: str
    requires_approval: bool
    dry_run_supported: bool
    request: str
    issued_at: int


# ---------------------------------------------------------------------------
# Shared Base Store for Independent B15/B16/B17 Authorities
# ---------------------------------------------------------------------------


class _BaseOpsStore:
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

    def _output_identities(self, command, receipt: OpsAuthorityReceipt) -> set:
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
                      claimed_identities: set) -> OpsAuthorityReceipt:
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
            'domain_fact_mutated': False,
            'authorization_written': False,
            'transport_executed': False,
            'production_mutated': False,
            'billing_settled': False,
        })
        return OpsAuthorityReceipt(event_ref, kind, command, authorization, target_kind, entity, publication, False)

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
# 1. Resource Handoff Store (B15 resource_handoff_v1)
# ---------------------------------------------------------------------------


class ResourceHandoffStore(_BaseOpsStore):
    OWNER = HANDOFF_OWNER
    FORMAT = HANDOFF_FORMAT
    PREFIX = 'handoff'
    AUTH_CLASS = 'resource-handoff-authorization'
    READ_PURPOSE = 'resource-handoff-current-read'
    RECOVER_PURPOSE = 'resource-handoff-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('handoff',))

    def _command_valid(self, command) -> bool:
        if type(command) not in (ProposeHandoffCommand, ResolveHandoffCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.handoff_identity)
            and command.reference.identity != command.handoff_identity
            and _token(command.reason) and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is ProposeHandoffCommand:
            ok = (
                _ref(command.resource_ref) and _ref(command.lease_ref)
                and _ref(command.from_holder_ref) and _ref(command.to_holder_ref)
                and command.from_holder_ref.identity != command.to_holder_ref.identity
                and type(command.fence_token) is int and command.fence_token >= 1
            )
        else:
            ok = (
                type(command.target_state) is str and command.target_state in ('accepted', 'aborted')
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.handoff_identity
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'handoff-record-content')
        _require(doc['format'] == self.FORMAT, 'handoff-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'ProposeHandoffCommand':
            cmd['resource_ref'] = decode_ref(cmd['resource_ref'])
            cmd['lease_ref'] = decode_ref(cmd['lease_ref'])
            cmd['from_holder_ref'] = decode_ref(cmd['from_holder_ref'])
            cmd['to_holder_ref'] = decode_ref(cmd['to_holder_ref'])
            command = ProposeHandoffCommand(**cmd)
        elif kind == 'ResolveHandoffCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = ResolveHandoffCommand(**cmd)
        else:
            raise ValueError('handoff-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'handoff-time-regression')
        _require(command.reference.identity not in claimed_identities, 'handoff-identity-claimed')
        if type(command) is ProposeHandoffCommand:
            _require(
                command.handoff_identity not in state['handoff']
                and command.handoff_identity not in claimed_identities,
                'handoff-identity-claimed',
            )
            entity = seal_record(ResourceHandoffRecord(
                reference=Ref(self.OWNER, command.handoff_identity, '1', 'sha256:' + ('0' * 64)),
                handoff_identity=command.handoff_identity,
                resource_ref=command.resource_ref,
                lease_ref=command.lease_ref,
                from_holder_ref=command.from_holder_ref,
                to_holder_ref=command.to_holder_ref,
                fence_token=command.fence_token,
                lineage=command.lineage,
                state='proposed',
                reason=command.reason,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            state['handoff'][entity.handoff_identity] = entity
            claimed_identities.update((command.reference.identity, entity.handoff_identity))
            return self._make_receipt(command, authorization, raw, 'resource-handoff-proposed', 'handoff', entity, claimed_identities)
        existing = state['handoff'].get(command.handoff_identity)
        _require(existing is not None, 'handoff-unknown-record')
        _require(existing.reference == command.expected_previous, 'handoff-stale-head')
        _require(existing.state == 'proposed', 'handoff-terminal-immutable')
        entity = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.handoff_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            state=command.target_state,
            reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['handoff'][entity.handoff_identity] = entity
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'resource-handoff-resolved', 'handoff', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization]
        if type(command) is ProposeHandoffCommand:
            refs.extend((command.resource_ref, command.lease_ref, command.from_holder_ref, command.to_holder_ref))
        return refs

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is ProposeHandoffCommand:
            outputs.add(command.handoff_identity)
        return outputs

    def propose_handoff(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is ProposeHandoffCommand and type(selected) is ProposeHandoffCommand,
                 'handoff-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='resource-handoff-propose', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def resolve_handoff(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is ResolveHandoffCommand and type(selected) is ResolveHandoffCommand,
                 'handoff-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='resource-handoff-resolve', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 2. Reliability Profile Authority Store (B16 reliability_v1)
# ---------------------------------------------------------------------------


class ReliabilityProfileStore(_BaseOpsStore):
    OWNER = RELIABILITY_OWNER
    FORMAT = RELIABILITY_FORMAT
    PREFIX = 'relprof'
    AUTH_CLASS = 'reliability-profile-authorization'
    READ_PURPOSE = 'reliability-profile-current-read'
    RECOVER_PURPOSE = 'reliability-profile-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('profile',))

    def _command_valid(self, command) -> bool:
        if type(command) not in (IssueReliabilityProfileCommand, RevokeReliabilityProfileCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.profile_identity)
            and command.reference.identity != command.profile_identity
            and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is IssueReliabilityProfileCommand:
            ok = (
                _token(command.source_route) and _token(command.destination_route)
                and command.source_route != command.destination_route
                and type(command.delivery_guarantee) is str and command.delivery_guarantee in DELIVERY_GUARANTEES
                and type(command.max_attempts) is int and 1 <= command.max_attempts <= 100
                and type(command.retry_budget_ms) is int and 1 <= command.retry_budget_ms <= 3_600_000
                and type(command.dead_letter_required) is bool
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        else:
            ok = (
                _token(command.reason)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.profile_identity
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'relprof-record-content')
        _require(doc['format'] == self.FORMAT, 'relprof-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'IssueReliabilityProfileCommand':
            command = IssueReliabilityProfileCommand(**cmd)
        elif kind == 'RevokeReliabilityProfileCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = RevokeReliabilityProfileCommand(**cmd)
        else:
            raise ValueError('relprof-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'relprof-time-regression')
        _require(command.reference.identity not in claimed_identities, 'relprof-identity-claimed')
        if type(command) is IssueReliabilityProfileCommand:
            _require(
                command.profile_identity not in state['profile']
                and command.profile_identity not in claimed_identities,
                'relprof-identity-claimed',
            )
            entity = seal_record(ReliabilityProfile(
                reference=Ref(self.OWNER, command.profile_identity, '1', 'sha256:' + ('0' * 64)),
                profile_identity=command.profile_identity,
                source_route=command.source_route,
                destination_route=command.destination_route,
                delivery_guarantee=command.delivery_guarantee,
                max_attempts=command.max_attempts,
                retry_budget_ms=command.retry_budget_ms,
                dead_letter_required=command.dead_letter_required,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            state['profile'][entity.profile_identity] = entity
            claimed_identities.update((command.reference.identity, entity.profile_identity))
            return self._make_receipt(command, authorization, raw, 'reliability-profile-issued', 'profile', entity, claimed_identities)
        existing = state['profile'].get(command.profile_identity)
        _require(existing is not None, 'relprof-unknown-profile')
        _require(existing.reference == command.expected_previous, 'relprof-stale-head')
        _require(not existing.revoked, 'relprof-already-revoked')
        entity = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.profile_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['profile'][entity.profile_identity] = entity
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'reliability-profile-revoked', 'profile', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        return [command.scope, command.authority, authorization]

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is IssueReliabilityProfileCommand:
            outputs.add(command.profile_identity)
        return outputs

    def _validate_current_read(self, target_kind, current, now):
        _require(not current.revoked, 'relprof-read-revoked')
        _require(window_active(current.valid_from, current.expires_at, now), 'relprof-read-window-inactive')

    def issue_profile(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is IssueReliabilityProfileCommand and type(selected) is IssueReliabilityProfileCommand,
                 'relprof-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='reliability-profile-issue', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_profile(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeReliabilityProfileCommand and type(selected) is RevokeReliabilityProfileCommand,
                 'relprof-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='reliability-profile-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 3. Observability Policy Authority Store (B17 observability_v1)
# ---------------------------------------------------------------------------


class ObservabilityPolicyStore(_BaseOpsStore):
    OWNER = OBSERVABILITY_OWNER
    FORMAT = OBSERVABILITY_FORMAT
    PREFIX = 'obspol'
    AUTH_CLASS = 'observability-policy-authorization'
    READ_PURPOSE = 'observability-policy-current-read'
    RECOVER_PURPOSE = 'observability-policy-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('policy',))

    def _command_valid(self, command) -> bool:
        if type(command) not in (IssueObservabilityPolicyCommand, RevokeObservabilityPolicyCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.policy_identity)
            and command.reference.identity != command.policy_identity
            and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is IssueObservabilityPolicyCommand:
            ok = (
                type(command.stream_class) is str and command.stream_class in STREAM_CLASSES
                and type(command.sampling_bps) is int and 0 <= command.sampling_bps <= 10_000
                and token_tuple_valid(command.redacted_fields, allow_empty=True)
                and type(command.retention_days) is int and 1 <= command.retention_days <= 3650
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        else:
            ok = (
                _token(command.reason)
                and owner_ref(command.expected_previous, self.OWNER)
                and command.expected_previous.identity == command.policy_identity
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'obspol-record-content')
        _require(doc['format'] == self.FORMAT, 'obspol-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'IssueObservabilityPolicyCommand':
            cmd['redacted_fields'] = tuple(cmd['redacted_fields'])
            command = IssueObservabilityPolicyCommand(**cmd)
        elif kind == 'RevokeObservabilityPolicyCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = RevokeObservabilityPolicyCommand(**cmd)
        else:
            raise ValueError('obspol-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'obspol-time-regression')
        _require(command.reference.identity not in claimed_identities, 'obspol-identity-claimed')
        if type(command) is IssueObservabilityPolicyCommand:
            _require(
                command.policy_identity not in state['policy']
                and command.policy_identity not in claimed_identities,
                'obspol-identity-claimed',
            )
            entity = seal_record(ObservabilityPolicy(
                reference=Ref(self.OWNER, command.policy_identity, '1', 'sha256:' + ('0' * 64)),
                policy_identity=command.policy_identity,
                stream_class=command.stream_class,
                sampling_bps=command.sampling_bps,
                redacted_fields=command.redacted_fields,
                retention_days=command.retention_days,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            state['policy'][entity.policy_identity] = entity
            claimed_identities.update((command.reference.identity, entity.policy_identity))
            return self._make_receipt(command, authorization, raw, 'observability-policy-issued', 'policy', entity, claimed_identities)
        existing = state['policy'].get(command.policy_identity)
        _require(existing is not None, 'obspol-unknown-policy')
        _require(existing.reference == command.expected_previous, 'obspol-stale-head')
        _require(not existing.revoked, 'obspol-already-revoked')
        entity = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.policy_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['policy'][entity.policy_identity] = entity
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'observability-policy-revoked', 'policy', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        return [command.scope, command.authority, authorization]

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is IssueObservabilityPolicyCommand:
            outputs.add(command.policy_identity)
        return outputs

    def _validate_current_read(self, target_kind, current, now):
        _require(not current.revoked, 'obspol-read-revoked')
        _require(window_active(current.valid_from, current.expires_at, now), 'obspol-read-window-inactive')

    def issue_policy(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is IssueObservabilityPolicyCommand and type(selected) is IssueObservabilityPolicyCommand,
                 'obspol-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='observability-policy-issue', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_policy(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeObservabilityPolicyCommand and type(selected) is RevokeObservabilityPolicyCommand,
                 'obspol-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='observability-policy-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 4. Platform Event & Operability Authority Store (B17 operability_v1)
# ---------------------------------------------------------------------------


class PlatformOperabilityStore(_BaseOpsStore):
    OWNER = OPERABILITY_OWNER
    FORMAT = OPERABILITY_FORMAT
    PREFIX = 'oper'
    AUTH_CLASS = 'platform-operability-authorization'
    READ_PURPOSE = 'platform-operability-current-read'
    RECOVER_PURPOSE = 'platform-operability-history-read'
    ALLOWED_TARGET_KINDS = frozenset(('event', 'procedure'))

    def _command_valid(self, command) -> bool:
        if type(command) not in (AppendPlatformEventCommand, RegisterProcedureCommand):
            return False
        common = (
            owner_ref(command.reference, self.OWNER) and command.reference.revision == '1'
            and _ref(command.scope) and owner_ref(command.authority, self.OWNER)
            and lineage_valid(command.lineage)
            and _token(command.request) and _tick(command.issued_at)
        )
        if not common:
            return False
        if type(command) is AppendPlatformEventCommand:
            ok = (
                _token(command.event_identity)
                and command.reference.identity != command.event_identity
                and _token(command.event_class)
                and type(command.severity) is str and command.severity in EVENT_SEVERITIES
                and _ref(command.source_fact_ref)
                and command.source_fact_ref.owner != self.OWNER
            )
        else:
            ok = (
                _token(command.procedure_identity)
                and command.reference.identity != command.procedure_identity
                and _token(command.target_component)
                and type(command.requires_approval) is bool
                and type(command.dry_run_supported) is bool
            )
        return ok and command.reference.digest == content_digest(command, self.FORMAT)

    def _decode_event(self, raw: bytes):
        doc = json.loads(raw.decode('ascii'))
        _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
                 'oper-record-content')
        _require(doc['format'] == self.FORMAT, 'oper-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'AppendPlatformEventCommand':
            cmd['source_fact_ref'] = decode_ref(cmd['source_fact_ref'])
            command = AppendPlatformEventCommand(**cmd)
        elif kind == 'RegisterProcedureCommand':
            command = RegisterProcedureCommand(**cmd)
        else:
            raise ValueError('oper-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'oper-time-regression')
        _require(command.reference.identity not in claimed_identities, 'oper-identity-claimed')
        if type(command) is AppendPlatformEventCommand:
            _require(
                command.event_identity not in state['event']
                and command.event_identity not in claimed_identities,
                'oper-identity-claimed',
            )
            next_seq = len(state['event']) + 1
            entity = seal_record(PlatformEventRecord(
                reference=Ref(self.OWNER, command.event_identity, '1', 'sha256:' + ('0' * 64)),
                event_identity=command.event_identity,
                sequence=next_seq,
                event_class=command.event_class,
                severity=command.severity,
                source_fact_ref=command.source_fact_ref,
                lineage=command.lineage,
                source_command_ref=command.reference,
            ), self.FORMAT)
            state['event'][entity.event_identity] = entity
            claimed_identities.update((command.reference.identity, entity.event_identity))
            return self._make_receipt(command, authorization, raw, 'platform-event-appended', 'event', entity, claimed_identities)
        _require(
            command.procedure_identity not in state['procedure']
            and command.procedure_identity not in claimed_identities,
            'oper-identity-claimed',
        )
        entity = seal_record(OperabilityProcedureRecord(
            reference=Ref(self.OWNER, command.procedure_identity, '1', 'sha256:' + ('0' * 64)),
            procedure_identity=command.procedure_identity,
            target_component=command.target_component,
            requires_approval=command.requires_approval,
            dry_run_supported=command.dry_run_supported,
            lineage=command.lineage,
            source_command_ref=command.reference,
        ), self.FORMAT)
        state['procedure'][entity.procedure_identity] = entity
        claimed_identities.update((command.reference.identity, entity.procedure_identity))
        return self._make_receipt(command, authorization, raw, 'operability-procedure-registered', 'procedure', entity, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization]
        if type(command) is AppendPlatformEventCommand:
            refs.append(command.source_fact_ref)
        return refs

    def _output_identities(self, command, receipt):
        ident = command.event_identity if type(command) is AppendPlatformEventCommand else command.procedure_identity
        return {command.reference.identity, receipt.reference.identity, ident}

    def append_event(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is AppendPlatformEventCommand and type(selected) is AppendPlatformEventCommand,
                 'oper-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='platform-event-append', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def register_procedure(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RegisterProcedureCommand and type(selected) is RegisterProcedureCommand,
                 'oper-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='operability-procedure-register', lineage_ref=lineage_ref, now=now, verify=verify,
        )
