from dataclasses import replace
import json
import sqlite3
import unittest

from definition_issuance import DefinitionStore, Head
import provider
from projection_issuance import ProjectionStore
from projection_source_binding import bind
from test_definition_issuance import MEMBERS, definition
from test_projection_source_binding import fixture


def revision(selected, name='second'):
    fact = json.loads(selected.projection)
    fact['identity']['revision'] = name
    return replace(selected, projection=provider.encode(fact))


class ProjectionIssuance(unittest.TestCase):
    def setUp(self):
        self.selected, self.key_bytes = fixture()
        self.key = json.loads(self.key_bytes)
        self.origin = (self.selected.source.issuer, self.selected.source.source_identity)
        self.db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(self.db.close)
        self.store = ProjectionStore(self.db, self.key, expected_origin=self.origin, create=True)

    def snapshot(self):
        return tuple(self.db.execute('SELECT * FROM main.' + table + ' ORDER BY 1').fetchall()
                     for table in MEMBERS)

    def issue(self, selected=None, *, request='first', predecessor=None):
        selected = self.selected if selected is None else selected
        return self.store.issue(request, expected=selected, actual=replace(selected),
                                predecessor=predecessor)

    def test_first_issue_binds_five_commit_members_to_the_selected_observations(self):
        receipt = self.issue()
        checkpoint = bind(self.selected, self.selected, expected_key=self.key_bytes).checkpoint_digest
        event = receipt.head.event_digest
        claim, facts, current, requests, publication = self.snapshot()
        self.assertEqual(claim, [(self.key_bytes,)])
        self.assertEqual(facts, [(1, receipt.head.revision, self.selected.projection, 'first',
                                  checkpoint, None, event)])
        self.assertEqual(current, [(1, event)])
        self.assertEqual(requests, [('first', event)])
        self.assertEqual(publication, [(event, 'pending')])
        self.assertEqual(receipt.fact_digest, provider.digest(self.selected.projection))
        self.assertTrue(receipt.unresolved)
        self.assertFalse(receipt.usable or receipt.historical_retry)

    def test_recovery_returns_the_original_receipt_against_the_current_exact_head(self):
        first = self.issue()
        second = self.issue(revision(self.selected), request='second', predecessor=first.head)
        before = self.snapshot()
        store = ProjectionStore(self.db, self.key, expected_origin=self.origin)
        args = dict(expected=self.selected, actual=self.selected, predecessor=None)
        old = store.recover('first', expected_head=second.head, **args)
        self.assertEqual(old, replace(first, historical_retry=True))
        self.assertEqual(self.issue(), old)
        with self.assertRaisesRegex(ValueError, 'definition-recovery-head'):
            store.recover('first', expected_head=first.head, **args)
        self.assertEqual(self.snapshot(), before)

    def test_changed_observations_cannot_replay_the_same_request(self):
        first = self.issue()
        before = self.snapshot()
        changed = replace(self.selected, read=replace(self.selected.read, trust_revision='different'))
        self.assertEqual(bind(changed, changed, expected_key=self.key_bytes).state, 'revalidated')
        with self.assertRaisesRegex(ValueError, 'definition-idempotency-conflict'):
            self.issue(changed)
        with self.assertRaisesRegex(ValueError, 'definition-idempotency-conflict'):
            self.store.recover('first', expected=changed, actual=changed,
                               predecessor=None, expected_head=first.head)
        self.assertEqual(self.snapshot(), before)

    def test_unknown_or_mismatched_original_observations_do_not_write(self):
        unknown = replace(self.selected, source=replace(self.selected.source, currentness='unknown'))
        with self.assertRaisesRegex(ValueError, 'source-source-not-current'):
            self.issue(unknown)
        another = replace(self.selected, read=replace(self.selected.read, source_auth_status='revoked'))
        with self.assertRaisesRegex(ValueError, 'read-source-authentication-not-current'):
            self.store.issue('first', expected=self.selected, actual=another, predecessor=None)
        self.assertEqual(self.snapshot(), ([], [], [], [], []))

    def test_each_initial_commit_member_rolls_back_on_its_own(self):
        for table in MEMBERS:
            with self.subTest(table=table):
                self.db.execute(f"""CREATE TEMP TRIGGER forced_failure BEFORE INSERT ON main.{table}
                                    BEGIN SELECT RAISE(ABORT, 'forced-failure'); END""")
                try:
                    with self.assertRaisesRegex(sqlite3.IntegrityError, 'forced-failure'):
                        self.issue()
                    self.assertEqual(self.snapshot(), ([], [], [], [], []))
                    self.assertFalse(self.db.in_transaction)
                finally:
                    self.db.execute('DROP TRIGGER forced_failure')
        self.assertTrue(self.issue().publication_intent)

    def test_successor_requires_exact_predecessor_and_same_projection_scope(self):
        first = self.issue()
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'definition-predecessor-conflict'):
            self.issue(revision(self.selected), request='second',
                       predecessor=Head(first.head.revision, 'sha256:' + 'a' * 64))
        other, _ = fixture(service='another')
        with self.assertRaisesRegex(ValueError, 'projection-lineage-scope-or-source-conflict'):
            self.issue(revision(other), request='second', predecessor=first.head)
        self.assertEqual(self.snapshot(), before)

    def test_store_rejects_definition_and_other_projection_keys(self):
        definition_key = provider.key(definition())
        with self.assertRaisesRegex(ValueError, 'definition-writer-key'):
            ProjectionStore(self.db, definition_key, expected_origin=self.origin)
        with self.assertRaisesRegex(ValueError, 'definition-writer-key'):
            DefinitionStore(self.db, self.key)
        foreign = json.loads(self.key_bytes)
        foreign['identity']['local_identity'] = 'other'
        with self.assertRaisesRegex(ValueError, 'definition-store-key'):
            ProjectionStore(self.db, foreign, expected_origin=self.origin)
        self.assertEqual(self.snapshot(), ([], [], [], [], []))

    def test_origin_is_fixed_for_issuance_successors_and_reopen(self):
        first = self.issue()
        before = self.snapshot()
        for field, wrong_origin in (
            ('issuer', ('Other Original Owner', self.origin[1])),
            ('source_identity', (self.origin[0], 'other-service')),
        ):
            with self.subTest(field=field):
                wrong = revision(replace(
                    self.selected, source=replace(self.selected.source, issuer=wrong_origin[0],
                                                  source_identity=wrong_origin[1]),
                    read=replace(self.selected.read, source_owner=wrong_origin[0],
                                 source_identity=wrong_origin[1]),
                ))
                self.assertEqual(bind(wrong, wrong, expected_key=self.key_bytes).state, 'revalidated')
                with self.assertRaisesRegex(ValueError, 'projection-source-origin-mismatch'):
                    self.issue(wrong, request='second', predecessor=first.head)
                with self.assertRaisesRegex(ValueError, 'definition-store-key'):
                    ProjectionStore(self.db, self.key, expected_origin=wrong_origin)
        self.assertEqual(self.snapshot(), before)

    def test_head_revision_limits_apply_before_the_first_commit(self):
        for invalid in ('a\0b', '界' * 267):
            with self.subTest(revision=invalid[:10]):
                with self.assertRaisesRegex(ValueError, 'definition-head'):
                    self.issue(revision(self.selected, invalid))
                self.assertEqual(self.snapshot(), ([], [], [], [], []))
                self.assertFalse(self.db.in_transaction)
        edge = revision(self.selected, '界' * 266 + 'ab')
        receipt = self.issue(edge)
        self.assertEqual(len(receipt.head.revision.encode('utf-8')), 800)
        self.assertEqual(self.store.recover('first', expected=edge, actual=edge, predecessor=None,
                                           expected_head=receipt.head),
                         replace(receipt, historical_retry=True))
