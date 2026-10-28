"""Native Workspace producer -> original continuation -> replayed historical consumer."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_workspace_binding as v


def fixture(name, family, filename, alias, module):
    before = {key: sys.modules.get(key) for key in ('run', alias)}
    try:
        sys.modules['run'] = module.launcher; sys.modules[alias] = module
        path = 'spec/contract/candidates/' + family + '/tests/' + filename
        return v.launcher.load(name, v.launcher.REPO / path, v.launcher.pins.FILES[path])
    finally:
        for key, value in before.items():
            if value is None: sys.modules.pop(key, None)
            else: sys.modules[key] = value


base = fixture('_ct92_parent_fixture', 'parent_result_continuation_v1',
               'test_parent_continuation.py', 'validate_parent_continuation', v.a)
ws = fixture('_ct92_workspace_fixture', 'context_v1', 'test_context_contract.py', 'validate_context', v.c)


def parent(f): return copy.deepcopy(dict(f.model._bootstrap, history=f.model.history()))


class BindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ready = base.Fixture(); state = cls.ready.model.execution()
        cfg = cls.ready.source['config']
        lineage = dict(zip(('business', 'client', 'tenant', 'principal'), state['runs'][cfg['parent']]['lineage']))
        with patch.object(ws, 'LINEAGE', lineage): b = ws.workspace_fixture('fork')
        b.request['actor'] = v.actor_reference(cfg['actor'])
        b.request['purpose'] = cls.ready.source['source_config']['purpose']
        cls.seed = b.database(); cls.fork = dict(kind='workspace', envelope=b.envelope())
        cls.empty = v.Model(parent(cls.ready), cls.seed, v.contract_inputs())
        cls.model = v.clone(cls.empty); result = cls.model.apply(cls.fork)
        assert result['native']['applied']
        produced = result['native']['head']
        row = next(x for x in cls.model._workspace._records if x['ref'] == produced)
        cls.read_builder = ws.Builder()
        cls.read_builder.records = copy.deepcopy(cls.fork['envelope']['database']['records']) + [copy.deepcopy(row)]
        cls.read_builder.current = copy.deepcopy(cls.fork['envelope']['database']['current']) + [produced]
        cls.read_builder.request = copy.deepcopy(b.request)
        cls.read_builder.request.update(operation='read', idempotency='ct92-fresh-read', source=produced,
                                        target_id=produced['id'], expected=produced)
        cls.read = cls.read_builder.envelope()

    def setUp(self):
        self.f = self.ready.fork(); self.m = v.clone(self.model)

    def event(self, model=None, transition=None, read=None):
        m = model or self.m; transition = transition or self.f.event(); read = copy.deepcopy(read or self.read)
        binding = m.prepare(transition, read)
        envelope = transition['transition']['execution']
        envelope['proofs'] = [v.source_proof(envelope['request'], binding) if x['role'] == 'source_cuts' else x for x in envelope['proofs']]
        envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]; base.auth.x.seal_decision(envelope)
        return dict(kind='continue', transition=transition, read=read, binding=binding)

    def construction(self, model=None):
        m = model or self.m
        return copy.deepcopy(dict(m._bootstrap, history=m.history()))

    def resolve(self, model=None, cut=None):
        return v.resolve(self.construction(model), cut or self.ready.model.prepare()['cut'], v.contract_inputs())

    def refuse(self, event, code=None):
        before = self.m.snapshot()
        with self.assertRaises(v.ERRORS) as error: self.m.apply(event)
        if code: self.assertEqual(error.exception.code, code)
        self.assertTrue(v.a.s.same(self.m.snapshot(), before))

    def test_native_producer_commit_consumer(self):
        before = self.m.execution(); event = self.event(); calls = []
        read, consume, apply = v.c.WorkspaceModel.apply, v.a.n.Model._consume, v.e.Machine.apply
        def read_call(owner, env): calls.append('workspace:' + env['request']['operation']); return read(owner, env)
        def consume_call(owner, *args): calls.append('authorization'); return consume(owner, *args)
        def apply_call(owner, env): calls.append(env['request']['operation']); return apply(owner, env)
        with patch.object(v.c.WorkspaceModel, 'apply', read_call), patch.object(v.a.n.Model, '_consume', consume_call), patch.object(v.e.Machine, 'apply', apply_call):
            result = self.m.apply(event)
        self.assertEqual(calls, ['workspace:read', 'authorization', 'run.continue-wait'])
        after = self.m.execution(); self.assertEqual(result['native']['native']['path'], 'A')
        self.assertEqual(after['runs']['root']['phase'], 'running')
        self.assertEqual(after['runs']['child'], before['runs']['child']); self.assertEqual(after['workorder'], before['workorder'])
        self.assertEqual(after['wait_uses'], {before['runs']['root']['wait']['origin']: event['transition']['transition']['execution']['request']['idempotency']})
        resolved = self.resolve(); self.assertEqual(resolved['mapping'], result['mapping'])
        self.assertEqual(resolved['mapping']['successor'], after['current']['run:root'])
        self.assertEqual(resolved['mapping']['witness']['workspace'], self.fork['envelope']['request']['expected'] or self.model._fork['result']['head'])
        self.assertFalse(any(resolved['grants'].values())); self.assertIsNone(resolved['source_bundle'])
        self.assertEqual(set(resolved['unknown_source_dimensions']), set(v.UNKNOWN))

    def test_missing_fork_rejects(self):
        with self.assertRaises(v.ERRORS) as error: self.empty.prepare(self.f.event(), self.read)
        self.assertEqual(error.exception.code, 'binding-produced-workspace-required')
        with self.assertRaises(v.ERRORS): self.resolve(self.empty)

    def test_proof_substitution_rejects(self):
        event = self.event(); envelope = event['transition']['transition']['execution']
        envelope['proofs'] = [base.auth.x.oracle(envelope['request'])['proofs'][i] if x['role'] == 'source_cuts' else x for i, x in enumerate(envelope['proofs'])]
        envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]; base.auth.x.seal_decision(envelope)
        self.refuse(event, 'binding-source-proof')

    def test_witness_and_original_cut_cannot_rebind(self):
        event = self.event(); event['binding']['workspace_cut']['digest'] = 'sha256:' + '0'*64
        self.refuse(event, 'binding-witness')
        event = self.event(); event['transition']['transition']['execution']['request']['data']['cuts'][0]['id'] += '-other'
        self.refuse(event, 'binding-original-result-cut')

    def test_seed_head_cannot_replace_produced_head(self):
        b = copy.deepcopy(self.read_builder); b.request.update(source=b.ref('workspace', 'b'), target_id='b', expected=b.ref('workspace','b'))
        with self.assertRaises(v.ERRORS) as error: self.m.prepare(self.f.event(), b.envelope())
        self.assertEqual(error.exception.code, 'binding-produced-head')

    def test_actor_and_purpose_are_exact(self):
        for field, value in [('actor', ws.ext('actor', 'other')), ('purpose','other')]:
            b = copy.deepcopy(self.read_builder); b.request[field] = value
            with self.assertRaises(v.ERRORS) as error: self.m.prepare(self.f.event(), b.envelope())
            self.assertEqual(error.exception.code, 'binding-workspace-actor-purpose')

    def test_full_lineage_including_principal_is_exact(self):
        for field in ('business', 'client', 'tenant', 'principal'):
            b = copy.deepcopy(self.read_builder); b.request['target_lineage'][field] = 'other'
            with self.assertRaises(v.ERRORS) as error: self.m.prepare(self.f.event(), b.envelope())
            self.assertEqual(error.exception.code, 'binding-workspace-lineage')

    def test_workspace_source_content_rebind_rejects(self):
        b = copy.deepcopy(self.read_builder)
        b.edit('source', 's2', lambda x: x['units'][0].update(text='different'))
        with self.assertRaises(v.ERRORS): self.m.prepare(self.f.event(), b.envelope())

    def test_workspace_current_and_closure_are_checked(self):
        read = copy.deepcopy(self.read); read['database']['records'] = [x for x in read['database']['records'] if x['ref']['kind'] != 'source']
        with self.assertRaises(v.ERRORS): self.m.prepare(self.f.event(), read)
        denied = copy.deepcopy(self.read)
        # Complete read databases also retain earlier fork predicates. Refuse
        # the exact current read proof, not the first historical role match.
        ref = denied['proofs'][-1]
        row = next(x for x in denied['database']['records'] if x['ref'] == ref)
        self.assertEqual(row['payload']['role'], 'authorization')
        self.assertEqual(row['payload']['request_digest'], v.c.digest(denied['request']))
        replacement = v.c.record('predicate', ref['id'], dict(row['payload'], outcome='refuse'), ref['revision'])
        denied['database']['records'] = [replacement if x['ref'] == ref else x for x in denied['database']['records']]
        denied['database']['current'] = ws.replace(denied['database']['current'], ref, replacement['ref'])
        denied['proofs'] = ws.replace(denied['proofs'], ref, replacement['ref'])
        self.assertEqual(next(x['payload']['outcome'] for x in denied['database']['records']
                              if x['ref'] == denied['proofs'][-1]), 'refuse')
        with self.assertRaises(v.ERRORS) as error: self.m.prepare(self.f.event(), denied)
        self.assertEqual(error.exception.code, 'predicate-refuse')
        self.m._workspace._heads['fork']['revision'] = '99'
        with self.assertRaises(v.ERRORS) as error: self.m.prepare(self.f.event(), self.read)
        self.assertEqual(error.exception.code, 'binding-state-integrity')

    def test_original_b_is_retained_without_mapping(self):
        event = self.event(transition=self.f.event({'capability':'unresolved'})); result = self.m.apply(event)
        self.assertEqual(result['native']['native']['path'], 'B'); self.assertIsNone(result['mapping'])
        self.assertEqual(self.m.execution()['runs']['root']['phase'], 'waiting')
        self.assertEqual(len(self.m.history()), 2)
        with self.assertRaises(v.ERRORS) as error: self.resolve()
        self.assertEqual(error.exception.code, 'binding-unresolved')
        self.assertTrue(v.a.s.same(v.Model(**self.construction()).snapshot(), self.m.snapshot()))

    def test_historical_replay_cannot_create_new_mapping(self):
        event = self.event(); self.m.apply(event); before = self.m.snapshot()
        result = self.m.apply(event)
        self.assertTrue(result['historical_replay']); self.assertIsNone(result['mapping'])
        self.assertFalse(any(result['grants'].values())); self.assertTrue(v.a.s.same(before, self.m.snapshot()))
        event['binding']['purpose'] = 'changed'; self.refuse(event, 'binding-payload-conflict')

    def test_before_and_after_commit_crashes(self):
        event = self.event(); before = self.m.snapshot()
        with self.assertRaises(v.a.s.SimulatedCrash) as error: self.m.apply(event, 'before_commit')
        self.assertFalse(error.exception.committed); self.assertTrue(v.a.s.same(before, self.m.snapshot()))
        with self.assertRaises(v.a.s.SimulatedCrash) as error: self.m.apply(event, 'after_commit')
        self.assertTrue(error.exception.committed); self.assertTrue(self.resolve()['historical_provenance'])
        self.assertTrue(self.m.apply(event)['historical_replay'])

    def test_complete_recovery_and_history_damage(self):
        self.m.apply(self.event()); data = self.construction()
        self.assertTrue(v.a.s.same(v.Model(**data).snapshot(), self.m.snapshot()))
        for history in [data['history'][1:], list(reversed(data['history'])), data['history'] + [data['history'][-1]]]:
            bad = copy.deepcopy(data); bad['history'] = history
            with self.assertRaises(v.ERRORS): v.resolve(bad, self.ready.model.prepare()['cut'], v.contract_inputs())

    def test_old_committed_parent_cannot_be_backfilled(self):
        self.f.model.apply(self.f.event())
        with self.assertRaises(v.ERRORS) as error: v.Model(parent(self.f), self.seed, v.contract_inputs())
        self.assertEqual(error.exception.code, 'binding-new-continuation-only')

    def test_prepared_or_unknown_cut_is_not_a_mapping(self):
        event = self.event()
        with self.assertRaises(v.ERRORS): self.resolve()
        self.m.apply(event); cut = copy.deepcopy(event['binding']['result_cut']); cut['digest'] = 'sha256:' + '0'*64
        with self.assertRaises(v.ERRORS): self.resolve(cut=cut)

    def test_input_output_and_snapshot_isolation(self):
        event = self.event(); result = self.m.apply(event); expected = self.m.snapshot()
        event['binding']['purpose'] = 'changed'; result['mapping']['witness']['purpose'] = 'changed'
        snap = self.m.snapshot(); snap['workspace']['_replays'].clear()
        resolved = self.resolve(); resolved['mapping']['witness']['purpose'] = 'changed'; resolved['grants']['platform_gate'] = True
        self.assertTrue(v.a.s.same(expected, self.m.snapshot())); self.assertFalse(any(self.resolve()['grants'].values()))

    def test_workspace_caches_and_private_parent_integrity(self):
        self.m._workspace._bindings.clear()
        with self.assertRaises(v.ERRORS): self.m.history()
        self.m = v.clone(self.model); self.m._parent._claims.clear()
        with self.assertRaises(v.ERRORS): self.m.execution()

    def test_event_bounds_and_non_json_are_atomic(self):
        event = self.event(); event['binding']['extra'] = 'x'*(v.p.MAX_STRING + 1)
        self.refuse(event, 'composite-string-limit')
        event = self.event(); event['binding']['extra'] = lambda: None
        self.refuse(event, 'composite-json-type')
        event = self.event(); event['binding']['extra'] = [event['binding']]
        self.refuse(event, 'composite-cycle')

    def test_contract_inputs_and_unknown_fields_reject(self):
        inputs = v.contract_inputs(); inputs['revision'] += '-other'
        with self.assertRaises(v.ERRORS): v.Model(parent(self.f), self.seed, inputs)
        data = self.construction(); data['checker'] = None
        with self.assertRaises(v.ERRORS): v.resolve(data, self.ready.model.prepare()['cut'], v.contract_inputs())

    def test_second_fork_and_workspace_read_replay_reject(self):
        event = copy.deepcopy(self.fork); event['envelope']['request']['idempotency'] += '-other'
        self.refuse(event, 'binding-single-fork')
        self.m.apply(self.event())
        self.assertIn('ct92-fresh-read', self.m._workspace._replays)
        # Reusing a prior read cannot support a new continuation; no hidden owner replay.
        with self.assertRaises(v.ERRORS) as error: self.m._workspace_request(self.read, 'read')
        self.assertEqual(error.exception.code, 'binding-fresh-workspace-event')

    def test_late_adverse_source_stops_new_binding_and_is_retained(self):
        prepared = self.event(); self.f.model = self.m._parent
        observed = dict(kind='parent', envelope=self.f.observe(conflict=True))
        self.m.apply(observed); before = self.m.snapshot()
        with self.assertRaises(v.ERRORS): self.m.apply(prepared)
        self.assertTrue(v.a.s.same(self.m.snapshot(), before))
        recovered = v.Model(**self.construction())
        self.assertTrue(v.a.s.same(recovered.snapshot(), before))
        self.assertEqual(self.m.history()[-1], observed)
        self.assertEqual(self.m.execution()['runs']['root']['phase'], 'waiting')

    def test_historical_mapping_survives_late_adverse_knowledge_without_rights(self):
        self.m.apply(self.event()); expected = self.resolve()['mapping']; self.f.model = self.m._parent
        observed = dict(kind='parent', envelope=self.f.observe(conflict=True)); self.m.apply(observed)
        result = self.resolve()
        self.assertEqual(result['mapping'], expected); self.assertFalse(any(result['grants'].values()))
        self.assertEqual(self.m.history()[-1], observed)
