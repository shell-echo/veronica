"""Actual CT33 Lease and CT96 joint sources on one parent successor."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_resource_fencing as v
import fixtures as f


class ResourceFencingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cached = f.fixture()  # One genuinely issued/activated/forked baseline.

    def case(self):
        return f.fork(self.cached)

    def rejected(self, model, event, code=None):
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            model.apply(event)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    def positive(self, case):
        event = f.event(case)
        result = case['model'].apply(event)
        self.assertFalse(result['historical_replay'])
        self.assertEqual(result['native']['native']['native']['path'], 'A')
        self.assertIsNotNone(result['mapping'])
        self.assertFalse(any(result['grants'].values()))
        return event, result

    def test_real_anchored_resource_joint_commit_and_native_calls(self):
        case = self.case(); model = case['model']; event = f.event(case, identity='ct97-native')
        before = model.execution(); calls = []
        use, read = v.r.Model.check_use, v.j.x.k.g.Model.check_read
        safety, interpretation = v.j.x.k.s.Model.apply, v.j.x.k.i.Model.apply
        workspace, authority, execution = (v.j.z.WorkspaceModel.apply,
                                            v.j.a.n.Model._consume, v.e.Machine.apply)
        def use_call(owner, proof): calls.append('ct33'); return use(owner, proof)
        def read_call(owner, raw): calls.append('ct59'); return read(owner, raw)
        def safety_call(owner, raw): calls.append('ct26'); return safety(owner, raw)
        def interpretation_call(owner, raw): calls.append('ct27'); return interpretation(owner, raw)
        def workspace_call(owner, raw): calls.append('ct07-' + raw['request']['operation']); return workspace(owner, raw)
        def authority_call(owner, *args): calls.append('ct58'); return authority(owner, *args)
        def execution_call(owner, raw): calls.append('ct06'); return execution(owner, raw)
        with patch.object(v.r.Model, 'check_use', use_call), \
             patch.object(v.j.x.k.g.Model, 'check_read', read_call), \
             patch.object(v.j.x.k.s.Model, 'apply', safety_call), \
             patch.object(v.j.x.k.i.Model, 'apply', interpretation_call), \
             patch.object(v.j.z.WorkspaceModel, 'apply', workspace_call), \
             patch.object(v.j.a.n.Model, '_consume', authority_call), \
             patch.object(v.e.Machine, 'apply', execution_call):
            result = model.apply(event)
        self.assertTrue({'ct33', 'ct59', 'ct26', 'ct27', 'ct07-read', 'ct58', 'ct06'} <= set(calls))
        self.assertEqual(calls.count('ct07-read'), 1)
        self.assertEqual(calls.count('ct06'), 1)
        self.assertLess(calls.index('ct07-read'), calls.index('ct06'))
        self.assertEqual(result['native']['native']['native']['path'], 'A')
        self.assertEqual(len(result['native']['native']['native']['successors']), 1)
        mapping = result['mapping']; joint = mapping['joint']; after = model.execution()
        cfg = case['parent']['source']['config']; root = cfg['parent']
        self.assertEqual(mapping['successor'], joint['successor'])
        self.assertEqual(mapping['successor'], after['current']['run:' + root])
        self.assertEqual(after['runs'][root]['fencing'], model._anchor['ref'])
        self.assertEqual((after['runs']['child'], after['workorder']),
                         (before['runs']['child'], before['workorder']))
        row = next(x for x in after['history'] if x['ref'] == mapping['successor'])
        self.assertEqual(row['payload']['predecessor'], joint['witness']['context']['parent'])
        self.assertEqual(row['payload']['fact']['cuts'], [joint['witness']['context']['result_cut']])
        self.assertEqual(row['payload']['decision'], joint['decision'])
        self.assertEqual(row['payload']['inputs'], event['event']['transition']['transition']['execution']['decision']['inputs'])
        self.assertEqual(row['payload']['inputs'].count(mapping['proof']), 1)
        self.assertEqual(row['payload']['inputs'].count(joint['proof']), 1)
        self.assertNotIn('fencing', event['event']['transition']['transition']['execution']['request']['data'])
        self.assertEqual(len(model._parts()), 38)
        self.assertLessEqual(sum(v.p.bounded(x, v.j.MAX_STATE, owned=True) for x in model._parts()), v.j.MAX_STATE)

    def test_resource_intent_anchor_and_independent_proof_commitments(self):
        case = self.case(); model = case['model']; event = f.event(case)
        before = model.snapshot()
        prepared = model.prepare(event['event']['transition'], event['event']['consume'], event['event']['read'])
        self.assertEqual(prepared, dict(binding=event['event']['binding'], fencing=event['fencing']))
        self.assertEqual(model.snapshot(), before)
        resource = case['resource']; cfg = case['parent']['source']['config']
        use = v.intent(cfg['scope'], cfg['actor'], case['parent']['source']['source_config']['purpose'],
                       cfg['workorder'], cfg['parent'])
        self.assertEqual(resource['intent'], use)
        self.assertEqual(resource['config']['payload_digest'], v.e.digest(use))
        independent = v.r.Model(copy.deepcopy(resource['config']), copy.deepcopy(resource['history']))
        proof = independent.proof(); checked = independent.check_use(proof)
        cuts = dict(config=v.p.journal_digest(independent.config),
                    history=v.p.journal_digest(independent.history()))
        body = dict(version=v.VERSION, inputs=v.contract_inputs(), intent=use,
                    bootstrap=v.p.journal_digest(resource), source_basis=cuts,
                    proof=proof, consumption=v.p.journal_digest(checked))
        self.assertEqual(model._anchor['payload'], body)
        self.assertEqual(model._anchor['ref'], v.e.ref('fencing', 'ct97:' + v.p.journal_digest(body), '1', body))
        activation = next(x for x in case['parent']['source']['execution_history']
                          if x['request']['operation'] == 'run.activate' and x['request']['run'] == cfg['parent'])
        aq = activation['request']; self.assertEqual(aq['data']['fencing'], model._anchor['ref'])
        aw = dict(version=v.VERSION, phase='activation', inputs=v.contract_inputs(),
                  request=v.e.digest(aq), anchor=model._anchor['ref'], source=body)
        self.assertEqual([x for x in activation['proofs'] if x['role'] == 'fencing'], [v.fencing_proof(aq, aw)])
        q = event['event']['transition']['transition']['execution']['request']
        expected = dict(version=v.VERSION, phase='continuation', inputs=v.contract_inputs(),
                        request=v.e.digest(q), parent=model.execution()['current']['run:' + cfg['parent']],
                        ownership=model.execution()['runs'][cfg['parent']]['ownership'],
                        anchor=model._anchor['ref'], activation=model._activation['ref'], proof=proof,
                        source_basis=cuts, consumption=v.p.journal_digest(checked))
        self.assertEqual(event['fencing'], expected)
        self.assertEqual(event['event']['binding']['inputs'], v.j.contract_inputs())
        self.assertTrue(event['event']['binding']['qualified'])
        envelope = event['event']['transition']['transition']['execution']
        self.assertEqual([x for x in envelope['proofs'] if x['role'] == 'fencing'],
                         [v.fencing_proof(q, expected)])
        self.assertEqual([x for x in envelope['proofs'] if x['role'] == 'source_cuts'],
                         [v.j.source_proof(q, event['event']['binding'])])

    def test_old_prefix_and_activation_forgery_reject(self):
        baseline = f.construction(self.case())
        for mode in ('old-fence', 'old-proof', 'missing-prefix', 'foreign-intent'):
            with self.subTest(mode=mode):
                data = copy.deepcopy(baseline); rows = data['parent']['source']['execution_history']
                cfg = data['parent']['source']['config']
                activation = next(x for x in rows if x['request']['operation'] == 'run.activate'
                                  and x['request']['run'] == cfg['parent'])
                if mode == 'old-fence': activation['request']['data']['fencing']['id'] = 'old-prefix-fence'
                elif mode == 'old-proof':
                    original = f.joint.parent.child.base.ef.oracle(activation['request'])
                    old = next(x for x in original['proofs'] if x['role'] == 'fencing')
                    activation['proofs'] = [old if x['role'] == 'fencing' else x for x in activation['proofs']]
                    activation['decision']['inputs'] = [x['ref'] for x in activation['proofs']]
                    f.joint.parent.child.base.ef.seal_decision(activation)
                elif mode == 'missing-prefix': data['resource']['history'] = data['resource']['history'][:1]
                else: data['resource']['intent']['run'] = 'other-run'
                with self.assertRaises(v.ERRORS): v.Model(**data)
        case = self.case(); cut = case['model']._parent.prepare()['cut']
        with self.assertRaises(v.ERRORS): v.resolve(f.construction(case), cut, v.contract_inputs())

    def test_current_resource_successor_blocks_old_fence(self):
        for operation in ('renew', 'revoke'):
            with self.subTest(operation=operation):
                case = self.case(); model = case['model']; old = model._anchor['payload']['proof']
                prepared = f.event(case, identity='ct97-before-' + operation)
                command = f.resource_event(case, operation); result = model.apply(command)
                self.assertFalse(result['historical_replay'])
                self.assertIsNone(result['mapping'])
                self.assertEqual(model.history()[-1], command)
                self.assertNotEqual(model._resource.proof(), old)
                with self.assertRaises(v.r.Rejection): model._resource.check_use(old)
                self.rejected(model, prepared)
                with self.assertRaises(v.ERRORS):
                    model.prepare(prepared['event']['transition'], prepared['event']['consume'],
                                  prepared['event']['read'])
                self.assertEqual(model.execution()['runs']['root']['phase'], 'waiting')
                self.assertEqual(model._fence_mappings, {})

    def test_fencing_joint_proofs_requests_and_identity_are_independent(self):
        case = self.case(); template = f.event(case)
        for mode in ('fencing-witness', 'fencing-proof', 'joint-proof', 'request', 'joint-witness', 'foreign-anchor'):
            with self.subTest(mode=mode):
                event = copy.deepcopy(template)
                envelope = event['event']['transition']['transition']['execution']
                if mode == 'fencing-witness': event['fencing']['source_basis']['history'] = 'sha256:' + '0' * 64
                elif mode in ('fencing-proof', 'joint-proof'):
                    role = 'fencing' if mode == 'fencing-proof' else 'source_cuts'
                    original = f.joint.parent.child.base.ef.oracle(envelope['request'])
                    false = next(x for x in original['proofs'] if x['role'] == role)
                    envelope['proofs'] = [false if x['role'] == role else x for x in envelope['proofs']]
                    envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]
                    f.joint.parent.child.base.ef.seal_decision(envelope)
                elif mode == 'request': envelope['request']['idempotency'] += '-foreign'
                elif mode == 'joint-witness': event['event']['binding']['context']['request'] = 'sha256:' + '0' * 64
                else: event['fencing']['anchor']['id'] = 'foreign'
                self.rejected(case['model'], event)
        for mode in ('scope', 'actor', 'purpose', 'subject', 'payload'):
            with self.subTest(bootstrap=mode):
                data = f.construction(case); cfg = data['resource']['config']
                if mode == 'scope': cfg['scope'] = {}
                elif mode == 'actor': cfg['actor'] = {}
                elif mode == 'purpose': cfg['purpose'] = 'foreign'
                elif mode == 'subject': cfg['subject']['kind'] = 'worker'
                else: cfg['payload_digest'] = 'sha256:' + '0' * 64
                with self.assertRaises(v.ERRORS): v.Model(**data)

    def test_parent_b_and_context_negative_never_create_mapping(self):
        case = self.case(); model = case['model']
        event = f.event(case, identity='ct97-b', transition=case['native'].event({'capability': 'unresolved'}))
        before = model.execution(); result = model.apply(event)
        self.assertEqual(result['native']['native']['native']['path'], 'B')
        self.assertIsNone(result['mapping'])
        self.assertEqual(model.execution()['current'], before['current'])
        self.assertEqual(model._fence_mappings, {})
        self.assertEqual(model.history()[-1], event)
        case = self.case(); model = case['model']; event = f.event(case, identity='ct97-bp03-b')
        event['event']['transition']['transition']['decision'] = None
        before = model.execution(); result = model.apply(event)
        self.assertEqual(result['native']['native']['native']['path'], 'B')
        self.assertIsNone(result['mapping'])
        self.assertEqual(model.execution()['current'], before['current'])
        self.assertEqual(model.execution()['wait_uses'], {})
        self.assertEqual(model._fence_mappings, {})
        for profile in ('unknown', 'denied', 'expired', 'stale'):
            with self.subTest(profile=profile):
                case = self.case(); model = case['model']; builder = case['builder']
                old = f.joint.context.fresh_consume(builder, model._context, 'ct97-old')
                if profile == 'unknown':
                    builder.governance.owner.profile = builder.governance.advance(
                        builder.governance.owner.profile, retention='unknown')
                elif profile == 'denied':
                    builder.safety.policy = builder.safety.advance(builder.safety.policy, effect='deny')
                elif profile == 'expired':
                    builder.governance.owner.now = builder.governance.now = builder.safety.now = 100
                f.observe(case)
                consume = dict(kind='consume', event=old) if profile == 'stale' else None
                event = f.event(case, identity='ct97-' + profile, consume=consume)
                prior_parent = model.execution(); prior_resource = model._resource._view()
                with patch.object(v.j.z.WorkspaceModel, 'apply', side_effect=AssertionError('workspace called')), \
                     patch.object(v.j.a.Model, 'apply', side_effect=AssertionError('parent called')):
                    result = model.apply(event)
                self.assertIsNone(result['native']['native'])
                self.assertIsNone(result['mapping'])
                self.assertFalse(event['event']['binding']['qualified'])
                self.assertEqual(model.execution(), prior_parent)
                self.assertEqual(model._resource._view(), prior_resource)
                self.assertEqual(model._context.history()[-1], event['event']['consume'])
                self.assertEqual(model._fence_mappings, {})
                self.assertFalse(any(result['grants'].values()))

    def test_resource_denial_cas_time_replay_and_conflict(self):
        case = self.case(); model = case['model']
        self.rejected(model, f.resource_event(case, 'renew', allowed=False), 'authorization-denied')
        self.rejected(model, f.resource_event(case, 'renew', expected=None))
        prior = model._resource.proof()
        evidence = case['resource_builder'].time(wall=1000, monotonic=8, event='clock-jump', uncertainty=50)
        observation = f.resource_event(case, 'observe-time', evidence=evidence, allowed=False)
        result = model.apply(observation)
        self.assertIsNone(result['mapping'])
        self.assertEqual(model._resource.proof(), prior)
        self.assertTrue(model._resource.check_use(prior)['lease_use_conformant'])
        self.assertEqual(model.history()[-1], observation)
        committed = model.snapshot(); replay = model.apply(observation)
        self.assertTrue(replay['historical_replay'])
        self.assertIsNone(replay['native'])
        self.assertIsNone(replay['mapping'])
        self.assertFalse(any(replay['grants'].values()))
        self.assertEqual(model.snapshot(), committed)
        conflict = copy.deepcopy(observation); conflict['envelope']['request']['reason'] = 'different'
        self.rejected(model, conflict, 'outer-idempotency-conflict')
        self.assertEqual(v.Model(**f.construction(case)).snapshot(), model.snapshot())

    def test_complete_replay_resolve_and_corrupt_history_reject(self):
        case = self.case(); model = case['model']; event, result = self.positive(case)
        data = f.construction(case); cut = result['mapping']['joint']['witness']['context']['result_cut']
        self.assertEqual(v.Model(**data).snapshot(), model.snapshot())
        resolved = v.resolve(data, cut, v.contract_inputs())
        self.assertEqual(resolved['mapping'], result['mapping'])
        self.assertTrue(resolved['historical_provenance'])
        self.assertTrue(resolved['unknown_lease_collection'])
        self.assertTrue(resolved['unknown_execution_attempt_assignment'])
        self.assertFalse(resolved['worker_execution_owner_equivalence'])
        self.assertFalse(resolved['original_cut_namespace_compatible'])
        self.assertIsNone(resolved['source_bundle'])
        self.assertIsNone(resolved['projection'])
        self.assertFalse(any(resolved['grants'].values()))
        for mode in ('missing-fork', 'reordered', 'duplicate', 'changed-witness', 'changed-resource', 'bad-inputs'):
            with self.subTest(mode=mode):
                altered = copy.deepcopy(data)
                if mode == 'missing-fork': altered['history'] = altered['history'][1:]
                elif mode == 'reordered': altered['history'].reverse()
                elif mode == 'duplicate': altered['history'].append(copy.deepcopy(altered['history'][-1]))
                elif mode == 'changed-witness': altered['history'][-1]['fencing']['version'] = 'foreign'
                elif mode == 'changed-resource': altered['resource']['history'][-1]['request']['reason'] = 'foreign'
                else: altered['inputs']['revision'] += '-foreign'
                with self.assertRaises(v.ERRORS): v.resolve(altered, cut, v.contract_inputs())
        replay = model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertIsNone(replay['native'])
        self.assertIsNone(replay['mapping'])
        self.assertEqual(model.snapshot(), v.Model(**data).snapshot())

    def test_before_and_after_commit_crashes_keep_atomic_successor(self):
        for point, committed in (('before_commit', False), ('after_commit', True)):
            with self.subTest(point=point):
                case = self.case(); model = case['model']; event = f.event(case)
                before = model.snapshot(); old = model.execution()['current']
                with self.assertRaises(v.SimulatedCrash) as caught:
                    model.apply(event, fail_at=point)
                self.assertIs(caught.exception.committed, committed)
                if committed:
                    self.assertEqual(len(model._fence_mappings), 1)
                    self.assertNotEqual(model.execution()['current'], old)
                else:
                    self.assertEqual(model.snapshot(), before)
                    self.assertEqual(model.execution()['current'], old)
                    self.assertEqual(model._fence_mappings, {})
                recovered = v.Model(**f.construction(case))
                self.assertEqual(recovered.snapshot(), model.snapshot())
                self.assertEqual(recovered.apply(event)['historical_replay'], committed)
                self.assertEqual(len(recovered._fence_mappings), 1)
                self.assertEqual(len(recovered.execution()['wait_uses']), 1)
        for point, committed in (('before_commit', False), ('after_commit', True)):
            with self.subTest(resource=point):
                case = self.case(); model = case['model']; command = f.resource_event(case, 'revoke')
                before = model.snapshot(); old = model._resource.proof()
                with self.assertRaises(v.SimulatedCrash) as caught: model.apply(command, fail_at=point)
                self.assertIs(caught.exception.committed, committed)
                if not committed: self.assertEqual(model.snapshot(), before)
                recovered = v.Model(**f.construction(case))
                self.assertEqual(recovered.snapshot(), model.snapshot())
                self.assertEqual(recovered.apply(command)['historical_replay'], committed)
                with self.assertRaises(v.r.Rejection): recovered._resource.check_use(old)
                self.assertEqual(recovered.execution()['runs']['root']['phase'], 'waiting')
                self.assertEqual(recovered._fence_mappings, {})

    def test_alias_seals_primitive_and_expanded_aggregate_bounds(self):
        case = self.case(); model = case['model']; event = f.event(case)
        before = model.snapshot(); construction = f.construction(case)
        prepared = model.prepare(event['event']['transition'], event['event']['consume'], event['event']['read'])
        prepared['fencing']['source_basis']['history'] = 'foreign'
        construction['resource']['history'].clear()
        model.history().clear(); model.snapshot().clear()
        self.assertEqual(model.snapshot(), before)
        for mode in ('object', 'cycle', 'deep', 'expanded', 'nodes', 'long-string'):
            with self.subTest(mode=mode):
                invalid = copy.deepcopy(event)
                if mode == 'object': invalid['extra'] = object()
                elif mode == 'cycle': invalid['extra'] = invalid
                elif mode == 'deep':
                    root = []; leaf = root
                    for _ in range(v.p.MAX_DEPTH + 2):
                        child = []; leaf.append(child); leaf = child
                    invalid['extra'] = root
                elif mode == 'expanded': invalid['extra'] = ['x' * 1024] * 3000
                elif mode == 'nodes': invalid['extra'] = [None] * v.p.MAX_NODES
                else: invalid['extra'] = 'x' * (v.p.MAX_STRING + 1)
                self.rejected(model, invalid)
        damaged = v.clone(model); damaged._sealed[0] = None
        with self.assertRaises(v.ERRORS): damaged.snapshot()
        damaged = v.clone(model); damaged._resource._history.clear()
        with self.assertRaises(v.ERRORS): damaged.snapshot()
        damaged = v.clone(model); damaged._outer_claims.clear()
        with self.assertRaises(v.ERRORS): damaged.snapshot()
        self.assertEqual(model.snapshot(), before)

        segment = ['x' * 200000] * 3
        self.assertLess(v.p.bounded(segment, v.j.MAX_STATE, owned=True), v.j.MAX_STATE)
        with self.assertRaises(v.ERRORS) as caught: v.j.bound([segment] * 38)
        self.assertEqual(caught.exception.code, 'binding-state-limit')
        other = self.case(); event, reply = self.positive(case)
        committed, other_before = model.snapshot(), other['model'].snapshot()
        historical = model.apply(event); expected = copy.deepcopy(historical)
        for returned in (reply, historical):
            returned['grants'].update(dict.fromkeys(returned['grants'], True))
            if returned['native'] is not None: returned['native'].clear()
            if returned['mapping'] is not None: returned['mapping'].clear()
        resolved = v.resolve(f.construction(case), event['event']['binding']['context']['result_cut'], v.contract_inputs())
        resolved['grants'].update(dict.fromkeys(resolved['grants'], True)); resolved['mapping'].clear()
        self.assertFalse(any(v.NO_GRANTS.values()))
        self.assertEqual(model.snapshot(), committed)
        self.assertEqual(other['model'].snapshot(), other_before)
        self.assertEqual(model.apply(event), expected)
