from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import json
import sqlite3
from threading import Barrier
import unittest

from . import completion_store as completion
from . import merge_admissions as merge
from . import test_context_merge_store as context_fixtures
from . import test_merge_admissions as refs


class CompletionStoreTests(unittest.TestCase):
    def setUp(self):
        self.context = context_fixtures.ContextMergeStoreTests()
        self.context.setUp()
        self.addCleanup(self.context.doCleanups)
        self.source = self.context.fenced_store()
        self.assertEqual(self.context.install(self.source).state, 'installed')
        self.routes = {}
        for owner, name, source, purpose, kind in (
            (merge.EXECUTION, 'execution', self.context.action.merge.work,
             'read Workspace work completion', 'WorkspaceWorkObligation'),
            (merge.RESOURCE, 'resource', self.context.action.merge.lease_use,
             'read Workspace Lease-use completion', 'WorkspaceLeaseUseObligation'),
        ):
            reader = refs.ref(owner, 'OperationActorRef', name + '-completion-reader')
            query = replace(
                self.context.request, reader=reader, purpose=purpose,
                handling=refs.ref(merge.HANDLING, 'DataHandlingDecision', name + '-context-read'),
                authorization=refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-context-read'),
            )
            original = completion.OutstandingObligation(refs.source(owner, kind, name + '-outstanding'), source)
            selection = completion.SettlementSelection(
                query, source, original.source,
                refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-apply-completion'),
            )
            read = completion.SettlementHistoryRequest(
                selection, reader, 'read original final Inbox receipt',
                refs.ref(merge.HANDLING, 'DataHandlingDecision', name + '-inbox-read'),
                refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', name + '-inbox-read'),
            )
            path = self.context.path.with_name(name + '.sqlite')
            self.routes[name] = (path, selection, read)
            self.open_store(name, create=True, original=original)

    def open_store(self, name, **changes):
        path, selection, history = self.routes[name]
        options = {'context': self.source, 'selection': selection, 'history': history}
        return completion.CompletionStore(path, **(options | changes))

    def apply(self, name):
        _, selection, _ = self.routes[name]
        return self.open_store(name).settle(
            merge.HistoryAdmission(selection.context_read, 'allowed'),
            completion.SettlementAuthorization(selection, 'authorized'),
        )

    def read(self, name):
        _, _, request = self.routes[name]
        return self.open_store(name).history(request, completion.SettlementHistoryAdmission(request, 'allowed'))

    def rows(self, name):
        path, _, _ = self.routes[name]
        with closing(sqlite3.connect(path)) as db:
            state = db.execute('SELECT state FROM completion_slot').fetchone()[0]
            inbox = db.execute('SELECT receipt, watermark, publication FROM completion_inbox').fetchall()
            return state, inbox

    def alter(self, name, query):
        path, _, _ = self.routes[name]
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute(query)

    def test_committed_completion_applies_to_both_owners_independently(self):
        self.assertEqual(self.context.consume().state, 'committed')
        context_rows = self.context.rows()
        self.assertEqual(self.apply('execution').state, 'settled')
        self.assertEqual(self.rows('resource'), ('outstanding', []))
        execution = self.read('execution')
        self.assertEqual(self.apply('resource').state, 'settled')
        resource = self.read('resource')
        self.assertEqual(execution.completion, resource.completion)
        self.assertEqual(execution.completion, self.context.receipt.source)
        self.assertEqual(execution.original_admission, self.context.action.merge.work)
        self.assertEqual(resource.original_admission, self.context.action.merge.lease_use)
        self.assertNotEqual(execution.digest, resource.digest)
        for name, receipt in (('execution', execution), ('resource', resource)):
            state, rows = self.rows(name)
            self.assertEqual(state, 'settled')
            (raw, watermark, publication), = rows
            self.assertEqual(json.loads(raw)['digest'], receipt.digest)
            self.assertEqual(json.loads(watermark)['route'], receipt.owner)
            self.assertEqual(json.loads(publication)['receipt'], receipt.digest)
            self.assertEqual(self.apply(name).reason, 'workspace-completion-already-settled')
            self.assertEqual(self.read(name), receipt)
            self.assertEqual(self.rows(name), (state, rows))
        self.assertEqual(self.context.rows(), context_rows)

    def test_absent_or_incomplete_context_publication_preserves_obligations(self):
        for name in self.routes:
            self.assertEqual(self.apply(name).state, 'unresolved')
            self.assertIsNone(self.read(name))
            self.assertEqual(self.rows(name), ('outstanding', []))
        self.assertEqual(self.context.consume().state, 'committed')
        self.context.alter("UPDATE context_merge SET publication = x'01'")
        for name in self.routes:
            self.assertEqual(self.apply(name).state, 'unresolved')
            self.assertEqual(self.rows(name), ('outstanding', []))

    def test_routes_refuse_swapped_and_denied_read_admission(self):
        self.assertEqual(self.context.consume().state, 'committed')
        _, work, _ = self.routes['execution']
        _, resource, _ = self.routes['resource']
        work_auth = completion.SettlementAuthorization(work, 'authorized')
        store = self.open_store('execution')
        for query in (merge.HistoryAdmission(resource.context_read, 'allowed'),
                      merge.HistoryAdmission(work.context_read, 'denied'), None):
            self.assertEqual(store.settle(query, work_auth).reason, 'workspace-history-read-admission')
            self.assertEqual(self.rows('execution'), ('outstanding', []))
        resource_read = replace(resource.context_read, purpose=work.context_read.purpose)
        wrong = replace(resource, context_read=resource_read)
        with self.assertRaisesRegex(ValueError, 'workspace-completion-selection'):
            self.open_store('resource', selection=wrong)
        for name, selected, rival in (('execution', work, resource), ('resource', resource, work)):
            changed = replace(selected, context_read=replace(selected.context_read, reader=rival.context_read.reader))
            _, _, history = self.routes[name]
            with self.subTest(destination=name):
                with self.assertRaisesRegex(ValueError, 'workspace-completion-selection'):
                    self.open_store(name, selection=changed, history=replace(history, selection=changed))
                with self.assertRaisesRegex(ValueError, 'workspace-completion-selection'):
                    self.open_store(name, history=replace(history, reader=rival.context_read.reader))
        self.assertEqual(self.apply('execution').state, 'settled')
        self.assertEqual(self.rows('resource'), ('outstanding', []))

    def test_settlement_requires_its_own_authorization_and_same_original_admission(self):
        self.assertEqual(self.context.consume().state, 'committed')
        _, work, history = self.routes['execution']
        _, resource, _ = self.routes['resource']
        source_read = merge.HistoryAdmission(work.context_read, 'allowed')
        store = self.open_store('execution')
        for decision in (
            completion.SettlementAuthorization(work, 'denied'),
            completion.SettlementAuthorization(resource, 'authorized'),
            completion.SettlementAuthorization(replace(work, authorization=work.context_read.authorization), 'authorized'),
        ):
            self.assertEqual(store.settle(source_read, decision).reason, 'workspace-completion-authorization')
            self.assertEqual(self.rows('execution'), ('outstanding', []))

        foreign = refs.source(merge.EXECUTION, merge.WORK, 'different-work')
        selected = replace(work, admission=foreign)
        other = completion.CompletionStore(
            self.context.path.with_name('foreign.sqlite'), context=self.source,
            selection=selected, history=replace(history, selection=selected), create=True,
            original=completion.OutstandingObligation(work.obligation, foreign),
        )
        blocked = other.settle(source_read, completion.SettlementAuthorization(selected, 'authorized'))
        self.assertEqual((blocked.state, blocked.reason), ('blocked', 'workspace-completion-admission'))
        self.assertEqual(self.rows('execution'), ('outstanding', []))

    def test_selected_obligation_cannot_override_the_local_original(self):
        self.assertEqual(self.context.consume().state, 'committed')
        for name, (_, selection, history) in self.routes.items():
            old = selection.obligation
            independent = completion.OutstandingObligation(old, selection.admission)
            other_obligation = refs.source(old.subject.issuer, old.subject.kind, name + '-unrelated')
            changed = replace(selection, obligation=other_obligation)
            path = self.context.path.with_name(name + '-wrong-obligation.sqlite')
            store = completion.CompletionStore(
                path, context=self.source, selection=changed, history=replace(history, selection=changed),
                create=True, original=independent,
            )
            outcome = store.settle(merge.HistoryAdmission(changed.context_read, 'allowed'),
                                   completion.SettlementAuthorization(changed, 'authorized'))
            self.assertEqual(outcome.state, 'unresolved')
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('SELECT state FROM completion_slot').fetchone(), ('outstanding',))
                self.assertEqual(db.execute('SELECT COUNT(*) FROM completion_inbox').fetchone(), (0,))
            self.assertEqual(self.apply(name).state, 'settled')

    def test_lost_second_route_rolls_back_and_can_recover_after_reopen(self):
        self.assertEqual(self.context.consume().state, 'committed')
        self.assertEqual(self.apply('execution').state, 'settled')
        first = self.rows('execution')
        self.alter('resource', """CREATE TRIGGER fail_slot BEFORE UPDATE OF state ON completion_slot
            BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
        self.assertEqual(self.apply('resource').state, 'unresolved')
        self.assertEqual(self.rows('resource'), ('outstanding', []))
        self.assertEqual(self.rows('execution'), first)
        self.alter('resource', 'DROP TRIGGER fail_slot')
        self.assertEqual(self.apply('resource').state, 'settled')
        self.assertEqual(self.rows('execution'), first)
        self.assertIsNotNone(self.read('resource'))

    def test_concurrent_deliveries_settle_once(self):
        self.assertEqual(self.context.consume().state, 'committed')
        start = Barrier(2, timeout=5)

        def deliver(_):
            start.wait()
            return self.apply('execution').state

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(deliver, range(2)), ['settled', 'blocked'])
        self.assertEqual(len(self.rows('execution')[1]), 1)
        self.assertEqual(self.rows('resource'), ('outstanding', []))

    def test_second_owner_reopens_with_current_proofs_and_recovers_original_receipt(self):
        self.assertEqual(self.context.consume().state, 'committed')
        self.assertEqual(self.apply('execution').state, 'settled')
        execution = self.read('execution')
        _, selected, history = self.routes['resource']
        original = self.open_store('resource')
        denied = merge.HistoryAdmission(selected.context_read, 'denied')
        self.assertEqual(original.settle(denied, completion.SettlementAuthorization(selected, 'authorized')).state,
                         'unresolved')
        self.assertEqual(self.rows('resource'), ('outstanding', []))
        current_read = replace(
            selected.context_read,
            handling=refs.ref(merge.HANDLING, 'DataHandlingDecision', 'current-resource-handling'),
            authorization=refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'current-resource-read'),
        )
        current = replace(
            selected, context_read=current_read,
            authorization=refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'current-resource-settle'),
        )
        current_history = replace(history, selection=current)
        refreshed = self.open_store('resource', selection=current, history=current_history)
        allowed = merge.HistoryAdmission(current_read, 'allowed')
        self.assertEqual(refreshed.settle(allowed, completion.SettlementAuthorization(selected, 'authorized')).state,
                         'unresolved')
        self.assertEqual(refreshed.settle(allowed, completion.SettlementAuthorization(current, 'authorized')).state,
                         'settled')
        receipt = refreshed.history(current_history, completion.SettlementHistoryAdmission(current_history, 'allowed'))
        self.assertEqual(receipt.authorization, current.authorization)
        self.assertEqual(receipt.context_handling, current_read.handling)
        self.assertEqual(receipt.context_authorization, current_read.authorization)
        self.assertEqual(self.read('resource'), receipt)
        for original_authorization in (receipt.authorization, receipt.context_authorization):
            reused = replace(history, authorization=original_authorization)
            reopened = self.open_store('resource', history=reused)
            self.assertIsNone(reopened.history(reused, completion.SettlementHistoryAdmission(reused, 'allowed')))
        self.assertEqual(self.read('execution'), execution)

    def test_history_requires_separate_current_admission_and_intact_commit(self):
        self.assertEqual(self.context.consume().state, 'committed')
        self.assertEqual(self.apply('execution').state, 'settled')
        store = self.open_store('execution')
        _, _, request = self.routes['execution']
        _, _, foreign = self.routes['resource']
        self.assertIsNone(store.history(request, completion.SettlementHistoryAdmission(request, 'denied')))
        self.assertIsNone(store.history(request, completion.SettlementHistoryAdmission(foreign, 'allowed')))
        changed = replace(request, purpose='use as a new admission')
        self.assertIsNone(store.history(changed, completion.SettlementHistoryAdmission(changed, 'allowed')))
        receipt = self.read('execution')
        self.assertEqual(receipt.predecessor, request.selection.obligation)
        refreshed = replace(
            request,
            handling=refs.ref(merge.HANDLING, 'DataHandlingDecision', 'refreshed-history-handling'),
            authorization=refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'refreshed-history-oad'),
        )
        reopened = self.open_store('execution', history=refreshed)
        self.assertEqual(
            reopened.history(refreshed, completion.SettlementHistoryAdmission(refreshed, 'allowed')),
            receipt,
        )
        self.assertIsNone(reopened.history(refreshed, completion.SettlementHistoryAdmission(request, 'allowed')))
        self.assertEqual(store.settle(None, completion.SettlementAuthorization(request.selection, 'authorized')).reason,
                         'workspace-history-read-admission')
        self.alter('execution', "UPDATE completion_inbox SET watermark = x'01'")
        self.assertIsNone(self.read('execution'))
        self.assertEqual(self.apply('execution').state, 'unresolved')
