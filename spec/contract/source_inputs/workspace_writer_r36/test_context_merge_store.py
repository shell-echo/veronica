from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier, Event
import unittest

from . import endpoint_order as order
from . import merge_admissions as merge
from .context_merge_store import ContextMergeStore
from . import test_endpoint_authority as authority_fixtures
from . import test_merge_admissions as refs


class ContextMergeStoreTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'context.sqlite'
        self.authority = authority_fixtures.EndpointAuthorityTests()
        self.authority.setUp()
        fixture = self.authority.fixture
        self.action = fixture.action
        selected = self.action.merge
        merged = replace(selected.request.expected_head, revision='merged-revision')
        outcome = merge.MergeOutcome(selected.request, selected.assignment, selected.work, selected.lease_use, merged)
        subject = refs.ref(merge.CONTEXT, merge.RECEIPT, 'committed-merge')
        source = merge.Source(replace(subject, digest=merge.outcome_digest(outcome)),
                              refs.ref(merge.CONTEXT, 'SourceCut', 'merge-commit-cut'))
        self.receipt = merge.MergeReceipt(source, outcome)
        self.request = merge.HistoryRequest(
            source, selected.request, selected.request.actor, 'recover committed merge',
            refs.ref(merge.HANDLING, 'DataHandlingDecision', 'history-handling'),
            refs.ref(merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'history-authorized'),
        )
        self.history_admission = merge.HistoryAdmission(self.request, 'allowed')
        self.store = self.open_store(create=True)
        self.original_slot, _ = self.rows()

    def open_store(self, **changes):
        return ContextMergeStore(self.path, **({'action': self.action, 'receipt': self.receipt} | changes))

    def rows(self):
        with closing(sqlite3.connect(self.path)) as db:
            slot = db.execute('SELECT head, assignment FROM context_slot').fetchone()
            commits = db.execute('SELECT claim, receipt, publication FROM context_merge').fetchall()
            return slot, commits

    def alter(self, sql, arguments=()):
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db:
            db.execute(sql, arguments)

    def consume(self, store=None, *, omit=None, **changes):
        fixture = self.authority.fixture
        options = dict(
            fence=fixture.endpoint.fence, installations=fixture.endpoint.installations,
            authorization=fixture.authorization, decision=fixture.decision, applicability=fixture.applicability,
            predicates=fixture.predicates, context=fixture.context, context_observation=fixture.context_observation,
            handling_selection=fixture.handling_selection, classifications=fixture.classifications,
            handling_predicates=fixture.handling_predicates, safety_evidence=fixture.safety_evidence,
            safety_reads=self.authority.context.access, endpoint_access=self.authority.access,
        )
        if omit is not None:
            del options[omit]
        return (store or self.store).consume(self.action, *fixture.records, **(options | changes))

    def test_commit_members_and_lost_response_recover_after_reopen(self):
        self.consume()
        slot, commits = self.rows()
        self.assertEqual(slot[1], 'consumed')
        self.assertEqual(json.loads(slot[0])['revision'], self.receipt.outcome.merged.revision)
        (claim, raw_receipt, raw_publication), = commits
        self.assertEqual(claim, self.action.merge.request.idempotency)
        self.assertEqual(json.loads(raw_receipt)['source']['subject']['digest'], self.receipt.source.subject.digest)
        publication = json.loads(raw_publication)
        self.assertEqual(publication['receipt'], json.loads(raw_receipt)['source'])
        self.assertEqual(publication['execution'], json.loads(raw_receipt)['outcome']['work'])
        self.assertEqual(publication['resource'], json.loads(raw_receipt)['outcome']['lease_use'])

        reopened = self.open_store()
        retry = self.consume(reopened)
        self.assertEqual((retry.state, retry.reason), ('blocked', 'workspace-assignment-consumed'))
        self.assertIsNone(retry.historical_receipt)
        self.assertEqual(reopened.revoke(self.action.merge.assignment).state, 'blocked')
        history = reopened.history(self.request, self.history_admission)
        self.assertEqual((history.state, history.historical_receipt), ('historical', self.receipt))
        self.assertFalse(history.mutation_granted)
        self.assertEqual(self.rows(), (slot, commits))

    def test_revoke_first_blocks_even_with_positive_original_proofs(self):
        selected = self.action.merge.assignment
        stale = replace(selected, cut=replace(selected.cut, revision='stale-cut'))
        self.assertEqual(self.store.revoke(stale).state, 'blocked')
        self.assertEqual(self.store.revoke(selected).state, 'revoked')
        blocked = self.consume(self.open_store())
        self.assertEqual((blocked.state, blocked.reason), ('blocked', 'workspace-assignment-revoked'))
        self.assertEqual(self.authority.checks, [])
        self.assertEqual(self.rows(), ((self.original_slot[0], 'revoked'), []))

    def test_local_head_change_fails_before_any_source_reads(self):
        changed_head = self.original_slot[0].replace(b'"revision":"r1"', b'"revision":"intervening"')
        self.assertNotEqual(changed_head, self.original_slot[0])
        self.alter('UPDATE context_slot SET head = ?', (changed_head,))
        self.assertEqual(self.consume().reason, 'workspace-merge-head')
        self.assertEqual(self.authority.context.sources.calls, [])
        self.assertEqual(self.rows(), ((changed_head, 'active'), []))

    def test_required_current_inputs_fail_closed(self):
        fixtures = self.authority.fixture
        for fields in (
            {'endpoint_access': None},
            {'safety_reads': None},
            {'endpoint_access': replace(self.authority.access, observe=lambda check: None)},
            {'decision': replace(fixtures.decision, outcome='denied')},
        ):
            with self.subTest(fields=fields):
                self.assertIn(self.consume(**fields).state, ('blocked', 'unresolved'))
                self.assertEqual(self.rows(), (self.original_slot, []))

    def test_missing_keyword_evidence_stays_unresolved(self):
        for field, reason in (('fence', 'workspace-fence-coverage'),
                              ('context_observation', 'workspace-context-inputs'),
                              ('endpoint_access', 'workspace-merge-store-endpoint')):
            with self.subTest(field=field):
                result = self.consume(omit=field)
                self.assertEqual((result.state, result.reason), ('unresolved', reason))
                self.assertEqual(self.rows(), (self.original_slot, []))
        self.assertEqual(self.consume().state, 'committed')

    def test_fault_after_commit_members_rolls_back_and_reopens(self):
        self.alter("""CREATE TRIGGER fail_head BEFORE UPDATE OF head ON context_slot
            BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
        self.assertEqual(self.consume().state, 'unresolved')
        self.assertEqual(self.rows(), (self.original_slot, []))
        self.assertEqual(self.open_store().history(self.request, self.history_admission).state, 'unresolved')
        self.alter('DROP TRIGGER fail_head')
        self.assertEqual(self.consume(self.open_store()).state, 'committed')

    def test_two_writers_produce_one_commit(self):
        start = Barrier(2, timeout=5)

        def attempt():
            writer = self.open_store()
            start.wait()
            return self.consume(writer).state

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: attempt(), range(2)))
        self.assertCountEqual(outcomes, ['committed', 'blocked'])
        self.assertEqual(len(self.rows()[1]), 1)

    def test_revoke_waits_for_the_merge_transaction_to_finish(self):
        entered = Event()
        release = Event()
        revoking = Event()

        def pause_verification(check):
            entered.set()
            if not release.wait(5):
                raise TimeoutError('merge test did not release verifier')
            return self.authority.observe(check)

        def revoke():
            revoking.set()
            return self.open_store().revoke(self.action.merge.assignment)

        with ThreadPoolExecutor(max_workers=2) as pool:
            access = replace(self.authority.access, observe=pause_verification)
            writing = pool.submit(self.consume, endpoint_access=access)
            try:
                self.assertTrue(entered.wait(5))
                with closing(sqlite3.connect(self.path, timeout=0)) as db:
                    with self.assertRaisesRegex(sqlite3.OperationalError, 'database is locked'):
                        db.execute('BEGIN IMMEDIATE')
                revocation = pool.submit(revoke)
                self.assertTrue(revoking.wait(5))
            finally:
                release.set()
            self.assertEqual(writing.result().state, 'committed')
            self.assertEqual(revocation.result().reason, 'workspace-assignment-consumed')

    def test_history_requires_matching_current_read_admission_and_complete_commit(self):
        self.assertEqual(self.consume().state, 'committed')
        reader = self.open_store()
        denied = replace(self.history_admission, state='denied')
        self.assertEqual(reader.history(self.request, denied).state, 'unresolved')
        changed_source = replace(self.receipt.source, cut=replace(self.receipt.source.cut, revision='different'))
        changed = replace(self.request, source=changed_source)
        self.assertEqual(reader.history(changed, merge.HistoryAdmission(changed, 'allowed')).state, 'unresolved')
        self.alter('UPDATE context_merge SET publication = ?', (b'incomplete',))
        self.assertEqual(reader.history(self.request, self.history_admission).state, 'unresolved')

    def fenced_store(self):
        self.path = self.path.with_name('fenced.sqlite')
        self.store = self.open_store(create=True, require_local_fence=True)
        return self.store

    def install(self, store, *, previous=None, **changes):
        target = self.authority.fixture.endpoint
        current = replace(target.installations[0], **changes)
        fence = replace(target.fence, generation=current.generation, token=current.token,
                        acknowledgements=(order.Acknowledgement(current.source, current.sequence), None))
        return store.install_fence(current, fence=fence, predecessor=previous)

    def later_installation(self):
        first = self.authority.fixture.endpoint.installations[0]
        return dict(
            generation=first.generation + 1,
            token='successor-fence',
            source=replace(first.source, subject=replace(first.source.subject, revision='fence-revision-2')),
            sequence=self.action.sequence + 1,
        )

    def test_current_local_installation_required_in_addition_to_all_endpoint_proofs(self):
        store = self.fenced_store()
        self.assertEqual(self.consume().reason, 'workspace-local-fence-missing')
        self.assertEqual(self.authority.checks, [])
        self.assertEqual(self.install(store).state, 'installed')
        fixture = self.authority.fixture.endpoint
        first, second = fixture.installations
        forged = replace(first, sequence=first.sequence - 1)
        fence = replace(fixture.fence, acknowledgements=(
            order.Acknowledgement(forged.source, forged.sequence), fixture.fence.acknowledgements[1],
        ))
        self.assertEqual(self.consume(fence=fence, installations=(forged, second)).reason,
                         'workspace-local-fence-observation')
        self.assertEqual(self.consume(installations=(first,)).reason, 'workspace-fence-coverage')
        self.assertEqual(self.rows(), (self.original_slot, []))
        self.assertEqual(self.consume().state, 'committed')

    def test_installed_successor_blocks_delayed_command_even_with_old_proofs(self):
        store = self.fenced_store()
        first = self.authority.fixture.endpoint.installations[0]
        self.assertEqual(self.install(store).state, 'installed')
        self.assertEqual(self.install(store, previous=first, **self.later_installation()).state, 'installed')
        reopened = self.open_store(require_local_fence=True)
        result = self.consume(reopened)
        self.assertEqual((result.state, result.reason), ('blocked', 'workspace-local-fenced-action'))
        self.assertEqual(self.authority.checks, [])
        self.assertEqual(self.consume(self.open_store()).reason, 'workspace-merge-store-unavailable')
        self.assertEqual(self.rows(), (self.original_slot, []))

    def test_installation_requires_exact_predecessor_and_monotonic_successor(self):
        store = self.fenced_store()
        first = self.authority.fixture.endpoint.installations[0]
        later = self.later_installation()
        self.assertEqual(self.install(store).state, 'installed')
        self.assertEqual(self.install(store, **later).reason, 'workspace-local-fence-predecessor')
        for fields in (
            {'token': 'foreign-predecessor'},
            {'generation': float(first.generation)},
            {'generation': True},
            {'sequence': float(first.sequence)},
        ):
            with self.subTest(predecessor=fields):
                stale = replace(first, **fields)
                self.assertEqual(self.install(store, previous=stale, **later).reason,
                                 'workspace-local-fence-predecessor')
        for changes in (
            {'generation': first.generation},
            {'sequence': first.sequence},
            {'token': first.token},
            {'source': first.source},
        ):
            with self.subTest(changes=changes):
                candidate = self.install(store, previous=first, **(later | changes))
                self.assertEqual(candidate.reason, 'workspace-local-fence-successor')
        self.assertEqual(self.install(store, previous=first,
                                      **(later | {'source': replace(later['source'], cut=first.source.subject)})).state,
                         'unresolved')
        self.assertEqual(self.consume().state, 'committed')
        self.assertEqual(self.install(store, previous=first,
                                      **(later | {'sequence': self.action.sequence})).reason,
                         'workspace-local-fence-commit-order')
        self.assertEqual(self.install(store, previous=first, **later).state, 'installed')

    def test_failed_fence_installation_leaves_prior_watermark(self):
        store = self.fenced_store()
        first = self.authority.fixture.endpoint.installations[0]
        self.assertEqual(self.install(store).state, 'installed')
        self.alter("""CREATE TRIGGER fail_fence AFTER UPDATE ON context_fence
            BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
        result = self.install(store, previous=first, **self.later_installation())
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-local-fence-unavailable'))
        self.assertEqual(self.consume(self.open_store(require_local_fence=True)).state, 'committed')

    def test_damaged_watermark_blocks_new_installation_and_action(self):
        store = self.fenced_store()
        first = self.authority.fixture.endpoint.installations[0]
        self.assertEqual(self.install(store).state, 'installed')
        self.alter("UPDATE context_fence SET digest = 'not-the-installation-digest'")
        self.assertEqual(self.install(store, previous=first, **self.later_installation()).state, 'unresolved')
        self.assertEqual(self.consume().state, 'unresolved')
        self.alter('DELETE FROM context_fence')
        self.assertEqual(self.install(store).state, 'unresolved')
        self.assertEqual(self.consume().state, 'unresolved')
        self.assertEqual(self.rows(), (self.original_slot, []))

    def test_merge_first_serializes_installation_and_preserves_history(self):
        store = self.fenced_store()
        first = self.authority.fixture.endpoint.installations[0]
        self.assertEqual(self.install(store).state, 'installed')
        entered, release, attempting = Event(), Event(), Event()

        def pause_verification(check):
            entered.set()
            if not release.wait(5):
                raise TimeoutError('merge test did not release verifier')
            return self.authority.observe(check)

        def install_later():
            attempting.set()
            return self.install(store, previous=first, **self.later_installation())

        with ThreadPoolExecutor(max_workers=2) as pool:
            access = replace(self.authority.access, observe=pause_verification)
            merging = pool.submit(self.consume, endpoint_access=access)
            try:
                self.assertTrue(entered.wait(5))
                with closing(sqlite3.connect(self.path, timeout=0)) as db:
                    with self.assertRaisesRegex(sqlite3.OperationalError, 'database is locked'):
                        db.execute('BEGIN IMMEDIATE')
                installing = pool.submit(install_later)
                self.assertTrue(attempting.wait(5))
            finally:
                release.set()
            self.assertEqual(merging.result().state, 'committed')
            self.assertEqual(installing.result().state, 'installed')

        reopened = self.open_store(require_local_fence=True)
        self.assertEqual(self.consume(reopened).reason, 'workspace-assignment-consumed')
        history = reopened.history(self.request, self.history_admission)
        self.assertEqual((history.state, history.historical_receipt), ('historical', self.receipt))
        self.assertFalse(history.mutation_granted)
        self.assertEqual(len(self.rows()[1]), 1)
