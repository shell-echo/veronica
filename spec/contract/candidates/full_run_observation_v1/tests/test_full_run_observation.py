"""Actual CT61 publication/reconnect and exact authorized original CT08 rows."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_full_run_observation as v

old = sys.modules.get('validate_execution_publication')
try:
    sys.modules['validate_execution_publication'] = v.b
    name = 'spec/contract/candidates/execution_publication_v1/tests/fixtures.py'
    base = v.launcher.load('_ct90_original_fixture', v.launcher.REPO / name, v.launcher.pins.FILES[name])
finally:
    if old is None: sys.modules.pop('validate_execution_publication', None)
    else: sys.modules['validate_execution_publication'] = old


class Fixture(base.Builder):
    def __init__(self, run='root', operation='run.activate', phase='ready', **kwargs):
        super().__init__(operation=operation, phase=phase, run=run, children=(run == 'child'), **kwargs)
        self.run = run
        self.inputs = v.contract_inputs()
        self.reader = v.Model(self.execution_input, self.database, self.config, self.inputs)
        self.m = self.reader._owner
        self.publication.m = self.m._publication

    def attempt(self, event=None, fail_at=None):
        outer = self.source_event(event)
        result = self.reader.apply(outer, fail_at=fail_at)
        native = self.execution.m.apply(outer['event'])
        assert native['path'] == result['path']
        if result.get('path') == 'A': self.execution.refresh_projections()
        return result

    def apply_publication(self, operation, fail_at=None, **fields):
        self.publication.m = self.m._publication
        fields.setdefault('now', self.execution.b.now)
        envelope = self.publication.envelope(operation, **fields)
        return self.reader.apply(dict(kind='publication', envelope=envelope), fail_at=fail_at)

    def consume_all(self):
        entries = [x['entry'] for x in self.m._published.values()
                   if v.c.key(x['entry']) not in self.m._publication._finals]
        for entry in entries: self.consume(entry)

    def envelope(self, outcomes=None, cursor=None):
        env = self.reconnect_event(self.run, cursor)
        for role, outcome in (outcomes or {}).items():
            env = base.ct07.poison_proof(env, role, lambda body: body.update(outcome=outcome))
        return v.b.bind_reconnect(env, self.m, self.run)

    def recover(self, history=None):
        return v.Model(self.execution_input, self.database, self.config, self.inputs,
                       self.reader.history() if history is None else history)


def rich_database(scope, decision=False):
    original, _ = ORIGINAL_DATABASE(scope); bundle = original['records'][-1]
    protected = base.ct07.context_fixture(); lineage = bundle['payload']['lineage']
    for row in list(protected.records):
        if 'lineage' in row['payload']:
            protected.edit(row['ref']['kind'], row['ref']['id'], lambda p:p.update(lineage=lineage))
    context = protected.ref('context', 'context'); history = protected.ref('cut', 'cut')
    proof = None
    if decision:
        proof = protected.add('predicate', 'ct90-historical-decision', dict(role='merge-policy',
            issuer='BP01', request_digest=v.c.digest('protected-old-decision'),
            inputs_digest=v.c.digest([]), upstream=[], outcome='permit'))
    workspace = protected.add('workspace', 'ct90-workspace', dict(lineage=lineage, cut=history,
        predecessor=None, fork=None, decision=proof, publication='fixture-initial'))
    row = v.c.record('source-bundle', 'ct90-rich', dict(bundle['payload'],
                      context=context, history=history, workspace=workspace))
    return dict(records=[original['records'][0], *protected.records, row],
                current=[original['current'][0], *protected.current, row['ref']]), v.b.f.bundle_cut(row['ref'])


ORIGINAL_DATABASE = base.projection_database


class FullRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = Fixture(); cls.started = cls.initial.fork(); cls.started.attempt()
        cls.ready = cls.started.fork(); cls.ready.consume_all()
        cls.child = Fixture('child'); cls.child.attempt(); cls.child.consume_all()

    def setUp(self): self.f = self.ready.fork()

    def observed(self, f=None, envelope=None):
        f = f or self.f; before = f.reader.snapshot()
        result = f.reader.reconnect(envelope or f.envelope(), f.run)
        self.assertEqual(result['disposition'], 'observed')
        self.assertTrue(result['fixture_full_run_observation_current'])
        for key in v.NO_GRANTS:
            if key != 'fixture_full_run_observation_current': self.assertFalse(result[key], key)
        self.assertTrue(v.p.same_state(before, f.reader.snapshot()))
        db = v.c.Database(result['database'], v.c.Schemas())
        self.assertEqual(db.resolve(result['projection'], 'execution'),
            next(x['payload'] for x in f.m._projection['records'] if x['ref'] == result['projection']))
        self.assertEqual(result['sources'], [result['projection']])
        self.assertEqual(result['events'], [x['ref'] for x in f.m._events[f.run]])
        self.assertEqual(db.resolve(result['snapshot'], 'snapshot')['sequence'], '0')
        return result

    def reject(self, env, code=None, f=None):
        f = f or self.f; before = f.reader.snapshot()
        with self.assertRaises(v.ERRORS) as error: f.reader.reconnect(env, f.run)
        if code: self.assertEqual(error.exception.code, code)
        self.assertTrue(v.p.same_state(before, f.reader.snapshot()))

    def pending(self, f):
        before = f.reader.snapshot(); result = f.reader.reconnect(f.envelope(), f.run)
        self.assertEqual(result['disposition'], 'unresolved')
        for key in ('sources', 'projection', 'snapshot', 'events', 'database', 'cut'):
            self.assertIsNone(result[key])
        self.assertFalse(any(result[key] for key in v.NO_GRANTS))
        self.assertTrue(v.p.same_state(before, f.reader.snapshot()))
        return result

    def test_actual_root_full_response(self):
        f = self.initial.fork(); out = f.attempt(); self.assertEqual(out['path'], 'A')
        self.pending(f); f.consume_all(); result = self.observed(f)
        self.assertEqual(len(result['events']), 1)
        db = v.c.Database(result['database'], v.c.Schemas())
        self.assertEqual(db.resolve(result['projection'])['phase'], 'running')

    def test_actual_child_full_response(self):
        result = self.observed(self.child.fork())
        self.assertEqual(result['projection']['id'], 'ct06/child')
        self.assertEqual(len(result['events']), 1)

    def test_protected_baseline_has_no_fabricated_event(self):
        f = self.initial.fork(); result = self.observed(f)
        self.assertEqual(result['events'], [])
        self.assertEqual(f.m._cut(f.run)['sequence'], 0)
        self.assertIsNone(f.m._cut(f.run)['receipt'])

    def test_root_and_child_read_closures_are_separate(self):
        f = self.child.fork(); result = self.observed(f)
        self.assertTrue(all(x['ref']['id'] == 'ct06/child' for x in result['database']['records']
                            if x['ref']['kind'] == 'execution'))
        for row in result['database']['records']:
            self.assertNotIn(row['ref']['kind'], ('predicate', 'source-bundle', 'run', 'workorder'))
        f.run = 'root'; before = self.observed(f)
        child_entry = next(iter(f.m._published.values()))['entry']; f.receive(child_entry)
        self.assertEqual(self.observed(f), before)
        self.assertEqual(before['cut'], dict(projection=before['projection'],
                                           snapshot=before['snapshot'], events=before['events']))

    def test_projection_and_complete_authorized_closure(self):
        result = self.observed(); q = self.f.reader.view(self.f.run)['request']
        original = self.f.reader.view(self.f.run)['database']; db = v.c.Database(original, v.c.Schemas())
        refs = {v.c.key(x) for x in db.closure(dict(snapshot=q['snapshot'], events=q['events'])) if x['kind'] in v.c.NATIVE}
        self.assertEqual(result['database']['records'], [x for x in original['records'] if v.c.key(x['ref']) in refs])
        body = next(x['payload'] for x in result['database']['records'] if x['ref'] == result['projection'])
        self.assertEqual(set(body), {'lineage','workorder','phase','outcome','ownership','predecessor',
                                    'context','history','workspace','lease','fencing','checkpoint'})
        self.assertEqual(self.f.m._cut(self.f.run)['dependency']['source'], body['workorder'])
        with patch.object(base, 'projection_database', rich_database):
            f = Fixture(); f.attempt(); f.consume_all(); result = self.observed(f)
        db = v.c.Database(result['database'], v.c.Schemas()); body = db.resolve(result['projection'])
        for field, kind in (('context','context'), ('history','cut'), ('workspace','workspace')):
            self.assertIsNotNone(body[field]); self.assertEqual(db.resolve(body[field], kind),
                next(row['payload'] for row in f.database['records'] if row['ref'] == body[field]))
        self.assertTrue(any(row['ref']['kind'] == 'source' for row in result['database']['records']))

    def test_historical_workspace_decision_rejects_complete_response(self):
        with patch.object(base, 'projection_database', lambda scope:rich_database(scope, decision=True)):
            f = Fixture()
        for delivered in (False, True):
            if delivered:
                f.attempt(); self.pending(f); f.consume_all()
            env = f.envelope(); before = f.reader.snapshot()
            self.assertEqual(f.m.reconnect(env, f.run)['disposition'], 'observed')
            view = f.reader.view(f.run); db = v.c.Database(view['database'], v.c.Schemas())
            closure = db.closure(dict(snapshot=view['request']['snapshot'], events=view['request']['events']))
            self.assertTrue(any(ref['kind'] == 'predicate' and ref['id'] == 'ct90-historical-decision' for ref in closure))
            self.reject(env, 'full-run-source-profile', f)
            self.reject(f.envelope({'privacy':'refuse'}), 'predicate-refuse', f)
            self.assertTrue(v.p.same_state(before, f.reader.snapshot()))

    def test_original_validators_and_sole_owner_called(self):
        calls = []; replay, validate, publication = v.b.f.replay, v.c.validate, v.p.Model.apply
        def a(*args, **kwargs): calls.append('ct08'); return replay(*args, **kwargs)
        def b(*args, **kwargs): calls.append('ct07'); return validate(*args, **kwargs)
        def c(model, env, **kwargs): calls.append(env['request']['operation']); return publication(model, env, **kwargs)
        with patch.object(v.b.f, 'replay', a), patch.object(v.c, 'validate', b), patch.object(v.p.Model, 'apply', c):
            f = Fixture(); owner = f.reader._owner; f.attempt(); f.consume_all(); self.observed(f)
        self.assertIs(f.reader._owner, owner); self.assertIs(f.m, owner)
        for name in ('ct08','ct07','commit','receive','consume'): self.assertIn(name, calls)

    def test_all_current_predicate_outcomes(self):
        for role, _ in v.c.roles(self.f.envelope()['request']):
            for outcome in ('refuse','unknown'):
                with self.subTest(role=role, outcome=outcome):
                    self.reject(self.f.envelope({role:outcome}), 'predicate-' + outcome)

    def test_all_predicates_precede_delivery_gap(self):
        f = self.started.fork()
        for role, _ in v.c.roles(f.envelope()['request']):
            for outcome in ('refuse','unknown'):
                with self.subTest(role=role, outcome=outcome):
                    self.reject(f.envelope({role:outcome}), 'predicate-' + outcome, f)

    def test_publish_ack_receive_are_not_final(self):
        f = self.started.fork(); entry = next(iter(f.m._published.values()))['entry']
        attempt = f.apply_publication('publish', entry=entry)['attempt']
        f.apply_publication('ack', attempt=attempt); f.receive(entry)
        self.assertEqual(f.m._events[f.run], []); self.pending(f)

    def test_causal_workorder_final_delivery_stays_required(self):
        f = Fixture(operation='wo.begin-termination', phase='running'); out = f.attempt()
        entries = [(f.m._published[v.c.key(x['outbox'])]['material']['native']['ref']['kind'], x['outbox']) for x in out['publications']]
        f.consume(next(entry for kind, entry in entries if kind == 'run'))
        result = self.pending(f); self.assertEqual(result['reason'], 'causal-source-delivery-gap')
        f.consume(next(entry for kind, entry in entries if kind == 'workorder')); self.observed(f)

    def test_changed_cursor_converges_with_complete_chain(self):
        cursor = self.f.envelope()['request']['cursor']; cursor['sequence'] = '99'
        result = self.observed(envelope=self.f.envelope(cursor=cursor)); self.assertTrue(result['gap_detected'])

    def test_stale_delivery_envelope_rejects(self):
        f = self.started.fork(); old = f.envelope(); f.consume_all()
        self.reject(old, 'observation-request-binding', f); self.observed(f)

    def test_cross_run_snapshot_or_events_reject(self):
        f = self.child.fork(); other = f.reconnect_event('root')
        self.reject(other, 'observation-request-binding', f)

    def test_source_bytes_current_and_completeness(self):
        original = self.f.envelope()
        for mode in ('missing','bytes','current','events'):
            env = copy.deepcopy(original)
            if mode == 'missing': env['database']['records'].pop(0)
            elif mode == 'bytes': env['database']['records'][0]['payload']['phase'] = 'waiting'
            elif mode == 'current': env['database']['current'].pop(0)
            else: env['request']['events'] = []
            with self.subTest(mode=mode): self.reject(env)

    def test_unrelated_caller_records_are_never_exported(self):
        env = self.f.envelope(); body = next(x['payload'] for x in env['database']['records'] if x['ref']['kind'] == 'execution')
        extra = v.c.record('execution', 'ct90:unrelated', body)
        env['database']['records'].append(extra); env['database']['current'].append(extra['ref'])
        env = v.b.bind_reconnect(env, self.f.m, self.f.run)
        result = self.observed(envelope=env)
        self.assertNotIn(extra['ref'], [x['ref'] for x in result['database']['records']])

    def test_opaque_native_cut_fails_without_bundle_fallback(self):
        f = self.initial; q = copy.deepcopy(f.execution_input['execution_history'][0]['request'])
        q['data']['cuts'] = [base.ct58.x.entity('cut','ct90-opaque')]
        envelope = base.ct58.x.oracle(q); machine = v.b.h.e.Machine()
        self.assertEqual(machine.apply(envelope)['path'], 'A')
        with self.assertRaises(v.ERRORS) as error: v.b.f.replay([envelope], f.database)
        self.assertEqual(error.exception.code, 'bundle-cut-binding')
        original_database = base.projection_database; captured = {}
        class Captured(Exception): pass
        def opaque_database(scope):
            database, _ = original_database(scope)
            return database, base.ct58.x.entity('cut','ct90-opaque')
        def capture(execution, database, config):
            captured.update(execution=execution, database=database, config=config)
            raise Captured()
        with patch.object(base, 'projection_database', opaque_database), patch.object(v.b, 'Model', capture):
            with self.assertRaises(Captured): base.Builder()
        with self.assertRaises(v.ERRORS) as error: v.Model(**captured, inputs=f.inputs)
        self.assertEqual(error.exception.code, 'bundle-cut-binding')

    def test_missing_or_rebound_bundle_fails(self):
        f = self.initial
        for mode in ('missing','digest','lineage'):
            db = copy.deepcopy(f.database)
            if mode == 'missing': db['records'].pop()
            elif mode == 'digest': db['records'][-1]['ref']['digest'] = 'sha256:' + '0' * 64
            else: db['records'][-1]['payload']['lineage']['principal'] = 'other'
            with self.subTest(mode=mode):
                with self.assertRaises(v.ERRORS): v.Model(f.execution_input, db, f.config, f.inputs)

    def test_contract_metadata_and_native_corruption_reject(self):
        f = self.initial; bad = dict(f.inputs, revision='foreign')
        with self.assertRaises(v.ERRORS): v.Model(f.execution_input, f.database, f.config, bad)
        for mutate in (lambda r:r._meta['inputs'].update(revision='foreign'),
                       lambda r:r._seal.update(bootstrap='foreign'),
                       lambda r:r._owner._events['root'].clear()):
            f = self.ready.fork(); mutate(f.reader)
            with self.assertRaises(v.ERRORS): f.reader.snapshot()
        for change in ('revision', 'extra'):
            f = self.ready.fork(); env = f.envelope()
            for metadata in (f.reader._meta, f.reader._seal):
                if change == 'revision': metadata['inputs']['revision'] = 'foreign'
                else: metadata['extra'] = 'foreign'
            self.assertTrue(v.p.same_state(f.reader._meta, f.reader._seal))
            for operation in (f.reader.snapshot, f.reader.history,
                              lambda:f.reader.view(f.run), lambda:f.reader.reconnect(env, f.run),
                              lambda:f.reader.preview({}), lambda:f.reader.apply({}),
                              lambda:f.reader.consumer_value({})):
                with self.subTest(change=change, operation=operation):
                    with self.assertRaises(v.ERRORS) as error: operation()
                    self.assertEqual(error.exception.code, 'full-run-metadata-binding')

    def test_strict_run_labels_have_no_callbacks(self):
        callbacks = []
        class Label(str):
            def __eq__(self, other): callbacks.append(other); return True
        class Callback:
            def __eq__(self, other): callbacks.append(other); return True
        for run in (Label('root'), Callback(), None, True, 1, {}, [], 'foreign'):
            for method in (lambda:self.f.reader.view(run), lambda:self.f.reader.reconnect(self.f.envelope(), run)):
                before = self.f.reader.snapshot()
                with self.assertRaises(v.ERRORS) as error: method()
                self.assertEqual(error.exception.code, 'full-run-profile')
                self.assertEqual(callbacks, []); self.assertTrue(v.p.same_state(before, self.f.reader.snapshot()))

    def test_interleaved_owner_change_retained(self):
        f = self.f; env = f.envelope(); original = v.c.validate; history = len(f.reader.history())
        entry = next(iter(f.m._published.values()))['entry']; state = f.m._execution._machine.snapshot()
        def interleaved(*args, **kwargs):
            result = original(*args, **kwargs); f.receive(entry); return result
        with patch.object(v.c, 'validate', interleaved):
            with self.assertRaises(v.ERRORS) as error: f.reader.reconnect(env, f.run)
        self.assertEqual(error.exception.code, 'full-run-observation-changed')
        self.assertEqual(len(f.reader.history()), history + 1)
        self.assertEqual(f.m._execution._machine.snapshot(), state); self.observed(f)

    def test_detached_complete_outputs_and_historical_replies(self):
        f = self.f; before = f.reader.snapshot(); result = self.observed()
        result['database']['records'][0]['payload'].clear(); result['events'].clear(); result['cut'].clear()
        f.reader.view(f.run)['database']['records'].clear(); f.reader.history().clear()
        event = f.reader.history()[0]; reply = f.reader.apply(event); expected = copy.deepcopy(reply)
        reply['historical_result'].clear(); self.assertEqual(f.reader.apply(event), expected)
        self.assertTrue(v.p.same_state(before, f.reader.snapshot())); self.observed()

    def test_recovery_replays_full_history(self):
        f = self.f; restored = f.recover(); self.assertTrue(v.p.same_state(restored.snapshot(), f.reader.snapshot()))
        self.assertEqual(restored.reconnect(f.envelope(), f.run), self.observed())
        history = f.reader.history()
        for bad in (history + [history[-1]], list(reversed(history))):
            with self.assertRaises(v.ERRORS): f.recover(bad)

    def test_source_crash_boundaries_and_historical_non_grants(self):
        f = self.initial.fork(); event = f.source_event(); before = f.reader.snapshot()
        with self.assertRaises(v.p.SimulatedCrash) as error: f.reader.apply(event, fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertTrue(v.p.same_state(before, f.reader.snapshot()))
        with self.assertRaises(v.p.SimulatedCrash) as error: f.reader.apply(event, fail_at='after_commit')
        self.assertTrue(error.exception.committed); after = f.reader.snapshot()
        self.assertTrue(f.reader.apply(event)['historical_replay']); self.assertTrue(v.p.same_state(after, f.reader.snapshot()))
        self.pending(f)

    def test_consumer_crash_boundaries(self):
        f = self.started.fork(); entry = next(iter(f.m._published.values()))['entry']; attempt = f.receive(entry)
        f.publication.m = f.m._publication
        env = f.publication.envelope('consume', attempt=attempt, value=f.reader.consumer_value(entry), forward=None, now=f.execution.b.now)
        event = dict(kind='publication', envelope=env); before = f.reader.snapshot()
        with self.assertRaises(v.p.SimulatedCrash) as error: f.reader.apply(event, fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertTrue(v.p.same_state(before, f.reader.snapshot()))
        with self.assertRaises(v.p.SimulatedCrash) as error: f.reader.apply(event, fail_at='after_commit')
        self.assertTrue(error.exception.committed); self.observed(f)

    def test_complete_response_budget_and_unchanged_owner(self):
        result = self.observed(); self.assertEqual(v.response_size(result), len(v.c.common.rfc8785.dumps(result)))
        with self.assertRaises(v.ERRORS): v.response_size(dict(result, padding='x' * 65536))
        self.assertIs(type(self.f.reader._owner), v.b.Model)
        self.assertLessEqual(v.response_size(result), v.c.common.LIMIT)
        self.assertEqual(v.VERSION, result['version'])

    def test_checkpoint_projection_and_complete_chain_preserved(self):
        f = Fixture(operation='run.resume', phase='suspended'); f.attempt(); f.consume_all()
        result = self.observed(f); db = v.c.Database(result['database'], v.c.Schemas())
        projection = db.resolve(result['projection'], 'execution')
        self.assertIsNotNone(projection['checkpoint'])
        checkpoint = db.resolve(projection['checkpoint'], 'checkpoint')
        self.assertEqual(checkpoint['source']['id'], result['projection']['id'])
        self.assertNotEqual(projection['fencing'], checkpoint['old_fencing'])
