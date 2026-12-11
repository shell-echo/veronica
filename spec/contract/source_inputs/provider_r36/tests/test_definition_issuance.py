import sqlite3
import tempfile
import unittest
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import definition_issuance
from definition_issuance import DefinitionStore, Head
import provider
from test_provider import fact


CONTEXT = 'sha256:' + '1' * 64
OTHER_CONTEXT = 'sha256:' + '2' * 64
MEMBERS = (
    'definition_claim', 'definition_revisions', 'definition_current',
    'definition_requests', 'definition_publication',
)


def definition(revision='v1', *, name='first', identity='example'):
    value = fact(name=identity, payload={'name': name, 'scope': 'tenant'})
    value['identity']['revision'] = revision
    return value


def issue(store, value, *, request='create', context=CONTEXT, predecessor=None):
    return store.issue(request, context, expected=deepcopy(value), actual=value,
                       predecessor=predecessor)


class DefinitionIssuance(unittest.TestCase):
    def open(self, location=':memory:', **kwargs):
        connection = sqlite3.connect(location, isolation_level=None, **kwargs)
        self.addCleanup(connection.close)
        return connection

    def setUp(self):
        self.initial = definition()
        self.key = provider.key(self.initial)
        self.db = self.open()
        self.store = DefinitionStore(self.db, self.key, create=True)

    def snapshot(self, connection):
        return tuple(
            connection.execute('SELECT * FROM main.' + table + ' ORDER BY 1').fetchall()
            for table in MEMBERS
        )

    def test_creation_writes_five_exact_members(self):
        receipt = issue(self.store, self.initial)
        claim, facts, head, requests, intent = self.snapshot(self.db)
        event = receipt.head.event_digest
        self.assertEqual(claim, [(provider.canonical(self.key),)])
        self.assertEqual(facts, [(1, 'v1', provider.encode(self.initial), 'create', CONTEXT,
                                  None, event)])
        self.assertEqual(head, [(1, event)])
        self.assertEqual(requests, [('create', event)])
        self.assertEqual(intent, [(event, 'pending')])
        self.assertEqual(receipt.fact_digest, provider.digest(provider.encode(self.initial)))
        self.assertEqual(receipt.publication_intent, event)
        self.assertTrue(receipt.unresolved)
        self.assertFalse(receipt.usable or receipt.historical_retry)

    def test_exact_retry_after_successor_keeps_original_result_and_current_slot(self):
        initial = issue(self.store, self.initial)
        value = definition('v2', name='second')
        later = issue(self.store, value, request='advance', predecessor=initial.head)
        committed = self.snapshot(self.db)
        retried_initial = issue(self.store, self.initial)
        retried_later = issue(self.store, value, request='advance', predecessor=initial.head)
        self.assertTrue(retried_initial.historical_retry and retried_later.historical_retry)
        self.assertEqual(retried_initial.head, initial.head)
        self.assertEqual(retried_initial.publication_intent, initial.publication_intent)
        self.assertEqual(retried_later.head, later.head)
        self.assertEqual(self.snapshot(self.db), committed)

    def test_wrong_predecessor_same_revision_and_reused_revision_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'definition-predecessor-conflict'):
            issue(self.store, self.initial, predecessor=Head('v1', OTHER_CONTEXT))
        initial = issue(self.store, self.initial)
        value = definition('v2')
        committed = self.snapshot(self.db)
        for predecessor in (None, Head(initial.head.revision, OTHER_CONTEXT), Head('other', initial.head.event_digest)):
            with self.subTest(predecessor=predecessor):
                with self.assertRaisesRegex(ValueError, 'definition-predecessor-conflict'):
                    issue(self.store, value, request='other', predecessor=predecessor)
        with self.assertRaisesRegex(ValueError, 'definition-revision-already-claimed'):
            issue(self.store, self.initial, request='another', predecessor=initial.head)
        self.assertEqual(self.snapshot(self.db), committed)

    def test_compare_expected_content_key_and_context_before_commit(self):
        bad = definition(name='other')
        with self.assertRaisesRegex(ValueError, 'expected-actual-drift'):
            self.store.issue('create', CONTEXT, expected=self.initial, actual=bad, predecessor=None)
        for field in ('allocation', 'identity'):
            bad = deepcopy(self.initial)
            bad[field]['local_identity'] = 'other'
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'key-drift'):
                issue(self.store, bad)
        service = fact(kind='ExternalProviderServiceRef')
        with self.assertRaisesRegex(ValueError, 'definition-kind'):
            issue(self.store, service)
        with self.assertRaisesRegex(ValueError, 'definition-request'):
            issue(self.store, self.initial, context='reported-current')
        self.assertEqual(self.snapshot(self.db), ([], [], [], [], []))

    def test_compare_and_storage_use_the_same_immutable_input_snapshot(self):
        actual = deepcopy(self.initial)
        expected = definition(name='changed')
        encode = definition_issuance._encode_definition

        def change_after_encoding(value):
            raw = encode(value)
            if value is actual:
                actual.update(deepcopy(expected))
            return raw

        with patch.object(definition_issuance, '_encode_definition', side_effect=change_after_encoding):
            with self.assertRaisesRegex(ValueError, 'expected-actual-drift'):
                self.store.issue('create', CONTEXT, expected=expected, actual=actual, predecessor=None)
        self.assertEqual(actual, expected)
        self.assertEqual(self.snapshot(self.db), ([], [], [], [], []))

    def test_changed_payload_context_or_original_predecessor_conflicts_on_retry(self):
        initial = issue(self.store, self.initial)
        committed = self.snapshot(self.db)
        for fact_value, context, predecessor in (
            (definition(name='changed'), CONTEXT, None),
            (self.initial, OTHER_CONTEXT, None),
            (self.initial, CONTEXT, initial.head),
        ):
            with self.subTest(context=context, predecessor=predecessor):
                with self.assertRaisesRegex(ValueError, 'definition-idempotency-conflict'):
                    issue(self.store, fact_value, context=context, predecessor=predecessor)
        self.assertEqual(self.snapshot(self.db), committed)

    def test_new_successor_rejects_lineage_and_scope_changes(self):
        initial = issue(self.store, self.initial)
        committed = self.snapshot(self.db)
        for field, item in (('lineage', 'tenant'), ('scope', 'visibility'), ('payload', 'scope')):
            with self.subTest(field=field):
                value = definition('v2')
                value[field][item] = (
                    dict(value[field][item], local_identity='other')
                    if field == 'lineage' else 'other'
                )
                value['payload_digest'] = provider.digest(provider.canonical(value['payload']))
                with self.assertRaisesRegex(ValueError, 'definition-lineage-or-scope-conflict'):
                    issue(self.store, value, request='advance', predecessor=initial.head)
        self.assertEqual(self.snapshot(self.db), committed)

    def test_each_creation_member_failure_rolls_back_entire_transaction(self):
        for table in MEMBERS:
            with self.subTest(table=table):
                self.db.execute(f"""CREATE TRIGGER main.fail_member BEFORE INSERT ON {table}
                    BEGIN SELECT RAISE(ABORT, 'synthetic member failure'); END""")
                try:
                    with self.assertRaisesRegex(sqlite3.IntegrityError, 'synthetic member failure'):
                        issue(self.store, self.initial)
                    self.assertFalse(self.db.in_transaction)
                    self.assertEqual(self.snapshot(self.db), ([], [], [], [], []))
                finally:
                    self.db.execute('DROP TRIGGER main.fail_member')
        self.assertEqual(issue(self.store, self.initial).head.revision, 'v1')

    def test_successor_publication_failure_restores_previous_head(self):
        initial = issue(self.store, self.initial)
        committed = self.snapshot(self.db)
        self.db.execute("""CREATE TRIGGER main.skip_intent BEFORE INSERT ON definition_publication
            BEGIN SELECT RAISE(IGNORE); END""")
        value = definition('v2')
        with self.assertRaisesRegex(ValueError, 'definition-history-publication'):
            issue(self.store, value, request='advance', predecessor=initial.head)
        self.assertEqual(self.snapshot(self.db), committed)
        self.db.execute('DROP TRIGGER main.skip_intent')
        self.assertEqual(issue(self.store, value, request='advance', predecessor=initial.head).head.revision, 'v2')

    def test_recover_rejects_each_missing_history_member(self):
        for table in MEMBERS:
            with self.subTest(table=table):
                connection = self.open()
                store = DefinitionStore(connection, self.key, create=True)
                receipt = issue(store, self.initial)
                connection.execute('DELETE FROM main.' + table)
                before = self.snapshot(connection)
                with self.assertRaisesRegex(ValueError, 'definition-history-'):
                    store.recover('create', CONTEXT, expected=self.initial, actual=self.initial,
                                  predecessor=None, expected_head=receipt.head)
                self.assertEqual(self.snapshot(connection), before)

    def test_separate_definitions_have_independent_heads(self):
        other = definition(identity='unrelated')
        other_store = DefinitionStore(self.open(), provider.key(other), create=True)
        first = issue(self.store, self.initial)
        second = issue(other_store, other)
        self.assertNotEqual(first.head.event_digest, second.head.event_digest)
        with self.assertRaisesRegex(ValueError, 'definition-store-key'):
            DefinitionStore(self.db, provider.key(other))
        with self.assertRaisesRegex(ValueError, 'definition-nonempty-store'):
            DefinitionStore(self.db, self.key, create=True)

    def test_competing_writer_and_read_only_reopen(self):
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory(prefix='.ct444-', dir=root) as directory:
            path = Path(directory) / 'provider.sqlite'
            with (closing(sqlite3.connect(path, isolation_level=None)) as first_connection,
                  closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as second_connection):
                first_store = DefinitionStore(first_connection, self.key, create=True)
                old = issue(first_store, self.initial)
                second_store = DefinitionStore(second_connection, self.key)
                first_connection.execute('BEGIN IMMEDIATE')
                try:
                    with self.assertRaisesRegex(sqlite3.OperationalError, 'locked'):
                        issue(second_store, definition('v2'), request='competitor', predecessor=old.head)
                finally:
                    first_connection.execute('ROLLBACK')
                current = issue(first_store, definition('v2'), request='winner', predecessor=old.head)
                with self.assertRaisesRegex(ValueError, 'definition-predecessor-conflict'):
                    issue(second_store, definition('v3'), request='competitor', predecessor=old.head)
                committed = self.snapshot(first_connection)

            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', isolation_level=None,
                                         uri=True)) as read_connection:
                recovered_store = DefinitionStore(read_connection, self.key)
                for missing in (None, old.head, Head(current.head.revision, OTHER_CONTEXT)):
                    with self.subTest(expected_head=missing):
                        with self.assertRaisesRegex(ValueError, 'definition-recovery-head'):
                            recovered_store.recover('create', CONTEXT, expected=self.initial,
                                                    actual=self.initial, predecessor=None, expected_head=missing)
                recovered = recovered_store.recover('create', CONTEXT, expected=self.initial,
                                                     actual=self.initial, predecessor=None,
                                                     expected_head=current.head)
                self.assertTrue(recovered.historical_retry)
                self.assertEqual(recovered.head, old.head)
                self.assertEqual(recovered.publication_intent, old.publication_intent)
                with self.assertRaisesRegex(ValueError, 'definition-unknown-request'):
                    recovered_store.recover('unknown', CONTEXT, expected=self.initial, actual=self.initial,
                                            predecessor=None, expected_head=current.head)
                self.assertEqual(self.snapshot(read_connection), committed)


if __name__ == '__main__':
    unittest.main()
