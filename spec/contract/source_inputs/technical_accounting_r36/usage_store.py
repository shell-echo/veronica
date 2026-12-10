"""BP03R1 Usage Accounting Authority local SQLite store for r36 F04 technical usage."""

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
from evidence_trust_r36.model import Ref, _ref, _token

from .common import (
    BP04_EXECUTOR_OWNER,
    DECISION_OUTCOMES,
    MAX_EVENTS,
    MAX_RECORD,
    SETTLEMENT_OWNER,
    USAGE_OWNER,
    AccountingLineage,
    DimensionUnit,
    application_auth_valid,
    content_digest,
    decode_dimension_unit,
    decode_lineage,
    init_store_tables,
    is_int,
    lineage_valid,
    load_store_rows,
    next_rev,
    open_sqlite_tx,
    owner_ref,
    state_ref,
    validate_token_list,
    verify_protected_frame,
)


USAGE_FORMAT = 'r36-bp03r1-usage-accounting-fixture-v1'
REGISTER_OP_PURPOSE = 'usage-operation-register'
REGISTER_OBS_PURPOSE = 'usage-observation-register'
RECOGNIZE_PURPOSE = 'usage-recognition-apply'
ADJUST_PURPOSE = 'usage-adjustment-apply'
READ_CURRENT_PURPOSE = 'usage-current-read'
READ_HISTORY_PURPOSE = 'usage-history-read'
ADJUSTMENT_KINDS = frozenset(('correction', 'reversal'))


@dataclass(frozen=True)
class PlatformTechnicalOperation:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    work_order: Ref
    agent_run: Ref
    operation_authorization: Ref
    capability_profile: Ref
    operation_identity: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class TechnicalUsageSourceObservation:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    operation_identity: str
    source_identity: str
    source_class: str
    collector: Ref
    raw_evidence: Ref
    dimension_unit: DimensionUnit
    quantity_candidate: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class TechnicalUsageRecognitionDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    operation_identity: str
    observation_identities: tuple
    occurrence_key: str
    entry_identity: str
    dimension_unit: DimensionUnit
    quantity: int
    outcome: str
    late_original: bool
    reopen_decision: Optional[Ref]
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class TechnicalUsageAdjustmentDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    target_entry_identity: str
    expected_target_head: Ref
    entry_identity: str
    dimension_unit: DimensionUnit
    adjustment_kind: str
    delta_quantity: int
    outcome: str
    source_evidence: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class TechnicalUsageEntry:
    reference: Ref
    identity: str
    root_entry_identity: str
    occurrence_key: str
    operation_identity: str
    entry_kind: str
    predecessor: Optional[Ref]
    dimension_unit: DimensionUnit
    quantity: int
    decision: Ref
    lineage: AccountingLineage


@dataclass(frozen=True)
class UsageReceipt:
    reference: Ref
    kind: str
    decision: object
    application: Ref
    entry: Optional[TechnicalUsageEntry]
    watermark: Optional[Ref]
    publication: bytes
    historical: bool
    commercial_fact_mutated: bool = field(default=False, init=False)
    dispatch_authorized: bool = field(default=False, init=False)
    capacity_modified: bool = field(default=False, init=False)
    billing_invoiced: bool = field(default=False, init=False)


def usage_digest(record):
    return content_digest(record, USAGE_FORMAT)


def _decision_valid(decision):
    if type(decision) is PlatformTechnicalOperation:
        ok = (
            owner_ref(decision.reference, USAGE_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, USAGE_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.work_order) and _ref(decision.agent_run)
            and _ref(decision.operation_authorization) and _ref(decision.capability_profile)
            and _token(decision.operation_identity) and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is TechnicalUsageSourceObservation:
        ok = (
            owner_ref(decision.reference, USAGE_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, USAGE_OWNER) and lineage_valid(decision.lineage)
            and _token(decision.operation_identity) and _token(decision.source_identity)
            and _token(decision.source_class) and _ref(decision.collector) and _ref(decision.raw_evidence)
            and _ref(decision.dimension_unit.dimension) and _ref(decision.dimension_unit.unit)
            and (decision.dimension_unit.normalization_rule is None or _ref(decision.dimension_unit.normalization_rule))
            and is_int(decision.quantity_candidate) and decision.quantity_candidate >= 0
            and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is TechnicalUsageRecognitionDecision:
        ok = (
            owner_ref(decision.reference, USAGE_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, USAGE_OWNER) and lineage_valid(decision.lineage)
            and _token(decision.operation_identity) and validate_token_list(decision.observation_identities)
            and _token(decision.occurrence_key) and _token(decision.entry_identity)
            and type(decision.dimension_unit) is DimensionUnit
            and _ref(decision.dimension_unit.dimension) and _ref(decision.dimension_unit.unit)
            and (decision.dimension_unit.normalization_rule is None or _ref(decision.dimension_unit.normalization_rule))
            and is_int(decision.quantity) and decision.quantity >= 0
            and decision.outcome in DECISION_OUTCOMES
            and type(decision.late_original) is bool
            and (
                (decision.late_original and owner_ref(decision.reopen_decision, SETTLEMENT_OWNER))
                or (not decision.late_original and decision.reopen_decision is None)
            )
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is TechnicalUsageAdjustmentDecision:
        ok = (
            owner_ref(decision.reference, USAGE_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, USAGE_OWNER) and lineage_valid(decision.lineage)
            and _token(decision.target_entry_identity) and owner_ref(decision.expected_target_head, USAGE_OWNER)
            and _token(decision.entry_identity) and type(decision.dimension_unit) is DimensionUnit
            and _ref(decision.dimension_unit.dimension) and _ref(decision.dimension_unit.unit)
            and (decision.dimension_unit.normalization_rule is None or _ref(decision.dimension_unit.normalization_rule))
            and decision.adjustment_kind in ADJUSTMENT_KINDS
            and is_int(decision.delta_quantity) and decision.delta_quantity != 0
            and decision.outcome in DECISION_OUTCOMES and _ref(decision.source_evidence)
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    else:
        return False
    return ok and decision.reference.digest == usage_digest(decision)


def _encode_event(decision, application):
    return _canonical({
        'format': USAGE_FORMAT, 'kind': type(decision).__name__,
        'decision': asdict(decision), 'application': asdict(application),
    })


def _decode_event(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(type(doc) is dict and doc.get('format') == USAGE_FORMAT, 'usage-record-content')
    kind, rec = doc['kind'], dict(doc['decision'])
    rec['reference'] = Ref(**rec['reference'])
    rec['scope'] = Ref(**rec['scope'])
    rec['authority'] = Ref(**rec['authority'])
    rec['lineage'] = decode_lineage(rec['lineage'])
    if kind == 'PlatformTechnicalOperation':
        for field_name in ('work_order', 'agent_run', 'operation_authorization', 'capability_profile'):
            rec[field_name] = Ref(**rec[field_name])
        decision = PlatformTechnicalOperation(**rec)
    elif kind == 'TechnicalUsageSourceObservation':
        rec['collector'] = Ref(**rec['collector'])
        rec['raw_evidence'] = Ref(**rec['raw_evidence'])
        rec['dimension_unit'] = decode_dimension_unit(rec['dimension_unit'])
        decision = TechnicalUsageSourceObservation(**rec)
    elif kind == 'TechnicalUsageRecognitionDecision':
        rec['observation_identities'] = tuple(rec['observation_identities'])
        rec['dimension_unit'] = decode_dimension_unit(rec['dimension_unit'])
        rec['reopen_decision'] = None if rec['reopen_decision'] is None else Ref(**rec['reopen_decision'])
        decision = TechnicalUsageRecognitionDecision(**rec)
    elif kind == 'TechnicalUsageAdjustmentDecision':
        rec['expected_target_head'] = Ref(**rec['expected_target_head'])
        rec['dimension_unit'] = decode_dimension_unit(rec['dimension_unit'])
        rec['source_evidence'] = Ref(**rec['source_evidence'])
        decision = TechnicalUsageAdjustmentDecision(**rec)
    else:
        raise ValueError('usage-record-kind')
    return decision, Ref(**doc['application'])


class UsageLedgerStore:
    """Independent BP03R1 Usage Accounting Authority SQLite store."""

    def __init__(self, path, *, scope, authority, bp04_executor, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, USAGE_OWNER)
            and owner_ref(bp04_executor, BP04_EXECUTOR_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'usage-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._bp04_executor = bp04_executor
        self._lineage = lineage
        self._binding = _canonical({
            'format': USAGE_FORMAT, 'scope': asdict(scope), 'authority': asdict(authority),
            'bp04_executor': asdict(bp04_executor), 'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='usage') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='usage')
            self._history(db)

    def _check_scope(self, decision):
        _require(_decision_valid(decision), 'usage-decision-selection')
        _require(decision.lineage == self._lineage, 'usage-lineage-mismatch')
        _require((decision.scope, decision.authority) == (self._scope, self._authority), 'usage-scope-mismatch')

    @staticmethod
    def _apply_step(decision, application, raw, operations, observations, entries, chain_heads,
                    chain_net, occurrence_roots, watermark, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= decision.issued_at, 'usage-time-regression')
        _require(decision.reference.identity not in claimed_identities, 'usage-identity-claimed')
        entry = None
        if type(decision) is PlatformTechnicalOperation:
            _require(
                decision.operation_identity not in operations
                and decision.operation_identity not in claimed_identities,
                'usage-identity-claimed',
            )
            operations[decision.operation_identity] = decision
            claimed_identities.update((decision.reference.identity, decision.operation_identity))
            kind = 'usage-operation-registered'
        elif type(decision) is TechnicalUsageSourceObservation:
            _require(decision.operation_identity in operations, 'usage-unknown-operation')
            _require(
                decision.source_identity not in observations
                and decision.source_identity not in claimed_identities,
                'usage-identity-claimed',
            )
            observations[decision.source_identity] = decision
            claimed_identities.update((decision.reference.identity, decision.source_identity))
            kind = 'usage-observation-registered'
        elif type(decision) is TechnicalUsageRecognitionDecision:
            _require(decision.operation_identity in operations, 'usage-unknown-operation')
            for obs_id in decision.observation_identities:
                obs = observations.get(obs_id)
                _require(obs is not None and obs.operation_identity == decision.operation_identity,
                         'usage-observation-mismatch')
                _require(obs.dimension_unit == decision.dimension_unit, 'usage-dimension-unit-mismatch')
            if decision.outcome == 'allowed':
                _require(decision.occurrence_key not in occurrence_roots, 'usage-duplicate-original')
                _require(
                    decision.entry_identity not in entries
                    and decision.entry_identity not in claimed_identities,
                    'usage-identity-claimed',
                )
                entry_kind = 'late_original' if decision.late_original else 'original'
                entry_ref = state_ref(USAGE_OWNER, decision.entry_identity, 1, {
                    'entity': 'TechnicalUsageEntry', 'identity': decision.entry_identity,
                    'occurrence': decision.occurrence_key, 'operation': decision.operation_identity,
                    'kind': entry_kind, 'predecessor': None,
                    'dimension_unit': asdict(decision.dimension_unit), 'quantity': decision.quantity,
                    'decision': asdict(decision.reference),
                })
                entry = TechnicalUsageEntry(
                    entry_ref, decision.entry_identity, decision.entry_identity, decision.occurrence_key,
                    decision.operation_identity, entry_kind, None, decision.dimension_unit,
                    decision.quantity, decision.reference, decision.lineage,
                )
                entries[entry.identity] = entry
                occurrence_roots[decision.occurrence_key] = entry.identity
                chain_heads[entry.identity] = entry.reference
                chain_net[entry.identity] = decision.quantity
                watermark = state_ref(USAGE_OWNER, 'usage-watermark', 1 if watermark is None else next_rev(watermark), {
                    'entity': 'UsageWatermark', 'previous': None if watermark is None else asdict(watermark),
                    'entry': asdict(entry.reference),
                })
                claimed_identities.update((decision.reference.identity, entry.identity))
                kind = 'usage-entry-recognized'
            else:
                claimed_identities.add(decision.reference.identity)
                kind = 'usage-recognition-' + decision.outcome
        else:
            target = entries.get(decision.target_entry_identity)
            _require(target is not None, 'usage-unknown-predecessor')
            root_id = target.root_entry_identity
            _require(chain_heads.get(root_id) == decision.expected_target_head == target.reference,
                     'usage-stale-head')
            _require(target.dimension_unit == decision.dimension_unit, 'usage-dimension-unit-mismatch')
            if decision.adjustment_kind == 'reversal':
                _require(decision.delta_quantity < 0, 'usage-invalid-reversal-sign')
                _require(-decision.delta_quantity <= chain_net[root_id], 'usage-over-reversal')
            else:
                _require(chain_net[root_id] + decision.delta_quantity >= 0, 'usage-negative-net')
            if decision.outcome == 'allowed':
                _require(
                    decision.entry_identity not in entries
                    and decision.entry_identity not in claimed_identities,
                    'usage-identity-claimed',
                )
                entry_ref = state_ref(USAGE_OWNER, decision.entry_identity, 1, {
                    'entity': 'TechnicalUsageEntry', 'identity': decision.entry_identity,
                    'root': root_id, 'occurrence': target.occurrence_key,
                    'operation': target.operation_identity, 'kind': decision.adjustment_kind,
                    'predecessor': asdict(target.reference),
                    'dimension_unit': asdict(decision.dimension_unit), 'quantity': decision.delta_quantity,
                    'decision': asdict(decision.reference),
                })
                entry = TechnicalUsageEntry(
                    entry_ref, decision.entry_identity, root_id, target.occurrence_key,
                    target.operation_identity, decision.adjustment_kind, target.reference,
                    decision.dimension_unit, decision.delta_quantity, decision.reference, decision.lineage,
                )
                entries[entry.identity] = entry
                chain_heads[root_id] = entry.reference
                chain_net[root_id] += decision.delta_quantity
                watermark = state_ref(USAGE_OWNER, 'usage-watermark', 1 if watermark is None else next_rev(watermark), {
                    'entity': 'UsageWatermark', 'previous': None if watermark is None else asdict(watermark),
                    'entry': asdict(entry.reference),
                })
                claimed_identities.update((decision.reference.identity, entry.identity))
                kind = 'usage-entry-' + decision.adjustment_kind
            else:
                claimed_identities.add(decision.reference.identity)
                kind = 'usage-adjustment-' + decision.outcome

        event_identity = 'event-' + decision.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'usage-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(USAGE_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': USAGE_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'entry': None if entry is None else asdict(entry.reference),
            'watermark': None if watermark is None else asdict(watermark),
            'commercial_fact_mutated': False, 'dispatch_authorized': False,
            'capacity_modified': False, 'billing_invoiced': False,
        })
        return UsageReceipt(event_ref, kind, decision, application, entry, watermark, publication, False), watermark

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='usage')
        operations, observations, entries, chain_heads, chain_net = {}, {}, {}, {}, {}
        occurrence_roots, receipts, claimed_identities, history_refs = {}, {}, set(), []
        watermark, head, last_issued_at = None, None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                decision, application = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('usage-record-content') from error
            self._check_scope(decision)
            _require(
                owner_ref(application, BP04_EXECUTOR_OWNER)
                and raw == _encode_event(decision, application)
                and sequence == msg_seq == ordinal and request == decision.request and request not in receipts,
                'usage-record-integrity',
            )
            head, watermark = self._apply_step(
                decision, application, raw, operations, observations, entries, chain_heads,
                chain_net, occurrence_roots, watermark, claimed_identities, last_issued_at,
            )
            _require(message == head.publication, 'usage-publication-integrity')
            receipts[request] = head
            last_issued_at = decision.issued_at
            history_refs.extend((*_references(decision), application, head.reference))
            if head.entry is not None:
                history_refs.append(head.entry.reference)
            if watermark is not None:
                history_refs.append(watermark)
        _require(_consistent_versions(history_refs), 'usage-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'usage-store-head')
        return (head, operations, observations, entries, chain_heads, chain_net, occurrence_roots,
                watermark, receipts, claimed_identities, history_refs, last_issued_at)

    def _commit(self, *, selected, observed, application, app_frame, purpose, lineage_ref, now, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        decision = observed
        _require(selected == observed and _tick(now) and decision.issued_at == now and _ref(lineage_ref),
                 'usage-decision-selection')
        _require(
            application_auth_valid(application, USAGE_FORMAT)
            and application.executor == self._bp04_executor
            and application.decision == decision.reference
            and application.lineage == self._lineage and application.observed_at == now,
            'usage-application-auth',
        )
        verify_protected_frame(
            app_frame, application.reference, 'usage-application', application.executor,
            policy=self._authority, subject=self._scope, execution=decision.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='usage-application-proof',
        )
        frames = (app_frame,)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='usage') as db:
            (_, operations, observations, entries, chain_heads, chain_net, occurrence_roots, watermark,
             receipts, claimed_identities, history_refs, last_issued_at) = self._history(db)
            if decision.request in receipts:
                existing = receipts[decision.request]
                _require(
                    existing.decision == decision and existing.application == application.reference,
                    'usage-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == USAGE_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'usage-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, decision, application, lineage_ref), now=now, prefix='usage',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'usage-history-count')
            raw = _encode_event(decision, application.reference)
            _require(len(raw) <= MAX_RECORD, 'usage-record-size')
            receipt, new_watermark = self._apply_step(
                decision, application.reference, raw, operations, observations, entries, chain_heads,
                chain_net, occurrence_roots, watermark, claimed_identities, last_issued_at,
            )
            outputs = {decision.reference.identity, receipt.reference.identity}
            if receipt.entry is not None:
                outputs.add(receipt.entry.identity)
            existing_refs = tuple(_references((
                decision.scope, decision.authority, decision.lineage, application.reference,
                application.executor, lineage_ref, _access_records(frames),
            )))
            _require(not any(ref.owner == USAGE_OWNER and ref.identity in outputs for ref in existing_refs),
                     'usage-output-identity-conflict')
            extra_out = (receipt.entry.reference,) if receipt.entry is not None else ()
            wm_out = (new_watermark,) if new_watermark is not None else ()
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, decision, receipt.reference, *extra_out, *wm_out),
                now=now, prefix='usage',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, decision.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, _, _, _, _, _, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'usage-commit-integrity')
            return receipt

    def register_operation(self, **kwargs):
        _require(type(kwargs.get('observed')) is PlatformTechnicalOperation
                 and type(kwargs.get('selected')) is PlatformTechnicalOperation, 'usage-decision-selection')
        return self._commit(purpose=REGISTER_OP_PURPOSE, **kwargs)

    def register_observation(self, **kwargs):
        _require(type(kwargs.get('observed')) is TechnicalUsageSourceObservation
                 and type(kwargs.get('selected')) is TechnicalUsageSourceObservation, 'usage-decision-selection')
        return self._commit(purpose=REGISTER_OBS_PURPOSE, **kwargs)

    def apply_recognition(self, **kwargs):
        _require(type(kwargs.get('observed')) is TechnicalUsageRecognitionDecision
                 and type(kwargs.get('selected')) is TechnicalUsageRecognitionDecision, 'usage-decision-selection')
        return self._commit(purpose=RECOGNIZE_PURPOSE, **kwargs)

    def apply_adjustment(self, **kwargs):
        _require(type(kwargs.get('observed')) is TechnicalUsageAdjustmentDecision
                 and type(kwargs.get('selected')) is TechnicalUsageAdjustmentDecision, 'usage-decision-selection')
        return self._commit(purpose=ADJUST_PURPOSE, **kwargs)

    def read_current(self, *, target_kind, expected, frame, reader, lineage_ref, now, verify):
        _require(
            target_kind in ('watermark', 'entry') and owner_ref(expected, USAGE_OWNER)
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'usage-read-selection',
        )
        verify_protected_frame(
            frame, expected, 'usage-current-' + target_kind, self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_CURRENT_PURPOSE,
            verify=verify, reason='usage-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='usage') as db:
            _, _, _, entries, _, _, _, watermark, _, _, history_refs, _ = self._history(db)
            current = watermark if target_kind == 'watermark' else entries.get(expected.identity)
            current_ref = current if target_kind == 'watermark' else (None if current is None else current.reference)
            _require(current is not None and current_ref == expected, 'usage-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='usage-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, decision, expected, frame, reader, lineage_ref, now, verify):
        self._check_scope(decision)
        _require(
            owner_ref(expected, USAGE_OWNER) and expected.identity == 'event-' + decision.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'usage-recovery-selection',
        )
        _require(now >= decision.issued_at, 'usage-recovery-time')
        verify_protected_frame(
            frame, expected, 'usage-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=decision.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_HISTORY_PURPOSE,
            verify=verify, reason='usage-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='usage') as db:
            _, _, _, _, _, _, _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(decision.request)
            _require(receipt is not None and receipt.decision == decision and receipt.reference == expected,
                     'usage-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='usage-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
