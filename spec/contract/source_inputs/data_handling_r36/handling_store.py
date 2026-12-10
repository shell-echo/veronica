"""Independent SQLite stores for BP03R2 Data Handling and Privacy Access authorities."""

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
from evidence_trust_r36.model import Ref, _ref, _token, _window
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from data_handling_r36.common import (
    BP03_AUTH_OWNER,
    CLASSIFICATION_TIERS,
    CONSENT_OWNER,
    DECISION_OUTCOMES,
    HANDLING_OWNER,
    PRIVACY_OWNER,
    ConsentProjection,
    DataLineage,
    MAX_EVENTS,
    MAX_RECORD,
    action_auth_valid,
    consent_projection_valid,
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


HANDLING_FORMAT = 'r36-bp03r2-data-handling-store-v1'
PRIVACY_FORMAT = 'r36-bp03r2-privacy-access-store-v1'

HANDLING_ISSUE_PURPOSE = 'data-handling-decision-issue'
HANDLING_REVOKE_PURPOSE = 'data-handling-decision-revoke'
HANDLING_READ_PURPOSE = 'data-handling-decision-current-read'
HANDLING_RECOVER_PURPOSE = 'data-handling-decision-history-read'

PRIVACY_ISSUE_PURPOSE = 'privacy-access-decision-issue'
PRIVACY_REVOKE_PURPOSE = 'privacy-access-decision-revoke'
PRIVACY_READ_PURPOSE = 'privacy-access-decision-current-read'
PRIVACY_RECOVER_PURPOSE = 'privacy-access-decision-history-read'


@dataclass(frozen=True)
class IssueHandlingDecisionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    subject_ref: Ref
    classification_tier: str
    allowed_purposes: tuple
    redaction_fields: tuple
    outcome: str
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeHandlingDecisionCommand:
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
class DataHandlingDecision:
    reference: Ref
    decision_identity: str
    subject_ref: Ref
    classification_tier: str
    allowed_purposes: tuple
    redaction_fields: tuple
    lineage: DataLineage
    outcome: str
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def handling_decision_valid(record) -> bool:
    return (
        type(record) is DataHandlingDecision
        and owner_ref(record.reference, HANDLING_OWNER)
        and _token(record.decision_identity)
        and record.reference.identity == record.decision_identity
        and _ref(record.subject_ref)
        and type(record.classification_tier) is str
        and record.classification_tier in CLASSIFICATION_TIERS
        and type(record.outcome) is str
        and record.outcome in DECISION_OUTCOMES
        and token_tuple_valid(record.allowed_purposes, allow_empty=(record.outcome != 'permitted'))
        and token_tuple_valid(record.redaction_fields, allow_empty=True)
        and (
            record.classification_tier != 'restricted'
            or record.outcome != 'permitted'
            or len(record.redaction_fields) > 0
        )
        and lineage_valid(record.lineage)
        and _window(record.valid_from, record.expires_at)
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and (record.previous_ref is None or owner_ref(record.previous_ref, HANDLING_OWNER))
        and owner_ref(record.source_command_ref, HANDLING_OWNER)
        and record.reference.digest == content_digest(record, HANDLING_FORMAT)
    )


@dataclass(frozen=True)
class HandlingReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    decision: DataHandlingDecision
    publication: bytes
    historical: bool
    read_policy_issued: bool = field(default=False, init=False)
    oad_disposition_issued: bool = field(default=False, init=False)
    deletion_executed_locally: bool = field(default=False, init=False)
    export_transmitted_locally: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


def _handling_command_valid(command) -> bool:
    if type(command) not in (IssueHandlingDecisionCommand, RevokeHandlingDecisionCommand):
        return False
    common = (
        owner_ref(command.reference, HANDLING_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, HANDLING_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.decision_identity)
        and _token(command.request)
        and _tick(command.issued_at)
        and command.reference.identity != command.decision_identity
    )
    if not common:
        return False
    if type(command) is IssueHandlingDecisionCommand:
        ok = (
            _ref(command.subject_ref)
            and type(command.classification_tier) is str
            and command.classification_tier in CLASSIFICATION_TIERS
            and type(command.outcome) is str
            and command.outcome in DECISION_OUTCOMES
            and token_tuple_valid(command.allowed_purposes, allow_empty=(command.outcome != 'permitted'))
            and token_tuple_valid(command.redaction_fields, allow_empty=True)
            and _window(command.valid_from, command.expires_at)
            and (
                command.classification_tier != 'restricted'
                or command.outcome != 'permitted'
                or len(command.redaction_fields) > 0
            )
        )
    else:
        ok = (
            _token(command.reason)
            and owner_ref(command.expected_previous, HANDLING_OWNER)
            and command.expected_previous.identity == command.decision_identity
        )
    return ok and command.reference.digest == content_digest(command, HANDLING_FORMAT)


def _encode_handling_event(command, authorization: Ref) -> bytes:
    return canonical_json({
        'format': HANDLING_FORMAT,
        'kind': type(command).__name__,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_handling_event(raw: bytes):
    doc = json.loads(raw.decode('ascii'))
    _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
             'handling-record-content')
    _require(doc['format'] == HANDLING_FORMAT, 'handling-record-content')
    kind = doc['kind']
    cmd = dict(doc['command'])
    cmd['reference'] = decode_ref(cmd['reference'])
    cmd['scope'] = decode_ref(cmd['scope'])
    cmd['authority'] = decode_ref(cmd['authority'])
    cmd['lineage'] = decode_lineage(cmd['lineage'])
    if kind == 'IssueHandlingDecisionCommand':
        cmd['subject_ref'] = decode_ref(cmd['subject_ref'])
        cmd['allowed_purposes'] = tuple(cmd['allowed_purposes'])
        cmd['redaction_fields'] = tuple(cmd['redaction_fields'])
        command = IssueHandlingDecisionCommand(**cmd)
    elif kind == 'RevokeHandlingDecisionCommand':
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = RevokeHandlingDecisionCommand(**cmd)
    else:
        raise ValueError('handling-record-kind')
    return command, decode_ref(doc['authorization'])


class DataHandlingStore:
    """Authoritative local SQLite store for BP03R2 Data Handling decisions."""

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False):
        _require(_ref(scope) and owner_ref(authority, HANDLING_OWNER) and lineage_valid(lineage), 'handling-store-init')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = sha256_digest(canonical_json({
            'format': HANDLING_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        }))
        if create:
            with open_b13_tx(self._uri, write=True, create=True, prefix='handling') as db:
                init_b13_tables(db, self._binding, prefix='handling')
        else:
            with open_b13_tx(self._uri, prefix='handling') as db:
                self._history(db)

    def _check_scope(self, command):
        _require(
            _handling_command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            'handling-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, decisions: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'handling-time-regression')
        _require(command.reference.identity not in claimed_identities, 'handling-identity-claimed')
        if type(command) is IssueHandlingDecisionCommand:
            _require(
                command.decision_identity not in decisions
                and command.decision_identity not in claimed_identities,
                'handling-identity-claimed',
            )
            decision = seal_record(DataHandlingDecision(
                reference=Ref(HANDLING_OWNER, command.decision_identity, '1', 'sha256:' + ('0' * 64)),
                decision_identity=command.decision_identity,
                subject_ref=command.subject_ref,
                classification_tier=command.classification_tier,
                allowed_purposes=command.allowed_purposes,
                redaction_fields=command.redaction_fields,
                lineage=command.lineage,
                outcome=command.outcome,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), HANDLING_FORMAT)
            decisions[decision.decision_identity] = decision
            claimed_identities.update((command.reference.identity, decision.decision_identity))
            kind = 'data-handling-decision-issued'
        else:
            existing = decisions.get(command.decision_identity)
            _require(existing is not None, 'handling-unknown-decision')
            _require(existing.reference == command.expected_previous, 'handling-stale-head')
            _require(not existing.revoked, 'handling-already-revoked')
            decision = seal_record(replace(
                existing,
                reference=Ref(
                    HANDLING_OWNER,
                    existing.decision_identity,
                    str(next_rev(existing.reference)),
                    'sha256:' + ('0' * 64),
                ),
                revoked=True,
                revocation_reason=command.reason,
                previous_ref=existing.reference,
                source_command_ref=command.reference,
            ), HANDLING_FORMAT)
            decisions[decision.decision_identity] = decision
            claimed_identities.add(command.reference.identity)
            kind = 'data-handling-decision-revoked'

        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'handling-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(HANDLING_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': HANDLING_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'decision': asdict(decision.reference),
            'outcome': decision.outcome,
            'revoked': decision.revoked,
            'read_policy_issued': False,
            'oad_disposition_issued': False,
            'deletion_executed_locally': False,
            'export_transmitted_locally': False,
            'billing_settled': False,
        })
        return HandlingReceipt(event_ref, kind, command, authorization, decision, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='handling')
        decisions, receipts, claimed_identities = {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_handling_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('handling-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_handling_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'handling-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, decisions, claimed_identities, last_issued_at)
            _require(message == head.publication, 'handling-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = [command.scope, command.authority, authorization]
            if type(command) is IssueHandlingDecisionCommand:
                in_refs.append(command.subject_ref)
            history_inputs.update(r.identity for r in in_refs if r.owner == HANDLING_OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.decision.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'handling-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'handling-store-head')
        return head, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(
            selected == observed and _tick(now) and command.issued_at == now
            and lineage_ref == self._lineage.principal,
            'handling-command-selection',
        )
        _require(
            action_auth_valid(authorization, HANDLING_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'handling-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, 'data-handling-authorization', authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='handling-authorization-proof',
        )
        frames = (auth_frame,)
        with open_b13_tx(self._uri, write=True, prefix='handling') as db:
            _, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'handling-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref), now=now, prefix='handling',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'handling-history-count')
            raw = _encode_handling_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'handling-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, decisions, claimed_identities, last_issued_at)
            outputs = {command.reference.identity, receipt.reference.identity}
            if type(command) is IssueHandlingDecisionCommand:
                outputs.add(command.decision_identity)
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames),
            )))
            new_inputs = {r.identity for r in existing_refs if r.owner == HANDLING_OWNER}
            if type(command) is IssueHandlingDecisionCommand and command.subject_ref.owner == HANDLING_OWNER:
                new_inputs.add(command.subject_ref.identity)
            _require(
                not outputs.intersection(new_inputs) and not claimed_identities.intersection(history_inputs | new_inputs),
                'handling-output-identity-conflict',
            )
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.decision.reference),
                now=now, prefix='handling',
            )
            _require(problem is None, problem)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'handling-commit-integrity')
            return receipt

    def issue_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is IssueHandlingDecisionCommand and type(selected) is IssueHandlingDecisionCommand,
                 'handling-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=HANDLING_ISSUE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeHandlingDecisionCommand and type(selected) is RevokeHandlingDecisionCommand,
                 'handling-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=HANDLING_REVOKE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> DataHandlingDecision:
        _require(
            owner_ref(expected, HANDLING_OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            'handling-read-selection',
        )
        verify_frame(
            frame, expected, 'data-handling-decision-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=HANDLING_READ_PURPOSE,
            verify=verify, reason='handling-read-proof',
        )
        with open_b13_tx(self._uri, prefix='handling') as db:
            _, decisions, _, _, _, history_refs, _ = self._history(db)
            current = decisions.get(expected.identity)
            _require(current is not None and current.reference == expected, 'handling-read-current')
            _require(not current.revoked, 'handling-read-revoked')
            _require(current.outcome == 'permitted', 'handling-read-not-permitted')
            _require(window_active(current.valid_from, current.expires_at, now), 'handling-read-window-inactive')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='handling-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> HandlingReceipt:
        self._check_scope(command)
        _require(
            owner_ref(expected, HANDLING_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and lineage_ref == self._lineage.principal and _tick(now) and now >= command.issued_at,
            'handling-recovery-selection',
        )
        verify_frame(
            frame, expected, 'data-handling-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=HANDLING_RECOVER_PURPOSE,
            verify=verify, reason='handling-recovery-proof',
        )
        with open_b13_tx(self._uri, prefix='handling') as db:
            _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'handling-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='handling-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)


# ---------------------------------------------------------------------------
# Independent BP03R2 Privacy Access Authority Store
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IssuePrivacyDecisionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    subject_ref: Ref
    purpose: str
    consent_ref: Ref
    handling_ref: Ref
    outcome: str
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokePrivacyDecisionCommand:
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
class PrivacyAccessDecision:
    reference: Ref
    decision_identity: str
    subject_ref: Ref
    purpose: str
    consent_ref: Ref
    handling_ref: Ref
    lineage: DataLineage
    outcome: str
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def privacy_decision_valid(record) -> bool:
    return (
        type(record) is PrivacyAccessDecision
        and owner_ref(record.reference, PRIVACY_OWNER)
        and _token(record.decision_identity)
        and record.reference.identity == record.decision_identity
        and _ref(record.subject_ref)
        and _token(record.purpose)
        and owner_ref(record.consent_ref, CONSENT_OWNER)
        and owner_ref(record.handling_ref, HANDLING_OWNER)
        and lineage_valid(record.lineage)
        and type(record.outcome) is str
        and record.outcome in DECISION_OUTCOMES
        and _window(record.valid_from, record.expires_at)
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and (record.previous_ref is None or owner_ref(record.previous_ref, PRIVACY_OWNER))
        and owner_ref(record.source_command_ref, PRIVACY_OWNER)
        and record.reference.digest == content_digest(record, PRIVACY_FORMAT)
    )


@dataclass(frozen=True)
class PrivacyReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    decision: PrivacyAccessDecision
    publication: bytes
    historical: bool
    read_policy_issued: bool = field(default=False, init=False)
    oad_disposition_issued: bool = field(default=False, init=False)
    consent_current_substituted: bool = field(default=False, init=False)
    deletion_executed_locally: bool = field(default=False, init=False)
    export_transmitted_locally: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


def _privacy_command_valid(command) -> bool:
    if type(command) not in (IssuePrivacyDecisionCommand, RevokePrivacyDecisionCommand):
        return False
    common = (
        owner_ref(command.reference, PRIVACY_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, PRIVACY_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.decision_identity)
        and _token(command.request)
        and _tick(command.issued_at)
        and command.reference.identity != command.decision_identity
    )
    if not common:
        return False
    if type(command) is IssuePrivacyDecisionCommand:
        ok = (
            _ref(command.subject_ref)
            and _token(command.purpose)
            and owner_ref(command.consent_ref, CONSENT_OWNER)
            and owner_ref(command.handling_ref, HANDLING_OWNER)
            and type(command.outcome) is str
            and command.outcome in DECISION_OUTCOMES
            and _window(command.valid_from, command.expires_at)
        )
    else:
        ok = (
            _token(command.reason)
            and owner_ref(command.expected_previous, PRIVACY_OWNER)
            and command.expected_previous.identity == command.decision_identity
        )
    return ok and command.reference.digest == content_digest(command, PRIVACY_FORMAT)


def _encode_privacy_event(command, authorization: Ref) -> bytes:
    return canonical_json({
        'format': PRIVACY_FORMAT,
        'kind': type(command).__name__,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_privacy_event(raw: bytes):
    doc = json.loads(raw.decode('ascii'))
    _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
             'privacy-record-content')
    _require(doc['format'] == PRIVACY_FORMAT, 'privacy-record-content')
    kind = doc['kind']
    cmd = dict(doc['command'])
    cmd['reference'] = decode_ref(cmd['reference'])
    cmd['scope'] = decode_ref(cmd['scope'])
    cmd['authority'] = decode_ref(cmd['authority'])
    cmd['lineage'] = decode_lineage(cmd['lineage'])
    if kind == 'IssuePrivacyDecisionCommand':
        cmd['subject_ref'] = decode_ref(cmd['subject_ref'])
        cmd['consent_ref'] = decode_ref(cmd['consent_ref'])
        cmd['handling_ref'] = decode_ref(cmd['handling_ref'])
        command = IssuePrivacyDecisionCommand(**cmd)
    elif kind == 'RevokePrivacyDecisionCommand':
        cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
        command = RevokePrivacyDecisionCommand(**cmd)
    else:
        raise ValueError('privacy-record-kind')
    return command, decode_ref(doc['authorization'])


class PrivacyAccessStore:
    """Authoritative local SQLite store for BP03R2 Privacy Access decisions."""

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False):
        _require(_ref(scope) and owner_ref(authority, PRIVACY_OWNER) and lineage_valid(lineage), 'privacy-store-init')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = sha256_digest(canonical_json({
            'format': PRIVACY_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        }))
        if create:
            with open_b13_tx(self._uri, write=True, create=True, prefix='privacy') as db:
                init_b13_tables(db, self._binding, prefix='privacy')
        else:
            with open_b13_tx(self._uri, prefix='privacy') as db:
                self._history(db)

    def _check_scope(self, command):
        _require(
            _privacy_command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            'privacy-command-scope',
        )

    @staticmethod
    def _apply_step(command, authorization: Ref, raw: bytes, decisions: dict, claimed_identities: set, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'privacy-time-regression')
        _require(command.reference.identity not in claimed_identities, 'privacy-identity-claimed')
        if type(command) is IssuePrivacyDecisionCommand:
            _require(
                command.decision_identity not in decisions
                and command.decision_identity not in claimed_identities,
                'privacy-identity-claimed',
            )
            decision = seal_record(PrivacyAccessDecision(
                reference=Ref(PRIVACY_OWNER, command.decision_identity, '1', 'sha256:' + ('0' * 64)),
                decision_identity=command.decision_identity,
                subject_ref=command.subject_ref,
                purpose=command.purpose,
                consent_ref=command.consent_ref,
                handling_ref=command.handling_ref,
                lineage=command.lineage,
                outcome=command.outcome,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), PRIVACY_FORMAT)
            decisions[decision.decision_identity] = decision
            claimed_identities.update((command.reference.identity, decision.decision_identity))
            kind = 'privacy-access-decision-issued'
        else:
            existing = decisions.get(command.decision_identity)
            _require(existing is not None, 'privacy-unknown-decision')
            _require(existing.reference == command.expected_previous, 'privacy-stale-head')
            _require(not existing.revoked, 'privacy-already-revoked')
            decision = seal_record(replace(
                existing,
                reference=Ref(
                    PRIVACY_OWNER,
                    existing.decision_identity,
                    str(next_rev(existing.reference)),
                    'sha256:' + ('0' * 64),
                ),
                revoked=True,
                revocation_reason=command.reason,
                previous_ref=existing.reference,
                source_command_ref=command.reference,
            ), PRIVACY_FORMAT)
            decisions[decision.decision_identity] = decision
            claimed_identities.add(command.reference.identity)
            kind = 'privacy-access-decision-revoked'

        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'privacy-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(PRIVACY_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': PRIVACY_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'decision': asdict(decision.reference),
            'outcome': decision.outcome,
            'revoked': decision.revoked,
            'read_policy_issued': False,
            'oad_disposition_issued': False,
            'consent_current_substituted': False,
            'deletion_executed_locally': False,
            'export_transmitted_locally': False,
            'billing_settled': False,
        })
        return PrivacyReceipt(event_ref, kind, command, authorization, decision, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='privacy')
        decisions, receipts, claimed_identities = {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_privacy_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('privacy-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_privacy_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'privacy-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, decisions, claimed_identities, last_issued_at)
            _require(message == head.publication, 'privacy-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = [command.scope, command.authority, authorization]
            if type(command) is IssuePrivacyDecisionCommand:
                in_refs.extend((command.subject_ref, command.consent_ref, command.handling_ref))
            history_inputs.update(r.identity for r in in_refs if r.owner == PRIVACY_OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.decision.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'privacy-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'privacy-store-head')
        return head, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify,
                extra_frames=(), extra_records=()):
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(
            selected == observed and _tick(now) and command.issued_at == now
            and lineage_ref == self._lineage.principal,
            'privacy-command-selection',
        )
        _require(
            action_auth_valid(authorization, PRIVACY_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'privacy-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, 'privacy-access-authorization', authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='privacy-authorization-proof',
        )
        frames = (auth_frame, *extra_frames)
        with open_b13_tx(self._uri, write=True, prefix='privacy') as db:
            _, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'privacy-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref, *extra_records),
                    now=now, prefix='privacy',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'privacy-history-count')
            raw = _encode_privacy_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'privacy-record-size')
            receipt = self._apply_step(command, authorization.reference, raw, decisions, claimed_identities, last_issued_at)
            outputs = {command.reference.identity, receipt.reference.identity}
            if type(command) is IssuePrivacyDecisionCommand:
                outputs.add(command.decision_identity)
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames), *extra_records,
            )))
            new_inputs = {r.identity for r in existing_refs if r.owner == PRIVACY_OWNER}
            _require(
                not outputs.intersection(new_inputs) and not claimed_identities.intersection(history_inputs | new_inputs),
                'privacy-output-identity-conflict',
            )
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.decision.reference),
                now=now, prefix='privacy',
            )
            _require(problem is None, problem)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'privacy-commit-integrity')
            return receipt

    def issue_decision(
        self,
        *,
        selected,
        observed,
        consent: ConsentProjection,
        consent_frame,
        handling: DataHandlingDecision,
        handling_authority: Ref,
        handling_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is IssuePrivacyDecisionCommand and type(selected) is IssuePrivacyDecisionCommand,
                 'privacy-command-selection')
        _require(
            consent_projection_valid(consent, PRIVACY_FORMAT)
            and consent.reference == observed.consent_ref
            and consent.subject_ref == observed.subject_ref
            and consent.lineage == self._lineage,
            'privacy-consent-input',
        )
        _require(
            handling_decision_valid(handling)
            and owner_ref(handling_authority, HANDLING_OWNER)
            and handling.reference == observed.handling_ref
            and handling.subject_ref == observed.subject_ref
            and handling.lineage == self._lineage,
            'privacy-handling-input',
        )
        verify_frame(
            consent_frame, consent.reference, 'consent-projection-current', consent.authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=PRIVACY_ISSUE_PURPOSE,
            verify=verify, reason='privacy-consent-proof',
        )
        verify_frame(
            handling_frame, handling.reference, 'data-handling-decision-current', handling_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=PRIVACY_ISSUE_PURPOSE,
            verify=verify, reason='privacy-handling-proof',
        )
        if observed.outcome == 'permitted':
            _require(
                consent.status == 'granted'
                and observed.purpose in consent.allowed_purposes
                and window_active(consent.valid_from, consent.expires_at, now),
                'privacy-consent-blocks-permit',
            )
            _require(
                handling.outcome == 'permitted'
                and not handling.revoked
                and observed.purpose in handling.allowed_purposes
                and window_active(handling.valid_from, handling.expires_at, now),
                'privacy-handling-blocks-permit',
            )
            _require(
                observed.valid_from >= max(consent.valid_from, handling.valid_from)
                and observed.expires_at <= min(consent.expires_at, handling.expires_at)
                and window_active(observed.valid_from, observed.expires_at, now),
                'privacy-window-widened',
            )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=PRIVACY_ISSUE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(consent_frame, handling_frame), extra_records=(consent, handling),
        )

    def revoke_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokePrivacyDecisionCommand and type(selected) is RevokePrivacyDecisionCommand,
                 'privacy-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=PRIVACY_REVOKE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> PrivacyAccessDecision:
        _require(
            owner_ref(expected, PRIVACY_OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            'privacy-read-selection',
        )
        verify_frame(
            frame, expected, 'privacy-access-decision-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=PRIVACY_READ_PURPOSE,
            verify=verify, reason='privacy-read-proof',
        )
        with open_b13_tx(self._uri, prefix='privacy') as db:
            _, decisions, _, _, _, history_refs, _ = self._history(db)
            current = decisions.get(expected.identity)
            _require(current is not None and current.reference == expected, 'privacy-read-current')
            _require(not current.revoked, 'privacy-read-revoked')
            _require(current.outcome == 'permitted', 'privacy-read-not-permitted')
            _require(window_active(current.valid_from, current.expires_at, now), 'privacy-read-window-inactive')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='privacy-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> PrivacyReceipt:
        self._check_scope(command)
        _require(
            owner_ref(expected, PRIVACY_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and lineage_ref == self._lineage.principal and _tick(now) and now >= command.issued_at,
            'privacy-recovery-selection',
        )
        verify_frame(
            frame, expected, 'privacy-access-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=PRIVACY_RECOVER_PURPOSE,
            verify=verify, reason='privacy-recovery-proof',
        )
        with open_b13_tx(self._uri, prefix='privacy') as db:
            _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'privacy-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='privacy-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
