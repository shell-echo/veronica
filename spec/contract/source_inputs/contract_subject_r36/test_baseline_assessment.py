from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36 import test_inline_closure
from evidence_trust_r36.inline_closure import Bundle, Evaluation, Manifest, MAX_MEMBER_BYTES
from evidence_trust_r36.model import Evidence
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import (
    test_baseline_predecessors, test_dependency_lock_predecessor, test_gate_applicability,
    test_gate_definition, test_gate_policy, test_gate_result_binding, test_gate_result_verdicts,
)
from .artifact_assessment import EvidenceInputs
from .baseline_assessment import (
    BaselineClosure, BaselinePredecessorInputs, BuildRun, CheckValue, DependencyExpectation,
    Measurement, Predicate, READ_PURPOSE, compare_baseline_assessment, content_digest, measurement_bytes,
)
from .dependency_lock_predecessor import BaselineRevision, ComponentBinding
from .gate_applicability import Subject
from .gate_definition import Obligation, SelectedRules
from .gate_policy import PolicyUse
from .gate_result_binding import ApplicabilityInputs, PolicyInputs, ResultBinding
from .gate_result_verdicts import ObligationVerdict, VerdictCandidate
from .test_subject import REPO


def seal(record):
    return replace(record, reference=replace(record.reference, digest=content_digest(record)))


class BaselineAssessmentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_baseline_predecessors.BaselinePredecessorsTest.setUpClass()

    def setUp(self):
        self.prepare()

    def prepare(self, *, repetitions=3, dependency_count=2):
        self.dependencies = tuple(ref('Fixture Locked Package', f'package-{chr(65+index)}'
                                      if index < 2 else f'package-{index}') for index in range(dependency_count))
        fixture = test_baseline_predecessors.BaselinePredecessorsTest()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.case = case = fixture.case
        self.producer = ref('Fixture Producer', 'baseline-assessor')
        self.baseline = test_dependency_lock_predecessor.seal(BaselineRevision(
            case.baseline.reference, case.baseline.contract, case.baseline.lock,
            ref('Fixture Implementation', 'baseline-implementation'),
            ref('Fixture Build', 'baseline-output'), ref('Fixture Profile', 'baseline-operating-profile'),
            tuple(ComponentBinding(ref('Fixture Component', name), ref('Fixture Implementation', name),
                                   ref('Fixture Build', name)) for name in ('controller', 'reporter')),
        ))
        self.predicates = tuple(self.predicate(component, kind)
                                for component in self.baseline.components
                                for kind in ('conformance', 'resource', 'error', 'cleanup', 'dependency'))
        # The expected independent definition names one predicate for each selected component and kind.
        areas = {'conformance': 'components', 'resource': 'resources-errors-cleanup',
                 'error': 'resources-errors-cleanup', 'cleanup': 'resources-errors-cleanup',
                 'dependency': 'dependency-consumption'}
        obligations = tuple(Obligation(
            f'{predicate.component.identity}-{predicate.kind}', areas[predicate.kind], predicate.reference,
            ref('Fixture Evidence Rule', f'{predicate.component.identity}-{predicate.kind}'))
            for predicate in self.predicates)
        original_gate = case.baseline_gate
        self.policy_revision = test_gate_policy.seal(replace(
            case.policy.observed.policy, reference=ref(case.policy.issuer.owner, 'baseline-policy'),
            gate='ApplicationBaselineGate', repetitions=repetitions))
        definition = test_gate_definition.seal(replace(
            original_gate.definition, rules=replace(original_gate.definition.rules, obligations=obligations,
                                                    policy=self.policy_revision.reference)))
        self.gate = replace(original_gate, selected=definition, definition=definition,
                            rules=SelectedRules(definition.gate, definition.contract, definition.rules))
        case.baseline_gate, case.baseline = self.gate, self.baseline
        case.use = test_dependency_lock_predecessor.seal(replace(
            case.use, baseline=self.baseline.reference, definition=definition.reference))
        case.issuer_frame = case.issuer_proof(case.use)
        artifact_use = test_baseline_predecessors.seal(replace(
            fixture.direct.observed, baseline=self.baseline.reference, baseline_definition=definition.reference))
        direct = replace(fixture.direct, selected=artifact_use, observed=artifact_use,
                         issuer_frame=fixture.proof(artifact_use))
        self.previous = BaselinePredecessorInputs(
            case.history.store, case.use, case.use, case.gate, case.applicability, case.policy, case.predecessor,
            case.evidence, case.current_applicability, case.current_policy, case.issuer_frame,
            case.options['producer'], direct,
        )
        self.reader, self.lineage = case.reader, case.lineage
        self.own_inputs()

    def predicate(self, component, kind):
        identity = f'{component.reference.identity}-{kind}'
        target = ref('Fixture Check Target', identity)
        expectations = {
            'conformance': (CheckValue(target, 'passed'),),
            'resource': (CheckValue(target, 70),),
            'error': (CheckValue(target, ref('Fixture Error Class', 'expected')),),
            'cleanup': (CheckValue(target, 'released'),),
            'dependency': DependencyExpectation(self.dependencies),
        }
        return seal(Predicate(ref('Fixture Predicate Authority', identity), self.baseline.reference,
                              component.reference, kind, expectations[kind]))

    def own_inputs(self, suffix=""):
        self.suffix = suffix
        case = self.case
        definition = self.gate.definition
        subject = Subject(self.baseline.reference, definition.branch, 'baseline')
        scope = case.policy.observed.execution.scope
        decision = test_gate_applicability.seal(replace(
            case.current_applicability.observed,
            reference=ref(case.applicability.issuer.owner, 'baseline-decision' + self.suffix),
            definition=definition.reference, subject=subject, rules=definition.rules.applicability,
        ))
        cut = test_gate_applicability.seal(replace(
            case.current_applicability.rule_cut, reference=ref(case.applicability.rule_issuer.owner, 'baseline-rule-cut' + self.suffix),
            definition=definition.reference, rules=definition.rules.applicability,
        ))
        app_records = tuple((Evidence(record.reference, kind, record.issuer, definition.reference,
                                      subject.reference, decision.reference, scope), 'gate-applicability-use')
                            for record, kind in ((decision, 'gate-applicability'), (cut, 'gate-rule-observation')))
        self.applicability = ApplicabilityInputs(decision, decision, cut, decision.issuer, cut.issuer,
                                                 case.frames(app_records, 'baseline-applicability'))
        execution = test_gate_policy.seal(replace(
            case.policy.observed.execution, reference=ref('Fixture runner', 'baseline-execution' + self.suffix),
            definition=definition.reference, subject=subject.reference, branch=subject.branch,
            policy=self.policy_revision.reference, purpose=subject.purpose, profile=definition.rules.profile,
            evaluator=definition.rules.evaluator, fixture=definition.rules.fixture,
        ))
        selection = test_gate_policy.seal(replace(
            case.policy.observed.selection, reference=ref(case.policy.issuer.owner, 'baseline-pre-execution' + self.suffix),
            policy=self.policy_revision.reference, definition=definition.reference, subject=subject.reference,
            execution=execution.reference,
        ))
        current = test_gate_policy.seal(replace(
            case.current_policy.observed.current, reference=ref(case.policy.issuer.owner, 'baseline-current' + self.suffix),
            policy=self.policy_revision.reference, definition=definition.reference, subject=subject.reference,
            execution=execution.reference,
        ))
        use = PolicyUse(self.policy_revision, execution, selection, current)
        policy_records = tuple((Evidence(record.reference, 'gate-policy-observation', record.issuer,
                                         execution.definition, execution.subject, execution.reference, scope),
                                'gate-policy-use') for record in (selection, current))
        self.policy = PolicyInputs(use, use, self.policy_revision.issuer,
                                   case.frames(policy_records, 'baseline-policy'))
        self.binding = test_gate_result_binding.seal(ResultBinding(
            ref(self.reader.owner, 'baseline-result-binding' + self.suffix), self.reader, definition.reference, subject,
            decision.reference, cut.reference, self.policy_revision.reference, selection.reference,
            current.reference, execution.reference,
        ))

    def measurements(self):
        components = {component.reference: component for component in self.baseline.components}
        rows = []
        for predicate in self.predicates:
            if predicate.kind == 'dependency':
                component = components[predicate.component]
                values = tuple(seal(BuildRun(
                    ref('Fixture Build Runner', f'{component.reference.identity}-run-{index}' + self.suffix),
                    self.baseline.reference, component.reference, self.baseline.contract, self.baseline.lock,
                    16 + index % 3, predicate.expected.dependencies, component.build_output,
                )) for index in range(self.policy_revision.repetitions))
            else:
                values = predicate.expected
            rows.append(Measurement(predicate.reference, values))
        return tuple(rows)

    def fixture(self, *, measurements=None, outcomes=None, alter_payload=None, item_changes=None):
        measurements = self.measurements() if measurements is None else measurements
        execution = self.policy.observed.execution
        obligations = self.gate.definition.rules.obligations
        inline = test_inline_closure.InlineClosure()
        inline.evaluation = Evaluation(execution.definition, execution.subject, execution.reference, execution.scope)
        payloads = []
        items = []
        for index, (obligation, predicate, measurement) in enumerate(zip(obligations, self.predicates, measurements)):
            raw = measurement_bytes(execution, obligation, predicate, measurement, self.producer, 20)
            if alter_payload is not None and index == 0:
                raw = alter_payload(raw)
            payload = inline.payload('baseline-' + obligation.identity + self.suffix, raw)
            item = replace(inline.item(payload, obligation.identity), producer=self.producer,
                           execution=execution.reference, evaluator=execution.evaluator, fixture=execution.fixture,
                           dependency=self.baseline.lock)
            if index == 0 and item_changes:
                item = replace(item, **item_changes)
            payloads.append(payload)
            items.append(item)
        manifest = test_inline_closure.sealed(Manifest(ref('Fixture Assembler', 'baseline-manifest' + self.suffix), inline.evaluation, tuple(items)))
        bundle = test_inline_closure.sealed(Bundle(ref('Fixture Packager', 'baseline-bundle' + self.suffix), manifest.reference,
                               tuple(item.reference for item in items)))
        records = tuple((Evidence(reference, kind, issuer, execution.definition, execution.subject,
                                  execution.reference, execution.scope), READ_PURPOSE)
                        for reference, kind, issuer in (
                            (manifest.reference, 'manifest', ref('Fixture Assembler', 'baseline-assembler')),
                            (bundle.reference, 'bundle', ref('Fixture Packager', 'baseline-packager')),
                            *((item.reference, 'member', item.producer) for item in items),
                        ))
        frames = self.case.frames(records, 'baseline-measurement')
        evidence = EvidenceInputs(manifest, manifest, bundle, bundle, tuple(payloads), frames)
        closure = seal(BaselineClosure(ref(self.reader.owner, 'baseline-closure' + self.suffix), self.binding.reference,
                                       self.previous.direct.observed.use.result, self.previous.observed.result,
                                       manifest.reference, bundle.reference))
        outcomes = {} if outcomes is None else outcomes
        verdicts = tuple(ObligationVerdict(row.identity, outcomes.get(index, 'passed'),
                                          f'{predicate.kind}-{outcomes.get(index, "passed")}')
                         for index, (row, predicate) in enumerate(zip(obligations, self.predicates)))
        overall = 'failed' if 'failed' in outcomes.values() else 'unresolved' if 'unresolved' in outcomes.values() else 'passed'
        candidate = test_gate_result_verdicts.seal(VerdictCandidate(
            ref(self.reader.owner, 'baseline-candidate' + self.suffix), closure.reference, self.producer, 20, verdicts,
            overall, f'baseline-{overall}', 21, 24,
        ))
        return measurements, evidence, closure, candidate

    def check(self, reason='baseline-assessment-fixture-only', *, fixture=None, transform=None, **overrides):
        measurements, evidence, closure, candidate = self.fixture() if fixture is None else fixture
        if transform is not None:
            candidate = transform(candidate)

        def verify(*args):
            return self.case.verifiers[args[0]](*args)

        inputs = dict(gate=self.gate, selected_baseline=self.baseline, baseline=self.baseline,
                      selected=candidate, observed=candidate, closure=closure, binding=self.binding,
                      applicability=self.applicability, policy=self.policy, predicates=self.predicates,
                      measurements=measurements, evidence=evidence, predecessors=self.previous,
                      producer=self.producer, reader=self.reader, lineage=self.lineage, now=21,
                      root=REPO, verify=Mock(side_effect=verify))
        inputs.update(overrides)
        actual = compare_baseline_assessment(**inputs)
        self.assertEqual((actual.state, actual.reason),
                         ('revalidated' if reason == 'baseline-assessment-fixture-only' else 'unresolved', reason))
        self.assertFalse(actual.gate_passed or actual.domain_operation_granted)
        return inputs['verify']

    def measured(self, index, value):
        measurements = self.measurements()
        measurement = measurements[index]
        if self.predicates[index].kind == 'dependency':
            runs = measurement.values
            changed = replace(runs[0], consumed=value)
            values = (seal(changed), *runs[1:])
        else:
            values = (replace(measurement.values[0], value=value),)
        return (*measurements[:index], replace(measurement, values=values), *measurements[index + 1:])

    def test_all_components_and_five_independently_authenticated_measurements(self):
        verified = self.check()
        self.assertEqual(len(self.predicates), 10)
        self.assertEqual(sum(call.args[0].purpose == READ_PURPOSE for call in verified.call_args_list), 12)
        self.assertEqual(verified.call_count, 49)
        self.assertTrue(all(call.args[0].reader == self.reader and call.args[0].lineage == self.lineage
                            for call in verified.call_args_list))

    def test_each_single_fault_and_unknown_is_derived_from_verified_values(self):
        failure_values = ('failed', 71, ref('Fixture Error Class', 'wrong'), 'retained',
                          (ref('Fixture Locked Package', 'package-A'),))
        for index, failure in enumerate(failure_values):
            for value, outcome in ((failure, 'failed'), (None, 'unresolved')):
                with self.subTest(kind=self.predicates[index].kind, outcome=outcome):
                    measurements = self.measured(index, value)
                    self.check(fixture=self.fixture(measurements=measurements, outcomes={index: outcome}))
                    self.check('baseline-assessment-verdict', fixture=self.fixture(measurements=measurements))
        both = self.measured(0, 'failed')
        both = (*both[:1], replace(both[1], values=(replace(both[1].values[0], value=None),)), *both[2:])
        self.check(fixture=self.fixture(measurements=both, outcomes={0: 'failed', 1: 'unresolved'}))

    def test_repetition_identity_closure_and_exact_output(self):
        measurements = self.measurements()
        index = 4
        runs = measurements[index].values
        for changed in (runs[:-1], (runs[0], runs[0], runs[2]), (seal(replace(runs[0], lock=ref(self.baseline.lock.owner, 'other'))), *runs[1:])):
            altered = (*measurements[:index], replace(measurements[index], values=changed), *measurements[index+1:])
            self.check('baseline-assessment-measurement', fixture=self.fixture(measurements=altered))
        wrong = seal(replace(runs[0], output=ref('Fixture Build', 'other-output')))
        altered = (*measurements[:index], replace(measurements[index], values=(wrong, *runs[1:])), *measurements[index+1:])
        self.check(fixture=self.fixture(measurements=altered, outcomes={index: 'failed'}))

    def test_component_coverage_and_selected_predicate_content(self):
        self.check('baseline-assessment-predicates', predicates=self.predicates[:-1])
        missing = (*self.predicates[:-1], seal(replace(self.predicates[-1], component=self.predicates[4].component)))
        self.check('baseline-assessment-predicate-coverage', predicates=missing)
        index = 1
        predicate = self.predicates[index]
        loosened = seal(replace(predicate, expected=(replace(predicate.expected[0], value=100),)))
        self.check('baseline-assessment-measurement-binding',
                   predicates=(*self.predicates[:index], loosened, *self.predicates[index+1:]))
        legacy = test_dependency_lock_predecessor.BaselineBinding(
            self.baseline.reference, self.baseline.contract, self.baseline.lock)
        self.check('baseline-assessment-input', baseline=legacy, selected_baseline=legacy).assert_not_called()

    def test_authentication_and_payload_both_must_match(self):
        self.check('baseline-assessment-measurement-content', fixture=self.fixture(alter_payload=lambda _: b'opaque'))
        self.check('baseline-assessment-measurement-binding',
                   fixture=self.fixture(item_changes={'dependency': ref(self.baseline.lock.owner, 'other')}))
        measurements, evidence, closure, candidate = self.fixture()
        frames = (replace(evidence.frames[0], tag=bytes(32)), *evidence.frames[1:])
        self.check('evidence-proof-unverified', fixture=(measurements, replace(evidence, frames=frames), closure, candidate))

    def test_result_records_and_prior_access_versions_stay_distinct(self):
        rows, evidence, closure, candidate = self.fixture()
        colliding = test_gate_result_verdicts.seal(replace(candidate, reference=closure.reference))
        self.check('baseline-assessment-version-conflict', fixture=(rows, evidence, closure, colliding))
        earlier = self.previous.predecessor.evidence.frames
        self.assertEqual(len(earlier), 8)
        frames = self.case.frames(tuple((frame.selected_evidence, READ_PURPOSE) for frame in evidence.frames),
                                  'contract-evidence')
        self.assertEqual(frames[0].request.reference, earlier[0].request.reference)
        self.check('baseline-assessment-version-conflict',
                   fixture=(rows, replace(evidence, frames=frames), closure, candidate))

    def test_supporting_reference_version_conflict_across_current_and_predecessors(self):
        original = self.previous.gate.definition.rules.obligations[0].predicate
        changed = replace(original, digest='sha256:' + 'f' * 64)
        self.check('baseline-assessment-version-conflict',
                   fixture=self.fixture(item_changes={'source_fact': changed}))

    def test_maximum_repeated_dependency_closure_is_authenticated_within_member_limit(self):
        self.prepare(repetitions=32, dependency_count=64)
        fixture = self.fixture()
        rows, evidence, _, _ = fixture
        for index in (4, 9):
            self.assertEqual(len(rows[index].values), 32)
            self.assertTrue(all(len(run.consumed) == 64 for run in rows[index].values))
            self.assertLessEqual(len(evidence.payloads[index].content), MAX_MEMBER_BYTES)
        self.check(fixture=fixture)
        changed = self.measured(4, (self.dependencies[0],))
        self.check('baseline-assessment-measurement-content', fixture=fixture, measurements=changed)

    def test_measurement_proofs_require_the_selected_assessment_use(self):
        rows, evidence, closure, candidate = self.fixture()
        frames = self.case.frames(tuple((frame.selected_evidence, 'other-purpose') for frame in evidence.frames),
                                  'wrong-assessment-purpose')
        self.check('baseline-assessment-evidence-purpose',
                   fixture=(rows, replace(evidence, frames=frames), closure, candidate))

    def test_mismatched_closure_and_expiry_are_rejected(self):
        rows, evidence, closure, candidate = self.fixture()
        changed = seal(replace(closure, contract_result=ref(closure.contract_result.owner, 'other')))
        resealed = test_gate_result_verdicts.seal(replace(candidate, closure=changed.reference))
        self.check('baseline-assessment-predecessor-binding', fixture=(rows, evidence, changed, resealed))
        self.check('baseline-assessment-validity', transform=lambda value: test_gate_result_verdicts.seal(
            replace(value, valid_from=20, expires_at=21)))

    def test_predecessors_must_remain_current(self):
        self.case.history.revoke(self.case.receipt)
        self.check('lock-predecessor-local-current')

    def test_own_trust_rechecked_after_predecessor_proofs(self):
        rows, evidence, closure, candidate = self.fixture()
        target = self.previous.direct.issuer_frame.request
        verify = self.case.verifiers[target]
        frame = evidence.frames[0]

        def check_and_revoke(*args):
            result = verify(*args)
            change = Change('revoke-baseline-evidence', 'revoke', frame.policy, frame.request.checkpoint, 21,
                            ref('BP05 Evidence Trust Authority', 'policy-actor'),
                            ref('Fixture Authorization', 'revoke-permit'), frame.policy.bp03_policy,
                            ref('BP05 Evidence Trust Authority', 'revocation-reason'))
            frame.store.apply(selected=change, observed=change)
            return result

        self.case.verifiers[target] = check_and_revoke
        self.check('baseline-assessment-trust-changed', fixture=(rows, evidence, closure, candidate))

    def test_oversized_direct_expiry_fails_closed(self):
        direct = self.previous.direct
        oversized = replace(direct.observed, use=replace(direct.observed.use, expires_at=10**5000))
        self.check('baseline-artifact-selection', predecessors=replace(
            self.previous, direct=replace(direct, selected=oversized, observed=oversized)))
