from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import allocation as a
import consumption as c
import nonpositive as n
from reservation_store import ReservationRejected, ReservationStore
import standalone as u
from test_allocation import authority_key, ref
import test_consumption as consume_fixtures


class StandaloneOADTransactions(unittest.TestCase):
    def setUp(self):
        self.fixture = consume_fixtures.ConsumptionTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.store = self.fixture.store
        self.db = self.fixture.db

    @staticmethod
    def seal(decision):
        content = decision.authorization
        oad = replace(content.oad.oad, digest=u.content_digest(decision))
        return replace(decision, authorization=replace(content, oad=replace(content.oad, oad=oad)))

    def inputs(self, *, audit=True, number=1, oad_name='oad'):
        finite = self.fixture.inputs(audit=audit, request_number=number, oad_name=oad_name)
        request = replace(finite['request'], expected_watermark=None)
        contents = finite['expected_authorization']
        binding = replace(contents.oad, grant=None, reservation=None)
        applicability = ref(u.APPLICABILITY, a.AUTHORIZATION, 'approval-applicability')
        decision = self.seal(u.Decision(
            replace(contents, oad=binding, current_inputs=(
                contents.current_inputs[1],
                c.CurrentInput(applicability, ref(c.CURRENT_INPUT, a.AUTHORIZATION, 'current-applicability'), 'current'),
            )),
            applicability,
            False,
        ))
        return dict(
            request=request, checkpoint=self.fixture.reserved.checkpoint, expected_request=request,
            assignment_expected=finite['assignment_expected'], assignment_observed=finite['assignment_observed'],
            expected_decision=decision, observed_decision=decision,
        )

    @staticmethod
    def seal_nonpositive(decision):
        content = decision.disposition
        oad = replace(content.oad.oad, digest=u.content_digest(decision))
        return replace(decision, disposition=replace(content, oad=replace(content.oad, oad=oad)))

    def nonpositive_inputs(self, outcome, *, number=1, oad_name='oad'):
        args = self.inputs(audit=False, number=number, oad_name=oad_name)
        original = args['expected_decision']
        auth = original.authorization
        decision = self.seal_nonpositive(u.NonpositiveDecision(
            n.Decision(
                auth.oad, auth.actor, auth.request_namespace, auth.request_identity,
                auth.payload_digest, outcome, ref(n.REASONS[outcome], a.AUTHORIZATION, outcome),
                False,
            ),
            auth.current_inputs[1],
            False,
        ))
        return args | {'expected_decision': decision, 'observed_decision': decision}

    def test_authorized_oad_uses_same_allocation_and_leaves_independent_use_slots(self):
        before = self.fixture.snapshot()
        args = self.inputs()
        result = self.store.record_standalone(**args)
        after = self.fixture.snapshot()
        event = json.loads(after[1][-1][2])
        self.assertEqual(after[2:4], before[2:4])
        self.assertEqual(event['request_disposition'], 'authorized')
        self.assertEqual(event['oad_current']['digest'], args['expected_decision'].authorization.oad.oad.digest)
        self.assertEqual(event['expected_audit']['event'], result.expected_audit)
        self.assertIn((result.publication, 'pending'), after[-1])
        self.assertIn((result.expected_audit, 'pending'), after[-1])
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)

    def test_first_standalone_oad_does_not_create_any_use_chain(self):
        key = self.fixture.fixture.key
        empty = self.fixture.fixture.empty
        args = self.inputs(audit=False) | {'checkpoint': empty}
        with closing(sqlite3.connect(':memory:', isolation_level=None)) as db:
            store = ReservationStore(db, key, empty, create=True)
            result = store.record_standalone(**args)
            _, events, grants, reservations, pending = self.fixture.fixture.snapshot(db)
            self.assertEqual(len(events), 1)
            self.assertEqual(grants, [])
            self.assertEqual(reservations, [])
            self.assertEqual(pending, [(result.publication, 'pending')])
            self.assertIsNone(result.expected_audit)

    def test_wrong_allocation_and_wrong_operation_are_rejected(self):
        args = self.inputs()
        original = args['expected_decision']
        oad = original.authorization.oad
        other_boundary = replace(oad.boundary, operation=replace(oad.boundary.operation, revision='other'))
        before = self.fixture.snapshot()
        for invalid_binding in (replace(oad, key=authority_key('foreign')), replace(oad, boundary=other_boundary)):
            wrong = self.seal(replace(original, authorization=replace(original.authorization, oad=invalid_binding)))
            with self.subTest(binding=invalid_binding), self.assertRaisesRegex(ReservationRejected, 'assignment-boundary-mismatch|oad-allocation-or-boundary-mismatch'):
                self.store.record_standalone(**(args | dict(expected_decision=wrong, observed_decision=wrong)))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_unknown_or_finite_applicability_and_unknown_order_are_rejected(self):
        args = self.inputs()
        original = args['expected_decision']
        authorization = original.authorization
        before = self.fixture.snapshot()
        for wrong in (
            replace(original, finite_approval_required=True),
            replace(original, finite_approval_required=0),
            replace(original, authorization=replace(authorization, ordering='unknown')),
            replace(original, authorization=replace(authorization, current_inputs=authorization.current_inputs[:1])),
        ):
            wrong = self.seal(wrong)
            with self.subTest(decision=wrong), self.assertRaisesRegex(ReservationRejected, 'standalone-selection'):
                self.store.record_standalone(**(args | dict(expected_decision=wrong, observed_decision=wrong)))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_shared_oad_claims_and_identities_prevent_later_finite_commit(self):
        self.store.record_standalone(**self.inputs())
        before = self.fixture.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'request-payload-conflict'):
            self.store.consume(**self.fixture.inputs())
        with self.assertRaisesRegex(ReservationRejected, 'oad-identity-already-claimed'):
            self.store.consume(**self.fixture.inputs(request_number=2))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_obligation_failure_rolls_back_entire_standalone_commit(self):
        before = self.fixture.snapshot()
        self.db.execute("""CREATE TRIGGER main.fail_standalone_obligation BEFORE INSERT ON approval_publication
            WHEN (SELECT COUNT(*) FROM main.approval_publication) = 2
            BEGIN SELECT RAISE(ABORT, 'audit publication failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'audit publication failure'):
            self.store.record_standalone(**self.inputs())
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.fixture.snapshot(), before)

    def test_retry_and_read_only_recovery_return_original_obligations(self):
        args = self.inputs()
        original = self.store.record_standalone(**args)
        before = self.fixture.snapshot()
        self.assertEqual(self.store.record_standalone(**args), replace(original, historical_retry=True))
        root = Path(__file__).resolve().parents[4]
        with TemporaryDirectory(prefix='.ct453-', dir=root) as directory:
            path = Path(directory) / 'approval.sqlite'
            with closing(sqlite3.connect(path, isolation_level=None)) as copy:
                self.db.backup(copy)
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, isolation_level=None)) as copy:
                reopened = ReservationStore(copy, self.fixture.fixture.key, original.checkpoint)
                recovered = reopened.recover_standalone(
                    args['request'], checkpoint=original.checkpoint,
                    original_governance=args['assignment_expected'].governance,
                    decision=args['expected_decision'],
                )
                self.assertEqual(recovered, replace(original, historical_retry=True))
                self.assertEqual(self.fixture.fixture.snapshot(copy), before)

    def test_denied_and_unresolved_without_creating_or_advancing_use(self):
        empty = self.fixture.fixture.empty
        denied = self.nonpositive_inputs('denied') | {'checkpoint': empty}
        with closing(sqlite3.connect(':memory:', isolation_level=None)) as db:
            store = ReservationStore(db, self.fixture.fixture.key, empty, create=True)
            first = store.record_standalone(**denied)
            _, events, grants, reservations, pending = self.fixture.fixture.snapshot(db)
            self.assertEqual(len(events), 1)
            self.assertEqual((grants, reservations, pending), ([], [], [(first.publication, 'pending')]))
            self.assertEqual(first.outcome, 'denied')
            self.assertFalse(first.usable)

        before = self.fixture.snapshot()
        args = self.nonpositive_inputs('unresolved')
        second = self.store.record_standalone(**args)
        after = self.fixture.snapshot()
        event = json.loads(after[1][-1][2])
        self.assertEqual(after[2:4], before[2:4])
        self.assertEqual(second.outcome, 'unresolved')
        self.assertIsNone(second.expected_audit)
        self.assertEqual(event['oad_current']['digest'], args['expected_decision'].disposition.oad.oad.digest)
        self.assertEqual(event['publication'], {'event': second.publication, 'state': 'pending'})

    def test_nonpositive_rejects_wrong_reason_unknown_applicability_and_positive_audit(self):
        args = self.nonpositive_inputs('denied')
        decision = args['expected_decision']
        before = self.fixture.snapshot()
        for invalid in (
            replace(decision, disposition=replace(
                decision.disposition, reason=ref(n.REASONS['unresolved'], a.AUTHORIZATION, 'other'))),
            replace(decision, applicability=replace(decision.applicability, disposition='unknown')),
            replace(decision, finite_approval_required=True),
            replace(decision, disposition=replace(decision.disposition, audit_required=True)),
        ):
            invalid = self.seal_nonpositive(invalid)
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ReservationRejected, 'standalone-selection'):
                self.store.record_standalone(**(args | dict(expected_decision=invalid, observed_decision=invalid)))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_nonpositive_rejects_independent_observation_and_allocation_drift(self):
        args = self.nonpositive_inputs('unresolved')
        decision = args['expected_decision']
        drifted = self.seal_nonpositive(replace(decision, applicability=replace(
            decision.applicability, observation=replace(decision.applicability.observation, revision='drifted'))))
        self.assertTrue(u.valid(drifted))
        before = self.fixture.snapshot()
        with self.assertRaisesRegex(ReservationRejected, 'standalone-selection'):
            self.store.record_standalone(**(args | {'observed_decision': drifted}))

        content = decision.disposition
        drifted = self.seal_nonpositive(replace(decision, disposition=replace(
            content, oad=replace(content.oad, key=authority_key('foreign')))))
        with self.assertRaisesRegex(ReservationRejected, 'oad-allocation-or-boundary-mismatch'):
            self.store.record_standalone(**(args | dict(expected_decision=drifted, observed_decision=drifted)))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_nonpositive_and_authorized_use_same_claim_and_oad_identity(self):
        self.store.record_standalone(**self.nonpositive_inputs('unresolved'))
        before = self.fixture.snapshot()
        for args, reason in (
            (self.inputs(), 'request-payload-conflict'),
            (self.inputs(number=2), 'oad-identity-already-claimed'),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ReservationRejected, reason):
                self.store.record_standalone(**args)
        self.assertEqual(self.fixture.snapshot(), before)

    def test_nonpositive_publication_failure_rolls_back_and_allows_retry(self):
        args = self.nonpositive_inputs('denied')
        before = self.fixture.snapshot()
        self.db.execute("""CREATE TRIGGER main.fail_standalone_denial BEFORE INSERT ON approval_publication
            BEGIN SELECT RAISE(ABORT, 'denial publication failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'denial publication failure'):
            self.store.record_standalone(**args)
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.fixture.snapshot(), before)
        self.db.execute('DROP TRIGGER main.fail_standalone_denial')
        self.assertEqual(self.store.record_standalone(**args).outcome, 'denied')

    def test_nonpositive_and_authorized_mixed_history_recovers_both_results(self):
        positive = self.inputs()
        recorded = self.store.record_standalone(**positive)
        negative = self.nonpositive_inputs('denied', number=2, oad_name='denied-oad')
        latest = self.store.record_standalone(**(negative | {'checkpoint': recorded.checkpoint}))
        self.assertEqual(self.store.record_standalone(**negative), replace(latest, historical_retry=True))
        before = self.fixture.snapshot()
        root = Path(__file__).resolve().parents[4]
        with TemporaryDirectory(prefix='.ct454-', dir=root) as directory:
            path = Path(directory) / 'approval.sqlite'
            with closing(sqlite3.connect(path, isolation_level=None)) as copy:
                self.db.backup(copy)
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, isolation_level=None)) as copy:
                reopened = ReservationStore(copy, self.fixture.fixture.key, latest.checkpoint)
                for args, original in ((positive, recorded), (negative, latest)):
                    recovered = reopened.recover_standalone(
                        args['request'], checkpoint=latest.checkpoint,
                        original_governance=args['assignment_expected'].governance,
                        decision=args['expected_decision'],
                    )
                    self.assertEqual(recovered, replace(original, historical_retry=True))
                self.assertEqual(self.fixture.fixture.snapshot(copy), before)


if __name__ == '__main__':
    unittest.main()
