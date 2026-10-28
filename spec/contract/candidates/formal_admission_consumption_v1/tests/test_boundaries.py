"""CT67 owner and proof-boundary regressions without claiming live Gate success."""
import copy
import tempfile
import unittest
from pathlib import Path

import validate_formal_consumption as v
from fixtures import CHECKS, formal_fixture, kernel_fixture


class UnavailableProofTests(unittest.TestCase):
    def setUp(self):
        self.native = formal_fixture.Builder(owner_id=v.owner_id('unavailable'))
        self.model = v.Model(self.native.config, self.native.config['policy'])
        self.native.model = self.model._owner

    def envelope(self, **kwargs):
        return self.native.envelope(**kwargs)

    def observe(self, envelope):
        return self.model.observe(envelope, freeze=None, module=None)

    def apply(self, envelope, receipt, *, fail_at=None):
        return self.model.apply(envelope, receipt, freeze=None, module=None,
                                fail_at=fail_at)

    def test_missing_both_proofs_is_unknown_even_with_protected_refusal(self):
        envelope = self.envelope(outcomes={'security': 'refuse'})
        observation = self.observe(envelope)
        self.assertEqual(observation['payload']['proof']['freeze_status'], 'unknown')
        self.assertEqual(observation['payload']['proof']['module_status'], 'unknown')
        result = self.apply(envelope, observation['ref'])
        self.assertEqual(self.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertFalse(result['fixture_admitted'])
        self.assertFalse(result['fixture_denied'])
        self.assertEqual(len(self.model.history()), 2)
        for key in v.f.NO_GRANTS:
            self.assertFalse(result[key], key)

    def test_exact_idempotency_replay_is_historical_and_conflict_rejected(self):
        envelope = self.envelope()
        observation = self.observe(envelope)
        first = self.apply(envelope, observation['ref'])
        before = self.model.history()
        replay = self.apply(envelope, observation['ref'])
        self.assertEqual(replay['decision'], first['decision'])
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_admitted'])
        self.assertEqual(self.model.history(), before)
        changed = copy.deepcopy(envelope)
        changed['request']['now'] += 1
        with self.assertRaises(v.ERRORS):
            self.apply(changed, observation['ref'])
        self.assertEqual(self.model.history(), before)

    def test_staged_faults_keep_observation_and_commit_exactly_once(self):
        envelope = self.envelope()
        observation = self.observe(envelope)
        before = self.model.history()
        with self.assertRaises(v.f.SimulatedCrash) as crash:
            self.apply(envelope, observation['ref'], fail_at='before_commit')
        self.assertFalse(crash.exception.committed)
        self.assertEqual(self.model.history(), before)
        with self.assertRaises(v.f.SimulatedCrash) as crash:
            self.apply(envelope, observation['ref'], fail_at='after_commit')
        self.assertTrue(crash.exception.committed)
        self.assertEqual(len(self.model.history()), len(before) + 1)
        replay = self.apply(envelope, observation['ref'])
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_admitted'])
        self.assertEqual(len(self.model.history()), len(before) + 1)

    def test_reconstruction_and_owned_corruption_are_distinct(self):
        envelope = self.envelope()
        observation = self.observe(envelope)
        self.apply(envelope, observation['ref'])
        archived = self.model.history()
        rebuilt = v.Model(self.native.config, self.native.config['policy'], archived)
        self.assertEqual(rebuilt.snapshot(), self.model.snapshot())
        external = rebuilt.snapshot()
        external['events'].clear()
        self.assertEqual(rebuilt.history(), archived)
        rebuilt._events.pop()
        with self.assertRaises(v.ERRORS):
            rebuilt.history()

    def test_wrong_live_reader_type_never_becomes_usable_observation(self):
        envelope = self.envelope()
        before = self.model.history()
        with self.assertRaises(v.ERRORS):
            self.model.observe(envelope, freeze={}, module=None)
        with self.assertRaises(v.ERRORS):
            self.model.observe(envelope, freeze=None, module={})
        self.assertEqual(self.model.history(), before)

    def test_old_receipt_cannot_authorize_new_command(self):
        first = self.envelope()
        old = self.observe(first)
        second = self.envelope()
        latest = self.observe(second)
        self.assertNotEqual(latest['ref'], old['ref'])
        before = self.model.history()
        with self.assertRaises(v.ERRORS):
            self.apply(first, old['ref'])
        self.assertEqual(self.model.history(), before)
        result = self.apply(second, latest['ref'])
        self.assertEqual(self.model.resolve(result['decision'])['outcome'], 'unresolved')

    def test_current_head_cas_rejects_stale_absence_after_observation(self):
        first = self.envelope()
        old = self.observe(first)
        self.apply(first, old['ref'])
        self.native.model = self.model._owner
        stale = self.envelope(expected=None)
        observed = self.observe(stale)
        before = self.model.history()
        with self.assertRaises(v.ERRORS):
            self.apply(stale, observed['ref'])
        self.assertEqual(self.model.history(), before)

    def test_actual_unissued_module_gate_is_unknown_with_owned_cut(self):
        CHECKS.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct67-tests-', dir=CHECKS) as temporary:
            subject_fixture = kernel_fixture.subject_fixture
            old = subject_fixture.TEMP_ROOT
            subject_fixture.TEMP_ROOT = Path(temporary)
            try:
                package = subject_fixture.Builder()
            finally:
                subject_fixture.TEMP_ROOT = old
            try:
                gate = kernel_fixture.gate_fixture.Builder(
                    package, 'ModuleAdmissionGate', create_model=False)
                config = copy.deepcopy(gate.config)
                for name in ('actor', 'scope', 'lineage'):
                    config[name] = copy.deepcopy(self.native.config[name])
                owner = v.g.Model(config)
                bundle = dict(adapter=v.trust.GateAdapter(owner), receipt=None,
                              sources={}, live={})
                self.model = v.Model(self.native.config, config['purpose'])
                self.native.model = self.model._owner
                envelope = self.envelope()
                observation = self.model.observe(envelope, freeze=None, module=bundle)
                proof = observation['payload']['proof']
                self.assertEqual(proof['module_status'], 'unknown')
                self.assertIn('module:missing-current-gate', proof['issues'])
                self.assertIn('module-gate', proof['cuts'])
                result = self.model.apply(envelope, observation['ref'],
                                          freeze=None, module=bundle)
                self.assertEqual(self.model.resolve(result['decision'])['outcome'], 'unresolved')
                self.assertFalse(result['fixture_admitted'])
                self.assertEqual(len(self.model.history()), 2)
                for name in v.f.NO_GRANTS:
                    self.assertFalse(result[name], name)

                foreign_purpose = copy.deepcopy(config)
                foreign_purpose['purpose'] = kernel_fixture.gate_fixture.ref(
                    'assessment-purpose', 'foreign-purpose')
                for label, wrong_config in (('principal', gate.config),
                                            ('purpose', foreign_purpose)):
                    with self.subTest(label=label):
                        root = v.Model(self.native.config, config['purpose'])
                        self.native.model = root._owner
                        envelope = self.envelope()
                        other = dict(bundle, adapter=v.trust.GateAdapter(
                            v.g.Model(wrong_config)))
                        with self.assertRaises(v.ERRORS) as caught:
                            root.observe(envelope, freeze=None, module=other)
                        self.assertEqual(caught.exception.code, 'bp05-context')
                        self.assertEqual(root.history(), [])
            finally:
                package.__exit__(None, None, None)

    def test_bounded_observation_never_commits_an_unreadable_owner(self):
        rejection = None
        before = self.model.history()
        for _ in range(25):
            envelope = self.envelope()
            try:
                self.observe(envelope)
            except v.ERRORS as error:
                rejection = error.code
                self.assertEqual(self.model.history(), before)
                break
            try:
                readable = self.model.history()
            except v.ERRORS as error:
                self.fail('successful observe committed unreadable owner at event '
                          + str(len(self.model._events)) + ': ' + error.code)
            self.assertEqual(len(readable), len(before) + 1)
            before = readable
        self.assertIn(rejection, ('history-limit', 'aggregate-nodes', 'aggregate-size'))
        self.model.snapshot()

        with self.assertRaises(v.ERRORS) as caught:
            v.raw([0] * 200001)
        self.assertEqual(caught.exception.code, 'aggregate-nodes')

    def test_registered_noninternal_surface_cannot_enter_fixture_manifest(self):
        native = formal_fixture.ct39.Builder(purpose='formal', initialize=False)
        definition = native.definition_row(dependencies=[],
            contract_interfaces=[formal_fixture.ext('contract-interface', 'one')])
        self.assertEqual(native.decision(native.define(row=definition)), 'registered')
        package, _unused = native.package_rows(dependencies=[])
        self.assertEqual(native.decision(native.package(rows=(package, []))), 'registered')
        proof = dict(config=native.cfg, history=native.m.history())
        with self.assertRaises(v.ERRORS) as caught:
            v.manifest(proof, native.packages['1'])
        self.assertEqual(caught.exception.code, 'internal-fixture-classification')


if __name__ == '__main__':
    unittest.main()
