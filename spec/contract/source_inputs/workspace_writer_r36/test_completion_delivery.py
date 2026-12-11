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
        self.authorizations = set()
        self.leases = {}
        self.journal_bindings = {}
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
            self.leases[name] = delivery.TransportLease(refs.source(merge.RESOURCE, 'Lease', name + '-transport'), 1, name)
            options = {
                'context': self.fixture.source,
                'read': read,
                'destination': refs.ref(owner, 'WorkspaceCompletionEndpoint', name + '-endpoint'),
                'admission': selection.admission,
                'consumer': selection.context_read.reader,
                'read_current_lease': lambda message, name=name: self.leases[name],
                'read_journal_binding': lambda message: self.journal_bindings.get(message.identity),
                'publication_writer': refs.ref(delivery.PUBLICATION, 'OperationActorRef', name + '-publication-writer'),
                'inbox_writer': refs.ref(delivery.INBOX, 'OperationActorRef', name + '-inbox-writer'),
                'verify_authorization': self.authorizations.__contains__,
                'verify_transport': self.transport_observations.__contains__,
                'verify_delivery': self.delivery_observations.__contains__,
                'idempotent': name == 'resource',
            }
            path = self.fixture.context.path.with_name(name + '-delivery.sqlite')
            journal = delivery.CompletionDeliveryStore(path, **options, create=True)
            options['journal_identity'] = journal.journal_identity
            self.journal_bindings[journal.message.identity] = (path.resolve().as_uri(), journal.journal_identity)
            destination = self.fixture.context.path.with_name(name + '-protected.sqlite')
            receiver = {
                'context': self.fixture.source, 'selection': selection, 'history': history, 'delivery': journal.inbox_reader(),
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
            identity, receiver['delivery'].message, self.leases[name],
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

    def authorization(self, name, kind, attempt):
        writer = self.routes[name][1][kind + '_writer']
        authorization = delivery.AttemptAuthorization(
            writer, refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', kind + '-' + attempt.identity),
            delivery.attempt_digest(attempt), 'authorized',
        )
        self.authorizations.add(authorization)
        return authorization

    def record_inbox(self, name, attempt):
        return self.journal(name).record_inbox(attempt, self.authorization(name, 'inbox', attempt))

    def record_publication(self, name, attempt):
        read = self.routes[name][1]['read']
        return self.journal(name).record_publication(
            attempt, merge.HistoryAdmission(read, 'allowed'), self.authorization(name, 'publication', attempt),
        )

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
        self.assertEqual(self.record_inbox(name, delivered).state, 'unresolved')
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        source_rows = self.fixture.context.rows()
        self.assertEqual(self.settle(name, delivered).reason, 'workspace-completion-inbox')
        self.assertEqual(self.record_publication(name, attempt).state, 'recorded')
        self.assertEqual(self.settle(name, delivered).reason, 'workspace-completion-inbox')
        self.assertEqual(self.record_inbox(name, delivered).state, 'recorded')
        self.assertEqual(self.settle(name, delivered, delivery=None).state, 'unresolved')
        self.assertEqual(self.settle(name, delivered).state, 'settled')
        self.assertEqual(self.settle('resource').reason, 'workspace-completion-inbox')
        self.assertEqual(self.rows('resource', query='SELECT state FROM completion_slot'), [('outstanding',)])
        [(raw, watermark)] = self.rows(name, query='SELECT receipt, watermark FROM completion_inbox')
        self.assertEqual(json.loads(raw)['inbox_attempt'], self.journal(name).inbox_reader().inbox_digest(delivered))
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
        self.assertEqual(self.record_inbox(name, self.inbox_attempt(name, first)).state, 'unresolved')
        other = self.publish_attempt(name, 'different-attempt', 'dispatched')
        self.assertEqual(self.record_publication(name, other).state, 'recorded')
        self.assertEqual(self.record_inbox(name, self.inbox_attempt(name, other)).state, 'recorded')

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
        self.assertEqual(self.record_inbox('resource', observed).state, 'unresolved')
        drifted = replace(observed, observed_at=observed.observed_at + 1)
        self.assertEqual(self.record_inbox('execution', drifted).reason, 'workspace-inbox-observation')
        self.assertEqual(self.record_inbox('execution', observed).state, 'recorded')
        self.assertEqual(self.record_inbox('execution', observed).state, 'historical')
        self.delivery_observations.add(drifted)
        self.assertEqual(self.record_inbox('execution', drifted).reason, 'workspace-delivery-attempt-conflict')
        self.assertEqual(self.settle('execution', drifted).state, 'unresolved')
        self.assertEqual(self.settle('execution', observed).state, 'settled')

    def test_failed_owner_commit_preserves_inbox_and_reopen_can_complete(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'resource'
        attempt = self.publish_attempt(name)
        received = self.inbox_attempt(name, attempt)
        self.assertEqual(self.record_publication(name, attempt).state, 'recorded')
        self.assertEqual(self.record_inbox(name, received).state, 'recorded')
        _, _, path, _ = self.routes[name]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute("""CREATE TRIGGER fail_completion BEFORE UPDATE OF state ON completion_slot
                BEGIN SELECT RAISE(ABORT, 'local test fault'); END""")
        self.assertEqual(self.settle(name, received).state, 'unresolved')
        self.assertEqual(self.rows(name, query='SELECT receipt FROM completion_inbox'), [])
        expected_digest = self.journal(name).inbox_reader().inbox_digest(received)
        self.assertIsNotNone(expected_digest)
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute('DROP TRIGGER fail_completion')
        self.assertEqual(self.settle(name, received).state, 'settled')
        self.assertEqual(self.settle(name, received).reason, 'workspace-completion-already-settled')
        _, _, _, options = self.routes[name]
        request = options['history']
        admission = completion.SettlementHistoryAdmission(request, 'allowed')
        self.assertEqual(self.receiver(name).history(request, admission).inbox_attempt, expected_digest)
        original_receipt = self.receiver(name).history(request, admission)
        self.routes[name][0].rename(path.with_name('delivery-offline.sqlite'))
        cold = self.receiver(name, delivery=None)
        self.assertEqual(cold.history(request, admission), original_receipt)

    def test_corrupted_attempt_cannot_settle_a_pending_obligation(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        attempt = self.publish_attempt('execution')
        received = self.inbox_attempt('execution', attempt)
        self.assertEqual(self.record_publication('execution', attempt).state, 'recorded')
        self.assertEqual(self.record_inbox('execution', received).state, 'recorded')
        path = self.routes['execution'][0]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute("UPDATE delivery_attempt SET payload = x'01' WHERE kind = 'publication'")
        self.assertIsNone(self.journal('execution').inbox_reader().inbox_digest(received))
        self.assertEqual(self.settle('execution', received).state, 'unresolved')
        self.assertEqual(self.rows('execution', query='SELECT state FROM completion_slot'), [('outstanding',)])

    def test_protected_observations_do_not_grant_either_writer_authority(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'execution'
        read = merge.HistoryAdmission(self.routes[name][1]['read'], 'allowed')
        publication = self.publish_attempt(name)
        journal = self.journal(name)
        self.assertEqual(journal.record_publication(publication, read).reason, 'workspace-publication-authority')
        wrong = self.authorization(name, 'inbox', publication)
        self.assertEqual(journal.record_publication(publication, read, wrong).reason, 'workspace-publication-authority')
        self.assertEqual(self.record_publication(name, publication).state, 'recorded')
        inbox = self.inbox_attempt(name, publication)
        self.assertEqual(journal.record_inbox(inbox).reason, 'workspace-inbox-authority')
        wrong = self.authorization(name, 'publication', inbox)
        self.assertEqual(journal.record_inbox(inbox, wrong).reason, 'workspace-inbox-authority')
        current = self.authorization(name, 'inbox', inbox)
        self.assertEqual(journal.record_inbox(inbox, replace(current, state='denied')).state, 'unresolved')
        self.assertEqual(journal.record_inbox(inbox, current).state, 'recorded')
        self.assertEqual(self.settle(name, inbox).state, 'settled')

    def test_pending_receiver_rejects_another_journal_for_the_same_message(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'execution'
        path, options, _, _ = self.routes[name]
        first = self.publish_attempt(name)
        self.assertEqual(self.record_publication(name, first).state, 'recorded')
        second = self.publish_attempt(name, 'second')
        self.assertEqual(self.record_publication(name, second).reason, 'workspace-publication-unsafe-retry')

        other = delivery.CompletionDeliveryStore(
            path.with_name('other.sqlite'), **(options | {'create': True, 'journal_identity': None}),
        )
        self.assertEqual(other.message, self.journal(name).message)
        read = merge.HistoryAdmission(options['read'], 'allowed')
        auth = self.authorization(name, 'publication', second)
        self.assertEqual(other.record_publication(second, read, auth).state, 'unresolved')
        inbox = self.inbox_attempt(name, second)
        self.assertEqual(other.record_inbox(inbox, self.authorization(name, 'inbox', inbox)).state, 'unresolved')
        with self.assertRaisesRegex(ValueError, 'workspace-delivery-journal-selection'):
            other.inbox_reader()
        fresh_configuration = path.with_name('isolated.sqlite')

        def isolated_selection(message):
            return fresh_configuration.resolve().as_uri(), isolated.journal_identity

        isolated = delivery.CompletionDeliveryStore(
            fresh_configuration,
            **(options | {'create': True, 'journal_identity': None, 'read_journal_binding': isolated_selection}),
        )
        self.assertEqual(isolated.record_publication(second, read, auth).state, 'recorded')
        self.assertEqual(isolated.record_inbox(inbox, self.authorization(name, 'inbox', inbox)).state, 'recorded')
        self.assertEqual(self.settle(name, inbox, delivery=isolated.inbox_reader()).state, 'unresolved')
        self.assertEqual(self.rows(name, query='SELECT state FROM completion_slot'), [('outstanding',)])
        self.assertEqual(self.rows(name, query='SELECT receipt FROM completion_inbox'), [])

    def test_lease_change_preserves_historical_attempt_without_reauthorizing_old_lease(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'resource'
        old = self.journal(name)
        first = self.publish_attempt(name)
        self.assertEqual(self.record_publication(name, first).state, 'recorded')
        delayed = self.publish_attempt(name, 'delayed')
        self.leases[name] = replace(first.lease, generation=2, token='next-resource-token')
        journal = self.journal(name)
        read = merge.HistoryAdmission(self.routes[name][1]['read'], 'allowed')
        self.assertEqual(journal.record_publication(first, read, self.authorization(name, 'publication', first)).state,
                         'historical')
        auth = self.authorization(name, 'publication', delayed)
        for writer in (journal, old):
            self.assertEqual(writer.record_publication(delayed, read, auth).reason, 'workspace-publication-lease')
        current = self.publish_attempt(name, 'current-lease-attempt')
        self.assertEqual(self.record_publication(name, current).state, 'recorded')

    def test_existing_writer_rejects_replacement_at_the_same_path(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'execution'
        path, options, _, _ = self.routes[name]
        old = self.journal(name)
        first = self.publish_attempt(name)
        self.assertEqual(self.record_publication(name, first).state, 'recorded')
        second = self.publish_attempt(name, 'second')
        self.assertEqual(self.record_publication(name, second).reason, 'workspace-publication-unsafe-retry')
        path.rename(path.with_name('original-delivery.sqlite'))
        delivery.CompletionDeliveryStore(path, **(options | {'create': True, 'journal_identity': None}))
        with self.assertRaisesRegex(ValueError, 'workspace-delivery-store-binding'):
            self.journal(name)
        read = merge.HistoryAdmission(options['read'], 'allowed')
        result = old.record_publication(second, read, self.authorization(name, 'publication', second))
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-publication-unavailable'))

    def test_publication_and_inbox_reject_reused_authorization_decisions(self):
        self.assertEqual(self.fixture.context.consume().state, 'committed')
        name = 'execution'
        options = self.routes[name][1]
        read = merge.HistoryAdmission(options['read'], 'allowed')
        journal = self.journal(name)
        first = self.publish_attempt(name, 'first', disposition='not_dispatched')
        first_auth = self.authorization(name, 'publication', first)

        # Non-outbox publication cannot reuse the context read authorization decision.
        reused_read = replace(first_auth, decision=options['read'].authorization)
        self.authorizations.add(reused_read)
        self.assertEqual(journal.record_publication(first, read, reused_read).reason,
                         'workspace-publication-authority')

        self.assertEqual(journal.record_publication(first, read, first_auth).state, 'recorded')
        # Exact replay of the same publication attempt remains historical.
        self.assertEqual(journal.record_publication(first, read, first_auth).state, 'historical')

        # A second publication attempt cannot reuse the first attempt's authorization decision.
        second = self.publish_attempt(name, 'second')
        reused_pub = replace(self.authorization(name, 'publication', second), decision=first_auth.decision)
        self.authorizations.add(reused_pub)
        self.assertEqual(journal.record_publication(second, read, reused_pub).reason,
                         'workspace-publication-authority')
        self.assertEqual(self.record_publication(name, second).state, 'recorded')

        # An inbox attempt cannot reuse a stored publication authorization decision.
        inbox = self.inbox_attempt(name, second)
        reused_for_inbox = replace(self.authorization(name, 'inbox', inbox), decision=first_auth.decision)
        self.authorizations.add(reused_for_inbox)
        self.assertEqual(journal.record_inbox(inbox, reused_for_inbox).reason, 'workspace-inbox-authority')
        self.assertEqual(self.record_inbox(name, inbox).state, 'recorded')
