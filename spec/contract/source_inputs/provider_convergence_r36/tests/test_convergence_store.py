"""Dual-Python tests for BP04 ProviderConvergenceStore independent SQLite authority."""

from __future__ import annotations

from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

_SRC_ROOT = str(Path(__file__).resolve().parents[2])
if _SRC_ROOT not in sys.path:
    sys.path.insert(0, _SRC_ROOT)

from data_handling_r36 import common as dc
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref
from provider_convergence_r36 import convergence_store as pcs


PAY_A = 'sha256:' + ('a' * 64)
PAY_B = 'sha256:' + ('b' * 64)


class ProviderConvergenceStoreTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-conv-1')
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
        self.conv_auth = ref(pcs.CONVERGENCE_OWNER, 'conv-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-conv')
        self.reader = ref('Convergence Consumer', 'conv-consumer-1')

        self.store = pcs.ProviderConvergenceStore(
            self.root / 'convergence.sqlite',
            scope=self.scope, authority=self.conv_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'convf{self.seq}'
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

    def _auth(self, store, cmd, purpose, now, lineage=None):
        lin = self.lineage if lineage is None else lineage
        auth = dc.seal_record(dc.ActionAuthorization(
            ref(dc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
            self.bp03_issuer, cmd.reference, lin, now, now + 50, 'allowed',
        ), store.FORMAT)
        frame = self._frame(
            auth.reference, store.AUTH_CLASS, self.bp03_issuer,
            policy_ref=store._authority, execution=cmd.reference,
            reader=store._authority, lineage=lin.principal, purpose=purpose, now=now,
        )
        return auth, frame

    def test_open_observe_seq_conflict_disagreement_control_blocks_late_success_and_reopen(self):
        # 1. Open convergence
        op = pcs.OpenConvergenceCommand(
            reference=ref('Caller', 'cmd-pc-open-1'),
            request='req-pc-open-1',
            scope=self.scope,
            authority=self.conv_auth,
            lineage=self.lineage,
            convergence_identity='conv-1',
            operation_ref=ref('Operation Authority', 'op-1'),
            attempt_ref=ref('BP04 Dispatch Reliability Authority', 'att-1'),
            provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-1'),
            lease_fence_token=1,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        oa, of = self._auth(self.store, op, 'bp04-provider-convergence-open', 20)
        o_rcpt = self.store.open_convergence(
            selected=op, observed=op, authorization=oa, auth_frame=of,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(o_rcpt.entity.state, 'pending')
        self.assertFalse(o_rcpt.bp02_completed)
        self.assertFalse(o_rcpt.resource_settled)
        self.assertFalse(o_rcpt.dispatch_mutated)
        self.assertFalse(o_rcpt.permission_restored)

        # Idempotent retry & conflict on open_convergence
        self.assertTrue(
            self.store.open_convergence(
                selected=op, observed=op, authorization=oa, auth_frame=of,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            ).historical
        )
        with self.assertRaisesRegex(ValueError, 'provider-convergence-request-conflict'):
            bad_op = replace(op, lease_fence_token=2)
            self.store.open_convergence(
                selected=bad_op, observed=bad_op, authorization=oa, auth_frame=of,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # 2. Record callback succeeded (seq=1), then conflicting payload on same (source, seq=1) rejected!
        src = ref('Provider Callback Endpoint', 'cb-src-1')
        obs1 = pcs.RecordConvergenceObservationCommand(
            reference=ref('Caller', 'cmd-pc-obs-1'),
            request='req-pc-obs-1',
            scope=self.scope,
            authority=self.conv_auth,
            lineage=self.lineage,
            convergence_identity='conv-1',
            expected_previous=o_rcpt.entity.reference,
            channel='callback',
            source_ref=src,
            source_sequence=1,
            payload_digest=PAY_A,
            reported_outcome='succeeded',
            observed_at=22,
            issued_at=25,
        )
        o1a, o1f = self._auth(self.store, obs1, 'bp04-provider-convergence-observe', 25)
        o1_rcpt = self.store.record_observation(
            selected=obs1, observed=obs1, authorization=o1a, auth_frame=o1f,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertEqual(o1_rcpt.entity.state, 'converged_succeeded')

        obs_conflict = replace(
            obs1, reference=ref('Caller', 'cmd-pc-obs-conf'), request='req-pc-obs-conf',
            expected_previous=o1_rcpt.entity.reference, payload_digest=PAY_B, issued_at=26,
        )
        oca, ocf = self._auth(self.store, obs_conflict, 'bp04-provider-convergence-observe', 26)
        with self.assertRaisesRegex(ValueError, 'provider-convergence-source-seq-conflict'):
            self.store.record_observation(
                selected=obs_conflict, observed=obs_conflict, authorization=oca, auth_frame=ocf,
                lineage_ref=self.lineage.principal, now=26, verify=self.verify,
            )

        # 3. Poll reports 'failed' on seq=2 -> terminal disagreement_unknown + pending_evidence=True
        obs2 = replace(
            obs1, reference=ref('Caller', 'cmd-pc-obs-2'), request='req-pc-obs-2',
            expected_previous=o1_rcpt.entity.reference, channel='poll',
            source_sequence=2, payload_digest=PAY_B, reported_outcome='failed', issued_at=28,
        )
        o2a, o2f = self._auth(self.store, obs2, 'bp04-provider-convergence-observe', 28)
        o2_rcpt = self.store.record_observation(
            selected=obs2, observed=obs2, authorization=o2a, auth_frame=o2f,
            lineage_ref=self.lineage.principal, now=28, verify=self.verify,
        )
        self.assertEqual(o2_rcpt.entity.state, 'disagreement_unknown')
        self.assertTrue(o2_rcpt.entity.pending_evidence)

        # 4. Apply cancel control -> late succeeded observation CANNOT restore succeeded; reconcile_succeeded blocked!
        ctrl = pcs.ApplyConvergenceControlCommand(
            reference=ref('Caller', 'cmd-pc-ctrl-1'),
            request='req-pc-ctrl-1',
            scope=self.scope,
            authority=self.conv_auth,
            lineage=self.lineage,
            convergence_identity='conv-1',
            expected_previous=o2_rcpt.entity.reference,
            control_ref=ref('BP01 Control Authority', 'cancel-1'),
            control_kind='cancel',
            reason='operator-cancelled',
            issued_at=30,
        )
        ca, cf = self._auth(self.store, ctrl, 'bp04-provider-convergence-control', 30)
        c_rcpt = self.store.apply_control(
            selected=ctrl, observed=ctrl, authorization=ca, auth_frame=cf,
            lineage_ref=self.lineage.principal, now=30, verify=self.verify,
        )
        self.assertTrue(c_rcpt.entity.control_applied)
        self.assertEqual(c_rcpt.entity.state, 'control_stopped')

        obs3_late = replace(
            obs1, reference=ref('Caller', 'cmd-pc-obs-3'), request='req-pc-obs-3',
            expected_previous=c_rcpt.entity.reference, source_sequence=3,
            reported_outcome='succeeded', issued_at=32,
        )
        o3a, o3f = self._auth(self.store, obs3_late, 'bp04-provider-convergence-observe', 32)
        o3_rcpt = self.store.record_observation(
            selected=obs3_late, observed=obs3_late, authorization=o3a, auth_frame=o3f,
            lineage_ref=self.lineage.principal, now=32, verify=self.verify,
        )
        self.assertEqual(o3_rcpt.entity.state, 'control_stopped')
        self.assertTrue(o3_rcpt.entity.pending_evidence)

        # read_current blocked while pending_evidence=True
        pend_frame = self._frame(
            o3_rcpt.entity.reference, 'provider-convergence-current-convergence', self.conv_auth,
            policy_ref=self.conv_auth, execution=o3_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-provider-convergence-current-read', now=33,
        )
        with self.assertRaisesRegex(ValueError, 'provider-convergence-pending-evidence'):
            self.store.read_current(
                expected=o3_rcpt.entity.reference, frame=pend_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=33, verify=self.verify,
            )

        # Reconcile to reconciled_succeeded blocked after control_applied
        bad_rec = pcs.ReconcileConvergenceCommand(
            reference=ref('Caller', 'cmd-pc-rec-bad'),
            request='req-pc-rec-bad',
            scope=self.scope,
            authority=self.conv_auth,
            lineage=self.lineage,
            convergence_identity='conv-1',
            expected_previous=o3_rcpt.entity.reference,
            expected_observation_count=3,
            expected_control_count=1,
            target_state='reconciled_succeeded',
            issued_at=35,
        )
        bra, brf = self._auth(self.store, bad_rec, 'bp04-provider-convergence-reconcile', 35)
        with self.assertRaisesRegex(ValueError, 'provider-convergence-control-blocks-succeeded'):
            self.store.reconcile(
                selected=bad_rec, observed=bad_rec, authorization=bra, auth_frame=brf,
                lineage_ref=self.lineage.principal, now=35, verify=self.verify,
            )

        # Reconcile to reconciled_stopped with full cut succeeds -> reopen & read_current OK
        ok_rec = replace(
            bad_rec, reference=ref('Caller', 'cmd-pc-rec-ok'), request='req-pc-rec-ok',
            target_state='reconciled_stopped',
        )
        ra, rf = self._auth(self.store, ok_rec, 'bp04-provider-convergence-reconcile', 35)
        r_rcpt = self.store.reconcile(
            selected=ok_rec, observed=ok_rec, authorization=ra, auth_frame=rf,
            lineage_ref=self.lineage.principal, now=35, verify=self.verify,
        )
        self.assertEqual(r_rcpt.entity.state, 'reconciled_stopped')
        self.assertFalse(r_rcpt.entity.pending_evidence)

        reopened = pcs.ProviderConvergenceStore(
            self.root / 'convergence.sqlite',
            scope=self.scope, authority=self.conv_auth, lineage=self.lineage, create=False,
        )
        rd_frame = self._frame(
            r_rcpt.entity.reference, 'provider-convergence-current-convergence', self.conv_auth,
            policy_ref=self.conv_auth, execution=r_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-provider-convergence-current-read', now=40,
        )
        self.assertEqual(
            reopened.read_current(
                expected=r_rcpt.entity.reference, frame=rd_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=40, verify=self.verify,
            ),
            r_rcpt.entity,
        )
        exp_frame = self._frame(
            r_rcpt.entity.reference, 'provider-convergence-current-convergence', self.conv_auth,
            policy_ref=self.conv_auth, execution=r_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-provider-convergence-current-read', now=500,
        )
        with self.assertRaisesRegex(ValueError, 'provider-convergence-expired'):
            reopened.read_current(
                expected=r_rcpt.entity.reference, frame=exp_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=500, verify=self.verify,
            )
        rec_frame = self._frame(
            o_rcpt.reference, 'provider-convergence-history-receipt', self.conv_auth,
            policy_ref=self.conv_auth, execution=op.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-provider-convergence-recover', now=40,
        )
        self.assertEqual(
            reopened.recover(
                command=op, expected=o_rcpt.reference, frame=rec_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=40, verify=self.verify,
            ).entity,
            o_rcpt.entity,
        )

    def test_negative_bool_fence_cross_lineage_and_corruption(self):
        bad_bool = pcs.OpenConvergenceCommand(
            reference=ref('Caller', 'cmd-pc-bool'),
            request='req-pc-bool',
            scope=self.scope,
            authority=self.conv_auth,
            lineage=self.lineage,
            convergence_identity='conv-bool',
            operation_ref=ref('Operation Authority', 'op-1'),
            attempt_ref=ref('BP04 Dispatch Reliability Authority', 'att-1'),
            provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-1'),
            lease_fence_token=True,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        ab, fb = self._auth(self.store, bad_bool, 'bp04-provider-convergence-open', 20)
        with self.assertRaisesRegex(ValueError, 'provider-convergence-command-scope'):
            self.store.open_convergence(
                selected=bad_bool, observed=bad_bool, authorization=ab, auth_frame=fb,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        ok_cmd = replace(bad_bool, reference=ref('Caller', 'cmd-pc-lin'), request='req-pc-lin', lease_fence_token=1)
        al, fl = self._auth(self.store, ok_cmd, 'bp04-provider-convergence-open', 20, lineage=self.other_lineage)
        with self.assertRaisesRegex(ValueError, 'provider-convergence-command-selection'):
            self.store.open_convergence(
                selected=ok_cmd, observed=ok_cmd, authorization=al, auth_frame=fl,
                lineage_ref=self.other_lineage.principal, now=20, verify=self.verify,
            )

        # Corrupt JSON payload rejected on reopen
        corrupt_db = self.root / 'convergence_corrupt.sqlite'
        cstore = pcs.ProviderConvergenceStore(
            corrupt_db, scope=self.scope, authority=self.conv_auth, lineage=self.lineage, create=True,
        )
        ca, cf = self._auth(cstore, ok_cmd, 'bp04-provider-convergence-open', 20)
        cstore.open_convergence(
            selected=ok_cmd, observed=ok_cmd, authorization=ca, auth_frame=cf,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        cconn = sqlite3.connect(corrupt_db)
        try:
            cconn.execute('UPDATE events SET content = ? WHERE sequence = 1', (b'{corrupt',))
            cconn.commit()
        finally:
            cconn.close()
        with self.assertRaisesRegex(ValueError, 'provider-convergence-record-content'):
            pcs.ProviderConvergenceStore(
                corrupt_db, scope=self.scope, authority=self.conv_auth, lineage=self.lineage, create=False,
            )

        conn = sqlite3.connect(self.root / 'convergence.sqlite')
        try:
            conn.execute('CREATE TABLE rogue (id INTEGER)')
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'provider-convergence-store-tables'):
            pcs.ProviderConvergenceStore(
                self.root / 'convergence.sqlite',
                scope=self.scope, authority=self.conv_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
