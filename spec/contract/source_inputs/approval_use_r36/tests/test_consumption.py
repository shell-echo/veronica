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
import reservation_store as store_module
from reservation_store import ReservationRejected, ReservationStore
import test_reservation_store as reserve_fixtures
from test_allocation import ref


class ConsumptionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = reserve_fixtures.ReservationTransactions()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.store = self.fixture.store
        self.db = self.fixture.db
        self.reserved = self.store.reserve(**self.fixture.inputs())
        self.reserve_inputs = self.fixture.inputs()

    @staticmethod
    def seal(value):
        oad = replace(value.oad.oad, digest=c.content_digest(value))
        return replace(value, oad=replace(value.oad, oad=oad))

    def inputs(self, *, audit=True, request_number=1, oad_name='oad', watermark=None):
        inputs = self.fixture.inputs(request_number, expected_watermark=watermark or self.reserved.watermark,
                                    checkpoint=self.reserved.checkpoint)
        reservation = self.reserve_inputs['reservation']
        inputs['reservation'] = reservation
        request = inputs['request']
        oad = a.OADBinding(ref(a.OAD, a.AUTHORIZATION, oad_name), reservation.boundary,
                           reservation.key, reservation.grant, reservation.reservation)
        policy = ref(c.POLICY, a.AUTHORIZATION, 'policy')
        authorization = self.seal(c.Authorization(
            oad, request.actor, request.namespace, request.identity, request.payload_digest, 'authorized',
            policy,
            (c.CurrentInput(reservation.grant, ref(c.CURRENT_INPUT, a.APPROVAL, 'current'), 'current'),
             c.CurrentInput(policy, ref(c.CURRENT_INPUT, a.AUTHORIZATION, 'current-policy'), 'current')),
            ref(c.SOURCE_ORDER, a.AUTHORIZATION, 'source-order'), 'established', audit,
        ))
        successor = replace(
            reservation.reservation, kind=c.SUCCESSOR, revision='consumed',
        )
        successor = replace(successor, digest=c.successor_digest(
            successor, reservation.reservation, authorization.oad.oad,
        ))
        return inputs | dict(expected_authorization=authorization, observed_authorization=authorization,
                             successor=successor, reservation_watermark=self.reserved.watermark)

    def snapshot(self):
        return self.fixture.snapshot(self.db)

    def test_exact_decision_and_consumed_successor_commit_with_pending_obligations(self):
        inputs = self.inputs()
        result = self.store.consume(**inputs)
        _, events, grant_slots, reservation_slots, publication = self.snapshot()
        event = json.loads(events[-1][2])
        self.assertEqual(event['request_disposition'], 'authorized')
        self.assertEqual(event['oad_current']['digest'], inputs['observed_authorization'].oad.oad.digest)
        self.assertEqual(event['reservation_current']['digest'], inputs['successor'].digest)
        self.assertEqual(event['use_state']['outstanding'], 0)
        self.assertEqual(event['use_state']['consumed'], 1)
        self.assertEqual(event['use_state']['remaining'], self.reserved.remaining)
        self.assertEqual(grant_slots[0][1], result.watermark)
        self.assertEqual(reservation_slots[0][1], result.watermark)
        self.assertIn((result.publication, 'pending'), publication)
        self.assertIn((result.expected_audit, 'pending'), publication)
        self.assertEqual(event['expected_audit']['destination'], 'Audit Append Authority')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)

    def test_audit_not_required_is_still_exact_selection(self):
        inputs = self.inputs(audit=False)
        mismatched = self.inputs(audit=True)['expected_authorization']
        with self.assertRaisesRegex(ReservationRejected, 'authorization-selection'):
            self.store.consume(**(inputs | dict(expected_authorization=mismatched)))
        result = self.store.consume(**inputs)
        self.assertIsNone(result.expected_audit)
        self.assertEqual(len(self.snapshot()[-1]), 2)

    def test_unknown_order_denied_and_changed_digest_do_not_consume(self):
        inputs = self.inputs()
        selected = inputs['expected_authorization']
        original = self.snapshot()
        for mode in (dict(ordering='unknown'), dict(outcome='denied'), dict(outcome='unresolved')):
            with self.subTest(mode=mode):
                wrong = self.seal(replace(selected, **mode))
                with self.assertRaisesRegex(ReservationRejected, 'authorization-selection'):
                    self.store.consume(**(inputs | dict(expected_authorization=wrong,
                                                        observed_authorization=wrong)))
                self.assertEqual(self.snapshot(), original)
        tampered = replace(selected, payload_digest='sha256:' + '9' * 64)
        with self.assertRaisesRegex(ReservationRejected, 'authorization-selection'):
            self.store.consume(**(inputs | dict(expected_authorization=tampered,
                                                observed_authorization=tampered)))
        self.assertEqual(self.snapshot(), original)

    def test_independently_matched_oad_cannot_change_reserved_operation_payload(self):
        inputs = self.inputs()
        changed = 'sha256:' + 'c' * 64
        request = replace(inputs['request'], payload_digest=changed)
        decision = self.seal(replace(inputs['expected_authorization'], payload_digest=changed))
        successor = replace(inputs['successor'], digest=c.successor_digest(
            inputs['successor'], inputs['reservation'].reservation, decision.oad.oad,
        ))
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'different-original-reservation'):
            self.store.consume(**(inputs | dict(
                request=request, expected_request=request,
                expected_authorization=decision, observed_authorization=decision, successor=successor,
            )))
        self.assertEqual(self.snapshot(), before)

    def test_matched_original_oad_does_not_bind_a_different_request(self):
        inputs = self.inputs()
        request = replace(inputs['request'], identity=replace(inputs['request'].identity, local_identity='another'))
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'authorization-request-mismatch'):
            self.store.consume(**(inputs | dict(request=request, expected_request=request)))
        self.assertEqual(self.snapshot(), before)

    def test_policy_order_and_current_observations_have_distinct_roles(self):
        inputs = self.inputs()
        original = inputs['expected_authorization']
        current, policy_current = original.current_inputs
        wrong_policy = replace(policy_current, subject=replace(original.policy, revision='later'))
        wrong_grant = replace(current.subject, revision='other')
        before = self.snapshot()
        for changes in (
            dict(policy=original.source_order),
            dict(current_inputs=(replace(current, observation=original.source_order), policy_current)),
            dict(current_inputs=(replace(current, subject=wrong_grant), policy_current)),
            dict(current_inputs=(current, replace(current, subject=wrong_grant), policy_current)),
            dict(current_inputs=(current, wrong_policy)),
            dict(current_inputs=(replace(current, disposition='revoked'), policy_current)),
        ):
            with self.subTest(changes=changes):
                wrong = self.seal(replace(original, **changes))
                with self.assertRaisesRegex(ReservationRejected, 'authorization-selection'):
                    self.store.consume(**(inputs | dict(expected_authorization=wrong,
                                                        observed_authorization=wrong)))
        self.assertEqual(self.snapshot(), before)

    def test_wrong_successor_or_predecessor_is_rejected_without_writes(self):
        inputs = self.inputs()
        original = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'stale-consumption-watermark'):
            self.store.consume(**(inputs | dict(reservation_watermark='sha256:' + '3' * 64)))
        successor = replace(inputs['successor'], digest='sha256:' + '3' * 64)
        with self.assertRaisesRegex(ReservationRejected, 'consumed-successor'):
            self.store.consume(**(inputs | dict(successor=successor)))
        self.assertEqual(self.snapshot(), original)

    def test_second_oad_cannot_consume_same_reservation(self):
        first = self.store.consume(**self.inputs())
        before = self.snapshot()
        second = self.inputs(request_number=2, oad_name='another', watermark=first.watermark)
        with self.assertRaisesRegex(ReservationRejected, 'reservation-already-consumed'):
            self.store.consume(**second)
        self.assertEqual(self.snapshot(), before)

    def test_one_use_retained_when_following_reservation_uses_remaining_capacity(self):
        used = self.store.consume(**self.inputs())
        following = self.store.reserve(**self.fixture.inputs(2, expected_watermark=used.watermark,
                                                            checkpoint=used.checkpoint))
        self.assertEqual(following.remaining, 0)
        self.assertEqual(following.consumed, 1)
        latest = json.loads(self.snapshot()[1][-1][2])
        self.assertEqual(latest['use_state']['outstanding'], 1)

    def test_consumption_replay_and_recovery_preserve_grant_and_publication(self):
        inputs = self.inputs()
        original = self.store.consume(**inputs)
        committed = self.snapshot()
        self.assertEqual(self.store.consume(**inputs), replace(original, historical_retry=True))
        restored = ReservationStore(self.db, self.fixture.key, original.checkpoint)
        repeated = restored.recover_consumption(
            inputs['request'], inputs['reservation'], checkpoint=original.checkpoint,
            original_maximum_uses=inputs['expected_limit'].maximum_uses,
            original_governance=inputs['assignment_expected'].governance,
            authorization=inputs['expected_authorization'], successor=inputs['successor'],
            reservation_watermark=inputs['reservation_watermark'],
        )
        self.assertEqual(repeated, replace(original, historical_retry=True))
        recovered_reservation = restored.recover(**self.fixture.original_inputs(checkpoint=original.checkpoint))
        self.assertEqual(recovered_reservation.watermark, self.reserved.watermark)
        self.assertEqual(self.snapshot(), committed)

    def test_consumption_audit_insert_failure_restores_reservation_and_oad_state(self):
        before = self.snapshot()
        first = self.inputs()
        self.db.execute("""CREATE TRIGGER main.fail_second_obligation
            BEFORE INSERT ON approval_publication
            WHEN (SELECT COUNT(*) FROM main.approval_publication) = 2
            BEGIN SELECT RAISE(ABORT, 'audit insert failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'audit insert failure'):
            self.store.consume(**first)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.db.in_transaction)
        self.db.execute('DROP TRIGGER main.fail_second_obligation')
        self.assertIsNotNone(self.store.consume(**first).expected_audit)

    def test_two_connections_compete_for_one_current_reservation(self):
        root = Path(__file__).resolve().parents[4]
        start = Barrier(2, timeout=5)
        proposals = (self.inputs(), self.inputs(request_number=2, oad_name='other-oad'))
        with TemporaryDirectory(prefix='.ct450-', dir=root) as directory:
            path = Path(directory) / 'approval.sqlite'
            with closing(sqlite3.connect(path, isolation_level=None)) as original:
                self.db.backup(original)

            def apply(inputs):
                with closing(sqlite3.connect(path, isolation_level=None)) as connection:
                    store = ReservationStore(connection, self.fixture.key, self.reserved.checkpoint)
                    start.wait()
                    try:
                        return store.consume(**inputs)
                    except ReservationRejected as error:
                        return str(error)

            with ThreadPoolExecutor(max_workers=2) as workers:
                outcomes = list(workers.map(apply, proposals))
            winner, = [result for result in outcomes if not isinstance(result, str)]
            self.assertIn('reservation-already-consumed', outcomes)
            with closing(sqlite3.connect(path, isolation_level=None)) as connection:
                _, events, grants, reservations, obligations = self.fixture.snapshot(connection)
                self.assertEqual(len(events), 2)
                self.assertEqual(len(grants), 1)
                self.assertEqual(len(reservations), 1)
                self.assertEqual(len(obligations), 3)
                self.assertIn((winner.expected_audit, 'pending'), obligations)

    def test_history_rejects_semantically_invalid_but_internally_consistent_tail(self):
        observer = ReservationStore(self.db, self.fixture.key, self.reserved.checkpoint)
        inputs = self.inputs()
        receipt = self.store.consume(**inputs)
        original = self.snapshot()[1][-1][2]

        with closing(sqlite3.connect(':memory:', isolation_level=None)) as saved:
            self.db.backup(saved)
            for reason in ('history-authorization-content', 'history-consumption-fields',
                           'history-consumption-limit'):
                with self.subTest(reason=reason):
                    saved.backup(self.db)
                    event = json.loads(original)
                    command = event['command']
                    if reason == 'history-authorization-content':
                        command['authorization']['outcome'] = 'denied'
                    elif reason == 'history-consumption-fields':
                        del command['governance']
                    else:
                        command['maximum_uses'] = 2.0
                        event['use_state']['outstanding'] = 0.0
                    publication = store_module._sha(store_module._bytes({
                        'profile': event['profile'], 'key': event['key'], 'previous': event['previous'],
                        'command': command,
                    }))
                    audit = store_module._sha(store_module._bytes({'publication': publication, 'kind': 'expected-audit'}))
                    event['use_state']['watermark'] = publication
                    event['publication']['event'] = publication
                    event['expected_audit']['event'] = audit
                    updated = store_module._bytes(event)
                    self.db.execute('UPDATE main.approval_events SET event=? WHERE ordinal=2', (updated,))
                    self.db.execute('UPDATE main.approval_meta SET cut=?', (store_module._sha(updated),))
                    self.db.execute('UPDATE main.approval_grant_current SET event=?', (publication,))
                    self.db.execute('UPDATE main.approval_reservation_current SET event=?', (publication,))
                    for old, new in ((receipt.publication, publication), (receipt.expected_audit, audit)):
                        self.db.execute('UPDATE main.approval_publication SET event=? WHERE event=?', (new, old))
                    with self.assertRaisesRegex(ReservationRejected, reason):
                        observer.consume(**inputs)

    def test_history_rejects_unreserved_predecessor_before_consumption(self):
        event = json.loads(self.snapshot()[1][0][2])
        event['command']['reservation']['disposition'] = 'released'
        publication = store_module._sha(store_module._bytes({
            'profile': event['profile'], 'key': event['key'], 'previous': event['previous'],
            'command': event['command'],
        }))
        event['use_state']['watermark'] = publication
        event['publication']['event'] = publication
        updated = store_module._bytes(event)
        self.db.execute('UPDATE main.approval_events SET event=? WHERE ordinal=1', (updated,))
        self.db.execute('UPDATE main.approval_meta SET cut=?', (store_module._sha(updated),))
        self.db.execute('UPDATE main.approval_grant_current SET event=?', (publication,))
        self.db.execute('UPDATE main.approval_reservation_current SET event=?', (publication,))
        self.db.execute('UPDATE main.approval_publication SET event=?', (publication,))
        with self.assertRaisesRegex(ReservationRejected, 'history-reservation-binding'):
            ReservationStore(self.db, self.fixture.key, self.fixture.empty)

    def test_oad_identity_conflict_rolls_back_a_distinct_reservation_attempt(self):
        first = self.store.consume(**self.inputs())
        reserve = self.fixture.inputs(2, expected_watermark=first.watermark, checkpoint=first.checkpoint)
        second = self.store.reserve(**reserve)
        self.reserved = second
        self.reserve_inputs = reserve
        before = self.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'oad-identity-already-claimed'):
            self.store.consume(**self.inputs(request_number=2))
        self.assertEqual(self.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
