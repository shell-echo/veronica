"""Tests for BP05 Witness Execution Authority WitnessExecutionStore (B19 witness_applicability_v1 & witness_execution_v1)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hashlib
import hmac
from pathlib import Path
import secrets
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

SOURCE_INPUTS = Path(__file__).resolve().parents[2]
if str(SOURCE_INPUTS) not in sys.path:
    sys.path.insert(0, str(SOURCE_INPUTS))

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import (
    AuthorizationObservation,
    HandlingObservation,
    ReadRequest,
)
from evidence_trust_r36.model import Evidence, Ref, TrustCut, TrustPolicy, proof_message
from evidence_trust_r36.policy_store import Change, PolicyStore
from witness_scenario_r36 import execution_store as ws


def _ref(owner: str, identity: str, revision: str = '1') -> Ref:
    raw = f'{owner}|{identity}|{revision}'.encode('utf-8')
    return Ref(owner, identity, revision, 'sha256:' + hashlib.sha256(raw).hexdigest())


class WitnessExecutionStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db_path = self.root / 'bp05_witness_exec.sqlite'

        self.scope = _ref('BP05 Witness Scope', 'wit-scope-1')
        self.authority = _ref(ws.WITNESS_EXECUTION_OWNER, 'bp05-wit-auth-1')
        self.bp03_issuer = _ref(ws.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.lineage = ws.WitnessLineage(
            _ref(ws.LINEAGE_OWNER, 'biz-1'),
            _ref(ws.LINEAGE_OWNER, 'client-1'),
            _ref(ws.LINEAGE_OWNER, 'tenant-1'),
            _ref(ws.LINEAGE_OWNER, 'principal-1'),
        )
        self.other_lineage = ws.WitnessLineage(
            _ref(ws.LINEAGE_OWNER, 'biz-2'),
            _ref(ws.LINEAGE_OWNER, 'client-2'),
            _ref(ws.LINEAGE_OWNER, 'tenant-2'),
            _ref(ws.LINEAGE_OWNER, 'principal-2'),
        )
        self.scenario = _ref('BP05 Witness Scenario Authority', 'scen-exact-1', '1')
        self.target = _ref('Contract Subject Authority', 'subj-1', '1')
        self.keys = {}
        self.seq = 0
        self.store = ws.WitnessExecutionStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys.get((request.evidence.scope, key))
        if secret is None or method != 'fixture-hmac-sha256':
            return False
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def make_frame(self, *, artifact, artifact_class, issuer, execution, purpose, reader=None, now=20):
        self.seq += 1
        uid = f'ws{self.seq}'
        db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(db.close)
        policy_actor = _ref('BP05 Evidence Trust Authority', f'actor-{uid}')
        bp03_policy = _ref(ws.BP03_AUTH_OWNER, f'bp03-{uid}')
        key = _ref('Fixture Key Custodian', f'key-{uid}')
        secret = secrets.token_bytes(32)
        policy = TrustPolicy(
            _ref('BP05 Evidence Trust Authority', f'pol-{uid}'),
            artifact_class, purpose, issuer, 'fixture-hmac-sha256',
            key, _ref('Fixture Key Custodian', f'ver-{uid}'), bp03_policy,
            _ref('BP05 Evidence Trust Authority', 'rev-rule'), 0, 100_000,
        )
        pstore = PolicyStore(db, identity=f'pol-{uid}', artifact_class=artifact_class, authority=policy_actor, create=True)
        change = Change('issue', 'issue', policy, None, 0, policy_actor, _ref('Fixture Auth', f'iss-{uid}'), bp03_policy)
        cp = pstore.apply(selected=change, observed=change).checkpoint
        evidence = Evidence(artifact, artifact_class, issuer, self.authority, self.scope, execution, purpose)
        req = ReadRequest(
            _ref('Fixture Runner', f'req-{uid}'),
            self.authority if reader is None else reader,
            self.lineage.principal,
            'verify-artifact-proof', purpose, 'proof-projection', 'local-runner',
            _ref('BP05 Assessment Environment Authority', 'env'),
            evidence, policy.verification, cp,
        )
        handling = HandlingObservation(_ref('Data Handling Authority', f'h-{uid}'), req, now, now + 5, 'allowed')
        authz = AuthorizationObservation(_ref(ws.BP03_AUTH_OWNER, f'a-{uid}'), req, handling.reference, bp03_policy, now, now + 5, 'allowed')
        cut = TrustCut(policy.reference, policy.issuer, policy.key, policy.verification, bp03_policy,
                       policy.revocation, now, now + 5, 'current', 'current', 'allowed')
        tag = hmac.digest(secret, proof_message(policy, evidence), 'sha256')
        self.keys[(policy.scope, policy.key)] = secret
        return VerificationFrame(pstore, policy, evidence, evidence, cut, tag, req, handling, handling, authz, authz)

    def auth_pair(self, cmd, purpose, now=20):
        auth = ws._seal(
            ws.WitnessActionAuthorization(
                _ref(ws.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
                self.bp03_issuer, cmd.reference, self.lineage, now, now + 50, 'allowed',
            ),
        )
        frame = self.make_frame(
            artifact=auth.reference, artifact_class=ws.WITNESS_AUTH_CLASS,
            issuer=self.bp03_issuer, execution=cmd.reference, purpose=purpose, now=now,
        )
        return auth, frame

    def test_applicability_guards_execution_lifecycle_and_reopen(self):
        # 1. Alias 'latest' rejected fail-closed
        bad_alias = ws._seal(
            ws.RecordWitnessApplicabilityCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-alias'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-alias',
                scenario_ref=_ref('BP05 Witness Scenario Authority', 'latest', '1'),
                target_ref=self.target, decision='applicable',
                valid_from=10, expires_at=50, reason='try-alias', request='req-alias', issued_at=20,
            ),
        )
        aa, fa = self.auth_pair(bad_alias, ws.APPLICABILITY_PURPOSE, now=20)
        with self.assertRaisesRegex(ValueError, 'witness-command-scope'):
            self.store.record_applicability(
                selected=bad_alias, observed=bad_alias, authorization=aa, auth_frame=fa,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # 2. Unresolved & not_applicable block opening execution
        for dec in ('unresolved', 'not_applicable'):
            c_app = ws._seal(
                ws.RecordWitnessApplicabilityCommand(
                    reference=_ref(ws.WITNESS_EXECUTION_OWNER, f'cmd-app-{dec}'),
                    scope=self.scope, authority=self.authority, lineage=self.lineage,
                    execution_identity=f'wexec-{dec}', scenario_ref=self.scenario,
                    target_ref=self.target, decision=dec,
                    valid_from=10, expires_at=50, reason='eval', request=f'req-app-{dec}', issued_at=20,
                ),
            )
            a, f = self.auth_pair(c_app, ws.APPLICABILITY_PURPOSE, now=20)
            r_app = self.store.record_applicability(
                selected=c_app, observed=c_app, authorization=a, auth_frame=f,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )
            c_open_bad = ws._seal(
                ws.OpenWitnessExecutionCommand(
                    reference=_ref(ws.WITNESS_EXECUTION_OWNER, f'cmd-open-{dec}'),
                    scope=self.scope, authority=self.authority, lineage=self.lineage,
                    execution_identity=f'wexec-{dec}', expected_previous=r_app.entity.reference,
                    scenario_ref=self.scenario, branch_ref=_ref('BP05 Witness Branch', 'br-1'),
                    phase_cycle_detected=False, request=f'req-open-{dec}', issued_at=21,
                ),
            )
            ao, fo = self.auth_pair(c_open_bad, ws.OPEN_EXECUTION_PURPOSE, now=21)
            with self.assertRaisesRegex(ValueError, 'witness-applicability-blocks-execution'):
                self.store.open_execution(
                    selected=c_open_bad, observed=c_open_bad, authorization=ao, auth_frame=fo,
                    lineage_ref=self.lineage.principal, now=21, verify=self.verify,
                )

        # 3. Valid applicable -> expired window & phase cycle block open -> active open -> settle passed -> terminal immutable
        c_ok = ws._seal(
            ws.RecordWitnessApplicabilityCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-app-ok'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', scenario_ref=self.scenario,
                target_ref=self.target, decision='applicable',
                valid_from=10, expires_at=30, reason='matched', request='req-app-ok', issued_at=20,
            ),
        )
        a_ok, f_ok = self.auth_pair(c_ok, ws.APPLICABILITY_PURPOSE, now=20)
        r_ok = self.store.record_applicability(
            selected=c_ok, observed=c_ok, authorization=a_ok, auth_frame=f_ok,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertFalse(r_ok.formal_gate_passed or r_ok.kernel_frozen or r_ok.scenario_mutated or r_ok.production_approved)
        with self.assertRaises((ValueError, TypeError)):
            replace(r_ok, formal_gate_passed=True)

        # Replay returns historical=True
        self.assertEqual(
            self.store.record_applicability(
                selected=c_ok, observed=c_ok, authorization=a_ok, auth_frame=f_ok,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            ),
            replace(r_ok, historical=True),
        )

        # Conflict request payload, non-int now, time regression, and scenario mismatch all fail closed
        c_conf = ws._seal(
            ws.RecordWitnessApplicabilityCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-app-conf'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-conf', scenario_ref=self.scenario,
                target_ref=self.target, decision='applicable',
                valid_from=10, expires_at=30, reason='conflict', request='req-app-ok', issued_at=20,
            ),
        )
        aconf, fconf = self.auth_pair(c_conf, ws.APPLICABILITY_PURPOSE, now=20)
        with self.assertRaisesRegex(ValueError, 'witness-request-conflict'):
            self.store.record_applicability(
                selected=c_conf, observed=c_conf, authorization=aconf, auth_frame=fconf,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        with self.assertRaisesRegex(ValueError, 'witness-authorization'):
            self.store.record_applicability(
                selected=c_ok, observed=c_ok, authorization=a_ok, auth_frame=f_ok,
                lineage_ref=self.lineage.principal, now='20', verify=self.verify,
            )

        c_past = ws._seal(
            ws.OpenWitnessExecutionCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-open-past'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', expected_previous=r_ok.entity.reference,
                scenario_ref=self.scenario, branch_ref=_ref('BP05 Witness Branch', 'br-1'),
                phase_cycle_detected=False, request='req-open-past', issued_at=19,
            ),
        )
        apast, fpast = self.auth_pair(c_past, ws.OPEN_EXECUTION_PURPOSE, now=20)
        with self.assertRaisesRegex(ValueError, 'witness-time-regression'):
            self.store.open_execution(
                selected=c_past, observed=c_past, authorization=apast, auth_frame=fpast,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        c_scen_bad = ws._seal(
            ws.OpenWitnessExecutionCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-open-scen-bad'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', expected_previous=r_ok.entity.reference,
                scenario_ref=_ref('BP05 Witness Scenario Authority', 'scen-other', '1'),
                branch_ref=_ref('BP05 Witness Branch', 'br-1'),
                phase_cycle_detected=False, request='req-open-scen-bad', issued_at=22,
            ),
        )
        asb, fsb = self.auth_pair(c_scen_bad, ws.OPEN_EXECUTION_PURPOSE, now=22)
        with self.assertRaisesRegex(ValueError, 'witness-scenario-mismatch'):
            self.store.open_execution(
                selected=c_scen_bad, observed=c_scen_bad, authorization=asb, auth_frame=fsb,
                lineage_ref=self.lineage.principal, now=22, verify=self.verify,
            )

        # Phase cycle detected blocks execution
        c_cyc = ws._seal(
            ws.OpenWitnessExecutionCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-open-cyc'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', expected_previous=r_ok.entity.reference,
                scenario_ref=self.scenario, branch_ref=_ref('BP05 Witness Branch', 'br-1'),
                phase_cycle_detected=True, request='req-open-cyc', issued_at=22,
            ),
        )
        acyc, fcyc = self.auth_pair(c_cyc, ws.OPEN_EXECUTION_PURPOSE, now=22)
        with self.assertRaisesRegex(ValueError, 'witness-phase-cycle-forbidden'):
            self.store.open_execution(
                selected=c_cyc, observed=c_cyc, authorization=acyc, auth_frame=fcyc,
                lineage_ref=self.lineage.principal, now=22, verify=self.verify,
            )

        # Expired applicability blocks execution
        c_exp = ws._seal(
            ws.OpenWitnessExecutionCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-open-exp'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', expected_previous=r_ok.entity.reference,
                scenario_ref=self.scenario, branch_ref=_ref('BP05 Witness Branch', 'br-1'),
                phase_cycle_detected=False, request='req-open-exp', issued_at=30,
            ),
        )
        aexp, fexp = self.auth_pair(c_exp, ws.OPEN_EXECUTION_PURPOSE, now=30)
        with self.assertRaisesRegex(ValueError, 'witness-applicability-expired'):
            self.store.open_execution(
                selected=c_exp, observed=c_exp, authorization=aexp, auth_frame=fexp,
                lineage_ref=self.lineage.principal, now=30, verify=self.verify,
            )

        # Valid open execution within window
        c_open = ws._seal(
            ws.OpenWitnessExecutionCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-open-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', expected_previous=r_ok.entity.reference,
                scenario_ref=self.scenario, branch_ref=_ref('BP05 Witness Branch', 'br-1'),
                phase_cycle_detected=False, request='req-open-1', issued_at=22,
            ),
        )
        aopen, fopen = self.auth_pair(c_open, ws.OPEN_EXECUTION_PURPOSE, now=22)
        r_open = self.store.open_execution(
            selected=c_open, observed=c_open, authorization=aopen, auth_frame=fopen,
            lineage_ref=self.lineage.principal, now=22, verify=self.verify,
        )
        self.assertEqual(r_open.entity.state, 'running')

        # Settle passed
        c_settle = ws._seal(
            ws.SettleWitnessExecutionCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-settle-1'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', expected_previous=r_open.entity.reference,
                outcome='passed', evidence_bundle_ref=_ref('Evidence Bundle', 'eb-1'),
                reason='all-assertions-green', request='req-settle-1', issued_at=25,
            ),
        )
        aset, fset = self.auth_pair(c_settle, ws.SETTLE_EXECUTION_PURPOSE, now=25)
        r_settle = self.store.settle_execution(
            selected=c_settle, observed=c_settle, authorization=aset, auth_frame=fset,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertEqual(r_settle.entity.state, 'passed')

        # Terminal state cannot be re-settled
        c_settle2 = ws._seal(
            ws.SettleWitnessExecutionCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-settle-2'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-1', expected_previous=r_settle.entity.reference,
                outcome='failed', evidence_bundle_ref=_ref('Evidence Bundle', 'eb-2'),
                reason='late-fail', request='req-settle-2', issued_at=26,
            ),
        )
        as2, fs2 = self.auth_pair(c_settle2, ws.SETTLE_EXECUTION_PURPOSE, now=26)
        with self.assertRaisesRegex(ValueError, 'witness-invalid-transition'):
            self.store.settle_execution(
                selected=c_settle2, observed=c_settle2, authorization=as2, auth_frame=fs2,
                lineage_ref=self.lineage.principal, now=26, verify=self.verify,
            )

        # Cross-lineage_ref & tampered frame fail closed
        with self.assertRaisesRegex(ValueError, 'witness-lineage-mismatch'):
            self.store.settle_execution(
                selected=c_settle, observed=c_settle, authorization=aset, auth_frame=fset,
                lineage_ref=self.other_lineage.principal, now=25, verify=self.verify,
            )
        bad_tag = bytes([fset.tag[0] ^ 0xFF]) + fset.tag[1:]
        with self.assertRaisesRegex(ValueError, 'evidence-proof-unverified'):
            self.store.settle_execution(
                selected=c_settle, observed=c_settle, authorization=aset, auth_frame=replace(fset, tag=bad_tag),
                lineage_ref=self.lineage.principal, now=25, verify=self.verify,
            )

        # Cold reopen + read_current + recover + cross-lineage_ref rejection
        reopened = ws.WitnessExecutionStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
        )
        reader = _ref('Consumer Authority', 'reader-1')
        rf = self.make_frame(
            artifact=r_settle.entity.reference, artifact_class='witness-execution-current',
            issuer=self.authority, execution=r_settle.entity.reference,
            purpose=ws.READ_CURRENT_PURPOSE, reader=reader, now=26,
        )
        self.assertEqual(
            reopened.read_current(expected=r_settle.entity.reference, frame=rf, reader=reader,
                                  lineage_ref=self.lineage.principal, now=26, verify=self.verify),
            r_settle.entity,
        )
        with self.assertRaisesRegex(ValueError, 'witness-lineage-mismatch'):
            reopened.read_current(expected=r_settle.entity.reference, frame=rf, reader=reader,
                                  lineage_ref=self.other_lineage.principal, now=26, verify=self.verify)

        recf = self.make_frame(
            artifact=r_settle.reference, artifact_class='witness-history-event',
            issuer=self.authority, execution=c_settle.reference,
            purpose=ws.RECOVER_PURPOSE, reader=reader, now=26,
        )
        self.assertEqual(
            reopened.recover(command=c_settle, expected=r_settle.reference, frame=recf, reader=reader,
                             lineage_ref=self.lineage.principal, now=26, verify=self.verify),
            replace(r_settle, historical=True),
        )
        with self.assertRaisesRegex(ValueError, 'witness-lineage-mismatch'):
            reopened.recover(command=c_settle, expected=r_settle.reference, frame=recf, reader=reader,
                             lineage_ref=self.other_lineage.principal, now=26, verify=self.verify)

    def test_concurrent_open_race_and_on_disk_tamper_fail_closed(self):
        c_ok = ws._seal(
            ws.RecordWitnessApplicabilityCommand(
                reference=_ref(ws.WITNESS_EXECUTION_OWNER, 'cmd-app-race'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                execution_identity='wexec-race', scenario_ref=self.scenario,
                target_ref=self.target, decision='applicable',
                valid_from=10, expires_at=50, reason='matched', request='req-app-race', issued_at=20,
            ),
        )
        ao, fo = self.auth_pair(c_ok, ws.APPLICABILITY_PURPOSE, now=20)
        r_ok = self.store.record_applicability(
            selected=c_ok, observed=c_ok, authorization=ao, auth_frame=fo,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )

        barrier = Barrier(2, timeout=5)

        def race(idx):
            local = WitnessExecutionStoreTest()
            local.setUp()
            try:
                local.db_path = self.db_path
                local.store = ws.WitnessExecutionStore(
                    self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
                )
                cmd = ws._seal(
                    ws.OpenWitnessExecutionCommand(
                        reference=_ref(ws.WITNESS_EXECUTION_OWNER, f'cmd-open-r-{idx}'),
                        scope=self.scope, authority=self.authority, lineage=self.lineage,
                        execution_identity='wexec-race', expected_previous=r_ok.entity.reference,
                        scenario_ref=self.scenario, branch_ref=_ref('BP05 Witness Branch', f'br-{idx}'),
                        phase_cycle_detected=False, request=f'req-open-r-{idx}', issued_at=21,
                    ),
                )
                a, f = local.auth_pair(cmd, ws.OPEN_EXECUTION_PURPOSE, now=21)
                barrier.wait()
                try:
                    return local.store.open_execution(
                        selected=cmd, observed=cmd, authorization=a, auth_frame=f,
                        lineage_ref=self.lineage.principal, now=21, verify=local.verify,
                    ).kind
                except ValueError as exc:
                    return str(exc)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(race, (1, 2)))
        self.assertCountEqual(outcomes, ('witness-execution-opened', 'witness-stale-previous'))

        with closing(sqlite3.connect(self.db_path)) as db:
            db.execute("UPDATE events SET content = X'bad0' WHERE sequence = 1")
            db.commit()
        with self.assertRaisesRegex(ValueError, 'witness-record-content'):
            ws.WitnessExecutionStore(
                self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
