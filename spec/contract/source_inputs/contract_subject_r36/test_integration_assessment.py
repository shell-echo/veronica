from dataclasses import replace
import sqlite3
import unittest

from evidence_trust_r36 import test_authenticated_inline, test_inline_closure
from evidence_trust_r36.inline_closure import Bundle, Evaluation, Manifest
from evidence_trust_r36.model import Evidence, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref

from . import (
    test_baseline_result_use, test_gate_applicability, test_gate_definition, test_gate_policy,
    test_gate_result_binding, test_gate_result_verdicts, test_integration_predecessors,
)
from .artifact_assessment import EvidenceInputs
from .gate_applicability import Subject
from .gate_definition import Obligation, SelectedRules
from .gate_policy import PolicyUse
from .gate_result_binding import ApplicabilityInputs, PolicyInputs, ResultBinding
from .gate_result_verdicts import ObligationVerdict, VerdictCandidate
from .integration_assessment import (
    BranchObservation, BranchRequirement, CompositionMeasurement, CompositionPredicate, CoverageObservation,
    IntegrationClosure, LinkObservation, OwnerLink, WitnessMeasurement, WitnessPredicate, WitnessRow,
    READ_PURPOSE, SOURCE_PURPOSE, compare_integration_assessment, content_digest, measurement_bytes,
)


def seal(value):
    return replace(value, reference=replace(value.reference, digest=content_digest(value)))


# Independent coverage selection from member10, excluding its separately applicable public-target row.
COVERAGE = (
    'Core admission and identity', 'Capability governance and replacement', 'Multi-agent',
    'Context and Workspace', 'Durable recovery', 'Delivery and client state',
    'Isolation and content security', 'Settlement and usage', 'Data lifecycle',
    'Operability and observation', 'Tenant-shared MCP', 'Principal-private MCP',
    'Tenant-shared Skill', 'Principal-private Skill',
)


class IntegrationAssessmentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_integration_predecessors.IntegrationPredecessorTest.setUpClass()

    def setUp(self):
        fixture = test_integration_predecessors.IntegrationPredecessorTest()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture, self.case = fixture, fixture.case
        self.baseline = fixture.baseline
        self.reader, self.lineage = self.case.reader, self.case.lineage
        self.producer = ref('Fixture Producer', 'integration-assessor')
        interface = ref('Fixture Interface', 'integration-shared')
        integration = test_baseline_result_use.seal(replace(
            fixture.integration, composition=tuple(replace(row, interfaces=(*row.interfaces, interface))
                                                   for row in fixture.integration.composition)))
        self.integration = integration
        self.witness = seal(WitnessPredicate(
            ref('Fixture Predicate Authority', 'integration-witness'), integration.reference,
            ref('BP02 Target Declaration Authority', 'selected-targets'),
            tuple(self.witness_row(index, coverage) for index, coverage in enumerate(COVERAGE)),
        ))
        link = seal(OwnerLink(ref('Fixture Composition Authority', 'controller-reporter'),
                              integration.composition[0].component, integration.composition[1].component,
                              ref('Fixture Source Authority', 'controller-owner'),
                              ref('Fixture Consumer Authority', 'reporter-owner'), interface,
                              integration.configurations[0]))
        self.composition = seal(CompositionPredicate(ref('Fixture Predicate Authority', 'integration-composition'),
                                                      integration.reference, (link,)))
        original = fixture.gate
        authority = self.case.fixture.policy_revision.issuer
        self.policy_revision = test_gate_policy.seal(replace(
            self.case.fixture.policy_revision, reference=ref(authority.owner, 'integration-policy'),
            gate='PlatformIntegrationGate'))
        obligations = (
            Obligation('witness-coverage', 'kernel-witness', self.witness.reference,
                       ref('Fixture Evidence Rule', 'witness-coverage')),
            Obligation('composition-coverage', 'cross-owner-composition', self.composition.reference,
                       ref('Fixture Evidence Rule', 'composition-coverage')),
        )
        rules = replace(original.definition.rules, obligations=obligations, policy=self.policy_revision.reference)
        definition = test_gate_definition.seal(replace(original.definition, rules=rules))
        self.gate = replace(original, selected=definition, definition=definition,
                            rules=SelectedRules(definition.gate, definition.contract, rules))
        fixture.prepare(self.gate, integration)
        self.own_inputs()

    def witness_row(self, index, coverage):
        identity = f'witness-{index}'
        owner = ref(f'Fixture Domain Authority {index}', f'owner-{index}')
        return WitnessRow(
            coverage, ref('BP05 Witness Scenario Authority', identity),
            ref('BP05 Witness Applicability Authority', 'witness-applicability'),
            ref('Fixture Applicability Rule', identity), ref('Fixture Witness', identity),
            ref('Fixture Evaluator', identity), self.baseline.implementation,
            ref('Fixture Environment', 'integration-witness-environment'),
            (self.baseline.contract, self.integration.reference),
            tuple(BranchRequirement(ref('Fixture Branch Authority', f'{identity}-{kind}'), kind, owner, expected)
                  for kind, expected in (('positive', 'completed'), ('negative', 'denied'), ('fault', 'recovered'))),
        )

    def own_inputs(self):
        case = self.case
        base = case.fixture
        definition = self.gate.definition
        subject = Subject(self.integration.reference, definition.branch, 'integration')
        scope = base.policy.observed.execution.scope
        decision = test_gate_applicability.seal(replace(
            base.applicability.observed, reference=ref(base.applicability.issuer.owner, 'integration-own-decision'),
            definition=definition.reference, subject=subject, rules=definition.rules.applicability,
            observed_at=22, expires_at=30))
        cut = test_gate_applicability.seal(replace(
            base.applicability.rule_cut, reference=ref(base.applicability.rule_issuer.owner, 'integration-own-rule'),
            definition=definition.reference, rules=definition.rules.applicability, observed_at=22, expires_at=30))
        app = tuple((Evidence(row.reference, kind, row.issuer, definition.reference, subject.reference,
                              decision.reference, scope), 'gate-applicability-use')
                    for row, kind in ((decision, 'gate-applicability'), (cut, 'gate-rule-observation')))
        self.applicability = ApplicabilityInputs(decision, decision, cut, decision.issuer, cut.issuer,
                                                 case.frames(app, 'integration-own-app'))
        original = base.policy.observed
        execution = test_gate_policy.seal(replace(
            original.execution, reference=ref('Fixture runner', 'integration-execution'),
            definition=definition.reference, subject=subject.reference, branch=subject.branch,
            evaluator=definition.rules.evaluator, fixture=definition.rules.fixture,
            policy=self.policy_revision.reference, profile=definition.rules.profile, purpose=subject.purpose))
        selection = test_gate_policy.seal(replace(
            original.selection, reference=ref(self.policy_revision.issuer.owner, 'integration-own-preselect'),
            policy=self.policy_revision.reference, definition=definition.reference, subject=subject.reference,
            execution=execution.reference))
        current = test_gate_policy.seal(replace(
            original.current, reference=ref(self.policy_revision.issuer.owner, 'integration-own-current'),
            policy=self.policy_revision.reference, definition=definition.reference, subject=subject.reference,
            execution=execution.reference, observed_at=22, expires_at=30))
        use = PolicyUse(self.policy_revision, execution, selection, current)
        proofs = tuple((Evidence(row.reference, 'gate-policy-observation', row.issuer,
                                 execution.definition, execution.subject, execution.reference, scope), 'gate-policy-use')
                       for row in (selection, current))
        self.policy = PolicyInputs(use, use, self.policy_revision.issuer, case.frames(proofs, 'integration-own-policy'))
        self.binding = test_gate_result_binding.seal(ResultBinding(
            ref(self.reader.owner, 'integration-binding'), self.reader, definition.reference, subject, decision.reference,
            cut.reference, self.policy_revision.reference, selection.reference, current.reference, execution.reference,
        ))

    def witness_measurement(self):
        applications, branches = [], []
        for index, row in enumerate(self.witness.rows):
            applications.append(seal(CoverageObservation(
                ref(row.applicability_issuer.owner, f'witness-app-{index}'),
                row.applicability_issuer, self.integration.reference, self.witness.reference,
                row.coverage, row.scenario, row.applicability_rule, self.witness.target_declaration,
                'required', 22, 30,
            )))
            for branch in row.branches:
                branches.append(seal(BranchObservation(
                    ref(branch.owner.owner, f'observed-{branch.reference.identity}'), branch.owner,
                    self.integration.reference, row.scenario, branch.reference,
                    ref('Fixture Witness Runner', f'run-{branch.reference.identity}'), row.fixture, row.evaluator,
                    row.implementation, row.environment, row.inputs, branch.expected, False, True, 21,
                )))
        return WitnessMeasurement(tuple(applications), tuple(branches))

    def composition_measurement(self):
        link = self.composition.links[0]
        fact = ref('Fixture Source Fact', 'committed-fact')
        cut = ref('Fixture Source Cut', 'current-cut')
        source, consumer = tuple(seal(LinkObservation(
            ref(owner.owner, f'link-{role}'), owner, self.integration.reference, link.reference,
            role, fact, cut, 'current', 22, 23,
        )) for owner, role in ((link.source_owner, 'source'), (link.consumer_owner, 'consumer')))
        return CompositionMeasurement((source,), (consumer,))

    def source_frames(self, witness, composition):
        # Use a separate policy identity for each artifact class/issuer pair.
        trust = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(trust.doCleanups)
        trust.reader, trust.lineage = self.reader, self.lineage
        trust.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        trust.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        trust.store_by_class, trust.secrets = {}, {}
        execution = self.policy.observed.execution
        trust.evaluation = Evaluation(execution.definition, execution.subject, execution.reference, execution.scope)

        def policy_for(kind, issuer):
            key = kind, issuer
            if key not in trust.store_by_class:
                identity = f'integration-source-{len(trust.store_by_class)}'
                token = ref('Fixture Key Custodian', identity)
                trust.secrets[token] = bytes([len(trust.secrets) + 1]) * 32
                policy = TrustPolicy(ref(trust.authority.owner, identity), kind, execution.scope, issuer,
                                     'fixture-hmac-sha256', token, ref(token.owner, identity + '-verify'),
                                     trust.bp03, ref(trust.authority.owner, 'revocation-rule'), 10, 80)
                db = sqlite3.connect(':memory:', isolation_level=None)
                trust.addCleanup(db.close)
                store = PolicyStore(db, identity=identity, artifact_class=kind, authority=trust.authority, create=True)
                change = Change('issue-' + identity, 'issue', policy, None, 20, trust.authority,
                                ref('Fixture Authorization', 'issue-' + identity), trust.bp03)
                trust.store_by_class[key] = (policy, store, store.apply(selected=change, observed=change).checkpoint)
            return trust.store_by_class[key]

        trust.policy_for = policy_for
        records = []
        for index, row in enumerate(witness.applicability):
            records.append((row, 'integration-witness-applicability'))
            records.extend((branch, 'integration-witness-branch') for branch in witness.branches[index*3:index*3+3])
        for source, consumer in zip(composition.sources, composition.consumers):
            records.extend(((source, 'integration-composition-source'), (consumer, 'integration-composition-consumer')))
        frames = []
        for index, (record, kind) in enumerate(records):
            frame = trust.frame(kind, record.reference, execution.reference, record.issuer)
            identity = f'integration-source-access-{index}'
            request = replace(frame.request, reference=ref('Fixture Runner', identity), purpose=SOURCE_PURPOSE)
            handling = replace(frame.handling, request=request, observed_at=22, expires_at=23,
                               reference=ref('Data Handling Authority', identity))
            authorization = replace(frame.authorization, request=request, handling=handling.reference,
                                    observed_at=22, expires_at=23, reference=ref('BP03 Authorization Authority', identity))
            frame = replace(frame, request=request, cut=replace(frame.cut, observed_at=22, expires_at=23),
                            handling=handling, selected_handling=handling, authorization=authorization,
                            selected_authorization=authorization)
            frames.append(frame)
            self.case.case.verifiers[request] = trust.verify
        trust.frames = tuple(frames)
        return trust.frames

    def assessment(self, *, witness=None, composition=None, outcomes=('passed', 'passed'), alter_payload=None):
        witness = self.witness_measurement() if witness is None else witness
        composition = self.composition_measurement() if composition is None else composition
        source_frames = self.source_frames(witness, composition)
        execution = self.policy.observed.execution
        inline = test_inline_closure.InlineClosure()
        inline.evaluation = Evaluation(execution.definition, execution.subject, execution.reference, execution.scope)
        obligations = self.gate.definition.rules.obligations
        items, payloads = [], []
        for index, (obligation, predicate, measurement) in enumerate(zip(
                obligations, (self.witness, self.composition), (witness, composition))):
            raw = measurement_bytes(execution, obligation, predicate, measurement, self.producer, 21)
            if index == 0 and alter_payload is not None:
                raw = alter_payload(raw)
            payload = inline.payload('integration-' + obligation.identity, raw)
            item = replace(inline.item(payload, obligation.identity), producer=self.producer, execution=execution.reference,
                           evaluator=execution.evaluator, fixture=execution.fixture, dependency=self.baseline.lock)
            items.append(item)
            payloads.append(payload)
        manifest = test_inline_closure.sealed(Manifest(ref('Fixture Assembler', 'integration-manifest'),
                                                       inline.evaluation, tuple(items)))
        bundle = test_inline_closure.sealed(Bundle(ref('Fixture Packager', 'integration-bundle'), manifest.reference,
                                                   tuple(item.reference for item in items)))
        records = tuple((Evidence(reference, kind, issuer, execution.definition, execution.subject,
                                  execution.reference, execution.scope), READ_PURPOSE)
                        for reference, kind, issuer in (
                            (manifest.reference, 'manifest', ref('Fixture Assembler', 'integration-assembler')),
                            (bundle.reference, 'bundle', ref('Fixture Packager', 'integration-packager')),
                            *((item.reference, 'member', item.producer) for item in items),
                        ))
        evidence = EvidenceInputs(manifest, manifest, bundle, bundle, tuple(payloads),
                                  self.case.frames(records, 'integration-assessment-evidence'))
        closure = seal(IntegrationClosure(
            ref(self.reader.owner, 'integration-closure'), self.binding.reference,
            self.fixture.contract_input.observed.result, self.fixture.lock_input.observed.result,
            self.fixture.baseline_input.observed.result, manifest.reference, bundle.reference,
        ))
        verdicts = tuple(ObligationVerdict(row.identity, outcome, f'integration-{row.area}-{outcome}')
                         for row, outcome in zip(obligations, outcomes))
        outcome = 'failed' if 'failed' in outcomes else 'unresolved' if 'unresolved' in outcomes else 'passed'
        candidate = test_gate_result_verdicts.seal(VerdictCandidate(
            ref(self.reader.owner, 'integration-candidate'), closure.reference, self.producer, 21,
            verdicts, outcome, f'integration-{outcome}', 22, 24,
        ))
        return dict(witness_measurement=witness, composition_measurement=composition,
                    source_frames=source_frames, evidence=evidence, closure=closure, selected=candidate, observed=candidate)

    def check(self, reason='integration-assessment-fixture-only', *, inputs=None, **changes):
        args = self.fixture.arguments()
        args.update(self.assessment() if inputs is None else inputs)
        args.update(binding=self.binding, applicability=self.applicability, policy=self.policy,
                    witness=self.witness, composition=self.composition, producer=self.producer,
                    reader=self.reader, lineage=self.lineage)
        args.update(changes)
        result = compare_integration_assessment(**args)
        self.assertEqual((result.state, result.reason),
                         ('revalidated' if reason == 'integration-assessment-fixture-only' else 'unresolved', reason))
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        return args['verify']

    def test_all_required_rows_and_predecessors_are_independently_revalidated(self):
        inputs = self.assessment()
        self.assertEqual(len(inputs['witness_measurement'].branches), 42)
        self.assertEqual(len(inputs['source_frames']), 58)
        self.assertEqual(self.check(inputs=inputs).call_count, 153)

    def test_each_negative_branch_must_observe_intended_outcome_and_absence_of_effect(self):
        witness = self.witness_measurement()
        branch = witness.branches[1]
        for changes, outcome in (({'outcome': 'completed'}, 'failed'), ({'unauthorized_effect': True}, 'failed'),
                                 ({'cleanup_complete': False}, 'unresolved'), ({'outcome': None}, 'unresolved')):
            with self.subTest(changes=changes):
                altered = replace(witness, branches=(witness.branches[0], seal(replace(branch, **changes)),
                                                     *witness.branches[2:]))
                self.check(inputs=self.assessment(witness=altered, outcomes=(outcome, 'passed')))
                self.check('integration-assessment-verdict', inputs=self.assessment(witness=altered))

    def test_required_coverage_and_current_proof_cannot_be_waived(self):
        witness = self.witness_measurement()
        self.check('integration-assessment-observation', witness_measurement=replace(witness, branches=witness.branches[:-1]))
        row = witness.applicability[0]
        unavailable = replace(witness, applicability=(seal(replace(row, classification='not-applicable')),
                                                      *witness.applicability[1:]))
        self.check('integration-assessment-verdict', inputs=self.assessment(witness=unavailable))
        self.check(inputs=self.assessment(witness=unavailable, outcomes=('unresolved', 'passed')))

    def test_mixed_branch_failures_and_unknowns_cannot_be_overridden(self):
        witness = self.witness_measurement()
        for failed_index, unknown_index in ((1, -1), (-1, 1)):
            branches = list(witness.branches)
            branches[failed_index] = seal(replace(branches[failed_index], unauthorized_effect=True))
            branches[unknown_index] = seal(replace(branches[unknown_index], cleanup_complete=False))
            measurement = replace(witness, branches=tuple(branches))
            with self.subTest(failed_index=failed_index):
                self.check(inputs=self.assessment(witness=measurement, outcomes=('failed', 'passed')))
                self.check('integration-assessment-verdict', inputs=self.assessment(
                    witness=measurement, outcomes=('unresolved', 'passed')))
                self.check('integration-assessment-verdict', inputs=self.assessment(witness=measurement))

    def test_execution_identity_and_measurement_content_are_independently_bound(self):
        witness = self.witness_measurement()
        duplicate = seal(replace(witness.branches[1], execution=witness.branches[0].execution))
        self.check('integration-assessment-observation', witness_measurement=replace(
            witness, branches=(witness.branches[0], duplicate, *witness.branches[2:])))
        self.check('integration-assessment-measurement-content', inputs=self.assessment(alter_payload=lambda _: b'opaque'))

    def test_witness_roles_require_distinct_logical_identities(self):
        inputs = self.assessment()
        first, last = self.witness.rows[0], self.witness.rows[-1]
        fixture_alias = ref(last.scenario.owner, last.scenario.identity, '2')
        conflicting_predicate = seal(replace(self.witness, rows=(replace(first, fixture=fixture_alias),
                                                                *self.witness.rows[1:])))
        self.check('integration-assessment-input', inputs=inputs, witness=conflicting_predicate)

        measurement = inputs['witness_measurement']
        for other in (first.scenario, last.scenario, last.fixture, measurement.branches[-1].execution):
            with self.subTest(other=other):
                alias = ref(other.owner, other.identity, '2')
                branch = seal(replace(measurement.branches[0], execution=alias))
                conflicting = replace(measurement, branches=(branch, *measurement.branches[1:]))
                self.check('integration-assessment-observation', inputs=inputs, witness_measurement=conflicting)

    def test_cross_owner_exact_fact_cut_and_unknown(self):
        composition = self.composition_measurement()
        consumer = composition.consumers[0]
        for changes, outcome in (({'fact': ref('Fixture Source Fact', 'different')}, 'failed'),
                                 ({'source_cut': ref('Fixture Source Cut', 'other')}, 'failed'),
                                 ({'status': 'unknown', 'fact': None}, 'unresolved')):
            changed = replace(composition, consumers=(seal(replace(consumer, **changes)),))
            self.check(inputs=self.assessment(composition=changed, outcomes=('passed', outcome)))
            self.check('integration-assessment-verdict', inputs=self.assessment(composition=changed))

    def test_cross_owner_requires_distinct_logical_owners(self):
        inputs = self.assessment()
        link = self.composition.links[0]
        alias = ref(link.source_owner.owner, link.source_owner.identity, '2')
        conflicting = seal(replace(self.composition, links=(seal(replace(link, consumer_owner=alias)),)))
        self.check('integration-assessment-input', inputs=inputs, composition=conflicting)

    def test_independent_owner_proofs_and_three_exact_result_refs_are_required(self):
        inputs = self.assessment()
        frames = inputs['source_frames']
        self.check('integration-source-coverage', inputs=inputs, source_frames=frames[:-1])
        self.check('evidence-proof-unverified', inputs=inputs, source_frames=(*frames[:-1], replace(frames[-1], tag=bytes(32))))
        closure = seal(replace(inputs['closure'], lock_result=ref('Fixture Result Authority', 'other-lock')))
        candidate = test_gate_result_verdicts.seal(replace(inputs['observed'], closure=closure.reference))
        self.check('integration-assessment-predecessor-binding', inputs=inputs, closure=closure,
                   selected=candidate, observed=candidate)
