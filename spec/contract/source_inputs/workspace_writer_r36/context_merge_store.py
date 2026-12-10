"""Local transaction fixture for one selected Context Workspace merge."""

from contextlib import contextmanager
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3

from .context_source_store import _source as _decode_source
from . import context_outbox as outbox
from . import endpoint_authority
from . import endpoint_order
from . import merge_admissions as merge
from . import merge_preconditions
from .handling_coverage import _digest, _encode


@contextmanager
def _sqlite_transaction(uri, *, write=False, create=False):
    mode = 'rwc' if create else ('rw' if write else 'ro')
    db = sqlite3.connect(f'{uri}?mode={mode}', uri=True, isolation_level=None)
    try:
        if db.execute('PRAGMA read_uncommitted').fetchone() != (0,):
            raise ValueError('workspace-merge-store-isolation')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        if write and (db.execute('PRAGMA main.journal_mode').fetchone()[0] not in
                      ('delete', 'truncate', 'persist', 'wal')
                      or db.execute('PRAGMA main.synchronous').fetchone()[0] not in (2, 3)):
            raise ValueError('workspace-merge-store-durability')
        yield db
        db.execute('COMMIT')
    except BaseException:
        if db.in_transaction:
            try:
                db.execute('ROLLBACK')
            except sqlite3.Error:
                pass
        raise
    finally:
        db.close()


class ContextMergeStore:
    """Serialize consumption and revocation of one initialized assignment."""

    def __init__(self, path, *, action, receipt, create=False, require_local_fence=False, outbox_route=None,
                 outbox_routes=None, verify_outbox_read=None):
        if (type(create) is not bool or type(require_local_fence) is not bool
                or not endpoint_order._action(action, 'pending') or action.receipt is not None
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
        self._require_local_fence = require_local_fence
        self._head = _encode(asdict(selected.request.expected_head))
        self._merged_head = _encode(asdict(outcome.merged))
        binding = {
            'format': 'r36-workspace-context-merge-v2' if require_local_fence else 'r36-workspace-context-merge-v1',
            'action': asdict(action),
            'receipt': asdict(receipt.source),
        }
        self._claim = selected.request.idempotency
        self._result = _encode(asdict(receipt))
        publication = {
            'kind': 'workspace-merge-completed',
            'receipt': asdict(receipt.source),
            'execution': asdict(selected.work),
            'resource': asdict(selected.lease_use),
        }
        if outbox_route is not None and outbox_routes is not None:
            raise ValueError('workspace-context-outbox-selection')
        if outbox_routes is not None and not callable(verify_outbox_read):
            raise ValueError('workspace-context-outbox-read-verifier')
        self._outboxes = ()
        self._completion_outbox = None
        self._verify_outbox_read = verify_outbox_read
        if outbox_route is not None:
            entry = outbox.outbox_entry(receipt, outbox_route)
            self._outboxes = (entry,)
            binding['outbox_route'] = asdict(outbox_route)
            publication['outbox'] = asdict(entry)
        elif outbox_routes is not None:
            self._completion_outbox = outbox.completion_outbox(receipt, outbox_routes)
            self._outboxes = self._completion_outbox.routes
            binding['outbox_routes'] = [asdict(entry.route) for entry in self._outboxes]
            publication['outbox'] = asdict(self._completion_outbox)
        self._binding = _encode(binding)
        self._publication = _encode(publication)
        if create:
            with self._transaction(write=True, create=True) as db:
                self._initialize(db)

    def _transaction(self, *, write=False, create=False):
        return _sqlite_transaction(self._uri, write=write, create=create)

    @property
    def requires_outbox(self):
        return bool(self._outboxes)

    @property
    def requires_route_read(self):
        return self._completion_outbox is not None

    def _outbox_for(self, destination):
        return next((entry for entry in self._outboxes if entry.route.destination == destination), None)

    def _outbox_message_identity(self, entry):
        if self._completion_outbox is None:
            return entry.identity
        return self._completion_outbox.message_identity(entry)

    def _outbox_authorizations(self):
        return tuple(entry.route.authorization.identity for entry in self._outboxes)

    def _selected_outbox(self, entry):
        if type(entry) is not outbox.OutboxEntry:
            return False
        try:
            selected = self._outbox_for(entry.route.destination)
            return entry == selected and _encode(asdict(entry)) == _encode(asdict(selected))
        except (AttributeError, RecursionError, TypeError, ValueError):
            return False

    def _admitted_outbox(self, admission, merge_authorization):
        if self._completion_outbox is None:
            admissions = (admission,)
        elif type(admission) is tuple and len(admission) == len(self._outboxes):
            admissions = admission
        else:
            return False
        return len(admissions) == len(self._outboxes) and all(
            type(proof) is outbox.OutboxAdmission and type(proof.state) is str and proof.state == 'authorized'
            and self._selected_outbox(proof.entry) and proof.entry == expected
            and expected.route.authorization.identity != merge_authorization
            for proof, expected in zip(admissions, self._outboxes)
        )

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
        if self._require_local_fence:
            db.execute('''CREATE TABLE context_fence (
                singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                installation BLOB, digest TEXT,
                CHECK ((installation IS NULL) = (digest IS NULL))
            )''')
            db.execute('INSERT INTO main.context_fence VALUES (1, NULL, NULL)')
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

    def _valid_local_installation(self, installation):
        action = self._action
        return (
            type(installation) is endpoint_order.Installation
            and merge._ref(installation.endpoint, kind='ProtectedMutationEndpoint')
            and installation.endpoint == action.endpoint
            and endpoint_order._scope(installation.scope) and installation.scope == action.scope
            and merge._source(installation.source, action.endpoint.issuer, 'ScopedFenceInstallation')
            and installation.source.cut == action.source.cut
            and endpoint_order._sequence(installation.generation)
            and endpoint_order._sequence(installation.sequence)
            and merge._canonical_text(installation.token)
            and type(installation.state) is str and installation.state == 'installed'
        )

    def _watermark(self, db):
        row = db.execute('SELECT installation, digest FROM main.context_fence WHERE singleton = 1').fetchone()
        if row is None:
            raise ValueError('workspace-local-fence-slot')
        if row == (None, None):
            return None
        raw, digest = row
        try:
            value = json.loads(raw)
            installation = endpoint_order.Installation(
                _decode_source(value['source']), self._action.endpoint, self._action.scope,
                value['generation'], value['token'], value['sequence'], 'installed',
            )
            if (not self._valid_local_installation(installation)
                    or raw != _encode(asdict(installation)) or digest != _digest(value)):
                raise ValueError('workspace-local-fence-integrity')
        except (AttributeError, KeyError, RecursionError, TypeError, ValueError) as error:
            raise ValueError('workspace-local-fence-record') from error
        return installation

    def install_fence(self, installation, *, fence, predecessor):
        """Install a fixture-selected watermark under the same write lock as consumption."""
        action = self._action
        if (not self._require_local_fence or not endpoint_order._fence(fence) or fence.scope != action.scope
                or type(installation) is not endpoint_order.Installation or installation.endpoint != action.endpoint):
            return merge.Result('unresolved', 'workspace-local-fence-selection')
        acknowledgement = fence.acknowledgements[action.scope.endpoints.index(action.endpoint)]
        if (not endpoint_order._installation(installation, fence, acknowledgement)
                or installation.source.cut != action.source.cut):
            return merge.Result('unresolved', 'workspace-local-fence-installation')
        try:
            with self._transaction(write=True) as db:
                status, _ = self._state(db)
                current = self._watermark(db)
                if ((predecessor is not None and not self._valid_local_installation(predecessor))
                        or predecessor != current):
                    return merge.Result('blocked', 'workspace-local-fence-predecessor')
                if current is not None and (
                        installation.generation <= current.generation or installation.sequence <= current.sequence
                        or installation.token == current.token
                        or (installation.source.subject.identity, installation.source.subject.revision) ==
                        (current.source.subject.identity, current.source.subject.revision)):
                    return merge.Result('blocked', 'workspace-local-fence-successor')
                if status == 'consumed' and installation.sequence <= action.sequence:
                    return merge.Result('blocked', 'workspace-local-fence-commit-order')
                value = asdict(installation)
                db.execute('UPDATE main.context_fence SET installation = ?, digest = ? WHERE singleton = 1',
                           (_encode(value), _digest(value)))
                if self._watermark(db) != installation:
                    raise ValueError('workspace-local-fence-write')
            return merge.Result('installed', 'workspace-local-fence')
        except (sqlite3.Error, ValueError):
            return merge.Result('unresolved', 'workspace-local-fence-unavailable')

    def consume(self, observed, assignment, work, lease_use, *, endpoint_access=None, fence=None,
                installations=None, authorization=None, decision=None, applicability=None,
                predicates=None, context=None, context_observation=None, handling_selection=None,
                classifications=None, handling_predicates=None, safety_evidence=None, safety_reads=None,
                outbox_admission=None):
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
                if self._require_local_fence:
                    current = self._watermark(db)
                    if current is None:
                        return merge.Result('unresolved', 'workspace-local-fence-missing')
                    if (self._action.merge.lease.generation < current.generation
                            or self._action.sequence < current.sequence):
                        return merge.Result('blocked', 'workspace-local-fenced-action')
                    if (type(installations) is not tuple or not any(
                            type(item) is endpoint_order.Installation and item == current for item in installations)):
                        return merge.Result('unresolved', 'workspace-local-fence-observation')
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
                if self.requires_outbox and not self._admitted_outbox(outbox_admission, decision.source.subject.identity):
                    return merge.Result('unresolved', 'workspace-context-outbox-admission')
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

    def _history(self, request, admission):
        return merge.compare_history(request, admission, read_receipt=self._read_receipt)

    def history(self, request, admission):
        """Return the exact committed receipt under the separate CT536 read premise."""
        if (self.requires_outbox and merge._history_request(request)
                and (request.reader.issuer == outbox.PUBLICATION
                     or request.purpose == outbox.PUBLICATION_READ_PURPOSE
                     or request.authorization.identity in self._outbox_authorizations())):
            return merge.Result('unresolved', 'workspace-context-outbox-read')
        return self._history(request, admission)

    def outbox_history(self, request, admission, entry):
        """Require the exact Context Outbox entry at the protected publication read."""
        try:
            if (not merge._history_request(request) or request.purpose != outbox.PUBLICATION_READ_PURPOSE
                    or not merge._ref(request.reader, outbox.PUBLICATION, 'OperationActorRef')
                    or not self._selected_outbox(entry) or request.source != entry.source
                    or request.authorization.identity in self._outbox_authorizations()
                    or any(request.handling.identity == item.route.handling.identity for item in self._outboxes)):
                return merge.Result('unresolved', 'workspace-context-outbox-read')
            if self.requires_route_read:
                if (type(admission) is not outbox.OutboxReadAdmission
                        or type(admission.message_identity) is not str
                        or admission.message_identity != self._outbox_message_identity(entry)
                        or type(admission.history) is not merge.HistoryAdmission
                        or admission.history.request != request
                        or self._verify_outbox_read(admission) is not True):
                    return merge.Result('unresolved', 'workspace-context-outbox-read')
                admission = admission.history
            return self._history(request, admission)
        except (AttributeError, LookupError, OSError, RecursionError, TypeError, ValueError):
            return merge.Result('unresolved', 'workspace-context-outbox-read')

    def _read_receipt(self, request):
        if (request.source != self._receipt.source or request.merge != self._receipt.outcome.merge):
            return None
        try:
            with self._transaction() as db:
                state, _ = self._state(db)
                return self._receipt if state == 'consumed' else None
        except (sqlite3.Error, ValueError):
            return None
