"""Dual-Python tests for r36 B15/B16/B17 four independent SQLite authority stores."""

from __future__ import annotations

from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
import tempfile
import unittest

from data_handling_r36 import common as dc
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref

from operability_reliability_r36 import ops_stores as os_mod


class B15B16B17OpsStoresTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-ops-1')
        self.lineage = dc.DataLineage(
            business_application=ref(dc.LINEAGE_OWNER, 'biz-app-1'),
            client_application=ref(dc.LINEAGE_OWNER, 'client-app-1'),
            tenant=ref(dc.LINEAGE_OWNER, 'tenant-1'),
            principal=ref(dc.LINEAGE_OWNER, 'principal-1'),
        )
        self.other_lineage = dc.DataLineage(
            business_application=ref(dc.LINEAGE_OWNER, 'biz-app-2'),
            client_application=ref(dc.LINEAGE_OWNER, 'client-app-2'),
            tenant=ref(dc.LINEAGE_OWNER, 'tenant-2'),
            principal=ref(dc.LINEAGE_OWNER, 'principal-2'),
        )
        self.handoff_auth = ref(os_mod.HANDOFF_OWNER, 'handoff-auth-1')
        self.rel_auth = ref(os_mod.RELIABILITY_OWNER, 'rel-auth-1')
        self.obs_auth = ref(os_mod.OBSERVABILITY_OWNER, 'obs-auth-1')
        self.oper_auth = ref(os_mod.OPERABILITY_OWNER, 'oper-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.reader = ref('Ops Consumer', 'ops-consumer-1')

        self.handoff_store = os_mod.ResourceHandoffStore(
            self.root / 'handoff.sqlite',
            scope=self.scope, authority=self.handoff_auth, lineage=self.lineage, create=True,
        )
        self.rel_store = os_mod.ReliabilityProfileStore(
            self.root / 'reliability.sqlite',
            scope=self.scope, authority=self.rel_auth, lineage=self.lineage, create=True,
        )
        self.obs_store = os_mod.ObservabilityPolicyStore(
            self.root / 'observability.sqlite',
            scope=self.scope, authority=self.obs_auth, lineage=self.lineage, create=True,
        )
        self.oper_store = os_mod.PlatformOperabilityStore(
            self.root / 'operability.sqlite',
            scope=self.scope, authority=self.oper_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'opsf{self.seq}'
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(policy_ref, self.scope, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', f'policy-actor-{uid}')
        proof.bp03 = ref(dc.BP03_AUTH_OWNER, f'bp03-policy-{uid}')
        proof.reader = reader
        proof.lineage = lineage
        proof.secrets, proof.store_by_class = {}, {}

        def policy_for(kind, signer):
            db = sqlite3.connect(':memory:', isolation_level=None)
            self.addCleanup(db.close)
            identity = f'{kind}-{uid}-policy'
            key = ref('Fixture Key Custodian', f'{kind}-{uid}-key')
            proof.secrets[key] = bytes([(self.seq % 200) + 1]) * 32
            policy = TrustPolicy(
                ref('BP05 Evidence Trust Authority', identity), kind, purpose, signer, 'fixture-hmac-sha256',
                key, ref('Fixture Key Custodian', f'{kind}-{uid}-ver'), proof.bp03,
                ref('BP05 Evidence Trust Authority', 'revocation-rule'), 0, 1000,
            )
            store = PolicyStore(db, identity=identity, artifact_class=kind, authority=proof.authority, create=True)
            change = Change('issue', 'issue', policy, None, 0, proof.authority,
                            ref('Fixture Authorization', f'issue-{uid}'), proof.bp03)
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            return policy, store, checkpoint

        proof.policy_for = policy_for
        frame = proof.frame(artifact_class, artifact, execution, issuer)
        request = replace(frame.request, purpose=purpose,
                          reference=ref(frame.request.reference.owner, f'{artifact_class}-{uid}-read'))
        handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 5,
                           reference=ref(frame.handling.reference.owner, f'{artifact_class}-{uid}-h'))
        authorization = replace(
            frame.authorization, request=request, handling=handling.reference, observed_at=now, expires_at=now + 5,
            reference=ref(frame.authorization.reference.owner, f'{artifact_class}-{uid}-a'),
        )
        cut = replace(frame.cut, observed_at=now, expires_at=now + 5)
        self.keys[(frame.policy.scope, frame.policy.key)] = proof.secrets[frame.policy.key]
        return replace(frame, request=request, cut=cut, handling=handling, selected_handling=handling,
                       authorization=authorization, selected_authorization=authorization)

    def _auth(self, store, cmd, purpose, now):
        auth = dc.seal_record(dc.ActionAuthorization(
            ref(dc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
            self.bp03_issuer, cmd.reference, self.lineage, now, now + 50, 'allowed',
        ), store.FORMAT)
        frame = self._frame(
            auth.reference, store.AUTH_CLASS, self.bp03_issuer,
            policy_ref=store._authority, execution=cmd.reference,
            reader=store._authority, lineage=self.lineage.principal, purpose=purpose, now=now,
        )
        return auth, frame

    def test_resource_handoff_propose_accept_and_terminal_immutability(self):
        res_ref = ref('Resource Registry', 'res-gpu-1')
        lease_ref = ref('Lease Registry', 'lease-1')
        h1 = ref('BP01 Execution Authority', 'run-parent')
        h2 = ref('BP01 Execution Authority', 'run-child')

        # Same holder rejected
        same_cmd = dc.seal_record(os_mod.ProposeHandoffCommand(
            ref(os_mod.HANDOFF_OWNER, 'cmd-ho-same'), self.scope, self.handoff_auth, self.lineage,
            'ho-same', res_ref, lease_ref, h1, h1, 1, 'bad', 'req-ho-same', 10,
        ), os_mod.HANDOFF_FORMAT)
        self.assertFalse(self.handoff_store._command_valid(same_cmd))

        # Propose -> accept -> further transition blocked
        c1 = dc.seal_record(os_mod.ProposeHandoffCommand(
            ref(os_mod.HANDOFF_OWNER, 'cmd-ho-1'), self.scope, self.handoff_auth, self.lineage,
            'ho-1', res_ref, lease_ref, h1, h2, 7, 'delegate', 'req-ho-1', 10,
        ), os_mod.HANDOFF_FORMAT)
        a1, f1 = self._auth(self.handoff_store, c1, 'resource-handoff-propose', 10)
        r1 = self.handoff_store.propose_handoff(
            selected=c1, observed=c1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        self.assertTrue(os_mod.handoff_record_valid(r1.entity))
        self.assertFalse(r1.domain_fact_mutated)

        c2 = dc.seal_record(os_mod.ResolveHandoffCommand(
            ref(os_mod.HANDOFF_OWNER, 'cmd-ho-2'), self.scope, self.handoff_auth, self.lineage,
            'ho-1', 'accepted', 'holder-ack', 'req-ho-2', r1.entity.reference, 12,
        ), os_mod.HANDOFF_FORMAT)
        a2, f2 = self._auth(self.handoff_store, c2, 'resource-handoff-resolve', 12)
        r2 = self.handoff_store.resolve_handoff(
            selected=c2, observed=c2, authorization=a2, auth_frame=f2,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertEqual(r2.entity.state, 'accepted')

        # Positive read_current
        rf = self._frame(
            r2.entity.reference, 'handoff-current-handoff', self.handoff_auth,
            policy_ref=self.handoff_auth, execution=r2.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.handoff_store.READ_PURPOSE, now=13,
        )
        self.assertEqual(
            self.handoff_store.read_current(
                target_kind='handoff', expected=r2.entity.reference, frame=rf,
                reader=self.reader, lineage_ref=self.lineage.principal, now=13, verify=self.verify,
            ),
            r2.entity,
        )

        # Cannot abort already-accepted handoff
        c3 = dc.seal_record(os_mod.ResolveHandoffCommand(
            ref(os_mod.HANDOFF_OWNER, 'cmd-ho-3'), self.scope, self.handoff_auth, self.lineage,
            'ho-1', 'aborted', 'too-late', 'req-ho-3', r2.entity.reference, 14,
        ), os_mod.HANDOFF_FORMAT)
        a3, f3 = self._auth(self.handoff_store, c3, 'resource-handoff-resolve', 14)
        with self.assertRaisesRegex(ValueError, 'handoff-terminal-immutable'):
            self.handoff_store.resolve_handoff(
                selected=c3, observed=c3, authorization=a3, auth_frame=f3,
                lineage_ref=self.lineage.principal, now=14, verify=self.verify,
            )

    def test_reliability_profile_and_observability_policy_lifecycle_and_guards(self):
        # ReliabilityProfile issue -> positive read -> expired read blocked -> revoke blocked -> recover ok
        c_rel = dc.seal_record(os_mod.IssueReliabilityProfileCommand(
            ref(os_mod.RELIABILITY_OWNER, 'cmd-rel-1'), self.scope, self.rel_auth, self.lineage,
            'rel-1', 'bp01-outbox', 'b18-projector', 'idempotent_at_least_once',
            5, 30_000, True, 10, 80, 'req-rel-1', 12,
        ), os_mod.RELIABILITY_FORMAT)
        ar, fr = self._auth(self.rel_store, c_rel, 'reliability-profile-issue', 12)
        r_rel = self.rel_store.issue_profile(
            selected=c_rel, observed=c_rel, authorization=ar, auth_frame=fr,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertTrue(os_mod.reliability_profile_valid(r_rel.entity))
        self.assertFalse(r_rel.transport_executed)

        rf_ok = self._frame(
            r_rel.entity.reference, 'relprof-current-profile', self.rel_auth,
            policy_ref=self.rel_auth, execution=r_rel.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.rel_store.READ_PURPOSE, now=20,
        )
        self.assertEqual(
            self.rel_store.read_current(
                target_kind='profile', expected=r_rel.entity.reference, frame=rf_ok,
                reader=self.reader, lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            ),
            r_rel.entity,
        )
        rf_exp = self._frame(
            r_rel.entity.reference, 'relprof-current-profile', self.rel_auth,
            policy_ref=self.rel_auth, execution=r_rel.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.rel_store.READ_PURPOSE, now=85,
        )
        with self.assertRaisesRegex(ValueError, 'relprof-read-window-inactive'):
            self.rel_store.read_current(
                target_kind='profile', expected=r_rel.entity.reference, frame=rf_exp,
                reader=self.reader, lineage_ref=self.lineage.principal, now=85, verify=self.verify,
            )

        c_rel_rev = dc.seal_record(os_mod.RevokeReliabilityProfileCommand(
            ref(os_mod.RELIABILITY_OWNER, 'cmd-rel-rev'), self.scope, self.rel_auth, self.lineage,
            'rel-1', 'route-replaced', 'req-rel-rev', r_rel.entity.reference, 22,
        ), os_mod.RELIABILITY_FORMAT)
        arr, frr = self._auth(self.rel_store, c_rel_rev, 'reliability-profile-revoke', 22)
        r_rel_rev = self.rel_store.revoke_profile(
            selected=c_rel_rev, observed=c_rel_rev, authorization=arr, auth_frame=frr,
            lineage_ref=self.lineage.principal, now=22, verify=self.verify,
        )
        rf_rev = self._frame(
            r_rel_rev.entity.reference, 'relprof-current-profile', self.rel_auth,
            policy_ref=self.rel_auth, execution=r_rel_rev.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.rel_store.READ_PURPOSE, now=23,
        )
        with self.assertRaisesRegex(ValueError, 'relprof-read-revoked'):
            self.rel_store.read_current(
                target_kind='profile', expected=r_rel_rev.entity.reference, frame=rf_rev,
                reader=self.reader, lineage_ref=self.lineage.principal, now=23, verify=self.verify,
            )
        rec_f = self._frame(
            r_rel.reference, 'relprof-history-receipt', self.rel_auth,
            policy_ref=self.rel_auth, execution=c_rel.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.rel_store.RECOVER_PURPOSE, now=23,
        )
        self.assertTrue(self.rel_store.recover(
            command=c_rel, expected=r_rel.reference, frame=rec_f, reader=self.reader,
            lineage_ref=self.lineage.principal, now=23, verify=self.verify,
        ).historical)

        # ObservabilityPolicy issue -> positive read -> revoke
        c_obs = dc.seal_record(os_mod.IssueObservabilityPolicyCommand(
            ref(os_mod.OBSERVABILITY_OWNER, 'cmd-obs-1'), self.scope, self.obs_auth, self.lineage,
            'obs-1', 'audit', 10_000, ('pii_email', 'secret_token'), 365, 10, 80, 'req-obs-1', 12,
        ), os_mod.OBSERVABILITY_FORMAT)
        ao, fo = self._auth(self.obs_store, c_obs, 'observability-policy-issue', 12)
        r_obs = self.obs_store.issue_policy(
            selected=c_obs, observed=c_obs, authorization=ao, auth_frame=fo,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertTrue(os_mod.observability_policy_valid(r_obs.entity))
        of_ok = self._frame(
            r_obs.entity.reference, 'obspol-current-policy', self.obs_auth,
            policy_ref=self.obs_auth, execution=r_obs.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.obs_store.READ_PURPOSE, now=20,
        )
        self.assertEqual(
            self.obs_store.read_current(
                target_kind='policy', expected=r_obs.entity.reference, frame=of_ok,
                reader=self.reader, lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            ),
            r_obs.entity,
        )

    def test_platform_operability_monotonic_events_procedures_isolation_and_extra_table(self):
        # Append 2 events -> monotonic sequences 1, 2
        e1 = dc.seal_record(os_mod.AppendPlatformEventCommand(
            ref(os_mod.OPERABILITY_OWNER, 'cmd-ev-1'), self.scope, self.oper_auth, self.lineage,
            'pev-1', 'workorder_created', 'info', ref('BP01 Execution Authority', 'wo-1'), 'req-ev-1', 10,
        ), os_mod.OPERABILITY_FORMAT)
        ae1, fe1 = self._auth(self.oper_store, e1, 'platform-event-append', 10)
        re1 = self.oper_store.append_event(
            selected=e1, observed=e1, authorization=ae1, auth_frame=fe1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        self.assertTrue(os_mod.platform_event_valid(re1.entity))
        self.assertEqual(re1.entity.sequence, 1)

        e2 = dc.seal_record(os_mod.AppendPlatformEventCommand(
            ref(os_mod.OPERABILITY_OWNER, 'cmd-ev-2'), self.scope, self.oper_auth, self.lineage,
            'pev-2', 'cleanup_delayed', 'warning', ref('BP04 Resource Lifecycle Authority', 'cln-1'), 'req-ev-2', 12,
        ), os_mod.OPERABILITY_FORMAT)
        ae2, fe2 = self._auth(self.oper_store, e2, 'platform-event-append', 12)
        re2 = self.oper_store.append_event(
            selected=e2, observed=e2, authorization=ae2, auth_frame=fe2,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertEqual(re2.entity.sequence, 2)

        # Register procedure & idempotent replay & request conflict
        p1 = dc.seal_record(os_mod.RegisterProcedureCommand(
            ref(os_mod.OPERABILITY_OWNER, 'cmd-proc-1'), self.scope, self.oper_auth, self.lineage,
            'proc-drain', 'dispatch-worker', True, True, 'req-proc-1', 14,
        ), os_mod.OPERABILITY_FORMAT)
        ap1, fp1 = self._auth(self.oper_store, p1, 'operability-procedure-register', 14)
        rp1 = self.oper_store.register_procedure(
            selected=p1, observed=p1, authorization=ap1, auth_frame=fp1,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        )
        self.assertTrue(os_mod.operability_procedure_valid(rp1.entity))
        self.assertFalse(rp1.production_mutated)
        self.assertTrue(self.oper_store.register_procedure(
            selected=p1, observed=p1, authorization=ap1, auth_frame=fp1,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        ).historical)

        p_conf = dc.seal_record(replace(
            p1, reference=ref(os_mod.OPERABILITY_OWNER, 'cmd-proc-conf'), procedure_identity='proc-other',
        ), os_mod.OPERABILITY_FORMAT)
        apc, fpc = self._auth(self.oper_store, p_conf, 'operability-procedure-register', 14)
        with self.assertRaisesRegex(ValueError, 'oper-request-conflict'):
            self.oper_store.register_procedure(
                selected=p_conf, observed=p_conf, authorization=apc, auth_frame=fpc,
                lineage_ref=self.lineage.principal, now=14, verify=self.verify,
            )

        # Cross-lineage read rejected
        xlin_f = self._frame(
            rp1.entity.reference, 'oper-current-procedure', self.oper_auth,
            policy_ref=self.oper_auth, execution=rp1.entity.reference,
            reader=self.reader, lineage=self.other_lineage.principal, purpose=self.oper_store.READ_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'oper-read-selection'):
            self.oper_store.read_current(
                target_kind='procedure', expected=rp1.entity.reference, frame=xlin_f,
                reader=self.reader, lineage_ref=self.other_lineage.principal, now=15, verify=self.verify,
            )

        # Corrupt JSON & extra table rejected
        with self.assertRaisesRegex(ValueError, 'oper-record-content'):
            self.oper_store._decode_event(b'{"format":"bad","kind":"x","command":{},"authorization":{},"extra":1}')

        conn = sqlite3.connect(self.root / 'operability.sqlite')
        conn.execute('CREATE TABLE rogue (x INT)')
        conn.commit()
        conn.close()
        with self.assertRaisesRegex(ValueError, 'oper-store-tables'):
            os_mod.PlatformOperabilityStore(
                self.root / 'operability.sqlite',
                scope=self.scope, authority=self.oper_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
