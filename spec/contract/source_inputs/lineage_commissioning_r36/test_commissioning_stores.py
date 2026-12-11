"""Dual-Python tests for r36 B01 finite commissioning and owner-local service-account mapping stores."""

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

from lineage_commissioning_r36 import commissioning_stores as cs


SEED_A = 'sha256:' + ('a' * 64)
SEED_B = 'sha256:' + ('b' * 64)
SRC_DIGEST = 'sha256:' + ('c' * 64)


class B01LineageCommissioningStoresTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b01-1')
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
        self.lin_auth = ref(cs.LINEAGE_OWNER, 'lin-comm-auth-1')
        self.bp03_auth = ref(cs.BP03_OWNER, 'bp03-comm-auth-1')
        self.map_auth = ref(cs.LINEAGE_OWNER, 'sa-map-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-b01')
        self.reader = ref('Commissioning Verifier', 'comm-verifier-1')

        self.install_ref = ref('External Commissioning Authority', 'install-1')
        self.alloc_ref = ref('External Commissioning Authority', 'state-alloc-1')
        self.initial_actor = ref(cs.LINEAGE_OWNER, 'svc-actor-bootstrap-1')
        self.auth_source = ref('External Auth Source Owner', 'oidc-root-1')
        self.initial_policy = ref(cs.BP03_OWNER, 'bp03-initial-policy-1')

        self.lin_store = cs.LineageCommissioningStore(
            self.root / 'lineage_comm.sqlite',
            scope=self.scope, authority=self.lin_auth, lineage=self.lineage, create=True,
        )
        self.bp03_store = cs.Bp03CommissioningSeedStore(
            self.root / 'bp03_comm.sqlite',
            scope=self.scope, authority=self.bp03_auth, lineage=self.lineage, create=True,
        )
        self.map_store = cs.ServiceAccountMappingStore(
            self.root / 'sa_mapping.sqlite',
            scope=self.scope, authority=self.map_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'b01f{self.seq}'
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

    def _assert_negative_flags(self, receipt: cs.CommissioningAuthorityReceipt):
        self.assertFalse(receipt.tenant_or_principal_created)
        self.assertFalse(receipt.business_oad_issued)
        self.assertFalse(receipt.credential_grant_issued)
        self.assertFalse(receipt.reader_authenticated)
        self.assertFalse(receipt.live_root_provisioned)

    def test_two_owner_independent_commissioning_and_service_account_mapping_lifecycle(self):
        # 1. Both owners independently stage the same mandate & claim in separate SQLite stores
        l_stage = cs.StageLineageCommissioningCommand(
            reference=ref('Caller', 'cmd-lin-stage-1'),
            request='req-lin-stage-1',
            scope=self.scope,
            authority=self.lin_auth,
            lineage=self.lineage,
            claim_identity='claim-1',
            mandate_identity='mandate-1',
            installation_ref=self.install_ref,
            state_allocation_ref=self.alloc_ref,
            actor_branch='veronica_service_actor',
            initial_actor_ref=self.initial_actor,
            auth_source_ref=self.auth_source,
            lineage_seed_digest=SEED_A,
            bp03_seed_digest=SEED_B,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        l_auth, l_frame = self._auth(self.lin_store, l_stage, 'b01-lineage-commissioning-stage', 20)
        l_rcpt = self.lin_store.stage(
            selected=l_stage, observed=l_stage, authorization=l_auth, auth_frame=l_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(l_rcpt.entity.state, 'staged')
        self._assert_negative_flags(l_rcpt)

        # Idempotent retry & conflict on Lineage stage
        l_retry = self.lin_store.stage(
            selected=l_stage, observed=l_stage, authorization=l_auth, auth_frame=l_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertTrue(l_retry.historical)
        with self.assertRaisesRegex(ValueError, 'lineage-commissioning-request-conflict'):
            bad_retry = replace(l_stage, mandate_identity='mandate-2')
            self.lin_store.stage(
                selected=bad_retry, observed=bad_retry, authorization=l_auth, auth_frame=l_frame,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Staged cannot be consumed via read_current
        staged_read_frame = self._frame(
            l_rcpt.entity.reference, 'lineage-commissioning-current-commissioning', self.lin_auth,
            policy_ref=self.lin_auth, execution=l_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='b01-lineage-commissioning-handoff-read', now=25,
        )
        with self.assertRaisesRegex(ValueError, 'lineage-commissioning-not-handoff-readable'):
            self.lin_store.read_current(
                target_kind='commissioning', expected=l_rcpt.entity.reference, frame=staged_read_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=25, verify=self.verify,
            )

        # Close for handoff -> readable for final handoff -> handed_off -> commissioning read invalidated
        l_close = cs.TransitionLineageCommissioningCommand(
            reference=ref('Caller', 'cmd-lin-close-1'),
            request='req-lin-close-1',
            scope=self.scope,
            authority=self.lin_auth,
            lineage=self.lineage,
            claim_identity='claim-1',
            expected_previous=l_rcpt.entity.reference,
            target_state='closed_for_handoff',
            reason=None,
            issued_at=30,
        )
        lc_auth, lc_frame = self._auth(self.lin_store, l_close, 'b01-lineage-commissioning-transition', 30)
        lc_rcpt = self.lin_store.transition(
            selected=l_close, observed=l_close, authorization=lc_auth, auth_frame=lc_frame,
            lineage_ref=self.lineage.principal, now=30, verify=self.verify,
        )
        self.assertEqual(lc_rcpt.entity.state, 'closed_for_handoff')

        handoff_read_frame = self._frame(
            lc_rcpt.entity.reference, 'lineage-commissioning-current-commissioning', self.lin_auth,
            policy_ref=self.lin_auth, execution=lc_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='b01-lineage-commissioning-handoff-read', now=35,
        )
        got_lin = self.lin_store.read_current(
            target_kind='commissioning', expected=lc_rcpt.entity.reference, frame=handoff_read_frame,
            reader=self.reader, lineage_ref=self.lineage.principal, now=35, verify=self.verify,
        )
        self.assertEqual(got_lin.state, 'closed_for_handoff')

        l_done = cs.TransitionLineageCommissioningCommand(
            reference=ref('Caller', 'cmd-lin-done-1'),
            request='req-lin-done-1',
            scope=self.scope,
            authority=self.lin_auth,
            lineage=self.lineage,
            claim_identity='claim-1',
            expected_previous=lc_rcpt.entity.reference,
            target_state='handed_off',
            reason=None,
            issued_at=40,
        )
        ld_auth, ld_frame = self._auth(self.lin_store, l_done, 'b01-lineage-commissioning-transition', 40)
        ld_rcpt = self.lin_store.transition(
            selected=l_done, observed=l_done, authorization=ld_auth, auth_frame=ld_frame,
            lineage_ref=self.lineage.principal, now=40, verify=self.verify,
        )
        self.assertEqual(ld_rcpt.entity.state, 'handed_off')

        # After handoff, commissioning-only read fails closed & terminal state is irreversible
        post_handoff_frame = self._frame(
            ld_rcpt.entity.reference, 'lineage-commissioning-current-commissioning', self.lin_auth,
            policy_ref=self.lin_auth, execution=ld_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='b01-lineage-commissioning-handoff-read', now=45,
        )
        with self.assertRaisesRegex(ValueError, 'lineage-commissioning-not-handoff-readable'):
            self.lin_store.read_current(
                target_kind='commissioning', expected=ld_rcpt.entity.reference, frame=post_handoff_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=45, verify=self.verify,
            )
        l_rev_after = cs.TransitionLineageCommissioningCommand(
            reference=ref('Caller', 'cmd-lin-rev-after'),
            request='req-lin-rev-after',
            scope=self.scope,
            authority=self.lin_auth,
            lineage=self.lineage,
            claim_identity='claim-1',
            expected_previous=ld_rcpt.entity.reference,
            target_state='revoked',
            reason='too-late',
            issued_at=50,
        )
        lra_auth, lra_frame = self._auth(self.lin_store, l_rev_after, 'b01-lineage-commissioning-transition', 50)
        with self.assertRaisesRegex(ValueError, 'lineage-commissioning-invalid-transition'):
            self.lin_store.transition(
                selected=l_rev_after, observed=l_rev_after, authorization=lra_auth, auth_frame=lra_frame,
                lineage_ref=self.lineage.principal, now=50, verify=self.verify,
            )

        # 2. BP03 independent seed store: stage -> close -> revoke
        b_stage = cs.StageBp03SeedCommand(
            reference=ref('Caller', 'cmd-bp03-stage-1'),
            request='req-bp03-stage-1',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            claim_identity='claim-1',
            mandate_identity='mandate-1',
            installation_ref=self.install_ref,
            state_allocation_ref=self.alloc_ref,
            initial_policy_ref=self.initial_policy,
            allowed_actions=('policy-install', 'policy-read'),
            lineage_seed_digest=SEED_A,
            bp03_seed_digest=SEED_B,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        b_auth, b_frame = self._auth(self.bp03_store, b_stage, 'bp03-commissioning-seed-stage', 20)
        b_rcpt = self.bp03_store.stage(
            selected=b_stage, observed=b_stage, authorization=b_auth, auth_frame=b_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(b_rcpt.entity.state, 'staged')
        self._assert_negative_flags(b_rcpt)

        b_rev = cs.TransitionBp03SeedCommand(
            reference=ref('Caller', 'cmd-bp03-rev-1'),
            request='req-bp03-rev-1',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            claim_identity='claim-1',
            expected_previous=b_rcpt.entity.reference,
            target_state='revoked',
            reason='custody-aborted',
            issued_at=25,
        )
        br_auth, br_frame = self._auth(self.bp03_store, b_rev, 'bp03-commissioning-seed-transition', 25)
        br_rcpt = self.bp03_store.transition(
            selected=b_rev, observed=b_rev, authorization=br_auth, auth_frame=br_frame,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertEqual(br_rcpt.entity.state, 'revoked')

        # 3. ServiceAccountMappingStore: record -> reopen -> read -> restrict (irreversible)
        m_rec_cmd = cs.RecordServiceAccountMappingCommand(
            reference=ref('Caller', 'cmd-map-rec-1'),
            request='req-map-rec-1',
            scope=self.scope,
            authority=self.map_auth,
            lineage=self.lineage,
            mapping_identity='map-1',
            business_application_ref=ref(cs.LINEAGE_OWNER, 'ba-1'),
            client_application_ref=ref(cs.LINEAGE_OWNER, 'ca-1'),
            service_principal_ref=ref(cs.LINEAGE_OWNER, 'sp-1'),
            external_issuer='https://idp.example.invalid/realms/prod',
            external_subject='svc-worker-01',
            external_client_id='veronica-client-01',
            external_audience='veronica-internal-api',
            source_digest=SRC_DIGEST,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        m_auth, m_frame = self._auth(self.map_store, m_rec_cmd, 'b01-service-account-mapping-record', 20)
        m_rcpt = self.map_store.record_mapping(
            selected=m_rec_cmd, observed=m_rec_cmd, authorization=m_auth, auth_frame=m_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(m_rcpt.entity.state, 'active')
        self._assert_negative_flags(m_rcpt)

        reopened_map = cs.ServiceAccountMappingStore(
            self.root / 'sa_mapping.sqlite',
            scope=self.scope, authority=self.map_auth, lineage=self.lineage, create=False,
        )
        mr_frame = self._frame(
            m_rcpt.entity.reference, 'service-account-mapping-current-mapping', self.map_auth,
            policy_ref=self.map_auth, execution=m_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='b01-service-account-mapping-current-read', now=30,
        )
        self.assertEqual(
            reopened_map.read_current(
                target_kind='mapping', expected=m_rcpt.entity.reference, frame=mr_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=30, verify=self.verify,
            ),
            m_rcpt.entity,
        )

        # Restrict mapping -> active read blocked & second restrict blocked
        m_res_cmd = cs.RestrictServiceAccountMappingCommand(
            reference=ref('Caller', 'cmd-map-res-1'),
            request='req-map-res-1',
            scope=self.scope,
            authority=self.map_auth,
            lineage=self.lineage,
            mapping_identity='map-1',
            expected_previous=m_rcpt.entity.reference,
            reason='rotated-out',
            issued_at=40,
        )
        mres_auth, mres_frame = self._auth(reopened_map, m_res_cmd, 'b01-service-account-mapping-restrict', 40)
        mres_rcpt = reopened_map.restrict_mapping(
            selected=m_res_cmd, observed=m_res_cmd, authorization=mres_auth, auth_frame=mres_frame,
            lineage_ref=self.lineage.principal, now=40, verify=self.verify,
        )
        self.assertEqual(mres_rcpt.entity.state, 'restricted')

        res_read_frame = self._frame(
            mres_rcpt.entity.reference, 'service-account-mapping-current-mapping', self.map_auth,
            policy_ref=self.map_auth, execution=mres_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='b01-service-account-mapping-current-read', now=45,
        )
        with self.assertRaisesRegex(ValueError, 'service-account-mapping-restricted'):
            reopened_map.read_current(
                target_kind='mapping', expected=mres_rcpt.entity.reference, frame=res_read_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=45, verify=self.verify,
            )

    def test_negative_boundaries_selectors_cross_lineage_and_corruption(self):
        # 1. Forbid non-veronica_service_actor branch (e.g., tenant/principal)
        for bad_branch in ('tenant', 'principal', 'client_application'):
            cmd = cs.StageLineageCommissioningCommand(
                reference=ref('Caller', f'cmd-bad-branch-{bad_branch}'),
                request=f'req-bad-branch-{bad_branch}',
                scope=self.scope,
                authority=self.lin_auth,
                lineage=self.lineage,
                claim_identity=f'claim-bad-{bad_branch}',
                mandate_identity='mandate-1',
                installation_ref=self.install_ref,
                state_allocation_ref=self.alloc_ref,
                actor_branch=bad_branch,
                initial_actor_ref=self.initial_actor,
                auth_source_ref=self.auth_source,
                lineage_seed_digest=SEED_A,
                bp03_seed_digest=SEED_B,
                valid_from=10,
                expires_at=500,
                issued_at=20,
            )
            auth, frame = self._auth(self.lin_store, cmd, 'b01-lineage-commissioning-stage', 20)
            with self.assertRaisesRegex(ValueError, 'lineage-commissioning-command-scope'):
                self.lin_store.stage(
                    selected=cmd, observed=cmd, authorization=auth, auth_frame=frame,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # 2. Forbid business OAD / CredentialGrant actions in BP03 commissioning seed
        bad_bp03 = cs.StageBp03SeedCommand(
            reference=ref('Caller', 'cmd-bad-bp03-oad'),
            request='req-bad-bp03-oad',
            scope=self.scope,
            authority=self.bp03_auth,
            lineage=self.lineage,
            claim_identity='claim-bad-bp03',
            mandate_identity='mandate-1',
            installation_ref=self.install_ref,
            state_allocation_ref=self.alloc_ref,
            initial_policy_ref=self.initial_policy,
            allowed_actions=('issue-business-oad',),
            lineage_seed_digest=SEED_A,
            bp03_seed_digest=SEED_B,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        b_auth, b_frame = self._auth(self.bp03_store, bad_bp03, 'bp03-commissioning-seed-stage', 20)
        with self.assertRaisesRegex(ValueError, 'bp03-commissioning-seed-command-scope'):
            self.bp03_store.stage(
                selected=bad_bp03, observed=bad_bp03, authorization=b_auth, auth_frame=b_frame,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # 3. Forbid wildcards, latest/current, edge whitespace, and non-distinct tuple in mapping
        bad_map_overrides = [
            dict(external_subject='*'),
            dict(external_subject='latest'),
            dict(external_audience='current'),
            dict(external_issuer=' https://idp.example.invalid'),
            dict(client_application_ref=ref(cs.LINEAGE_OWNER, 'ba-dup')),
        ]
        for idx, overrides in enumerate(bad_map_overrides):
            base = dict(
                reference=ref('Caller', f'cmd-bad-map-{idx}'),
                request=f'req-bad-map-{idx}',
                scope=self.scope,
                authority=self.map_auth,
                lineage=self.lineage,
                mapping_identity=f'bad-map-{idx}',
                business_application_ref=ref(cs.LINEAGE_OWNER, 'ba-dup'),
                client_application_ref=ref(cs.LINEAGE_OWNER, 'ca-ok'),
                service_principal_ref=ref(cs.LINEAGE_OWNER, 'sp-ok'),
                external_issuer='https://idp.example.invalid',
                external_subject='svc-1',
                external_client_id='cli-1',
                external_audience='aud-1',
                source_digest=SRC_DIGEST,
                valid_from=10,
                expires_at=500,
                issued_at=20,
            )
            base.update(overrides)
            cmd = cs.RecordServiceAccountMappingCommand(**base)
            auth, frame = self._auth(self.map_store, cmd, 'b01-service-account-mapping-record', 20)
            with self.assertRaisesRegex(ValueError, 'service-account-mapping-command-scope'):
                self.map_store.record_mapping(
                    selected=cmd, observed=cmd, authorization=auth, auth_frame=frame,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # 4. Cross-lineage rejected
        ok_map = cs.RecordServiceAccountMappingCommand(
            reference=ref('Caller', 'cmd-map-lin'),
            request='req-map-lin',
            scope=self.scope,
            authority=self.map_auth,
            lineage=self.lineage,
            mapping_identity='map-lin-1',
            business_application_ref=ref(cs.LINEAGE_OWNER, 'ba-lin'),
            client_application_ref=ref(cs.LINEAGE_OWNER, 'ca-lin'),
            service_principal_ref=ref(cs.LINEAGE_OWNER, 'sp-lin'),
            external_issuer='https://idp.example.invalid',
            external_subject='svc-lin',
            external_client_id='cli-lin',
            external_audience='aud-lin',
            source_digest=SRC_DIGEST,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        o_auth, o_frame = self._auth(
            self.map_store, ok_map, 'b01-service-account-mapping-record', 20, lineage=self.other_lineage
        )
        with self.assertRaisesRegex(ValueError, 'service-account-mapping-command-selection'):
            self.map_store.record_mapping(
                selected=ok_map, observed=ok_map, authorization=o_auth, auth_frame=o_frame,
                lineage_ref=self.other_lineage.principal, now=20, verify=self.verify,
            )

        # 5. Corrupt JSON payload & rogue extra table rejected on reopen
        good_auth, good_frame = self._auth(self.map_store, ok_map, 'b01-service-account-mapping-record', 20)
        self.map_store.record_mapping(
            selected=ok_map, observed=ok_map, authorization=good_auth, auth_frame=good_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        conn = sqlite3.connect(self.root / 'sa_mapping.sqlite')
        try:
            conn.execute('UPDATE events SET content = ? WHERE sequence = 1', (b'{not-valid-json',))
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'service-account-mapping-record-content'):
            cs.ServiceAccountMappingStore(
                self.root / 'sa_mapping.sqlite',
                scope=self.scope, authority=self.map_auth, lineage=self.lineage, create=False,
            )

        conn2 = sqlite3.connect(self.root / 'lineage_comm.sqlite')
        try:
            conn2.execute('CREATE TABLE rogue (id INTEGER)')
            conn2.commit()
        finally:
            conn2.close()
        with self.assertRaisesRegex(ValueError, 'lineage-commissioning-store-tables'):
            cs.LineageCommissioningStore(
                self.root / 'lineage_comm.sqlite',
                scope=self.scope, authority=self.lin_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
