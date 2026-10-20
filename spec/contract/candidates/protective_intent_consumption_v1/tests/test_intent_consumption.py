"""Complete CT100 provenance through independently guarded native Inbox consumption."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_intent_consumption as v
import fixtures as f


class IntentConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cached = f.fixture()  # One genuine CT99 commit and CT100 publish/ack.

    def case(self):
        return v.clone(self.cached['model'])

    def rejected(self, model, event, code=None):
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            model.apply(event)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    @staticmethod
    def raw_parts(raw):
        # Eighteen complete primitive components, independent of v.source_parts.
        ct100 = raw['source']; ct99 = ct100['source']; ct98 = ct99['source']
        ct97 = ct98['source']; context = ct97['context']; origin = context['source']
        parent = ct97['parent']
        return [origin['producer'], origin['consumer']['governance'],
                origin['consumer']['safety'],
                dict(inputs=origin['inputs'], initial=origin['history'],
                     assembly=context['assembly'], history=context['history']),
                parent['source'], parent['authority_source'],
                dict(inputs=parent['inputs'], history=parent['history']),
                ct97['workspace'], ct97['resource'], ct97['inputs'], ct97['history'],
                ct98['inputs'], ct98['history'], ct99['config'], ct99['inputs'],
                ct99['history'], ct100['inputs'], ct100['history']]

    def test_genuine_native_inbox_and_atomic_consumption(self):
        model = self.case(); before_source = copy.deepcopy(model._source)
        entry = model._mapping['outbox']; out = model._publication.resolve(entry, 'outbox')
        source_head = model._publication.head(out['source'])
        self.assertEqual(model.knowledge()['publication_result'], 'succeeded')
        self.assertEqual(model.knowledge()['attempts'], [])
        self.assertIsNone(model.knowledge()['final'])
        self.assertIsNone(model._publication.head(out['destination']))
        self.assertIsNone(model._publication.watermark(out['route']))
        self.assertEqual(len(model._parts()), 22)
        self.assertLessEqual(sum(v.b.bounded(x, v.MAX_STATE, owned=True)
                                 for x in model._parts()), v.MAX_STATE)
        calls = []; native_apply = v.p.Model.apply
        def observed(owner, envelope, fail_at=None):
            calls.append(envelope['request']['operation'])
            return native_apply(owner, envelope, fail_at=fail_at)
        with patch.object(v.p.Model, 'apply', observed):
            receive = f.event(model)
            attempt_result = model.apply(receive)
            attempt = attempt_result['native']['attempt']
            self.assertIsNone(model._publication.head(out['destination']))
            self.assertIsNone(model._publication.watermark(out['route']))
            self.assertIsNone(model.knowledge()['final'])
            self.assertEqual(model._publication.head(out['source']), source_head)
            consume = f.event(model, operation='consume', attempt=attempt)
            final_result = model.apply(consume)
        self.assertEqual(calls, ['receive', 'consume'])
        self.assertEqual(model.history(), [receive, consume])
        self.assertFalse(attempt_result['historical_replay'])
        self.assertFalse(final_result['historical_replay'])
        self.assertFalse(any(attempt_result['grants'].values()) or any(final_result['grants'].values()))
        self.assertFalse(any(attempt_result['native'][k] for k in v.p.NO_GRANTS))
        self.assertFalse(any(final_result['native'][k] for k in v.p.NO_GRANTS))
        received = model._publication.resolve(attempt, 'inbox-attempt')
        self.assertEqual((received['entry'], received['message_identity'], received['payload_digest'],
                          received['source'], received['destination'], received['consumer']),
                         (entry, entry['id'], out['payload_digest'], out['source'], out['destination'],
                          v.v.v.DESTINATION))
        native = final_result['native']; receipt = model._publication.resolve(native['receipt'], 'inbox-receipt')
        state = model._publication.resolve(native['state'], 'owner-state')
        mark = model._publication.resolve(native['watermark'], 'source-watermark')
        self.assertEqual(model._final, dict(entry=entry, receipt=native['receipt'], state=native['state'],
                                            watermark=native['watermark'], transaction=receipt['transaction'],
                                            value=state['value']))
        self.assertEqual((receipt['entry'], receipt['attempt'], receipt['message_identity'],
                          receipt['payload_digest'], receipt['source'], receipt['destination'],
                          receipt['consumer'], receipt['successor'], receipt['watermark'], receipt['outbox']),
                         (entry, attempt, entry['id'], out['payload_digest'], out['source'],
                          out['destination'], v.v.v.DESTINATION, native['state'], native['watermark'], None))
        self.assertEqual((state['writer'], state['stream'], state['previous'], state['cause'], state['value']),
                         (v.v.v.DESTINATION, out['destination'], None, entry, model.prepare()['value']))
        self.assertEqual((mark['route'], mark['entry'], mark['source'], mark['destination'],
                          mark['ordering_key'], mark['sequence'], mark['previous'], mark['successor']),
                         (out['route'], entry, out['source'], out['destination'], out['ordering_key'],
                          out['sequence'], None, native['state']))
        self.assertEqual(receipt['transaction'], state['transaction'])
        self.assertEqual(state['transaction'], mark['transaction'])
        self.assertEqual(receipt['plan'], v.c.digest(model.prepare()))
        self.assertEqual(model._publication.head(out['destination']), native['state'])
        self.assertEqual(model._publication.watermark(out['route']), native['watermark'])
        self.assertEqual(model._publication._finals[v.c.key(entry)], native['receipt'])
        self.assertEqual(model._publication.head(out['source']), source_head)
        self.assertEqual(model._publication.resolve(entry, 'outbox'), out)
        self.assertEqual(model._source, before_source)
        self.assertEqual(len([r for r in model._publication.records()
                              if r['ref']['kind'] == 'inbox-receipt']), 1)
        self.assertEqual(len(model._parts()), 22)
        self.assertLessEqual(sum(v.b.bounded(x, v.MAX_STATE, owned=True)
                                 for x in model._parts()), v.MAX_STATE)
        self.assertFalse(v.check_source()['full_client_observation'])

    def test_independent_destination_guards_and_delivery(self):
        model = self.case(); entry = model._mapping['outbox']
        for role, edit, code in [('authorization', {'outcome': 'denied'}, 'guard-negative-or-unbound'),
                                 ('handling', {'state': 'revoked'}, 'guard-negative-or-unbound'),
                                 ('lease', {'outcome': 'unknown'}, 'guard-negative-or-unbound'),
                                 ('lease', {'expires_at': 102}, 'guard-expired')]:
            with self.subTest(stage='receive', role=role, edit=edit):
                self.rejected(model, f.event(model, guard_edits={role: edit}), code)
        for edit, code in [({'consumer': 'foreign'}, 'observation-binding'),
                           ({'source': 'foreign'}, 'observation-binding'),
                           ({'payload_digest': 'sha256:' + '0' * 64}, 'observation-binding'),
                           ({'byte_length': 999}, 'observation-binding'),
                           ({'start': 104, 'end': 103}, 'observation-interval')]:
            with self.subTest(stage='delivery', edit=edit):
                self.rejected(model, f.event(model,
                    observation_edit=f.publication.observation_fields(**edit)), code)
        self.assertIsNone(model._publication.head('projection'))
        self.assertIsNone(model._publication.watermark(model._publication.resolve(entry, 'outbox')['route']))
        attempt = model.apply(f.event(model))['native']['attempt']
        for role, edit, code in [('authorization', {'outcome': 'denied'}, 'guard-negative-or-unbound'),
                                 ('handling', {'state': 'revoked'}, 'guard-negative-or-unbound'),
                                 ('lease', {'outcome': 'unknown'}, 'guard-negative-or-unbound'),
                                 ('lease', {'token': 'foreign'}, 'fence-rebind')]:
            with self.subTest(stage='consume', role=role, edit=edit):
                self.rejected(model, f.event(model, operation='consume', attempt=attempt,
                                              guard_edits={role: edit}), code)
        self.assertIsNone(model.knowledge()['final'])
        self.assertEqual(model.knowledge()['attempts'], [attempt])
        self.assertFalse(any(model.knowledge()['grants'].values()))

    def test_historical_final_resolution_and_conflicts(self):
        model = self.case(); first = f.event(model)
        first_attempt = model.apply(first)['native']['attempt']
        consume = f.event(model, operation='consume', attempt=first_attempt)
        first_final = model.apply(consume)['native']; final_snapshot = model.snapshot()
        exact = model.apply(copy.deepcopy(consume))
        self.assertTrue(exact['historical_replay']); self.assertIsNone(exact['native'])
        self.assertFalse(any(exact['grants'].values()))
        self.assertEqual(model.snapshot(), final_snapshot)
        second_attempt = model.apply(f.event(model))['native']['attempt']
        before = model.snapshot(); native_before = len(model._publication.history())
        calls = []; native_apply = v.p.Model.apply
        def observed(owner, envelope, fail_at=None):
            calls.append(envelope['request']['operation'])
            return native_apply(owner, envelope, fail_at=fail_at)
        with patch.object(v.p.Model, 'apply', observed):
            later = model.apply(f.event(model, operation='consume', attempt=second_attempt))
        self.assertEqual(calls, ['consume'])
        self.assertTrue(later['historical_replay'])
        self.assertTrue(later['native']['historical'])
        self.assertEqual((later['native']['receipt'], later['native']['state'], later['native']['outbox']),
                         (first_final['receipt'], first_final['state'], None))
        self.assertFalse(any(later['grants'].values()))
        self.assertEqual(len(model._publication.history()), native_before)
        self.assertEqual(model.snapshot(), before)
        self.rejected(model, f.event(model, operation='consume', attempt=second_attempt,
                                     value='different-semantic-plan'), 'inbox-consumer-plan')
        conflict = copy.deepcopy(first); conflict['envelope']['request']['now'] += 1
        self.rejected(model, conflict, 'inbox-idempotency-conflict')
        self.assertEqual(len([r for r in model._publication.records()
                              if r['ref']['kind'] == 'inbox-receipt']), 1)

    def test_independent_raw_basis_fixed_plan_and_unknown_ack(self):
        model = self.case(); raw = model.bootstrap(); parts = self.raw_parts(raw)
        self.assertEqual(len(parts), 18)
        self.assertEqual(model._parts()[:18], parts)
        out = model._publication.resolve(model._mapping['outbox'], 'outbox')
        material = dict(profile=v.VERSION, inputs=v.contract_inputs(), material=model._material,
                        mapping=model._mapping, outbox=out,
                        source_basis=[v.b.journal_digest(part) for part in parts])
        expected = dict(expected=None, value=v.b.journal_digest(material), forward=None)
        self.assertEqual(model.prepare(), expected)
        self.assertEqual(model._parts()[18:21], [model._material, model._mapping,
            {k: value for k, value in model._publication.__dict__.items() if k != 'schemas'}])
        self.assertLessEqual(sum(v.b.bounded(part, v.MAX_STATE, owned=True)
                                 for part in model._parts()), v.MAX_STATE)
        # Rebuild a native-valid CT100 source with an unknown acknowledgement.
        source = copy.deepcopy(raw['source']); source['history'].pop()
        owner = v.v.Model(**source)
        publication_attempt = owner.knowledge()['attempts'][0]
        unknown = f.original.event(owner, 'ack', attempt=publication_attempt,
            observation_edit=f.publication.observation_fields(result='unknown'))
        owner.apply(unknown)
        unresolved = v.Model(owner.bootstrap(), v.contract_inputs())
        self.assertEqual(unresolved.knowledge()['publication_result'], 'unknown')
        received = unresolved.apply(f.event(unresolved))['native']['attempt']
        resolved = unresolved.apply(f.event(unresolved, operation='consume', attempt=received))
        self.assertFalse(resolved['historical_replay'])
        self.assertIsNotNone(unresolved.knowledge()['final'])
        self.assertFalse(any(unresolved.knowledge()['grants'].values()))

    def test_source_operation_writer_and_plan_boundaries(self):
        model = self.case(); raw = model.bootstrap()
        no_receipt = copy.deepcopy(raw); no_receipt['source']['history'].pop()
        with self.assertRaises(v.ERRORS) as caught: v.Model(**no_receipt)
        self.assertEqual(caught.exception.code, 'inbox-publication-receipt-required')
        self.rejected(model, f.event(model, operation='publish'), 'inbox-incoming-only')
        self.rejected(model, f.event(model, issuer='foreign'), 'inbox-writer')
        foreign = f.event(model)
        foreign['envelope']['request']['entry'] = f.publication.ext('outbox', 'foreign')
        self.rejected(model, foreign, 'inbox-entry-binding')
        attempt = model.apply(f.event(model))['native']['attempt']
        self.rejected(model, f.event(model, operation='consume', attempt=attempt,
                                     issuer=v.p.INBOX), 'inbox-writer')
        for change in ({'value': 'caller-value'},
                       {'expected': f.publication.ext('owner-state', 'foreign')},
                       {'forward': dict(route='route-two', content_hex='7b7d')}):
            with self.subTest(plan=change):
                self.rejected(model, f.event(model, operation='consume', attempt=attempt, **change),
                              'inbox-consumer-plan')
        self.assertIsNone(model.knowledge()['final'])

    def test_full_recovery_attempt_prefix_and_damaged_journals(self):
        model = self.case(); receive = f.event(model)
        attempt = model.apply(receive)['native']['attempt']
        consume = f.event(model, operation='consume', attempt=attempt); model.apply(consume)
        raw = model.bootstrap(); snapshot = model.snapshot(); knowledge = model.knowledge()
        self.assertEqual(v.Model(**copy.deepcopy(raw)).snapshot(), snapshot)
        self.assertEqual(v.resolve(raw, v.contract_inputs()), knowledge)
        self.assertTrue(knowledge['historical_protocol_snapshot'])
        self.assertIsNone(knowledge['source_bundle']); self.assertIsNone(knowledge['projection'])
        self.assertFalse(knowledge['original_run_outbox_atomicity'])
        self.assertFalse(any(knowledge['grants'].values()))
        prefix = copy.deepcopy(raw); prefix['history'].pop()
        pending = v.Model(**prefix)
        self.assertEqual(pending.knowledge()['attempts'], [attempt])
        self.assertIsNone(pending.knowledge()['final'])
        self.assertIsNone(pending._publication.head('projection'))
        self.assertIsNone(pending._publication.watermark(
            pending._publication.resolve(pending._mapping['outbox'], 'outbox')['route']))
        for mode in ('duplicate', 'reorder', 'change'):
            with self.subTest(mode=mode):
                damaged = copy.deepcopy(raw)
                if mode == 'duplicate': damaged['history'].append(copy.deepcopy(consume))
                elif mode == 'reorder': damaged['history'].reverse()
                else: damaged['history'][0]['envelope']['request']['entry']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS): v.resolve(damaged, v.contract_inputs())

    def test_receive_consume_fault_windows_and_detached_views(self):
        model = self.case(); receive = f.event(model); before = model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(receive, fail_at='before_commit')
        self.assertFalse(caught.exception.committed); self.assertEqual(model.snapshot(), before)
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(receive, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        attempt = model.knowledge()['attempts'][0]; received = model.snapshot()
        self.assertTrue(model.apply(receive)['historical_replay'])
        self.assertEqual(model.snapshot(), received)
        consume = f.event(model, operation='consume', attempt=attempt)
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(consume, fail_at='before_commit')
        self.assertFalse(caught.exception.committed); self.assertEqual(model.snapshot(), received)
        self.assertIsNone(model.knowledge()['final'])
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(consume, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        committed = model.snapshot(); self.assertTrue(model.apply(consume)['historical_replay'])
        self.assertEqual(model.snapshot(), committed)
        for detached in (model.snapshot(), model.bootstrap(), model.history(), model.knowledge(), model.prepare()):
            detached.clear()
        self.assertEqual(model.snapshot(), committed)
        self.assertIsNotNone(model.knowledge()['final'])

    def test_complete_seal_structure_aggregate_and_event_limits(self):
        for field in ('_source', '_material', '_mapping', 'native-heads', 'native-records',
                      'native-replays', 'native-fences', 'native-finals', '_inputs',
                      '_history', '_claims', '_final', '_bytes', '_sealed'):
            with self.subTest(field=field):
                model = self.case()
                if field == '_source': model._source['history'].clear()
                elif field == '_material': model._material['profile'] = 'foreign'
                elif field == '_mapping': model._mapping['outbox']['id'] = 'foreign'
                elif field == 'native-heads': model._publication._heads['projection'] = 'foreign'
                elif field == 'native-records': model._publication._records.clear()
                elif field == 'native-replays': model._publication._replays.clear()
                elif field == 'native-fences': model._publication._fences.clear()
                elif field == 'native-finals': model._publication._finals[v.c.key(model._mapping['outbox'])] = 'foreign'
                elif field == '_inputs': model._inputs['digest'] = 'sha256:' + '0' * 64
                elif field == '_history': model._history.append({'foreign': True})
                elif field == '_claims': model._claims['foreign'] = 0
                elif field == '_final': model._final = {'foreign': True}
                elif field == '_bytes': model._bytes += 1
                else: model._sealed[19]['outbox']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS): model.knowledge()
        model = self.case(); ordinary = f.event(model)
        for mode in ('primitive', 'cycle', 'depth', 'nodes', 'expanded'):
            with self.subTest(mode=mode):
                event = copy.deepcopy(ordinary)
                if mode == 'primitive': event['extra'] = {1, 2}
                elif mode == 'cycle':
                    cycle = []; cycle.append(cycle); event['extra'] = cycle
                elif mode == 'depth':
                    deep = None
                    for _ in range(55): deep = [deep]
                    event['extra'] = deep
                elif mode == 'nodes': event['extra'] = [None] * 100001
                else: event['extra'] = ['x' * 200000] * 12
                self.rejected(model, event)
        parts = model.snapshot(); base = sum(v.b.bounded(x, v.MAX_STATE, owned=True) for x in parts)
        chunk = 'x' * 200000
        parts[21]['padding'] = [chunk] * ((v.MAX_STATE - base) // len(chunk) + 2)
        self.assertLess(v.b.bounded(parts[21], v.MAX_STATE, owned=True), v.MAX_STATE)
        with self.assertRaises(v.ERRORS) as caught: v.bound(parts)
        self.assertEqual(caught.exception.code, 'inbox-state-limit')
        for _ in range(8):
            result = model.apply(f.event(model))
            self.assertEqual(result['native']['attempt']['kind'], 'inbox-attempt')
        self.assertEqual(len(model.history()), 8)
        self.assertEqual(len(model.knowledge()['attempts']), 8)
        self.assertIsNone(model.knowledge()['final'])
        self.rejected(model, f.event(model), 'inbox-journal-limit')
        self.assertLessEqual(sum(v.b.bounded(x, v.MAX_STATE, owned=True)
                                 for x in model._parts()), v.MAX_STATE)


if __name__ == '__main__':
    unittest.main()
