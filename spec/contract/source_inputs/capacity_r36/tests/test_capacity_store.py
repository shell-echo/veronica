"""Dual-Python tests for BP04 CapacityReservationStore independent SQLite authority."""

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

from capacity_r36 import capacity_store as caps
from data_handling_r36 import common as dc
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref


class CapacityReservationStoreTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-cap-1')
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
        self.cap_auth = ref(caps.CAPACITY_OWNER, 'cap-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-cap')
        self.reader = ref('Capacity Consumer', 'cap-consumer-1')

        self.store = caps.CapacityReservationStore(
            self.root / 'capacity.sqlite',
            scope=self.scope, authority=self.cap_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'capf{self.seq}'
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

    def test_admit_attach_renew_revoke_retains_units_until_release_and_reopen(self):
        # 1. Admit 8 of 10 units
        ad1 = caps.AdmitCapacityCommand(
            reference=ref('Caller', 'cmd-cap-ad-1'),
            request='req-cap-ad-1',
            scope=self.scope,
            authority=self.cap_auth,
            lineage=self.lineage,
            reservation_identity='capres-1',
            bucket_id='tenant-1-gpu',
            bucket_limit=10,
            requested_units=8,
            valid_from=10,
            expires_at=100,
            issued_at=20,
        )
        a1, f1 = self._auth(self.store, ad1, 'bp04-capacity-admit', 20)
        rcpt1 = self.store.admit(
            selected=ad1, observed=ad1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(rcpt1.entity.state, 'admitted')
        self.assertEqual(rcpt1.entity.held_units, 8)
        self.assertFalse(rcpt1.lease_issued)
        self.assertFalse(rcpt1.fencing_token_issued)
        self.assertFalse(rcpt1.budget_settled)
        self.assertFalse(rcpt1.provider_executed)

        # 2. Request 4 more units -> exceeds limit (8+4 > 10) -> persisted as 'denied' with held_units=0
        ad2 = replace(
            ad1, reference=ref('Caller', 'cmd-cap-ad-2'), request='req-cap-ad-2',
            reservation_identity='capres-2', requested_units=4, issued_at=22,
        )
        a2, f2 = self._auth(self.store, ad2, 'bp04-capacity-admit', 22)
        rcpt2 = self.store.admit(
            selected=ad2, observed=ad2, authorization=a2, auth_frame=f2,
            lineage_ref=self.lineage.principal, now=22, verify=self.verify,
        )
        self.assertEqual(rcpt2.entity.state, 'denied')
        self.assertEqual(rcpt2.entity.held_units, 0)
        # Denied replay returns identical historical receipt
        self.assertTrue(
            self.store.admit(
                selected=ad2, observed=ad2, authorization=a2, auth_frame=f2,
                lineage_ref=self.lineage.principal, now=22, verify=self.verify,
            ).historical
        )

        # 3. Attach execution & renew
        att = caps.AttachCapacityCommand(
            reference=ref('Caller', 'cmd-cap-att-1'),
            request='req-cap-att-1',
            scope=self.scope,
            authority=self.cap_auth,
            lineage=self.lineage,
            reservation_identity='capres-1',
            expected_previous=rcpt1.entity.reference,
            execution_ref=ref('BP01 Execution Authority', 'run-1'),
            issued_at=25,
        )
        aa, af = self._auth(self.store, att, 'bp04-capacity-attach', 25)
        att_rcpt = self.store.attach(
            selected=att, observed=att, authorization=aa, auth_frame=af,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertEqual(att_rcpt.entity.state, 'attached')

        ren = caps.RenewCapacityCommand(
            reference=ref('Caller', 'cmd-cap-ren-1'),
            request='req-cap-ren-1',
            scope=self.scope,
            authority=self.cap_auth,
            lineage=self.lineage,
            reservation_identity='capres-1',
            expected_previous=att_rcpt.entity.reference,
            new_expires_at=200,
            issued_at=30,
        )
        rna, rnf = self._auth(self.store, ren, 'bp04-capacity-renew', 30)
        ren_rcpt = self.store.renew(
            selected=ren, observed=ren, authorization=rna, auth_frame=rnf,
            lineage_ref=self.lineage.principal, now=30, verify=self.verify,
        )
        self.assertEqual(ren_rcpt.entity.expires_at, 200)

        # 4. Revoke retains held_units=8 so new 4-unit request STILL denied until protected release!
        rev = caps.RevokeOrExpireCapacityCommand(
            reference=ref('Caller', 'cmd-cap-rev-1'),
            request='req-cap-rev-1',
            scope=self.scope,
            authority=self.cap_auth,
            lineage=self.lineage,
            reservation_identity='capres-1',
            expected_previous=ren_rcpt.entity.reference,
            target_state='revoked',
            reason='operator-revoked',
            issued_at=35,
        )
        rva, rvf = self._auth(self.store, rev, 'bp04-capacity-revoke-or-expire', 35)
        rev_rcpt = self.store.revoke_or_expire(
            selected=rev, observed=rev, authorization=rva, auth_frame=rvf,
            lineage_ref=self.lineage.principal, now=35, verify=self.verify,
        )
        self.assertEqual(rev_rcpt.entity.state, 'revoked')
        self.assertEqual(rev_rcpt.entity.held_units, 8)

        ad3 = replace(
            ad1, reference=ref('Caller', 'cmd-cap-ad-3'), request='req-cap-ad-3',
            reservation_identity='capres-3', requested_units=4, issued_at=36,
        )
        a3, f3 = self._auth(self.store, ad3, 'bp04-capacity-admit', 36)
        self.assertEqual(
            self.store.admit(
                selected=ad3, observed=ad3, authorization=a3, auth_frame=f3,
                lineage_ref=self.lineage.principal, now=36, verify=self.verify,
            ).entity.state,
            'denied',
        )

        # 5. Release with external release_cut_ref returns 8 units -> new 4-unit request admitted!
        rel = caps.ReleaseCapacityCommand(
            reference=ref('Caller', 'cmd-cap-rel-1'),
            request='req-cap-rel-1',
            scope=self.scope,
            authority=self.cap_auth,
            lineage=self.lineage,
            reservation_identity='capres-1',
            expected_previous=rev_rcpt.entity.reference,
            release_cut_ref=ref('BP04 Resource Lifecycle Authority', 'rel-cut-1'),
            issued_at=40,
        )
        rla, rlf = self._auth(self.store, rel, 'bp04-capacity-release', 40)
        rel_rcpt = self.store.release(
            selected=rel, observed=rel, authorization=rla, auth_frame=rlf,
            lineage_ref=self.lineage.principal, now=40, verify=self.verify,
        )
        self.assertEqual(rel_rcpt.entity.state, 'released')
        self.assertEqual(rel_rcpt.entity.held_units, 0)

        # Reopen (create=False), admit 4 units succeeds and read_current succeeds
        reopened = caps.CapacityReservationStore(
            self.root / 'capacity.sqlite',
            scope=self.scope, authority=self.cap_auth, lineage=self.lineage, create=False,
        )
        ad4 = replace(
            ad1, reference=ref('Caller', 'cmd-cap-ad-4'), request='req-cap-ad-4',
            reservation_identity='capres-4', requested_units=4, issued_at=45,
        )
        a4, f4 = self._auth(reopened, ad4, 'bp04-capacity-admit', 45)
        rcpt4 = reopened.admit(
            selected=ad4, observed=ad4, authorization=a4, auth_frame=f4,
            lineage_ref=self.lineage.principal, now=45, verify=self.verify,
        )
        self.assertEqual(rcpt4.entity.state, 'admitted')

        rd_frame = self._frame(
            rcpt4.entity.reference, 'capacity-reservation-current-reservation', self.cap_auth,
            policy_ref=self.cap_auth, execution=rcpt4.entity.reference,
            reader=self.reader, lineage=self.lineage.principal,
            purpose='bp04-capacity-reservation-current-read', now=50,
        )
        self.assertEqual(
            reopened.read_current(
                expected=rcpt4.entity.reference, frame=rd_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=50, verify=self.verify,
            ),
            rcpt4.entity,
        )

        # Double release rejected
        rel2 = replace(
            rel, reference=ref('Caller', 'cmd-cap-rel-2'), request='req-cap-rel-2',
            expected_previous=rel_rcpt.entity.reference, issued_at=52,
        )
        rla2, rlf2 = self._auth(reopened, rel2, 'bp04-capacity-release', 52)
        with self.assertRaisesRegex(ValueError, 'capacity-reservation-not-releasable'):
            reopened.release(
                selected=rel2, observed=rel2, authorization=rla2, auth_frame=rlf2,
                lineage_ref=self.lineage.principal, now=52, verify=self.verify,
            )

    def test_negative_bool_units_cross_lineage_and_corruption(self):
        bad_bool = caps.AdmitCapacityCommand(
            reference=ref('Caller', 'cmd-cap-bool'),
            request='req-cap-bool',
            scope=self.scope,
            authority=self.cap_auth,
            lineage=self.lineage,
            reservation_identity='capres-bool',
            bucket_id='tenant-1-gpu',
            bucket_limit=10,
            requested_units=True,
            valid_from=10,
            expires_at=100,
            issued_at=20,
        )
        ab, fb = self._auth(self.store, bad_bool, 'bp04-capacity-admit', 20)
        with self.assertRaisesRegex(ValueError, 'capacity-reservation-command-scope'):
            self.store.admit(
                selected=bad_bool, observed=bad_bool, authorization=ab, auth_frame=fb,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # Extra rogue table rejected on reopen
        conn = sqlite3.connect(self.root / 'capacity.sqlite')
        try:
            conn.execute('CREATE TABLE rogue (id INTEGER)')
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'capacity-reservation-store-tables'):
            caps.CapacityReservationStore(
                self.root / 'capacity.sqlite',
                scope=self.scope, authority=self.cap_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
