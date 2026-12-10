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
import consumption as c
import release as r
from reservation_store import ReservationRejected, ReservationStore
from test_allocation import ref
import test_consumption as consume_fixtures


class ReleaseTransactions(unittest.TestCase):
    def setUp(self):
        self.fixture = consume_fixtures.ConsumptionTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.store = self.fixture.store
        self.db = self.fixture.db

    def inputs(self, *, watermark=None, number=1):
        fixture = self.fixture
        selected = fixture.fixture.inputs(number, expected_watermark=watermark or fixture.reserved.watermark)
        request = selected['request']
        reservation = fixture.reserve_inputs['reservation']
        decision = r.Decision(ref(r.RELEASE, a.AUTHORIZATION, 'release'), reservation.reservation,
                              request.actor, request.namespace, request.identity,
                              request.payload_digest, 'released')
        decision = replace(decision, ref=replace(decision.ref, digest=r.content_digest(decision)))
        successor = replace(reservation.reservation, kind=c.SUCCESSOR, revision='released')
        successor = replace(successor, digest=r.successor_digest(successor, reservation.reservation, decision.ref))
        return dict(
            request=request, reservation=reservation, checkpoint=fixture.reserved.checkpoint,
            expected_request=request, assignment_expected=selected['assignment_expected'],
            assignment_observed=selected['assignment_observed'], original_maximum_uses=2,
            expected_decision=decision, observed_decision=decision, successor=successor,
            reservation_watermark=fixture.reserved.watermark,
        )

    def snapshot(self):
        return self.fixture.snapshot()

    def test_release_commits_immutable_successor_and_restores_only_outstanding_capacity(self):
        args = self.inputs()
        release = self.store.release(**args)
        _, rows, grant_slots, reservation_slots, publication = self.snapshot()
        event = json.loads(rows[-1][2])
        self.assertEqual(event['request_disposition'], 'released')
        self.assertEqual(event['reservation_current']['digest'], args['successor'].digest)
        self.assertEqual(event['use_state']['outstanding'], 0)
        self.assertEqual(event['use_state']['consumed'], 0)
        self.assertEqual(release.remaining, 2)
        self.assertEqual(grant_slots[0][1], release.watermark)
        self.assertEqual(reservation_slots[0][1], release.watermark)
        self.assertIn((release.publication, 'pending'), publication)
        self.assertTrue(release.unresolved)
        self.assertFalse(release.usable)

    def test_consumed_reservation_cannot_be_released(self):
        used = self.store.consume(**self.fixture.inputs())
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'reservation-already-consumed'):
            self.store.release(**self.inputs(watermark=used.watermark))
        self.assertEqual(self.snapshot(), before)

    def test_released_reservation_neither_releases_nor_consumes_twice(self):
        released = self.store.release(**self.inputs())
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'reservation-already-released'):
            self.store.release(**self.inputs(watermark=released.watermark, number=2))
        with self.assertRaisesRegex(ReservationRejected, 'reservation-already-released'):
            self.store.consume(**self.fixture.inputs(watermark=released.watermark))
        self.assertEqual(self.snapshot(), before)

    def test_missing_or_foreign_decision_and_stale_slot_do_not_release(self):
        args = self.inputs()
        before = self.snapshot()
        for bad, reason in (
            (dict(observed_decision=None), 'release-selection'),
            (dict(observed_decision=replace(args['observed_decision'],
                 ref=ref('DispatchFailure', 'BP04 Reliability Authority', 'failure'))), 'release-selection'),
            (dict(reservation_watermark='sha256:' + 'f' * 64), 'stale-release-watermark'),
            (dict(successor=replace(args['successor'], digest='sha256:' + 'e' * 64)), 'released-successor'),
        ):
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(ReservationRejected, reason):
                    self.store.release(**(args | bad))
        self.assertEqual(self.snapshot(), before)

    def test_new_reservation_requires_current_grant_even_after_release(self):
        released = self.store.release(**self.inputs())
        fixture = self.fixture.fixture
        expired = replace(fixture.limit, disposition='expired')
        with self.assertRaisesRegex(ReservationRejected, 'request-or-grant-limit'):
            self.store.reserve(**fixture.inputs(2, expected_watermark=released.watermark, limit=expired))
        self.assertEqual(self.store.reserve(**fixture.inputs(2, expected_watermark=released.watermark)).remaining, 1)

    def test_release_retry_and_recovery_preserve_original_obligation(self):
        args = self.inputs()
        release = self.store.release(**args)
        before = self.snapshot()
        self.assertEqual(self.store.release(**args), replace(release, historical_retry=True))
        reopened = ReservationStore(self.db, self.fixture.fixture.key, release.checkpoint)
        result = reopened.recover_release(
            args['request'], args['reservation'], checkpoint=release.checkpoint,
            original_maximum_uses=args['original_maximum_uses'],
            original_governance=args['assignment_expected'].governance,
            decision=args['expected_decision'], successor=args['successor'],
            reservation_watermark=args['reservation_watermark'],
        )
        self.assertEqual(result, replace(release, historical_retry=True))
        self.assertEqual(self.snapshot(), before)

    def test_publication_failure_rolls_back_release(self):
        before = self.snapshot()
        self.db.execute("""CREATE TRIGGER main.fail_release_publication
            BEFORE INSERT ON approval_publication
            BEGIN SELECT RAISE(ABORT, 'release publication failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'release publication failure'):
            self.store.release(**self.inputs())
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.db.in_transaction)
        self.db.execute('DROP TRIGGER main.fail_release_publication')
        self.assertEqual(self.store.release(**self.inputs()).remaining, 2)

    def test_release_and_oad_race_same_reservation_with_exclusive_terminal_result(self):
        root = Path(__file__).resolve().parents[4]
        prior = self.fixture.reserved.checkpoint
        key = self.fixture.fixture.key
        start = Barrier(2, timeout=5)
        proposals = (('release', self.inputs()), ('consume', self.fixture.inputs()))
        with TemporaryDirectory(prefix='.ct451-', dir=root) as directory:
            path = Path(directory) / 'approval.sqlite'
            with closing(sqlite3.connect(path, isolation_level=None)) as database:
                self.db.backup(database)

            def apply(proposal):
                method, arguments = proposal
                with closing(sqlite3.connect(path, isolation_level=None)) as db:
                    local = ReservationStore(db, key, prior)
                    start.wait()
                    try:
                        return getattr(local, method)(**arguments)
                    except ReservationRejected as error:
                        return str(error)

            with ThreadPoolExecutor(max_workers=2) as workers:
                results = list(workers.map(apply, proposals))
            winner, = [result for result in results if not isinstance(result, str)]
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                _, events, grants, reservations, pending = self.fixture.fixture.snapshot(db)
                self.assertEqual(len(events), 2)
                self.assertEqual(len(grants), 1)
                self.assertEqual(len(reservations), 1)
                terminal = json.loads(events[-1][2])
                self.assertIn(terminal['request_disposition'], {'released', 'authorized'})
                lost = 'released' if terminal['request_disposition'] == 'released' else 'consumed'
                self.assertIn('reservation-already-' + lost, results)
                self.assertIn((winner.publication, 'pending'), pending)

    def test_release_reports_allocation_mismatch_for_other_key(self):
        other_key = replace(self.fixture.fixture.key, allocation=replace(
            self.fixture.fixture.key.allocation, local_identity='other-allocation',
        ))
        other_db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(other_db.close)
        from reservation_store import empty_checkpoint
        other_store = ReservationStore(other_db, other_key, empty_checkpoint(other_key), create=True)
        with self.assertRaisesRegex(ReservationRejected, '^store-allocation-mismatch$'):
            other_store.release(**self.inputs())

if __name__ == '__main__':
    unittest.main()
