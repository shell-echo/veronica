from dataclasses import replace
import unittest

from evidence_trust_r36.test_model import ref

from . import test_gate_inputs
from .gate_definition import (
    Definition, Obligation, Predecessor, Rules, SelectedRules, _CATALOG, compare_definition, definition_digest,
)
from .test_subject import REPO


# Independent expected projections of the member11 catalog and member12 freeze table.
EXPECTED = {
    'ContractArtifactGate': (
        'ContractRevision', (),
        'accepted-blueprint-adr owner-traceability machine-encoding positive-conformance negative-conformance surface-compatibility',
    ),
    'ApplicationDependencyLockGate': (
        'ApplicationDependencyLockRevision',
        ('ContractArtifactGate/ContractRevision/contract/required',),
        'source license supply-chain security upgrade-exit',
    ),
    'ApplicationBaselineGate': (
        'ApplicationBaselineRevision',
        ('ContractArtifactGate/ContractRevision/contract/required',
         'ApplicationDependencyLockGate/ApplicationDependencyLockRevision/dependency-lock/required'),
        'components resources-errors-cleanup dependency-consumption',
    ),
    'PlatformIntegrationGate': (
        'PlatformIntegrationRevision',
        ('ContractArtifactGate/ContractRevision/baseline.contract/required',
         'ApplicationDependencyLockGate/ApplicationDependencyLockRevision/baseline.dependency-lock/required',
         'ApplicationBaselineGate/ApplicationBaselineRevision/baseline/required'),
        'kernel-witness cross-owner-composition',
    ),
    'ExtensionFreezeGate': (
        'ExtensionQualificationSubjectRevision',
        ('ApplicationBaselineGate/ApplicationBaselineRevision/test.baseline/test-depends-on-input',
         'PlatformIntegrationGate/PlatformIntegrationRevision/test.integration/test-depends-on-input'),
        'target-declaration qualified-pairs target-witness',
    ),
    'ReliabilityGate': (
        'KernelBaselineRevision', ('PlatformIntegrationGate/PlatformIntegrationRevision/integration/required',),
        'reliability-profile recovery-operability repeated-failure resource-cleanup',
    ),
    'SecurityGate': (
        'KernelBaselineRevision', ('PlatformIntegrationGate/PlatformIntegrationRevision/integration/required',),
        'security-data-authorization cross-lineage-content-credential',
    ),
    'CompatibilityEvolutionGate': (
        'KernelBaselineRevision', ('PlatformIntegrationGate/PlatformIntegrationRevision/integration/required',),
        'identity-encoding negative-evolution support-rollback predecessor-migration',
    ),
    'KernelFreezeGate': (
        'KernelBaselineRevision',
        ('ContractArtifactGate/ContractRevision/contract/required',
         'ApplicationDependencyLockGate/ApplicationDependencyLockRevision/dependency-lock/required',
         'ApplicationBaselineGate/ApplicationBaselineRevision/baseline/required',
         'PlatformIntegrationGate/PlatformIntegrationRevision/integration/required',
         'ExtensionFreezeGate/ExtensionQualificationSubjectRevision/extension-qualification/required',
         'ReliabilityGate/KernelBaselineRevision/same-kernel/required',
         'SecurityGate/KernelBaselineRevision/same-kernel/required',
         'CompatibilityEvolutionGate/KernelBaselineRevision/same-kernel/required'),
        'target-support-upgrade evidence-closure',
    ),
    'ModuleAdmissionGate': (
        'ModulePackageRevision', (),
        'frozen-kernel-contract target-compatibility source-license-security-isolation upgrade admitted-tests',
    ),
    'DeploymentQualificationGate': (
        'DeploymentRevision',
        ('ModuleAdmissionGate/ModulePackageRevision/formal-activation.module/each-applicable-module',),
        'frozen-kernel formal-activation environment-operations capacity-failure-backup-rollback',
    ),
    'EvaluationGate': (
        'EvaluationSubjectRevision', ('DeploymentQualificationGate/DeploymentRevision/deployment/required',),
        'activation-profile quality-correctness latency-cost intervention-operability',
    ),
    'ProductionReadinessGate': (
        'DeploymentRevision',
        ('DeploymentQualificationGate/DeploymentRevision/same-deployment/required',
         'EvaluationGate/EvaluationSubjectRevision/evaluation-for-deployment/required'),
        'evaluation-satisfied formal-activation reliability-security operations rollback-recovery',
    ),
}


def seal(value):
    return replace(value, reference=replace(value.reference, digest=definition_digest(value)))


class GateDefinitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        case = test_gate_inputs.ArtifactGateInputs
        case.setUpClass()
        cls.contract = case.selected_contract
        cls.contract_ref = case.contract_ref
        cls.payloads = case.payloads

    def definition(self, gate):
        branch, predecessors, areas = EXPECTED[gate]
        rows = tuple(Obligation(
            area, area, ref('Fixture predicate authority', area), ref('Fixture evidence-rule authority', area),
            'first-baseline' if area == 'predecessor-migration' else 'none',
        ) for area in areas.split())
        rules = Rules(
            obligations=rows,
            evaluator=ref('Fixture evaluator authority', 'evaluator'),
            fixture=ref('Fixture authority', 'fixture'),
            policy=ref('Fixture policy authority', 'policy'),
            profile=ref('Fixture profile authority', 'profile'),
            evidence=ref('Fixture evidence-rule authority', 'evidence'),
            applicability=ref('Fixture applicability-rule authority', 'applicability'),
            validity=ref('Fixture validity-rule authority', 'validity'),
            revocation=ref('Fixture revocation-rule authority', 'revocation'),
            timeout_unknown=ref('Fixture timeout authority', 'timeout'),
            result_issuer=ref('Fixture result authority', 'result-issuer'),
            timeout_outcome='unresolved',
            unknown_outcome='unresolved',
        )
        return seal(Definition(
            ref('BP05 Gate Definition Authority', gate), gate, branch, self.contract.blueprint, self.contract_ref,
            tuple(Predecessor(*item.split('/')) for item in predecessors), rules,
        ))

    def check(self, definition, reason='gate-definition-catalog-fixture-only', *, selected=None, rules=None,
              contract=None, payloads=None):
        selected = definition if selected is None else selected
        rules = SelectedRules(selected.gate, selected.contract, selected.rules) if rules is None else rules
        result = compare_definition(
            selected, definition, rules, self.contract, self.contract if contract is None else contract,
            self.payloads if payloads is None else payloads, root=REPO,
        )
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason.endswith('fixture-only') else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_all_r36_catalog_rows_accept_the_exact_branch_and_predecessors(self):
        self.assertEqual(set(_CATALOG), set(EXPECTED))
        for gate, (branch, _, _) in EXPECTED.items():
            with self.subTest(gate=gate):
                definition = self.definition(gate)
                self.check(definition)
                self.check(seal(replace(definition, branch='other-' + branch)), 'gate-definition-catalog')

    def test_new_gate_name_cannot_be_introduced_by_resealing_the_definition(self):
        old = self.definition('ContractArtifactGate')
        self.check(seal(replace(old, gate='CustomGate')), 'gate-definition-catalog')

    def test_each_unconditional_freeze_predecessor_is_required(self):
        old = self.definition('KernelFreezeGate')
        for index, row in enumerate(old.predecessors):
            with self.subTest(gate=row.gate):
                reduced = old.predecessors[:index] + old.predecessors[index + 1:]
                self.check(seal(replace(old, predecessors=reduced)), 'gate-definition-catalog')

    def test_predecessor_condition_and_subject_binding_are_part_of_the_catalog(self):
        for gate in ('ExtensionFreezeGate', 'DeploymentQualificationGate', 'ProductionReadinessGate'):
            old = self.definition(gate)
            for field, other in (('gate', 'KernelFreezeGate'), ('branch', old.branch + '-other'),
                                 ('subject_binding', 'alternate'), ('condition', 'weakened')):
                with self.subTest(gate=gate, field=field):
                    first = replace(old.predecessors[0], **{field: other})
                    self.check(seal(replace(old, predecessors=(first, *old.predecessors[1:]))),
                               'gate-definition-catalog')

    def test_missing_and_duplicate_obligations_are_rejected(self):
        old = self.definition('ContractArtifactGate')
        rows = old.rules.obligations
        for invalid in (rows[1:], (*rows, rows[0]), (replace(rows[0], area='extra'), *rows[1:])):
            changed = seal(replace(old, rules=replace(old.rules, obligations=invalid)))
            self.check(changed, 'gate-definition-obligations')

    def test_second_predicate_within_an_area_requires_independent_selection(self):
        old = self.definition('ContractArtifactGate')
        rows = old.rules.obligations
        more = (*rows, replace(rows[0], identity='other-proof'))
        changed = seal(replace(old, rules=replace(old.rules, obligations=more)))
        self.check(changed)
        self.check(changed, 'gate-definition-rules-selection',
                   rules=SelectedRules(old.gate, old.contract, old.rules))

    def test_first_baseline_exclusion_applies_only_to_predecessor_migration(self):
        old = self.definition('CompatibilityEvolutionGate')
        rows = old.rules.obligations
        for index, exclusion in ((0, 'first-baseline'), (1, 'first-baseline'), (3, 'none'), (3, 'other')):
            with self.subTest(index=index, exclusion=exclusion):
                changed = (*rows[:index], replace(rows[index], exclusion=exclusion), *rows[index + 1:])
                self.check(seal(replace(old, rules=replace(old.rules, obligations=changed))),
                           'gate-definition-obligation-exclusion')
        ordinary = self.definition('SecurityGate')
        first, *rest = ordinary.rules.obligations
        self.check(seal(replace(ordinary, rules=replace(
            ordinary.rules, obligations=(replace(first, exclusion='first-baseline'), *rest),
        ))), 'gate-definition-obligation-exclusion')

    def test_each_selected_rule_reference_and_predicate_is_exact(self):
        old = self.definition('SecurityGate')
        rules = SelectedRules(old.gate, old.contract, old.rules)
        fields = ('evaluator', 'fixture', 'policy', 'profile', 'evidence', 'applicability', 'validity',
                  'revocation', 'timeout_unknown', 'result_issuer')
        for name in fields:
            with self.subTest(name=name):
                candidate = seal(replace(old, rules=replace(old.rules, **{
                    name: replace(getattr(old.rules, name), revision='2'),
                })))
                self.check(candidate, 'gate-definition-rules-selection', rules=rules)
        for name in ('predicate', 'evidence_rule'):
            with self.subTest(name=name):
                first, *others = old.rules.obligations
                changed = replace(first, **{name: ref(getattr(first, name).owner, 'other-' + name)})
                candidate = seal(replace(old, rules=replace(old.rules, obligations=(changed, *others))))
                self.check(candidate, 'gate-definition-rules-selection', rules=rules)

    def test_timeout_and_unknown_cannot_imply_a_pass(self):
        old = self.definition('KernelFreezeGate')
        for name in ('timeout_outcome', 'unknown_outcome'):
            with self.subTest(name=name):
                candidate = seal(replace(old, rules=replace(old.rules, **{name: 'passed'})))
                self.check(candidate, 'gate-definition-unknown-policy')

    def test_resealed_definition_requires_complete_original_blueprint_and_contract(self):
        old = self.definition('EvaluationGate')
        shortened = replace(old.blueprint, adrs=old.blueprint.adrs[:-1])
        self.check(seal(replace(old, blueprint=shortened)), 'gate-definition-contract-binding')
        self.check(seal(replace(old, contract=replace(old.contract, revision='2'))), 'gate-definition-contract-binding')
        first, *rest = self.payloads
        self.check(old, 'contract-member-integrity', payloads=(replace(first, data=b'changed'), *rest))
        self.check(old, 'contract-subject-drift', contract=replace(self.contract, revision='2'))

    def test_independently_selected_definition_and_issuer_cannot_be_replaced(self):
        old = self.definition('DeploymentQualificationGate')
        bad_owner = seal(replace(old, reference=ref('Fixture evaluator authority', old.reference.identity)))
        self.check(bad_owner, 'gate-definition-input')
        unsealed = replace(old, reference=replace(old.reference, revision='2'))
        self.check(unsealed, 'gate-definition-selection')
        self.check(seal(unsealed), 'gate-definition-selection', selected=old)
