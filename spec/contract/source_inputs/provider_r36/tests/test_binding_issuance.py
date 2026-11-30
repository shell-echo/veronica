from dataclasses import replace
import json
import sqlite3
import unittest

import binding_prerequisites as prerequisites
from binding_issuance import BindingStore
from definition_issuance import DefinitionStore, Head
from projection_issuance import ProjectionStore
import provider
from test_binding_prerequisites import selection
from test_definition_issuance import MEMBERS, definition
from test_projection_source_binding import fixture as projection_fixture


def successor(inputs, revision):
    fact = json.loads(inputs.binding)
    fact['identity']['revision'] = revision
    return replace(inputs, binding=provider.canonical(fact))


class BindingIssuanceTests(unittest.TestCase):
    def open(self):
        db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(db.close)
        return db

    def setUp(self):
        self.selected, self.key_bytes = selection()
        self.key = json.loads(self.key_bytes)
        self.db = self.open()
        self.store = BindingStore(self.db, self.key, create=True)

    def snapshot(self):
        return tuple(self.db.execute('SELECT * FROM main.' + table + ' ORDER BY 1').fetchall()
                     for table in MEMBERS)

    def issue(self, inputs=None, *, request='first', predecessor=None):
        selected = self.selected if inputs is None else inputs
        return self.store.issue(request, expected=selected, actual=replace(selected),
                                predecessor=predecessor)

    def test_five_members_bind_prerequisites_to_one_local_binding_key(self):
        receipt = self.issue()
        prepared = prerequisites.compare(self.selected, self.selected, expected_key=self.key_bytes)
        event = receipt.head.event_digest
        claim, facts, current, request, publication = self.snapshot()
        self.assertEqual(claim, [(self.key_bytes,)])
        self.assertEqual(facts, [(1, 'v1', self.selected.binding, 'first', prepared.checkpoint, None, event)])
        self.assertEqual(current, [(1, event)])
        self.assertEqual(request, [('first', event)])
        self.assertEqual(publication, [(event, 'pending')])
        self.assertEqual(receipt.fact_digest, provider.digest(self.selected.binding))
        self.assertTrue(receipt.unresolved)
        self.assertFalse(receipt.historical_retry or receipt.usable)

    def test_missing_or_revoked_prerequisites_leave_all_members_absent(self):
        rows = self.selected.observations
        for bad in (rows[:-1], (replace(rows[0], status='revoked'), *rows[1:])):
            with self.subTest(bad=bad):
                inputs = replace(self.selected, observations=bad)
                with self.assertRaisesRegex(ValueError, 'prerequisite-'):
                    self.issue(inputs)
                self.assertEqual(self.snapshot(), ([], [], [], [], []))

    def test_each_first_commit_member_rolls_back_on_failure(self):
        for table in MEMBERS:
            with self.subTest(table=table):
                self.db.execute(f"""CREATE TEMP TRIGGER fail_member BEFORE INSERT ON main.{table}
                                    BEGIN SELECT RAISE(ABORT, 'forced-failure'); END""")
                try:
                    with self.assertRaisesRegex(sqlite3.IntegrityError, 'forced-failure'):
                        self.issue()
                    self.assertEqual(self.snapshot(), ([], [], [], [], []))
                    self.assertFalse(self.db.in_transaction)
                finally:
                    self.db.execute('DROP TRIGGER fail_member')
        self.assertTrue(self.issue().publication_intent)

    def test_exact_successor_and_historical_read_only_recovery(self):
        first = self.issue()
        basis = self.selected.basis
        new_basis = replace(basis, ref=replace(basis.ref, revision='two'),
                            definition=replace(basis.definition, revision='two'))
        updated, _ = selection(basis=new_basis)
        new = successor(updated, 'two')
        wrong = Head(first.head.revision, 'sha256:' + 'c' * 64)
        with self.assertRaisesRegex(ValueError, 'definition-predecessor-conflict'):
            self.issue(new, request='second', predecessor=wrong)
        second = self.issue(new, request='second', predecessor=first.head)
        before = self.snapshot()
        self.db.execute('PRAGMA query_only=1')
        store = BindingStore(self.db, self.key)
        recovered = store.recover('first', expected=self.selected, actual=self.selected,
                                  predecessor=None, expected_head=second.head)
        self.assertEqual(recovered, replace(first, historical_retry=True))
        self.assertEqual(self.snapshot(), before)

    def test_compare_local_current_on_read_only_connection(self):
        receipt = self.issue()
        before = self.snapshot()
        self.db.execute('PRAGMA query_only=1')
        store = BindingStore(self.db, self.key)
        checked = store.compare_local_current(
            expected_head=receipt.head, expected_fact_digest=receipt.fact_digest,
        )
        self.assertEqual(checked.checkpoint, provider.digest(provider.canonical({
            'profile': 'provider-binding-local-current-v1',
            'key': self.key,
            'revision': 'v1',
            'event_digest': receipt.head.event_digest,
            'fact_digest': provider.digest(self.selected.binding),
        })))
        self.assertTrue(checked.unresolved)
        self.assertFalse(checked.usable)
        recovered = store.recover('first', expected=self.selected, actual=self.selected,
                                  predecessor=None, expected_head=receipt.head)
        self.assertEqual(recovered, replace(receipt, historical_retry=True))
        self.assertEqual(self.snapshot(), before)

    def test_compare_local_current_requires_exact_event_and_fact(self):
        digest = provider.digest(self.selected.binding)
        made_up_head = Head('v1', 'sha256:' + 'c' * 64)
        with self.assertRaisesRegex(ValueError, 'binding-current-head-mismatch'):
            self.store.compare_local_current(expected_head=made_up_head, expected_fact_digest=digest)

        receipt = self.issue()
        cases = (
            (None, digest, 'binding-current-selection'),
            (made_up_head, digest, 'binding-current-head-mismatch'),
            (receipt.head, 'unknown', 'binding-current-fact-digest'),
            (receipt.head, 'sha256:' + 'c' * 64, 'binding-current-fact-mismatch'),
        )
        for head, fact_digest, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.store.compare_local_current(expected_head=head, expected_fact_digest=fact_digest)
        self.assertFalse(self.db.in_transaction)

    def test_compare_local_current_rejects_historical_binding_after_successor(self):
        first = self.issue()
        checked = self.store.compare_local_current(
            expected_head=first.head, expected_fact_digest=first.fact_digest,
        )
        second = self.issue(successor(self.selected, 'two'), request='second', predecessor=first.head)
        with self.assertRaisesRegex(ValueError, 'binding-current-head-mismatch'):
            self.store.compare_local_current(
                expected_head=first.head, expected_fact_digest=first.fact_digest,
            )
        current = self.store.compare_local_current(
            expected_head=second.head, expected_fact_digest=second.fact_digest,
        )
        self.assertNotEqual(current.checkpoint, checked.checkpoint)
        self.assertEqual(self.store.recover('first', expected=self.selected, actual=self.selected,
                                            predecessor=None, expected_head=second.head),
                         replace(first, historical_retry=True))

    def test_compare_local_current_rejects_missing_publication(self):
        receipt = self.issue()
        self.db.execute('DELETE FROM main.definition_publication')
        with self.assertRaisesRegex(ValueError, 'definition-history-publication'):
            self.store.compare_local_current(
                expected_head=receipt.head, expected_fact_digest=receipt.fact_digest,
            )
        self.assertFalse(self.db.in_transaction)

    def test_compare_local_current_rejects_a_different_binding_key(self):
        receipt = self.issue()
        fact = json.loads(self.selected.binding)
        fact['identity']['local_identity'] = 'other-binding'
        key = provider.key(fact)
        other = BindingStore(self.open(), key, create=True)
        inputs = replace(self.selected, binding=provider.canonical(fact))
        other.issue('first', expected=inputs, actual=inputs, predecessor=None)
        with self.assertRaisesRegex(ValueError, 'binding-current-head-mismatch'):
            other.compare_local_current(
                expected_head=receipt.head, expected_fact_digest=receipt.fact_digest,
            )

    def test_same_request_with_different_current_checkpoint_conflicts(self):
        first = self.issue()
        self.assertEqual(self.issue(), replace(first, historical_retry=True))
        before = self.snapshot()
        rows = self.selected.observations
        changed = replace(self.selected, observations=(
            replace(rows[0], cut_digest='sha256:' + 'd' * 64), *rows[1:],
        ))
        with self.assertRaisesRegex(ValueError, 'definition-idempotency-conflict'):
            self.issue(changed)
        self.assertEqual(self.snapshot(), before)

    def test_successor_cannot_rebind_logical_identity_or_known_digest(self):
        first = self.issue()
        before = self.snapshot()
        basis = self.selected.basis
        cases = (
            (replace(basis.definition, local_identity='other'), 'binding-prerequisite-identity-conflict'),
            (replace(basis.definition, digest='sha256:' + 'c' * 64), 'binding-prerequisite-digest-conflict'),
        )
        for ref, reason in cases:
            with self.subTest(ref=ref):
                updated, _ = selection(basis=replace(
                    basis, ref=replace(basis.ref, revision='two'), definition=ref,
                ))
                with self.assertRaisesRegex(ValueError, reason):
                    self.issue(successor(updated, 'two'), request='second', predecessor=first.head)
                self.assertEqual(self.snapshot(), before)
                self.assertFalse(self.db.in_transaction)

    def test_binding_key_is_independent_and_valid_typed_names_round_trip(self):
        definition_key = provider.key(definition())
        projection, projection_key = projection_fixture()
        with self.assertRaisesRegex(ValueError, 'definition-writer-key'):
            DefinitionStore(self.db, self.key)
        with self.assertRaisesRegex(ValueError, 'definition-writer-key'):
            ProjectionStore(self.db, self.key, expected_origin=(projection.source.issuer,
                                                               projection.source.source_identity))
        for key in (definition_key, json.loads(projection_key)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'definition-writer-key'):
                BindingStore(self.db, key)

        basis = self.selected.basis
        next_input, _ = selection(basis=replace(
            basis, definition=replace(basis.definition, local_identity='market-futures'),
        ))
        receipt = self.issue(next_input)
        self.assertEqual(self.store.recover('first', expected=next_input, actual=next_input,
                                           predecessor=None, expected_head=receipt.head),
                         replace(receipt, historical_retry=True))
