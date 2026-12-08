from dataclasses import replace
import json
import unittest
from unittest.mock import Mock

from evidence_trust_r36.test_model import ref

from . import test_gate_result_closure
from .artifact_assessment import _canonical
from .gate_result_closure import ResultClosure
from .gate_result_verdicts import (
    ObligationVerdict, VerdictCandidate, candidate_digest, compare_verdict_candidate, verdict_bytes,
)
from .test_subject import REPO


def seal(value):
    return replace(value, reference=replace(value.reference, digest=candidate_digest(value)))


class GateResultVerdictTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_gate_result_closure.GateResultClosureTest.setUpClass()

    def setUp(self):
        self.case = test_gate_result_closure.GateResultClosureTest()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.producer = ref('Fixture Producer', 'producer')
        self.obligations = self.case.gate.definition.rules.obligations

    def fixture(self, outcomes=None, *, completed_at=19, alter_content=None):
        case = self.case
        outcomes = {} if outcomes is None else outcomes
        verdicts = tuple(ObligationVerdict(row.identity, outcomes.get(index, 'passed'), f'reason-{index}')
                         for index, row in enumerate(self.obligations))
        contents = {row.identity: verdict_bytes(case.execution, row, self.producer, completed_at, verdict)
                    for row, verdict in zip(self.obligations, verdicts)}
        if alter_content is not None:
            identity = self.obligations[0].identity
            contents[identity] = alter_content(contents[identity])
        evidence = case.evidence_for(contents=contents)
        closure = test_gate_result_closure.seal(ResultClosure(
            ref(case.reader.owner, 'result-closure'), case.binding.reference, case.predecessor.observed.result,
            evidence.manifest.reference, evidence.bundle.reference,
        ))
        outcome = 'failed' if 'failed' in outcomes.values() else (
            'unresolved' if 'unresolved' in outcomes.values() else 'passed')
        reason = {'passed': 'fixture-obligations-passed', 'failed': 'fixture-obligation-violation',
                  'unresolved': 'fixture-obligation-gap'}[outcome]
        candidate = seal(VerdictCandidate(ref(case.reader.owner, 'verdict-candidate'), closure.reference,
                                          self.producer, completed_at, verdicts, outcome, reason, 20, 23))
        return candidate, closure, evidence

    def check(self, reason='gate-result-verdict-fixture-only', *, fixture=None, transform=None, **changes):
        case = self.case
        candidate, closure, evidence = self.fixture() if fixture is None else fixture
        if transform is not None:
            candidate = transform(candidate)
        own = {frame.request for frame in evidence.frames}
        previous = {frame.request for frame in case.predecessor.evidence.frames}

        def verify(*args):
            if args[0] in own:
                return case.evidence_verify(*args)
            if args[0] in previous:
                return case.predecessor_verify(*args)
            return case.binding_verify(*args)

        args = dict(gate=case.gate, subject=case.subject, selected=candidate, observed=candidate,
                    closure=closure, binding=case.binding, applicability=case.applicability, policy=case.policy,
                    predecessor=case.predecessor, evidence=evidence, producer=self.producer,
                    reader=case.reader, lineage=case.lineage, now=20, root=REPO, verify=Mock(side_effect=verify))
        args.update(changes)
        result = compare_verdict_candidate(**args)
        state = 'revalidated' if reason == 'gate-result-verdict-fixture-only' else 'unresolved'
        self.assertEqual((result.state, result.reason), (state, reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_three_exact_outcomes_and_conclusive_violation_with_unknown(self):
        for outcomes in ({}, {2: 'failed'}, {2: 'unresolved'}, {0: 'failed', 1: 'unresolved'}):
            with self.subTest(outcomes=outcomes):
                self.check(fixture=self.fixture(outcomes))

    def test_verified_nonpassing_assertions_cannot_be_promoted_or_relabelled(self):
        for outcomes in ({1: 'failed'}, {1: 'unresolved'}):
            with self.subTest(outcomes=outcomes):
                fixture = self.fixture(outcomes)
                self.check('gate-result-verdict-outcome', fixture=fixture,
                           transform=lambda record: seal(replace(record, outcome='passed',
                                                                reason='fixture-obligations-passed')))
        self.check('gate-result-verdict-outcome', transform=lambda record: seal(replace(record, reason='other-reason')))

    def test_each_assertion_fields_are_bound_to_authenticated_content(self):
        for field in ('outcome', 'reason'):
            with self.subTest(field=field):
                def change(record):
                    first, *rest = record.verdicts
                    value = 'failed' if field == 'outcome' else 'other-reason'
                    return seal(replace(record, verdicts=(replace(first, **{field: value}), *rest)))
                self.check('gate-result-verdict-content', transform=change)

    def test_independently_authenticated_wrong_obligation_predicate_rule_and_execution_are_rejected(self):
        for field in ('obligation', 'predicate', 'evidence_rule', 'producer', 'execution', 'completed_at'):
            with self.subTest(field=field):
                def alter(raw):
                    doc = json.loads(raw)
                    doc[field] = 'wrong' if field == 'obligation' else 18 if field == 'completed_at' else {'wrong': 'reference'}
                    return _canonical(doc)
                self.check('gate-result-verdict-content', fixture=self.fixture(alter_content=alter))
                self.assertEqual(self.case.evidence_verify.call_count, 7)

    def test_exact_verdict_order_and_complete_identity_coverage(self):
        for change in (lambda rows: rows[:-1], lambda rows: rows[::-1], lambda rows: (rows[0], *rows[:-1])):
            self.check('gate-result-verdict-coverage', transform=lambda record: seal(replace(record,
                                                                                           verdicts=change(record.verdicts))))

    def test_validity_and_completion_order_including_exclusive_end(self):
        for changes in ({'completed_at': 12}, {'completed_at': 21}, {'valid_from': 18}, {'valid_from': 21},
                        {'valid_from': 19, 'expires_at': 20}):
            with self.subTest(changes=changes):
                self.check('gate-result-verdict-validity', transform=lambda record: seal(replace(record, **changes)))
        self.check('gate-result-verdict-selection', transform=lambda record: seal(replace(record, completed_at=True)))
        self.check('gate-result-verdict-content', transform=lambda record: seal(replace(record, completed_at=18)))

    def test_selected_identity_digest_and_producer(self):
        fixture = self.fixture()
        candidate = fixture[0]
        self.check('gate-result-verdict-selection', fixture=fixture, observed=seal(replace(candidate, expires_at=24)))
        self.check('gate-result-verdict-selection', fixture=fixture, transform=lambda row: replace(row, expires_at=24))
        self.check('gate-result-verdict-binding', transform=lambda row: seal(replace(row, closure=ref(row.closure.owner,
                                                                                                    'other-closure'))))
        self.check('gate-result-verdict-inputs', producer=ref(self.producer.owner, 'other-producer'))

    def test_invalid_proof_and_opaque_member_cannot_establish_a_verdict(self):
        fixture = self.fixture(alter_content=lambda raw: b'opaque')
        self.check('gate-result-verdict-content', fixture=fixture)
        candidate, closure, evidence = self.fixture()
        first, *rest = evidence.frames
        damaged = replace(evidence, frames=(replace(first, tag=bytes(32)), *rest))
        self.check('evidence-proof-unverified', fixture=(candidate, closure, damaged))
