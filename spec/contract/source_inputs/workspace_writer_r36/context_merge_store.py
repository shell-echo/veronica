"""Local transaction fixture for one selected Context Workspace merge."""

from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
import sqlite3

from . import endpoint_authority
from . import endpoint_order
from . import merge_admissions as merge
from . import merge_preconditions
from .handling_coverage import _encode


class ContextMergeStore:
    """Serialize consumption and revocation of one initialized assignment."""

    def __init__(self, path, *, action, receipt, create=False):
        if (type(create) is not bool or not endpoint_order._action(action, 'pending') or action.receipt is not None
                or type(receipt) is not merge.MergeReceipt or not merge._outcome(receipt.outcome)
                or not merge._source(receipt.source, merge.CONTEXT, merge.RECEIPT)):
            raise ValueError('workspace-merge-store-selection')
        selected = action.merge
        outcome = receipt.outcome
        if ((outcome.merge, outcome.assignment, outcome.work, outcome.lease_use) !=
                (selected.request, selected.assignment, selected.work, selected.lease_use)
                or receipt.source.subject.digest != merge.outcome_digest(outcome)):
            raise ValueError('workspace-merge-store-receipt')

        self._uri = Path(path).resolve().as_uri()
        self._action = action
        self._receipt = receipt
        self._head = _encode(asdict(selected.request.expected_head))
        self._merged_head = _encode(asdict(outcome.merged))
        self._binding = _encode({
            'format': 'r36-workspace-context-merge-v1',
            'action': asdict(action),
            'receipt': asdict(receipt.source),
        })
        self._claim = selected.request.idempotency
        self._result = _encode(asdict(receipt))
        self._publication = _encode({
            'kind': 'workspace-merge-completed',
            'receipt': asdict(receipt.source),
            'execution': asdict(selected.work),
            'resource': asdict(selected.lease_use),
        })
        if create:
            with self._transaction(write=True, create=True) as db:
                self._initialize(db)

    @contextmanager
    def _transaction(self, *, write=False, create=False):
        mode = 'rwc' if create else ('rw' if write else 'ro')
        db = sqlite3.connect(f'{self._uri}?mode={mode}', uri=True, isolation_level=None)
        try:
            db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            if write and (db.execute('PRAGMA main.journal_mode').fetchone()[0] not in
                          ('delete', 'truncate', 'persist', 'wal')
                          or db.execute('PRAGMA main.synchronous').fetchone()[0] not in (2, 3)):
                raise ValueError('workspace-merge-store-durability')
            yield db
            db.execute('COMMIT')
        finally:
            db.close()

    def _initialize(self, db):
        if db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone():
            raise ValueError('workspace-merge-store-not-empty')
        db.execute('''CREATE TABLE context_slot (
            singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
            binding BLOB NOT NULL, head BLOB NOT NULL, assignment TEXT NOT NULL
        )''')
        db.execute('''CREATE TABLE context_merge (
            singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
            claim TEXT NOT NULL, receipt BLOB NOT NULL, publication BLOB NOT NULL
        )''')
        db.execute("INSERT INTO main.context_slot VALUES (1, ?, ?, 'active')", (self._binding, self._head))

    def _state(self, db):
        slot = db.execute('SELECT binding, head, assignment FROM main.context_slot WHERE singleton = 1').fetchone()
        if slot is None or slot[0] != self._binding:
            raise ValueError('workspace-merge-store-binding')
        _, head, assignment = slot
        committed = db.execute(
            'SELECT claim, receipt, publication FROM main.context_merge WHERE singleton = 1',
        ).fetchone()
        if assignment == 'consumed':
            if head != self._merged_head or committed != (self._claim, self._result, self._publication):
                raise ValueError('workspace-merge-store-incomplete')
        elif assignment not in ('active', 'revoked') or committed is not None:
            raise ValueError('workspace-merge-store-incomplete')
        return assignment, head

    def consume(self, observed, assignment, work, lease_use, *, endpoint_access=None, fence=None,
                installations=None, authorization=None, decision=None, applicability=None,
                predicates=None, context=None, context_observation=None, handling_selection=None,
                classifications=None, handling_predicates=None, safety_evidence=None, safety_reads=None):
        """Recheck the selected sources while holding the local Context write order."""
        if type(endpoint_access) is not endpoint_authority.EndpointAccess:
            return merge.Result('unresolved', 'workspace-merge-store-endpoint')
        try:
            with self._transaction(write=True) as db:
                status, head = self._state(db)
                if status != 'active':
                    return merge.Result('blocked', 'workspace-assignment-' + status)
                if head != self._head:
                    return merge.Result('blocked', 'workspace-merge-head')
                checked = merge_preconditions.compare_merge_action(
                    self._action, observed, assignment, work, lease_use,
                    fence=fence, installations=installations, authorization=authorization,
                    decision=decision, applicability=applicability, predicates=predicates, context=context,
                    context_observation=context_observation, handling_selection=handling_selection,
                    classifications=classifications, handling_predicates=handling_predicates,
                    safety_evidence=safety_evidence, safety_reads=safety_reads,
                    endpoint_access=endpoint_access, require_context_disclosure=True,
                )
                if checked.state != 'revalidated':
                    return checked
                db.execute(
                    'INSERT INTO main.context_merge VALUES (1, ?, ?, ?)',
                    (self._claim, self._result, self._publication),
                )
                db.execute(
                    "UPDATE main.context_slot SET head = ?, assignment = 'consumed' WHERE singleton = 1",
                    (self._merged_head,),
                )
                if self._state(db) != ('consumed', self._merged_head):
                    raise ValueError('workspace-merge-store-consumption')
            return merge.Result('committed', 'workspace-context-merge')
        except (sqlite3.Error, ValueError):
            return merge.Result('unresolved', 'workspace-merge-store-unavailable')

    def revoke(self, expected_assignment):
        """Record the fixture owner's revocation of the exact active assignment."""
        if (not merge._source(expected_assignment, merge.CONTEXT, merge.ASSIGNMENT)
                or expected_assignment != self._action.merge.assignment):
            return merge.Result('blocked', 'workspace-assignment-predecessor')
        try:
            with self._transaction(write=True) as db:
                state, head = self._state(db)
                if state != 'active':
                    return merge.Result('blocked', 'workspace-assignment-' + state)
                db.execute("UPDATE main.context_slot SET assignment = 'revoked' WHERE singleton = 1")
                if self._state(db) != ('revoked', head):
                    raise ValueError('workspace-merge-store-revocation')
            return merge.Result('revoked', 'workspace-context-assignment')
        except (sqlite3.Error, ValueError):
            return merge.Result('unresolved', 'workspace-merge-store-unavailable')

    def history(self, request, admission):
        """Return the exact committed receipt under the separate CT536 read premise."""
        return merge.compare_history(request, admission, read_receipt=self._read_receipt)

    def _read_receipt(self, request):
        if (request.source != self._receipt.source or request.merge != self._receipt.outcome.merge):
            return None
        try:
            with self._transaction() as db:
                state, _ = self._state(db)
                return self._receipt if state == 'consumed' else None
        except (sqlite3.Error, ValueError):
            return None
