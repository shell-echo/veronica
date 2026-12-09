from contextlib import closing
from dataclasses import replace
import json
import sqlite3
import unittest

from . import completion_delivery as delivery
from . import completion_store as completion
from . import merge_admissions as merge
from . import test_completion_store as fixtures
from . import test_merge_admissions as refs


class CompletionDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CompletionStoreTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.transport_observations = set()
        self.delivery_observations = set()
        self.routes = {}
        for name, (_, selection, history) in self.fixture.routes.items():
            owner = selection.obligation.subject.issuer
            read = replace(
                selection.context_read,
                reader=refs.ref(delivery.PUBLICATION, 'OperationActorRef', name + '-publisher'),
                purpose='publish Workspace completion',
                handling=refs.ref(merge.HANDLING, 'DataHandlingDecision', name + '-publication-read'),
                authorization=refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-publication-read'),
            )
            options = {
                'context': self.fixture.source,
                'read': read,
                'destination': refs.ref(owner, 'WorkspaceCompletionEndpoint', name + '-endpoint'),
                'admission': selection.admission,
                'consumer': selection.context_read.reader,
                'lease': delivery.TransportLease(refs.source(merge.RESOURCE, 'Lease', name + '-transport'), 1, name),
                'verify_transport': self.transport_observations.__contains__,
                'verify_delivery': self.delivery_observations.__contains__,
                'idempotent': name == 'resource',
            }
            path = self.fixture.context.path.with_name(name + '-delivery.sqlite')
            journal = delivery.CompletionDeliveryStore(path, **options, create=True)
            destination = self.fixture.context.path.with_name(name + '-protected.sqlite')
            receiver = {
                'context': self.fixture.source, 'selection': selection, 'history': history, 'delivery': journal,
            }
            completion.CompletionStore(
                destination, **receiver, create=True,
                original=completion.OutstandingObligation(selection.obligation, selection.admission),
            )
            self.routes[name] = path, options, destination, receiver

    def journal(self, name, **changes):
        path, options, _, _ = self.routes[name]
        return delivery.CompletionDeliveryStore(path, **(options | changes))

    def receiver(self, name, **changes):
        _, _, path, options = self.routes[name]
        return completion.CompletionStore(path, **(options | changes))

    def publish_attempt(self, name, identity='publication-attempt', disposition='possibly_dispatched'):
        _, options, _, receiver = self.routes[name]
        attempt = delivery.PublicationAttempt(
            identity, receiver['delivery'].message, options['lease'],
            refs.ref('Transport Observation Authority', 'ProtectedTransportObservation', identity),
            10, 12, disposition,
        )
        self.transport_observations.add(attempt)
        return attempt

    def inbox_attempt(self, name, publication, identity='inbox-attempt'):
        _, options, _, _ = self.routes[name]
        attempt = delivery.InboxAttempt(
            identity, publication, options['consumer'],
            refs.ref('Delivery Observation Authority', 'ProtectedDeliveryObservation', identity), 15,
        )
        self.delivery_observations.add(attempt)
        return attempt

    def record_publication(self, name, attempt):
        read = self.routes[name][1]['read']
        return self.journal(name).record_publication(attempt, merge.HistoryAdmission(read, 'allowed'))

    def settle(self, name, attempt=None, **receiver_changes):
        selected = self.routes[name][3]['selection']
        return self.receiver(name, **receiver_changes).settle(
            merge.HistoryAdmission(selected.context_read, 'allowed'),
            completion.SettlementAuthorization(selected, 'authorized'),
            inbox_attempt=attempt,
        )

    def rows(self, name, *, query):
        path = self.routes[name][2]
        with closing(sqlite3.connect(path)) as db:
            return db.execute(query).fetchall()

    def test_source_commit_publication_and_inbox_are_independent_prerequisites(self):
        name = 'execution'
        attempt = self.publish_attempt(name)
        delivered = self.inbox_attempt(name, attempt)
        self.assertEqual(self.record_publication(name, attempt).state, 'unresolved')
        self.assertEqual(self.journal(name).record_inbox(delivered).state, 'unresolved')
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        source_rows = self.fixture.context.rows()
        self.assertEqual(self.settle(name, delivered).reason, 'workspace-completion-inbox')
        self.assertEqual(self.record_publication(name, attempt).state, 'recorded')
        self.assertEqual(self.settle(name, delivered).reason, 'workspace-completion-inbox')
        self.assertEqual(self.journal(name).record_inbox(delivered).state, 'recorded')
        self.assertEqual(self.settle(name, delivered, delivery=None).state, 'unresolved')
        self.assertEqual(self.settle(name, delivered).state, 'settled')
        self.assertEqual(self.settle('resource').reason, 'workspace-completion-inbox')
        self.assertEqual(self.rows('resource', query='SELECT state FROM completion_slot'), [('outstanding',)])
        [(raw, watermark)] = self.rows(name, query='SELECT receipt, watermark FROM completion_inbox')
        self.assertEqual(json.loads(raw)['inbox_attempt'], self.journal(name).inbox_digest(delivered))
        self.assertEqual(json.loads(watermark)['message'], attempt.message.identity)
        self.assertEqual(self.fixture.context.rows(), source_rows)

    def test_publication_replays_exact_fact_and_requires_explicit_idempotency_after_uncertainty(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        for name in self.routes:
            with self.subTest(name=name):
                first = self.publish_attempt(name)
                self.assertEqual(self.record_publication(name, first).state, 'recorded')
                self.assertEqual(self.record_publication(name, first).state, 'historical')
                conflict = replace(first, ended=first.ended + 1)
                self.transport_observations.add(conflict)
                self.assertEqual(self.record_publication(name, conflict).reason, 'workspace-delivery-attempt-conflict')
                new = self.publish_attempt(name, 'next-attempt', 'dispatched')
                result = self.record_publication(name, new)
                self.assertEqual(result.state, 'recorded' if name == 'resource' else 'blocked')

    def test_not_dispatched_cannot_seed_inbox_but_allows_new_attempt(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'execution'
        first = self.publish_attempt(name, disposition='not_dispatched')
        self.assertEqual(self.record_publication(name, first).state, 'recorded')
        self.assertEqual(self.journal(name).record_inbox(self.inbox_attempt(name, first)).state, 'unresolved')
        other = self.publish_attempt(name, 'different-attempt', 'dispatched')
        self.assertEqual(self.record_publication(name, other).state, 'recorded')
        self.assertEqual(self.journal(name).record_inbox(self.inbox_attempt(name, other)).state, 'recorded')

    def test_wrong_route_and_unverified_transport_or_delivery_stop_new_records(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        attempt = self.publish_attempt('execution')
        self.assertEqual(self.record_publication('resource', attempt).state, 'unresolved')
        for altered in (
            replace(attempt, started=attempt.started - 1),
            replace(attempt, lease=replace(attempt.lease, token='foreign')),
            replace(attempt, message=replace(attempt.message, byte_length=attempt.message.byte_length + 1)),
        ):
            self.assertEqual(self.record_publication('execution', altered).state, 'unresolved')
        self.assertEqual(self.record_publication('execution', attempt).state, 'recorded')
        observed = self.inbox_attempt('execution', attempt)
        self.assertEqual(self.journal('resource').record_inbox(observed).state, 'unresolved')
        drifted = replace(observed, observed_at=observed.observed_at + 1)
        self.assertEqual(self.journal('execution').record_inbox(drifted).reason, 'workspace-inbox-observation')
        self.assertEqual(self.journal('execution').record_inbox(observed).state, 'recorded')
        self.assertEqual(self.journal('execution').record_inbox(observed).state, 'historical')
        self.delivery_observations.add(drifted)
        self.assertEqual(self.journal('execution').record_inbox(drifted).reason, 'workspace-delivery-attempt-conflict')
        self.assertEqual(self.settle('execution', drifted).state, 'unresolved')
        self.assertEqual(self.settle('execution', observed).state, 'settled')

    def test_failed_owner_commit_preserves_inbox_and_reopen_can_complete(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'resource'
        attempt = self.publish_attempt(name)
        received = self.inbox_attempt(name, attempt)
        self.assertEqual(self.record_publication(name, attempt).state, 'recorded')
        self.assertEqual(self.journal(name).record_inbox(received).state, 'recorded')
        _, _, path, _ = self.routes[name]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute("""CREATE TRIGGER fail_completion BEFORE UPDATE OF state ON completion_slot
                BEGIN SELECT RAISE(ABORT, 'local test fault'); END""")
        self.assertEqual(self.settle(name, received).state, 'unresolved')
        self.assertEqual(self.rows(name, query='SELECT receipt FROM completion_inbox'), [])
        expected_digest = self.journal(name).inbox_digest(received)
        self.assertIsNotNone(expected_digest)
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute('DROP TRIGGER fail_completion')
        self.assertEqual(self.settle(name, received).state, 'settled')
        self.assertEqual(self.settle(name, received).reason, 'workspace-completion-already-settled')
        _, _, _, options = self.routes[name]
        request = options['history']
        admission = completion.SettlementHistoryAdmission(request, 'allowed')
        self.assertEqual(self.receiver(name).history(request, admission).inbox_attempt, expected_digest)

    def test_corrupted_attempt_cannot_settle_a_pending_obligation(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        attempt = self.publish_attempt('execution')
        received = self.inbox_attempt('execution', attempt)
        self.assertEqual(self.record_publication('execution', attempt).state, 'recorded')
        self.assertEqual(self.journal('execution').record_inbox(received).state, 'recorded')
        path = self.routes['execution'][0]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute("UPDATE delivery_attempt SET payload = x'01' WHERE kind = 'publication'")
        self.assertIsNone(self.journal('execution').inbox_digest(received))
        self.assertEqual(self.settle('execution', received).state, 'unresolved')
        self.assertEqual(self.rows('execution', query='SELECT state FROM completion_slot'), [('outstanding',)])
