from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import Mock

from evidence_trust_r36.test_model import ref

from . import test_gate_result_binding, test_gate_result_verdicts
from .artifact_result_store import ResultStore, RevocationObservation
from .dependency_lock_result_store import IssuanceObservation, LockChange, LockResult, LockResultStore
from .test_subject import REPO


class LockResultHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_gate_result_verdicts.GateResultVerdictTest.setUpClass()

    def setUp(self):
        self.fixture = test_gate_result_verdicts.GateResultVerdictTest()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'lock-results.sqlite'
        self.db = sqlite3.connect(self.path, isolation_level=None)
        self.addCleanup(self.db.close)
        case = self.fixture.case
        self.key = dict(definition=case.binding.definition, subject=case.subject.reference, issuer=case.reader)
        self.store = LockResultStore(self.db, **self.key, create=True)

    def prepare(self, request, *, fixture=None, action='issue', previous=None, identity=None, execution=None,
                outcomes=None):
        fixture = self.fixture if fixture is None else fixture
        case = fixture.case
        if execution is not None:
            binding_case = test_gate_result_binding.GateResultBindingTest()
            binding_case.setUp()
            fixture.addCleanup(binding_case.doCleanups)
            use = binding_case.with_execution(case.policy.observed, reference=ref(case.execution.reference.owner, execution))
            case.binding = binding_case.result_for(case.gate, case.applicability.observed,
                                                   case.applicability.rule_cut, use)
            case.applicability, case.policy, case.binding_verify = binding_case.proofs(
                case.gate, case.applicability.observed, case.applicability.rule_cut, use)
            case.execution = use.execution
            case.evaluation = replace(case.evaluation, execution=case.execution.reference)
        verdict, closure, evidence = fixture.fixture(outcomes)
        if identity is not None:
            verdict = test_gate_result_verdicts.seal(replace(verdict, reference=ref(verdict.reference.owner, identity)))
        candidate = LockResult(case.binding, closure, verdict)
        change = LockChange(request, action, candidate, previous, 20,
                            ref('Fixture Trust Authority', 'observation-' + request),
                            ref('Fixture Authorization', 'permit-' + request))
        issuer = IssuanceObservation(case.reader, change, 'authorized-current', 20, 22)
        own = {frame.request for frame in evidence.frames}
        previous_requests = {frame.request for frame in case.predecessor.evidence.frames}

        def verify(*args):
            if args[0] in own:
                return case.evidence_verify(*args)
            if args[0] in previous_requests:
                return case.predecessor_verify(*args)
            return case.binding_verify(*args)

        return dict(selected=change, observed=change, selected_issuer=issuer, issuer=issuer, gate=case.gate,
                    subject=case.subject, applicability=case.applicability, policy=case.policy,
                    predecessor=case.predecessor, evidence=evidence, producer=fixture.producer, reader=case.reader,
                    lineage=case.lineage, now=20, root=REPO, verify=Mock(side_effect=verify))

    def read(self, receipt, *, store=None, now=20):
        return (self.store if store is None else store).read_current(
            expected_result=receipt.change.candidate.reference, expected_checkpoint=receipt.checkpoint, now=now)

    def revoke(self, receipt, **changes):
        command = LockChange('revoke', 'revoke', receipt.change.candidate, receipt.checkpoint, 21,
                             ref('Fixture Trust Authority', 'revoke-observation'),
                             ref('Fixture Authorization', 'revoke-permit'),
                             ref('Fixture result authority', 'revocation-reason'))
        proof = RevocationObservation(command.candidate.issuer, command, 'authorized-revocation', 22)
        options = dict(selected=command, observed=command, selected_issuer=proof, issuer=proof, now=21)
        options.update(changes)
        return self.store.revoke(**options)

    def test_issue_and_readonly_reopen_exact_full_candidate(self):
        options = self.prepare('first')
        receipt = self.store.record(**options)
        self.assertEqual(options['verify'].call_count, 19)
        self.assertEqual(receipt.change.candidate, options['observed'].candidate)
        self.assertEqual(self.read(receipt), receipt)
        self.assertFalse(receipt.historical or receipt.gate_passed or receipt.domain_operation_granted)
        readonly = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, isolation_level=None)
        self.addCleanup(readonly.close)
        self.assertEqual(self.read(receipt, store=LockResultStore(readonly, **self.key)), receipt)
        with self.assertRaisesRegex(ValueError, '^result-store-binding$'):
            ResultStore(readonly, **self.key)

    def test_replacement_requires_new_result_and_execution_and_keeps_history(self):
        first = self.store.record(**self.prepare('first'))
        options = self.prepare('second', action='replace', previous=first.checkpoint, identity='second')
        with self.assertRaisesRegex(ValueError, '^result-evaluation-claimed$'):
            self.store.record(**options)
        options = self.prepare('second', action='replace', previous=first.checkpoint, identity='second',
                               execution='second-execution', outcomes={1: 'failed'})
        second = self.store.record(**options)
        self.assertEqual(self.read(second).change.candidate.verdict.outcome, 'failed')
        with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
            self.read(first)
        self.assertEqual(self.store.recover(request='first', expected_checkpoint=first.checkpoint),
                         replace(first, historical=True))

    def test_replay_after_revocation_and_same_request_conflict(self):
        options = self.prepare('first')
        first = self.store.record(**options)
        revoked = self.revoke(first)
        options['verify'].reset_mock()
        self.assertEqual(self.store.record(**dict(options, now=22)), replace(first, historical=True))
        options['verify'].assert_not_called()
        with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
            self.read(first, now=22)
        self.assertEqual(self.store.recover(request='revoke', expected_checkpoint=revoked.checkpoint),
                         replace(revoked, historical=True))
        changed = replace(options['observed'], authorization=ref('Fixture Authorization', 'other-permit'))
        with self.assertRaisesRegex(ValueError, '^result-request-conflict$'):
            self.store.record(**dict(options, selected=changed, observed=changed))

    def test_issue_requires_exact_designated_issuer_and_current_authorization(self):
        options = self.prepare('first')
        for changes in ({'issuer': ref(options['issuer'].issuer.owner, 'other-issuer')}, {'status': 'revoked'},
                        {'observed_at': 19}, {'command': replace(options['observed'],
                                                               authorization=ref('Fixture Authorization', 'other-permit'))}):
            wrong = replace(options['issuer'], **changes)
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, '^result-change-issuer$'):
                self.store.record(**dict(options, selected_issuer=wrong, issuer=wrong))
        options['verify'].assert_not_called()
        self.store.record(**options)

    def test_issuer_observation_covers_exact_request_action_and_predecessor(self):
        first = self.store.record(**self.prepare('first'))
        options = self.prepare('second', action='replace', previous=first.checkpoint, identity='second',
                               execution='second-execution')
        command = options['observed']
        for changes in ({'request': 'another-request'}, {'action': 'issue', 'previous': None},
                        {'previous': 'sha256:' + 'f' * 64}):
            with self.subTest(changes=changes):
                proof = replace(options['issuer'], command=replace(command, **changes))
                with self.assertRaisesRegex(ValueError, '^result-change-issuer$'):
                    self.store.record(**dict(options, selected_issuer=proof, issuer=proof))
        options['verify'].assert_not_called()
        self.assertEqual(self.read(first), first)
        self.store.record(**options)

    def test_failed_evidence_and_head_write_roll_back(self):
        options = self.prepare('first')
        evidence = options['evidence']
        first_frame, *rest = evidence.frames
        damaged = replace(evidence, frames=(replace(first_frame, tag=bytes(32)), *rest))
        with self.assertRaisesRegex(ValueError, '^evidence-proof-unverified$'):
            self.store.record(**dict(options, evidence=damaged))
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (0,))
        first = self.store.record(**options)
        self.db.execute('''CREATE TRIGGER fixture_head_failure BEFORE UPDATE ON binding
            BEGIN SELECT RAISE(ABORT, 'fixture-head-write'); END''')
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'fixture-head-write'):
            self.revoke(first)
        self.assertEqual(self.read(first, now=21), first)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (1,))

    def test_local_validity_and_loss_of_revocation_tail(self):
        first = self.store.record(**self.prepare('first'))
        for now in (19, 23):
            with self.subTest(now=now), self.assertRaisesRegex(ValueError, '^result-current-validity$'):
                self.read(first, now=now)
        self.assertEqual(self.read(first, now=22), first)
        self.revoke(first)
        self.db.execute('DELETE FROM events WHERE sequence = 2')
        with self.assertRaisesRegex(ValueError, '^result-store-head$'):
            self.read(first, now=21)

    def test_concurrent_replacements_have_one_winner(self):
        first = self.store.record(**self.prepare('first'))
        barrier = Barrier(2)

        def compete(request):
            fixture = test_gate_result_verdicts.GateResultVerdictTest()
            fixture.setUp()
            db = sqlite3.connect(self.path, isolation_level=None, timeout=10)
            try:
                store = LockResultStore(db, **self.key)
                options = self.prepare(request, fixture=fixture, action='replace', previous=first.checkpoint,
                                       identity=request, execution=request + '-execution')
                barrier.wait(timeout=10)
                try:
                    return store.record(**options)
                except ValueError as error:
                    self.assertEqual(str(error), 'result-expected-current')
                    return None
            finally:
                db.close()
                fixture.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            receipts = [result for result in pool.map(compete, ('left', 'right')) if result is not None]
        self.assertEqual(len(receipts), 1)
        self.assertEqual(self.read(receipts[0]), receipts[0])
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (2,))
