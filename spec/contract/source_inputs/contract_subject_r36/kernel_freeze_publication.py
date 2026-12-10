"""BP04 governed publication and BP02 consumption for zero-target r36 freeze decisions."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
import sqlite3
from typing import Optional

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import BP03_POLICY_OWNER, _request, verify_current
from evidence_trust_r36.model import DIGEST, Evidence, Ref, _ref, _token

from .artifact_assessment import _canonical
from .artifact_result_store import _require
from .baseline_predecessors import _references
from .dependency_lock_predecessor import _consistent_versions
from .gate_policy import _tick
from .kernel_freeze_decision_store import (
    FreezeAuthorization, FreezeDecisionStore, PublicationIntent, _access_records, _authorization,
)
from .kernel_freeze_predecessors import (
    DECLARATION_OWNER, FREEZE_DECISION_OWNER, _frame_consistency_problem,
)
from .subject import digest_bytes


FORMAT = 'r36-kernel-freeze-publication-fixture-v1'
BP04_OWNER = 'Publication Reliability Authority'
BP02_OWNER = DECLARATION_OWNER
BP04_PUBLISH_PURPOSE = 'kernel-freeze-bp04-publish'
BP04_DELIVERY_READ_PURPOSE = 'kernel-freeze-bp04-delivery-read'
BP02_APPLY_PURPOSE = 'kernel-freeze-bp02-apply'
BP02_CURRENT_PURPOSE = 'kernel-freeze-bp02-current-read'
BP02_HISTORY_PURPOSE = 'kernel-freeze-bp02-history-read'
VALID_KINDS = ('kernel-freeze-decision-recorded', 'kernel-freeze-decision-revoked')
MAX_EVENTS = 128
MAX_RECORD = 32_768
BP04_TABLES = frozenset(('binding', 'deliveries'))
BP02_TABLES = frozenset(('binding', 'activations'))


@dataclass(frozen=True)
class PublishCommand:
    reference: Ref
    scope: Ref
    freeze_authority: Ref
    publication_authority: Ref
    consumer: Ref
    source_reference: Ref
    kind: str
    kernel: Ref
    decision: Ref
    payload_digest: str
    delivery_identity: str
    request: str
    expected_previous: Optional[Ref]
    issued_at: int


@dataclass(frozen=True)
class DeliveryReceipt:
    reference: Ref
    command: PublishCommand
    authorization: Ref
    payload: bytes
    historical: bool
    bp02_applied: bool = field(default=False, init=False)
    domain_operation_granted: bool = field(default=False, init=False)
    module_admission_granted: bool = field(default=False, init=False)
    production_grant_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ApplyCommand:
    reference: Ref
    scope: Ref
    freeze_authority: Ref
    publication_authority: Ref
    consumer: Ref
    delivery_reference: Ref
    source_reference: Ref
    kind: str
    kernel: Ref
    decision: Ref
    payload_digest: str
    activations: tuple
    application_identity: str
    request: str
    expected_previous: Optional[Ref]
    issued_at: int


@dataclass(frozen=True)
class ActivationReceipt:
    reference: Ref
    command: ApplyCommand
    authorization: Ref
    state: str
    historical: bool
    activations: tuple = field(default=(), init=False)
    operation_authorization_created: bool = field(default=False, init=False)
    module_admission_created: bool = field(default=False, init=False)
    production_grant_created: bool = field(default=False, init=False)


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'format': FORMAT, 'kind': type(record).__name__, 'content': content}))


def _digest(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None


def _bp04_ref(ref):
    return _ref(ref) and ref.owner == BP04_OWNER


def _bp02_ref(ref):
    return _ref(ref) and ref.owner == BP02_OWNER


def _bp05_ref(ref):
    return _ref(ref) and ref.owner == FREEZE_DECISION_OWNER


def _publish_command(command):
    return (
        type(command) is PublishCommand
        and _bp04_ref(command.reference) and _bp04_ref(command.publication_authority)
        and _bp05_ref(command.freeze_authority) and _bp05_ref(command.source_reference)
        and _bp05_ref(command.decision) and _bp02_ref(command.consumer)
        and _ref(command.scope) and _ref(command.kernel)
        and type(command.kind) is str and command.kind in VALID_KINDS
        and _digest(command.payload_digest)
        and all(_token(value) for value in (command.delivery_identity, command.request))
        and (command.expected_previous is None or _bp04_ref(command.expected_previous))
        and _bp04_ref(Ref(BP04_OWNER, command.delivery_identity, '1', command.reference.digest))
        and command.delivery_identity != command.reference.identity
        and _tick(command.issued_at)
        and command.reference.digest == content_digest(command)
    )


def _apply_command(command):
    return (
        type(command) is ApplyCommand
        and _bp02_ref(command.reference) and _bp02_ref(command.consumer)
        and _bp04_ref(command.publication_authority) and _bp04_ref(command.delivery_reference)
        and _bp05_ref(command.freeze_authority) and _bp05_ref(command.source_reference)
        and _bp05_ref(command.decision) and _ref(command.scope) and _ref(command.kernel)
        and type(command.kind) is str and command.kind in VALID_KINDS
        and _digest(command.payload_digest)
        and type(command.activations) is tuple
        and all(_token(value) for value in (command.application_identity, command.request))
        and (command.expected_previous is None or _bp02_ref(command.expected_previous))
        and _bp02_ref(Ref(BP02_OWNER, command.application_identity, '1', command.reference.digest))
        and command.application_identity != command.reference.identity
        and _tick(command.issued_at)
        and command.reference.digest == content_digest(command)
    )


def _verify_frame(frame, artifact, artifact_class, issuer, *, policy, subject, execution, reader, lineage, now,
                  purpose, verify, reason):
    evidence = Evidence(artifact, artifact_class, issuer, policy, subject, execution, purpose)
    _require(
        type(frame) is VerificationFrame and _request(frame.request)
        and frame.selected_evidence == frame.observed_evidence == evidence
        and (frame.request.reader, frame.request.lineage, frame.request.purpose) == (reader, lineage, purpose),
        reason,
    )
    checked = verify_current(
        frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence, frame.cut, frame.tag,
        request=frame.request, expected_handling=frame.selected_handling, handling=frame.handling,
        expected_authorization=frame.selected_authorization, authorization=frame.authorization,
        now=now, verify=verify,
    )
    _require(checked.state == 'revalidated', checked.reason)


@contextmanager
def _open_transaction(uri, *, write=False, create=False, prefix):
    mode = 'rwc' if create else ('rw' if write else 'ro')
    db = sqlite3.connect(f'{uri}?mode={mode}', uri=True, isolation_level=None)
    try:
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), prefix + '-isolation')
        if write:
            db.execute('PRAGMA main.synchronous=FULL')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        if write:
            _require(
                db.execute('PRAGMA main.journal_mode').fetchone()[0] in ('delete', 'truncate', 'persist', 'wal')
                and db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3),
                prefix + '-durability',
            )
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


def _parse_intent_payload(payload, command=None):
    _require(type(payload) is bytes and 0 < len(payload) <= MAX_RECORD, 'freeze-publication-payload-size')
    try:
        document = json.loads(payload)
    except (TypeError, ValueError, RecursionError) as error:
        raise ValueError('freeze-publication-payload-content') from error
    _require(type(document) is dict and document.get('kind') in VALID_KINDS, 'freeze-publication-payload-kind')
    _require(document.get('activations') == [], 'bp02-activation-target-conflict')
    if command is not None:
        _require(
            document.get('kind') == command.kind
            and document.get('kernel') == asdict(command.kernel)
            and document.get('decision') == asdict(command.decision)
            and (command.kind != 'kernel-freeze-decision-revoked'
                 or document.get('revocation') == asdict(command.source_reference)),
            'freeze-publication-payload-mismatch',
        )
    return document


def _encode_delivery(command, authorization, payload):
    return _canonical({
        'format': FORMAT, 'command': asdict(command), 'authorization': asdict(authorization),
        'payload': payload.decode('ascii'),
    })


def _decode_delivery(raw):
    document = json.loads(raw)
    command = document['command']
    for name in ('reference', 'scope', 'freeze_authority', 'publication_authority', 'consumer',
                 'source_reference', 'kernel', 'decision'):
        command[name] = Ref(**command[name])
    if command['expected_previous'] is not None:
        command['expected_previous'] = Ref(**command['expected_previous'])
    return PublishCommand(**command), Ref(**document['authorization']), document['payload'].encode('ascii')


def _delivery_receipt(command, authorization, payload, raw, *, historical):
    reference = Ref(BP04_OWNER, command.delivery_identity, '1', digest_bytes(raw))
    return DeliveryReceipt(reference, command, authorization, payload, historical)


def _encode_application(command, authorization):
    return _canonical({'format': FORMAT, 'command': asdict(command), 'authorization': asdict(authorization)})


def _decode_application(raw):
    document = json.loads(raw)
    command = document['command']
    for name in ('reference', 'scope', 'freeze_authority', 'publication_authority', 'consumer',
                 'delivery_reference', 'source_reference', 'kernel', 'decision'):
        command[name] = Ref(**command[name])
    command['activations'] = tuple(command['activations'])
    if command['expected_previous'] is not None:
        command['expected_previous'] = Ref(**command['expected_previous'])
    return ApplyCommand(**command), Ref(**document['authorization'])


def _application_receipt(command, authorization, raw, *, historical):
    reference = Ref(BP02_OWNER, command.application_identity, '1', digest_bytes(raw))
    state = 'revoked' if command.kind == 'kernel-freeze-decision-revoked' else 'active'
    return ActivationReceipt(reference, command, authorization, state, historical)


class FreezePublicationStore:
    """BP04-owned durable publication stream for committed BP05 freeze/revocation intents."""

    def __init__(self, path, *, scope, freeze_authority, publication_authority, consumer, create=False):
        _require(
            _ref(scope) and _bp05_ref(freeze_authority) and _bp04_ref(publication_authority)
            and _bp02_ref(consumer) and type(create) is bool,
            'freeze-publication-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._freeze_authority = freeze_authority
        self._publication_authority = publication_authority
        self._consumer = consumer
        self._binding = _canonical({
            'format': FORMAT, 'owner': BP04_OWNER, 'scope': asdict(scope),
            'freeze_authority': asdict(freeze_authority),
            'publication_authority': asdict(publication_authority), 'consumer': asdict(consumer),
        })
        with _open_transaction(self._uri, write=create, create=create, prefix='freeze-publication-store') as db:
            if create:
                _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(),
                         'freeze-publication-store-not-empty')
                db.execute('CREATE TABLE main.binding (content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT)')
                db.execute('''CREATE TABLE main.deliveries (
                    sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE, content BLOB NOT NULL
                )''')
                db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (self._binding,))
            self._history(db)

    def _command_scope(self, command):
        _require(
            _publish_command(command) and (
                command.scope, command.freeze_authority, command.publication_authority, command.consumer
            ) == (self._scope, self._freeze_authority, self._publication_authority, self._consumer),
            'freeze-publication-command-selection',
        )

    def _history(self, db):
        _require({row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
                 == BP04_TABLES, 'freeze-publication-store-tables')
        stored = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
        _require(len(stored) == 1 and stored[0][0] == self._binding, 'freeze-publication-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.deliveries WHERE typeof(content) <> 'blob'
                                  OR length(content) > ? LIMIT 1''', (MAX_RECORD,)).fetchone(),
                 'freeze-publication-record-size')
        rows = db.execute('SELECT sequence, request, content FROM main.deliveries ORDER BY sequence LIMIT ?',
                          (MAX_EVENTS + 1,)).fetchall()
        _require(len(rows) <= MAX_EVENTS, 'freeze-publication-history-count')
        receipts, identities, sources, history_inputs, history_refs = {}, set(), set(), set(), []
        head = None
        for ordinal, (sequence, request, raw) in enumerate(rows, 1):
            try:
                command, authorization, payload = _decode_delivery(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError, UnicodeDecodeError) as error:
                raise ValueError('freeze-publication-record-content') from error
            self._command_scope(command)
            _parse_intent_payload(payload, command)
            _require(
                _ref(authorization) and authorization.owner == BP03_POLICY_OWNER
                and digest_bytes(payload) == command.payload_digest
                and raw == _encode_delivery(command, authorization, payload)
                and sequence == ordinal and request == command.request and request not in receipts
                and command.expected_previous == (head.reference if head else None)
                and (head is None or head.command.issued_at <= command.issued_at)
                and command.source_reference not in sources
                and not {command.reference.identity, command.delivery_identity}.intersection(identities),
                'freeze-publication-record-integrity',
            )
            head = _delivery_receipt(command, authorization, payload, raw, historical=False)
            receipts[request] = head
            sources.add(command.source_reference)
            input_refs = (command.scope, command.freeze_authority, command.publication_authority, command.consumer,
                          command.source_reference, command.kernel, command.decision, authorization)
            history_inputs.update(ref.identity for ref in input_refs if ref.owner == BP04_OWNER)
            identities.update((command.reference.identity, command.delivery_identity))
            history_refs.extend((*_references(command), authorization, head.reference))
        _require(not identities.intersection(history_inputs) and _consistent_versions(history_refs),
                 'freeze-publication-history-version-conflict')
        _require(stored[0][1:] == (len(rows), head.reference.digest if head else None), 'freeze-publication-store-head')
        return head, receipts, identities, sources, history_refs

    def publish(self, *, source_store, selected, observed, source_command, expected_source, source_frame,
                authorization, auth_frame, lineage, now, verify):
        """Read one committed BP05 intent and durably record its BP04 delivery envelope."""
        self._command_scope(selected)
        self._command_scope(observed)
        command = observed
        _require(selected == observed and _tick(now) and command.issued_at == now and _ref(lineage),
                 'freeze-publication-command-selection')
        _require(type(source_store) is FreezeDecisionStore, 'freeze-publication-source-store')
        _require(_authorization(authorization) and authorization.command == command.reference
                 and authorization.observed_at == now, 'freeze-publication-authorization')
        _verify_frame(
            auth_frame, authorization.reference, 'freeze-publication-authorization', authorization.issuer,
            policy=command.publication_authority, subject=command.kernel, execution=command.reference,
            reader=command.publication_authority, lineage=lineage, now=now, purpose=BP04_PUBLISH_PURPOSE,
            verify=verify, reason='freeze-publication-auth-proof',
        )
        intent = source_store.read_publication(
            command=source_command, expected=expected_source, frame=source_frame,
            reader=command.publication_authority, lineage=lineage, now=now, verify=verify,
        )
        _require(
            type(intent) is PublicationIntent
            and (intent.scope, intent.authority, intent.reference, intent.kind, intent.kernel, intent.decision) == (
                command.scope, command.freeze_authority, command.source_reference,
                command.kind, command.kernel, command.decision,
            )
            and digest_bytes(intent.payload) == command.payload_digest,
            'freeze-publication-intent-mismatch',
        )
        _parse_intent_payload(intent.payload, command)
        frames = (auth_frame, source_frame)
        with _open_transaction(self._uri, write=True, prefix='freeze-publication-store') as db:
            head, receipts, identities, sources, history_refs = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(existing.command == command and existing.payload == intent.payload,
                         'freeze-publication-request-conflict')
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, intent.reference, lineage),
                    now=now, prefix='freeze-publication',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'freeze-publication-history-count')
            _require(command.expected_previous == (head.reference if head else None),
                     'freeze-publication-expected-head')
            _require(head is None or head.command.issued_at <= command.issued_at,
                     'freeze-publication-time-regression')
            outputs = {command.reference.identity, command.delivery_identity}
            _require(command.source_reference not in sources and not outputs.intersection(identities),
                     'freeze-publication-identity-claimed')
            existing_refs = tuple(_references((
                command.scope, command.freeze_authority, command.publication_authority, command.consumer,
                command.source_reference, command.kernel, command.decision, command.expected_previous,
                authorization.reference, authorization.issuer, intent.reference, lineage, _access_records(frames),
            )))
            _require(not any(ref.owner == BP04_OWNER and ref.identity in outputs for ref in existing_refs),
                     'freeze-publication-output-identity-conflict')
            raw = _encode_delivery(command, authorization.reference, intent.payload)
            _require(len(raw) <= MAX_RECORD, 'freeze-publication-record-size')
            receipt = _delivery_receipt(command, authorization.reference, intent.payload, raw, historical=False)
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference),
                now=now, prefix='freeze-publication',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.deliveries VALUES (?, ?, ?)', (sequence, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            stored, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'freeze-publication-commit-integrity')
            return receipt

    def read_delivery(self, *, command, expected, frame, reader, lineage, now, verify):
        """Read one persisted BP04 delivery envelope under protected proof for BP02 consumption."""
        self._command_scope(command)
        _require(_bp04_ref(expected) and expected.identity == command.delivery_identity
                 and _bp02_ref(reader) and reader == self._consumer and _ref(lineage) and _tick(now),
                 'freeze-delivery-read-selection')
        _require(now >= command.issued_at, 'freeze-delivery-read-time')
        _verify_frame(
            frame, expected, 'freeze-publication-delivery', command.publication_authority,
            policy=command.publication_authority, subject=command.kernel, execution=command.reference,
            reader=reader, lineage=lineage, now=now, purpose=BP04_DELIVERY_READ_PURPOSE,
            verify=verify, reason='freeze-delivery-read-proof',
        )
        with _open_transaction(self._uri, prefix='freeze-publication-store') as db:
            _, receipts, _, _, history_refs = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'freeze-delivery-read-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='freeze-delivery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)


class FreezeActivationConsumerStore:
    """BP02-owned durable consumer applying BP04-delivered zero-target freeze/revocation bindings."""

    def __init__(self, path, *, scope, freeze_authority, publication_authority, consumer, create=False):
        _require(
            _ref(scope) and _bp05_ref(freeze_authority) and _bp04_ref(publication_authority)
            and _bp02_ref(consumer) and type(create) is bool,
            'bp02-activation-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._freeze_authority = freeze_authority
        self._publication_authority = publication_authority
        self._consumer = consumer
        self._binding = _canonical({
            'format': FORMAT, 'owner': BP02_OWNER, 'scope': asdict(scope),
            'freeze_authority': asdict(freeze_authority),
            'publication_authority': asdict(publication_authority), 'consumer': asdict(consumer),
        })
        with _open_transaction(self._uri, write=create, create=create, prefix='bp02-activation-store') as db:
            if create:
                _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(),
                         'bp02-activation-store-not-empty')
                db.execute('CREATE TABLE main.binding (content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT)')
                db.execute('''CREATE TABLE main.activations (
                    sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE, content BLOB NOT NULL
                )''')
                db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (self._binding,))
            self._history(db)

    def _command_scope(self, command):
        _require(
            _apply_command(command) and (
                command.scope, command.freeze_authority, command.publication_authority, command.consumer
            ) == (self._scope, self._freeze_authority, self._publication_authority, self._consumer),
            'bp02-activation-command-selection',
        )

    @staticmethod
    def _transition(command, head, identities, deliveries, sources):
        _require(command.activations == (), 'bp02-activation-target-conflict')
        _require(command.expected_previous == (head.reference if head else None), 'bp02-activation-stale-head')
        _require(head is None or head.command.issued_at <= command.issued_at, 'bp02-activation-time-regression')
        _require(
            command.delivery_reference not in deliveries and command.source_reference not in sources
            and not {command.reference.identity, command.application_identity}.intersection(identities),
            'bp02-activation-identity-claimed',
        )
        if command.kind == 'kernel-freeze-decision-revoked':
            _require(
                head is not None and head.state == 'active'
                and (command.decision, command.kernel) == (head.command.decision, head.command.kernel),
                'bp02-activation-revoke-current',
            )

    def _history(self, db):
        _require({row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
                 == BP02_TABLES, 'bp02-activation-store-tables')
        stored = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
        _require(len(stored) == 1 and stored[0][0] == self._binding, 'bp02-activation-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.activations WHERE typeof(content) <> 'blob'
                                  OR length(content) > ? LIMIT 1''', (MAX_RECORD,)).fetchone(),
                 'bp02-activation-record-size')
        rows = db.execute('SELECT sequence, request, content FROM main.activations ORDER BY sequence LIMIT ?',
                          (MAX_EVENTS + 1,)).fetchall()
        _require(len(rows) <= MAX_EVENTS, 'bp02-activation-history-count')
        receipts, identities, deliveries, sources, history_inputs, history_refs = {}, set(), set(), set(), set(), []
        head = None
        for ordinal, (sequence, request, raw) in enumerate(rows, 1):
            try:
                command, authorization = _decode_application(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('bp02-activation-record-content') from error
            self._command_scope(command)
            _require(
                _ref(authorization) and authorization.owner == BP03_POLICY_OWNER
                and raw == _encode_application(command, authorization)
                and sequence == ordinal and request == command.request and request not in receipts,
                'bp02-activation-record-integrity',
            )
            self._transition(command, head, identities, deliveries, sources)
            head = _application_receipt(command, authorization, raw, historical=False)
            receipts[request] = head
            deliveries.add(command.delivery_reference)
            sources.add(command.source_reference)
            input_refs = (command.scope, command.freeze_authority, command.publication_authority, command.consumer,
                          command.delivery_reference, command.source_reference, command.kernel, command.decision,
                          authorization)
            history_inputs.update(ref.identity for ref in input_refs if ref.owner == BP02_OWNER)
            identities.update((command.reference.identity, command.application_identity))
            history_refs.extend((*_references(command), authorization, head.reference))
        _require(not identities.intersection(history_inputs) and _consistent_versions(history_refs),
                 'bp02-activation-history-version-conflict')
        _require(stored[0][1:] == (len(rows), head.reference.digest if head else None), 'bp02-activation-store-head')
        return head, receipts, identities, deliveries, sources, history_refs

    def apply(self, *, publication_store, selected, observed, publish_command, expected_delivery, delivery_frame,
              authorization, auth_frame, lineage, now, verify):
        """Consume one BP04-delivered freeze/revocation envelope into BP02 local state."""
        self._command_scope(selected)
        self._command_scope(observed)
        command = observed
        _require(selected == observed and _tick(now) and command.issued_at == now and _ref(lineage),
                 'bp02-activation-command-selection')
        _require(command.activations == (), 'bp02-activation-target-conflict')
        _require(type(publication_store) is FreezePublicationStore, 'bp02-activation-publication-store')
        _require(_authorization(authorization) and authorization.command == command.reference
                 and authorization.observed_at == now, 'bp02-activation-authorization')
        _verify_frame(
            auth_frame, authorization.reference, 'bp02-activation-authorization', authorization.issuer,
            policy=command.consumer, subject=command.kernel, execution=command.reference,
            reader=command.consumer, lineage=lineage, now=now, purpose=BP02_APPLY_PURPOSE,
            verify=verify, reason='bp02-activation-auth-proof',
        )
        delivery = publication_store.read_delivery(
            command=publish_command, expected=expected_delivery, frame=delivery_frame,
            reader=command.consumer, lineage=lineage, now=now, verify=verify,
        )
        _require(
            type(delivery) is DeliveryReceipt and (
                delivery.command.scope, delivery.command.freeze_authority,
                delivery.command.publication_authority, delivery.command.consumer,
                delivery.reference, delivery.command.source_reference, delivery.command.kind,
                delivery.command.kernel, delivery.command.decision, delivery.command.payload_digest,
            ) == (
                command.scope, command.freeze_authority, command.publication_authority, command.consumer,
                command.delivery_reference, command.source_reference, command.kind,
                command.kernel, command.decision, command.payload_digest,
            ),
            'bp02-activation-delivery-mismatch',
        )
        _parse_intent_payload(delivery.payload, command)
        frames = (auth_frame, delivery_frame)
        with _open_transaction(self._uri, write=True, prefix='bp02-activation-store') as db:
            head, receipts, identities, deliveries, sources, history_refs = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(existing.command == command, 'bp02-activation-request-conflict')
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, delivery.reference, lineage),
                    now=now, prefix='bp02-activation',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'bp02-activation-history-count')
            self._transition(command, head, identities, deliveries, sources)
            outputs = {command.reference.identity, command.application_identity}
            existing_refs = tuple(_references((
                command.scope, command.freeze_authority, command.publication_authority, command.consumer,
                command.delivery_reference, command.source_reference, command.kernel, command.decision,
                command.expected_previous, authorization.reference, authorization.issuer, delivery.reference,
                lineage, _access_records(frames),
            )))
            _require(not any(ref.owner == BP02_OWNER and ref.identity in outputs for ref in existing_refs),
                     'bp02-activation-output-identity-conflict')
            raw = _encode_application(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'bp02-activation-record-size')
            receipt = _application_receipt(command, authorization.reference, raw, historical=False)
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference),
                now=now, prefix='bp02-activation',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.activations VALUES (?, ?, ?)', (sequence, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            stored, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'bp02-activation-commit-integrity')
            return receipt

    def read_current(self, *, command, expected, frame, reader, lineage, now, verify):
        """Read the current active BP02 freeze application under protected proof."""
        self._command_scope(command)
        _require(_bp02_ref(expected) and expected.identity == command.application_identity
                 and _ref(reader) and _ref(lineage) and _tick(now), 'bp02-activation-current-selection')
        _require(now >= command.issued_at, 'bp02-activation-current-time')
        _verify_frame(
            frame, expected, 'bp02-activation-current', command.consumer,
            policy=command.consumer, subject=command.kernel, execution=command.reference,
            reader=reader, lineage=lineage, now=now, purpose=BP02_CURRENT_PURPOSE,
            verify=verify, reason='bp02-activation-current-proof',
        )
        with _open_transaction(self._uri, prefix='bp02-activation-store') as db:
            head, _, _, _, _, history_refs = self._history(db)
            _require(head is not None and head.state == 'active'
                     and (head.command, head.reference) == (command, expected),
                     'bp02-activation-not-active')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='bp02-activation-current')
            _require(problem is None, problem)
            return head

    def recover(self, *, command, expected, frame, reader, lineage, now, verify):
        """Read one historical BP02 application receipt even after revocation or replacement."""
        self._command_scope(command)
        _require(_bp02_ref(expected) and expected.identity == command.application_identity
                 and _ref(reader) and _ref(lineage) and _tick(now), 'bp02-activation-history-selection')
        _require(now >= command.issued_at, 'bp02-activation-history-time')
        _verify_frame(
            frame, expected, 'bp02-activation-history', command.consumer,
            policy=command.consumer, subject=command.kernel, execution=command.reference,
            reader=reader, lineage=lineage, now=now, purpose=BP02_HISTORY_PURPOSE,
            verify=verify, reason='bp02-activation-history-proof',
        )
        with _open_transaction(self._uri, prefix='bp02-activation-store') as db:
            _, receipts, _, _, _, history_refs = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'bp02-activation-history-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='bp02-activation-history')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
