from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import hashlib
import json
import sqlite3
from threading import Barrier
import unittest
from unittest.mock import patch

from . import completion_delivery as delivery
from . import completion_store as completion
from . import merge_admissions as merge
from .context_merge_store import _sqlite_transaction
from .delivery_checkpoint import DeliveryCheckpointStore
from . import test_completion_delivery as fixtures


class DeliveryCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CompletionDeliveryTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.checkpoint_path = self.fixture.fixture.context.path.with_name('authority-checkpoints.sqlite')
        self.checkpoints = DeliveryCheckpointStore(self.checkpoint_path, create=True)
        for name, (path, options, destination, receiver) in self.fixture.routes.copy().items():
            path = path.with_name(name + '-checkpointed-delivery.sqlite')
            options = {**options, 'checkpoint_store': self.checkpoints, 'journal_identity': None}
            journal = delivery.CompletionDeliveryStore(path, **options, create=True)
            options['journal_identity'] = journal.journal_identity
            self.fixture.journal_bindings[journal.message.identity] = (path.resolve().as_uri(), journal.journal_identity)
            destination = destination.with_name(name + '-checkpointed-receiver.sqlite')
            receiver = {**receiver, 'delivery': journal.inbox_reader()}
            selection = receiver['selection']
            completion.CompletionStore(
                destination, **receiver, create=True,
                original=completion.OutstandingObligation(selection.obligation, selection.admission),
            )
            self.fixture.routes[name] = path, options, destination, receiver
        self.assertEqual(self.fixture.fixture.context.consume().state, 'committed')

    def copy_database(self, source, target):
        with closing(sqlite3.connect(source)) as origin, closing(sqlite3.connect(target)) as copy:
            origin.backup(copy)

    def record_publication(self, name, publication, journal):
        read = self.fixture.routes[name][1]['read']
        return journal.record_publication(
            publication, merge.HistoryAdmission(read, 'allowed'),
            self.fixture.authorization(name, 'publication', publication),
        )

    def checkpoint_revision(self, message):
        with closing(sqlite3.connect(self.checkpoint_path)) as db:
            return db.execute('SELECT revision FROM delivery_checkpoint WHERE message = ?',
                              (message.identity,)).fetchone()[0]

    def test_same_identity_old_backup_cannot_reset_possible_dispatch(self):
        name = 'execution'
        path, _, _, receiver = self.fixture.routes[name]
        old = path.with_name('original-empty-backup.sqlite')
        latest = path.with_name('exact-current-backup.sqlite')
        journal = self.fixture.journal(name)
        self.copy_database(path, old)
        publication = self.fixture.publish_attempt(name)
        self.assertEqual(self.record_publication(name, publication, journal).state, 'recorded')
        retry = self.fixture.publish_attempt(name, 'retry')
        self.assertEqual(self.record_publication(name, retry, journal).reason, 'workspace-publication-unsafe-retry')
        inbox = self.fixture.inbox_attempt(name, publication)
        self.assertEqual(self.fixture.record_inbox(name, inbox).state, 'recorded')
        self.assertEqual(self.fixture.settle(name, inbox).state, 'settled')
        self.copy_database(path, latest)
        self.assertEqual(self.checkpoint_revision(publication.message), 2)
        reader = journal.inbox_reader()
        self.assertIsNotNone(reader.inbox_digest(inbox))
        self.copy_database(old, path)
        self.assertEqual(self.record_publication(name, retry, journal).state, 'unresolved')
        self.assertIsNone(reader.inbox_digest(inbox))
        with self.assertRaisesRegex(ValueError, 'workspace-checkpoint-mismatch'):
            self.fixture.journal(name)
        with self.assertRaisesRegex(ValueError, 'workspace-delivery-store-binding'):
            self.fixture.journal(name, checkpoint_store=None)
        history = receiver['history']
        authorization = completion.SettlementHistoryAdmission(history, 'allowed')
        self.assertIsNotNone(self.fixture.receiver(name, delivery=None).history(history, authorization))
        self.assertEqual(self.checkpoint_revision(publication.message), 2)
        self.copy_database(latest, path)
        checkpoint = DeliveryCheckpointStore(self.checkpoint_path, identity=self.checkpoints.binding[1])
        recovered = self.fixture.journal(name, checkpoint_store=checkpoint)
        self.assertEqual(self.record_publication(name, publication, recovered).state, 'historical')
        self.assertEqual(self.record_publication(name, retry, recovered).reason, 'workspace-publication-unsafe-retry')
        self.assertEqual(self.checkpoint_revision(publication.message), 2)

    def test_intact_count_with_changed_record_does_not_match_checkpoint(self):
        name = 'execution'
        path = self.fixture.routes[name][0]
        journal = self.fixture.journal(name)
        publication = self.fixture.publish_attempt(name)
        self.assertEqual(self.record_publication(name, publication, journal).state, 'recorded')
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            record = json.loads(db.execute('SELECT payload FROM delivery_attempt').fetchone()[0])
            record['attempt']['disposition'] = 'not_dispatched'
            raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
            digest = 'sha256:' + hashlib.sha256(raw).hexdigest()
            db.execute('UPDATE delivery_attempt SET payload = ?, digest = ?', (raw, digest))
        retry = self.fixture.publish_attempt(name, 'retry')
        self.assertEqual(self.record_publication(name, retry, journal).state, 'unresolved')
        self.assertEqual(self.checkpoint_revision(publication.message), 1)

    def test_missing_checkpoint_cannot_be_replaced_by_a_new_store(self):
        name = 'execution'
        publication = self.fixture.publish_attempt(name)
        journal = self.fixture.journal(name)
        self.assertEqual(self.record_publication(name, publication, journal).state, 'recorded')
        prior = self.checkpoint_path.with_name('original-checkpoints.sqlite')
        self.checkpoint_path.rename(prior)
        self.assertEqual(self.record_publication(name, publication, journal).state, 'unresolved')
        replacement = DeliveryCheckpointStore(self.checkpoint_path, create=True)
        with self.assertRaisesRegex(ValueError, 'workspace-delivery-store-binding'):
            self.fixture.journal(name, checkpoint_store=replacement)
        with self.assertRaisesRegex(ValueError, 'workspace-checkpoint-store-binding'):
            DeliveryCheckpointStore(self.checkpoint_path, identity=self.checkpoints.binding[1])
        prior.replace(self.checkpoint_path)
        self.assertEqual(self.record_publication(name, publication, journal).state, 'historical')

    def test_replays_recheck_checkpoint_after_observation_verification(self):
        name = 'execution'
        journal = self.fixture.journal(name)
        publication = self.fixture.publish_attempt(name)
        inbox = self.fixture.inbox_attempt(name, publication)
        inbox_authorization = self.fixture.authorization(name, 'inbox', inbox)
        self.assertEqual(self.record_publication(name, publication, journal).state, 'recorded')
        self.assertEqual(journal.record_inbox(inbox, inbox_authorization).state, 'recorded')
        offline = self.checkpoint_path.with_name('offline-checkpoints.sqlite')

        def lose_checkpoint(attempt):
            self.checkpoint_path.rename(offline)
            return True

        for verifier, record in (
            ('_verify_transport', lambda: self.record_publication(name, publication, journal)),
            ('_verify_delivery', lambda: journal.record_inbox(inbox, inbox_authorization)),
        ):
            with self.subTest(verifier=verifier):
                self.assertEqual(record().state, 'historical')
                try:
                    with patch.object(journal, verifier, side_effect=lose_checkpoint) as verify:
                        self.assertEqual(record().state, 'unresolved')
                        verify.assert_called_once()
                finally:
                    if offline.exists():
                        offline.replace(self.checkpoint_path)

    def test_append_rolls_back_when_an_existing_record_changes(self):
        name = 'execution'
        journal = self.fixture.journal(name)
        publication = self.fixture.publish_attempt(name)
        self.assertEqual(self.record_publication(name, publication, journal).state, 'recorded')
        path = self.fixture.routes[name][0]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            original, = db.execute('SELECT payload, digest FROM delivery_attempt').fetchall()
            record = json.loads(original[0])
            record['attempt']['disposition'] = 'not_dispatched'
            raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
            digest = 'sha256:' + hashlib.sha256(raw).hexdigest()
            db.execute(f'''CREATE TRIGGER rewrite_predecessor AFTER INSERT ON delivery_attempt
                WHEN NEW.kind = 'inbox'
                BEGIN UPDATE delivery_attempt SET payload = X'{raw.hex()}', digest = '{digest}'
                    WHERE kind = 'publication'; END''')
            inbox = self.fixture.inbox_attempt(name, publication)
            self.assertEqual(self.fixture.record_inbox(name, inbox).state, 'unresolved')
            self.assertEqual(db.execute('SELECT payload, digest FROM delivery_attempt').fetchall(), [original])
        self.assertEqual(self.checkpoint_revision(publication.message), 1)
        retry = self.fixture.publish_attempt(name, 'retry')
        self.assertEqual(self.record_publication(name, retry, journal).reason, 'workspace-publication-unsafe-retry')

    def test_checkpoint_failure_rolls_back_the_journal_append(self):
        name = 'resource'
        publication = self.fixture.publish_attempt(name)
        journal = self.fixture.journal(name)
        path = self.fixture.routes[name][0]
        with closing(sqlite3.connect(self.checkpoint_path, isolation_level=None)) as authority:
            authority.execute('''CREATE TRIGGER fail_checkpoint BEFORE UPDATE ON delivery_checkpoint
                BEGIN SELECT RAISE(ABORT, 'fixture fault'); END''')
            self.assertEqual(self.record_publication(name, publication, journal).state, 'unresolved')
            self.assertEqual(self.checkpoint_revision(publication.message), 0)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM delivery_attempt').fetchone(), (0,))
            authority.execute('DROP TRIGGER fail_checkpoint')
        self.assertEqual(self.record_publication(name, publication, journal).state, 'recorded')
        self.assertEqual(self.checkpoint_revision(publication.message), 1)

    def test_journal_commit_failure_after_checkpoint_advance_stops_both_replay_and_new_append(self):
        name = 'resource'
        path = self.fixture.routes[name][0]
        publication = self.fixture.publish_attempt(name)
        journal = self.fixture.journal(name)

        @contextmanager
        def no_wait(uri, *, write=False, create=False):
            with _sqlite_transaction(uri, write=write, create=create) as db:
                db.execute('PRAGMA busy_timeout = 0')
                yield db

        with closing(sqlite3.connect(path, isolation_level=None)) as reader:
            reader.execute('BEGIN')
            reader.execute('SELECT count(*) FROM delivery_attempt').fetchone()
            with patch.object(delivery, '_sqlite_transaction', no_wait):
                self.assertEqual(self.record_publication(name, publication, journal).state, 'unresolved')
            reader.execute('ROLLBACK')
        self.assertEqual(self.checkpoint_revision(publication.message), 1)
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM delivery_attempt').fetchone(), (0,))
        self.assertEqual(self.record_publication(name, publication, journal).state, 'unresolved')
        other = self.fixture.publish_attempt(name, 'other')
        self.assertEqual(self.record_publication(name, other, journal).state, 'unresolved')

    def test_competing_publication_writers_advance_one_checkpoint_at_a_time(self):
        name = 'resource'
        publication = self.fixture.publish_attempt(name)
        writers = [self.fixture.journal(name), self.fixture.journal(name)]
        ready = Barrier(2, timeout=5)

        def write(journal):
            ready.wait()
            return self.record_publication(name, publication, journal).state

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(write, writers), ['recorded', 'historical'])
        self.assertEqual(self.checkpoint_revision(publication.message), 1)
