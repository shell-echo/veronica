"""Dual-Python tests for r36 B03/B13 OAD local disposition store and payload/handling/DCD content binding."""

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

from oad_handling_binding_r36 import content_binding as cb
from oad_handling_binding_r36 import oad_disposition_store as ods


CTX_DIGEST = 'sha256:' + ('d' * 64)


class OadHandlingBindingR36Test(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b03-b13-1')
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
        self.bp03_auth = ref(ods.OAD_DISPOSITION_OWNER, 'bp03-oad-disp-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-oad')
        self.reader = ref('BP03 Local Consumer', 'bp03-consumer-1')

        self.store = ods.OadLocalDispositionStore(
            self.root / 'oad_disp.sqlite',
            scope=self.scope, authority=self.bp03_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'oadf{self.seq}'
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

    def test_oad_local_disposition_lifecycle_reopen_guards_and_corruption(self):
        oad1 = ref(ods.OAD_DISPOSITION_OWNER, 'oad-1')
        oad2 = ref(ods.OAD_DISPOSITION_OWNER, 'oad-2')
        oad3 = ref(ods.OAD_DISPOSITION_OWNER, 'oad-3')

        # 1. Register oad-1 and oad-2
        r1 = ods.RegisterOadDispositionCommand(
            reference=ref('Caller', 'cmd-reg-1'),
            request='req-reg-1',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            disposition_identity='disp-1',
            context_digest=CTX_DIGEST,
            oad_ref=oad1,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        a1, f1 = self._auth(self.store, r1, 'bp03-oad-local-disposition-register', 20)
        rcpt1 = self.store.register(
            selected=r1, observed=r1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(rcpt1.entity.state, 'active')
        self.assertFalse(rcpt1.oad_issued)
        self.assertFalse(rcpt1.operation_authorized)
        self.assertFalse(rcpt1.caller_authenticated)
        self.assertFalse(rcpt1.audit_appended)
        self.assertFalse(rcpt1.outbox_delivered)

        # Idempotent retry & conflict
        retry1 = self.store.register(
            selected=r1, observed=r1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertTrue(retry1.historical)
        bad_retry = replace(r1, expires_at=600)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-request-conflict'):
            self.store.register(
                selected=bad_retry, observed=bad_retry, authorization=a1, auth_frame=f1,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Register disp-2 (oad-2)
        r2 = replace(
            r1,
            reference=ref('Caller', 'cmd-reg-2'),
            request='req-reg-2',
            disposition_identity='disp-2',
            oad_ref=oad2,
            issued_at=22,
        )
        a2, f2 = self._auth(self.store, r2, 'bp03-oad-local-disposition-register', 22)
        rcpt2 = self.store.register(
            selected=r2, observed=r2, authorization=a2, auth_frame=f2,
            lineage_ref=self.lineage.principal, now=22, verify=self.verify,
        )

        # Reopen (create=False), read active & recover, check expired fail-closed
        reopened = ods.OadLocalDispositionStore(
            self.root / 'oad_disp.sqlite',
            scope=self.scope, authority=self.bp03_auth, lineage=self.lineage, create=False,
        )
        rd_frame = self._frame(
            rcpt1.entity.reference, 'oad-local-disposition-current-disposition', self.bp03_auth,
            policy_ref=self.bp03_auth, execution=rcpt1.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp03-oad-local-disposition-current-read', now=30,
        )
        self.assertEqual(
            reopened.read_current(
                expected=rcpt1.entity.reference, frame=rd_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=30, verify=self.verify,
            ),
            rcpt1.entity,
        )
        exp_frame = self._frame(
            rcpt1.entity.reference, 'oad-local-disposition-current-disposition', self.bp03_auth,
            policy_ref=self.bp03_auth, execution=rcpt1.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp03-oad-local-disposition-current-read', now=500,
        )
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-expired'):
            reopened.read_current(
                expected=rcpt1.entity.reference, frame=exp_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=500, verify=self.verify,
            )
        rec_frame = self._frame(
            rcpt1.reference, 'oad-local-disposition-history-receipt', self.bp03_auth,
            policy_ref=self.bp03_auth, execution=r1.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp03-oad-local-disposition-recover', now=30,
        )
        self.assertEqual(
            reopened.recover(
                command=r1, expected=rcpt1.reference, frame=rec_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=30, verify=self.verify,
            ).entity,
            rcpt1.entity,
        )

        # 2. Restrict disp-1 -> read blocked, second restrict blocked, supersede blocked (cannot wash restriction)
        res1 = ods.RestrictOadDispositionCommand(
            reference=ref('Caller', 'cmd-res-1'),
            request='req-res-1',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            disposition_identity='disp-1',
            expected_previous=rcpt1.entity.reference,
            reason='revoked-by-bp03',
            issued_at=35,
        )
        ar1, fr1 = self._auth(reopened, res1, 'bp03-oad-local-disposition-restrict', 35)
        res_rcpt = reopened.restrict(
            selected=res1, observed=res1, authorization=ar1, auth_frame=fr1,
            lineage_ref=self.lineage.principal, now=35, verify=self.verify,
        )
        self.assertEqual(res_rcpt.entity.state, 'restricted')

        rd_res_frame = self._frame(
            res_rcpt.entity.reference, 'oad-local-disposition-current-disposition', self.bp03_auth,
            policy_ref=self.bp03_auth, execution=res_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp03-oad-local-disposition-current-read', now=40,
        )
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-not-active'):
            reopened.read_current(
                expected=res_rcpt.entity.reference, frame=rd_res_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=40, verify=self.verify,
            )

        # Cannot supersede a restricted disposition
        sup_bad = ods.SupersedeOadDispositionCommand(
            reference=ref('Caller', 'cmd-sup-bad'),
            request='req-sup-bad',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            disposition_identity='disp-1',
            expected_previous=res_rcpt.entity.reference,
            successor_oad_ref=oad3,
            issued_at=42,
        )
        asb, fsb = self._auth(reopened, sup_bad, 'bp03-oad-local-disposition-supersede', 42)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-not-active'):
            reopened.supersede(
                selected=sup_bad, observed=sup_bad, authorization=asb, auth_frame=fsb,
                lineage_ref=self.lineage.principal, now=42, verify=self.verify,
            )

        # 3. Supersede disp-2 -> cannot self-supersede, cannot target restricted oad-1, succeeds with oad-3
        sup_self = ods.SupersedeOadDispositionCommand(
            reference=ref('Caller', 'cmd-sup-self'),
            request='req-sup-self',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            disposition_identity='disp-2',
            expected_previous=rcpt2.entity.reference,
            successor_oad_ref=oad2,
            issued_at=45,
        )
        ass, fss = self._auth(reopened, sup_self, 'bp03-oad-local-disposition-supersede', 45)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-self-supersede'):
            reopened.supersede(
                selected=sup_self, observed=sup_self, authorization=ass, auth_frame=fss,
                lineage_ref=self.lineage.principal, now=45, verify=self.verify,
            )

        sup_restricted_target = replace(
            sup_self, reference=ref('Caller', 'cmd-sup-res-target'), request='req-sup-res-target', successor_oad_ref=oad1
        )
        asr, fsr = self._auth(reopened, sup_restricted_target, 'bp03-oad-local-disposition-supersede', 45)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-successor-not-active'):
            reopened.supersede(
                selected=sup_restricted_target, observed=sup_restricted_target, authorization=asr, auth_frame=fsr,
                lineage_ref=self.lineage.principal, now=45, verify=self.verify,
            )

        sup_ok = replace(
            sup_self, reference=ref('Caller', 'cmd-sup-ok'), request='req-sup-ok', successor_oad_ref=oad3
        )
        aso, fso = self._auth(reopened, sup_ok, 'bp03-oad-local-disposition-supersede', 45)
        sup_rcpt = reopened.supersede(
            selected=sup_ok, observed=sup_ok, authorization=aso, auth_frame=fso,
            lineage_ref=self.lineage.principal, now=45, verify=self.verify,
        )
        self.assertEqual(sup_rcpt.entity.state, 'superseded')
        self.assertEqual(sup_rcpt.entity.successor_oad_ref, oad3)

        # Register disp-3 (oad-3) -> two-step cycle (disp-3 -> oad-2) & competing successor (-> oad-3) rejected
        r3_ok = replace(
            r1, reference=ref('Caller', 'cmd-reg-3'), request='req-reg-3',
            disposition_identity='disp-3', oad_ref=oad3, issued_at=46,
        )
        a3, f3 = self._auth(reopened, r3_ok, 'bp03-oad-local-disposition-register', 46)
        rcpt3 = reopened.register(
            selected=r3_ok, observed=r3_ok, authorization=a3, auth_frame=f3,
            lineage_ref=self.lineage.principal, now=46, verify=self.verify,
        )
        sup_cycle = ods.SupersedeOadDispositionCommand(
            reference=ref('Caller', 'cmd-sup-cycle'),
            request='req-sup-cycle',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            disposition_identity='disp-3',
            expected_previous=rcpt3.entity.reference,
            successor_oad_ref=oad2,
            issued_at=47,
        )
        asc, fsc = self._auth(reopened, sup_cycle, 'bp03-oad-local-disposition-supersede', 47)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-successor-not-active'):
            reopened.supersede(
                selected=sup_cycle, observed=sup_cycle, authorization=asc, auth_frame=fsc,
                lineage_ref=self.lineage.principal, now=47, verify=self.verify,
            )

        r4_ok = replace(
            r1, reference=ref('Caller', 'cmd-reg-4'), request='req-reg-4',
            disposition_identity='disp-4', oad_ref=ref(ods.OAD_DISPOSITION_OWNER, 'oad-4'), issued_at=48,
        )
        a4, f4 = self._auth(reopened, r4_ok, 'bp03-oad-local-disposition-register', 48)
        rcpt4 = reopened.register(
            selected=r4_ok, observed=r4_ok, authorization=a4, auth_frame=f4,
            lineage_ref=self.lineage.principal, now=48, verify=self.verify,
        )
        sup_compete = ods.SupersedeOadDispositionCommand(
            reference=ref('Caller', 'cmd-sup-compete'),
            request='req-sup-compete',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            disposition_identity='disp-4',
            expected_previous=rcpt4.entity.reference,
            successor_oad_ref=oad3,
            issued_at=49,
        )
        ascp, fscp = self._auth(reopened, sup_compete, 'bp03-oad-local-disposition-supersede', 49)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-competing-successor'):
            reopened.supersede(
                selected=sup_compete, observed=sup_compete, authorization=ascp, auth_frame=fscp,
                lineage_ref=self.lineage.principal, now=49, verify=self.verify,
            )

        # Registered successor with mismatched digest rejected
        r5_ok = replace(
            r1, reference=ref('Caller', 'cmd-reg-5'), request='req-reg-5',
            disposition_identity='disp-5', oad_ref=ref(ods.OAD_DISPOSITION_OWNER, 'oad-5'),
            valid_from=10, expires_at=55, issued_at=49,
        )
        a5, f5 = self._auth(reopened, r5_ok, 'bp03-oad-local-disposition-register', 49)
        reopened.register(
            selected=r5_ok, observed=r5_ok, authorization=a5, auth_frame=f5,
            lineage_ref=self.lineage.principal, now=49, verify=self.verify,
        )
        sup_ref_mismatch = ods.SupersedeOadDispositionCommand(
            reference=ref('Caller', 'cmd-sup-ref-mis'),
            request='req-sup-ref-mis',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            disposition_identity='disp-4',
            expected_previous=rcpt4.entity.reference,
            successor_oad_ref=replace(r5_ok.oad_ref, digest='sha256:' + ('9' * 64)),
            issued_at=50,
        )
        asm, fsm = self._auth(reopened, sup_ref_mismatch, 'bp03-oad-local-disposition-supersede', 50)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-successor-ref-mismatch'):
            reopened.supersede(
                selected=sup_ref_mismatch, observed=sup_ref_mismatch, authorization=asm, auth_frame=fsm,
                lineage_ref=self.lineage.principal, now=50, verify=self.verify,
            )

        # Registered successor already expired rejected
        sup_succ_exp = replace(
            sup_ref_mismatch, reference=ref('Caller', 'cmd-sup-succ-exp'), request='req-sup-succ-exp',
            successor_oad_ref=r5_ok.oad_ref, issued_at=60,
        )
        ase, fse = self._auth(reopened, sup_succ_exp, 'bp03-oad-local-disposition-supersede', 60)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-successor-expired'):
            reopened.supersede(
                selected=sup_succ_exp, observed=sup_succ_exp, authorization=ase, auth_frame=fse,
                lineage_ref=self.lineage.principal, now=60, verify=self.verify,
            )

        # 4. Cross-lineage rejected
        r3 = replace(
            r1, reference=ref('Caller', 'cmd-reg-lin'), request='req-reg-lin',
            disposition_identity='disp-lin', oad_ref=ref(ods.OAD_DISPOSITION_OWNER, 'oad-lin'), issued_at=50,
        )
        al, fl = self._auth(reopened, r3, 'bp03-oad-local-disposition-register', 50, lineage=self.other_lineage)
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-command-selection'):
            reopened.register(
                selected=r3, observed=r3, authorization=al, auth_frame=fl,
                lineage_ref=self.other_lineage.principal, now=50, verify=self.verify,
            )

        # 5. Rogue extra table & corrupt JSON rejected on reopen
        rogue_db = self.root / 'oad_disp_rogue.sqlite'
        ods.OadLocalDispositionStore(
            rogue_db, scope=self.scope, authority=self.bp03_auth, lineage=self.lineage, create=True,
        )
        conn_r = sqlite3.connect(rogue_db)
        try:
            conn_r.execute('CREATE TABLE rogue (id INTEGER)')
            conn_r.commit()
        finally:
            conn_r.close()
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-store-tables'):
            ods.OadLocalDispositionStore(
                rogue_db, scope=self.scope, authority=self.bp03_auth, lineage=self.lineage, create=False,
            )

        conn = sqlite3.connect(self.root / 'oad_disp.sqlite')
        try:
            conn.execute('UPDATE events SET content = ? WHERE sequence = 1', (b'{corrupt',))
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'oad-local-disposition-record-content'):
            ods.OadLocalDispositionStore(
                self.root / 'oad_disp.sqlite',
                scope=self.scope, authority=self.bp03_auth, lineage=self.lineage, create=False,
            )

    def test_operation_payload_handling_and_classification_content_binding(self):
        target_ref = ref('BP03 Execution Grant Authority', 'grant-snapshot-1')
        payload = cb.OperationReadPayload(
            operation='read',
            target_ref=target_ref,
            purpose='projection-read',
            representation='native_projection_jcs',
            destination='internal-consumer-1',
            environment='env-r36-1',
        )
        p_digest = cb.payload_canonical_digest(payload)

        dcd_ref = ref(cb.DATA_CLASSIFICATION_OWNER, 'dcd-1')
        dhd_ref = ref(cb.DATA_HANDLING_OWNER, 'dhd-1')
        oad_ref = ref(dc.BP03_AUTH_OWNER, 'oad-bind-1')

        oad = cb.NativeOadDecision(
            reference=oad_ref,
            operation='read',
            target_ref=target_ref,
            purpose='projection-read',
            representation='native_projection_jcs',
            destination='internal-consumer-1',
            environment='env-r36-1',
            payload_digest=p_digest,
            handling_ref=dhd_ref,
            lineage=self.lineage,
            outcome='authorized',
            reason='policy-allowed',
        )
        consumer = cb.ConsumerOperationRequest(
            payload=payload,
            selected_oad_ref=oad_ref,
            handling_ref=dhd_ref,
            lineage=self.lineage,
        )
        selection = cb.OperationPayloadSelection(
            expected_payload=payload,
            expected_oad_ref=oad_ref,
            expected_handling_ref=dhd_ref,
        )

        # 1. Four-way operation payload binding succeeds with all negative flags
        base_res = cb.bind_operation_payload(
            payload=payload, decision=oad, consumer=consumer, selection=selection,
        )
        self.assertTrue(base_res.content_matches)
        self.assertEqual(base_res.payload_digest, p_digest)
        self.assertFalse(base_res.permission_granted)
        self.assertFalse(base_res.currentness_proved)
        self.assertFalse(base_res.source_authenticated)
        self.assertFalse(base_res.reservation_consumed)

        # 2. Full binding with DHD and classified DCD succeeds
        dhd = cb.ProjectionHandlingDecision(
            reference=dhd_ref,
            action='read',
            purpose='projection-read',
            representation='native_projection_jcs',
            destination='internal-consumer-1',
            environment='env-r36-1',
            coverage_refs=(target_ref,),
            classification_refs=(dcd_ref,),
            lineage=self.lineage,
            outcome='allowed',
            reason='handling-allowed',
        )
        dhd_sel = cb.HandlingSelection(
            expected_handling_ref=dhd_ref,
            expected_action='read',
            expected_purpose='projection-read',
            expected_representation='native_projection_jcs',
            expected_destination='internal-consumer-1',
            expected_environment='env-r36-1',
        )
        dcd = cb.ProjectionClassificationDecision(
            reference=dcd_ref,
            subject_ref=ref('Subject Owner', 'subj-1'),
            source_ref=target_ref,
            representation='native_projection_jcs',
            classifier_policy_ref=ref('Classifier Policy Owner', 'cp-1'),
            registry_ref=ref('Class Registry Owner', 'reg-1'),
            evidence_refs=(ref('Evidence Owner', 'ev-1'),),
            outputs=('internal-restricted',),
            lineage=self.lineage,
            outcome='classified',
            reason='classified-ok',
        )
        dcd_sel = cb.ClassificationSelection(
            expected_ref=dcd_ref,
            expected_outcome='classified',
            expected_outputs=('internal-restricted',),
            expected_reason='classified-ok',
        )

        full_res = cb.bind_operation_with_handling_and_classification(
            payload=payload, decision=oad, consumer=consumer, selection=selection,
            handling=dhd, handling_selection=dhd_sel,
            classifications=(dcd,), classification_selections=(dcd_sel,),
        )
        self.assertTrue(full_res.content_matches)
        self.assertFalse(full_res.permission_granted)
        self.assertFalse(full_res.reservation_consumed)

        # 3. Authorized OAD contradicting denied/unresolved DHD rejected
        for bad_dhd_outcome in ('denied', 'unresolved'):
            with self.assertRaisesRegex(ValueError, 'oad-authorized-handling-conflict'):
                cb.bind_operation_with_handling_and_classification(
                    payload=payload, decision=oad, consumer=consumer, selection=selection,
                    handling=replace(dhd, outcome=bad_dhd_outcome), handling_selection=dhd_sel,
                    classifications=(dcd,), classification_selections=(dcd_sel,),
                )

        # 4. Unresolved DCD with non-empty outputs rejected
        bad_dcd_unres = replace(dcd, outcome='unresolved', outputs=('stale-class',))
        with self.assertRaisesRegex(ValueError, 'projection-binding-invalid-dcd'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=replace(oad, outcome='unresolved'), consumer=consumer, selection=selection,
                handling=replace(dhd, outcome='unresolved'), handling_selection=dhd_sel,
                classifications=(bad_dcd_unres,),
                classification_selections=(replace(dcd_sel, expected_outcome='unresolved', expected_outputs=()),),
            )

        # 5. Fabricated independent evidence using two revisions of same (owner, identity) rejected
        dup_ev_dcd = replace(
            dcd,
            evidence_refs=(
                Ref('Evidence Owner', 'ev-dup', '1', 'sha256:' + ('1' * 64)),
                Ref('Evidence Owner', 'ev-dup', '2', 'sha256:' + ('2' * 64)),
            ),
        )
        with self.assertRaisesRegex(ValueError, 'projection-binding-invalid-dcd'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=oad, consumer=consumer, selection=selection,
                handling=dhd, handling_selection=dhd_sel,
                classifications=(dup_ev_dcd,), classification_selections=(dcd_sel,),
            )

        # 6. Cross-frame version fork on same (owner, identity, revision) with different digest rejected
        forked_target = replace(target_ref, digest='sha256:' + ('f' * 64))
        with self.assertRaisesRegex(ValueError, 'projection-binding-version-fork'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=oad, consumer=consumer, selection=selection,
                handling=replace(dhd, coverage_refs=(target_ref,)), handling_selection=dhd_sel,
                classifications=(replace(dcd, subject_ref=forked_target),),
                classification_selections=(dcd_sel,),
            )

        # 7. Allowed DHD / authorized OAD bound to unresolved DCD rejected (P2-1)
        unres_dcd = replace(dcd, evidence_refs=(), outputs=(), outcome='unresolved', reason='missing-ev')
        unres_sel = cb.ClassificationSelection(dcd_ref, 'unresolved', (), 'missing-ev')
        with self.assertRaisesRegex(ValueError, 'handling-allowed-classification-unresolved'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=oad, consumer=consumer, selection=selection,
                handling=dhd, handling_selection=dhd_sel,
                classifications=(unres_dcd,), classification_selections=(unres_sel,),
            )

        # 8. Duplicate coverage_refs / same-identity multi-revision classification_refs rejected (P2-2)
        with self.assertRaisesRegex(ValueError, 'projection-binding-invalid-dhd'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=oad, consumer=consumer, selection=selection,
                handling=replace(dhd, coverage_refs=(target_ref, target_ref)), handling_selection=dhd_sel,
                classifications=(dcd,), classification_selections=(dcd_sel,),
            )
        dcd_ref_r2 = replace(dcd_ref, revision='2', digest='sha256:' + ('2' * 64))
        with self.assertRaisesRegex(ValueError, 'projection-binding-invalid-dhd'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=oad, consumer=consumer, selection=selection,
                handling=replace(dhd, classification_refs=(dcd_ref, dcd_ref_r2)), handling_selection=dhd_sel,
                classifications=(dcd, replace(dcd, reference=dcd_ref_r2)),
                classification_selections=(dcd_sel, replace(dcd_sel, expected_ref=dcd_ref_r2)),
            )

        # 9. Unrelated dcd.source_ref & uncovered target_ref rejected (P2-2)
        unrelated_src = ref('Other Owner', 'unrelated-source-1')
        with self.assertRaisesRegex(ValueError, 'projection-binding-dcd-source-uncovered'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=oad, consumer=consumer, selection=selection,
                handling=dhd, handling_selection=dhd_sel,
                classifications=(replace(dcd, source_ref=unrelated_src),),
                classification_selections=(dcd_sel,),
            )
        with self.assertRaisesRegex(ValueError, 'projection-binding-target-unclassified'):
            cb.bind_operation_with_handling_and_classification(
                payload=payload, decision=oad, consumer=consumer, selection=selection,
                handling=replace(dhd, coverage_refs=(target_ref, unrelated_src)), handling_selection=dhd_sel,
                classifications=(replace(dcd, source_ref=unrelated_src),),
                classification_selections=(dcd_sel,),
            )

        # 10. Malformed payload_digest in OAD rejected as invalid-oad (P3-1)
        with self.assertRaisesRegex(ValueError, 'payload-binding-invalid-oad'):
            cb.bind_operation_payload(
                payload=payload,
                decision=replace(oad, payload_digest='sha256:NOT-A-VALID-HEX'),
                consumer=consumer,
                selection=selection,
            )


if __name__ == '__main__':
    unittest.main()
