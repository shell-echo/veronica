from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from evidence_trust_r36.test_model import ref

from . import artifact_result_store, test_artifact_assessment, test_artifact_result
from .artifact_result_store import Change, ResultStore, RevocationObservation
from .test_subject import REPO


class ResultHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_artifact_result.ArtifactResult.setUpClass()

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'results.sqlite'
        self.case = test_artifact_result.ArtifactResult()
        self.case.addCleanup = self.addCleanup
        self.case.setUp()
        definition = self.case.definition
        self.key = dict(definition=definition.reference, subject=definition.contract, issuer=definition.result_issuer)
        self.db = sqlite3.connect(self.path, isolation_level=None)
        self.addCleanup(self.db.close)
        self.store = ResultStore(self.db, **self.key, create=True)

    def prepare(self, request, *, case=None, action='issue', previous=None, identity=None,
                execution=None, outcome='passed'):
        case = self.case if case is None else case
        assessment = case.fixture.assessment
        if execution is not None:
            assessment = test_artifact_assessment.seal_assessment(
                replace(assessment, reference=ref(assessment.reference.owner, execution)))
        evidence = case.fixture.evidence_for(assessment, outcomes={'negative-conformance': outcome})
        original = case.candidate_for(evidence, outcome=outcome)
        candidate_ref = original.reference if identity is None else ref(original.reference.owner, identity)
        candidate = test_artifact_result.seal(replace(original, reference=candidate_ref, assessment=assessment.reference))
        issuer = replace(case.issuer_for(candidate), assessment=assessment.reference)
        change = Change(request, action, candidate, previous, 20, issuer.observation, issuer.authorization)
        return dict(selected=change, observed=change, selected_issuer=issuer, issuer=issuer, gate=case.fixture.gate,
                    selected_assessment=assessment, assessment=assessment, evidence=evidence,
                    reader=case.fixture.auth.reader, lineage=case.fixture.auth.lineage, now=20, root=REPO,
                    verify=case.fixture.verify)

    def record(self, request, **changes):
        return self.store.record(**self.prepare(request, **changes))

    def read(self, receipt, *, now=20, store=None):
        store = self.store if store is None else store
        return store.read_current(expected_result=receipt.change.candidate.reference,
                                  expected_checkpoint=receipt.checkpoint, now=now)

    def revocation(self, receipt):
        return Change('revoke', 'revoke', receipt.change.candidate, receipt.checkpoint, 21,
                      ref('Fixture Trust Authority', 'revoke-observation'),
                      ref('Fixture Authorization', 'revoke-permit'),
                      ref('Fixture Result Authority', 'revocation-reason'))

    def revoke(self, command, **changes):
        observation = RevocationObservation(command.candidate.issuer, command, 'authorized-revocation', 22)
        arguments = dict(selected=command, observed=command, selected_issuer=observation, issuer=observation, now=21)
        arguments.update(changes)
        return self.store.revoke(**arguments)

    def test_issue_rechecks_evidence_and_current_read_has_no_gate_authority(self):
        issued = self.record('first')
        self.assertEqual(self.case.fixture.verify.call_count, 8)
        self.assertEqual(issued.change.candidate.outcome, 'passed')
        self.assertFalse(issued.historical or issued.gate_passed or issued.domain_operation_granted)
        self.assertEqual(self.read(issued), issued)

        readonly = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, isolation_level=None)
        self.addCleanup(readonly.close)
        reopened = ResultStore(readonly, **self.key)
        self.assertEqual(self.read(issued, store=reopened), issued)
        self.assertTrue(reopened.recover(request='first', expected_checkpoint=issued.checkpoint).historical)

    def test_incomplete_proof_rejects_write_and_preserves_authorized_retry(self):
        arguments = self.prepare('first')
        evidence = arguments['evidence']
        damaged = replace(evidence.frames[-1], tag=b'\x00' * 32)
        with self.assertRaisesRegex(ValueError, '^evidence-proof-unverified$'):
            self.store.record(**dict(arguments, evidence=replace(evidence, frames=(*evidence.frames[:-1], damaged))))
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (0,))
        self.assertFalse(self.store.record(**arguments).historical)

    def test_distinct_verified_outcomes_are_preserved(self):
        first = self.record('first', outcome='failed')
        second = self.record('second', action='replace', previous=first.checkpoint, identity='second',
                             execution='second-execution', outcome='unresolved')
        self.assertEqual(first.change.candidate.outcome, 'failed')
        self.assertEqual(self.read(second).change.candidate.outcome, 'unresolved')
        with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
            self.read(first)
        recovered = self.store.recover(request='first', expected_checkpoint=first.checkpoint)
        self.assertEqual(recovered, replace(first, historical=True))

    def test_replacement_requires_exact_current_and_new_result_and_evaluation_identity(self):
        first = self.record('first')
        self.case.fixture.verify.reset_mock()
        with self.assertRaisesRegex(ValueError, '^result-expected-absence$'):
            self.record('another-first', identity='other', execution='other-execution')
        options = dict(action='replace', previous=first.checkpoint, identity='new', execution='new-execution')
        with self.assertRaisesRegex(ValueError, '^result-expected-current$'):
            self.record('stale', **dict(options, previous='sha256:' + '0' * 64))
        with self.assertRaisesRegex(ValueError, '^result-identity-claimed$'):
            self.record('same-result', **dict(options, identity=first.change.candidate.reference.identity))
        with self.assertRaisesRegex(ValueError, '^result-evaluation-claimed$'):
            self.record('same-evaluation', **dict(options, execution=None))
        self.case.fixture.verify.assert_not_called()
        self.assertEqual(self.read(first), first)

    def test_selected_command_issuer_observation_and_local_tick_are_exact(self):
        arguments = self.prepare('first')
        command = arguments['observed']
        wrong_observation = replace(command, observation=ref('Fixture Trust Authority', 'other-observation'))
        with self.assertRaisesRegex(ValueError, '^result-change-selection$'):
            self.store.record(**dict(arguments, observed=wrong_observation))
        with self.assertRaisesRegex(ValueError, '^result-change-issuer$'):
            self.store.record(**dict(arguments, selected=wrong_observation, observed=wrong_observation))
        with self.assertRaisesRegex(ValueError, '^result-change-current$'):
            self.store.record(**dict(arguments, now=21))
        other = replace(command.candidate.subject, digest='sha256:' + '0' * 64)
        wrong_subject = replace(command, candidate=test_artifact_result.seal(replace(command.candidate, subject=other)))
        with self.assertRaisesRegex(ValueError, '^result-change-scope$'):
            self.store.record(**dict(arguments, selected=wrong_subject, observed=wrong_subject))
        self.case.fixture.verify.assert_not_called()

    def test_exact_replay_after_revocation_recovers_history_without_another_verification(self):
        arguments = self.prepare('first')
        issued = self.store.record(**arguments)
        revoke = self.revocation(issued)
        revoked = self.revoke(revoke)
        self.assertEqual(self.revoke(revoke, now=23), replace(revoked, historical=True))
        self.case.fixture.verify.reset_mock()
        self.assertEqual(self.store.record(**dict(arguments, now=23)), replace(issued, historical=True))
        self.case.fixture.verify.assert_not_called()
        with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
            self.read(revoked, now=21)
        changed = replace(revoke, revocation_reason=ref('Fixture Result Authority', 'another-reason'))
        with self.assertRaisesRegex(ValueError, '^result-request-conflict$'):
            self.revoke(changed)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (2,))

    def test_revocation_needs_exact_current_result_even_when_other_result_is_valid(self):
        first = self.record('first')
        second = self.record('second', action='replace', previous=first.checkpoint, identity='second',
                             execution='second-execution')
        stale = replace(self.revocation(first), previous=second.checkpoint)
        with self.assertRaisesRegex(ValueError, '^result-revoke-current$'):
            self.revoke(stale)
        revoke = self.revocation(second)
        changed = replace(revoke, authorization=ref('Fixture Authorization', 'different-permit'))
        with self.assertRaisesRegex(ValueError, '^result-change-selection$'):
            self.revoke(revoke, observed=changed)
        self.assertEqual(self.read(second), second)

    def test_revocation_verifies_the_designated_issuer_and_exact_observed_command(self):
        issued = self.record('first')
        revoke = self.revocation(issued)
        proof = RevocationObservation(revoke.candidate.issuer, revoke, 'authorized-revocation', 22)
        for wrong in (
            replace(proof, issuer=ref('Other Result Authority', 'issuer')),
            replace(proof, expires_at=21),
            replace(proof, status='authorized-current'),
            replace(proof, command=replace(revoke, request='other-request')),
        ):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, '^result-revocation-issuer$'):
                self.revoke(revoke, selected_issuer=wrong, issuer=wrong)
        reused = replace(revoke, observation=issued.change.observation, authorization=issued.change.authorization)
        with self.assertRaisesRegex(ValueError, '^result-revocation-observation$'):
            self.revoke(reused)
        self.assertEqual(self.read(issued, now=21), issued)
        self.revoke(revoke)

    def test_current_read_checks_start_exclusive_expiry_and_exact_result_reference(self):
        issued = self.record('first')
        for now in (19, 23):
            with self.subTest(now=now), self.assertRaisesRegex(ValueError, '^result-current-validity$'):
                self.read(issued, now=now)
        self.assertEqual(self.read(issued, now=22), issued)
        other = replace(issued.change.candidate.reference, digest='sha256:' + '0' * 64)
        with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
            self.store.read_current(expected_result=other, expected_checkpoint=issued.checkpoint, now=20)

    def test_failed_post_insert_check_rolls_back_the_entire_replacement(self):
        first = self.record('first')
        self.db.execute("""CREATE TRIGGER fixture_write_failure AFTER INSERT ON events
            BEGIN UPDATE events SET content = X'30' WHERE sequence = NEW.sequence; END""")
        with self.assertRaisesRegex(ValueError, '^result-event-content$'):
            self.record('second', action='replace', previous=first.checkpoint, identity='second',
                        execution='second-execution')
        self.assertEqual(self.read(first), first)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (1,))

    def test_history_rejects_corruption_of_a_noncurrent_record(self):
        first = self.record('first')
        second = self.record('second', action='replace', previous=first.checkpoint, identity='second',
                             execution='second-execution')
        self.db.execute('UPDATE events SET checkpoint = ? WHERE sequence = 1', ('sha256:' + '1' * 64,))
        with self.assertRaisesRegex(ValueError, '^result-event-integrity$'):
            self.read(second)

    def test_loss_of_the_revocation_tail_does_not_restore_current_result(self):
        first = self.record('first')
        self.revoke(self.revocation(first))
        self.db.execute('DELETE FROM events WHERE sequence = 2')
        with self.assertRaisesRegex(ValueError, '^result-store-head$'):
            self.read(first, now=21)
        with self.assertRaisesRegex(ValueError, '^result-store-head$'):
            ResultStore(self.db, **self.key)

    def test_history_limit_reserves_an_event_for_revocation(self):
        with patch.object(artifact_result_store, 'MAX_EVENTS', 2):
            first = self.record('first')
            with self.assertRaisesRegex(ValueError, '^result-history-limit$'):
                self.record('other', action='replace', previous=first.checkpoint,
                            identity='other', execution='other-execution')
            revoked = self.revoke(self.revocation(first))
            self.assertEqual(self.db.execute('SELECT head FROM binding').fetchone(), (revoked.checkpoint,))
            with self.assertRaisesRegex(ValueError, '^result-current-selection$'):
                self.read(revoked, now=21)

    def test_failure_updating_head_rolls_back_the_appended_event(self):
        first = self.record('first')
        self.db.execute('''CREATE TRIGGER fixture_head_failure BEFORE UPDATE ON binding
            BEGIN SELECT RAISE(ABORT, 'fixture-head-write'); END''')
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'fixture-head-write'):
            self.revoke(self.revocation(first))
        self.assertEqual(self.read(first, now=21), first)
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (1,))

    def test_concurrent_replacements_leave_one_current_result(self):
        first = self.record('first')
        barrier = Barrier(2)

        def replace_result(request):
            case = test_artifact_result.ArtifactResult()
            case.setUp()
            db = sqlite3.connect(self.path, isolation_level=None)
            try:
                store = ResultStore(db, **self.key)
                arguments = self.prepare(request, case=case, action='replace', previous=first.checkpoint,
                                         identity=request, execution=request + '-execution')
                barrier.wait(timeout=5)
                try:
                    return store.record(**arguments)
                except ValueError as error:
                    self.assertEqual(str(error), 'result-expected-current')
                    return None
            finally:
                db.close()
                case.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            winners = [receipt for receipt in pool.map(replace_result, ('left', 'right')) if receipt is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.read(winners[0]), winners[0])
        self.assertEqual(self.db.execute('SELECT count(*) FROM events').fetchone(), (2,))
