from contextlib import closing
from dataclasses import replace
import json
import sqlite3
import subprocess
import sys
import unittest

from . import completion_delivery as delivery
from . import delivery_observations as evidence
from . import merge_admissions as merge
from . import test_merge_admissions as refs
from . import test_outbox_destinations as fixtures


RECEIVER = '''
import hashlib
import json
import os
import sqlite3
import sys
import time

path, selected, lose_response = sys.argv[1:]
expected = json.loads(selected)
payload = sys.stdin.buffer.read(65537)
if (len(payload) > 65536 or len(payload) != expected['length']
        or 'sha256:' + hashlib.sha256(payload).hexdigest() != expected['digest']):
    raise SystemExit(3)
with sqlite3.connect(path) as db:
    db.execute('CREATE TABLE IF NOT EXISTS received (message TEXT, attempt TEXT, payload BLOB, '
               'transport_digest TEXT, observed_at INTEGER, receipt TEXT, outcome TEXT, '
               'PRIMARY KEY (message, attempt))')
    db.execute('INSERT INTO received VALUES (?, ?, ?, ?, ?, ?, ?)',
               (expected['message'], expected['attempt'], payload, expected['transport_digest'],
                time.monotonic_ns(), 'receipt-' + expected['attempt'], 'succeeded'))
db.close()
if lose_response == 'yes':
    os._exit(17)
print(expected['message'])
'''


class DeliveryObservationTests(unittest.TestCase):
    def setUp(self):
        self.case = fixtures.OutboxDestinationTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.cuts = {name: refs.ref(name + ' observation authority', 'SourceCut', name + '-cut')
                     for name in ('transport', 'acknowledgement', 'delivery')}
        self.path = self.case.context.path.with_name('process-mailbox.sqlite')
        self.reads = {}
        self.verifier = evidence.DeliveryObservationVerifier(
            transport_cut=self.cuts['transport'], acknowledgement_cut=self.cuts['acknowledgement'],
            delivery_cut=self.cuts['delivery'], read_observation=self.read_observation,
        )

    def read_observation(self, reference):
        name, publication, cut = self.reads[reference]
        row = self.received(publication)
        if row is None:
            return None
        payload, transport_digest, observed_at, receipt, outcome = row
        if transport_digest != evidence.observation_action_digest(publication):
            return None
        if name == 'acknowledgement':
            action = delivery.PublicationAcknowledgement(receipt, publication, reference, observed_at, outcome)
        elif name == 'delivery':
            consumer = next(options['consumer'] for _, options, _, _ in self.case.fixture.routes.values()
                            if options['destination'] == publication.message.destination)
            action = delivery.InboxAttempt('inbox-' + receipt, publication, consumer, reference, observed_at)
        else:
            action = publication
        subject, digest = self.observation_subject(cut, action, payload)
        return evidence.ProtectedObservation(merge.Source(subject, cut), digest, payload)

    def received(self, publication):
        with closing(sqlite3.connect(self.path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
            return db.execute('''SELECT payload, transport_digest, observed_at, receipt, outcome FROM received
                                 WHERE message = ? AND attempt = ?''',
                              (publication.message.identity, publication.identity)).fetchone()

    def observation_subject(self, cut, action, payload):
        kind = evidence.KINDS[type(action)]
        digest = evidence.observation_action_digest(action)
        reference = refs.ref(cut.issuer, kind, action.identity,
                             digest=evidence.observation_digest(cut, digest, payload))
        return reference, digest

    def observation(self, name, action, payload):
        cut = self.cuts[name]
        reference, _ = self.observation_subject(cut, action, payload)
        publication = action if type(action) is delivery.PublicationAttempt else action.publication
        self.reads[reference] = (name, publication, cut)
        return replace(action, observation=reference)

    def payload(self, message):
        return delivery.completion_payload(message.source, message.destination, message.admission)

    def transmit(self, publication, payload, *, lose_response=False):
        selected = {'message': publication.message.identity, 'attempt': publication.identity,
                    'digest': publication.message.payload_digest, 'length': publication.message.byte_length,
                    'transport_digest': evidence.observation_action_digest(publication)}
        return subprocess.run(
            [sys.executable, '-I', '-S', '-B', '-c', RECEIVER, str(self.path), json.dumps(selected),
             'yes' if lose_response else 'no'],
            input=payload, capture_output=True, timeout=5,
        )

    def record(self, name, journal, publication):
        fixture = self.case.fixture
        return journal.record_publication(publication, self.case.read_admission(name),
                                          fixture.authorization(name, 'publication', publication))

    def publication(self, name):
        attempt = self.case.fixture.publish_attempt(name, name + '-publish')
        payload = self.payload(attempt.message)
        return self.observation('transport', attempt, payload), payload

    def test_process_receives_exact_bytes_and_both_owners_recover(self):
        fixture = self.case.fixture
        self.assertEqual(self.case.context.consume(outbox_admission=self.case.admissions).state, 'committed')
        for name in ('execution', 'resource'):
            with self.subTest(name=name):
                publication, payload = self.publication(name)
                journal = fixture.journal(name, verify_transport=self.verifier.verify,
                                          verify_acknowledgement=self.verifier.verify,
                                          verify_delivery=self.verifier.verify)
                self.assertEqual(self.record(name, journal, publication).state, 'unresolved')
                route = fixture.routes[name][1]
                self.assertEqual(self.case.context.store.outbox_history(
                    route['read'], self.case.read_admission(name), route['outbox_entry'],
                ).state, 'historical')
                run = self.transmit(publication, payload, lose_response=name == 'execution')
                if name == 'execution':
                    self.assertEqual((run.returncode, run.stdout), (17, b''), run.stderr)
                else:
                    self.assertEqual((run.returncode, run.stdout.strip()), (0, publication.message.identity.encode()),
                                     run.stderr)
                self.assertEqual(self.record(name, journal, publication).state, 'recorded')
                query = delivery.PublicationKnowledgeRead(
                    publication, fixture.routes[name][1]['read'].reader, 'read Workspace publication knowledge',
                    refs.ref(merge.HANDLING, 'DataHandlingDecision', name + '-knowledge'),
                    refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-knowledge'), 'allowed',
                )
                reopened = fixture.journal(name, verify_acknowledgement=self.verifier.verify,
                                           verify_knowledge_read=lambda value: value == query,
                                           verify_delivery=self.verifier.verify)
                self.assertEqual(reopened.publication_knowledge(query).outcome, 'unknown')
                received, _, observed_at, receipt_id, outcome = self.received(publication)
                self.assertEqual(received, payload)
                self.assertEqual(outcome, 'succeeded')
                receipt = self.observation('acknowledgement', delivery.PublicationAcknowledgement(
                    receipt_id, publication, publication.observation, observed_at, outcome,
                ), received)
                origin = receipt.observation
                alias = replace(origin, revision='different-revision')
                self.reads[alias] = self.reads[origin]
                substituted = replace(receipt, observation=alias)
                self.assertEqual(reopened.record_acknowledgement(
                    substituted, fixture.authorization(name, 'publication', substituted),
                ).reason, 'workspace-publication-acknowledgement-observation')
                for changed in (replace(receipt, observed_at=observed_at + 1), replace(receipt, outcome='failed')):
                    changed = self.observation('acknowledgement', changed, received)
                    self.assertEqual(reopened.record_acknowledgement(
                        changed, fixture.authorization(name, 'publication', changed),
                    ).reason, 'workspace-publication-acknowledgement-observation')
                write = fixture.authorization(name, 'publication', receipt)
                self.assertEqual(reopened.record_acknowledgement(receipt, write).state, 'recorded')
                self.assertEqual(reopened.record_acknowledgement(receipt, write).state, 'historical')
                self.assertEqual(reopened.publication_knowledge(query).outcome, 'succeeded')
                self.assertEqual(fixture.settle(name).reason, 'workspace-completion-inbox')
                inbox = delivery.InboxAttempt('inbox-' + receipt_id, publication, route['consumer'],
                                              publication.observation, observed_at)
                inbox = self.observation('delivery', inbox, received)
                reissued = self.observation('delivery', replace(inbox, observed_at=observed_at + 1), received)
                self.assertEqual(reopened.record_inbox(reissued, fixture.authorization(name, 'inbox', reissued)).reason,
                                 'workspace-inbox-observation')
                self.assertEqual(reopened.record_inbox(inbox, fixture.authorization(name, 'inbox', inbox)).state,
                                 'recorded')
                self.assertEqual(fixture.settle(name, inbox).state, 'settled')
        with closing(sqlite3.connect(self.path)) as db:
            stored = db.execute('SELECT payload FROM received').fetchall()
        for name in fixture.routes:
            self.assertIn((self.payload(fixture.journal(name).message),), stored)
        self.assertEqual(len(stored), 2)

    def test_uncorrelated_or_altered_observation_is_rejected(self):
        publication, payload = self.publication('execution')
        self.assertEqual(self.transmit(publication, payload[:-1] + b'?').returncode, 3)
        self.assertFalse(self.path.exists())
        good = self.transmit(publication, payload)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertTrue(self.verifier.verify(publication))
        foreign, _ = self.publication('resource')
        for altered in (replace(publication, identity='other-attempt'), replace(publication, ended=19),
                        replace(foreign, observation=publication.observation)):
            with self.subTest(altered=altered):
                self.assertFalse(self.verifier.verify(altered))
        rebuilt = self.observation('transport', replace(publication, ended=19), payload)
        self.assertFalse(self.verifier.verify(rebuilt))
        name, attempt, cut = self.reads[publication.observation]
        self.reads[publication.observation] = name, attempt, replace(cut, revision='stale')
        self.assertFalse(self.verifier.verify(publication))
        self.reads[publication.observation] = name, attempt, cut
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('UPDATE received SET payload = ?', (payload[:-1] + b'?',))
        self.assertFalse(self.verifier.verify(publication))

    def test_observation_reader_cannot_return_untyped_references(self):
        publication, payload = self.publication('execution')
        self.assertEqual(self.transmit(publication, payload).returncode, 0)
        good = self.read_observation(publication.observation)

        class AlwaysEqual:
            def __eq__(self, other):
                return True

        for field in ('subject', 'cut'):
            with self.subTest(field=field):
                malformed = replace(good, source=replace(good.source, **{field: AlwaysEqual()}))
                verifier = evidence.DeliveryObservationVerifier(
                    transport_cut=self.cuts['transport'], acknowledgement_cut=self.cuts['acknowledgement'],
                    delivery_cut=self.cuts['delivery'], read_observation=lambda ref: malformed,
                )
                self.assertFalse(verifier.verify(publication))
