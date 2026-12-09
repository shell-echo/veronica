from dataclasses import replace
import hmac
import sqlite3
import unittest

from evidence_trust_r36 import test_authenticated_inline, test_inline_closure
from evidence_trust_r36.inline_closure import Bundle, Evaluation, Manifest
from evidence_trust_r36.model import TrustPolicy, proof_message
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref

from . import test_gate_definition
from .artifact_assessment import EvidenceInputs
from .gate_definition import SelectedRules
from .gate_policy import DefinitionInputs, Execution, content_digest
from .gate_result_verdicts import ObligationVerdict, verdict_bytes
from .kernel_freeze_predecessors import (
    CurrentObservation, EmptyQualification, EvidenceContext, ExclusionCurrent, ExclusionInput, FirstBaseline,
    FreezeDecisionGateBinding, KernelProjection, MigrationExclusion, PredecessorInput, ResultObservation, TargetDeclaration,
    compare_freeze_decision_inputs, compare_freeze_predecessors, execution_scope, observation_digest,
)
from .test_subject import REPO


KERNEL_OWNER = 'BP05 Kernel baseline authority'
DECISION_OWNER = 'BP05 Kernel Freeze Authority'
GATES = (
    'ContractArtifactGate', 'ApplicationDependencyLockGate', 'ApplicationBaselineGate', 'PlatformIntegrationGate',
    'ExtensionFreezeGate', 'ReliabilityGate', 'SecurityGate', 'CompatibilityEvolutionGate',
)
# Independent projection of member11's selected zero-target predecessor relations.
REQUIRES = ((), (0,), (0, 1), (0, 1, 2), (), (3,), (3,), (3,))
STARTS_AT = (10, 12, 14, 16, 10, 18, 18, 18)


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
        declaration = seal(TargetDeclaration(ref('Capability Governance Authority', 'zero-target-declaration'), ()))
        qualification = seal(EmptyQualification(ref('BP02 qualification authority', 'empty-qualification'), declaration))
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

    def compose(self, kernel, *, now=20, change_slot=None, read_purpose='kernel-freeze-predecessor-use',
                result_suffix='', **changes):
        subjects = (kernel.contract, kernel.lock, kernel.baseline, kernel.integration, kernel.qualification.reference,
                    kernel.reference, kernel.reference, kernel.reference)
        scopes = (kernel.contract, kernel.lock_scope, kernel.baseline_scope, kernel.integration_scope,
                  kernel.qualification.reference, kernel.reliability_scope, kernel.security_scope, kernel.compatibility_scope)
        sources = []
        for index, (name, subject, scope, requirements) in enumerate(zip(GATES, subjects, scopes, REQUIRES)):
            options = dict(subject=subject, scope=scope, starts_at=STARTS_AT[index],
                           observed_at=now, read_at=now, read_purpose=read_purpose, result_suffix=result_suffix,
                           predecessors=tuple(sources[i].result.reference for i in requirements))
            if name == 'CompatibilityEvolutionGate' and type(kernel.supported_predecessor) is FirstBaseline:
                options['first_baseline'] = True
            if index == change_slot:
                options.update(changes)
            sources.append(self.slot(name, **options))
        return tuple(sources)

    def slot(self, name, subject, scope, predecessors, *, starts_at, state='current', outcome='passed', observed_at=20,
             expires_at=24, wrong_issuer=False, wrong_verdict=False, omit_evidence=False, evidence_override=None,
             changed_evidence_field=None, policy_conflict=None, first_baseline=False, include_exclusion=True,
             exclusion_changes=None, omitted=(), exclusion_signer=None, exclusion_current_changes=None,
             read_at=20, read_purpose='kernel-freeze-predecessor-use', result_suffix=''):
        gate = self.definition(name)
        d = gate.definition
        context = EvidenceContext(ref('Fixture Environment', f'{name}-environment'),
                                  ref('Fixture Dependency', f'{name}-dependency'))
        execution = seal(Execution(
            ref('Fixture runner', f'{name}-execution'), d.reference, subject, d.branch, d.rules.evaluator,
            d.rules.fixture, d.rules.policy, d.rules.profile, execution_scope(name, scope, context), starts_at, 'fixture-gate-assessment',
        ), content_digest)

        inline = test_inline_closure.InlineClosure()
        inline.evaluation = Evaluation(d.reference, subject, execution.reference, execution.scope)
        exclusion = None
        if first_baseline:
            omitted = ('predecessor-migration', *omitted)
            if include_exclusion:
                issuer = ref('BP05 Gate Applicability Authority', 'applicability-issuer')
                exclusion = MigrationExclusion(
                    ref(issuer.owner, f'{name}-migration-exclusion'), issuer, d.rules.applicability,
                    d.reference, subject, execution.reference, ('predecessor-migration',),
                    starts_at - 1, 22, 'not-applicable',
                )
                exclusion = seal(replace(exclusion, **(exclusion_changes or {})))
        obligation_rows = tuple(row for row in d.rules.obligations if row.identity not in omitted)
        verdicts = tuple(ObligationVerdict(row.identity, 'passed', 'fixture-obligation-passed')
                         for row in obligation_rows)
        producer = ref('Fixture Producer', 'producer')
        items, payloads = [], []
        for index, (row, verdict) in enumerate(zip(obligation_rows, verdicts)):
            if omit_evidence and index == 0:
                continue
            content_verdict = replace(verdict, outcome='failed') if wrong_verdict and index == 0 else verdict
            content = verdict_bytes(execution, row, producer, starts_at, content_verdict)
            payload = inline.payload(f'{name}-{index}', content)
            payloads.append(payload)
            item = replace(inline.item(payload, row.identity), execution=execution.reference,
                           evaluator=execution.evaluator, fixture=execution.fixture,
                           environment=context.environment, dependency=context.dependency)
            if index == 0 and changed_evidence_field is not None:
                value = replace(getattr(item, changed_evidence_field), revision='2')
                item = replace(item, **{changed_evidence_field: value})
            items.append(item)
        manifest = test_inline_closure.sealed(Manifest(ref('Fixture Assembler', name + '-manifest'), inline.evaluation,
                                                       tuple(items)))
        bundle = test_inline_closure.sealed(Bundle(ref('Fixture Packager', name + '-bundle'), manifest.reference,
                                                  tuple(item.reference for item in items)))

        bound_manifest, bound_bundle = manifest, bundle
        if evidence_override is not None:
            bound_manifest, bound_bundle = evidence_override.manifest, evidence_override.bundle
        issuer = d.rules.result_issuer
        result = seal(ResultObservation(
            ref(issuer.owner, f'{name}-result{result_suffix}'), execution, scope, predecessors,
            bound_manifest.reference, bound_bundle.reference,
            verdicts, outcome, starts_at, starts_at + 1, expires_at, exclusion.reference if exclusion else None,
        ))
        current = seal(CurrentObservation(ref(issuer.owner, f'{name}-head'), result.reference, observed_at, 22, state))

        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = inline.evaluation
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        proof.reader, proof.lineage = self.reader, self.lineage
        proof.secrets, proof.store_by_class = {}, {}
        proof.policy_for = lambda artifact_class, signer: self.policy_for(
            proof, name, artifact_class, signer, policy_conflict
        )

        def frame(artifact_class, reference, signer):
            original = proof.frame(artifact_class, reference, execution.reference, signer)
            request = replace(original.request, purpose=read_purpose)
            handling = replace(original.handling, request=request, observed_at=read_at)
            authorization = replace(original.authorization, request=request, observed_at=read_at)
            cut = replace(original.cut, observed_at=read_at)
            self.keys[(original.policy.scope, original.policy.key)] = proof.secrets[original.policy.key]
            return replace(original, request=request, cut=cut, handling=handling, selected_handling=handling,
                           authorization=authorization, selected_authorization=authorization)

        signer = ref(issuer.owner, 'other-result-issuer') if wrong_issuer else issuer
        result_frame = frame('freeze-result', result.reference, signer)
        current_frame = frame('freeze-current', current.reference, issuer)
        frames = (frame('manifest', manifest.reference, ref('Fixture Assembler', 'assembler')),
                  frame('bundle', bundle.reference, ref('Fixture Packager', 'packager')),
                  *(frame('member', item.reference, producer) for item in items))
        evidence = EvidenceInputs(manifest, manifest, bundle, bundle, tuple(payloads), frames)
        exclusion_input = None
        if exclusion is not None:
            current_ref = replace(ref(exclusion.issuer.owner, f'{name}-migration-exclusion-head'), revision=str(read_at))
            exclusion_current = ExclusionCurrent(current_ref, exclusion.reference, read_at, 22, 'current')
            exclusion_current = seal(replace(exclusion_current, **(exclusion_current_changes or {})))
            exclusion_input = ExclusionInput(
                exclusion.reference, exclusion.issuer, exclusion,
                frame('freeze-first-baseline-exclusion', exclusion.reference, exclusion_signer or exclusion.issuer),
                exclusion_current.reference, exclusion_current,
                frame('freeze-first-baseline-exclusion-current', exclusion_current.reference, exclusion.issuer),
            )
        return PredecessorInput(gate, result.reference, result, current.reference, current, result_frame,
                                current_frame, context, evidence if evidence_override is None else evidence_override,
                                exclusion_input)

    def policy_for(self, proof, gate, artifact_class, signer, policy_conflict):
        if artifact_class not in proof.store_by_class:
            namespace = f'{gate}-{artifact_class}'
            identity = namespace
            if policy_conflict is not None and artifact_class == 'freeze-result':
                identity = 'ContractArtifactGate-freeze-result'
            reference = ref(proof.authority.owner, identity)
            if identity != namespace and policy_conflict == 'different-head':
                reference = replace(reference, revision='2')
            key = ref('Fixture Key Custodian', namespace + '-key')
            proof.secrets[key] = bytes([len(proof.secrets) + 1]) * 32
            policy = TrustPolicy(
                reference, artifact_class, proof.evaluation.scope, signer,
                'fixture-hmac-sha256', key, ref(key.owner, namespace + '-verify'), proof.bp03,
                ref(proof.authority.owner, 'revocation-rule'), 10, 80,
            )
            db = sqlite3.connect(':memory:', isolation_level=None)
            proof.addCleanup(db.close)
            store = PolicyStore(db, identity=identity, artifact_class=artifact_class,
                                authority=proof.authority, create=True)
            change = Change('issue-' + namespace, 'issue', policy, None, 20, proof.authority,
                            ref('Fixture Authorization', 'issue-' + namespace), proof.bp03)
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            proof.store_by_class[artifact_class] = (policy, store, checkpoint)
        return proof.store_by_class[artifact_class]

    def verify(self, request, _handling, _authorization, _method, key, _verification, message, tag):
        self.assertIn(request.purpose, ('kernel-freeze-predecessor-use', 'kernel-freeze-decision-use'))
        return hmac.compare_digest(hmac.digest(self.keys[(request.evidence.scope, key)], message, 'sha256'), tag)

    def check(self, *, kernel=None, inputs=None, gate=None, now=20, reason='freeze-predecessors-fixture-only'):
        kernel = self.kernel if kernel is None else kernel
        result = compare_freeze_predecessors(
            self.freeze if gate is None else gate, kernel, kernel, self.inputs if inputs is None else inputs,
            reader=self.reader, lineage=self.lineage, now=now, root=REPO, verify=self.verify,
        )
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason == 'freeze-predecessors-fixture-only' else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_eight_valid_predecessors_with_explicit_zero_targets(self):
        # Successor records from CT559 retain the same canonical identities.
        self.assertEqual(self.kernel.reference.digest,
                         'sha256:78c5b97e507660af5609823b7b5cbc91bdd0f67e6058565ac00fda5149c43d64')
        self.assertEqual(self.inputs[-1].result.reference.digest,
                         'sha256:f777918fdb84b8485a4f28e855097063e1978be32f5e5c7891739ab0d506b7ab')
        self.check()

    def first_kernel(self):
        rule = self.definition('CompatibilityEvolutionGate').definition.rules.applicability
        return seal(replace(self.kernel, supported_predecessor=FirstBaseline(rule)))

    def decision_case(self, kernel, *, read_purpose='kernel-freeze-decision-use', result_suffix='', **overrides):
        self.reader = ref(DECISION_OWNER, 'decision-reader')
        sources = self.compose(kernel, now=21, read_purpose=read_purpose, result_suffix=result_suffix)
        predecessors = tuple(source.result.reference for source in sources)
        options = dict(subject=kernel.reference, scope=kernel.support_policy, predecessors=predecessors,
                       starts_at=20, observed_at=21, read_at=21, read_purpose=read_purpose, result_suffix=result_suffix)
        options.update(overrides)
        freeze_result = self.slot('KernelFreezeGate', **options)
        binding = seal(FreezeDecisionGateBinding(
            ref(DECISION_OWNER, 'candidate-binding'), kernel.reference, predecessors,
            freeze_result.result.reference, kernel.qualification.reference,
        ))
        return sources, freeze_result, binding

    def check_decision(self, kernel, sources, freeze_result, binding, *,
                       observed=None, reader=None, reason='freeze-decision-gate-inputs-fixture-only'):
        result = compare_freeze_decision_inputs(
            self.freeze, kernel, kernel, sources, freeze_result, binding, binding if observed is None else observed,
            reader=self.reader if reader is None else reader, lineage=self.lineage, now=21, root=REPO, verify=self.verify,
        )
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason == 'freeze-decision-gate-inputs-fixture-only' else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_first_and_successor_baselines_supply_nine_exact_results_to_decision(self):
        for kernel in (self.kernel, self.first_kernel()):
            with self.subTest(relation=type(kernel.supported_predecessor)):
                sources, freeze_result, binding = self.decision_case(kernel)
                self.check_decision(kernel, sources, freeze_result, binding)
                self.check_decision(kernel, sources[:-1], freeze_result, binding, reason='freeze-predecessor-count')
                self.check_decision(kernel, sources, sources[4], binding, reason='freeze-decision-result-input')

    def test_freeze_result_requires_same_kernel_and_eight_predecessors_in_order(self):
        kernel = self.kernel
        sources, _, _ = self.decision_case(kernel)
        predecessors = tuple(source.result.reference for source in sources)
        for changes, reason in (
            ({'predecessors': predecessors[:-1]}, 'freeze-predecessor-result-composition'),
            ({'predecessors': tuple(reversed(predecessors))}, 'freeze-predecessor-result-composition'),
            ({'predecessors': (sources[4].result.reference, *predecessors[1:])}, 'freeze-predecessor-result-composition'),
            ({'subject': self.first_kernel().reference}, 'freeze-predecessor-subject'),
            ({'scope': kernel.reliability_scope}, 'freeze-predecessor-subject'),
            ({'starts_at': 18}, 'freeze-predecessor-result-order'),
        ):
            with self.subTest(changes=changes):
                self.check_decision(kernel, *self.decision_case(kernel, **changes), reason=reason)

    def test_freeze_result_needs_current_pass_and_valid_evidence(self):
        kernel = self.kernel
        for changes, reason in (
            ({'state': 'revoked'}, 'freeze-predecessor-current-passed'),
            ({'outcome': 'unresolved'}, 'freeze-predecessor-current-passed'),
            ({'observed_at': 20}, 'freeze-predecessor-currentness'),
            ({'starts_at': 19, 'expires_at': 21}, 'freeze-predecessor-validity'),
            ({'wrong_issuer': True}, 'freeze-predecessor-issuer'),
            ({'wrong_verdict': True}, 'freeze-predecessor-verdict-evidence'),
            ({'omit_evidence': True}, 'freeze-predecessor-evidence-coverage'),
        ):
            with self.subTest(changes=changes):
                self.check_decision(kernel, *self.decision_case(kernel, **changes), reason=reason)

    def test_decision_input_requires_exact_authority_result_and_empty_qualification(self):
        kernel = self.kernel
        sources, freeze_result, binding = self.decision_case(kernel)
        self.check_decision(kernel, sources, freeze_result, binding, reader=ref('Fixture runner', 'reader'),
                            reason='freeze-decision-reader')
        changed = seal(replace(binding, reference=replace(binding.reference, revision='2')))
        self.check_decision(kernel, sources, freeze_result, binding, observed=changed,
                            reason='freeze-decision-binding-selection')
        for changes in (
            {'kernel': self.first_kernel().reference},
            {'predecessors': tuple(reversed(binding.predecessors))},
            {'freeze_result': sources[4].result.reference},
            {'qualification': replace(binding.qualification, revision='2')},
        ):
            with self.subTest(changes=changes):
                changed = seal(replace(binding, **changes))
                self.check_decision(kernel, sources, freeze_result, changed, reason='freeze-decision-binding-composition')

    def test_decision_reads_are_independent_of_gate_assessment_reads(self):
        kernel = self.kernel
        self.check_decision(kernel, *self.decision_case(kernel, read_purpose='kernel-freeze-predecessor-use'),
                            reason='freeze-predecessor-read-context')

    def test_kernel_cannot_embed_future_freeze_result_or_decision_identity(self):
        _, result, binding = self.decision_case(self.kernel)
        for future in (result.result.reference, binding.reference):
            with self.subTest(future=future):
                kernel = seal(replace(self.kernel, environment_classes=future))
                self.check_decision(kernel, *self.decision_case(kernel), reason='freeze-kernel-output-cycle')

    def test_first_baseline_excludes_only_predecessor_migration_with_all_eight_results(self):
        kernel = self.first_kernel()
        sources = self.compose(kernel)
        self.assertEqual(tuple(verdict.identity for verdict in sources[-1].result.verdicts),
                         ('identity-encoding', 'negative-evolution', 'support-rollback'))
        self.check(kernel=kernel, inputs=sources)
        self.check(kernel=kernel, inputs=sources[:-1], reason='freeze-predecessor-count')

    def test_empty_or_plain_absent_predecessor_cannot_establish_an_exclusion(self):
        kernel = self.first_kernel()
        self.check(kernel=seal(replace(kernel, supported_predecessor=None)), reason='freeze-kernel-input')
        sources = self.compose(kernel, change_slot=7, include_exclusion=False)
        self.check(kernel=kernel, inputs=sources, reason='freeze-first-baseline-exclusion-required')
        sources = self.compose(self.kernel, change_slot=7, first_baseline=True)
        self.check(inputs=sources, reason='freeze-predecessor-unexpected-exclusion')

    def test_first_baseline_keeps_all_other_required_verdicts(self):
        kernel = self.first_kernel()
        for area in ('identity-encoding', 'negative-evolution', 'support-rollback'):
            with self.subTest(area=area):
                omitted = self.compose(kernel, change_slot=7, omitted=(area,))
                self.check(kernel=kernel, inputs=omitted, reason='freeze-predecessor-verdicts')
        overbroad = self.compose(kernel, change_slot=7, omitted=('negative-evolution',),
                                 exclusion_changes={'obligations': ('negative-evolution', 'predecessor-migration')})
        self.check(kernel=kernel, inputs=overbroad, reason='freeze-first-baseline-exclusion-coverage')

    def test_first_baseline_requires_current_authorized_evidence_for_exact_rule_and_kernel(self):
        kernel = self.first_kernel()
        for changes, reason in (
            ({'rule': ref('Fixture applicability-rule authority', 'other-rule')}, 'freeze-first-baseline-exclusion-binding'),
            ({'subject': self.kernel.reference}, 'freeze-first-baseline-exclusion-binding'),
            ({'execution': ref('Fixture runner', 'other-execution')}, 'freeze-first-baseline-exclusion-binding'),
            ({'outcome': 'unresolved'}, 'freeze-first-baseline-exclusion-current'),
            ({'decision_at': 18}, 'freeze-first-baseline-exclusion-current'),
            ({'expires_at': 20}, 'freeze-first-baseline-exclusion-current'),
        ):
            with self.subTest(changes=changes):
                self.check(kernel=kernel, inputs=self.compose(kernel, change_slot=7, exclusion_changes=changes), reason=reason)
        for changes, reason in (
            ({'state': 'revoked'}, 'freeze-first-baseline-exclusion-current'),
            ({'observed_at': 19}, 'freeze-first-baseline-exclusion-current'),
            ({'expires_at': 20}, 'freeze-first-baseline-exclusion-current'),
            ({'decision': ref('BP05 Gate Applicability Authority', 'other-decision')},
             'freeze-first-baseline-exclusion-binding'),
        ):
            with self.subTest(changes=changes):
                sources = self.compose(kernel, change_slot=7, exclusion_current_changes=changes)
                self.check(kernel=kernel, inputs=sources, reason=reason)
        wrong_signer = ref('BP05 Gate Applicability Authority', 'different-actor')
        self.check(kernel=kernel, inputs=self.compose(kernel, change_slot=7, exclusion_signer=wrong_signer),
                   reason='freeze-predecessor-issuer')
        sources = self.compose(kernel)
        source = sources[-1]
        invalid_frame = replace(source.exclusion.frame, tag=b'\x00' * 32)
        invalid = replace(source, exclusion=replace(source.exclusion, frame=invalid_frame))
        self.check(kernel=kernel, inputs=(*sources[:-1], invalid), reason='evidence-proof-unverified')

    def test_refreshing_exclusion_observation_does_not_reissue_the_decision_or_gate_result(self):
        kernel = self.first_kernel()
        earlier = self.compose(kernel)
        later = self.compose(kernel, now=21)
        self.assertEqual(earlier[-1].result, later[-1].result)
        self.assertEqual(earlier[-1].exclusion.observed, later[-1].exclusion.observed)
        self.assertNotEqual(earlier[-1].exclusion.current.reference, later[-1].exclusion.current.reference)
        self.check(kernel=kernel, inputs=later, now=21)
        replay = (*later[:-1], replace(later[-1], exclusion=earlier[-1].exclusion))
        self.check(kernel=kernel, inputs=replay, now=21, reason='freeze-first-baseline-exclusion-current')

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

    def test_signed_evidence_from_the_old_scope_cannot_support_reselected_results(self):
        # The original evidence retains its authenticated execution and scope.
        old = self.inputs[1].evidence
        kernel = seal(replace(self.kernel, lock_scope=replace(self.kernel.lock_scope, revision='2')))
        sources = self.compose(kernel)
        self.check(kernel=kernel, inputs=sources)
        # Rebind exact old envelopes in the otherwise valid new result composition.
        with_old_envelopes = self.compose(kernel, change_slot=1, evidence_override=old)
        self.check(kernel=kernel, inputs=with_old_envelopes, reason='freeze-predecessor-evidence-binding')

    def test_required_results_must_be_valid_before_dependent_execution(self):
        self.check(inputs=self.compose(self.kernel, change_slot=1, starts_at=10),
                   reason='freeze-predecessor-result-order')
        self.check(inputs=self.compose(self.kernel, change_slot=1, starts_at=11))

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

    def test_signed_member_must_match_the_selected_environment_and_dependency(self):
        for field in ('environment', 'dependency'):
            with self.subTest(field=field):
                self.check(inputs=self.compose(self.kernel, change_slot=1, changed_evidence_field=field),
                           reason='freeze-predecessor-verdict-evidence')

    def test_same_policy_identity_cannot_resolve_to_two_current_payloads(self):
        inputs = self.compose(self.kernel, change_slot=1, policy_conflict='same-reference')
        contract_policy = inputs[0].result_frame.policy
        lock_policy = inputs[1].result_frame.policy
        self.assertEqual(contract_policy.reference, lock_policy.reference)
        self.assertNotEqual(contract_policy.scope, lock_policy.scope)
        self.check(inputs=inputs, reason='freeze-predecessor-record-conflict')

    def test_independent_current_snapshots_cannot_claim_two_heads_for_one_policy(self):
        inputs = self.compose(self.kernel, change_slot=1, policy_conflict='different-head')
        contract_ref = inputs[0].result_frame.policy.reference
        lock_ref = inputs[1].result_frame.policy.reference
        self.assertEqual((contract_ref.owner, contract_ref.identity), (lock_ref.owner, lock_ref.identity))
        self.assertNotEqual(contract_ref.revision, lock_ref.revision)
        self.check(inputs=inputs, reason='freeze-predecessor-trust-head-conflict')

    def test_zero_target_declaration_must_be_explicit(self):
        declaration = self.kernel.qualification.declaration
        for bad in (
            None,
            seal(replace(declaration, targets=('extra-target',))),
            seal(replace(declaration, reference=ref('Application integration authority', 'unrelated-fact'))),
            seal(replace(declaration, reference=ref('BP02 Target Declaration Authority', 'fixture-alias'))),
            replace(declaration, reference=ref('Capability Governance Authority', 'unsealed-zero-target')),
        ):
            with self.subTest(declaration=bad):
                qualification = seal(replace(self.kernel.qualification, declaration=bad))
                kernel = seal(replace(self.kernel, qualification=qualification))
                self.check(kernel=kernel, reason='freeze-kernel-input')

    def test_kernel_content_cannot_embed_its_known_predecessor_result_identity(self):
        kernel = seal(replace(self.kernel, environment_classes=self.inputs[6].result.reference))
        self.check(kernel=kernel, inputs=self.compose(kernel), reason='freeze-kernel-output-cycle')
