"""Cross-owner currentness and exact Context consumption, without real effects."""
import copy
import unittest
from unittest.mock import patch
import validate_context_guard as v
from fixtures import Builder

c = v.c
OPERATIONS = ('conversation.read','memory.retrieve','memory.reuse','memory.export')


class ContextGuardTests(unittest.TestCase):
    fixtures = {}

    def ready(self, op='conversation.read'):
        if op not in self.fixtures: self.fixtures[op] = Builder(op)
        b = self.fixtures[op].fork(); b.observe(); return b

    def positive(self, b, event=None):
        result = b.m.apply(event or b.event())
        self.assertEqual(result['disposition'], 'consumable', result)
        self.assertTrue(result['fixture_context_consumable'])
        self.assertTrue(result['fixture_source_consumable'])
        for name in v.i.NO_GRANTS: self.assertFalse(result[name], name)
        self.assertFalse(result['historical_replay'])
        self.assertIsNotNone(result['context']); self.assertIsNotNone(result['source'])
        return result

    def failed(self, b, event=None):
        before = (b.m._governance.snapshot(), b.m._safety.snapshot(), copy.deepcopy(b.m._observation))
        result = b.m.apply(event or b.event())
        self.assertEqual(result['disposition'], 'unresolved', result)
        self.assertFalse(result['fixture_context_consumable']); self.assertFalse(result['fixture_source_consumable'])
        self.assertIsNone(result['source']); self.assertIsNone(result['context']); self.assertEqual(result['records'], [])
        self.assertEqual((b.m._governance.snapshot(), b.m._safety.snapshot(), b.m._observation), before)
        return result

    def rejected(self, b, event):
        before = b.m.snapshot(), b.m.history()
        with self.assertRaises(v.ERRORS): b.m.apply(event)
        self.assertEqual((b.m.snapshot(), b.m.history()), before)

    def test_four_source_reads_use_actual_owners_and_context(self):
        for op in OPERATIONS:
            with self.subTest(operation=op):
                b = self.ready(op); calls = []
                safety_apply, interpretation_apply, life_apply = v.s.Model.apply, v.i.Model.apply, v.g.l.Model.apply
                def safety(model, e):
                    calls.append(('safety', e['request']['operation'])); return safety_apply(model, e)
                def interpretation(model, e):
                    calls.append(('interpretation', e['request']['operation'])); return interpretation_apply(model, e)
                def lifecycle(model, e):
                    calls.append(('lifecycle', e['request']['operation'])); return life_apply(model, e)
                with patch.object(v.s.Model, 'apply', safety), patch.object(v.i.Model, 'apply', interpretation), patch.object(v.g.l.Model, 'apply', lifecycle):
                    self.positive(b)
                self.assertIn(('safety','consume-safety'), calls)
                self.assertIn(('interpretation','consume-interpretation'), calls)
                self.assertIn(('lifecycle','privacy'), calls)
                self.assertEqual(calls.count(('lifecycle','consume-lifecycle')), 2)
                self.assertEqual(calls[-2:], [('safety','consume-safety'),('interpretation','consume-interpretation')])

    def test_query_and_replay_are_distinct(self):
        b = self.ready(); event = b.event(); before = b.m.snapshot(), b.m.history()
        self.assertTrue(b.m.check_read(event)['fixture_context_consumable'])
        self.assertEqual((b.m.snapshot(),b.m.history()), before)
        self.positive(b,event); before = b.m.snapshot(), b.m.history()
        result = b.m.apply(event)
        self.assertTrue(result['historical_replay']); self.assertFalse(result['fixture_source_consumable'])
        self.assertIsNone(result['source']); self.assertIsNone(result['context'])
        self.assertEqual((b.m.snapshot(),b.m.history()), before)
        self.assertTrue(b.m.check_read(event)['fixture_context_consumable'])
        self.assertEqual((b.m.snapshot(),b.m.history()), before)

    def test_changed_payload_under_consumed_identity_rejects(self):
        b = self.ready(); event = b.event(); self.positive(b,event)
        bad = copy.deepcopy(event); bad['safety']['id'] = 'another-decision'
        self.rejected(b,bad)

    def test_exact_decision_bindings_not_boolean_permits(self):
        for key in ('safety','interpretation'):
            b = self.ready(); event = b.event(); event[key]['id'] = 'other-owner-decision'
            self.failed(b,event)

    def test_old_observation_and_missing_observation_fail(self):
        b = self.ready(); old = b.event(); b.observe(); self.failed(b,old)
        event = b.event(identity='no-observation'); b.m._observation = None
        self.failed(b,event)

    def test_context_conflicting_current_predicate_rejects(self):
        b = self.ready(); event = b.event(); envelope = event['context']
        selected = envelope['proofs'][-1]
        row = next(r for r in envelope['database']['records'] if r['ref'] == selected)
        denial = c.record('predicate', 'conflicting-authorization', dict(row['payload'],outcome='refuse'))
        rows, current = envelope['database']['records'], envelope['database']['current']
        rows.insert(next(n for n,r in enumerate(rows) if r['ref']['kind'] == 'predicate'), denial)
        current.insert(next(n for n,r in enumerate(current) if r['kind'] == 'predicate'), denial['ref'])
        self.assertEqual(self.failed(b,event)['reason'], 'context-predicate-conflict')

    def test_other_protected_owner_predicates_stay_required(self):
        for role in ('target-selection','capacity-measurement','quality','non-expansion','handling','authorization','export'):
            b = self.ready(); event = b.event()
            event['context'] = poison(event['context'], role)
            self.failed(b,event)

    def test_final_context_failure_rolls_back_staged_safety_receipts(self):
        b = self.ready(); event = b.event(); calls = []
        def fail(envelope, schemas=None):
            calls.append(True); v.need(False, 'injected-final-context-failure')
        with patch.object(v.g.v.c, 'validate', fail):
            result = self.failed(b,event)
        self.assertEqual(result['reason'], 'injected-final-context-failure'); self.assertEqual(calls,[True])

    def test_results_and_recovery_are_detached(self):
        b = self.ready('memory.reuse'); result = self.positive(b); before = b.m.snapshot(), b.m.history()
        result['source']['id'] = 'mutated'; result['context']['id'] = 'mutated'
        history = b.m.history(); history.clear()
        self.assertEqual((b.m.snapshot(),b.m.history()),before)
        recovered = b.recover()
        self.assertEqual((recovered.snapshot(),recovered.history()),before)

    def test_source_and_context_projection_cannot_be_substituted(self):
        b = self.ready(); event = b.event()
        event['source']['envelope']['request']['purpose'] = 'other-purpose'
        self.failed(b,event)
        b = self.ready(); event = b.event(); event['context']['request']['subject']['id'] = 'other-context'
        self.failed(b,event)

    def test_only_guarded_reads_and_context_consume_enter(self):
        b = self.ready(); event = b.event(); event['source']['kind'] = 'owner'
        self.rejected(b,event)
        for missing in ('privacy','sources','envelope'):
            b = self.ready(); event = b.event(); del event['source'][missing]
            self.rejected(b,event)

    def test_event_shapes_and_resources(self):
        b = self.ready(); event = b.event()
        for mutate in (lambda e:e.update(extra=True), lambda e:e.update(idempotency=''),
                       lambda e:e.update(idempotency='x'*129), lambda e:e.update(interpretation={}),
                       lambda e:e.update(context={}), lambda e:e.update(kind='unknown')):
            bad = copy.deepcopy(event); mutate(bad); self.rejected(b,bad)
        self.rejected(b,dict(event,idempotency='x'*(1024*1024)))

    def test_no_downstream_backdoor_or_source_object(self):
        b = self.ready()
        self.rejected(b,dict(kind='governance',event=b.event()['source']))
        self.rejected(b,dict(kind='governance',event='invalid'))
        e = b.safety.envelope('consume-interpretation')
        self.rejected(b,dict(kind='safety-owner',envelope=e))

    def test_journal_capacity_does_not_partially_consume(self):
        b = self.ready(); event = b.event(); b.m._bytes = 16*1024*1024
        self.rejected(b,event)

    def test_catalog_and_local_mapping_separation(self):
        self.assertFalse(v.check_source()['full_contract'])
        b = self.ready(); event = b.event(); q, cq = event['source']['envelope']['request'],event['context']['request']
        self.assertNotEqual(v.consumer_ref(q,cq),v.destination_ref(q,cq))
        changed = dict(q,purpose='different')
        self.assertNotEqual(v.consumer_ref(q,cq),v.consumer_ref(changed,cq))


def poison(envelope, role):
    # Re-sign every successor, preserving native exact dependency assertions.
    result = copy.deepcopy(envelope); selected = result['proofs']
    rows = {c.key(r['ref']):r for r in result['database']['records']}
    refs, fresh = [], []
    for ref in selected:
        body = copy.deepcopy(rows[c.key(ref)]['payload']); body['upstream'] = copy.deepcopy(refs)
        if body['role'] == role: body['outcome'] = 'refuse'
        row = c.record('predicate',ref['id'],body,ref['revision']); refs.append(row['ref']);fresh.append(row)
    keys = set(map(c.key,selected))
    result['database']['records'] = [r for r in result['database']['records'] if c.key(r['ref']) not in keys] + fresh
    result['database']['current'] = [r for r in result['database']['current'] if c.key(r) not in keys] + refs
    result['proofs'] = refs
    return result
