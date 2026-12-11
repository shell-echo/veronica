"""Two independent SQLite authority stores for r36 B14 Content Interpretation Safety and Skill Safety."""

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
    token_tuple_valid,
    verify_frame,
    window_active,
)
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


INTERP_SAFETY_OWNER = 'BP03R3 Content Interpretation Safety Authority'
SKILL_SAFETY_OWNER = 'BP03R3 Skill Safety Authority'

INTERP_SAFETY_FORMAT = 'r36-bp03r3-interpretation-safety-store-v1'
SKILL_SAFETY_FORMAT = 'r36-bp03r3-skill-safety-store-v1'

SAFETY_OUTCOMES = frozenset(('safe', 'blocked', 'unresolved'))


@dataclass(frozen=True)
class SafetyAuthorityReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    decision: object
    publication: bytes
    historical: bool
    authorization_granted: bool = field(default=False, init=False)
    data_handling_substituted: bool = field(default=False, init=False)
    skill_activated: bool = field(default=False, init=False)
    execution_mutated: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# State Records & Self-Sealed Validators
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class InterpretationSafetyDecision:
    reference: Ref
    decision_identity: str
    subject_ref: Ref
    interpretation_purpose: str
    scanner_evidence_ref: Ref
    risk_flags: tuple
    lineage: DataLineage
    outcome: str
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class SkillSafetyDecision:
    reference: Ref
    decision_identity: str
    skill_definition_ref: Ref
    scanner_evidence_ref: Ref
    allowed_operations: tuple
    risk_flags: tuple
    lineage: DataLineage
    outcome: str
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


def interpretation_safety_valid(record) -> bool:
    if type(record) is not InterpretationSafetyDecision or not owner_ref(record.reference, INTERP_SAFETY_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, INTERP_SAFETY_OWNER)
            and record.previous_ref.identity == record.decision_identity
            and record.revoked is True
        )
    )
    return (
        _token(record.decision_identity)
        and record.reference.identity == record.decision_identity
        and _ref(record.subject_ref)
        and _token(record.interpretation_purpose)
        and _ref(record.scanner_evidence_ref)
        and record.scanner_evidence_ref.owner != INTERP_SAFETY_OWNER
        and token_tuple_valid(record.risk_flags, allow_empty=True)
        and lineage_valid(record.lineage)
        and type(record.outcome) is str and record.outcome in SAFETY_OUTCOMES
        and (record.outcome != 'safe' or len(record.risk_flags) == 0)
        and type(record.valid_from) is int and type(record.expires_at) is int
        and 0 <= record.valid_from < record.expires_at
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and rev_ok
        and owner_ref(record.source_command_ref, INTERP_SAFETY_OWNER)
        and record.reference.digest == content_digest(record, INTERP_SAFETY_FORMAT)
    )


def skill_safety_valid(record) -> bool:
    if type(record) is not SkillSafetyDecision or not owner_ref(record.reference, SKILL_SAFETY_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, SKILL_SAFETY_OWNER)
            and record.previous_ref.identity == record.decision_identity
            and record.revoked is True
        )
    )
    return (
        _token(record.decision_identity)
        and record.reference.identity == record.decision_identity
        and owner_ref(record.skill_definition_ref, CAPABILITY_GOV_OWNER)
        and _ref(record.scanner_evidence_ref)
        and record.scanner_evidence_ref.owner != SKILL_SAFETY_OWNER
        and token_tuple_valid(record.allowed_operations, allow_empty=(record.outcome != 'safe'))
        and token_tuple_valid(record.risk_flags, allow_empty=True)
        and lineage_valid(record.lineage)
        and type(record.outcome) is str and record.outcome in SAFETY_OUTCOMES
        and (record.outcome != 'safe' or len(record.risk_flags) == 0)
        and type(record.valid_from) is int and type(record.expires_at) is int
        and 0 <= record.valid_from < record.expires_at
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and rev_ok
        and owner_ref(record.source_command_ref, SKILL_SAFETY_OWNER)
        and record.reference.digest == content_digest(record, SKILL_SAFETY_FORMAT)
    )


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IssueInterpretationSafetyCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    subject_ref: Ref
    interpretation_purpose: str
    scanner_evidence_ref: Ref
    risk_flags: tuple
    outcome: str
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeInterpretationSafetyCommand:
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
class IssueSkillSafetyCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    decision_identity: str
    skill_definition_ref: Ref
    scanner_evidence_ref: Ref
    allowed_operations: tuple
    risk_flags: tuple
    outcome: str
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeSkillSafetyCommand:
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
# Shared Base Store for Independent B14 Safety Authorities
# ---------------------------------------------------------------------------


class _BaseSafetyStore:
    OWNER: str = ''
    FORMAT: str = ''
    PREFIX: str = ''
    AUTH_CLASS: str = ''
    READ_PURPOSE: str = ''
    RECOVER_PURPOSE: str = ''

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

    def _apply_step(self, command, authorization: Ref, raw: bytes, decisions: dict, claimed_identities: set, last_issued_at):
        raise NotImplementedError

    def _external_input_refs(self, command, authorization: Ref):
        raise NotImplementedError

    def _output_identities(self, command, receipt: SafetyAuthorityReceipt) -> set:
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

    def _make_receipt(self, command, authorization: Ref, raw: bytes, kind: str, decision, claimed_identities: set):
        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, self.PREFIX + '-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(self.OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': self.FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'decision': asdict(decision.reference),
            'outcome': decision.outcome,
            'revoked': decision.revoked,
            'authorization_granted': False,
            'data_handling_substituted': False,
            'skill_activated': False,
            'execution_mutated': False,
            'billing_settled': False,
        })
        return SafetyAuthorityReceipt(event_ref, kind, command, authorization, decision, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix=self.PREFIX)
        decisions, receipts, claimed_identities = {}, {}, set()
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
            head = self._apply_step(command, authorization, raw, decisions, claimed_identities, last_issued_at)
            _require(message == head.publication, self.PREFIX + '-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = self._external_input_refs(command, authorization)
            history_inputs.update(r.identity for r in in_refs if r.owner == self.OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.decision.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            self.PREFIX + '-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None),
                 self.PREFIX + '-store-head')
        return head, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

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
            _, decisions, receipts, claimed_identities, history_inputs, history_refs, last_issued_at = self._history(db)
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
            receipt = self._apply_step(command, authorization.reference, raw, decisions, claimed_identities, last_issued_at)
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
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.decision.reference),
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

    def read_current(self, *, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            owner_ref(expected, self.OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            self.PREFIX + '-read-selection',
        )
        verify_frame(
            frame, expected, self.PREFIX + '-current-decision', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=self.READ_PURPOSE,
            verify=verify, reason=self.PREFIX + '-read-proof',
        )
        with open_b13_tx(self._uri, prefix=self.PREFIX) as db:
            _, decisions, _, _, _, history_refs, _ = self._history(db)
            current = decisions.get(expected.identity)
            _require(current is not None and current.reference == expected, self.PREFIX + '-read-current')
            _require(not current.revoked, self.PREFIX + '-read-revoked')
            _require(current.outcome == 'safe', self.PREFIX + '-read-not-safe')
            _require(window_active(current.valid_from, current.expires_at, now), self.PREFIX + '-read-window-inactive')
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
# 1. Content Interpretation Safety Authority Store
# ---------------------------------------------------------------------------


class ContentInterpretationSafetyStore(_BaseSafetyStore):
    OWNER = INTERP_SAFETY_OWNER
    FORMAT = INTERP_SAFETY_FORMAT
    PREFIX = 'interp'
    AUTH_CLASS = 'interpretation-safety-authorization'
    READ_PURPOSE = 'interpretation-safety-current-read'
    RECOVER_PURPOSE = 'interpretation-safety-history-read'

    def _command_valid(self, command) -> bool:
        if type(command) not in (IssueInterpretationSafetyCommand, RevokeInterpretationSafetyCommand):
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
        if type(command) is IssueInterpretationSafetyCommand:
            ok = (
                _ref(command.subject_ref)
                and _token(command.interpretation_purpose)
                and _ref(command.scanner_evidence_ref)
                and command.scanner_evidence_ref.owner != self.OWNER
                and token_tuple_valid(command.risk_flags, allow_empty=True)
                and type(command.outcome) is str and command.outcome in SAFETY_OUTCOMES
                and (command.outcome != 'safe' or len(command.risk_flags) == 0)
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
                 'interp-record-content')
        _require(doc['format'] == self.FORMAT, 'interp-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'IssueInterpretationSafetyCommand':
            cmd['subject_ref'] = decode_ref(cmd['subject_ref'])
            cmd['scanner_evidence_ref'] = decode_ref(cmd['scanner_evidence_ref'])
            cmd['risk_flags'] = tuple(cmd['risk_flags'])
            command = IssueInterpretationSafetyCommand(**cmd)
        elif kind == 'RevokeInterpretationSafetyCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = RevokeInterpretationSafetyCommand(**cmd)
        else:
            raise ValueError('interp-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, decisions, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'interp-time-regression')
        _require(command.reference.identity not in claimed_identities, 'interp-identity-claimed')
        if type(command) is IssueInterpretationSafetyCommand:
            _require(
                command.decision_identity not in decisions and command.decision_identity not in claimed_identities,
                'interp-identity-claimed',
            )
            dec = seal_record(InterpretationSafetyDecision(
                reference=Ref(self.OWNER, command.decision_identity, '1', 'sha256:' + ('0' * 64)),
                decision_identity=command.decision_identity,
                subject_ref=command.subject_ref,
                interpretation_purpose=command.interpretation_purpose,
                scanner_evidence_ref=command.scanner_evidence_ref,
                risk_flags=command.risk_flags,
                lineage=command.lineage,
                outcome=command.outcome,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            decisions[dec.decision_identity] = dec
            claimed_identities.update((command.reference.identity, dec.decision_identity))
            return self._make_receipt(command, authorization, raw, 'interpretation-safety-issued', dec, claimed_identities)
        existing = decisions.get(command.decision_identity)
        _require(existing is not None, 'interp-unknown-decision')
        _require(existing.reference == command.expected_previous, 'interp-stale-head')
        _require(not existing.revoked, 'interp-already-revoked')
        dec = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.decision_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        decisions[dec.decision_identity] = dec
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'interpretation-safety-revoked', dec, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization]
        if type(command) is IssueInterpretationSafetyCommand:
            refs.extend((command.subject_ref, command.scanner_evidence_ref))
        return refs

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is IssueInterpretationSafetyCommand:
            outputs.add(command.decision_identity)
        return outputs

    def issue_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(
            type(observed) is IssueInterpretationSafetyCommand and type(selected) is IssueInterpretationSafetyCommand,
            'interp-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='interpretation-safety-issue', lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def revoke_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(
            type(observed) is RevokeInterpretationSafetyCommand and type(selected) is RevokeInterpretationSafetyCommand,
            'interp-command-selection',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='interpretation-safety-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )


# ---------------------------------------------------------------------------
# 2. Skill Safety Authority Store
# ---------------------------------------------------------------------------


class SkillSafetyStore(_BaseSafetyStore):
    OWNER = SKILL_SAFETY_OWNER
    FORMAT = SKILL_SAFETY_FORMAT
    PREFIX = 'skillsafe'
    AUTH_CLASS = 'skill-safety-authorization'
    READ_PURPOSE = 'skill-safety-current-read'
    RECOVER_PURPOSE = 'skill-safety-history-read'

    def _command_valid(self, command) -> bool:
        if type(command) not in (IssueSkillSafetyCommand, RevokeSkillSafetyCommand):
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
        if type(command) is IssueSkillSafetyCommand:
            ok = (
                owner_ref(command.skill_definition_ref, CAPABILITY_GOV_OWNER)
                and _ref(command.scanner_evidence_ref)
                and command.scanner_evidence_ref.owner != self.OWNER
                and token_tuple_valid(command.allowed_operations, allow_empty=(command.outcome != 'safe'))
                and token_tuple_valid(command.risk_flags, allow_empty=True)
                and type(command.outcome) is str and command.outcome in SAFETY_OUTCOMES
                and (command.outcome != 'safe' or len(command.risk_flags) == 0)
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
                 'skillsafe-record-content')
        _require(doc['format'] == self.FORMAT, 'skillsafe-record-content')
        kind = doc['kind']
        cmd = dict(doc['command'])
        cmd['reference'] = decode_ref(cmd['reference'])
        cmd['scope'] = decode_ref(cmd['scope'])
        cmd['authority'] = decode_ref(cmd['authority'])
        cmd['lineage'] = decode_lineage(cmd['lineage'])
        if kind == 'IssueSkillSafetyCommand':
            cmd['skill_definition_ref'] = decode_ref(cmd['skill_definition_ref'])
            cmd['scanner_evidence_ref'] = decode_ref(cmd['scanner_evidence_ref'])
            cmd['allowed_operations'] = tuple(cmd['allowed_operations'])
            cmd['risk_flags'] = tuple(cmd['risk_flags'])
            command = IssueSkillSafetyCommand(**cmd)
        elif kind == 'RevokeSkillSafetyCommand':
            cmd['expected_previous'] = decode_ref(cmd['expected_previous'])
            command = RevokeSkillSafetyCommand(**cmd)
        else:
            raise ValueError('skillsafe-record-kind')
        return command, decode_ref(doc['authorization'])

    def _apply_step(self, command, authorization, raw, decisions, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'skillsafe-time-regression')
        _require(command.reference.identity not in claimed_identities, 'skillsafe-identity-claimed')
        if type(command) is IssueSkillSafetyCommand:
            _require(
                command.decision_identity not in decisions and command.decision_identity not in claimed_identities,
                'skillsafe-identity-claimed',
            )
            dec = seal_record(SkillSafetyDecision(
                reference=Ref(self.OWNER, command.decision_identity, '1', 'sha256:' + ('0' * 64)),
                decision_identity=command.decision_identity,
                skill_definition_ref=command.skill_definition_ref,
                scanner_evidence_ref=command.scanner_evidence_ref,
                allowed_operations=command.allowed_operations,
                risk_flags=command.risk_flags,
                lineage=command.lineage,
                outcome=command.outcome,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                revoked=False,
                revocation_reason=None,
                previous_ref=None,
                source_command_ref=command.reference,
            ), self.FORMAT)
            decisions[dec.decision_identity] = dec
            claimed_identities.update((command.reference.identity, dec.decision_identity))
            return self._make_receipt(command, authorization, raw, 'skill-safety-issued', dec, claimed_identities)
        existing = decisions.get(command.decision_identity)
        _require(existing is not None, 'skillsafe-unknown-decision')
        _require(existing.reference == command.expected_previous, 'skillsafe-stale-head')
        _require(not existing.revoked, 'skillsafe-already-revoked')
        dec = seal_record(replace(
            existing,
            reference=Ref(self.OWNER, existing.decision_identity, str(next_rev(existing.reference)), 'sha256:' + ('0' * 64)),
            revoked=True,
            revocation_reason=command.reason,
            previous_ref=existing.reference,
            source_command_ref=command.reference,
        ), self.FORMAT)
        decisions[dec.decision_identity] = dec
        claimed_identities.add(command.reference.identity)
        return self._make_receipt(command, authorization, raw, 'skill-safety-revoked', dec, claimed_identities)

    def _external_input_refs(self, command, authorization):
        refs = [command.scope, command.authority, authorization]
        if type(command) is IssueSkillSafetyCommand:
            refs.extend((command.skill_definition_ref, command.scanner_evidence_ref))
        return refs

    def _output_identities(self, command, receipt):
        outputs = {command.reference.identity, receipt.reference.identity}
        if type(command) is IssueSkillSafetyCommand:
            outputs.add(command.decision_identity)
        return outputs

    def issue_decision(
        self,
        *,
        selected,
        observed,
        skill_definition: SkillDefinition,
        skill_def_authority: Ref,
        skill_def_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is IssueSkillSafetyCommand and type(selected) is IssueSkillSafetyCommand,
                 'skillsafe-command-selection')
        _require(
            skill_definition_valid(skill_definition)
            and owner_ref(skill_def_authority, CAPABILITY_GOV_OWNER)
            and skill_definition.reference == observed.skill_definition_ref
            and skill_definition.lineage == self._lineage,
            'skillsafe-skill-def-input',
        )
        _require(
            set(observed.allowed_operations).issubset(set(skill_definition.declared_operations)),
            'skillsafe-operations-out-of-scope',
        )
        verify_frame(
            skill_def_frame, skill_definition.reference, 'capgov-current-skill', skill_def_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose='skill-safety-issue',
            verify=verify, reason='skillsafe-skill-def-proof',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='skill-safety-issue', lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(skill_def_frame,), extra_records=(skill_definition,),
        )

    def revoke_decision(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeSkillSafetyCommand and type(selected) is RevokeSkillSafetyCommand,
                 'skillsafe-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose='skill-safety-revoke', lineage_ref=lineage_ref, now=now, verify=verify,
        )
