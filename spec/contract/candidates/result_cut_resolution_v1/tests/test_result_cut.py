"""Actual committed CT83 provenance and unchanged original observation boundaries."""
import copy
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_result_cut as v


def fixture(name, family, filename, alias, module):
    old = {key:sys.modules.get(key) for key in ('run', alias)}
    try:
        sys.modules['run'] = module.launcher; sys.modules[alias] = module
        path = 'spec/contract/candidates/' + family + '/tests/' + filename
        return v.launcher.load(name, v.launcher.REPO/path, v.launcher.pins.FILES[path])
    finally:
        for key, value in old.items():
            if value is None: sys.modules.pop(key, None)
            else: sys.modules[key] = value


base = fixture('_ct91_original_parent_fixture', 'parent_result_continuation_v1',
               'test_parent_continuation.py', 'validate_parent_continuation', v.a)
obs = fixture('_ct91_original_publication_fixture', 'execution_publication_v1',
              'fixtures.py', 'validate_execution_publication', v.o.b)


def parent(f):
    return copy.deepcopy(dict(f.model._bootstrap, history=f.model.history()))


def trace(f):
    source = f.model._bootstrap['source']
    prefix = list(source['execution_history']) + [x['envelope'] for x in source['history'] if x['entry'] == 'execution']
    return prefix + [x['execution'] for x in f.model._authority.history() if x['kind'] == 'transition' and
        f.model._authority._dispositions[x['execution']['request']['idempotency']]['result'].get('fixture_execution_applied')]


class ResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ready = base.Fixture(); cls.cut = cls.ready.model.prepare()['cut']
        cls.committed = cls.ready.fork(); cls.event = cls.committed.event()
        assert cls.committed.model.apply(cls.event)['native']['path'] == 'A'
        cls.inputs = v.contract_inputs()

    def setUp(self): self.f = self.committed.fork()

    def resolve(self, f=None, cut=None):
        f = f or self.f; data = parent(f); before = copy.deepcopy(data)
        result = v.resolve(data, cut or self.cut, self.inputs)
        self.assertTrue(v.a.s.same(data, before))
        self.assertTrue(result['historical_provenance'])
        self.assertFalse(any(result['grants'].values()))
        for key in ('projection','snapshot','events','source_bundle'): self.assertIsNone(result[key])
        return result

    def reject(self, data, cut=None, code=None):
        before = copy.deepcopy(data)
        with self.assertRaises(v.ERRORS) as error: v.resolve(data, cut or self.cut, self.inputs)
        if code: self.assertEqual(error.exception.code, code)
        self.assertTrue(v.a.s.same(data, before))

    def test_actual_committed_cut_resolves(self):
        result = self.resolve(); state = self.f.model.execution(); witness = self.event['witness']
        self.assertEqual(result['provenance'], dict(cut=self.cut, parent=state['current']['run:root'],
            predecessor=witness['current']['run:root'], child=witness['child'], result=witness['result'],
            witness=v.p.journal_digest(witness)))
        self.assertEqual(state['runs']['root']['phase'], 'running')
        self.assertEqual(state['runs']['child']['outcome'], 'succeeded')
        self.assertIn(witness['wait']['origin'], state['wait_uses'])

    def test_original_projection_rejects_result_cut_after_valid_prefix(self):
        database, bundle_cut = obs.projection_database(base.auth.t.scope())
        original = base.child.base.ef.request
        def request(*args, **kwargs):
            q = original(*args, **kwargs)
            if q['operation'] != 'run.continue-wait':
                if 'cuts' in q['data']: q['data']['cuts'] = [copy.deepcopy(bundle_cut)]
                if 'fencing' in q['data']: q['data']['fencing'] = obs.ct58.t.ext('fencing','old')
            return q
        with patch.object(base.child.base.ef, 'request', request): f = base.Fixture()
        projected = v.o.b.f.replay(trace(f), database)
        self.assertTrue(v.a.s.same(projected['state'], f.model.execution()))
        event = f.event(); self.assertEqual(f.model.apply(event)['native']['path'], 'A')
        cut = v.a.result_cut(event['witness']); self.resolve(f, cut)
        with self.assertRaises(v.o.ERRORS) as error: v.o.b.f.replay(trace(f), database)
        self.assertEqual(error.exception.code, 'bundle-cut-binding')
        self.assertTrue(cut['id'].startswith('ct83:'))
        self.assertNotEqual(cut, bundle_cut)

    def test_original_ct61_rejects_unmodified_real_trace(self):
        f = self.f; cfg = f.source['config']; before = parent(f)
        database, _ = obs.projection_database(cfg['scope'])
        config = obs.config_for(types.SimpleNamespace(m=f.model._authority))
        execution = dict(execution_history=trace(f), scope=cfg['scope'], actor=cfg['actor'], source_history=f.b.source)
        machine = v.a.e.Machine()
        for envelope in execution['execution_history']: machine.apply(envelope)
        self.assertTrue(v.a.s.same(machine.snapshot(), f.model.execution()))
        with self.assertRaises(v.o.ERRORS) as error: v.o.b.Model(execution, database, config)
        self.assertEqual(error.exception.code, 'bundle-cut-binding')
        self.assertTrue(v.a.s.same(before, parent(f)))

    def test_original_bundle_native_observation_remains_available(self):
        f = obs.Builder()
        reader = v.o.Model(f.execution_input, f.database, f.config, v.o.contract_inputs())
        envelope = f.reconnect_event()
        result = reader.reconnect(envelope, 'root')
        self.assertEqual(result['disposition'], 'observed')
        self.assertTrue(result['fixture_full_run_observation_current'])
        self.assertEqual(result['events'], [])
        db = v.c.Database(result['database'], v.c.Schemas())
        self.assertEqual(db.resolve(result['projection'],'execution')['phase'],'ready')

    def test_uncommitted_prepared_cut_rejects(self):
        self.reject(parent(self.ready), code='result-cut-unresolved')

    def test_native_B_does_not_resolve(self):
        f = self.ready.fork(); result = f.model.apply(f.event({'handling':'unresolved'}))
        self.assertEqual(result['native']['path'], 'B')
        self.assertFalse(result['native']['fixture_execution_applied'])
        self.assertEqual(f.model.execution()['runs']['root']['phase'], 'waiting')
        self.reject(parent(f), code='result-cut-unresolved')

    def test_missing_post_close_consume_rejects(self):
        data = parent(self.f); data['source']['history'] = copy.deepcopy(self.f.pre_fresh)
        self.reject(data, code='post-child-consume-required')

    def test_adverse_source_before_continuation_rejects(self):
        f = self.ready.fork(); event = f.event(); f.model.apply(f.observe(conflict=True))
        data = parent(f); data['history'].append(event)
        self.reject(data)

    def test_late_conflict_preserves_historical_provenance_only(self):
        before = self.resolve(); self.f.model.apply(self.f.observe(conflict=True)); after = self.resolve()
        self.assertEqual(before['provenance'], after['provenance'])
        self.assertEqual(after['replayed_events'], before['replayed_events'] + 1)
        self.assertEqual(after['mapping']['status'], 'unavailable')
        self.assertFalse(any(after['grants'].values()))
        with self.assertRaises(v.a.Rejection): self.f.model.prepare()

    def test_wrong_cut_identity_revision_digest_rejects(self):
        for field, value in [('id','ct83:foreign'),('revision','2'),('digest','sha256:'+'0'*64),('id','ct08/bundle/foreign')]:
            with self.subTest(field=field, value=value):
                cut = dict(self.cut, **{field:value}); self.reject(parent(self.f), cut, 'result-cut-unresolved')

    def test_witness_substitution_rejects(self):
        for field, value in [('parent','other'),('current_source','sha256:'+'0'*64)]:
            with self.subTest(field=field):
                data = parent(self.f); data['history'][-1]['witness'][field] = value
                self.reject(data, code='parent-witness-binding')

    def test_child_result_substitution_rejects(self):
        data = parent(self.f); data['history'][-1]['transition']['execution']['request']['data']['child_result'] = self.cut
        self.reject(data)

    def test_missing_committed_event_rejects(self):
        data = parent(self.f); data['history'].pop()
        self.reject(data, code='result-cut-unresolved')

    def test_duplicate_or_reordered_history_rejects(self):
        data = parent(self.f); history = data['history']
        for bad in (history + [history[-1]], list(reversed(history))):
            with self.subTest(duplicate=len(bad)>len(history)): self.reject(dict(data, history=bad))

    def test_bootstrap_shape_and_model_injection_reject(self):
        data = parent(self.f)
        for bad in (self.f.model, dict(data, checker=True), {key:value for key,value in data.items() if key!='source'}):
            with patch.object(v.a, 'Model', side_effect=AssertionError('native must not run')):
                with self.assertRaises(v.ERRORS) as error: v.resolve(bad, self.cut, self.inputs)
            self.assertEqual(error.exception.code, 'result-cut-bootstrap')

    def test_cut_primitive_types_have_no_callbacks(self):
        called=[]
        class Label(str):
            def __eq__(self, other): called.append(other); return True
        for cut in (None, True, [], dict(self.cut, id=Label(self.cut['id'])), dict(self.cut, extra=None),dict(self.cut,kind='run')):
            with patch.object(v.a,'Model',side_effect=AssertionError('native must not run')):
                with self.assertRaises(v.ERRORS): v.resolve(parent(self.f),cut,self.inputs)
        self.assertEqual(called, [])

    def test_entry_inputs_bind_exact_original_dependencies(self):
        for bad in (dict(self.inputs,revision='foreign'),dict(self.inputs,parent={}),dict(self.inputs,extra=True)):
            with patch.object(v.a,'Model',side_effect=AssertionError('native must not run')):
                with self.assertRaises(v.ERRORS) as error: v.resolve(parent(self.f),self.cut,bad)
            self.assertEqual(error.exception.code,'result-cut-contract-inputs')

    def test_original_bootstrap_and_source_tamper_rejects(self):
        for change in ('inputs','lineage','content'):
            data=parent(self.f)
            if change=='inputs': data['inputs']['revision']='foreign'
            elif change=='lineage': data['source']['config']['scope']['principal'][-1]='other'
            else: data['source']['history'][-1]['envelope']['request']['data']['outputs']=[]
            with self.subTest(change=change): self.reject(data)

    def test_detached_results_and_arguments(self):
        result=self.resolve(); original=copy.deepcopy(result)
        result['provenance']['cut'].clear(); result['mapping']['unknown_source_dimensions'].clear()
        result['grants']['fixture_execution_applied']=True
        self.assertEqual(self.resolve(),original); self.assertFalse(any(v.NO_GRANTS.values()))

    def test_actual_native_reconstruction_and_cut_function_called(self):
        calls=[]; init=v.a.Model.__init__; reducer=v.a.e.Machine.apply; derive=v.a.result_cut
        def a(owner,*args,**kwargs):calls.append('ct83');init(owner,*args,**kwargs)
        def b(owner,envelope):calls.append(envelope['request']['operation']);return reducer(owner,envelope)
        def c(witness):calls.append('result-cut');return derive(witness)
        with patch.object(v.a.Model,'__init__',a),patch.object(v.a.e.Machine,'apply',b),patch.object(v.a,'result_cut',c):self.resolve()
        for name in ('ct83','run.close','run.continue-wait','result-cut'):self.assertIn(name,calls)

    def test_unknown_mapping_and_complete_report_bounds(self):
        result=self.resolve();self.assertEqual(result['mapping'],dict(status='unavailable',original_cut_namespace_compatible=False,
            unknown_source_dimensions=['context','history','workspace','effects','leases','provider','provider_checkpoint','plan','step']))
        self.assertEqual(v.response_size(result),len(v.c.common.rfc8785.dumps(result)))
        with self.assertRaises(v.ERRORS):v.response_size(dict(result,padding='x'*65536))
        self.assertLessEqual(v.response_size(result),v.c.common.LIMIT)
