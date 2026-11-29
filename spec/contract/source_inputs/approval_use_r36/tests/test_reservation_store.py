from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

import allocation as a
from reservation_store import Checkpoint, GrantLimit, Request, ReservationRejected, ReservationStore, empty_checkpoint
from test_allocation import authority_key, identity, ref


class ReservationTransactions(unittest.TestCase):
    def setUp(self):
        self.key = authority_key('original')
        self.empty = empty_checkpoint(self.key)
        db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(db.close)
        self.db = db
        self.store = ReservationStore(db, self.key, self.empty, create=True)
        self.boundary = a.Boundary(
            identity('business'), identity('client'), identity('tenant'), identity('principal'),
            ref('operation', 'Original Operation Owner', 'operation'),
        )
        self.assignment = a.Assignment(
            a.AUTHORIZATION, self.boundary, self.key,
            ref(a.GOVERNANCE, a.AUTHORIZATION, 'assignment'), 'current',
        )
        self.grant = a.GrantBinding(ref(a.GRANT, a.APPROVAL, 'grant'), self.key)
        self.limit = GrantLimit(self.grant, 2, 'current')

    def inputs(self, number=1, *, expected_watermark=None, checkpoint=None, limit=None):
        if limit is None:
            limit = self.limit
        request = Request(
            namespace=identity('request-namespace'),
            identity=identity(f'request-{number}'),
            actor=self.boundary.principal,
            payload_digest='sha256:' + 'b' * 64,
            expected_watermark=expected_watermark,
        )
        reservation = a.ReservationBinding(
            ref(a.RESERVATION, a.AUTHORIZATION, f'reservation-{number}'),
            limit.binding.grant, self.key, self.boundary, 'reserved',
        )
        return dict(
            request=request, reservation=reservation, expected_request=request,
            assignment_expected=self.assignment, assignment_observed=(self.assignment,),
            expected_limit=limit, observed_limit=limit, checkpoint=checkpoint or self.empty,
        )

    def original_inputs(self, number=1, *, expected_watermark=None, checkpoint, limit=None):
        inputs = self.inputs(number, expected_watermark=expected_watermark, limit=limit)
        return dict(
            request=inputs['request'], reservation=inputs['reservation'], checkpoint=checkpoint,
            original_maximum_uses=inputs['expected_limit'].maximum_uses,
            original_governance=inputs['assignment_expected'].governance,
        )

    @staticmethod
    def snapshot(db):
        return tuple(db.execute(f'SELECT * FROM main.{table} ORDER BY 1').fetchall()
                     for table in ('approval_meta', 'approval_events', 'approval_grant_current',
                                   'approval_reservation_current', 'approval_publication'))

    def test_five_members_are_committed_with_one_pending_intent(self):
        receipt = self.store.reserve(**self.inputs())
        meta, events, grants, reservations, publication = self.snapshot(self.db)
        self.assertEqual(meta[0][1], receipt.checkpoint.digest)
        ordinal, claim, body = events[0]
        event = json.loads(body)
        self.assertEqual(ordinal, 1)
        self.assertEqual(json.loads(claim)['kind'], 'reserve')
        self.assertEqual(event['reservation_current']['identity']['local_identity'], 'reservation-1')
        self.assertEqual(event['use_state']['outstanding'], 1)
        self.assertEqual(event['use_state']['consumed'], 0)
        self.assertEqual(event['request_disposition'], 'reserved')
        self.assertEqual(event['publication'], {'state': 'pending', 'event': receipt.publication})
        self.assertEqual(publication, [(receipt.publication, 'pending')])
        self.assertEqual(grants[0][1], receipt.watermark)
        self.assertEqual(reservations[0][1], receipt.watermark)
        self.assertEqual(receipt.remaining, 1)
        self.assertTrue(receipt.unresolved)
        self.assertFalse(receipt.usable)

    def test_exact_retry_keeps_old_result_and_conflict_after_other_grant(self):
        first = self.inputs()
        receipt = self.store.reserve(**first)
        another = a.GrantBinding(ref(a.GRANT, a.APPROVAL, 'other-grant'), self.key)
        self.store.reserve(**self.inputs(2, limit=GrantLimit(another, 1, 'current')))
        before = self.snapshot(self.db)
        replay = self.store.reserve(**first)
        self.assertEqual(replay, replace(receipt, historical_retry=True))
        for request in (
            replace(first['request'], payload_digest='sha256:' + 'c' * 64),
            replace(first['request'], actor=identity('different')),
        ):
            with self.subTest(request=request):
                with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
                    self.store.reserve(**(first | dict(request=request, expected_request=request)))
        self.assertEqual(self.snapshot(self.db), before)

    def test_same_claim_cannot_be_moved_to_another_grant_or_operation(self):
        first = self.inputs()
        self.store.reserve(**first)
        other_grant = a.GrantBinding(ref(a.GRANT, a.APPROVAL, 'another'), self.key)
        different_grant = self.inputs(limit=GrantLimit(other_grant, 1, 'current'))
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.reserve(**different_grant)
        boundary = replace(self.boundary, operation=replace(self.boundary.operation, revision='other'))
        reservation = replace(first['reservation'], boundary=boundary)
        assignment = replace(self.assignment, boundary=boundary)
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.reserve(**(first | dict(reservation=reservation, assignment_expected=assignment,
                                               assignment_observed=(assignment,))))

    def test_separate_grant_current_slots_compare_their_own_watermarks(self):
        first = self.store.reserve(**self.inputs())
        other = a.GrantBinding(ref(a.GRANT, a.APPROVAL, 'other-grant'), self.key)
        second = self.store.reserve(**self.inputs(2, limit=GrantLimit(other, 2, 'current')))
        third = self.store.reserve(**self.inputs(3, expected_watermark=first.watermark,
                                                checkpoint=first.checkpoint))
        self.assertEqual(third.remaining, 0)
        self.assertEqual(second.remaining, 1)
        self.assertEqual({row[1] for row in self.snapshot(self.db)[2]}, {second.watermark, third.watermark})

    def test_governance_revision_is_bound_to_original_request_payload(self):
        request = self.inputs()
        self.store.reserve(**request)
        changed = replace(self.assignment, governance=replace(self.assignment.governance, revision='two'))
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.reserve(**(request | dict(assignment_expected=changed,
                                                 assignment_observed=(changed,))))

    def test_same_grant_requires_exact_head_and_capacity(self):
        first = self.store.reserve(**self.inputs())
        with self.assertRaisesRegex(ReservationRejected, 'stale-grant-watermark'):
            self.store.reserve(**self.inputs(2))
        second = self.store.reserve(**self.inputs(2, expected_watermark=first.watermark,
                                                 checkpoint=first.checkpoint))
        self.assertEqual(second.remaining, 0)
        with self.assertRaisesRegex(ReservationRejected, 'grant-capacity-exhausted'):
            self.store.reserve(**self.inputs(3, expected_watermark=second.watermark,
                                             checkpoint=second.checkpoint))
        self.assertEqual(len(self.snapshot(self.db)[1]), 2)

    def test_grant_version_or_bound_change_cannot_start_new_chain(self):
        first = self.store.reserve(**self.inputs())
        new_version = replace(self.grant, grant=replace(self.grant.grant, revision='two'))
        for changed in (GrantLimit(new_version, 2, 'current'), replace(self.limit, maximum_uses=3)):
            with self.subTest(changed=changed):
                with self.assertRaisesRegex(ReservationRejected, 'grant-continuity-mismatch'):
                    self.store.reserve(**self.inputs(2, checkpoint=first.checkpoint, limit=changed))

    def test_independent_request_and_current_grant_limit_are_required(self):
        inputs = self.inputs()
        for changes, reason in (
            ({'expected_request': replace(inputs['request'], namespace=identity('foreign'))}, 'request-observation-drift'),
            ({'observed_limit': replace(self.limit, disposition='revoked')}, 'request-or-grant-limit'),
            ({'observed_limit': replace(self.limit, maximum_uses=True)}, 'request-or-grant-limit'),
            ({'observed_limit': replace(self.limit, maximum_uses=1)}, 'grant-limit-drift'),
        ):
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(ReservationRejected, reason):
                    self.store.reserve(**(inputs | changes))

    def test_missing_history_or_foreign_checkpoint_is_rejected(self):
        receipt = self.store.reserve(**self.inputs())
        with self.assertRaisesRegex(ReservationRejected, 'independent-recovery-checkpoint'):
            self.store.reserve(**self.inputs(2, checkpoint=Checkpoint(1, self.empty.digest)))
        self.db.execute('DELETE FROM main.approval_events')
        with self.assertRaisesRegex(ReservationRejected, 'history-cut'):
            self.store.recover(**self.original_inputs(checkpoint=receipt.checkpoint))

    def test_required_member_failure_rolls_back_prior_changes(self):
        for table in ('approval_events', 'approval_grant_current',
                      'approval_reservation_current', 'approval_publication'):
            with self.subTest(table=table):
                self.db.execute(f"""CREATE TRIGGER main.fail_write BEFORE INSERT ON {table}
                    BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END""")
                before = self.snapshot(self.db)
                try:
                    with self.assertRaisesRegex(sqlite3.IntegrityError, 'synthetic failure'):
                        self.store.reserve(**self.inputs())
                    self.assertEqual(self.snapshot(self.db), before)
                    self.assertFalse(self.db.in_transaction)
                finally:
                    self.db.execute('DROP TRIGGER main.fail_write')
        self.assertEqual(self.store.reserve(**self.inputs()).remaining, 1)

    def test_two_connections_contend_for_last_capacity_and_read_only_recovery_reopens(self):
        root = Path(__file__).resolve().parents[4]
        one = replace(self.limit, maximum_uses=1)
        with TemporaryDirectory(prefix='.ct449-', dir=root) as output:
            path = Path(output) / 'approval.sqlite'
            with (closing(sqlite3.connect(path, isolation_level=None)) as db,
                  closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as other):
                first = ReservationStore(db, self.key, self.empty, create=True)
                second = ReservationStore(other, self.key, self.empty)
                db.execute('BEGIN IMMEDIATE')
                try:
                    with self.assertRaisesRegex(sqlite3.OperationalError, 'locked'):
                        second.reserve(**self.inputs(2, limit=one))
                finally:
                    db.execute('ROLLBACK')
                committed = first.reserve(**self.inputs(limit=one))
                with self.assertRaisesRegex(ReservationRejected, 'stale-grant-watermark'):
                    second.reserve(**self.inputs(2, limit=one))
                with self.assertRaisesRegex(ReservationRejected, 'grant-capacity-exhausted'):
                    second.reserve(**self.inputs(2, limit=one, expected_watermark=committed.watermark))
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, isolation_level=None)) as db:
                reopened = ReservationStore(db, self.key, committed.checkpoint)
                recovered = reopened.recover(**self.original_inputs(limit=one, checkpoint=committed.checkpoint))
                self.assertEqual(recovered, replace(committed, historical_retry=True))
                with self.assertRaisesRegex(ReservationRejected, 'independent-recovery-checkpoint'):
                    reopened.recover(**self.original_inputs(limit=one, checkpoint=self.empty))


    def test_historical_recovery_after_revocation_keeps_original_intent(self):
        committed = self.store.reserve(**self.inputs())
        revoked = replace(self.limit, disposition='revoked')
        with self.assertRaisesRegex(ReservationRejected, 'request-or-grant-limit'):
            self.store.reserve(**self.inputs(2, expected_watermark=committed.watermark, limit=revoked))
        original = self.original_inputs(checkpoint=committed.checkpoint)
        before = self.snapshot(self.db)
        self.assertEqual(self.store.recover(**original), replace(committed, historical_retry=True))
        changed = replace(self.assignment.governance, revision='two')
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.recover(**(original | dict(original_governance=changed)))
        self.assertEqual(self.snapshot(self.db), before)

    def test_live_store_rejects_a_complete_rollback_of_known_history(self):
        with closing(sqlite3.connect(':memory:', isolation_level=None)) as older:
            self.db.backup(older)
            committed = self.store.reserve(**self.inputs())
            older.backup(self.db)
        for create in (False, True):
            with self.subTest(create=create), closing(sqlite3.connect(':memory:', isolation_level=None)) as blank:
                with self.assertRaises(ReservationRejected):
                    ReservationStore(blank, self.key, committed.checkpoint, create=create)
        with self.assertRaisesRegex(ReservationRejected, 'independent-recovery-checkpoint'):
            self.store.reserve(**self.inputs(2))

    def test_different_operations_race_for_the_same_final_use(self):
        root = Path(__file__).resolve().parents[4]
        one = replace(self.limit, maximum_uses=1)
        previous = self.inputs(limit=one)
        other_operation = replace(
            self.boundary.operation,
            identity=replace(self.boundary.operation.identity, local_identity='other-operation'),
        )
        self.assertNotEqual(self.boundary.operation.identity, other_operation.identity)
        other_boundary = replace(self.boundary, operation=other_operation)
        other = self.inputs(2, limit=one)
        other['reservation'] = replace(other['reservation'], boundary=other_boundary)
        other_assignment = replace(self.assignment, boundary=other_boundary)
        other.update(assignment_expected=other_assignment, assignment_observed=(other_assignment,))
        start = Barrier(2, timeout=5)

        with TemporaryDirectory(prefix='.ct449-', dir=root) as output:
            path = Path(output) / 'approval.sqlite'
            with closing(sqlite3.connect(path, isolation_level=None)) as setup:
                ReservationStore(setup, self.key, self.empty, create=True)

            def reserve(inputs):
                with closing(sqlite3.connect(path, isolation_level=None)) as db:
                    store = ReservationStore(db, self.key, self.empty)
                    start.wait()
                    try:
                        return store.reserve(**inputs)
                    except ReservationRejected as error:
                        return str(error)

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(reserve, (previous, other)))
            committed, = [result for result in results if not isinstance(result, str)]
            self.assertIn('stale-grant-watermark', results)
            self.assertEqual(committed.remaining, 0)
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                meta, events, grants, reservations, publication = self.snapshot(db)
                self.assertEqual([len(rows) for rows in (meta, events, grants, reservations, publication)],
                                 [1, 1, 1, 1, 1])
                self.assertEqual(json.loads(events[0][2])['request_disposition'], 'reserved')
                self.assertEqual(publication, [(committed.publication, 'pending')])


if __name__ == '__main__':
    unittest.main()
