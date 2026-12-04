from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest

from .lifecycle import (
    Authorization, Change, EnvironmentStore, authorization_digest, change_digest, revision_scope,
)
from .restricted_test import AUTHORIZATION_OWNER
from .test_declaration import complete_declaration, seal
from .test_restricted_test import ref


def authorization_for(change):
    observation = Authorization(
        ref(AUTHORIZATION_OWNER, 'authorize-' + change.request), change_digest(change),
        change.actor, change.scope.purpose, 'authorized-current', change.observed_at, change.observed_at + 1,
    )
    return seal_authorization(observation)


def seal_authorization(observation):
    return replace(observation, reference=replace(observation.reference, digest=authorization_digest(observation)))


class EnvironmentLifecycleTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'environment.sqlite'
        self.db = sqlite3.connect(self.path, isolation_level=None)
        self.addCleanup(self.db.close)
        self.declaration = complete_declaration(validity=(2, 60))
        self.scope = revision_scope(self.declaration)
        self.store = EnvironmentStore(self.db, scope=self.scope, create=True)
        self.first = Change('first', 'issue', self.scope, None, self.declaration, ref('Fixture actor', 'actor'), 10)

    def revision(self, version):
        return seal(replace(self.declaration, reference=replace(self.declaration.reference, revision=version)))

    def command(self, request, action, *, head, revision=None, now=20):
        return Change(request, action, self.scope, head, revision, self.first.actor, now)

    def apply(self, change=None, **overrides):
        if change is None:
            change = self.first
        observation = authorization_for(change)
        inputs = dict(selected=change, observed=change, selected_authorization=observation,
                      authorization=observation, now=change.observed_at)
        inputs.update(overrides)
        return self.store.apply(**inputs)

    def counts(self):
        events, = self.db.execute('SELECT count(*) FROM environment_events').fetchone()
        pending, = self.db.execute('SELECT count(*) FROM environment_pending').fetchone()
        head = self.db.execute('SELECT event_count, head FROM environment_binding').fetchone()
        return events, pending, head

    def test_lifecycle_keeps_original_revision_and_publication_intents(self):
        first = self.apply()
        self.assertEqual(self.store.read_current(expected=first.head, now=10), self.declaration)
        changed = self.command('replace', 'replace', head=first.head, revision=self.revision('2'))
        successor = self.apply(changed)
        self.assertEqual(self.store.read_current(expected=successor.head, now=20), changed.revision)
        with self.assertRaisesRegex(ValueError, 'environment-current-selection'):
            self.store.read_current(expected=first.head, now=20)
        revoke = self.command('revoke', 'revoke', head=successor.head, now=21)
        retired = self.apply(revoke)
        self.assertEqual((retired.head.reference, retired.head.disposition), (successor.head.reference, 'revoked'))
        with self.assertRaisesRegex(ValueError, 'environment-current-selection'):
            self.store.read_current(expected=retired.head, now=21)
        self.assertEqual(self.counts(), (3, 3, (3, retired.head.checkpoint)))
        self.assertEqual(self.store.recover(request='first', expected=first.head).change.revision, self.declaration)
        outbox, = self.db.execute('SELECT content FROM environment_pending WHERE checkpoint = ?',
                                  (retired.head.checkpoint,)).fetchone()
        pending = json.loads(outbox)
        self.assertEqual(pending['source']['checkpoint'], retired.head.checkpoint)
        self.assertEqual(pending['source']['reference']['digest'], changed.revision.reference.digest)
        self.assertEqual(pending['source']['disposition'], 'revoked')

    def test_same_payload_returns_history_and_different_payload_conflicts(self):
        first = self.apply()
        revoke = self.command('revoke', 'revoke', head=first.head)
        retired = self.apply(revoke)
        self.assertEqual(self.apply(now=31), replace(first, historical=True))
        self.assertEqual(self.apply(revoke, now=31), replace(retired, historical=True))
        with self.assertRaisesRegex(ValueError, 'environment-request-conflict'):
            self.apply(replace(self.first, revision=self.revision('2')))
        self.assertEqual(self.counts(), (2, 2, (2, retired.head.checkpoint)))

    def test_same_command_with_a_different_valid_authorization_returns_original_history(self):
        first = self.apply()
        authorization = authorization_for(self.first)
        alternate = seal_authorization(replace(authorization, reference=ref(AUTHORIZATION_OWNER, 'alternate')))
        receipt = self.apply(selected_authorization=alternate, authorization=alternate)
        self.assertEqual(receipt, replace(first, historical=True))
        self.assertEqual(self.counts(), (1, 1, (1, first.head.checkpoint)))
        raw, = self.db.execute('SELECT content FROM environment_events').fetchone()
        self.assertEqual(json.loads(raw)['authorization']['reference']['digest'], authorization.reference.digest)

    def test_stale_shape_or_previous_and_reused_revision_cannot_win(self):
        first = self.apply()
        for previous in (replace(first.head, disposition='revoked'),
                         replace(first.head, reference=replace(first.head.reference, digest='sha256:' + 'e' * 64)),
                         replace(first.head, checkpoint='sha256:' + 'e' * 64)):
            with self.assertRaisesRegex(ValueError, 'environment-expected-current'):
                self.apply(self.command('replace', 'replace', head=previous, revision=self.revision('2')))
        with self.assertRaisesRegex(ValueError, 'environment-revision-claimed'):
            self.apply(self.command('reuse', 'replace', head=first.head, revision=self.declaration))
        with self.assertRaisesRegex(ValueError, 'environment-expected-absence'):
            self.apply(replace(self.first, request='another-issue'))
        self.assertEqual(self.counts(), (1, 1, (1, first.head.checkpoint)))

    def test_scope_and_digest_are_checked_before_commit(self):
        with self.assertRaisesRegex(ValueError, 'environment-change-input'):
            self.apply(replace(self.first, scope=replace(self.scope, purpose='foreign-purpose')))
        for changes in ({'principal': 'foreign'}, {'lineage': ('foreign',)}, {'purpose': 'foreign'}):
            candidate = seal(replace(self.declaration, **changes))
            with self.assertRaisesRegex(ValueError, 'environment-change-revision'):
                self.apply(replace(self.first, revision=candidate))
        with self.assertRaisesRegex(ValueError, 'environment-change-revision'):
            self.apply(replace(self.first, revision=replace(self.declaration, tenant='edited')))
        self.assertEqual(self.counts(), (0, 0, (0, None)))

    def test_authorization_binds_actor_purpose_payload_owner_and_current_tick(self):
        observation = authorization_for(self.first)
        for changes in ({'actor': ref('Fixture actor', 'other-actor')}, {'purpose': 'foreign'},
                        {'reference': ref(self.declaration.reference.owner, 'wrong-authority')},
                        {'status': 'unresolved'}, {'change': 'sha256:' + 'f' * 64},
                        {'observed_at': 9}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, 'environment-change-authorization'):
                changed = seal_authorization(replace(observation, **changes))
                self.apply(authorization=changed, selected_authorization=changed)
        with self.assertRaisesRegex(ValueError, 'environment-change-current'):
            self.apply(now=11)
        alternative = seal_authorization(replace(observation, reference=ref(AUTHORIZATION_OWNER, 'alternative')))
        with self.assertRaisesRegex(ValueError, 'environment-change-selection'):
            self.apply(authorization=alternative)
        self.assertEqual(self.counts(), (0, 0, (0, None)))

    def test_authorization_revision_cannot_be_resealed_for_a_different_command(self):
        first = self.apply()
        change = self.command('replace', 'replace', head=first.head, revision=self.revision('2'))
        conflicted = seal_authorization(replace(authorization_for(change), reference=authorization_for(self.first).reference))
        with self.assertRaisesRegex(ValueError, 'environment-authorization-identity'):
            self.apply(change, authorization=conflicted, selected_authorization=conflicted)
        self.assertEqual(self.counts(), (1, 1, (1, first.head.checkpoint)))

    def test_failed_write_rolls_back_all_three_members(self):
        first = self.apply()
        change = self.command('replace', 'replace', head=first.head, revision=self.revision('2'))
        for statement in ('INSERT ON environment_events', 'UPDATE ON environment_binding',
                          'INSERT ON environment_pending'):
            with self.subTest(statement=statement):
                self.db.execute(f"CREATE TRIGGER fixture_abort BEFORE {statement} "
                                "BEGIN SELECT RAISE(ABORT, 'fixture failure'); END")
                try:
                    with self.assertRaisesRegex(sqlite3.IntegrityError, 'fixture failure'):
                        self.apply(change)
                    self.assertEqual(self.counts(), (1, 1, (1, first.head.checkpoint)))
                    self.assertEqual(self.store.read_current(expected=first.head, now=20), self.declaration)
                finally:
                    self.db.execute('DROP TRIGGER fixture_abort')
        self.assertEqual(self.apply(change).head.reference, change.revision.reference)

    def test_two_sqlite_writers_cannot_replace_the_same_predecessor(self):
        first = self.apply()
        ready = Barrier(2, timeout=10)
        changes = tuple(self.command('request-' + version, 'replace', head=first.head, revision=self.revision(version))
                        for version in ('2', '3'))

        def run(change):
            connection = sqlite3.connect(self.path, isolation_level=None, timeout=10)
            try:
                store = EnvironmentStore(connection, scope=self.scope)
                observation = authorization_for(change)
                ready.wait()
                try:
                    return store.apply(selected=change, observed=change, selected_authorization=observation,
                                       authorization=observation, now=change.observed_at)
                except ValueError as error:
                    return str(error)
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            result = list(executor.map(run, changes))
        self.assertEqual(result.count('environment-expected-current'), 1)
        winner, = [item for item in result if not isinstance(item, str)]
        self.assertEqual(self.store.read_current(expected=winner.head, now=20), winner.change.revision)
        self.assertEqual(self.counts(), (2, 2, (2, winner.head.checkpoint)))

    def test_reopen_readonly_recovers_exact_history_but_expired_current_is_blocked(self):
        first = self.apply()
        connection = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, isolation_level=None)
        self.addCleanup(connection.close)
        reopened = EnvironmentStore(connection, scope=self.scope)
        self.assertEqual(reopened.recover(request='first', expected=first.head), replace(first, historical=True))
        self.assertEqual(reopened.read_current(expected=first.head, now=59), self.declaration)
        for now in (9, 60):
            with self.assertRaisesRegex(ValueError, 'environment-current-validity'):
                reopened.read_current(expected=first.head, now=now)
        self.assertEqual(self.apply(self.command('expired-revoke', 'revoke', head=first.head, now=60)).head.disposition,
                         'revoked')

    def test_missing_publication_or_current_pointer_blocks_recovery(self):
        first = self.apply()
        with self.assertRaisesRegex(ValueError, 'environment-recovery-selection'):
            self.store.recover(request='missing', expected=first.head)
        self.db.execute('UPDATE environment_binding SET head = NULL')
        with self.assertRaisesRegex(ValueError, 'environment-store-head'):
            self.store.read_current(expected=first.head, now=11)
        self.db.execute('UPDATE environment_binding SET head = ?', (first.head.checkpoint,))
        self.db.execute('DELETE FROM environment_pending')
        with self.assertRaisesRegex(ValueError, 'environment-store-publication'):
            self.store.recover(request='first', expected=first.head)
