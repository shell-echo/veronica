"""Dual-Python tests for r36 B13 four independent data governance SQLite stores."""

from __future__ import annotations

from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
import tempfile
import unittest

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref
from observation_r36 import projector as obs

from data_handling_r36 import common as dc
from data_handling_r36 import handling_store as hs
from data_handling_r36 import lifecycle_export_store as le


class B13DataGovernanceStoresTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b13-1')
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
        self.handling_auth = ref(dc.HANDLING_OWNER, 'handling-auth-1')
        self.privacy_auth = ref(dc.PRIVACY_OWNER, 'privacy-auth-1')
        self.lifecycle_auth = ref(dc.LIFECYCLE_OWNER, 'lifecycle-auth-1')
        self.export_auth = ref(dc.EXPORT_OWNER, 'export-auth-1')
        self.consent_auth = ref(dc.CONSENT_OWNER, 'consent-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.subject_ref = ref('BP02 Artifact Authority', 'artifact-rev-1')
        self.destination_ref = ref('External Export Sink', 'sink-eu-1')
        self.reader = ref('Consumer Service', 'consumer-1')

        self.handling_store = hs.DataHandlingStore(
            self.root / 'handling.sqlite',
            scope=self.scope, authority=self.handling_auth, lineage=self.lineage, create=True,
        )
        self.privacy_store = hs.PrivacyAccessStore(
            self.root / 'privacy.sqlite',
            scope=self.scope, authority=self.privacy_auth, lineage=self.lineage, create=True,
        )
        self.lifecycle_store = le.DataLifecycleStore(
            self.root / 'lifecycle.sqlite',
            scope=self.scope, authority=self.lifecycle_auth, lineage=self.lineage, create=True,
        )
        self.export_store = le.ExportGovernanceStore(
            self.root / 'export.sqlite',
            scope=self.scope, authority=self.export_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _make_frame(
        self,
        artifact: Ref,
        artifact_class: str,
        issuer: Ref,
        *,
        policy_ref: Ref,
        subject: Ref,
        execution: Ref,
        reader: Ref,
        lineage: Ref,
        purpose: str,
        now: int,
    ):
        self.seq += 1
        uid = f'b13f{self.seq}'
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(policy_ref, subject, execution, purpose)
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

    def _auth_and_frame(self, store_key, fmt, artifact_class, authority_ref, cmd, purpose, now):
        auth = dc.seal_record(dc.ActionAuthorization(
            ref(dc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
            self.bp03_issuer,
            cmd.reference,
            self.lineage,
            now,
            now + 50,
            'allowed',
        ), fmt)
        frame = self._make_frame(
            auth.reference, artifact_class, self.bp03_issuer,
            policy_ref=authority_ref, subject=self.scope, execution=cmd.reference,
            reader=authority_ref, lineage=self.lineage.principal, purpose=purpose, now=now,
        )
        return auth, frame

    def test_data_handling_issue_read_revoke_expiry_idempotency_and_restricted_redaction(self):
        # Restricted + permitted with empty redaction_fields rejected
        bad_cmd = dc.seal_record(hs.IssueHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-h-bad'), self.scope, self.handling_auth, self.lineage,
            'dh-bad', self.subject_ref, 'restricted', ('export',), (), 'permitted', 10, 100, 'req-h-bad', 10,
        ), hs.HANDLING_FORMAT)
        bad_auth, bad_frame = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, bad_cmd, hs.HANDLING_ISSUE_PURPOSE, 10,
        )
        with self.assertRaisesRegex(ValueError, 'handling-command-scope'):
            self.handling_store.issue_decision(
                selected=bad_cmd, observed=bad_cmd, authorization=bad_auth, auth_frame=bad_frame,
                lineage_ref=self.lineage.principal, now=10, verify=self.verify,
            )

        # Valid restricted handling decision
        cmd1 = dc.seal_record(hs.IssueHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-h-1'), self.scope, self.handling_auth, self.lineage,
            'dh-1', self.subject_ref, 'restricted', ('export', 'observe'), ('pii_email', 'reason'),
            'permitted', 10, 100, 'req-h-1', 10,
        ), hs.HANDLING_FORMAT)
        a1, f1 = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, cmd1, hs.HANDLING_ISSUE_PURPOSE, 10,
        )
        r1 = self.handling_store.issue_decision(
            selected=cmd1, observed=cmd1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        self.assertFalse(r1.historical)
        self.assertFalse(r1.read_policy_issued)
        self.assertFalse(r1.oad_disposition_issued)
        self.assertEqual(r1.decision.outcome, 'permitted')

        # Idempotent replay
        r1_replay = self.handling_store.issue_decision(
            selected=cmd1, observed=cmd1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        self.assertTrue(r1_replay.historical)
        self.assertEqual(r1_replay.reference, r1.reference)

        # Request conflict rejected
        conflict_cmd = dc.seal_record(replace(
            cmd1, reference=ref(dc.HANDLING_OWNER, 'cmd-h-conflict'), decision_identity='dh-conflict',
        ), hs.HANDLING_FORMAT)
        ac, fc = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, conflict_cmd, hs.HANDLING_ISSUE_PURPOSE, 10,
        )
        with self.assertRaisesRegex(ValueError, 'handling-request-conflict'):
            self.handling_store.issue_decision(
                selected=conflict_cmd, observed=conflict_cmd, authorization=ac, auth_frame=fc,
                lineage_ref=self.lineage.principal, now=10, verify=self.verify,
            )

        # Protected current read succeeds inside window
        read_frame = self._make_frame(
            r1.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.handling_auth, subject=self.scope, execution=r1.decision.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=hs.HANDLING_READ_PURPOSE, now=20,
        )
        cur = self.handling_store.read_current(
            expected=r1.decision.reference, frame=read_frame, reader=self.reader,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(cur, r1.decision)

        # Expired read rejected
        exp_frame = self._make_frame(
            r1.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.handling_auth, subject=self.scope, execution=r1.decision.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=hs.HANDLING_READ_PURPOSE, now=100,
        )
        with self.assertRaisesRegex(ValueError, 'handling-read-window-inactive'):
            self.handling_store.read_current(
                expected=r1.decision.reference, frame=exp_frame, reader=self.reader,
                lineage_ref=self.lineage.principal, now=100, verify=self.verify,
            )

        # Revoke decision -> current read blocked, history recover still works
        rev_cmd = dc.seal_record(hs.RevokeHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-h-rev'), self.scope, self.handling_auth, self.lineage,
            'dh-1', 'policy-change', 'req-h-rev', r1.decision.reference, 25,
        ), hs.HANDLING_FORMAT)
        ar, fr = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, rev_cmd, hs.HANDLING_REVOKE_PURPOSE, 25,
        )
        r_rev = self.handling_store.revoke_decision(
            selected=rev_cmd, observed=rev_cmd, authorization=ar, auth_frame=fr,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertTrue(r_rev.decision.revoked)

        rev_read_frame = self._make_frame(
            r_rev.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.handling_auth, subject=self.scope, execution=r_rev.decision.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=hs.HANDLING_READ_PURPOSE, now=26,
        )
        with self.assertRaisesRegex(ValueError, 'handling-read-revoked'):
            self.handling_store.read_current(
                expected=r_rev.decision.reference, frame=rev_read_frame, reader=self.reader,
                lineage_ref=self.lineage.principal, now=26, verify=self.verify,
            )

        rec_frame = self._make_frame(
            r1.reference,
            'data-handling-history-receipt', self.handling_auth,
            policy_ref=self.handling_auth, subject=self.scope, execution=cmd1.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=hs.HANDLING_RECOVER_PURPOSE, now=26,
        )
        recovered = self.handling_store.recover(
            command=cmd1, expected=r1.reference, frame=rec_frame, reader=self.reader,
            lineage_ref=self.lineage.principal, now=26, verify=self.verify,
        )
        self.assertTrue(recovered.historical)
        self.assertEqual(recovered.reference, r1.reference)

        # Extra table in SQLite fails closed on reopen
        conn = sqlite3.connect(self.root / 'handling.sqlite')
        conn.execute('CREATE TABLE rogue (x INT)')
        conn.commit()
        conn.close()
        with self.assertRaisesRegex(ValueError, 'handling-store-tables'):
            hs.DataHandlingStore(
                self.root / 'handling.sqlite',
                scope=self.scope, authority=self.handling_auth, lineage=self.lineage, create=False,
            )

    def test_privacy_access_consumes_protected_consent_and_handling_and_blocks_widening(self):
        # Issue active DataHandlingDecision
        h_cmd = dc.seal_record(hs.IssueHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-h-p1'), self.scope, self.handling_auth, self.lineage,
            'dh-p1', self.subject_ref, 'confidential', ('export',), ('pii_email',),
            'permitted', 10, 80, 'req-h-p1', 10,
        ), hs.HANDLING_FORMAT)
        ha, hf = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, h_cmd, hs.HANDLING_ISSUE_PURPOSE, 10,
        )
        h_rec = self.handling_store.issue_decision(
            selected=h_cmd, observed=h_cmd, authorization=ha, auth_frame=hf,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )

        # Consent revoked blocks permitted
        revoked_consent = dc.seal_record(dc.ConsentProjection(
            ref(dc.CONSENT_OWNER, 'consent-rev'), self.consent_auth, self.subject_ref,
            self.lineage, 'revoked', (), 10, 90,
        ), hs.PRIVACY_FORMAT)
        p_bad = dc.seal_record(hs.IssuePrivacyDecisionCommand(
            ref(dc.PRIVACY_OWNER, 'cmd-p-bad'), self.scope, self.privacy_auth, self.lineage,
            'pr-bad', self.subject_ref, 'export', revoked_consent.reference, h_rec.decision.reference,
            'permitted', 15, 70, 'req-p-bad', 15,
        ), hs.PRIVACY_FORMAT)
        pa_b, pf_b = self._auth_and_frame(
            'privacy', hs.PRIVACY_FORMAT, 'privacy-access-authorization',
            self.privacy_auth, p_bad, hs.PRIVACY_ISSUE_PURPOSE, 15,
        )
        cf_b = self._make_frame(
            revoked_consent.reference,
            'consent-projection-current', self.consent_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_bad.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=15,
        )
        hf_b = self._make_frame(
            h_rec.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_bad.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'privacy-consent-blocks-permit'):
            self.privacy_store.issue_decision(
                selected=p_bad, observed=p_bad, consent=revoked_consent, consent_frame=cf_b,
                handling=h_rec.decision, handling_authority=self.handling_auth, handling_frame=hf_b,
                authorization=pa_b, auth_frame=pf_b, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
            )

        # Valid consent but widened window rejected
        ok_consent = dc.seal_record(dc.ConsentProjection(
            ref(dc.CONSENT_OWNER, 'consent-ok'), self.consent_auth, self.subject_ref,
            self.lineage, 'granted', ('export',), 12, 75,
        ), hs.PRIVACY_FORMAT)
        p_wide = dc.seal_record(hs.IssuePrivacyDecisionCommand(
            ref(dc.PRIVACY_OWNER, 'cmd-p-wide'), self.scope, self.privacy_auth, self.lineage,
            'pr-wide', self.subject_ref, 'export', ok_consent.reference, h_rec.decision.reference,
            'permitted', 12, 80, 'req-p-wide', 15,
        ), hs.PRIVACY_FORMAT)
        pa_w, pf_w = self._auth_and_frame(
            'privacy', hs.PRIVACY_FORMAT, 'privacy-access-authorization',
            self.privacy_auth, p_wide, hs.PRIVACY_ISSUE_PURPOSE, 15,
        )
        cf_w = self._make_frame(
            ok_consent.reference,
            'consent-projection-current', self.consent_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_wide.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=15,
        )
        hf_w = self._make_frame(
            h_rec.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_wide.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'privacy-window-widened'):
            self.privacy_store.issue_decision(
                selected=p_wide, observed=p_wide, consent=ok_consent, consent_frame=cf_w,
                handling=h_rec.decision, handling_authority=self.handling_auth, handling_frame=hf_w,
                authorization=pa_w, auth_frame=pf_w, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
            )

        # Contracted window succeeds
        p_ok = dc.seal_record(hs.IssuePrivacyDecisionCommand(
            ref(dc.PRIVACY_OWNER, 'cmd-p-ok'), self.scope, self.privacy_auth, self.lineage,
            'pr-ok', self.subject_ref, 'export', ok_consent.reference, h_rec.decision.reference,
            'permitted', 15, 70, 'req-p-ok', 15,
        ), hs.PRIVACY_FORMAT)
        pa_o, pf_o = self._auth_and_frame(
            'privacy', hs.PRIVACY_FORMAT, 'privacy-access-authorization',
            self.privacy_auth, p_ok, hs.PRIVACY_ISSUE_PURPOSE, 15,
        )
        cf_o = self._make_frame(
            ok_consent.reference,
            'consent-projection-current', self.consent_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_ok.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=15,
        )
        hf_o = self._make_frame(
            h_rec.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_ok.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=15,
        )
        p_rec = self.privacy_store.issue_decision(
            selected=p_ok, observed=p_ok, consent=ok_consent, consent_frame=cf_o,
            handling=h_rec.decision, handling_authority=self.handling_auth, handling_frame=hf_o,
            authorization=pa_o, auth_frame=pf_o, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
        )
        self.assertEqual(p_rec.decision.outcome, 'permitted')
        self.assertFalse(p_rec.consent_current_substituted)
        self.assertFalse(p_rec.read_policy_issued)

    def test_data_lifecycle_retention_legal_hold_blocks_deletion_and_requires_sufficient_proof(self):
        c1 = dc.seal_record(le.RegisterRetentionCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-1'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', self.subject_ref, 500, 'req-l-1', 10,
        ), le.LIFECYCLE_FORMAT)
        a1, f1 = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c1, le.LIFECYCLE_REGISTER_PURPOSE, 10,
        )
        r1 = self.lifecycle_store.register_retention(
            selected=c1, observed=c1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )

        # Place legal hold
        c2 = dc.seal_record(le.PlaceLegalHoldCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-2'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', 'hold-litigation-1', 'audit-hold', 'req-l-2', r1.lifecycle.reference, 12,
        ), le.LIFECYCLE_FORMAT)
        a2, f2 = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c2, le.LIFECYCLE_HOLD_PLACE_PURPOSE, 12,
        )
        r2 = self.lifecycle_store.place_legal_hold(
            selected=c2, observed=c2, authorization=a2, auth_frame=f2,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertEqual(r2.lifecycle.legal_holds, ('hold-litigation-1',))

        # Active legal hold blocks deletion request
        c_del_blocked = dc.seal_record(le.RequestDeletionCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-del-blk'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', 'user-erase', 'req-l-del-blk', r2.lifecycle.reference, 13,
        ), le.LIFECYCLE_FORMAT)
        ab, fb = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c_del_blocked, le.LIFECYCLE_DELETE_REQ_PURPOSE, 13,
        )
        with self.assertRaisesRegex(ValueError, 'lifecycle-active-legal-hold'):
            self.lifecycle_store.request_deletion(
                selected=c_del_blocked, observed=c_del_blocked, authorization=ab, auth_frame=fb,
                lineage_ref=self.lineage.principal, now=13, verify=self.verify,
            )

        # Release hold -> request deletion
        c3 = dc.seal_record(le.ReleaseLegalHoldCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-3'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', 'hold-litigation-1', 'hold-closed', 'req-l-3', r2.lifecycle.reference, 14,
        ), le.LIFECYCLE_FORMAT)
        a3, f3 = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c3, le.LIFECYCLE_HOLD_RELEASE_PURPOSE, 14,
        )
        r3 = self.lifecycle_store.release_legal_hold(
            selected=c3, observed=c3, authorization=a3, auth_frame=f3,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        )

        c4 = dc.seal_record(le.RequestDeletionCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-4'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', 'user-erase', 'req-l-4', r3.lifecycle.reference, 15,
        ), le.LIFECYCLE_FORMAT)
        a4, f4 = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c4, le.LIFECYCLE_DELETE_REQ_PURPOSE, 15,
        )
        r4 = self.lifecycle_store.request_deletion(
            selected=c4, observed=c4, authorization=a4, auth_frame=f4,
            lineage_ref=self.lineage.principal, now=15, verify=self.verify,
        )
        self.assertEqual(r4.lifecycle.state, 'deletion_pending')

        # Insufficient proof cannot claim deleted
        c_insuff_bad = dc.seal_record(le.RecordDeletionOutcomeCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-bad-del'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', ref('Storage Verifier', 'del-proof-weak'), False, 'deleted',
            'req-l-bad-del', r4.lifecycle.reference, 16,
        ), le.LIFECYCLE_FORMAT)
        ai, fi = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c_insuff_bad, le.LIFECYCLE_DELETE_OUTCOME_PURPOSE, 16,
        )
        with self.assertRaisesRegex(ValueError, 'lifecycle-command-scope'):
            self.lifecycle_store.record_deletion_outcome(
                selected=c_insuff_bad, observed=c_insuff_bad, authorization=ai, auth_frame=fi,
                lineage_ref=self.lineage.principal, now=16, verify=self.verify,
            )

        # Insufficient proof records explicit unresolved
        c5 = dc.seal_record(le.RecordDeletionOutcomeCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-5'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', ref('Storage Verifier', 'del-proof-weak'), False, 'unresolved',
            'req-l-5', r4.lifecycle.reference, 16,
        ), le.LIFECYCLE_FORMAT)
        a5, f5 = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c5, le.LIFECYCLE_DELETE_OUTCOME_PURPOSE, 16,
        )
        r5 = self.lifecycle_store.record_deletion_outcome(
            selected=c5, observed=c5, authorization=a5, auth_frame=f5,
            lineage_ref=self.lineage.principal, now=16, verify=self.verify,
        )
        self.assertEqual(r5.lifecycle.state, 'unresolved')
        self.assertIsNone(r5.lifecycle.deletion_proof_ref)

        # Independent sufficient proof marks deleted and locks immutability
        c6 = dc.seal_record(le.RecordDeletionOutcomeCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-6'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', ref('Storage Verifier', 'del-proof-strong'), True, 'deleted',
            'req-l-6', r5.lifecycle.reference, 17,
        ), le.LIFECYCLE_FORMAT)
        a6, f6 = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c6, le.LIFECYCLE_DELETE_OUTCOME_PURPOSE, 17,
        )
        r6 = self.lifecycle_store.record_deletion_outcome(
            selected=c6, observed=c6, authorization=a6, auth_frame=f6,
            lineage_ref=self.lineage.principal, now=17, verify=self.verify,
        )
        self.assertEqual(r6.lifecycle.state, 'deleted')
        self.assertFalse(r6.deletion_executed_locally)

        c7 = dc.seal_record(le.PlaceLegalHoldCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-l-7'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-1', 'hold-after-del', 'too-late', 'req-l-7', r6.lifecycle.reference, 18,
        ), le.LIFECYCLE_FORMAT)
        a7, f7 = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, c7, le.LIFECYCLE_HOLD_PLACE_PURPOSE, 18,
        )
        with self.assertRaisesRegex(ValueError, 'lifecycle-deleted-immutable'):
            self.lifecycle_store.place_legal_hold(
                selected=c7, observed=c7, authorization=a7, auth_frame=f7,
                lineage_ref=self.lineage.principal, now=18, verify=self.verify,
            )

    def test_export_governance_four_authority_chain_and_observation_redaction_alignment(self):
        # Stage 1: DataHandlingStore
        h_cmd = dc.seal_record(hs.IssueHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-e-h1'), self.scope, self.handling_auth, self.lineage,
            'dh-e1', self.subject_ref, 'restricted', ('export',), ('grant_ref', 'reason'),
            'permitted', 10, 90, 'req-e-h1', 10,
        ), hs.HANDLING_FORMAT)
        ha, hf = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, h_cmd, hs.HANDLING_ISSUE_PURPOSE, 10,
        )
        h_rec = self.handling_store.issue_decision(
            selected=h_cmd, observed=h_cmd, authorization=ha, auth_frame=hf,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )

        # Stage 2: PrivacyAccessStore
        consent = dc.seal_record(dc.ConsentProjection(
            ref(dc.CONSENT_OWNER, 'consent-e1'), self.consent_auth, self.subject_ref,
            self.lineage, 'granted', ('export',), 10, 85,
        ), hs.PRIVACY_FORMAT)
        p_cmd = dc.seal_record(hs.IssuePrivacyDecisionCommand(
            ref(dc.PRIVACY_OWNER, 'cmd-e-p1'), self.scope, self.privacy_auth, self.lineage,
            'pr-e1', self.subject_ref, 'export', consent.reference, h_rec.decision.reference,
            'permitted', 12, 80, 'req-e-p1', 12,
        ), hs.PRIVACY_FORMAT)
        pa, pf = self._auth_and_frame(
            'privacy', hs.PRIVACY_FORMAT, 'privacy-access-authorization',
            self.privacy_auth, p_cmd, hs.PRIVACY_ISSUE_PURPOSE, 12,
        )
        cf = self._make_frame(
            consent.reference,
            'consent-projection-current', self.consent_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_cmd.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=12,
        )
        hf_p = self._make_frame(
            h_rec.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_cmd.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=12,
        )
        p_rec = self.privacy_store.issue_decision(
            selected=p_cmd, observed=p_cmd, consent=consent, consent_frame=cf,
            handling=h_rec.decision, handling_authority=self.handling_auth, handling_frame=hf_p,
            authorization=pa, auth_frame=pf, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )

        # Stage 3: DataLifecycleStore (active, no legal hold)
        l_cmd = dc.seal_record(le.RegisterRetentionCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-e-l1'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-e1', self.subject_ref, 500, 'req-e-l1', 12,
        ), le.LIFECYCLE_FORMAT)
        la, lf = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, l_cmd, le.LIFECYCLE_REGISTER_PURPOSE, 12,
        )
        l_rec = self.lifecycle_store.register_retention(
            selected=l_cmd, observed=l_cmd, authorization=la, auth_frame=lf,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )

        # Stage 4a: Weakening redaction_fields rejected by ExportGovernanceStore
        e_weak = dc.seal_record(le.IssueExportDecisionCommand(
            ref(dc.EXPORT_OWNER, 'cmd-e-weak'), self.scope, self.export_auth, self.lineage,
            'ex-weak', self.subject_ref, 'export', self.destination_ref,
            h_rec.decision.reference, p_rec.decision.reference, l_rec.lifecycle.reference,
            ('reason',), 'permitted', 15, 75, 'req-e-weak', 15,
        ), le.EXPORT_FORMAT)
        ea_w, ef_w = self._auth_and_frame(
            'export', le.EXPORT_FORMAT, 'export-governance-authorization',
            self.export_auth, e_weak, le.EXPORT_ISSUE_PURPOSE, 15,
        )
        hfe_w = self._make_frame(
            h_rec.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_weak.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        pfe_w = self._make_frame(
            p_rec.decision.reference,
            'privacy-access-decision-current', self.privacy_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_weak.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        lfe_w = self._make_frame(
            l_rec.lifecycle.reference,
            'data-lifecycle-current', self.lifecycle_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_weak.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'export-redaction-weakened'):
            self.export_store.issue_decision(
                selected=e_weak, observed=e_weak,
                handling=h_rec.decision, handling_authority=self.handling_auth, handling_frame=hfe_w,
                privacy=p_rec.decision, privacy_authority=self.privacy_auth, privacy_frame=pfe_w,
                lifecycle=l_rec.lifecycle, lifecycle_authority=self.lifecycle_auth, lifecycle_frame=lfe_w,
                authorization=ea_w, auth_frame=ef_w, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
            )

        # Stage 4b: Valid ExportGovernanceDecision (superset redaction_fields)
        e_ok = dc.seal_record(le.IssueExportDecisionCommand(
            ref(dc.EXPORT_OWNER, 'cmd-e-ok'), self.scope, self.export_auth, self.lineage,
            'ex-1', self.subject_ref, 'export', self.destination_ref,
            h_rec.decision.reference, p_rec.decision.reference, l_rec.lifecycle.reference,
            ('admission_ref', 'grant_ref', 'reason'), 'permitted', 15, 75, 'req-e-ok', 15,
        ), le.EXPORT_FORMAT)
        ea_o, ef_o = self._auth_and_frame(
            'export', le.EXPORT_FORMAT, 'export-governance-authorization',
            self.export_auth, e_ok, le.EXPORT_ISSUE_PURPOSE, 15,
        )
        hfe_o = self._make_frame(
            h_rec.decision.reference,
            'data-handling-decision-current', self.handling_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_ok.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        pfe_o = self._make_frame(
            p_rec.decision.reference,
            'privacy-access-decision-current', self.privacy_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_ok.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        lfe_o = self._make_frame(
            l_rec.lifecycle.reference,
            'data-lifecycle-current', self.lifecycle_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_ok.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        e_rec = self.export_store.issue_decision(
            selected=e_ok, observed=e_ok,
            handling=h_rec.decision, handling_authority=self.handling_auth, handling_frame=hfe_o,
            privacy=p_rec.decision, privacy_authority=self.privacy_auth, privacy_frame=pfe_o,
            lifecycle=l_rec.lifecycle, lifecycle_authority=self.lifecycle_auth, lifecycle_frame=lfe_o,
            authorization=ea_o, auth_frame=ef_o, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
        )
        self.assertEqual(e_rec.decision.outcome, 'permitted')
        self.assertFalse(e_rec.decision.export_completed)
        self.assertFalse(e_rec.export_transmitted_locally)

        # Stage 4c: Completion requires both redaction_verified and proof_sufficient
        e_unres = dc.seal_record(le.RecordExportCompletionCommand(
            ref(dc.EXPORT_OWNER, 'cmd-e-unres'), self.scope, self.export_auth, self.lineage,
            'ex-1', ref('Export Verifier', 'exp-proof-1'), False, True, 'unresolved',
            'req-e-unres', e_rec.decision.reference, 20,
        ), le.EXPORT_FORMAT)
        ea_u, ef_u = self._auth_and_frame(
            'export', le.EXPORT_FORMAT, 'export-governance-authorization',
            self.export_auth, e_unres, le.EXPORT_COMPLETE_PURPOSE, 20,
        )
        r_unres = self.export_store.record_completion(
            selected=e_unres, observed=e_unres, authorization=ea_u, auth_frame=ef_u,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertFalse(r_unres.decision.export_completed)
        self.assertEqual(r_unres.decision.completion_outcome, 'unresolved')

        e_done = dc.seal_record(le.RecordExportCompletionCommand(
            ref(dc.EXPORT_OWNER, 'cmd-e-done'), self.scope, self.export_auth, self.lineage,
            'ex-1', ref('Export Verifier', 'exp-proof-2'), True, True, 'completed',
            'req-e-done', r_unres.decision.reference, 21,
        ), le.EXPORT_FORMAT)
        ea_d, ef_d = self._auth_and_frame(
            'export', le.EXPORT_FORMAT, 'export-governance-authorization',
            self.export_auth, e_done, le.EXPORT_COMPLETE_PURPOSE, 21,
        )
        r_done = self.export_store.record_completion(
            selected=e_done, observed=e_done, authorization=ea_d, auth_frame=ef_d,
            lineage_ref=self.lineage.principal, now=21, verify=self.verify,
        )
        self.assertTrue(r_done.decision.export_completed)
        self.assertEqual(r_done.decision.completion_outcome, 'completed')

        # Alignment with B18 observation_r36 VisibilityPolicy: redacted fields excluded from exposed_fields
        allowed_obs_fields = tuple(
            sorted(obs.ALLOWED_VISIBILITY_FIELDS.difference(r_done.decision.redaction_fields))
        )
        self.assertEqual(allowed_obs_fields, ('authorization_ref',))

    def test_review_regressions_p1_p2_p3_fail_closed(self):
        # Setup real denied handling, active handling, active privacy, and held lifecycle
        h_denied_cmd = dc.seal_record(hs.IssueHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-r-hden'), self.scope, self.handling_auth, self.lineage,
            'dh-r-den', self.subject_ref, 'restricted', (), ('pii_email',),
            'denied', 10, 90, 'req-r-hden', 10,
        ), hs.HANDLING_FORMAT)
        a_hd, f_hd = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, h_denied_cmd, hs.HANDLING_ISSUE_PURPOSE, 10,
        )
        h_denied = self.handling_store.issue_decision(
            selected=h_denied_cmd, observed=h_denied_cmd, authorization=a_hd, auth_frame=f_hd,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).decision

        h_ok_cmd = dc.seal_record(hs.IssueHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-r-hok'), self.scope, self.handling_auth, self.lineage,
            'dh-r-ok', self.subject_ref, 'confidential', ('export',), ('pii_email',),
            'permitted', 10, 90, 'req-r-hok', 10,
        ), hs.HANDLING_FORMAT)
        a_ho, f_ho = self._auth_and_frame(
            'handling', hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, h_ok_cmd, hs.HANDLING_ISSUE_PURPOSE, 10,
        )
        h_ok = self.handling_store.issue_decision(
            selected=h_ok_cmd, observed=h_ok_cmd, authorization=a_ho, auth_frame=f_ho,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).decision

        consent_ok = dc.seal_record(dc.ConsentProjection(
            ref(dc.CONSENT_OWNER, 'consent-r-ok'), self.consent_auth, self.subject_ref,
            self.lineage, 'granted', ('export',), 10, 90,
        ), hs.PRIVACY_FORMAT)

        # P1-1: Forged in-memory DataHandlingDecision keeping original reference rejected by PrivacyAccessStore
        forged_handling = replace(
            h_denied,
            outcome='permitted',
            allowed_purposes=('export',),
            redaction_fields=(),
            valid_from=0,
            expires_at=999,
        )
        p_forge = dc.seal_record(hs.IssuePrivacyDecisionCommand(
            ref(dc.PRIVACY_OWNER, 'cmd-r-pforge'), self.scope, self.privacy_auth, self.lineage,
            'pr-r-forge', self.subject_ref, 'export', consent_ok.reference, h_denied.reference,
            'permitted', 12, 80, 'req-r-pforge', 12,
        ), hs.PRIVACY_FORMAT)
        pa_f, pf_f = self._auth_and_frame(
            'privacy', hs.PRIVACY_FORMAT, 'privacy-access-authorization',
            self.privacy_auth, p_forge, hs.PRIVACY_ISSUE_PURPOSE, 12,
        )
        cf_f = self._make_frame(
            consent_ok.reference, 'consent-projection-current', self.consent_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_forge.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=12,
        )
        hf_f = self._make_frame(
            h_denied.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_forge.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=12,
        )
        with self.assertRaisesRegex(ValueError, 'privacy-handling-input'):
            self.privacy_store.issue_decision(
                selected=p_forge, observed=p_forge, consent=consent_ok, consent_frame=cf_f,
                handling=forged_handling, handling_authority=self.handling_auth, handling_frame=hf_f,
                authorization=pa_f, auth_frame=pf_f, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )

        # Issue valid privacy decision & held lifecycle state
        p_ok_cmd = dc.seal_record(hs.IssuePrivacyDecisionCommand(
            ref(dc.PRIVACY_OWNER, 'cmd-r-pok'), self.scope, self.privacy_auth, self.lineage,
            'pr-r-ok', self.subject_ref, 'export', consent_ok.reference, h_ok.reference,
            'permitted', 12, 80, 'req-r-pok', 12,
        ), hs.PRIVACY_FORMAT)
        pa_o, pf_o = self._auth_and_frame(
            'privacy', hs.PRIVACY_FORMAT, 'privacy-access-authorization',
            self.privacy_auth, p_ok_cmd, hs.PRIVACY_ISSUE_PURPOSE, 12,
        )
        cf_o = self._make_frame(
            consent_ok.reference, 'consent-projection-current', self.consent_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_ok_cmd.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=12,
        )
        hf_o = self._make_frame(
            h_ok.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_ok_cmd.reference,
            reader=self.privacy_auth, lineage=self.lineage.principal, purpose=hs.PRIVACY_ISSUE_PURPOSE, now=12,
        )
        p_ok = self.privacy_store.issue_decision(
            selected=p_ok_cmd, observed=p_ok_cmd, consent=consent_ok, consent_frame=cf_o,
            handling=h_ok, handling_authority=self.handling_auth, handling_frame=hf_o,
            authorization=pa_o, auth_frame=pf_o, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        ).decision

        l_reg = dc.seal_record(le.RegisterRetentionCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-r-lreg'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-r-1', self.subject_ref, 500, 'req-r-lreg', 12,
        ), le.LIFECYCLE_FORMAT)
        la_r, lf_r = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, l_reg, le.LIFECYCLE_REGISTER_PURPOSE, 12,
        )
        l_active = self.lifecycle_store.register_retention(
            selected=l_reg, observed=l_reg, authorization=la_r, auth_frame=lf_r,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        ).lifecycle

        l_hold_cmd = dc.seal_record(le.PlaceLegalHoldCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-r-lhold'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-r-1', 'hold-r-1', 'audit', 'req-r-lhold', l_active.reference, 13,
        ), le.LIFECYCLE_FORMAT)
        la_h, lf_h = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, l_hold_cmd, le.LIFECYCLE_HOLD_PLACE_PURPOSE, 13,
        )
        l_held = self.lifecycle_store.place_legal_hold(
            selected=l_hold_cmd, observed=l_hold_cmd, authorization=la_h, auth_frame=lf_h,
            lineage_ref=self.lineage.principal, now=13, verify=self.verify,
        ).lifecycle

        # P1-1 + P2-2: Forged lifecycle (clearing legal_holds in memory) and real held lifecycle both rejected by Export
        e_cmd = dc.seal_record(le.IssueExportDecisionCommand(
            ref(dc.EXPORT_OWNER, 'cmd-r-ex1'), self.scope, self.export_auth, self.lineage,
            'ex-r-1', self.subject_ref, 'export', self.destination_ref,
            h_ok.reference, p_ok.reference, l_held.reference,
            ('pii_email',), 'permitted', 15, 75, 'req-r-ex1', 15,
        ), le.EXPORT_FORMAT)
        ea, ef = self._auth_and_frame(
            'export', le.EXPORT_FORMAT, 'export-governance-authorization',
            self.export_auth, e_cmd, le.EXPORT_ISSUE_PURPOSE, 15,
        )
        hfe = self._make_frame(
            h_ok.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_cmd.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        pfe = self._make_frame(
            p_ok.reference, 'privacy-access-decision-current', self.privacy_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_cmd.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        lfe = self._make_frame(
            l_held.reference, 'data-lifecycle-current', self.lifecycle_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_cmd.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'export-lifecycle-input'):
            self.export_store.issue_decision(
                selected=e_cmd, observed=e_cmd,
                handling=h_ok, handling_authority=self.handling_auth, handling_frame=hfe,
                privacy=p_ok, privacy_authority=self.privacy_auth, privacy_frame=pfe,
                lifecycle=replace(l_held, legal_holds=()), lifecycle_authority=self.lifecycle_auth, lifecycle_frame=lfe,
                authorization=ea, auth_frame=ef, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
            )
        with self.assertRaisesRegex(ValueError, 'export-lifecycle-blocks-permit'):
            self.export_store.issue_decision(
                selected=e_cmd, observed=e_cmd,
                handling=h_ok, handling_authority=self.handling_auth, handling_frame=hfe,
                privacy=p_ok, privacy_authority=self.privacy_auth, privacy_frame=pfe,
                lifecycle=l_held, lifecycle_authority=self.lifecycle_auth, lifecycle_frame=lfe,
                authorization=ea, auth_frame=ef, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
            )

        # P2-1: Cross-lineage read_current rejected on all stores
        xlin_frame = self._make_frame(
            p_ok.reference, 'privacy-access-decision-current', self.privacy_auth,
            policy_ref=self.privacy_auth, subject=self.scope, execution=p_ok.reference,
            reader=self.reader, lineage=self.other_lineage.principal, purpose=hs.PRIVACY_READ_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'privacy-read-selection'):
            self.privacy_store.read_current(
                expected=p_ok.reference, frame=xlin_frame, reader=self.reader,
                lineage_ref=self.other_lineage.principal, now=15, verify=self.verify,
            )
        xlin_h_frame = self._make_frame(
            h_ok.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.handling_auth, subject=self.scope, execution=h_ok.reference,
            reader=self.reader, lineage=self.other_lineage.principal, purpose=hs.HANDLING_READ_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'handling-read-selection'):
            self.handling_store.read_current(
                expected=h_ok.reference, frame=xlin_h_frame, reader=self.reader,
                lineage_ref=self.other_lineage.principal, now=15, verify=self.verify,
            )

        # P2-2: Self-issued export proof or unverified redaction cannot claim completed
        bad_comp = dc.seal_record(le.RecordExportCompletionCommand(
            ref(dc.EXPORT_OWNER, 'cmd-r-badcomp'), self.scope, self.export_auth, self.lineage,
            'ex-r-1', ref(dc.EXPORT_OWNER, 'self-proof'), True, True, 'completed',
            'req-r-badcomp', ref(dc.EXPORT_OWNER, 'ex-r-1'), 16,
        ), le.EXPORT_FORMAT)
        self.assertFalse(le._export_command_valid(bad_comp))

        # P2-2: Corrupt / unknown-key JSON rejected by event decoders
        with self.assertRaisesRegex(ValueError, 'handling-record-content'):
            hs._decode_handling_event(b'{"format":"bad","kind":"x","command":{},"authorization":{},"extra":1}')
        with self.assertRaisesRegex(ValueError, 'export-record-content'):
            le._decode_export_event(b'{"format":"bad","kind":"x","command":{},"authorization":{},"extra":1}')

        # P3-1: Export destination_ref colliding with decision_identity under EXPORT_OWNER caught before write
        l_rel_cmd = dc.seal_record(le.ReleaseLegalHoldCommand(
            ref(dc.LIFECYCLE_OWNER, 'cmd-r-lrel'), self.scope, self.lifecycle_auth, self.lineage,
            'lc-r-1', 'hold-r-1', 'done', 'req-r-lrel', l_held.reference, 14,
        ), le.LIFECYCLE_FORMAT)
        la_rel, lf_rel = self._auth_and_frame(
            'lifecycle', le.LIFECYCLE_FORMAT, 'data-lifecycle-authorization',
            self.lifecycle_auth, l_rel_cmd, le.LIFECYCLE_HOLD_RELEASE_PURPOSE, 14,
        )
        l_clean = self.lifecycle_store.release_legal_hold(
            selected=l_rel_cmd, observed=l_rel_cmd, authorization=la_rel, auth_frame=lf_rel,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        ).lifecycle

        e_col = dc.seal_record(le.IssueExportDecisionCommand(
            ref(dc.EXPORT_OWNER, 'cmd-r-ecol'), self.scope, self.export_auth, self.lineage,
            'ex-r-col', self.subject_ref, 'export', ref(dc.EXPORT_OWNER, 'ex-r-col'),
            h_ok.reference, p_ok.reference, l_clean.reference,
            ('pii_email',), 'permitted', 15, 75, 'req-r-ecol', 15,
        ), le.EXPORT_FORMAT)
        ea_c, ef_c = self._auth_and_frame(
            'export', le.EXPORT_FORMAT, 'export-governance-authorization',
            self.export_auth, e_col, le.EXPORT_ISSUE_PURPOSE, 15,
        )
        hfe_c = self._make_frame(
            h_ok.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_col.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        pfe_c = self._make_frame(
            p_ok.reference, 'privacy-access-decision-current', self.privacy_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_col.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        lfe_c = self._make_frame(
            l_clean.reference, 'data-lifecycle-current', self.lifecycle_auth,
            policy_ref=self.export_auth, subject=self.scope, execution=e_col.reference,
            reader=self.export_auth, lineage=self.lineage.principal, purpose=le.EXPORT_ISSUE_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'export-output-identity-conflict'):
            self.export_store.issue_decision(
                selected=e_col, observed=e_col,
                handling=h_ok, handling_authority=self.handling_auth, handling_frame=hfe_c,
                privacy=p_ok, privacy_authority=self.privacy_auth, privacy_frame=pfe_c,
                lifecycle=l_clean, lifecycle_authority=self.lifecycle_auth, lifecycle_frame=lfe_c,
                authorization=ea_c, auth_frame=ef_c, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
            )


if __name__ == '__main__':
    unittest.main()
