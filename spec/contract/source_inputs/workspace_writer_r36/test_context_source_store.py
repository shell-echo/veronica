from contextlib import closing
from dataclasses import asdict, replace
import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from . import content_safety_store as safety
from . import context_source_store as store
from . import merge_admissions as merge
from . import safety_source_access as reads
from . import test_context_disclosure as disclosure_fixtures
from . import test_content_safety_store as safety_fixtures
from . import test_merge_admissions as refs


class ContextSourceStoreTests(unittest.TestCase):
    def setUp(self):
        case = self.case = disclosure_fixtures.ContextDisclosureTests()
        case.setUp()
        self.query = query = case.query
        self.scope = query.action.merge.request
        self.binding = reads._encode('workspace-context-source-v1', {
            'scope': asdict(self.scope), 'environment': asdict(query.environment),
            'endpoint': asdict(query.destination),
        })
        self.payload = reads.context_contribution_payload(*case.bp01[query])

    def populate(self, db):
        # Load the independently produced owner data without using the reader.
        db.execute('CREATE TABLE bp01_context_current (binding BLOB, cut BLOB)')
        db.execute('CREATE TABLE bp01_context_records (binding BLOB, cut BLOB, payload BLOB)')
        initial = self.record(db, 'r1', self.payload)
        db.execute('INSERT INTO bp01_context_current VALUES (?, ?)', (self.binding, self.cut_bytes(initial)))
        return initial

    def record(self, db, revision, payload):
        cut = replace(refs.ref(merge.CONTEXT, 'SourceCut', 'bp01-snapshot'), revision=revision,
                      digest='sha256:' + hashlib.sha256(payload).hexdigest())
        db.execute('INSERT INTO bp01_context_records VALUES (?, ?, ?)', (self.binding, self.cut_bytes(cut), payload))
        return cut

    @staticmethod
    def cut_bytes(cut):
        return reads._encode('workspace-context-source-cut', asdict(cut))

    def reader(self, path):
        return store.ContextSourceStore(path, scope=self.scope, environment=self.query.environment,
                                        endpoint=self.query.destination)

    def open_store(self, *, wal=False):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name, 'bp01.db')
        db = sqlite3.connect(path, isolation_level=None)
        self.addCleanup(db.close)
        if wal:
            self.assertEqual(db.execute('PRAGMA journal_mode=wal').fetchone(), ('wal',))
        cut = self.populate(db)
        return path, db, self.reader(path), cut

    @staticmethod
    def disclosure(cut):
        return merge.Source(refs.ref(merge.CONTEXT, 'SourceDisclosureDecision', 'bp01-disclosure'), cut)

    def replace_current(self, db, cut):
        db.execute('UPDATE main.bp01_context_current SET cut = ? WHERE binding = ?',
                   (self.cut_bytes(cut), self.binding))

    def test_file_reopens_read_only_and_rejects_replaced_or_revoked_cut(self):
        path, original, source, first = self.open_store()
        original.close()
        self.assertEqual(source.read_payload(self.query, self.disclosure(first)), self.payload)
        with closing(sqlite3.connect(path, isolation_level=None)) as writer:
            writer.execute('BEGIN IMMEDIATE')
            second = self.record(writer, 'r2', self.payload)
            self.replace_current(writer, second)
            self.assertEqual(source.read_payload(self.query, self.disclosure(first)), self.payload)
            writer.execute('COMMIT')
            with self.assertRaisesRegex(ValueError, 'source-current'):
                source.read_payload(self.query, self.disclosure(first))
            self.assertEqual(source.read_payload(self.query, self.disclosure(second)), self.payload)
            writer.execute('DELETE FROM bp01_context_current')
            self.assertEqual(writer.execute('SELECT count(*) FROM bp01_context_records').fetchone(), (2,))
            with self.assertRaisesRegex(ValueError, 'source-current'):
                source.read_payload(self.query, self.disclosure(second))

    def test_exact_source_scope_and_ordered_references(self):
        _, _, source, cut = self.open_store()
        other = replace(self.query.action.merge.request, idempotency='other-merge')
        changed_action = replace(self.query.action, merge=replace(self.query.action.merge, request=other))
        variants = (
            replace(self.query, action=changed_action),
            replace(self.query, environment=replace(self.query.environment, revision='foreign')),
            replace(self.query, destination=replace(self.query.destination, revision='foreign')),
            replace(self.query, reader=replace(self.query.reader, revision='foreign')),
            replace(self.query, targets=self.query.targets[:1] + self.query.targets[1:][::-1]),
        )
        for query in variants:
            with self.subTest(query=query), self.assertRaisesRegex(ValueError, 'source-(query|payload)'):
                source.read_payload(query, self.disclosure(cut))
        with self.assertRaisesRegex(ValueError, 'source-current'):
            source.read_payload(self.query, self.disclosure(replace(cut, revision='another-cut')))
        self.assertEqual(source.read_payload(self.query, self.disclosure(cut)), self.payload)

    def test_duplicate_current_or_observation_rows_fail_closed(self):
        _, db, source, cut = self.open_store()
        db.execute('INSERT INTO bp01_context_current SELECT * FROM bp01_context_current')
        with self.assertRaisesRegex(ValueError, 'source-current'):
            source.read_payload(self.query, self.disclosure(cut))
        db.execute('DELETE FROM bp01_context_current WHERE rowid = 2')
        db.execute('INSERT INTO bp01_context_records SELECT * FROM bp01_context_records')
        with self.assertRaisesRegex(ValueError, 'source-current'):
            source.read_payload(self.query, self.disclosure(cut))

    def test_bytes_are_bounded_and_bound_to_the_exact_source_cut(self):
        _, db, source, cut = self.open_store()
        for payload in (b'{}', 'text instead of a blob', b'x' * (store.MAX_PAYLOAD_BYTES + 1)):
            with self.subTest(length=len(payload)):
                db.execute('UPDATE bp01_context_records SET payload = ?', (payload,))
                with self.assertRaisesRegex(ValueError, 'source-integrity'):
                    source.read_payload(self.query, self.disclosure(cut))
        db.execute('DELETE FROM bp01_context_records')
        with self.assertRaisesRegex(ValueError, 'source-integrity'):
            source.read_payload(self.query, self.disclosure(cut))

    def test_valid_outer_digest_does_not_replace_record_validation(self):
        _, db, source, _ = self.open_store()
        context, state, contributions = self.case.bp01[self.query]
        first, *rest = contributions
        wrong_head = replace(first, head=replace(first.head, revision='wrong-head'))
        payloads = (
            reads.context_contribution_payload(context, state, (wrong_head, *rest)),
            reads.context_contribution_payload(context, 'unknown', contributions),
            reads.context_contribution_payload(context, state, contributions[::-1]),
            b' ' + self.payload,
        )
        for index, payload in enumerate(payloads):
            cut = self.record(db, str(index + 2), payload)
            self.replace_current(db, cut)
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'source-payload'):
                source.read_payload(self.query, self.disclosure(cut))

    def test_wal_cursor_on_another_connection_cannot_pin_the_sources_read(self):
        path, writer, source, first = self.open_store(wal=True)
        self.record(writer, 'retained', self.payload)
        with closing(sqlite3.connect(path, isolation_level=None)) as other:
            with closing(other.execute('SELECT cut FROM bp01_context_records')) as held:
                self.assertEqual(held.fetchone(), (self.cut_bytes(first),))
                self.assertFalse(other.in_transaction)
                second = self.record(writer, 'r2', self.payload)
                self.replace_current(writer, second)
                pinned = other.execute('SELECT cut FROM bp01_context_current').fetchone()
                self.assertEqual(pinned, (self.cut_bytes(first),))
                with self.assertRaisesRegex(ValueError, 'source-current'):
                    source.read_payload(self.query, self.disclosure(first))
                self.assertEqual(source.read_payload(self.query, self.disclosure(second)), self.payload)

    def test_missing_file_is_never_created_by_the_reader(self):
        path, _, _, cut = self.open_store()
        missing = path.with_name('missing.db')
        with self.assertRaisesRegex(OSError, 'source-unavailable'):
            self.reader(missing).read_payload(self.query, self.disclosure(cut))
        self.assertFalse(missing.exists())

    def durable_access(self, source, current_cut, *, read_safety=None, after_read=None):
        authority = self.case.sources

        def admission(query):
            records = authority.admission(query)
            if type(query) is not reads.ContextReadRequest:
                return records
            record = records[-1]
            changed = replace(record, source=replace(record.source, cut=current_cut()))
            trust = authority.read_trust(merge.CONTEXT, query)
            proof = authority.sign(trust.material, reads.admission_message(query, 'disclosure', changed, trust))
            return (*records[:-1], replace(changed, proof=proof))

        def resolve(query, disclosure):
            if type(query) is reads.ContextReadRequest:
                return source.read_payload(query, disclosure)
            if read_safety is not None:
                return read_safety(query)
            return authority.evidence_payloads[disclosure.subject.issuer]

        def read_source(query, disclosure, current, checkpoint):
            payload = resolve(query, disclosure)
            response = reads.ReadResponse(disclosure, current, checkpoint, payload, b'')
            trust = authority.read_trust(disclosure.subject.issuer, query)
            proof = authority.sign(trust.material, reads.source_message(query, response, trust))
            if after_read is not None:
                after_read(query)
            return replace(response, proof=proof)

        def confirm(check):
            return self.case.confirm_source(check, resolve(check.request, check.disclosure))

        return replace(authority.access, read_admission=admission, read_source=read_source, confirm_source=confirm)

    def test_protected_merge_reads_the_database_and_rejects_the_old_cut_or_unavailable_store(self):
        _, db, source, admitted_cut = self.open_store()
        access = self.durable_access(source, lambda: admitted_cut)
        self.assertEqual(self.case.compare(safety_reads=access).state, 'revalidated')
        db.execute('UPDATE bp01_context_records SET payload = ?', (b'{}',))
        self.case.assert_read_unresolved(safety_reads=access)
        db.execute('UPDATE bp01_context_records SET payload = ?', (self.payload,))
        second = self.record(db, 'r2', self.payload)
        self.replace_current(db, second)
        self.case.assert_read_unresolved(safety_reads=access)
        admitted_cut = second
        self.assertEqual(self.case.compare(safety_reads=access).state, 'revalidated')
        db.execute('DROP TABLE bp01_context_current')
        self.case.assert_read_unresolved(safety_reads=access)

    def test_each_durable_source_can_drift_after_successful_initial_reads(self):
        for changed_owner in (merge.CONTEXT, safety.OWNER):
            with self.subTest(owner=changed_owner):
                path, db, source, cut = self.open_store()
                authority = safety_fixtures.ContentSafetyStoreTests()
                authority.setUp()
                self.addCleanup(authority.doCleanups)
                safety_path = path.with_name('safety.db')
                _, writer = authority.open_store(safety_path)
                first = writer.apply('initial', **authority.command(), predecessor=None)
                prior = self.case.fixture.handling_predicates[-1]
                selected = replace(prior, selection=replace(prior.selection, source=first.source))

                def read_safety(query):
                    uri = safety_path.as_uri() + '?mode=ro'
                    with closing(sqlite3.connect(uri, uri=True, isolation_level=None)) as connection:
                        store = safety.ContentSafetyStore(connection, scope=authority.scope, identity=authority.identity)
                        return store.read_head_payload(query)

                def compare(access):
                    return self.case.fixture.compare_content_safety(
                        selected, rebind=True, require_context_disclosure=True, safety_reads=access,
                    )

                def change_after_second_read(query):
                    if type(query) is reads.ContextReadRequest:
                        return
                    if changed_owner == merge.CONTEXT:
                        self.replace_current(db, self.record(db, 'r2', self.payload))
                    else:
                        writer.apply('deny', **authority.command('r2', outcome='denied'), predecessor=first.source.subject)

                steady = self.durable_access(source, lambda: cut, read_safety=read_safety)
                self.assertEqual(compare(steady).state, 'revalidated')
                self.case.confirmations.clear()
                during = self.durable_access(source, lambda: cut, read_safety=read_safety,
                                             after_read=change_after_second_read)
                result = compare(during)
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-safety-source-reads'))
                confirmed = [check.disclosure.subject.issuer for check in self.case.confirmations]
                self.assertEqual(confirmed, [] if changed_owner == merge.CONTEXT else [merge.CONTEXT])
