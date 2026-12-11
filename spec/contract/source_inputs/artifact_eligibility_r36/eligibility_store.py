"""BP03R3 Artifact Scan and BP02 Artifact Eligibility local SQLite stores for r36."""

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from contract_subject_r36.artifact_assessment import _canonical
from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick
from contract_subject_r36.kernel_freeze_decision_store import _access_records
from contract_subject_r36.kernel_freeze_predecessors import _frame_consistency_problem
from contract_subject_r36.subject import digest_bytes
from evidence_trust_r36.model import Ref, _ref, _token, _window
from technical_accounting_r36.common import (
    MAX_EVENTS,
    MAX_RECORD,
    AccountingLineage,
    content_digest,
    decode_lineage,
    init_store_tables,
    is_int,
    lineage_valid,
    load_store_rows,
    next_rev,
    open_sqlite_tx,
    owner_ref,
    state_ref,
    verify_protected_frame,
)


SCAN_OWNER = 'BP03R3 Artifact Scan Authority'
ELIGIBILITY_OWNER = 'BP02 Artifact Eligibility Authority'
BP03_AUTH_OWNER = 'BP03 Authorization Authority'
BP03R2_OWNER = 'BP03R2 Data Governance Authority'

SCAN_FORMAT = 'r36-bp03r3-artifact-scan-fixture-v1'
ELIGIBILITY_FORMAT = 'r36-bp02-artifact-eligibility-fixture-v1'

SCAN_RECORD_PURPOSE = 'artifact-scan-decision-record'
SCAN_READ_PURPOSE = 'artifact-scan-current-read'
SCAN_RECOVER_PURPOSE = 'artifact-scan-history-read'

ELIGIBILITY_EVAL_PURPOSE = 'artifact-eligibility-evaluate'
ELIGIBILITY_READ_PURPOSE = 'artifact-eligibility-current-read'
ELIGIBILITY_RECOVER_PURPOSE = 'artifact-eligibility-history-read'

SCAN_OUTCOMES = frozenset(('passed', 'failed', 'unresolved'))
ELIGIBILITY_OUTCOMES = frozenset(('eligible', 'denied', 'unresolved'))


@dataclass(frozen=True)
class ActionAuthorization:
    reference: Ref
    issuer: Ref
    command: Ref
    lineage: AccountingLineage
    observed_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class DataHandlingDecisionRecord:
    reference: Ref
    authority: Ref
    artifact_revision: Ref
    action_purpose: str
    scan_decision: Ref
    lineage: AccountingLineage
    outcome: str
    observed_at: int
    expires_at: int


def _action_auth_valid(auth, format_tag, allowed_outcomes=('allowed',)):
    return (
        type(auth) is ActionAuthorization
        and owner_ref(auth.reference, BP03_AUTH_OWNER)
        and owner_ref(auth.issuer, BP03_AUTH_OWNER)
        and _ref(auth.command) and lineage_valid(auth.lineage)
        and _window(auth.observed_at, auth.expires_at)
        and auth.outcome in allowed_outcomes
        and auth.reference.digest == content_digest(auth, format_tag)
    )


def _data_handling_valid(record):
    return (
        type(record) is DataHandlingDecisionRecord
        and owner_ref(record.reference, BP03R2_OWNER)
        and owner_ref(record.authority, BP03R2_OWNER)
        and _ref(record.artifact_revision) and _token(record.action_purpose)
        and owner_ref(record.scan_decision, SCAN_OWNER)
        and lineage_valid(record.lineage)
        and record.outcome in ('allowed', 'denied', 'unresolved')
        and _window(record.observed_at, record.expires_at)
        and record.reference.digest == content_digest(record, ELIGIBILITY_FORMAT)
    )


# --- BP03R3 Artifact Scan Store ---


@dataclass(frozen=True)
class ArtifactScanCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    decision_identity: str
    artifact_revision: Ref
    content_digest: str
    byte_length: int
    representation: str
    closure_digest: str
    scan_purpose: str
    policy_revision: Ref
    rule_set_revision: Ref
    profile_revision: Ref
    scanner_attestation: Ref
    upstream_content_safety: Ref
    upstream_interpretation_safety: Ref
    upstream_bp03r2_predicates: Ref
    coverage_complete: bool
    has_unresolved_region: bool
    has_attestation_mismatch: bool
    timed_out: bool
    outcome: str
    valid_from: int
    valid_until: int
    expected_previous: Optional[Ref]
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class ArtifactScanRecord:
    reference: Ref
    decision_identity: str
    previous: Optional[Ref]
    command: Ref
    artifact_revision: Ref
    content_digest: str
    byte_length: int
    representation: str
    closure_digest: str
    scan_purpose: str
    policy_revision: Ref
    rule_set_revision: Ref
    profile_revision: Ref
    outcome: str
    valid_from: int
    valid_until: int
    lineage: AccountingLineage


@dataclass(frozen=True)
class ArtifactScanReceipt:
    reference: Ref
    kind: str
    command: ArtifactScanCommand
    authorization: Ref
    record: ArtifactScanRecord
    publication: bytes
    historical: bool
    artifact_identity_created: bool = field(default=False, init=False)
    promotion_created: bool = field(default=False, init=False)
    eligibility_granted: bool = field(default=False, init=False)
    physical_delivery_performed: bool = field(default=False, init=False)
    operation_authorized: bool = field(default=False, init=False)


def scan_digest(record):
    return content_digest(record, SCAN_FORMAT)


def _scan_record_payload(record):
    return {
        'entity': 'ArtifactScanDecision', 'identity': record.decision_identity,
        'previous': None if record.previous is None else asdict(record.previous),
        'artifact_revision': asdict(record.artifact_revision), 'content_digest': record.content_digest,
        'byte_length': record.byte_length, 'representation': record.representation,
        'closure_digest': record.closure_digest, 'scan_purpose': record.scan_purpose,
        'policy_revision': asdict(record.policy_revision), 'rule_set_revision': asdict(record.rule_set_revision),
        'profile_revision': asdict(record.profile_revision), 'outcome': record.outcome,
        'valid_from': record.valid_from, 'valid_until': record.valid_until,
        'lineage': asdict(record.lineage), 'command': asdict(record.command),
    }


def _scan_cmd_valid(cmd):
    if type(cmd) is not ArtifactScanCommand:
        return False
    ok = (
        owner_ref(cmd.reference, SCAN_OWNER) and _ref(cmd.scope)
        and owner_ref(cmd.authority, SCAN_OWNER) and lineage_valid(cmd.lineage)
        and _token(cmd.decision_identity) and _ref(cmd.artifact_revision)
        and _token(cmd.content_digest) and is_int(cmd.byte_length) and cmd.byte_length >= 0
        and _token(cmd.representation) and _token(cmd.closure_digest) and _token(cmd.scan_purpose)
        and _ref(cmd.policy_revision) and _ref(cmd.rule_set_revision) and _ref(cmd.profile_revision)
        and _ref(cmd.scanner_attestation) and _ref(cmd.upstream_content_safety)
        and _ref(cmd.upstream_interpretation_safety) and _ref(cmd.upstream_bp03r2_predicates)
        and all(type(flag) is bool for flag in (
            cmd.coverage_complete, cmd.has_unresolved_region, cmd.has_attestation_mismatch, cmd.timed_out,
        ))
        and cmd.outcome in SCAN_OUTCOMES and _window(cmd.valid_from, cmd.valid_until)
        and (cmd.expected_previous is None or owner_ref(cmd.expected_previous, SCAN_OWNER))
        and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
    )
    return ok and cmd.reference.digest == scan_digest(cmd)


def _scan_record_valid(record):
    if type(record) is not ArtifactScanRecord:
        return False
    ok = (
        owner_ref(record.reference, SCAN_OWNER)
        and _token(record.decision_identity) and record.reference.identity == record.decision_identity
        and (record.previous is None or owner_ref(record.previous, SCAN_OWNER))
        and owner_ref(record.command, SCAN_OWNER)
        and _ref(record.artifact_revision) and _token(record.content_digest)
        and is_int(record.byte_length) and record.byte_length >= 0
        and _token(record.representation) and _token(record.closure_digest) and _token(record.scan_purpose)
        and _ref(record.policy_revision) and _ref(record.rule_set_revision) and _ref(record.profile_revision)
        and record.outcome in SCAN_OUTCOMES and _window(record.valid_from, record.valid_until)
        and lineage_valid(record.lineage)
    )
    return ok and record.reference.digest == digest_bytes(_canonical(_scan_record_payload(record)))


def _encode_scan(cmd, auth):
    return _canonical({
        'format': SCAN_FORMAT, 'kind': 'ArtifactScanCommand',
        'command': asdict(cmd), 'authorization': asdict(auth),
    })


def _decode_scan(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(type(doc) is dict and doc.get('format') == SCAN_FORMAT and doc.get('kind') == 'ArtifactScanCommand',
             'scan-record-content')
    rec = dict(doc['command'])
    for name in (
        'reference', 'scope', 'authority', 'artifact_revision', 'policy_revision',
        'rule_set_revision', 'profile_revision', 'scanner_attestation',
        'upstream_content_safety', 'upstream_interpretation_safety', 'upstream_bp03r2_predicates',
    ):
        rec[name] = Ref(**rec[name])
    rec['lineage'] = decode_lineage(rec['lineage'])
    rec['expected_previous'] = None if rec['expected_previous'] is None else Ref(**rec['expected_previous'])
    return ArtifactScanCommand(**rec), Ref(**doc['authorization'])


class ArtifactScanStore:
    """BP03R3 Artifact Scan Authority independent local SQLite store."""

    def __init__(self, path, *, scope, authority, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, SCAN_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'scan-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = _canonical({
            'format': SCAN_FORMAT, 'scope': asdict(scope),
            'authority': asdict(authority), 'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='scan') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='scan')
            self._history(db)

    def _check_scope(self, cmd):
        _require(_scan_cmd_valid(cmd), 'scan-command-selection')
        _require(cmd.lineage == self._lineage, 'scan-lineage-mismatch')
        _require((cmd.scope, cmd.authority) == (self._scope, self._authority), 'scan-scope-mismatch')

    @staticmethod
    def _apply_step(cmd, auth, raw, current_by_artifact, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= cmd.issued_at, 'scan-time-regression')
        _require(cmd.reference.identity not in claimed_identities, 'scan-identity-claimed')
        art_key = cmd.artifact_revision
        prev = current_by_artifact.get(art_key)
        if cmd.expected_previous is None:
            _require(prev is None, 'scan-slot-occupied')
            _require(cmd.decision_identity != cmd.reference.identity
                     and cmd.decision_identity not in claimed_identities, 'scan-identity-claimed')
            rev = 1
        else:
            _require(prev is not None and prev.reference == cmd.expected_previous, 'scan-stale-head')
            _require(prev.artifact_revision == cmd.artifact_revision, 'scan-artifact-mismatch')
            _require(prev.decision_identity == cmd.decision_identity, 'scan-identity-mismatch')
            rev = next_rev(prev.reference)

        if cmd.outcome == 'passed':
            _require(
                cmd.coverage_complete is True and not cmd.has_unresolved_region
                and not cmd.has_attestation_mismatch and not cmd.timed_out
                and cmd.valid_from <= cmd.issued_at < cmd.valid_until,
                'scan-insufficient-evidence-for-pass',
            )

        prev_ref = None if prev is None else prev.reference
        draft = ArtifactScanRecord(
            Ref(SCAN_OWNER, cmd.decision_identity, str(rev), 'sha256:' + '0' * 64),
            cmd.decision_identity, prev_ref, cmd.reference, cmd.artifact_revision, cmd.content_digest,
            cmd.byte_length, cmd.representation, cmd.closure_digest, cmd.scan_purpose,
            cmd.policy_revision, cmd.rule_set_revision, cmd.profile_revision,
            cmd.outcome, cmd.valid_from, cmd.valid_until, cmd.lineage,
        )
        rec_ref = state_ref(SCAN_OWNER, cmd.decision_identity, rev, _scan_record_payload(draft))
        record = replace(draft, reference=rec_ref)
        current_by_artifact[art_key] = record
        claimed_identities.add(cmd.reference.identity)
        if prev is None:
            claimed_identities.add(cmd.decision_identity)
        event_identity = 'event-' + cmd.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'scan-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(SCAN_OWNER, event_identity, '1', digest_bytes(raw))
        kind = 'artifact-scan-' + cmd.outcome
        publication = _canonical({
            'format': SCAN_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'record': asdict(record.reference), 'outcome': record.outcome,
            'artifact_identity_created': False, 'promotion_created': False,
            'eligibility_granted': False, 'physical_delivery_performed': False,
            'operation_authorized': False,
        })
        return ArtifactScanReceipt(event_ref, kind, cmd, auth, record, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='scan')
        current_by_artifact, receipts, claimed_identities, history_refs = {}, {}, set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                cmd, auth = _decode_scan(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('scan-record-content') from error
            self._check_scope(cmd)
            _require(
                owner_ref(auth, BP03_AUTH_OWNER)
                and raw == _encode_scan(cmd, auth)
                and sequence == msg_seq == ordinal and request == cmd.request and request not in receipts,
                'scan-record-integrity',
            )
            head = self._apply_step(cmd, auth, raw, current_by_artifact, claimed_identities, last_issued_at)
            _require(message == head.publication, 'scan-publication-integrity')
            receipts[request] = head
            last_issued_at = cmd.issued_at
            history_refs.extend((*_references(cmd), auth, head.reference, head.record.reference))
        _require(_consistent_versions(history_refs), 'scan-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'scan-store-head')
        return head, current_by_artifact, receipts, claimed_identities, history_refs, last_issued_at

    def record_scan_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        cmd = observed
        _require(selected == observed and _tick(now) and cmd.issued_at == now and _ref(lineage_ref),
                 'scan-command-selection')
        _require(
            _action_auth_valid(authorization, SCAN_FORMAT, ('allowed',))
            and authorization.command == cmd.reference
            and authorization.lineage == self._lineage and authorization.observed_at == now,
            'scan-authorization',
        )
        verify_protected_frame(
            auth_frame, authorization.reference, 'scan-authorization', authorization.issuer,
            policy=self._authority, subject=self._scope, execution=cmd.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=SCAN_RECORD_PURPOSE,
            verify=verify, reason='scan-auth-proof',
        )
        frames = (auth_frame,)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='scan') as db:
            _, current_by_artifact, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            if cmd.request in receipts:
                existing = receipts[cmd.request]
                _require(
                    existing.command == cmd and existing.authorization == authorization.reference,
                    'scan-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == SCAN_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'scan-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, cmd, authorization, lineage_ref), now=now, prefix='scan',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'scan-history-count')
            raw = _encode_scan(cmd, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'scan-record-size')
            receipt = self._apply_step(
                cmd, authorization.reference, raw, current_by_artifact, claimed_identities, last_issued_at,
            )
            outputs = {cmd.reference.identity, receipt.reference.identity}
            if cmd.expected_previous is None:
                outputs.add(cmd.decision_identity)
            existing_refs = tuple(_references((
                cmd.scope, cmd.authority, cmd.lineage, cmd.artifact_revision, cmd.policy_revision,
                cmd.rule_set_revision, cmd.profile_revision, cmd.scanner_attestation,
                cmd.upstream_content_safety, cmd.upstream_interpretation_safety,
                cmd.upstream_bp03r2_predicates, authorization.reference,
                authorization.issuer, lineage_ref, _access_records(frames),
            )))
            _require(not any(ref.owner == SCAN_OWNER and ref.identity in outputs for ref in existing_refs),
                     'scan-output-identity-conflict')
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, cmd, receipt.reference, receipt.record.reference),
                now=now, prefix='scan',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, cmd.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'scan-commit-integrity')
            return receipt

    def read_current(self, *, artifact_revision, expected, frame, reader, lineage_ref, now, verify):
        _require(
            _ref(artifact_revision) and owner_ref(expected, SCAN_OWNER)
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'scan-read-selection',
        )
        verify_protected_frame(
            frame, expected, 'artifact-scan-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=SCAN_READ_PURPOSE,
            verify=verify, reason='scan-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='scan') as db:
            _, current_by_artifact, _, _, history_refs, _ = self._history(db)
            record = current_by_artifact.get(artifact_revision)
            _require(record is not None and record.reference == expected, 'scan-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='scan-read')
            _require(problem is None, problem)
            return record

    def recover(self, *, command, expected, frame, reader, lineage_ref, now, verify):
        self._check_scope(command)
        _require(
            owner_ref(expected, SCAN_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'scan-recovery-selection',
        )
        _require(now >= command.issued_at, 'scan-recovery-time')
        verify_protected_frame(
            frame, expected, 'artifact-scan-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=SCAN_RECOVER_PURPOSE,
            verify=verify, reason='scan-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='scan') as db:
            _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'scan-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='scan-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)


# --- BP02 Artifact Eligibility Store ---


@dataclass(frozen=True)
class EvaluateArtifactEligibilityCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    eligibility_identity: str
    artifact_revision: Ref
    content_digest: str
    byte_length: int
    representation: str
    closure_digest: str
    action_purpose: str
    required_policy_revision: Ref
    required_rule_set_revision: Ref
    required_profile_revision: Ref
    scan_decision: Ref
    data_handling_decision: Ref
    outcome: str
    expected_previous: Optional[Ref]
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class ArtifactEligibilityRecord:
    reference: Ref
    eligibility_identity: str
    artifact_revision: Ref
    action_purpose: str
    scan_decision: Ref
    data_handling_decision: Ref
    operation_authorization: Ref
    outcome: str
    lineage: AccountingLineage


@dataclass(frozen=True)
class ArtifactEligibilityReceipt:
    reference: Ref
    kind: str
    command: EvaluateArtifactEligibilityCommand
    authorization: Ref
    record: ArtifactEligibilityRecord
    publication: bytes
    historical: bool
    physical_delivery_performed: bool = field(default=False, init=False)
    commercial_fact_mutated: bool = field(default=False, init=False)
    workspace_content_mutated: bool = field(default=False, init=False)
    scan_fact_mutated: bool = field(default=False, init=False)


def eligibility_digest(record):
    return content_digest(record, ELIGIBILITY_FORMAT)


def _elig_cmd_valid(cmd):
    if type(cmd) is not EvaluateArtifactEligibilityCommand:
        return False
    ok = (
        owner_ref(cmd.reference, ELIGIBILITY_OWNER) and _ref(cmd.scope)
        and owner_ref(cmd.authority, ELIGIBILITY_OWNER) and lineage_valid(cmd.lineage)
        and _token(cmd.eligibility_identity) and _ref(cmd.artifact_revision)
        and _token(cmd.content_digest) and is_int(cmd.byte_length) and cmd.byte_length >= 0
        and _token(cmd.representation) and _token(cmd.closure_digest) and _token(cmd.action_purpose)
        and _ref(cmd.required_policy_revision) and _ref(cmd.required_rule_set_revision)
        and _ref(cmd.required_profile_revision) and owner_ref(cmd.scan_decision, SCAN_OWNER)
        and owner_ref(cmd.data_handling_decision, BP03R2_OWNER)
        and cmd.outcome in ELIGIBILITY_OUTCOMES
        and (cmd.expected_previous is None or owner_ref(cmd.expected_previous, ELIGIBILITY_OWNER))
        and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
    )
    return ok and cmd.reference.digest == eligibility_digest(cmd)


def _encode_elig(cmd, auth):
    return _canonical({
        'format': ELIGIBILITY_FORMAT, 'kind': 'EvaluateArtifactEligibilityCommand',
        'command': asdict(cmd), 'authorization': asdict(auth),
    })


def _decode_elig(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(
        type(doc) is dict and doc.get('format') == ELIGIBILITY_FORMAT
        and doc.get('kind') == 'EvaluateArtifactEligibilityCommand',
        'eligibility-record-content',
    )
    rec = dict(doc['command'])
    for name in (
        'reference', 'scope', 'authority', 'artifact_revision', 'required_policy_revision',
        'required_rule_set_revision', 'required_profile_revision', 'scan_decision',
        'data_handling_decision',
    ):
        rec[name] = Ref(**rec[name])
    rec['lineage'] = decode_lineage(rec['lineage'])
    rec['expected_previous'] = None if rec['expected_previous'] is None else Ref(**rec['expected_previous'])
    return EvaluateArtifactEligibilityCommand(**rec), Ref(**doc['authorization'])


class ArtifactEligibilityStore:
    """BP02 Artifact Eligibility Authority independent local SQLite store."""

    def __init__(self, path, *, scope, authority, scan_authority, data_handling_authority, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, ELIGIBILITY_OWNER)
            and owner_ref(scan_authority, SCAN_OWNER)
            and owner_ref(data_handling_authority, BP03R2_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'eligibility-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._scan_authority = scan_authority
        self._data_handling_authority = data_handling_authority
        self._lineage = lineage
        self._binding = _canonical({
            'format': ELIGIBILITY_FORMAT, 'scope': asdict(scope), 'authority': asdict(authority),
            'scan_authority': asdict(scan_authority),
            'data_handling_authority': asdict(data_handling_authority), 'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='eligibility') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='eligibility')
            self._history(db)

    def _check_scope(self, cmd):
        _require(_elig_cmd_valid(cmd), 'eligibility-command-selection')
        _require(cmd.lineage == self._lineage, 'eligibility-lineage-mismatch')
        _require((cmd.scope, cmd.authority) == (self._scope, self._authority), 'eligibility-scope-mismatch')

    @staticmethod
    def _apply_step(cmd, auth, raw, current_by_artifact, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= cmd.issued_at, 'eligibility-time-regression')
        _require(cmd.reference.identity not in claimed_identities, 'eligibility-identity-claimed')
        art_key = cmd.artifact_revision
        prev = current_by_artifact.get(art_key)
        if cmd.expected_previous is None:
            _require(prev is None, 'eligibility-slot-occupied')
            _require(cmd.eligibility_identity != cmd.reference.identity
                     and cmd.eligibility_identity not in claimed_identities, 'eligibility-identity-claimed')
            rev = 1
        else:
            _require(prev is not None and prev.reference == cmd.expected_previous, 'eligibility-stale-head')
            _require(prev.artifact_revision == cmd.artifact_revision, 'eligibility-artifact-mismatch')
            _require(prev.eligibility_identity == cmd.eligibility_identity, 'eligibility-identity-mismatch')
            rev = next_rev(prev.reference)

        rec_ref = state_ref(ELIGIBILITY_OWNER, cmd.eligibility_identity, rev, {
            'entity': 'ArtifactEligibilityDecision', 'identity': cmd.eligibility_identity,
            'previous': None if prev is None else asdict(prev.reference),
            'artifact_revision': asdict(cmd.artifact_revision), 'action_purpose': cmd.action_purpose,
            'scan_decision': asdict(cmd.scan_decision),
            'data_handling_decision': asdict(cmd.data_handling_decision),
            'operation_authorization': asdict(auth),
            'outcome': cmd.outcome, 'lineage': asdict(cmd.lineage), 'command': asdict(cmd.reference),
        })
        record = ArtifactEligibilityRecord(
            rec_ref, cmd.eligibility_identity, cmd.artifact_revision, cmd.action_purpose,
            cmd.scan_decision, cmd.data_handling_decision, auth,
            cmd.outcome, cmd.lineage,
        )
        current_by_artifact[art_key] = record
        claimed_identities.add(cmd.reference.identity)
        if prev is None:
            claimed_identities.add(cmd.eligibility_identity)
        event_identity = 'event-' + cmd.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'eligibility-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(ELIGIBILITY_OWNER, event_identity, '1', digest_bytes(raw))
        kind = 'artifact-eligibility-' + cmd.outcome
        publication = _canonical({
            'format': ELIGIBILITY_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'record': asdict(record.reference), 'outcome': record.outcome,
            'physical_delivery_performed': False, 'commercial_fact_mutated': False,
            'workspace_content_mutated': False, 'scan_fact_mutated': False,
        })
        return ArtifactEligibilityReceipt(event_ref, kind, cmd, auth, record, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='eligibility')
        current_by_artifact, receipts, claimed_identities, history_refs = {}, {}, set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                cmd, auth = _decode_elig(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('eligibility-record-content') from error
            self._check_scope(cmd)
            _require(
                owner_ref(auth, BP03_AUTH_OWNER)
                and raw == _encode_elig(cmd, auth)
                and sequence == msg_seq == ordinal and request == cmd.request and request not in receipts,
                'eligibility-record-integrity',
            )
            head = self._apply_step(cmd, auth, raw, current_by_artifact, claimed_identities, last_issued_at)
            _require(message == head.publication, 'eligibility-publication-integrity')
            receipts[request] = head
            last_issued_at = cmd.issued_at
            history_refs.extend((*_references(cmd), auth, head.reference, head.record.reference))
        _require(_consistent_versions(history_refs), 'eligibility-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'eligibility-store-head')
        return head, current_by_artifact, receipts, claimed_identities, history_refs, last_issued_at

    def _verify_upstream_predicates(self, cmd, scan_record, scan_frame, data_handling_record,
                                    data_handling_frame, lineage_ref, now, verify):
        _require(
            _scan_record_valid(scan_record) and scan_record.reference == cmd.scan_decision,
            'eligibility-scan-selection',
        )
        verify_protected_frame(
            scan_frame, scan_record.reference, 'artifact-scan-decision', self._scan_authority,
            policy=self._authority, subject=self._scope, execution=cmd.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=ELIGIBILITY_EVAL_PURPOSE,
            verify=verify, reason='eligibility-scan-proof',
        )
        _require(
            _data_handling_valid(data_handling_record)
            and data_handling_record.reference == cmd.data_handling_decision
            and data_handling_record.authority == self._data_handling_authority,
            'eligibility-data-handling-selection',
        )
        verify_protected_frame(
            data_handling_frame, data_handling_record.reference, 'data-handling-decision',
            self._data_handling_authority, policy=self._authority, subject=self._scope,
            execution=cmd.reference, reader=self._authority, lineage=lineage_ref, now=now,
            purpose=ELIGIBILITY_EVAL_PURPOSE, verify=verify, reason='eligibility-data-handling-proof',
        )
        if cmd.outcome == 'eligible':
            _require(scan_record.lineage == self._lineage, 'eligibility-lineage-mismatch')
            _require(scan_record.outcome == 'passed', 'eligibility-scan-not-passed')
            _require(
                scan_record.artifact_revision == cmd.artifact_revision
                and (scan_record.content_digest, scan_record.byte_length,
                     scan_record.representation, scan_record.closure_digest)
                == (cmd.content_digest, cmd.byte_length, cmd.representation, cmd.closure_digest),
                'eligibility-subject-drift',
            )
            _require(scan_record.scan_purpose == cmd.action_purpose, 'eligibility-purpose-mismatch')
            _require(
                (scan_record.policy_revision, scan_record.rule_set_revision, scan_record.profile_revision)
                == (cmd.required_policy_revision, cmd.required_rule_set_revision, cmd.required_profile_revision),
                'eligibility-policy-drift',
            )
            _require(scan_record.valid_from <= now < scan_record.valid_until, 'eligibility-scan-expired')
            _require(data_handling_record.lineage == self._lineage, 'eligibility-lineage-mismatch')
            _require(
                data_handling_record.artifact_revision == cmd.artifact_revision
                and data_handling_record.action_purpose == cmd.action_purpose
                and data_handling_record.scan_decision == cmd.scan_decision,
                'eligibility-data-handling-mismatch',
            )
            _require(data_handling_record.observed_at <= now < data_handling_record.expires_at,
                     'eligibility-data-handling-expired')
            _require(data_handling_record.outcome == 'allowed', 'eligibility-data-handling-denied')

    def evaluate_eligibility(self, *, selected, observed, scan_record, scan_frame,
                             data_handling_record, data_handling_frame,
                             authorization, auth_frame, lineage_ref, now, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        cmd = observed
        _require(selected == observed and _tick(now) and cmd.issued_at == now and _ref(lineage_ref),
                 'eligibility-command-selection')
        _require(
            _action_auth_valid(authorization, ELIGIBILITY_FORMAT, ('authorized', 'denied', 'unresolved'))
            and authorization.command == cmd.reference
            and authorization.lineage == self._lineage and authorization.observed_at == now,
            'eligibility-authorization',
        )
        if cmd.outcome == 'eligible':
            _require(authorization.outcome == 'authorized', 'eligibility-operation-unauthorized')
        verify_protected_frame(
            auth_frame, authorization.reference, 'eligibility-authorization', authorization.issuer,
            policy=self._authority, subject=self._scope, execution=cmd.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=ELIGIBILITY_EVAL_PURPOSE,
            verify=verify, reason='eligibility-auth-proof',
        )
        self._verify_upstream_predicates(
            cmd, scan_record, scan_frame, data_handling_record, data_handling_frame, lineage_ref, now, verify,
        )
        frames = (auth_frame, scan_frame, data_handling_frame)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='eligibility') as db:
            _, current_by_artifact, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            if cmd.request in receipts:
                existing = receipts[cmd.request]
                _require(
                    existing.command == cmd and existing.authorization == authorization.reference,
                    'eligibility-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == ELIGIBILITY_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'eligibility-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, cmd, authorization, scan_record, data_handling_record, lineage_ref),
                    now=now, prefix='eligibility',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'eligibility-history-count')
            raw = _encode_elig(cmd, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'eligibility-record-size')
            receipt = self._apply_step(
                cmd, authorization.reference, raw, current_by_artifact, claimed_identities, last_issued_at,
            )
            outputs = {cmd.reference.identity, receipt.reference.identity}
            if cmd.expected_previous is None:
                outputs.add(cmd.eligibility_identity)
            existing_refs = tuple(_references((
                cmd.scope, cmd.authority, cmd.lineage, cmd.artifact_revision,
                cmd.required_policy_revision, cmd.required_rule_set_revision, cmd.required_profile_revision,
                cmd.scan_decision, cmd.data_handling_decision, authorization.reference,
                authorization.issuer, scan_record, data_handling_record, lineage_ref, _access_records(frames),
            )))
            _require(not any(ref.owner == ELIGIBILITY_OWNER and ref.identity in outputs for ref in existing_refs),
                     'eligibility-output-identity-conflict')
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, cmd, receipt.reference, receipt.record.reference),
                now=now, prefix='eligibility',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, cmd.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'eligibility-commit-integrity')
            return receipt

    def read_current(self, *, artifact_revision, expected, frame, reader, lineage_ref, now, verify):
        _require(
            _ref(artifact_revision) and owner_ref(expected, ELIGIBILITY_OWNER)
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'eligibility-read-selection',
        )
        verify_protected_frame(
            frame, expected, 'artifact-eligibility-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=ELIGIBILITY_READ_PURPOSE,
            verify=verify, reason='eligibility-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='eligibility') as db:
            _, current_by_artifact, _, _, history_refs, _ = self._history(db)
            record = current_by_artifact.get(artifact_revision)
            _require(record is not None and record.reference == expected, 'eligibility-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='eligibility-read')
            _require(problem is None, problem)
            return record

    def recover(self, *, command, expected, frame, reader, lineage_ref, now, verify):
        self._check_scope(command)
        _require(
            owner_ref(expected, ELIGIBILITY_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'eligibility-recovery-selection',
        )
        _require(now >= command.issued_at, 'eligibility-recovery-time')
        verify_protected_frame(
            frame, expected, 'artifact-eligibility-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=ELIGIBILITY_RECOVER_PURPOSE,
            verify=verify, reason='eligibility-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='eligibility') as db:
            _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'eligibility-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='eligibility-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
