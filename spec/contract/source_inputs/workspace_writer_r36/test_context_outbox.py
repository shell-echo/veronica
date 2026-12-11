from dataclasses import asdict, replace
import hashlib
import json
import unittest

from . import completion_delivery as delivery
from . import completion_store as completion
from . import context_outbox as outbox
from . import merge_admissions as merge
from . import test_completion_delivery as fixtures
from . import test_merge_admissions as refs


class ContextOutboxTests(unittest.TestCase):
    def prepare(self, name, *, merge_authorization_changes=None):
        fixture = fixtures.CompletionDeliveryTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        context = fixture.fixture.context
        path, options, destination, receiver = fixture.routes[name]
        authorization = refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-emit')
        if merge_authorization_changes is not None:
            authorization = replace(context.authority.fixture.decision.source.subject, **merge_authorization_changes)
        route = outbox.OutboxRoute(
            options['destination'], 'converge Workspace completion',
            authorization,
            refs.ref(merge.HANDLING, 'DataHandlingDecision', name + '-emit'),
        )
        entry = outbox.outbox_entry(context.receipt, route)
        context.path = context.path.with_name('outbox-context.sqlite')
        context.store = context.open_store(create=True, require_local_fence=True, outbox_route=route)
        self.assertEqual(context.install(context.store).state, 'installed')
        path = path.with_name(name + '-outbox-journal.sqlite')
        options = {**options, 'context': context.store, 'outbox_entry': entry, 'journal_identity': None}
        journal = delivery.CompletionDeliveryStore(path, **options, create=True)
        options['journal_identity'] = journal.journal_identity
        fixture.journal_bindings[journal.message.identity] = (path.resolve().as_uri(), journal.journal_identity)
        destination = destination.with_name(name + '-outbox-receiver.sqlite')
        receiver = {**receiver, 'context': context.store, 'delivery': journal.inbox_reader()}
        selection = receiver['selection']
        completion.CompletionStore(destination, **receiver, create=True,
                                   original=completion.OutstandingObligation(selection.obligation, selection.admission))
        fixture.routes[name] = path, options, destination, receiver
        return fixture, context, entry

    def test_exact_outbox_is_committed_and_consumed_by_each_selected_route(self):
        for name in ('execution', 'resource'):
            with self.subTest(name=name):
                fixture, context, entry = self.prepare(name)
                publication = fixture.publish_attempt(name)
                self.assertEqual(fixture.record_publication(name, publication).state, 'unresolved')
                self.assertEqual(context.consume(outbox_admission=outbox.OutboxAdmission(entry, 'authorized')).state,
                                 'committed')
                slot, commits = context.rows()
                self.assertEqual(slot[1], 'consumed')
                (_, raw_receipt, raw_publication), = commits
                record = json.loads(raw_publication)['outbox']
                self.assertEqual(record, asdict(entry))
                self.assertEqual(record['source'], json.loads(raw_receipt)['source'])
                expected_payload = {'kind': 'workspace-merge-completed', 'source': record['source'],
                                    'destination': record['route']['destination'], 'admission': record['admission']}
                raw = json.dumps(expected_payload, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()
                self.assertEqual(record['payload_digest'], 'sha256:' + hashlib.sha256(raw).hexdigest())
                self.assertEqual(record['byte_length'], len(raw))
                self.assertEqual(record['admission'], json.loads(raw_receipt)['outcome'][
                    'work' if name == 'execution' else 'lease_use'])
                self.assertEqual(publication.message.identity, entry.identity)
                self.assertEqual(fixture.record_publication(name, publication).state, 'recorded')
                inbox = fixture.inbox_attempt(name, publication)
                self.assertEqual(fixture.settle(name, inbox).reason, 'workspace-completion-inbox')
                self.assertEqual(fixture.record_inbox(name, inbox).state, 'recorded')
                self.assertEqual(fixture.settle(name, inbox).state, 'settled')
                self.assertEqual(fixture.record_publication(name, publication).state, 'historical')
                self.assertEqual(context.rows(), (slot, commits))
                history = fixture.routes[name][3]['history']
                admission = completion.SettlementHistoryAdmission(history, 'allowed')
                expected = fixture.receiver(name).history(history, admission)
                self.assertIsNotNone(expected)
                offline = context.path.with_name('offline.sqlite')
                context.path.rename(offline)
                self.assertEqual(fixture.receiver(name, delivery=None).history(history, admission), expected)

    def test_inexact_admission_cannot_write_outbox_or_advance_workspace(self):
        _, context, entry = self.prepare('execution')
        initial = context.rows()
        for admission in (None, outbox.OutboxAdmission(entry, 'unknown'),
                          outbox.OutboxAdmission(replace(entry, idempotency='wrong'), 'authorized'),
                          outbox.OutboxAdmission(replace(entry, route=replace(entry.route, purpose='another purpose')),
                                                 'authorized')):
            with self.subTest(admission=admission):
                result = context.consume(outbox_admission=admission)
                self.assertEqual(result.reason, 'workspace-context-outbox-admission')
                self.assertEqual(context.rows(), initial)

    def test_transaction_rejects_an_outbox_deleted_during_commit(self):
        fixture, context, entry = self.prepare('execution')
        initial = context.rows()
        context.alter('''CREATE TRIGGER omit_outbox AFTER INSERT ON context_merge
                         BEGIN UPDATE context_merge SET publication = X'7b7d'; END''')
        admission = outbox.OutboxAdmission(entry, 'authorized')
        self.assertEqual(context.consume(outbox_admission=admission).state, 'unresolved')
        self.assertEqual(context.rows(), initial)
        self.assertEqual(fixture.record_publication('execution', fixture.publish_attempt('execution')).state,
                         'unresolved')
        context.alter('DROP TRIGGER omit_outbox')
        self.assertEqual(context.consume(outbox_admission=admission).state, 'committed')

    def test_route_reconstruction_and_old_profiles_cannot_bypass_source_binding(self):
        fixture, context, entry = self.prepare('execution')
        with self.assertRaisesRegex(ValueError, 'workspace-delivery-outbox-selection'):
            fixture.journal('execution', outbox_entry=None)
        read = fixture.routes['execution'][1]['read']
        other_merge = replace(read.merge, idempotency='other-original-command')
        with self.assertRaisesRegex(ValueError, 'workspace-delivery-outbox-message'):
            fixture.journal('execution', read=replace(read, merge=other_merge))
        changes = {
            'source_transaction': 'different-transaction', 'ordering_key': 'different-stream',
            'payload_digest': 'sha256:' + '0' * 64, 'byte_length': entry.byte_length + 1,
            'route': replace(entry.route, destination=fixture.routes['resource'][1]['destination']),
        }
        for name, value in changes.items():
            with self.subTest(field=name), self.assertRaisesRegex(ValueError, 'workspace-delivery-outbox-selection'):
                fixture.journal('execution', outbox_entry=replace(entry, **{name: value}))
        self.assertEqual(context.consume(outbox_admission=outbox.OutboxAdmission(entry, 'authorized')).state,
                         'committed')
        legacy = context.open_store(require_local_fence=True)
        self.assertEqual(legacy.history(context.request, context.history_admission).state, 'unresolved')
        self.assertEqual(fixture.settle('execution', delivery=None).reason, 'workspace-completion-inbox')
        with self.assertRaisesRegex(ValueError, 'workspace-completion-delivery-route'):
            fixture.receiver('execution', delivery=fixture.routes['resource'][3]['delivery'])

    def test_new_profile_requires_inbox_while_legacy_cold_receipt_remains_readable(self):
        fixture, context, _ = self.prepare('execution')
        legacy = fixture.fixture
        self.assertEqual(context.consume(legacy.source).state, 'committed')
        self.assertEqual(legacy.apply('execution').state, 'settled')
        path, selection, request = legacy.routes['execution']
        admission = completion.SettlementHistoryAdmission(request, 'allowed')
        with self.assertRaisesRegex(ValueError, 'workspace-completion-selection'):
            completion.CompletionStore(path.with_name('no-inbox.sqlite'), context=context.store,
                                       selection=selection, history=request, create=True,
                                       original=completion.OutstandingObligation(selection.obligation, selection.admission))
        self.assertIsNone(legacy.open_store('execution', context=context.store).history(request, admission))
        original = legacy.read('execution')
        self.assertIsNotNone(original)
        self.assertIsNone(original.inbox_attempt)

    def test_publication_requires_an_independent_exact_context_read(self):
        fixture, context, entry = self.prepare('execution')
        self.assertEqual(context.consume(outbox_admission=outbox.OutboxAdmission(entry, 'authorized')).state,
                         'committed')
        read = fixture.routes['execution'][1]['read']
        for changes in ({'authorization': entry.route.authorization}, {'handling': entry.route.handling}):
            changed = replace(read, **changes)
            self.assertEqual(context.store.outbox_history(changed, merge.HistoryAdmission(changed, 'allowed'), entry).state,
                             'unresolved')
        self.assertEqual(context.store.outbox_history(read, merge.HistoryAdmission(read, 'denied'), entry).state,
                         'unresolved')
        self.assertEqual(context.store.outbox_history(read, merge.HistoryAdmission(read, 'allowed'), entry).state,
                         'historical')

        publication = fixture.publish_attempt('execution')
        write = fixture.authorization('execution', 'publication', publication)
        journal = fixture.journal('execution')
        for decision in (read.authorization, entry.route.authorization,
                         replace(entry.route.authorization, revision='changed-revision')):
            with self.subTest(decision=decision):
                reused = replace(write, decision=decision)
                fixture.authorizations.add(reused)
                denied = journal.record_publication(publication, merge.HistoryAdmission(read, 'allowed'), reused)
                self.assertEqual(denied.reason, 'workspace-publication-authority')
        self.assertEqual(journal.record_publication(publication, merge.HistoryAdmission(read, 'allowed'), write).state,
                         'recorded')

    def test_outbox_emission_cannot_reuse_merge_authorization(self):
        for changes in ({}, {'revision': 'changed-revision'}, {'digest': 'sha256:' + 'f' * 64}):
            with self.subTest(changes=changes):
                _, context, entry = self.prepare('execution', merge_authorization_changes=changes)
                initial = context.rows()
                result = context.consume(outbox_admission=outbox.OutboxAdmission(entry, 'authorized'))
                self.assertEqual(result.reason, 'workspace-context-outbox-admission')
                self.assertEqual(context.rows(), initial)

    def test_acknowledgement_and_knowledge_use_separate_decisions_from_outbox_emission(self):
        name = 'execution'
        fixture, context, entry = self.prepare(name)
        self.assertEqual(context.consume(outbox_admission=outbox.OutboxAdmission(entry, 'authorized')).state,
                         'committed')
        publication = fixture.publish_attempt(name)
        self.assertEqual(fixture.record_publication(name, publication).state, 'recorded')
        receipt = delivery.PublicationAcknowledgement(
            'ack', publication, refs.ref('Transport Observation Authority', 'ProtectedPublicationAcknowledgement', 'ack'),
            16, 'succeeded',
        )
        journal = fixture.journal(name, verify_acknowledgement=lambda value: value == receipt,
                                  verify_knowledge_read=lambda value: True)
        write = fixture.authorization(name, 'publication', receipt)
        for decision in (entry.route.authorization, replace(entry.route.authorization, revision='changed-revision'),
                         replace(entry.route.authorization, digest='sha256:' + 'f' * 64)):
            with self.subTest(decision=decision):
                reused = replace(write, decision=decision)
                fixture.authorizations.add(reused)
                self.assertEqual(journal.record_acknowledgement(receipt, reused).reason,
                                 'workspace-publication-acknowledgement-authority')
        self.assertEqual(journal.record_acknowledgement(receipt, write).state, 'recorded')
        query = delivery.PublicationKnowledgeRead(
            publication, fixture.routes[name][1]['read'].reader, 'read Workspace publication knowledge',
            refs.ref(merge.HANDLING, 'DataHandlingDecision', 'read-ack'), entry.route.authorization, 'allowed',
        )
        self.assertIsNone(journal.publication_knowledge(query))
        updated = replace(query, authorization=replace(query.authorization, revision='changed-revision'))
        self.assertIsNone(journal.publication_knowledge(updated))
        decision = refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'read-ack')
        self.assertEqual(journal.publication_knowledge(replace(query, authorization=decision)).outcome, 'succeeded')

    def test_outbox_store_blocks_direct_publication_history_and_reused_settlement_auth(self):
        fixture, context, entry = self.prepare('execution')
        self.assertEqual(context.consume(outbox_admission=outbox.OutboxAdmission(entry, 'authorized')).state,
                         'committed')
        options = fixture.routes['execution'][1]
        pub_read = options['read']
        direct = context.store.history(pub_read, merge.HistoryAdmission(pub_read, 'allowed'))
        self.assertEqual((direct.state, direct.reason), ('unresolved', 'workspace-context-outbox-read'))

        reused_ctx_read = replace(context.request, authorization=entry.route.authorization)
        reused = context.store.history(reused_ctx_read, merge.HistoryAdmission(reused_ctx_read, 'allowed'))
        self.assertEqual((reused.state, reused.reason), ('unresolved', 'workspace-context-outbox-read'))

        _, _, destination, receiver = fixture.routes['execution']
        reused_selection = replace(receiver['selection'], authorization=entry.route.authorization)
        reused_receiver = completion.CompletionStore(
            destination, **{**receiver, 'selection': reused_selection,
                            'history': replace(receiver['history'], selection=reused_selection)},
        )
        admission = merge.HistoryAdmission(reused_selection.context_read, 'allowed')
        auth = completion.SettlementAuthorization(reused_selection, 'authorized')
        settled = reused_receiver.settle(admission, auth, inbox_attempt=None)
        self.assertEqual((settled.state, settled.reason), ('unresolved', 'workspace-completion-authorization'))
