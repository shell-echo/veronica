from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36.model import Evidence
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import test_baseline_result_use
from .integration_predecessors import (
    BaselineInputs, ContractInputs, LockInputs, CONTRACT_PURPOSE, LOCK_PURPOSE, compare_integration_predecessors,
)
from .test_subject import REPO


class IntegrationPredecessorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_baseline_result_use.BaselineResultUseTest.setUpClass()

    def setUp(self):
        self.case = test_baseline_result_use.BaselineResultUseTest()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.prepare(self.case.integration_gate, self.case.integration)

    def prepare(self, gate, integration):
        case = self.case
        self.gate, self.integration = gate, integration
        self.baseline = case.fixture.baseline
        use = test_baseline_result_use.seal(replace(
            case.use, definition=gate.definition.reference, integration=integration.reference))
        self.baseline_input = BaselineInputs(
            case.history.store, use, use, case.fixture.gate, case.applicability, case.policy,
            case.options['predicates'], case.options['measurements'], case.evidence, case.predecessors,
            case.current_applicability, case.current_policy, case.proof(use), case.fixture.producer,
        )
        historical = case.predecessors
        lock_candidate = case.case.candidate
        lock_use = test_baseline_result_use.seal(replace(
            use, reference=ref(lock_candidate.issuer.owner, 'integration-direct-lock-use'),
            issuer=lock_candidate.issuer, result=lock_candidate.reference,
            checkpoint=historical.observed.checkpoint))
        applicability = replace(historical.applicability, frames=case.refresh(
            historical.applicability.frames, 'direct-lock-historical-app'))
        policy = replace(historical.policy, frames=case.refresh(historical.policy.frames, 'direct-lock-historical-policy'))
        current_applicability = replace(historical.current_applicability, frames=case.refresh(
            historical.current_applicability.frames, 'direct-lock-current-app'))
        current_policy = replace(historical.current_policy, frames=case.refresh(
            historical.current_policy.frames, 'direct-lock-current-policy'))
        predecessor = case.artifact_at(historical.predecessor, 'direct-lock-contract-evidence')
        frames = case.frames(tuple((frame.selected_evidence, LOCK_PURPOSE) for frame in historical.evidence.frames),
                             'direct-lock-evidence')
        self.lock_input = LockInputs(
            historical.store, lock_use, lock_use, historical.gate, applicability, policy, predecessor,
            replace(historical.evidence, frames=frames), current_applicability, current_policy,
            self.issuer_proof(lock_use, lock_candidate, LOCK_PURPOSE, policy.observed.execution.scope),
            historical.producer,
        )

        source = case.artifact_at(historical.direct.predecessor, 'integration-direct-artifact-evidence',
                                  purpose=CONTRACT_PURPOSE)
        artifact_candidate = case.case.history.fixture.case.receipt.change.candidate
        artifact_use = test_baseline_result_use.seal(replace(
            use, reference=ref(artifact_candidate.issuer.owner, 'integration-direct-contract-use'),
            issuer=artifact_candidate.issuer, result=artifact_candidate.reference,
            checkpoint=source.observed.checkpoint))
        self.contract_input = ContractInputs(
            artifact_use, artifact_use, source,
            self.issuer_proof(artifact_use, artifact_candidate, CONTRACT_PURPOSE, source.assessment.scope),
        )

    def issuer_proof(self, use, candidate, purpose, scope):
        evidence = Evidence(use.reference, purpose, candidate.issuer, use.definition, use.integration,
                            candidate.assessment, scope)
        return self.case.frames(((evidence, purpose),), purpose + '-issuer')[0]

    def arguments(self):
        def verify(*args):
            return self.case.case.verifiers[args[0]](*args)
        return dict(gate=self.gate, selected_integration=self.integration, integration=self.integration,
                    selected_baseline=self.baseline, baseline=self.baseline, baseline_input=self.baseline_input,
                    lock_input=self.lock_input, contract_input=self.contract_input, now=22, root=REPO,
                    verify=Mock(side_effect=verify))

    def check(self, reason='integration-predecessors-fixture-only', **changes):
        args = self.arguments()
        args.update(changes)
        result = compare_integration_predecessors(**args)
        self.assertEqual((result.state, result.reason),
                         ('revalidated' if reason == 'integration-predecessors-fixture-only' else 'unresolved', reason))
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        return args['verify']

    def test_three_independent_current_predecessors(self):
        verified = self.check()
        self.assertEqual(verified.call_count, 87)
        self.assertEqual(sum(call.args[0].purpose == LOCK_PURPOSE for call in verified.call_args_list), 8)
        self.assertEqual(sum(call.args[0].purpose == CONTRACT_PURPOSE for call in verified.call_args_list), 9)
        self.assertTrue(all(call.args[0].reader == self.case.reader and call.args[0].lineage == self.case.lineage
                            for call in verified.call_args_list))

    def test_required_results_and_exact_composition_are_independent(self):
        self.check('integration-predecessor-input', lock_input=None).assert_not_called()
        self.check('integration-predecessor-input', contract_input=None).assert_not_called()
        for source_name in ('lock_input', 'contract_input'):
            source = getattr(self, source_name)
            use = test_baseline_result_use.seal(replace(source.observed, lineage=ref(source.observed.lineage.owner, 'other')))
            self.check('integration-predecessor-binding', **{source_name: replace(source, selected=use, observed=use)})
            use = test_baseline_result_use.seal(replace(source.observed, checkpoint='sha256:' + 'f' * 64))
            self.check('integration-predecessor-result-composition',
                       **{source_name: replace(source, selected=use, observed=use)})

    def test_nested_proof_cannot_substitute_for_direct_use(self):
        self.check('integration-lock-evidence-purpose',
                   lock_input=replace(self.lock_input, evidence=self.baseline_input.predecessors.evidence))
        source = self.contract_input.source
        self.check('artifact-predecessor-evidence-access', contract_input=replace(
            self.contract_input, source=self.baseline_input.predecessors.direct.predecessor))
        for source_name in ('lock_input', 'contract_input'):
            source = getattr(self, source_name)
            self.check('evidence-proof-unverified', **{source_name: replace(
                source, issuer_frame=replace(source.issuer_frame, tag=bytes(32)))})

    def test_each_direct_use_observation_expires(self):
        for source_name in ('lock_input', 'contract_input'):
            with self.subTest(source=source_name):
                source = getattr(self, source_name)
                expired = test_baseline_result_use.seal(replace(source.observed, observed_at=21, expires_at=22))
                self.check('integration-predecessor-binding', **{
                    source_name: replace(source, selected=expired, observed=expired)})

    def test_version_conflict_across_independent_accesses(self):
        source = self.contract_input.source
        previous = self.baseline_input.predecessors.direct.predecessor
        frames = self.case.frames(tuple((frame.selected_evidence, CONTRACT_PURPOSE) for frame in source.evidence.frames),
                                 'nested-direct-contract-at-22')
        self.assertEqual(frames[0].request.reference, previous.evidence.frames[0].request.reference)
        use = replace(source.observed, access=tuple((frame.request.reference, frame.handling.reference,
                                                     frame.authorization.reference) for frame in frames))
        source = replace(source, selected=use, observed=use, evidence=replace(source.evidence, frames=frames))
        self.check('integration-predecessor-version-conflict', contract_input=replace(self.contract_input, source=source))

    def test_revocation_during_last_direct_proof_stops_composition(self):
        source = self.contract_input.issuer_frame
        verify = self.case.case.verifiers[source.request]

        def revoke(*args):
            self.case.history.revoke(self.case.receipt)
            return verify(*args)

        self.case.case.verifiers[source.request] = revoke
        self.check('integration-predecessor-changed')

    def test_earlier_proof_revocation_during_direct_verification_is_reread(self):
        source = self.contract_input.issuer_frame
        verify = self.case.case.verifiers[source.request]
        frame = self.baseline_input.evidence.frames[0]

        def revoke(*args):
            change = Change('revoke-baseline-proof', 'revoke', frame.policy, frame.request.checkpoint, 22,
                            ref('BP05 Evidence Trust Authority', 'policy-actor'),
                            ref('Fixture Authorization', 'revoke-permit'), frame.policy.bp03_policy,
                            ref('BP05 Evidence Trust Authority', 'revocation-reason'))
            frame.store.apply(selected=change, observed=change)
            return verify(*args)

        self.case.case.verifiers[source.request] = revoke
        self.check('integration-predecessor-trust-changed')
