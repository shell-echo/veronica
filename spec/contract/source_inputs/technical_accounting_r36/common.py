"""Shared types, SQLite transaction guards, and proof helpers for r36 BP03R1 accounting."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
import sqlite3
from typing import Optional

from contract_subject_r36.artifact_assessment import _canonical
from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.subject import digest_bytes
from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, _ref, _token, _window


USAGE_OWNER = 'BP03R1 Usage Accounting Authority'
BUDGET_OWNER = 'BP03R1 Budget Accounting Authority'
SETTLEMENT_OWNER = 'BP03R1 Settlement Accounting Authority'
BP04_EXECUTOR_OWNER = 'BP04 Accounting Application Executor'
LINEAGE_OWNER = 'Lineage Authority'

DECISION_OUTCOMES = frozenset(('allowed', 'denied', 'unresolved'))
MAX_EVENTS = 128
MAX_RECORD = 32_768
TABLES = frozenset(('binding', 'events', 'outbox'))


@dataclass(frozen=True)
class AccountingLineage:
    business_application: Ref
    client_application: Ref
    tenant: Ref
    principal: Ref


@dataclass(frozen=True)
class DimensionUnit:
    dimension: Ref
    unit: Ref
    normalization_rule: Optional[Ref] = None


@dataclass(frozen=True)
class ApplicationAuthorization:
    reference: Ref
    executor: Ref
    decision: Ref
    lineage: AccountingLineage
    observed_at: int
    expires_at: int
    outcome: str


def is_int(value):
    return type(value) is int


def owner_ref(value, owner):
    return _ref(value) and value.owner == owner


def lineage_valid(lineage):
    return (
        type(lineage) is AccountingLineage
        and all(owner_ref(item, LINEAGE_OWNER) for item in (
            lineage.business_application, lineage.client_application, lineage.tenant, lineage.principal,
        ))
    )


def dimension_unit_valid(dim_unit):
    return (
        type(dim_unit) is DimensionUnit
        and _ref(dim_unit.dimension) and _ref(dim_unit.unit)
        and (dim_unit.normalization_rule is None or _ref(dim_unit.normalization_rule))
    )


def content_digest(record, format_tag):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'format': format_tag, 'kind': type(record).__name__, 'content': content}))


def application_auth_valid(auth, format_tag):
    return (
        type(auth) is ApplicationAuthorization
        and owner_ref(auth.reference, BP04_EXECUTOR_OWNER)
        and owner_ref(auth.executor, BP04_EXECUTOR_OWNER)
        and _ref(auth.decision) and lineage_valid(auth.lineage)
        and _window(auth.observed_at, auth.expires_at)
        and auth.outcome == 'allowed'
        and auth.reference.digest == content_digest(auth, format_tag)
    )


def state_ref(owner, identity, revision, payload):
    return Ref(owner, identity, str(revision), digest_bytes(_canonical(payload)))


def next_rev(reference):
    return int(reference.revision) + 1


def decode_lineage(raw):
    return AccountingLineage(
        Ref(**raw['business_application']),
        Ref(**raw['client_application']),
        Ref(**raw['tenant']),
        Ref(**raw['principal']),
    )


def decode_dimension_unit(raw):
    rule = None if raw.get('normalization_rule') is None else Ref(**raw['normalization_rule'])
    return DimensionUnit(Ref(**raw['dimension']), Ref(**raw['unit']), rule)


def verify_protected_frame(frame, artifact, artifact_class, issuer, *, policy, subject, execution,
                           reader, lineage, now, purpose, verify, reason):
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


def init_store_tables(db, binding_bytes, *, reason_prefix):
    _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(),
             reason_prefix + '-store-not-empty')
    db.execute('CREATE TABLE main.binding (content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT)')
    db.execute('''CREATE TABLE main.events (
        sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE, content BLOB NOT NULL
    )''')
    db.execute('CREATE TABLE main.outbox (sequence INTEGER PRIMARY KEY, message BLOB NOT NULL)')
    db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (binding_bytes,))


def load_store_rows(db, expected_binding, *, reason_prefix):
    _require({row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
             == TABLES, reason_prefix + '-store-tables')
    stored = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
    _require(len(stored) == 1 and stored[0][0] == expected_binding, reason_prefix + '-store-binding')
    _require(not db.execute('''SELECT 1 FROM main.events WHERE typeof(content) <> 'blob'
                              OR length(content) > ? LIMIT 1''', (MAX_RECORD,)).fetchone()
             and not db.execute('''SELECT 1 FROM main.outbox WHERE typeof(message) <> 'blob'
                                  OR length(message) > ? LIMIT 1''', (MAX_RECORD,)).fetchone(),
             reason_prefix + '-record-size')
    events = db.execute('SELECT sequence, request, content FROM main.events ORDER BY sequence LIMIT ?',
                        (MAX_EVENTS + 1,)).fetchall()
    outbox = db.execute('SELECT sequence, message FROM main.outbox ORDER BY sequence LIMIT ?',
                        (MAX_EVENTS + 1,)).fetchall()
    _require(len(events) == len(outbox) <= MAX_EVENTS, reason_prefix + '-history-count')
    return stored[0], events, outbox


@contextmanager
def open_sqlite_tx(uri, *, write=False, create=False, reason_prefix='accounting'):
    mode = 'rwc' if create else ('rw' if write else 'ro')
    try:
        db = sqlite3.connect(f'{uri}?mode={mode}', uri=True, isolation_level=None, timeout=5.0)
    except sqlite3.Error as error:
        raise ValueError(reason_prefix + '-store-open') from error
    in_tx = False
    try:
        db.execute('PRAGMA busy_timeout = 5000')
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), reason_prefix + '-store-isolation')
        if write:
            db.execute('PRAGMA synchronous = FULL')
            _require(db.execute('PRAGMA synchronous').fetchone() == (2,), reason_prefix + '-store-durability')
            mode_row = db.execute('PRAGMA journal_mode').fetchone()
            _require(mode_row is not None and str(mode_row[0]).lower() not in ('memory', 'off'),
                     reason_prefix + '-store-journal')
            db.execute('BEGIN IMMEDIATE')
        else:
            db.execute('BEGIN DEFERRED')
        in_tx = True
        yield db
        if in_tx:
            db.execute('COMMIT' if write else 'ROLLBACK')
            in_tx = False
    except BaseException:
        if in_tx:
            try:
                db.execute('ROLLBACK')
            except sqlite3.Error:
                pass
        raise
    finally:
        db.close()


def validate_token_list(items):
    return type(items) is tuple and len(items) > 0 and all(_token(item) for item in items) and len(set(items)) == len(items)
