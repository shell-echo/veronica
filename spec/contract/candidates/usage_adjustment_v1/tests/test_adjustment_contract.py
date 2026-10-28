"""Protected finite F04.2 fixtures, not live accounting or Settlement facts."""
import copy
import sys
import unittest
from unittest.mock import patch
import validate_adjustment as v

c = v.c
sys.modules['validate_usage'] = v.u
t = v.launcher.load_checked('_ct19_fixture_inputs', v.ROOT.parent / 'usage_v1/tests/test_usage_contract.py', 'a701120c674bd84c45a38dae62429674c298c9b159c758776ff28540eb44adb1')
SCHEMAS = v.Schemas()
ext = t.t.ext


class Builder(t.Builder):
    def __init__(self, stage='applied'):
        if stage in ('denied-original', 'unresolved-original'):
            prior, upstream = t.ready('registered')
            prior.apply('recognize', effect='deny' if stage == 'denied-original' else 'unknown')
        else:
            prior, upstream = t.ready(stage)
        upstream_decision = prior.decision
        self.__dict__ = prior.__dict__
        self.usage = upstream.history()
        self.m = v.Model(self.source, self.bootstrap, self.usage, schemas=SCHEMAS)
        key = v.occurrence(self.projection, 'occurrence-one')
        self.upstream_decision = upstream_decision
        self.target = self.head = self.m._heads.get(key)
        self.watermark = self.m._watermarks.get(key)
        self.decision = self.m._new_decisions.get(key)
        self.application = self.attempt = self.observation = None
        self.sequence = 100; self.sources = list(self.sources)
        if not hasattr(self, 'commitment'):
            self.commitment = self.add('operation-commitment', 'commitment', dict(issuer='BP04', projection=self.projection,
                scope=self.b.scope, state='committed', source_cut=ext('source-cut'), valid_from=0, expires_at=200))
        if not hasattr(self, 'settlement'):
            self.settlement = self.add('settlement-status', 'settlement', dict(issuer='BP03R1-Settlement', projection=self.projection,
                scope=self.b.scope, state='open', scope_revision=ext('settlement-scope'), valid_from=0, expires_at=200))
        self.reopen = self.closure = self.last_reopen = None

    def opened(self, outcome='opened', **changes):
        self.settlement = self.advance(self.settlement, state='closed')
        closure_payload = dict(issuer='BP03R1-Settlement', projection=self.projection,
            scope=self.b.scope, scope_revision=ext('settlement-scope'), watermark=self.watermark,
            outcome='closed', reason='protected closure', valid_from=0, expires_at=200)
        self.closure = self.advance(self.closure, **closure_payload) if self.closure else self.add('settlement-closure', 'closure', closure_payload)
        closure = self.closure
        p = dict(issuer='BP03R1-Settlement', projection=self.projection, scope=self.b.scope,
            scope_revision=ext('settlement-scope'), closure=closure, expected_current=closure,
            settlement=self.settlement, sources=v.a.a.ordered(self.sources), watermark=self.watermark,
            policy=ext('settlement-policy'), outcome=outcome, reason='protected reopen', idempotency='reopen-one', valid_from=0, expires_at=200)
        p.update(changes)
        self.last_reopen = self.advance(self.last_reopen, **p) if self.last_reopen else self.add('settlement-reopen', 'reopen', p)
        self.reopen = self.last_reopen
        return self.reopen

    def envelope(self, op='adjust', **fields):
        if op not in ('adjust', 'late-original'): return super().envelope(op, **fields)
        self.sequence += 1; effect = fields.pop('effect', 'allow')
        q = dict(operation=op, issuer='BP03R1-Usage', idempotency='ct19-request-' + str(self.sequence),
            scope=self.b.scope, actor=self.b.actor, now=self.now, authority=self.authority,
            projection=self.projection, sources=v.a.a.ordered(self.sources), dimension=self.dimension, unit=self.unit,
            quantity=dict(coefficient='100', scale=3) if op == 'adjust' else self.quantity,
            occurrence='occurrence-one', source_cut=ext('source-cut'), normalization=None,
            commitment=self.commitment, settlement=self.settlement, expected=self.decision,
            expected_head=self.head, expected_watermark=self.watermark, target=self.target,
            reopen=self.reopen, governance=None, kind='correction' if op == 'adjust' else 'late-original', reason='governed adjustment')
        q.update(fields)
        if op == 'adjust' and q['governance'] is None:
            p = {k: q[k] for k in ('projection','scope','authority','target','sources','dimension','unit','quantity','kind','source_cut')}
            p.update(issuer='protected-source', head=q['expected_head'], state='active', valid_from=0, expires_at=200)
            q['governance'] = self.add('adjustment-source', 'governance-' + str(self.sequence), p)
        digest = c.digest(v.semantic(q))
        if 'policy' not in q:
            q['policy'] = self.add('accounting-policy', digest, dict(issuer='BP03R1-Usage', authority=q['authority'], scope=q['scope'],
                actor=q['actor'], request_digest=digest, effect=effect, reason='protected accounting policy', valid_from=0, expires_at=200))
        return self.sign(dict(database=self.db(), request=q))

    def apply(self, op='adjust', **fields):
        e = self.envelope(op, **fields); result = self.m.apply(e)
        if 'decision' in result and result['decision'] != self.decision:
            self.application = self.attempt = self.observation = None
        for k in ('decision','application','attempt','watermark'):
            if k in result: setattr(self, k, result[k])
        if 'entry' in result:
            self.head = result['entry']
            if self.target is None: self.target = result['entry']
        if op == 'register' and result['observation'] not in self.sources: self.sources.append(result['observation'])
        if op == 'report-application': self.observation = e['request']['observation']
        return result

    def commit(self, **fields):
        r = self.apply('adjust', **fields)
        assert r['outcome'] == 'allowed', r
        self.apply('begin-application'); return self.apply('report-application')

    def recover(self):
        return v.Model(self.source, self.bootstrap, self.usage, self.m.history(), schemas=SCHEMAS)


CASES = {
    'signed-correction-chain': 'test_correction_chain',
    'bounded-reversal': 'test_reversal',
    'reopened-late-original': 'test_late_original',
    'unknown-quarantine': 'test_unknown',
    'atomic-publication-failure': 'test_atomic_failure',
    'late-original-recognition-and-correction': 'test_late_original_decision_and_successor',
    'negative-correction-and-full-reversal': 'test_negative_correction_and_full_reversal',
    'immutable-root-and-current-head': 'test_root_and_head_chain',
    'decision-successor-cas': 'test_negative_decision_successor',
    'governed-source-binding': 'test_governed_source_binding',
    'reopen-required-after-closure': 'test_closed_scope_requires_reopen_after_recovery',
    'late-original-exclusion': 'test_late_original_cannot_replace_original',
    'not-applied-same-decision-retry': 'test_not_applied_same_decision_retry',
    'historical-idempotency-replay': 'test_historical_replay_and_conflict',
    'late-publication-failure-atomic': 'test_late_failure_matrix',
    'closed-schema-precision': 'test_schema_precision_and_closure',
    'late-original-source-completeness': 'test_late_original_source_completeness',
    'applied-old-decision-historical': 'test_old_applied_decision_returns_old_entry',
    'lineage-growth-historical-replay': 'test_lineage_growth_detached_replay',
    'closed-input-high-water': 'test_closed_input_high_water_after_recovery',
    'negative-upstream-exact-late-successor': 'test_negative_upstream_original_requires_exact_successor',
    'negative-successor-stale-old-and-application': 'test_negative_late_successor_then_apply_once',
}


class AdjustmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, m, e, code=None):
        before = (m.snapshot(), m.history())
        with self.assertRaises(v.Rejection) as caught: m.apply(e)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual((m.snapshot(), m.history()), before)

    def reject_code(self, m, e, code):
        SCHEMAS.check(e)
        self.reject(m, e, code)

    def knowledge(self, m):
        return copy.deepcopy((m.snapshot(), m.history(), m._heads, m._roots, m._totals,
                              m._pending, m._new_decisions, m._chain_apps, m._closed,
                              m._observed, m._bindings, m._replays, m._decisions, m._allowed,
                              m._applications, m._entries, m._claims, m._watermarks))

    def unresolved(self, b, op='adjust', **fields):
        before = len(b.m.snapshot()['entries'])
        result = b.apply(op, **fields)
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(len(b.m.snapshot()['entries']), before)
        return result

    def test_correction_chain(self):
        b = Builder(); original = b.m.resolve(b.target, 'usage-entry')
        first = b.commit(); second = b.commit(quantity=dict(coefficient='-50', scale=3))
        self.assertEqual(b.m.resolve(second['entry'], 'usage-entry')['previous'], first['entry'])
        self.assertEqual(b.m.resolve(b.target, 'usage-entry'), original)
        self.assertEqual(list(b.m._totals.values()), [1050])
        self.assertEqual(b.recover().snapshot(), b.m.snapshot())

    def test_reversal(self):
        b = Builder(); b.commit(kind='reversal', quantity=dict(coefficient='400', scale=3))
        self.reject(b.m, b.envelope(kind='reversal', quantity=dict(coefficient='601', scale=3)))
        result = b.commit(kind='reversal', quantity=dict(coefficient='600', scale=3))
        self.assertEqual(list(b.m._totals.values()), [0])
        self.assertFalse(result['no_usage_attested']); self.assertFalse(result['settlement'])
        self.assertFalse(any('attestation' in row['ref']['kind'] for row in b.m.snapshot()['records']))

    def test_late_original(self):
        b = Builder('registered'); b.opened(); decision = b.apply('late-original')
        self.assertEqual(decision['outcome'], 'allowed')
        self.assertEqual(decision['decision']['kind'], 'usage-recognition')
        b.apply('begin-application'); r = b.apply('report-application')
        entry = b.m.resolve(r['entry'], 'usage-entry')
        self.assertEqual(entry['kind'], 'late-original'); self.assertIsNone(entry['previous']); self.assertIsNone(entry['target'])
        self.assertEqual(b.recover().snapshot(), b.m.snapshot())

    def test_unknown(self):
        b = Builder(); b.apply(); b.apply('begin-application'); b.apply('report-application', outcome='unknown')
        self.reject(b.m, b.envelope('begin-application'))
        self.reject(b.m, b.envelope('adjust', quantity=dict(coefficient='200', scale=3)))
        r = b.apply('reconcile-application'); self.assertEqual(r['application_outcome'], 'applied')
        self.assertEqual(len(b.m.snapshot()['entries']), 2)

    def test_atomic_failure(self):
        b = Builder(); b.apply(); b.apply('begin-application'); e = b.envelope('report-application'); original = c.record
        def fail(kind, *args, **kwargs):
            if kind == 'usage-publication-intent': raise v.Rejection('synthetic', 'publication-failure')
            return original(kind, *args, **kwargs)
        with patch.object(c, 'record', side_effect=fail): self.reject(b.m, e)
        self.assertEqual(b.m.apply(e)['application_outcome'], 'applied')

    def test_late_original_decision_and_successor(self):
        b = Builder('registered'); b.opened()
        first = b.apply('late-original'); self.assertEqual(first['decision']['kind'], 'usage-recognition')
        b.apply('begin-application'); applied = b.apply('report-application')
        self.assertEqual(b.m.resolve(applied['entry'], 'usage-entry')['decision'], first['decision'])
        b.opened(); corrected = b.commit(quantity=dict(coefficient='-250', scale=3))
        self.assertEqual(b.m.resolve(corrected['entry'], 'usage-entry')['previous'], applied['entry'])
        self.assertEqual(b.m.resolve(corrected['entry'], 'usage-entry')['target'], applied['entry'])
        self.assertEqual(b.m._totals[v.occurrence(b.projection, 'occurrence-one')], 750)

    def test_negative_correction_and_full_reversal(self):
        b = Builder(); root = b.target
        partial = b.commit(quantity=dict(coefficient='-250', scale=3))
        self.assertEqual(b.m.resolve(partial['entry'], 'usage-entry')['quantity'], dict(coefficient='-250', scale=3))
        self.assertEqual(list(b.m._totals.values()), [750])
        full = b.commit(kind='reversal', quantity=dict(coefficient='750', scale=3))
        self.assertEqual(list(b.m._totals.values()), [0])
        self.assertEqual(b.m._roots[v.occurrence(b.projection, 'occurrence-one')], root)
        self.assertEqual(b.m.resolve(full['entry'], 'usage-entry')['quantity'], dict(coefficient='-750', scale=3))
        self.reject_code(b.m, b.envelope(kind='reversal', quantity=dict(coefficient='1', scale=3)), 'over-reversal-or-profile-range')

    def test_root_and_head_chain(self):
        b = Builder(); root = b.target; root_body = b.m.resolve(root, 'usage-entry')
        original_mark = b.watermark
        first = b.commit(); second = b.commit(); third = b.commit()
        for current, previous in ((first, root), (second, first['entry']), (third, second['entry'])):
            entry = b.m.resolve(current['entry'], 'usage-entry')
            self.assertEqual((entry['target'], entry['previous']), (root, previous))
        self.assertEqual(b.m.resolve(root, 'usage-entry'), root_body)
        self.assertEqual(b.m._heads[v.occurrence(b.projection, 'occurrence-one')], third['entry'])
        for newer, older in ((first, original_mark), (second, first['watermark']), (third, second['watermark'])):
            mark = b.m.resolve(newer['watermark'], 'usage-watermark')
            self.assertEqual(mark['previous'], older)
            self.assertEqual(newer['watermark']['id'], older['id'])
            self.assertEqual(int(newer['watermark']['revision']), int(older['revision']) + 1)
        self.assertEqual(b.recover().snapshot(), b.m.snapshot())

    def test_negative_decision_successor(self):
        b = Builder(); negative = b.apply(effect='deny')
        self.assertEqual(negative['outcome'], 'denied')
        self.reject_code(b.m, b.envelope(expected=None), 'decision-cas')
        accepted = b.apply(); self.assertEqual(accepted['outcome'], 'allowed')
        self.assertEqual(b.m.resolve(accepted['decision'], 'usage-adjustment-decision')['previous'], negative['decision'])

    def test_governed_source_binding(self):
        for change in ({'quantity':dict(coefficient='101', scale=3)}, {'kind':'reversal'},
                       {'target':ext('usage-entry', 'other-root')}, {'head':ext('usage-entry', 'other-head')},
                       {'source_cut':ext('source-cut', 'different')}):
            with self.subTest(change=change):
                b = Builder(); ref = b.envelope()['request']['governance']
                wrong = b.add('adjustment-source', 'wrong-governance', dict(b.body(ref), **change))
                self.unresolved(b, governance=wrong)

    def test_closed_scope_requires_reopen_after_recovery(self):
        b = Builder(); b.opened(); first = b.commit()
        self.assertEqual(b.m.resolve(first['entry'], 'usage-entry')['kind'], 'correction')
        b.settlement = b.advance(b.settlement, state='open')
        b.reopen = None
        self.unresolved(b)
        recovered = b.recover(); b.m = recovered
        self.unresolved(b)

    def test_late_original_cannot_replace_original(self):
        b = Builder('allowed'); b.opened()
        self.reject_code(b.m, b.envelope('late-original'), 'original-already-recognized')
        b = Builder(); b.opened()
        self.reject_code(b.m, b.envelope('late-original', target=None, expected_head=None), 'causal-head-cas')

    def test_unknown_reconciliation_isolation(self):
        b = Builder(); b.apply(); b.apply('begin-application'); b.apply('report-application', outcome='unknown')
        before = self.knowledge(b.m)
        self.reject_code(b.m, b.envelope('begin-application'), 'application-uncertain')
        self.reject_code(b.m, b.envelope(quantity=dict(coefficient='200', scale=3)), 'competing-allowed-decision')
        self.assertEqual(self.knowledge(b.m), before)
        result = b.apply('reconcile-application'); self.assertEqual(result['application_outcome'], 'applied')
        self.assertEqual(b.m.resolve(result['entry'], 'usage-entry')['decision'], b.decision)

    def test_not_applied_same_decision_retry(self):
        b = Builder(); b.apply(); first = b.apply('begin-application')
        not_applied = b.apply('report-application', outcome='not-applied')
        self.reject_code(b.m, b.envelope(quantity=dict(coefficient='200', scale=3)), 'competing-allowed-decision')
        retry = b.apply('begin-application')
        self.assertEqual(b.m.resolve(retry['application'], 'usage-application')['previous'], not_applied['application'])
        self.assertEqual(b.m.resolve(retry['application'], 'usage-application')['decision'],
                         b.m.resolve(first['application'], 'usage-application')['decision'])
        result = b.apply('report-application'); self.assertEqual(result['application_outcome'], 'applied')
        self.assertEqual(len(b.m.snapshot()['entries']), 2)

    def test_historical_replay_and_conflict(self):
        b = Builder(); e = b.envelope(); result = b.m.apply(e)
        before = self.knowledge(b.m)
        historical = b.m.apply(copy.deepcopy(e)); self.assertEqual(historical, result)
        historical['outcome'] = 'tampered'; self.assertEqual(b.m.apply(e), result)
        self.assertEqual(self.knowledge(b.m), before)
        tampered = copy.deepcopy(e); tampered['request']['quantity']['coefficient'] = '101'
        self.reject_code(b.m, tampered, 'payload-digest')
        changed = b.sign(dict(database=e['database'], request=dict(e['request'], reason='different reason')))
        self.reject_code(b.m, changed, 'idempotency-conflict')
        recovered = b.recover(); self.assertEqual(recovered.apply(e), result)
        self.assertEqual(recovered.snapshot(), b.m.snapshot())

    def test_late_failure_matrix(self):
        for kind in ('usage-entry', 'usage-application-claim', 'usage-watermark', 'usage-publication-intent'):
            with self.subTest(kind=kind):
                b = Builder(); b.apply(); b.apply('begin-application'); e = b.envelope('report-application')
                before = self.knowledge(b.m); original = c.record
                def fail(row_kind, *args, **kwargs):
                    if row_kind == kind: raise v.Rejection('synthetic', 'late-failure')
                    return original(row_kind, *args, **kwargs)
                with patch.object(c, 'record', side_effect=fail): self.reject(b.m, e, 'late-failure')
                self.assertEqual(self.knowledge(b.m), before)
                self.assertEqual(b.m.apply(e)['application_outcome'], 'applied')

    def test_schema_precision_and_closure(self):
        b = Builder(); good = b.envelope(); SCHEMAS.check(good)
        for field, value in (('quantity',dict(coefficient='0', scale=3)),
                             ('quantity',dict(coefficient='-0', scale=3)),
                             ('quantity',dict(coefficient='01', scale=3)),
                             ('quantity',dict(coefficient='1\n', scale=3)),
                             ('quantity',dict(coefficient='1000000000000', scale=3)),
                             ('quantity',dict(coefficient='1', scale=10)),
                             ('normalization',dict(factor='1')),
                             ('extra', 'hidden')):
            with self.subTest(field=field, value=value):
                e = copy.deepcopy(good); e['request'][field] = value; e['payload_digest'] = c.digest(e['request'])
                self.reject(b.m, e, 'schema')

    def test_head_root_and_forward_references(self):
        b = Builder(); root = b.target; b.commit()
        self.reject_code(b.m, b.envelope(target=b.head), 'target-not-chain-root')
        self.reject_code(b.m, b.envelope(expected_head=root), 'causal-head-cas')
        self.reject_code(b.m, b.envelope(expected_head=ext('usage-entry','future')), 'causal-head-cas')
        self.reject_code(b.m, b.envelope(expected_watermark=ext('usage-watermark','future')), 'causal-head-cas')
        self.assertEqual(b.m._roots[v.occurrence(b.projection, 'occurrence-one')], root)

    def test_adjustment_cross_dimension_unit_occurrence(self):
        for fields, code in ((dict(dimension=ext('usage-dimension','other')), 'adjustment-boundary'),
                             (dict(unit=ext('usage-unit','other')), 'adjustment-boundary'),
                             (dict(occurrence='another-occurrence'), 'causal-head-cas')):
            with self.subTest(fields=fields):
                b = Builder(); self.reject_code(b.m, b.envelope(**fields), code)
        b = Builder(); t.UsageTests().add_unrelated_lineage(b)
        self.reject_code(b.m, b.envelope(scope=t.t.scope('three'), actor=t.t.actor('three')), 'adjustment-boundary')
        self.reject_code(b.m, b.envelope(actor=t.t.actor('three')), 'actor-lineage')

    def test_reopen_denied_unresolved_expired(self):
        for options in (dict(outcome='denied'), dict(outcome='unresolved'), dict(expires_at=5)):
            with self.subTest(options=options):
                b = Builder(); b.opened(**options); self.unresolved(b)
                self.assertEqual(len(b.m.snapshot()['entries']), 1)

    def test_reopen_stale_and_alternate_identity(self):
        b = Builder(); b.opened(); old = b.reopen
        b.advance(old, reason='new protected reason')
        self.unresolved(b)
        b = Builder(); b.opened()
        other = b.add('settlement-reopen', 'other-reopen', dict(b.body(b.reopen), idempotency='other-reopen'))
        self.unresolved(b, reopen=other)

    def test_late_original_source_completeness(self):
        b = Builder('registered'); b.opened(); self.unresolved(b, 'late-original', sources=[])
        b = Builder('registered')
        other = b.evidence('two', quantity=dict(coefficient='2000', scale=3), duplicate_key='duplicate-two')
        b.apply('register', evidence=other); b.opened()
        self.unresolved(b, 'late-original')

    def test_application_outcome_binding(self):
        for field, wrong in (('decision', ext('usage-adjustment-decision','wrong')),
                             ('attempt', ext('usage-application-attempt','wrong')),
                             ('application', ext('usage-application','wrong'))):
            with self.subTest(field=field):
                b = Builder(); b.apply(); b.apply('begin-application')
                e = b.envelope('report-application', result_changes={field: wrong})
                self.reject_code(b.m, e, 'application-outcome-binding')

    def test_reconciliation_observation_binding(self):
        b = Builder(); b.apply(); b.apply('begin-application'); b.apply('report-application', outcome='unknown')
        e = b.envelope('reconcile-application', result_changes={'observation':ext('application-observation','wrong')})
        self.reject_code(b.m, e, 'reconciliation-observation')
        result = b.apply('reconcile-application'); self.assertEqual(result['application_outcome'], 'applied')

    def test_upstream_decision_not_ct19_application(self):
        b = Builder(); old = next(iter(b.m._allowed.values()))
        self.assertEqual(old['kind'], 'usage-recognition')
        self.reject_code(b.m, b.envelope('begin-application', decision=old), 'not-ct19-decision')

    def test_old_applied_decision_returns_old_entry(self):
        b = Builder(); first_decision = b.apply()['decision']; b.apply('begin-application'); first = b.apply('report-application')
        second = b.commit()
        before = self.knowledge(b.m)
        e = b.envelope('begin-application', decision=first_decision, expected=first['application'], expected_watermark=first['watermark'])
        historical = b.m.apply(e)
        self.assertTrue(historical['historical'])
        self.assertEqual((historical['entry'],historical['watermark']), (first['entry'],first['watermark']))
        self.assertNotEqual(historical['entry'], second['entry'])
        self.assertEqual(b.m._heads[v.occurrence(b.projection,'occurrence-one')], second['entry'])
        self.assertEqual(b.m.snapshot()['entries'], before[0]['entries'])

    def test_lineage_growth_detached_replay(self):
        b = Builder(); original = b.envelope(); result = b.m.apply(original)
        t.UsageTests().add_unrelated_lineage(b)
        b.decision = result['decision']; accepted = b.apply('begin-application')
        self.assertEqual(accepted['application_outcome'], 'pending')
        before = self.knowledge(b.m)
        self.assertEqual(b.m.apply(original), result)
        self.assertEqual(self.knowledge(b.m), before)
        changed = copy.deepcopy(original); changed['request']['quantity']['coefficient'] = '101'
        self.reject_code(b.m, changed, 'payload-digest')
        altered_cut = copy.deepcopy(original); altered_cut['request']['input_cut'] = c.digest(['wrong'])
        altered_cut['payload_digest'] = c.digest(altered_cut['request'])
        self.reject_code(b.m, altered_cut, 'input-binding')
        new_incomplete = copy.deepcopy(original); new_incomplete['request']['idempotency'] = 'new-with-old-lineage'
        new_incomplete['payload_digest'] = c.digest(new_incomplete['request'])
        self.reject(b.m, new_incomplete)

    def test_closed_input_high_water_after_recovery(self):
        b = Builder(); b.opened(); b.commit()
        old = b.settlement; b.settlement = b.advance(old, state='open'); b.reopen = None
        self.unresolved(b)
        b.m = b.recover(); self.unresolved(b)
        b.settlement = old
        b.records = [r for r in b.records if r['ref'] != next(r['ref'] for r in b.records if r['ref']['kind'] == 'settlement-status' and r['ref']['revision'] == '3')]
        b.current = [old if r == next((x for x in b.current if x['kind'] == 'settlement-status'), None) else r for r in b.current]
        b.reopen = b.last_reopen
        self.unresolved(b)

    def test_net_quantity_upper_bound(self):
        b = Builder(); max_delta = 999999999999 - 1000
        result = b.commit(quantity=dict(coefficient=str(max_delta), scale=3))
        self.assertEqual(b.m._totals[v.occurrence(b.projection,'occurrence-one')], 999999999999)
        self.reject_code(b.m, b.envelope(quantity=dict(coefficient='1', scale=3)), 'over-reversal-or-profile-range')
        self.assertEqual(b.m.resolve(result['entry'], 'usage-entry')['quantity']['coefficient'], str(max_delta))

    def test_negative_upstream_original_requires_exact_successor(self):
        for stage, outcome in (('denied-original', 'denied'), ('unresolved-original', 'unresolved')):
            with self.subTest(stage=stage):
                b = Builder(stage); old = b.upstream_decision; key = v.occurrence(b.projection, 'occurrence-one')
                self.assertEqual(b.m.resolve(old, 'usage-recognition')['outcome'], outcome)
                self.assertEqual(b.m._new_decisions[key], old)
                self.assertNotIn(key, b.m._roots)
                b.opened(); old_body = b.m.resolve(old, 'usage-recognition')
                before = self.knowledge(b.m)
                self.reject_code(b.m, b.envelope('late-original', expected=None), 'decision-cas')
                self.reject_code(b.m, b.envelope('late-original', expected=ext('usage-recognition','wrong-old')), 'decision-cas')
                self.assertEqual(self.knowledge(b.m), before)
                envelope = b.envelope('late-original'); self.assertEqual(envelope['request']['expected'], old)
                issued = b.m.apply(envelope); new = issued['decision']
                self.assertEqual((issued['outcome'], new['kind'], new['id']), ('allowed', 'usage-recognition', old['id']))
                self.assertEqual(int(new['revision']), int(old['revision']) + 1)
                self.assertEqual(b.m.resolve(new, 'usage-recognition')['previous'], old)
                self.assertEqual(b.m.resolve(old, 'usage-recognition'), old_body)
                self.assertEqual(b.m._decisions[key], new)
                self.assertEqual(b.m._new_decisions[key], new)
                self.assertEqual(b.m._allowed[key], new)
                self.assertEqual(b.m.snapshot()['entries'], [])
                after = self.knowledge(b.m)
                self.assertEqual(b.m.apply(copy.deepcopy(envelope)), issued)
                self.assertEqual(self.knowledge(b.m), after)
                recovered = b.recover()
                self.assertEqual(recovered.apply(envelope), issued)
                self.assertEqual(self.knowledge(recovered), after)

    def test_negative_late_successor_then_apply_once(self):
        b = Builder('denied-original'); original = b.upstream_decision; b.opened()
        negative = b.apply('late-original', effect='deny')
        self.assertEqual(negative['outcome'], 'denied')
        self.assertEqual(negative['decision']['id'], original['id'])
        self.assertEqual(b.m.resolve(negative['decision'], 'usage-recognition')['previous'], original)
        before = self.knowledge(b.m)
        self.reject_code(b.m, b.envelope('late-original', expected=original, effect='deny'), 'decision-cas')
        self.assertEqual(self.knowledge(b.m), before)
        old_policy = b.envelope('late-original', effect='deny')['request']['policy']
        current_policy = b.advance(old_policy, effect='allow')
        allowed = b.apply('late-original', policy=current_policy)
        self.assertEqual(allowed['outcome'], 'allowed')
        self.assertEqual(allowed['decision']['id'], original['id'])
        self.assertEqual(int(allowed['decision']['revision']), int(negative['decision']['revision']) + 1)
        self.assertEqual(b.m.resolve(allowed['decision'], 'usage-recognition')['previous'], negative['decision'])
        b.apply('begin-application'); applied = b.apply('report-application')
        entry = b.m.resolve(applied['entry'], 'usage-entry')
        self.assertEqual(entry['kind'], 'late-original')
        self.assertEqual(entry['decision'], allowed['decision'])
        self.assertIsNone(entry['previous']); self.assertIsNone(entry['target'])
        self.assertEqual(len(b.m.snapshot()['entries']), 1)
        again = b.apply('begin-application')
        self.assertTrue(again['historical']); self.assertEqual(again['entry'], applied['entry'])
        self.assertEqual(len(b.m.snapshot()['entries']), 1)
        b.opened(); correction = b.commit(quantity=dict(coefficient='-100', scale=3))
        successor = b.m.resolve(correction['entry'], 'usage-entry')
        self.assertEqual((successor['kind'], successor['previous'], successor['target']),
                         ('correction', applied['entry'], applied['entry']))
        self.assertEqual(b.m._totals[v.occurrence(b.projection, 'occurrence-one')], 900)


def run_cases():
    expected = {'cases': list(CASES)}
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == expected, 'fixture-index')
    suite = unittest.TestSuite(AdjustmentTests(method) for method in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure: ' + str(result.errors + result.failures))
    return dict(passed=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
