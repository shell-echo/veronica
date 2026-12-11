"""Dual-Python tests for BP04 DispatchKnowledgeStore independent SQLite authority."""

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
from dispatch_r36 import dispatch_store as ds
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref


class DispatchKnowledgeStoreTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-disp-1')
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
        self.disp_auth = ref(ds.DISPATCH_OWNER, 'disp-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-disp')
        self.reader = ref('Dispatch Consumer', 'disp-consumer-1')

        self.store = ds.DispatchKnowledgeStore(
            self.root / 'dispatch.sqlite',
            scope=self.scope, authority=self.disp_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'dispf{self.seq}'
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

    def test_begin_observe_reconcile_late_evidence_invalidates_retry_and_reopen(self):
        # 1. Begin records possibly_dispatched / unknown
        begin = ds.BeginDispatchAttemptCommand(
            reference=ref('Caller', 'cmd-d-begin-1'),
            request='req-d-begin-1',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-1',
            attempt_number=1,
            invocation_ref=ref('Dispatch Authority', 'inv-1'),
            oad_ref=ref(dc.BP03_AUTH_OWNER, 'oad-1'),
            credential_ref=ref('BP03 Credential Authority', 'cred-1'),
            lease_ref=ref('BP04 Resource Lifecycle Authority', 'lease-1'),
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        ba, bf = self._auth(self.store, begin, 'bp04-dispatch-begin', 20)
        b_rcpt = self.store.begin_attempt(
            selected=begin, observed=begin, authorization=ba, auth_frame=bf,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(b_rcpt.entity.knowledge, 'possibly_dispatched')
        self.assertEqual(b_rcpt.entity.outcome, 'unknown')
        self.assertFalse(b_rcpt.network_called)
        self.assertFalse(b_rcpt.provider_invoked)
        self.assertFalse(b_rcpt.semantic_completed)
        self.assertFalse(b_rcpt.resource_settled)

        # Idempotent retry & conflict on begin_attempt
        self.assertTrue(
            self.store.begin_attempt(
                selected=begin, observed=begin, authorization=ba, auth_frame=bf,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            ).historical
        )
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-request-conflict'):
            bad_beg = replace(begin, attempt_number=2)
            self.store.begin_attempt(
                selected=bad_beg, observed=bad_beg, authorization=ba, auth_frame=bf,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Retry rejected while knowledge is possibly_dispatched
        bad_retry = ds.ReconcileDispatchCommand(
            reference=ref('Caller', 'cmd-d-bad-retry'),
            request='req-d-bad-retry',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-1',
            expected_previous=b_rcpt.entity.reference,
            expected_observation_refs=(),
            safe_action='retry',
            issued_at=22,
        )
        bra, brf = self._auth(self.store, bad_retry, 'bp04-dispatch-reconcile', 22)
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-retry-requires-not-dispatched'):
            self.store.reconcile(
                selected=bad_retry, observed=bad_retry, authorization=bra, auth_frame=brf,
                lineage_ref=self.lineage.principal, now=22, verify=self.verify,
            )

        # 2. Observe not_dispatched -> reconcile('retry') succeeds
        obs1_ref = ref('Transport Observer', 'obs-1')
        obs1 = ds.ObserveDispatchCommand(
            reference=ref('Caller', 'cmd-d-obs-1'),
            request='req-d-obs-1',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-1',
            expected_previous=b_rcpt.entity.reference,
            observation_ref=obs1_ref,
            observation_kind='not_dispatched',
            issued_at=25,
        )
        oa1, of1 = self._auth(self.store, obs1, 'bp04-dispatch-observe', 25)
        o1_rcpt = self.store.observe(
            selected=obs1, observed=obs1, authorization=oa1, auth_frame=of1,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertEqual(o1_rcpt.entity.knowledge, 'not_dispatched')

        rec1 = ds.ReconcileDispatchCommand(
            reference=ref('Caller', 'cmd-d-rec-1'),
            request='req-d-rec-1',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-1',
            expected_previous=o1_rcpt.entity.reference,
            expected_observation_refs=(obs1_ref,),
            safe_action='retry',
            issued_at=28,
        )
        ra1, rf1 = self._auth(self.store, rec1, 'bp04-dispatch-reconcile', 28)
        r1_rcpt = self.store.reconcile(
            selected=rec1, observed=rec1, authorization=ra1, auth_frame=rf1,
            lineage_ref=self.lineage.principal, now=28, verify=self.verify,
        )
        self.assertEqual(r1_rcpt.entity.safe_action, 'retry')
        self.assertFalse(r1_rcpt.entity.pending_evidence)

        # 3. Two consecutive late same-direction observations MUST keep pending_evidence=True and block read_current!
        obs_late_a = ref('Transport Observer', 'obs-late-a')
        obs_la_cmd = ds.ObserveDispatchCommand(
            reference=ref('Caller', 'cmd-d-obs-la'),
            request='req-d-obs-la',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-1',
            expected_previous=r1_rcpt.entity.reference,
            observation_ref=obs_late_a,
            observation_kind='not_dispatched',
            issued_at=29,
        )
        ola_a, ola_f = self._auth(self.store, obs_la_cmd, 'bp04-dispatch-observe', 29)
        ola_rcpt = self.store.observe(
            selected=obs_la_cmd, observed=obs_la_cmd, authorization=ola_a, auth_frame=ola_f,
            lineage_ref=self.lineage.principal, now=29, verify=self.verify,
        )
        self.assertTrue(ola_rcpt.entity.pending_evidence)
        self.assertEqual(ola_rcpt.entity.safe_action, 'hold')

        obs_late_b = ref('Transport Observer', 'obs-late-b')
        obs_lb_cmd = replace(
            obs_la_cmd, reference=ref('Caller', 'cmd-d-obs-lb'), request='req-d-obs-lb',
            expected_previous=ola_rcpt.entity.reference, observation_ref=obs_late_b, issued_at=29,
        )
        olb_a, olb_f = self._auth(self.store, obs_lb_cmd, 'bp04-dispatch-observe', 29)
        olb_rcpt = self.store.observe(
            selected=obs_lb_cmd, observed=obs_lb_cmd, authorization=olb_a, auth_frame=olb_f,
            lineage_ref=self.lineage.principal, now=29, verify=self.verify,
        )
        self.assertTrue(olb_rcpt.entity.pending_evidence)
        pend_rd_frame = self._frame(
            olb_rcpt.entity.reference, 'dispatch-knowledge-current-dispatch_attempt', self.disp_auth,
            policy_ref=self.disp_auth, execution=olb_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-dispatch-knowledge-current-read', now=29,
        )
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-pending-evidence'):
            self.store.read_current(
                expected=olb_rcpt.entity.reference, frame=pend_rd_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=29, verify=self.verify,
            )

        # Late conflicting 'dispatched' observation keeps unknown + pending_evidence=True
        obs2_ref = ref('Provider Callback Observer', 'obs-2')
        obs2 = ds.ObserveDispatchCommand(
            reference=ref('Caller', 'cmd-d-obs-2'),
            request='req-d-obs-2',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-1',
            expected_previous=olb_rcpt.entity.reference,
            observation_ref=obs2_ref,
            observation_kind='dispatched',
            issued_at=30,
        )
        oa2, of2 = self._auth(self.store, obs2, 'bp04-dispatch-observe', 30)
        o2_rcpt = self.store.observe(
            selected=obs2, observed=obs2, authorization=oa2, auth_frame=of2,
            lineage_ref=self.lineage.principal, now=30, verify=self.verify,
        )
        self.assertEqual(o2_rcpt.entity.knowledge, 'possibly_dispatched')
        self.assertEqual(o2_rcpt.entity.outcome, 'unknown')
        self.assertEqual(o2_rcpt.entity.safe_action, 'hold')
        self.assertTrue(o2_rcpt.entity.pending_evidence)

        # Incomplete observation cut rejected
        bad_cut = ds.ReconcileDispatchCommand(
            reference=ref('Caller', 'cmd-d-bad-cut'),
            request='req-d-bad-cut',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-1',
            expected_previous=o2_rcpt.entity.reference,
            expected_observation_refs=(obs1_ref,),
            safe_action='abort',
            issued_at=32,
        )
        bca, bcf = self._auth(self.store, bad_cut, 'bp04-dispatch-reconcile', 32)
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-observation-cut-mismatch'):
            self.store.reconcile(
                selected=bad_cut, observed=bad_cut, authorization=bca, auth_frame=bcf,
                lineage_ref=self.lineage.principal, now=32, verify=self.verify,
            )

        # Full observation cut reconciles to 'abort', clears pending_evidence -> reopen, read_current, recover & expired check
        rec2 = replace(
            bad_cut, reference=ref('Caller', 'cmd-d-rec-2'), request='req-d-rec-2',
            expected_observation_refs=(obs1_ref, obs_late_a, obs_late_b, obs2_ref), issued_at=35,
        )
        ra2, rf2 = self._auth(self.store, rec2, 'bp04-dispatch-reconcile', 35)
        r2_rcpt = self.store.reconcile(
            selected=rec2, observed=rec2, authorization=ra2, auth_frame=rf2,
            lineage_ref=self.lineage.principal, now=35, verify=self.verify,
        )
        self.assertFalse(r2_rcpt.entity.pending_evidence)

        reopened = ds.DispatchKnowledgeStore(
            self.root / 'dispatch.sqlite',
            scope=self.scope, authority=self.disp_auth, lineage=self.lineage, create=False,
        )
        rd_frame = self._frame(
            r2_rcpt.entity.reference, 'dispatch-knowledge-current-dispatch_attempt', self.disp_auth,
            policy_ref=self.disp_auth, execution=r2_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-dispatch-knowledge-current-read', now=40,
        )
        self.assertEqual(
            reopened.read_current(
                expected=r2_rcpt.entity.reference, frame=rd_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=40, verify=self.verify,
            ),
            r2_rcpt.entity,
        )
        exp_frame = self._frame(
            r2_rcpt.entity.reference, 'dispatch-knowledge-current-dispatch_attempt', self.disp_auth,
            policy_ref=self.disp_auth, execution=r2_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-dispatch-knowledge-current-read', now=500,
        )
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-expired'):
            reopened.read_current(
                expected=r2_rcpt.entity.reference, frame=exp_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=500, verify=self.verify,
            )
        rec_frame = self._frame(
            b_rcpt.reference, 'dispatch-knowledge-history-receipt', self.disp_auth,
            policy_ref=self.disp_auth, execution=begin.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-dispatch-knowledge-recover', now=40,
        )
        self.assertEqual(
            reopened.recover(
                command=begin, expected=b_rcpt.reference, frame=rec_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=40, verify=self.verify,
            ).entity,
            b_rcpt.entity,
        )

    def test_negative_cross_lineage_bool_attempt_and_corruption(self):
        bad_bool = ds.BeginDispatchAttemptCommand(
            reference=ref('Caller', 'cmd-d-bool'),
            request='req-d-bool',
            scope=self.scope,
            authority=self.disp_auth,
            lineage=self.lineage,
            attempt_identity='att-bool',
            attempt_number=True,
            invocation_ref=ref('Dispatch Authority', 'inv-1'),
            oad_ref=ref(dc.BP03_AUTH_OWNER, 'oad-1'),
            credential_ref=ref('BP03 Credential Authority', 'cred-1'),
            lease_ref=ref('BP04 Resource Lifecycle Authority', 'lease-1'),
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        ab, fb = self._auth(self.store, bad_bool, 'bp04-dispatch-begin', 20)
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-command-scope'):
            self.store.begin_attempt(
                selected=bad_bool, observed=bad_bool, authorization=ab, auth_frame=fb,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        ok_cmd = replace(bad_bool, reference=ref('Caller', 'cmd-d-lin'), request='req-d-lin', attempt_number=1)
        al, fl = self._auth(self.store, ok_cmd, 'bp04-dispatch-begin', 20, lineage=self.other_lineage)
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-command-selection'):
            self.store.begin_attempt(
                selected=ok_cmd, observed=ok_cmd, authorization=al, auth_frame=fl,
                lineage_ref=self.other_lineage.principal, now=20, verify=self.verify,
            )

        # Corrupt JSON payload rejected on reopen
        corrupt_db = self.root / 'dispatch_corrupt.sqlite'
        cstore = ds.DispatchKnowledgeStore(
            corrupt_db, scope=self.scope, authority=self.disp_auth, lineage=self.lineage, create=True,
        )
        ca, cf = self._auth(cstore, ok_cmd, 'bp04-dispatch-begin', 20)
        cstore.begin_attempt(
            selected=ok_cmd, observed=ok_cmd, authorization=ca, auth_frame=cf,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        cconn = sqlite3.connect(corrupt_db)
        try:
            cconn.execute('UPDATE events SET content = ? WHERE sequence = 1', (b'{corrupt',))
            cconn.commit()
        finally:
            cconn.close()
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-record-content'):
            ds.DispatchKnowledgeStore(
                corrupt_db, scope=self.scope, authority=self.disp_auth, lineage=self.lineage, create=False,
            )

        conn = sqlite3.connect(self.root / 'dispatch.sqlite')
        try:
            conn.execute('CREATE TABLE rogue (id INTEGER)')
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'dispatch-knowledge-store-tables'):
            ds.DispatchKnowledgeStore(
                self.root / 'dispatch.sqlite',
                scope=self.scope, authority=self.disp_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
