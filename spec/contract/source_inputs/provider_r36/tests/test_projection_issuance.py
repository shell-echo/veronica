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

    def test_local_current_matches_a_new_read_cut_without_rewriting_issuance(self):
        original = self.issue()
        before = self.snapshot()
        self.db.execute('PRAGMA query_only=1')
        store = ProjectionStore(self.db, self.key, expected_origin=self.origin)
        old = store.compare_local_current(expected_head=original.head, issued=self.selected,
                                          expected=self.selected, actual=self.selected)
        new = replace(self.selected, read=replace(self.selected.read, trust_revision='new',
                                                   disclosure_revision='new'))
        refreshed = store.compare_local_current(expected_head=original.head, issued=self.selected,
                                                expected=new, actual=new)
        self.assertNotEqual(refreshed.checkpoint, old.checkpoint)
        self.assertTrue(refreshed.unresolved)
        self.assertFalse(refreshed.usable)
        received = store.recover('first', expected=self.selected, actual=self.selected,
                                 predecessor=None, expected_head=original.head)
        self.assertEqual(received, replace(original, historical_retry=True))
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.db.in_transaction)

    def test_local_current_cannot_rebind_original_revision_or_content(self):
        receipt = self.issue()
        for field, value in (('source_revision', 'r2'), ('integrity', 'sha256:' + 'b' * 64)):
            with self.subTest(field=field):
                read_field = 'source_integrity' if field == 'integrity' else field
                alternative = replace(self.selected, source=replace(self.selected.source, **{field: value}),
                                      read=replace(self.selected.read, **{read_field: value}))
                with self.assertRaisesRegex(ValueError, 'projection-current-source-drift'):
                    self.store.compare_local_current(expected_head=receipt.head, issued=self.selected,
                                                     expected=alternative, actual=alternative)
                with self.assertRaisesRegex(ValueError, 'projection-current-issuance-mismatch'):
                    self.store.compare_local_current(expected_head=receipt.head, issued=alternative,
                                                     expected=alternative, actual=alternative)

    def test_local_current_requires_the_exact_head_and_preserves_history(self):
        absent = Head('v1', 'sha256:' + 'b' * 64)
        with self.assertRaisesRegex(ValueError, 'projection-current-head-mismatch'):
            self.store.compare_local_current(expected_head=absent, issued=self.selected,
                                             expected=self.selected, actual=self.selected)
        first = self.issue()
        new = revision(self.selected)
        second = self.issue(new, request='second', predecessor=first.head)
        with self.assertRaisesRegex(ValueError, 'projection-current-head-mismatch'):
            self.store.compare_local_current(expected_head=first.head, issued=self.selected,
                                             expected=self.selected, actual=self.selected)
        with self.assertRaisesRegex(ValueError, 'projection-current-issuance-mismatch'):
            self.store.compare_local_current(expected_head=second.head, issued=self.selected,
                                             expected=self.selected, actual=self.selected)
        with self.assertRaisesRegex(ValueError, 'projection-current-content-mismatch'):
            self.store.compare_local_current(expected_head=second.head, issued=new,
                                             expected=self.selected, actual=self.selected)
        self.assertTrue(self.store.compare_local_current(expected_head=second.head, issued=new,
                                                        expected=new, actual=new).unresolved)
        self.assertEqual(self.store.recover('first', expected=self.selected, actual=self.selected,
                                            predecessor=None, expected_head=second.head),
                         replace(first, historical_retry=True))

    def test_local_current_rejects_withdrawn_or_unselected_read_observations(self):
        receipt = self.issue()
        for field, value, reason in (
            ('source_status', 'revoked', 'read-source-not-current'),
            ('disclosure_status', 'unknown', 'read-lawful-disclosure-unknown'),
            ('trust_revision', 'changed', 'read-trust-read-input-drift'),
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, reason):
                actual = replace(self.selected, read=replace(self.selected.read, **{field: value}))
                self.store.compare_local_current(expected_head=receipt.head, issued=self.selected,
                                                 expected=self.selected, actual=actual)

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
