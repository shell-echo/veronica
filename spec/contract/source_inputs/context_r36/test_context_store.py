"""Dual-Python tests for r36 B05 ContextHistoryStore (HistoryCut, ContextRevision, ParentJointBinding)."""

from __future__ import annotations

from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
import tempfile
import unittest

from data_handling_r36 import common as dc
from data_handling_r36 import handling_store as hs
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref

from context_r36 import context_store as cs


class ContextHistoryStoreTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b05-1')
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
        self.ctx_auth = ref(cs.CONTEXT_OWNER, 'bp01-context-auth-1')
        self.handling_auth = ref(dc.HANDLING_OWNER, 'bp03r2-handling-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.reader = ref('Context Consumer', 'consumer-1')
        self.content_ref_1 = ref('BP02 Artifact Authority', 'ctx-blob-1')
        self.content_ref_2 = ref('BP02 Artifact Authority', 'ctx-blob-2')
        self.ws_assign_ref = ref('BP01 Context Authority', 'ws-assign-1')
        self.parent_run = ref(cs.BP01_EXEC_OWNER, 'run-root-1')
        self.child_run = ref(cs.BP01_EXEC_OWNER, 'run-child-1')

        self.handling_store = hs.DataHandlingStore(
            self.root / 'handling.sqlite',
            scope=self.scope, authority=self.handling_auth, lineage=self.lineage, create=True,
        )
        self.ctx_store = cs.ContextHistoryStore(
            self.root / 'context.sqlite',
            scope=self.scope, authority=self.ctx_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'b05f{self.seq}'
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

    def _auth(self, fmt, artifact_class, authority_ref, cmd, purpose, now):
        auth = dc.seal_record(dc.ActionAuthorization(
            ref(dc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
            self.bp03_issuer, cmd.reference, self.lineage, now, now + 50, 'allowed',
        ), fmt)
        frame = self._frame(
            auth.reference, artifact_class, self.bp03_issuer,
            policy_ref=authority_ref, execution=cmd.reference,
            reader=authority_ref, lineage=self.lineage.principal, purpose=purpose, now=now,
        )
        return auth, frame

    def _issue_handling(self, dec_id, content_ref, *, outcome='permitted', purposes=('context_bind',), now=10):
        cmd = dc.seal_record(hs.IssueHandlingDecisionCommand(
            ref(dc.HANDLING_OWNER, 'cmd-' + dec_id), self.scope, self.handling_auth, self.lineage,
            dec_id, content_ref, 'internal', purposes, (), outcome, 10, 100, 'req-' + dec_id, now,
        ), hs.HANDLING_FORMAT)
        a, f = self._auth(
            hs.HANDLING_FORMAT, 'data-handling-authorization',
            self.handling_auth, cmd, hs.HANDLING_ISSUE_PURPOSE, now,
        )
        return self.handling_store.issue_decision(
            selected=cmd, observed=cmd, authorization=a, auth_frame=f,
            lineage_ref=self.lineage.principal, now=now, verify=self.verify,
        ).decision

    def test_full_b05_cut_context_revision_and_parent_joint_binding_flow(self):
        # 1. Issue HistoryCut for wo-1
        src_refs = tuple(sorted((
            ref('BP01 Execution Authority', 'event-1'),
            ref('BP01 Execution Authority', 'event-2'),
        ), key=cs._ref_key))
        c_cut = dc.seal_record(cs.IssueHistoryCutCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-cut-1'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'cut-1', src_refs, 2, 10, 90, 'req-cut-1', 12,
        ), cs.CONTEXT_FORMAT)
        a1, f1 = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_cut, cs.CUT_ISSUE_PURPOSE, 12,
        )
        r_cut = self.ctx_store.issue_history_cut(
            selected=c_cut, observed=c_cut, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertTrue(cs.history_cut_valid(r_cut.entity))
        self.assertFalse(r_cut.execution_mutated)
        self.assertFalse(r_cut.workspace_merged)

        # 2. Issue ContextRevision v1 under B13 DataHandling guard
        h1 = self._issue_handling('dh-ctx-1', self.content_ref_1, now=12)
        c_ctx1 = dc.seal_record(cs.IssueContextRevisionCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-ctx-1'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'ctx-1', self.content_ref_1, h1.reference, 'context_bind',
            r_cut.entity.reference, None, 'req-ctx-1', 14,
        ), cs.CONTEXT_FORMAT)
        a2, f2 = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_ctx1, cs.CONTEXT_ISSUE_PURPOSE, 14,
        )
        hf2 = self._frame(
            h1.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.ctx_auth, execution=c_ctx1.reference,
            reader=self.ctx_auth, lineage=self.lineage.principal, purpose=cs.CONTEXT_ISSUE_PURPOSE, now=14,
        )
        r_ctx1 = self.ctx_store.issue_context_revision(
            selected=c_ctx1, observed=c_ctx1, handling=h1, handling_authority=self.handling_auth,
            handling_frame=hf2, authorization=a2, auth_frame=f2,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        )
        self.assertTrue(cs.context_revision_valid(r_ctx1.entity))
        self.assertEqual(r_ctx1.entity.reference.revision, '1')

        # 3. Advance ContextRevision to v2 via expected_previous
        h2 = self._issue_handling('dh-ctx-2', self.content_ref_2, now=15)
        c_ctx2 = dc.seal_record(cs.IssueContextRevisionCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-ctx-2'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'ctx-1', self.content_ref_2, h2.reference, 'context_bind',
            r_cut.entity.reference, r_ctx1.entity.reference, 'req-ctx-2', 16,
        ), cs.CONTEXT_FORMAT)
        a3, f3 = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_ctx2, cs.CONTEXT_ISSUE_PURPOSE, 16,
        )
        hf3 = self._frame(
            h2.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.ctx_auth, execution=c_ctx2.reference,
            reader=self.ctx_auth, lineage=self.lineage.principal, purpose=cs.CONTEXT_ISSUE_PURPOSE, now=16,
        )
        r_ctx2 = self.ctx_store.issue_context_revision(
            selected=c_ctx2, observed=c_ctx2, handling=h2, handling_authority=self.handling_auth,
            handling_frame=hf3, authorization=a3, auth_frame=f3,
            lineage_ref=self.lineage.principal, now=16, verify=self.verify,
        )
        self.assertEqual(r_ctx2.entity.reference.revision, '2')
        self.assertEqual(r_ctx2.entity.previous_ref, r_ctx1.entity.reference)

        # 4. Bind ParentJointBinding (parent_run + child_run + ctx v2 + cut + workspace_assignment)
        c_bind = dc.seal_record(cs.BindParentJointSourceCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-bind-1'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'pjb-1', self.parent_run, self.child_run,
            r_ctx2.entity.reference, r_cut.entity.reference, self.ws_assign_ref,
            'req-bind-1', 18,
        ), cs.CONTEXT_FORMAT)
        a4, f4 = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_bind, cs.PARENT_BIND_PURPOSE, 18,
        )
        r_bind = self.ctx_store.bind_parent_joint_source(
            selected=c_bind, observed=c_bind, authorization=a4, auth_frame=f4,
            lineage_ref=self.lineage.principal, now=18, verify=self.verify,
        )
        self.assertTrue(cs.parent_joint_binding_valid(r_bind.entity))

        # Idempotent replay returns historical=True
        r_bind_replay = self.ctx_store.bind_parent_joint_source(
            selected=c_bind, observed=c_bind, authorization=a4, auth_frame=f4,
            lineage_ref=self.lineage.principal, now=18, verify=self.verify,
        )
        self.assertTrue(r_bind_replay.historical)
        self.assertEqual(r_bind_replay.reference, r_bind.reference)

        # Protected current read & history recovery
        rf = self._frame(
            r_bind.entity.reference, 'context-current-parent_joint_binding', self.ctx_auth,
            policy_ref=self.ctx_auth, execution=r_bind.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=cs.CONTEXT_READ_PURPOSE, now=20,
        )
        cur = self.ctx_store.read_current(
            target_kind='parent_joint_binding', expected=r_bind.entity.reference,
            frame=rf, reader=self.reader, lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertEqual(cur, r_bind.entity)

        rec_f = self._frame(
            r_ctx1.reference, 'context-history-receipt', self.ctx_auth,
            policy_ref=self.ctx_auth, execution=c_ctx1.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=cs.CONTEXT_RECOVER_PURPOSE, now=20,
        )
        recovered = self.ctx_store.recover(
            command=c_ctx1, expected=r_ctx1.reference, frame=rec_f,
            reader=self.reader, lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertTrue(recovered.historical)
        self.assertEqual(recovered.reference, r_ctx1.reference)

    def test_negative_guard_cross_work_order_lineage_tamper_and_extra_table_fail_closed(self):
        # 1. Denied or forged DataHandlingDecision blocks ContextRevision
        h_den = self._issue_handling('dh-den', self.content_ref_1, outcome='denied', purposes=(), now=10)
        c_bad = dc.seal_record(cs.IssueContextRevisionCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-ctx-den'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'ctx-den', self.content_ref_1, h_den.reference, 'context_bind',
            None, None, 'req-ctx-den', 12,
        ), cs.CONTEXT_FORMAT)
        a1, f1 = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_bad, cs.CONTEXT_ISSUE_PURPOSE, 12,
        )
        hf1 = self._frame(
            h_den.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.ctx_auth, execution=c_bad.reference,
            reader=self.ctx_auth, lineage=self.lineage.principal, purpose=cs.CONTEXT_ISSUE_PURPOSE, now=12,
        )
        with self.assertRaisesRegex(ValueError, 'context-guard-handling-blocks-issue'):
            self.ctx_store.issue_context_revision(
                selected=c_bad, observed=c_bad, handling=h_den, handling_authority=self.handling_auth,
                handling_frame=hf1, authorization=a1, auth_frame=f1,
                lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )
        # In-memory forged handling keeping reference rejected by self-sealed digest check
        with self.assertRaisesRegex(ValueError, 'context-handling-input'):
            self.ctx_store.issue_context_revision(
                selected=c_bad, observed=c_bad,
                handling=replace(h_den, outcome='permitted', allowed_purposes=('context_bind',)),
                handling_authority=self.handling_auth, handling_frame=hf1,
                authorization=a1, auth_frame=f1,
                lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )

        # 2. Cross-work-order cut reference rejected
        c_cut_wo2 = dc.seal_record(cs.IssueHistoryCutCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-cut-wo2'), self.scope, self.ctx_auth, self.lineage,
            'wo-2', 'cut-wo2', (ref('BP01 Execution Authority', 'ev-wo2'),), 1, 10, 50, 'req-cut-wo2', 12,
        ), cs.CONTEXT_FORMAT)
        a_c2, f_c2 = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_cut_wo2, cs.CUT_ISSUE_PURPOSE, 12,
        )
        r_cut_wo2 = self.ctx_store.issue_history_cut(
            selected=c_cut_wo2, observed=c_cut_wo2, authorization=a_c2, auth_frame=f_c2,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        h_ok = self._issue_handling('dh-ok', self.content_ref_1, now=12)
        c_xwo = dc.seal_record(cs.IssueContextRevisionCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-ctx-xwo'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'ctx-xwo', self.content_ref_1, h_ok.reference, 'context_bind',
            r_cut_wo2.entity.reference, None, 'req-ctx-xwo', 14,
        ), cs.CONTEXT_FORMAT)
        a_x, f_x = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_xwo, cs.CONTEXT_ISSUE_PURPOSE, 14,
        )
        hf_x = self._frame(
            h_ok.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.ctx_auth, execution=c_xwo.reference,
            reader=self.ctx_auth, lineage=self.lineage.principal, purpose=cs.CONTEXT_ISSUE_PURPOSE, now=14,
        )
        with self.assertRaisesRegex(ValueError, 'context-cut-not-found-or-cross-work-order'):
            self.ctx_store.issue_context_revision(
                selected=c_xwo, observed=c_xwo, handling=h_ok, handling_authority=self.handling_auth,
                handling_frame=hf_x, authorization=a_x, auth_frame=f_x,
                lineage_ref=self.lineage.principal, now=14, verify=self.verify,
            )

        # 3. Expired cut read & cross-lineage read rejected
        exp_f = self._frame(
            r_cut_wo2.entity.reference, 'context-current-history_cut', self.ctx_auth,
            policy_ref=self.ctx_auth, execution=r_cut_wo2.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=cs.CONTEXT_READ_PURPOSE, now=50,
        )
        with self.assertRaisesRegex(ValueError, 'context-cut-window-inactive'):
            self.ctx_store.read_current(
                target_kind='history_cut', expected=r_cut_wo2.entity.reference,
                frame=exp_f, reader=self.reader, lineage_ref=self.lineage.principal, now=50, verify=self.verify,
            )
        xlin_f = self._frame(
            r_cut_wo2.entity.reference, 'context-current-history_cut', self.ctx_auth,
            policy_ref=self.ctx_auth, execution=r_cut_wo2.entity.reference,
            reader=self.reader, lineage=self.other_lineage.principal, purpose=cs.CONTEXT_READ_PURPOSE, now=20,
        )
        with self.assertRaisesRegex(ValueError, 'context-read-selection'):
            self.ctx_store.read_current(
                target_kind='history_cut', expected=r_cut_wo2.entity.reference,
                frame=xlin_f, reader=self.reader, lineage_ref=self.other_lineage.principal, now=20, verify=self.verify,
            )

        # 4. Corrupt JSON decoder & extra SQLite table rejected
        with self.assertRaisesRegex(ValueError, 'context-record-content'):
            cs._decode_context_event(b'{"format":"bad","kind":"x","command":{},"authorization":{},"extra":1}')

        conn = sqlite3.connect(self.root / 'context.sqlite')
        conn.execute('CREATE TABLE rogue (x INT)')
        conn.commit()
        conn.close()
        with self.assertRaisesRegex(ValueError, 'context-store-tables'):
            cs.ContextHistoryStore(
                self.root / 'context.sqlite',
                scope=self.scope, authority=self.ctx_auth, lineage=self.lineage, create=False,
            )

    def test_review_regressions_p2_p3_expired_cut_and_validator_guards(self):
        # P3-1: Cannot issue an already-expired HistoryCut at issued_at
        expired_at_issue = dc.seal_record(cs.IssueHistoryCutCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-cut-already-exp'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'cut-already-exp', (ref('BP01 Execution Authority', 'ev-1'),), 1, 10, 50,
            'req-cut-already-exp', 60,
        ), cs.CONTEXT_FORMAT)
        self.assertFalse(cs._context_command_valid(expired_at_issue))

        # Issue valid cut [10, 50) at now=12, and valid context at now=14
        c_cut = dc.seal_record(cs.IssueHistoryCutCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-cut-exp'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'cut-exp', (ref('BP01 Execution Authority', 'ev-exp'),), 1, 10, 50, 'req-cut-exp', 12,
        ), cs.CONTEXT_FORMAT)
        a_c, f_c = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_cut, cs.CUT_ISSUE_PURPOSE, 12,
        )
        r_cut = self.ctx_store.issue_history_cut(
            selected=c_cut, observed=c_cut, authorization=a_c, auth_frame=f_c,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        h_ok = self._issue_handling('dh-exp-1', self.content_ref_1, now=12)
        c_ctx_ok = dc.seal_record(cs.IssueContextRevisionCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-ctx-valid'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'ctx-valid', self.content_ref_1, h_ok.reference, 'context_bind',
            r_cut.entity.reference, None, 'req-ctx-valid', 14,
        ), cs.CONTEXT_FORMAT)
        a_co, f_co = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_ctx_ok, cs.CONTEXT_ISSUE_PURPOSE, 14,
        )
        hf_co = self._frame(
            h_ok.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.ctx_auth, execution=c_ctx_ok.reference,
            reader=self.ctx_auth, lineage=self.lineage.principal, purpose=cs.CONTEXT_ISSUE_PURPOSE, now=14,
        )
        r_ctx = self.ctx_store.issue_context_revision(
            selected=c_ctx_ok, observed=c_ctx_ok, handling=h_ok, handling_authority=self.handling_auth,
            handling_frame=hf_co, authorization=a_co, auth_frame=f_co,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        )

        # P2-1: Referencing expired HistoryCut [10, 50) at now=60 in IssueContextRevisionCommand rejected
        c_ctx_exp = dc.seal_record(cs.IssueContextRevisionCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-ctx-expcut'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'ctx-expcut', self.content_ref_1, h_ok.reference, 'context_bind',
            r_cut.entity.reference, None, 'req-ctx-expcut', 60,
        ), cs.CONTEXT_FORMAT)
        a_ce, f_ce = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_ctx_exp, cs.CONTEXT_ISSUE_PURPOSE, 60,
        )
        hf_ce = self._frame(
            h_ok.reference, 'data-handling-decision-current', self.handling_auth,
            policy_ref=self.ctx_auth, execution=c_ctx_exp.reference,
            reader=self.ctx_auth, lineage=self.lineage.principal, purpose=cs.CONTEXT_ISSUE_PURPOSE, now=60,
        )
        with self.assertRaisesRegex(ValueError, 'context-cut-window-inactive'):
            self.ctx_store.issue_context_revision(
                selected=c_ctx_exp, observed=c_ctx_exp, handling=h_ok, handling_authority=self.handling_auth,
                handling_frame=hf_ce, authorization=a_ce, auth_frame=f_ce,
                lineage_ref=self.lineage.principal, now=60, verify=self.verify,
            )

        # P2-1: Referencing expired HistoryCut [10, 50) at now=61 in BindParentJointSourceCommand rejected
        c_bind_exp = dc.seal_record(cs.BindParentJointSourceCommand(
            ref(cs.CONTEXT_OWNER, 'cmd-bind-expcut'), self.scope, self.ctx_auth, self.lineage,
            'wo-1', 'pjb-expcut', self.parent_run, self.child_run,
            r_ctx.entity.reference, r_cut.entity.reference, self.ws_assign_ref,
            'req-bind-expcut', 61,
        ), cs.CONTEXT_FORMAT)
        a_be, f_be = self._auth(
            cs.CONTEXT_FORMAT, 'context-authority-authorization',
            self.ctx_auth, c_bind_exp, cs.PARENT_BIND_PURPOSE, 61,
        )
        with self.assertRaisesRegex(ValueError, 'context-cut-window-inactive'):
            self.ctx_store.bind_parent_joint_source(
                selected=c_bind_exp, observed=c_bind_exp, authorization=a_be, auth_frame=f_be,
                lineage_ref=self.lineage.principal, now=61, verify=self.verify,
            )

        # P3-2: Standalone validators reject mismatched revision / previous_ref
        bad_cut = dc.seal_record(replace(
            r_cut.entity, reference=replace(r_cut.entity.reference, revision='2'),
        ), cs.CONTEXT_FORMAT)
        self.assertFalse(cs.history_cut_valid(bad_cut))
        bad_ctx = dc.seal_record(replace(
            r_ctx.entity, reference=replace(r_ctx.entity.reference, revision='2'), previous_ref=None,
        ), cs.CONTEXT_FORMAT)
        self.assertFalse(cs.context_revision_valid(bad_ctx))


if __name__ == '__main__':
    unittest.main()
