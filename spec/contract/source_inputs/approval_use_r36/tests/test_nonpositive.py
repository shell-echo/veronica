from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import allocation as a
import nonpositive as n
from reservation_store import ReservationRejected, ReservationStore
from test_allocation import ref
import test_release as release_fixtures


class NonpositiveTransactions(unittest.TestCase):
    def setUp(self):
        self.fixture = release_fixtures.ReleaseTransactions()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.store = self.fixture.store
        self.db = self.fixture.db

    def inputs(self, outcome='denied', number=1, oad_name='oad'):
        release = self.fixture.inputs(number=number)
        request, reservation = release['request'], release['reservation']
        binding = a.OADBinding(ref(a.OAD, a.AUTHORIZATION, oad_name), reservation.boundary,
                               reservation.key, reservation.grant, reservation.reservation)
        decision = n.Decision(binding, request.actor, request.namespace, request.identity,
                              request.payload_digest, outcome, ref(n.REASONS[outcome], a.AUTHORIZATION, 'reason'), False)
        shaped = replace(binding.oad, digest=n.content_digest(decision))
        decision = replace(decision, oad=replace(binding, oad=shaped))
        return {
            name: release[name] for name in (
                'request', 'reservation', 'checkpoint', 'expected_request', 'assignment_expected',
                'assignment_observed', 'original_maximum_uses',
            )
        } | {'expected_decision': decision, 'observed_decision': decision}

    def snapshot(self):
        return self.fixture.snapshot()

    def test_denied_and_unresolved_commit_without_touching_use_slots(self):
        before = self.snapshot()
        first = self.store.record_nonpositive(**self.inputs())
        second = self.store.record_nonpositive(**self.inputs('unresolved', 2, 'another'))
        after = self.snapshot()
        self.assertEqual(after[2:4], before[2:4])
        outcomes = [json.loads(row[2])['request_disposition'] for row in after[1]]
        self.assertEqual(outcomes, ['reserved', 'denied', 'unresolved'])
        self.assertEqual(first.outcome, 'denied')
        self.assertEqual(second.outcome, 'unresolved')
        self.assertTrue(second.unresolved)
        self.assertFalse(second.usable)
        self.assertIn((second.publication, 'pending'), after[-1])

    def test_nonpositive_journal_allows_later_explicit_release_at_original_watermark(self):
        denied = self.store.record_nonpositive(**self.inputs())
        args = self.fixture.inputs() | {'checkpoint': denied.checkpoint}
        release = self.store.release(**args)
        self.assertEqual(release.remaining, 2)
        event = json.loads(self.snapshot()[1][-1][2])
        self.assertEqual(event['request_disposition'], 'released')
        self.assertEqual(event['use_state']['consumed'], 0)

    def test_original_oad_claim_cannot_change_outcome_to_authorized(self):
        observation = self.inputs()
        self.store.record_nonpositive(**observation)
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.consume(**self.fixture.fixture.inputs())
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.record_nonpositive(**self.inputs('unresolved'))
        self.assertEqual(self.snapshot(), before)

    def test_oad_identity_shared_with_authorized_oads(self):
        self.store.record_nonpositive(**self.inputs())
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'oad-identity-already-claimed'):
            self.store.consume(**self.fixture.fixture.inputs(request_number=2))
        self.assertEqual(self.snapshot(), before)

    def test_inapplicable_reason_and_request_mismatch_reject(self):
        args = self.inputs()
        before = self.snapshot()
        original = args['expected_decision']
        malformed = replace(original, reason=ref('approval-use-successor', a.AUTHORIZATION, 'other'))
        malformed = replace(malformed, oad=replace(
            malformed.oad, oad=replace(malformed.oad.oad, digest=n.content_digest(malformed)),
        ))
        with self.assertRaisesRegex(ReservationRejected, 'nonpositive-selection'):
            self.store.record_nonpositive(**(args | dict(expected_decision=malformed, observed_decision=malformed)))
        request = replace(args['request'], namespace=replace(args['request'].namespace, local_identity='other'))
        with self.assertRaisesRegex(ReservationRejected, 'nonpositive-request-mismatch'):
            self.store.record_nonpositive(**(args | dict(request=request, expected_request=request)))
        self.assertEqual(self.snapshot(), before)

    def test_required_expected_audit_leaves_this_profile_closed(self):
        args = self.inputs()
        decision = replace(args['expected_decision'], audit_required=True)
        decision = replace(decision, oad=replace(
            decision.oad, oad=replace(decision.oad.oad, digest=n.content_digest(decision)),
        ))
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'nonpositive-selection'):
            self.store.record_nonpositive(**(args | dict(expected_decision=decision, observed_decision=decision)))
        self.assertEqual(self.snapshot(), before)

    def test_publication_error_rolls_back_oad_and_keeps_slots(self):
        before = self.snapshot()
        self.db.execute("""CREATE TRIGGER main.fail_oad_publication BEFORE INSERT ON approval_publication
            BEGIN SELECT RAISE(ABORT, 'publication failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'publication failure'):
            self.store.record_nonpositive(**self.inputs())
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.db.in_transaction)
        self.db.execute('DROP TRIGGER main.fail_oad_publication')
        self.assertEqual(self.store.record_nonpositive(**self.inputs()).outcome, 'denied')

    def test_retry_and_read_only_recovery_find_original_nonpositive_receipt(self):
        args = self.inputs('unresolved')
        receipt = self.store.record_nonpositive(**args)
        before = self.snapshot()
        self.assertEqual(self.store.record_nonpositive(**args), replace(receipt, historical_retry=True))
        root = Path(__file__).resolve().parents[4]
        with TemporaryDirectory(prefix='.ct452-', dir=root) as directory:
            path = Path(directory) / 'approval.sqlite'
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                self.db.backup(db)
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, isolation_level=None)) as db:
                reopened = ReservationStore(db, args['reservation'].key, receipt.checkpoint)
                result = reopened.recover_nonpositive(
                    args['request'], args['reservation'], checkpoint=receipt.checkpoint,
                    original_maximum_uses=args['original_maximum_uses'],
                    original_governance=args['assignment_expected'].governance,
                    decision=args['expected_decision'],
                )
                self.assertEqual(result, replace(receipt, historical_retry=True))
                self.assertEqual(self.fixture.fixture.fixture.snapshot(db), before)


if __name__ == '__main__':
    unittest.main()
