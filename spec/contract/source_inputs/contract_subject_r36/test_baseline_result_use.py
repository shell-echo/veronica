from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36.model import Evidence
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import (
    test_baseline_predecessors, test_baseline_result_store, test_dependency_lock_predecessor,
    test_gate_applicability, test_gate_definition, test_gate_policy,
)
from .baseline_predecessors import PURPOSE as ARTIFACT_PURPOSE
from .baseline_result_use import (
    IntegrationComponent, IntegrationRevision, UseObservation, PURPOSE, compare_current_baseline, content_digest,
)
from .dependency_lock_predecessor import PURPOSE as LOCK_PURPOSE
from .gate_definition import SelectedRules
from .test_subject import REPO


def seal(value):
    return replace(value, reference=replace(value.reference, digest=content_digest(value)))


class BaselineResultUseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_baseline_result_store.BaselineResultHistory.setUpClass()

    def setUp(self):
        self.history = test_baseline_result_store.BaselineResultHistory()
        self.history.setUp()
        self.addCleanup(self.history.doCleanups)
        self.fixture = fixture = self.history.fixture
        self.options = self.history.prepare('first')
        self.receipt = self.history.store.record(**self.options)
        self.candidate = self.receipt.change.candidate
        self.case = case = fixture.case
        self.reader = ref('Fixture integration result authority', 'integration-issuer')
        self.lineage = fixture.lineage
        case.reader = self.reader
        definition = test_gate_definition.GateDefinitionTest().definition('PlatformIntegrationGate')
        rules = replace(definition.rules, result_issuer=self.reader)
        definition = test_gate_definition.seal(replace(definition, rules=rules))
        self.integration_gate = replace(fixture.gate, definition=definition, selected=definition,
                                        rules=SelectedRules(definition.gate, definition.contract, rules))
        self.integration = seal(IntegrationRevision(
            ref('Application integration authority', 'integration'), fixture.baseline.reference,
            tuple(IntegrationComponent(component.reference, (ref('Fixture Interface', component.reference.identity),))
                  for component in fixture.baseline.components),
            (ref('Fixture Configuration', 'configuration'),), ref('Fixture State', 'compatible-state'),
            ref('Fixture Migration', 'compatible-migration'),
        ))
        self.use = seal(UseObservation(
            ref(self.candidate.issuer.owner, 'integration-baseline-use'), self.candidate.issuer,
            definition.reference, self.integration.reference, fixture.baseline.reference, fixture.baseline.contract,
            fixture.baseline.lock, self.candidate.reference, self.receipt.checkpoint,
            self.reader, self.lineage, 'authorized-current', 22, 23,
        ))
        self.applicability = replace(fixture.applicability,
                                     frames=self.refresh(fixture.applicability.frames, 'baseline-historical-app'))
        self.policy = replace(fixture.policy, frames=self.refresh(fixture.policy.frames, 'baseline-historical-policy'))
        self.evidence = replace(self.options['evidence'],
                                frames=self.refresh(self.options['evidence'].frames, 'baseline-historical-evidence'))
        self.current_applicability = self.applicability_at(self.applicability, 'baseline-current')
        self.current_policy = self.policy_at(self.policy, 'baseline-current')
        self.predecessors = self.previous_at(fixture.previous)
        self.issuer_frame = self.proof(self.use)

    def frames(self, records, label):
        return self.case.frames(records, label, now=22)

    def refresh(self, frames, label):
        return self.frames(tuple((frame.selected_evidence, frame.request.purpose) for frame in frames), label)

    def applicability_at(self, original, label, *, changes=None, cut_changes=None):
        decision = test_gate_applicability.seal(replace(
            original.observed, reference=ref(original.issuer.owner, label + '-decision'),
            observed_at=22, expires_at=30, **(changes or {})))
        cut = test_gate_applicability.seal(replace(
            original.rule_cut, reference=ref(original.rule_issuer.owner, label + '-rule'),
            observed_at=22, expires_at=30, **(cut_changes or {})))
        records = tuple((Evidence(record.reference, kind, record.issuer, decision.definition,
                                  decision.subject.reference, decision.reference, decision.scope),
                         'gate-applicability-use')
                        for record, kind in ((decision, 'gate-applicability'), (cut, 'gate-rule-observation')))
        return replace(original, selected=decision, observed=decision, rule_cut=cut,
                       frames=self.frames(records, label + '-app'))

    def policy_at(self, original, label, **changes):
        use = original.observed
        current = test_gate_policy.seal(replace(
            use.current, reference=ref(original.issuer.owner, label + '-policy'),
            observed_at=22, expires_at=30, **changes))
        use = replace(use, current=current)
        execution = use.execution
        records = tuple((Evidence(record.reference, 'gate-policy-observation', record.issuer,
                                  execution.definition, execution.subject, execution.reference, execution.scope),
                         'gate-policy-use') for record in (use.selection, current))
        return replace(original, selected=use, observed=use, frames=self.frames(records, label + '-policy'))

    def artifact_at(self, source, label, *, purpose=None):
        if purpose is None:
            frames = self.refresh(source.evidence.frames, label)
        else:
            frames = self.frames(tuple((frame.selected_evidence, purpose) for frame in source.evidence.frames), label)
        use = replace(source.observed, reader=self.reader, observed_at=22, expires_at=23,
                      observation=ref('Fixture Consumer', label + '-observation'),
                      authorization=ref('Fixture Authorization', label + '-permit'),
                      access=tuple((frame.request.reference, frame.handling.reference, frame.authorization.reference)
                                   for frame in frames))
        issuer = replace(source.issuer, observed_at=22, expires_at=23,
                         observation=ref(source.issuer.observation.owner, 'artifact-issuer-at-22'),
                         authorization=ref(source.issuer.authorization.owner, 'artifact-issuer-permit-at-22'))
        return replace(source, selected=use, observed=use, selected_issuer=issuer, issuer=issuer,
                       evidence=replace(source.evidence, frames=frames))

    def previous_at(self, previous):
        lock_use = test_dependency_lock_predecessor.seal(replace(
            previous.observed, reference=ref(previous.observed.issuer.owner, 'baseline-lock-at-22'),
            reader=self.reader, observed_at=22, expires_at=23))
        app = replace(previous.applicability,
                      frames=self.refresh(previous.applicability.frames, 'nested-lock-historical-app'))
        policy = replace(previous.policy, frames=self.refresh(previous.policy.frames, 'nested-lock-historical-policy'))
        predecessor = self.artifact_at(previous.predecessor, 'nested-lock-contract-at-22')
        evidence = replace(previous.evidence, frames=self.refresh(previous.evidence.frames, 'nested-lock-evidence'))
        current_app = self.applicability_at(app, 'nested-lock-current')
        current_policy = self.policy_at(policy, 'nested-lock-current')
        lock_proof = Evidence(lock_use.reference, 'lock-result-use', lock_use.issuer, lock_use.definition,
                              lock_use.baseline, self.case.candidate.assessment,
                              current_policy.observed.execution.scope)
        lock_frame = self.frames(((lock_proof, LOCK_PURPOSE),), 'nested-lock-issuer')[0]
        direct_source = self.artifact_at(previous.direct.predecessor, 'nested-direct-contract-at-22')
        direct_record = test_baseline_predecessors.seal(replace(
            previous.direct.observed, reference=ref(previous.direct.observed.issuer.owner, 'direct-use-at-22'),
            use=direct_source.observed))
        direct_proof = Evidence(direct_record.reference, 'baseline-artifact-result-use', direct_record.issuer,
                                direct_record.baseline_definition, direct_record.baseline,
                                self.case.history.fixture.case.receipt.change.candidate.assessment,
                                current_policy.observed.execution.scope)
        direct = replace(previous.direct, selected=direct_record, observed=direct_record, predecessor=direct_source,
                         issuer_frame=self.frames(((direct_proof, ARTIFACT_PURPOSE),), 'nested-direct-issuer')[0])
        return replace(previous, selected=lock_use, observed=lock_use, applicability=app, policy=policy,
                       predecessor=predecessor, evidence=evidence, current_applicability=current_app,
                       current_policy=current_policy, issuer_frame=lock_frame, direct=direct)

    def proof(self, use):
        evidence = Evidence(use.reference, 'baseline-result-use', use.issuer, use.definition, use.integration,
                            self.candidate.assessment, self.fixture.policy.observed.execution.scope)
        return self.frames(((evidence, PURPOSE),), 'integration-baseline-issuer')[0]

    def check(self, reason='integration-baseline-fixture-only', **changes):
        def verify(*args):
            return self.case.verifiers[args[0]](*args)

        fixture = self.fixture
        args = dict(store=self.history.store, integration_gate=self.integration_gate,
                    selected_integration=self.integration, integration=self.integration,
                    selected_baseline=fixture.baseline, baseline=fixture.baseline, selected=self.use, observed=self.use,
                    gate=fixture.gate, applicability=self.applicability, policy=self.policy,
                    predicates=self.options['predicates'], measurements=self.options['measurements'], evidence=self.evidence,
                    predecessors=self.predecessors, current_applicability=self.current_applicability,
                    current_policy=self.current_policy, issuer_frame=self.issuer_frame, producer=fixture.producer,
                    now=22, root=REPO, verify=Mock(side_effect=verify))
        args.update(changes)
        result = compare_current_baseline(**args)
        self.assertEqual((result.state, result.reason),
                         ('revalidated' if reason == 'integration-baseline-fixture-only' else 'unresolved', reason))
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        return args['verify']

    def test_later_tick_revalidates_all_proofs_for_the_integration_reader(self):
        self.assertEqual(self.receipt.change.observed_at, 21)
        self.assertNotEqual(self.reader, self.candidate.issuer)
        verifier = self.check()
        self.assertEqual(verifier.call_count, 54)
        self.assertTrue(all(call.args[0].reader == self.reader and call.args[0].lineage == self.lineage
                            for call in verifier.call_args_list))
        self.assertEqual(self.history.read(self.receipt, now=22), self.receipt)

    def test_subject_component_and_result_reader_mismatch(self):
        integration = seal(replace(self.integration, composition=self.integration.composition[:-1]))
        use = seal(replace(self.use, integration=integration.reference))
        self.check('integration-baseline-binding', integration=integration, selected_integration=integration,
                   selected=use, observed=use).assert_not_called()
        for field in ('baseline', 'contract', 'lock', 'reader'):
            with self.subTest(field=field):
                original = getattr(self.use, field)
                use = seal(replace(self.use, **{field: ref(original.owner, 'other')}))
                self.check('integration-baseline-binding', selected=use, observed=use).assert_not_called()

    def test_current_policy_applicability_and_historical_proofs_are_distinct(self):
        self.check('gate-applicability-current', current_applicability=self.applicability)
        self.check('gate-policy-order-or-validity', current_policy=self.policy)
        self.check('gate-applicability-current',
                   current_applicability=self.applicability_at(self.applicability, 'revoked', cut_changes={'disposition': 'revoked'}))
        self.check('gate-policy-source-current',
                   current_policy=self.policy_at(self.policy, 'revoked', disposition='revoked'))
        self.check('gate-applicability-proof-binding', applicability=self.fixture.applicability)
        self.check('evidence-frame-consumer', evidence=self.options['evidence'])

    def test_issuer_proof_and_exact_measurement_are_required(self):
        use = seal(replace(self.use, expires_at=24))
        self.check('integration-baseline-issuer-proof', selected=use, observed=use)
        self.check('evidence-proof-unverified', issuer_frame=replace(self.issuer_frame, tag=bytes(32)))
        self.check('baseline-assessment-measurement-content', measurements=self.fixture.measured(0, 'failed'))

    def test_integration_ref_version_cannot_conflict_with_ancestor_receipt(self):
        original = self.case.candidate.binding.reference
        conflicting = replace(original, digest='sha256:' + 'f' * 64)
        integration = seal(replace(self.integration, state_compatibility=conflicting))
        use = seal(replace(self.use, integration=integration.reference))
        self.check('integration-baseline-version-conflict', integration=integration,
                   selected_integration=integration, selected=use, observed=use, issuer_frame=self.proof(use))

    def test_revocation_and_historical_recovery(self):
        self.history.revoke(self.receipt)
        self.check('integration-baseline-local-current').assert_not_called()
        self.assertTrue(self.history.store.recover(request='first', expected_checkpoint=self.receipt.checkpoint).historical)

    def test_revocation_during_nested_proof_stops_concurrent_consumption(self):
        request = self.predecessors.direct.issuer_frame.request
        verifier = self.case.verifiers[request]

        def revoke(*args):
            self.history.revoke(self.receipt)
            return verifier(*args)

        self.case.verifiers[request] = revoke
        self.check('integration-baseline-local-changed')

    def test_outer_source_drift_during_nested_proof_is_rechecked(self):
        request = self.predecessors.direct.issuer_frame.request
        verifier = self.case.verifiers[request]
        frame = self.current_policy.frames[0]

        def revoke(*args):
            change = Change('revoke-outer-policy', 'revoke', frame.policy, frame.request.checkpoint, 22,
                            ref('BP05 Evidence Trust Authority', 'policy-actor'),
                            ref('Fixture Authorization', 'revoke-outer-permit'), frame.policy.bp03_policy,
                            ref('BP05 Evidence Trust Authority', 'revocation-reason'))
            frame.store.apply(selected=change, observed=change)
            return verifier(*args)

        self.case.verifiers[request] = revoke
        self.check('integration-baseline-trust-changed')

    def test_nonpassing_replacement_cannot_be_consumed(self):
        self.case.reader = self.fixture.reader
        args = self.history.prepare('failed', action='replace', previous=self.receipt.checkpoint,
                                    failure=True, suffix='-failed')
        receipt = self.history.store.record(**args)
        use = seal(replace(self.use, result=receipt.change.candidate.reference, checkpoint=receipt.checkpoint))
        self.check('integration-baseline-outcome', selected=use, observed=use).assert_not_called()
