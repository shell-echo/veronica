from dataclasses import replace
import unittest

from evidence_trust_r36.test_model import ref

from . import test_artifact_assessment
from .artifact_assessment import Verdict
from .artifact_result import Candidate, IssuerObservation, candidate_digest, compare_result
from .test_subject import REPO


def seal(candidate):
    return replace(candidate, reference=replace(candidate.reference, digest=candidate_digest(candidate)))


class ArtifactResult(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_artifact_assessment.ArtifactAssessment.setUpClass()

    def setUp(self):
        self.fixture = test_artifact_assessment.ArtifactAssessment()
        self.fixture.addCleanup = self.addCleanup
        self.fixture.setUp()
        self.definition = self.fixture.gate.definition

    def candidate_for(self, evidence, *, outcome='passed'):
        gate = self.fixture.gate
        results = tuple(Verdict(item.area, outcome if index == 4 else 'passed', f'reason-{index}')
                        for index, item in enumerate(self.definition.obligations))
        reason = {'passed': 'artifact-assessment-fixture-only', 'failed': 'artifact-assessment-fixture-violation',
                  'unresolved': 'artifact-assessment-fixture-gap'}[outcome]
        return seal(Candidate(ref('Fixture Result Authority', 'candidate'), self.definition.result_issuer,
                              self.definition.reference, self.definition.contract, gate.applicability.reference,
                              self.definition.policy, (self.definition.applicability_rules, self.definition.validity,
                                                       self.definition.revocation), self.fixture.assessment.reference,
                              (), evidence.manifest.reference, evidence.bundle.reference, results, outcome, reason, 20, 23))

    def issuer_for(self, candidate):
        return IssuerObservation(candidate.issuer, self.definition.reference, candidate.reference,
                                 self.fixture.assessment.reference, ref('Fixture Trust Authority', 'issuer-observation'),
                                 ref('Fixture Authorization', 'issuer-permit'), 'authorized-current', 20, 22)

    def check(self, candidate, evidence, /, **changes):
        original = self.issuer_for(candidate)
        options = dict(selected_candidate=candidate, candidate=candidate, selected_issuer=original, issuer=original,
                       gate=self.fixture.gate, selected_assessment=self.fixture.assessment,
                       assessment=self.fixture.assessment, evidence=evidence, reader=self.fixture.auth.reader,
                       lineage=self.fixture.auth.lineage, now=20, root=REPO, verify=self.fixture.verify)
        options.update(changes)
        return compare_result(**options)

    def assert_result(self, result, state, reason):
        self.assertEqual((result.state, result.reason), (state, reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_selected_candidate_requires_real_fixture_verification_path(self):
        evidence = self.fixture.evidence_for()
        result = self.check(self.candidate_for(evidence), evidence)
        self.assert_result(result, 'revalidated', 'artifact-result-candidate-fixture-only')
        self.assertEqual(self.fixture.verify.call_count, 8)

    def test_exact_result_fields_are_bound_to_current_assessment_context(self):
        evidence = self.fixture.evidence_for()
        candidate = self.candidate_for(evidence)
        for change in (
            {'definition': ref('BP05 Gate Definition Authority', 'other-definition')},
            {'subject': ref('Contract revision authority', 'other-contract')},
            {'applicability': ref('BP05 Gate Applicability Authority', 'other-applicability')},
            {'assessment': ref('Fixture Assessment Runner', 'other-assessment')},
            {'issuer': ref('Fixture Result Authority', 'other-issuer')},
            {'manifest': ref('Fixture Assembler', 'other-manifest')}, {'bundle': ref('Fixture Packager', 'other-bundle')},
            {'policy': ref('Fixture Policy Authority', 'other-policy')},
            {'current_inputs': tuple(reversed(candidate.current_inputs))},
        ):
            with self.subTest(change=tuple(change)):
                self.assert_result(self.check(seal(replace(candidate, **change)), evidence), 'unresolved',
                                   'artifact-result-binding')
        self.fixture.verify.assert_not_called()

    def test_selected_content_digest_and_validity(self):
        evidence = self.fixture.evidence_for()
        candidate = self.candidate_for(evidence)
        drift = replace(candidate, reason='other-reason')
        self.assert_result(self.check(drift, evidence), 'unresolved', 'artifact-result-selection')
        self.assert_result(self.check(candidate, evidence, candidate=seal(drift)), 'unresolved',
                           'artifact-result-selection')
        expired = seal(replace(candidate, valid_from=19, expires_at=20))
        self.assert_result(self.check(expired, evidence), 'unresolved', 'artifact-result-validity')
        self.fixture.verify.assert_not_called()

    def test_issuer_is_independently_selected_current_and_candidate_bound(self):
        evidence = self.fixture.evidence_for()
        candidate = self.candidate_for(evidence)
        issuer = self.issuer_for(candidate)
        for change in ({'status': 'revoked'}, {'observed_at': 19},
                       {'candidate': ref('Fixture Result Authority', 'different-result')}):
            changed = replace(issuer, **change)
            self.assert_result(self.check(candidate, evidence, selected_issuer=changed, issuer=changed),
                               'unresolved', 'artifact-result-issuer')
        changed = replace(issuer, authorization=ref('Fixture Authorization', 'different-authorization'))
        self.assert_result(self.check(candidate, evidence, issuer=changed), 'unresolved', 'artifact-result-issuer')
        self.fixture.verify.assert_not_called()

    def test_verified_nonpositive_verdicts_cannot_be_promoted(self):
        for outcome in ('failed', 'unresolved'):
            with self.subTest(outcome=outcome):
                evidence = self.fixture.evidence_for(outcomes={'negative-conformance': outcome})
                correct = self.candidate_for(evidence, outcome=outcome)
                self.assert_result(self.check(correct, evidence), 'revalidated', 'artifact-result-candidate-fixture-only')
                wrong = self.candidate_for(evidence, outcome='passed')
                self.assert_result(self.check(wrong, evidence), 'unresolved', 'artifact-result-verdicts')
                changed = seal(replace(correct, reason='invented-reason'))
                self.assert_result(self.check(changed, evidence), 'unresolved', 'artifact-result-verdicts')

    def test_candidate_cannot_use_previous_success_when_current_evidence_fails(self):
        evidence = self.fixture.evidence_for()
        candidate = self.candidate_for(evidence)
        self.assert_result(self.check(candidate, evidence), 'revalidated', 'artifact-result-candidate-fixture-only')
        bad = replace(evidence.frames[-1], tag=b'\x00' * 32)
        rechecked = replace(evidence, frames=(*evidence.frames[:-1], bad))
        self.assert_result(self.check(candidate, rechecked), 'unresolved', 'evidence-proof-unverified')

    def test_candidate_total_outcome_and_each_verdict_are_independently_checked(self):
        evidence = self.fixture.evidence_for()
        correct = self.candidate_for(evidence)
        first, *remaining = correct.verdicts
        for change in (
            {'outcome': 'unresolved'},
            {'verdicts': (replace(first, outcome='failed'), *remaining)},
            {'verdicts': (replace(first, reason='different-reason'), *remaining)},
        ):
            with self.subTest(change=tuple(change)):
                candidate = seal(replace(correct, **change))
                self.assert_result(self.check(candidate, evidence), 'unresolved', 'artifact-result-verdicts')
