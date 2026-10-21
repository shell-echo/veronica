"""A consumed protective request has one small, separately governed progress view."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_progress_observation as v
import fixtures as f


class ProgressObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cached = f.fixture()  # One genuine CT101 receive and final consume.

    def case(self):
        return v.clone(self.cached['model'])

    def rejected(self, model, envelope, code=None):
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            model.reconnect(envelope)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    @staticmethod
    def raw_parts(raw):
        # Twenty complete primitive rows, independently walked from the raw input.
        ct101 = raw['source']; ct100 = ct101['source']; ct99 = ct100['source']
        ct98 = ct99['source']; ct97 = ct98['source']; context = ct97['context']
        origin = context['source']; parent = ct97['parent']
        return [origin['producer'], origin['consumer']['governance'],
                origin['consumer']['safety'],
                dict(inputs=origin['inputs'], initial=origin['history'],
                     assembly=context['assembly'], history=context['history']),
                parent['source'], parent['authority_source'],
                dict(inputs=parent['inputs'], history=parent['history']),
                ct97['workspace'], ct97['resource'], ct97['inputs'], ct97['history'],
                ct98['inputs'], ct98['history'], ct99['config'], ct99['inputs'],
                ct99['history'], ct100['inputs'], ct100['history'],
                ct101['inputs'], ct101['history']]

    @staticmethod
    def proof_edit(envelope, position, fields=None, identity=None):
        """Regenerate a complete native predicate chain after one deliberate edit."""
        result = copy.deepcopy(envelope); records = result['database']['records']; refs = []
        for index, old in enumerate(records[3:]):
            body = copy.deepcopy(old['payload']); body['upstream'] = copy.deepcopy(refs)
            if index == position: body.update(copy.deepcopy(fields or {}))
            name = identity if index == position and identity is not None else old['ref']['id']
            row = v.c.record('predicate', name, body, old['ref']['revision'])
            records[3 + index] = row; refs.append(row['ref'])
        result['database']['current'] = result['database']['current'][:2] + copy.deepcopy(refs)
        result['proofs'] = refs
        return result

    def test_real_consumed_source_and_minimal_observation(self):
        model = self.case(); source = copy.deepcopy(model._source)
        raw = model.bootstrap(); parts = self.raw_parts(raw)
        self.assertEqual(len(parts), 20)
        self.assertEqual(model._parts()[:20], parts)
        self.assertEqual(len(model._parts()), 26)
        self.assertLessEqual(sum(v.b.bounded(part, v.MAX_STATE, owned=True)
                                 for part in model._parts()), v.MAX_STATE)
        row = model._material['native']; fact = row['payload']['fact']
        out = model._publication.resolve(model._mapping['outbox'], 'outbox')
        final = model._final
        receipt = model._publication.resolve(final['receipt'], 'inbox-receipt')
        state = model._publication.resolve(final['state'], 'owner-state')
        mark = model._publication.resolve(final['watermark'], 'source-watermark')
        self.assertEqual(row['ref'], model._mapping['source'])
        self.assertEqual((fact['phase'], fact['outcome'], fact['ownership']),
                         ('suspending', None, model.view()['database']['records'][0]['payload']['ownership']))
        self.assertEqual((receipt['entry'], receipt['successor'], receipt['watermark'],
                          state['cause'], mark['entry'], mark['sequence']),
                         (model._mapping['outbox'], final['state'], final['watermark'],
                          model._mapping['outbox'], model._mapping['outbox'], 1))
        self.assertEqual(receipt['transaction'], state['transaction'])
        self.assertEqual(state['transaction'], mark['transaction'])
        self.assertEqual(receipt['transaction'], final['transaction'])
        self.assertEqual(len({row['payload']['idempotency'], model._mapping['transaction'],
                              final['transaction']}), 3)
        self.assertEqual(model._publication.watermark(out['route']), final['watermark'])
        view = model.view(); progress, event, snapshot = view['database']['records']
        payload = progress['payload']
        self.assertEqual(set(payload), {'lineage', 'source', 'phase', 'outcome', 'ownership',
                                        'payload_digest', 'payload_bytes', 'transaction'})
        self.assertEqual(payload, dict(lineage=dict(zip(('business', 'client', 'tenant', 'principal'),
                                                        fact['lineage'])), source=row['ref'], phase='suspending',
            outcome=None, ownership=fact['ownership'], payload_digest=v.b.journal_digest(row),
            payload_bytes=len(v.c.common.canonical_json(row)), transaction=row['payload']['idempotency']))
        self.assertEqual((event['payload']['sequence'], event['payload']['previous'], event['payload']['source']),
                         ('1', None, progress['ref']))
        self.assertEqual((snapshot['payload']['sequence'], snapshot['payload']['last_event'],
                          snapshot['payload']['sources'], snapshot['payload']['lineage']),
                         ('1', event['ref'], [progress['ref']], payload['lineage']))
        self.assertEqual(view['database']['current'], [progress['ref'], snapshot['ref']])
        self.assertEqual(view['request']['events'], [])
        cut = model._cut()
        self.assertEqual(cut['source_basis'], [v.b.journal_digest(part) for part in parts])
        self.assertEqual(cut['material_digest'], v.b.journal_digest(model._material))
        self.assertEqual(cut['native_history_digest'], v.b.journal_digest(model._publication.history()))
        self.assertEqual(cut['presentation'], [progress['ref'], event['ref'], snapshot['ref']])
        calls = []; native_proofs = v.c.proofs
        def observed(database, request, refs, dependencies):
            calls.append([r['kind'] for r in refs]); return native_proofs(database, request, refs, dependencies)
        envelope = f.envelope(model)
        self.assertEqual(len(envelope['proofs']), len(v.c.roles(envelope['request'])))
        self.assertEqual(len(envelope['proofs']), 11)
        self.assertLessEqual(len(v.c.common.canonical_json(envelope)), 65536)
        with patch.object(v.c, 'proofs', observed):
            result = model.reconnect(envelope)
        self.assertEqual(calls, [['predicate'] * 11])
        self.assertEqual(set(result), {'profile', 'disposition', 'observation', 'gap_detected',
                                       'sources', 'progress', 'events', 'snapshot', 'source_bundle',
                                       'full_run', 'grants'})
        self.assertEqual((result['disposition'], result['observation'], result['gap_detected']),
                         ('observed', 'converged-from-snapshot', True))
        self.assertEqual((result['sources'], result['progress'], result['events'], result['snapshot']),
                         ([progress['ref']], progress, [event], snapshot))
        self.assertIsNone(result['source_bundle']); self.assertFalse(result['full_run'])
        self.assertFalse(any(result['grants'].values()))
        self.assertLessEqual(len(v.c.common.canonical_json(result)), 65536)
        self.assertEqual(model._source, source)

    def test_all_independent_predicates_precede_gap(self):
        model = self.case(); before = model.snapshot()
        roles = v.c.roles(model.view()['request'])
        self.assertEqual(len(roles), 11)
        for role, issuer in roles:
            with self.subTest(role=role, issuer=issuer):
                for outcome in ('refuse', 'unknown'):
                    envelope = f.envelope(model, outcomes={role: outcome})
                    self.assertEqual(envelope['request']['cursor']['sequence'], '0')
                    with patch.object(v, 'reconcile', side_effect=AssertionError('gap before proof')):
                        with self.assertRaises(v.ERRORS) as caught: model.reconnect(envelope)
                    self.assertEqual(caught.exception.code, 'predicate-' + outcome)
                    self.assertEqual(model.snapshot(), before)
        observed = model.reconnect(f.envelope(model))
        self.assertTrue(observed['gap_detected'])
        self.assertFalse(any(observed['grants'].values()))

    def test_cursor_snapshot_anchor_and_read_only(self):
        model = self.case(); before = model.snapshot(); view = model.view()
        event = view['database']['records'][1]['ref']; stream = view['request']['cursor']['stream']
        for sequence, anchor, gap in [('0', None, True), ('1', event, False),
                                      ('0', event, True), ('1', None, True), ('2', event, True)]:
            with self.subTest(sequence=sequence, anchor=anchor):
                cursor = dict(stream=stream, sequence=sequence, event=anchor)
                result = model.reconnect(f.envelope(model, cursor=cursor))
                self.assertEqual(result['gap_detected'], gap)
                self.assertEqual(result['sources'], [view['database']['records'][0]['ref']])
                self.assertEqual(model.snapshot(), before)
        foreign_stream = dict(stream=f.context.ext('stream', 'foreign'), sequence='0', event=None)
        self.rejected(model, f.envelope(model, cursor=foreign_stream), 'cursor-stream')
        with self.assertRaises(v.ERRORS):
            f.envelope(model, cursor=dict(stream=stream, sequence='1',
                                          event=f.context.ext('event', 'unknown')))
        # Recompute real record digests: the private reconciler must reject every
        # incorrect snapshot anchor, including the CT79 events=[] blind spot.
        for field, wrong in [('source', f.context.ext(v.PROGRESS, 'foreign')),
                             ('stream', f.context.ext('stream', 'foreign')),
                             ('sequence', '2'),
                             ('previous', f.context.ext('event', 'foreign')),
                             ('projection', f.context.ext('projection', 'foreign')),
                             ('retention', f.context.ext('retention', 'foreign'))]:
            with self.subTest(anchor=field):
                damaged = copy.deepcopy(view); rows = damaged['database']['records']
                edited = copy.deepcopy(rows[1]['payload']); edited[field] = wrong
                rows[1] = v.c.record('event', rows[1]['ref']['id'], edited, rows[1]['ref']['revision'])
                body = copy.deepcopy(rows[2]['payload']); body['last_event'] = rows[1]['ref']
                rows[2] = v.c.record('snapshot', rows[2]['ref']['id'], body, rows[2]['ref']['revision'])
                damaged['database']['current'][1] = rows[2]['ref']
                damaged['request']['snapshot'] = rows[2]['ref']
                db = v.Database(damaged['database'], v.Schemas())
                with self.assertRaises(v.ERRORS) as caught: v.reconcile(db, damaged['request'])
                self.assertEqual(caught.exception.code, 'progress-snapshot-anchor')
        self.assertEqual(model.snapshot(), before)

    def test_raw_restore_requires_actual_final_and_rejects_corruption(self):
        model = self.case(); raw = model.bootstrap(); expected = model.snapshot()
        self.assertEqual(v.Model(**copy.deepcopy(raw)).snapshot(), expected)
        historical = v.resolve(raw, v.contract_inputs())
        self.assertTrue(historical['historical_source_provenance'])
        self.assertEqual(historical['final'], model._final)
        self.assertIsNone(historical['source_bundle']); self.assertIsNone(historical['client_observation'])
        self.assertFalse(any(historical['grants'].values()))
        attempt_only = copy.deepcopy(raw); attempt_only['source']['history'].pop()
        valid_prefix = v.v.Model(**copy.deepcopy(attempt_only['source']))
        self.assertEqual(len(valid_prefix.knowledge()['attempts']), 1)
        self.assertIsNone(valid_prefix.knowledge()['final'])
        with self.assertRaises(v.ERRORS) as caught: v.Model(**attempt_only)
        self.assertEqual(caught.exception.code, 'progress-final-required')
        for mode in ('duplicate-consume', 'changed-inbox-entry'):
            with self.subTest(mode=mode):
                damaged = copy.deepcopy(raw)
                if mode == 'duplicate-consume':
                    damaged['source']['history'].append(copy.deepcopy(damaged['source']['history'][-1]))
                else:
                    damaged['source']['history'][0]['envelope']['request']['entry']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS): v.Model(**damaged)

    def test_exact_request_source_current_and_cut_binding(self):
        model = self.case(); before = model.snapshot(); good = f.envelope(model)
        for field, value in [('actor', f.context.ext('actor', 'foreign')),
                             ('purpose', 'observe another purpose'),
                             ('events', [model.view()['database']['records'][1]['ref']]),
                             ('snapshot', f.context.ext('snapshot', 'foreign'))]:
            with self.subTest(request=field):
                bad = copy.deepcopy(good); bad['request'][field] = value
                self.rejected(model, bad, 'progress-request-binding')
        missing_current = copy.deepcopy(good); missing_current['database']['current'].pop(0)
        self.rejected(model, missing_current, 'progress-source-current')
        rows = copy.deepcopy(model.view()); original = rows['database']['records'][0]
        changed = copy.deepcopy(original['payload']); changed['ownership'] = str(int(changed['ownership']) + 1)
        rows['database']['records'][0] = v.c.record(v.PROGRESS, original['ref']['id'], changed,
                                                      original['ref']['revision'])
        rows = f.context.replace(rows, original['ref'], rows['database']['records'][0]['ref'])
        event = rows['database']['records'][1]
        rows['database']['records'][1] = v.c.record('event', event['ref']['id'], event['payload'], event['ref']['revision'])
        rows = f.context.replace(rows, event['ref'], rows['database']['records'][1]['ref'])
        snap = rows['database']['records'][2]
        rows['database']['records'][2] = v.c.record('snapshot', snap['ref']['id'], snap['payload'], snap['ref']['revision'])
        rows = f.context.replace(rows, snap['ref'], rows['database']['records'][2]['ref'])
        # The changed snapshot ref fails the request binding before source bytes are checked.
        self.rejected(model, f.envelope(model, view=rows), 'progress-request-binding')
        extra = copy.deepcopy(good)
        progress = extra['database']['records'][0]
        extra['database']['records'].append(v.c.record(
            v.PROGRESS, progress['ref']['id'] + '/extra', copy.deepcopy(progress['payload']),
            progress['ref']['revision']))
        v.Schemas().check(extra)
        self.assertEqual((extra['request'], extra['database']['current'], extra['proofs']),
                         (good['request'], good['database']['current'], good['proofs']))
        self.rejected(model, extra, 'progress-source-bytes')
        projection = next(i for i, (role, _) in enumerate(v.c.roles(good['request'])) if role == 'projection')
        wrong_cut = self.proof_edit(good, projection, identity='foreign-projection-cut')
        self.rejected(model, wrong_cut, 'progress-cut-proof')
        self.assertEqual(model.snapshot(), before)

    def test_predicate_owner_dependency_and_current_conflicts(self):
        model = self.case(); good = f.envelope(model)
        for role, changes, code in [
            ('classification', {'issuer': 'BP04'}, 'progress-predicate-conflict'),
            ('privacy', {'request_digest': v.c.digest('foreign-request')}, 'progress-predicate-conflict'),
            ('handling', {'inputs_digest': v.c.digest('foreign-cut')}, 'predicate-inputs')]:
            with self.subTest(role=role):
                index = next(i for i, (name, _) in enumerate(v.c.roles(good['request'])) if name == role)
                bad = self.proof_edit(good, index, changes)
                v.Schemas().check(bad)
                self.rejected(model, bad, code)
        wrong = copy.deepcopy(good); wrong['database']['current'].pop()
        self.rejected(model, wrong)
        conflict = copy.deepcopy(good); authorization = next(row for row in conflict['database']['records']
            if row['ref']['kind'] == 'predicate' and row['payload']['role'] == 'authorization')
        extra = v.c.record('predicate', 'second-current-authorization', authorization['payload'])
        conflict['database']['records'].insert(3, extra)
        conflict['database']['current'].insert(2, extra['ref'])
        self.rejected(model, conflict, 'progress-predicate-conflict')
        # Closure includes the private progress, anchored event and snapshot in
        # addition to the original eleven current predicate dependencies.
        db = v.Database(good['database'], v.Schemas()); dependencies = db.closure(good['request'])
        kinds = {ref['kind'] for ref in dependencies}
        self.assertTrue({v.PROGRESS, 'event', 'snapshot'} <= kinds)
        self.assertEqual(len([row for row in good['database']['records'] if row['ref']['kind'] != 'predicate']), 3)

    def test_repeat_response_views_resolver_and_cross_clone_aliases(self):
        model = self.case(); other = v.clone(model); before = model.snapshot()
        first = model.reconnect(f.envelope(model)); second = model.reconnect(f.envelope(model))
        self.assertEqual(first, second)
        self.assertEqual(model.snapshot(), before)
        self.assertEqual(other.snapshot(), before)
        for detached in (first, second, model.view(), model.bootstrap(), model.snapshot(),
                         v.resolve(model.bootstrap(), v.contract_inputs())):
            detached.clear()
        self.assertEqual(model.snapshot(), before)
        self.assertEqual(other.snapshot(), before)
        self.assertEqual(model.view()['database']['records'][0]['payload']['phase'], 'suspending')
        self.assertFalse(any(model.reconnect(f.envelope(model))['grants'].values()))
        source_claims = v.check_source()
        self.assertFalse(source_claims['full_run'])
        self.assertFalse(source_claims['physical_owner_fenced'])
        self.assertFalse(source_claims['suspension_complete'])

    def test_complete_caches_structure_aggregate_and_native_document_bound(self):
        for field in ('_source', '_material', '_mapping', '_final', 'native-records',
                      'native-watermarks', 'native-final-index', '_presentation', '_inputs', '_sealed'):
            with self.subTest(field=field):
                model = self.case()
                if field == '_source': model._source['history'].clear()
                elif field == '_material': model._material['profile'] = 'foreign'
                elif field == '_mapping': model._mapping['outbox']['id'] = 'foreign'
                elif field == '_final': model._final['receipt']['id'] = 'foreign'
                elif field == 'native-records': model._publication._records.clear()
                elif field == 'native-watermarks': model._publication._watermarks.clear()
                elif field == 'native-final-index': model._publication._finals.clear()
                elif field == '_presentation': model._presentation['database']['records'].clear()
                elif field == '_inputs': model._inputs['digest'] = 'sha256:' + '0' * 64
                else: model._sealed[21]['outbox']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS): model.view()
        model = self.case(); ordinary = f.envelope(model)
        for mode in ('primitive', 'cycle', 'depth', 'nodes', 'expanded'):
            with self.subTest(mode=mode):
                bad = copy.deepcopy(ordinary)
                if mode == 'primitive': bad['extra'] = {1, 2}
                elif mode == 'cycle':
                    cycle = []; cycle.append(cycle); bad['extra'] = cycle
                elif mode == 'depth':
                    deep = None
                    for _ in range(55): deep = [deep]
                    bad['extra'] = deep
                elif mode == 'nodes': bad['extra'] = [None] * 70000
                else: bad['extra'] = 'x' * 70000
                self.rejected(model, bad)
        parts = model.snapshot(); base = sum(v.b.bounded(x, v.MAX_STATE, owned=True) for x in parts)
        chunk = 'x' * 200000
        parts[25]['padding'] = [chunk] * ((v.MAX_STATE - base) // len(chunk) + 2)
        self.assertLess(v.b.bounded(parts[25], v.MAX_STATE, owned=True), v.MAX_STATE)
        with self.assertRaises(v.ERRORS) as caught: v.bound(parts)
        self.assertEqual(caught.exception.code, 'progress-state-limit')
        self.assertEqual(len(model._parts()), 26)
        self.assertLessEqual(sum(v.b.bounded(x, v.MAX_STATE, owned=True)
                                 for x in model._parts()), v.MAX_STATE)
        self.assertLessEqual(len(v.c.common.canonical_json(ordinary)), 65536)


if __name__ == '__main__':
    unittest.main()
