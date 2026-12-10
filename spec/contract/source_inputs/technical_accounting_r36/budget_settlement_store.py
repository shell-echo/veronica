"""Independent BP03R1 Budget and Settlement Accounting Authority SQLite stores for r36 F04."""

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
    BUDGET_OWNER,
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
    dimension_unit_valid,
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


BUDGET_FORMAT = 'r36-bp03r1-budget-accounting-fixture-v1'
BUDGET_AUTH_PURPOSE = 'budget-authorization-record'
BUDGET_TRANSITION_PURPOSE = 'budget-transition-apply'
BUDGET_ADJUST_PURPOSE = 'budget-adjustment-apply'
BUDGET_READ_PURPOSE = 'budget-current-read'
BUDGET_RECOVER_PURPOSE = 'budget-history-read'

BUDGET_AUTH_OUTCOMES = frozenset(('authorized', 'denied', 'unresolved'))
BUDGET_TRANSITIONS = frozenset(('reserve', 'consume', 'release'))
BUDGET_ADJUST_KINDS = frozenset(('correction', 'reversal'))
VALID_RELEASE_PROOFS = frozenset(('cannot_occur', 'reconciled'))

SETTLEMENT_FORMAT = 'r36-bp03r1-settlement-accounting-fixture-v1'
CLOSURE_PURPOSE = 'settlement-closure-apply'
REOPEN_PURPOSE = 'settlement-reopen-apply'
FINALIZE_PURPOSE = 'settlement-finalization-apply'
NO_USAGE_PURPOSE = 'settlement-no-usage-apply'
SETTLEMENT_READ_PURPOSE = 'settlement-current-read'
SETTLEMENT_RECOVER_PURPOSE = 'settlement-history-read'

CLOSURE_OUTCOMES = frozenset(('closed', 'denied', 'unresolved'))
REOPEN_OUTCOMES = frozenset(('opened', 'denied', 'unresolved'))
FINALIZE_OUTCOMES = frozenset(('finalized', 'denied', 'unresolved'))
NO_USAGE_OUTCOMES = frozenset(('attested', 'denied', 'unresolved'))
FORBIDDEN_NO_USAGE_BASES = frozenset((
    'missing_telemetry', 'provider_zero', 'empty_query', 'timeout',
    'waiting_window_expiry', 'audit_text', 'operator_assertion',
))


# --- Budget Accounting Authority ---


@dataclass(frozen=True)
class BudgetAuthorizationDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    account: Ref
    policy_revision: Ref
    operation_authorization: Ref
    dimension_unit: DimensionUnit
    authorization_identity: str
    max_amount: int
    outcome: str
    expected_head: Optional[Ref]
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class BudgetTransitionDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    account: Ref
    dimension_unit: DimensionUnit
    transition_kind: str
    entry_identity: str
    authorization_identity: Optional[str]
    reservation_identity: Optional[str]
    expected_reservation_head: Optional[Ref]
    expected_head: Optional[Ref]
    amount: int
    dispatch_status: str
    release_proof_kind: Optional[str]
    outcome: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class BudgetLedgerAdjustmentDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    account: Ref
    dimension_unit: DimensionUnit
    target_entry_identity: str
    expected_target_head: Ref
    expected_head: Ref
    entry_identity: str
    adjustment_kind: str
    delta_amount: int
    outcome: str
    source_evidence: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class BudgetEntry:
    reference: Ref
    identity: str
    root_entry_identity: str
    kind: str
    predecessor: Optional[Ref]
    amount: int
    open_amount: int
    decision: Ref
    lineage: AccountingLineage


@dataclass(frozen=True)
class BudgetReceipt:
    reference: Ref
    kind: str
    decision: object
    application: Ref
    entry: Optional[BudgetEntry]
    watermark: Optional[Ref]
    reserved_total: int
    consumed_total: int
    publication: bytes
    historical: bool
    commercial_fact_mutated: bool = field(default=False, init=False)
    dispatch_authorized: bool = field(default=False, init=False)
    capacity_modified: bool = field(default=False, init=False)
    billing_invoiced: bool = field(default=False, init=False)


def budget_digest(record):
    return content_digest(record, BUDGET_FORMAT)


def _budget_decision_valid(decision):
    if type(decision) is BudgetAuthorizationDecision:
        ok = (
            owner_ref(decision.reference, BUDGET_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, BUDGET_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.account) and _ref(decision.policy_revision)
            and _ref(decision.operation_authorization) and dimension_unit_valid(decision.dimension_unit)
            and _token(decision.authorization_identity) and is_int(decision.max_amount) and decision.max_amount > 0
            and decision.outcome in BUDGET_AUTH_OUTCOMES
            and (decision.expected_head is None or owner_ref(decision.expected_head, BUDGET_OWNER))
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is BudgetTransitionDecision:
        if decision.transition_kind == 'reserve':
            kind_fields_ok = (
                _token(decision.authorization_identity)
                and decision.reservation_identity is None
                and decision.expected_reservation_head is None
                and decision.release_proof_kind is None
            )
        elif decision.transition_kind == 'consume':
            kind_fields_ok = (
                decision.authorization_identity is None
                and _token(decision.reservation_identity)
                and owner_ref(decision.expected_reservation_head, BUDGET_OWNER)
                and decision.release_proof_kind is None
            )
        elif decision.transition_kind == 'release':
            kind_fields_ok = (
                decision.authorization_identity is None
                and _token(decision.reservation_identity)
                and owner_ref(decision.expected_reservation_head, BUDGET_OWNER)
                and (decision.release_proof_kind is None or _token(decision.release_proof_kind))
            )
        else:
            kind_fields_ok = False
        ok = (
            owner_ref(decision.reference, BUDGET_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, BUDGET_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.account) and dimension_unit_valid(decision.dimension_unit)
            and decision.transition_kind in BUDGET_TRANSITIONS and _token(decision.entry_identity)
            and kind_fields_ok
            and (decision.expected_head is None or owner_ref(decision.expected_head, BUDGET_OWNER))
            and is_int(decision.amount) and decision.amount > 0
            and _token(decision.dispatch_status)
            and decision.outcome in DECISION_OUTCOMES
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is BudgetLedgerAdjustmentDecision:
        ok = (
            owner_ref(decision.reference, BUDGET_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, BUDGET_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.account) and dimension_unit_valid(decision.dimension_unit)
            and _token(decision.target_entry_identity) and owner_ref(decision.expected_target_head, BUDGET_OWNER)
            and owner_ref(decision.expected_head, BUDGET_OWNER) and _token(decision.entry_identity)
            and decision.adjustment_kind in BUDGET_ADJUST_KINDS
            and is_int(decision.delta_amount) and decision.delta_amount != 0
            and decision.outcome in DECISION_OUTCOMES and _ref(decision.source_evidence)
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    else:
        return False
    return ok and decision.reference.digest == budget_digest(decision)


def _encode_budget(decision, application):
    return _canonical({
        'format': BUDGET_FORMAT, 'kind': type(decision).__name__,
        'decision': asdict(decision), 'application': asdict(application),
    })


def _decode_budget(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(type(doc) is dict and doc.get('format') == BUDGET_FORMAT, 'budget-record-content')
    kind, rec = doc['kind'], dict(doc['decision'])
    rec['reference'] = Ref(**rec['reference'])
    rec['scope'] = Ref(**rec['scope'])
    rec['authority'] = Ref(**rec['authority'])
    rec['lineage'] = decode_lineage(rec['lineage'])
    rec['account'] = Ref(**rec['account'])
    rec['dimension_unit'] = decode_dimension_unit(rec['dimension_unit'])
    if kind == 'BudgetAuthorizationDecision':
        rec['policy_revision'] = Ref(**rec['policy_revision'])
        rec['operation_authorization'] = Ref(**rec['operation_authorization'])
        rec['expected_head'] = None if rec['expected_head'] is None else Ref(**rec['expected_head'])
        decision = BudgetAuthorizationDecision(**rec)
    elif kind == 'BudgetTransitionDecision':
        rec['expected_reservation_head'] = (
            None if rec['expected_reservation_head'] is None else Ref(**rec['expected_reservation_head'])
        )
        rec['expected_head'] = None if rec['expected_head'] is None else Ref(**rec['expected_head'])
        decision = BudgetTransitionDecision(**rec)
    elif kind == 'BudgetLedgerAdjustmentDecision':
        rec['expected_target_head'] = Ref(**rec['expected_target_head'])
        rec['expected_head'] = Ref(**rec['expected_head'])
        rec['source_evidence'] = Ref(**rec['source_evidence'])
        decision = BudgetLedgerAdjustmentDecision(**rec)
    else:
        raise ValueError('budget-record-kind')
    return decision, Ref(**doc['application'])


class BudgetLedgerStore:
    """Independent BP03R1 Budget Accounting Authority SQLite store."""

    def __init__(self, path, *, scope, authority, bp04_executor, account, policy_revision,
                 dimension_unit, limit_amount, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, BUDGET_OWNER)
            and owner_ref(bp04_executor, BP04_EXECUTOR_OWNER)
            and _ref(account) and _ref(policy_revision) and dimension_unit_valid(dimension_unit)
            and is_int(limit_amount) and limit_amount > 0
            and lineage_valid(lineage) and type(create) is bool,
            'budget-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._bp04_executor = bp04_executor
        self._account = account
        self._policy_revision = policy_revision
        self._dimension_unit = dimension_unit
        self._limit_amount = limit_amount
        self._lineage = lineage
        self._binding = _canonical({
            'format': BUDGET_FORMAT, 'scope': asdict(scope), 'authority': asdict(authority),
            'bp04_executor': asdict(bp04_executor), 'account': asdict(account),
            'policy_revision': asdict(policy_revision), 'dimension_unit': asdict(dimension_unit),
            'limit_amount': limit_amount, 'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='budget') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='budget')
            self._history(db)

    def _check_scope(self, decision):
        _require(_budget_decision_valid(decision), 'budget-decision-selection')
        _require(decision.lineage == self._lineage, 'budget-lineage-mismatch')
        _require(
            (decision.scope, decision.authority, decision.account, decision.dimension_unit)
            == (self._scope, self._authority, self._account, self._dimension_unit),
            'budget-scope-mismatch',
        )
        if type(decision) is BudgetAuthorizationDecision:
            _require(decision.policy_revision == self._policy_revision, 'budget-policy-mismatch')

    def _apply_step(self, decision, application, raw, auths, used_auths, entries, res_heads, res_open,
                    consume_heads, consume_net, totals, watermark, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= decision.issued_at, 'budget-time-regression')
        _require(decision.reference.identity not in claimed_identities, 'budget-identity-claimed')
        entry = None
        if type(decision) is BudgetAuthorizationDecision:
            _require(decision.expected_head == watermark, 'budget-stale-head')
            _require(decision.max_amount <= self._limit_amount, 'budget-limit-exceeded')
            _require(
                decision.authorization_identity not in auths
                and decision.authorization_identity not in claimed_identities,
                'budget-identity-claimed',
            )
            auths[decision.authorization_identity] = decision
            claimed_identities.update((decision.reference.identity, decision.authorization_identity))
            kind = 'budget-authorization-' + decision.outcome
        elif type(decision) is BudgetTransitionDecision:
            _require(decision.expected_head == watermark, 'budget-stale-head')
            if decision.transition_kind == 'reserve':
                auth = auths.get(decision.authorization_identity)
                _require(auth is not None and auth.outcome == 'authorized', 'budget-authorization-required')
                _require(decision.authorization_identity not in used_auths, 'budget-authorization-reused')
                _require(decision.amount <= auth.max_amount, 'budget-authorization-exceeded')
                if decision.outcome == 'allowed':
                    _require(totals['reserved'] + totals['consumed'] + decision.amount <= self._limit_amount,
                             'budget-insufficient-limit')
                    _require(decision.entry_identity not in entries
                             and decision.entry_identity not in claimed_identities, 'budget-identity-claimed')
                    entry_ref = state_ref(BUDGET_OWNER, decision.entry_identity, 1, {
                        'entity': 'BudgetEntry', 'identity': decision.entry_identity, 'kind': 'reserve',
                        'amount': decision.amount, 'decision': asdict(decision.reference),
                    })
                    entry = BudgetEntry(
                        entry_ref, decision.entry_identity, decision.entry_identity, 'reserve', None,
                        decision.amount, decision.amount, decision.reference, decision.lineage,
                    )
                    entries[entry.identity] = entry
                    used_auths.add(decision.authorization_identity)
                    res_heads[entry.identity] = entry.reference
                    res_open[entry.identity] = decision.amount
                    totals['reserved'] += decision.amount
                    watermark = state_ref(BUDGET_OWNER, 'budget-watermark',
                                          1 if watermark is None else next_rev(watermark), {
                                              'entity': 'BudgetWatermark',
                                              'previous': None if watermark is None else asdict(watermark),
                                              'entry': asdict(entry.reference),
                                          })
                    claimed_identities.update((decision.reference.identity, entry.identity))
                    kind = 'budget-reserved'
                else:
                    claimed_identities.add(decision.reference.identity)
                    kind = 'budget-reserve-' + decision.outcome
            elif decision.transition_kind == 'consume':
                res_id = decision.reservation_identity
                _require(res_id in res_heads, 'budget-unknown-reservation')
                _require(res_heads[res_id] == decision.expected_reservation_head, 'budget-stale-reservation-head')
                _require(decision.amount <= res_open[res_id], 'budget-over-consume')
                if decision.outcome == 'allowed':
                    _require(decision.dispatch_status == 'known_committed', 'budget-unknown-blocks-consume')
                    _require(decision.entry_identity not in entries
                             and decision.entry_identity not in claimed_identities, 'budget-identity-claimed')
                    entry_ref = state_ref(BUDGET_OWNER, decision.entry_identity, 1, {
                        'entity': 'BudgetEntry', 'identity': decision.entry_identity, 'kind': 'consume',
                        'predecessor': asdict(res_heads[res_id]), 'amount': decision.amount,
                        'decision': asdict(decision.reference),
                    })
                    new_open = res_open[res_id] - decision.amount
                    entry = BudgetEntry(
                        entry_ref, decision.entry_identity, decision.entry_identity, 'consume',
                        res_heads[res_id], decision.amount, new_open, decision.reference, decision.lineage,
                    )
                    entries[entry.identity] = entry
                    res_heads[res_id] = entry.reference
                    res_open[res_id] = new_open
                    consume_heads[entry.identity] = entry.reference
                    consume_net[entry.identity] = decision.amount
                    totals['reserved'] -= decision.amount
                    totals['consumed'] += decision.amount
                    watermark = state_ref(BUDGET_OWNER, 'budget-watermark', next_rev(watermark), {
                        'entity': 'BudgetWatermark', 'previous': asdict(watermark), 'entry': asdict(entry.reference),
                    })
                    claimed_identities.update((decision.reference.identity, entry.identity))
                    kind = 'budget-consumed'
                else:
                    claimed_identities.add(decision.reference.identity)
                    kind = 'budget-consume-' + decision.outcome
            else:
                res_id = decision.reservation_identity
                _require(res_id in res_heads, 'budget-unknown-reservation')
                _require(res_heads[res_id] == decision.expected_reservation_head, 'budget-stale-reservation-head')
                _require(decision.amount <= res_open[res_id], 'budget-over-release')
                if decision.outcome == 'allowed':
                    _require(
                        decision.dispatch_status == 'known_not_committed'
                        and decision.release_proof_kind in VALID_RELEASE_PROOFS,
                        'budget-unknown-blocks-release',
                    )
                    _require(decision.entry_identity not in entries
                             and decision.entry_identity not in claimed_identities, 'budget-identity-claimed')
                    entry_ref = state_ref(BUDGET_OWNER, decision.entry_identity, 1, {
                        'entity': 'BudgetEntry', 'identity': decision.entry_identity, 'kind': 'release',
                        'predecessor': asdict(res_heads[res_id]), 'amount': decision.amount,
                        'decision': asdict(decision.reference),
                    })
                    new_open = res_open[res_id] - decision.amount
                    entry = BudgetEntry(
                        entry_ref, decision.entry_identity, res_id, 'release',
                        res_heads[res_id], decision.amount, new_open, decision.reference, decision.lineage,
                    )
                    entries[entry.identity] = entry
                    res_heads[res_id] = entry.reference
                    res_open[res_id] = new_open
                    totals['reserved'] -= decision.amount
                    watermark = state_ref(BUDGET_OWNER, 'budget-watermark', next_rev(watermark), {
                        'entity': 'BudgetWatermark', 'previous': asdict(watermark), 'entry': asdict(entry.reference),
                    })
                    claimed_identities.update((decision.reference.identity, entry.identity))
                    kind = 'budget-released'
                else:
                    claimed_identities.add(decision.reference.identity)
                    kind = 'budget-release-' + decision.outcome
        else:
            _require(decision.expected_head == watermark, 'budget-stale-head')
            target = entries.get(decision.target_entry_identity)
            _require(target is not None and target.root_entry_identity in consume_heads, 'budget-unknown-predecessor')
            root_id = target.root_entry_identity
            _require(consume_heads[root_id] == decision.expected_target_head == target.reference,
                     'budget-stale-target-head')
            if decision.adjustment_kind == 'reversal':
                _require(decision.delta_amount < 0, 'budget-invalid-reversal-sign')
                _require(-decision.delta_amount <= consume_net[root_id], 'budget-over-reversal')
            else:
                _require(consume_net[root_id] + decision.delta_amount >= 0, 'budget-negative-net')
                _require(totals['reserved'] + totals['consumed'] + decision.delta_amount <= self._limit_amount,
                         'budget-insufficient-limit')
            if decision.outcome == 'allowed':
                _require(decision.entry_identity not in entries
                         and decision.entry_identity not in claimed_identities, 'budget-identity-claimed')
                entry_ref = state_ref(BUDGET_OWNER, decision.entry_identity, 1, {
                    'entity': 'BudgetEntry', 'identity': decision.entry_identity, 'kind': decision.adjustment_kind,
                    'predecessor': asdict(target.reference), 'amount': decision.delta_amount,
                    'decision': asdict(decision.reference),
                })
                entry = BudgetEntry(
                    entry_ref, decision.entry_identity, root_id, decision.adjustment_kind,
                    target.reference, decision.delta_amount, 0, decision.reference, decision.lineage,
                )
                entries[entry.identity] = entry
                consume_heads[root_id] = entry.reference
                consume_net[root_id] += decision.delta_amount
                totals['consumed'] += decision.delta_amount
                watermark = state_ref(BUDGET_OWNER, 'budget-watermark', next_rev(watermark), {
                    'entity': 'BudgetWatermark', 'previous': asdict(watermark), 'entry': asdict(entry.reference),
                })
                claimed_identities.update((decision.reference.identity, entry.identity))
                kind = 'budget-' + decision.adjustment_kind
            else:
                claimed_identities.add(decision.reference.identity)
                kind = 'budget-adjustment-' + decision.outcome

        event_identity = 'event-' + decision.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'budget-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(BUDGET_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': BUDGET_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'entry': None if entry is None else asdict(entry.reference),
            'watermark': None if watermark is None else asdict(watermark),
            'reserved_total': totals['reserved'], 'consumed_total': totals['consumed'],
            'commercial_fact_mutated': False, 'dispatch_authorized': False,
            'capacity_modified': False, 'billing_invoiced': False,
        })
        return (
            BudgetReceipt(event_ref, kind, decision, application, entry, watermark,
                          totals['reserved'], totals['consumed'], publication, False),
            watermark,
        )

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='budget')
        auths, used_auths, entries = {}, set(), {}
        res_heads, res_open, consume_heads, consume_net = {}, {}, {}, {}
        totals = {'reserved': 0, 'consumed': 0}
        receipts, claimed_identities, history_refs = {}, set(), []
        watermark, head, last_issued_at = None, None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                decision, application = _decode_budget(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('budget-record-content') from error
            self._check_scope(decision)
            _require(
                owner_ref(application, BP04_EXECUTOR_OWNER)
                and raw == _encode_budget(decision, application)
                and sequence == msg_seq == ordinal and request == decision.request and request not in receipts,
                'budget-record-integrity',
            )
            head, watermark = self._apply_step(
                decision, application, raw, auths, used_auths, entries, res_heads, res_open,
                consume_heads, consume_net, totals, watermark, claimed_identities, last_issued_at,
            )
            _require(message == head.publication, 'budget-publication-integrity')
            receipts[request] = head
            last_issued_at = decision.issued_at
            history_refs.extend((*_references(decision), application, head.reference))
            if head.entry is not None:
                history_refs.append(head.entry.reference)
            if watermark is not None:
                history_refs.append(watermark)
        _require(_consistent_versions(history_refs), 'budget-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'budget-store-head')
        return (head, auths, used_auths, entries, res_heads, res_open, consume_heads, consume_net,
                totals, watermark, receipts, claimed_identities, history_refs, last_issued_at)

    def _commit(self, *, selected, observed, application, app_frame, purpose, lineage_ref, now, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        decision = observed
        _require(selected == observed and _tick(now) and decision.issued_at == now and _ref(lineage_ref),
                 'budget-decision-selection')
        _require(
            application_auth_valid(application, BUDGET_FORMAT)
            and application.executor == self._bp04_executor
            and application.decision == decision.reference
            and application.lineage == self._lineage and application.observed_at == now,
            'budget-application-auth',
        )
        verify_protected_frame(
            app_frame, application.reference, 'budget-application', application.executor,
            policy=self._authority, subject=self._scope, execution=decision.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='budget-application-proof',
        )
        frames = (app_frame,)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='budget') as db:
            (_, auths, used_auths, entries, res_heads, res_open, consume_heads, consume_net,
             totals, watermark, receipts, claimed_identities, history_refs, last_issued_at) = self._history(db)
            if decision.request in receipts:
                existing = receipts[decision.request]
                _require(
                    existing.decision == decision and existing.application == application.reference,
                    'budget-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == BUDGET_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'budget-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, decision, application, lineage_ref), now=now, prefix='budget',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'budget-history-count')
            raw = _encode_budget(decision, application.reference)
            _require(len(raw) <= MAX_RECORD, 'budget-record-size')
            receipt, new_watermark = self._apply_step(
                decision, application.reference, raw, auths, used_auths, entries, res_heads, res_open,
                consume_heads, consume_net, totals, watermark, claimed_identities, last_issued_at,
            )
            outputs = {decision.reference.identity, receipt.reference.identity}
            if receipt.entry is not None:
                outputs.add(receipt.entry.identity)
            existing_refs = tuple(_references((
                decision.scope, decision.authority, decision.lineage, application.reference,
                application.executor, lineage_ref, _access_records(frames),
            )))
            _require(not any(ref.owner == BUDGET_OWNER and ref.identity in outputs for ref in existing_refs),
                     'budget-output-identity-conflict')
            extra_out = (receipt.entry.reference,) if receipt.entry is not None else ()
            wm_out = (new_watermark,) if new_watermark is not None else ()
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, decision, receipt.reference, *extra_out, *wm_out),
                now=now, prefix='budget',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, decision.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, _, _, _, _, _, _, _, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'budget-commit-integrity')
            return receipt

    def record_authorization(self, **kwargs):
        _require(type(kwargs.get('observed')) is BudgetAuthorizationDecision
                 and type(kwargs.get('selected')) is BudgetAuthorizationDecision, 'budget-decision-selection')
        return self._commit(purpose=BUDGET_AUTH_PURPOSE, **kwargs)

    def apply_transition(self, **kwargs):
        _require(type(kwargs.get('observed')) is BudgetTransitionDecision
                 and type(kwargs.get('selected')) is BudgetTransitionDecision, 'budget-decision-selection')
        return self._commit(purpose=BUDGET_TRANSITION_PURPOSE, **kwargs)

    def apply_adjustment(self, **kwargs):
        _require(type(kwargs.get('observed')) is BudgetLedgerAdjustmentDecision
                 and type(kwargs.get('selected')) is BudgetLedgerAdjustmentDecision, 'budget-decision-selection')
        return self._commit(purpose=BUDGET_ADJUST_PURPOSE, **kwargs)

    def read_current(self, *, expected, frame, reader, lineage_ref, now, verify):
        _require(owner_ref(expected, BUDGET_OWNER) and _ref(reader) and _ref(lineage_ref) and _tick(now),
                 'budget-read-selection')
        verify_protected_frame(
            frame, expected, 'budget-current-watermark', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=BUDGET_READ_PURPOSE,
            verify=verify, reason='budget-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='budget') as db:
            _, _, _, _, _, _, _, _, totals, watermark, _, _, history_refs, _ = self._history(db)
            _require(watermark is not None and watermark == expected, 'budget-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='budget-read')
            _require(problem is None, problem)
            return watermark, totals['reserved'], totals['consumed']

    def recover(self, *, decision, expected, frame, reader, lineage_ref, now, verify):
        self._check_scope(decision)
        _require(
            owner_ref(expected, BUDGET_OWNER) and expected.identity == 'event-' + decision.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'budget-recovery-selection',
        )
        _require(now >= decision.issued_at, 'budget-recovery-time')
        verify_protected_frame(
            frame, expected, 'budget-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=decision.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=BUDGET_RECOVER_PURPOSE,
            verify=verify, reason='budget-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='budget') as db:
            _, _, _, _, _, _, _, _, _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(decision.request)
            _require(receipt is not None and receipt.decision == decision and receipt.reference == expected,
                     'budget-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='budget-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)


# --- Settlement Accounting Authority ---


@dataclass(frozen=True)
class SettlementClosureDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    scope_revision: Ref
    expected_previous: Optional[Ref]
    usage_watermark: Optional[Ref]
    budget_watermark: Optional[Ref]
    operation_cut: Ref
    source_cut: Ref
    reconciliation_cut: Ref
    has_pending_or_unknown_operations: bool
    has_missing_required_sources: bool
    has_unapplied_decisions: bool
    has_unresolved_application: bool
    has_conflicting_observations: bool
    open_budget_reservations: int
    has_reconciliation_gap: bool
    waiting_window_expired: bool
    outcome: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class SettlementReopenDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    scope_revision: Ref
    expected_previous: Ref
    new_evidence: Ref
    outcome: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class UsageFinalizationDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    scope_revision: Ref
    expected_closed_head: Ref
    usage_watermark: Optional[Ref]
    budget_watermark: Optional[Ref]
    has_reconciliation_gap: bool
    outcome: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class NoUsageAttestationDecision:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    scope_revision: Ref
    expected_closed_head: Ref
    usage_entry_count: int
    budget_consumed_amount: int
    has_possibly_committed_dispatch: bool
    has_unresolved_budget: bool
    absence_proven_by_closed_cut: bool
    evidence_basis: str
    outcome: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class SettlementState:
    phase: str
    closure_head: Optional[Ref]
    closed_usage_watermark: Optional[Ref]
    closed_budget_watermark: Optional[Ref]
    finalization: Optional[Ref]
    no_usage_attestation: Optional[Ref]


@dataclass(frozen=True)
class SettlementReceipt:
    reference: Ref
    kind: str
    decision: object
    application: Ref
    state: SettlementState
    publication: bytes
    historical: bool
    commercial_fact_mutated: bool = field(default=False, init=False)
    dispatch_authorized: bool = field(default=False, init=False)
    capacity_modified: bool = field(default=False, init=False)
    billing_invoiced: bool = field(default=False, init=False)


def settlement_digest(record):
    return content_digest(record, SETTLEMENT_FORMAT)


def _settlement_decision_valid(decision):
    if type(decision) is SettlementClosureDecision:
        ok = (
            owner_ref(decision.reference, SETTLEMENT_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, SETTLEMENT_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.scope_revision)
            and (decision.expected_previous is None or owner_ref(decision.expected_previous, SETTLEMENT_OWNER))
            and (decision.usage_watermark is None or owner_ref(decision.usage_watermark, USAGE_OWNER))
            and (decision.budget_watermark is None or owner_ref(decision.budget_watermark, BUDGET_OWNER))
            and _ref(decision.operation_cut) and _ref(decision.source_cut) and _ref(decision.reconciliation_cut)
            and all(type(flag) is bool for flag in (
                decision.has_pending_or_unknown_operations, decision.has_missing_required_sources,
                decision.has_unapplied_decisions, decision.has_unresolved_application,
                decision.has_conflicting_observations, decision.has_reconciliation_gap,
                decision.waiting_window_expired,
            ))
            and is_int(decision.open_budget_reservations) and decision.open_budget_reservations >= 0
            and decision.outcome in CLOSURE_OUTCOMES
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is SettlementReopenDecision:
        ok = (
            owner_ref(decision.reference, SETTLEMENT_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, SETTLEMENT_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.scope_revision) and owner_ref(decision.expected_previous, SETTLEMENT_OWNER)
            and _ref(decision.new_evidence) and decision.outcome in REOPEN_OUTCOMES
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is UsageFinalizationDecision:
        ok = (
            owner_ref(decision.reference, SETTLEMENT_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, SETTLEMENT_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.scope_revision) and owner_ref(decision.expected_closed_head, SETTLEMENT_OWNER)
            and (decision.usage_watermark is None or owner_ref(decision.usage_watermark, USAGE_OWNER))
            and (decision.budget_watermark is None or owner_ref(decision.budget_watermark, BUDGET_OWNER))
            and type(decision.has_reconciliation_gap) is bool
            and decision.outcome in FINALIZE_OUTCOMES
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    elif type(decision) is NoUsageAttestationDecision:
        ok = (
            owner_ref(decision.reference, SETTLEMENT_OWNER) and _ref(decision.scope)
            and owner_ref(decision.authority, SETTLEMENT_OWNER) and lineage_valid(decision.lineage)
            and _ref(decision.scope_revision) and owner_ref(decision.expected_closed_head, SETTLEMENT_OWNER)
            and is_int(decision.usage_entry_count) and decision.usage_entry_count >= 0
            and is_int(decision.budget_consumed_amount) and decision.budget_consumed_amount >= 0
            and all(type(flag) is bool for flag in (
                decision.has_possibly_committed_dispatch, decision.has_unresolved_budget,
                decision.absence_proven_by_closed_cut,
            ))
            and _token(decision.evidence_basis) and decision.outcome in NO_USAGE_OUTCOMES
            and _token(decision.reason) and _token(decision.request) and _tick(decision.issued_at)
        )
    else:
        return False
    return ok and decision.reference.digest == settlement_digest(decision)


def _encode_settlement(decision, application):
    return _canonical({
        'format': SETTLEMENT_FORMAT, 'kind': type(decision).__name__,
        'decision': asdict(decision), 'application': asdict(application),
    })


def _decode_settlement(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(type(doc) is dict and doc.get('format') == SETTLEMENT_FORMAT, 'settlement-record-content')
    kind, rec = doc['kind'], dict(doc['decision'])
    rec['reference'] = Ref(**rec['reference'])
    rec['scope'] = Ref(**rec['scope'])
    rec['authority'] = Ref(**rec['authority'])
    rec['lineage'] = decode_lineage(rec['lineage'])
    rec['scope_revision'] = Ref(**rec['scope_revision'])
    if kind == 'SettlementClosureDecision':
        rec['expected_previous'] = None if rec['expected_previous'] is None else Ref(**rec['expected_previous'])
        rec['usage_watermark'] = None if rec['usage_watermark'] is None else Ref(**rec['usage_watermark'])
        rec['budget_watermark'] = None if rec['budget_watermark'] is None else Ref(**rec['budget_watermark'])
        rec['operation_cut'] = Ref(**rec['operation_cut'])
        rec['source_cut'] = Ref(**rec['source_cut'])
        rec['reconciliation_cut'] = Ref(**rec['reconciliation_cut'])
        decision = SettlementClosureDecision(**rec)
    elif kind == 'SettlementReopenDecision':
        rec['expected_previous'] = Ref(**rec['expected_previous'])
        rec['new_evidence'] = Ref(**rec['new_evidence'])
        decision = SettlementReopenDecision(**rec)
    elif kind == 'UsageFinalizationDecision':
        rec['expected_closed_head'] = Ref(**rec['expected_closed_head'])
        rec['usage_watermark'] = None if rec['usage_watermark'] is None else Ref(**rec['usage_watermark'])
        rec['budget_watermark'] = None if rec['budget_watermark'] is None else Ref(**rec['budget_watermark'])
        decision = UsageFinalizationDecision(**rec)
    elif kind == 'NoUsageAttestationDecision':
        rec['expected_closed_head'] = Ref(**rec['expected_closed_head'])
        decision = NoUsageAttestationDecision(**rec)
    else:
        raise ValueError('settlement-record-kind')
    return decision, Ref(**doc['application'])


class SettlementStore:
    """Independent BP03R1 Settlement Accounting Authority SQLite store."""

    def __init__(self, path, *, scope, authority, bp04_executor, scope_revision, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, SETTLEMENT_OWNER)
            and owner_ref(bp04_executor, BP04_EXECUTOR_OWNER)
            and _ref(scope_revision) and lineage_valid(lineage) and type(create) is bool,
            'settlement-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._bp04_executor = bp04_executor
        self._scope_revision = scope_revision
        self._lineage = lineage
        self._binding = _canonical({
            'format': SETTLEMENT_FORMAT, 'scope': asdict(scope), 'authority': asdict(authority),
            'bp04_executor': asdict(bp04_executor), 'scope_revision': asdict(scope_revision),
            'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='settlement') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='settlement')
            self._history(db)

    def _check_scope(self, decision):
        _require(_settlement_decision_valid(decision), 'settlement-decision-selection')
        _require(decision.lineage == self._lineage, 'settlement-lineage-mismatch')
        _require(
            (decision.scope, decision.authority, decision.scope_revision)
            == (self._scope, self._authority, self._scope_revision),
            'settlement-scope-mismatch',
        )

    @staticmethod
    def _apply_step(decision, application, raw, state, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= decision.issued_at, 'settlement-time-regression')
        _require(decision.reference.identity not in claimed_identities, 'settlement-identity-claimed')
        if type(decision) is SettlementClosureDecision:
            _require(state.phase in ('open', 'reopened'), 'settlement-invalid-transition')
            _require(decision.expected_previous == state.closure_head, 'settlement-stale-head')
            if decision.outcome == 'closed':
                blocked = (
                    decision.has_pending_or_unknown_operations or decision.has_missing_required_sources
                    or decision.has_unapplied_decisions or decision.has_unresolved_application
                    or decision.has_conflicting_observations or decision.open_budget_reservations > 0
                    or decision.has_reconciliation_gap
                )
                _require(not blocked, 'settlement-unresolved-blocks-closure')
                new_head = state_ref(SETTLEMENT_OWNER, 'settlement-closure-head',
                                     1 if state.closure_head is None else next_rev(state.closure_head), {
                                         'entity': 'SettlementClosureHead', 'phase': 'closed',
                                         'previous': None if state.closure_head is None else asdict(state.closure_head),
                                         'decision': asdict(decision.reference),
                                     })
                state = SettlementState(
                    'closed', new_head, decision.usage_watermark, decision.budget_watermark,
                    None, None,
                )
                kind = 'settlement-closed'
            else:
                kind = 'settlement-closure-' + decision.outcome
        elif type(decision) is SettlementReopenDecision:
            _require(state.phase in ('closed', 'finalized'), 'settlement-invalid-transition')
            _require(decision.expected_previous == state.closure_head, 'settlement-stale-head')
            if decision.outcome == 'opened':
                new_head = state_ref(SETTLEMENT_OWNER, 'settlement-closure-head', next_rev(state.closure_head), {
                    'entity': 'SettlementClosureHead', 'phase': 'reopened',
                    'previous': asdict(state.closure_head), 'decision': asdict(decision.reference),
                })
                state = SettlementState('reopened', new_head, None, None, None, None)
                kind = 'settlement-reopened'
            else:
                kind = 'settlement-reopen-' + decision.outcome
        elif type(decision) is UsageFinalizationDecision:
            _require(state.phase == 'closed', 'settlement-not-closed')
            _require(decision.expected_closed_head == state.closure_head, 'settlement-stale-head')
            _require(
                (decision.usage_watermark, decision.budget_watermark)
                == (state.closed_usage_watermark, state.closed_budget_watermark),
                'settlement-watermark-mismatch',
            )
            if decision.outcome == 'finalized':
                _require(not decision.has_reconciliation_gap, 'settlement-reconciliation-gap')
                new_head = state_ref(SETTLEMENT_OWNER, 'settlement-closure-head', next_rev(state.closure_head), {
                    'entity': 'SettlementClosureHead', 'phase': 'finalized',
                    'previous': asdict(state.closure_head), 'decision': asdict(decision.reference),
                })
                state = SettlementState(
                    'finalized', new_head, state.closed_usage_watermark, state.closed_budget_watermark,
                    decision.reference, state.no_usage_attestation,
                )
                kind = 'settlement-finalized'
            else:
                kind = 'settlement-finalization-' + decision.outcome
        else:
            _require(state.phase in ('closed', 'finalized'), 'settlement-not-closed')
            _require(decision.expected_closed_head == state.closure_head, 'settlement-stale-head')
            if decision.outcome == 'attested':
                _require(state.no_usage_attestation is None, 'settlement-already-attested')
                _require(
                    state.closed_usage_watermark is None
                    and decision.evidence_basis == 'closed_cut_policy'
                    and decision.evidence_basis not in FORBIDDEN_NO_USAGE_BASES
                    and decision.absence_proven_by_closed_cut is True
                    and decision.usage_entry_count == 0 and decision.budget_consumed_amount == 0
                    and not decision.has_possibly_committed_dispatch and not decision.has_unresolved_budget,
                    'settlement-invalid-no-usage-basis',
                )
                state = replace(state, no_usage_attestation=decision.reference)
                kind = 'settlement-no-usage-attested'
            else:
                kind = 'settlement-no-usage-' + decision.outcome

        claimed_identities.add(decision.reference.identity)
        event_identity = 'event-' + decision.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'settlement-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(SETTLEMENT_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': SETTLEMENT_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'phase': state.phase,
            'closure_head': None if state.closure_head is None else asdict(state.closure_head),
            'finalization': None if state.finalization is None else asdict(state.finalization),
            'no_usage_attestation': (
                None if state.no_usage_attestation is None else asdict(state.no_usage_attestation)
            ),
            'commercial_fact_mutated': False, 'dispatch_authorized': False,
            'capacity_modified': False, 'billing_invoiced': False,
        })
        return SettlementReceipt(event_ref, kind, decision, application, state, publication, False), state

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='settlement')
        state = SettlementState('open', None, None, None, None, None)
        receipts, claimed_identities, history_refs = {}, set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                decision, application = _decode_settlement(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('settlement-record-content') from error
            self._check_scope(decision)
            _require(
                owner_ref(application, BP04_EXECUTOR_OWNER)
                and raw == _encode_settlement(decision, application)
                and sequence == msg_seq == ordinal and request == decision.request and request not in receipts,
                'settlement-record-integrity',
            )
            head, state = self._apply_step(decision, application, raw, state, claimed_identities, last_issued_at)
            _require(message == head.publication, 'settlement-publication-integrity')
            receipts[request] = head
            last_issued_at = decision.issued_at
            history_refs.extend((*_references(decision), application, head.reference))
            if state.closure_head is not None:
                history_refs.append(state.closure_head)
        _require(_consistent_versions(history_refs), 'settlement-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'settlement-store-head')
        return head, state, receipts, claimed_identities, history_refs, last_issued_at

    def _commit(self, *, selected, observed, application, app_frame, purpose, lineage_ref, now, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        decision = observed
        _require(selected == observed and _tick(now) and decision.issued_at == now and _ref(lineage_ref),
                 'settlement-decision-selection')
        _require(
            application_auth_valid(application, SETTLEMENT_FORMAT)
            and application.executor == self._bp04_executor
            and application.decision == decision.reference
            and application.lineage == self._lineage and application.observed_at == now,
            'settlement-application-auth',
        )
        verify_protected_frame(
            app_frame, application.reference, 'settlement-application', application.executor,
            policy=self._authority, subject=self._scope, execution=decision.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='settlement-application-proof',
        )
        frames = (app_frame,)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='settlement') as db:
            _, state, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            if decision.request in receipts:
                existing = receipts[decision.request]
                _require(
                    existing.decision == decision and existing.application == application.reference,
                    'settlement-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == SETTLEMENT_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'settlement-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, decision, application, lineage_ref), now=now, prefix='settlement',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'settlement-history-count')
            raw = _encode_settlement(decision, application.reference)
            _require(len(raw) <= MAX_RECORD, 'settlement-record-size')
            receipt, new_state = self._apply_step(
                decision, application.reference, raw, state, claimed_identities, last_issued_at,
            )
            outputs = {decision.reference.identity, receipt.reference.identity}
            existing_refs = tuple(_references((
                decision.scope, decision.authority, decision.lineage, application.reference,
                application.executor, lineage_ref, _access_records(frames),
            )))
            _require(not any(ref.owner == SETTLEMENT_OWNER and ref.identity in outputs for ref in existing_refs),
                     'settlement-output-identity-conflict')
            head_out = (new_state.closure_head,) if new_state.closure_head is not None else ()
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, decision, receipt.reference, *head_out),
                now=now, prefix='settlement',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, decision.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'settlement-commit-integrity')
            return receipt

    def apply_closure(self, **kwargs):
        _require(type(kwargs.get('observed')) is SettlementClosureDecision
                 and type(kwargs.get('selected')) is SettlementClosureDecision, 'settlement-decision-selection')
        return self._commit(purpose=CLOSURE_PURPOSE, **kwargs)

    def apply_reopen(self, **kwargs):
        _require(type(kwargs.get('observed')) is SettlementReopenDecision
                 and type(kwargs.get('selected')) is SettlementReopenDecision, 'settlement-decision-selection')
        return self._commit(purpose=REOPEN_PURPOSE, **kwargs)

    def apply_finalization(self, **kwargs):
        _require(type(kwargs.get('observed')) is UsageFinalizationDecision
                 and type(kwargs.get('selected')) is UsageFinalizationDecision, 'settlement-decision-selection')
        return self._commit(purpose=FINALIZE_PURPOSE, **kwargs)

    def apply_no_usage_attestation(self, **kwargs):
        _require(type(kwargs.get('observed')) is NoUsageAttestationDecision
                 and type(kwargs.get('selected')) is NoUsageAttestationDecision, 'settlement-decision-selection')
        return self._commit(purpose=NO_USAGE_PURPOSE, **kwargs)

    def read_current(self, *, expected, frame, reader, lineage_ref, now, verify):
        _require(owner_ref(expected, SETTLEMENT_OWNER) and _ref(reader) and _ref(lineage_ref) and _tick(now),
                 'settlement-read-selection')
        verify_protected_frame(
            frame, expected, 'settlement-current-head', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=SETTLEMENT_READ_PURPOSE,
            verify=verify, reason='settlement-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='settlement') as db:
            _, state, _, _, history_refs, _ = self._history(db)
            _require(state.closure_head is not None and state.closure_head == expected, 'settlement-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='settlement-read')
            _require(problem is None, problem)
            return state

    def recover(self, *, decision, expected, frame, reader, lineage_ref, now, verify):
        self._check_scope(decision)
        _require(
            owner_ref(expected, SETTLEMENT_OWNER) and expected.identity == 'event-' + decision.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'settlement-recovery-selection',
        )
        _require(now >= decision.issued_at, 'settlement-recovery-time')
        verify_protected_frame(
            frame, expected, 'settlement-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=decision.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=SETTLEMENT_RECOVER_PURPOSE,
            verify=verify, reason='settlement-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='settlement') as db:
            _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(decision.request)
            _require(receipt is not None and receipt.decision == decision and receipt.reference == expected,
                     'settlement-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='settlement-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
