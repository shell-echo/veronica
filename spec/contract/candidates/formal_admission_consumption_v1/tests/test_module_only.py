"""Real CT52 Module Gate consumption without claiming Kernel freeze."""
import copy
import unittest

import validate_formal_consumption as v
from fixtures import ModuleOnlyHarness, kernel_fixture


class ModuleOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = ModuleOnlyHarness()
        cls.addClassCleanup(cls.h.close)
        cls.subject = copy.deepcopy(cls.h.formal.subject)
        cls.native_module = cls.h.formal.mod

    def setUp(self):
        h = self.h
        h.formal.subject = copy.deepcopy(self.subject)
        h.formal.mod = self.native_module
        h.module_evidence.key_state = 'current'
        h.model = v.Model(h.formal.config, h.module_adapter.model.config['purpose'])
        h.formal.model = h.model._owner
        h.formal.seq = 0

    def test_current_module_gate_is_insufficient_without_actual_freeze(self):
        h = self.h
        envelope = h.envelope()
        observation = h.model.observe(envelope, freeze=None, module=h.module)
        self.assertEqual(observation['payload']['proof']['module_status'], 'permit')
        self.assertEqual(observation['payload']['proof']['freeze_status'], 'unknown')
        result = h.model.apply(envelope, observation['ref'], freeze=None, module=h.module)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertFalse(result['fixture_admitted'])
        for name in v.f.NO_GRANTS:
            self.assertFalse(result[name], name)

    def test_immutable_module_aliases_require_actual_package_and_assessment(self):
        h = self.h
        wrong = {
            'contract': (v.alias('contract-interface', h.kernel_ref),
                         'module-kernel-contract'),
            'environment': (v.alias('environment-revision', h.kernel_ref),
                            'assessment-environment'),
            'freeze': (v.alias('kernel-freeze-decision', h.kernel_ref),
                       'module-result-freeze'),
        }
        for field, (replacement, code) in wrong.items():
            with self.subTest(field=field):
                h.model = v.Model(h.formal.config, h.module_adapter.model.config['purpose'])
                h.formal.model = h.model._owner
                h.formal.seq = 0
                body = copy.deepcopy(self.subject['payload'])
                body[field] = replacement
                h.formal.subject = v.f.c.record('formal-admission-subject',
                                                h.formal.config['owner_id'], body)
                envelope = h.envelope()
                before = h.model.history()
                with self.assertRaises(v.ERRORS) as caught:
                    h.model.observe(envelope, freeze=None, module=h.module)
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(h.model.history(), before)

    def test_current_trust_loss_is_retained_over_historical_positive(self):
        h = self.h
        envelope = h.envelope()
        positive = h.model.observe(envelope, freeze=None, module=h.module)
        self.assertEqual(positive['payload']['proof']['module_status'], 'permit')
        h.module_evidence.key_state = 'revoked'
        try:
            adverse = h.model.observe(envelope, freeze=None, module=h.module)
            self.assertEqual(adverse['payload']['proof']['module_status'], 'unknown')
            self.assertNotEqual(adverse['ref'], positive['ref'])
            self.assertIn('module-gate', adverse['payload']['proof']['cuts'])
            outcome = h.model.apply(envelope, adverse['ref'], freeze=None, module=h.module)
            self.assertEqual(h.model.resolve(outcome['decision'])['outcome'], 'unresolved')
            self.assertFalse(outcome['fixture_admitted'])
        finally:
            h.module_evidence.key_state = 'current'
        before = h.model.history()
        with self.assertRaises(v.ERRORS) as caught:
            h.model.observe(envelope, freeze=None, module=h.module)
        self.assertEqual(caught.exception.code, 'historical-proof-observation')
        self.assertEqual(h.model.history(), before)
        replay = h.model.apply(envelope, adverse['ref'], freeze=None, module=h.module)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_admitted'])
        self.assertEqual(h.model.history(), before)

    def test_actual_policy_revocation_cut_rejects_old_positive_owner_prefix(self):
        h = self.h
        envelope = h.envelope()

        class UnverifiedPolicy:
            def __init__(self):
                self.config = copy.deepcopy(h.module_evidence.policy.model.config)

            @staticmethod
            def history():
                return [{'counterfeit': True}]

        source_key = next(iter(h.module_sources))
        tainted_source = dict(h.module_sources[source_key],
                              policy_model=UnverifiedPolicy())
        unissued = v.trust.GateAdapter(v.g.Model(h.module_adapter.model.config))
        tainted = dict(h.module, adapter=unissued,
                       sources={source_key: tainted_source})
        with self.assertRaises(v.ERRORS) as caught:
            h.model.observe(envelope, freeze=None, module=tainted)
        self.assertEqual(caught.exception.code, 'policy-model-type')
        self.assertEqual(h.model.history(), [])

        foreign = kernel_fixture.policy_fixture.Builder(
            gate='ModuleAdmissionGate', principal='p3')
        foreign.config['purpose'] = copy.deepcopy(
            h.module_evidence.policy.model.config['purpose'])
        wrong_purpose = copy.deepcopy(h.module_evidence.policy.model.config)
        wrong_purpose['purpose'] = kernel_fixture.policy_fixture.ref(
            'assessment-purpose', 'ct67-foreign-purpose')
        for label, cfg in (('principal', foreign.config),
                           ('purpose', wrong_purpose)):
            with self.subTest(label=label):
                source = dict(h.module_sources[source_key], policy_model=
                    kernel_fixture.policy.PolicyModel(cfg))
                unrelated = dict(tainted, sources={source_key: source})
                with self.assertRaises(v.ERRORS) as caught:
                    h.model.observe(envelope, freeze=None, module=unrelated)
                self.assertEqual(caught.exception.code, 'evidence-consumer-context')
                self.assertEqual(h.model.history(), [])

        positive = h.model.observe(envelope, freeze=None, module=h.module)
        self.assertEqual(positive['payload']['proof']['module_status'], 'permit')
        policy = copy.deepcopy(h.module_evidence.policy)
        revoked = policy.apply('revoke', now=h.now)
        self.assertTrue(revoked['applied'])
        source_key = next(iter(h.module_sources))
        source = dict(h.module_sources[source_key], policy_model=policy.model)
        newer = dict(h.module, sources={source_key: source})
        adverse = h.model.observe(envelope, freeze=None, module=newer)
        self.assertEqual(adverse['payload']['proof']['module_status'], 'unknown')
        self.assertEqual(len(adverse['payload']['proof']['cuts']['policy:' + v.digest({
            name: policy.config[name] for name in ('gate', 'scope', 'purpose')})]['journal']),
                         len(policy.model.history()))
        before = h.model.history()
        with self.assertRaises(v.ERRORS) as caught:
            h.model.observe(envelope, freeze=None, module=h.module)
        self.assertEqual(caught.exception.code, 'owner-history-rollback')
        self.assertEqual(h.model.history(), before)

    def test_actual_failed_module_gate_is_refuse_but_missing_freeze_dominates(self):
        failed = ModuleOnlyHarness(module_failed=True)
        self.addCleanup(failed.close)
        envelope = failed.envelope()
        observation = failed.model.observe(envelope, freeze=None, module=failed.module)
        proof = observation['payload']['proof']
        self.assertEqual(proof['module_status'], 'refuse')
        self.assertEqual(proof['freeze_status'], 'unknown')
        self.assertEqual(failed.module_gate_result['payload']['outcome'], 'failed')
        result = failed.model.apply(envelope, observation['ref'],
                                    freeze=None, module=failed.module)
        self.assertEqual(failed.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertFalse(result['fixture_admitted'])
        self.assertFalse(result['fixture_denied'])
        for name in v.f.NO_GRANTS:
            self.assertFalse(result[name], name)

    def test_second_registered_package_cannot_borrow_old_physical_projection(self):
        h = self.h
        second = copy.deepcopy(self.native_module)
        package, _unused = second.package_rows(revision='2',
            raw=b'ct67 second immutable package', dependencies=[])
        self.assertEqual(second.decision(second.package(revision='2', rows=(package, []))),
                         'registered')
        h.formal.mod = second
        body = copy.deepcopy(self.subject['payload'])
        body.update(package=second.packages['2'], source=package['payload']['source'],
                    content_digest=package['payload']['content_digest'])
        h.formal.subject = v.f.c.record('formal-admission-subject',
                                         h.formal.config['owner_id'], body)
        envelope = h.envelope()
        before = h.model.history()
        with self.assertRaises(v.ERRORS) as caught:
            h.model.observe(envelope, freeze=None, module=h.module)
        self.assertEqual(caught.exception.code, 'module-package-projection')
        self.assertEqual(h.model.history(), before)
