from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from contract_subject_r36 import test_kernel_freeze_predecessors as pred_fixture
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.test_model import ref
from technical_accounting_r36 import common as acc

from . import eligibility_store as es


def seal_scan(record):
    return pred_fixture.seal(record, es.scan_digest)


def seal_elig(record):
    return pred_fixture.seal(record, es.eligibility_digest)


class ArtifactScanAndEligibilityTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.scan_path = self.root / 'scan.sqlite3'
        self.elig_path = self.root / 'eligibility.sqlite3'

        self.scope = ref('Artifact Governance Scope', 'art-scope-1')
        self.scan_auth = ref(es.SCAN_OWNER, 'bp03r3-scan-authority')
        self.elig_auth = ref(es.ELIGIBILITY_OWNER, 'bp02-elig-authority')
        self.dh_auth = ref(es.BP03R2_OWNER, 'bp03r2-dh-authority')
        self.bp03_issuer = ref(es.BP03_AUTH_OWNER, 'bp03-op-issuer')
        self.lineage_ref = ref(acc.LINEAGE_OWNER, 'lineage-cut-1')
        self.lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'ba-1'),
            ref(acc.LINEAGE_OWNER, 'ca-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.art_rev = ref('BP02 Artifact Authority', 'art-rev-1')
        self.policy_rev = ref('BP03R3 Policy Authority', 'scan-pol-v1')
        self.rule_rev = ref('BP03R3 Policy Authority', 'scan-rules-v1')
        self.profile_rev = ref('BP03R3 Policy Authority', 'scan-prof-v1')
        self.keys = {}

        self.scan_store = self.open_scan(create=True)
        self.elig_store = self.open_elig(create=True)

    def open_scan(self, *, create=False, lineage=None, path=None):
        return es.ArtifactScanStore(
            self.scan_path if path is None else path, scope=self.scope, authority=self.scan_auth,
            lineage=self.lineage if lineage is None else lineage, create=create,
        )

    def open_elig(self, *, create=False):
        return es.ArtifactEligibilityStore(
            self.elig_path, scope=self.scope, authority=self.elig_auth,
            scan_authority=self.scan_auth, data_handling_authority=self.dh_auth,
            lineage=self.lineage, create=create,
        )

    def frame(self, *, authority, execution, artifact, artifact_class, issuer, purpose, reader=None, now=20):
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(authority, self.scope, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref(es.BP03_AUTH_OWNER, 'bp03-policy')
        proof.reader = authority if reader is None else reader
        proof.lineage = self.lineage_ref
        proof.secrets, proof.store_by_class = {}, {}

        def policy_for(kind, signer):
            db = sqlite3.connect(':memory:', isolation_level=None)
            self.addCleanup(db.close)
            tag_id = f"{execution.digest.split(':')[1][:10]}-{artifact.digest.split(':')[1][:10]}"
            identity = f'{kind}-{execution.identity}-{tag_id}-policy'
            key = ref('Fixture Key Custodian', f'{kind}-{execution.identity}-{tag_id}-key')
            proof.secrets[key] = bytes([(len(self.keys) % 200) + 1]) * 32
            from evidence_trust_r36.model import TrustPolicy
            from evidence_trust_r36.policy_store import Change, PolicyStore
            policy = TrustPolicy(
                ref('BP05 Evidence Trust Authority', identity), kind, purpose, signer, 'fixture-hmac-sha256',
                key, ref('Fixture Key Custodian', f'{kind}-{execution.identity}-{tag_id}-ver'), proof.bp03,
                ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 90,
            )
            store = PolicyStore(db, identity=identity, artifact_class=kind, authority=proof.authority, create=True)
            change = Change('issue', 'issue', policy, None, 10, proof.authority,
                            ref('Fixture Authorization', 'issue'), proof.bp03)
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            return policy, store, checkpoint

        proof.policy_for = policy_for
        frame = proof.frame(artifact_class, artifact, execution, issuer)
        request = replace(frame.request, purpose=purpose,
                          reference=ref(frame.request.reference.owner, f'{artifact_class}-{execution.identity}-read'))
        handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 2,
                           reference=ref(frame.handling.reference.owner, f'{artifact_class}-{execution.identity}-h'))
        authorization = replace(
            frame.authorization, request=request, handling=handling.reference, observed_at=now, expires_at=now + 2,
            reference=ref(frame.authorization.reference.owner, f'{artifact_class}-{execution.identity}-a'),
        )
        cut = replace(frame.cut, observed_at=now, expires_at=now + 2)
        self.keys[(frame.policy.scope, frame.policy.key)] = proof.secrets[frame.policy.key]
        return replace(frame, request=request, cut=cut, handling=handling, selected_handling=handling,
                       authorization=authorization, selected_authorization=authorization)

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def scan_cmd(self, *, request='req-s1', dec_id='scan-1', outcome='passed', coverage=True,
                 unresolved=False, att_mismatch=False, timed_out=False, expected_prev=None,
                 now=20, valid_from=15, valid_until=60, purpose='deliver-artifact', art_rev=None,
                 content_digest='dg-bytes-1', byte_length=1024, representation='application-pdf',
                 closure='cls-1', lineage=None):
        return seal_scan(es.ArtifactScanCommand(
            ref(es.SCAN_OWNER, 'cmd-' + request), self.scope, self.scan_auth,
            self.lineage if lineage is None else lineage,
            dec_id, self.art_rev if art_rev is None else art_rev, content_digest, byte_length,
            representation, closure, purpose, self.policy_rev, self.rule_rev, self.profile_rev,
            ref('Scanner Attestation', 'att-1'), ref('BP03R3 ContentSafety', 'cs-1'),
            ref('BP03R3 InterpretationSafety', 'is-1'), ref(es.BP03R2_OWNER, 'pred-1'),
            coverage, unresolved, att_mismatch, timed_out, outcome, valid_from, valid_until,
            expected_prev, 'scan-reason', request, now,
        ))

    def scan_args(self, cmd, *, now=20):
        auth = pred_fixture.seal(es.ActionAuthorization(
            ref(es.BP03_AUTH_OWNER, 'sauth-' + cmd.request), self.bp03_issuer,
            cmd.reference, cmd.lineage, now, now + 2, 'allowed',
        ), lambda r: acc.content_digest(r, es.SCAN_FORMAT))
        auth_frame = self.frame(
            authority=self.scan_auth, execution=cmd.reference, artifact=auth.reference,
            artifact_class='scan-authorization', issuer=auth.issuer, purpose=es.SCAN_RECORD_PURPOSE, now=now,
        )
        return dict(
            selected=cmd, observed=cmd, authorization=auth, auth_frame=auth_frame,
            lineage_ref=self.lineage_ref, now=now, verify=self.verify,
        )

    def elig_args(self, *, scan_record, request='req-e1', elig_id='elig-1', outcome='eligible',
                  purpose='deliver-artifact', content_digest='dg-bytes-1', byte_length=1024,
                  representation='application-pdf', closure='cls-1', policy_rev=None, rule_rev=None,
                  profile_rev=None, dh_outcome='allowed', dh_purpose=None, dh_expires=None,
                  dh_lineage=None, dh_scan_ref=None, op_outcome='authorized', expected_prev=None,
                  now=22, art_rev=None, lineage=None):
        lin = self.lineage if lineage is None else lineage
        target_art = self.art_rev if art_rev is None else art_rev
        dh_rec = seal_elig(es.DataHandlingDecisionRecord(
            ref(es.BP03R2_OWNER, 'dh-' + request), self.dh_auth, target_art,
            purpose if dh_purpose is None else dh_purpose,
            scan_record.reference if dh_scan_ref is None else dh_scan_ref,
            lin if dh_lineage is None else dh_lineage, dh_outcome, now - 1,
            (now + 10) if dh_expires is None else dh_expires,
        ))
        cmd = seal_elig(es.EvaluateArtifactEligibilityCommand(
            ref(es.ELIGIBILITY_OWNER, 'cmd-' + request), self.scope, self.elig_auth, lin,
            elig_id, target_art, content_digest, byte_length, representation, closure, purpose,
            self.policy_rev if policy_rev is None else policy_rev,
            self.rule_rev if rule_rev is None else rule_rev,
            self.profile_rev if profile_rev is None else profile_rev,
            scan_record.reference, dh_rec.reference, outcome, expected_prev, 'elig-reason', request, now,
        ))
        auth = pred_fixture.seal(es.ActionAuthorization(
            ref(es.BP03_AUTH_OWNER, 'eauth-' + request), self.bp03_issuer, cmd.reference, lin, now, now + 2, op_outcome,
        ), lambda r: acc.content_digest(r, es.ELIGIBILITY_FORMAT))
        auth_frame = self.frame(
            authority=self.elig_auth, execution=cmd.reference, artifact=auth.reference,
            artifact_class='eligibility-authorization', issuer=auth.issuer,
            purpose=es.ELIGIBILITY_EVAL_PURPOSE, now=now,
        )
        scan_frame = self.frame(
            authority=self.elig_auth, execution=cmd.reference, artifact=scan_record.reference,
            artifact_class='artifact-scan-decision', issuer=self.scan_auth,
            purpose=es.ELIGIBILITY_EVAL_PURPOSE, now=now,
        )
        dh_frame = self.frame(
            authority=self.elig_auth, execution=cmd.reference, artifact=dh_rec.reference,
            artifact_class='data-handling-decision', issuer=self.dh_auth,
            purpose=es.ELIGIBILITY_EVAL_PURPOSE, now=now,
        )
        return dict(
            selected=cmd, observed=cmd, scan_record=scan_record, scan_frame=scan_frame,
            data_handling_record=dh_rec, data_handling_frame=dh_frame,
            authorization=auth, auth_frame=auth_frame, lineage_ref=self.lineage_ref,
            now=now, verify=self.verify,
        )

    def test_f5_f7_scan_guards_same_artifact_revisions_and_recovery(self):
        # F5: partial coverage, unresolved region, attestation mismatch, timeout, or bad window block 'passed'.
        for kwargs in (
            dict(coverage=False, request='req-partial'),
            dict(unresolved=True, request='req-unres'),
            dict(att_mismatch=True, request='req-att'),
            dict(timed_out=True, request='req-to'),
            dict(valid_until=20, request='req-exp'),
            dict(valid_from=25, request='req-future'),
        ):
            bad = self.scan_cmd(**kwargs)
            with self.assertRaisesRegex(ValueError, 'scan-insufficient-evidence-for-pass'):
                self.scan_store.record_scan_decision(**self.scan_args(bad))

        # Clean scan passes; receipt keeps all non-authority flags False.
        s1_cmd = self.scan_cmd(request='req-s1', dec_id='scan-1', now=20)
        s1_args = self.scan_args(s1_cmd, now=20)
        r_s1 = self.scan_store.record_scan_decision(**s1_args)
        self.assertEqual((r_s1.record.outcome, r_s1.record.reference.revision), ('passed', '1'))
        self.assertFalse(r_s1.artifact_identity_created or r_s1.promotion_created
                         or r_s1.eligibility_granted or r_s1.physical_delivery_performed
                         or r_s1.operation_authorized)
        self.assertEqual(self.scan_store.record_scan_decision(**s1_args), replace(r_s1, historical=True))
        # Replay with conflicting payload fails closed.
        with self.assertRaisesRegex(ValueError, 'scan-request-conflict'):
            self.scan_store.record_scan_decision(**self.scan_args(
                self.scan_cmd(request='req-s1', dec_id='scan-1-other', now=20), now=20,
            ))

        # P2-1: rev 2 of the SAME artifact identity coexists cleanly without deadlocking!
        art_rev2 = replace(self.art_rev, revision='2', digest='sha256:' + '2' * 64)
        s_rev2 = self.scan_store.record_scan_decision(**self.scan_args(
            self.scan_cmd(request='req-s-r2', dec_id='scan-r2', art_rev=art_rev2,
                          content_digest='dg-bytes-2', now=21),
            now=21,
        ))
        self.assertEqual(s_rev2.record.artifact_revision, art_rev2)

        # Cold reopen + protected read_current and recover on scan store.
        reader = ref('BP02 Consumer', 'scan-reader')
        s_rd_frame = self.frame(
            authority=self.scan_auth, execution=r_s1.record.reference, artifact=r_s1.record.reference,
            artifact_class='artifact-scan-current', issuer=self.scan_auth,
            purpose=es.SCAN_READ_PURPOSE, reader=reader, now=21,
        )
        self.assertEqual(
            self.open_scan().read_current(artifact_revision=self.art_rev, expected=r_s1.record.reference,
                                          frame=s_rd_frame, reader=reader, lineage_ref=self.lineage_ref,
                                          now=21, verify=self.verify),
            r_s1.record,
        )
        s_rec_frame = self.frame(
            authority=self.scan_auth, execution=s1_cmd.reference, artifact=r_s1.reference,
            artifact_class='artifact-scan-receipt', issuer=self.scan_auth,
            purpose=es.SCAN_RECOVER_PURPOSE, reader=reader, now=21,
        )
        self.assertEqual(
            self.open_scan().recover(command=s1_cmd, expected=r_s1.reference, frame=s_rec_frame,
                                     reader=reader, lineage_ref=self.lineage_ref, now=21, verify=self.verify),
            replace(r_s1, historical=True),
        )

        # F7: negative successor supersedes old passed head without rewriting history.
        s2_cmd = self.scan_cmd(request='req-s2', dec_id='scan-1', outcome='failed',
                               expected_prev=r_s1.record.reference, now=22)
        r_s2 = self.scan_store.record_scan_decision(**self.scan_args(s2_cmd, now=22))
        self.assertEqual((r_s2.record.outcome, r_s2.record.reference.revision), ('failed', '2'))
        with self.assertRaisesRegex(ValueError, 'scan-read-current'):
            self.open_scan().read_current(artifact_revision=self.art_rev, expected=r_s1.record.reference,
                                          frame=s_rd_frame, reader=reader, lineage_ref=self.lineage_ref,
                                          now=21, verify=self.verify)
        with self.assertRaisesRegex(ValueError, 'scan-stale-head'):
            self.scan_store.record_scan_decision(**self.scan_args(
                self.scan_cmd(request='req-s-stale', dec_id='scan-1', expected_prev=r_s1.record.reference, now=23),
                now=23,
            ))

    def test_f6_f8_eligibility_tamper_drift_data_handling_lineage_and_recovery(self):
        r_s1 = self.scan_store.record_scan_decision(**self.scan_args(self.scan_cmd(now=20), now=20))
        scan_rec = r_s1.record

        # F6 & F8: all subject/policy/purpose/data-handling/operation-auth drift & denial checks.
        for overrides, err_code in (
            (dict(content_digest='dg-transformed', request='req-d1'), 'eligibility-subject-drift'),
            (dict(byte_length=2048, request='req-d1b'), 'eligibility-subject-drift'),
            (dict(representation='image-png', request='req-d2'), 'eligibility-subject-drift'),
            (dict(closure='cls-repackaged', request='req-d3'), 'eligibility-subject-drift'),
            (dict(art_rev=replace(self.art_rev, revision='2', digest='sha256:' + '3' * 64), request='req-d3b'),
             'eligibility-subject-drift'),
            (dict(purpose='other-purpose', request='req-d4'), 'eligibility-purpose-mismatch'),
            (dict(policy_rev=ref('BP03R3 Policy Authority', 'scan-pol-v2'), request='req-d5'), 'eligibility-policy-drift'),
            (dict(rule_rev=ref('BP03R3 Policy Authority', 'scan-rules-v2'), request='req-d5b'), 'eligibility-policy-drift'),
            (dict(profile_rev=ref('BP03R3 Policy Authority', 'scan-prof-v2'), request='req-d5c'), 'eligibility-policy-drift'),
            (dict(dh_outcome='denied', request='req-d6'), 'eligibility-data-handling-denied'),
            (dict(dh_purpose='wrong-dh-purpose', request='req-d6b'), 'eligibility-data-handling-mismatch'),
            (dict(dh_expires=22, request='req-d6c'), 'eligibility-data-handling-expired'),
            (dict(op_outcome='denied', request='req-d7'), 'eligibility-operation-unauthorized'),
        ):
            with self.assertRaisesRegex(ValueError, err_code):
                self.elig_store.evaluate_eligibility(**self.elig_args(scan_record=scan_rec, **overrides))

        # F8: expired scan blocks 'eligible'; cross-Principal & cross-Tenant scan_record with valid cmd.lineage
        # directly hit _verify_scan_for_eligibility's eligibility-lineage-mismatch!
        with self.assertRaisesRegex(ValueError, 'eligibility-scan-expired'):
            self.elig_store.evaluate_eligibility(**self.elig_args(scan_record=scan_rec, request='req-exp', now=60))
        for bad_lin, tag in (
            (replace(self.lineage, principal=ref(acc.LINEAGE_OWNER, 'principal-other')), 'p'),
            (replace(self.lineage, tenant=ref(acc.LINEAGE_OWNER, 'tenant-other')), 't'),
        ):
            other_scan_store = self.open_scan(create=True, lineage=bad_lin, path=self.root / f'scan-{tag}.sqlite3')
            other_s = other_scan_store.record_scan_decision(**self.scan_args(
                self.scan_cmd(request='req-x-' + tag, dec_id='scan-x-' + tag, lineage=bad_lin, now=20), now=20,
            ))
            with self.assertRaisesRegex(ValueError, 'eligibility-lineage-mismatch'):
                self.elig_store.evaluate_eligibility(**self.elig_args(
                    scan_record=other_s.record, request='req-xlin-' + tag, now=22,
                ))

        # Valid eligibility decision succeeds while scan_rec is current, replays idempotently, and rejects conflicts.
        e1_args = self.elig_args(scan_record=scan_rec, request='req-e1', elig_id='elig-1', now=22)
        r_e1 = self.elig_store.evaluate_eligibility(**e1_args)
        self.assertEqual((r_e1.record.outcome, r_e1.record.reference.revision), ('eligible', '1'))
        self.assertFalse(r_e1.physical_delivery_performed or r_e1.commercial_fact_mutated
                         or r_e1.workspace_content_mutated or r_e1.scan_fact_mutated)
        self.assertEqual(self.elig_store.evaluate_eligibility(**e1_args), replace(r_e1, historical=True))
        with self.assertRaisesRegex(ValueError, 'eligibility-request-conflict'):
            self.elig_store.evaluate_eligibility(**self.elig_args(
                scan_record=scan_rec, request='req-e1', elig_id='elig-other', now=22,
            ))

        # Now supersede scan_rec with failed scan; failed scan blocks eligible AND P1-1 tampered scan_record
        # (keeping original reference + valid scan_frame while mutating outcome) fails closed!
        r_fail = self.scan_store.record_scan_decision(**self.scan_args(
            self.scan_cmd(request='req-s-fail', dec_id='scan-1', outcome='failed',
                          expected_prev=scan_rec.reference, now=23),
            now=23,
        ))
        with self.assertRaisesRegex(ValueError, 'eligibility-scan-not-passed'):
            self.elig_store.evaluate_eligibility(**self.elig_args(
                scan_record=r_fail.record, request='req-from-fail', elig_id='elig-1',
                expected_prev=r_e1.record.reference, now=23,
            ))
        tampered = replace(r_fail.record, outcome='passed')
        with self.assertRaisesRegex(ValueError, 'eligibility-scan-selection'):
            self.elig_store.evaluate_eligibility(**self.elig_args(
                scan_record=tampered, request='req-tampered', elig_id='elig-1',
                expected_prev=r_e1.record.reference, now=23,
            ))

        # Negative successor supersedes eligible without rewriting history; stale head fails closed.
        r_e2 = self.elig_store.evaluate_eligibility(**self.elig_args(
            scan_record=r_fail.record, request='req-e2', elig_id='elig-1', outcome='denied',
            expected_prev=r_e1.record.reference, now=23,
        ))
        self.assertEqual((r_e2.record.outcome, r_e2.record.reference.revision), ('denied', '2'))
        with self.assertRaisesRegex(ValueError, 'eligibility-stale-head'):
            self.elig_store.evaluate_eligibility(**self.elig_args(
                scan_record=r_fail.record, request='req-e-stale', elig_id='elig-1', outcome='denied',
                expected_prev=r_e1.record.reference, now=24,
            ))

        # Cold reopen read & recover on eligibility store.
        reader = ref('BP04 Delivery Consumer', 'elig-reader')
        rd_frame = self.frame(
            authority=self.elig_auth, execution=r_e2.record.reference, artifact=r_e2.record.reference,
            artifact_class='artifact-eligibility-current', issuer=self.elig_auth,
            purpose=es.ELIGIBILITY_READ_PURPOSE, reader=reader, now=24,
        )
        self.assertEqual(
            self.open_elig().read_current(artifact_revision=self.art_rev, expected=r_e2.record.reference,
                                          frame=rd_frame, reader=reader, lineage_ref=self.lineage_ref,
                                          now=24, verify=self.verify),
            r_e2.record,
        )
        rec_frame = self.frame(
            authority=self.elig_auth, execution=e1_args['observed'].reference, artifact=r_e1.reference,
            artifact_class='artifact-eligibility-receipt', issuer=self.elig_auth,
            purpose=es.ELIGIBILITY_RECOVER_PURPOSE, reader=reader, now=24,
        )
        self.assertEqual(
            self.open_elig().recover(command=e1_args['observed'], expected=r_e1.reference, frame=rec_frame,
                                     reader=reader, lineage_ref=self.lineage_ref, now=24, verify=self.verify),
            replace(r_e1, historical=True),
        )

        # Eligibility store outbox rollback + extra table fail-closed.
        with closing(sqlite3.connect(self.elig_path)) as db, db:
            db.execute("""CREATE TRIGGER fail_el_outbox AFTER INSERT ON outbox
                          WHEN NEW.sequence = 3 BEGIN SELECT RAISE(ABORT, 'el-outbox-fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'el-outbox-fault'):
            self.elig_store.evaluate_eligibility(**self.elig_args(
                scan_record=r_fail.record, request='req-e3', elig_id='elig-1', outcome='unresolved',
                expected_prev=r_e2.record.reference, now=25,
            ))
        with closing(sqlite3.connect(self.elig_path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (2,))
            db.execute('DROP TRIGGER fail_el_outbox')
            db.execute('CREATE TABLE rogue_el (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'eligibility-store-tables'):
            self.open_elig()

    def test_f7_concurrency_rollback_and_extra_table_on_both_stores(self):
        # Scan store concurrent expected-absence race: at most one wins.
        barrier1 = Barrier(2, timeout=5)

        def race_scan(tag):
            local = ArtifactScanAndEligibilityTest()
            local.setUp()
            try:
                local.scan_path = self.scan_path
                local.scan_store = local.open_scan()
                cmd = local.scan_cmd(request='race-' + tag, dec_id='scan-race-' + tag, now=20)
                args = local.scan_args(cmd, now=20)
                barrier1.wait()
                try:
                    return local.scan_store.record_scan_decision(**args).kind
                except ValueError as err:
                    return str(err)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(race_scan, ('a', 'b')))
        self.assertCountEqual(outcomes, ('artifact-scan-passed', 'scan-slot-occupied'))

        # Eligibility store concurrent expected-absence race: at most one wins.
        with es.open_sqlite_tx(self.scan_path.resolve().as_uri(), reason_prefix='scan') as db:
            _, by_art, _, _, _, _ = self.open_scan()._history(db)
        won_scan = by_art[self.art_rev]
        barrier2 = Barrier(2, timeout=5)

        def race_elig(tag):
            local = ArtifactScanAndEligibilityTest()
            local.setUp()
            try:
                local.elig_path = self.elig_path
                local.elig_store = local.open_elig()
                args = local.elig_args(scan_record=won_scan, request='erace-' + tag,
                                       elig_id='elig-race-' + tag, now=22)
                barrier2.wait()
                try:
                    return local.elig_store.evaluate_eligibility(**args).kind
                except ValueError as err:
                    return str(err)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            e_outcomes = tuple(pool.map(race_elig, ('a', 'b')))
        self.assertCountEqual(e_outcomes, ('artifact-eligibility-eligible', 'eligibility-slot-occupied'))

        # Scan store outbox fault rollback + extra table fail-closed.
        with closing(sqlite3.connect(self.scan_path)) as db, db:
            db.execute("""CREATE TRIGGER fail_sc_outbox AFTER INSERT ON outbox
                          WHEN NEW.sequence = 2 BEGIN SELECT RAISE(ABORT, 'sc-outbox-fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'sc-outbox-fault'):
            self.scan_store.record_scan_decision(**self.scan_args(
                self.scan_cmd(request='req-art2', dec_id='scan-2',
                              art_rev=ref('BP02 Artifact Authority', 'art-rev-2'), now=21),
                now=21,
            ))
        with closing(sqlite3.connect(self.scan_path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (1,))
            db.execute('DROP TRIGGER fail_sc_outbox')
            db.execute('CREATE TABLE rogue_sc (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'scan-store-tables'):
            self.open_scan()


if __name__ == '__main__':
    unittest.main()
