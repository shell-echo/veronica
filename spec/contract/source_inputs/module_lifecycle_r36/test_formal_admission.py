"""Tests for BP02 Formal Admission Authority store and B08 consumption guards (CT611)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hashlib
import hmac
from pathlib import Path
import secrets
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from data_handling_r36 import common as dhc
from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import (
    AuthorizationObservation,
    HandlingObservation,
    ReadRequest,
)
from evidence_trust_r36.model import Evidence, Ref, TrustCut, TrustPolicy, proof_message
from evidence_trust_r36.policy_store import Change, PolicyStore
from module_lifecycle_r36 import formal_admission_store as fa


def _ref(owner: str, identity: str, revision: str = '1') -> Ref:
    raw = f'{owner}|{identity}|{revision}'.encode('utf-8')
    return Ref(owner, identity, revision, 'sha256:' + hashlib.sha256(raw).hexdigest())


class FormalAdmissionStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db_path = self.root / 'bp02_formal_admission.sqlite'

        self.scope = _ref('BP02 Formal Admission Scope', 'fa-scope-1')
        self.authority = _ref(fa.FORMAL_ADMISSION_OWNER, 'bp02-fa-auth-1')
        self.bp03_issuer = _ref(dhc.BP03_AUTH_OWNER, 'bp03-issuer-1')
        self.freeze_ref = _ref(fa.KERNEL_FREEZE_OWNER, 'kfreeze-1')
        self.other_freeze_ref = _ref(fa.KERNEL_FREEZE_OWNER, 'kfreeze-2')
        self.gate_ref = _ref(fa.GATE_OWNER, 'gate-dec-1')
        self.lineage = dhc.DataLineage(
            _ref(dhc.LINEAGE_OWNER, 'biz-1'),
            _ref(dhc.LINEAGE_OWNER, 'client-1'),
            _ref(dhc.LINEAGE_OWNER, 'tenant-1'),
            _ref(dhc.LINEAGE_OWNER, 'principal-1'),
        )
        self.other_lineage = dhc.DataLineage(
            _ref(dhc.LINEAGE_OWNER, 'biz-2'),
            _ref(dhc.LINEAGE_OWNER, 'client-2'),
            _ref(dhc.LINEAGE_OWNER, 'tenant-2'),
            _ref(dhc.LINEAGE_OWNER, 'principal-2'),
        )
        self.keys = {}
        self.seq = 0
        self.store = fa.FormalAdmissionStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys.get((request.evidence.scope, key))
        if secret is None or method != 'fixture-hmac-sha256':
            return False
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def make_frame(self, *, artifact, artifact_class, issuer, execution, purpose, reader=None, now=20):
        self.seq += 1
        uid = f'fa{self.seq}'
        db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(db.close)
        policy_actor = _ref('BP05 Evidence Trust Authority', f'actor-{uid}')
        bp03_policy = _ref(dhc.BP03_AUTH_OWNER, f'bp03-{uid}')
        key = _ref('Fixture Key Custodian', f'key-{uid}')
        secret = secrets.token_bytes(32)
        policy = TrustPolicy(
            _ref('BP05 Evidence Trust Authority', f'pol-{uid}'),
            artifact_class, purpose, issuer, 'fixture-hmac-sha256',
            key, _ref('Fixture Key Custodian', f'ver-{uid}'), bp03_policy,
            _ref('BP05 Evidence Trust Authority', 'rev-rule'), 0, 100_000,
        )
        pstore = PolicyStore(db, identity=f'pol-{uid}', artifact_class=artifact_class, authority=policy_actor, create=True)
        change = Change('issue', 'issue', policy, None, 0, policy_actor, _ref('Fixture Auth', f'iss-{uid}'), bp03_policy)
        cp = pstore.apply(selected=change, observed=change).checkpoint
        evidence = Evidence(artifact, artifact_class, issuer, self.authority, self.scope, execution, purpose)
        req = ReadRequest(
            _ref('Fixture Runner', f'req-{uid}'),
            self.authority if reader is None else reader,
            self.lineage.principal,
            'verify-artifact-proof', purpose, 'proof-projection', 'local-runner',
            _ref('BP05 Assessment Environment Authority', 'env'),
            evidence, policy.verification, cp,
        )
        handling = HandlingObservation(_ref('Data Handling Authority', f'h-{uid}'), req, now, now + 5, 'allowed')
        authz = AuthorizationObservation(_ref(dhc.BP03_AUTH_OWNER, f'a-{uid}'), req, handling.reference, bp03_policy, now, now + 5, 'allowed')
        cut = TrustCut(policy.reference, policy.issuer, policy.key, policy.verification, bp03_policy,
                       policy.revocation, now, now + 5, 'current', 'current', 'allowed')
        tag = hmac.digest(secret, proof_message(policy, evidence), 'sha256')
        self.keys[(policy.scope, policy.key)] = secret
        return VerificationFrame(pstore, policy, evidence, evidence, cut, tag, req, handling, handling, authz, authz)

    def auth_pair(self, cmd, purpose, now=20):
        auth = dhc.seal_record(
            dhc.ActionAuthorization(
                _ref(dhc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
                self.bp03_issuer, cmd.reference, self.lineage, now, now + 50, 'allowed',
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        frame = self.make_frame(
            artifact=auth.reference, artifact_class=fa.FORMAL_ADMISSION_AUTH_CLASS,
            issuer=self.bp03_issuer, execution=cmd.reference, purpose=purpose, now=now,
        )
        return auth, frame

    def _issue_and_activate(self, *, adm_id, mod_ref, deps=(), freeze_ref=None, outcome='admitted', now=20, activate=True):
        c_iss = dhc.seal_record(
            fa.IssueFormalAdmissionCommand(
                reference=_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-iss-{adm_id}'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                admission_identity=adm_id, module_ref=mod_ref,
                kernel_freeze_ref=self.freeze_ref if freeze_ref is None else freeze_ref,
                gate_decision_ref=self.gate_ref, dependency_refs=deps,
                outcome=outcome, valid_from=10, expires_at=100, reason='gate-passed',
                request=f'req-iss-{adm_id}', issued_at=now,
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        ai, fi = self.auth_pair(c_iss, fa.ISSUE_ADMISSION_PURPOSE, now=now)
        r_iss = self.store.issue_formal_admission(
            selected=c_iss, observed=c_iss, authorization=ai, auth_frame=fi,
            lineage_ref=self.lineage.principal, now=now, verify=self.verify,
        )
        if not activate:
            return r_iss
        c_act = dhc.seal_record(
            fa.TransitionFormalLifecycleCommand(
                reference=_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-act-{adm_id}'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                admission_identity=adm_id, expected_previous=r_iss.entity.reference,
                target_state='active', reason='activate', request=f'req-act-{adm_id}', issued_at=now,
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        aa, fa_frame = self.auth_pair(c_act, fa.TRANSITION_LIFECYCLE_PURPOSE, now=now)
        return self.store.transition_formal_lifecycle(
            selected=c_act, observed=c_act, authorization=aa, auth_frame=fa_frame,
            lineage_ref=self.lineage.principal, now=now, verify=self.verify,
        )

    def test_admission_lifecycle_and_all_three_consumption_guards(self):
        mod_base = _ref('BP02 Module Registry', 'mod-base')
        mod_app = _ref('BP02 Module Registry', 'mod-app')

        # Self-dependency & duplicate dependency rejected fail-closed
        for bad_deps, req_tag in (((mod_base,), 'self'), ((mod_app, mod_app), 'dup')):
            bad_cmd = dhc.seal_record(
                fa.IssueFormalAdmissionCommand(
                    reference=_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-{req_tag}-dep'),
                    scope=self.scope, authority=self.authority, lineage=self.lineage,
                    admission_identity=f'adm-{req_tag}', module_ref=mod_base,
                    kernel_freeze_ref=self.freeze_ref, gate_decision_ref=self.gate_ref,
                    dependency_refs=bad_deps, outcome='admitted',
                    valid_from=10, expires_at=100, reason=req_tag, request=f'req-{req_tag}', issued_at=20,
                ),
                fa.FORMAL_ADMISSION_FORMAT,
            )
            as_, fs_ = self.auth_pair(bad_cmd, fa.ISSUE_ADMISSION_PURPOSE, now=20)
            with self.assertRaisesRegex(ValueError, 'formal-admission-command-scope'):
                self.store.issue_formal_admission(
                    selected=bad_cmd, observed=bad_cmd, authorization=as_, auth_frame=fs_,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # Rejected / unresolved outcomes cannot transition to active
        for bad_out in ('rejected', 'unresolved'):
            r_bad = self._issue_and_activate(
                adm_id=f'adm-{bad_out}', mod_ref=_ref('BP02 Module Registry', f'mod-{bad_out}'),
                outcome=bad_out, now=20, activate=False,
            )
            c_try = dhc.seal_record(
                fa.TransitionFormalLifecycleCommand(
                    reference=_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-try-{bad_out}'),
                    scope=self.scope, authority=self.authority, lineage=self.lineage,
                    admission_identity=f'adm-{bad_out}', expected_previous=r_bad.entity.reference,
                    target_state='active', reason='try-act', request=f'req-try-{bad_out}', issued_at=20,
                ),
                fa.FORMAL_ADMISSION_FORMAT,
            )
            at, ft = self.auth_pair(c_try, fa.TRANSITION_LIFECYCLE_PURPOSE, now=20)
            with self.assertRaisesRegex(ValueError, 'formal-admission-invalid-transition'):
                self.store.transition_formal_lifecycle(
                    selected=c_try, observed=c_try, authorization=at, auth_frame=ft,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # Issue + activate mod-base and mod-app (depends on mod-base)
        r_base = self._issue_and_activate(adm_id='adm-base', mod_ref=mod_base, deps=(), now=20, activate=True)
        r_app = self._issue_and_activate(adm_id='adm-app', mod_ref=mod_app, deps=(mod_base,), now=21, activate=True)
        self.assertFalse(
            r_base.kernel_frozen_by_store or r_base.formal_gate_executed
            or r_base.production_approved or r_base.public_extension_targets_created
        )
        with self.assertRaises((ValueError, TypeError)):
            replace(r_base, production_approved=True)

        # 1. verify_formal_admission_consumption
        c1 = fa.verify_formal_admission_consumption(
            r_app.entity, expected_module_ref=mod_app, expected_freeze_ref=self.freeze_ref,
            lineage=self.lineage, now=25,
        )
        self.assertTrue(c1['admitted'])
        self.assertFalse(c1['authoritative_writer_created'])
        with self.assertRaisesRegex(ValueError, 'formal-admission-freeze-mismatch'):
            fa.verify_formal_admission_consumption(
                r_app.entity, expected_module_ref=mod_app, expected_freeze_ref=self.other_freeze_ref,
                lineage=self.lineage, now=25,
            )

        # Malformed outcome/state combination (outcome='admitted', state='rejected') rejected fail-closed
        malformed_rec = dhc.seal_record(replace(r_app.entity, state='rejected'), fa.FORMAL_ADMISSION_FORMAT)
        with self.assertRaisesRegex(ValueError, 'formal-admission-record-invalid'):
            fa.verify_formal_admission_consumption(
                malformed_rec, expected_module_ref=mod_app, expected_freeze_ref=self.freeze_ref,
                lineage=self.lineage, now=25,
            )

        # 2. verify_formal_lifecycle_consumption (including invalid required_states element check)
        c2 = fa.verify_formal_lifecycle_consumption(r_app.entity, lineage=self.lineage, now=25)
        self.assertTrue(c2['consumable'])
        with self.assertRaisesRegex(ValueError, 'formal-lifecycle-window-inactive'):
            fa.verify_formal_lifecycle_consumption(r_app.entity, lineage=self.lineage, now=100)
        with self.assertRaisesRegex(ValueError, 'formal-lifecycle-consume-input'):
            fa.verify_formal_lifecycle_consumption(r_app.entity, required_states=('bogus',), lineage=self.lineage, now=25)

        # 3. verify_formal_activation_set_consumption: empty / duplicate module fail closed; closed acyclic set succeeds
        with self.assertRaisesRegex(ValueError, 'formal-activation-set-empty'):
            fa.verify_formal_activation_set_consumption((), lineage=self.lineage, now=25)
        with self.assertRaisesRegex(ValueError, 'formal-activation-set-duplicate-module'):
            fa.verify_formal_activation_set_consumption((r_base.entity, r_base.entity), lineage=self.lineage, now=25)
        aset = fa.verify_formal_activation_set_consumption((r_base.entity, r_app.entity), lineage=self.lineage, now=25)
        self.assertTrue(aset['activation_set_valid'])
        self.assertEqual(aset['module_identities'], ('mod-app', 'mod-base'))

        # Missing dependency fails closed
        with self.assertRaisesRegex(ValueError, 'formal-activation-set-missing-dependency'):
            fa.verify_formal_activation_set_consumption((r_app.entity,), lineage=self.lineage, now=25)

        # Directed cycle (A -> B -> A) fails closed
        mod_a = _ref('BP02 Module Registry', 'mod-cyc-a')
        mod_b = _ref('BP02 Module Registry', 'mod-cyc-b')
        r_a = self._issue_and_activate(adm_id='adm-cyc-a', mod_ref=mod_a, deps=(mod_b,), now=22, activate=True)
        r_b = self._issue_and_activate(adm_id='adm-cyc-b', mod_ref=mod_b, deps=(mod_a,), now=22, activate=True)
        with self.assertRaisesRegex(ValueError, 'formal-activation-set-cycle'):
            fa.verify_formal_activation_set_consumption((r_a.entity, r_b.entity), lineage=self.lineage, now=25)

        # Cross-freeze mixing in activation set fails closed
        r_other_frz = self._issue_and_activate(
            adm_id='adm-other-frz', mod_ref=_ref('BP02 Module Registry', 'mod-other-frz'),
            freeze_ref=self.other_freeze_ref, now=22, activate=True,
        )
        with self.assertRaisesRegex(ValueError, 'formal-activation-set-freeze-mismatch'):
            fa.verify_formal_activation_set_consumption((r_base.entity, r_other_frz.entity), lineage=self.lineage, now=25)

        # Deprecate -> revoke (terminal: cannot reactivate)
        c_dep = dhc.seal_record(
            fa.TransitionFormalLifecycleCommand(
                reference=_ref(fa.FORMAL_ADMISSION_OWNER, 'cmd-dep-app'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                admission_identity='adm-app', expected_previous=r_app.entity.reference,
                target_state='deprecated', reason='superseded', request='req-dep-app', issued_at=23,
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        ad, fd = self.auth_pair(c_dep, fa.TRANSITION_LIFECYCLE_PURPOSE, now=23)
        r_dep = self.store.transition_formal_lifecycle(
            selected=c_dep, observed=c_dep, authorization=ad, auth_frame=fd,
            lineage_ref=self.lineage.principal, now=23, verify=self.verify,
        )
        with self.assertRaisesRegex(ValueError, 'formal-lifecycle-state-blocked'):
            fa.verify_formal_lifecycle_consumption(r_dep.entity, lineage=self.lineage, now=25)

        c_rev = dhc.seal_record(
            fa.TransitionFormalLifecycleCommand(
                reference=_ref(fa.FORMAL_ADMISSION_OWNER, 'cmd-rev-app'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                admission_identity='adm-app', expected_previous=r_dep.entity.reference,
                target_state='revoked', reason='security-revoke', request='req-rev-app', issued_at=24,
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        ar, fr = self.auth_pair(c_rev, fa.TRANSITION_LIFECYCLE_PURPOSE, now=24)
        r_rev = self.store.transition_formal_lifecycle(
            selected=c_rev, observed=c_rev, authorization=ar, auth_frame=fr,
            lineage_ref=self.lineage.principal, now=24, verify=self.verify,
        )
        with self.assertRaisesRegex(ValueError, 'formal-admission-revoked'):
            fa.verify_formal_admission_consumption(
                r_rev.entity, expected_module_ref=mod_app, expected_freeze_ref=self.freeze_ref,
                lineage=self.lineage, now=25,
            )

        # Terminal revoked cannot reactivate
        c_react = dhc.seal_record(
            fa.TransitionFormalLifecycleCommand(
                reference=_ref(fa.FORMAL_ADMISSION_OWNER, 'cmd-react-app'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                admission_identity='adm-app', expected_previous=r_rev.entity.reference,
                target_state='active', reason='try-reactivate', request='req-react-app', issued_at=24,
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        areact, freact = self.auth_pair(c_react, fa.TRANSITION_LIFECYCLE_PURPOSE, now=24)
        with self.assertRaisesRegex(ValueError, 'formal-admission-invalid-transition'):
            self.store.transition_formal_lifecycle(
                selected=c_react, observed=c_react, authorization=areact, auth_frame=freact,
                lineage_ref=self.lineage.principal, now=24, verify=self.verify,
            )

        # Replay returns historical=True; conflict, time regression, tampered frame & cross-lineage_ref fail closed
        self.assertEqual(
            self.store.transition_formal_lifecycle(
                selected=c_rev, observed=c_rev, authorization=ar, auth_frame=fr,
                lineage_ref=self.lineage.principal, now=24, verify=self.verify,
            ),
            replace(r_rev, historical=True),
        )
        c_conf = dhc.seal_record(
            fa.TransitionFormalLifecycleCommand(
                reference=_ref(fa.FORMAL_ADMISSION_OWNER, 'cmd-rev-conf'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                admission_identity='adm-app', expected_previous=r_dep.entity.reference,
                target_state='revoked', reason='other-reason', request='req-rev-app', issued_at=24,
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        aconf, fconf = self.auth_pair(c_conf, fa.TRANSITION_LIFECYCLE_PURPOSE, now=24)
        with self.assertRaisesRegex(ValueError, 'formal-admission-request-conflict'):
            self.store.transition_formal_lifecycle(
                selected=c_conf, observed=c_conf, authorization=aconf, auth_frame=fconf,
                lineage_ref=self.lineage.principal, now=24, verify=self.verify,
            )
        c_past = dhc.seal_record(
            fa.TransitionFormalLifecycleCommand(
                reference=_ref(fa.FORMAL_ADMISSION_OWNER, 'cmd-rev-past'),
                scope=self.scope, authority=self.authority, lineage=self.lineage,
                admission_identity='adm-base', expected_previous=r_base.entity.reference,
                target_state='deprecated', reason='past', request='req-rev-past', issued_at=23,
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        apast, fpast = self.auth_pair(c_past, fa.TRANSITION_LIFECYCLE_PURPOSE, now=24)
        with self.assertRaisesRegex(ValueError, 'formal-admission-time-regression'):
            self.store.transition_formal_lifecycle(
                selected=c_past, observed=c_past, authorization=apast, auth_frame=fpast,
                lineage_ref=self.lineage.principal, now=24, verify=self.verify,
            )
        bad_tag = bytes([fr.tag[0] ^ 0xFF]) + fr.tag[1:]
        with self.assertRaisesRegex(ValueError, 'evidence-proof-unverified'):
            self.store.transition_formal_lifecycle(
                selected=c_rev, observed=c_rev, authorization=ar, auth_frame=replace(fr, tag=bad_tag),
                lineage_ref=self.lineage.principal, now=24, verify=self.verify,
            )
        with self.assertRaisesRegex(ValueError, 'formal-admission-lineage-mismatch'):
            self.store.transition_formal_lifecycle(
                selected=c_rev, observed=c_rev, authorization=ar, auth_frame=fr,
                lineage_ref=self.other_lineage.principal, now=24, verify=self.verify,
            )

        # Cold reopen + read_current + recover
        reopened = fa.FormalAdmissionStore(
            self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
        )
        reader = _ref('Consumer Authority', 'reader-1')
        rf = self.make_frame(
            artifact=r_rev.entity.reference, artifact_class='formal-admission-current',
            issuer=self.authority, execution=r_rev.entity.reference,
            purpose=fa.READ_CURRENT_PURPOSE, reader=reader, now=25,
        )
        self.assertEqual(
            reopened.read_current(expected=r_rev.entity.reference, frame=rf, reader=reader,
                                  lineage_ref=self.lineage.principal, now=25, verify=self.verify),
            r_rev.entity,
        )
        recf = self.make_frame(
            artifact=r_rev.reference, artifact_class='formal-admission-history-event',
            issuer=self.authority, execution=c_rev.reference,
            purpose=fa.RECOVER_PURPOSE, reader=reader, now=25,
        )
        self.assertEqual(
            reopened.recover(command=c_rev, expected=r_rev.reference, frame=recf, reader=reader,
                             lineage_ref=self.lineage.principal, now=25, verify=self.verify),
            replace(r_rev, historical=True),
        )

    def test_concurrent_transition_race_and_on_disk_tamper_fail_closed(self):
        r_iss = self._issue_and_activate(
            adm_id='adm-race', mod_ref=_ref('BP02 Module Registry', 'mod-race'), now=20, activate=False,
        )
        barrier = Barrier(2, timeout=5)

        def race(idx):
            local = FormalAdmissionStoreTest()
            local.setUp()
            try:
                local.db_path = self.db_path
                local.store = fa.FormalAdmissionStore(
                    self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
                )
                cmd = dhc.seal_record(
                    fa.TransitionFormalLifecycleCommand(
                        reference=_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-race-{idx}'),
                        scope=self.scope, authority=self.authority, lineage=self.lineage,
                        admission_identity='adm-race', expected_previous=r_iss.entity.reference,
                        target_state='active', reason='race', request=f'req-race-{idx}', issued_at=21,
                    ),
                    fa.FORMAL_ADMISSION_FORMAT,
                )
                a, f = local.auth_pair(cmd, fa.TRANSITION_LIFECYCLE_PURPOSE, now=21)
                barrier.wait()
                try:
                    return local.store.transition_formal_lifecycle(
                        selected=cmd, observed=cmd, authorization=a, auth_frame=f,
                        lineage_ref=self.lineage.principal, now=21, verify=local.verify,
                    ).kind
                except ValueError as exc:
                    return str(exc)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(race, (1, 2)))
        self.assertCountEqual(outcomes, ('formal-lifecycle-active', 'formal-admission-stale-previous'))

        with closing(sqlite3.connect(self.db_path)) as db:
            db.execute("UPDATE events SET content = X'bad0' WHERE sequence = 1")
            db.commit()
        with self.assertRaisesRegex(ValueError, 'formal-admission-record-content'):
            fa.FormalAdmissionStore(
                self.db_path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
