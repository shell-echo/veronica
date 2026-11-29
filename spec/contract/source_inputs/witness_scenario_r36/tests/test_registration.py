"""Synthetic owner-local SQLite transactions, not actual Scenario service cases."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import registration as r
import test_native as fixture


def key_wire(key):
    return dict(authority=key.authority,identity=dict(space=key.identity.space,namespace_owner=key.identity.namespace_owner,local_identity=key.identity.local_identity))


def initial_checkpoint(key):
    raw=fixture.f.canonical(dict(profile='scenario-registration-local-v1',key=key_wire(key),receipts=[]))
    return r.Checkpoint(key,0,fixture.f.sha(raw))


class RegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.NativeTests.setUpClass();cls.f=fixture.NativeTests();cls.one=cls.f.arguments()
        cls.key=cls.one['expected_key'];cls.zero=initial_checkpoint(cls.key)
        cls.context=fixture.f.sha(b'independently selected authorization-context claim')
        cls.two=cls.version('0');cls.three=cls.version('Z')

    @classmethod
    def version(cls,token):
        root=deepcopy(cls.f.root);frames=list(cls.f.branches);root['identity']['revision']=token
        for index,raw in enumerate(tuple(frames)):
            branch=fixture.json.loads(raw);branch['scenario_identity']['revision']=token
            fixture.fixtures.refresh_entry(root,frames,index,branch)
        raw,rows=fixture.fixtures.wire(root)
        ref=replace(cls.one['expected_ref'],revision=token,digest=fixture.f.sha(raw))
        return dict(raw=raw,branch_contents=tuple(frames),row_contents=rows,expected_raw=raw,
                    expected_branches=tuple(frames),expected_rows=rows,expected_ref=ref,
                    expected_key=cls.key,actual_key=cls.key,known_claims=())

    def db(self,path=':memory:'):
        db=sqlite3.connect(path,isolation_level=None);self.addCleanup(db.close);return db

    def store(self,db=None):
        return r.LocalStore(self.db() if db is None else db,self.key,self.zero,create=True)

    def register(self,store,request='request-one',native=None,context=None):
        return store.register(request,self.context if context is None else context,native_inputs=self.one if native is None else native)

    def counts(self,db):
        return {name:db.execute('SELECT COUNT(*) FROM main.'+name).fetchone()[0] for name in r.TABLES if name!='scenario_meta'}

    def test_native_fact_claim_request_and_both_obligations_commit_together(self):
        store=self.store();out=self.register(store);db=store.connection
        self.assertEqual(self.counts(db),dict(scenario_facts=1,scenario_members=46,scenario_claims=1,scenario_requests=1,scenario_publication=1,scenario_expected_audit=1))
        self.assertEqual(db.execute('SELECT root FROM main.scenario_facts').fetchone(),(self.one['raw'],))
        self.assertEqual(db.execute('SELECT revision,digest FROM main.scenario_claims').fetchone(),('one',self.one['expected_ref'].digest))
        body=fixture.json.loads(out.receipt)
        self.assertEqual(body['key'],key_wire(self.key));self.assertEqual(body['action'],'register');self.assertEqual(body['request'],'request-one')
        self.assertEqual(body['publication']['state'],'unsent');self.assertEqual(body['expected_audit']['state'],'pending')
        self.assertEqual(body['expected_audit']['destination_authority'],'Audit Append Authority')
        self.assertEqual(store.checkpoint(),out.checkpoint);self.assertFalse(out.historical_retry)
        self.assertFalse(db.in_transaction)

    def test_two_opaque_versions_under_same_key_coexist_without_current_head(self):
        store=self.store();self.register(store);self.register(store,'request-two',self.two)
        self.assertEqual(set(store.connection.execute('SELECT revision FROM main.scenario_claims')),{('one',),('0',)})
        self.assertEqual(store.checkpoint().sequence,2)
        self.assertFalse(any('current' in name or 'head' in name for name, in store.connection.execute("SELECT name FROM main.sqlite_master WHERE type='table'")))

    def test_exact_retry_after_later_registration_returns_only_original_history(self):
        store=self.store();first=self.register(store);later=self.register(store,'request-two',self.two)
        before=self.counts(store.connection);retry=self.register(store)
        self.assertEqual(retry.receipt,first.receipt);self.assertEqual(retry.checkpoint,first.checkpoint);self.assertTrue(retry.historical_retry)
        self.assertEqual(store.checkpoint(),later.checkpoint);self.assertEqual(self.counts(store.connection),before)

    def test_request_namespace_is_independent_of_payload_or_context(self):
        store=self.store();first=self.register(store)
        for native,context in [(self.two,self.context),(self.one,fixture.f.sha(b'another-context'))]:
            with self.subTest(context=context),self.assertRaises(r.s.Rejection):self.register(store,native=native,context=context)
        self.assertEqual(store.checkpoint(),first.checkpoint)

    def test_permanent_claim_conflict_or_different_request_duplicate_version_rejects(self):
        store=self.store();first=self.register(store)
        with self.assertRaises(r.s.Rejection):self.register(store,'new-request')
        changed=deepcopy(self.f.root);changed['sampling']['seeds'][0]=20
        raw,rows=fixture.fixtures.wire(changed);args=dict(self.one,raw=raw,expected_raw=raw,row_contents=rows,expected_rows=rows,
                                                       expected_ref=replace(self.one['expected_ref'],digest=fixture.f.sha(raw)))
        with self.assertRaises(r.s.Rejection):self.register(store,'conflicting-request',args)
        self.assertEqual(store.checkpoint(),first.checkpoint)

    def test_key_substitution_or_unknown_checkpoint_never_reinitializes_store(self):
        store=self.store();out=self.register(store);other=replace(self.key,identity=replace(self.key.identity,local_identity='other'))
        with self.assertRaises(r.s.Rejection):r.LocalStore(store.connection,other,out.checkpoint)
        with self.assertRaises(r.s.Rejection):r.LocalStore(self.db(),self.key,None,create=True)
        empty=self.db()
        with self.assertRaises(r.s.Rejection):r.LocalStore(empty,self.key,out.checkpoint,create=True)
        self.assertEqual(empty.execute('SELECT name FROM main.sqlite_master').fetchall(),[])
        with self.assertRaises(r.s.Rejection):r.LocalStore(self.db(),self.key,out.checkpoint)

    def test_foreign_nonempty_database_is_not_claimed_or_cleaned(self):
        db=self.db();db.execute('CREATE TABLE user_data (x TEXT)');db.execute("INSERT INTO user_data VALUES ('keep')")
        with self.assertRaises(r.s.Rejection):r.LocalStore(db,self.key,self.zero,create=True)
        self.assertEqual(db.execute('SELECT x FROM user_data').fetchall(),[('keep',)])

    def test_failure_at_each_atomic_member_rolls_back_every_previous_insert(self):
        for denied in ('scenario_facts','scenario_members','scenario_claims','scenario_requests','scenario_publication','scenario_expected_audit','scenario_meta'):
            with self.subTest(denied=denied):
                store=self.store();db=store.connection
                def authorizer(action,table,*unused):
                    return sqlite3.SQLITE_DENY if table==denied and action in (sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE) else sqlite3.SQLITE_OK
                db.set_authorizer(authorizer)
                try:
                    with self.assertRaises(sqlite3.DatabaseError):self.register(store)
                finally:db.set_authorizer(None)
                self.assertEqual(store.checkpoint(),self.zero);self.assertTrue(all(n==0 for n in self.counts(db).values()));self.assertFalse(db.in_transaction)

    def test_mid_member_failure_rolls_back_fact_and_partial_members(self):
        store=self.store();db=store.connection
        db.execute("CREATE TRIGGER main.test_abort BEFORE INSERT ON scenario_members WHEN NEW.kind='branch' AND NEW.ordinal=2 BEGIN SELECT RAISE(ABORT,'synthetic member failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.register(store)
        self.assertEqual(store.checkpoint(),self.zero);self.assertTrue(all(n==0 for n in self.counts(db).values()))

    def test_recovery_requires_independent_checkpoint_and_retains_pending_obligations(self):
        store=self.store();out=self.register(store)
        reopened=r.LocalStore(store.connection,self.key,out.checkpoint)
        self.assertEqual(reopened.checkpoint(),out.checkpoint)
        self.assertEqual(store.connection.execute('SELECT state FROM main.scenario_publication').fetchall(),[('unsent',)])
        self.assertEqual(store.connection.execute('SELECT destination,state FROM main.scenario_expected_audit').fetchall(),[('Audit Append Authority','pending')])
        with self.assertRaises(r.s.Rejection):r.LocalStore(store.connection,self.key,self.zero)

    def test_missing_fact_claim_member_request_or_obligation_never_guessed_repaired(self):
        for table in ('scenario_facts','scenario_members','scenario_claims','scenario_requests','scenario_publication','scenario_expected_audit'):
            store=self.store();out=self.register(store);db=store.connection
            db.execute('DELETE FROM main.'+table)
            with self.subTest(table=table),self.assertRaises((r.s.Rejection,r.n.n.b.Rejection)):r.LocalStore(db,self.key,out.checkpoint)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM main.'+table).fetchone()[0],0)

    def test_resealed_empty_local_store_cannot_satisfy_nonempty_independent_checkpoint(self):
        store=self.store();out=self.register(store);db=store.connection
        for table in r.TABLES-{'scenario_meta'}:db.execute('DELETE FROM main.'+table)
        db.execute('UPDATE main.scenario_meta SET sequence=0,checkpoint=?',(self.zero.digest,))
        with self.assertRaises(r.s.Rejection):r.LocalStore(db,self.key,out.checkpoint)

    def test_changed_or_reordered_native_member_fails_before_database_mutation(self):
        store=self.store()
        for field in ('branch_contents','row_contents','expected_branches','expected_rows'):
            args=dict(self.one);args[field]=tuple(reversed(args[field]))
            with self.subTest(field=field),self.assertRaises(r.n.n.b.Rejection):self.register(store,native=args)
        self.assertEqual(store.checkpoint(),self.zero)

    def test_total_storage_budget_failure_rolls_back_candidate(self):
        store=self.store();one=self.register(store)
        first_bytes=sum(map(len,(self.one['raw'],)+self.one['branch_contents']+self.one['row_contents']))
        second_bytes=sum(map(len,(self.two['raw'],)+self.two['branch_contents']+self.two['row_contents']))
        with patch.object(r,'MAX_BYTES',first_bytes+second_bytes-1):
            with self.assertRaises(r.s.Rejection):self.register(store,'request-two',self.two)
        self.assertEqual(store.checkpoint(),one.checkpoint);self.assertEqual(store.connection.execute('SELECT COUNT(*) FROM main.scenario_facts').fetchone()[0],1)

    def test_oversized_persisted_blob_rejects_before_json_materialization(self):
        store=self.store();self.register(store)
        store.connection.execute('UPDATE main.scenario_publication SET receipt=?',(b'X'*65537,))
        with patch.object(r.c,'parse_json',wraps=r.c.parse_json) as parse:
            with self.assertRaises(r.s.Rejection):store.checkpoint()
        self.assertEqual(parse.call_count,0)

    def test_text_with_nul_cannot_bypass_persisted_blob_budget(self):
        for table,column in (('scenario_facts','root'),('scenario_members','raw'),
                             ('scenario_requests','payload'),('scenario_requests','receipt'),
                             ('scenario_publication','receipt'),('scenario_expected_audit','receipt')):
            with self.subTest(table=table,column=column):
                store=self.store();self.register(store)
                store.connection.execute('UPDATE main.'+table+' SET '+column+'=?',('\0'+'X'*65537,))
                traces=[];store.connection.set_trace_callback(traces.append)
                with self.assertRaises((r.s.Rejection,r.n.n.b.Rejection)):store.checkpoint()
                self.assertNotIn('SELECT authority_key,sequence,checkpoint FROM main.scenario_meta',traces)

    def test_all_metadata_fields_are_checked_before_snapshot_materialization(self):
        for table,column,value in (('scenario_meta','checkpoint','\0'+'X'*65537),
                                   ('scenario_meta','sequence','\0'+'X'*65537),
                                   ('scenario_members','ordinal','\0'+'X'*65537),
                                   ('scenario_claims','revision','\0'+'X'*65537),
                                   ('scenario_requests','request_id','\0'+'X'*65537)):
            with self.subTest(table=table,column=column):
                store=self.store();self.register(store)
                store.connection.execute('UPDATE main.'+table+' SET '+column+'=?'+(' WHERE ordinal=0' if column=='ordinal' else ''),(value,))
                traces=[];store.connection.set_trace_callback(traces.append)
                with self.assertRaises((r.s.Rejection,r.n.n.b.Rejection)):store.checkpoint()
                self.assertNotIn('SELECT authority_key,sequence,checkpoint FROM main.scenario_meta',traces)

    def test_multibyte_text_at_original_character_limit_remains_valid(self):
        store=self.store();request='界'*200
        first=self.register(store,request)
        recovered=r.LocalStore(store.connection,self.key,first.checkpoint)
        self.assertEqual(self.register(recovered,request).receipt,first.receipt)

    def test_unsafe_isolation_synchronous_or_journal_stops_before_writes(self):
        for setting in ('read_uncommitted=1','synchronous=OFF','journal_mode=OFF'):
            store=self.store();db=store.connection;db.execute('PRAGMA '+setting)
            with self.subTest(setting=setting),self.assertRaises(r.s.Rejection):self.register(store)
            self.assertTrue(all(n==0 for n in self.counts(db).values()))

    def test_temporary_meta_table_cannot_impersonate_main_store(self):
        store=self.store();out=self.register(store)
        store.connection.execute('CREATE TEMP TABLE scenario_meta (authority_key BLOB,sequence INTEGER,checkpoint TEXT)')
        store.connection.execute("INSERT INTO temp.scenario_meta VALUES (X'00',99,'fake')")
        self.assertEqual(store.checkpoint(),out.checkpoint)

    def test_strict_request_context_checkpoint_types_and_frozen_outputs(self):
        store=self.store()
        for request,context in [('',self.context),('bad\nrequest',self.context),('e\u0301',self.context),('ok','bad-digest')]:
            with self.subTest(request=request),self.assertRaises(r.s.Rejection):self.register(store,request,context=context)
        for checkpoint in (replace(self.zero,sequence=True),replace(self.zero,digest='bad'),replace(self.zero,sequence=-1)):
            with self.assertRaises(r.s.Rejection):r.LocalStore(store.connection,self.key,checkpoint)
        out=self.register(store)
        with self.assertRaises(FrozenInstanceError):out.checkpoint.sequence=10
        for field in ('source_authenticated','source_current','read_authorized','use_authorized','witness_execution','witness_passed','gate_passed'):self.assertFalse(getattr(out,field))
        self.assertTrue(out.unresolved)

    def test_wal_disk_reopen_and_response_loss_preserve_historical_outcome(self):
        scratch=r.n.n.launcher.REPO/'plans/contract_foundation/.checks/ct321-20261117/test-scratch'
        scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            path=Path(directory)/'owned.sqlite';db=sqlite3.connect(path,isolation_level=None)
            try:
                self.assertEqual(db.execute('PRAGMA journal_mode=WAL').fetchone(),('wal',))
                store=self.store(db);first=self.register(store);second=self.register(store,'two',self.two)
            finally:db.close()
            db=sqlite3.connect(path,isolation_level=None)
            try:
                store=r.LocalStore(db,self.key,second.checkpoint);retry=self.register(store)
                self.assertEqual(retry.receipt,first.receipt);self.assertTrue(retry.historical_retry)
                self.assertEqual(store.checkpoint(),second.checkpoint)
            finally:db.close()
        scratch.rmdir()

    def test_recover_lost_response_on_read_only_connection(self):
        scratch = r.n.n.launcher.REPO / 'plans/contract_foundation/.checks'
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct437-', dir=scratch) as directory:
            path = Path(directory) / 'scenario.sqlite'
            db = sqlite3.connect(path, isolation_level=None)
            try:
                store = self.store(db)
                first = self.register(store)
                later = self.register(store, 'later-request', self.two)
            finally:
                db.close()
            reader = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, isolation_level=None)
            try:
                store = r.LocalStore(reader, self.key, later.checkpoint)
                counts = self.counts(reader)
                ref = self.one['expected_ref']
                outcome = store.recover_registration(later.checkpoint, 'request-one', ref, self.context)
                self.assertEqual(outcome, replace(first, historical_retry=True))
                self.assertTrue(outcome.unresolved)
                for flag in ('source_authenticated', 'source_current', 'read_authorized', 'use_authorized',
                             'witness_execution', 'witness_passed', 'gate_passed'):
                    self.assertFalse(getattr(outcome, flag))
                self.assertEqual(self.counts(reader), counts)
                self.assertEqual(store.checkpoint(), later.checkpoint)
                self.assertFalse(reader.in_transaction)

                event = fixture.json.loads(first.receipt)['publication']['event']
                receipt_digest = fixture.f.sha(first.receipt)
                for _ in range(2):
                    pending = store.recover_pending_publication(later.checkpoint, event, receipt_digest)
                    self.assertEqual(pending.event, event)
                    self.assertEqual(pending.registration_receipt, first.receipt)
                self.assertEqual(self.counts(reader), counts)
                self.assertEqual(store.checkpoint(), later.checkpoint)
                self.assertFalse(reader.in_transaction)
            finally:
                reader.close()

    def test_recover_requires_exact_checkpoint_request_ref_and_context(self):
        store = self.store()
        out = self.register(store)
        ref = self.one['expected_ref']
        other_identity = replace(ref.identity, local_identity='other')
        cases = (
            (None, 'request-one', ref, self.context, 'checkpoint-key'),
            (self.zero, 'request-one', ref, self.context, 'independent-recovery-checkpoint'),
            (out.checkpoint, 'unknown-request', ref, self.context, 'unknown-recovery-request'),
            (out.checkpoint, 'request-one', self.two['expected_ref'], self.context, 'idempotency-payload-conflict'),
            (out.checkpoint, 'request-one', replace(ref, digest=fixture.f.sha(b'changed')), self.context,
             'idempotency-payload-conflict'),
            (out.checkpoint, 'request-one', replace(ref, identity=other_identity), self.context, 'writer-key'),
            (out.checkpoint, 'request-one', ref, fixture.f.sha(b'changed'), 'idempotency-payload-conflict'),
        )
        counts = self.counts(store.connection)
        for checkpoint, request, actual_ref, context, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(r.s.Rejection, reason):
                store.recover_registration(checkpoint, request, actual_ref, context)
        self.assertEqual(store.checkpoint(), out.checkpoint)
        self.assertEqual(self.counts(store.connection), counts)

    def test_recover_requires_complete_history_even_for_an_earlier_request(self):
        store = self.store()
        self.register(store)
        later = self.register(store, 'later-request', self.two)
        store.connection.execute(
            'DELETE FROM main.scenario_expected_audit WHERE event = ?',
            (fixture.json.loads(later.receipt)['expected_audit']['event'],),
        )
        with self.assertRaisesRegex(r.s.Rejection, 'expected-audit'):
            store.recover_registration(later.checkpoint, 'request-one', self.one['expected_ref'], self.context)
        self.assertFalse(store.connection.in_transaction)

    def test_recover_pending_publication_requires_exact_checkpoint_event_and_receipt(self):
        store = self.store()
        first = self.register(store)
        second = self.register(store, 'later-request', self.two)
        event = fixture.json.loads(first.receipt)['publication']['event']
        other_event = fixture.json.loads(second.receipt)['publication']['event']
        receipt_digest = fixture.f.sha(first.receipt)
        unknown_digest = fixture.f.sha(b'unknown reference')
        drifted_checkpoint = replace(second.checkpoint, digest=unknown_digest)
        cases = (
            (None, event, receipt_digest, 'checkpoint-key'),
            (first.checkpoint, event, receipt_digest, 'independent-recovery-checkpoint'),
            (drifted_checkpoint, event, receipt_digest, 'independent-recovery-checkpoint'),
            (second.checkpoint, unknown_digest, receipt_digest, 'unknown-publication-obligation'),
            (second.checkpoint, other_event, receipt_digest, 'publication-recovery-receipt'),
            (second.checkpoint, event, fixture.f.sha(second.receipt), 'publication-recovery-receipt'),
            (second.checkpoint, 'latest', receipt_digest, 'publication-recovery-digest-format'),
            (second.checkpoint, event, True, 'publication-recovery-digest-format'),
        )
        for checkpoint, selected_event, digest, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(r.s.Rejection, reason):
                store.recover_pending_publication(checkpoint, selected_event, digest)
        self.assertEqual(store.checkpoint(), second.checkpoint)
        self.assertFalse(store.connection.in_transaction)

    def test_recover_pending_publication_rejects_incomplete_store(self):
        store = self.store()
        first = self.register(store)
        second = self.register(store, 'later-request', self.two)
        event = fixture.json.loads(first.receipt)['publication']['event']
        missing_event = fixture.json.loads(second.receipt)['publication']['event']
        store.connection.execute('DELETE FROM main.scenario_publication WHERE event=?', (missing_event,))
        with self.assertRaisesRegex(r.s.Rejection, 'durable-publication'):
            store.recover_pending_publication(second.checkpoint, event, fixture.f.sha(first.receipt))
        self.assertFalse(store.connection.in_transaction)


if __name__=='__main__':unittest.main()
