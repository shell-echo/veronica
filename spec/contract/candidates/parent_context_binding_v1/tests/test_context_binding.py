"""Issued Context and original parent continuation share one protected source proof."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_context_binding as v
import fixtures as f


class ContextBindingTests(unittest.TestCase):
    cached = None

    @classmethod
    def setUpClass(cls):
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

    def positive(self, case, identity='ct95-positive'):
        event = f.event(case, identity=identity)
        result = case['model'].apply(event)
        self.assertFalse(result['historical_replay'])
        self.assertTrue(result['context_result']['fixture_context_consumable'])
        self.assertEqual(result['native']['native']['path'], 'A')
        self.assertTrue(result['native']['native']['fixture_execution_applied'])
        self.assertIsNotNone(result['mapping'])
        self.assertFalse(any(result['grants'].values()))
        return event, result

    def expected_basis(self, case, before, event):
        """Independently assemble all raw components and the post-consume journal."""
        ctx = case['context']; src = ctx['source']
        journal = copy.deepcopy(ctx['history'])
        for outer in before:
            if outer['kind'] == 'context':
                journal.append(copy.deepcopy(outer['envelope']))
            elif outer['kind'] == 'continue':
                journal.append(copy.deepcopy(outer['consume']))
        journal.append(copy.deepcopy(event['consume']))
        raw = dict(producer=src['producer'], governance=src['consumer']['governance'],
                   safety=src['consumer']['safety'], inputs=src['inputs'],
                   initial_history=src['history'], assembly=ctx['assembly'],
                   history=journal, contract=v.x.contract_inputs())
        cuts = {name: v.p.journal_digest(value) for name, value in raw.items()}
        return dict(components=cuts, root=v.c.digest(['ct95.context-basis.v1', cuts]))

    def test_real_context_consume_parent_commit_and_mapping(self):
        case = self.case(); model = case['model']; before = model.execution()
        event, result = self.positive(case)
        after = model.execution(); mapping = result['mapping']; witness = mapping['witness']
        self.assertEqual(witness['context'], model._context.snapshot()['issued']['current'])
        issued = model._context.snapshot()['issued']
        self.assertEqual(witness['context_issuance'], issued['issuance']['ref'])
        self.assertEqual((witness['history'], witness['history_issuance']),
                         (issued['issuance']['payload']['history'],
                          issued['issuance']['payload']['history_issuance']))
        self.assertEqual(witness['attempt'], case['context']['assembly']['attempt'])
        self.assertEqual(witness['parent'], before['current']['run:root'])
        self.assertEqual(witness['result_cut'], event['transition']['transition']['execution']['request']['data']['cuts'][0])
        self.assertEqual(after['runs']['root']['phase'], 'running')
        self.assertEqual((after['runs']['child'], after['workorder']),
                         (before['runs']['child'], before['workorder']))
        self.assertEqual(mapping['successor'], after['current']['run:root'])
        row = next(x for x in after['history'] if x['ref'] == mapping['successor'])
        self.assertEqual(row['payload']['predecessor'], witness['parent'])
        self.assertEqual(row['payload']['decision'], mapping['decision'])
        self.assertIn(mapping['proof'], row['payload']['inputs'])
        self.assertEqual(row['payload']['fact']['cuts'], [witness['result_cut']])
        self.assertEqual(len(model._parts()), 32)
        self.assertLessEqual(sum(v.p.bounded(part, v.MAX_STATE, owned=True)
                                 for part in model._parts()), v.MAX_STATE)

    def test_proof_substitution_rejects(self):
        case = self.case(); event = f.event(case)
        envelope = event['transition']['transition']['execution']
        substitute = next(row for row in f.parent.auth.x.oracle(envelope['request'])['proofs']
                          if row['role'] == 'source_cuts')
        envelope['proofs'] = [substitute if row['role'] == 'source_cuts' else row
                              for row in envelope['proofs']]
        self.rejected(case['model'], event, 'context-source-proof')

    def test_unissued_context_and_old_parent_reject(self):
        case = self.case(); context = copy.deepcopy(case['context']); context['history'] = []
        with self.assertRaises(v.ERRORS):
            v.Model(context, case['parent'], v.contract_inputs())
        native = case['native']; native.model = case['model']._parent
        self.assertEqual(case['model']._parent.apply(native.event())['native']['path'], 'A')
        prior = copy.deepcopy(case['parent']); prior['history'] = case['model']._parent.history()
        with self.assertRaises(v.ERRORS) as caught:
            v.Model(case['context'], prior, v.contract_inputs())
        self.assertEqual(caught.exception.code, 'new-parent-continuation-only')

    def test_prepare_is_detached_and_does_not_commit(self):
        case = self.case(); event = f.event(case); model = case['model']
        before = model.snapshot()
        prepared = model.prepare(event['transition'], event['consume'])
        self.assertEqual(prepared, event['binding'])
        prepared['context'] = None
        self.assertEqual(model.snapshot(), before)
        self.assertEqual(model.execution()['runs']['root']['phase'], 'waiting')
        self.assertEqual(model.history(), [])

    def test_eight_independent_source_commitments_and_causality(self):
        case = self.case(); model = case['model']; before = model.history()
        event, result = self.positive(case)
        witness = result['mapping']['witness']
        self.assertEqual(set(witness['source_basis']['components']),
                         {'producer', 'governance', 'safety', 'inputs', 'initial_history',
                          'assembly', 'history', 'contract'})
        self.assertEqual(witness['source_basis'], self.expected_basis(case, before, event))
        self.assertEqual(witness['consume'], v.p.journal_digest(event['consume']))
        self.assertEqual(witness['consumption'], v.p.journal_digest(result['context_result']))
        request = event['transition']['transition']['execution']['request']
        self.assertEqual(witness['request'], v.e.digest(request))
        self.assertEqual(witness['inputs'], v.contract_inputs())
        self.assertEqual(result['mapping']['proof'], v.source_proof(request, witness)['ref'])

    def test_native_context_and_parent_consumers_are_called(self):
        case = self.case(); event = f.event(case, identity='ct95-native-calls')
        calls = []
        read, safety, interpretation, context = (v.x.k.g.Model.check_read,
            v.x.k.s.Model.apply, v.x.k.i.Model.apply, v.x.k.g.v.c.validate)
        authorize, execute = v.a.n.Model._consume, v.a.e.Machine.apply
        def read_call(owner, raw): calls.append('ct59'); return read(owner, raw)
        def safety_call(owner, raw): calls.append('ct26'); return safety(owner, raw)
        def interpretation_call(owner, raw): calls.append('ct27'); return interpretation(owner, raw)
        def context_call(raw, schemas=None): calls.append('ct07'); return context(raw, schemas)
        def authorize_call(owner, *args): calls.append('ct58'); return authorize(owner, *args)
        def execute_call(owner, raw): calls.append('ct06'); return execute(owner, raw)
        with patch.object(v.x.k.g.Model, 'check_read', read_call), \
             patch.object(v.x.k.s.Model, 'apply', safety_call), \
             patch.object(v.x.k.i.Model, 'apply', interpretation_call), \
             patch.object(v.x.k.g.v.c, 'validate', context_call), \
             patch.object(v.a.n.Model, '_consume', authorize_call), \
             patch.object(v.a.e.Machine, 'apply', execute_call):
            result = case['model'].apply(event)
        self.assertIsNotNone(result['mapping'])
        self.assertTrue({'ct59', 'ct26', 'ct27', 'ct07', 'ct58', 'ct06'} <= set(calls))

    def test_principal_actor_lineage_purpose_and_opaque_attempt(self):
        case = self.case(); model = case['model']; event, result = self.positive(case)
        ctx = model._context.snapshot()['issued']['context']['payload']
        cfg = case['parent']['source']['config']; state = model.execution()
        self.assertEqual(case['context']['source']['inputs'],
                         dict(scope=cfg['scope'], actor=cfg['actor']))
        self.assertEqual(ctx['lineage'], dict(zip(
            ('business', 'client', 'tenant', 'principal'), state['runs']['root']['lineage'])))
        self.assertEqual(ctx['actor'], v.x.k.g.project_ref('actor', cfg['actor']))
        self.assertEqual(ctx['purpose'], case['parent']['source']['source_config']['purpose'])
        self.assertEqual(ctx['attempt'], case['context']['assembly']['attempt'])
        self.assertEqual(result['mapping']['witness']['attempt'], ctx['attempt'])
        self.assertFalse(result['grants']['operation_authorized'])

    def test_bootstrap_source_and_attempt_substitutions_reject(self):
        case = self.case(); baseline = case['model'].snapshot()
        for path in ('scope', 'actor', 'lineage', 'purpose', 'attempt', 'parent'):
            with self.subTest(path=path):
                changed = f.construction(case); ctx = changed['context']
                if path in ('scope', 'actor'):
                    ctx['source']['inputs'][path] = {}
                elif path == 'lineage':
                    ctx['source']['producer']['append']['request']['lineage']['principal'] = 'foreign'
                elif path == 'purpose':
                    ctx['source']['producer']['append']['request']['purpose'] = 'foreign'
                elif path == 'attempt':
                    ctx['assembly']['attempt']['id'] = 'foreign'
                else:
                    changed['parent']['source']['config']['parent'] = 'child'
                with self.assertRaises(v.ERRORS): v.Model(**changed)
        self.assertEqual(case['model'].snapshot(), baseline)

    def test_request_witness_and_original_result_cut_reject(self):
        case = self.case(); event = f.event(case)
        altered = copy.deepcopy(event); altered['binding']['request'] = v.c.digest('other')
        self.rejected(case['model'], altered, 'context-binding-witness')
        for field, value in [('cuts', []), ('child_result', None)]:
            wrong = copy.deepcopy(event)
            wrong['transition']['transition']['execution']['request']['data'][field] = value
            self.rejected(case['model'], wrong)

    def test_changed_context_issue_or_parent_journal_rejects_construction(self):
        case = self.case()
        for variant in ('context', 'issuance', 'parent'):
            with self.subTest(variant=variant):
                changed = f.construction(case)
                if variant == 'parent':
                    changed['parent']['source']['history'][-1]['envelope']['request']['idempotency'] = 'foreign'
                else:
                    issue = next(x for x in changed['context']['history'] if x['kind'] == 'issue')
                    if variant == 'context':
                        issue['event']['context']['request']['subject']['id'] = 'foreign'
                    else:
                        issue['request']['context']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS): v.Model(**changed)

    def test_denied_unknown_expired_and_stale_context_keep_parent_waiting(self):
        for profile in ('unknown', 'denied', 'expired', 'stale'):
            with self.subTest(profile=profile):
                case = self.case(); model = case['model']; builder = case['builder']
                old = f.context.fresh_consume(builder, model._context, 'ct95-old')
                if profile == 'unknown':
                    builder.governance.owner.profile = builder.governance.advance(
                        builder.governance.owner.profile, retention='unknown')
                elif profile == 'denied':
                    builder.safety.policy = builder.safety.advance(builder.safety.policy, effect='deny')
                elif profile == 'expired':
                    builder.governance.owner.now = builder.governance.now = builder.safety.now = 100
                f.observe(case)
                before = model.execution(); count = len(model._context.history())
                consume = dict(kind='consume', event=old) if profile == 'stale' else None
                event = f.event(case, identity='ct95-' + profile, consume=consume)
                result = model.apply(event)
                self.assertFalse(result['context_result']['fixture_context_consumable'])
                self.assertIsNone(result['native'])
                self.assertIsNone(result['mapping'])
                self.assertEqual(model.execution(), before)
                self.assertEqual(len(model._context.history()), count + 1)
                self.assertFalse(any(result['grants'].values()))
                if profile == 'unknown':
                    self.assertEqual(v.Model(**f.construction(case)).snapshot(), model.snapshot())

    def test_selected_current_ct07_proof_refusal_keeps_negative_history(self):
        case = self.case(); model = case['model']; before = model.execution()
        raw = f.context.fresh_consume(case['builder'], model._context, 'ct95-refuse-ct07')
        raw['context'] = f.context.base.refuse_selected(raw['context'], v.x.k.g.v.c,
                                                         'authorization')
        event = f.event(case, consume=dict(kind='consume', event=raw))
        result = model.apply(event)
        self.assertFalse(result['context_result']['fixture_context_consumable'])
        self.assertIsNone(result['mapping'])
        self.assertIsNone(result['native'])
        self.assertEqual(model.execution(), before)
        self.assertEqual(model._context.history()[-1], event['consume'])

    def test_independent_parent_authorization_and_predicate_refusal(self):
        for mode in ('authorization', 'handling'):
            with self.subTest(mode=mode):
                case = self.case(); model = case['model']; event = f.event(case)
                before = model.execution()
                if mode == 'authorization':
                    event['transition']['transition']['decision'] = None
                else:
                    envelope = event['transition']['transition']['execution']; q = envelope['request']
                    refusal = next(row for row in f.parent.auth.x.oracle(q, {'handling': 'unresolved'})['proofs']
                                   if row['role'] == 'handling')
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

    def test_late_parent_conflict_is_retained_without_old_mapping(self):
        case = self.case(); model = case['model']; event = f.event(case)
        old = model.execution()
        adverse = dict(kind='parent', envelope=case['native'].observe(True))
        model.apply(adverse)
        self.assertEqual(model.execution()['current'], old['current'])
        self.rejected(model, event)
        self.assertEqual(model.history()[-1], adverse)

    def test_historical_replay_and_identity_conflict_have_no_new_mapping(self):
        case = self.case(); model = case['model']; event, result = self.positive(case)
        before = model.snapshot(); replay = model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertIsNone(replay['mapping'])
        self.assertIsNone(replay['context_result'])
        self.assertFalse(any(replay['grants'].values()))
        self.assertEqual(model.snapshot(), before)
        changed = copy.deepcopy(event); changed['binding']['version'] = 'foreign'
        self.rejected(model, changed, 'idempotency-conflict')
        self.assertEqual(len(model.snapshot()['mappings']), 1)

    def test_rebuild_resolve_and_journal_falsification(self):
        case = self.case(); model = case['model']; cut = model._parent.prepare()['cut']
        with self.assertRaises(v.ERRORS):
            v.resolve(f.construction(case), cut, v.contract_inputs())
        event, result = self.positive(case)
        self.assertEqual(v.Model(**f.construction(case)).snapshot(), model.snapshot())
        report = v.resolve(f.construction(case), cut, v.contract_inputs())
        self.assertTrue(report['historical_provenance'])
        self.assertEqual(report['mapping'], result['mapping'])
        self.assertTrue(report['unknown_execution_attempt_assignment'])
        self.assertFalse(report['original_cut_namespace_compatible'])
        self.assertIn('workspace', report['unknown_source_dimensions'])
        self.assertIsNone(report['source_bundle'])
        self.assertIsNone(report['projection'])
        self.assertFalse(any(report['grants'].values()))
        for variant in ('missing', 'changed', 'duplicate'):
            bootstrap = f.construction(case)
            if variant == 'missing': bootstrap['history'] = []
            elif variant == 'changed': bootstrap['history'][-1]['binding']['version'] = 'foreign'
            else: bootstrap['history'].append(copy.deepcopy(bootstrap['history'][-1]))
            with self.subTest(variant=variant), self.assertRaises(v.ERRORS):
                v.resolve(bootstrap, cut, v.contract_inputs())

    def test_before_and_after_commit_crashes_preserve_one_mapping(self):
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
                    self.assertEqual(len(model.history()), 0)

    def test_alias_seal_plain_json_and_expansion_limits(self):
        case = self.case(); model = case['model']; event = f.event(case)
        bootstrap = f.construction(case); before = model.snapshot()
        output = model.prepare(event['transition'], event['consume'])
        output['context']['id'] = 'edited'
        event['binding']['purpose'] = 'edited'
        bootstrap['context']['assembly']['attempt']['id'] = 'edited'
        model.history().clear(); model.snapshot().clear()
        self.assertEqual(model.snapshot(), before)
        fresh = f.event(case)
        for mutation in ('object', 'cycle', 'deep', 'expanded'):
            invalid = copy.deepcopy(fresh)
            if mutation == 'object': invalid['extra'] = object()
            elif mutation == 'cycle': invalid['extra'] = invalid
            elif mutation == 'deep':
                root = []; leaf = root
                for _ in range(v.p.MAX_DEPTH + 2):
                    child = []; leaf.append(child); leaf = child
                invalid['extra'] = root
            else: invalid['extra'] = ['x' * 1024] * 3000
            with self.subTest(mutation=mutation): self.rejected(model, invalid)
        altered = self.case()['model']; altered._sealed[0]['seed']['records'].clear()
        with self.assertRaises(v.ERRORS): altered.snapshot()
