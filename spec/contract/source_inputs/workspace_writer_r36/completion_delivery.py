"""Publication and Inbox attempts for one protected Workspace completion route."""

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
import secrets
import sqlite3

from . import merge_admissions as merge
from .context_merge_store import ContextMergeStore, _sqlite_transaction
from .context_outbox import (
    PUBLICATION, PUBLICATION_READ_PURPOSE, completion_payload, completion_projection, source_transaction,
)
from .context_source_store import _reference as _decode_ref
from .delivery_checkpoint import DeliveryCheckpointStore, JournalCheckpoint
from .handling_coverage import _digest, _encode


INBOX = 'Inbox Reliability Authority'
DISPOSITIONS = ('not_dispatched', 'possibly_dispatched', 'dispatched')
ACKNOWLEDGEMENT_OUTCOMES = ('succeeded', 'failed', 'cancelled', 'unknown')


@dataclass(frozen=True)
class CompletionMessage:
    identity: str
    source: merge.Source
    destination: merge.Ref
    admission: merge.Source
    payload_digest: str
    byte_length: int


@dataclass(frozen=True)
class TransportLease:
    source: merge.Source
    generation: int
    token: str


@dataclass(frozen=True)
class PublicationAttempt:
    identity: str
    message: CompletionMessage
    lease: TransportLease
    observation: merge.Ref
    started: int
    ended: int
    disposition: str


@dataclass(frozen=True)
class PublicationAcknowledgement:
    identity: str
    publication: PublicationAttempt
    observation: merge.Ref
    observed_at: int
    outcome: str


@dataclass(frozen=True)
class PublicationKnowledgeRead:
    publication: PublicationAttempt
    reader: merge.Ref
    purpose: str
    handling: merge.Ref
    authorization: merge.Ref
    state: str


@dataclass(frozen=True)
class PublicationKnowledge:
    outcome: str
    acknowledgement_ids: tuple[str, ...]


@dataclass(frozen=True)
class InboxAttempt:
    identity: str
    publication: PublicationAttempt
    consumer: merge.Ref
    observation: merge.Ref
    observed_at: int


@dataclass(frozen=True)
class AttemptAuthorization:
    writer: merge.Ref
    decision: merge.Ref
    attempt_digest: str
    state: str


class CompletionInboxReader:
    """Read proof from a bound durable journal."""

    def __init__(self, journal):
        if type(journal) is not CompletionDeliveryStore:
            raise ValueError('workspace-inbox-journal')
        self._journal = journal
        with _sqlite_transaction(journal._uri) as db:
            self._identity = journal._selected(db)

    @property
    def message(self):
        return self._journal.message

    @property
    def journal_binding(self):
        return self._journal._uri, self._identity

    def matches_consumer(self, request, admission):
        return (
            request.source == self.message.source and request.merge == self._journal._read.merge
            and request.reader == self._journal._consumer and admission == self.message.admission
        )

    def matches_outbox(self, context):
        expected = context._outbox_for(self.message.destination)
        return expected is not None and self.message.identity == context._outbox_message_identity(expected)

    def inbox_digest(self, attempt):
        return self._journal._inbox_digest(attempt, self._identity)


def _tick(value):
    return type(value) is int and 0 <= value < 2**63


def _hash(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _lease(value):
    return (
        type(value) is TransportLease and merge._source(value.source, merge.RESOURCE, 'Lease')
        and _tick(value.generation) and value.generation > 0 and merge._canonical_text(value.token)
    )


def completion_message(read, destination, admission, *, outbox_entry=None, outbox_identity=None):
    if outbox_entry is not None:
        if (outbox_entry.source, outbox_entry.route.destination, outbox_entry.admission) != (
                read.source, destination, admission) or outbox_entry.source_transaction != source_transaction(
                    read.source, read.merge):
            raise ValueError('workspace-delivery-outbox-message')
        return CompletionMessage(outbox_identity or outbox_entry.identity, outbox_entry.source, outbox_entry.route.destination,
                                 outbox_entry.admission, outbox_entry.payload_digest, outbox_entry.byte_length)
    projection = completion_projection(read.source, destination, admission)
    payload = _encode(projection)
    identity = _digest({'scope': projection, 'source_command': asdict(read.merge)})
    return CompletionMessage(identity, read.source, destination, admission, _hash(payload), len(payload))


class CompletionDeliveryStore:
    """Keep Publication and Inbox attempts separate from the consumer transaction."""

    def __init__(self, path, *, context, read, destination, admission, consumer,
                 read_journal_binding, read_current_lease, publication_writer, inbox_writer, verify_authorization,
                 verify_transport, verify_delivery, idempotent, create=False, journal_identity=None,
                 verify_acknowledgement=None, verify_knowledge_read=None, checkpoint_store=None, outbox_entry=None):
        if (type(context) is not ContextMergeStore or not merge._history_request(read)
                or not merge._ref(read.reader, PUBLICATION, 'OperationActorRef')
                or read.purpose != PUBLICATION_READ_PURPOSE
                or not merge._ref(destination, kind='WorkspaceCompletionEndpoint')
                or destination.issuer not in (merge.EXECUTION, merge.RESOURCE)
                or not merge._ref(consumer, destination.issuer, 'OperationActorRef')
                or not merge._source(admission, destination.issuer,
                                     merge.WORK if destination.issuer == merge.EXECUTION else merge.USE)
                or not merge._ref(publication_writer, PUBLICATION, 'OperationActorRef')
                or not merge._ref(inbox_writer, INBOX, 'OperationActorRef')
                or not callable(verify_authorization)
                or not callable(read_journal_binding) or not callable(read_current_lease)
                or not callable(verify_transport) or not callable(verify_delivery)
                or (verify_acknowledgement is not None and not callable(verify_acknowledgement))
                or (verify_knowledge_read is not None and not callable(verify_knowledge_read))
                or (checkpoint_store is not None and type(checkpoint_store) is not DeliveryCheckpointStore)
                or type(idempotent) is not bool or type(create) is not bool
                or (create and journal_identity is not None)
                or (not create and (type(journal_identity) is not str
                                    or re.fullmatch(r'[a-f0-9]{64}', journal_identity) is None))):
            raise ValueError('workspace-delivery-selection')
        if (context.requires_outbox or outbox_entry is not None) and (
                not context._selected_outbox(outbox_entry)):
            raise ValueError('workspace-delivery-outbox-selection')
        self._uri = Path(path).resolve().as_uri()
        if checkpoint_store is not None and checkpoint_store.binding[0] == self._uri:
            raise ValueError('workspace-delivery-checkpoint-location')
        self._checkpoint_store = checkpoint_store
        self._context = context
        self._outbox = outbox_entry
        self._read = read
        self._consumer = consumer
        self._read_journal_binding = read_journal_binding
        self._read_current_lease = read_current_lease
        self._identity = secrets.token_hex(32) if create else journal_identity
        self._publication_writer = publication_writer
        self._inbox_writer = inbox_writer
        self._verify_authorization = verify_authorization
        self._verify_transport = verify_transport
        self._verify_delivery = verify_delivery
        self._verify_acknowledgement = verify_acknowledgement
        self._verify_knowledge_read = verify_knowledge_read
        self._idempotent = idempotent
        self._admission_field = 'work' if destination.issuer == merge.EXECUTION else 'lease_use'
        outbox_identity = context._outbox_message_identity(outbox_entry) if outbox_entry is not None else None
        self._message = completion_message(read, destination, admission, outbox_entry=outbox_entry,
                                           outbox_identity=outbox_identity)
        binding = {
            'format': 'r36-workspace-completion-delivery-v1',
            'message': asdict(self.message),
            'publisher': asdict(read.reader),
            'publication_writer': asdict(publication_writer),
            'inbox_writer': asdict(inbox_writer),
            'consumer': asdict(consumer),
            'idempotent': idempotent,
        }
        if checkpoint_store is not None:
            binding['checkpoint_store'] = checkpoint_store.binding
        self._binding = _encode(binding)
        if create:
            with _sqlite_transaction(self._uri, write=True, create=True) as db:
                if db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone():
                    raise ValueError('workspace-delivery-store-not-empty')
                db.execute('CREATE TABLE delivery_binding (binding BLOB NOT NULL, identity TEXT NOT NULL)')
                db.execute('''CREATE TABLE delivery_attempt (
                    kind TEXT NOT NULL, identity TEXT NOT NULL, payload BLOB NOT NULL, digest TEXT NOT NULL,
                    PRIMARY KEY (kind, identity)
                )''')
                db.execute('INSERT INTO main.delivery_binding VALUES (?, ?)', (self._binding, self._identity))
                self._bound(db)
                if self._checkpoint_store is not None:
                    self._checkpoint_store._enroll(
                        self.message.identity, (self._uri, self._identity), self._checkpoint(db),
                    )
        else:
            with _sqlite_transaction(self._uri) as db:
                self._selected(db)

    def _bound(self, db):
        rows = db.execute('SELECT binding, identity FROM main.delivery_binding LIMIT 2').fetchall()
        if rows != [(self._binding, self._identity)]:
            raise ValueError('workspace-delivery-store-binding')
        return self._identity

    def _selected(self, db):
        identity = self._bound(db)
        selected = self._read_journal_binding(self.message)
        if selected != (self._uri, identity):
            raise ValueError('workspace-delivery-journal-selection')
        if self._checkpoint_store is not None:
            self._checkpoint_store._require_current(
                self.message.identity, selected, self._checkpoint(db),
            )
        return identity

    def _checkpoint(self, db, *, exclude=None):
        digest = hashlib.sha256(b'r36-workspace-delivery-checkpoint-v1\n')
        revision = 0
        for kind, identity, raw, expected in db.execute(
                'SELECT kind, identity, payload, digest FROM main.delivery_attempt ORDER BY kind, identity'):
            if (kind, identity) == exclude:
                continue
            if type(raw) is not bytes or _hash(raw) != expected:
                raise ValueError('workspace-delivery-checkpoint-record')
            digest.update(_encode((kind, identity, expected)) + b'\n')
            revision += 1
        return JournalCheckpoint(revision, 'sha256:' + digest.hexdigest())

    @property
    def message(self):
        return self._message

    @property
    def journal_identity(self):
        return self._identity

    def inbox_reader(self):
        return CompletionInboxReader(self)

    def _authorized(self, authorization, writer, attempt):
        return self._authorization_matches(authorization, writer, attempt) and self._verify_authorization(authorization) is True

    def _authorization_matches(self, authorization, writer, attempt):
        return (
            type(authorization) is AttemptAuthorization
            and merge._ref(authorization.writer, kind='OperationActorRef') and authorization.writer == writer
            and merge._ref(authorization.decision, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
            and type(authorization.state) is str and authorization.state == 'authorized'
            and type(authorization.attempt_digest) is str and authorization.attempt_digest == attempt_digest(attempt)
        )

    def _publication(self, attempt):
        return (
            type(attempt) is PublicationAttempt and merge._canonical_text(attempt.identity)
            and type(attempt.message) is CompletionMessage and type(attempt.message.byte_length) is int
            and attempt.message == self.message and _lease(attempt.lease)
            and merge._ref(attempt.observation, kind='ProtectedTransportObservation')
            and _tick(attempt.started) and _tick(attempt.ended) and attempt.started <= attempt.ended
            and type(attempt.disposition) is str and attempt.disposition in DISPOSITIONS
        )

    def _inbox(self, attempt):
        return (
            type(attempt) is InboxAttempt and merge._canonical_text(attempt.identity)
            and self._publication(attempt.publication) and attempt.publication.disposition != 'not_dispatched'
            and merge._ref(attempt.consumer, kind='OperationActorRef') and attempt.consumer == self._consumer
            and merge._ref(attempt.observation, kind='ProtectedDeliveryObservation')
            and _tick(attempt.observed_at) and attempt.observed_at >= attempt.publication.started
        )

    def _acknowledgement(self, receipt):
        return (
            type(receipt) is PublicationAcknowledgement and merge._canonical_text(receipt.identity)
            and self._publication(receipt.publication)
            and merge._ref(receipt.observation, kind='ProtectedPublicationAcknowledgement')
            and _tick(receipt.observed_at) and receipt.observed_at >= receipt.publication.started
            and type(receipt.outcome) is str and receipt.outcome in ACKNOWLEDGEMENT_OUTCOMES
            and (receipt.outcome != 'succeeded' or receipt.publication.disposition != 'not_dispatched')
        )

    def _attempt_row(self, db, kind, identity):
        return db.execute('SELECT payload, digest FROM main.delivery_attempt WHERE kind = ? AND identity = ?',
                          (kind, identity)).fetchone()

    def _record(self, row):
        raw, digest = row
        if type(raw) is not bytes or _hash(raw) != digest:
            raise ValueError('workspace-delivery-attempt-integrity')
        record = json.loads(raw)
        if (type(record) is not dict
                or set(record) not in ({'attempt', 'authorization'}, {'attempt', 'authorization', 'context_read'})
                or _encode(record) != raw):
            raise ValueError('workspace-delivery-attempt-record')
        return record

    def _matches(self, row, writer, attempt):
        if row is None:
            return False
        record = self._record(row)
        if _encode(record['attempt']) != _encode(asdict(attempt)):
            return False
        try:
            fields = record['authorization']
            authorization = AttemptAuthorization(**{
                **fields, 'writer': _decode_ref(fields['writer']), 'decision': _decode_ref(fields['decision']),
            })
        except (AttributeError, KeyError, TypeError) as error:
            raise ValueError('workspace-delivery-attempt-authorization') from error
        return self._authorization_matches(authorization, writer, attempt)

    def _duplicate(self, db, kind, writer, attempt):
        previous = self._attempt_row(db, kind, attempt.identity)
        if previous is None:
            return None
        if self._matches(previous, writer, attempt):
            return merge.Result('historical', 'workspace-delivery-attempt-replay')
        return merge.Result('blocked', 'workspace-delivery-attempt-conflict')

    def _append(self, db, kind, attempt, authorization, *, context_read=None):
        predecessor = self._checkpoint(db) if self._checkpoint_store is not None else None
        record = {'attempt': asdict(attempt), 'authorization': asdict(authorization)}
        if context_read is not None:
            record['context_read'] = asdict(context_read)
        raw = _encode(record)
        digest = _hash(raw)
        db.execute('INSERT INTO main.delivery_attempt VALUES (?, ?, ?, ?)', (kind, attempt.identity, raw, digest))
        if self._attempt_row(db, kind, attempt.identity) != (raw, digest):
            raise ValueError('workspace-delivery-attempt-write')
        if predecessor is not None:
            if self._checkpoint(db, exclude=(kind, attempt.identity)) != predecessor:
                raise ValueError('workspace-delivery-checkpoint-append-only')
            self._checkpoint_store._advance(
                self.message.identity, (self._uri, self._identity), predecessor, self._checkpoint(db),
            )

    def _possibly_dispatched(self, db):
        for row in db.execute("SELECT payload, digest FROM main.delivery_attempt WHERE kind = 'publication'"):
            value = self._record(row)['attempt']
            if type(value) is not dict or value.get('disposition') not in DISPOSITIONS:
                raise ValueError('workspace-publication-attempt-disposition')
            if value['disposition'] != 'not_dispatched':
                return True
        return False

    def record_publication(self, attempt, admission, authorization=None):
        if not self._publication(attempt):
            return merge.Result('unresolved', 'workspace-publication-attempt')
        try:
            with _sqlite_transaction(self._uri, write=True) as db:
                self._selected(db)
                if not self._authorized(authorization, self._publication_writer, attempt):
                    return merge.Result('unresolved', 'workspace-publication-authority')
                if self._outbox is None:
                    if authorization.decision == self._read.authorization:
                        return merge.Result('unresolved', 'workspace-publication-authority')
                    source = self._context.history(self._read, admission)
                else:
                    if self._source_decision_reused(authorization.decision):
                        return merge.Result('unresolved', 'workspace-publication-authority')
                    source = self._context.outbox_history(self._read, admission, self._outbox)
                if source.state != 'historical':
                    return source
                if getattr(source.historical_receipt.outcome, self._admission_field) != self.message.admission:
                    return merge.Result('blocked', 'workspace-publication-admission')
                if self._verify_transport(attempt) is not True:
                    return merge.Result('unresolved', 'workspace-publication-observation')
                prior = self._duplicate(db, 'publication', self._publication_writer, attempt)
                if prior is not None and prior.state != 'historical':
                    return prior
                replay_entry = ('publication', attempt.identity) if prior is not None else None
                if self._stored_decision_reused(db, authorization.decision, replay_entry=replay_entry):
                    return merge.Result('unresolved', 'workspace-publication-authority')
                if prior is not None:
                    if self._checkpoint_store is not None:
                        self._selected(db)
                    return prior
                current_lease = self._read_current_lease(self.message)
                if not _lease(current_lease) or attempt.lease != current_lease:
                    return merge.Result('unresolved', 'workspace-publication-lease')
                if not self._idempotent and self._possibly_dispatched(db):
                    return merge.Result('blocked', 'workspace-publication-unsafe-retry')
                self._selected(db)
                self._append(db, 'publication', attempt, authorization, context_read=self._read.authorization)
            return merge.Result('recorded', 'workspace-publication-attempt')
        except (LookupError, OSError, RecursionError, sqlite3.Error, TypeError, ValueError):
            return merge.Result('unresolved', 'workspace-publication-unavailable')

    def record_inbox(self, attempt, authorization=None):
        if not self._inbox(attempt):
            return merge.Result('unresolved', 'workspace-inbox-attempt')
        try:
            with _sqlite_transaction(self._uri, write=True) as db:
                self._selected(db)
                if (not self._authorized(authorization, self._inbox_writer, attempt)
                        or (self._context.requires_route_read and self._source_decision_reused(authorization.decision))):
                    return merge.Result('unresolved', 'workspace-inbox-authority')
                publication = self._attempt_row(db, 'publication', attempt.publication.identity)
                if not self._matches(publication, self._publication_writer, attempt.publication):
                    return merge.Result('unresolved', 'workspace-inbox-publication')
                if self._verify_delivery(attempt) is not True:
                    return merge.Result('unresolved', 'workspace-inbox-observation')
                prior = self._duplicate(db, 'inbox', self._inbox_writer, attempt)
                if prior is not None and prior.state != 'historical':
                    return prior
                replay_entry = ('inbox', attempt.identity) if prior is not None else None
                if self._stored_decision_reused(db, authorization.decision, replay_entry=replay_entry):
                    return merge.Result('unresolved', 'workspace-inbox-authority')
                if prior is not None:
                    if self._checkpoint_store is not None:
                        self._selected(db)
                    return prior
                self._selected(db)
                self._append(db, 'inbox', attempt, authorization)
            return merge.Result('recorded', 'workspace-inbox-attempt')
        except (LookupError, OSError, RecursionError, sqlite3.Error, TypeError, ValueError):
            return merge.Result('unresolved', 'workspace-inbox-unavailable')

    def record_acknowledgement(self, receipt, authorization=None):
        if not self._acknowledgement(receipt) or self._verify_acknowledgement is None:
            return merge.Result('unresolved', 'workspace-publication-acknowledgement')
        try:
            with _sqlite_transaction(self._uri, write=True) as db:
                self._selected(db)
                if not self._authorized(authorization, self._publication_writer, receipt):
                    return merge.Result('unresolved', 'workspace-publication-acknowledgement-authority')
                publication = self._attempt_row(db, 'publication', receipt.publication.identity)
                if not self._matches(publication, self._publication_writer, receipt.publication):
                    return merge.Result('unresolved', 'workspace-publication-acknowledgement-attempt')
                if not self._independent_decision(publication, authorization.decision):
                    return merge.Result('unresolved', 'workspace-publication-acknowledgement-authority')
                if self._verify_acknowledgement(receipt) is not True:
                    return merge.Result('unresolved', 'workspace-publication-acknowledgement-observation')
                self._selected(db)
                prior = self._duplicate(db, 'acknowledgement', self._publication_writer, receipt)
                replay_entry = ('acknowledgement', receipt.identity) if prior is not None and prior.state == 'historical' else None
                if self._stored_decision_reused(db, authorization.decision, replay_entry=replay_entry):
                    return merge.Result('unresolved', 'workspace-publication-acknowledgement-authority')
                if prior is not None:
                    return prior
                self._append(db, 'acknowledgement', receipt, authorization)
            return merge.Result('recorded', 'workspace-publication-acknowledgement')
        except (LookupError, OSError, RecursionError, sqlite3.Error, TypeError, ValueError):
            return merge.Result('unresolved', 'workspace-publication-acknowledgement-unavailable')

    def publication_knowledge(self, read):
        """Read protected acknowledgement knowledge for one original attempt."""
        if (self._verify_knowledge_read is None or type(read) is not PublicationKnowledgeRead
                or not self._publication(read.publication)
                or not merge._ref(read.reader, PUBLICATION, 'OperationActorRef') or read.reader != self._read.reader
                or type(read.purpose) is not str or read.purpose != 'read Workspace publication knowledge'
                or not merge._ref(read.handling, merge.HANDLING, 'DataHandlingDecision')
                or not merge._ref(read.authorization, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
                or read.authorization == self._read.authorization
                or type(read.state) is not str or read.state != 'allowed'):
            return None
        try:
            with _sqlite_transaction(self._uri) as db:
                self._selected(db)
                if self._verify_knowledge_read(read) is not True:
                    return None
                publication = self._attempt_row(db, 'publication', read.publication.identity)
                if not self._matches(publication, self._publication_writer, read.publication):
                    return None
                if (not self._independent_decision(publication, read.authorization)
                        or self._stored_decision_reused(db, read.authorization)):
                    return None
                result = self._acknowledgement_knowledge(db, read)
                self._selected(db)
                return result
        except (LookupError, OSError, RecursionError, sqlite3.Error, TypeError, ValueError):
            return None

    def _source_decision_reused(self, decision):
        return (decision.identity == self._read.authorization.identity
                or decision.identity in self._context._outbox_authorizations())

    def _independent_decision(self, publication, decision):
        stored = self._record(publication)
        if 'context_read' not in stored:
            return False
        try:
            original = _decode_ref(stored['context_read'])
        except (AttributeError, KeyError, TypeError) as error:
            raise ValueError('workspace-publication-context-read') from error
        if not merge._ref(original, merge.AUTHORIZATION, 'OperationAuthorizationDecision'):
            return False
        if self._outbox is None:
            return decision not in (self._read.authorization, original)
        return decision.identity != original.identity and not self._source_decision_reused(decision)

    def _stored_decision_reused(self, db, decision, *, replay_entry=None):
        expected = asdict(decision)
        if self._outbox is not None:
            expected = expected['identity']
        records = db.execute('SELECT kind, identity, payload, digest FROM main.delivery_attempt')
        for kind, identity, raw, digest in records:
            record = self._record((raw, digest))
            original = record.get('context_read')
            written = record['authorization']['decision']
            if self._outbox is not None:
                original = original['identity'] if original is not None else None
                written = written['identity']
            if original == expected:
                return True
            if (kind, identity) != replay_entry and written == expected:
                return True
        return False

    def _acknowledgement_knowledge(self, db, read):
        source = _encode(asdict(read.publication))
        outcomes = set()
        acknowledgements = []
        records = db.execute('''SELECT identity, payload, digest FROM main.delivery_attempt
                              WHERE kind = 'acknowledgement' ORDER BY identity''')
        for identity, raw, digest in records:
            record = self._record((raw, digest))
            value = record['attempt']
            if _encode(value['publication']) != source:
                continue
            receipt = PublicationAcknowledgement(**{
                **value, 'publication': read.publication, 'observation': _decode_ref(value['observation']),
            })
            if (receipt.identity != identity or not self._acknowledgement(receipt)
                    or not self._matches((raw, digest), self._publication_writer, receipt)):
                return None
            acknowledgements.append(identity)
            if receipt.outcome != 'unknown':
                outcomes.add(receipt.outcome)
        if len(outcomes) > 1:
            return PublicationKnowledge('conflicting', tuple(acknowledgements))
        return PublicationKnowledge(next(iter(outcomes), 'unknown'), tuple(acknowledgements))

    def _inbox_digest(self, attempt, identity):
        """Obtain the exact persisted Inbox evidence for the consumer's own transaction."""
        if not self._inbox(attempt):
            return None
        try:
            with _sqlite_transaction(self._uri) as db:
                if self._selected(db) != identity:
                    return None
                inbox = self._attempt_row(db, 'inbox', attempt.identity)
                publication = self._attempt_row(db, 'publication', attempt.publication.identity)
                if (self._matches(inbox, self._inbox_writer, attempt)
                        and self._matches(publication, self._publication_writer, attempt.publication)):
                    if self._checkpoint_store is not None:
                        self._selected(db)
                    return inbox[1]
        except (LookupError, OSError, RecursionError, sqlite3.Error, TypeError, ValueError):
            return None
        return None


def attempt_digest(attempt):
    return _digest({'kind': type(attempt).__name__, 'attempt': asdict(attempt)})
