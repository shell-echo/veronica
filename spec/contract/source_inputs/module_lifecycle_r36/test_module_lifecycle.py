"""Dual-Python tests for r36 B08 Module/Skill Lifecycle and Test Admission SQLite stores."""

from __future__ import annotations

from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
import tempfile
import unittest

from capability_governance_r36 import definitions as bd
from capability_governance_r36 import governance_stores as b07
from data_handling_r36 import common as dc
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref

from module_lifecycle_r36 import lifecycle_stores as ml


class B08ModuleLifecycleTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b08-1')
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
        self.mod_auth = ref(ml.MODULE_LIFECYCLE_OWNER, 'mod-lc-auth-1')
        self.skill_auth = ref(ml.SKILL_LIFECYCLE_OWNER, 'skill-lc-auth-1')
        self.test_auth = ref(ml.TEST_ADMISSION_OWNER, 'test-adm-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.reader = ref('Qualification Consumer', 'qual-consumer-1')

        self.cap_store = b07.CapabilityRegistryStore(
            self.root / 'cap_gov.sqlite',
            scope=self.scope, authority=self.cap_auth, lineage=self.lineage, create=True,
        )
        self.mod_store = ml.ModuleLifecycleStore(
            self.root / 'module_lc.sqlite',
            scope=self.scope, authority=self.mod_auth, lineage=self.lineage, create=True,
        )
        self.skill_store = ml.SkillLifecycleStore(
            self.root / 'skill_lc.sqlite',
            scope=self.scope, authority=self.skill_auth, lineage=self.lineage, create=True,
        )
        self.test_store = ml.TestAdmissionQualificationStore(
            self.root / 'test_adm.sqlite',
            scope=self.scope, authority=self.test_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'b08f{self.seq}'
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

    def test_three_authority_end_to_end_lifecycle_and_test_admission(self):
        # 0. Register B07 Capability & SkillDefinition
        c_cap = dc.seal_record(b07.RegisterCapabilityCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-b08-cap'), self.scope, self.cap_auth, self.lineage,
            'cap-b08', ('analyze',), True, True, 'req-b08-cap', 10,
        ), bd.CAPABILITY_GOV_FORMAT)
        ac, fc = self._auth(self.cap_store, c_cap, 'capability-register', 10)
        cap = self.cap_store.register_capability(
            selected=c_cap, observed=c_cap, authorization=ac, auth_frame=fc,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).entity
        c_skd = dc.seal_record(b07.RegisterSkillCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-b08-skd'), self.scope, self.cap_auth, self.lineage,
            'skill-def-1', cap.reference, ('analyze',), 'req-b08-skd', 10,
        ), bd.CAPABILITY_GOV_FORMAT)
        askd, fskd = self._auth(self.cap_store, c_skd, 'skill-register', 10)
        skill_def = self.cap_store.register_skill(
            selected=c_skd, observed=c_skd, authorization=askd, auth_frame=fskd,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).entity

        # 1. Register Module -> registered
        c_m1 = dc.seal_record(ml.RegisterModuleCommand(
            ref(ml.MODULE_LIFECYCLE_OWNER, 'cmd-m1'), self.scope, self.mod_auth, self.lineage,
            'mod-1', ref('Package Registry', 'pkg-mod-1'), 'initial-register', 'req-m1', 10,
        ), ml.MODULE_LIFECYCLE_FORMAT)
        am1, fm1 = self._auth(self.mod_store, c_m1, 'module-register', 10)
        r_m1 = self.mod_store.register_module(
            selected=c_m1, observed=c_m1, authorization=am1, auth_frame=fm1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        self.assertTrue(ml.module_lifecycle_valid(r_m1.entity))
        self.assertFalse(r_m1.formal_admission_granted)
        self.assertFalse(r_m1.public_extension_target_qualified)

        # Admitted test decision blocked while module is still 'registered'
        c_ta_bad = dc.seal_record(ml.IssueTestAdmissionCommand(
            ref(ml.TEST_ADMISSION_OWNER, 'cmd-ta-bad'), self.scope, self.test_auth, self.lineage,
            'ta-bad', r_m1.entity.reference, ref('BP05 Witness Scenario Authority', 'wit-1'),
            'admitted', 10, 80, 'req-ta-bad', 12,
        ), ml.TEST_ADMISSION_FORMAT)
        atb, ftb = self._auth(self.test_store, c_ta_bad, 'test-admission-issue', 12)
        mfb = self._frame(
            r_m1.entity.reference, 'modlc-current-module', self.mod_auth,
            policy_ref=self.test_auth, execution=c_ta_bad.reference,
            reader=self.test_auth, lineage=self.lineage.principal, purpose='test-admission-issue', now=12,
        )
        with self.assertRaisesRegex(ValueError, 'testadm-module-not-test-eligible'):
            self.test_store.issue_decision(
                selected=c_ta_bad, observed=c_ta_bad,
                module_state=r_m1.entity, module_authority=self.mod_auth, module_frame=mfb,
                authorization=atb, auth_frame=ftb, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )

        # Forged in-memory module_state claiming restricted_test rejected by self-sealed digest
        with self.assertRaisesRegex(ValueError, 'testadm-module-input'):
            self.test_store.issue_decision(
                selected=c_ta_bad, observed=c_ta_bad,
                module_state=replace(r_m1.entity, state='restricted_test'),
                module_authority=self.mod_auth, module_frame=mfb,
                authorization=atb, auth_frame=ftb, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )

        # 2. Transition Module -> restricted_test
        c_m2 = dc.seal_record(ml.TransitionModuleCommand(
            ref(ml.MODULE_LIFECYCLE_OWNER, 'cmd-m2'), self.scope, self.mod_auth, self.lineage,
            'mod-1', 'restricted_test', 'enter-test-lane', 'req-m2', r_m1.entity.reference, 14,
        ), ml.MODULE_LIFECYCLE_FORMAT)
        am2, fm2 = self._auth(self.mod_store, c_m2, 'module-transition', 14)
        r_m2 = self.mod_store.transition_module(
            selected=c_m2, observed=c_m2, authorization=am2, auth_frame=fm2,
            lineage_ref=self.lineage.principal, now=14, verify=self.verify,
        )
        self.assertEqual(r_m2.entity.state, 'restricted_test')

        # 3. Issue MinimumTestAdmissionDecision -> admitted
        c_ta = dc.seal_record(ml.IssueTestAdmissionCommand(
            ref(ml.TEST_ADMISSION_OWNER, 'cmd-ta-1'), self.scope, self.test_auth, self.lineage,
            'ta-1', r_m2.entity.reference, ref('BP05 Witness Scenario Authority', 'wit-1'),
            'admitted', 14, 80, 'req-ta-1', 15,
        ), ml.TEST_ADMISSION_FORMAT)
        ata, fta = self._auth(self.test_store, c_ta, 'test-admission-issue', 15)
        mfta = self._frame(
            r_m2.entity.reference, 'modlc-current-module', self.mod_auth,
            policy_ref=self.test_auth, execution=c_ta.reference,
            reader=self.test_auth, lineage=self.lineage.principal, purpose='test-admission-issue', now=15,
        )
        r_ta = self.test_store.issue_decision(
            selected=c_ta, observed=c_ta,
            module_state=r_m2.entity, module_authority=self.mod_auth, module_frame=mfta,
            authorization=ata, auth_frame=fta, lineage_ref=self.lineage.principal, now=15, verify=self.verify,
        )
        self.assertTrue(ml.test_admission_valid(r_ta.entity))
        self.assertFalse(r_ta.formal_admission_granted)

        # 4. Register SkillLifecycle & activate under restricted_test module
        c_s1 = dc.seal_record(ml.RegisterSkillLifecycleCommand(
            ref(ml.SKILL_LIFECYCLE_OWNER, 'cmd-s1'), self.scope, self.skill_auth, self.lineage,
            'skill-1', skill_def.reference, r_m2.entity.reference, 'register-skill', 'req-s1', 16,
        ), ml.SKILL_LIFECYCLE_FORMAT)
        as1, fs1 = self._auth(self.skill_store, c_s1, 'skill-lifecycle-register', 16)
        sdf1 = self._frame(
            skill_def.reference, 'capgov-current-skill', self.cap_auth,
            policy_ref=self.skill_auth, execution=c_s1.reference,
            reader=self.skill_auth, lineage=self.lineage.principal, purpose='skill-lifecycle-register', now=16,
        )
        mfs1 = self._frame(
            r_m2.entity.reference, 'modlc-current-module', self.mod_auth,
            policy_ref=self.skill_auth, execution=c_s1.reference,
            reader=self.skill_auth, lineage=self.lineage.principal, purpose='skill-lifecycle-register', now=16,
        )
        r_s1 = self.skill_store.register_skill(
            selected=c_s1, observed=c_s1,
            skill_definition=skill_def, skill_def_authority=self.cap_auth, skill_def_frame=sdf1,
            module_state=r_m2.entity, module_authority=self.mod_auth, module_frame=mfs1,
            authorization=as1, auth_frame=fs1, lineage_ref=self.lineage.principal, now=16, verify=self.verify,
        )
        self.assertTrue(ml.skill_lifecycle_valid(r_s1.entity))

        c_s2 = dc.seal_record(ml.TransitionSkillLifecycleCommand(
            ref(ml.SKILL_LIFECYCLE_OWNER, 'cmd-s2'), self.scope, self.skill_auth, self.lineage,
            'skill-1', r_m2.entity.reference, 'active', 'activate-in-test', 'req-s2', r_s1.entity.reference, 17,
        ), ml.SKILL_LIFECYCLE_FORMAT)
        as2, fs2 = self._auth(self.skill_store, c_s2, 'skill-lifecycle-transition', 17)
        mfs2 = self._frame(
            r_m2.entity.reference, 'modlc-current-module', self.mod_auth,
            policy_ref=self.skill_auth, execution=c_s2.reference,
            reader=self.skill_auth, lineage=self.lineage.principal, purpose='skill-lifecycle-transition', now=17,
        )
        r_s2 = self.skill_store.transition_skill(
            selected=c_s2, observed=c_s2,
            module_state=r_m2.entity, module_authority=self.mod_auth, module_frame=mfs2,
            authorization=as2, auth_frame=fs2, lineage_ref=self.lineage.principal, now=17, verify=self.verify,
        )
        self.assertEqual(r_s2.entity.state, 'active')

        # 5. Revoke TestAdmission -> current read blocked, recover still succeeds
        c_rev = dc.seal_record(ml.RevokeTestAdmissionCommand(
            ref(ml.TEST_ADMISSION_OWNER, 'cmd-ta-rev'), self.scope, self.test_auth, self.lineage,
            'ta-1', 'witness-invalidated', 'req-ta-rev', r_ta.entity.reference, 20,
        ), ml.TEST_ADMISSION_FORMAT)
        arv, frv = self._auth(self.test_store, c_rev, 'test-admission-revoke', 20)
        r_rev = self.test_store.revoke_decision(
            selected=c_rev, observed=c_rev, authorization=arv, auth_frame=frv,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        rd_f = self._frame(
            r_rev.entity.reference, 'testadm-current-decision', self.test_auth,
            policy_ref=self.test_auth, execution=r_rev.entity.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.test_store.READ_PURPOSE, now=21,
        )
        with self.assertRaisesRegex(ValueError, 'testadm-read-revoked'):
            self.test_store.read_current(
                expected=r_rev.entity.reference, frame=rd_f, reader=self.reader,
                lineage_ref=self.lineage.principal, now=21, verify=self.verify,
            )
        rec_f = self._frame(
            r_ta.reference, 'testadm-history-receipt', self.test_auth,
            policy_ref=self.test_auth, execution=c_ta.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.test_store.RECOVER_PURPOSE, now=21,
        )
        recovered = self.test_store.recover(
            command=c_ta, expected=r_ta.reference, frame=rec_f, reader=self.reader,
            lineage_ref=self.lineage.principal, now=21, verify=self.verify,
        )
        self.assertTrue(recovered.historical)

    def test_negative_retire_irreversible_cross_lineage_conflict_and_extra_table(self):
        c_m1 = dc.seal_record(ml.RegisterModuleCommand(
            ref(ml.MODULE_LIFECYCLE_OWNER, 'cmd-neg-m1'), self.scope, self.mod_auth, self.lineage,
            'mod-neg', ref('Package Registry', 'pkg-neg'), 'init', 'req-neg-m1', 10,
        ), ml.MODULE_LIFECYCLE_FORMAT)
        a1, f1 = self._auth(self.mod_store, c_m1, 'module-register', 10)
        r1 = self.mod_store.register_module(
            selected=c_m1, observed=c_m1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        )
        # Idempotent replay & conflict
        self.assertTrue(self.mod_store.register_module(
            selected=c_m1, observed=c_m1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).historical)
        c_conf = dc.seal_record(replace(
            c_m1, reference=ref(ml.MODULE_LIFECYCLE_OWNER, 'cmd-neg-conf'), module_identity='mod-other',
        ), ml.MODULE_LIFECYCLE_FORMAT)
        acf, fcf = self._auth(self.mod_store, c_conf, 'module-register', 10)
        with self.assertRaisesRegex(ValueError, 'modlc-request-conflict'):
            self.mod_store.register_module(
                selected=c_conf, observed=c_conf, authorization=acf, auth_frame=fcf,
                lineage_ref=self.lineage.principal, now=10, verify=self.verify,
            )

        # Retire module -> irreversible
        c_ret = dc.seal_record(ml.TransitionModuleCommand(
            ref(ml.MODULE_LIFECYCLE_OWNER, 'cmd-neg-ret'), self.scope, self.mod_auth, self.lineage,
            'mod-neg', 'retired', 'decommission', 'req-neg-ret', r1.entity.reference, 12,
        ), ml.MODULE_LIFECYCLE_FORMAT)
        ar, fr = self._auth(self.mod_store, c_ret, 'module-transition', 12)
        r_ret = self.mod_store.transition_module(
            selected=c_ret, observed=c_ret, authorization=ar, auth_frame=fr,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        c_revive = dc.seal_record(ml.TransitionModuleCommand(
            ref(ml.MODULE_LIFECYCLE_OWNER, 'cmd-neg-revive'), self.scope, self.mod_auth, self.lineage,
            'mod-neg', 'restricted_test', 'try-revive', 'req-neg-revive', r_ret.entity.reference, 13,
        ), ml.MODULE_LIFECYCLE_FORMAT)
        av, fv = self._auth(self.mod_store, c_revive, 'module-transition', 13)
        with self.assertRaisesRegex(ValueError, 'modlc-invalid-transition'):
            self.mod_store.transition_module(
                selected=c_revive, observed=c_revive, authorization=av, auth_frame=fv,
                lineage_ref=self.lineage.principal, now=13, verify=self.verify,
            )

        # Cross-lineage read rejected
        xlin_f = self._frame(
            r_ret.entity.reference, 'modlc-current-module', self.mod_auth,
            policy_ref=self.mod_auth, execution=r_ret.entity.reference,
            reader=self.reader, lineage=self.other_lineage.principal, purpose=self.mod_store.READ_PURPOSE, now=14,
        )
        with self.assertRaisesRegex(ValueError, 'modlc-read-selection'):
            self.mod_store.read_current(
                expected=r_ret.entity.reference, frame=xlin_f, reader=self.reader,
                lineage_ref=self.other_lineage.principal, now=14, verify=self.verify,
            )

        # Self-issued witness evidence rejected
        self_wit = dc.seal_record(ml.IssueTestAdmissionCommand(
            ref(ml.TEST_ADMISSION_OWNER, 'cmd-self-wit'), self.scope, self.test_auth, self.lineage,
            'ta-self', r_ret.entity.reference, ref(ml.TEST_ADMISSION_OWNER, 'fake-wit'),
            'admitted', 10, 50, 'req-self-wit', 15,
        ), ml.TEST_ADMISSION_FORMAT)
        self.assertFalse(self.test_store._command_valid(self_wit))

        # Corrupt JSON & extra SQLite table rejected
        with self.assertRaisesRegex(ValueError, 'modlc-record-content'):
            self.mod_store._decode_event(b'{"format":"bad","kind":"x","command":{},"authorization":{},"extra":1}')

        conn = sqlite3.connect(self.root / 'module_lc.sqlite')
        conn.execute('CREATE TABLE rogue (x INT)')
        conn.commit()
        conn.close()
        with self.assertRaisesRegex(ValueError, 'modlc-store-tables'):
            ml.ModuleLifecycleStore(
                self.root / 'module_lc.sqlite',
                scope=self.scope, authority=self.mod_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
