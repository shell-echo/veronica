"""Three independent SQLite authority stores for r36 B20 compatibility, evaluation, and production governance."""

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


KERNEL_FREEZE_OWNER = 'BP05 Kernel Freeze Authority'
COMPAT_OWNER = 'BP05 Compatibility Evolution Authority'
EVAL_OWNER = 'BP05 Scenario Evaluation Authority'
PROD_GOV_OWNER = 'BP05 Production Governance Authority'

COMPAT_FORMAT = 'r36-bp05-compatibility-evolution-store-v1'
EVAL_FORMAT = 'r36-bp05-scenario-evaluation-store-v1'
PROD_GOV_FORMAT = 'r36-bp05-production-governance-store-v1'

COMPAT_OUTCOMES = frozenset(('compatible', 'migration_required', 'breaking_blocked', 'unresolved'))
EVAL_OUTCOMES = frozenset(('passed', 'failed', 'blocked', 'unresolved'))
PROD_STAGES = frozenset(('deployment_qualification', 'production_readiness', 'production_approval_request'))
PROD_OUTCOMES = frozenset(('qualified', 'not_qualified', 'blocked', 'unresolved'))

MIN_DEPRECATION_WINDOW_DAYS = 90
MAX_DEPRECATION_WINDOW_DAYS = 3650


@dataclass(frozen=True)
class PostFreezeGovernanceReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    kernel_frozen: bool = field(default=False, init=False)
    formal_gate_executed: bool = field(default=False, init=False)
    deployment_executed: bool = field(default=False, init=False)
    production_ready: bool = field(default=False, init=False)
    production_approved: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# State Records & Self-Sealed Validators
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CompatibilityAssessmentRecord:
    reference: Ref
    assessment_identity: str
    subject_ref: Ref
    source_version: str
    target_version: str
    source_digest: str
    target_digest: str
    deprecation_window_days: int
    all_registered_consumers_migrated: bool
    sunset_eligible: bool
    breaking_changes: tuple
    outcome: str
    lineage: DataLineage
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class EvaluationDecisionRecord:
    reference: Ref
    evaluation_identity: str
    subject_ref: Ref
    freeze_decision_ref: Ref
    environment_ref: Ref
    witness_evidence_ref: Ref
    evaluation_scope: str
    executed_cases: int
    failed_cases: int
    unresolved_cases: int
    blocking_findings: tuple
    outcome: str
    lineage: DataLineage
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class ProductionQualificationRecord:
    reference: Ref
    qualification_identity: str
    stage: str
    subject_ref: Ref
    freeze_decision_ref: Ref
    evaluation_ref: Ref
    compatibility_ref: Ref
    open_blockers: tuple
    outcome: str
    lineage: DataLineage
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def _optional_token_tuple(values) -> bool:
    return (
        type(values) is tuple
        and len(values) <= 32
        and all(_token(item) for item in values)
        and len(set(values)) == len(values)
    )


def _sha256_token(value) -> bool:
    return (
        type(value) is str
        and value.startswith('sha256:')
        and len(value) == 71
        and all(ch in '0123456789abcdef' for ch in value[7:])
    )


def _compat_rules_valid(
    source_version,
    target_version,
    source_digest,
    target_digest,
    deprecation_window_days,
    all_registered_consumers_migrated,
    sunset_eligible,
    breaking_changes,
    outcome,
) -> bool:
    if not (_token(source_version) and _token(target_version)):
        return False
    if not (_sha256_token(source_digest) and _sha256_token(target_digest)):
        return False
    if type(deprecation_window_days) is not int or not (
        MIN_DEPRECATION_WINDOW_DAYS <= deprecation_window_days <= MAX_DEPRECATION_WINDOW_DAYS
    ):
        return False
    if type(all_registered_consumers_migrated) is not bool or type(sunset_eligible) is not bool:
        return False
    if not _optional_token_tuple(breaking_changes) or outcome not in COMPAT_OUTCOMES:
        return False
    if source_version == target_version and source_digest != target_digest:
        return False
    if breaking_changes and (outcome == 'compatible' or source_version == target_version):
        return False
    if sunset_eligible and (
        not all_registered_consumers_migrated or outcome in ('breaking_blocked', 'unresolved')
    ):
        return False
    return True


def compatibility_assessment_valid(record) -> bool:
    if type(record) is not CompatibilityAssessmentRecord or not owner_ref(record.reference, COMPAT_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, COMPAT_OWNER)
            and record.previous_ref.identity == record.assessment_identity
            and record.revoked is True
        )
    )
    return (
        rev_ok
        and record.reference.identity == record.assessment_identity
        and _token(record.assessment_identity)
        and _ref(record.subject_ref)
        and record.subject_ref.owner != COMPAT_OWNER
        and _compat_rules_valid(
            record.source_version,
            record.target_version,
            record.source_digest,
            record.target_digest,
            record.deprecation_window_days,
            record.all_registered_consumers_migrated,
            record.sunset_eligible,
            record.breaking_changes,
            record.outcome,
        )
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and ((record.revoked is False and record.revocation_reason is None)
             or (record.revoked is True and _token(record.revocation_reason)))
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, COMPAT_FORMAT)
    )


def _eval_rules_valid(
    evaluation_scope,
    executed_cases,
    failed_cases,
    unresolved_cases,
    blocking_findings,
    outcome,
) -> bool:
    if not _token(evaluation_scope) or outcome not in EVAL_OUTCOMES:
        return False
    if not (
        type(executed_cases) is int
        and type(failed_cases) is int
        and type(unresolved_cases) is int
        and executed_cases >= 0
        and failed_cases >= 0
        and unresolved_cases >= 0
        and failed_cases + unresolved_cases <= executed_cases
    ):
        return False
    if not _optional_token_tuple(blocking_findings):
        return False
    if outcome == 'passed' and (
        executed_cases < 1 or failed_cases != 0 or unresolved_cases != 0 or len(blocking_findings) > 0
    ):
        return False
    return True


def evaluation_decision_valid(record) -> bool:
    if type(record) is not EvaluationDecisionRecord or not owner_ref(record.reference, EVAL_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, EVAL_OWNER)
            and record.previous_ref.identity == record.evaluation_identity
            and record.revoked is True
        )
    )
    return (
        rev_ok
        and record.reference.identity == record.evaluation_identity
        and _token(record.evaluation_identity)
        and _ref(record.subject_ref)
        and record.subject_ref.owner != EVAL_OWNER
        and owner_ref(record.freeze_decision_ref, KERNEL_FREEZE_OWNER)
        and _ref(record.environment_ref)
        and record.environment_ref.owner != EVAL_OWNER
        and _ref(record.witness_evidence_ref)
        and record.witness_evidence_ref.owner != EVAL_OWNER
        and _eval_rules_valid(
            record.evaluation_scope,
            record.executed_cases,
            record.failed_cases,
            record.unresolved_cases,
            record.blocking_findings,
            record.outcome,
        )
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and ((record.revoked is False and record.revocation_reason is None)
             or (record.revoked is True and _token(record.revocation_reason)))
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, EVAL_FORMAT)
    )


def _prod_rules_valid(stage, open_blockers, outcome) -> bool:
    if stage not in PROD_STAGES or outcome not in PROD_OUTCOMES:
        return False
    if not _optional_token_tuple(open_blockers):
        return False
    if outcome == 'qualified' and len(open_blockers) > 0:
        return False
    return True


def production_qualification_valid(record) -> bool:
    if type(record) is not ProductionQualificationRecord or not owner_ref(record.reference, PROD_GOV_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, PROD_GOV_OWNER)
            and record.previous_ref.identity == record.qualification_identity
            and record.revoked is True
        )
    )
    return (
        rev_ok
        and record.reference.identity == record.qualification_identity
        and _token(record.qualification_identity)
        and _ref(record.subject_ref)
        and record.subject_ref.owner != PROD_GOV_OWNER
        and owner_ref(record.freeze_decision_ref, KERNEL_FREEZE_OWNER)
        and owner_ref(record.evaluation_ref, EVAL_OWNER)
        and owner_ref(record.compatibility_ref, COMPAT_OWNER)
        and _prod_rules_valid(record.stage, record.open_blockers, record.outcome)
        and lineage_valid(record.lineage)
        and _tick(record.valid_from)
        and _tick(record.expires_at)
        and record.expires_at > record.valid_from
        and ((record.revoked is False and record.revocation_reason is None)
             or (record.revoked is True and _token(record.revocation_reason)))
        and _ref(record.source_command_ref)
        and record.reference.digest == content_digest(record, PROD_GOV_FORMAT)
    )


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IssueCompatibilityCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    assessment_identity: str
    subject_ref: Ref
    source_version: str
    target_version: str
    source_digest: str
    target_digest: str
    deprecation_window_days: int
    all_registered_consumers_migrated: bool
    sunset_eligible: bool
    breaking_changes: tuple
    outcome: str
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class RevokeCompatibilityCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    assessment_identity: str
    expected_previous: Ref
    reason: str
    issued_at: int


@dataclass(frozen=True)
class IssueEvaluationCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    evaluation_identity: str
    subject_ref: Ref
    freeze_decision_ref: Ref
    environment_ref: Ref
    witness_evidence_ref: Ref
    evaluation_scope: str
    executed_cases: int
    failed_cases: int
    unresolved_cases: int
    blocking_findings: tuple
    outcome: str
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class RevokeEvaluationCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    evaluation_identity: str
    expected_previous: Ref
    reason: str
    issued_at: int


@dataclass(frozen=True)
class IssueProductionQualificationCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    qualification_identity: str
    stage: str
    subject_ref: Ref
    freeze_decision_ref: Ref
    evaluation_ref: Ref
    compatibility_ref: Ref
    open_blockers: tuple
    outcome: str
    valid_from: int
    expires_at: int
    issued_at: int


@dataclass(frozen=True)
class RevokeProductionQualificationCommand:
    reference: Ref
    request: str
    scope: Ref
    authority: Ref
    lineage: DataLineage
    qualification_identity: str
    expected_previous: Ref
    reason: str
    issued_at: int


# ---------------------------------------------------------------------------
# Internal Base SQLite Store (one independent SQLite file per authority)
# ---------------------------------------------------------------------------


class _BasePostFreezeStore:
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

    def _output_identities(self, command, receipt: PostFreezeGovernanceReceipt) -> set:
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
                      claimed_identities: set) -> PostFreezeGovernanceReceipt:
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
            'kernel_frozen': False,
            'formal_gate_executed': False,
            'deployment_executed': False,
            'production_ready': False,
            'production_approved': False,
        })
        return PostFreezeGovernanceReceipt(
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
        _require(not current.revoked, self.PREFIX + '-revoked')
        _require(window_active(current.valid_from, current.expires_at, now), self.PREFIX + '-expired')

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
# 1. CompatibilityEvolutionStore (BP05 Compatibility Evolution Authority)
# ---------------------------------------------------------------------------


class CompatibilityEvolutionStore(_BasePostFreezeStore):
    OWNER = COMPAT_OWNER
    FORMAT = COMPAT_FORMAT
    PREFIX = 'compat-evolution'
    AUTH_CLASS = 'bp05-compatibility-authorization'
    READ_PURPOSE = 'bp05-compatibility-current-read'
    RECOVER_PURPOSE = 'bp05-compatibility-recover'
    ALLOWED_TARGET_KINDS = frozenset(('compatibility',))

    def _command_valid(self, command) -> bool:
        if type(command) is IssueCompatibilityCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, COMPAT_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.assessment_identity)
                and _ref(command.subject_ref)
                and command.subject_ref.owner != COMPAT_OWNER
                and _compat_rules_valid(
                    command.source_version,
                    command.target_version,
                    command.source_digest,
                    command.target_digest,
                    command.deprecation_window_days,
                    command.all_registered_consumers_migrated,
                    command.sunset_eligible,
                    command.breaking_changes,
                    command.outcome,
                )
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is RevokeCompatibilityCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, COMPAT_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.assessment_identity)
                and owner_ref(command.expected_previous, COMPAT_OWNER)
                and command.expected_previous.identity == command.assessment_identity
                and _token(command.reason)
                and _tick(command.issued_at)
            )
        return False

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == COMPAT_FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'IssueCompatibilityCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'assessment_identity', 'subject_ref', 'source_version', 'target_version',
                    'source_digest', 'target_digest', 'deprecation_window_days',
                    'all_registered_consumers_migrated', 'sunset_eligible',
                    'breaking_changes', 'outcome', 'valid_from', 'expires_at', 'issued_at',
                }
                and type(cmd['breaking_changes']) is list,
                self.PREFIX + '-cmd-shape',
            )
            command = IssueCompatibilityCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['assessment_identity'],
                decode_ref(cmd['subject_ref']),
                cmd['source_version'],
                cmd['target_version'],
                cmd['source_digest'],
                cmd['target_digest'],
                cmd['deprecation_window_days'],
                cmd['all_registered_consumers_migrated'],
                cmd['sunset_eligible'],
                tuple(cmd['breaking_changes']),
                cmd['outcome'],
                cmd['valid_from'],
                cmd['expires_at'],
                cmd['issued_at'],
            )
            return command, authorization
        if kind == 'RevokeCompatibilityCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'assessment_identity', 'expected_previous', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            command = RevokeCompatibilityCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['assessment_identity'],
                decode_ref(cmd['expected_previous']),
                cmd['reason'],
                cmd['issued_at'],
            )
            return command, authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is IssueCompatibilityCommand:
            return (command.reference, command.subject_ref, authorization)
        return (command.reference, authorization)

    def _output_identities(self, command, receipt: PostFreezeGovernanceReceipt) -> set:
        return {receipt.reference.identity, receipt.entity.reference.identity}

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['compatibility']
        if type(command) is IssueCompatibilityCommand:
            _require(command.assessment_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.assessment_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = CompatibilityAssessmentRecord(
                reference=Ref(COMPAT_OWNER, command.assessment_identity, '1', 'sha256:' + ('0' * 64)),
                assessment_identity=command.assessment_identity,
                subject_ref=command.subject_ref,
                source_version=command.source_version,
                target_version=command.target_version,
                source_digest=command.source_digest,
                target_digest=command.target_digest,
                deprecation_window_days=command.deprecation_window_days,
                all_registered_consumers_migrated=command.all_registered_consumers_migrated,
                sunset_eligible=command.sunset_eligible,
                breaking_changes=command.breaking_changes,
                outcome=command.outcome,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, COMPAT_FORMAT)
            _require(compatibility_assessment_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.assessment_identity)
            bucket[command.assessment_identity] = record
            return self._make_receipt(command, authorization, raw, 'issue_compatibility', 'compatibility', record, claimed_identities)
        prev = bucket.get(command.assessment_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')
        _require(not prev.revoked, self.PREFIX + '-already-revoked')
        draft = replace(
            prev,
            reference=Ref(COMPAT_OWNER, prev.assessment_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, COMPAT_FORMAT)
        _require(compatibility_assessment_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.assessment_identity] = record
        return self._make_receipt(command, authorization, raw, 'revoke_compatibility', 'compatibility', record, claimed_identities)

    def issue_assessment(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is IssueCompatibilityCommand and type(observed) is IssueCompatibilityCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp05-compatibility-issue', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_assessment(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is RevokeCompatibilityCommand and type(observed) is RevokeCompatibilityCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp05-compatibility-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 2. ScenarioEvaluationStore (BP05 Scenario Evaluation Authority)
# ---------------------------------------------------------------------------


class ScenarioEvaluationStore(_BasePostFreezeStore):
    OWNER = EVAL_OWNER
    FORMAT = EVAL_FORMAT
    PREFIX = 'scenario-evaluation'
    AUTH_CLASS = 'bp05-evaluation-authorization'
    READ_PURPOSE = 'bp05-evaluation-current-read'
    RECOVER_PURPOSE = 'bp05-evaluation-recover'
    ALLOWED_TARGET_KINDS = frozenset(('evaluation',))

    def _command_valid(self, command) -> bool:
        if type(command) is IssueEvaluationCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, EVAL_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.evaluation_identity)
                and _ref(command.subject_ref)
                and command.subject_ref.owner != EVAL_OWNER
                and owner_ref(command.freeze_decision_ref, KERNEL_FREEZE_OWNER)
                and _ref(command.environment_ref)
                and command.environment_ref.owner != EVAL_OWNER
                and _ref(command.witness_evidence_ref)
                and command.witness_evidence_ref.owner != EVAL_OWNER
                and _eval_rules_valid(
                    command.evaluation_scope,
                    command.executed_cases,
                    command.failed_cases,
                    command.unresolved_cases,
                    command.blocking_findings,
                    command.outcome,
                )
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is RevokeEvaluationCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, EVAL_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.evaluation_identity)
                and owner_ref(command.expected_previous, EVAL_OWNER)
                and command.expected_previous.identity == command.evaluation_identity
                and _token(command.reason)
                and _tick(command.issued_at)
            )
        return False

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == EVAL_FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'IssueEvaluationCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'evaluation_identity', 'subject_ref', 'freeze_decision_ref',
                    'environment_ref', 'witness_evidence_ref', 'evaluation_scope',
                    'executed_cases', 'failed_cases', 'unresolved_cases',
                    'blocking_findings', 'outcome', 'valid_from', 'expires_at', 'issued_at',
                }
                and type(cmd['blocking_findings']) is list,
                self.PREFIX + '-cmd-shape',
            )
            command = IssueEvaluationCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['evaluation_identity'],
                decode_ref(cmd['subject_ref']),
                decode_ref(cmd['freeze_decision_ref']),
                decode_ref(cmd['environment_ref']),
                decode_ref(cmd['witness_evidence_ref']),
                cmd['evaluation_scope'],
                cmd['executed_cases'],
                cmd['failed_cases'],
                cmd['unresolved_cases'],
                tuple(cmd['blocking_findings']),
                cmd['outcome'],
                cmd['valid_from'],
                cmd['expires_at'],
                cmd['issued_at'],
            )
            return command, authorization
        if kind == 'RevokeEvaluationCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'evaluation_identity', 'expected_previous', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            command = RevokeEvaluationCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['evaluation_identity'],
                decode_ref(cmd['expected_previous']),
                cmd['reason'],
                cmd['issued_at'],
            )
            return command, authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is IssueEvaluationCommand:
            return (
                command.reference,
                command.subject_ref,
                command.freeze_decision_ref,
                command.environment_ref,
                command.witness_evidence_ref,
                authorization,
            )
        return (command.reference, authorization)

    def _output_identities(self, command, receipt: PostFreezeGovernanceReceipt) -> set:
        return {receipt.reference.identity, receipt.entity.reference.identity}

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['evaluation']
        if type(command) is IssueEvaluationCommand:
            _require(command.evaluation_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.evaluation_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = EvaluationDecisionRecord(
                reference=Ref(EVAL_OWNER, command.evaluation_identity, '1', 'sha256:' + ('0' * 64)),
                evaluation_identity=command.evaluation_identity,
                subject_ref=command.subject_ref,
                freeze_decision_ref=command.freeze_decision_ref,
                environment_ref=command.environment_ref,
                witness_evidence_ref=command.witness_evidence_ref,
                evaluation_scope=command.evaluation_scope,
                executed_cases=command.executed_cases,
                failed_cases=command.failed_cases,
                unresolved_cases=command.unresolved_cases,
                blocking_findings=command.blocking_findings,
                outcome=command.outcome,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, EVAL_FORMAT)
            _require(evaluation_decision_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.evaluation_identity)
            bucket[command.evaluation_identity] = record
            return self._make_receipt(command, authorization, raw, 'issue_evaluation', 'evaluation', record, claimed_identities)
        prev = bucket.get(command.evaluation_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')
        _require(not prev.revoked, self.PREFIX + '-already-revoked')
        draft = replace(
            prev,
            reference=Ref(EVAL_OWNER, prev.evaluation_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, EVAL_FORMAT)
        _require(evaluation_decision_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.evaluation_identity] = record
        return self._make_receipt(command, authorization, raw, 'revoke_evaluation', 'evaluation', record, claimed_identities)

    def issue_evaluation(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is IssueEvaluationCommand and type(observed) is IssueEvaluationCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp05-evaluation-issue', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_evaluation(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(type(selected) is RevokeEvaluationCommand and type(observed) is RevokeEvaluationCommand,
                 self.PREFIX + '-command-type')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp05-evaluation-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 3. ProductionGovernanceStore (BP05 Production Governance Authority)
# ---------------------------------------------------------------------------


class ProductionGovernanceStore(_BasePostFreezeStore):
    OWNER = PROD_GOV_OWNER
    FORMAT = PROD_GOV_FORMAT
    PREFIX = 'production-governance'
    AUTH_CLASS = 'bp05-production-gov-authorization'
    READ_PURPOSE = 'bp05-production-gov-current-read'
    RECOVER_PURPOSE = 'bp05-production-gov-recover'
    ALLOWED_TARGET_KINDS = frozenset(('qualification',))

    def _command_valid(self, command) -> bool:
        if type(command) is IssueProductionQualificationCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, PROD_GOV_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.qualification_identity)
                and _ref(command.subject_ref)
                and command.subject_ref.owner != PROD_GOV_OWNER
                and owner_ref(command.freeze_decision_ref, KERNEL_FREEZE_OWNER)
                and owner_ref(command.evaluation_ref, EVAL_OWNER)
                and owner_ref(command.compatibility_ref, COMPAT_OWNER)
                and _prod_rules_valid(command.stage, command.open_blockers, command.outcome)
                and _tick(command.valid_from)
                and _tick(command.expires_at)
                and _tick(command.issued_at)
                and command.expires_at > command.valid_from
                and window_active(command.valid_from, command.expires_at, command.issued_at)
            )
        if type(command) is RevokeProductionQualificationCommand:
            return (
                _ref(command.reference)
                and _token(command.request)
                and _ref(command.scope)
                and owner_ref(command.authority, PROD_GOV_OWNER)
                and lineage_valid(command.lineage)
                and _token(command.qualification_identity)
                and owner_ref(command.expected_previous, PROD_GOV_OWNER)
                and command.expected_previous.identity == command.qualification_identity
                and _token(command.reason)
                and _tick(command.issued_at)
            )
        return False

    def _decode_event(self, raw: bytes):
        data = json.loads(raw.decode('utf-8'))
        _require(
            type(data) is dict
            and set(data) == {'format', 'kind', 'command', 'authorization'}
            and data['format'] == PROD_GOV_FORMAT,
            self.PREFIX + '-envelope',
        )
        authorization = decode_ref(data['authorization'])
        kind = data['kind']
        cmd = data['command']
        _require(type(cmd) is dict, self.PREFIX + '-cmd-dict')
        if kind == 'IssueProductionQualificationCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'qualification_identity', 'stage', 'subject_ref', 'freeze_decision_ref',
                    'evaluation_ref', 'compatibility_ref', 'open_blockers', 'outcome',
                    'valid_from', 'expires_at', 'issued_at',
                }
                and type(cmd['open_blockers']) is list,
                self.PREFIX + '-cmd-shape',
            )
            command = IssueProductionQualificationCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['qualification_identity'],
                cmd['stage'],
                decode_ref(cmd['subject_ref']),
                decode_ref(cmd['freeze_decision_ref']),
                decode_ref(cmd['evaluation_ref']),
                decode_ref(cmd['compatibility_ref']),
                tuple(cmd['open_blockers']),
                cmd['outcome'],
                cmd['valid_from'],
                cmd['expires_at'],
                cmd['issued_at'],
            )
            return command, authorization
        if kind == 'RevokeProductionQualificationCommand':
            _require(
                set(cmd) == {
                    'reference', 'request', 'scope', 'authority', 'lineage',
                    'qualification_identity', 'expected_previous', 'reason', 'issued_at',
                },
                self.PREFIX + '-cmd-shape',
            )
            command = RevokeProductionQualificationCommand(
                decode_ref(cmd['reference']),
                cmd['request'],
                decode_ref(cmd['scope']),
                decode_ref(cmd['authority']),
                decode_lineage(cmd['lineage']),
                cmd['qualification_identity'],
                decode_ref(cmd['expected_previous']),
                cmd['reason'],
                cmd['issued_at'],
            )
            return command, authorization
        raise ValueError(self.PREFIX + '-unknown-kind')

    def _external_input_refs(self, command, authorization: Ref):
        if type(command) is IssueProductionQualificationCommand:
            return (
                command.reference,
                command.subject_ref,
                command.freeze_decision_ref,
                command.evaluation_ref,
                command.compatibility_ref,
                authorization,
            )
        return (command.reference, authorization)

    def _output_identities(self, command, receipt: PostFreezeGovernanceReceipt) -> set:
        return {receipt.reference.identity, receipt.entity.reference.identity}

    def _apply_step(self, command, authorization: Ref, raw: bytes, state: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or command.issued_at >= last_issued_at, self.PREFIX + '-monotonic-time')
        bucket = state['qualification']
        if type(command) is IssueProductionQualificationCommand:
            _require(command.qualification_identity not in bucket, self.PREFIX + '-already-exists')
            _require(command.qualification_identity not in claimed_identities, self.PREFIX + '-identity-claimed')
            draft = ProductionQualificationRecord(
                reference=Ref(PROD_GOV_OWNER, command.qualification_identity, '1', 'sha256:' + ('0' * 64)),
                qualification_identity=command.qualification_identity,
                stage=command.stage,
                subject_ref=command.subject_ref,
                freeze_decision_ref=command.freeze_decision_ref,
                evaluation_ref=command.evaluation_ref,
                compatibility_ref=command.compatibility_ref,
                open_blockers=command.open_blockers,
                outcome=command.outcome,
                lineage=command.lineage,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            )
            record = seal_record(draft, PROD_GOV_FORMAT)
            _require(production_qualification_valid(record), self.PREFIX + '-record-invalid')
            claimed_identities.add(command.qualification_identity)
            bucket[command.qualification_identity] = record
            return self._make_receipt(command, authorization, raw, 'issue_qualification', 'qualification', record, claimed_identities)
        prev = bucket.get(command.qualification_identity)
        _require(prev is not None and prev.reference == command.expected_previous, self.PREFIX + '-prev-mismatch')
        _require(not prev.revoked, self.PREFIX + '-already-revoked')
        draft = replace(
            prev,
            reference=Ref(PROD_GOV_OWNER, prev.qualification_identity, str(next_rev(prev.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=prev.reference,
            source_command_ref=command.reference,
        )
        record = seal_record(draft, PROD_GOV_FORMAT)
        _require(production_qualification_valid(record), self.PREFIX + '-record-invalid')
        bucket[command.qualification_identity] = record
        return self._make_receipt(command, authorization, raw, 'revoke_qualification', 'qualification', record, claimed_identities)

    def issue_qualification(
        self,
        *,
        selected,
        observed,
        evaluation: EvaluationDecisionRecord,
        compatibility: CompatibilityAssessmentRecord,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(
            type(selected) is IssueProductionQualificationCommand
            and type(observed) is IssueProductionQualificationCommand,
            self.PREFIX + '-command-type',
        )
        _require(evaluation_decision_valid(evaluation), self.PREFIX + '-eval-invalid')
        _require(evaluation.reference == observed.evaluation_ref, self.PREFIX + '-eval-ref-mismatch')
        _require(evaluation.subject_ref == observed.subject_ref, self.PREFIX + '-eval-subject-mismatch')
        _require(evaluation.freeze_decision_ref == observed.freeze_decision_ref, self.PREFIX + '-eval-freeze-mismatch')
        _require(evaluation.lineage == self._lineage, self.PREFIX + '-eval-lineage-mismatch')
        _require(not evaluation.revoked, self.PREFIX + '-eval-revoked')
        _require(window_active(evaluation.valid_from, evaluation.expires_at, now), self.PREFIX + '-eval-expired')

        _require(compatibility_assessment_valid(compatibility), self.PREFIX + '-compat-invalid')
        _require(compatibility.reference == observed.compatibility_ref, self.PREFIX + '-compat-ref-mismatch')
        _require(compatibility.subject_ref == observed.subject_ref, self.PREFIX + '-compat-subject-mismatch')
        _require(compatibility.lineage == self._lineage, self.PREFIX + '-compat-lineage-mismatch')
        _require(not compatibility.revoked, self.PREFIX + '-compat-revoked')
        _require(window_active(compatibility.valid_from, compatibility.expires_at, now), self.PREFIX + '-compat-expired')

        if observed.outcome == 'qualified':
            _require(evaluation.outcome == 'passed', self.PREFIX + '-qualified-requires-eval-passed')
            _require(
                compatibility.outcome in ('compatible', 'migration_required'),
                self.PREFIX + '-qualified-requires-compat',
            )

        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp05-production-gov-issue', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_qualification(self, *, selected, observed, authorization, auth_frame, lineage_ref: Ref, now: int, verify):
        _require(
            type(selected) is RevokeProductionQualificationCommand
            and type(observed) is RevokeProductionQualificationCommand,
            self.PREFIX + '-command-type',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='bp05-production-gov-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )
