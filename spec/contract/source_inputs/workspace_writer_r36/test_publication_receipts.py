from contextlib import closing
from dataclasses import replace
import hashlib
import json
import sqlite3
import unittest

from . import completion_delivery as delivery
from . import merge_admissions as merge
from . import test_completion_delivery as fixtures
from . import test_merge_admissions as refs


class PublicationReceiptTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CompletionDeliveryTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.path = self.fixture.fixture.context.path.with_name('mailbox.sqlite')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('''CREATE TABLE received (
                message TEXT NOT NULL, attempt TEXT NOT NULL, payload BLOB NOT NULL,
                attempt_digest TEXT NOT NULL, receipt TEXT NOT NULL, observed_at INTEGER NOT NULL,
                PRIMARY KEY (message, attempt)
            )''')
        self.observations = set()
        self.reads = set()

    def journal(self, name, **changes):
        checks = {
            'verify_acknowledgement': self.observations.__contains__,
            'verify_knowledge_read': self.reads.__contains__,
        }
        return self.fixture.journal(name, **(checks | changes))

    def receipt(self, publication, *, identity='publication-receipt', outcome='succeeded'):
        receipt = delivery.PublicationAcknowledgement(
            identity, publication,
            refs.ref('Transport Observation Authority', 'ProtectedPublicationAcknowledgement', identity), 16, outcome,
        )
        self.observations.add(receipt)
        return receipt

    def append(self, name, receipt):
        authorization = self.fixture.authorization(name, 'publication', receipt)
        return self.journal(name).record_acknowledgement(receipt, authorization)

    def knowledge_read(self, name, publication):
        _, options, _, _ = self.fixture.routes[name]
        query = delivery.PublicationKnowledgeRead(
            publication, options['read'].reader, 'read Workspace publication knowledge',
            refs.ref(merge.HANDLING, 'DataHandlingDecision', name + '-publication-history'),
            refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-publication-history'),
            'allowed',
        )
        self.reads.add(query)
        return query

    def knowledge(self, name, publication):
        return self.journal(name).publication_knowledge(self.knowledge_read(name, publication))

    def deliver_bytes(self, publication, payload):
        message = publication.message
        if len(payload) != message.byte_length or 'sha256:' + hashlib.sha256(payload).hexdigest() != message.payload_digest:
            raise ValueError('transport bytes do not match the selected message')
        with closing(sqlite3.connect(self.path)) as mailbox, mailbox:
            mailbox.execute('INSERT INTO received VALUES (?, ?, ?, ?, ?, ?)', (
                message.identity, publication.identity, payload, delivery.attempt_digest(publication),
                'receipt-' + publication.identity, 16,
            ))

    def read_mailbox_receipt(self, attempt):
        message = attempt.message
        with closing(sqlite3.connect(self.path.resolve().as_uri() + '?mode=ro', uri=True)) as mailbox:
            row = mailbox.execute('''SELECT payload, attempt_digest, receipt, observed_at
                FROM received WHERE message = ? AND attempt = ?''',
                                  (message.identity, attempt.identity)).fetchone()
        if row is None:
            return None
        payload, original_attempt, identity, observed_at = row
        if (len(payload) != message.byte_length or original_attempt != delivery.attempt_digest(attempt)
                or 'sha256:' + hashlib.sha256(payload).hexdigest() != message.payload_digest):
            return None
        return delivery.PublicationAcknowledgement(
            identity, attempt, refs.ref(
                'Transport Observation Authority', 'ProtectedPublicationAcknowledgement', 'observation-' + identity,
                digest=message.payload_digest,
            ), observed_at, 'succeeded',
        )

    def verify_mailbox(self, acknowledgement):
        return self.read_mailbox_receipt(acknowledgement.publication) == acknowledgement

    def test_lost_local_transport_response_recovers_exact_ack_without_settling(self):
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        source_rows = self.fixture.fixture.context.rows()
        for name in self.fixture.routes:
            with self.subTest(name=name):
                publishing = self.fixture.publish_attempt(name)
                self.assertEqual(self.fixture.record_publication(name, publishing).state, 'recorded')
                message = publishing.message
                payload = delivery.completion_payload(message.source, message.destination, message.admission)
                unverified = self.receipt(publishing)
                journal = self.journal(name, verify_acknowledgement=self.verify_mailbox)
                self.assertEqual(journal.record_acknowledgement(
                    unverified, self.fixture.authorization(name, 'publication', unverified),
                ).state, 'unresolved')
                with self.assertRaises(ValueError):
                    self.deliver_bytes(publishing, payload + b'x')
                self.deliver_bytes(publishing, payload)
                self.assertEqual(self.knowledge(name, publishing), delivery.PublicationKnowledge('unknown', ()))

                reopened = self.journal(name, verify_acknowledgement=self.verify_mailbox)
                receipt = self.read_mailbox_receipt(publishing)
                self.assertIsNotNone(receipt)
                for changed in (replace(receipt, identity='substitute'), replace(receipt, observed_at=17)):
                    self.assertEqual(reopened.record_acknowledgement(
                        changed, self.fixture.authorization(name, 'publication', changed),
                    ).reason, 'workspace-publication-acknowledgement-observation')
                authorization = self.fixture.authorization(name, 'publication', receipt)
                self.assertEqual(reopened.record_acknowledgement(receipt, authorization).state, 'recorded')
                self.assertEqual(reopened.record_acknowledgement(receipt, authorization).state, 'historical')
                self.assertEqual(self.knowledge(name, publishing),
                                 delivery.PublicationKnowledge('succeeded', (receipt.identity,)))
                self.assertEqual(self.fixture.settle(name).reason, 'workspace-completion-inbox')
                self.assertEqual(self.fixture.rows(name, query='SELECT state FROM completion_slot'), [('outstanding',)])
                inbox = self.fixture.inbox_attempt(name, publishing)
                self.assertEqual(self.fixture.record_inbox(name, inbox).state, 'recorded')
                self.assertEqual(self.fixture.settle(name, inbox).state, 'settled')
        self.assertEqual(self.fixture.fixture.context.rows(), source_rows)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM received').fetchone(), (2,))

    def test_acknowledgement_needs_original_attempt_route_and_authority(self):
        name = 'execution'
        publication = self.fixture.publish_attempt(name)
        receipt = self.receipt(publication)
        self.assertEqual(self.append(name, receipt).state, 'unresolved')
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        self.assertEqual(self.fixture.record_publication(name, publication).state, 'recorded')
        variants = (
            replace(receipt, observed_at=publication.started - 1),
            replace(receipt, publication=replace(publication, identity='another-attempt')),
            replace(receipt, publication=replace(publication, message=replace(publication.message, byte_length=1))),
        )
        for altered in variants:
            self.observations.add(altered)
            self.assertEqual(self.append(name, altered).state, 'unresolved')
        self.assertEqual(self.append('resource', receipt).state, 'unresolved')
        journal = self.journal(name)
        foreign = self.fixture.authorization(name, 'inbox', receipt)
        self.assertEqual(journal.record_acknowledgement(receipt, foreign).state, 'unresolved')
        self.assertEqual(journal.record_acknowledgement(receipt).state, 'unresolved')
        _, options, _, _ = self.fixture.routes[name]
        receipt_authorization = self.fixture.authorization(name, 'publication', receipt)
        for decision in (self.fixture.authorization(name, 'publication', publication).decision,
                         options['read'].authorization):
            reused = replace(receipt_authorization, decision=decision)
            self.fixture.authorizations.add(reused)
            self.assertEqual(journal.record_acknowledgement(receipt, reused).reason,
                             'workspace-publication-acknowledgement-authority')
        self.assertEqual(self.knowledge(name, publication), delivery.PublicationKnowledge('unknown', ()))
        self.assertEqual(self.append(name, receipt).state, 'recorded')

    def test_same_ack_identity_cannot_rewrite_outcome_and_conflicts_remain_visible(self):
        name = 'resource'
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        publication = self.fixture.publish_attempt(name)
        self.assertEqual(self.fixture.record_publication(name, publication).state, 'recorded')
        unknown = self.receipt(publication, identity='uncertain', outcome='unknown')
        success = self.receipt(publication, identity='accepted')
        failure = self.receipt(publication, identity='rejected', outcome='failed')
        self.assertEqual(self.append(name, unknown).state, 'recorded')
        self.assertEqual(self.knowledge(name, publication).outcome, 'unknown')
        self.assertEqual(self.append(name, success).state, 'recorded')
        self.assertEqual(self.knowledge(name, publication).outcome, 'succeeded')
        altered = replace(success, outcome='failed')
        self.observations.add(altered)
        authorization = self.fixture.authorization(name, 'publication', altered)
        changed_authorization = replace(authorization, decision=replace(authorization.decision, revision='r2'))
        self.fixture.authorizations.add(changed_authorization)
        self.assertEqual(self.journal(name).record_acknowledgement(altered, changed_authorization).state, 'blocked')
        self.assertEqual(self.knowledge(name, publication).outcome, 'succeeded')
        self.assertEqual(self.append(name, failure).state, 'recorded')
        self.assertEqual(self.knowledge(name, publication),
                         delivery.PublicationKnowledge('conflicting', ('accepted', 'rejected', 'uncertain')))
        next_publication = self.fixture.publish_attempt(name, 'second-attempt')
        self.assertEqual(self.fixture.record_publication(name, next_publication).state, 'recorded')
        self.assertEqual(self.knowledge(name, next_publication), delivery.PublicationKnowledge('unknown', ()))

    def test_read_requires_separate_authorization_and_not_dispatched_cannot_succeed(self):
        name = 'execution'
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        publication = self.fixture.publish_attempt(name, disposition='not_dispatched')
        self.assertEqual(self.fixture.record_publication(name, publication).state, 'recorded')
        self.assertEqual(self.append(name, self.receipt(publication)).state, 'unresolved')
        failed = self.receipt(publication, identity='failed-before-dispatch', outcome='failed')
        self.assertEqual(self.append(name, failed).state, 'recorded')
        query = self.knowledge_read(name, publication)
        journal = self.journal(name)
        for altered in (
            replace(query, state='denied'),
            replace(query, reader=replace(query.reader, revision='other')),
            replace(query, authorization=self.fixture.authorization(name, 'publication', publication).decision),
            replace(query, authorization=self.fixture.authorization(name, 'publication', failed).decision),
        ):
            self.reads.add(altered)
            self.assertIsNone(journal.publication_knowledge(altered))
        self.assertEqual(journal.publication_knowledge(query).outcome, 'failed')

    def test_acknowledgement_failure_leaves_original_attempt_and_recovers_after_reopen(self):
        name = 'execution'
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        publication = self.fixture.publish_attempt(name)
        self.assertEqual(self.fixture.record_publication(name, publication).state, 'recorded')
        receipt = self.receipt(publication)
        path = self.fixture.routes[name][0]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute("""CREATE TRIGGER fail_ack BEFORE INSERT ON delivery_attempt
                WHEN NEW.kind = 'acknowledgement' BEGIN SELECT RAISE(ABORT, 'local test fault'); END""")
            self.assertEqual(self.append(name, receipt).state, 'unresolved')
            self.assertEqual(self.knowledge(name, publication), delivery.PublicationKnowledge('unknown', ()))
            db.execute('DROP TRIGGER fail_ack')
        self.assertEqual(self.append(name, receipt).state, 'recorded')
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute("UPDATE delivery_attempt SET payload = x'01' WHERE kind = 'acknowledgement'")
        self.assertIsNone(self.knowledge(name, publication))

    def test_journal_selection_is_current_at_replay_and_read_return(self):
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        for name in self.fixture.routes:
            publication = self.fixture.publish_attempt(name)
            self.assertEqual(self.fixture.record_publication(name, publication).state, 'recorded')
            receipt = self.receipt(publication)
            self.assertEqual(self.append(name, receipt).state, 'recorded')
            query = self.knowledge_read(name, publication)
            identity = publication.message.identity
            selected = self.fixture.journal_bindings[identity]

            def revoke_selection(_):
                del self.fixture.journal_bindings[identity]
                return True

            with self.subTest(route=name):
                journal = self.journal(name, verify_acknowledgement=revoke_selection,
                                       verify_knowledge_read=revoke_selection)
                try:
                    replay = journal.record_acknowledgement(
                        receipt, self.fixture.authorization(name, 'publication', receipt),
                    )
                    self.assertEqual(replay.state, 'unresolved')
                finally:
                    self.fixture.journal_bindings[identity] = selected
                try:
                    self.assertIsNone(journal.publication_knowledge(query))
                finally:
                    self.fixture.journal_bindings[identity] = selected
                self.assertEqual(self.knowledge(name, publication),
                                 delivery.PublicationKnowledge('succeeded', (receipt.identity,)))

    def test_context_read_rotation_does_not_reauthorize_original_decision(self):
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        for name, (_, options, _, _) in self.fixture.routes.items():
            with self.subTest(route=name):
                publication = self.fixture.publish_attempt(name)
                self.assertEqual(self.fixture.record_publication(name, publication).state, 'recorded')
                source_read = options['read']
                next_read = replace(source_read, authorization=replace(source_read.authorization, revision='r2'))
                reopened = self.journal(name, read=next_read)
                query = self.knowledge_read(name, publication)
                receipt = self.receipt(publication)
                authorization = self.fixture.authorization(name, 'publication', receipt)
                for used in (source_read.authorization, next_read.authorization):
                    changed = replace(authorization, decision=used)
                    self.fixture.authorizations.add(changed)
                    self.assertEqual(reopened.record_acknowledgement(receipt, changed).reason,
                                     'workspace-publication-acknowledgement-authority')
                    changed_read = replace(query, authorization=used)
                    self.reads.add(changed_read)
                    self.assertIsNone(reopened.publication_knowledge(changed_read))
                self.assertEqual(reopened.record_acknowledgement(receipt, authorization).state, 'recorded')
                self.assertEqual(reopened.publication_knowledge(query).outcome, 'succeeded')

    def test_legacy_publication_without_original_read_provenance_remains_usable_for_inbox(self):
        name = 'execution'
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        publication = self.fixture.publish_attempt(name)
        self.assertEqual(self.fixture.record_publication(name, publication).state, 'recorded')
        path = self.fixture.routes[name][0]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            raw, = db.execute("SELECT payload FROM delivery_attempt WHERE kind = 'publication'").fetchone()
            body = json.loads(raw)
            del body['context_read']
            older = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
            db.execute("UPDATE delivery_attempt SET payload = ?, digest = ? WHERE kind = 'publication'",
                       (older, 'sha256:' + hashlib.sha256(older).hexdigest()))
        self.assertEqual(self.fixture.record_publication(name, publication).state, 'historical')
        self.assertIsNone(self.knowledge(name, publication))
        self.assertEqual(self.append(name, self.receipt(publication)).reason,
                         'workspace-publication-acknowledgement-authority')
        inbox = self.fixture.inbox_attempt(name, publication)
        self.assertEqual(self.fixture.record_inbox(name, inbox).state, 'recorded')
        self.assertEqual(self.fixture.settle(name, inbox).state, 'settled')

    def test_decisions_bound_to_other_journal_actions_cannot_be_reused(self):
        name = 'resource'
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')
        original = self.fixture.publish_attempt(name)
        later = self.fixture.publish_attempt(name, 'second-attempt')
        self.assertEqual(self.fixture.record_publication(name, original).state, 'recorded')
        self.assertEqual(self.fixture.record_publication(name, later).state, 'recorded')
        receipt = self.receipt(original)
        self.assertEqual(self.append(name, receipt).state, 'recorded')
        other = self.receipt(original, identity='another-confirmation')
        conflict = replace(receipt, outcome='failed')
        self.observations.add(conflict)
        journal = self.journal(name)
        query = self.knowledge_read(name, original)
        for used in (self.fixture.authorization(name, 'publication', later).decision,
                     self.fixture.authorization(name, 'publication', receipt).decision):
            for candidate in (other, conflict):
                authorization = replace(self.fixture.authorization(name, 'publication', candidate), decision=used)
                self.fixture.authorizations.add(authorization)
                self.assertEqual(journal.record_acknowledgement(candidate, authorization).reason,
                                 'workspace-publication-acknowledgement-authority')
            changed = replace(query, authorization=used)
            self.reads.add(changed)
            self.assertIsNone(journal.publication_knowledge(changed))
        self.assertEqual(journal.publication_knowledge(query),
                         delivery.PublicationKnowledge('succeeded', (receipt.identity,)))
