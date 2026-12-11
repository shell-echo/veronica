"""Dual-Python tests for r36 B14 ContentInterpretationSafetyStore and SkillSafetyStore."""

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

from safety_guards_r36 import safety_stores as sg


class B14SafetyStoresTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b14-1')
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
        self.interp_auth = ref(sg.INTERP_SAFETY_OWNER, 'interp-safety-auth-1')
        self.skill_auth = ref(sg.SKILL_SAFETY_OWNER, 'skill-safety-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.reader = ref('Safety Consumer', 'consumer-1')

        self.cap_store = b07.CapabilityRegistryStore(
            self.root / 'cap_gov.sqlite',
            scope=self.scope, authority=self.cap_auth, lineage=self.lineage, create=True,
        )
        self.interp_store = sg.ContentInterpretationSafetyStore(
            self.root / 'interp_safety.sqlite',
            scope=self.scope, authority=self.interp_auth, lineage=self.lineage, create=True,
        )
        self.skill_store = sg.SkillSafetyStore(
            self.root / 'skill_safety.sqlite',
            scope=self.scope, authority=self.skill_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'b14f{self.seq}'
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

    def test_interpretation_safety_issue_read_revoke_expiry_and_guards(self):
        subj = ref('BP01 Context Authority', 'ctx-blob-1')
        scan_ev = ref('External Safety Scanner', 'scan-ev-1')

        # Risk flags non-empty cannot issue 'safe'; self-issued scanner evidence rejected
        bad_risk = dc.seal_record(sg.IssueInterpretationSafetyCommand(
            ref(sg.INTERP_SAFETY_OWNER, 'cmd-i-bad'), self.scope, self.interp_auth, self.lineage,
            'is-bad', subj, 'prompt_assembly', scan_ev, ('prompt_injection',), 'safe', 10, 80, 'req-i-bad', 12,
        ), sg.INTERP_SAFETY_FORMAT)
        self.assertFalse(self.interp_store._command_valid(bad_risk))

        bad_self = dc.seal_record(sg.IssueInterpretationSafetyCommand(
            ref(sg.INTERP_SAFETY_OWNER, 'cmd-i-self'), self.scope, self.interp_auth, self.lineage,
            'is-self', subj, 'prompt_assembly', ref(sg.INTERP_SAFETY_OWNER, 'fake-scan'), (),
            'safe', 10, 80, 'req-i-self', 12,
        ), sg.INTERP_SAFETY_FORMAT)
        self.assertFalse(self.interp_store._command_valid(bad_self))

        # Valid safe decision
        c1 = dc.seal_record(sg.IssueInterpretationSafetyCommand(
            ref(sg.INTERP_SAFETY_OWNER, 'cmd-i-1'), self.scope, self.interp_auth, self.lineage,
            'is-1', subj, 'prompt_assembly', scan_ev, (), 'safe', 10, 80, 'req-i-1', 12,
        ), sg.INTERP_SAFETY_FORMAT)
        a1, f1 = self._auth(self.interp_store, c1, 'interpretation-safety-issue', 12)
        r1 = self.interp_store.issue_decision(
            selected=c1, observed=c1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertTrue(sg.interpretation_safety_valid(r1.decision))
        self.assertFalse(r1.authorization_granted)
        self.assertFalse(r1.data_handling_substituted)

        # Idempotent replay & request conflict
        self.assertTrue(self.interp_store.issue_decision(
            selected=c1, observed=c1, authorization=a1, auth_frame=f1,
            lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        ).historical)
        c_conf = dc.seal_record(replace(
            c1, reference=ref(sg.INTERP_SAFETY_OWNER, 'cmd-i-conf'), decision_identity='is-other',
        ), sg.INTERP_SAFETY_FORMAT)
        acf, fcf = self._auth(self.interp_store, c_conf, 'interpretation-safety-issue', 12)
        with self.assertRaisesRegex(ValueError, 'interp-request-conflict'):
            self.interp_store.issue_decision(
                selected=c_conf, observed=c_conf, authorization=acf, auth_frame=fcf,
                lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )

        # Blocked decision cannot pass read_current
        c_blk = dc.seal_record(sg.IssueInterpretationSafetyCommand(
            ref(sg.INTERP_SAFETY_OWNER, 'cmd-i-blk'), self.scope, self.interp_auth, self.lineage,
            'is-blk', subj, 'prompt_assembly', scan_ev, ('prompt_injection',), 'blocked', 10, 80, 'req-i-blk', 13,
        ), sg.INTERP_SAFETY_FORMAT)
        ab, fb = self._auth(self.interp_store, c_blk, 'interpretation-safety-issue', 13)
        r_blk = self.interp_store.issue_decision(
            selected=c_blk, observed=c_blk, authorization=ab, auth_frame=fb,
            lineage_ref=self.lineage.principal, now=13, verify=self.verify,
        )
        bf = self._frame(
            r_blk.decision.reference, 'interp-current-decision', self.interp_auth,
            policy_ref=self.interp_auth, execution=r_blk.decision.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.interp_store.READ_PURPOSE, now=14,
        )
        with self.assertRaisesRegex(ValueError, 'interp-read-not-safe'):
            self.interp_store.read_current(
                expected=r_blk.decision.reference, frame=bf, reader=self.reader,
                lineage_ref=self.lineage.principal, now=14, verify=self.verify,
            )

        # Expired read rejected
        ef = self._frame(
            r1.decision.reference, 'interp-current-decision', self.interp_auth,
            policy_ref=self.interp_auth, execution=r1.decision.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.interp_store.READ_PURPOSE, now=85,
        )
        with self.assertRaisesRegex(ValueError, 'interp-read-window-inactive'):
            self.interp_store.read_current(
                expected=r1.decision.reference, frame=ef, reader=self.reader,
                lineage_ref=self.lineage.principal, now=85, verify=self.verify,
            )

        # Revoke -> read_current blocked, recover still succeeds
        c_rev = dc.seal_record(sg.RevokeInterpretationSafetyCommand(
            ref(sg.INTERP_SAFETY_OWNER, 'cmd-i-rev'), self.scope, self.interp_auth, self.lineage,
            'is-1', 'new-threat-intel', 'req-i-rev', r1.decision.reference, 20,
        ), sg.INTERP_SAFETY_FORMAT)
        ar, fr = self._auth(self.interp_store, c_rev, 'interpretation-safety-revoke', 20)
        r_rev = self.interp_store.revoke_decision(
            selected=c_rev, observed=c_rev, authorization=ar, auth_frame=fr,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        rf = self._frame(
            r_rev.decision.reference, 'interp-current-decision', self.interp_auth,
            policy_ref=self.interp_auth, execution=r_rev.decision.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.interp_store.READ_PURPOSE, now=21,
        )
        with self.assertRaisesRegex(ValueError, 'interp-read-revoked'):
            self.interp_store.read_current(
                expected=r_rev.decision.reference, frame=rf, reader=self.reader,
                lineage_ref=self.lineage.principal, now=21, verify=self.verify,
            )
        rec_f = self._frame(
            r1.reference, 'interp-history-receipt', self.interp_auth,
            policy_ref=self.interp_auth, execution=c1.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose=self.interp_store.RECOVER_PURPOSE, now=21,
        )
        self.assertTrue(self.interp_store.recover(
            command=c1, expected=r1.reference, frame=rec_f, reader=self.reader,
            lineage_ref=self.lineage.principal, now=21, verify=self.verify,
        ).historical)

    def test_skill_safety_consumes_b07_skill_and_blocks_tamper_cross_lineage_and_extra_table(self):
        c_cap = dc.seal_record(b07.RegisterCapabilityCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-b14-cap'), self.scope, self.cap_auth, self.lineage,
            'cap-b14', ('analyze', 'summarize'), True, True, 'req-b14-cap', 10,
        ), bd.CAPABILITY_GOV_FORMAT)
        ac, fc = self._auth(self.cap_store, c_cap, 'capability-register', 10)
        cap = self.cap_store.register_capability(
            selected=c_cap, observed=c_cap, authorization=ac, auth_frame=fc,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).entity
        c_skd = dc.seal_record(b07.RegisterSkillCommand(
            ref(bd.CAPABILITY_GOV_OWNER, 'cmd-b14-skd'), self.scope, self.cap_auth, self.lineage,
            'skill-b14', cap.reference, ('summarize',), 'req-b14-skd', 10,
        ), bd.CAPABILITY_GOV_FORMAT)
        askd, fskd = self._auth(self.cap_store, c_skd, 'skill-register', 10)
        skill_def = self.cap_store.register_skill(
            selected=c_skd, observed=c_skd, authorization=askd, auth_frame=fskd,
            lineage_ref=self.lineage.principal, now=10, verify=self.verify,
        ).entity

        scan_ev = ref('External Skill Scanner', 'skill-scan-1')

        # Allowed operations outside SkillDefinition rejected
        c_oob = dc.seal_record(sg.IssueSkillSafetyCommand(
            ref(sg.SKILL_SAFETY_OWNER, 'cmd-ss-oob'), self.scope, self.skill_auth, self.lineage,
            'ss-oob', skill_def.reference, scan_ev, ('analyze',), (), 'safe', 10, 80, 'req-ss-oob', 12,
        ), sg.SKILL_SAFETY_FORMAT)
        ao, fo = self._auth(self.skill_store, c_oob, 'skill-safety-issue', 12)
        sfo = self._frame(
            skill_def.reference, 'capgov-current-skill', self.cap_auth,
            policy_ref=self.skill_auth, execution=c_oob.reference,
            reader=self.skill_auth, lineage=self.lineage.principal, purpose='skill-safety-issue', now=12,
        )
        with self.assertRaisesRegex(ValueError, 'skillsafe-operations-out-of-scope'):
            self.skill_store.issue_decision(
                selected=c_oob, observed=c_oob,
                skill_definition=skill_def, skill_def_authority=self.cap_auth, skill_def_frame=sfo,
                authorization=ao, auth_frame=fo, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )

        # In-memory forged SkillDefinition keeping original reference rejected
        with self.assertRaisesRegex(ValueError, 'skillsafe-skill-def-input'):
            self.skill_store.issue_decision(
                selected=c_oob, observed=c_oob,
                skill_definition=replace(skill_def, declared_operations=('analyze', 'summarize')),
                skill_def_authority=self.cap_auth, skill_def_frame=sfo,
                authorization=ao, auth_frame=fo, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
            )

        # Valid SkillSafetyDecision
        c_ok = dc.seal_record(sg.IssueSkillSafetyCommand(
            ref(sg.SKILL_SAFETY_OWNER, 'cmd-ss-1'), self.scope, self.skill_auth, self.lineage,
            'ss-1', skill_def.reference, scan_ev, ('summarize',), (), 'safe', 10, 80, 'req-ss-1', 12,
        ), sg.SKILL_SAFETY_FORMAT)
        aok, fok = self._auth(self.skill_store, c_ok, 'skill-safety-issue', 12)
        sfok = self._frame(
            skill_def.reference, 'capgov-current-skill', self.cap_auth,
            policy_ref=self.skill_auth, execution=c_ok.reference,
            reader=self.skill_auth, lineage=self.lineage.principal, purpose='skill-safety-issue', now=12,
        )
        r_ok = self.skill_store.issue_decision(
            selected=c_ok, observed=c_ok,
            skill_definition=skill_def, skill_def_authority=self.cap_auth, skill_def_frame=sfok,
            authorization=aok, auth_frame=fok, lineage_ref=self.lineage.principal, now=12, verify=self.verify,
        )
        self.assertTrue(sg.skill_safety_valid(r_ok.decision))
        self.assertFalse(r_ok.skill_activated)

        # Cross-lineage read rejected
        xlin_f = self._frame(
            r_ok.decision.reference, 'skillsafe-current-decision', self.skill_auth,
            policy_ref=self.skill_auth, execution=r_ok.decision.reference,
            reader=self.reader, lineage=self.other_lineage.principal, purpose=self.skill_store.READ_PURPOSE, now=15,
        )
        with self.assertRaisesRegex(ValueError, 'skillsafe-read-selection'):
            self.skill_store.read_current(
                expected=r_ok.decision.reference, frame=xlin_f, reader=self.reader,
                lineage_ref=self.other_lineage.principal, now=15, verify=self.verify,
            )

        # Corrupt JSON & extra table rejected
        with self.assertRaisesRegex(ValueError, 'skillsafe-record-content'):
            self.skill_store._decode_event(b'{"format":"bad","kind":"x","command":{},"authorization":{},"extra":1}')

        conn = sqlite3.connect(self.root / 'skill_safety.sqlite')
        conn.execute('CREATE TABLE rogue (x INT)')
        conn.commit()
        conn.close()
        with self.assertRaisesRegex(ValueError, 'skillsafe-store-tables'):
            sg.SkillSafetyStore(
                self.root / 'skill_safety.sqlite',
                scope=self.scope, authority=self.skill_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
