from dataclasses import replace
import hmac
import unittest

from evidence_trust_r36 import test_authenticated_inline, test_inline_closure
from evidence_trust_r36.inline_closure import Bundle, Evaluation, Manifest
from evidence_trust_r36.model import proof_message
from evidence_trust_r36.test_model import ref

from . import test_gate_definition
from .artifact_assessment import EvidenceInputs
from .gate_definition import SelectedRules
from .gate_policy import DefinitionInputs, Execution, content_digest
from .gate_result_verdicts import ObligationVerdict, verdict_bytes
from .kernel_freeze_predecessors import (
    CurrentObservation, EmptyQualification, KernelProjection, PredecessorInput, ResultObservation,
    compare_freeze_predecessors, observation_digest,
)
from .test_subject import REPO


KERNEL_OWNER = 'BP05 Kernel baseline authority'
GATES = (
    'ContractArtifactGate', 'ApplicationDependencyLockGate', 'ApplicationBaselineGate', 'PlatformIntegrationGate',
    'ExtensionFreezeGate', 'ReliabilityGate', 'SecurityGate', 'CompatibilityEvolutionGate',
)
# Independent projection of member11's selected zero-target predecessor relations.
REQUIRES = ((), (0,), (0, 1), (0, 1, 2), (), (3,), (3,), (3,))


def seal(record, digest=observation_digest):
    return replace(record, reference=replace(record.reference, digest=digest(record)))


class FreezePredecessorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_gate_definition.GateDefinitionTest.setUpClass()

    def setUp(self):
        self.case = test_gate_definition.GateDefinitionTest()
        self.reader = ref('Freeze fixture', 'reader')
        self.lineage = ref('Freeze fixture', 'lineage')
        self.keys = {}
        qualification = seal(EmptyQualification(
            ref('BP02 qualification authority', 'empty-qualification'),
            ref('BP02 target declaration authority', 'zero-target-declaration'), (),
        ))
        self.kernel = seal(KernelProjection(
            ref(KERNEL_OWNER, 'kernel'), self.case.contract_ref,
            ref('Application dependency-lock authority', 'dependency-lock'),
            ref('Application baseline authority', 'baseline'),
            ref('Application integration authority', 'integration'), qualification,
            ref('Fixture scopes', 'toolchain-platform-supply-chain'),
            ref('Fixture scopes', 'component-closure'),
            ref('Fixture scopes', 'component-config-closure'),
            ref('Fixture scopes', 'reliability-workloads-and-failure-domains'),
            ref('Fixture scopes', 'security-data-authorization'),
            ref('Fixture scopes', 'compatibility-migration-rollback'),
            ref(KERNEL_OWNER, 'previous-kernel'), ref('Fixture scopes', 'support-policy'),
            ref('Fixture scopes', 'runtime-environment-classes'),
        ))
        self.freeze = self.definition('KernelFreezeGate')
        self.inputs = self.compose(self.kernel)

    def definition(self, name):
        definition = self.case.definition(name)
        return DefinitionInputs(definition, definition, SelectedRules(name, definition.contract, definition.rules),
                                self.case.contract, self.case.contract, self.case.payloads)

    def compose(self, kernel, *, change_slot=None, **changes):
        subjects = (kernel.contract, kernel.lock, kernel.baseline, kernel.integration, kernel.qualification.reference,
                    kernel.reference, kernel.reference, kernel.reference)
        scopes = (kernel.contract, kernel.lock_scope, kernel.baseline_scope, kernel.integration_scope,
                  kernel.qualification.reference, kernel.reliability_scope, kernel.security_scope, kernel.compatibility_scope)
        sources = []
        for index, (name, subject, scope, requirements) in enumerate(zip(GATES, subjects, scopes, REQUIRES)):
            options = dict(subject=subject, scope=scope, predecessors=tuple(sources[i].result.reference for i in requirements))
            if index == change_slot:
                options.update(changes)
            sources.append(self.slot(name, **options))
        return tuple(sources)

    def slot(self, name, subject, scope, predecessors, *, state='current', outcome='passed', observed_at=20,
             expires_at=24, wrong_issuer=False, wrong_verdict=False, omit_evidence=False):
        gate = self.definition(name)
        d = gate.definition
        execution = seal(Execution(
            ref('Fixture runner', f'{name}-execution'), d.reference, subject, d.branch, d.rules.evaluator,
            d.rules.fixture, d.rules.policy, d.rules.profile, name, 12, 'fixture-gate-assessment',
        ), content_digest)

        inline = test_inline_closure.InlineClosure()
        inline.evaluation = Evaluation(d.reference, subject, execution.reference, name)
        verdicts = tuple(ObligationVerdict(row.identity, 'passed', 'fixture-obligation-passed')
                         for row in d.rules.obligations)
        producer = ref('Fixture Producer', 'producer')
        items, payloads = [], []
        for index, (row, verdict) in enumerate(zip(d.rules.obligations, verdicts)):
            if omit_evidence and index == 0:
                continue
            content_verdict = replace(verdict, outcome='failed') if wrong_verdict and index == 0 else verdict
            content = verdict_bytes(execution, row, producer, 18, content_verdict)
            payload = inline.payload(f'{name}-{index}', content)
            payloads.append(payload)
            items.append(replace(inline.item(payload, row.identity), execution=execution.reference,
                                 evaluator=execution.evaluator, fixture=execution.fixture))
        manifest = test_inline_closure.sealed(Manifest(ref('Fixture Assembler', name), inline.evaluation, tuple(items)))
        bundle = test_inline_closure.sealed(Bundle(ref('Fixture Packager', name), manifest.reference,
                                                  tuple(item.reference for item in items)))

        issuer = d.rules.result_issuer
        result = seal(ResultObservation(
            ref(issuer.owner, f'{name}-result'), execution, scope, predecessors, manifest.reference, bundle.reference,
            verdicts, outcome, 18, 19, expires_at,
        ))
        current = seal(CurrentObservation(ref(issuer.owner, f'{name}-head'), result.reference, observed_at, 22, state))

        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = inline.evaluation
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        proof.reader, proof.lineage = self.reader, self.lineage
        proof.secrets, proof.store_by_class = {}, {}

        def frame(artifact_class, reference, signer):
            original = proof.frame(artifact_class, reference, execution.reference, signer)
            request = replace(original.request, purpose='kernel-freeze-predecessor-use')
            handling = replace(original.handling, request=request)
            authorization = replace(original.authorization, request=request)
            self.keys[(original.policy.scope, original.policy.key)] = proof.secrets[original.policy.key]
            return replace(original, request=request, handling=handling, selected_handling=handling,
                           authorization=authorization, selected_authorization=authorization)

        signer = ref(issuer.owner, 'other-result-issuer') if wrong_issuer else issuer
        result_frame = frame('freeze-result', result.reference, signer)
        current_frame = frame('freeze-current', current.reference, issuer)
        frames = (frame('manifest', manifest.reference, ref('Fixture Assembler', 'assembler')),
                  frame('bundle', bundle.reference, ref('Fixture Packager', 'packager')),
                  *(frame('member', item.reference, producer) for item in items))
        evidence = EvidenceInputs(manifest, manifest, bundle, bundle, tuple(payloads), frames)
        return PredecessorInput(gate, result.reference, result, current.reference, current, result_frame, current_frame, evidence)

    def verify(self, request, _handling, _authorization, _method, key, _verification, message, tag):
        self.assertEqual(request.purpose, 'kernel-freeze-predecessor-use')
        return hmac.compare_digest(hmac.digest(self.keys[(request.evidence.scope, key)], message, 'sha256'), tag)

    def check(self, *, kernel=None, inputs=None, gate=None, reason='freeze-predecessors-fixture-only'):
        kernel = self.kernel if kernel is None else kernel
        result = compare_freeze_predecessors(
            self.freeze if gate is None else gate, kernel, kernel, self.inputs if inputs is None else inputs,
            reader=self.reader, lineage=self.lineage, now=20, root=REPO, verify=self.verify,
        )
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason == 'freeze-predecessors-fixture-only' else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_eight_valid_predecessors_with_explicit_zero_targets(self):
        self.check()

    def test_all_eight_are_required_and_in_catalog_order(self):
        for index, gate_name in enumerate(GATES):
            with self.subTest(missing=gate_name):
                self.check(inputs=self.inputs[:index] + self.inputs[index + 1:], reason='freeze-predecessor-count')
        self.check(inputs=tuple(reversed(self.inputs)), reason='freeze-predecessor-definition')
        self.check(inputs=self.inputs[:4] + (self.inputs[3],) + self.inputs[5:], reason='freeze-predecessor-definition')

    def test_exact_subject_is_required_in_each_slot_even_with_valid_signature(self):
        for index, gate_name in enumerate(GATES):
            with self.subTest(gate=gate_name):
                subject = replace(self.inputs[index].result.execution.subject, revision='2')
                self.check(inputs=self.compose(self.kernel, change_slot=index, subject=subject),
                           reason='freeze-predecessor-subject')

    def test_scope_and_nested_result_bindings_are_independent(self):
        self.check(inputs=self.compose(self.kernel, change_slot=5, scope=self.kernel.security_scope),
                   reason='freeze-predecessor-subject')
        self.check(inputs=self.compose(self.kernel, change_slot=2, predecessors=(self.inputs[0].result.reference,)),
                   reason='freeze-predecessor-result-composition')

    def test_current_passed_validity_and_issuer(self):
        for changes, reason in (
            ({'state': 'revoked'}, 'freeze-predecessor-current-passed'),
            ({'state': 'unknown'}, 'freeze-predecessor-current-passed'),
            ({'outcome': 'failed'}, 'freeze-predecessor-current-passed'),
            ({'outcome': 'unresolved'}, 'freeze-predecessor-current-passed'),
            ({'observed_at': 19}, 'freeze-predecessor-currentness'),
            ({'expires_at': 20}, 'freeze-predecessor-validity'),
            ({'wrong_issuer': True}, 'freeze-predecessor-issuer'),
        ):
            with self.subTest(changes=changes):
                self.check(inputs=self.compose(self.kernel, change_slot=4, **changes), reason=reason)

    def test_protected_evidence_must_cover_every_required_passed_verdict(self):
        for changes, reason in (
            ({'wrong_verdict': True}, 'freeze-predecessor-verdict-evidence'),
            ({'omit_evidence': True}, 'freeze-predecessor-evidence-coverage'),
        ):
            with self.subTest(changes=changes):
                self.check(inputs=self.compose(self.kernel, change_slot=6, **changes), reason=reason)
        source = self.inputs[-1]
        bad_frame = replace(source.evidence.frames[-1], tag=b'\x00' * 32)
        bad_evidence = replace(source.evidence, frames=source.evidence.frames[:-1] + (bad_frame,))
        self.check(inputs=self.inputs[:-1] + (replace(source, evidence=bad_evidence),), reason='evidence-proof-unverified')

    def test_zero_target_declaration_must_be_explicit(self):
        for value in (None, ('extra-target',)):
            qualification = seal(replace(self.kernel.qualification, targets=value))
            kernel = seal(replace(self.kernel, qualification=qualification))
            self.check(kernel=kernel, reason='freeze-kernel-input')

    def test_kernel_content_cannot_embed_its_known_predecessor_result_identity(self):
        kernel = seal(replace(self.kernel, environment_classes=self.inputs[6].result.reference))
        self.check(kernel=kernel, inputs=self.compose(kernel), reason='freeze-kernel-output-cycle')
