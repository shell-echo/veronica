from dataclasses import asdict, replace
import json
import unittest

from . import completion_delivery as delivery
from . import completion_store as completion
from . import context_outbox as outbox
from . import merge_admissions as merge
from .delivery_checkpoint import DeliveryCheckpointStore
from . import test_completion_delivery as fixtures
from . import test_context_outbox as single_route_fixtures
from . import test_merge_admissions as refs


class OutboxDestinationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CompletionDeliveryTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.context = self.fixture.fixture.context
        self.routes = tuple(
            outbox.OutboxRoute(
                self.fixture.routes[name][1]['destination'], 'converge Workspace completion',
                refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-emit'),
                refs.ref(merge.HANDLING, 'DataHandlingDecision', name + '-emit'),
            )
            for name in ('execution', 'resource')
        )
        self.outbox = outbox.completion_outbox(self.context.receipt, self.routes)
        self.admissions = tuple(outbox.OutboxAdmission(entry, 'authorized') for entry in self.outbox.routes)
        self.approved_reads = set()
        self.context.path = self.context.path.with_name('two-destination-context.sqlite')
        self.context.store = self.open_context(create=True)
        self.assertEqual(self.context.install(self.context.store).state, 'installed')
        checkpoints = DeliveryCheckpointStore(self.context.path.with_name('checkpoints.sqlite'), create=True)
        self.assertEqual(len(self.outbox.routes), 2)
        for name, entry in zip(('execution', 'resource'), self.outbox.routes):
            path, options, destination, receiver = self.fixture.routes[name]
            path = path.with_name(name + '-two-destination-journal.sqlite')
            options = {**options, 'context': self.context.store, 'outbox_entry': entry, 'journal_identity': None,
                       'checkpoint_store': checkpoints}
            journal = delivery.CompletionDeliveryStore(path, **options, create=True)
            options['journal_identity'] = journal.journal_identity
            self.fixture.journal_bindings[journal.message.identity] = (path.resolve().as_uri(), journal.journal_identity)
            destination = destination.with_name(name + '-two-destination-receiver.sqlite')
            receiver = {**receiver, 'context': self.context.store, 'delivery': journal.inbox_reader()}
            selection = receiver['selection']
            completion.CompletionStore(destination, **receiver, create=True, original=completion.OutstandingObligation(
                selection.obligation, selection.admission,
            ))
            self.fixture.routes[name] = path, options, destination, receiver
            self.approved_reads.add(self.read_admission(name))

    def open_context(self, *, routes=None, **kwargs):
        return self.context.open_store(require_local_fence=True,
                                       outbox_routes=self.routes if routes is None else routes,
                                       verify_outbox_read=self.approved_reads.__contains__, **kwargs)

    def read_admission(self, name):
        read = self.fixture.routes[name][1]['read']
        message = self.fixture.routes[name][3]['delivery'].message
        return outbox.OutboxReadAdmission(message.identity, merge.HistoryAdmission(read, 'allowed'))

    def publish(self, name, attempt, *, admission=None, authorization=None):
        if admission is None:
            admission = self.read_admission(name)
        if authorization is None:
            authorization = self.fixture.authorization(name, 'publication', attempt)
        return self.fixture.journal(name).record_publication(attempt, admission, authorization)

    def test_both_routes_commit_with_one_context_transaction_and_settle_independently(self):
        execution = self.fixture.publish_attempt('execution', 'execute')
        resource = self.fixture.publish_attempt('resource', 'release')
        self.assertEqual(self.publish('execution', execution).state, 'unresolved')
        self.assertEqual(self.publish('resource', resource).state, 'unresolved')
        self.assertEqual(self.context.consume(outbox_admission=self.admissions).state, 'committed')
        rows = self.context.rows()
        (_, _, raw), = rows[1]
        stored = json.loads(raw)['outbox']['routes']
        self.assertEqual(stored, [asdict(entry) for entry in self.outbox.routes])
        self.assertEqual(stored[0]['source_transaction'], stored[1]['source_transaction'])
        self.assertNotEqual(stored[0]['ordering_key'], stored[1]['ordering_key'])
        self.assertNotEqual(stored[0]['idempotency'], stored[1]['idempotency'])
        self.assertNotEqual(execution.message.identity, resource.message.identity)
        self.assertEqual(self.publish('execution', execution).state, 'recorded')
        executed = self.fixture.inbox_attempt('execution', execution, 'execution-delivery')
        received = self.fixture.inbox_attempt('resource', resource, 'resource-delivery')
        self.assertEqual(self.fixture.record_inbox('execution', executed).state, 'recorded')
        self.assertEqual(self.fixture.record_inbox('resource', received).state, 'unresolved')
        self.assertEqual(self.fixture.settle('execution', executed).state, 'settled')
        self.assertEqual(self.fixture.rows('resource', query='SELECT state FROM completion_slot'), [('outstanding',)])
        reopened = self.open_context(routes=self.routes[::-1])
        source = self.fixture.routes['resource'][1]['read']
        proof = self.read_admission('resource')
        self.assertEqual(reopened.outbox_history(source, proof, self.outbox.routes[1]).state, 'historical')
        self.assertEqual(self.publish('resource', resource).state, 'recorded')
        self.assertEqual(self.fixture.record_inbox('resource', received).state, 'recorded')
        self.assertEqual(self.fixture.settle('resource', received).state, 'settled')
        self.assertEqual(self.publish('execution', execution).state, 'historical')
        self.assertEqual(self.context.rows(), rows)

    def test_incomplete_or_changed_route_prevents_any_outbox_commit(self):
        first, second = self.admissions
        initial = self.context.rows()
        for proofs in ((first,), (first, first), (first, replace(second, state='unknown')),
                       (first, replace(second, entry=replace(second.entry, byte_length=1)))):
            with self.subTest(proofs=proofs):
                result = self.context.consume(outbox_admission=proofs)
                self.assertEqual(result.reason, 'workspace-context-outbox-admission')
                self.assertEqual(self.context.rows(), initial)
        self.context.alter('''CREATE TRIGGER corrupt_outbox AFTER INSERT ON context_merge
                              BEGIN UPDATE context_merge SET publication = X'7b7d'; END''')
        self.assertEqual(self.context.consume(outbox_admission=self.admissions).state, 'unresolved')
        self.assertEqual(self.context.rows(), initial)

    def test_route_profile_and_read_can_only_select_exact_bound_destination(self):
        first, second = self.routes
        for routes in ((first,), (first, first), (first, replace(second, authorization=replace(
                first.authorization, revision='other')))):
            with self.subTest(routes=routes), self.assertRaisesRegex(ValueError, 'workspace-context-outbox-'):
                outbox.completion_outbox(self.context.receipt, routes)
        self.assertEqual(self.context.consume(outbox_admission=self.admissions).state, 'committed')
        publication = self.fixture.publish_attempt('execution')
        proof = self.read_admission('execution')
        for unsupported in (proof.history, replace(proof, message_identity=self.read_admission('resource').message_identity)):
            with self.subTest(proof=unsupported):
                self.assertEqual(self.publish('execution', publication, admission=unsupported).reason,
                                 'workspace-context-outbox-read')
        # Both routes may use one publisher. Its approved Execution read must stay on that route.
        resource_entry = self.outbox.routes[1]
        rebound = replace(proof, message_identity=self.read_admission('resource').message_identity)
        self.assertEqual(self.context.store.outbox_history(proof.history.request, rebound, resource_entry).reason,
                         'workspace-context-outbox-read')
        write = self.fixture.authorization('execution', 'publication', publication)
        reused = replace(write, decision=replace(second.authorization, revision='other'))
        self.fixture.authorizations.add(reused)
        self.assertEqual(self.publish('execution', publication, authorization=reused).reason,
                         'workspace-publication-authority')
        self.assertEqual(self.publish('execution', publication, authorization=write).state, 'recorded')
        changed = replace(second, purpose='renew resource delivery')
        other = outbox.completion_outbox(self.context.receipt, (first, changed))
        self.assertEqual(other.routes[0], self.outbox.routes[0])
        self.assertNotEqual(other.message_identity(other.routes[0]), publication.message.identity)
        self.assertEqual(self.fixture.journal('execution').message, publication.message)
        changed_context = self.open_context(routes=(first, changed))
        self.assertEqual(changed_context.outbox_history(proof.history.request, proof, self.outbox.routes[0]).state,
                         'unresolved')
        with self.assertRaisesRegex(ValueError, 'workspace-delivery-store-binding'):
            self.fixture.journal('execution', context=changed_context)

    def test_recovery_of_one_journal_does_not_block_the_other_receiving_owner(self):
        self.assertEqual(self.context.consume(outbox_admission=self.admissions).state, 'committed')
        inbox = {}
        for name in ('execution', 'resource'):
            publication = self.fixture.publish_attempt(name, name + '-pub')
            self.assertEqual(self.publish(name, publication).state, 'recorded')
            inbox[name] = self.fixture.inbox_attempt(name, publication, name + '-delivery')
            self.assertEqual(self.fixture.record_inbox(name, inbox[name]).state, 'recorded')
        path = self.fixture.routes['resource'][0]
        offline = path.with_name('offline-resource.sqlite')
        path.rename(offline)
        self.assertEqual(self.fixture.settle('resource', inbox['resource']).state, 'unresolved')
        self.assertEqual(self.fixture.settle('execution', inbox['execution']).state, 'settled')
        self.assertEqual(self.fixture.rows('resource', query='SELECT state FROM completion_slot'), [('outstanding',)])
        offline.rename(path)
        self.assertEqual(self.fixture.settle('resource', inbox['resource']).state, 'settled')

    def test_single_route_historical_inbox_replay_preserves_prior_behavior(self):
        single = single_route_fixtures.ContextOutboxTests()
        self.addCleanup(single.doCleanups)
        name = 'execution'
        fixture, context, entry = single.prepare(name)
        self.assertEqual(context.consume(outbox_admission=outbox.OutboxAdmission(entry, 'authorized')).state, 'committed')
        publication = fixture.publish_attempt(name)
        self.assertEqual(fixture.record_publication(name, publication).state, 'recorded')
        inbox = fixture.inbox_attempt(name, publication)
        previous = replace(fixture.authorization(name, 'inbox', inbox), decision=entry.route.authorization)
        fixture.authorizations.add(previous)
        self.assertEqual(fixture.journal(name).record_inbox(inbox, previous).state, 'recorded')
        self.assertEqual(fixture.journal(name).record_inbox(inbox, previous).state, 'historical')

    def test_final_receipt_cold_read_survives_missing_context_and_delivery_file(self):
        name = 'execution'
        self.assertEqual(self.context.consume(outbox_admission=self.admissions).state, 'committed')
        publication = self.fixture.publish_attempt(name)
        self.assertEqual(self.publish(name, publication).state, 'recorded')
        received = self.fixture.inbox_attempt(name, publication)
        self.assertEqual(self.fixture.record_inbox(name, received).state, 'recorded')
        self.assertEqual(self.fixture.settle(name, received).state, 'settled')
        path, _, _, receiver = self.fixture.routes[name]
        request = receiver['history']
        admission = completion.SettlementHistoryAdmission(request, 'allowed')
        expected = self.fixture.receiver(name).history(request, admission)
        self.assertIsNotNone(expected)
        self.context.path.rename(self.context.path.with_name('offline-context.sqlite'))
        path.rename(path.with_name('offline-journal.sqlite'))
        self.assertEqual(self.fixture.receiver(name, delivery=None).history(request, admission), expected)
