from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36 import test_authenticated_inline, test_inline_closure
from evidence_trust_r36.inline_closure import Bundle, Evaluation, Manifest
from evidence_trust_r36.test_inline_closure import sealed
from evidence_trust_r36.test_model import ref

from . import test_gate_inputs
from .artifact_assessment import Assessment, EvidenceInputs, GateInputs, assess, assessment_digest, verdict_bytes
from .test_subject import REPO


def seal_assessment(value):
    return replace(value, reference=replace(value.reference, digest=assessment_digest(value)))


class ArtifactAssessment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_gate_inputs.ArtifactGateInputs.setUpClass()

    def setUp(self):
        source = test_gate_inputs.ArtifactGateInputs()
        source.setUp()
        self.gate = GateInputs(source.selected_definition, source.definition, source.selected_applicability,
                               source.applicability, source.selected_contract, source.contract, source.payloads)
        definition = source.definition
        self.producer = ref('Fixture Evaluator', 'producer')
        self.assessment = seal_assessment(Assessment(
            ref('Fixture Assessment Runner', 'execution'), definition.reference, definition.contract,
            source.applicability.reference, definition.evaluator, self.producer, definition.fixture,
            definition.policy, definition.profile, ref('Fixture Environment', 'environment'), 'scope-one', 20,
        ))
        self.inline = test_inline_closure.InlineClosure()
        self.inline.setUp()
        self.auth = test_authenticated_inline.AuthenticatedInline()
        self.auth.addCleanup = self.addCleanup
        self.auth.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        self.auth.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        self.auth.reader = ref('Lineage Authority', 'reader')
        self.auth.lineage = ref('Lineage Authority', 'lineage')
        self.auth.store_by_class = {}
        self.auth.secrets = {}
        self.verify = Mock(side_effect=self.auth.verify)

    def evidence_for(self, assessment=None, *, outcomes=None, item_changes=None, malformed=None, omit_last=False):
        assessment = self.assessment if assessment is None else assessment
        definition = self.gate.definition
        evaluation = Evaluation(assessment.definition, assessment.subject, assessment.reference, assessment.scope)
        self.auth.evaluation = evaluation
        obligations = definition.obligations[:-1] if omit_last else definition.obligations
        items, payloads = [], []
        for index, obligation in enumerate(obligations):
            outcome = (outcomes or {}).get(obligation.area, 'passed')
            raw = verdict_bytes(assessment, obligation, self.producer, outcome, f'reason-{index}')
            if malformed is not None and index == 0:
                raw = malformed
            payload = self.inline.payload(f'proof-{index}', raw)
            item = replace(self.inline.item(payload, obligation.area), producer=self.producer,
                           subject=assessment.subject, execution=assessment.reference,
                           environment=assessment.environment, evaluator=assessment.evaluator, fixture=assessment.fixture)
            if item_changes is not None and index == 0:
                item = replace(item, **item_changes)
            payloads.append(payload)
            items.append(item)
        manifest = sealed(Manifest(ref('Fixture Assembler', 'manifest'), evaluation, tuple(items)))
        bundle = sealed(Bundle(ref('Fixture Packager', 'bundle'), manifest.reference,
                               tuple(item.reference for item in items)))
        frames = (
            self.auth.frame('manifest', manifest.reference, assessment.reference, ref('Fixture Assembler', 'manifest-issuer')),
            self.auth.frame('bundle', bundle.reference, assessment.reference, ref('Fixture Packager', 'bundle-issuer')),
            *(self.auth.frame('member', item.reference, item.execution, item.producer) for item in items),
        )
        self.auth.frames = frames
        return EvidenceInputs(manifest, manifest, bundle, bundle, tuple(payloads), frames)

    def check(self, evidence, **changes):
        options = dict(gate=self.gate, selected_assessment=self.assessment, assessment=self.assessment,
                       evidence=evidence, reader=self.auth.reader, lineage=self.auth.lineage, now=20, root=REPO,
                       verify=self.verify)
        options.update(changes)
        return assess(**options)

    def assert_state(self, result, state, reason):
        self.assertEqual((result.state, result.reason), (state, reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_one_selected_assessment_has_six_authenticated_fixture_verdicts(self):
        result = self.check(self.evidence_for())
        self.assert_state(result, 'revalidated', 'artifact-assessment-fixture-only')
        self.assertEqual(tuple(row.area for row in result.verdicts), tuple(o.area for o in self.gate.definition.obligations))
        self.assertEqual({row.outcome for row in result.verdicts}, {'passed'})
        self.assertEqual(self.verify.call_count, 8)

    def test_failed_and_unresolved_authenticated_verdicts_preserve_exact_reasons(self):
        for outcome, reason in (('failed', 'artifact-assessment-fixture-violation'),
                                ('unresolved', 'artifact-assessment-fixture-gap')):
            with self.subTest(outcome=outcome):
                result = self.check(self.evidence_for(outcomes={'negative-conformance': outcome}))
                self.assert_state(result, outcome, reason)
                item = result.verdicts[4]
                self.assertEqual((item.area, item.outcome, item.reason), ('negative-conformance', outcome, 'reason-4'))

    def test_wrong_execution_and_incomplete_obligation_coverage_stop_before_verification(self):
        other = seal_assessment(replace(self.assessment, reference=ref('Fixture Assessment Runner', 'other-execution')))
        self.assert_state(self.check(self.evidence_for(other)), 'unresolved', 'artifact-assessment-evidence-context')
        self.assert_state(self.check(self.evidence_for(omit_last=True)), 'unresolved',
                          'artifact-assessment-obligation-closure')
        self.verify.assert_not_called()

    def test_same_context_still_requires_exact_evaluator_inputs(self):
        for field in ('fixture', 'environment', 'evaluator', 'execution'):
            with self.subTest(field=field):
                evidence = self.evidence_for(item_changes={field: ref('Other Fixture Authority', 'other-input')})
                self.assert_state(self.check(evidence), 'unresolved', 'artifact-assessment-item-inputs')
        self.verify.assert_not_called()

    def test_assessment_selection_and_authority_references_cannot_be_replaced(self):
        evidence = self.evidence_for()
        invalid = replace(self.assessment, policy=ref('Fixture Policy Authority', 'other-policy'))
        self.assert_state(self.check(evidence, assessment=invalid, selected_assessment=invalid), 'unresolved',
                          'artifact-assessment-selection')
        resealed = seal_assessment(invalid)
        self.assert_state(self.check(evidence, assessment=resealed, selected_assessment=resealed), 'unresolved',
                          'artifact-assessment-binding')
        self.verify.assert_not_called()

    def test_authenticated_opaque_bytes_cannot_supply_a_verdict(self):
        evidence = self.evidence_for(malformed=b'{"outcome":"passed","reason":"not-enough"}')
        result = self.check(evidence)
        self.assert_state(result, 'unresolved', 'artifact-assessment-verdict-content')
        self.assertEqual(self.verify.call_count, 8)
        self.assertEqual(result.verdicts, ())

    def test_failed_tag_does_not_release_fixture_verdicts(self):
        evidence = self.evidence_for(outcomes={'negative-conformance': 'failed'})
        bad = replace(evidence.frames[-1], tag=b'\x00' * 32)
        result = self.check(replace(evidence, frames=(*evidence.frames[:-1], bad)))
        self.assert_state(result, 'unresolved', 'evidence-proof-unverified')
        self.assertEqual(result.verdicts, ())
