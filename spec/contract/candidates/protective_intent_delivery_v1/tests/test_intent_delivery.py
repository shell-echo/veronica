"""Actual CT99 Outbox through original CT30 attempts and receipts."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_intent_delivery as v
import fixtures as f


class IntentDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cached = f.fixture()  # One real CT98 A and CT99 native commit.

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
        # Sixteen primitive components; do not JCS-encode the native tuple-key cache.
        ct99 = raw['source']; ct98 = ct99['source']; ct97 = ct98['source']
        context = ct97['context']; origin = context['source']; parent = ct97['parent']
        return [origin['producer'], origin['consumer']['governance'],
                origin['consumer']['safety'],
                dict(inputs=origin['inputs'], initial=origin['history'],
                     assembly=context['assembly'], history=context['history']),
                parent['source'], parent['authority_source'],
                dict(inputs=parent['inputs'], history=parent['history']),
                ct97['workspace'], ct97['resource'], ct97['inputs'], ct97['history'],
                ct98['inputs'], ct98['history'], ct99['config'],
                ct99['inputs'], ct99['history']]

    def test_genuine_native_attempt_receipt_and_provenance(self):
        model = self.case(); raw = f.construction(model)
        source = v.v.Model(**copy.deepcopy(raw['source']))
        self.assertEqual(source._mapping, model._mapping)
        self.assertEqual(source._material, model._material)
        self.assertEqual(source._publication.head('execution'), model._mapping['state'])
        self.assertEqual(model._publication.resolve(model._mapping['outbox'], 'outbox')['source_fact'],
                         model._mapping['state'])
        self.assertEqual(model._parts()[:16], self.raw_parts(raw))
        self.assertEqual(len(model._parts()), 20)
        self.assertLessEqual(sum(v.b.bounded(x, v.MAX_STATE, owned=True)
                                 for x in model._parts()), v.MAX_STATE)
        before_source = copy.deepcopy(model._source); before_head = model._publication.head('execution')
        calls = []; native_apply = v.p.Model.apply
        def observed(owner, envelope, fail_at=None):
            calls.append(envelope['request']['operation'])
            return native_apply(owner, envelope, fail_at=fail_at)
        with patch.object(v.p.Model, 'apply', observed):
            publish = f.event(model)
            first = model.apply(publish)
            attempt = first['native']['attempt']
            ack = f.event(model, 'ack', attempt=attempt)
            final = model.apply(ack)
        self.assertEqual(calls, ['publish', 'ack'])
        self.assertFalse(first['historical_replay']); self.assertFalse(final['historical_replay'])
        self.assertFalse(any(first['grants'].values()) or any(final['grants'].values()))
        self.assertEqual(model._source, before_source)
        self.assertEqual(model._publication.head('execution'), before_head)
        self.assertEqual(model._mapping['outbox'], publish['envelope']['request']['entry'])
        self.assertEqual(model.history(), [publish, ack])
        out = model._publication.resolve(model._mapping['outbox'], 'outbox')
        attempt_body = model._publication.resolve(attempt, 'publication-attempt')
        receipt = model._publication.resolve(final['native']['receipt'], 'publication-receipt')
        self.assertEqual(attempt_body['entry'], model._mapping['outbox'])
        self.assertEqual(attempt_body['destination'], out['destination'])
        self.assertEqual((attempt_body['generation'], attempt_body['token']),
                         (attempt_body['observation']['payload']['generation'],
                          attempt_body['observation']['payload']['token']))
        self.assertEqual((receipt['entry'], receipt['attempt'], receipt['payload_digest'],
                          receipt['destination'], receipt['result']),
                         (model._mapping['outbox'], attempt, out['payload_digest'],
                          out['destination'], 'succeeded'))
        self.assertEqual(final['native']['knowledge'], 'succeeded')
        self.assertEqual(model.knowledge()['result'], 'succeeded')
        self.assertIsNone(model._publication.head('projection'))
        self.assertIsNone(model._publication.watermark(out['route']))
        self.assertFalse(v.check_source()['physical_delivery'])

    def test_unknown_conflicting_knowledge_and_retry(self):
        model = self.case(); first_event = f.event(model)
        first = model.apply(first_event)['native']['attempt']
        self.assertEqual(model.knowledge()['result'], 'unknown')
        self.assertEqual(model._publication.resolve(first, 'publication-attempt')
                         ['observation']['payload']['disposition'], 'dispatched')
        self.rejected(model, f.event(model), 'unsafe-publication-retry')
        unknown = model.apply(f.event(model, 'ack', attempt=first,
            observation_edit=f.publication.observation_fields(result='unknown')))
        self.assertEqual(unknown['native']['knowledge'], 'unknown')
        known = model.apply(f.event(model, 'ack', attempt=first))
        self.assertEqual(known['native']['knowledge'], 'succeeded')
        conflict = model.apply(f.event(model, 'ack', attempt=first,
            observation_edit=f.publication.observation_fields(result='failed')))
        self.assertEqual(conflict['native']['knowledge'], 'unknown')
        self.assertEqual(model.knowledge()['result'], 'unknown')
        self.assertEqual(len(model.knowledge()['receipts']), 3)
        other = self.case()
        nd = f.publication.observation_fields(disposition='not_dispatched')
        not_sent = other.apply(f.event(other, observation_edit=nd))['native']['attempt']
        self.assertEqual(other._publication.resolve(not_sent, 'publication-attempt')
                         ['observation']['payload']['disposition'], 'not_dispatched')
        second = other.apply(f.event(other))['native']['attempt']
        self.assertNotEqual(not_sent, second)
        self.assertEqual(other.knowledge()['result'], 'unknown')
        self.rejected(other, f.event(other), 'unsafe-publication-retry')
        self.rejected(other, f.event(other, 'ack', attempt=not_sent), 'contradictory-ack')
        other.apply(f.event(other, 'ack', attempt=not_sent,
            observation_edit=f.publication.observation_fields(result='failed')))
        self.assertEqual(other.apply(f.event(other, 'ack', attempt=second))['native']['knowledge'], 'unknown')

    def test_independent_guards_and_observations(self):
        cases = [('authorization', dict(outcome='denied'), 'guard-negative-or-unbound'),
                 ('handling', dict(state='revoked'), 'guard-negative-or-unbound'),
                 ('lease', dict(outcome='unknown'), 'guard-negative-or-unbound'),
                 ('lease', dict(expires_at=102), 'guard-expired'),
                 ('lease', dict(token='other-token'), 'fence-rebind'),
                 ('handling', dict(issuer='BP03-Authorization'), 'guard-owner')]
        for role, edit, code in cases:
            with self.subTest(role=role, edit=edit):
                model = self.case(); original = copy.deepcopy(model._source)
                self.rejected(model, f.event(model, guard_edits={role: edit}), code)
                self.assertEqual(model._source, original)
        for field, wrong in [('source', 'foreign'), ('destination', 'foreign'),
                             ('purpose', 'foreign'), ('payload_digest', 'sha256:' + '0' * 64),
                             ('byte_length', 999), ('generation', 2), ('token', 'foreign')]:
            with self.subTest(field=field):
                model = self.case()
                self.rejected(model, f.event(model,
                    observation_edit=f.publication.observation_fields(**{field: wrong})),
                    'observation-binding')
        model = self.case()
        self.rejected(model, f.event(model,
            observation_edit=f.publication.observation_fields(start=104, end=103)),
            'observation-interval')
        publish = model.apply(f.event(model))['native']['attempt']
        self.rejected(model, f.event(model, 'ack', attempt=publish,
            observation_edit=f.publication.observation_fields(attempt=f.publication.ext('publication-attempt', 'foreign'))),
            'observation-binding')
        self.rejected(model, f.event(model, 'ack', attempt=publish,
            observation_edit=f.publication.observation_fields(start=0, end=0)),
            'ack-before-attempt')

    def test_raw_source_binding_and_foreign_operations(self):
        model = self.case(); raw = f.construction(model)
        self.assertEqual(len(self.raw_parts(raw)), 16)
        self.assertEqual(model._parts()[:16], self.raw_parts(raw))
        for mode in ('missing-commit', 'changed-commit', 'input-drift'):
            with self.subTest(mode=mode):
                damaged = copy.deepcopy(raw)
                if mode == 'missing-commit': damaged['source']['history'] = []
                elif mode == 'changed-commit': damaged['source']['history'][0]['envelope']['request']['value'] = 'foreign'
                else: damaged['source']['inputs']['digest'] = 'sha256:' + '0' * 64
                with self.assertRaises(v.ERRORS): v.Model(**damaged)
        for op in ('commit', 'receive', 'consume'):
            with self.subTest(operation=op):
                owner = self.case()
                if op == 'receive': event = f.event(owner, 'receive')
                elif op == 'commit':
                    event = dict(kind='publication', envelope=copy.deepcopy(owner._source['history'][0]['envelope']))
                else:
                    event = f.event(owner)
                    q = event['envelope']['request']; q.pop('entry'); q.pop('observation')
                    q.update(operation='consume', issuer=v.p.INBOX,
                             attempt=f.publication.ext('inbox-attempt', 'foreign'),
                             expected=None, value='foreign', forward=None)
                self.rejected(owner, event, 'delivery-publication-only')
        owner = self.case(); event = f.event(owner)
        event['envelope']['request']['entry'] = f.publication.ext('outbox', 'foreign')
        self.rejected(owner, event, 'delivery-entry-binding')
        attempt = owner.apply(f.event(owner))['native']['attempt']
        event = f.event(owner, 'ack', attempt=attempt)
        event['envelope']['request']['attempt'] = f.publication.ext('publication-attempt', 'foreign')
        self.rejected(owner, event)
        self.assertEqual(owner.knowledge()['attempts'], [attempt])

    def test_exact_replay_conflict_and_full_restore(self):
        model = self.case(); event = f.event(model)
        result = model.apply(event); attempt = result['native']['attempt']
        ack = f.event(model, 'ack', attempt=attempt); model.apply(ack)
        committed = model.snapshot(); prior = model.knowledge()
        for item in (event, ack):
            replay = model.apply(copy.deepcopy(item))
            self.assertTrue(replay['historical_replay'])
            self.assertIsNone(replay['native'])
            self.assertFalse(any(replay['grants'].values()))
            self.assertEqual(model.snapshot(), committed)
        conflict = copy.deepcopy(event); conflict['envelope']['request']['now'] += 1
        with self.assertRaises(v.ERRORS) as caught: model.apply(conflict)
        self.assertEqual(caught.exception.code, 'delivery-idempotency-conflict')
        self.assertEqual(model.snapshot(), committed)
        raw = f.construction(model)
        self.assertEqual(v.Model(**copy.deepcopy(raw)).snapshot(), committed)
        self.assertEqual(v.resolve(raw, v.contract_inputs()), prior)
        self.assertTrue(prior['historical_protocol_snapshot'])
        self.assertFalse(prior['original_run_outbox_atomicity'])
        self.assertIsNone(prior['source_bundle']); self.assertIsNone(prior['projection'])
        self.assertFalse(any(prior['grants'].values()))
        missing = copy.deepcopy(raw); missing['history'].pop()
        self.assertEqual(v.resolve(missing, v.contract_inputs())['result'], 'unknown')
        for mode in ('duplicate', 'reorder', 'change'):
            with self.subTest(mode=mode):
                damaged = copy.deepcopy(raw)
                if mode == 'duplicate': damaged['history'].append(copy.deepcopy(damaged['history'][0]))
                elif mode == 'reorder': damaged['history'].reverse()
                else: damaged['history'][0]['envelope']['request']['entry']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS): v.resolve(damaged, v.contract_inputs())

    def test_fault_windows_and_detached_outputs(self):
        model = self.case(); event = f.event(model); before = model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(event, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(model.snapshot(), before)
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(event, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        attempt = model.knowledge()['attempts'][0]; committed = model.snapshot()
        self.assertTrue(model.apply(event)['historical_replay'])
        self.assertEqual(model.snapshot(), committed)
        ack = f.event(model, 'ack', attempt=attempt)
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(ack, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(model.snapshot(), committed)
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(ack, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        committed = model.snapshot(); self.assertTrue(model.apply(ack)['historical_replay'])
        report = model.knowledge()
        for detached in (model.snapshot(), model.history(), model.bootstrap(), report): detached.clear()
        self.assertEqual(model.snapshot(), committed)
        self.assertEqual(model.knowledge()['result'], 'succeeded')

    def test_native_cache_seal_and_structural_limits(self):
        for field in ('_source', '_material', '_mapping', '_publication', '_claims', '_sealed'):
            with self.subTest(field=field):
                model = self.case()
                if field == '_source': model._source['history'].clear()
                elif field == '_material': model._material['profile'] = 'foreign'
                elif field == '_mapping': model._mapping['outbox']['id'] = 'foreign'
                elif field == '_publication': model._publication._heads['execution'] = None
                elif field == '_claims': model._claims['foreign'] = 0
                else: model._sealed[17]['outbox']['id'] = 'foreign'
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
        parts = model.snapshot()
        base = sum(v.b.bounded(x, v.MAX_STATE, owned=True) for x in parts)
        chunk = 'x' * 200000
        parts[17]['padding'] = [chunk] * ((v.MAX_STATE - base) // len(chunk) + 2)
        self.assertLess(v.b.bounded(parts[17], v.MAX_STATE, owned=True), v.MAX_STATE)
        with self.assertRaises(v.ERRORS) as caught: v.bound(parts)
        self.assertEqual(caught.exception.code, 'delivery-state-limit')

    def test_eight_event_limit_preserves_native_protocol(self):
        model = self.case(); publish = model.apply(f.event(model))
        attempt = publish['native']['attempt']
        for _ in range(7):
            result = model.apply(f.event(model, 'ack', attempt=attempt))
            self.assertEqual(result['native']['knowledge'], 'succeeded')
        self.assertEqual(len(model.history()), 8)
        self.assertEqual(len(model._publication.history()), 9)  # CT99 commit + 8.
        self.assertEqual(model._publication.head('execution'), model._mapping['state'])
        self.assertEqual(model.knowledge()['result'], 'succeeded')
        self.rejected(model, f.event(model, 'ack', attempt=attempt), 'delivery-journal-limit')
        self.assertLessEqual(sum(v.b.bounded(x, v.MAX_STATE, owned=True)
                                 for x in model._parts()), v.MAX_STATE)


if __name__ == '__main__':
    unittest.main()
