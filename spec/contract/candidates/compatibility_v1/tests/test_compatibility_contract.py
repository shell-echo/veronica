"""CT54 finite support predicates and one actual CT53 frozen Kernel chain."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import validate_compatibility as v


CHAIN_SHA = '70603b5a230adc444926675dc4c8c6ec61a8d30072ca68b4591fe3c48ed47f27'
FREEZE_TEST_SHA = 'db2452777912979f3149c5f4a5656dcb42e12693a2b34f6eded7acec8a656363'
sys.modules['validate_freeze'] = v.f
chain_fixture = v.launcher.load_checked('_ct54_kernel_chain_fixture',
    v.f.ROOT / 'tests/kernel_chain.py', CHAIN_SHA)
sys.modules['kernel_chain'] = chain_fixture
freeze_fixture = v.launcher.load_checked('_ct54_freeze_test_fixture',
    v.f.ROOT / 'tests/test_freeze_contract.py', FREEZE_TEST_SHA)
gate_fixture = chain_fixture.gate_fixture
subject_fixture = chain_fixture.subject_fixture
ref = gate_fixture.ref


def reference(kind, name='one', owner='fixture.owner', revision='1'):
    return ref(kind, name, owner, revision)


def support_payload(content, *, mode='first', predecessor=None, status='compatible', rule=None):
    if rule is None:
        rule = (gate_fixture.protected_mapping('CompatibilityEvolutionGate')
                ['compatibility']['rule'] if mode == 'first' else reference('supported-predecessor-rule'))
    relation = []
    if predecessor is not None:
        relation = [dict(predecessor=predecessor, source=reference('application-surface-revision', 'old'),
            direction='backward', decision=reference('compatibility-decision', 'assessed', v.ASSESSOR),
            status=status, migration=reference('migration-policy'),
            coexistence=reference('coexistence-policy'), rollback=reference('rollback-policy'),
            affected_boundaries=v.ordered([reference('affected-authority-boundary', 'storage'),
                                           reference('affected-authority-boundary', 'transport')]))]
    return dict(contract=copy.deepcopy(content['contract']), upgrade=copy.deepcopy(content['upgrade']),
        retirement=copy.deepcopy(content['retirement']),
        runtime_classes=copy.deepcopy(content['runtime_classes']),
        environment_classes=copy.deepcopy(content['environment_classes']), mode=mode, rule=rule,
        predecessors=[] if predecessor is None else [predecessor],
        obligations={name: reference(name + '-obligation', name) for name in
            ('negative-evolution', 'integrity', 'isolation', 'replacement')},
        surfaces=[dict(surface=reference('application-surface', 'stable'),
            tier='application_facing_stable', revision=reference('application-surface-revision', 'stable'),
            errors=reference('error-policy', 'stable'), relations=relation,
            error_behavior=dict(unsupported='reject', unknown='block', expired='block',
                                breaking='return-upstream'))],
        valid_from=0, deprecates_at=5, expires_at=10)


class Builder:
    def __init__(self, content, *, mode='first', predecessor=None, status='compatible'):
        self.schemas = v.Schemas()
        self.payload = support_payload(content, mode=mode, predecessor=predecessor, status=status)
        self.policy = v.support_policy('ct54-support', self.payload, schemas=self.schemas)
        body = copy.deepcopy(content); body['support'] = self.policy['ref']
        self.kernel = v.f.s.make_subject('KernelBaselineRevision', 'ct54-kernel', body)
        self.kernel_ref = v.f.s.subject_ref(self.kernel)
        self.request = self.make_request()

    def make_request(self, *, predecessor=None, action='use', now=2, operation=None):
        surface = self.payload['surfaces'][0]
        relation = surface['relations'][0] if predecessor is not None else None
        return dict(kernel=self.kernel_ref, surface=surface['surface'], tier=surface['tier'],
            revision=surface['revision'], runtime=self.payload['runtime_classes'][0],
            environment=self.payload['environment_classes'][0], action=action,
            predecessor=predecessor, source=relation['source'] if relation else None,
            direction='backward', operation=operation, now=now)

    def assessment(self, request=None, *, status='satisfied', statuses=None, observed_at=None,
                   identity='ct54-assessment'):
        request = request or self.request
        required = v.request_inputs(self.policy, request, self.schemas)[2]
        conditions = v.ordered([dict(input=r, status=(statuses or {}).get(r['id'], status))
                                for r in required])
        return v.assessment_projection(identity, dict(request_digest=v.digest(request),
            scope=gate_fixture.up50.scope(), purpose=reference('assessment-purpose', 'gate-purpose'),
            conditions=conditions, observed_at=request['now'] if observed_at is None else observed_at),
            schemas=self.schemas)

    def operation(self, predecessor, *, action='upgrade', auth='authorized', fence='current',
                  outcome='succeeded', boundary_outcome='succeeded', now=2):
        relation = self.payload['surfaces'][0]['relations'][0]
        return dict(operation=reference('operational-change', owner='BP04 Platform Event and Operability Authority'),
            source=predecessor, target=self.kernel_ref, action=action,
            authorization=reference('operation-authorization-decision', owner='BP03 Authorization Authority'),
            authorization_status=auth,
            fencing=reference('fencing-token', owner='BP04 Resource Authority'), fencing_status=fence,
            checkpoint=reference('operation-checkpoint', owner='BP04 Platform Event and Operability Authority'),
            reconciliation=reference('operation-reconciliation', owner='BP04 Platform Event and Operability Authority'),
            boundaries=v.ordered([dict(boundary=r, outcome=boundary_outcome)
                                  for r in relation['affected_boundaries']]),
            outcome=outcome, observed_at=now)


class CompatibilityUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()
        scratch = v.launcher.REPO / 'plans/contract_foundation/.checks'
        scratch.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(prefix='ct54-light-', dir=scratch)
        cls.addClassCleanup(temp.cleanup)
        old = subject_fixture.TEMP_ROOT
        subject_fixture.TEMP_ROOT = Path(temp.name)
        try:
            package = subject_fixture.Builder()
        finally:
            subject_fixture.TEMP_ROOT = old
        cls.content = copy.deepcopy(package.documents['KernelBaselineRevision']['content'])
        cls.old_ref = copy.deepcopy(package.references['KernelBaselineRevision'])
        package.__exit__(None, None, None)

    def setUp(self): self.b = Builder(self.content)

    def reject(self, call, code=None):
        with self.assertRaises(v.Rejection) as caught: call()
        if code: self.assertEqual(caught.exception.code, code)

    def successor(self, status='compatible'):
        return Builder(self.content, mode='successor', predecessor=self.old_ref, status=status)

    def test_first_baseline_four_independent_obligations(self):
        b = self.b
        self.assertEqual(v.validate_binding(b.policy, b.kernel, b.schemas), b.kernel_ref)
        self.assertEqual(len(b.payload['obligations']), 4)
        self.assertEqual(v.evaluate(b.policy, b.request, b.assessment()), 'supported')
        self.assertEqual(b.kernel['content']['target_declaration'], v.f.s.target_declaration())
        self.assertEqual(b.kernel['content']['qualified_candidates'], [])
        self.assertEqual(v.Consumer(b.policy, b.kernel,
            reference('kernel-freeze-decision', owner=v.f.OWNER)).disposition()['delivery'], 'untransported')

    def test_obligation_unknown_dominates_negative_and_omission_rejects(self):
        b = self.b
        statuses = {'integrity': 'violated', 'isolation': 'unresolved'}
        self.assertEqual(v.evaluate(b.policy, b.request, b.assessment(statuses=statuses)), 'unresolved')
        self.assertEqual(v.evaluate(b.policy, b.request, b.assessment(statuses={'integrity': 'violated'})), 'unsupported')
        bad = b.assessment(); bad['payload']['conditions'].pop()
        bad = v.assessment_projection('missing-obligation', bad['payload'])
        self.reject(lambda: v.evaluate(b.policy, b.request, bad), 'obligation-closure')

    def test_assessment_binding_observation_and_content_integrity(self):
        b = self.b
        stale = b.assessment(observed_at=1)
        self.assertEqual(v.evaluate(b.policy, b.request, stale), 'unresolved')
        changed = copy.deepcopy(b.request); changed['now'] = 3
        self.reject(lambda: v.evaluate(b.policy, changed, b.assessment()), 'assessment-request')
        broken = b.assessment(); broken['payload']['conditions'][0]['status'] = 'violated'
        self.reject(lambda: v.evaluate(b.policy, b.request, broken), 'assessment-integrity')

    def test_runtime_environment_and_support_window(self):
        b = self.b
        for field, role in (('runtime', 'runtime-class'), ('environment', 'environment-class')):
            q = copy.deepcopy(b.request); q[field] = reference(role, 'unlisted')
            self.assertEqual(v.evaluate(b.policy, q, b.assessment(q)), 'unsupported')
        for now in (10, 11):
            q = b.make_request(now=now)
            self.assertEqual(v.evaluate(b.policy, q, b.assessment(q)), 'unresolved')
        q = b.make_request(now=5)
        self.assertEqual(v.evaluate(b.policy, q, b.assessment(q)), 'supported')

    def test_policy_window_rule_and_predecessor_are_closed(self):
        b = self.b
        for mutate, code in (
            (lambda p: p.update(expires_at=5), 'support-window'),
            (lambda p: p.update(mode='successor'), 'baseline-predecessors'),
            (lambda p: p.update(rule=reference('supported-predecessor-rule')), 'reference-role'),
            (lambda p: p.update(obligations={**p['obligations'], 'integrity': reference('other')}), 'reference-role')):
            p = copy.deepcopy(b.payload); mutate(p)
            self.reject(lambda p=p: v.support_policy('wrong', p), code)

    def test_kernel_binding_and_zero_public_targets(self):
        b = self.b
        for field, value in (
            ('support', reference('support-policy', 'other', v.OWNER)),
            ('upgrade', reference('upgrade-policy', 'other')),
            ('runtime_classes', [reference('runtime-class', 'other')]),
            ('qualified_candidates', [reference('qualified-extension-port-candidate')])):
            bad = copy.deepcopy(b.kernel); bad['content'][field] = value
            self.reject(lambda bad=bad: v.validate_binding(b.policy, bad, b.schemas))

    def test_tier_and_error_behavior_cannot_claim_new_public_contract(self):
        for tier in ('public_extension_stable', 'internal_governed', 'persistent_internal',
                     'experimental', 'adapter_private'):
            p = copy.deepcopy(self.b.payload); p['surfaces'][0]['tier'] = tier
            self.reject(lambda p=p: v.support_policy('wrong-tier', p), 'stable-tier-zero-public-targets')
        p = copy.deepcopy(self.b.payload); p['surfaces'][0]['error_behavior']['unknown'] = 'permit'
        self.reject(lambda: v.support_policy('bad-errors', p), 'schema-support')

    def test_successor_direction_and_exact_predecessor_coverage(self):
        b = self.successor()
        q = b.make_request(predecessor=self.old_ref)
        self.assertEqual(v.evaluate(b.policy, q, b.assessment(q)), 'supported')
        bad = copy.deepcopy(q); bad['direction'] = 'forward'
        self.reject(lambda: v.request_inputs(b.policy, bad, b.schemas), 'explicit-compatible-relation')
        p = copy.deepcopy(b.payload); p['surfaces'][0]['relations'] = []
        self.reject(lambda: v.support_policy('omitted', p), 'supported-predecessor-coverage')
        p = copy.deepcopy(b.payload); p['surfaces'][0]['relations'].append(copy.deepcopy(p['surfaces'][0]['relations'][0]))
        self.reject(lambda: v.support_policy('duplicate', p))

    def test_unknown_or_breaking_relation_blocks_whole_policy(self):
        for relation_status, expected in (('unknown', 'unresolved'), ('breaking', 'unsupported')):
            b = self.successor(relation_status)
            q = b.make_request()  # Caller cannot evade policy by omitting predecessor.
            self.assertEqual(v.evaluate(b.policy, q, b.assessment(q)), expected)
            self.assertEqual(v.policy_action(b.policy, expected),
                             'return-upstream' if relation_status == 'breaking' else 'block')
            for a in (b.assessment(q, observed_at=1), b.assessment(q, status='unresolved')):
                result = v.evaluate(b.policy, q, a)
                self.assertEqual(result, 'unresolved')
                self.assertEqual(v.policy_action(b.policy, result), 'block')

    def test_stale_assessment_latches_before_any_freeze_read(self):
        b = self.b; freeze = reference('kernel-freeze-decision', owner=v.f.OWNER)
        consumer = v.Consumer(b.policy, b.kernel, freeze)
        assessment = b.assessment(observed_at=1)
        required = v.current_inputs(b.policy, b.request, assessment, freeze)
        cut = dict(rows=v.ordered([dict(required=r, issuer=r['owner'], serial='1',
            state='current', current=r) for r in required]), observed_at=2, valid_from=0, expires_at=10)
        # Genuine but unissued CT53 owner: no positive freeze or fake Gate needed
        # to stop on an independently invalid compatibility input.
        owner = freeze_fixture.Builder(b.kernel).model
        live = dict(freeze_model=owner, freeze_receipt=None, adapter=None,
                    gate_receipt=None, sources=None, live=None)
        result = consumer.consume(b.request, assessment, cut, **live)
        self.assertEqual(result['status'], 'unresolved'); self.assertTrue(result['stopped'])
        self.assertEqual(result['policy_action'], 'block')
        self.assertEqual(result['continuation'], 'narrow-and-reconcile')
        self.reject(lambda: consumer.consume(b.request, b.assessment(), cut, **live), 'chain-invalidated')

    def test_successor_operation_requires_current_authority_and_complete_boundaries(self):
        b = self.successor(); q = b.make_request(predecessor=self.old_ref, action='upgrade',
            operation=b.operation(self.old_ref))
        self.assertEqual(v.evaluate(b.policy, q, b.assessment(q)), 'supported')
        for field, value, expected in (
            ('authorization_status', 'denied', 'unsupported'),
            ('authorization_status', 'unresolved', 'unresolved'),
            ('fencing_status', 'stale', 'unsupported'),
            ('fencing_status', 'unknown', 'unresolved'),
            ('outcome', 'failed', 'unsupported'),
            ('outcome', 'unknown', 'unresolved')):
            changed = copy.deepcopy(q); changed['operation'][field] = value
            self.assertEqual(v.evaluate(b.policy, changed, b.assessment(changed)), expected)
        partial = copy.deepcopy(q); partial['operation']['boundaries'][0]['outcome'] = 'unknown'
        self.assertEqual(v.evaluate(b.policy, partial, b.assessment(partial)), 'unresolved')
        omitted = copy.deepcopy(q); omitted['operation']['boundaries'].pop()
        self.reject(lambda: v.request_inputs(b.policy, omitted, b.schemas), 'affected-boundary-closure')

    def test_operation_source_target_action_and_owner(self):
        b = self.successor(); q = b.make_request(predecessor=self.old_ref, action='rollback',
            operation=b.operation(self.old_ref, action='rollback'))
        self.assertEqual(v.evaluate(b.policy, q, b.assessment(q)), 'supported')
        for field, value in (('source', b.kernel_ref), ('target', self.old_ref),
                             ('action', 'upgrade')):
            bad = copy.deepcopy(q); bad['operation'][field] = value
            self.reject(lambda bad=bad: v.request_inputs(b.policy, bad, b.schemas), 'operation-chain')
        bad = copy.deepcopy(q); bad['operation']['fencing']['owner'] = 'other-owner'
        self.reject(lambda: v.request_inputs(b.policy, bad, b.schemas), 'reference-role')

    def test_historical_predecessor_is_not_a_current_authority_cut(self):
        b = self.successor(); q = b.make_request(predecessor=self.old_ref)
        assessment = b.assessment(q)
        current = v.current_inputs(b.policy, q, assessment,
            reference('kernel-freeze-decision', owner=v.f.OWNER))
        self.assertNotIn(self.old_ref, current)
        self.assertNotIn(q['source'], current)
        self.assertIn(b.policy['ref'], current)
        self.assertIn(assessment['ref'], current)

    def test_historical_surface_revision_does_not_conflict_with_current_revision(self):
        b = self.successor()
        surface = copy.deepcopy(b.payload['surfaces'][0]); old = surface['revision']
        current_revision = reference(old['kind'], old['id'], old['owner'], '2')
        surface['revision'] = current_revision
        surface['relations'][0]['source'] = old
        p = copy.deepcopy(b.payload); p['surfaces'] = [surface]
        policy = v.support_policy('ct54-two-revisions', p)
        self.assertIn(old, v.references(policy))
        self.assertIn(current_revision, v.references(policy))
        b.policy = policy; b.payload = p
        q = b.make_request(predecessor=self.old_ref)
        required = v.current_inputs(policy, q, b.assessment(q),
            reference('kernel-freeze-decision', owner=v.f.OWNER))
        self.assertIn(current_revision, required)
        self.assertNotIn(old, required)

    def test_current_cut_closure_issuer_equivocation_and_rollback_component(self):
        # This exercises the CT53-derived local source cut, not a live Freeze consumption.
        b = self.b; freeze = reference('kernel-freeze-decision', owner=v.f.OWNER)
        consumer = v.Consumer(b.policy, b.kernel, freeze)
        assessment = b.assessment()
        required = v.current_inputs(b.policy, b.request, assessment, freeze)
        def cut(serial='3'):
            return dict(rows=v.ordered([dict(required=r, issuer=r['owner'], serial=serial,
                state='current', current=r) for r in required]),
                observed_at=2, valid_from=0, expires_at=10)
        missing = cut(); missing['rows'].pop()
        self.reject(lambda: consumer._current(missing, required, 2), 'source-closure')
        issuer = cut(); issuer['rows'][0]['issuer'] = 'wrong-owner'
        self.reject(lambda: consumer._current(issuer, required, 2), 'source-issuer')
        self.assertTrue(consumer._current(cut(), required, 2))
        before = copy.deepcopy(consumer._cuts)
        equivocated = cut(); equivocated['rows'][0].update(state='revoked')
        self.reject(lambda: consumer._current(equivocated, required, 2), 'source-equivocation')
        self.assertEqual(consumer._cuts, before)
        self.assertFalse(consumer._current(cut('2'), required, 2))
        self.assertEqual(consumer._cuts, before)

    def test_immutable_policy_and_consumer_detached_fields(self):
        b = self.b; freeze = reference('kernel-freeze-decision', owner=v.f.OWNER)
        consumer = v.Consumer(b.policy, b.kernel, freeze)
        b.policy['payload']['mode'] = 'successor'
        self.assertEqual(consumer.policy['payload']['mode'], 'first')
        for attr in ('policy', 'kernel', 'freeze'):
            value = getattr(consumer, attr)
            if attr == 'policy': value['ref']['id'] = 'tampered'
            else: value['digest'] = 'sha256:' + '0' * 64
        self.assertEqual(consumer.policy['payload']['mode'], 'first')
        self.assertEqual(consumer.kernel, b.kernel_ref)
        self.assertEqual(consumer.freeze, freeze)
        self.assertFalse(consumer.disposition()['stopped'])
        for name, value in v.NO_GRANTS.items(): self.assertEqual(consumer.disposition()[name], value)

    def test_strict_json_time_digest_and_unknown_field(self):
        b = self.b
        for bad in (True, 2.5, -1):
            q = copy.deepcopy(b.request); q['now'] = bad
            self.reject(lambda q=q: v.evaluate(b.policy, q, b.assessment()))
        row = copy.deepcopy(b.policy); row['payload']['surfaces'][0]['future_permission'] = True
        self.reject(lambda: v.evaluate(row, b.request, b.assessment()))
        row = copy.deepcopy(b.policy); row['ref']['digest'] += '\n'
        self.reject(lambda: v.evaluate(row, b.request, b.assessment()))


class CompatibilityIntegrationTests(unittest.TestCase):
    """Expensive physical nine-Gate chain. The parent runs this once per final suite."""
    @classmethod
    def setUpClass(cls):
        scratch = v.launcher.REPO / 'plans/contract_foundation/.checks'
        scratch.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(prefix='ct54-integration-', dir=scratch)
        cls.addClassCleanup(temp.cleanup)
        captured = {}
        original = subject_fixture.Builder.add

        def add_support(builder, branch, content):
            if branch == 'KernelBaselineRevision':
                payload = support_payload(content)
                captured['policy'] = v.support_policy('ct54-real-support', payload)
                content = dict(content, support=captured['policy']['ref'])
            return original(builder, branch, content)

        with patch.object(subject_fixture.Builder, 'add', add_support):
            chain = chain_fixture.KernelChain(Path(temp.name))
        cls.addClassCleanup(chain.close)
        cls.chain = chain
        cls.policy = captured['policy']
        cls.kernel = copy.deepcopy(chain.package.documents['KernelBaselineRevision'])
        cls.proof = v.f.gate_projection(chain.adapter, chain.receipt, 2, chain.sources, **chain.live)
        cls.freeze_builder = freeze_fixture.Builder(cls.kernel, cls.proof)
        b = cls.freeze_builder
        live = cls.freeze_live()
        issue = b.model.apply(b.envelope(), **live)
        assert issue['status'] == 'frozen'
        cls.freeze_decision = issue['decision']
        cls.freeze_receipt = b.model.apply(b.envelope('inspect'), **live)['receipt']

    @classmethod
    def freeze_live(cls):
        return dict(adapter=cls.chain.adapter, receipt=cls.chain.receipt,
                    sources=cls.chain.sources, live=cls.chain.live)

    def cut(self, request, assessment, *, state='current', serial='1'):
        required = v.current_inputs(self.policy, request, assessment, self.freeze_decision)
        return dict(rows=v.ordered([dict(required=r, issuer=r['owner'], serial=serial,
            state=state, current=r if state in ('current', 'revoked') else None) for r in required]),
            observed_at=request['now'], valid_from=0, expires_at=10)

    def request_and_assessment(self):
        b = Builder(self.kernel['content'])
        # Use the policy/Kernel identities physically consumed by CT53, not b's test identities.
        b.policy = self.policy; b.payload = self.policy['payload']
        b.kernel_ref = v.f.s.subject_ref(self.kernel)
        request = b.make_request()
        assessment = b.assessment(request, identity='ct54-real-assessment')
        return request, assessment

    def test_real_freeze_current_consumption_and_revocation(self):
        request, assessment = self.request_and_assessment()
        consumer = v.Consumer(self.policy, self.kernel, self.freeze_decision)
        live = dict(freeze_model=self.freeze_builder.model, freeze_receipt=self.freeze_receipt,
                    adapter=self.chain.adapter, gate_receipt=self.chain.receipt,
                    sources=self.chain.sources, live=self.chain.live)
        out = consumer.consume(request, assessment, self.cut(request, assessment), **live)
        self.assertEqual(out['status'], 'supported'); self.assertFalse(out['stopped'])
        self.assertEqual(out['policy_action'], 'within-support-window')
        self.assertEqual(out['delivery'], 'untransported')
        for name, value in v.NO_GRANTS.items(): self.assertEqual(out[name], value)
        stale = copy.deepcopy(assessment['payload']); stale['observed_at'] = 1
        stale = v.assessment_projection('ct54-stale-assessment', stale)
        stale_consumer = v.Consumer(self.policy, self.kernel, self.freeze_decision)
        result = stale_consumer.consume(request, stale, self.cut(request, stale), **live)
        self.assertEqual(result['status'], 'unresolved'); self.assertTrue(result['stopped'])
        with self.assertRaises(v.Rejection):
            stale_consumer.consume(request, assessment, self.cut(request, assessment), **live)
        # A failed current projection latches a local stop and cannot be retried into success.
        drifted = v.Consumer(self.policy, self.kernel, self.freeze_decision)
        unknown = self.cut(request, assessment, state='unknown')
        self.assertEqual(drifted.consume(request, assessment, unknown, **live)['status'], 'unresolved')
        self.assertTrue(drifted.disposition()['stopped'])
        with self.assertRaises(v.Rejection) as stopped:
            drifted.consume(request, assessment, self.cut(request, assessment, serial='2'), **live)
        self.assertEqual(stopped.exception.code, 'chain-invalidated')
        old = self.freeze_builder.model.resolve(self.freeze_decision)
        self.freeze_builder.model.apply(self.freeze_builder.envelope('revoke'))
        for existing in (consumer, v.Consumer(self.policy, self.kernel, self.freeze_decision)):
            with self.assertRaises(v.Rejection):
                existing.consume(request, assessment, self.cut(request, assessment, serial='2'), **live)
            self.assertTrue(existing.disposition()['stopped'])
        self.assertEqual(self.freeze_builder.model.resolve(self.freeze_decision), old)


LIGHT_CASES = tuple('CompatibilityUnitTests.' + name for name in
    unittest.defaultTestLoader.getTestCaseNames(CompatibilityUnitTests))


def run_cases():
    catalog = v.f.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    v.need([row['id'] for row in catalog] == list(LIGHT_CASES), 'fixture-case-closure')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CompatibilityUnitTests)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    v.need(result.wasSuccessful(), 'fixture-failure')
    return dict(scenarios=len(LIGHT_CASES), passed=result.testsRun, **v.NO_GRANTS)
