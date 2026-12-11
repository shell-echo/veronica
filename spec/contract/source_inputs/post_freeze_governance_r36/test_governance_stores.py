"""Dual-Python tests for r36 B20 three independent SQLite authority stores."""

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

from post_freeze_governance_r36 import governance_stores as gs


DIGEST_A = 'sha256:' + ('a' * 64)
DIGEST_B = 'sha256:' + ('b' * 64)


class B20PostFreezeGovernanceStoresTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keys = {}
        self.seq = 0
        self.scope = ref('Scope Authority', 'scope-b20-1')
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
        self.compat_auth = ref(gs.COMPAT_OWNER, 'compat-auth-1')
        self.eval_auth = ref(gs.EVAL_OWNER, 'eval-auth-1')
        self.prod_auth = ref(gs.PROD_GOV_OWNER, 'prod-auth-1')
        self.bp03_issuer = ref(dc.BP03_AUTH_OWNER, 'bp03-issuer-b20')
        self.reader = ref('Governance Consumer', 'gov-consumer-1')

        self.subject_ref = ref('BP05 Contract Subject Authority', 'contract-r36-v1')
        self.freeze_ref = ref(gs.KERNEL_FREEZE_OWNER, 'freeze-dec-1')
        self.env_ref = ref('BP05 Assessment Environment Authority', 'env-r36-1')
        self.witness_ref = ref('BP05 Witness Execution Authority', 'witness-ev-1')

        self.compat_store = gs.CompatibilityEvolutionStore(
            self.root / 'compat.sqlite',
            scope=self.scope, authority=self.compat_auth, lineage=self.lineage, create=True,
        )
        self.eval_store = gs.ScenarioEvaluationStore(
            self.root / 'eval.sqlite',
            scope=self.scope, authority=self.eval_auth, lineage=self.lineage, create=True,
        )
        self.prod_store = gs.ProductionGovernanceStore(
            self.root / 'prod.sqlite',
            scope=self.scope, authority=self.prod_auth, lineage=self.lineage, create=True,
        )

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def _frame(self, artifact: Ref, artifact_class: str, issuer: Ref, *, policy_ref: Ref,
               execution: Ref, reader: Ref, lineage: Ref, purpose: str, now: int):
        self.seq += 1
        uid = f'b20f{self.seq}'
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

    def _assert_negative_maturity(self, receipt: gs.PostFreezeGovernanceReceipt):
        self.assertFalse(receipt.kernel_frozen)
        self.assertFalse(receipt.formal_gate_executed)
        self.assertFalse(receipt.deployment_executed)
        self.assertFalse(receipt.production_ready)
        self.assertFalse(receipt.production_approved)

    def test_three_stores_positive_chain_reopen_idempotency_and_revoke(self):
        # 1. Compatibility assessment
        c_cmd = gs.IssueCompatibilityCommand(
            reference=ref('Caller', 'cmd-compat-1'),
            request='req-compat-1',
            scope=self.scope,
            authority=self.compat_auth,
            lineage=self.lineage,
            assessment_identity='compat-1',
            subject_ref=self.subject_ref,
            source_version='v1.0.0',
            target_version='v2.0.0',
            source_digest=DIGEST_A,
            target_digest=DIGEST_B,
            deprecation_window_days=90,
            all_registered_consumers_migrated=True,
            sunset_eligible=True,
            breaking_changes=('removed-legacy-field',),
            outcome='migration_required',
            valid_from=10,
            expires_at=500,
            issued_at=20,
        )
        c_auth, c_frame = self._auth(self.compat_store, c_cmd, 'bp05-compatibility-issue', 20)
        c_rcpt = self.compat_store.issue_assessment(
            selected=c_cmd, observed=c_cmd, authorization=c_auth, auth_frame=c_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertFalse(c_rcpt.historical)
        self._assert_negative_maturity(c_rcpt)
        self.assertTrue(gs.compatibility_assessment_valid(c_rcpt.entity))

        # Idempotent retry & conflict
        c_retry = self.compat_store.issue_assessment(
            selected=c_cmd, observed=c_cmd, authorization=c_auth, auth_frame=c_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        )
        self.assertTrue(c_retry.historical)
        self.assertEqual(c_retry.reference, c_rcpt.reference)
        c_conflict = replace(c_cmd, deprecation_window_days=120)
        with self.assertRaisesRegex(ValueError, 'compat-evolution-request-conflict'):
            self.compat_store.issue_assessment(
                selected=c_conflict, observed=c_conflict, authorization=c_auth, auth_frame=c_frame,
                lineage_ref=self.lineage.principal, now=20, verify=self.verify,
            )

        # 2. Scenario evaluation
        e_cmd = gs.IssueEvaluationCommand(
            reference=ref('Caller', 'cmd-eval-1'),
            request='req-eval-1',
            scope=self.scope,
            authority=self.eval_auth,
            lineage=self.lineage,
            evaluation_identity='eval-1',
            subject_ref=self.subject_ref,
            freeze_decision_ref=self.freeze_ref,
            environment_ref=self.env_ref,
            witness_evidence_ref=self.witness_ref,
            evaluation_scope='scenario_product_evaluation',
            executed_cases=12,
            failed_cases=0,
            unresolved_cases=0,
            blocking_findings=(),
            outcome='passed',
            valid_from=10,
            expires_at=500,
            issued_at=25,
        )
        e_auth, e_frame = self._auth(self.eval_store, e_cmd, 'bp05-evaluation-issue', 25)
        e_rcpt = self.eval_store.issue_evaluation(
            selected=e_cmd, observed=e_cmd, authorization=e_auth, auth_frame=e_frame,
            lineage_ref=self.lineage.principal, now=25, verify=self.verify,
        )
        self.assertFalse(e_rcpt.historical)
        self._assert_negative_maturity(e_rcpt)
        self.assertTrue(gs.evaluation_decision_valid(e_rcpt.entity))

        # 3. Production governance consuming verified evaluation & compatibility
        p_cmd = gs.IssueProductionQualificationCommand(
            reference=ref('Caller', 'cmd-prod-1'),
            request='req-prod-1',
            scope=self.scope,
            authority=self.prod_auth,
            lineage=self.lineage,
            qualification_identity='qual-1',
            stage='deployment_qualification',
            subject_ref=self.subject_ref,
            freeze_decision_ref=self.freeze_ref,
            evaluation_ref=e_rcpt.entity.reference,
            compatibility_ref=c_rcpt.entity.reference,
            open_blockers=(),
            outcome='qualified',
            valid_from=10,
            expires_at=500,
            issued_at=30,
        )
        p_auth, p_frame = self._auth(self.prod_store, p_cmd, 'bp05-production-gov-issue', 30)
        p_rcpt = self.prod_store.issue_qualification(
            selected=p_cmd, observed=p_cmd,
            evaluation=e_rcpt.entity, compatibility=c_rcpt.entity,
            authorization=p_auth, auth_frame=p_frame,
            lineage_ref=self.lineage.principal, now=30, verify=self.verify,
        )
        self.assertFalse(p_rcpt.historical)
        self._assert_negative_maturity(p_rcpt)
        self.assertTrue(gs.production_qualification_valid(p_rcpt.entity))

        # 4. Restart / reopen (create=False) for all three stores
        reopened_compat = gs.CompatibilityEvolutionStore(
            self.root / 'compat.sqlite',
            scope=self.scope, authority=self.compat_auth, lineage=self.lineage, create=False,
        )
        reopened_eval = gs.ScenarioEvaluationStore(
            self.root / 'eval.sqlite',
            scope=self.scope, authority=self.eval_auth, lineage=self.lineage, create=False,
        )
        reopened_prod = gs.ProductionGovernanceStore(
            self.root / 'prod.sqlite',
            scope=self.scope, authority=self.prod_auth, lineage=self.lineage, create=False,
        )
        for store, target_kind, rec_ref, read_purpose in (
            (reopened_compat, 'compatibility', c_rcpt.entity.reference, 'bp05-compatibility-current-read'),
            (reopened_eval, 'evaluation', e_rcpt.entity.reference, 'bp05-evaluation-current-read'),
            (reopened_prod, 'qualification', p_rcpt.entity.reference, 'bp05-production-gov-current-read'),
        ):
            r_frame = self._frame(
                rec_ref, store.PREFIX + '-current-' + target_kind, store._authority,
                policy_ref=store._authority, execution=rec_ref,
                reader=self.reader, lineage=self.lineage.principal, purpose=read_purpose, now=50,
            )
            got = store.read_current(
                target_kind=target_kind, expected=rec_ref, frame=r_frame,
                reader=self.reader, lineage_ref=self.lineage.principal, now=50, verify=self.verify,
            )
            self.assertEqual(got.reference, rec_ref)

            # Expired read fails closed
            exp_frame = self._frame(
                rec_ref, store.PREFIX + '-current-' + target_kind, store._authority,
                policy_ref=store._authority, execution=rec_ref,
                reader=self.reader, lineage=self.lineage.principal, purpose=read_purpose, now=500,
            )
            with self.assertRaisesRegex(ValueError, store.PREFIX + '-expired'):
                store.read_current(
                    target_kind=target_kind, expected=rec_ref, frame=exp_frame,
                    reader=self.reader, lineage_ref=self.lineage.principal, now=500, verify=self.verify,
                )

        # Recover on reopened production store
        rec_frame = self._frame(
            p_rcpt.reference, reopened_prod.PREFIX + '-history-receipt', self.prod_auth,
            policy_ref=self.prod_auth, execution=p_cmd.reference,
            reader=self.reader, lineage=self.lineage.principal, purpose='bp05-production-gov-recover', now=50,
        )
        recovered = reopened_prod.recover(
            command=p_cmd, expected=p_rcpt.reference, frame=rec_frame,
            reader=self.reader, lineage_ref=self.lineage.principal, now=50, verify=self.verify,
        )
        self.assertTrue(recovered.historical)
        self.assertEqual(recovered.entity, p_rcpt.entity)

        # 5. Revoke on all three blocks current read and double revoke
        for store, revoke_fn, cmd_cls, id_field, identity, prev_ref, target_kind, purpose, read_purpose in (
            (
                reopened_compat, reopened_compat.revoke_assessment, gs.RevokeCompatibilityCommand,
                'assessment_identity', 'compat-1', c_rcpt.entity.reference, 'compatibility',
                'bp05-compatibility-revoke', 'bp05-compatibility-current-read',
            ),
            (
                reopened_eval, reopened_eval.revoke_evaluation, gs.RevokeEvaluationCommand,
                'evaluation_identity', 'eval-1', e_rcpt.entity.reference, 'evaluation',
                'bp05-evaluation-revoke', 'bp05-evaluation-current-read',
            ),
            (
                reopened_prod, reopened_prod.revoke_qualification, gs.RevokeProductionQualificationCommand,
                'qualification_identity', 'qual-1', p_rcpt.entity.reference, 'qualification',
                'bp05-production-gov-revoke', 'bp05-production-gov-current-read',
            ),
        ):
            r_cmd = cmd_cls(**{
                'reference': ref('Caller', f'cmd-rev-{identity}'),
                'request': f'req-rev-{identity}',
                'scope': self.scope,
                'authority': store._authority,
                'lineage': self.lineage,
                id_field: identity,
                'expected_previous': prev_ref,
                'reason': 'superseded-by-audit',
                'issued_at': 60,
            })
            r_auth, r_frame = self._auth(store, r_cmd, purpose, 60)
            rev_rcpt = revoke_fn(
                selected=r_cmd, observed=r_cmd, authorization=r_auth, auth_frame=r_frame,
                lineage_ref=self.lineage.principal, now=60, verify=self.verify,
            )
            self.assertTrue(rev_rcpt.entity.revoked)
            rd_frame = self._frame(
                rev_rcpt.entity.reference, store.PREFIX + '-current-' + target_kind, store._authority,
                policy_ref=store._authority, execution=rev_rcpt.entity.reference,
                reader=self.reader, lineage=self.lineage.principal, purpose=read_purpose, now=70,
            )
            with self.assertRaisesRegex(ValueError, store.PREFIX + '-revoked'):
                store.read_current(
                    target_kind=target_kind, expected=rev_rcpt.entity.reference, frame=rd_frame,
                    reader=self.reader, lineage_ref=self.lineage.principal, now=70, verify=self.verify,
                )
            r_cmd2 = cmd_cls(**{
                'reference': ref('Caller', f'cmd-rev2-{identity}'),
                'request': f'req-rev2-{identity}',
                'scope': self.scope,
                'authority': store._authority,
                'lineage': self.lineage,
                id_field: identity,
                'expected_previous': rev_rcpt.entity.reference,
                'reason': 'second-revoke',
                'issued_at': 75,
            })
            r_auth2, r_frame2 = self._auth(store, r_cmd2, purpose, 75)
            with self.assertRaisesRegex(ValueError, store.PREFIX + '-already-revoked'):
                revoke_fn(
                    selected=r_cmd2, observed=r_cmd2, authorization=r_auth2, auth_frame=r_frame2,
                    lineage_ref=self.lineage.principal, now=75, verify=self.verify,
                )

    def test_negative_domain_rules_tamper_lineage_and_corruption(self):
        # Compatibility negative rules
        bad_compat_cases = [
            dict(deprecation_window_days=89),
            dict(deprecation_window_days=True),
            dict(target_version='v1.0.0', target_digest=DIGEST_B, breaking_changes=()),
            dict(breaking_changes=('removed-op',), outcome='compatible'),
            dict(all_registered_consumers_migrated=False, sunset_eligible=True),
            dict(outcome='breaking_blocked', sunset_eligible=True),
        ]
        for idx, overrides in enumerate(bad_compat_cases):
            base = dict(
                reference=ref('Caller', f'cmd-bad-c-{idx}'),
                request=f'req-bad-c-{idx}',
                scope=self.scope,
                authority=self.compat_auth,
                lineage=self.lineage,
                assessment_identity=f'bad-compat-{idx}',
                subject_ref=self.subject_ref,
                source_version='v1.0.0',
                target_version='v2.0.0',
                source_digest=DIGEST_A,
                target_digest=DIGEST_B,
                deprecation_window_days=90,
                all_registered_consumers_migrated=True,
                sunset_eligible=False,
                breaking_changes=(),
                outcome='compatible',
                valid_from=10,
                expires_at=500,
                issued_at=20,
            )
            base.update(overrides)
            cmd = gs.IssueCompatibilityCommand(**base)
            auth, frame = self._auth(self.compat_store, cmd, 'bp05-compatibility-issue', 20)
            with self.assertRaisesRegex(ValueError, 'compat-evolution-command-scope'):
                self.compat_store.issue_assessment(
                    selected=cmd, observed=cmd, authorization=auth, auth_frame=frame,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # Evaluation negative rules
        bad_eval_cases = [
            dict(executed_cases=0, outcome='passed'),
            dict(executed_cases=True, outcome='passed'),
            dict(failed_cases=1, outcome='passed'),
            dict(blocking_findings=('f1',), outcome='passed'),
            dict(executed_cases=1, failed_cases=2, outcome='failed'),
            dict(freeze_decision_ref=ref('Fake Freeze Owner', 'f-1')),
            dict(witness_evidence_ref=ref(gs.EVAL_OWNER, 'self-witness')),
        ]
        for idx, overrides in enumerate(bad_eval_cases):
            base = dict(
                reference=ref('Caller', f'cmd-bad-e-{idx}'),
                request=f'req-bad-e-{idx}',
                scope=self.scope,
                authority=self.eval_auth,
                lineage=self.lineage,
                evaluation_identity=f'bad-eval-{idx}',
                subject_ref=self.subject_ref,
                freeze_decision_ref=self.freeze_ref,
                environment_ref=self.env_ref,
                witness_evidence_ref=self.witness_ref,
                evaluation_scope='scenario_product_evaluation',
                executed_cases=5,
                failed_cases=0,
                unresolved_cases=0,
                blocking_findings=(),
                outcome='passed',
                valid_from=10,
                expires_at=500,
                issued_at=20,
            )
            base.update(overrides)
            cmd = gs.IssueEvaluationCommand(**base)
            auth, frame = self._auth(self.eval_store, cmd, 'bp05-evaluation-issue', 20)
            with self.assertRaisesRegex(ValueError, 'scenario-evaluation-command-scope'):
                self.eval_store.issue_evaluation(
                    selected=cmd, observed=cmd, authorization=auth, auth_frame=frame,
                    lineage_ref=self.lineage.principal, now=20, verify=self.verify,
                )

        # Issue valid compat + failed eval for ProductionGovernance negative checks
        c_cmd = gs.IssueCompatibilityCommand(
            reference=ref('Caller', 'cmd-c-ok'),
            request='req-c-ok',
            scope=self.scope,
            authority=self.compat_auth,
            lineage=self.lineage,
            assessment_identity='c-ok',
            subject_ref=self.subject_ref,
            source_version='v1.0.0',
            target_version='v1.1.0',
            source_digest=DIGEST_A,
            target_digest=DIGEST_B,
            deprecation_window_days=90,
            all_registered_consumers_migrated=True,
            sunset_eligible=False,
            breaking_changes=(),
            outcome='compatible',
            valid_from=10,
            expires_at=100,
            issued_at=20,
        )
        c_auth, c_frame = self._auth(self.compat_store, c_cmd, 'bp05-compatibility-issue', 20)
        c_rec = self.compat_store.issue_assessment(
            selected=c_cmd, observed=c_cmd, authorization=c_auth, auth_frame=c_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        ).entity

        e_cmd = gs.IssueEvaluationCommand(
            reference=ref('Caller', 'cmd-e-fail'),
            request='req-e-fail',
            scope=self.scope,
            authority=self.eval_auth,
            lineage=self.lineage,
            evaluation_identity='e-fail',
            subject_ref=self.subject_ref,
            freeze_decision_ref=self.freeze_ref,
            environment_ref=self.env_ref,
            witness_evidence_ref=self.witness_ref,
            evaluation_scope='scenario_product_evaluation',
            executed_cases=5,
            failed_cases=1,
            unresolved_cases=0,
            blocking_findings=('p1-regression',),
            outcome='failed',
            valid_from=10,
            expires_at=100,
            issued_at=20,
        )
        e_auth, e_frame = self._auth(self.eval_store, e_cmd, 'bp05-evaluation-issue', 20)
        e_failed = self.eval_store.issue_evaluation(
            selected=e_cmd, observed=e_cmd, authorization=e_auth, auth_frame=e_frame,
            lineage_ref=self.lineage.principal, now=20, verify=self.verify,
        ).entity

        # 1. qualified when eval failed
        p_cmd1 = gs.IssueProductionQualificationCommand(
            reference=ref('Caller', 'cmd-p-eval-fail'),
            request='req-p-eval-fail',
            scope=self.scope,
            authority=self.prod_auth,
            lineage=self.lineage,
            qualification_identity='q-eval-fail',
            stage='deployment_qualification',
            subject_ref=self.subject_ref,
            freeze_decision_ref=self.freeze_ref,
            evaluation_ref=e_failed.reference,
            compatibility_ref=c_rec.reference,
            open_blockers=(),
            outcome='qualified',
            valid_from=10,
            expires_at=100,
            issued_at=30,
        )
        p_auth1, p_frame1 = self._auth(self.prod_store, p_cmd1, 'bp05-production-gov-issue', 30)
        with self.assertRaisesRegex(ValueError, 'production-governance-qualified-requires-eval-passed'):
            self.prod_store.issue_qualification(
                selected=p_cmd1, observed=p_cmd1, evaluation=e_failed, compatibility=c_rec,
                authorization=p_auth1, auth_frame=p_frame1,
                lineage_ref=self.lineage.principal, now=30, verify=self.verify,
            )

        # 2. in-memory tampered evaluation rejected
        tampered_eval = replace(e_failed, outcome='passed', failed_cases=0, blocking_findings=())
        with self.assertRaisesRegex(ValueError, 'production-governance-eval-invalid'):
            self.prod_store.issue_qualification(
                selected=p_cmd1, observed=p_cmd1, evaluation=tampered_eval, compatibility=c_rec,
                authorization=p_auth1, auth_frame=p_frame1,
                lineage_ref=self.lineage.principal, now=30, verify=self.verify,
            )

        # 3. qualified with open_blockers rejected
        p_cmd2 = replace(
            p_cmd1,
            reference=ref('Caller', 'cmd-p-block'),
            request='req-p-block',
            qualification_identity='q-block',
            open_blockers=('missing-gate',),
            outcome='not_qualified',
        )
        p_cmd2_bad = replace(p_cmd2, outcome='qualified')
        p_auth2, p_frame2 = self._auth(self.prod_store, p_cmd2_bad, 'bp05-production-gov-issue', 30)
        with self.assertRaisesRegex(ValueError, 'production-governance-qualified-requires-eval-passed'):
            self.prod_store.issue_qualification(
                selected=p_cmd2_bad, observed=p_cmd2_bad, evaluation=e_failed, compatibility=c_rec,
                authorization=p_auth2, auth_frame=p_frame2,
                lineage_ref=self.lineage.principal, now=30, verify=self.verify,
            )

        # 4. cross-lineage rejected
        p_auth_other, p_frame_other = self._auth(
            self.prod_store, p_cmd2, 'bp05-production-gov-issue', 30, lineage=self.other_lineage
        )
        with self.assertRaisesRegex(ValueError, 'production-governance-command-selection'):
            self.prod_store.issue_qualification(
                selected=p_cmd2, observed=p_cmd2, evaluation=e_failed, compatibility=c_rec,
                authorization=p_auth_other, auth_frame=p_frame_other,
                lineage_ref=self.other_lineage.principal, now=30, verify=self.verify,
            )

        # 5. Extra tampered table rejected on reopen
        conn = sqlite3.connect(self.root / 'compat.sqlite')
        try:
            conn.execute('CREATE TABLE rogue (id INTEGER)')
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'compat-evolution-store-tables'):
            gs.CompatibilityEvolutionStore(
                self.root / 'compat.sqlite',
                scope=self.scope, authority=self.compat_auth, lineage=self.lineage, create=False,
            )


if __name__ == '__main__':
    unittest.main()
