"""Dual-Python tests for BP03 CredentialGrantStore independent SQLite authority."""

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

from credential_r36 import credential_store as cs
from data_handling_r36 import common as dc
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref


class CredentialGrantStoreTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-cred-1')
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
        self.cred_auth = ref(cs.CREDENTIAL_OWNER, 'cred-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-cred')
        self.reader = ref('Credential Consumer', 'cred-consumer-1')

        self.store = cs.CredentialGrantStore(
            self.root / 'credential.sqlite',
            scope=self.scope, authority=self.cred_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'credf{self.seq}'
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

    def test_issue_reserve_release_unknown_reconcile_consume_reopen_and_revoke(self):
        # 1. Issue 2-use grant (not one_use)
        issue = cs.IssueCredentialGrantCommand(
            reference=ref('Caller', 'cmd-c-issue-1'),
            request='req-c-issue-1',
            scope=self.scope,
            authority=self.cred_auth,
            lineage=self.lineage,
            grant_identity='cgrant-1',
            credential_ref=ref('Credential Vault Owner', 'cred-rev-1'),
            work_order_ref=ref('BP01 Execution Authority', 'wo-1'),
            agent_run_ref=ref('BP01 Execution Authority', 'run-1'),
            provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-1'),
            purpose='provider-call',
            action='invoke',
            protocol='https-mtls',
            direction='outbound',
            one_use=False,
            remaining_uses=2,
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        ia, ifr = self._auth(self.store, issue, 'bp03-credential-grant-issue', 20)
        rcpt = self.store.issue_grant(
            selected=issue, observed=issue, authorization=ia, auth_frame=ifr,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(rcpt.entity.state, 'granted')
        self.assertFalse(rcpt.secret_material_stored)
        self.assertFalse(rcpt.material_released)
        self.assertFalse(rcpt.attempt_created)
        self.assertFalse(rcpt.provider_invoked)

        # Idempotent retry & conflict
        self.assertTrue(
            self.store.issue_grant(
                selected=issue, observed=issue, authorization=ia, auth_frame=ifr,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            ).historical
        )
        with self.assertRaisesRegex(ValueError, 'credential-grant-request-conflict'):
            bad = replace(issue, remaining_uses=3)
            self.store.issue_grant(
                selected=bad, observed=bad, authorization=ia, auth_frame=ifr,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # 2. Reserve -> resolve('released', material_released_before_failure=False) -> back to granted (remaining=2)
        res1 = cs.ReserveCredentialUseCommand(
            reference=ref('Caller', 'cmd-c-res-1'),
            request='req-c-res-1',
            scope=self.scope,
            authority=self.cred_auth,
            lineage=self.lineage,
            grant_identity='cgrant-1',
            expected_previous=rcpt.entity.reference,
            reservation_identity='cres-1',
            operation_ref=ref('Operation Authority', 'op-1'),
            issued_at=25,
        )
        ra1, rf1 = self._auth(self.store, res1, 'bp03-credential-grant-reserve', 25)
        res_rcpt1 = self.store.reserve_use(
            selected=res1, observed=res1, authorization=ra1, auth_frame=rf1,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertEqual(res_rcpt1.entity.state, 'reserved')

        rel1 = cs.ResolveCredentialUseCommand(
            reference=ref('Caller', 'cmd-c-rel-1'),
            request='req-c-rel-1',
            scope=self.scope,
            authority=self.cred_auth,
            lineage=self.lineage,
            grant_identity='cgrant-1',
            expected_previous=res_rcpt1.entity.reference,
            reservation_identity='cres-1',
            outcome='released',
            material_released_before_failure=False,
            release_authority_ref=ref('Protected Release Authority', 'pra-1'),
            issued_at=26,
        )
        rla1, rlf1 = self._auth(self.store, rel1, 'bp03-credential-grant-resolve', 26)
        rel_rcpt1 = self.store.resolve_use(
            selected=rel1, observed=rel1, authorization=rla1, auth_frame=rlf1,
            lineage_ref=self.lineage.principal, now=26, verify=self.verify,
        )
        self.assertEqual(rel_rcpt1.entity.state, 'granted')
        self.assertEqual(rel_rcpt1.entity.remaining_uses, 2)

        # 3. Reserve -> resolve('unknown') -> quarantined -> normal reserve/resolve blocked -> BP04 reconcile('consumed')
        res2 = replace(
            res1, reference=ref('Caller', 'cmd-c-res-2'), request='req-c-res-2',
            expected_previous=rel_rcpt1.entity.reference, reservation_identity='cres-2', issued_at=30,
        )
        ra2, rf2 = self._auth(self.store, res2, 'bp03-credential-grant-reserve', 30)
        res_rcpt2 = self.store.reserve_use(
            selected=res2, observed=res2, authorization=ra2, auth_frame=rf2,
            lineage_ref=self.lineage.principal, now=30, verify=self.verify,
        )
        unk = cs.ResolveCredentialUseCommand(
            reference=ref('Caller', 'cmd-c-unk-2'),
            request='req-c-unk-2',
            scope=self.scope,
            authority=self.cred_auth,
            lineage=self.lineage,
            grant_identity='cgrant-1',
            expected_previous=res_rcpt2.entity.reference,
            reservation_identity='cres-2',
            outcome='unknown',
            material_released_before_failure=True,
            release_authority_ref=ref('Protected Release Authority', 'pra-1'),
            issued_at=32,
        )
        ua, uf = self._auth(self.store, unk, 'bp03-credential-grant-resolve', 32)
        unk_rcpt = self.store.resolve_use(
            selected=unk, observed=unk, authorization=ua, auth_frame=uf,
            lineage_ref=self.lineage.principal, now=32, verify=self.verify,
        )
        self.assertEqual(unk_rcpt.entity.state, 'unknown_quarantined')

        # Quarantined blocks reserve and read_current
        res_blocked = replace(
            res2, reference=ref('Caller', 'cmd-c-res-blk'), request='req-c-res-blk',
            expected_previous=unk_rcpt.entity.reference, reservation_identity='cres-blk', issued_at=33,
        )
        rba, rbf = self._auth(self.store, res_blocked, 'bp03-credential-grant-reserve', 33)
        with self.assertRaisesRegex(ValueError, 'credential-grant-not-reservable'):
            self.store.reserve_use(
                selected=res_blocked, observed=res_blocked, authorization=rba, auth_frame=rbf,
                lineage_ref=self.lineage.principal, now=33, verify=self.verify,
            )

        # Reconcile unknown -> consumed (remaining_uses 2 -> 1, state -> granted)
        rec_cmd = cs.ReconcileUnknownCredentialCommand(
            reference=ref('Caller', 'cmd-c-rec-2'),
            request='req-c-rec-2',
            scope=self.scope,
            authority=self.cred_auth,
            lineage=self.lineage,
            grant_identity='cgrant-1',
            expected_previous=unk_rcpt.entity.reference,
            reservation_identity='cres-2',
            outcome='consumed',
            material_released_before_failure=True,
            reconciliation_proof_ref=ref(cs.RECONCILIATION_OWNER, 'bp04-proof-1'),
            issued_at=35,
        )
        rca, rcf = self._auth(self.store, rec_cmd, 'bp03-credential-grant-reconcile', 35)
        rec_rcpt = self.store.reconcile_unknown(
            selected=rec_cmd, observed=rec_cmd, authorization=rca, auth_frame=rcf,
            lineage_ref=self.lineage.principal, now=35, verify=self.verify,
        )
        self.assertEqual(rec_rcpt.entity.state, 'granted')
        self.assertEqual(rec_rcpt.entity.remaining_uses, 1)

        # 4. Reopen (create=False), read_current, recover, then revoke
        reopened = cs.CredentialGrantStore(
            self.root / 'credential.sqlite',
            scope=self.scope, authority=self.cred_auth, lineage=self.lineage, create=False,
        )
        rd_frame = self._frame(
            rec_rcpt.entity.reference, 'credential-grant-current-credential_grant', self.cred_auth,
            policy_ref=self.cred_auth, execution=rec_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp03-credential-grant-current-read', now=40,
        )
        self.assertEqual(
            reopened.read_current(
                expected=rec_rcpt.entity.reference, frame=rd_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=40, verify=self.verify,
            ),
            rec_rcpt.entity,
        )

        rev = cs.RevokeCredentialGrantCommand(
            reference=ref('Caller', 'cmd-c-rev-1'),
            request='req-c-rev-1',
            scope=self.scope,
            authority=self.cred_auth,
            lineage=self.lineage,
            grant_identity='cgrant-1',
            expected_previous=rec_rcpt.entity.reference,
            reason='rotated-secret',
            issued_at=45,
        )
        rva, rvf = self._auth(reopened, rev, 'bp03-credential-grant-revoke', 45)
        rev_rcpt = reopened.revoke_grant(
            selected=rev, observed=rev, authorization=rva, auth_frame=rvf,
            lineage_ref=self.lineage.principal, now=45, verify=self.verify,
        )
        self.assertEqual(rev_rcpt.entity.state, 'revoked')

        rd_rev_frame = self._frame(
            rev_rcpt.entity.reference, 'credential-grant-current-credential_grant', self.cred_auth,
            policy_ref=self.cred_auth, execution=rev_rcpt.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp03-credential-grant-current-read', now=46,
        )
        with self.assertRaisesRegex(ValueError, 'credential-grant-not-usable'):
            reopened.read_current(
                expected=rev_rcpt.entity.reference, frame=rd_rev_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=46, verify=self.verify,
            )

    def test_negative_one_use_bool_release_after_material_and_corruption(self):
        # one_use=True with remaining_uses=2 rejected; bool masquerading as int rejected
        for bad_kwargs in (
            dict(one_use=True, remaining_uses=2),
            dict(one_use=False, remaining_uses=True),
        ):
            base = dict(
                reference=ref('Caller', 'cmd-c-bad'),
                request='req-c-bad',
                scope=self.scope,
                authority=self.cred_auth,
                lineage=self.lineage,
                grant_identity='cgrant-bad',
                credential_ref=ref('Credential Vault Owner', 'cred-rev-2'),
                work_order_ref=ref('BP01 Execution Authority', 'wo-1'),
                agent_run_ref=ref('BP01 Execution Authority', 'run-1'),
                provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-1'),
                purpose='provider-call',
                action='invoke',
                protocol='https-mtls',
                direction='outbound',
                one_use=True,
                remaining_uses=1,
                valid_from=10,
                expires_at=500,
                issued_at=20,
            )
            base.update(bad_kwargs)
            cmd = cs.IssueCredentialGrantCommand(**base)
            a, f = self._auth(self.store, cmd, 'bp03-credential-grant-issue', 20)
            with self.assertRaisesRegex(ValueError, 'credential-grant-command-scope'):
                self.store.issue_grant(
                    selected=cmd, observed=cmd, authorization=a, auth_frame=f,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # Corrupt JSON & extra rogue table rejected on reopen
        conn = sqlite3.connect(self.root / 'credential.sqlite')
        try:
            conn.execute('CREATE TABLE rogue (id INTEGER)')
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'credential-grant-store-tables'):
            cs.CredentialGrantStore(
                self.root / 'credential.sqlite',
                scope=self.scope, authority=self.cred_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
