from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import restriction
from reservation_store import ReservationRejected, ReservationStore
import test_restriction as fixtures


class SuccessorTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.RestrictionTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.store = self.fixture.store
        self.db = self.fixture.db
        self.old = self.fixture.oad.oad
        self.new, self.new_issue = self.issue('new-oad', 2)

    def issue(self, name, number):
        args = self.fixture.fixture.inputs(number=number, oad_name=name)
        receipt = self.store.record_standalone(**args)
        return args['expected_decision'].authorization.oad.oad, receipt

    def snapshot(self):
        return self.fixture.fixture.fixture.snapshot()

    def inputs(self, *, target=None, successor=None, identity='successor-request'):
        target = self.old if target is None else target
        successor = self.new if successor is None else successor
        target_view = self.store.read_oad_disposition(target)
        successor_view = self.store.read_oad_disposition(successor)
        inputs = self.fixture.inputs()
        request = replace(
            inputs['request'],
            identity=replace(inputs['request'].identity, local_identity=identity),
            expected_watermark=target_view.watermark,
        )
        selected = restriction.SuccessorCommand(
            target, self.fixture.oad.boundary, successor, successor_view.watermark,
        )
        return dict(
            request=request, expected_request=request, checkpoint=self.new_issue.checkpoint,
            assignment_expected=inputs['assignment_expected'], assignment_observed=inputs['assignment_observed'],
            expected_successor=selected, observed_successor=selected,
        )

    def test_successor_changes_two_slots_and_preserves_issuance_and_approval_use(self):
        third, third_issue = self.issue('unrelated', 3)
        before = self.snapshot()
        args = self.inputs()
        receipt = self.store.supersede_oad(**args)
        old = self.store.read_oad_disposition(self.old)
        new = self.store.read_oad_disposition(self.new)
        self.assertEqual((old.state, new.state), ('superseded', 'no-local-restriction'))
        self.assertEqual(old.watermark, receipt.checkpoint.digest)
        self.assertEqual(new.watermark, receipt.checkpoint.digest)
        self.assertEqual(self.store.read_oad_disposition(third).watermark, third_issue.checkpoint.digest)
        self.assertFalse(old.usable or new.usable or receipt.usable)
        self.assertEqual(self.store.supersede_oad(**args), replace(receipt, historical_retry=True))
        recovered = self.store.record_standalone(**self.fixture.issuance)
        self.assertEqual(recovered, replace(self.fixture.issued, historical_retry=True))
        after = self.snapshot()
        self.assertEqual(after[2:4], before[2:4])
        self.assertIn((receipt.publication, 'pending'), after[-1])
        self.assertIn((receipt.expected_audit, 'pending'), after[-1])

    def test_restriction_retained_and_old_restriction_receipt_still_recovers(self):
        args = self.fixture.inputs()
        restricted = self.store.restrict_oad(**args)
        receipt = self.store.supersede_oad(**self.inputs())
        self.assertEqual(self.store.read_oad_disposition(self.old).state, 'restricted')
        self.assertEqual(self.store.read_oad_disposition(self.old).watermark, receipt.checkpoint.digest)
        original = self.store.recover_restriction(
            args['request'], checkpoint=receipt.checkpoint,
            original_governance=args['assignment_expected'].governance, selected=args['expected_restriction'],
        )
        self.assertEqual(original, replace(restricted, historical_retry=True))

    def test_rejects_stale_watermark_on_either_slot_and_independent_observation_drift(self):
        args = self.inputs()
        request = replace(args['request'], expected_watermark=self.new_issue.checkpoint.digest)
        selected = args['expected_successor']
        drift = replace(selected, successor_watermark=self.fixture.issued.checkpoint.digest)
        self.assertTrue(restriction.valid_successor(drift))
        before = self.snapshot()
        for changes, error in (
            (dict(request=request, expected_request=request), 'successor-current'),
            (dict(expected_successor=drift, observed_successor=drift), 'successor-current'),
            (dict(observed_successor=drift), 'successor-selection'),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ReservationRejected, error):
                self.store.supersede_oad(**(args | changes))
        self.assertEqual(self.snapshot(), before)

    def test_rejects_backwards_edge_reused_successor_and_second_successor(self):
        older_alternative, _ = self.issue('old-alternative', 3)
        newer, _ = self.issue('latest', 4)
        self.store.supersede_oad(**self.inputs(successor=newer))
        before = self.snapshot()
        for target, successor in ((newer, self.new), (older_alternative, newer), (self.old, self.new)):
            with self.subTest(target=target, successor=successor):
                with self.assertRaisesRegex(ReservationRejected, 'successor-current'):
                    self.store.supersede_oad(**self.inputs(target=target, successor=successor, identity='other-request'))
        self.assertEqual(self.snapshot(), before)

    def test_audit_failure_leaves_both_slots_unchanged(self):
        args = self.inputs()
        before = self.snapshot()
        self.db.execute("""CREATE TRIGGER main.fail_successor_audit BEFORE INSERT ON approval_publication
            WHEN (SELECT COUNT(*) FROM main.approval_publication) = 6
            BEGIN SELECT RAISE(ABORT, 'successor audit failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'successor audit failure'):
            self.store.supersede_oad(**args)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.store.read_oad_disposition(self.old).state, 'no-local-restriction')
        self.assertEqual(self.store.read_oad_disposition(self.new).watermark, self.new_issue.checkpoint.digest)

    def test_read_only_recovery_returns_the_original_obligations(self):
        args = self.inputs()
        recorded = self.store.supersede_oad(**args)
        root = Path(__file__).resolve().parents[4]
        with TemporaryDirectory(prefix='.ct457-', dir=root) as directory:
            path = Path(directory) / 'approval.sqlite'
            with closing(sqlite3.connect(path, isolation_level=None)) as copy:
                self.db.backup(copy)
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, isolation_level=None)) as copy:
                store = ReservationStore(copy, self.store.key, recorded.checkpoint)
                recovered = store.recover_successor(
                    args['request'], checkpoint=recorded.checkpoint,
                    original_governance=args['assignment_expected'].governance,
                    selected=args['expected_successor'],
                )
                self.assertEqual(recovered, replace(recorded, historical_retry=True))
                self.assertEqual(store.read_oad_disposition(self.old).state, 'superseded')


if __name__ == '__main__':
    unittest.main()
