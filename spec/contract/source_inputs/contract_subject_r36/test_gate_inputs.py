from dataclasses import replace
import unittest

from evidence_trust_r36.test_model import ref

from . import test_member_references
from .gate_inputs import Applicability, Definition, Obligation, compare_inputs, content_digest
from .test_subject import REPO


def sealed(record):
    return replace(record, reference=replace(record.reference, digest=content_digest(record)))


class ArtifactGateInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_member_references.MemberReferences()
        source.setUpClass()
        source.setUp()
        cls.selected_contract = source.selected
        cls.contract = source.subject_for(source.payloads)
        cls.payloads = source.payloads
        cls.contract_ref = replace(ref('Contract revision authority', 'fixture-contract'),
                                   digest='sha256:b4928bc1c5626e8d9b593ff4e0ba88102ff99f656dc6bee3b1f230b07d964c06')

    def setUp(self):
        obligation_areas = ('accepted-blueprint-adr', 'owner-traceability', 'machine-encoding',
                            'positive-conformance', 'negative-conformance', 'surface-compatibility')
        obligations = tuple(Obligation(area, ref('Fixture Predicate Authority', area),
                                       ref('Fixture Evidence Rule Authority', area)) for area in obligation_areas)
        self.definition = sealed(Definition(
            ref('BP05 Gate Definition Authority', 'contract-artifact'), 'ContractArtifactGate', 'ContractRevision',
            self.selected_contract.blueprint, self.contract_ref, (), obligations,
            ref('Fixture Evaluator Authority', 'evaluator'), ref('Fixture Authority', 'fixture'),
            ref('Fixture Policy Authority', 'policy'), ref('Fixture Profile Authority', 'profile'),
            ref('Fixture Applicability Rule Authority', 'required-rules'), ref('Fixture Policy Authority', 'validity'),
            ref('Fixture Policy Authority', 'revocation'), ref('Fixture Policy Authority', 'timeout-unknown'),
            ref('Fixture Result Authority', 'result-issuer'),
        ))
        self.applicability = self.applicability_for(self.definition)
        self.selected_definition = replace(self.definition, reference=replace(self.definition.reference,
            digest='sha256:e34f3aa2c684fad560506cc1afdda39b0160cdb906aaac29a7370544d0b380c9'))
        self.selected_applicability = replace(self.applicability, reference=replace(self.applicability.reference,
            digest='sha256:2a68070459720d4fdfd07d60d44640cc174105c57ee11a99ef00bf6af5e038d0'),
            definition=self.selected_definition.reference)

    def applicability_for(self, definition, /, **changes):
        result = Applicability(ref('BP05 Gate Applicability Authority', 'branch-applicability'), definition.reference,
                               self.contract_ref, definition.applicability_rules, 20, 22, 'required')
        return sealed(replace(result, **changes))

    def check(self, **changes):
        parameters = dict(selected_definition=self.selected_definition, definition=self.definition,
                          selected_applicability=self.selected_applicability, applicability=self.applicability,
                          selected_contract=self.selected_contract, contract=self.contract,
                          payloads=self.payloads, now=20, root=REPO)
        parameters.update(changes)
        return compare_inputs(**parameters)

    def check_definition(self, definition):
        decision = self.applicability_for(definition)
        return self.check(selected_definition=definition, definition=definition,
                          selected_applicability=decision, applicability=decision)

    def assert_unresolved(self, result, reason):
        self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_selected_contract_artifact_definition_and_required_decision(self):
        result = self.check()
        self.assertEqual((result.state, result.reason), ('revalidated', 'contract-artifact-gate-inputs-fixture-only'))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_definition_and_applicability_bind_independent_byte_selections(self):
        definition = replace(self.definition, evaluator=ref('Fixture Evaluator Authority', 'other-evaluator'))
        self.assert_unresolved(self.check_definition(definition), 'artifact-gate-input-integrity')
        definition = sealed(definition)
        self.assert_unresolved(self.check(definition=definition), 'artifact-gate-input-selection')
        decision = replace(self.applicability, expires_at=23)
        self.assert_unresolved(self.check(selected_applicability=decision, applicability=decision),
                               'artifact-gate-input-integrity')
        self.assert_unresolved(self.check(applicability=sealed(decision)), 'artifact-gate-input-selection')

    def test_catalog_branch_predecessors_and_all_six_obligation_areas(self):
        for change in (
            {'gate': 'ApplicationDependencyLockGate'}, {'branch': 'ApplicationBaselineRevision'},
            {'predecessors': (ref('Fixture Result Authority', 'extra-predecessor'),)},
            {'obligations': self.definition.obligations[:-1]},
            {'obligations': tuple(reversed(self.definition.obligations))},
            {'obligations': (self.definition.obligations[1], *self.definition.obligations[1:])},
        ):
            with self.subTest(change=tuple(change)):
                self.assert_unresolved(self.check_definition(sealed(replace(self.definition, **change))),
                                       'artifact-gate-catalog')

    def test_resealed_definition_still_needs_the_verified_blueprint_and_contract(self):
        for change in ({'blueprint': replace(self.definition.blueprint, adrs=self.definition.blueprint.adrs[:-1])},
                       {'contract': replace(self.contract_ref, digest='sha256:' + '0' * 64)}):
            with self.subTest(change=tuple(change)):
                self.assert_unresolved(self.check_definition(sealed(replace(self.definition, **change))),
                                       'artifact-gate-contract-binding')
        first, *rest = self.payloads
        changed = (replace(first, data=b'bad'), *rest)
        self.assert_unresolved(self.check(payloads=changed), 'contract-member-integrity')

    def test_applicability_is_for_the_exact_definition_subject_rules_and_time(self):
        for change in ({'definition': ref('BP05 Gate Definition Authority', 'other-gate')},
                       {'subject': replace(self.contract_ref, revision='2')},
                       {'rules': ref('Fixture Applicability Rule Authority', 'stale-rules')}):
            with self.subTest(change=tuple(change)):
                result = self.applicability_for(self.definition, **change)
                self.assert_unresolved(self.check(selected_applicability=result, applicability=result),
                                       'artifact-gate-applicability-binding')
        self.assert_unresolved(self.check(now=21), 'artifact-gate-applicability-unresolved')

    def test_no_unknown_or_exclusion_can_waive_this_required_gate(self):
        for outcome in ('not-applicable', 'unresolved'):
            result = self.applicability_for(self.definition, outcome=outcome)
            self.assert_unresolved(self.check(selected_applicability=result, applicability=result),
                                   'artifact-gate-applicability-unresolved')
