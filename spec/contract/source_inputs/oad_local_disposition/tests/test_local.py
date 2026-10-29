"""Synthetic owner-local tests, never authenticated source-service or operation tests."""
import copy
import sqlite3
import tempfile
from pathlib import Path
import threading
import unittest

import local as m

CTX = m.digest(b'independently chosen synthetic original authorization context')


def ref(name='decision', revision='opaque-first'):
    return dict(type='OperationAuthorizationDecision', authority=m.AUTHORITY,
                identity=dict(space='OperationAuthorizationDecision', namespace_owner=m.AUTHORITY,
                              local_identity=name, revision=revision), digest=m.digest((name + revision).encode()))


def connection(path=':memory:', **kwargs):
    return sqlite3.connect(path, isolation_level=None, **kwargs)


def command(store, action='register', *, target=None, successor=None, key='one'):
    return m.encode('Command', dict(encoding='veronica-oad-local-command-jcs-v1', context_digest=CTX,
        action=action, idempotency=key, expected_cut=m.digest(store.snapshot()), target=target or ref(),
        successor=successor, reason='synthetic independently accepted owner-local update'))


class LocalTests(unittest.TestCase):
    def setUp(self):
        self.db = connection()
        self.addCleanup(self.db.close)
        self.store = m.LocalStore(self.db, CTX, create=True)

    def test_owner_production_and_local_consumer(self):
        before = self.store.snapshot()
        self.assertEqual(self.store.check_current(before, ref()).disposition, 'unknown')
        result = self.store.apply(command(self.store))
        self.assertEqual(result, self.store.snapshot())
        self.assertEqual(self.store.check_current(result, ref()).disposition, 'no-local-restriction')
        event = m.decode('Cut', result)['events'][0]
        self.assertEqual(event['intent']['state'], 'unsent')
        self.assertEqual(event['request_digest'], m.digest(m.encode('Command', event['request'])))
        self.assertFalse(hasattr(self.store.check_current(result, ref()), 'authorized'))

    def test_restriction_does_not_change_native_outcome_or_restore(self):
        first = self.store.apply(command(self.store))
        current = self.store.apply(command(self.store, 'restrict', key='restriction'))
        self.assertEqual(self.store.check_current(current, ref()).disposition, 'restricted')
        with self.assertRaises(m.Rejection):
            self.store.check_current(first, ref())
        # The historical cut remains its historical knowledge, never proof of no future restriction.
        self.assertEqual(m.verify_cut(first, expected_context=CTX, expected_cut=m.digest(first), requested=ref()).disposition,
                         'no-local-restriction')

    def test_successor_uses_explicit_relation_not_revision_order(self):
        self.store.apply(command(self.store, target=ref(revision='z-first')))
        nxt = ref(revision='a-later')
        raw = self.store.apply(command(self.store, 'supersede', target=ref(revision='z-first'), successor=nxt, key='next'))
        self.assertEqual(self.store.check_current(raw, ref(revision='z-first')).disposition, 'superseded')
        self.assertEqual(self.store.check_current(raw, nxt).disposition, 'no-local-restriction')
        self.store.apply(command(self.store, 'restrict', target=ref(revision='z-first'), key='late-old-restriction'))
        self.assertEqual(self.store.check_current(self.store.snapshot(), ref(revision='z-first')).disposition, 'restricted')

    def test_exact_retry_is_historical_receipt(self):
        q = command(self.store)
        first = self.store.apply(q)
        self.store.apply(command(self.store, 'restrict', key='later'))
        current = self.store.snapshot()
        self.assertEqual(self.store.apply(q), first)
        self.assertEqual(self.store.snapshot(), current)
        with self.assertRaises(m.Rejection):
            self.store.check_current(self.store.apply(q), ref())

    def test_idempotency_conflict_and_stale_predecessor_are_atomic(self):
        stale = command(self.store, target=ref('other'), key='other')
        q = command(self.store)
        self.store.apply(q)
        before = self.store.snapshot()
        for bad in [stale, m.encode('Command', dict(m.decode('Command', q), reason='different payload'))]:
            with self.assertRaises(m.Rejection):
                self.store.apply(bad)
            self.assertEqual(self.store.snapshot(), before)

    def test_missing_target_competing_successor_and_cycles_reject(self):
        with self.assertRaises(m.Rejection):
            self.store.apply(command(self.store, 'restrict'))
        self.store.apply(command(self.store))
        nxt = ref('next')
        self.store.apply(command(self.store, 'supersede', successor=nxt, key='next'))
        for target, successor in [(ref(), ref('competing')), (nxt, ref()), (nxt, nxt)]:
            before = self.store.snapshot()
            with self.assertRaises(m.Rejection):
                self.store.apply(command(self.store, 'supersede', target=target, successor=successor, key='bad'))
            self.assertEqual(before, self.store.snapshot())

    def test_identity_version_digest_rebinding_and_unrelated_version_reject(self):
        self.store.apply(command(self.store))
        for v in [dict(ref(), digest=m.digest(b'other bytes')), ref(revision='unrelated')]:
            with self.assertRaises(m.Rejection):
                self.store.apply(command(self.store, target=v, key='bad'))
        with self.assertRaises(m.Rejection):
            self.store.check_current(self.store.snapshot(), dict(ref(), digest=m.digest(b'forgery')))

    def test_omission_reorder_and_resealed_history_do_not_match_current(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restrict'))
        actual = m.decode('Cut', self.store.snapshot())
        for mutate in [lambda v:v['events'].pop(), lambda v:v['events'].reverse()]:
            v = copy.deepcopy(actual)
            mutate(v)
            with self.assertRaises(m.Rejection):
                self.store.check_current(m.encode('Cut', v), ref())
        # Self-consistency and a self-selected digest cannot hide an in-cut restriction from this owner.
        historical = dict(actual, events=actual['events'][:1])
        raw = m.encode('Cut', historical)
        self.assertEqual(m.verify_cut(raw, expected_context=CTX, expected_cut=m.digest(raw), requested=ref()).disposition,
                         'no-local-restriction')
        with self.assertRaises(m.Rejection):
            self.store.check_current(raw, ref())

    def test_each_event_integrity_binding_is_checked(self):
        raw = self.store.apply(command(self.store))
        original = m.decode('Cut', raw)
        mutations = [lambda v:v['events'][0].update(sequence=2),
                     lambda v:v['events'][0].update(request_digest=m.digest(b'wrong')),
                     lambda v:v['events'][0]['intent'].update(event_digest=m.digest(b'wrong')),
                     lambda v:v['events'][0]['request'].update(expected_cut=m.digest(b'wrong')),
                     lambda v:v['events'][0]['request'].update(context_digest=m.digest(b'wrong'))]
        for mutate in mutations:
            v = copy.deepcopy(original)
            mutate(v)
            bad = m.encode('Cut', v)
            with self.assertRaises(m.Rejection):
                m.verify_cut(bad, expected_context=CTX, expected_cut=m.digest(bad), requested=ref())

    def test_context_and_original_authority_are_exact(self):
        raw = self.store.apply(command(self.store))
        with self.assertRaises(m.Rejection):
            m.verify_cut(raw, expected_context=m.digest(b'other'), expected_cut=m.digest(raw), requested=ref())
        with self.assertRaises(m.Rejection):
            m.LocalStore(self.db, m.digest(b'other'))
        for bad in [dict(ref(), authority='Data Handling Authority'), dict(ref(), type='AgentRunCapabilityGrant')]:
            with self.assertRaises(m.Rejection):
                m.encode('Ref', bad)

    def test_closed_schema_and_canonical_parse(self):
        q = m.decode('Command', command(self.store))
        for extra in ['authenticated', 'authorized', 'current', 'source_trust', 'gate']:
            with self.assertRaises(m.Rejection):
                m.encode('Command', dict(q, **{extra:True}))
        for raw in [b' ' + command(self.store), b'\xef\xbb\xbf' + command(self.store), b'{}', b' '*65537,
                    b'{"encoding":1,"encoding":2}', command(self.store).replace(b'"one"', b'"latest"')]:
            with self.assertRaises(m.Rejection):
                m.decode('Command', raw)
        v = m.decode('Cut', self.store.apply(command(self.store)))
        for n in [True, 1.0]:
            bad = copy.deepcopy(v)
            bad['events'][0]['sequence'] = n
            with self.assertRaises(m.Rejection):
                m.encode('Cut', bad)

    def test_no_alias_mutation_changes_owner_state(self):
        raw = self.store.apply(command(self.store))
        value = m.decode('Cut', raw)
        value['events'].clear()
        self.assertEqual(self.store.snapshot(), raw)
        requested = ref()
        self.store.check_current(raw, requested)
        requested['identity']['revision'] = 'mutated'
        self.assertEqual(self.store.snapshot(), raw)

    def test_failed_insert_rolls_back_complete_event_and_intent(self):
        before = self.store.snapshot()
        self.db.execute("CREATE TRIGGER fail_insert BEFORE INSERT ON local_events BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.apply(command(self.store))
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.store.snapshot(), before)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM local_events').fetchone()[0], 0)
        self.db.execute('DROP TRIGGER fail_insert')
        self.store.apply(command(self.store))

    def test_store_corruption_is_not_repaired_or_guessed(self):
        self.store.apply(command(self.store))
        event = self.db.execute('SELECT event FROM local_events').fetchone()[0]
        for bad in [b'[]', event[:-1], event.replace(b'"unsent"', b'"sent"')]:
            self.db.execute('UPDATE local_events SET event=?', (bad,))
            with self.assertRaises(m.Rejection):
                self.store.snapshot()
            self.db.execute('UPDATE local_events SET event=?', (event,))

    def test_missing_committed_suffix_is_not_a_new_current_cut(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        self.db.execute('DELETE FROM local_events WHERE sequence=2')
        with self.assertRaises(m.Rejection):
            self.store.snapshot()
        with self.assertRaises(m.Rejection):
            m.LocalStore(self.db, CTX)

    def test_anchor_update_failure_rolls_back_inserted_event_and_intent(self):
        before = self.store.snapshot()
        self.db.execute("CREATE TRIGGER fail_anchor BEFORE UPDATE ON local_meta BEGIN SELECT RAISE(ABORT, 'synthetic anchor failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.apply(command(self.store))
        self.assertEqual(self.store.snapshot(), before)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM local_events').fetchone()[0], 0)

    def test_budget_failure_preserves_previous_state(self):
        for i in range(64):
            self.store.apply(command(self.store, target=ref('d'+str(i)), key='q'+str(i)))
        before = self.store.snapshot()
        with self.assertRaises(m.Rejection):
            self.store.apply(command(self.store, target=ref('extra'), key='extra'))
        self.assertEqual(self.store.snapshot(), before)

    def test_restart_reads_persisted_state_and_intents(self):
        with tempfile.TemporaryDirectory(prefix='veronica-ct184-') as d:
            path = str(Path(d)/'local.sqlite')
            db = connection(path)
            try:
                store = m.LocalStore(db, CTX, create=True)
                raw = store.apply(command(store))
            finally:
                db.close()
            db = connection(path)
            try:
                store = m.LocalStore(db, CTX)
                self.assertEqual(store.snapshot(), raw)
                self.assertEqual(store.check_current(raw, ref()).disposition, 'no-local-restriction')
                with self.assertRaises(m.Rejection):
                    m.LocalStore(db, CTX, create=True)
            finally:
                db.close()

    def test_sqlite_concurrent_writers_accept_one_expected_cut(self):
        with tempfile.TemporaryDirectory(prefix='veronica-ct184-') as d:
            path = str(Path(d)/'local.sqlite')
            db = connection(path)
            store = m.LocalStore(db, CTX, create=True)
            commands = [command(store, target=ref(str(i)), key=str(i)) for i in range(2)]
            db.close()
            barrier = threading.Barrier(2)
            results = []
            def writer(raw):
                conn = connection(path, timeout=3)
                try:
                    source = m.LocalStore(conn, CTX)
                    barrier.wait(timeout=5)
                    try:
                        results.append(source.apply(raw))
                    except m.Rejection as error:
                        results.append(error)
                finally:
                    conn.close()
            workers = [threading.Thread(target=writer, args=(raw,)) for raw in commands]
            for w in workers:w.start()
            for w in workers:w.join(timeout=10)
            self.assertFalse(any(w.is_alive() for w in workers))
            self.assertEqual(sum(type(r) is bytes for r in results), 1)
            self.assertEqual(sum(isinstance(r, m.Rejection) for r in results), 1)
            db = connection(path)
            try:
                self.assertEqual(len(m.decode('Cut', m.LocalStore(db, CTX).snapshot())['events']), 1)
            finally:
                db.close()


if __name__ == '__main__':
    unittest.main()
