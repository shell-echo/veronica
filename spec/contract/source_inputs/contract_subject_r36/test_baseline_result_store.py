from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import Mock

from evidence_trust_r36.model import Evidence
from evidence_trust_r36.test_model import ref

from . import test_baseline_assessment, test_gate_result_verdicts
from .artifact_result_store import ResultStore, RevocationObservation
from .baseline_result_store import (
    BaselineChange, BaselineResult, BaselineResultStore, IssuanceObservation, ISSUE_PURPOSE, issuance_digest,
)
from .test_subject import REPO


class BaselineResultHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_baseline_assessment.BaselineAssessmentTest.setUpClass()

    def setUp(self):
        self.fixture = test_baseline_assessment.BaselineAssessmentTest()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'baseline.sqlite'
        self.db = sqlite3.connect(self.path, isolation_level=None)
        self.addCleanup(self.db.close)
        self.key = dict(definition=self.fixture.gate.definition.reference,
                        subject=self.fixture.baseline.reference, issuer=self.fixture.reader)
        self.store = BaselineResultStore(self.db, **self.key, create=True)

    def issuance(self, fixture, command):
        issuer = command.candidate.issuer
        proof = IssuanceObservation(command.observation, issuer, command, 'authorized-current', 21, 22)
        reference = replace(proof.reference, digest=issuance_digest(proof))
        command = replace(command, observation=reference)
        proof = replace(proof, reference=reference, command=command)
        evidence = Evidence(reference, 'baseline-result-issuance', issuer, command.candidate.definition,
                            command.candidate.subject, command.candidate.assessment,
                            fixture.policy.observed.execution.scope)
        frame = fixture.case.frames(((evidence, ISSUE_PURPOSE),), 'issue-' + command.request)[0]
        return command, proof, frame

    def prepare(self, request, *, fixture=None, action='issue', previous=None, failure=False, suffix=''):
        fixture = self.fixture if fixture is None else fixture
        if suffix:
            fixture.own_inputs(suffix)
        measured = fixture.measured(0, 'failed') if failure else None
        rows, evidence, closure, verdict = fixture.fixture(measurements=measured, outcomes={0: 'failed'} if failure else None)
        candidate = BaselineResult(fixture.binding, closure, verdict)
        command = BaselineChange(request, action, candidate, previous, 21,
                                 ref(fixture.reader.owner, 'issuance-' + request),
                                 ref('Fixture Authorization', 'baseline-permit-' + request))
        command, issuer, frame = self.issuance(fixture, command)

        def verify(*args):
            return fixture.case.verifiers[args[0]](*args)

        return dict(selected=command, observed=command, selected_issuer=issuer, issuer=issuer, issuer_frame=frame,
                    gate=fixture.gate, selected_baseline=fixture.baseline, baseline=fixture.baseline,
                    applicability=fixture.applicability, policy=fixture.policy, predicates=fixture.predicates,
                    measurements=rows, evidence=evidence, predecessors=fixture.previous,
                    producer=fixture.producer, reader=fixture.reader, lineage=fixture.lineage, now=21,
                    root=REPO, verify=Mock(side_effect=verify))

    def read(self, receipt, *, now=21, store=None):
        return (self.store if store is None else store).read_current(
            expected_result=receipt.change.candidate.reference, expected_checkpoint=receipt.checkpoint, now=now)

    def revoke(self, receipt, *, now=22, **overrides):
        command = BaselineChange('revoke', 'revoke', receipt.change.candidate, receipt.checkpoint, now,
                                 ref('Fixture Trust Authority', 'baseline-revocation'),
                                 ref('Fixture Authorization', 'baseline-revocation-permit'),
                                 ref('Fixture Result Authority', 'baseline-revocation-reason'))
        proof = RevocationObservation(command.candidate.issuer, command, 'authorized-revocation', now + 1)
        inputs = dict(selected=command, observed=command, selected_issuer=proof, issuer=proof, now=now)
        inputs.update(overrides)
        return self.store.revoke(**inputs)

    def test_issue_reopen_and_bound_observation(self):
        args = self.prepare('first')
        receipt = self.store.record(**args)
        self.assertEqual(receipt.change.candidate, args['observed'].candidate)
        self.assertEqual(receipt.change.observation, args['issuer'].reference)
        self.assertEqual(args['verify'].call_count, 50)
        self.assertFalse(receipt.historical or receipt.gate_passed or receipt.domain_operation_granted)
        readonly = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, isolation_level=None)
        self.addCleanup(readonly.close)
        self.assertEqual(self.read(receipt, store=BaselineResultStore(readonly, **self.key)), receipt)
        with self.assertRaisesRegex(ValueError, '^result-store-binding$'):
            ResultStore(readonly, **self.key)

    def test_signed_exact_command_required_and_failed_evidence_rolls_back(self):
        args = self.prepare('first')
        selected = args['observed']
        changed = replace(selected, authorization=ref('Fixture Authorization', 'other'))
        with self.assertRaisesRegex(ValueError, '^result-change-issuer$'):
            self.store.record(**dict(args, selected=changed, observed=changed))
        with self.assertRaisesRegex(ValueError, '^evidence-proof-unverified$'):
            self.store.record(**dict(args, issuer_frame=replace(args['issuer_frame'], tag=bytes(32))))
        first, *rest = args['evidence'].frames
        invalid = replace(args['evidence'], frames=(replace(first, tag=bytes(32)), *rest))
        with self.assertRaisesRegex(ValueError, '^evidence-proof-unverified$'):
            self.store.record(**dict(args, evidence=invalid))
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (0,))
        self.store.record(**args)

    def test_issuance_cannot_reassign_ancestor_receipt_version(self):
        inputs = self.prepare('first')
        binding = self.fixture.case.candidate.binding.reference
        command = replace(inputs['observed'], authorization=binding)
        command, issuer, frame = self.issuance(self.fixture, command)
        with self.assertRaisesRegex(ValueError, '^baseline-issuance-version-conflict$'):
            self.store.record(**dict(inputs, selected=command, observed=command,
                                     selected_issuer=issuer, issuer=issuer, issuer_frame=frame))
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (0,))

    def test_replacement_and_historical_recovery(self):
        original = self.prepare('first')
        first = self.store.record(**original)
        args = self.prepare('second', action='replace', previous=first.checkpoint, failure=True, suffix='-second')
        second = self.store.record(**args)
        self.assertEqual(self.read(second).change.candidate.verdict.outcome, 'failed')
        with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
            self.read(first)
        self.assertEqual(self.store.recover(request='first', expected_checkpoint=first.checkpoint),
                         replace(first, historical=True))
        original['verify'].reset_mock()
        self.assertEqual(self.store.record(**dict(original, now=22)), replace(first, historical=True))
        original['verify'].assert_not_called()

    def test_revocation_replay_validity_and_partial_rollback(self):
        first_args = self.prepare('first')
        first = self.store.record(**first_args)
        for now in (20, 24):
            with self.assertRaisesRegex(ValueError, '^result-current-validity$'):
                self.read(first, now=now)
        self.db.execute("""CREATE TRIGGER fixture_head_failure BEFORE UPDATE ON binding
                         BEGIN SELECT RAISE(ABORT, 'fixture-head-write'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'fixture-head-write'):
            self.revoke(first)
        self.assertEqual(self.read(first, now=22), first)
        self.db.execute('DROP TRIGGER fixture_head_failure')
        revoked = self.revoke(first)
        with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
            self.read(first, now=22)
        self.assertEqual(self.store.recover(request='revoke', expected_checkpoint=revoked.checkpoint),
                         replace(revoked, historical=True))
        self.assertEqual(self.store.record(**dict(first_args, now=22)), replace(first, historical=True))

    def test_malformed_binding_fails_as_invalid_history(self):
        receipt = self.store.record(**self.prepare('first'))
        raw, = self.db.execute('SELECT content FROM events').fetchone()
        document = json.loads(raw)
        document['change']['candidate']['binding'] = []
        self.db.execute('UPDATE events SET content = ?', (json.dumps(document).encode('ascii'),))
        with self.assertRaisesRegex(ValueError, '^result-event-content$'):
            self.read(receipt)

    def test_concurrent_replacements_select_one_successor(self):
        first = self.store.record(**self.prepare('first'))
        barrier = Barrier(2)

        def compete(name):
            fixture = test_baseline_assessment.BaselineAssessmentTest()
            fixture.setUp()
            try:
                db = sqlite3.connect(self.path, isolation_level=None)
                try:
                    store = BaselineResultStore(db, **self.key)
                    inputs = self.prepare(name, fixture=fixture, action='replace',
                                          previous=first.checkpoint, suffix='-' + name)
                    barrier.wait(timeout=15)
                    try:
                        return store.record(**inputs)
                    except ValueError as error:
                        return str(error)
                finally:
                    db.close()
            finally:
                fixture.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(compete, ('second-a', 'second-b')))
        rejected = [result for result in results if type(result) is str]
        self.assertEqual(rejected, ['result-expected-current'])
        winner = next(result for result in results if type(result) is not str)
        self.assertEqual(self.read(winner), winner)
