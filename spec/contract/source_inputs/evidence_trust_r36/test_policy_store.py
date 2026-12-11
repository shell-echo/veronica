from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from .model import TrustPolicy
from .policy_store import Change, PolicyStore
from .test_model import ref


class PolicyLifecycle(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory(prefix='veronica-r36-trust-store-')
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'policy.sqlite'
        self.authority = ref('BP05 Evidence Trust Authority', 'selected-policy-actor')
        self.policy = TrustPolicy(
            ref('BP05 Evidence Trust Authority', 'policy'), 'manifest', 'scope-one',
            ref('Fixture Issuer', 'issuer'), 'fixture-hmac-sha256', ref('Fixture Key Custodian', 'key'),
            ref('Fixture Key Custodian', 'verification'), ref('BP03 Authorization Authority', 'bp03-policy'),
            ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 80,
        )
        self.db = self.connect()
        self.addCleanup(self.db.close)
        self.store = self.open_store(self.db, create=True)
        self.issue = self.change('issue', 'first', self.policy, None, at=20)

    def connect(self):
        return sqlite3.connect(self.path, isolation_level=None, timeout=5)

    def open_store(self, db, *, create=False):
        return PolicyStore(db, identity='policy', artifact_class='manifest', authority=self.authority, create=create)

    def change(self, action, request, policy, previous, *, at=25):
        return Change(request, action, policy, previous, at, self.authority,
                      ref('Fixture Authorization', 'permit-' + request), policy.bp03_policy)

    def revise(self, revision):
        return replace(self.policy, reference=ref('BP05 Evidence Trust Authority', 'policy', revision))

    def apply(self, change):
        return self.store.apply(selected=change, observed=change)

    def test_first_issuance_and_current_read_bounded_by_observation_and_validity(self):
        with self.assertRaisesRegex(ValueError, 'policy-expected-absence'):
            self.apply(self.change('replace', 'missing', self.revise('2'), 'sha256:' + '0' * 64))
        first = self.apply(self.issue)
        self.assertFalse(first.historical or first.domain_operation_granted)
        for now in (20, 79):
            self.assertEqual(self.store.read_current(expected_policy=self.policy, expected_checkpoint=first.checkpoint,
                                                     now=now), self.policy)
        for now in (19, 80):
            with self.assertRaisesRegex(ValueError, 'policy-current-validity'):
                self.store.read_current(expected_policy=self.policy, expected_checkpoint=first.checkpoint, now=now)
        with self.assertRaisesRegex(ValueError, 'policy-expected-current'):
            self.apply(replace(self.issue, request='second-first'))

    def test_replacement_and_revocation_preserve_history_and_require_exact_head(self):
        first = self.apply(self.issue)
        successor = self.revise('2')
        second = self.apply(self.change('replace', 'second', successor, first.checkpoint))
        self.assertEqual(self.store.read_current(expected_policy=successor, expected_checkpoint=second.checkpoint,
                                                 now=25), successor)
        with self.assertRaisesRegex(ValueError, 'policy-expected-current'):
            self.apply(self.change('replace', 'stale', self.revise('3'), first.checkpoint))
        wrong = replace(self.change('revoke', 'wrong', self.policy, second.checkpoint),
                        revocation_reason=ref('Fixture Authority', 'wrong-target'))
        with self.assertRaisesRegex(ValueError, 'policy-revoke-current'):
            self.apply(wrong)
        revocation = replace(self.change('revoke', 'remove', successor, second.checkpoint, at=28),
                             bp03_current=ref('BP03 Authorization Authority', 'bp03-policy', '2'),
                             revocation_reason=ref('Fixture Authority', 'revoked'))
        third = self.apply(revocation)
        with self.assertRaisesRegex(ValueError, 'policy-current-selection'):
            self.store.read_current(expected_policy=successor, expected_checkpoint=third.checkpoint, now=28)
        history = self.store.recover(request='second', expected_checkpoint=second.checkpoint)
        self.assertEqual(history, replace(second, historical=True))
        fourth = self.apply(self.change('replace', 'fresh', self.revise('3'), third.checkpoint, at=29))
        self.assertEqual(self.store.read_current(expected_policy=self.revise('3'), expected_checkpoint=fourth.checkpoint,
                                                 now=29), self.revise('3'))

    def test_idempotency_replays_old_receipt_without_moving_the_head(self):
        first = self.apply(self.issue)
        second = self.apply(self.change('replace', 'second', self.revise('2'), first.checkpoint))
        self.assertEqual(self.apply(self.issue), replace(first, historical=True))
        with self.assertRaisesRegex(ValueError, 'policy-request-conflict'):
            self.apply(replace(self.issue, authorization=ref('Fixture Authorization', 'different-permit')))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM events').fetchone(), (2,))
        self.assertEqual(self.store.read_current(expected_policy=self.revise('2'), expected_checkpoint=second.checkpoint,
                                                 now=26), self.revise('2'))

    def test_authorization_context_and_current_policy_must_match_the_selected_inputs(self):
        for field, value in (('authorization', ref('Fixture Authorization', 'other-permit')),
                             ('authority', ref('BP05 Evidence Trust Authority', 'different-actor')),
                             ('bp03_current', ref('BP03 Authorization Authority', 'old-policy'))):
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, 'policy-change-'):
                    self.store.apply(selected=self.issue, observed=replace(self.issue, **{field: value}))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM events').fetchone(), (0,))

    def test_store_and_change_reject_another_authority_role(self):
        with self.assertRaisesRegex(ValueError, 'policy-store-key'):
            PolicyStore(self.db, identity='policy', artifact_class='manifest',
                        authority=ref('Provider Lifecycle Authority', 'actor'))
        other = ref('Provider Lifecycle Authority', 'policy')
        issue = replace(self.issue, policy=replace(self.policy, bp03_policy=other), bp03_current=other)
        with self.assertRaisesRegex(ValueError, 'policy-change-input'):
            self.apply(issue)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM events').fetchone(), (0,))

    def test_current_read_requires_exact_checkpoint_and_policy_selection(self):
        first = self.apply(self.issue)

        class MatchingCheckpoint:
            def __eq__(self, other):
                return True

        with self.assertRaisesRegex(ValueError, 'policy-current-input'):
            self.store.read_current(expected_policy=self.policy, expected_checkpoint=MatchingCheckpoint(), now=20)
        with self.assertRaisesRegex(ValueError, 'policy-current-selection'):
            self.store.read_current(expected_policy=self.policy, expected_checkpoint='sha256:' + '0' * 64, now=20)
        with self.assertRaisesRegex(ValueError, 'policy-current-selection'):
            self.store.read_current(expected_policy=self.revise('2'), expected_checkpoint=first.checkpoint, now=20)

    def test_concurrent_replacements_of_the_same_head_commit_once(self):
        first = self.apply(self.issue)
        starts = Barrier(2, timeout=5)

        def replace_head(revision):
            db = self.connect()
            try:
                store = self.open_store(db)
                change = self.change('replace', f'request-{revision}', self.revise(revision), first.checkpoint)
                starts.wait()
                try:
                    return store.apply(selected=change, observed=change)
                except ValueError as error:
                    self.assertEqual(str(error), 'policy-expected-current')
                    return None
            finally:
                db.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(replace_head, ('2', '3')))
        winner, = [result for result in results if result is not None]
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM events').fetchone(), (2,))
        self.assertEqual(self.store.read_current(expected_policy=winner.change.policy, expected_checkpoint=winner.checkpoint,
                                                 now=25), winner.change.policy)

    def test_failed_write_rolls_back_and_retry_commits_once(self):
        first = self.apply(self.issue)
        self.db.execute('''CREATE TRIGGER injected_failure AFTER INSERT ON events WHEN NEW.sequence = 2
                        BEGIN SELECT RAISE(ABORT, 'injected failure'); END''')
        successor = self.change('replace', 'second', self.revise('2'), first.checkpoint)
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'injected failure'):
            self.apply(successor)
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM events').fetchone(), (1,))
        self.db.execute('DROP TRIGGER injected_failure')
        second = self.apply(successor)
        self.assertEqual(self.apply(successor), replace(second, historical=True))

    def test_writer_rejects_journal_mode_without_rollback(self):
        first = self.apply(self.issue)
        if self.db.execute('PRAGMA journal_mode = OFF').fetchone() != ('off',):
            self.skipTest('this SQLite build refuses to turn off its rollback journal')
        with self.assertRaisesRegex(ValueError, 'policy-store-journal'):
            self.apply(self.change('replace', 'second', self.revise('2'), first.checkpoint))
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM events').fetchone(), (1,))
        self.assertEqual(self.store.recover(request='first', expected_checkpoint=first.checkpoint),
                         replace(first, historical=True))

    def test_reopen_and_event_integrity(self):
        first = self.apply(self.issue)
        read_only = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, isolation_level=None)
        self.addCleanup(read_only.close)
        store = self.open_store(read_only)
        self.assertEqual(store.recover(request='first', expected_checkpoint=first.checkpoint), replace(first, historical=True))
        self.assertEqual(store.read_current(expected_policy=self.policy, expected_checkpoint=first.checkpoint, now=20),
                         self.policy)
        self.db.execute('UPDATE events SET checkpoint = ? WHERE sequence = 1', ('sha256:' + '0' * 64,))
        with self.assertRaisesRegex(ValueError, 'policy-event-integrity'):
            store.read_current(expected_policy=self.policy, expected_checkpoint=first.checkpoint, now=20)

    def test_file_backed_store_enforces_durability_journal_tables_and_types(self):
        with self.assertRaisesRegex(ValueError, 'policy-store-key'):
            PolicyStore('not-a-db', identity='policy', artifact_class='manifest', authority=self.authority)
        with self.assertRaisesRegex(ValueError, 'policy-store-key'):
            PolicyStore(self.db, identity='policy', artifact_class='manifest', authority=self.authority, create=1)
        first = self.apply(self.issue)
        self.db.execute('PRAGMA main.synchronous = NORMAL')
        with self.assertRaisesRegex(ValueError, 'policy-store-durability'):
            self.apply(self.change('replace', 'second', self.revise('2'), first.checkpoint))
        self.db.execute('PRAGMA main.synchronous = FULL')
        if self.db.execute('PRAGMA main.journal_mode = MEMORY').fetchone() == ('memory',):
            with self.assertRaisesRegex(ValueError, 'policy-store-journal'):
                self.apply(self.change('replace', 'second', self.revise('2'), first.checkpoint))
            self.db.execute('PRAGMA main.journal_mode = DELETE')
        self.db.execute('CREATE TABLE main.unexpected (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'policy-store-tables'):
            self.store.read_current(expected_policy=self.policy, expected_checkpoint=first.checkpoint, now=20)
