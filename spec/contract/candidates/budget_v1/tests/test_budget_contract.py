"""Synthetic finite Budget inputs; no funds, dispatch, or Settlement issuance."""
import copy
import sys
import unittest
from unittest.mock import patch
import validate_budget as v

c = v.c
sys.modules['validate_usage'] = v.u
t = v.launcher.load_checked('_ct20_fixture_inputs', v.ROOT.parent / 'usage_v1/tests/test_usage_contract.py',
                            'a701120c674bd84c45a38dae62429674c298c9b159c758776ff28540eb44adb1')
SCHEMAS = v.Schemas()
ext = t.t.ext


class Builder:
    def __init__(self, two_operations=False, authorization='authorized'):
        self.b, self.auth = t.t.ready(authorize=authorization == 'authorized')
        if authorization == 'denied':
            self.b.authorize(self.auth, parent=self.b.root_grant, policy_changes={'effect':'deny'})
        operations = [(self.b.op, self.b.decision)]
        if two_operations:
            self.b.op = self.b.add('requested-operation', 'operation-two', self.b.body(self.b.op))
            self.b.decision = None
            self.b.authorize(self.auth, parent=self.b.root_grant)
            operations.append((self.b.op, self.b.decision))
        self.source, self.bootstrap = self.b.source.history(), self.auth.history()
        self.m = v.Model(self.source, self.bootstrap, schemas=SCHEMAS)
        self.records, self.current, self.sequence = [], [], 0
        self.operations, self.authorizations = operations, {}
        self.reservations, self.settlements = {}, {}
        self.now, self.deadline = 10, 60
        self.quantity = dict(coefficient='700', scale=3)
        base = dict(issuer='BP03R1-Budget', scope=self.b.scope, actor=self.b.actor,
                    state='active', valid_from=0, expires_at=90)
        self.authority = self.add('budget-authority', 'authority', base)
        self.dimension = self.add('budget-dimension', 'dimension', dict(base, name='technical-work'))
        self.unit = self.add('budget-unit', 'unit', dict(base, name='work-unit', dimension=self.dimension, scale=3))
        self.account = self.add('budget-account', 'account', dict(base, dimension=self.dimension, unit=self.unit, previous=None))
        self.policy = self.add('budget-policy', 'policy', dict(base, account=self.account, authority=self.authority,
                                                              limit=dict(coefficient='1000', scale=3), previous=None))
        for index, (subject, _) in enumerate(operations):
            self.settlements[index] = self.add('budget-settlement', 'settlement-' + str(index),
                dict(issuer='BP03R1-Settlement', scope=self.b.scope, account=self.account, subject=subject,
                     scope_revision=ext('settlement-scope'), state='open', valid_from=0, expires_at=90))
        self.head = self.watermark = self.decision = self.application = self.attempt = self.observation = None
        self.select(0)

    def select(self, index):
        self.index = index
        self.subject, self.authorization = self.operations[index]
        self.settlement = self.settlements[index]
        self.budget_authorization = self.authorizations.get(index)
        self.reservation = self.reservations.get(index)

    def add(self, kind, name, payload, revision='1'):
        row = c.record(kind, name, payload, revision)
        existing = next((r for r in self.records if c.key(r['ref']) == c.key(row['ref'])), None)
        if existing is not None:
            assert existing == row
            return row['ref']
        self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref):
        return copy.deepcopy(next(r['payload'] for r in self.records if r['ref'] == ref))

    def advance(self, ref, **changes):
        p = dict(self.body(ref), **changes)
        if ref['kind'] in ('budget-account', 'budget-policy') and 'previous' not in changes:
            p['previous'] = ref
        return self.add(ref['kind'], ref['id'], p, str(int(ref['revision']) + 1))

    def db(self):
        return copy.deepcopy(dict(records=self.records, current=self.current, authorization=self.b.db()))

    def sign(self, e):
        e = copy.deepcopy(e)
        e['request']['source_base'] = self.m._base
        e['request']['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(e['request'])
        return e

    def closed(self, outcome='opened', **changes):
        self.settlement = self.advance(self.settlement, state='closed')
        self.settlements[self.index] = self.settlement
        p = dict(issuer='BP03R1-Settlement', scope=self.b.scope, account=self.account, subject=self.subject,
                 scope_revision=ext('settlement-scope'), valid_from=0, expires_at=90,
                 outcome=outcome, settlement=self.settlement, source_cut=ext('source-cut'),
                 expected_head=self.head, expected_watermark=self.watermark)
        p.update(changes)
        self.reopen = self.add('budget-reopen', 'reopen-' + str(self.index), p)
        return self.reopen

    def envelope(self, op='authorize', **fields):
        self.sequence += 1
        effect = fields.pop('effect', 'allow')
        outcome = fields.pop('outcome', 'applied')
        result_changes = fields.pop('result_changes', {})
        q = dict(operation=op, issuer='BP03R1-Budget' if op in ('authorize','transition','adjust') else 'BP04',
                 idempotency='ct20-request-' + str(self.sequence), scope=self.b.scope, actor=self.b.actor, now=self.now)
        if op in ('authorize','transition','adjust'):
            kind = fields.pop('kind', 'reserve' if op == 'transition' and self.reservation is None else
                              'consume' if op == 'transition' else 'correction')
            quantity = fields.pop('quantity', self.quantity if op == 'authorize' else dict(coefficient='300', scale=3))
            q.update(authority=self.authority, account=self.account, policy=self.policy, rule=None,
                     subject=self.subject, authorization=self.authorization, dimension=self.dimension,
                     unit=self.unit, quantity=quantity, deadline=self.deadline, source_cut=ext('source-cut'),
                     settlement=self.settlement, reopen=getattr(self, 'reopen', None),
                     expected_head=self.head, expected_watermark=self.watermark)
            if op == 'authorize':
                q.update(expected=self.budget_authorization)
            else:
                q.update(budget_authorization=self.budget_authorization, proof=None, expected=self.decision,
                         kind=kind, reservation=None if kind == 'reserve' else self.reservation,
                         target=None if op == 'transition' else self.head)
        elif op == 'begin-application':
            q.update(decision=self.decision, expected=self.application, expected_watermark=self.watermark)
        else:
            q.update(application=self.application, expected_watermark=self.watermark)
            p = dict(issuer='BP04', decision=self.decision, attempt=self.attempt, application=self.application,
                     outcome=outcome, reason='protected budget outcome', valid_from=0, expires_at=90)
            if op == 'report-application':
                p.update(result_changes)
                q['observation'] = self.add('application-observation', 'observation-' + str(self.sequence), p)
            else:
                p.update(observation=self.observation)
                p.update(result_changes)
                name = 'reconciliation-' + c.digest(self.attempt)
                revision = str(1 + max([int(r['ref']['revision']) for r in self.records
                    if c.slot(r['ref']) == ('application-reconciliation', name)] or [0]))
                q['reconciliation'] = self.add('application-reconciliation', name, p, revision)
        q.update(fields)
        if op in ('authorize','transition','adjust'):
            digest = c.digest(v.semantic(q))
            if q['rule'] is None:
                q['rule'] = self.add('budget-rule', digest, dict(issuer='BP03R1-Budget', scope=q['scope'], actor=q['actor'],
                    authority=q['authority'], request_digest=digest, valid_from=0, expires_at=90,
                    effect=effect, reason='protected budget rule'))
            if op != 'authorize' and q['proof'] is None:
                if op == 'transition': basis = {'reserve':'governed-reservation', 'consume':'governed-consumption',
                                                'release':'governed-non-consumption'}[q['kind']]
                else:
                    delta = int(q['quantity']['coefficient']) * (-1 if q['kind'] == 'reversal' else 1)
                    target_kind = self.m.resolve(q['target'], 'budget-entry')['kind'] if q['target'] in self.m._entries.values() else 'reserve'
                    if target_kind == 'reserve' and delta < 0:
                        basis = 'governed-non-consumption'
                    elif delta > 0 and target_kind in ('consume', 'release'):
                        basis = 'governed-consumption' if target_kind == 'consume' else 'governed-non-consumption'
                    else:
                        basis = 'governed-adjustment'
                q['proof'] = self.add('budget-proof', digest, dict(issuer='BP03R1-Budget', scope=q['scope'], actor=q['actor'],
                    authority=q['authority'], request_digest=digest, valid_from=0, expires_at=90,
                    state='active', basis=basis, source=ext('protected-provenance')))
        return self.sign(dict(database=self.db(), request=q))

    def apply(self, op='authorize', **fields):
        e = self.envelope(op, **fields); r = self.m.apply(e)
        if op == 'authorize':
            self.budget_authorization = r['decision']; self.authorizations[self.index] = r['decision']
        elif op in ('transition','adjust'):
            if r['decision'] != self.decision:
                self.application = self.attempt = self.observation = None
            self.decision = r['decision']
        for k in ('application','attempt','watermark'):
            if k in r: setattr(self, k, r[k])
        if 'entry' in r:
            self.head = r['entry']
            if op in ('report-application','reconcile-application') and r['reservation'] is not None:
                self.reservation = r['reservation']; self.reservations[self.index] = r['reservation']
        if op == 'report-application': self.observation = e['request']['observation']
        return r

    def commit(self, op='transition', **fields):
        r = self.apply(op, **fields)
        assert r['outcome'] == 'allowed', r
        self.apply('begin-application')
        return self.apply('report-application')

    def recover(self):
        return v.Model(self.source, self.bootstrap, self.m.history(), schemas=SCHEMAS)


CASES = {
    'authorization-and-reserve': 'test_authorization_and_reserve',
    'consume-release-proof': 'test_consume_release_proof',
    'adjustment-bounds': 'test_adjustment_bounds',
    'unknown-hold': 'test_unknown_hold',
    'atomic-publication': 'test_atomic_publication',
    'separate-operation-authorization': 'test_operation_authorization_required',
    'last-amount-two-operations': 'test_last_amount_two_actual_operations',
    'consumption-release-race': 'test_consume_release_race',
    'prebuilt-consume-release-head-race': 'test_prebuilt_consume_release_race',
    'prebuilt-two-reservations-head-race': 'test_prebuilt_reserve_race',
    'closed-adjustment-chain': 'test_adjustment_targets_and_effective_quantities',
    'protected-proof-not-dispatch': 'test_release_proof_is_not_dispatch',
    'negative-successor': 'test_negative_authorization_successor',
    'closure-reopen': 'test_closed_settlement_requires_reopen',
    'unknown-not-applied-retry': 'test_not_applied_same_decision_retry',
    'late-failure-atomic': 'test_late_failure_matrix',
    'historical-replay-recovery': 'test_replay_recovery_and_tamper',
    'reservation-decrease-needs-nonconsumption': 'test_reservation_decrease_proof_and_replay',
    'authorization-slot-once': 'test_authorization_slot_used_once',
    'account-identity-and-policy-predecessor': 'test_account_identity_and_policy_predecessor',
    'sticky-revocation': 'test_policy_revocation_cannot_restore',
    'closed-knowledge-survives-open-status': 'test_closed_knowledge_survives_open_status',
    'exact-application-observation': 'test_application_observation_binding',
    'historical-applied-entry': 'test_old_applied_application_returns_own_entry',
    'schema-closed-quantity': 'test_schema_closed_quantity_and_refs',
    'budget-authorization-required-for-reserve': 'test_budget_authorization_required_for_reserve',
    'policy-high-water-detached-recovery': 'test_policy_high_water_after_recovery',
    'lineage-growth-historical-replay': 'test_lineage_growth_replay_and_fresh_check',
    'new-attempt-revocation-first-and-retry': 'test_new_attempt_revocation_first_and_retry',
    'new-attempt-proof-rule-and-deadline': 'test_new_attempt_proof_rule_and_deadline',
    'new-attempt-observed-highwater-recovery': 'test_new_attempt_highwater_replay_and_recovery',
    'old-attempt-converges-after-revocation': 'test_pending_and_unknown_converge_after_new_input_failure',
}


class BudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, m, e, code=None):
        before = (m.snapshot(), m.history())
        with self.assertRaises(v.Rejection) as caught: m.apply(e)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual((m.snapshot(), m.history()), before)

    def unresolved(self, b, op='authorize', **fields):
        before = len(b.m.snapshot()['entries'])
        r = b.apply(op, **fields)
        self.assertEqual(r['outcome'], 'unresolved')
        self.assertEqual(len(b.m.snapshot()['entries']), before)
        return r

    def reject_code(self, m, e, code):
        SCHEMAS.check(e)
        self.reject(m, e, code)

    def knowledge(self, m):
        return copy.deepcopy((m.snapshot(), m.history(), m._replays, m._bindings, m._observed,
                              m._auth_heads, m._used_auth, m._account_ids, m._closed, m._revoked))

    def unresolved_attempt(self, b, e, check_code=None):
        SCHEMAS.check(e)
        before = b.m.snapshot(); prior_history = b.m.history()
        result = b.m.apply(e)
        self.assertEqual(result['application_outcome'], 'unresolved')
        self.assertEqual(result['reason'], 'new-attempt-input-unresolved')
        if check_code: self.assertEqual(result['check_code'], check_code)
        self.assertEqual([r['ref']['kind'] for r in result['records']],
                         ['budget-event', 'budget-publication-intent'])
        self.assertEqual(result['records'][-1]['payload']['facts'], [])
        after = b.m.snapshot()
        for key in ('heads', 'watermarks', 'reservations', 'effective', 'decisions',
                    'authorizations', 'applications', 'pending', 'claims', 'entries'):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(b.m.history(), prior_history + [e])
        return result

    def test_authorization_and_reserve(self):
        b = Builder(); authorized = b.apply()
        self.assertEqual(authorized['outcome'], 'authorized')
        self.assertEqual(b.m.snapshot()['entries'], {})
        reserved = b.commit()
        self.assertEqual(b.m.resolve(reserved['entry'], 'budget-entry')['kind'], 'reserve')
        self.assertEqual(b.m._reservations[c.key(reserved['entry'])]['reserved'], 300)
        self.assertEqual(b.m._reservations[c.key(reserved['entry'])]['consumed'], 0)
        self.assertFalse(reserved['dispatch']); self.assertFalse(reserved['commercial_balance'])

    def test_consume_release_proof(self):
        b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
        consumed = b.commit(kind='consume', quantity=dict(coefficient='200', scale=3))
        released = b.commit(kind='release', quantity=dict(coefficient='100', scale=3))
        self.assertEqual(b.m._reservations[c.key(root)], dict(account=v.account_key(b.account),
            authorization=b.budget_authorization, subject=b.subject, reserved=700, consumed=200, released=100))
        self.assertEqual(b.m.resolve(consumed['entry'], 'budget-entry')['reservation'], root)
        self.assertEqual(b.m.resolve(released['entry'], 'budget-entry')['reservation'], root)

    def test_adjustment_bounds(self):
        b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
        consumed = b.commit(kind='consume', quantity=dict(coefficient='200', scale=3))['entry']
        b.commit('adjust', target=consumed, kind='correction', quantity=dict(coefficient='-50', scale=3))
        self.assertEqual(b.m._reservations[c.key(root)]['consumed'], 150)
        self.unresolved(b, 'adjust', target=consumed, kind='reversal', quantity=dict(coefficient='151', scale=3))

    def test_unknown_hold(self):
        b = Builder(); b.apply(); b.apply('transition'); b.apply('begin-application')
        b.apply('report-application', outcome='unknown')
        self.reject(b.m, b.envelope('begin-application'), 'application-uncertain')
        self.reject(b.m, b.envelope('transition', quantity=dict(coefficient='100', scale=3)), 'budget-decision-held')
        r = b.apply('reconcile-application')
        self.assertEqual(r['application_outcome'], 'applied')
        self.assertEqual(len(b.m.snapshot()['entries']), 1)

    def test_atomic_publication(self):
        b = Builder(); b.apply(); b.apply('transition'); b.apply('begin-application')
        e = b.envelope('report-application'); before = (b.m.snapshot(), b.m.history())
        original = c.record
        def fail(kind, *args, **kwargs):
            if kind == 'budget-publication-intent': raise v.Rejection('synthetic', 'publication-failure')
            return original(kind, *args, **kwargs)
        with patch.object(c, 'record', side_effect=fail): self.reject(b.m, e, 'publication-failure')
        self.assertEqual((b.m.snapshot(), b.m.history()), before)
        self.assertEqual(b.m.apply(e)['application_outcome'], 'applied')

    def test_operation_authorization_required(self):
        b = Builder(authorization='denied')
        self.unresolved(b)
        self.assertEqual(b.m.snapshot()['entries'], {})
        b = Builder(authorization='missing')
        self.unresolved(b, authorization=ext('authorization-decision','missing'))
        b = Builder(); self.assertEqual(b.apply(effect='deny')['outcome'], 'denied')
        self.assertFalse(b.m.snapshot()['reservations'])

    def test_last_amount_two_actual_operations(self):
        b = Builder(two_operations=True)
        first = b.apply(quantity=dict(coefficient='700', scale=3))
        b.select(1); second = b.apply(quantity=dict(coefficient='700', scale=3))
        self.assertNotEqual(first['decision'], second['decision'])
        b.select(0); b.commit(quantity=dict(coefficient='700', scale=3))
        b.select(1); self.unresolved(b, 'transition', kind='reserve', quantity=dict(coefficient='400', scale=3))
        self.unresolved(b, 'authorize', quantity=dict(coefficient='400', scale=3))
        self.assertEqual(b.apply('authorize', quantity=dict(coefficient='300', scale=3))['outcome'], 'authorized')
        applied = b.commit(quantity=dict(coefficient='300', scale=3))
        self.assertEqual(b.m.resolve(applied['entry'], 'budget-entry')['binding']['subject'], b.subject)
        self.assertEqual(sum(r['reserved'] - r['released'] for r in b.m._reservations.values()), 1000)

    def test_consume_release_race(self):
        b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
        b.commit(kind='consume', quantity=dict(coefficient='500', scale=3))
        self.unresolved(b, 'transition', kind='release', quantity=dict(coefficient='201', scale=3))
        b.commit(kind='release', quantity=dict(coefficient='200', scale=3))
        self.assertEqual(b.m._reservations[c.key(root)]['consumed'], 500)
        self.assertEqual(b.m._reservations[c.key(root)]['released'], 200)
        self.assertEqual(len(b.m.snapshot()['entries']), 3)

    def test_adjustment_targets_and_effective_quantities(self):
        b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
        consume = b.commit(kind='consume', quantity=dict(coefficient='200', scale=3))['entry']
        release = b.commit(kind='release', quantity=dict(coefficient='100', scale=3))['entry']
        b.commit('adjust', target=release, quantity=dict(coefficient='50', scale=3))
        b.commit('adjust', target=consume, kind='reversal', quantity=dict(coefficient='50', scale=3))
        self.assertEqual(b.m._effective[c.key(consume)], 150)
        self.assertEqual(b.m._effective[c.key(release)], 150)
        self.assertEqual(b.m._reservations[c.key(root)]['consumed'], 150)
        self.assertEqual(b.m._reservations[c.key(root)]['released'], 150)
        self.unresolved(b, 'adjust', target=consume, kind='reversal', quantity=dict(coefficient='151', scale=3))

    def test_release_proof_is_not_dispatch(self):
        b = Builder(); b.apply(); b.commit(quantity=dict(coefficient='700', scale=3))
        valid = b.envelope('transition', kind='release', quantity=dict(coefficient='100', scale=3))
        wrong = b.advance(valid['request']['proof'], basis='dispatch')
        self.unresolved(b, 'transition', kind='release', quantity=dict(coefficient='100', scale=3), proof=wrong)
        self.assertEqual(sum(r['released'] for r in b.m._reservations.values()), 0)

    def test_prebuilt_consume_release_race(self):
        b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
        consume = b.envelope('transition', kind='consume', quantity=dict(coefficient='500', scale=3))
        release = b.envelope('transition', kind='release', quantity=dict(coefficient='200', scale=3))
        issued = b.m.apply(consume); self.assertEqual(issued['outcome'], 'allowed')
        before = self.knowledge(b.m)
        self.reject_code(b.m, release, 'budget-decision-held')
        self.assertEqual(self.knowledge(b.m), before)
        b.decision = issued['decision']; b.application = b.attempt = b.observation = None
        b.apply('begin-application'); applied = b.apply('report-application')
        self.assertEqual(b.m.resolve(applied['entry'], 'budget-entry')['kind'], 'consume')
        before = self.knowledge(b.m)
        self.reject_code(b.m, release, 'budget-head-cas')
        self.assertEqual(self.knowledge(b.m), before)
        b.commit(kind='release', quantity=dict(coefficient='200', scale=3))
        self.assertEqual(b.m._reservations[c.key(root)]['consumed'], 500)
        self.assertEqual(b.m._reservations[c.key(root)]['released'], 200)

    def test_prebuilt_reserve_race(self):
        b = Builder(two_operations=True); b.apply(quantity=dict(coefficient='700', scale=3))
        b.select(1); b.apply(quantity=dict(coefficient='700', scale=3))
        b.select(0); first = b.envelope('transition', quantity=dict(coefficient='700', scale=3))
        b.select(1); second = b.envelope('transition', quantity=dict(coefficient='300', scale=3))
        issued = b.m.apply(first); self.assertEqual(issued['outcome'], 'allowed')
        before = self.knowledge(b.m)
        self.reject_code(b.m, second, 'budget-decision-held')
        self.assertEqual(self.knowledge(b.m), before)
        b.select(0); b.decision = issued['decision']; b.application = b.attempt = b.observation = None
        b.apply('begin-application'); b.apply('report-application')
        before = self.knowledge(b.m)
        self.reject_code(b.m, second, 'budget-head-cas')
        self.assertEqual(self.knowledge(b.m), before)

    def test_negative_authorization_successor(self):
        b = Builder(); denied = b.apply(effect='deny')
        self.assertEqual(denied['outcome'], 'denied')
        self.reject_code(b.m, b.envelope(expected=None, effect='deny'), 'decision-cas')
        old_rule = b.envelope(effect='deny')['request']['rule']
        allowed_rule = b.advance(old_rule, effect='allow')
        allowed = b.apply(rule=allowed_rule)
        self.assertEqual(allowed['outcome'], 'authorized')
        self.assertEqual(b.m.resolve(allowed['decision'], 'budget-authorization')['previous'], denied['decision'])

    def test_closed_settlement_requires_reopen(self):
        b = Builder(); b.apply(); b.closed()
        self.unresolved(b, 'transition', reopen=None)
        accepted = b.apply('transition')
        self.assertEqual(accepted['outcome'], 'allowed')
        b = Builder(); b.apply(); b.closed(outcome='denied')
        self.unresolved(b, 'transition')

    def test_not_applied_same_decision_retry(self):
        b = Builder(); b.apply(); allowed = b.apply('transition')
        b.apply('begin-application'); not_applied = b.apply('report-application', outcome='not-applied')
        self.reject_code(b.m, b.envelope('transition', quantity=dict(coefficient='200', scale=3)), 'budget-decision-held')
        retry = b.apply('begin-application')
        self.assertEqual(b.m.resolve(retry['application'], 'budget-application')['previous'], not_applied['application'])
        result = b.apply('report-application')
        self.assertEqual(b.m.resolve(result['entry'], 'budget-entry')['decision'], allowed['decision'])
        self.assertEqual(len(b.m.snapshot()['entries']), 1)

    def test_late_failure_matrix(self):
        for kind in ('budget-entry', 'budget-claim', 'budget-watermark', 'budget-publication-intent'):
            with self.subTest(kind=kind):
                b = Builder(); b.apply(); b.apply('transition'); b.apply('begin-application')
                e = b.envelope('report-application'); before = self.knowledge(b.m); original = c.record
                def fail(row_kind, *args, **kwargs):
                    if row_kind == kind: raise v.Rejection('synthetic', 'late-failure')
                    return original(row_kind, *args, **kwargs)
                with patch.object(c, 'record', side_effect=fail): self.reject(b.m, e, 'late-failure')
                self.assertEqual(self.knowledge(b.m), before)
                self.assertEqual(b.m.apply(e)['application_outcome'], 'applied')

    def test_replay_recovery_and_tamper(self):
        b = Builder(); e = b.envelope(); result = b.m.apply(e); before = self.knowledge(b.m)
        historical = b.m.apply(copy.deepcopy(e)); self.assertEqual(historical, result)
        historical['outcome'] = 'tampered'; self.assertEqual(b.m.apply(e), result)
        self.assertEqual(self.knowledge(b.m), before)
        tampered = copy.deepcopy(e); tampered['request']['quantity']['coefficient'] = '701'
        self.reject_code(b.m, tampered, 'payload-digest')
        changed = b.sign(dict(database=e['database'], request=dict(e['request'], deadline=59)))
        self.reject_code(b.m, changed, 'idempotency-conflict')
        recovered = b.recover(); self.assertEqual(recovered.apply(e), result)
        self.assertEqual(recovered.snapshot(), b.m.snapshot())

    def test_alternating_transition_adjustment_chain(self):
        b = Builder(); b.apply(); reserve = b.commit(quantity=dict(coefficient='700', scale=3))
        b.commit('adjust', target=reserve['entry'], quantity=dict(coefficient='-100', scale=3))
        b.commit(kind='consume', quantity=dict(coefficient='200', scale=3))
        b.commit('adjust', target=b.head, quantity=dict(coefficient='-50', scale=3))
        released = b.commit(kind='release', quantity=dict(coefficient='100', scale=3))
        self.assertEqual(len(b.m.snapshot()['entries']), 5)
        self.assertEqual(b.m._reservations[c.key(reserve['entry'])]['reserved'], 600)
        self.assertEqual(b.m._reservations[c.key(reserve['entry'])]['consumed'], 150)
        self.assertEqual(b.m.resolve(released['watermark'], 'budget-watermark')['previous']['revision'], '4')

    def test_reservation_decrease_proof_and_replay(self):
        for kind, quantity in (('correction', dict(coefficient='-100', scale=3)),
                               ('reversal', dict(coefficient='100', scale=3))):
            for proof_changes in (dict(basis='governed-adjustment'), dict(basis='dispatch'), dict(state='unknown')):
                with self.subTest(kind=kind, proof_changes=proof_changes):
                    b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
                    valid = b.envelope('adjust', target=root, kind=kind, quantity=quantity)
                    wrong = b.advance(valid['request']['proof'], **proof_changes)
                    self.unresolved(b, 'adjust', target=root, kind=kind, quantity=quantity, proof=wrong)
                    self.assertEqual(b.m._reservations[c.key(root)]['reserved'], 700)
            b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
            e = b.envelope('adjust', target=root, kind=kind, quantity=quantity)
            self.assertEqual(b.body(e['request']['proof'])['basis'], 'governed-non-consumption')
            allowed = b.m.apply(e); self.assertEqual(allowed['outcome'], 'allowed')
            before = self.knowledge(b.m)
            self.assertEqual(b.m.apply(e), allowed); self.assertEqual(self.knowledge(b.m), before)
            recovered = b.recover(); self.assertEqual(recovered.apply(e), allowed)
            b.decision = allowed['decision']; b.application = b.attempt = b.observation = None
            b.apply('begin-application'); applied = b.apply('report-application')
            self.assertEqual(b.m._reservations[c.key(root)]['reserved'], 600)
            self.assertEqual(b.m.resolve(applied['entry'], 'budget-entry')['target'], root)

    def test_authorization_slot_used_once(self):
        b = Builder(); b.apply(); b.commit(quantity=dict(coefficient='700', scale=3))
        self.reject_code(b.m, b.envelope('authorize'), 'authorization-already-used')

    def test_account_identity_and_policy_predecessor(self):
        b = Builder(); b.advance(b.account, scope=t.t.scope('two'))
        self.reject_code(b.m, b.envelope(), 'account-identity-recycle')
        b = Builder(); b.advance(b.policy, previous=None)
        self.reject_code(b.m, b.envelope(), 'input-predecessor')

    def test_policy_revocation_cannot_restore(self):
        b = Builder(); b.apply(); b.policy = b.advance(b.policy, state='revoked')
        self.unresolved(b, 'transition')
        b.policy = b.advance(b.policy, state='active')
        self.unresolved(b, 'transition')
        self.assertEqual(b.m.snapshot()['entries'], {})

    def test_closed_knowledge_survives_open_status(self):
        b = Builder(); b.apply(); b.closed(); b.commit()
        b.settlement = b.advance(b.settlement, state='open')
        b.settlements[b.index] = b.settlement
        b.reopen = None
        self.unresolved(b, 'transition', kind='consume', quantity=dict(coefficient='100', scale=3))
        self.assertEqual(len(b.m.snapshot()['entries']), 1)
        b.m = b.recover()
        self.unresolved(b, 'transition', kind='consume', quantity=dict(coefficient='100', scale=3))

    def test_application_observation_binding(self):
        for field, wrong in (('decision', ext('budget-transition','wrong')),
                             ('attempt', ext('budget-attempt','wrong')),
                             ('application', ext('budget-application','wrong'))):
            with self.subTest(field=field):
                b = Builder(); b.apply(); b.apply('transition'); b.apply('begin-application')
                self.reject_code(b.m, b.envelope('report-application', result_changes={field:wrong}),
                                 'application-outcome-binding')

    def test_old_applied_application_returns_own_entry(self):
        b = Builder(); b.apply(); first_decision = b.apply('transition')['decision']
        b.apply('begin-application'); first = b.apply('report-application')
        second = b.commit(kind='consume', quantity=dict(coefficient='100', scale=3))
        before = self.knowledge(b.m)
        historical = b.m.apply(b.envelope('begin-application', decision=first_decision,
            expected=first['application'], expected_watermark=first['watermark']))
        self.assertTrue(historical['historical'])
        self.assertEqual((historical['entry'], historical['watermark']), (first['entry'], first['watermark']))
        self.assertNotEqual(historical['entry'], second['entry'])
        self.assertEqual(b.m.snapshot()['entries'], before[0]['entries'])

    def test_schema_closed_quantity_and_refs(self):
        b = Builder(); b.apply(); good = b.envelope('transition'); SCHEMAS.check(good)
        for field, value in (('quantity',dict(coefficient='-0', scale=3)),
                             ('quantity',dict(coefficient='01', scale=3)),
                             ('quantity',dict(coefficient='1\n', scale=3)),
                             ('quantity',dict(coefficient='1000000000000', scale=3)),
                             ('quantity',dict(coefficient='1', scale=10)),
                             ('proof',ext('application-observation','wrong-kind')),
                             ('hidden_callback','https://example.invalid')):
            with self.subTest(field=field, value=value):
                e = copy.deepcopy(good); e['request'][field] = value; e['payload_digest'] = c.digest(e['request'])
                self.reject(b.m, e, 'schema')

    def test_dimension_unit_and_lineage_boundary(self):
        b = Builder(); base = dict(issuer='BP03R1-Budget', scope=b.b.scope, actor=b.b.actor,
                                   state='active', valid_from=0, expires_at=90)
        other_dimension = b.add('budget-dimension', 'other-dimension', dict(base, name='other'))
        self.unresolved(b, dimension=other_dimension)
        b = Builder(); other_unit = b.add('budget-unit', 'other-unit', dict(issuer='BP03R1-Budget',
            scope=b.b.scope, actor=b.b.actor, state='active', valid_from=0, expires_at=90,
            name='other', dimension=b.dimension, scale=3))
        self.unresolved(b, unit=other_unit)
        b = Builder(); self.reject_code(b.m, b.envelope(actor=t.t.actor('two')), 'actor-lineage')

    def test_deadline_and_operation_expiry(self):
        b = Builder(); b.now = 61
        self.unresolved(b)
        b = Builder(); b.now = 81; b.deadline = 85
        self.unresolved(b)

    def test_adjusted_reservation_maximum_and_over_reversal(self):
        b = Builder(); b.apply(); root = b.commit(quantity=dict(coefficient='700', scale=3))['entry']
        self.unresolved(b, 'adjust', target=root, quantity=dict(coefficient='1', scale=3))
        self.unresolved(b, 'adjust', target=root, kind='reversal', quantity=dict(coefficient='701', scale=3))
        self.assertEqual(b.m._reservations[c.key(root)]['reserved'], 700)

    def test_budget_authorization_required_for_reserve(self):
        b = Builder()
        self.unresolved(b, 'transition')
        self.assertEqual(b.m.snapshot()['entries'], {})
        b = Builder(); denied = b.apply(effect='deny')
        self.assertEqual(denied['outcome'], 'denied')
        self.unresolved(b, 'transition')
        self.assertEqual(b.m.snapshot()['entries'], {})

    def test_policy_high_water_after_recovery(self):
        b = Builder(); old = b.policy
        b.policy = b.advance(old, limit=dict(coefficient='900', scale=3))
        self.assertEqual(b.apply()['outcome'], 'authorized')
        self.assertGreaterEqual(b.m._observed[c.slot(old)], 2)
        b.m = b.recover()
        b.records = [row for row in b.records if row['ref'] != b.policy]
        b.current = [old if ref == b.policy else ref for ref in b.current]
        b.policy = old
        self.unresolved(b)
        self.assertEqual(b.m.snapshot()['entries'], {})

    def test_lineage_growth_replay_and_fresh_check(self):
        b = Builder(); old = b.envelope(); issued = b.m.apply(old)
        b.budget_authorization = issued['decision']; b.authorizations[b.index] = issued['decision']
        t.UsageTests().add_unrelated_lineage(b)
        # The new cut is observed even when the original CT15 authorization no longer evaluates.
        self.unresolved(b, 'transition')
        before = self.knowledge(b.m)
        self.assertEqual(b.m.apply(old), issued)
        self.assertEqual(self.knowledge(b.m), before)
        fresh_with_old_lineage = copy.deepcopy(old)
        fresh_with_old_lineage['request']['idempotency'] = 'new-with-omitted-lineage'
        fresh_with_old_lineage['payload_digest'] = c.digest(fresh_with_old_lineage['request'])
        self.reject_code(b.m, fresh_with_old_lineage, 'continuity-unresolved')

    def test_new_attempt_revocation_first_and_retry(self):
        for stage in ('first', 'not-applied'):
            for protected in ('policy', 'account'):
                with self.subTest(stage=stage, protected=protected):
                    b = Builder(); b.apply(); b.apply('transition')
                    if stage == 'not-applied':
                        b.apply('begin-application'); b.apply('report-application', outcome='not-applied')
                    old = getattr(b, protected)
                    setattr(b, protected, b.advance(old, state='revoked'))
                    prior_app = b.application; prior_decision = b.decision
                    attempt = b.envelope('begin-application')
                    result = self.unresolved_attempt(b, attempt, 'stale-reference')
                    self.assertEqual(b.application, prior_app)
                    self.assertEqual(b.m._budget_decisions[v.account_key(b.account)], prior_decision)
                    self.assertEqual(b.m._apps.get(c.key(prior_decision)), prior_app)
                    self.assertGreaterEqual(b.m._observed[c.slot(old)], 2)
                    self.assertEqual(b.m._pending[v.account_key(b.account)], prior_decision)
                    self.assertEqual(result['records'][-1]['payload']['issuer'], 'BP04')

    def test_new_attempt_proof_rule_and_deadline(self):
        for input_name, changes in (('proof', dict(state='unknown')),
                                    ('proof', dict(basis='dispatch')),
                                    ('rule', dict(effect='unknown'))):
            with self.subTest(input_name=input_name, changes=changes):
                b = Builder(); b.apply(); b.apply('transition')
                frozen = b.m.resolve(b.decision, 'budget-transition')['binding'][input_name]
                b.advance(frozen, **changes)
                self.unresolved_attempt(b, b.envelope('begin-application'), 'stale-reference')
        b = Builder(); b.apply(); b.apply('transition'); b.now = b.deadline
        self.unresolved_attempt(b, b.envelope('begin-application'), 'budget-deadline')
        b = Builder(); b.apply(); b.apply('transition'); b.apply('begin-application')
        not_applied = b.apply('report-application', outcome='not-applied')
        b.now = b.deadline
        self.unresolved_attempt(b, b.envelope('begin-application'), 'budget-deadline')
        self.assertEqual(b.m._apps[c.key(b.decision)], not_applied['application'])
        b = Builder(); b.deadline = 85; b.apply(); b.apply('transition'); b.now = 81
        self.unresolved_attempt(b, b.envelope('begin-application'), 'operation-input-drift')
        b = Builder(); b.apply(); b.apply('transition')
        b.b.root = b.b.advance(b.b.root, state='suspended')
        self.unresolved_attempt(b, b.envelope('begin-application'))

    def test_new_attempt_highwater_replay_and_recovery(self):
        b = Builder(); b.apply(); b.apply('transition')
        b.apply('begin-application'); not_applied = b.apply('report-application', outcome='not-applied')
        old_policy = b.policy; b.policy = b.advance(old_policy, state='revoked')
        rejected = b.envelope('begin-application')
        result = self.unresolved_attempt(b, rejected, 'stale-reference')
        recorded = self.knowledge(b.m)
        self.assertEqual(b.m.apply(copy.deepcopy(rejected)), result)
        self.assertEqual(self.knowledge(b.m), recorded)
        b.m = b.recover()
        self.assertEqual(b.m.apply(rejected), result)
        self.assertEqual(b.m._apps[c.key(b.decision)], not_applied['application'])
        b.records = [row for row in b.records if row['ref'] != b.policy]
        b.current = [old_policy if ref == b.policy else ref for ref in b.current]
        b.policy = old_policy
        again = b.envelope('begin-application')
        self.unresolved_attempt(b, again, 'observed-rollback')
        self.assertEqual(b.m._pending[v.account_key(b.account)], b.decision)
        self.assertEqual(b.m._apps[c.key(b.decision)], not_applied['application'])

    def test_pending_and_unknown_converge_after_new_input_failure(self):
        for stage in ('pending', 'unknown'):
            with self.subTest(stage=stage):
                b = Builder(); b.apply(); b.apply('transition'); b.apply('begin-application')
                if stage == 'unknown': b.apply('report-application', outcome='unknown')
                b.policy = b.advance(b.policy, state='revoked')
                b.now = b.deadline + 1
                applied = b.apply('report-application' if stage == 'pending' else 'reconcile-application')
                self.assertEqual(applied['application_outcome'], 'applied')
                self.assertEqual(len(b.m.snapshot()['entries']), 1)
                self.assertEqual(len(b.m.snapshot()['claims']), 1)
                self.assertEqual(len(b.m.snapshot()['watermarks']), 1)


def run_cases():
    expected = {'cases': list(CASES)}
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == expected, 'fixture-index')
    suite = unittest.TestSuite(BudgetTests(method) for method in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure: ' + str(result.errors + result.failures))
    return dict(passed=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
