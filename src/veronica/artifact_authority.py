"""Local r36 scan and eligibility authorities, scoped to one immutable revision."""
from dataclasses import asdict
from hashlib import sha256
import json
import sqlite3
from contextlib import closing
from uuid import uuid4

from artifact_eligibility_r36 import eligibility_store as art
from evidence_trust_r36.model import Ref
from technical_accounting_r36 import common as acc
from veronica.adapters.artifact_scan_boundary import RULES
from veronica.trust_runtime import LocalHmacTrustRuntime, make_ref as ref, seal_with

PURPOSE = 'session-file-delivery'


def identity(value):
    return sha256(value.encode()).hexdigest()


class ArtifactAuthority:
    def __init__(self, root, owner, row, now, *, create=False):
        tenant, principal, session = owner
        self.row = row
        self.now = now
        self.scope = ref('Artifact Governance Scope', identity(tenant + '/' + session))
        self.lineage = acc.AccountingLineage(*(ref(acc.LINEAGE_OWNER, identity(part)) for part in
            ('workspace', 'studio', 'tenant-' + tenant, 'principal-' + principal)))
        self.scan = ref(art.SCAN_OWNER, 'delivery-scan')
        self.elig = ref(art.ELIGIBILITY_OWNER, 'delivery-eligibility')
        self.handling = ref(art.BP03R2_OWNER, 'session-export')
        self.revision = ref('BP02 Artifact Authority', row['revision_id'], row['subject'])
        self.rules = tuple(ref('BP03R3 Policy Authority', item) for item in
                           ('private-session-export', RULES, 'static-attachment'))
        self.trust = LocalHmacTrustRuntime()
        self.common = dict(lineage_ref=self.lineage.principal, now=now, verify=self.trust.verify)
        directory = root / row['revision_id']
        self.journal = directory / 'withdrawals.sqlite'
        if create:
            directory.mkdir(mode=0o700)
        kwargs = dict(scope=self.scope, lineage=self.lineage, create=create)
        self.scans = art.ArtifactScanStore(directory / 'scan.sqlite', authority=self.scan, **kwargs)
        self.decisions = art.ArtifactEligibilityStore(directory / 'eligibility.sqlite', authority=self.elig,
            scan_authority=self.scan, data_handling_authority=self.handling, **kwargs)

    def frame(self, authority, execution, record, kind, issuer, purpose):
        return self.trust.make_frame(policy_ref=authority, scope=self.scope, execution=execution,
            artifact=record, artifact_class=kind, issuer=issuer, purpose=purpose,
            reader=authority, lineage_principal=self.lineage.principal, now=self.now)

    def authorization(self, cmd, scan):
        tag = art.SCAN_FORMAT if scan else art.ELIGIBILITY_FORMAT
        issuer = ref(art.BP03_AUTH_OWNER, 'session-authorizer')
        auth = seal_with(art.ActionAuthorization(ref(art.BP03_AUTH_OWNER, 'auth-' + cmd.request),
            issuer, cmd.reference, self.lineage, self.now, self.now + 5, 'allowed' if scan else 'authorized'),
            lambda record: acc.content_digest(record, tag))
        frame = self.frame(cmd.authority, cmd.reference, auth.reference,
            'scan-authorization' if scan else 'eligibility-authorization', issuer,
            art.SCAN_RECORD_PURPOSE if scan else art.ELIGIBILITY_EVAL_PURPOSE)
        return dict(selected=cmd, observed=cmd, authorization=auth, auth_frame=frame, **self.common)

    def subject(self):
        r = self.row
        return (self.revision, r['sha256'], r['byte_length'], r['representation'], r['closure_digest'],
                PURPOSE, *self.rules)

    def record(self, observation):
        r = self.row
        key = uuid4().hex
        evidence = observation.evidence
        complete = observation.complete and all(p['allowed'] for p in r['predicates'].values())
        outcome = observation.outcome if complete or observation.outcome != 'passed' else 'failed'

        def predicate(owner, name):
            record = r['predicates'][name]
            return ref(owner, identity(json.dumps(record, sort_keys=True)))
        cmd = seal_with(art.ArtifactScanCommand(
            ref(art.SCAN_OWNER, 'scan-' + key), self.scope, self.scan, self.lineage, 'inspection',
            *self.subject(), ref('Scanner Attestation', evidence),
            predicate('BP03R3 ContentSafety', 'content'),
            predicate('BP03R3 InterpretationSafety', 'interpretation'),
            predicate(art.BP03R2_OWNER, 'export'),
            complete, outcome == 'unresolved', False, observation.reason == 'timeout',
            outcome, r['issued'], r['expires'], None, observation.reason, key, self.now), art.scan_digest)
        scan = self.scans.record_scan_decision(**self.authorization(cmd, True)).record
        r['scan'] = asdict(scan.reference)
        self.decide(scan, observation.reason if outcome == observation.outcome else 'predicate-denied', allow=complete)

    def decide(self, scan, reason, *, allow=False):
        r = self.row
        key = uuid4().hex
        permitted = (allow and scan.outcome == 'passed' and scan.valid_from <= self.now < scan.valid_until
                     and r['accepted'] and r['scope'] == self.scope.digest)
        handling = seal_with(art.DataHandlingDecisionRecord(
            ref(art.BP03R2_OWNER, 'export-' + key), self.handling, self.revision, PURPOSE,
            scan.reference, self.lineage, 'allowed' if permitted else 'denied', self.now,
            r['expires'] if permitted else self.now + 5), lambda rec: acc.content_digest(rec, art.ELIGIBILITY_FORMAT))
        previous = Ref(**r['decision']) if 'decision' in r else None
        cmd = seal_with(art.EvaluateArtifactEligibilityCommand(
            ref(art.ELIGIBILITY_OWNER, 'evaluate-' + key), self.scope, self.elig, self.lineage, 'delivery',
            *self.subject(), scan.reference, handling.reference, 'eligible' if permitted else 'denied',
            previous, reason, key, self.now), art.eligibility_digest)
        def frame(record, kind, issuer):
            return self.frame(self.elig, cmd.reference, record.reference, kind, issuer, art.ELIGIBILITY_EVAL_PURPOSE)
        auth = self.authorization(cmd, False)
        if previous is not None:
            # The authority and the catalog commit independently. Persist the exact
            # denied command before submission so a lost receipt can be recovered.
            raw = art._encode_elig(cmd, auth['authorization'].reference)
            with closing(sqlite3.connect(self.journal)) as journal, journal:
                journal.execute('CREATE TABLE IF NOT EXISTS intents (parent TEXT PRIMARY KEY, command BLOB, reason TEXT)')
                journal.execute('INSERT OR REPLACE INTO intents VALUES (?, ?, ?)', (previous.digest, raw, reason))
        decision = self.decisions.evaluate_eligibility(**auth, scan_record=scan,
            scan_frame=frame(scan, 'artifact-scan-decision', self.scan), data_handling_record=handling,
            data_handling_frame=frame(handling, 'data-handling-decision', self.handling)).record
        r['decision'] = asdict(decision.reference)
        r['status'] = 'available' if decision.outcome == 'eligible' else 'rejected'
        r['reason'] = reason

    def recover_withdrawals(self):
        if not self.journal.exists():
            return None
        restored = None
        with closing(sqlite3.connect(self.journal)) as journal:
            while True:
                previous = Ref(**self.row['decision'])
                pending = journal.execute('SELECT command, reason FROM intents WHERE parent=?',
                                          (previous.digest,)).fetchone()
                if pending is None:
                    return restored
                raw, reason = pending
                cmd, _ = art._decode_elig(raw)
                if (cmd.expected_previous != previous or cmd.artifact_revision != self.revision
                        or cmd.outcome != 'denied' or cmd.reason != reason):
                    raise PermissionError('invalid-withdrawal-intent')
                event = Ref(art.ELIGIBILITY_OWNER, 'event-' + cmd.reference.identity, '1', art.digest_bytes(raw))
                frame = self.frame(self.elig, cmd.reference, event, 'artifact-eligibility-receipt',
                                   self.elig, art.ELIGIBILITY_RECOVER_PURPOSE)
                try:
                    receipt = self.decisions.recover(command=cmd, expected=event, frame=frame,
                                                     reader=self.elig, **self.common)
                except ValueError as error:
                    if str(error) != 'eligibility-recovery-selection':
                        raise
                    # No commit. Revalidate the old head before retrying the denial.
                    self.decide(self.current(require_eligible=self.row['status'] == 'available'), reason)
                    self.row['status'] = 'revoked'
                    return reason
                self.row.update(decision=asdict(receipt.record.reference), status='revoked', reason=reason)
                restored = reason

    def current(self, *, require_eligible=True):
        def read(store, key, authority, kind, purpose):
            expected = Ref(**self.row[key])
            frame = self.frame(authority, expected, expected, kind, authority, purpose)
            return store.read_current(artifact_revision=self.revision, expected=expected, reader=authority,
                                      frame=frame, **self.common)
        scan = read(self.scans, 'scan', self.scan, 'artifact-scan-current', art.SCAN_READ_PURPOSE)
        decision = read(self.decisions, 'decision', self.elig, 'artifact-eligibility-current', art.ELIGIBILITY_READ_PURPOSE)
        actual = (scan.artifact_revision, scan.content_digest, scan.byte_length, scan.representation,
                  scan.closure_digest, scan.scan_purpose, scan.policy_revision, scan.rule_set_revision, scan.profile_revision)
        if (actual != self.subject() or decision.scan_decision != scan.reference or
                (require_eligible and (decision.outcome != 'eligible' or scan.outcome != 'passed'
                 or not all(p['allowed'] for p in self.row['predicates'].values())))
                or scan.valid_until != self.row['expires']
                or self.now < scan.valid_from):
            raise PermissionError('delivery-ineligible')
        return scan
