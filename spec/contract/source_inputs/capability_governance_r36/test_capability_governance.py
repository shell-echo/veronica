"""Dual-Python tests for r36 B07 five independent capability governance SQLite stores."""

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

from capability_governance_r36 import definitions as bd
from capability_governance_r36 import governance_stores as gs


class B07CapabilityGovernanceTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b07-1')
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
        self.cap_auth = ref(bd.CAPABILITY_GOV_OWNER, 'cap-gov-auth-1')
        self.tx_auth = ref(bd.TRANSFORMATION_OWNER, 'tx-auth-1')
        self.off_auth = ref(bd.OFFERING_OWNER, 'off-auth-1')
        self.sel_auth = ref(bd.SELECTION_OWNER, 'sel-auth-1')
        self.op_auth = ref(bd.CAPABILITY_OP_OWNER, 'op-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.reader = ref('Dispatch Consumer', 'dispatch-1')

        self.cap_store = gs.CapabilityRegistryStore(
            self.root / 'cap_gov.sqlite',
            scope=self.scope, authority=self.cap_auth, lineage=self.lineage, create=True,
        )
        self.tx_store = gs.TransformationAuthorityStore(
            self.root / 'transform.sqlite',
            scope=self.scope, authority=self.tx_auth, lineage=self.lineage, create=True,
        )
        self.off_store = gs.OfferingStore(
            self.root / 'offering.sqlite',
            scope=self.scope, authority=self.off_auth, lineage=self.lineage, create=True,
        )
        self.sel_store = gs.SelectionStore(
            self.root / 'selection.sqlite',
            scope=self.scope, authority=self.sel_auth, lineage=self.lineage, create=True,
        )
        self.op_store = gs.CapabilityOperationStore(
            self.root / 'cap_op.sqlite',
            scope=self.scope, authority=self.op_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'b07f{self.seq}'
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

    def test_five_authority_end_to_end_deterministic_selection_and_completion(self):
        # 1. Register Capability & Skill in CapabilityRegistryStore
        c_cap = dc.seal_record(gs.RegisterCapabilityCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-cap-1'), self.scope, self.cap_auth, self.lineage,
            'cap-doc-gen', ('generate', 'summarize'), True, True, 'req-cap-1', 10,
        ), bd.CAPABILITY_GOV_FORMAT)
        a_cap, f_cap = self._auth(self.cap_store, c_cap, 'capability-register', 10)
        r_cap = self.cap_store.register_capability(
            selected=c_cap, observed=c_cap, authorization=a_cap, auth_frame=f_cap,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        self.assertTrue(bd.capability_definition_valid(r_cap.entity))
        self.assertFalse(r_cap.public_extension_activated)
        self.assertFalse(r_cap.provider_invoked)

        c_skill = dc.seal_record(gs.RegisterSkillCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-skill-1'), self.scope, self.cap_auth, self.lineage,
            'skill-summary', r_cap.entity.reference, ('summarize',), 'req-skill-1', 11,
        ), bd.CAPABILITY_GOV_FORMAT)
        a_sk, f_sk = self._auth(self.cap_store, c_skill, 'skill-register', 11)
        r_sk = self.cap_store.register_skill(
            selected=c_skill, observed=c_skill, authorization=a_sk, auth_frame=f_sk,
            lineage_ref=self.lineage.principal, now=11, verify=self.verify,
        )
        self.assertTrue(bd.skill_definition_valid(r_sk.entity))

        # Skill declaring operation outside Capability rejected
        c_bad_sk = dc.seal_record(gs.RegisterSkillCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-skill-bad'), self.scope, self.cap_auth, self.lineage,
            'skill-bad', r_cap.entity.reference, ('delete_all',), 'req-skill-bad', 11,
        ), bd.CAPABILITY_GOV_FORMAT)
        a_bsk, f_bsk = self._auth(self.cap_store, c_bad_sk, 'skill-register', 11)
        with self.assertRaisesRegex(ValueError, 'capgov-skill-operations-out-of-scope'):
            self.cap_store.register_skill(
                selected=c_bad_sk, observed=c_bad_sk, authorization=a_bsk, auth_frame=f_bsk,
                lineage_ref=self.lineage.principal, now=11, verify=self.verify,
            )

        # 2. Register independent TransformationDefinition in TransformationAuthorityStore
        c_tx = dc.seal_record(gs.RegisterTransformationCommand(
            ref(bd.TRANSFORMATION_OWNER, 'cmd-tx-1'), self.scope, self.tx_auth, self.lineage,
            'tx-md-to-pdf', ref('Schema Authority', 'schema-md'), ref('Schema Authority', 'schema-pdf'),
            True, 'req-tx-1', 11,
        ), bd.TRANSFORMATION_FORMAT)
        a_tx, f_tx = self._auth(self.tx_store, c_tx, 'transformation-register', 11)
        r_tx = self.tx_store.register_transformation(
            selected=c_tx, observed=c_tx, authorization=a_tx, auth_frame=f_tx,
            lineage_ref=self.lineage.principal, now=11, verify=self.verify,
        )
        self.assertTrue(bd.transformation_definition_valid(r_tx.entity))

        # 3. Register two Offerings with different priorities (20 vs 10)
        offerings = []
        for idx, (oid, prio) in enumerate((('off-secondary', 20), ('off-primary', 10)), 1):
            c_off = dc.seal_record(gs.RegisterOfferingCommand(
                ref(bd.OFFERING_OWNER, f'cmd-off-{idx}'), self.scope, self.off_auth, self.lineage,
                oid, r_cap.entity.reference, ref('BP02 Provider Lifecycle Authority', f'binding-{idx}'),
                prio, 10, 90, True, f'req-off-{idx}', 12,
            ), bd.OFFERING_FORMAT)
            a_off, f_off = self._auth(self.off_store, c_off, 'offering-register', 12)
            cf_off = self._frame(
                r_cap.entity.reference, 'capgov-current-capability', self.cap_auth,
                policy_ref=self.off_auth, execution=c_off.reference,
                reader=self.off_auth, lineage=self.lineage.principal, purpose='offering-register', now=12,
            )
            r_off = self.off_store.register_offering(
                selected=c_off, observed=c_off, capability=r_cap.entity, capability_authority=self.cap_auth,
                capability_frame=cf_off, authorization=a_off, auth_frame=f_off,
                lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )
            offerings.append(r_off.entity)
        off_sec, off_pri = offerings
        cand_refs = tuple(sorted((off_sec.reference, off_pri.reference), key=bd.ref_sort_key))

        # 4a. Non-deterministic selection picking lower-priority off_sec rejected
        c_sel_bad = dc.seal_record(gs.IssueSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-sel-bad'), self.scope, self.sel_auth, self.lineage,
            'sel-bad', r_cap.entity.reference, off_sec.reference, cand_refs,
            'selected', 14, 80, 'req-sel-bad', 14,
        ), bd.SELECTION_FORMAT)
        a_sb, f_sb = self._auth(self.sel_store, c_sel_bad, 'selection-issue', 14)
        cf_sb = self._frame(
            r_cap.entity.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.sel_auth, execution=c_sel_bad.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
        )
        of_sb = tuple(
            self._frame(
                off.reference, 'offering-current-offering', self.off_auth,
                policy_ref=self.sel_auth, execution=c_sel_bad.reference,
                reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
            )
            for off in (off_sec, off_pri)
        )
        with self.assertRaisesRegex(ValueError, 'selection-nondeterministic-winner'):
            self.sel_store.issue_selection(
                selected=c_sel_bad, observed=c_sel_bad,
                capability=r_cap.entity, capability_authority=self.cap_auth, capability_frame=cf_sb,
                offerings=(off_sec, off_pri), offering_authority=self.off_auth, offering_frames=of_sb,
                authorization=a_sb, auth_frame=f_sb, lineage_ref=self.lineage.principal, now=14, verify=self.verify,
            )

        # 4b. Deterministic selection picks off_pri (priority 10)
        c_sel = dc.seal_record(gs.IssueSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-sel-1'), self.scope, self.sel_auth, self.lineage,
            'sel-1', r_cap.entity.reference, off_pri.reference, cand_refs,
            'selected', 14, 80, 'req-sel-1', 14,
        ), bd.SELECTION_FORMAT)
        a_sel, f_sel = self._auth(self.sel_store, c_sel, 'selection-issue', 14)
        cf_sel = self._frame(
            r_cap.entity.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.sel_auth, execution=c_sel.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
        )
        of_sel = tuple(
            self._frame(
                off.reference, 'offering-current-offering', self.off_auth,
                policy_ref=self.sel_auth, execution=c_sel.reference,
                reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
            )
            for off in (off_sec, off_pri)
        )
        r_sel = self.sel_store.issue_selection(
            selected=c_sel, observed=c_sel,
            capability=r_cap.entity, capability_authority=self.cap_auth, capability_frame=cf_sel,
            offerings=(off_sec, off_pri), offering_authority=self.off_auth, offering_frames=of_sel,
            authorization=a_sel, auth_frame=f_sel, lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        )
        self.assertTrue(bd.selection_decision_valid(r_sel.entity))
        self.assertTrue(bd.verify_selection_consumption(
            r_sel.entity, expected_capability=r_cap.entity.reference,
            expected_offering=off_pri.reference, lineage=self.lineage, now=20,
        ))

        # 5. CapabilityOperationStore consumes SelectionDecision and records completion
        c_comp = dc.seal_record(gs.RecordCompletionCommand(
            ref(bd.CAPABILITY_OP_OWNER, 'cmd-comp-1'), self.scope, self.op_auth, self.lineage,
            'comp-1', r_sel.entity.reference, r_cap.entity.reference, off_pri.reference,
            'summarize', False, 'succeeded', ref('BP02 Artifact Authority', 'out-art-1'),
            'req-comp-1', 20,
        ), bd.CAPABILITY_OP_FORMAT)
        a_comp, f_comp = self._auth(self.op_store, c_comp, 'capability-completion-record', 20)
        sf_comp = self._frame(
            r_sel.entity.reference, 'selection-current-selection', self.sel_auth,
            policy_ref=self.op_auth, execution=c_comp.reference,
            reader=self.op_auth, lineage=self.lineage.principal, purpose='capability-completion-record', now=20,
        )
        cf_comp = self._frame(
            r_cap.entity.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.op_auth, execution=c_comp.reference,
            reader=self.op_auth, lineage=self.lineage.principal, purpose='capability-completion-record', now=20,
        )
        r_comp = self.op_store.record_completion(
            selected=c_comp, observed=c_comp,
            capability=r_cap.entity, capability_authority=self.cap_auth, capability_frame=cf_comp,
            selection=r_sel.entity, selection_authority=self.sel_auth, selection_frame=sf_comp,
            authorization=a_comp, auth_frame=f_comp,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertTrue(bd.completion_record_valid(r_comp.entity))
        self.assertEqual(r_comp.entity.outcome, 'succeeded')

        # Unknown effects cannot claim succeeded
        bad_unk = dc.seal_record(gs.RecordCompletionCommand(
            ref(bd.CAPABILITY_OP_OWNER, 'cmd-comp-bad'), self.scope, self.op_auth, self.lineage,
            'comp-bad', r_sel.entity.reference, r_cap.entity.reference, off_pri.reference,
            'summarize', True, 'succeeded', None, 'req-comp-bad', 21,
        ), bd.CAPABILITY_OP_FORMAT)
        self.assertFalse(self.op_store._command_valid(bad_unk))

        # Revoke selection -> downstream consumption & read_current blocked
        c_rev = dc.seal_record(gs.RevokeSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-sel-rev'), self.scope, self.sel_auth, self.lineage,
            'sel-1', 'provider-degraded', 'req-sel-rev', r_sel.entity.reference, 22,
        ), bd.SELECTION_FORMAT)
        a_rev, f_rev = self._auth(self.sel_store, c_rev, 'selection-revoke', 22)
        r_rev = self.sel_store.revoke_selection(
            selected=c_rev, observed=c_rev, authorization=a_rev, auth_frame=f_rev,
            lineage_ref=self.lineage.principal, now=22, verify=self.verify,
        )
        with self.assertRaisesRegex(ValueError, 'selection-consume-revoked'):
            bd.verify_selection_consumption(
                r_rev.entity, expected_capability=r_cap.entity.reference,
                expected_offering=off_pri.reference, lineage=self.lineage, now=23,
            )
        # In-memory forged un-revoked selection rejected by self-sealed digest
        with self.assertRaisesRegex(ValueError, 'selection-consume-invalid-decision'):
            bd.verify_selection_consumption(
                replace(r_rev.entity, revoked=False, revocation_reason=None),
                expected_capability=r_cap.entity.reference,
                expected_offering=off_pri.reference, lineage=self.lineage, now=23,
            )

    def test_negative_cross_lineage_tamper_idempotency_and_extra_table(self):
        c_tx = dc.seal_record(gs.RegisterTransformationCommand(
            ref(bd.TRANSFORMATION_OWNER, 'cmd-tx-neg'), self.scope, self.tx_auth, self.lineage,
            'tx-neg', ref('Schema Authority', 'in-1'), ref('Schema Authority', 'out-1'),
            True, 'req-tx-neg', 10,
        ), bd.TRANSFORMATION_FORMAT)
        a_tx, f_tx = self._auth(self.tx_store, c_tx, 'transformation-register', 10)
        r1 = self.tx_store.register_transformation(
            selected=c_tx, observed=c_tx, authorization=a_tx, auth_frame=f_tx,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        # Idempotent replay
        r1_rep = self.tx_store.register_transformation(
            selected=c_tx, observed=c_tx, authorization=a_tx, auth_frame=f_tx,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        self.assertTrue(r1_rep.historical)

        # Cross-lineage read_current rejected
        xlin_f = self._frame(
            r1.entity.reference, 'transform-current-transformation', self.tx_auth,
            policy_ref=self.tx_auth, execution=r1.entity.reference,
            reader=self.reader, lineage=self.other_lineage.principal, purpose=self.tx_store.READ_PURPOSE, now=12,
        )
        with self.assertRaisesRegex(ValueError, 'transform-read-selection'):
            self.tx_store.read_current(
                target_kind='transformation', expected=r1.entity.reference,
                frame=xlin_f, reader=self.reader, lineage_ref=self.other_lineage.principal, now=12, verify=self.verify,
            )

        # Corrupt JSON & extra SQLite table rejected
        with self.assertRaisesRegex(ValueError, 'transform-record-content'):
            self.tx_store._decode_event(b'{"format":"bad","kind":"x","command":{},"authorization":{},"extra":1}')

        conn = sqlite3.connect(self.root / 'transform.sqlite')
        conn.execute('CREATE TABLE rogue (x INT)')
        conn.commit()
        conn.close()
        with self.assertRaisesRegex(ValueError, 'transform-store-tables'):
            gs.TransformationAuthorityStore(
                self.root / 'transform.sqlite',
                scope=self.scope, authority=self.tx_auth, lineage=self.lineage, create=False,
            )

    def test_review_regressions_p2_p3_fail_closed(self):
        # Register capability & active offering
        c_cap = dc.seal_record(gs.RegisterCapabilityCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-r-cap'), self.scope, self.cap_auth, self.lineage,
            'cap-r-1', ('generate', 'summarize'), True, True, 'req-r-cap', 10,
        ), bd.CAPABILITY_GOV_FORMAT)
        a_cap, f_cap = self._auth(self.cap_store, c_cap, 'capability-register', 10)
        cap = self.cap_store.register_capability(
            selected=c_cap, observed=c_cap, authorization=a_cap, auth_frame=f_cap,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).entity

        # P3-2: Request conflict rejected
        c_conflict = dc.seal_record(replace(
            c_cap, reference=ref(bd.CAPABILITY_GOV_OWNER, 'cmd-r-cap-conflict'), capability_identity='cap-r-other',
        ), bd.CAPABILITY_GOV_FORMAT)
        a_cf, f_cf = self._auth(self.cap_store, c_conflict, 'capability-register', 10)
        with self.assertRaisesRegex(ValueError, 'capgov-request-conflict'):
            self.cap_store.register_capability(
                selected=c_conflict, observed=c_conflict, authorization=a_cf, auth_frame=f_cf,
                lineage_ref=self.lineage.principal, now=10, verify=self.verify,
            )

        # Register active offering for cap-r-1
        c_off = dc.seal_record(gs.RegisterOfferingCommand(
            ref(bd.OFFERING_OWNER, 'cmd-r-off'), self.scope, self.off_auth, self.lineage,
            'off-r-1', cap.reference, ref('BP02 Provider Lifecycle Authority', 'bind-r-1'),
            10, 10, 80, True, 'req-r-off', 12,
        ), bd.OFFERING_FORMAT)
        a_off, f_off = self._auth(self.off_store, c_off, 'offering-register', 12)
        cf_off = self._frame(
            cap.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.off_auth, execution=c_off.reference,
            reader=self.off_auth, lineage=self.lineage.principal, purpose='offering-register', now=12,
        )
        off = self.off_store.register_offering(
            selected=c_off, observed=c_off, capability=cap, capability_authority=self.cap_auth,
            capability_frame=cf_off, authorization=a_off, auth_frame=f_off,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        ).entity

        # P2-1a: Cannot issue denied selection when a deterministic winner exists
        c_den_bad = dc.seal_record(gs.IssueSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-r-denbad'), self.scope, self.sel_auth, self.lineage,
            'sel-r-denbad', cap.reference, None, (off.reference,), 'denied', 12, 70, 'req-r-denbad', 14,
        ), bd.SELECTION_FORMAT)
        a_db, f_db = self._auth(self.sel_store, c_den_bad, 'selection-issue', 14)
        cf_db = self._frame(
            cap.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.sel_auth, execution=c_den_bad.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
        )
        of_db = (self._frame(
            off.reference, 'offering-current-offering', self.off_auth,
            policy_ref=self.sel_auth, execution=c_den_bad.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
        ),)
        with self.assertRaisesRegex(ValueError, 'selection-unexpected-denial'):
            self.sel_store.issue_selection(
                selected=c_den_bad, observed=c_den_bad,
                capability=cap, capability_authority=self.cap_auth, capability_frame=cf_db,
                offerings=(off,), offering_authority=self.off_auth, offering_frames=of_db,
                authorization=a_db, auth_frame=f_db, lineage_ref=self.lineage.principal, now=14, verify=self.verify,
            )

        # P2-1b: Denied selection with already-expired window rejected by _command_valid
        c_den_exp = dc.seal_record(gs.IssueSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-r-denexp'), self.scope, self.sel_auth, self.lineage,
            'sel-r-denexp', cap.reference, None, (), 'denied', 1, 5, 'req-r-denexp', 14,
        ), bd.SELECTION_FORMAT)
        self.assertFalse(self.sel_store._command_valid(c_den_exp))

        # P2-1c: Valid denied selection when no eligible offerings exist
        c_den_ok = dc.seal_record(gs.IssueSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-r-denok'), self.scope, self.sel_auth, self.lineage,
            'sel-r-denok', cap.reference, None, (), 'denied', 14, 70, 'req-r-denok', 14,
        ), bd.SELECTION_FORMAT)
        a_do, f_do = self._auth(self.sel_store, c_den_ok, 'selection-issue', 14)
        cf_do = self._frame(
            cap.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.sel_auth, execution=c_den_ok.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
        )
        r_den = self.sel_store.issue_selection(
            selected=c_den_ok, observed=c_den_ok,
            capability=cap, capability_authority=self.cap_auth, capability_frame=cf_do,
            offerings=(), offering_authority=self.off_auth, offering_frames=(),
            authorization=a_do, auth_frame=f_do, lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        )
        self.assertEqual(r_den.entity.outcome, 'denied')

        # P2-1d: Cross-capability offering rejected in issue_selection
        c_cap2 = dc.seal_record(gs.RegisterCapabilityCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-r-cap2'), self.scope, self.cap_auth, self.lineage,
            'cap-r-2', ('generate',), True, True, 'req-r-cap2', 14,
        ), bd.CAPABILITY_GOV_FORMAT)
        a_c2, f_c2 = self._auth(self.cap_store, c_cap2, 'capability-register', 14)
        cap2 = self.cap_store.register_capability(
            selected=c_cap2, observed=c_cap2, authorization=a_c2, auth_frame=f_c2,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        ).entity
        c_xcap = dc.seal_record(gs.IssueSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-r-xcap'), self.scope, self.sel_auth, self.lineage,
            'sel-r-xcap', cap2.reference, None, (off.reference,), 'denied', 14, 70, 'req-r-xcap', 14,
        ), bd.SELECTION_FORMAT)
        a_xc, f_xc = self._auth(self.sel_store, c_xcap, 'selection-issue', 14)
        cf_xc = self._frame(
            cap2.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.sel_auth, execution=c_xcap.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
        )
        of_xc = (self._frame(
            off.reference, 'offering-current-offering', self.off_auth,
            policy_ref=self.sel_auth, execution=c_xcap.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=14,
        ),)
        with self.assertRaisesRegex(ValueError, 'selection-offering-scope-mismatch'):
            self.sel_store.issue_selection(
                selected=c_xcap, observed=c_xcap,
                capability=cap2, capability_authority=self.cap_auth, capability_frame=cf_xc,
                offerings=(off,), offering_authority=self.off_auth, offering_frames=of_xc,
                authorization=a_xc, auth_frame=f_xc, lineage_ref=self.lineage.principal, now=14, verify=self.verify,
            )

        # Issue valid selection for P2-2 & P3-2 checks
        c_sel = dc.seal_record(gs.IssueSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-r-sel'), self.scope, self.sel_auth, self.lineage,
            'sel-r-1', cap.reference, off.reference, (off.reference,), 'selected', 14, 70, 'req-r-sel', 15,
        ), bd.SELECTION_FORMAT)
        a_s, f_s = self._auth(self.sel_store, c_sel, 'selection-issue', 15)
        cf_s = self._frame(
            cap.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.sel_auth, execution=c_sel.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=15,
        )
        of_s = (self._frame(
            off.reference, 'offering-current-offering', self.off_auth,
            policy_ref=self.sel_auth, execution=c_sel.reference,
            reader=self.sel_auth, lineage=self.lineage.principal, purpose='selection-issue', now=15,
        ),)
        r_sel = self.sel_store.issue_selection(
            selected=c_sel, observed=c_sel,
            capability=cap, capability_authority=self.cap_auth, capability_frame=cf_s,
            offerings=(off,), offering_authority=self.off_auth, offering_frames=of_s,
            authorization=a_s, auth_frame=f_s, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
        )

        # P2-2: Undeclared operation rejected by CapabilityOperationStore
        c_bad_op = dc.seal_record(gs.RecordCompletionCommand(
            ref(bd.CAPABILITY_OP_OWNER, 'cmd-r-badop'), self.scope, self.op_auth, self.lineage,
            'comp-r-badop', r_sel.entity.reference, cap.reference, off.reference,
            'delete_all', False, 'succeeded', None, 'req-r-badop', 20,
        ), bd.CAPABILITY_OP_FORMAT)
        a_bo, f_bo = self._auth(self.op_store, c_bad_op, 'capability-completion-record', 20)
        cf_bo = self._frame(
            cap.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.op_auth, execution=c_bad_op.reference,
            reader=self.op_auth, lineage=self.lineage.principal, purpose='capability-completion-record', now=20,
        )
        sf_bo = self._frame(
            r_sel.entity.reference, 'selection-current-selection', self.sel_auth,
            policy_ref=self.op_auth, execution=c_bad_op.reference,
            reader=self.op_auth, lineage=self.lineage.principal, purpose='capability-completion-record', now=20,
        )
        with self.assertRaisesRegex(ValueError, 'capop-operation-not-declared'):
            self.op_store.record_completion(
                selected=c_bad_op, observed=c_bad_op,
                capability=cap, capability_authority=self.cap_auth, capability_frame=cf_bo,
                selection=r_sel.entity, selection_authority=self.sel_auth, selection_frame=sf_bo,
                authorization=a_bo, auth_frame=f_bo, lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # P3-2: Expired selection rejected in record_completion
        c_exp_op = dc.seal_record(gs.RecordCompletionCommand(
            ref(bd.CAPABILITY_OP_OWNER, 'cmd-r-expop'), self.scope, self.op_auth, self.lineage,
            'comp-r-expop', r_sel.entity.reference, cap.reference, off.reference,
            'generate', False, 'succeeded', None, 'req-r-expop', 75,
        ), bd.CAPABILITY_OP_FORMAT)
        a_eo, f_eo = self._auth(self.op_store, c_exp_op, 'capability-completion-record', 75)
        cf_eo = self._frame(
            cap.reference, 'capgov-current-capability', self.cap_auth,
            policy_ref=self.op_auth, execution=c_exp_op.reference,
            reader=self.op_auth, lineage=self.lineage.principal, purpose='capability-completion-record', now=75,
        )
        sf_eo = self._frame(
            r_sel.entity.reference, 'selection-current-selection', self.sel_auth,
            policy_ref=self.op_auth, execution=c_exp_op.reference,
            reader=self.op_auth, lineage=self.lineage.principal, purpose='capability-completion-record', now=75,
        )
        with self.assertRaisesRegex(ValueError, 'selection-consume-window-inactive'):
            self.op_store.record_completion(
                selected=c_exp_op, observed=c_exp_op,
                capability=cap, capability_authority=self.cap_auth, capability_frame=cf_eo,
                selection=r_sel.entity, selection_authority=self.sel_auth, selection_frame=sf_eo,
                authorization=a_eo, auth_frame=f_eo, lineage_ref=self.lineage.principal, now=75, verify=self.verify,
            )

        # P3-2: Revoke selection -> read_current blocked, recover still succeeds
        c_rev = dc.seal_record(gs.RevokeSelectionCommand(
            ref(bd.SELECTION_OWNER, 'cmd-r-rev'), self.scope, self.sel_auth, self.lineage,
            'sel-r-1', 'retired', 'req-r-rev', r_sel.entity.reference, 25,
        ), bd.SELECTION_FORMAT)
        a_rv, f_rv = self._auth(self.sel_store, c_rev, 'selection-revoke', 25)
        r_rev = self.sel_store.revoke_selection(
            selected=c_rev, observed=c_rev, authorization=a_rv, auth_frame=f_rv,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        rd_f = self._frame(
            r_rev.entity.reference, 'selection-current-selection', self.sel_auth,
            policy_ref=self.sel_auth, execution=r_rev.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.sel_store.READ_PURPOSE, now=26,
        )
        with self.assertRaisesRegex(ValueError, 'selection-read-revoked'):
            self.sel_store.read_current(
                target_kind='selection', expected=r_rev.entity.reference,
                frame=rd_f, reader=self.reader, lineage_ref=self.lineage.principal, now=26, verify=self.verify,
            )
        rec_f = self._frame(
            r_sel.reference, 'selection-history-receipt', self.sel_auth,
            policy_ref=self.sel_auth, execution=c_sel.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.sel_store.RECOVER_PURPOSE, now=26,
        )
        recovered = self.sel_store.recover(
            command=c_sel, expected=r_sel.reference, frame=rec_f,
            reader=self.reader, lineage_ref=self.lineage.principal, now=26, verify=self.verify,
        )
        self.assertTrue(recovered.historical)
        self.assertEqual(recovered.reference, r_sel.reference)


if __name__ == '__main__':
    unittest.main()
