"""One issued Context and one governed Workspace head support one parent successor."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_joint_binding as v
import fixtures as f


class JointBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The expensive, genuinely issued/forked baseline is made only once.
        cls.cached = f.fixture()

    def case(self):
        return f.fork(self.cached)

    def rejected(self, model, event, code=None):
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            model.apply(event)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    def positive(self, case, identity='ct96-positive'):
        event = f.event(case, identity=identity)
        result = case['model'].apply(event)
        self.assertFalse(result['historical_replay'])
        self.assertTrue(result['context_result']['fixture_context_consumable'])
        self.assertEqual(result['native']['native']['path'], 'A')
        self.assertTrue(result['native']['native']['fixture_execution_applied'])
        self.assertIsNotNone(result['mapping'])
        self.assertFalse(any(result['grants'].values()))
        return event, result

    def test_real_joint_commit_recovery_and_native_calls(self):
        case = self.case(); model = case['model']
        event = f.event(case, identity='ct96-native-calls'); before = model.execution()
        calls = []
        read, safety, interpretation, context = (v.x.k.g.Model.check_read,
            v.x.k.s.Model.apply, v.x.k.i.Model.apply, v.x.k.g.v.c.validate)
        workspace, authorize, execute = v.z.WorkspaceModel.apply, v.a.n.Model._consume, v.e.Machine.apply
        def read_call(owner, raw): calls.append('ct59'); return read(owner, raw)
        def safety_call(owner, raw): calls.append('ct26'); return safety(owner, raw)
        def interpretation_call(owner, raw): calls.append('ct27'); return interpretation(owner, raw)
        def context_call(raw, schemas=None): calls.append('ct07-context'); return context(raw, schemas)
        def workspace_call(owner, raw): calls.append('ct07-' + raw['request']['operation']); return workspace(owner, raw)
        def authorize_call(owner, *args): calls.append('ct58'); return authorize(owner, *args)
        def execute_call(owner, raw): calls.append('ct06'); return execute(owner, raw)
        with patch.object(v.x.k.g.Model, 'check_read', read_call), \
             patch.object(v.x.k.s.Model, 'apply', safety_call), \
             patch.object(v.x.k.i.Model, 'apply', interpretation_call), \
             patch.object(v.x.k.g.v.c, 'validate', context_call), \
             patch.object(v.z.WorkspaceModel, 'apply', workspace_call), \
             patch.object(v.a.n.Model, '_consume', authorize_call), \
             patch.object(v.e.Machine, 'apply', execute_call):
            result = model.apply(event)
        self.assertTrue({'ct59', 'ct26', 'ct27', 'ct07-context', 'ct07-read', 'ct58', 'ct06'} <= set(calls))
        self.assertEqual(calls.count('ct07-read'), 1)
        self.assertEqual(calls.count('ct06'), 1)
        self.assertLess(calls.index('ct07-read'), calls.index('ct06'))
        self.assertEqual(result['native']['native']['path'], 'A')
        self.assertEqual(len(result['native']['native']['successors']), 1)
        self.assertIsNotNone(result['mapping'])
        after = model.execution(); binding = result['mapping']['witness']
        self.assertEqual(after['runs']['root']['phase'], 'running')
        self.assertEqual((after['runs']['child'], after['workorder']),
                         (before['runs']['child'], before['workorder']))
        self.assertEqual(result['mapping']['successor'], after['current']['run:root'])
        row = next(row for row in after['history'] if row['ref'] == result['mapping']['successor'])
        self.assertEqual(row['payload']['predecessor'], binding['context']['parent'])
        self.assertEqual(row['payload']['decision'], result['mapping']['decision'])
        self.assertEqual(row['payload']['fact']['cuts'], [binding['context']['result_cut']])
        self.assertEqual(row['payload']['inputs'], event['transition']['transition']['execution']['decision']['inputs'])
        self.assertEqual(row['payload']['inputs'].count(result['mapping']['proof']), 1)
        self.assertEqual(v.Model(**f.construction(case)).snapshot(), model.snapshot())
        resolved = v.resolve(f.construction(case), binding['context']['result_cut'], v.contract_inputs())
        self.assertEqual(resolved['mapping'], result['mapping'])
        self.assertTrue(resolved['historical_provenance'])
        self.assertTrue(resolved['unknown_execution_attempt_assignment'])
        self.assertFalse(resolved['original_cut_namespace_compatible'])
        self.assertFalse(any(resolved['grants'].values()))
        self.assertEqual(len(model._parts()), 35)
        self.assertLessEqual(sum(v.p.bounded(part, v.MAX_STATE, owned=True)
                                 for part in model._parts()), v.MAX_STATE)

    def test_complete_context_workspace_commitments_and_causality(self):
        case = self.case(); model = case['model']; event, result = self.positive(case)
        binding = result['mapping']['witness']; context = binding['context']; workspace = binding['workspace']
        source = case['context']['source']
        history = copy.deepcopy(case['context']['history']) + [copy.deepcopy(event['consume'])]
        raw = dict(producer=source['producer'], governance=source['consumer']['governance'],
                   safety=source['consumer']['safety'], inputs=source['inputs'],
                   initial_history=source['history'], assembly=case['context']['assembly'],
                   history=history, contract=v.x.contract_inputs())
        cuts = {name: v.p.journal_digest(value) for name, value in raw.items()}
        self.assertEqual(set(cuts), {'producer', 'governance', 'safety', 'inputs',
                                     'initial_history', 'assembly', 'history', 'contract'})
        self.assertEqual(context['source_basis'], dict(components=cuts,
            root=v.c.digest(['ct95.context-basis.v1', cuts])))
        self.assertEqual(context['consume'], v.p.journal_digest(event['consume']))
        self.assertEqual(context['consumption'], v.p.journal_digest(result['context_result']))
        issued = model._context.snapshot()['issued']
        self.assertEqual(context['context'], issued['current'])
        self.assertEqual(context['context_issuance'], issued['issuance']['ref'])
        self.assertEqual((context['history'], context['history_issuance']),
                         (issued['issuance']['payload']['history'],
                          issued['issuance']['payload']['history_issuance']))
        self.assertEqual(context['attempt'], case['context']['assembly']['attempt'])
        self.assertEqual(context['version'], v.v.VERSION)
        self.assertEqual(context['inputs'], v.v.contract_inputs())
        self.assertEqual(workspace['version'], v.w.VERSION)
        self.assertEqual(workspace['seed'], v.p.journal_digest(case['workspace']))
        self.assertEqual(workspace['fork'], v.p.journal_digest(dict(
            envelope=case['fork_event']['envelope'], result=case['model']._fork['result'])))
        self.assertEqual(workspace['read'], v.p.journal_digest(event['read']))
        self.assertEqual(workspace['workspace'], case['model']._fork['result']['head'])
        self.assertEqual(workspace['workspace_cut'], event['read']['request']['result_cut'])
        self.assertEqual((workspace['parent'], workspace['request'], workspace['result_cut'], workspace['result_witness']),
                         (context['parent'], context['request'], context['result_cut'], context['result_witness']))
        cfg = case['parent']['source']['config']; parent = model.execution()['runs'][cfg['parent']]
        self.assertEqual(context['lineage'], dict(zip(('business', 'client', 'tenant', 'principal'), parent['lineage'])))
        self.assertEqual(workspace['lineage'], context['lineage'])
        self.assertEqual(context['actor'], v.x.k.g.project_ref('actor', cfg['actor']))
        self.assertEqual(workspace['actor'], v.w.actor_reference(cfg['actor']))
        self.assertEqual(workspace['purpose'], context['purpose'])
        request = event['transition']['transition']['execution']['request']
        self.assertEqual(context['request'], v.e.digest(request))
        self.assertEqual(binding['version'], v.VERSION)
        self.assertEqual(binding['inputs'], v.contract_inputs())
        self.assertTrue(binding['qualified'])
        self.assertEqual(result['mapping']['proof'], v.source_proof(request, binding)['ref'])

    def test_either_single_source_proof_rejects(self):
        for source in ('context', 'workspace'):
            with self.subTest(source=source):
                case = self.case(); event = f.event(case)
                envelope = event['transition']['transition']['execution']; request = envelope['request']
                single = (v.v.source_proof(request, event['binding']['context']) if source == 'context'
                          else v.w.source_proof(request, event['binding']['workspace']))
                envelope['proofs'] = [single if row['role'] == 'source_cuts' else row
                                      for row in envelope['proofs']]
                envelope['decision']['inputs'] = [row['ref'] for row in envelope['proofs']]
                f.parent.auth.x.seal_decision(envelope)
                self.rejected(case['model'], event, 'joint-source-proof')

    def test_missing_owners_and_old_parent_reject(self):
        case = self.case(); event = f.event(case)
        self.assertEqual(case['empty'].history(), [])
        with self.assertRaises(v.ERRORS) as caught:
            case['empty'].prepare(event['transition'], event['consume'], event['read'])
        self.assertEqual(caught.exception.code, 'joint-produced-workspace-required')
        with self.assertRaises(v.ERRORS):
            v.resolve(f.construction(case, case['empty']), event['binding']['context']['result_cut'], v.contract_inputs())
        unissued = copy.deepcopy(case['context'])
        unissued['history'] = [row for row in unissued['history'] if row['kind'] != 'issue']
        with self.assertRaises(v.ERRORS):
            v.Model(unissued, case['parent'], case['workspace'], v.contract_inputs())
        old = self.case(); old['model']._parent.apply(old['native'].event())
        parent = copy.deepcopy(old['parent']); parent['history'] = old['model']._parent.history()
        with self.assertRaises(v.ERRORS) as caught:
            v.Model(old['context'], parent, old['workspace'], v.contract_inputs())
        self.assertEqual(caught.exception.code, 'new-parent-continuation-only')

    def test_identity_lineage_purpose_witness_cut_and_attempt_substitutions(self):
        for field in ('actor', 'purpose', 'business', 'client', 'tenant', 'principal',
                      'parent-witness', 'cut', 'whole-request', 'binding'):
            with self.subTest(field=field):
                case = self.case(); event = f.event(case); changed = copy.deepcopy(event)
                if field == 'actor':
                    changed['read']['request']['actor'] = f.ws.ext('actor', 'foreign')
                elif field == 'purpose':
                    changed['read']['request'][field] = 'foreign'
                elif field in ('business', 'client', 'tenant', 'principal'):
                    changed['read']['request']['target_lineage'][field] = 'foreign'
                elif field == 'parent-witness':
                    changed['transition']['witness']['child']['digest'] = 'sha256:' + '0' * 64
                elif field == 'cut':
                    changed['transition']['transition']['execution']['request']['data']['cuts'] = []
                elif field == 'whole-request':
                    changed['transition']['transition']['execution']['request']['idempotency'] += '-foreign'
                else:
                    changed['binding']['context']['parent']['digest'] = 'sha256:' + '0' * 64
                self.rejected(case['model'], changed)
        for field in ('scope', 'actor', 'attempt'):
            with self.subTest(bootstrap=field):
                case = self.case(); data = f.construction(case)
                if field in ('scope', 'actor'):
                    data['context']['source']['inputs'][field] = {}
                else:
                    data['context']['assembly']['attempt']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS): v.Model(**data)

    def test_context_negative_knowledge_skips_workspace_and_parent(self):
        for profile in ('unknown', 'denied', 'expired', 'stale', 'ct07-refuse'):
            with self.subTest(profile=profile):
                case = self.case(); model = case['model']; builder = case['builder']
                old = f.context.fresh_consume(builder, model._context, 'ct96-old')
                if profile == 'unknown':
                    builder.governance.owner.profile = builder.governance.advance(
                        builder.governance.owner.profile, retention='unknown')
                elif profile == 'denied':
                    builder.safety.policy = builder.safety.advance(builder.safety.policy, effect='deny')
                elif profile == 'expired':
                    builder.governance.owner.now = builder.governance.now = builder.safety.now = 100
                f.observe(case)
                if profile == 'ct07-refuse':
                    old['context'] = f.context.base.refuse_selected(old['context'], v.x.k.g.v.c,
                                                                    'authorization')
                consume = dict(kind='consume', event=old) if profile in ('stale', 'ct07-refuse') else None
                event = f.event(case, identity='ct96-' + profile, consume=consume)
                before_parent = model.execution(); before_workspace = copy.deepcopy(model.snapshot()['workspace'])
                before_context = len(model._context.history())
                with patch.object(v.z.WorkspaceModel, 'apply', side_effect=AssertionError('workspace called')), \
                     patch.object(v.a.Model, 'apply', side_effect=AssertionError('parent called')):
                    result = model.apply(event)
                self.assertFalse(result['context_result']['fixture_context_consumable'])
                self.assertFalse(event['binding']['qualified'])
                self.assertIsNone(event['binding']['workspace'])
                self.assertIsNone(result['native'])
                self.assertIsNone(result['mapping'])
                self.assertEqual(model.execution(), before_parent)
                self.assertEqual(model.snapshot()['workspace'], before_workspace)
                self.assertEqual(len(model._context.history()), before_context + 1)
                self.assertEqual(model._context.history()[-1], event['consume'])
                self.assertFalse(any(result['grants'].values()))
                if profile == 'unknown':
                    self.assertEqual(v.Model(**f.construction(case)).snapshot(), model.snapshot())

    def test_workspace_current_refusal_stale_and_replayed_read_rollback(self):
        for profile in ('wrong-head', 'refuse', 'missing-source', 'source-rebind'):
            with self.subTest(profile=profile):
                case = self.case(); model = case['model']; event = f.event(case)
                read = event['read']
                if profile == 'wrong-head':
                    seed_head = case['fork_event']['envelope']['request']['source']
                    read['request'].update(source=seed_head, expected=seed_head, target_id=seed_head['id'])
                elif profile == 'missing-source':
                    read['database']['records'] = [row for row in read['database']['records']
                                                   if row['ref']['kind'] != 'source']
                elif profile == 'source-rebind':
                    builder = copy.deepcopy(case['read_builder'])
                    builder.edit('source', 's2', lambda row: row['units'][0].update(text='different'))
                    event['read'] = builder.envelope()
                else:
                    ref = read['proofs'][-1]
                    row = next(row for row in read['database']['records'] if row['ref'] == ref)
                    self.assertEqual(row['payload']['role'], 'authorization')
                    self.assertEqual(row['payload']['request_digest'], v.z.digest(read['request']))
                    replacement = v.z.record('predicate', ref['id'],
                                             dict(row['payload'], outcome='refuse'), ref['revision'])
                    read['database']['records'] = [replacement if row['ref'] == ref else row
                                                   for row in read['database']['records']]
                    read['database']['current'] = f.ws.replace(read['database']['current'], ref, replacement['ref'])
                    read['proofs'] = f.ws.replace(read['proofs'], ref, replacement['ref'])
                self.rejected(model, event)
        case = self.case(); model = case['model']
        transition = case['native'].event({'capability': 'unresolved'})
        first = f.event(case, identity='ct96-first-b', transition=transition)
        result = model.apply(first)
        self.assertEqual(result['native']['native']['path'], 'B')
        self.assertIsNone(result['mapping'])
        next_consume = dict(kind='consume', event=f.context.fresh_consume(
            case['builder'], model._context, 'ct96-second-consume'))
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            model.prepare(first['transition'], next_consume, first['read'])
        self.assertEqual(caught.exception.code, 'binding-fresh-workspace-event')
        self.assertEqual(model.snapshot(), before)

    def test_independent_parent_b_and_adverse_knowledge_remain_waiting(self):
        for mode in ('authorization', 'handling', 'capability'):
            with self.subTest(mode=mode):
                case = self.case(); model = case['model']
                transition = case['native'].event({'capability': 'unresolved'}) if mode == 'capability' else None
                event = f.event(case, transition=transition)
                envelope = event['transition']['transition']['execution']; before = model.execution()
                if mode == 'authorization':
                    event['transition']['transition']['decision'] = None
                elif mode == 'handling':
                    refusal = next(row for row in f.parent.auth.x.oracle(
                        envelope['request'], {'handling': 'unresolved'})['proofs'] if row['role'] == 'handling')
                    envelope['proofs'] = [refusal if row['role'] == 'handling' else row
                                          for row in envelope['proofs']]
                    envelope['decision']['inputs'] = [row['ref'] for row in envelope['proofs']]
                    f.parent.auth.x.seal_decision(envelope)
                result = model.apply(event)
                self.assertTrue(result['context_result']['fixture_context_consumable'])
                self.assertEqual(result['native']['native']['path'], 'B')
                self.assertIsNone(result['mapping'])
                self.assertEqual(model.execution()['current'], before['current'])
                self.assertEqual(model.execution()['wait_uses'], {})
                self.assertEqual(v.Model(**f.construction(case)).snapshot(), model.snapshot())
        case = self.case(); model = case['model']; event = f.event(case)
        adverse = dict(kind='parent', envelope=case['native'].observe(True))
        model.apply(adverse)
        self.rejected(model, event)
        self.assertEqual(model.history()[-1], adverse)

    def test_historical_replay_conflict_and_prepared_noncommit(self):
        case = self.case(); model = case['model']; event = f.event(case)
        before = model.snapshot(); prepared = model.prepare(event['transition'], event['consume'], event['read'])
        self.assertEqual(prepared, event['binding'])
        prepared['qualified'] = False
        self.assertEqual(model.snapshot(), before)
        result = model.apply(event); committed = model.snapshot()
        replay = model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertIsNone(replay['native'])
        self.assertIsNone(replay['context_result'])
        self.assertIsNone(replay['mapping'])
        self.assertFalse(any(replay['grants'].values()))
        self.assertEqual(model.snapshot(), committed)
        changed = copy.deepcopy(event); changed['binding']['version'] = 'foreign'
        self.rejected(model, changed, 'idempotency-conflict')
        self.assertEqual(len(model.snapshot()['mappings']), 1)
        second_fork = copy.deepcopy(case['fork_event'])
        second_fork['envelope']['request']['idempotency'] = 'ct96-another-fork'
        self.rejected(model, second_fork, 'joint-single-fork')

    def test_rebuild_resolve_and_falsified_history_reject(self):
        case = self.case(); model = case['model']; event = f.event(case)
        cut = event['binding']['context']['result_cut']
        with self.assertRaises(v.ERRORS):
            v.resolve(f.construction(case), cut, v.contract_inputs())
        result = model.apply(event)
        data = f.construction(case)
        self.assertEqual(v.Model(**data).snapshot(), model.snapshot())
        report = v.resolve(data, cut, v.contract_inputs())
        self.assertEqual(report['mapping'], result['mapping'])
        self.assertEqual(set(report['unknown_source_dimensions']), set(v.UNKNOWN))
        self.assertIsNone(report['source_bundle'])
        self.assertIsNone(report['projection'])
        for mode in ('missing-fork', 'reordered', 'duplicate', 'changed', 'bad-inputs'):
            with self.subTest(mode=mode):
                altered = copy.deepcopy(data)
                if mode == 'missing-fork': altered['history'] = altered['history'][1:]
                elif mode == 'reordered': altered['history'] = list(reversed(altered['history']))
                elif mode == 'duplicate': altered['history'].append(copy.deepcopy(altered['history'][-1]))
                elif mode == 'changed': altered['history'][-1]['binding']['version'] = 'foreign'
                else: altered['inputs']['revision'] += '-foreign'
                with self.assertRaises(v.ERRORS):
                    v.resolve(altered, cut, v.contract_inputs())

    def test_before_after_commit_crashes_keep_one_mapping(self):
        for point, committed in (('before_commit', False), ('after_commit', True)):
            with self.subTest(point=point):
                case = self.case(); model = case['model']; event = f.event(case)
                before = model.snapshot()
                with self.assertRaises(v.SimulatedCrash) as caught:
                    model.apply(event, fail_at=point)
                self.assertIs(caught.exception.committed, committed)
                if committed:
                    self.assertEqual(len(model.snapshot()['mappings']), 1)
                    self.assertTrue(model.apply(event)['historical_replay'])
                    self.assertEqual(v.Model(**f.construction(case)).snapshot(), model.snapshot())
                else:
                    self.assertEqual(model.snapshot(), before)
                    self.assertEqual(len(model.snapshot()['mappings']), 0)

    def test_alias_state_seal_json_and_expanded_bounds(self):
        case = self.case(); model = case['model']; event = f.event(case)
        before = model.snapshot(); inputs = f.construction(case)
        prepared = model.prepare(event['transition'], event['consume'], event['read'])
        prepared['context']['source_basis']['components'].clear()
        inputs['workspace']['records'].clear()
        model.history().clear(); model.snapshot().clear()
        self.assertEqual(model.snapshot(), before)
        fresh = f.event(case)
        for mode in ('object', 'cycle', 'deep', 'expanded', 'long-string'):
            with self.subTest(mode=mode):
                invalid = copy.deepcopy(fresh)
                if mode == 'object': invalid['extra'] = object()
                elif mode == 'cycle': invalid['extra'] = invalid
                elif mode == 'deep':
                    root = []; leaf = root
                    for _ in range(v.p.MAX_DEPTH + 2):
                        child = []; leaf.append(child); leaf = child
                    invalid['extra'] = root
                elif mode == 'expanded': invalid['extra'] = ['x' * 1024] * 3000
                else: invalid['extra'] = 'x' * (v.p.MAX_STRING + 1)
                self.rejected(model, invalid)
        damaged = v.clone(model); damaged._sealed[0] = None
        with self.assertRaises(v.ERRORS): damaged.snapshot()
        damaged = v.clone(model); damaged._workspace._bindings.clear()
        with self.assertRaises(v.ERRORS): damaged.snapshot()
