"""Actual CT98 protective intent to original CT30 owner-state and Outbox."""
import copy
import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_intent_publication as v
import fixtures as f


class IntentPublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cached = f.fixture()  # One complete native CT97/98 prefix.

    def case(self):
        return v.clone(self.cached['model'])

    def rejected(self, model, event, code=None):
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            model.apply(event)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)
        self.assertEqual(model._publication.history(), [])
        self.assertIsNone(model._mapping)

    @staticmethod
    def raw_parts(source):
        # Independently enumerate primitive raw sources, never owned tuple-key caches.
        raw = source['source']; context = raw['context']; origin = context['source']
        parent = raw['parent']
        return [origin['producer'], origin['consumer']['governance'],
                origin['consumer']['safety'],
                dict(inputs=origin['inputs'], initial=origin['history'],
                     assembly=context['assembly'], history=context['history']),
                parent['source'], parent['authority_source'],
                dict(inputs=parent['inputs'], history=parent['history']),
                raw['workspace'], raw['resource'], raw['inputs'], raw['history'],
                source['inputs'], source['history']]

    def test_real_source_intent_native_outbox_and_capacity(self):
        model = self.case(); event = f.event(model)
        source = model.bootstrap()['source']
        native_source = v.v.Model(**copy.deepcopy(source))
        cfg = source['source']['parent']['source']['config']
        parent = native_source.execution()['runs'][cfg['parent']]
        self.assertEqual(parent['phase'], 'suspending')
        self.assertIsNotNone(parent['ownership'])
        self.assertEqual(len(native_source._mappings), 1)
        self.assertEqual(native_source._source._resource.knowledge()['decision']['state'], 'revoked')
        calls = []; native_apply = v.p.Model.apply
        def observed(owner, envelope, fail_at=None):
            calls.append(envelope['request']['operation'])
            return native_apply(owner, envelope, fail_at=fail_at)
        before_source = copy.deepcopy(model._source)
        with patch.object(v.p.Model, 'apply', observed):
            result = model.apply(event)
        self.assertEqual(calls, ['commit'])
        self.assertFalse(result['historical_replay'])
        self.assertFalse(any(result['grants'].values()))
        self.assertEqual(model._source, before_source)
        self.assertEqual(model._publication.history(), [event['envelope']])
        self.assertEqual(model.history(), [event])
        self.assertEqual(len(model._parts()), 16)
        self.assertLessEqual(sum(v.b.bounded(x, v.MAX_STATE, owned=True)
                                 for x in model._parts()), v.MAX_STATE)
        mapping = result['mapping']; native = result['native']
        state = model._publication.resolve(native['state'], 'owner-state')
        out = model._publication.resolve(native['outbox'], 'outbox')
        self.assertEqual((mapping['state'], mapping['outbox']),
                         (native['state'], native['outbox']))
        self.assertEqual(model._publication.head('execution'), native['state'])
        self.assertEqual(state['value'], model.prepare()['value'])
        self.assertIsNone(state['previous'])
        self.assertEqual((out['source_fact'], out['source_transaction'], out['sequence']),
                         (native['state'], state['transaction'], 1))
        self.assertEqual((out['source'], out['destination'], out['purpose']),
                         ('execution', 'projection', 'publish protective suspension'))
        self.assertEqual((out['route'], out['content_hex'], out['idempotency']),
                         (model.prepare()['route'], model.prepare()['content_hex'],
                          model.prepare()['idempotency']))
        self.assertEqual(mapping['source'], model._material['native']['ref'])
        self.assertEqual(mapping['intent'], model._material['intent'])
        self.assertEqual(mapping['protection'], model._material['protection']['proof'])
        self.assertFalse(v.check_source()['physical_owner_fenced'])
        committed = model.snapshot()
        result['mapping']['source']['id'] = 'caller-mutated'
        result['native']['outbox']['id'] = 'caller-mutated'
        self.assertEqual(model.snapshot(), committed)

    def test_independent_material_and_payload_commitments(self):
        model = self.case(); before = model.snapshot(); source = model.bootstrap()['source']
        parts = self.raw_parts(source)
        self.assertEqual(len(parts), 13)
        native_source = v.v.Model(**copy.deepcopy(source))
        state = native_source.execution(); mapping = next(iter(native_source._mappings.values()))
        cfg = source['source']['parent']['source']['config']
        ref = state['current']['run:' + cfg['parent']]
        row = next(r for r in state['history'] if r['ref'] == ref)
        intent = next(r for r in state['publications'] if r['source'] == ref)
        expected = dict(profile=v.VERSION, inputs=v.contract_inputs(), native=row,
                        intent=intent, protection=mapping,
                        source_basis=[v.b.journal_digest(part) for part in parts])
        self.assertEqual(model._material, expected)
        self.assertEqual(row['payload']['publication'], intent['intent'])
        self.assertEqual(row['payload']['decision'], mapping['decision'])
        self.assertEqual(row['payload']['inputs'].count(mapping['proof']), 1)
        self.assertEqual(intent['transaction'], source['history'][0]['transition']
                         ['execution']['request']['idempotency'])
        encoded_row = v.c.common.rfc8785.dumps(row)
        body = dict(profile=v.VERSION,
                    source=dict(ref=row['ref'], canonical_digest=v.b.journal_digest(row),
                                byte_length=len(encoded_row)), intent=intent,
                    protection=mapping['proof'], mapping_digest=v.b.journal_digest(mapping),
                    source_basis_digest=v.b.journal_digest(expected['source_basis']),
                    inputs_digest=v.b.journal_digest(expected['inputs']))
        encoded = v.p.common.canonical_json(body)
        request = model.prepare()
        self.assertLessEqual(len(encoded), 4096)
        self.assertEqual(request, dict(operation='commit', issuer=v.SOURCE, stream='execution',
            route='ct99.route:' + v.c.digest([ref['kind'], ref['id']]), expected=None,
            value=v.b.journal_digest(expected), content_hex=encoded.hex(),
            idempotency='ct99.intent:' + v.b.journal_digest([v.VERSION, expected])))
        self.assertEqual(model.snapshot(), before)
        request['value'] = 'changed'
        self.assertEqual(model.prepare()['value'], v.b.journal_digest(expected))
        result = model.apply(f.event(model))
        out = model._publication.resolve(result['native']['outbox'], 'outbox')
        self.assertEqual(out['content_hex'], encoded.hex())
        self.assertEqual(out['byte_length'], len(encoded))
        self.assertEqual(out['payload_digest'], 'sha256:' + hashlib.sha256(encoded).hexdigest())
        self.assertEqual(result['mapping']['payload_digest'], out['payload_digest'])

    def test_independent_native_publication_guards(self):
        cases = [('authorization', dict(outcome='denied'), 'guard-negative-or-unbound'),
                 ('handling', dict(state='revoked'), 'guard-negative-or-unbound'),
                 ('lease', dict(outcome='unknown'), 'guard-negative-or-unbound'),
                 ('authorization', dict(expires_at=101), 'guard-expired'),
                 ('handling', dict(issuer='BP03-Authorization'), 'guard-owner'),
                 ('authorization', dict(intent='sha256:' + '0' * 64), 'guard-negative-or-unbound')]
        for role, change, code in cases:
            with self.subTest(role=role, change=change):
                model = self.case(); source = copy.deepcopy(model._source)
                self.rejected(model, f.event(model, guard_edits={role: change}), code)
                self.assertEqual(model._source, source)
        model = self.case(); event = f.event(model)
        lease = next(row for row in event['envelope']['database']['records']
                     if row['payload']['role'] == 'lease')
        event['envelope']['database']['records'].append(v.c.record(
            'guard', lease['ref']['id'], dict(lease['payload'], token='different-token'), '2'))
        self.rejected(model, event, 'fence-rebind')
        model = self.case(); event = f.event(model)
        event['envelope']['database']['current'] = [r for r in event['envelope']['database']['current']
            if r['id'] != v.p.guard_id(model._publication.config_digest, 'execution', 'handling')]
        self.rejected(model, event, 'guard-stale')

    def test_source_prefix_and_config_cannot_be_backfilled(self):
        initial = f.construction(self.case())
        for mode in ('missing-A', 'native-B', 'foreign-request', 'reordered-source', 'input-drift'):
            with self.subTest(mode=mode):
                raw = copy.deepcopy(initial)
                if mode == 'missing-A': raw['source']['history'] = []
                elif mode == 'native-B':
                    envelope = raw['source']['history'][0]['transition']['execution']
                    envelope['decision']['disposition'] = 'refuse'
                    f.original.ef.seal_decision(envelope)
                elif mode == 'foreign-request':
                    raw['source']['history'][0]['transition']['execution']['request']['run'] = 'other'
                elif mode == 'reordered-source': raw['source']['source']['history'].reverse()
                else: raw['source']['inputs']['digest'] = 'sha256:' + '0' * 64
                if mode in ('missing-A', 'native-B'):
                    native = v.v.Model(**copy.deepcopy(raw['source']))
                    cfg = raw['source']['source']['parent']['source']['config']
                    self.assertEqual(native.execution()['runs'][cfg['parent']]['phase'], 'waiting')
                    self.assertEqual(native._mappings, {})
                    self.assertEqual(len(native.history()), 0 if mode == 'missing-A' else 1)
                with self.assertRaises(v.ERRORS) as caught: v.Model(**raw)
                if mode in ('missing-A', 'native-B'):
                    self.assertEqual(caught.exception.code,
                        'intent-single-protection-event' if mode == 'missing-A'
                        else 'protection-source-A-required')
        for field in ('scope', 'actor', 'streams', 'routes'):
            with self.subTest(field=field):
                raw = copy.deepcopy(initial); cfg = raw['config']
                if field in ('scope', 'actor'):
                    cfg[field] = copy.deepcopy(cfg[field]); cfg[field]['kind'] = 'foreign'
                elif field == 'streams':
                    next(stream for stream in cfg['streams'] if stream['id'] == 'projection')['owner'] = 'BP01-OtherProjection'
                else: cfg['routes'][0]['purpose'] = 'foreign'
                if field in ('streams', 'routes'):
                    # Both remain legal CT30 configurations; only CT99's closed
                    # source-to-publication profile rejects their different meaning.
                    self.assertIsNone(v.p.Model(copy.deepcopy(cfg)).head('execution'))
                with self.assertRaises(v.ERRORS) as caught: v.Model(**raw)
                if field in ('streams', 'routes'):
                    self.assertEqual(caught.exception.code,
                                     'intent-publication-streams' if field == 'streams'
                                     else 'intent-publication-route')

    def test_request_identity_route_value_and_cas_reject_atomically(self):
        fields = [('idempotency', 'other-identity'), ('issuer', v.DESTINATION),
                  ('stream', 'projection'), ('route', 'foreign-route'),
                  ('value', 'foreign-value'), ('content_hex', '7b7d'),
                  ('expected', {'kind': 'owner-state', 'id': 'foreign',
                                'revision': '1', 'digest': 'sha256:' + '0' * 64})]
        for field, replacement in fields:
            with self.subTest(field=field):
                model = self.case(); self.rejected(model, f.event(model, **{field: replacement}),
                                                   'intent-source-binding')
        model = self.case(); event = f.event(model)
        self.assertIsNotNone(model.apply(event)['mapping'])
        after = model.snapshot()
        with self.assertRaises(v.ERRORS): model.apply(f.event(model, idempotency='second-identity'))
        self.assertEqual(model.snapshot(), after)
        self.assertEqual(len(model._publication.history()), 1)

    def test_historical_replay_full_recovery_and_journal_rejection(self):
        model = self.case(); event = f.event(model)
        with self.assertRaises(v.ERRORS): v.resolve(f.construction(model), v.contract_inputs())
        result = model.apply(event); committed = model.snapshot()
        replay = model.apply(copy.deepcopy(event))
        self.assertTrue(replay['historical_replay'])
        self.assertIsNone(replay['native']); self.assertIsNone(replay['mapping'])
        self.assertFalse(any(replay['grants'].values()))
        self.assertEqual(model.snapshot(), committed)
        conflict = copy.deepcopy(event); conflict['envelope']['request']['value'] = 'foreign'
        with self.assertRaises(v.ERRORS) as caught: model.apply(conflict)
        self.assertEqual(caught.exception.code, 'intent-idempotency-conflict')
        self.assertEqual(model.snapshot(), committed)
        raw = f.construction(model)
        self.assertEqual(v.Model(**copy.deepcopy(raw)).snapshot(), committed)
        report = v.resolve(raw, v.contract_inputs())
        self.assertEqual(report['mapping'], result['mapping'])
        self.assertTrue(report['historical_provenance'])
        self.assertFalse(report['original_run_outbox_atomicity'])
        self.assertIsNone(report['source_bundle']); self.assertIsNone(report['projection'])
        self.assertTrue(report['unknown_execution_attempt_assignment'])
        self.assertTrue(report['unknown_lease_collection'])
        self.assertFalse(any(report['grants'].values()))
        for mode in ('missing', 'duplicate', 'changed', 'source-missing', 'source-reordered'):
            with self.subTest(mode=mode):
                damaged = copy.deepcopy(raw)
                if mode == 'missing': damaged['history'] = []
                elif mode == 'duplicate': damaged['history'].append(copy.deepcopy(damaged['history'][0]))
                elif mode == 'changed': damaged['history'][0]['envelope']['request']['value'] = 'foreign'
                elif mode == 'source-missing': damaged['source']['history'] = []
                else: damaged['source']['source']['history'].reverse()
                with self.assertRaises(v.ERRORS): v.resolve(damaged, v.contract_inputs())

    def test_commit_fault_windows_and_detached_results(self):
        model = self.case(); event = f.event(model); before = model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(event, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(model.snapshot(), before)
        self.assertEqual(model._publication.history(), [])
        with self.assertRaises(v.SimulatedCrash) as caught: model.apply(event, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(len(model._publication.history()), 1)
        committed = model.snapshot(); self.assertTrue(model.apply(event)['historical_replay'])
        self.assertEqual(model.snapshot(), committed)
        self.assertEqual(v.resolve(f.construction(model), v.contract_inputs())['mapping'], model._mapping)
        for detached in (model.snapshot(), model.history(), model.bootstrap()): detached.clear()
        result = model.apply(event); result['grants'].clear()
        self.assertEqual(model.snapshot(), committed)
        self.assertEqual(len(model.history()), 1)
        self.assertEqual(len(model.bootstrap()['source']['history']), 1)

    def test_full_state_integrity_and_structural_bounds(self):
        for field in ('_source', '_material', '_publication', '_claims', '_sealed'):
            with self.subTest(field=field):
                model = self.case()
                if field == '_source': model._source['history'].clear()
                elif field == '_material': model._material['profile'] = 'foreign'
                elif field == '_publication': model._publication._heads['execution'] = {'forged': True}
                elif field == '_claims': model._claims['forged'] = 0
                else: model._sealed[13]['profile'] = 'foreign'
                with self.assertRaises(v.ERRORS): model.prepare()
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
        parts[13]['padding'] = [chunk] * ((v.MAX_STATE - base) // len(chunk) + 2)
        self.assertLess(v.b.bounded(parts[13], v.MAX_STATE, owned=True), v.MAX_STATE)
        with self.assertRaises(v.ERRORS) as caught: v.bound(parts)
        self.assertEqual(caught.exception.code, 'intent-state-limit')
        self.assertEqual(model.snapshot()[13], model._material)


if __name__ == '__main__':
    unittest.main()
