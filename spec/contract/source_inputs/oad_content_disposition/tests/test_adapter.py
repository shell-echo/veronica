"""Synthetic content and real local SQLite snapshots, never real source authentication."""
import copy
from dataclasses import asdict
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

import adapter as a

b, local = a.b, a.local
# Reuse this exact pinned content module in the old fixture, avoiding a second
# import replacing the native codec's sys.modules entry and exception identity.
sys.modules['binding'] = b
helper = a.launcher.parent().parent().helpers()
fixture_path = a.launcher.OPERATION / 'tests/test_binding.py'
f = helper.load_checked('_ct307_original_content_fixtures', fixture_path,
                        a.launcher.EXPECTED['files_sha256'][str(fixture_path.relative_to(a.launcher.REPO))])
CTX = f.sha(b'independent owner-assigned authorization context, not a Grant key')
ERRORS = (a.Rejection, local.Rejection)


def bundle(outcome='authorized', revision='opaque-z', kind='ExecutionGrantSnapshot'):
    result = f.bundle(kind, outcome)
    result['decision']['identity'].update(namespace_owner=f.BP03, revision=revision)
    for request in (result['decision']['request'], result['selection']['expected_request'],
                    result['consumer']['authorization_context']):
        request['expected_current_predecessor']['identity']['namespace_owner'] = f.BP03
    selected = f.decision_ref(result['decision'])
    result['selection']['expected_oad'] = copy.deepcopy(selected)
    result['consumer']['oad'] = copy.deepcopy(selected)
    return result


def inspect(store, value, context=CTX):
    return a.inspect_current(store, *(f.wire(value[k]) for k in ('payload', 'decision', 'consumer')),
                             selection_raw=f.wire(value['selection']), expected_context=context)


def command(store, target, action='register', successor=None, key='register'):
    return f.wire(dict(encoding='veronica-oad-local-command-jcs-v1', context_digest=CTX, action=action,
                       idempotency=key, expected_cut=f.sha(store.snapshot()), target=target,
                       successor=successor, reason='independently chosen owner-local fixture transition'))


class ContentDispositionTests(unittest.TestCase):
    def store(self, connection=None, create=True):
        if connection is None:
            connection = sqlite3.connect(':memory:', isolation_level=None)
            self.addCleanup(connection.close)
        return local.LocalStore(connection, CTX, create=create)

    def test_three_native_outcomes_and_four_local_dispositions_are_independent(self):
        for outcome in ('authorized', 'denied', 'unresolved'):
            for disposition in ('unknown', 'no-local-restriction', 'restricted', 'superseded'):
                for kind in ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot'):
                    with self.subTest(outcome=outcome, disposition=disposition, kind=kind):
                        store, value = self.store(), bundle(outcome, kind=kind)
                        target = value['selection']['expected_oad']
                        if disposition != 'unknown':
                            store.apply(command(store, target))
                        if disposition == 'restricted':
                            store.apply(command(store, target, 'restrict', key='restrict'))
                        if disposition == 'superseded':
                            successor = bundle(outcome, revision='opaque-a', kind=kind)['selection']['expected_oad']
                            store.apply(command(store, target, 'supersede', successor, 'successor'))
                        before = store.connection.total_changes
                        result = inspect(store, value)
                        self.assertEqual(result.content.native_outcome, outcome)
                        self.assertEqual(result.local.disposition, disposition)
                        self.assertEqual(result.content.decision_digest, f.sha(f.wire(value['decision'])))
                        self.assertEqual(result.local.cut_digest, f.sha(store.snapshot()))
                        self.assertEqual(store.connection.total_changes, before)
                        self.assertFalse(store.connection.in_transaction)

    def test_no_positive_permission_or_journal_is_exposed(self):
        store, value = self.store(), bundle()
        store.apply(command(store, value['selection']['expected_oad']))
        other = bundle();other['decision']['identity']['local_identity'] = 'private-other-oad'
        store.apply(command(store, f.decision_ref(other['decision']), key='private-request'))
        result = inspect(store, value)
        self.assertEqual(set(asdict(result)), {'content', 'local', 'remaining_proofs'})
        self.assertEqual(set(asdict(result.local)), {'disposition', 'cut_digest'})
        for name in ('authorized', 'current', 'admitted', 'permission', 'consume', 'effect'):
            self.assertFalse(hasattr(result, name))
        for private in ('private-other-oad', 'private-request', 'expected_audit', 'publication', 'unsent'):
            self.assertNotIn(private, repr(result))
        self.assertEqual(result.remaining_proofs, a.UNPROVEN)
        self.assertTrue(set(b.UNPROVEN) <= set(result.remaining_proofs))

    def test_old_bytes_reread_observe_restriction_and_keep_old_result_historical(self):
        store, value = self.store(), bundle()
        target = value['selection']['expected_oad']
        store.apply(command(store, target))
        first = inspect(store, value)
        store.apply(command(store, target, 'restrict', key='restrict'))
        second = inspect(store, value)
        self.assertEqual(second.local.disposition, 'restricted')
        self.assertNotEqual(first.local.cut_digest, second.local.cut_digest)
        self.assertEqual(first.local.disposition, 'no-local-restriction')
        self.assertEqual(first.content, second.content)

    def test_historical_register_replay_does_not_restore_current(self):
        store, value = self.store(), bundle()
        target = value['selection']['expected_oad']
        original = command(store, target)
        receipt = store.apply(original)
        store.apply(command(store, target, 'restrict', key='restrict'))
        self.assertEqual(store.apply(original), receipt)
        self.assertEqual(inspect(store, value).local.disposition, 'restricted')

    def test_explicit_successor_not_revision_string_order_and_late_old_restriction(self):
        store, old, new = self.store(), bundle(revision='z-first'), bundle(revision='a-later')
        oldref, newref = old['selection']['expected_oad'], new['selection']['expected_oad']
        store.apply(command(store, oldref))
        store.apply(command(store, oldref, 'supersede', newref, 'next'))
        self.assertEqual(inspect(store, old).local.disposition, 'superseded')
        self.assertEqual(inspect(store, new).local.disposition, 'no-local-restriction')
        store.apply(command(store, oldref, 'restrict', key='late-old-restrict'))
        self.assertEqual(inspect(store, old).local.disposition, 'restricted')
        self.assertEqual(inspect(store, new).local.disposition, 'no-local-restriction')

    def test_unknown_new_revision_and_other_store_do_not_inherit_registration(self):
        store, value = self.store(), bundle()
        store.apply(command(store, value['selection']['expected_oad']))
        self.assertEqual(inspect(store, bundle(revision='unissued')).local.disposition, 'unknown')
        self.assertEqual(inspect(self.store(), value).local.disposition, 'unknown')

    def test_unchanged_whole_oad_ref_rejects_mutated_content_before_sql(self):
        store = self.store();statements = []
        store.connection.set_trace_callback(statements.append)
        for field in ('reason', 'outcome'):
            value = bundle();value['decision'][field] = 'changed' if field == 'reason' else 'denied'
            with self.subTest(field=field), self.assertRaises(ERRORS):inspect(store, value)
        self.assertEqual(statements, [])

    def test_jointly_reselected_same_version_cannot_rebind_registered_digest(self):
        store, value = self.store(), bundle()
        store.apply(command(store, value['selection']['expected_oad']))
        changed = bundle();changed['decision']['reason'] = 'changed entire OAD, same identity and revision'
        changed_ref = f.decision_ref(changed['decision'])
        changed['selection']['expected_oad'] = copy.deepcopy(changed_ref)
        changed['consumer']['oad'] = copy.deepcopy(changed_ref)
        with self.assertRaisesRegex(local.Rejection, 'requested-reference-rebind'):inspect(store, changed)

    def test_payload_consumer_and_independent_request_mismatches_precede_sql(self):
        store = self.store();statements = []
        store.connection.set_trace_callback(statements.append)
        for place in ('payload', 'consumer', 'selection'):
            value = bundle()
            target = value['payload'] if place == 'payload' else value['consumer']['payload'] if place == 'consumer' else value['selection']['expected_request']
            target['purpose'] = 'changed consumer or independent intent'
            with self.subTest(place=place), self.assertRaises(ERRORS):inspect(store, value)
        self.assertEqual(statements, [])

    def test_gap_remains_even_when_registered_and_local_unrestricted(self):
        store, value = self.store(), bundle()
        value['decision']['request']['source_cut'] = {'gap':'original source cut unavailable'}
        own = f.decision_ref(value['decision'])
        value['selection']['expected_oad'] = copy.deepcopy(own)
        value['consumer']['oad'] = copy.deepcopy(own)
        store.apply(command(store, own))
        result = inspect(store, value)
        self.assertFalse(result.content.content_matches)
        self.assertTrue(result.content.declared_gaps)
        self.assertEqual(result.local.disposition, 'no-local-restriction')
        self.assertEqual(value['decision']['request']['source_cut'], {'gap':'original source cut unavailable'})

    def test_gap_does_not_hide_known_content_conflict(self):
        value = bundle();value['consumer']['authorization_context']['source_cut'] = {'gap':'unavailable'}
        value['consumer']['payload']['purpose'] = 'known conflict'
        with self.assertRaises(ERRORS):inspect(self.store(), value)

    def test_independent_context_and_exact_store_type_reject_before_sql(self):
        store = self.store();statements = []
        store.connection.set_trace_callback(statements.append)
        for context in (f.sha(b'different owner-assigned context'), None, True, 'current'):
            with self.subTest(context=context), self.assertRaises(ERRORS):inspect(store, bundle(), context)
        for fake in (None, {}, object()):
            with self.assertRaises(ERRORS):inspect(fake, bundle())
        self.assertEqual(statements, [])

    def test_other_namespace_is_not_silently_rewritten_to_local_namespace(self):
        value = bundle();value['decision']['identity']['namespace_owner'] = 'other namespace owner'
        for request in (value['decision']['request'], value['selection']['expected_request'],
                        value['consumer']['authorization_context']):
            request['expected_current_predecessor']['identity']['namespace_owner'] = 'other namespace owner'
        own = f.decision_ref(value['decision'])
        value['selection']['expected_oad'] = copy.deepcopy(own);value['consumer']['oad'] = copy.deepcopy(own)
        with self.assertRaises(ERRORS):inspect(self.store(), value)
        self.assertEqual(value['decision']['identity']['namespace_owner'], 'other namespace owner')

    def test_closed_canonical_bytes_and_frame_resource_refusal_precede_sql(self):
        store, value = self.store(), bundle();statements = []
        store.connection.set_trace_callback(statements.append)
        good = [f.wire(value[k]) for k in ('payload', 'decision', 'consumer', 'selection')]
        for index in range(4):
            for raw in (b'x' * 65537, good[index] + b' ', b'{"a":1,"a":2}', bytearray(good[index])):
                frames = good.copy();frames[index] = raw
                with self.subTest(index=index, size=len(raw)), self.assertRaises(ERRORS):
                    a.inspect_current(store, *frames[:3], selection_raw=frames[3], expected_context=CTX)
        self.assertEqual(statements, [])

    def test_unrelated_corrupt_history_is_not_hidden_by_target_selection(self):
        store, value = self.store(), bundle()
        store.apply(command(store, value['selection']['expected_oad']))
        other = bundle();other['decision']['identity']['local_identity'] = 'other'
        store.apply(command(store, f.decision_ref(other['decision']), key='other'))
        store.connection.execute('UPDATE main.local_events SET event=? WHERE sequence=2', (b'[]',))
        with self.assertRaises(ERRORS):inspect(store, value)
        self.assertFalse(store.connection.in_transaction)

    def test_missing_committed_suffix_is_not_a_new_unrestricted_cut(self):
        store, value = self.store(), bundle();own = value['selection']['expected_oad']
        store.apply(command(store, own));store.apply(command(store, own, 'restrict', key='restrict'))
        store.connection.execute('DELETE FROM main.local_events WHERE sequence=2')
        with self.assertRaises(ERRORS):inspect(store, value)

    def test_unsafe_isolation_refuses_without_domain_mutation(self):
        store, value = self.store(), bundle();before = store.connection.total_changes
        store.connection.execute('PRAGMA read_uncommitted=ON')
        with self.assertRaisesRegex(local.Rejection, 'unsafe-read-isolation'):inspect(store, value)
        self.assertEqual(store.connection.total_changes, before)

    def test_disk_read_only_connection_observes_later_commits_without_writes(self):
        with tempfile.TemporaryDirectory(prefix='.ct307-', dir=a.launcher.ROOT) as directory:
            path = Path(directory) / 'owner.sqlite'
            writer_db = sqlite3.connect(path, isolation_level=None)
            self.addCleanup(writer_db.close)
            writer = self.store(writer_db);value = bundle();target = value['selection']['expected_oad']
            writer.apply(command(writer, target))
            reader_db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, isolation_level=None)
            self.addCleanup(reader_db.close)
            reader = self.store(reader_db, create=False)
            self.assertEqual(inspect(reader, value).local.disposition, 'no-local-restriction')
            writer.apply(command(writer, target, 'restrict', key='restrict'))
            self.assertEqual(inspect(reader, value).local.disposition, 'restricted')
            self.assertEqual(reader_db.total_changes, 0)
            reader_db.close();writer_db.close()

    def test_wal_concurrent_commit_cannot_turn_one_cut_into_future_validity(self):
        with tempfile.TemporaryDirectory(prefix='.ct307-', dir=a.launcher.ROOT) as directory:
            path = Path(directory) / 'owner.sqlite'
            writer_db = sqlite3.connect(path, isolation_level=None);self.addCleanup(writer_db.close)
            writer_db.execute('PRAGMA journal_mode=WAL')
            writer = self.store(writer_db);value = bundle();target = value['selection']['expected_oad']
            raw = writer.apply(command(writer, target))
            reader_db = sqlite3.connect(path, isolation_level=None);self.addCleanup(reader_db.close)
            reader = self.store(reader_db, create=False);commits = []
            def restrict(sql):
                if sql.startswith('SELECT COUNT') and not commits:
                    commits.append(writer.apply(command(writer, target, 'restrict', key='concurrent')))
            reader_db.set_trace_callback(restrict)
            first = inspect(reader, value);reader_db.set_trace_callback(None)
            self.assertEqual(len(commits), 1)
            self.assertEqual(first.local.disposition, 'no-local-restriction')
            self.assertEqual(first.local.cut_digest, f.sha(raw))
            self.assertEqual(inspect(reader, value).local.disposition, 'restricted')
            reader_db.close();writer_db.close()
