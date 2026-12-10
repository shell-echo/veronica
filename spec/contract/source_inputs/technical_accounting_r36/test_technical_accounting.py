from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from contract_subject_r36 import test_kernel_freeze_decision_store as decision_fixture
from contract_subject_r36 import test_kernel_freeze_predecessors as pred_fixture
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.test_model import ref

from . import budget_settlement_store as bs
from . import common as acc
from . import usage_store as us


def seal_usage(record):
    return pred_fixture.seal(record, us.usage_digest)


def seal_budget(record):
    return pred_fixture.seal(record, bs.budget_digest)


def seal_settlement(record):
    return pred_fixture.seal(record, bs.settlement_digest)


class TechnicalAccountingR36Test(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.usage_path = self.root / 'usage.sqlite3'
        self.budget_path = self.root / 'budget.sqlite3'
        self.settlement_path = self.root / 'settlement.sqlite3'

        self.scope = ref('Accounting Scope Authority', 'scope-acct-1')
        self.usage_auth = ref(acc.USAGE_OWNER, 'usage-authority')
        self.budget_auth = ref(acc.BUDGET_OWNER, 'budget-authority')
        self.settlement_auth = ref(acc.SETTLEMENT_OWNER, 'settlement-authority')
        self.bp04_exec = ref(acc.BP04_EXECUTOR_OWNER, 'bp04-executor-1')
        self.lineage_ref = ref(acc.LINEAGE_OWNER, 'lineage-cut-1')
        self.lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'ba-1'),
            ref(acc.LINEAGE_OWNER, 'ca-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.dim_unit = acc.DimensionUnit(
            ref('Dimension Registry', 'dim-compute-units'),
            ref('Unit Registry', 'unit-millicpu-sec'),
            ref('Normalization Registry', 'norm-rule-v1'),
        )
        self.account = ref(acc.BUDGET_OWNER, 'budget-account-1')
        self.policy_rev = ref(acc.BUDGET_OWNER, 'budget-policy-v1')
        self.scope_rev = ref(acc.SETTLEMENT_OWNER, 'settlement-scope-v1')
        self.keys = {}

        self.usage_store = self.open_usage(create=True)
        self.budget_store = self.open_budget(create=True)
        self.settlement_store = self.open_settlement(create=True)

    def open_usage(self, *, create=False):
        return us.UsageLedgerStore(
            self.usage_path, scope=self.scope, authority=self.usage_auth,
            bp04_executor=self.bp04_exec, lineage=self.lineage, create=create,
        )

    def open_budget(self, *, create=False):
        return bs.BudgetLedgerStore(
            self.budget_path, scope=self.scope, authority=self.budget_auth,
            bp04_executor=self.bp04_exec, account=self.account, policy_revision=self.policy_rev,
            dimension_unit=self.dim_unit, limit_amount=100, lineage=self.lineage, create=create,
        )

    def open_settlement(self, *, create=False):
        return bs.SettlementStore(
            self.settlement_path, scope=self.scope, authority=self.settlement_auth,
            bp04_executor=self.bp04_exec, scope_revision=self.scope_rev, lineage=self.lineage, create=create,
        )

    def frame(self, *, authority, execution, artifact, artifact_class, issuer, purpose, reader=None, now=20):
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(authority, self.scope, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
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

    def app_args(self, decision, *, format_tag, authority, artifact_class, purpose, now, lineage=None):
        lin = self.lineage if lineage is None else lineage
        app = pred_fixture.seal(acc.ApplicationAuthorization(
            ref(acc.BP04_EXECUTOR_OWNER, 'app-' + decision.request),
            self.bp04_exec, decision.reference, lin, now, now + 2, 'allowed',
        ), lambda r: acc.content_digest(r, format_tag))
        app_frame = self.frame(
            authority=authority, execution=decision.reference, artifact=app.reference,
            artifact_class=artifact_class, issuer=app.executor, purpose=purpose, now=now,
        )
        return dict(
            selected=decision, observed=decision, application=app, app_frame=app_frame,
            lineage_ref=self.lineage_ref, now=now, verify=self.verify,
        )

    def test_usage_observations_recognition_adjustments_late_original_and_guards(self):
        # Register operation (does not advance watermark).
        op = seal_usage(us.PlatformTechnicalOperation(
            ref(acc.USAGE_OWNER, 'op-dec-1'), self.scope, self.usage_auth, self.lineage,
            ref('BP01 Execution Authority', 'wo-1'), ref('BP01 Execution Authority', 'run-1'),
            ref('BP03 Authorization Authority', 'op-auth-1'), ref('Capability Registry', 'cap-prof-1'),
            'op-1', 'req-op-1', 20,
        ))
        op_r = self.usage_store.register_operation(**self.app_args(
            op, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.REGISTER_OP_PURPOSE, now=20,
        ))
        self.assertIsNone(op_r.watermark)
        self.assertFalse(op_r.commercial_fact_mutated or op_r.dispatch_authorized
                         or op_r.capacity_modified or op_r.billing_invoiced)

        # Two conflicting observations (Provider vs Runtime) are both preserved distinctly without recognizing usage.
        obs1 = seal_usage(us.TechnicalUsageSourceObservation(
            ref(acc.USAGE_OWNER, 'obs-dec-1'), self.scope, self.usage_auth, self.lineage,
            'op-1', 'src-provider-1', 'provider-callback', ref('Provider Collector', 'col-p'),
            ref('Evidence Store', 'raw-1'), self.dim_unit, 50, 'req-obs-1', 21,
        ))
        obs2 = seal_usage(us.TechnicalUsageSourceObservation(
            ref(acc.USAGE_OWNER, 'obs-dec-2'), self.scope, self.usage_auth, self.lineage,
            'op-1', 'src-runtime-1', 'runtime-meter', ref('Runtime Collector', 'col-r'),
            ref('Evidence Store', 'raw-2'), self.dim_unit, 45, 'req-obs-2', 21,
        ))
        r_obs1 = self.usage_store.register_observation(**self.app_args(
            obs1, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.REGISTER_OBS_PURPOSE, now=21,
        ))
        r_obs2 = self.usage_store.register_observation(**self.app_args(
            obs2, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.REGISTER_OBS_PURPOSE, now=21,
        ))
        self.assertIsNone(r_obs1.watermark)
        self.assertIsNone(r_obs2.watermark)

        # Unresolved recognition decision authorizes no Entry and advances no watermark.
        unres = seal_usage(us.TechnicalUsageRecognitionDecision(
            ref(acc.USAGE_OWNER, 'rec-unres'), self.scope, self.usage_auth, self.lineage,
            'op-1', ('src-provider-1', 'src-runtime-1'), 'occ-1', 'entry-unres',
            self.dim_unit, 50, 'unresolved', False, None, 'conflicting-sources', 'req-rec-unres', 22,
        ))
        r_unres = self.usage_store.apply_recognition(**self.app_args(
            unres, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.RECOGNIZE_PURPOSE, now=22,
        ))
        self.assertIsNone(r_unres.entry)
        self.assertIsNone(r_unres.watermark)

        # Explicit allowed recognition creates original Entry and advances watermark.
        rec = seal_usage(us.TechnicalUsageRecognitionDecision(
            ref(acc.USAGE_OWNER, 'rec-1'), self.scope, self.usage_auth, self.lineage,
            'op-1', ('src-provider-1', 'src-runtime-1'), 'occ-1', 'entry-1',
            self.dim_unit, 50, 'allowed', False, None, 'reconciled-sources', 'req-rec-1', 23,
        ))
        rec_args = self.app_args(
            rec, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.RECOGNIZE_PURPOSE, now=23,
        )
        r_rec = self.usage_store.apply_recognition(**rec_args)
        self.assertEqual((r_rec.entry.entry_kind, r_rec.entry.quantity, r_rec.entry.predecessor), ('original', 50, None))
        self.assertIsNotNone(r_rec.watermark)
        # Same-idempotency replay returns identical receipt.
        self.assertEqual(self.usage_store.apply_recognition(**rec_args), replace(r_rec, historical=True))
        # Second incompatible original for same semantic occurrence fails closed.
        dup_occ = seal_usage(replace(rec, reference=ref(acc.USAGE_OWNER, 'rec-dup'), entry_identity='entry-dup',
                                     request='req-rec-dup', issued_at=24))
        with self.assertRaisesRegex(ValueError, 'usage-duplicate-original'):
            self.usage_store.apply_recognition(**self.app_args(
                dup_occ, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.RECOGNIZE_PURPOSE, now=24,
            ))

        # Reversal exceeding unreversed quantity fails closed.
        over_rev = seal_usage(us.TechnicalUsageAdjustmentDecision(
            ref(acc.USAGE_OWNER, 'adj-over'), self.scope, self.usage_auth, self.lineage,
            'entry-1', r_rec.entry.reference, 'entry-over', self.dim_unit, 'reversal', -51,
            'allowed', ref('Evidence Store', 'corr-ev'), 'over-reverse', 'req-adj-over', 24,
        ))
        with self.assertRaisesRegex(ValueError, 'usage-over-reversal'):
            self.usage_store.apply_adjustment(**self.app_args(
                over_rev, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.ADJUST_PURPOSE, now=24,
            ))

        # Cross-unit adjustment fails closed.
        other_unit = replace(self.dim_unit, unit=ref('Unit Registry', 'unit-other'))
        bad_unit = seal_usage(us.TechnicalUsageAdjustmentDecision(
            ref(acc.USAGE_OWNER, 'adj-unit'), self.scope, self.usage_auth, self.lineage,
            'entry-1', r_rec.entry.reference, 'entry-unit', other_unit, 'reversal', -10,
            'allowed', ref('Evidence Store', 'corr-ev'), 'bad-unit', 'req-adj-unit', 24,
        ))
        with self.assertRaisesRegex(ValueError, 'usage-dimension-unit-mismatch'):
            self.usage_store.apply_adjustment(**self.app_args(
                bad_unit, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.ADJUST_PURPOSE, now=24,
            ))

        # Valid partial reversal succeeds and preserves predecessor link.
        rev = seal_usage(us.TechnicalUsageAdjustmentDecision(
            ref(acc.USAGE_OWNER, 'adj-rev-1'), self.scope, self.usage_auth, self.lineage,
            'entry-1', r_rec.entry.reference, 'entry-rev-1', self.dim_unit, 'reversal', -20,
            'allowed', ref('Evidence Store', 'corr-ev'), 'partial-reverse', 'req-adj-rev-1', 25,
        ))
        r_rev = self.usage_store.apply_adjustment(**self.app_args(
            rev, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.ADJUST_PURPOSE, now=25,
        ))
        self.assertEqual((r_rev.entry.entry_kind, r_rev.entry.predecessor, r_rev.entry.quantity),
                         ('reversal', r_rec.entry.reference, -20))

        # Late observation with no earlier Entry requires reopen decision and creates late_original without predecessor.
        late = seal_usage(us.TechnicalUsageRecognitionDecision(
            ref(acc.USAGE_OWNER, 'rec-late'), self.scope, self.usage_auth, self.lineage,
            'op-1', ('src-runtime-1',), 'occ-late', 'entry-late',
            self.dim_unit, 15, 'allowed', True, ref(acc.SETTLEMENT_OWNER, 'reopen-dec-1'),
            'late-after-reopen', 'req-rec-late', 26,
        ))
        r_late = self.usage_store.apply_recognition(**self.app_args(
            late, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.RECOGNIZE_PURPOSE, now=26,
        ))
        self.assertEqual((r_late.entry.entry_kind, r_late.entry.predecessor), ('late_original', None))

        # Cold reopen + protected read_current & recover.
        reopened = self.open_usage()
        reader = ref('Fixture Reader', 'usage-reader')
        wm_frame = self.frame(
            authority=self.usage_auth, execution=r_late.watermark, artifact=r_late.watermark,
            artifact_class='usage-current-watermark', issuer=self.usage_auth,
            purpose=us.READ_CURRENT_PURPOSE, reader=reader, now=27,
        )
        self.assertEqual(
            reopened.read_current(target_kind='watermark', expected=r_late.watermark, frame=wm_frame,
                                  reader=reader, lineage_ref=self.lineage_ref, now=27, verify=self.verify),
            r_late.watermark,
        )
        rec_frame = self.frame(
            authority=self.usage_auth, execution=rec.reference, artifact=r_rec.reference,
            artifact_class='usage-history-receipt', issuer=self.usage_auth,
            purpose=us.READ_HISTORY_PURPOSE, reader=reader, now=27,
        )
        self.assertEqual(
            reopened.recover(decision=rec, expected=r_rec.reference, frame=rec_frame,
                             reader=reader, lineage_ref=self.lineage_ref, now=27, verify=self.verify),
            replace(r_rec, historical=True),
        )

    def test_budget_reserve_unknown_blocks_release_consume_adjust_and_race(self):
        # Record two Budget authorizations (60 each, total limit is 100).
        auth1 = seal_budget(bs.BudgetAuthorizationDecision(
            ref(acc.BUDGET_OWNER, 'bauth-dec-1'), self.scope, self.budget_auth, self.lineage,
            self.account, self.policy_rev, ref('BP03 Authorization Authority', 'op-auth-1'),
            self.dim_unit, 'bauth-1', 60, 'authorized', None, 'budget-check', 'req-ba-1', 20,
        ))
        r_ba1 = self.budget_store.record_authorization(**self.app_args(
            auth1, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_AUTH_PURPOSE, now=20,
        ))
        self.assertIsNone(r_ba1.watermark)

        auth2 = seal_budget(bs.BudgetAuthorizationDecision(
            ref(acc.BUDGET_OWNER, 'bauth-dec-2'), self.scope, self.budget_auth, self.lineage,
            self.account, self.policy_rev, ref('BP03 Authorization Authority', 'op-auth-2'),
            self.dim_unit, 'bauth-2', 60, 'authorized', None, 'budget-check-2', 'req-ba-2', 20,
        ))
        self.budget_store.record_authorization(**self.app_args(
            auth2, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_AUTH_PURPOSE, now=20,
        ))

        # Two concurrent reservations racing for the final limit (60 + 60 > 100): at most one succeeds.
        barrier = Barrier(2, timeout=5)

        def race_reserve(idx):
            local = TechnicalAccountingR36Test()
            local.setUp()
            try:
                local.budget_path = self.budget_path
                local.budget_store = local.open_budget()
                dec = seal_budget(bs.BudgetTransitionDecision(
                    ref(acc.BUDGET_OWNER, f'bres-dec-{idx}'), local.scope, local.budget_auth, local.lineage,
                    local.account, local.dim_unit, 'reserve', f'res-{idx}', f'bauth-{idx}',
                    None, None, None, 60, 'not_dispatched', None, 'allowed', 'reserve-race', f'req-res-{idx}', 21,
                ))
                args = local.app_args(
                    dec, format_tag=bs.BUDGET_FORMAT, authority=local.budget_auth,
                    artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=21,
                )
                barrier.wait()
                try:
                    return local.budget_store.apply_transition(**args).kind
                except ValueError as error:
                    return str(error)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(race_reserve, (1, 2)))
        self.assertCountEqual(outcomes, ('budget-reserved', 'budget-stale-head'))

        # Reopen to inspect winning reservation.
        reopened = self.open_budget()
        with closing(sqlite3.connect(self.budget_path)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (3,))
        # Find which reservation won by reading store history via a fresh consume/release check.
        # Reserve a second 40 on a new auth to hit exact limit 100, then verify unknown dispatch blocks release.
        with bs.open_sqlite_tx(reopened._uri, reason_prefix='budget') as db:
            last_head, _, _, entries, res_heads, _, _, _, _, wm, _, _, _, _ = reopened._history(db)
        won_id = next(iter(res_heads))
        won_head = res_heads[won_id]

        # Unknown dispatch strictly blocks release!
        bad_rel = seal_budget(bs.BudgetTransitionDecision(
            ref(acc.BUDGET_OWNER, 'brel-unknown'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'release', 'rel-bad', None, won_id, won_head, wm,
            20, 'unknown_dispatch', 'cannot_occur', 'allowed', 'try-release-unknown', 'req-rel-bad', 22,
        ))
        with self.assertRaisesRegex(ValueError, 'budget-unknown-blocks-release'):
            reopened.apply_transition(**self.app_args(
                bad_rel, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=22,
            ))

        # Consume 40 with known_committed, then release remaining 20 with known_not_committed + proof.
        cons = seal_budget(bs.BudgetTransitionDecision(
            ref(acc.BUDGET_OWNER, 'bcons-1'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'consume', 'cons-1', None, won_id, won_head, wm,
            40, 'known_committed', None, 'allowed', 'consume-actual', 'req-cons-1', 23,
        ))
        r_cons = reopened.apply_transition(**self.app_args(
            cons, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=23,
        ))
        self.assertEqual((r_cons.reserved_total, r_cons.consumed_total), (20, 40))

        rel = seal_budget(bs.BudgetTransitionDecision(
            ref(acc.BUDGET_OWNER, 'brel-ok'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'release', 'rel-ok', None, won_id, r_cons.entry.reference,
            r_cons.watermark, 20, 'known_not_committed', 'reconciled', 'allowed', 'release-unused', 'req-rel-ok', 24,
        ))
        r_rel = reopened.apply_transition(**self.app_args(
            rel, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=24,
        ))
        self.assertEqual((r_rel.reserved_total, r_rel.consumed_total), (0, 40))

        # Over-reversal on consumed Budget entry fails closed; valid partial reversal succeeds.
        over_adj = seal_budget(bs.BudgetLedgerAdjustmentDecision(
            ref(acc.BUDGET_OWNER, 'badj-over'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'cons-1', r_cons.entry.reference, r_rel.watermark,
            'badj-e-over', 'reversal', -41, 'allowed', ref('Evidence Store', 'ev-1'),
            'over-rev', 'req-badj-over', 25,
        ))
        with self.assertRaisesRegex(ValueError, 'budget-over-reversal'):
            reopened.apply_adjustment(**self.app_args(
                over_adj, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bs.BUDGET_ADJUST_PURPOSE, now=25,
            ))
        ok_adj = seal_budget(bs.BudgetLedgerAdjustmentDecision(
            ref(acc.BUDGET_OWNER, 'badj-ok'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'cons-1', r_cons.entry.reference, r_rel.watermark,
            'badj-e-ok', 'reversal', -10, 'allowed', ref('Evidence Store', 'ev-2'),
            'partial-rev', 'req-badj-ok', 25,
        ))
        r_adj = reopened.apply_adjustment(**self.app_args(
            ok_adj, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_ADJUST_PURPOSE, now=25,
        ))
        self.assertEqual((r_adj.reserved_total, r_adj.consumed_total), (0, 30))

    def test_settlement_closure_reopen_finalization_no_usage_and_integrity(self):
        usage_wm = ref(acc.USAGE_OWNER, 'usage-watermark')
        budget_wm = ref(acc.BUDGET_OWNER, 'budget-watermark')
        op_cut = ref('BP01 Execution Authority', 'op-cut-1')
        src_cut = ref(acc.USAGE_OWNER, 'src-cut-1')
        rec_cut = ref(acc.BP04_EXECUTOR_OWNER, 'rec-cut-1')

        # Waiting window expired with pending/unknown operations or open reservations STILL blocks closure!
        blocked_close = seal_settlement(bs.SettlementClosureDecision(
            ref(acc.SETTLEMENT_OWNER, 'close-bad'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, None, usage_wm, budget_wm, op_cut, src_cut, rec_cut,
            True, False, False, False, False, 1, False, True, 'closed', 'window-expired', 'req-cl-bad', 20,
        ))
        with self.assertRaisesRegex(ValueError, 'settlement-unresolved-blocks-closure'):
            self.settlement_store.apply_closure(**self.app_args(
                blocked_close, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                artifact_class='settlement-application', purpose=bs.CLOSURE_PURPOSE, now=20,
            ))

        # Clean closure succeeds.
        cl1 = seal_settlement(bs.SettlementClosureDecision(
            ref(acc.SETTLEMENT_OWNER, 'close-1'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, None, usage_wm, budget_wm, op_cut, src_cut, rec_cut,
            False, False, False, False, False, 0, False, False, 'closed', 'all-clear', 'req-cl-1', 21,
        ))
        r_cl1 = self.settlement_store.apply_closure(**self.app_args(
            cl1, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.CLOSURE_PURPOSE, now=21,
        ))
        self.assertEqual(r_cl1.state.phase, 'closed')

        # Reopen creates immutable successor without erasing prior closure.
        reopen = seal_settlement(bs.SettlementReopenDecision(
            ref(acc.SETTLEMENT_OWNER, 'reopen-1'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, r_cl1.state.closure_head, ref('Evidence Store', 'late-ev-1'),
            'opened', 'late-evidence', 'req-reopen-1', 22,
        ))
        r_reopen = self.settlement_store.apply_reopen(**self.app_args(
            reopen, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.REOPEN_PURPOSE, now=22,
        ))
        self.assertEqual(r_reopen.state.phase, 'reopened')
        self.assertEqual(r_reopen.state.closure_head.revision, '2')

        # Second closure + separate finalization.
        cl2 = seal_settlement(bs.SettlementClosureDecision(
            ref(acc.SETTLEMENT_OWNER, 'close-2'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, r_reopen.state.closure_head, None, None, op_cut, src_cut, rec_cut,
            False, False, False, False, False, 0, False, False, 'closed', 'reclosed-zero', 'req-cl-2', 23,
        ))
        r_cl2 = self.settlement_store.apply_closure(**self.app_args(
            cl2, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.CLOSURE_PURPOSE, now=23,
        ))
        fin = seal_settlement(bs.UsageFinalizationDecision(
            ref(acc.SETTLEMENT_OWNER, 'fin-1'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, r_cl2.state.closure_head, None, None, False, 'finalized',
            'finalize-closed', 'req-fin-1', 24,
        ))
        r_fin = self.settlement_store.apply_finalization(**self.app_args(
            fin, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.FINALIZE_PURPOSE, now=24,
        ))
        self.assertEqual(r_fin.state.phase, 'finalized')

        # NoUsageAttestationDecision rejects non-authoritative bases (telemetry, provider zero, timeout, etc.).
        for bad_basis in ('missing_telemetry', 'provider_zero', 'empty_query', 'timeout',
                          'waiting_window_expiry', 'audit_text', 'operator_assertion'):
            bad_nu = seal_settlement(bs.NoUsageAttestationDecision(
                ref(acc.SETTLEMENT_OWNER, 'nu-bad-' + bad_basis), self.scope, self.settlement_auth, self.lineage,
                self.scope_rev, r_fin.state.closure_head, 0, 0, False, False, True, bad_basis,
                'attested', 'bad-basis', 'req-nu-' + bad_basis, 25,
            ))
            with self.assertRaisesRegex(ValueError, 'settlement-invalid-no-usage-basis'):
                self.settlement_store.apply_no_usage_attestation(**self.app_args(
                    bad_nu, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                    artifact_class='settlement-application', purpose=bs.NO_USAGE_PURPOSE, now=25,
                ))

        # Valid closed_cut_policy no-usage attestation succeeds.
        ok_nu = seal_settlement(bs.NoUsageAttestationDecision(
            ref(acc.SETTLEMENT_OWNER, 'nu-ok'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, r_fin.state.closure_head, 0, 0, False, False, True, 'closed_cut_policy',
            'attested', 'proven-absence', 'req-nu-ok', 25,
        ))
        nu_args = self.app_args(
            ok_nu, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.NO_USAGE_PURPOSE, now=25,
        )
        r_nu = self.settlement_store.apply_no_usage_attestation(**nu_args)
        self.assertEqual(r_nu.state.no_usage_attestation, ok_nu.reference)

        # Replay with conflicting application authorization fails closed.
        diff_app = pred_fixture.seal(
            replace(nu_args['application'], reference=ref(acc.BP04_EXECUTOR_OWNER, 'app-other')),
            lambda r: acc.content_digest(r, bs.SETTLEMENT_FORMAT),
        )
        diff_frame = self.frame(
            authority=self.settlement_auth, execution=ok_nu.reference, artifact=diff_app.reference,
            artifact_class='settlement-application', issuer=diff_app.executor, purpose=bs.NO_USAGE_PURPOSE, now=25,
        )
        with self.assertRaisesRegex(ValueError, 'settlement-request-conflict'):
            self.settlement_store.apply_no_usage_attestation(**{**nu_args, 'application': diff_app, 'app_frame': diff_frame})

        # Outbox fault rolls back entire write transaction; extra table fails closed on reopen.
        with closing(sqlite3.connect(self.settlement_path)) as db, db:
            db.execute("""CREATE TRIGGER fail_s_outbox AFTER INSERT ON outbox
                          WHEN NEW.sequence = 6 BEGIN SELECT RAISE(ABORT, 'outbox-fault'); END""")
        reopen2 = seal_settlement(bs.SettlementReopenDecision(
            ref(acc.SETTLEMENT_OWNER, 'reopen-2'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, r_nu.state.closure_head, ref('Evidence Store', 'late-ev-2'),
            'opened', 'late-2', 'req-reopen-2', 26,
        ))
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'outbox-fault'):
            self.settlement_store.apply_reopen(**self.app_args(
                reopen2, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                artifact_class='settlement-application', purpose=bs.REOPEN_PURPOSE, now=26,
            ))
        with closing(sqlite3.connect(self.settlement_path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (5,))
            db.execute('DROP TRIGGER fail_s_outbox')
            db.execute('CREATE TABLE rogue (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'settlement-store-tables'):
            self.open_settlement()

    def test_cross_lineage_protected_reads_and_duplicate_attestation_guards(self):
        other_lin = replace(self.lineage, tenant=ref(acc.LINEAGE_OWNER, 'tenant-other'))
        # Cross-lineage rejected on Usage, Budget, and Settlement stores.
        bad_op = seal_usage(us.PlatformTechnicalOperation(
            ref(acc.USAGE_OWNER, 'op-xlin'), self.scope, self.usage_auth, other_lin,
            ref('BP01 Execution Authority', 'wo-1'), ref('BP01 Execution Authority', 'run-1'),
            ref('BP03 Authorization Authority', 'op-auth-1'), ref('Capability Registry', 'cap-prof-1'),
            'op-x', 'req-op-x', 20,
        ))
        with self.assertRaisesRegex(ValueError, 'usage-lineage-mismatch'):
            self.usage_store.register_operation(**self.app_args(
                bad_op, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.REGISTER_OP_PURPOSE, now=20, lineage=other_lin,
            ))

        bad_ba = seal_budget(bs.BudgetAuthorizationDecision(
            ref(acc.BUDGET_OWNER, 'ba-xlin'), self.scope, self.budget_auth, other_lin,
            self.account, self.policy_rev, ref('BP03 Authorization Authority', 'op-auth-1'),
            self.dim_unit, 'ba-x', 10, 'authorized', None, 'xlin', 'req-ba-x', 20,
        ))
        with self.assertRaisesRegex(ValueError, 'budget-lineage-mismatch'):
            self.budget_store.record_authorization(**self.app_args(
                bad_ba, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bs.BUDGET_AUTH_PURPOSE, now=20, lineage=other_lin,
            ))

        # Budget protected read_current & recover + unauthorized reader guard.
        auth = seal_budget(bs.BudgetAuthorizationDecision(
            ref(acc.BUDGET_OWNER, 'ba-rd'), self.scope, self.budget_auth, self.lineage,
            self.account, self.policy_rev, ref('BP03 Authorization Authority', 'op-auth-rd'),
            self.dim_unit, 'ba-rd-id', 30, 'authorized', None, 'ok', 'req-ba-rd', 20,
        ))
        self.budget_store.record_authorization(**self.app_args(
            auth, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_AUTH_PURPOSE, now=20,
        ))
        res = seal_budget(bs.BudgetTransitionDecision(
            ref(acc.BUDGET_OWNER, 'res-rd'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'reserve', 'res-rd-id', 'ba-rd-id',
            None, None, None, 25, 'not_dispatched', None, 'allowed', 'res', 'req-res-rd', 21,
        ))
        r_res = self.budget_store.apply_transition(**self.app_args(
            res, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=21,
        ))
        reader = ref('Fixture Reader', 'acct-reader')
        other_reader = ref('Fixture Reader', 'other-reader')
        b_read_frame = self.frame(
            authority=self.budget_auth, execution=r_res.watermark, artifact=r_res.watermark,
            artifact_class='budget-current-watermark', issuer=self.budget_auth,
            purpose=bs.BUDGET_READ_PURPOSE, reader=reader, now=22,
        )
        self.assertEqual(
            self.open_budget().read_current(expected=r_res.watermark, frame=b_read_frame, reader=reader,
                                            lineage_ref=self.lineage_ref, now=22, verify=self.verify),
            (r_res.watermark, 25, 0),
        )
        with self.assertRaisesRegex(ValueError, 'budget-read-proof'):
            self.open_budget().read_current(expected=r_res.watermark, frame=b_read_frame, reader=other_reader,
                                            lineage_ref=self.lineage_ref, now=22, verify=self.verify)
        b_rec_frame = self.frame(
            authority=self.budget_auth, execution=res.reference, artifact=r_res.reference,
            artifact_class='budget-history-receipt', issuer=self.budget_auth,
            purpose=bs.BUDGET_RECOVER_PURPOSE, reader=reader, now=22,
        )
        self.assertEqual(
            self.open_budget().recover(decision=res, expected=r_res.reference, frame=b_rec_frame,
                                       reader=reader, lineage_ref=self.lineage_ref, now=22, verify=self.verify),
            replace(r_res, historical=True),
        )
        with self.assertRaisesRegex(ValueError, 'budget-recovery-time'):
            self.open_budget().recover(decision=res, expected=r_res.reference, frame=b_rec_frame,
                                       reader=reader, lineage_ref=self.lineage_ref, now=20, verify=self.verify)

        # Settlement duplicate no-usage attestation blocked + protected read_current/recover.
        cl = seal_settlement(bs.SettlementClosureDecision(
            ref(acc.SETTLEMENT_OWNER, 'cl-dup'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, None, None, None, ref('BP01 Execution Authority', 'op-c'),
            ref(acc.USAGE_OWNER, 'src-c'), ref(acc.BP04_EXECUTOR_OWNER, 'rec-c'),
            False, False, False, False, False, 0, False, False, 'closed', 'ok', 'req-cl-d', 20,
        ))
        r_cl = self.settlement_store.apply_closure(**self.app_args(
            cl, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.CLOSURE_PURPOSE, now=20,
        ))
        nu1 = seal_settlement(bs.NoUsageAttestationDecision(
            ref(acc.SETTLEMENT_OWNER, 'nu-1'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, r_cl.state.closure_head, 0, 0, False, False, True, 'closed_cut_policy',
            'attested', 'ok', 'req-nu-1', 21,
        ))
        self.settlement_store.apply_no_usage_attestation(**self.app_args(
            nu1, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.NO_USAGE_PURPOSE, now=21,
        ))
        nu2 = seal_settlement(replace(nu1, reference=ref(acc.SETTLEMENT_OWNER, 'nu-2'), request='req-nu-2', issued_at=22))
        with self.assertRaisesRegex(ValueError, 'settlement-already-attested'):
            self.settlement_store.apply_no_usage_attestation(**self.app_args(
                nu2, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                artifact_class='settlement-application', purpose=bs.NO_USAGE_PURPOSE, now=22,
            ))
        s_read_frame = self.frame(
            authority=self.settlement_auth, execution=r_cl.state.closure_head, artifact=r_cl.state.closure_head,
            artifact_class='settlement-current-head', issuer=self.settlement_auth,
            purpose=bs.SETTLEMENT_READ_PURPOSE, reader=reader, now=22,
        )
        self.assertEqual(
            self.open_settlement().read_current(expected=r_cl.state.closure_head, frame=s_read_frame,
                                                reader=reader, lineage_ref=self.lineage_ref, now=22, verify=self.verify).phase,
            'closed',
        )

    def test_review_edge_cases_across_usage_budget_and_settlement(self):
        # P2-2: invalid dimension_unit fails closed with ValueError (not AttributeError).
        op = seal_usage(us.PlatformTechnicalOperation(
            ref(acc.USAGE_OWNER, 'op-e1'), self.scope, self.usage_auth, self.lineage,
            ref('BP01 Execution Authority', 'wo-e'), ref('BP01 Execution Authority', 'run-e'),
            ref('BP03 Authorization Authority', 'op-auth-e'), ref('Capability Registry', 'cap-e'),
            'op-e', 'req-op-e', 20,
        ))
        self.usage_store.register_operation(**self.app_args(
            op, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.REGISTER_OP_PURPOSE, now=20,
        ))
        bad_obs = us.TechnicalUsageSourceObservation(
            ref(acc.USAGE_OWNER, 'obs-bad-dim'), self.scope, self.usage_auth, self.lineage,
            'op-e', 'src-bad', 'runtime-meter', ref('Runtime Collector', 'col-r'),
            ref('Evidence Store', 'raw-bad'), None, 10, 'req-obs-bad', 21,
        )
        with self.assertRaisesRegex(ValueError, 'usage-decision-selection'):
            self.usage_store.register_observation(**self.app_args(
                bad_obs, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.REGISTER_OBS_PURPOSE, now=21,
            ))

        # P3-3 Usage: missing predecessor, stale head, correction path, same-request payload conflict,
        # and late_original without reopen_decision.
        obs = seal_usage(us.TechnicalUsageSourceObservation(
            ref(acc.USAGE_OWNER, 'obs-e1'), self.scope, self.usage_auth, self.lineage,
            'op-e', 'src-e1', 'runtime-meter', ref('Runtime Collector', 'col-r'),
            ref('Evidence Store', 'raw-e1'), self.dim_unit, 30, 'req-obs-e1', 21,
        ))
        self.usage_store.register_observation(**self.app_args(
            obs, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.REGISTER_OBS_PURPOSE, now=21,
        ))
        bad_late = seal_usage(us.TechnicalUsageRecognitionDecision(
            ref(acc.USAGE_OWNER, 'rec-bad-late'), self.scope, self.usage_auth, self.lineage,
            'op-e', ('src-e1',), 'occ-e1', 'entry-e1', self.dim_unit, 30, 'allowed',
            True, None, 'missing-reopen', 'req-bad-late', 22,
        ))
        with self.assertRaisesRegex(ValueError, 'usage-decision-selection'):
            self.usage_store.apply_recognition(**self.app_args(
                bad_late, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.RECOGNIZE_PURPOSE, now=22,
            ))
        rec = seal_usage(us.TechnicalUsageRecognitionDecision(
            ref(acc.USAGE_OWNER, 'rec-e1'), self.scope, self.usage_auth, self.lineage,
            'op-e', ('src-e1',), 'occ-e1', 'entry-e1', self.dim_unit, 30, 'allowed',
            False, None, 'ok', 'req-rec-e1', 22,
        ))
        r_rec = self.usage_store.apply_recognition(**self.app_args(
            rec, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.RECOGNIZE_PURPOSE, now=22,
        ))
        # Same request with different payload fails closed.
        conf_rec = seal_usage(replace(rec, reference=ref(acc.USAGE_OWNER, 'rec-e1-conf'), quantity=31))
        with self.assertRaisesRegex(ValueError, 'usage-request-conflict'):
            self.usage_store.apply_recognition(**self.app_args(
                conf_rec, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.RECOGNIZE_PURPOSE, now=22,
            ))
        # Missing predecessor fails closed.
        missing_pred = seal_usage(us.TechnicalUsageAdjustmentDecision(
            ref(acc.USAGE_OWNER, 'adj-miss'), self.scope, self.usage_auth, self.lineage,
            'entry-nonexistent', r_rec.entry.reference, 'entry-miss', self.dim_unit, 'correction', 5,
            'allowed', ref('Evidence Store', 'ev-m'), 'miss', 'req-adj-miss', 23,
        ))
        with self.assertRaisesRegex(ValueError, 'usage-unknown-predecessor'):
            self.usage_store.apply_adjustment(**self.app_args(
                missing_pred, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.ADJUST_PURPOSE, now=23,
            ))
        # Valid correction advances chain head; stale head against original then fails closed.
        corr = seal_usage(us.TechnicalUsageAdjustmentDecision(
            ref(acc.USAGE_OWNER, 'adj-corr'), self.scope, self.usage_auth, self.lineage,
            'entry-e1', r_rec.entry.reference, 'entry-corr', self.dim_unit, 'correction', 5,
            'allowed', ref('Evidence Store', 'ev-c'), 'corr', 'req-adj-corr', 23,
        ))
        r_corr = self.usage_store.apply_adjustment(**self.app_args(
            corr, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
            artifact_class='usage-application', purpose=us.ADJUST_PURPOSE, now=23,
        ))
        self.assertEqual(r_corr.entry.entry_kind, 'correction')
        stale_adj = seal_usage(us.TechnicalUsageAdjustmentDecision(
            ref(acc.USAGE_OWNER, 'adj-stale'), self.scope, self.usage_auth, self.lineage,
            'entry-e1', r_rec.entry.reference, 'entry-stale', self.dim_unit, 'reversal', -5,
            'allowed', ref('Evidence Store', 'ev-s'), 'stale', 'req-adj-stale', 24,
        ))
        with self.assertRaisesRegex(ValueError, 'usage-stale-head'):
            self.usage_store.apply_adjustment(**self.app_args(
                stale_adj, format_tag=us.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=us.ADJUST_PURPOSE, now=24,
            ))

        # P3-3 Budget: denied auth blocks reserve, over-auth reserve, reused auth, unknown_dispatch blocks consume.
        denied_ba = seal_budget(bs.BudgetAuthorizationDecision(
            ref(acc.BUDGET_OWNER, 'ba-den'), self.scope, self.budget_auth, self.lineage,
            self.account, self.policy_rev, ref('BP03 Authorization Authority', 'op-d'),
            self.dim_unit, 'ba-denied', 20, 'denied', None, 'denied', 'req-ba-den', 20,
        ))
        self.budget_store.record_authorization(**self.app_args(
            denied_ba, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_AUTH_PURPOSE, now=20,
        ))
        res_den = seal_budget(bs.BudgetTransitionDecision(
            ref(acc.BUDGET_OWNER, 'res-den'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'reserve', 'r-den', 'ba-denied',
            None, None, None, 10, 'not_dispatched', None, 'allowed', 'try', 'req-r-den', 21,
        ))
        with self.assertRaisesRegex(ValueError, 'budget-authorization-required'):
            self.budget_store.apply_transition(**self.app_args(
                res_den, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=21,
            ))
        ok_ba = seal_budget(bs.BudgetAuthorizationDecision(
            ref(acc.BUDGET_OWNER, 'ba-ok-e'), self.scope, self.budget_auth, self.lineage,
            self.account, self.policy_rev, ref('BP03 Authorization Authority', 'op-ok'),
            self.dim_unit, 'ba-ok-id', 20, 'authorized', None, 'ok', 'req-ba-ok', 21,
        ))
        self.budget_store.record_authorization(**self.app_args(
            ok_ba, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_AUTH_PURPOSE, now=21,
        ))
        over_res = seal_budget(bs.BudgetTransitionDecision(
            ref(acc.BUDGET_OWNER, 'res-over'), self.scope, self.budget_auth, self.lineage,
            self.account, self.dim_unit, 'reserve', 'r-over', 'ba-ok-id',
            None, None, None, 25, 'not_dispatched', None, 'allowed', 'over', 'req-r-over', 22,
        ))
        with self.assertRaisesRegex(ValueError, 'budget-authorization-exceeded'):
            self.budget_store.apply_transition(**self.app_args(
                over_res, format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=22,
            ))
        r1 = self.budget_store.apply_transition(**self.app_args(
            seal_budget(bs.BudgetTransitionDecision(
                ref(acc.BUDGET_OWNER, 'res-ok1'), self.scope, self.budget_auth, self.lineage,
                self.account, self.dim_unit, 'reserve', 'r-ok1', 'ba-ok-id',
                None, None, None, 15, 'not_dispatched', None, 'allowed', 'ok', 'req-r-ok1', 22,
            )), format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
            artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=22,
        ))
        with self.assertRaisesRegex(ValueError, 'budget-authorization-reused'):
            self.budget_store.apply_transition(**self.app_args(
                seal_budget(bs.BudgetTransitionDecision(
                    ref(acc.BUDGET_OWNER, 'res-reuse'), self.scope, self.budget_auth, self.lineage,
                    self.account, self.dim_unit, 'reserve', 'r-reuse', 'ba-ok-id',
                    None, None, r1.watermark, 5, 'not_dispatched', None, 'allowed', 'reuse', 'req-r-reuse', 23,
                )), format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=23,
            ))
        with self.assertRaisesRegex(ValueError, 'budget-unknown-blocks-consume'):
            self.budget_store.apply_transition(**self.app_args(
                seal_budget(bs.BudgetTransitionDecision(
                    ref(acc.BUDGET_OWNER, 'cons-unk'), self.scope, self.budget_auth, self.lineage,
                    self.account, self.dim_unit, 'consume', 'c-unk', None,
                    'r-ok1', r1.entry.reference, r1.watermark, 10, 'unknown_dispatch', None,
                    'allowed', 'unk', 'req-c-unk', 23,
                )), format_tag=bs.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bs.BUDGET_TRANSITION_PURPOSE, now=23,
            ))

        # P2-1 & P3-3 Settlement: non-empty closed_usage_watermark blocks no-usage attestation;
        # finalization rejects watermark mismatch and reconciliation gap.
        cl = seal_settlement(bs.SettlementClosureDecision(
            ref(acc.SETTLEMENT_OWNER, 'cl-nz'), self.scope, self.settlement_auth, self.lineage,
            self.scope_rev, None, r_corr.watermark, r1.watermark,
            ref('BP01 Execution Authority', 'op-nz'), ref(acc.USAGE_OWNER, 'src-nz'),
            ref(acc.BP04_EXECUTOR_OWNER, 'rec-nz'),
            False, False, False, False, False, 0, False, False, 'closed', 'nz', 'req-cl-nz', 24,
        ))
        r_cl = self.settlement_store.apply_closure(**self.app_args(
            cl, format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
            artifact_class='settlement-application', purpose=bs.CLOSURE_PURPOSE, now=24,
        ))
        with self.assertRaisesRegex(ValueError, 'settlement-invalid-no-usage-basis'):
            self.settlement_store.apply_no_usage_attestation(**self.app_args(
                seal_settlement(bs.NoUsageAttestationDecision(
                    ref(acc.SETTLEMENT_OWNER, 'nu-nz'), self.scope, self.settlement_auth, self.lineage,
                    self.scope_rev, r_cl.state.closure_head, 0, 0, False, False, True, 'closed_cut_policy',
                    'attested', 'fake-zero', 'req-nu-nz', 25,
                )), format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                artifact_class='settlement-application', purpose=bs.NO_USAGE_PURPOSE, now=25,
            ))
        with self.assertRaisesRegex(ValueError, 'settlement-watermark-mismatch'):
            self.settlement_store.apply_finalization(**self.app_args(
                seal_settlement(bs.UsageFinalizationDecision(
                    ref(acc.SETTLEMENT_OWNER, 'fin-wm'), self.scope, self.settlement_auth, self.lineage,
                    self.scope_rev, r_cl.state.closure_head, None, r1.watermark, False, 'finalized',
                    'bad-wm', 'req-fin-wm', 25,
                )), format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                artifact_class='settlement-application', purpose=bs.FINALIZE_PURPOSE, now=25,
            ))
        with self.assertRaisesRegex(ValueError, 'settlement-reconciliation-gap'):
            self.settlement_store.apply_finalization(**self.app_args(
                seal_settlement(bs.UsageFinalizationDecision(
                    ref(acc.SETTLEMENT_OWNER, 'fin-gap'), self.scope, self.settlement_auth, self.lineage,
                    self.scope_rev, r_cl.state.closure_head, r_corr.watermark, r1.watermark, True, 'finalized',
                    'gap', 'req-fin-gap', 25,
                )), format_tag=bs.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                artifact_class='settlement-application', purpose=bs.FINALIZE_PURPOSE, now=25,
            ))


if __name__ == '__main__':
    unittest.main()
