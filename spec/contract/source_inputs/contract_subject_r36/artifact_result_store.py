"""Keep one selected ContractArtifactGate result history in a local fixture."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
import json
from typing import Optional

from evidence_trust_r36.model import DIGEST, Ref, _ref, _token

from .artifact_assessment import Verdict, _canonical
from .artifact_result import Candidate, _candidate, _issuer, candidate_digest, compare_result
from .subject import digest_bytes


FORMAT = 'r36-artifact-result-history-fixture-v1'
MAX_EVENTS = 128
MAX_EVENT_BYTES = 16_384
# A revocation can add three maximal serialized references, a predecessor, and a longer request.
REVOCATION_BYTES = 4096
CANDIDATE_REFS = (
    'reference', 'issuer', 'definition', 'subject', 'applicability', 'policy', 'assessment', 'manifest', 'bundle',
)


@dataclass(frozen=True)
class Change:
    request: str
    action: str
    candidate: Candidate
    previous: Optional[str]
    observed_at: int
    observation: Ref
    authorization: Ref
    revocation_reason: Optional[Ref] = None


@dataclass(frozen=True)
class RevocationObservation:
    issuer: Ref
    command: Change
    status: str
    expires_at: int


@dataclass(frozen=True)
class Receipt:
    checkpoint: str
    change: Change
    historical: bool = False
    gate_passed: bool = field(default=False, init=False)
    domain_operation_granted: bool = field(default=False, init=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _checkpoint(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None


def _tick(value):
    return type(value) is int and 0 <= value < 2**63


def _decode(raw):
    change = json.loads(raw)['change']
    candidate = change['candidate']
    for name in CANDIDATE_REFS:
        candidate[name] = Ref(**candidate[name])
    for name in ('current_inputs', 'predecessors'):
        candidate[name] = tuple(Ref(**ref) for ref in candidate[name])
    candidate['verdicts'] = tuple(Verdict(**verdict) for verdict in candidate['verdicts'])
    change['candidate'] = Candidate(**candidate)
    for name in ('observation', 'authorization'):
        change[name] = Ref(**change[name])
    if change['revocation_reason'] is not None:
        change['revocation_reason'] = Ref(**change['revocation_reason'])
    return Change(**change)


class ResultStore:
    """Use a dedicated SQLite connection for one exact definition and subject."""

    _format = FORMAT
    _change_type = Change
    _decode_change = staticmethod(_decode)
    _max_event_bytes = MAX_EVENT_BYTES
    _revocation_bytes = REVOCATION_BYTES

    @staticmethod
    def _candidate_valid(candidate):
        return _candidate(candidate) and candidate.reference.digest == candidate_digest(candidate)

    def __init__(self, db, *, definition, subject, issuer, create=False):
        _require(all(_ref(ref) for ref in (definition, subject, issuer)), 'result-store-key')
        self._db = db
        self._key = definition, subject, issuer
        self._binding = _canonical({'format': self._format, 'definition': asdict(definition),
                                    'subject': asdict(subject), 'issuer': asdict(issuer)})
        with self._transaction(write=create):
            if create:
                _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(),
                         'result-store-not-empty')
                db.execute('''CREATE TABLE main.binding (
                    content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT
                )''')
                db.execute('''CREATE TABLE main.events (
                    sequence INTEGER PRIMARY KEY,
                    request TEXT NOT NULL UNIQUE,
                    checkpoint TEXT NOT NULL UNIQUE,
                    content BLOB NOT NULL
                )''')
                db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (self._binding,))
            self._history()

    @contextmanager
    def _transaction(self, *, write):
        db = self._db
        _require(db.isolation_level is None and not db.in_transaction, 'result-store-transaction')
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'result-store-isolation')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            if write:
                mode, = db.execute('PRAGMA main.journal_mode').fetchone()
                _require(mode in ('delete', 'truncate', 'persist', 'wal', 'memory'), 'result-store-journal')
            yield
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                db.execute('ROLLBACK')
            raise

    def _encode(self, change):
        _require(type(change) is self._change_type and _token(change.request) and _tick(change.observed_at)
                 and _ref(change.observation) and _ref(change.authorization)
                 and type(change.action) is str and change.action in ('issue', 'replace', 'revoke'),
                 'result-change-input')
        candidate = change.candidate
        _require(self._candidate_valid(candidate),
                 'result-change-candidate')
        _require((candidate.definition, candidate.subject, candidate.issuer) == self._key
                 and candidate.reference.owner == candidate.issuer.owner, 'result-change-scope')
        if change.action == 'issue':
            _require(change.previous is None, 'result-expected-absence')
        else:
            _require(_checkpoint(change.previous), 'result-expected-current')
        if change.action == 'revoke':
            _require(_ref(change.revocation_reason), 'result-revocation-reason')
        else:
            _require(change.revocation_reason is None
                     and candidate.valid_from <= change.observed_at < candidate.expires_at, 'result-change-validity')
        raw = _canonical({'format': self._format, 'change': asdict(change)})
        limit = self._max_event_bytes if change.action == 'revoke' else self._max_event_bytes - self._revocation_bytes
        _require(len(raw) <= limit, 'result-event-size')
        return raw

    @staticmethod
    def _transition(change, head, identities, evaluations):
        if change.action == 'issue':
            _require(head is None, 'result-expected-absence')
        else:
            _require(head is not None and change.previous == head.checkpoint, 'result-expected-current')
            _require(change.observed_at >= head.change.observed_at, 'result-observation-regression')
        candidate = change.candidate
        if change.action == 'revoke':
            _require(head.change.action != 'revoke' and candidate == head.change.candidate, 'result-revoke-current')
            _require(change.observation != head.change.observation, 'result-revocation-observation')
        else:
            _require(candidate.reference.identity not in identities, 'result-identity-claimed')
            evaluation = candidate.assessment
            _require((evaluation.owner, evaluation.identity) not in evaluations, 'result-evaluation-claimed')

    def _history(self):
        db = self._db
        binding = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
        _require(len(binding) == 1 and binding[0][0] == self._binding, 'result-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.events
            WHERE typeof(content) <> 'blob' OR length(content) > ? LIMIT 1''', (self._max_event_bytes,)).fetchone(),
            'result-event-size')
        rows = db.execute('SELECT sequence, request, checkpoint, content FROM main.events ORDER BY sequence LIMIT ?',
                          (MAX_EVENTS + 1,)).fetchall()
        _require(len(rows) <= MAX_EVENTS, 'result-history-limit')
        head, entries, identities, evaluations = None, {}, set(), set()
        for ordinal, (sequence, request, checkpoint, raw) in enumerate(rows, 1):
            try:
                change = self._decode_change(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('result-event-content') from error
            _require(self._encode(change) == raw and sequence == ordinal and request == change.request
                     and request not in entries and checkpoint == digest_bytes(raw), 'result-event-integrity')
            self._transition(change, head, identities, evaluations)
            head = Receipt(checkpoint, change)
            entries[request] = raw, head
            identities.add(change.candidate.reference.identity)
            evaluation = change.candidate.assessment
            evaluations.add((evaluation.owner, evaluation.identity))
        _require(binding[0][1:] == (len(rows), head.checkpoint if head is not None else None),
                 'result-store-head')
        return head, entries, identities, evaluations

    def _append(self, selected, observed, now, verify_new):
        raw = self._encode(observed)
        _require(self._encode(selected) == raw and _tick(now), 'result-change-selection')
        with self._transaction(write=True):
            head, entries, identities, evaluations = self._history()
            existing = entries.get(observed.request)
            if existing is not None:
                _require(existing[0] == raw, 'result-request-conflict')
                return replace(existing[1], historical=True)
            _require(observed.observed_at == now, 'result-change-current')
            limit = MAX_EVENTS if observed.action == 'revoke' else MAX_EVENTS - 1
            _require(len(entries) < limit, 'result-history-limit')
            self._transition(observed, head, identities, evaluations)
            verify_new()
            checkpoint = digest_bytes(raw)
            self._db.execute('INSERT INTO main.events VALUES (?, ?, ?, ?)',
                             (len(entries) + 1, observed.request, checkpoint, raw))
            self._db.execute('UPDATE main.binding SET event_count = ?, head = ?', (len(entries) + 1, checkpoint))
            stored, written, _, _ = self._history()
            _require(stored.checkpoint == checkpoint and len(written) == len(entries) + 1,
                     'result-commit-checkpoint')
            return stored

    def record(self, *, selected, observed, selected_issuer, issuer, gate, selected_assessment, assessment,
               evidence, reader, lineage, now, root, verify):
        """Recheck the selected assessment before appending a first result or replacement."""
        _require(type(observed) is Change and observed.action in ('issue', 'replace'), 'result-record-action')

        def verify_new():
            _require(_issuer(issuer, observed.candidate, now)
                     and (issuer.observation, issuer.authorization) == (observed.observation, observed.authorization),
                     'result-change-issuer')
            checked = compare_result(selected.candidate, observed.candidate, selected_issuer, issuer, gate,
                                     selected_assessment, assessment, evidence, reader=reader, lineage=lineage,
                                     now=now, root=root, verify=verify)
            _require(checked.state == 'revalidated', checked.reason)

        return self._append(selected, observed, now, verify_new)

    def revoke(self, *, selected, observed, selected_issuer, issuer, now):
        """Append the selected fixture revocation over the exact current head."""
        _require(type(observed) is self._change_type and observed.action == 'revoke', 'result-revoke-action')

        def verify_new():
            for observation in (selected_issuer, issuer):
                _require(type(observation) is RevocationObservation and _ref(observation.issuer)
                         and observation.issuer == observed.candidate.issuer
                         and type(observation.status) is str and observation.status == 'authorized-revocation'
                         and _tick(observation.expires_at) and now < observation.expires_at
                         and self._encode(observation.command) == self._encode(observed),
                         'result-revocation-issuer')
            _require(selected_issuer == issuer, 'result-revocation-issuer')

        return self._append(selected, observed, now, verify_new)

    def recover(self, *, request, expected_checkpoint):
        """Read the original local receipt even after replacement or revocation."""
        _require(_token(request) and _checkpoint(expected_checkpoint), 'result-recovery-input')
        with self._transaction(write=False):
            _, entries, _, _ = self._history()
            existing = entries.get(request)
            _require(existing is not None and existing[1].checkpoint == expected_checkpoint,
                     'result-recovery-selection')
            return replace(existing[1], historical=True)

    def read_current(self, *, expected_result, expected_checkpoint, now):
        """Read the exact active local record at the selected fixture tick."""
        _require(_ref(expected_result) and _checkpoint(expected_checkpoint) and _tick(now), 'result-current-input')
        with self._transaction(write=False):
            head, _, _, _ = self._history()
            _require(head is not None and head.checkpoint == expected_checkpoint
                     and head.change.action != 'revoke' and head.change.candidate.reference == expected_result,
                     'result-current-selection')
            candidate = head.change.candidate
            _require(max(candidate.valid_from, head.change.observed_at) <= now < candidate.expires_at,
                     'result-current-validity')
            return head
