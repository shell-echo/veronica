from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import allocation as a
import restriction
from reservation_store import ReservationRejected, ReservationStore
from test_allocation import authority_key, ref
import test_standalone as fixtures


class RestrictionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.StandaloneOADTransactions()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.store = self.fixture.store
        self.db = self.fixture.db
        self.issuance = self.fixture.inputs()
        self.issued = self.store.record_standalone(**self.issuance)
        self.oad = self.issuance['expected_decision'].authorization.oad

    def inputs(self):
        selected = restriction.Command(
            self.oad.oad, self.oad.boundary, ref('oad-restriction-reason', a.AUTHORIZATION, 'restricted'),
        )
        request = replace(self.issuance['request'], expected_watermark=self.issued.checkpoint.digest)
        return dict(
            request=request, expected_request=request, checkpoint=self.issued.checkpoint,
            assignment_expected=self.issuance['assignment_expected'],
            assignment_observed=self.issuance['assignment_observed'],
            expected_restriction=selected, observed_restriction=selected,
        )

    def test_restriction_is_per_oad_and_preserves_original_receipt_and_use(self):
        before = self.fixture.fixture.snapshot()
        original = self.store.read_oad_disposition(self.oad.oad)
        self.assertEqual(original.state, 'no-local-restriction')
        self.assertEqual(original.watermark, self.issued.checkpoint.digest)
        self.assertFalse(original.usable)
        unrelated = self.fixture.inputs(number=2, oad_name='unrelated')
        other_receipt = self.store.record_standalone(**unrelated)
        other_ref = unrelated['expected_decision'].authorization.oad.oad
        args = self.inputs()
        receipt = self.store.restrict_oad(**args)
        observed = self.store.read_oad_disposition(self.oad.oad)
        self.assertEqual(observed.state, 'restricted')
        self.assertEqual(observed.cut_digest, receipt.checkpoint.digest)
        self.assertEqual(observed.watermark, receipt.checkpoint.digest)
        other = self.store.read_oad_disposition(other_ref)
        self.assertEqual(other.state, 'no-local-restriction')
        self.assertEqual(other.watermark, other_receipt.checkpoint.digest)
        self.assertEqual(other.cut_digest, observed.cut_digest)
        self.assertEqual(self.store.record_standalone(**self.issuance), replace(self.issued, historical_retry=True))
        self.assertEqual(self.store.restrict_oad(**args), replace(receipt, historical_retry=True))
        after = self.fixture.fixture.snapshot()
        self.assertEqual(after[2:4], before[2:4])
        self.assertIn((receipt.publication, 'pending'), after[-1])
        self.assertIn((receipt.expected_audit, 'pending'), after[-1])
        self.assertEqual(self.store.read_oad_disposition(self.oad.oad), observed)

    def test_unknown_ref_and_wrong_immutable_revision_are_distinct(self):
        absent = ref(a.OAD, a.AUTHORIZATION, 'unissued')
        self.assertEqual(self.store.read_oad_disposition(absent).state, 'unknown')
        self.assertIsNone(self.store.read_oad_disposition(absent).watermark)
        drifted = replace(self.oad.oad, revision='other')
        with self.assertRaisesRegex(ReservationRejected, 'oad-reference-mismatch'):
            self.store.read_oad_disposition(drifted)
        args = self.inputs()
        selected = replace(args['expected_restriction'], oad=drifted)
        before = self.fixture.fixture.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'restriction-target'):
            self.store.restrict_oad(**(args | dict(expected_restriction=selected, observed_restriction=selected)))
        self.assertEqual(self.fixture.fixture.snapshot(), before)

    def test_rejects_drift_and_a_stale_independent_oad_predecessor(self):
        args = self.inputs()
        before = self.fixture.fixture.snapshot()
        selected = args['expected_restriction']
        drift = replace(selected, reason=replace(selected.reason, revision='drifted'))
        self.assertTrue(restriction.valid(drift))
        with self.assertRaisesRegex(ReservationRejected, 'restriction-selection'):
            self.store.restrict_oad(**(args | {'observed_restriction': drift}))
        assignment = replace(args['assignment_expected'], key=authority_key('other'))
        with self.assertRaises(ReservationRejected):
            self.store.restrict_oad(**(args | dict(assignment_expected=assignment, assignment_observed=(assignment,))))
        request = replace(args['request'], expected_watermark=self.fixture.fixture.reserved.checkpoint.digest)
        with self.assertRaisesRegex(ReservationRejected, 'restriction-current'):
            self.store.restrict_oad(**(args | dict(request=request, expected_request=request)))
        self.assertEqual(self.fixture.fixture.snapshot(), before)

    def test_rejects_second_restriction_and_changed_replay(self):
        args = self.inputs()
        receipt = self.store.restrict_oad(**args)
        before = self.fixture.fixture.snapshot()
        selected = args['expected_restriction']
        changed = replace(selected, reason=replace(selected.reason, revision='changed'))
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.restrict_oad(**(args | dict(expected_restriction=changed, observed_restriction=changed)))
        request = replace(args['request'], identity=replace(args['request'].identity, local_identity='other'),
                          expected_watermark=receipt.checkpoint.digest)
        with self.assertRaisesRegex(ReservationRejected, 'restriction-current'):
            self.store.restrict_oad(**(args | dict(request=request, expected_request=request)))
        self.assertEqual(self.fixture.fixture.snapshot(), before)

    def test_restriction_of_finite_authorization_preserves_consumed_use(self):
        finite = self.fixture.fixture.inputs(request_number=2, oad_name='finite')
        consumed = self.store.consume(**finite)
        before = self.fixture.fixture.snapshot()
        self.assertEqual(consumed.consumed, 1)
        binding = finite['expected_authorization'].oad
        selected = restriction.Command(
            binding.oad, binding.boundary, ref('oad-restriction-reason', a.AUTHORIZATION, 'restricted'),
        )
        args = self.inputs()
        request = replace(args['request'], expected_watermark=consumed.checkpoint.digest)
        self.store.restrict_oad(**(args | dict(
            request=request, expected_request=request, checkpoint=consumed.checkpoint,
            assignment_expected=finite['assignment_expected'], assignment_observed=finite['assignment_observed'],
            expected_restriction=selected, observed_restriction=selected,
        )))
        self.assertEqual(self.store.read_oad_disposition(binding.oad).state, 'restricted')
        self.assertEqual(self.fixture.fixture.snapshot()[2:4], before[2:4])
        self.assertEqual(self.store.consume(**finite), replace(consumed, historical_retry=True))

    def test_audit_failure_rolls_back_and_only_original_issue_is_visible(self):
        before = self.fixture.fixture.snapshot()
        self.db.execute("""CREATE TRIGGER main.fail_restriction_audit BEFORE INSERT ON approval_publication
            WHEN (SELECT COUNT(*) FROM main.approval_publication) = 4
            BEGIN SELECT RAISE(ABORT, 'restriction audit failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'restriction audit failure'):
            self.store.restrict_oad(**self.inputs())
        self.assertEqual(self.fixture.fixture.snapshot(), before)
        self.assertEqual(self.store.read_oad_disposition(self.oad.oad).state, 'no-local-restriction')
        self.assertFalse(self.db.in_transaction)

    def test_existing_read_only_store_observes_later_restriction_and_recovers_it(self):
        root = Path(__file__).resolve().parents[4]
        with TemporaryDirectory(prefix='.ct455-', dir=root) as directory:
            database = Path(directory) / 'oad.sqlite'
            with closing(sqlite3.connect(database, isolation_level=None)) as writer:
                self.db.backup(writer)
                store = ReservationStore(writer, self.store.key, self.issued.checkpoint)
                with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, isolation_level=None)) as reader:
                    reopened = ReservationStore(reader, self.store.key, self.issued.checkpoint)
                    self.assertEqual(reopened.read_oad_disposition(self.oad.oad).state, 'no-local-restriction')
                    args = self.inputs()
                    recorded = store.restrict_oad(**args)
                    self.assertEqual(reopened.read_oad_disposition(self.oad.oad).state, 'restricted')
                    recovered = reopened.recover_restriction(
                        args['request'], checkpoint=recorded.checkpoint,
                        original_governance=args['assignment_expected'].governance,
                        selected=args['expected_restriction'],
                    )
                    self.assertEqual(recovered, replace(recorded, historical_retry=True))
                    self.assertEqual(self.fixture.fixture.fixture.snapshot(reader),
                                     self.fixture.fixture.fixture.snapshot(writer))


if __name__ == '__main__':
    unittest.main()
