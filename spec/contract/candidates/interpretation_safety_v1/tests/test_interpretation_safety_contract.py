"""Protected finite CT27 inputs; no detector, parser, or dispatch claim."""
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import validate_interpretation_safety as v

c = v.c
sys.modules['validate_content_safety'] = v.s
t = v.launcher.load_checked('_ct27_fixture_safety', v.ROOT.parent / 'content_safety_v1/tests/test_content_safety_contract.py',
    '0ac4bc678b1c4613d29d09dd43b8ffd0bfefffcc3b7d802354812dc6c1b15bb7')
ROOT = Path(__file__).resolve().parents[1]
ext = t.t.t.ext


def embedded_child(intent, state='complete', traits=()):
    parent = intent['closure'][0]
    child = dict(subject=ext('data-subject', 'embedded'), parent=parent['subject'],
        relation='embedded', content_digest=c.digest(['embedded']), byte_length=12,
        claimed=copy.deepcopy(parent['claimed']), observed=copy.deepcopy(parent['observed']),
        state=state, traits=list(traits))
    intent['closure'] = v.ordered([parent, child])
    intent['resources'].update(expanded_bytes=parent['byte_length'] + 12, nodes=2,
                               depth=2, memory_bytes=parent['byte_length'] + 12)


class SafetySeed(t.Builder):
    """Use actual CT26 issuance while committing CT27 intent before its operation."""
    def __init__(self, mode_name='model_consume', intent_mutator=None):
        self.mode_name = mode_name
        self.intent_mutator = intent_mutator
        self.intent = None
        super().__init__()

    def _bind_operation(self):
        source = self.bp_rows[0]['payload']
        op = self.d.b.body(self.d.b.op)
        media = dict(representation=source['representation'], media=source['media'])
        size = len(c.common.canonical_json(source['units']))
        self.intent = dict(subject=self.subject, source_cut=self.source_cut,
            mode=v.mode(self.mode_name), consumer=ext('interpretation-consumer'),
            purpose=op['purpose'], destination=op['target'], trust_boundary=ext('trust-boundary'),
            processor=ext('interpretation-processor'), profile=ext('interpretation-profile'),
            claimed=copy.deepcopy(media), observed=copy.deepcopy(media),
            closure=[dict(subject=self.subject, parent=None, relation='root',
                content_digest=c.digest(source['units']), byte_length=size,
                claimed=copy.deepcopy(media), observed=copy.deepcopy(media),
                state='complete', traits=[])],
            resources=dict(input_bytes=size, expanded_bytes=size, nodes=1, depth=1,
                cpu_ms=1, memory_bytes=size), active_behavior=[],
            scopes=dict(network=[], file=[], process=[], credential=[], data=[]), produces=None)
        if self.intent_mutator is not None: self.intent_mutator(self.intent)
        prior_ext = t.ext

        def mapped(kind, name='fixture'):
            if kind == 'content-consumer': return v.intent_consumer(self.intent)
            return prior_ext(kind, name)

        with patch.object(t, 'ext', side_effect=mapped):
            super()._bind_operation()
        assert self.payload['consumer'] == v.intent_consumer(self.intent)


class Builder:
    def __init__(self, mode_name='model_consume', intent_mutator=None):
        self.seed = SafetySeed(mode_name, intent_mutator)
        self.seed.apply()
        self.mode_name, self.mode = mode_name, v.mode(mode_name)
        self.scope, self.actor, self.now = self.seed.scope, self.seed.actor, self.seed.now
        self.intent = copy.deepcopy(self.seed.intent)
        self.m = v.Model(self.seed.d.source, self.seed.d.bootstrap,
            self.seed.initial_data_history, self.seed.m.history(), schemas=v.Schemas())
        self.initial_safety_history = copy.deepcopy(self.seed.m.history())
        self.sequence, self.records, self.current = 0, [], []
        self.context = self.policy = self.evidence = self.decision = None
        self._make_inputs()

    def add(self, kind, name, payload):
        revision = str(1 + max([int(row['ref']['revision']) for row in self.records
            if c.slot(row['ref']) == (kind, name)] or [0]))
        row = c.record(kind, name, payload, revision)
        self.records.append(row)
        self.current = [ref for ref in self.current if c.slot(ref) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref):
        return copy.deepcopy(next(row['payload'] for row in self.records if row['ref'] == ref))

    def advance(self, ref, **changes):
        return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes))

    def _make_inputs(self):
        base = dict(scope=self.scope, actor=self.actor, valid_from=0, expires_at=100)
        self.context = self.add('interpretation-context', 'context', dict(base,
            issuer='protected-interpretation-intent', safety_context=self.seed.context,
            intent=copy.deepcopy(self.intent), state='active'))
        self.coverage = v.ordered([node['subject'] for node in self.intent['closure']])
        self.authority = ext('interpretation-inspection-authority')
        self.evidence = self.add('interpretation-evidence', 'evidence', dict(base,
            issuer='protected-interpretation-inspector', context=self.context,
            authority=self.authority, mode=self.mode, processor=self.intent['processor'],
            profile=self.intent['profile'], closure_digest=c.digest(self.intent['closure']),
            claimed=self.intent['claimed'], observed=self.intent['observed'],
            coverage=self.coverage, usage=copy.deepcopy(self.intent['resources']),
            uncertainties=[], omissions=[], state='complete', finding='clear'))
        self.policy = self.add('interpretation-policy', 'policy', dict(base,
            issuer='BP03R3-InterpretationSafety', context=self.context,
            modes=[self.mode], processor=self.intent['processor'], profile=self.intent['profile'],
            formats=v.ordered([self.intent['claimed']]),
            representation_pairs=[dict(claimed=self.intent['claimed'], observed=self.intent['observed'])],
            allowed_traits=[], allowed_behavior=[], max_resources=copy.deepcopy(self.intent['resources']),
            allowed_scopes=copy.deepcopy(self.intent['scopes']), evidence=[self.evidence],
            evidence_authority=self.authority, prerequisites=[], effect='allow', state='active'))

    def sync(self):
        self.seed.m = self.m._safety
        self.seed.sync()

    def db(self):
        self.sync()
        db = self.seed.db()
        db['records'].extend(copy.deepcopy(self.records))
        db['current'].extend(copy.deepcopy(self.current))
        return db

    def envelope(self, op='decide', **changes):
        self.sequence += 1
        q = dict(operation=op, issuer='BP03R3-InterpretationSafety' if op == 'decide' else 'CT27-Adapter',
            idempotency='ct27-' + str(self.sequence), scope=self.scope, actor=self.actor, now=self.now)
        if op == 'decide':
            q.update(context=self.context, policy=self.policy, content_safety=self.seed.decision,
                evidence=[self.evidence], coverage=self.coverage, prerequisites=[],
                uncertainties=[], omissions=[], expires_at=90,
                reason='protected finite interpretation evidence',
                expected=self.m._heads.get(c.slot(self.context)))
        elif op == 'consume-interpretation':
            q.update(context=self.context, decision=self.decision, mode=self.mode)
        elif op == 'data':
            data_op = changes.pop('data_op', 'handle')
            supplied = changes.pop('content_request', None)
            inner = copy.deepcopy(supplied if supplied is not None else
                self.seed.envelope('data', data_op=data_op)['request'])
            q.update(context=self.context, decision=self.decision, mode=self.mode,
                content_request=inner)
        elif op == 'content':
            content_op = changes.pop('content_op', 'decide')
            supplied = changes.pop('content_request', None)
            inner = copy.deepcopy(supplied if supplied is not None else
                self.seed.envelope(content_op)['request'])
            q.update(content_request=inner)
        else:
            raise AssertionError(op)
        q.update(changes)
        q['source_base'] = self.m._base
        e = dict(database=self.db(), request=q)
        q['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(q)
        return e

    def apply(self, op='decide', **changes):
        envelope = self.envelope(op, **changes)
        result = self.m.apply(envelope)
        self.sync()
        if op == 'decide': self.decision = result['decision']
        elif op == 'content' and envelope['request']['content_request']['operation'] == 'decide':
            self.seed.decision = result['content_result']['decision']
        elif op == 'data':
            data_op = envelope['request']['content_request']['data_request']['operation']
            inner = result['content_result']['data_result']
            if data_op == 'handle': self.seed.d.handling = inner['decision']
            elif data_op == 'authorize':
                self.seed.d.authorization = inner['authorization']
                self.seed.d.b.decision = inner['authorization']
        return result


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()

    def state(self, b):
        m = b.m
        nested = t.ContractTests().state(SimpleNamespace(m=m._safety))
        return copy.deepcopy((m.snapshot(), m.history(), m._bindings, m._replays,
            m._observed, m._slots, m._heads, m._adapters, m._identities, m._bytes,
            nested))

    def reject(self, b, envelope, code=None):
        before = self.state(b)
        with self.assertRaises(v.Rejection) as caught:
            b.m.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.state(b), before)

    @staticmethod
    def resign(b, envelope):
        envelope['request']['input_cut'] = v.input_cut(envelope['database'], b.m._base)
        envelope['payload_digest'] = c.digest(envelope['request'])
        return envelope

    def test_current_allowed_is_exact_mode_predicate_only(self):
        b = Builder()
        issued = b.apply()
        self.assertEqual(issued['outcome'], 'allowed')
        self.assertEqual(b.body(b.context)['intent']['mode'], v.mode('model_consume'))
        self.assertEqual(b.seed.payload['consumer'], v.intent_consumer(b.intent))
        self.assertEqual(b.seed.d.b.body(b.seed.d.b.op)['payload_digest'],
                         c.digest(v.s.content_payload(b.seed.body(b.seed.context))))
        predicate = b.apply('consume-interpretation')
        self.assertEqual(predicate['decision'], issued['decision'])
        for result in (issued, predicate):
            for flag in ('interpretation', 'operation_authorized', 'physical_execution', 'dispatch'):
                self.assertFalse(result[flag])

    def test_directed_model_read_uses_actual_content_data_and_authorization(self):
        b = Builder()
        interpretation = b.apply()
        handled = b.apply('data')['content_result']['data_result']
        self.assertEqual(handled['outcome'], 'allowed')
        authorized = b.apply('data', data_op='authorize')['content_result']['data_result']
        decision = b.m._auth.resolve(authorized['authorization'], ('authorization-decision',))
        self.assertEqual(decision['outcome'], 'authorized')
        consumed = b.apply('data', data_op='consume')
        self.assertTrue(consumed['content_result']['data_result']['fixture_action_consumable'])
        self.assertEqual(b.m.resolve(interpretation['decision'], 'content-interpretation-safety-decision')['outcome'],
                         'allowed')
        for flag in ('interpretation', 'operation_authorized', 'physical_execution', 'dispatch'):
            self.assertFalse(consumed[flag])

    def test_modes_and_governed_extension_stay_independent_predicates(self):
        names = ('opaque_store', 'opaque_pass_through', 'parse', 'decode', 'render',
                 'model_consume', 'transform', 'execute', 'governed_extension')
        for name in names:
            with self.subTest(mode=name):
                b = Builder(name)
                result = b.apply()
                self.assertEqual(result['outcome'], 'allowed')
                self.assertEqual(b.body(b.context)['intent']['mode'], v.mode(name))
                self.assertEqual(b.seed.bp_rows[3]['payload']['mode'], 'model_consume')
                predicate = b.apply('consume-interpretation')
                self.assertEqual(predicate['decision'], result['decision'])
                self.assertFalse(predicate['interpretation'])

    def test_negative_successor_revokes_old_positive_without_dispatch(self):
        b = Builder()
        first = b.apply()
        b.policy = b.advance(b.policy, effect='deny')
        second = b.apply()
        self.assertEqual(second['outcome'], 'denied')
        self.assertEqual(b.m.resolve(second['decision'], 'content-interpretation-safety-decision')['previous'],
                         first['decision'])
        self.reject(b, b.envelope('consume-interpretation', decision=first['decision']),
                    'interpretation-not-current-positive')
        self.reject(b, b.envelope('consume-interpretation', decision=second['decision']),
                    'interpretation-not-current-positive')

    def test_policy_unknown_and_evidence_uncertainty_do_not_allow(self):
        b = Builder()
        b.policy = b.advance(b.policy, effect='unknown')
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.reject(b, b.envelope('consume-interpretation'), 'interpretation-not-current-positive')
        b.policy = b.advance(b.policy, effect='allow')
        b.evidence = b.advance(b.evidence, uncertainties=['unexamined-region'])
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        result = b.apply(uncertainties=['unexamined-region'])
        self.assertEqual(result['outcome'], 'unresolved')

    def test_nonmodel_mode_cannot_delegate_guarded_read(self):
        b = Builder('parse')
        self.assertEqual(b.apply()['outcome'], 'allowed')
        self.reject(b, b.envelope('data'), 'interpretation-action-profile')
        original = SafetySeed._bp01
        def opaque_target(seed, *args, **kwargs):
            original(seed, *args, **kwargs)
            target = c.record('target', 'target', dict(seed.bp_rows[3]['payload'], mode='opaque_store'))
            context = c.record('context', 'context', dict(seed.bp_rows[4]['payload'], target=target['ref']))
            seed.bp_rows[3:] = [target, context]
            seed.bp_context = context['ref']
            seed.bp_current = [row['ref'] for row in seed.bp_rows]
            seed.bp_database = dict(records=copy.deepcopy(seed.bp_rows), current=copy.deepcopy(seed.bp_current))
        with patch.object(SafetySeed, '_bp01', opaque_target):
            b = Builder()
        self.assertEqual(b.apply()['outcome'], 'allowed')
        self.reject(b, b.envelope('data'), 'interpretation-action-profile')

    def test_request_sets_are_canonical_before_initial_and_successor_issue(self):
        for with_head in (False, True):
            b = Builder()
            if with_head: b.apply()
            for field, value in (('evidence', [b.evidence, b.evidence]),
                                 ('coverage', [b.intent['subject'], b.intent['subject']]),
                                 ('uncertainties', ['z', 'a']),
                                 ('omissions', ['z', 'a'])):
                with self.subTest(with_head=with_head, field=field):
                    e = b.envelope(); e['request'][field] = copy.deepcopy(value)
                    self.reject(b, self.resign(b, e), 'noncanonical-sequence')
            good = b.apply()
            self.assertEqual(good['outcome'], 'allowed')

    def test_owner_mismatch_and_missing_context_do_not_occupy_head(self):
        for with_head in (False, True):
            b = Builder()
            if with_head: b.apply()
            e = b.envelope()
            e['database']['records'] = [row for row in e['database']['records'] if row['ref'] != b.context]
            e['database']['current'].remove(b.context)
            self.reject(b, self.resign(b, e))
            e = b.envelope(); e['request']['scope'] = t.t.t.scope('two')
            e['request']['actor'] = t.t.t.actor('two')
            self.reject(b, self.resign(b, e))
            self.assertEqual(b.apply()['outcome'], 'allowed')

    def test_resource_ceiling_is_unresolved(self):
        b = Builder()
        b.policy = b.advance(b.policy,
            max_resources=dict(b.intent['resources'], input_bytes=b.intent['resources']['input_bytes'] - 1))
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'content-interpretation-safety-decision')['reason'],
                         'interpretation-resource-bound')
        self.reject(b, b.envelope('consume-interpretation'), 'interpretation-not-current-positive')

    def test_complete_embedded_closure_is_exactly_covered(self):
        b = Builder(intent_mutator=embedded_child)
        self.assertEqual(len(b.coverage), 2)
        self.assertEqual(b.apply()['outcome'], 'allowed')
        self.assertEqual(b.body(b.evidence)['coverage'], b.coverage)

    def test_incomplete_closure_and_unapproved_trait_never_allow(self):
        incomplete = Builder(intent_mutator=lambda intent: embedded_child(intent, state='encrypted'))
        result = incomplete.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(incomplete.m.resolve(result['decision'], 'content-interpretation-safety-decision')['reason'],
                         'interpretation-closure-incomplete')
        risky = Builder(intent_mutator=lambda intent: embedded_child(intent, traits=('nested',)))
        self.assertEqual(risky.apply()['outcome'], 'unresolved')
        risky.policy = risky.advance(risky.policy, allowed_traits=['nested'])
        self.assertEqual(risky.apply()['outcome'], 'allowed')

    def test_protected_prerequisite_dependency_and_cycle(self):
        b = Builder()
        skill = ext('skill-safety-decision', 'normalized-skill')
        common = dict(scope=b.scope, actor=b.actor, valid_from=0, expires_at=100,
            issuer='BP03R3-SkillSafety', context=b.context, decision=skill,
            subject=b.intent['subject'], outcome='satisfied', state='active')
        prerequisite = b.add('interpretation-prerequisite', 'skill',
                             dict(common, dependencies=[b.seed.decision]))
        b.policy = b.advance(b.policy, prerequisites=[prerequisite])
        self.assertEqual(b.apply(prerequisites=[prerequisite])['outcome'], 'allowed')
        cyclic = b.advance(prerequisite, dependencies=[skill])
        b.policy = b.advance(b.policy, prerequisites=[cyclic])
        e = b.envelope(prerequisites=[cyclic])
        self.reject(b, e, 'interpretation-prerequisite-cycle')

    def test_fresh_outer_consume_cannot_reuse_nested_content_consume(self):
        b = Builder(); b.apply()
        b.apply('data'); b.apply('data', data_op='authorize')
        first = b.envelope('data', data_op='consume')
        result = b.m.apply(first); b.sync()
        self.assertTrue(result['content_result']['data_result']['fixture_action_consumable'])
        reused = b.envelope('data', data_op='consume',
                            content_request=first['request']['content_request'])
        self.reject(b, reused, 'historical-consumption-not-fresh')

    def test_failure_after_nested_consume_is_fully_atomic(self):
        b = Builder(); b.apply()
        b.apply('data'); b.apply('data', data_op='authorize')
        envelope = b.envelope('data', data_op='consume')
        original = c.record

        def fail_publication(kind, *args, **kwargs):
            if kind == 'interpretation-publication-intent':
                raise v.Rejection('fixture', 'late-publication')
            return original(kind, *args, **kwargs)

        before = self.state(b)
        with patch.object(c, 'record', side_effect=fail_publication):
            with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        self.assertEqual(caught.exception.code, 'late-publication')
        self.assertEqual(self.state(b), before)
        self.assertTrue(b.m.apply(envelope)['content_result']['data_result']['fixture_action_consumable'])

    def test_consumer_mode_and_context_cannot_be_swapped(self):
        b = Builder(); b.apply()
        self.reject(b, b.envelope('consume-interpretation', mode=v.mode('parse')),
                    'interpretation-consumer-binding')
        self.reject(b, b.envelope('consume-interpretation',
                    context=ext('interpretation-context', 'unowned')))
        self.assertTrue(b.apply('consume-interpretation')['fixture_interpretation_allowed'])

    def test_unknown_mode_without_policy_and_content_wrapper_bypass(self):
        b = Builder('unlisted')
        b.policy = b.advance(b.policy, modes=[v.mode('model_consume')])
        decision = b.apply()
        self.assertEqual(decision['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(decision['decision'], 'content-interpretation-safety-decision')['reason'],
                         'interpretation-mode-unknown')
        inner = b.seed.envelope('data', data_op='handle')['request']
        self.reject(b, b.envelope('content', content_request=inner), 'interpretation-upstream-only')

    def test_new_positive_decision_cannot_rebind_existing_handling(self):
        b = Builder(); b.apply()
        first = b.apply('data')['content_result']['data_result']['decision']
        self.assertIsNotNone(first)
        b.policy = b.advance(b.policy, max_resources=dict(b.intent['resources'], cpu_ms=2))
        self.assertEqual(b.apply()['outcome'], 'allowed')
        self.reject(b, b.envelope('data', data_op='authorize'), 'interpretation-handling-drift')

    def test_direct_produced_decision_dependency_is_cycle(self):
        skill = ext('skill-safety-decision', 'produced')
        b = Builder(intent_mutator=lambda intent: intent.update(
            produces=dict(kind=skill['kind'], id=skill['id'])))
        base = dict(scope=b.scope, actor=b.actor, valid_from=0, expires_at=100,
            issuer='BP03R3-SkillSafety', context=b.context, decision=skill,
            subject=b.intent['subject'], dependencies=[b.seed.decision],
            outcome='satisfied', state='active')
        prerequisite = b.add('interpretation-prerequisite', 'produced', base)
        b.policy = b.advance(b.policy, prerequisites=[prerequisite])
        self.reject(b, b.envelope(prerequisites=[prerequisite]), 'interpretation-governance-cycle')
        self.assertFalse(b.m._heads)

    def test_detached_history_keeps_head_and_damaged_head_stops_successor(self):
        b = Builder(); first = b.apply()
        restored = v.Model(b.seed.d.source, b.seed.d.bootstrap,
            b.seed.initial_data_history, b.initial_safety_history, b.m.history(), schemas=v.Schemas())
        self.assertEqual(restored._heads[c.slot(b.context)], first['decision'])
        b.m._heads[c.slot(b.context)] = None
        self.reject(b, b.envelope(), 'damaged-interpretation-head')


    def test_cas_idempotency_and_expiry_are_independent_guards(self):
        b = Builder(); first = b.envelope(); contender = b.envelope()
        result = b.m.apply(first); b.decision = result['decision']; b.sync()
        before = self.state(b)
        self.assertEqual(b.m.apply(first), result)
        self.assertEqual(self.state(b), before)
        self.reject(b, contender, 'interpretation-expected-current')
        conflict = copy.deepcopy(first); conflict['request']['reason'] = 'different'
        self.reject(b, self.resign(b, conflict), 'idempotency-conflict')
        successor = b.envelope(); other = b.envelope()
        new = b.m.apply(successor); b.decision = new['decision']; b.sync()
        self.reject(b, other, 'interpretation-expected-current')
        b.now = 90
        self.reject(b, b.envelope('consume-interpretation'), 'interpretation-expired')

    def test_current_content_and_evidence_drift_invalidate_positive(self):
        b = Builder(); b.apply()
        b.evidence = b.advance(b.evidence, finding='denied')
        self.reject(b, b.envelope('consume-interpretation'))
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        self.assertEqual(b.apply()['outcome'], 'denied')
        b.evidence = b.advance(b.evidence, finding='clear')
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        self.assertEqual(b.apply()['outcome'], 'allowed')
        b.seed.policy = b.seed.advance(b.seed.policy, effect='deny')
        self.assertEqual(b.apply('content')['content_result']['outcome'], 'denied')
        self.reject(b, b.envelope('consume-interpretation'))
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        restored = v.Model(b.seed.d.source, b.seed.d.bootstrap,
            b.seed.initial_data_history, b.initial_safety_history, b.m.history(), schemas=v.Schemas())
        self.assertEqual(restored.snapshot(), b.m.snapshot())

    def test_resource_observation_scope_and_behavior_are_not_metadata_grants(self):
        def requested(intent):
            intent['scopes']['network'] = [ext('network-scope')]
            intent['active_behavior'] = ['fetch']
        b = Builder(intent_mutator=requested)
        # The seed policy does not authorize arbitrary active behavior.
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        b.policy = b.advance(b.policy, allowed_behavior=['fetch'],
            allowed_scopes=dict(b.intent['scopes'], network=[]))
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        b.policy = b.advance(b.policy, allowed_scopes=b.intent['scopes'])
        self.assertEqual(b.apply()['outcome'], 'allowed')
        b.evidence = b.advance(b.evidence, usage=dict(b.intent['resources'], cpu_ms=2))
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        b.evidence = b.advance(b.evidence, usage=dict(b.intent['resources'], input_bytes=0))
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        self.assertEqual(b.apply()['outcome'], 'unresolved')

    def test_omitted_closure_wrong_observation_and_hidden_uncertainty_fail(self):
        b = Builder(intent_mutator=embedded_child)
        b.evidence = b.advance(b.evidence, coverage=[b.intent['subject']])
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        b.evidence = b.advance(b.evidence, coverage=b.coverage,
            observed=dict(b.intent['observed'], media='application/octet-stream'))
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        self.reject(b, b.envelope(), 'interpretation-evidence-binding')
        b.evidence = b.advance(b.evidence, observed=b.intent['observed'], omissions=['hidden-member'])
        b.policy = b.advance(b.policy, evidence=[b.evidence])
        self.reject(b, b.envelope(), 'interpretation-uncertainty-hidden')
        self.assertEqual(b.apply(omissions=['hidden-member'])['outcome'], 'unresolved')

    def test_prerequisite_transitive_produced_dependency_and_owner_mismatch(self):
        produced = ext('artifact-scan-decision','being-produced')
        b = Builder(intent_mutator=lambda intent: intent.update(produces=dict(kind=produced['kind'],id=produced['id'])))
        skill = ext('skill-safety-decision','pre-skill')
        base = dict(scope=b.scope,actor=b.actor,valid_from=0,expires_at=100,
            context=b.context,subject=b.intent['subject'],state='active')
        first = b.add('interpretation-prerequisite','skill',dict(base,issuer='BP03R3-SkillSafety',
            decision=skill,dependencies=[produced],outcome='satisfied'))
        second = b.add('interpretation-prerequisite','scan',dict(base,issuer='BP03R3-ArtifactScan',
            decision=produced,dependencies=[b.seed.decision],outcome='passed'))
        refs = v.ordered([first,second]); b.policy = b.advance(b.policy,prerequisites=refs)
        self.reject(b,b.envelope(prerequisites=refs),'interpretation-governance-cycle')
        first = b.advance(first,dependencies=[ext('artifact-scan-decision','missing')])
        b.policy = b.advance(b.policy,prerequisites=[first])
        self.assertEqual(b.apply(prerequisites=[first])['outcome'],'unresolved')
        wrong = b.advance(first,issuer='BP03R3-ArtifactScan',dependencies=[b.seed.decision])
        b.policy = b.advance(b.policy,prerequisites=[wrong])
        self.reject(b,b.envelope(prerequisites=[wrong]),'interpretation-prerequisite-owner')

    def test_intent_recycle_and_uncommitted_source_projection_reject(self):
        b = Builder(); b.apply()
        changed = copy.deepcopy(b.intent); changed['purpose'] = 'other-purpose'
        changed_context = b.advance(b.context,intent=changed)
        self.reject(b,b.envelope(context=changed_context),'interpretation-context-recycle')
        fresh = Builder()
        intent = copy.deepcopy(fresh.intent); intent['observed']['media'] = 'image/png'
        intent['closure'][0]['observed']['media'] = 'image/png'
        changed_context = fresh.advance(fresh.context,intent=intent)
        # Omit the old revision: even before learned identity knowledge, the original
        # operation cannot be rebound to this different protected intent.
        fresh.records = [row for row in fresh.records if row['ref'] != fresh.context]
        self.reject(fresh,fresh.envelope(context=changed_context),'interpretation-intent-binding')

    def test_schema_source_equivalence_and_limits(self):
        schema = v.Schemas().validator.schema
        original = v.s.Schemas().validator.schema
        def expand(value, defs):
            if isinstance(value,dict):
                if set(value) == {'$ref'}: return expand(defs[value['$ref'][8:]],defs)
                return {key:expand(child,defs) for key,child in value.items()}
            if isinstance(value,list): return [expand(child,defs) for child in value]
            return value
        inherited = schema['$defs']['record']['oneOf'][0]
        self.assertEqual(expand(inherited,schema['$defs']),expand(original['$defs']['record'],original['$defs']))
        for operation in ('data','content'):
            definition=schema['$defs'][operation]['properties']['content_request']
            self.assertEqual(expand(definition,schema['$defs']),expand(original['$defs']['request'],original['$defs']))
        self.assertLessEqual((ROOT/'schemas/interpretation_safety.schema.json').stat().st_size,65536)
        b = Builder(); e=b.envelope();e['request']['unexpected']=True
        self.reject(b,self.resign(b,e),'schema')
        e=b.envelope();e['database']['records']=[e['database']['records'][0]]*65
        self.reject(b,e,'row-limit')
        e=b.envelope();e['database']['authorization']={}
        self.reject(b,e)

    def test_truncated_referenced_closure_and_representation_pair_fail_closed(self):
        def referenced(intent):
            embedded_child(intent)
            child=next(node for node in intent['closure'] if node['parent'] is not None)
            child['relation']='referenced';child['state']='unreachable'
            intent['closure']=v.ordered(intent['closure'])
        b=Builder(intent_mutator=referenced)
        self.assertEqual(b.apply()['outcome'],'unresolved')
        b=Builder();b.policy=b.advance(b.policy,representation_pairs=[])
        self.assertEqual(b.apply()['outcome'],'unresolved')
        for cycle in (False,True):
            def malformed(intent):
                embedded_child(intent)
                child=next(node for node in intent['closure'] if node['parent'] is not None)
                child['parent']=child['subject'] if cycle else ext('interpretation-subject','missing-parent')
                intent['closure']=v.ordered(intent['closure'])
            b=Builder(intent_mutator=malformed)
            self.reject(b,b.envelope(),'interpretation-closure-cycle' if cycle else 'interpretation-parent-missing')



    def test_each_data_boundary_rejects_cached_inner_success_after_successor(self):
        b=Builder();b.apply()
        first=b.envelope('data');r1=b.m.apply(first);b.sync()
        h1=r1['content_result']['data_result']['decision']
        second=b.envelope('data');dq=second['request']['content_request']['data_request']
        dq.update(idempotency='handling-successor',expected=h1)
        r2=b.m.apply(self.resign(b,second));b.sync()
        h2=r2['content_result']['data_result']['decision'];b.seed.d.handling=h2
        self.assertNotEqual(h1,h2)
        self.assertEqual(b.m._safety._data._handling[c.slot(b.seed.d.b.op)],h2)
        self.assertEqual(b.m.apply(first),r1)  # Explicit historical outer replay only.
        for content_cached in (True,False):
            inner=copy.deepcopy(first['request']['content_request'])
            if not content_cached: inner['idempotency']='new-content-wrapper-for-old-handling'
            self.reject(b,b.envelope('data',content_request=inner),'historical-consumption-not-fresh')
        auth_first=b.envelope('data',data_op='authorize')
        a1=b.m.apply(auth_first)['content_result']['data_result']['authorization'];b.sync()
        auth_second=copy.deepcopy(auth_first)
        q=auth_second['request'];q['idempotency']='outer-auth-successor'
        cq=q['content_request'];cq['idempotency']='content-auth-successor'
        dq=cq['data_request'];dq['idempotency']='data-auth-successor'
        dq['authorization_request'].update(idempotency='auth-successor',expected=a1)
        a2=b.m.apply(self.resign(b,auth_second))['content_result']['data_result']['authorization'];b.sync()
        self.assertNotEqual(a1,a2)
        self.assertEqual(b.m._auth._decisions[c.slot(b.seed.d.b.op)],a2)
        for layer in ('content','data','authorization'):
            inner=copy.deepcopy(auth_first['request']['content_request'])
            if layer!='content': inner['idempotency']='new-content-'+layer
            if layer=='authorization': inner['data_request']['idempotency']='new-data-for-old-auth'
            self.reject(b,b.envelope('data',content_request=inner),'historical-consumption-not-fresh')

    def test_domain_gap_cannot_hide_structural_prerequisite_graph(self):
        produced=ext('skill-safety-decision','produced-during-governance')
        for with_head in (False,True):
            b=Builder(intent_mutator=lambda intent:intent.update(produces=dict(kind=produced['kind'],id=produced['id'])))
            if with_head: b.apply()
            b.seed.policy=b.seed.advance(b.seed.policy,effect='deny')
            self.assertEqual(b.apply('content')['content_result']['outcome'],'denied')
            base=dict(scope=b.scope,actor=b.actor,valid_from=0,expires_at=100,
                issuer='BP03R3-SkillSafety',context=b.context,decision=produced,
                subject=b.intent['subject'],dependencies=[produced],outcome='satisfied',state='active')
            prereq=b.add('interpretation-prerequisite','self',base)
            b.policy=b.advance(b.policy,prerequisites=[prereq])
            self.reject(b,b.envelope(prerequisites=[prereq]),'interpretation-governance-cycle')
            self.reject(b,b.envelope(prerequisites=[]),'interpretation-prerequisite-set-binding')
            # A missing unrelated leaf must not mask a known forbidden branch.
            missing=ext('artifact-scan-decision','missing-leaf')
            prereq=b.advance(prereq,dependencies=v.ordered([missing,produced]))
            b.policy=b.advance(b.policy,prerequisites=[prereq])
            self.reject(b,b.envelope(prerequisites=[prereq]),'interpretation-governance-cycle')



CASES = {
    'exact-current-mode-predicate': 'test_current_allowed_is_exact_mode_predicate_only',
    'directed-model-read': 'test_directed_model_read_uses_actual_content_data_and_authorization',
    'mode-and-extension-isolation': 'test_modes_and_governed_extension_stay_independent_predicates',
    'negative-successor': 'test_negative_successor_revokes_old_positive_without_dispatch',
    'policy-unknown-and-inspection-uncertainty': 'test_policy_unknown_and_evidence_uncertainty_do_not_allow',
    'nonmodel-read-rejected': 'test_nonmodel_mode_cannot_delegate_guarded_read',
    'canonical-request-sets': 'test_request_sets_are_canonical_before_initial_and_successor_issue',
    'unowned-context-cannot-occupy-head': 'test_owner_mismatch_and_missing_context_do_not_occupy_head',
    'resource-ceiling': 'test_resource_ceiling_is_unresolved',
    'complete-embedded-closure': 'test_complete_embedded_closure_is_exactly_covered',
    'incomplete-closure-and-trait': 'test_incomplete_closure_and_unapproved_trait_never_allow',
    'protected-prerequisite-cycle': 'test_protected_prerequisite_dependency_and_cycle',
    'nested-consume-cache-bypass': 'test_fresh_outer_consume_cannot_reuse_nested_content_consume',
    'nested-consume-late-atomicity': 'test_failure_after_nested_consume_is_fully_atomic',
    'context-and-mode-swap': 'test_consumer_mode_and_context_cannot_be_swapped',
    'unknown-mode-and-wrapper-bypass': 'test_unknown_mode_without_policy_and_content_wrapper_bypass',
    'handling-decision-rebind': 'test_new_positive_decision_cannot_rebind_existing_handling',
    'produced-governance-cycle': 'test_direct_produced_decision_dependency_is_cycle',
    'detached-history-and-damaged-head': 'test_detached_history_keeps_head_and_damaged_head_stops_successor',
    'cas-idempotency-expiry': 'test_cas_idempotency_and_expiry_are_independent_guards',
    'upstream-current-drift': 'test_current_content_and_evidence_drift_invalidate_positive',
    'resource-scope-behavior': 'test_resource_observation_scope_and_behavior_are_not_metadata_grants',
    'complete-coverage-and-uncertainty': 'test_omitted_closure_wrong_observation_and_hidden_uncertainty_fail',
    'prerequisite-graph-ownership': 'test_prerequisite_transitive_produced_dependency_and_owner_mismatch',
    'intent-source-nonreuse': 'test_intent_recycle_and_uncommitted_source_projection_reject',
    'schema-source-and-bounds': 'test_schema_source_equivalence_and_limits',
    'unreachable-closure-and-format': 'test_truncated_referenced_closure_and_representation_pair_fail_closed',
    'all-data-layers-cache-currentness': 'test_each_data_boundary_rejects_cached_inner_success_after_successor',
    'structural-graph-before-domain-gaps': 'test_domain_gap_cannot_hide_structural_prerequisite_graph',
}


def run_cases():
    cases = json.loads((ROOT / 'fixtures/cases.json').read_text())['cases']
    results = []
    for item in cases:
        name, method = item['name'], CASES[item['test']]
        case = ContractTests(method)
        outcome = unittest.TestResult()
        case.run(outcome)
        if outcome.errors or outcome.failures or not outcome.wasSuccessful():
            raise AssertionError(name + ': ' + repr(outcome.errors + outcome.failures))
        results.append(dict(name=name, passed=True))
    return dict(cases=results, scenarios=len(results), fixture_conformant=True,
                contract_issued=False, **v.NO_GRANTS)


if __name__ == '__main__':
    unittest.main()
