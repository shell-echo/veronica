"""Finite protected Settlement fixtures; no live dispatch or accounting."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_settlement as v

c = v.c
sys.modules['validate_usage'] = v.u
sys.modules['validate_adjustment'] = v.j
sys.modules['validate_budget'] = v.b
t19 = v.launcher.load_checked('_ct21_fixture_adjustment', v.ROOT.parent / 'usage_adjustment_v1/tests/test_adjustment_contract.py',
    '13d2c91aca2f21ce0bc611be39d5fa28861cd4501a18eeb823c0e55ae45a4741')
t20 = v.launcher.load_checked('_ct21_fixture_budget', v.ROOT.parent / 'budget_v1/tests/test_budget_contract.py',
    'c314f044c0223a8756b87194cc08189777f5afdfbb514418d476d0d02bca862a')
ext = t19.ext
SCHEMAS = v.Schemas()


class Builder:
    def __init__(self, stage='applied', adjustment=(), budget=(), original=None):
        self.usage_builder, _ = t19.t.ready(stage)
        self.b = self.usage_builder.b
        self.source = self.usage_builder.source
        self.bootstrap = self.usage_builder.bootstrap
        self.original = copy.deepcopy(original) if original is not None else self.usage_builder.m.history()
        self.m = v.Model(self.source, self.bootstrap, self.original, adjustment, budget, schemas=SCHEMAS)
        self.records, self.current, self.sequence = [], [], 0
        self.now, self.deadline = 10, 60
        self.decision = self.application = self.attempt = self.observation = None
        self.head = self.watermark = None
        base = dict(issuer='BP03R1-Settlement', scope=self.b.scope, actor=self.b.actor,
                    valid_from=0, expires_at=200)
        self.authority = self.add('settlement-authority', 'authority', dict(base, state='active'))
        self.waiting = ext('waiting-policy')
        self.late = ext('late-policy')
        self.policy = self.add('settlement-policy', 'policy', dict(base, authority=self.authority,
            state='active', closure='allow', reopen='allow', after_finalization='deny',
            no_usage='allow', waiting_revision=self.waiting, late_revision=self.late, previous=None))
        op = self.b.body(self.b.op)
        dimensions, accounts = self.dimensions()
        self.scope_revision = self.add('settlement-scope', 'scope', dict(base, authority=self.authority,
            policy=self.policy, subject=self.b.op, workorder=op['workorder'], run=op['run'],
            source_cut=op['source_cut'], usage_dimensions=dimensions, budget_dimensions=accounts,
            source_classes=['runtime'], waiting_revision=self.waiting, late_revision=self.late, previous=None))
        self.cut = self.make_cut()

    def dimensions(self):
        dimensions = [dict(dimension=self.usage_builder.dimension, unit=self.usage_builder.unit)] \
            if self.usage_builder.projection else []
        accounts = []
        for e in self.m._budget.history():
            q = e['request']
            if q['operation'] in ('authorize', 'transition', 'adjust'):
                pair = dict(account=q['account'], dimension=q['dimension'], unit=q['unit'])
                if pair not in accounts: accounts.append(pair)
        return v.a.a.ordered(dimensions), v.a.a.ordered(accounts)

    def add(self, kind, name, payload, revision='1'):
        row = c.record(kind, name, payload, revision)
        prior = next((r for r in self.records if c.key(r['ref']) == c.key(row['ref'])), None)
        if prior is not None:
            assert prior == row
            return row['ref']
        self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref):
        return copy.deepcopy(next(r['payload'] for r in self.records if r['ref'] == ref))

    def advance(self, ref, **changes):
        p = dict(self.body(ref), **changes)
        if ref['kind'] in ('settlement-scope', 'settlement-policy', 'settlement-cut') and 'previous' not in changes:
            p['previous'] = ref
        return self.add(ref['kind'], ref['id'], p, str(int(ref['revision']) + 1))

    def db(self):
        return copy.deepcopy(dict(records=self.records, current=self.current, authorization=self.b.db()))

    def make_cut(self, **changes):
        scope = self.body(self.scope_revision)
        state = self.m._accounting_view(scope)
        p = dict(issuer='protected-accounting-reconciliation', scope=self.b.scope, actor=self.b.actor,
            valid_from=0, expires_at=200, scope_revision=self.scope_revision,
            accounting_digest=self.m._accounting, subject=self.b.op,
            workorder=scope['workorder'], run=scope['run'], source_cut=scope['source_cut'],
            operation_state='closed', dispatch_state='closed',
            usage_watermarks=state['usage_watermarks'], budget_watermarks=state['budget_watermarks'],
            observations=state['observations'], source_states=[dict(source_class='runtime', state='closed')],
            source_watermark=ext('source-watermark'), reconciliation_watermark=ext('reconciliation-watermark'),
            reconciliation='closed', waiting='satisfied', absence_basis='governed-absence',
            outstanding=[], resolved_late=[], previous=self.cut if hasattr(self, 'cut') else None)
        p.update(changes)
        if hasattr(self, 'cut'):
            self.cut = self.advance(self.cut, **p)
        else:
            self.cut = self.add('settlement-cut', 'cut', p)
        return self.cut

    def sign(self, e):
        e = copy.deepcopy(e)
        e['request']['source_base'] = self.m._base
        e['request']['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(e['request'])
        return e

    def envelope(self, op='close', **fields):
        self.sequence += 1
        q = dict(operation=op, issuer='BP03R1-Settlement' if op in v.KINDS or op == 'advance-accounting' else 'BP04',
                 idempotency='ct21-request-' + str(self.sequence), scope=self.b.scope, actor=self.b.actor,
                 now=self.now)
        successor = None
        if op in v.KINDS:
            q.update(authority=self.authority, scope_revision=self.scope_revision, policy=self.policy,
                cut=self.cut, evidence=None, expected=self.m._decision_heads.get(op),
                expected_head=self.m._head, expected_watermark=self.m._watermark,
                deadline=self.deadline, reason='protected settlement decision')
        elif op == 'advance-accounting':
            successor = fields.pop('successor', dict(usage=self.m._usage_history,
                adjustment=self.m._usage.history(), budget=self.m._budget.history()))
            q.update(scope_revision=self.scope_revision, expected_head=self.m._head,
                     expected_watermark=self.m._watermark, accounting_digest=self.m._accounting,
                     successor_digest=v.successor_digest(successor))
        else:
            q.update(decision=self.decision, application=self.application, observation=None,
                     reconciliation=None, expected_watermark=self.m._watermark)
            if op in ('report-application', 'reconcile-application'):
                outcome = fields.pop('outcome', 'applied')
                p = dict(issuer='BP04', scope=self.b.scope, actor=self.b.actor, valid_from=0, expires_at=200,
                    decision=self.decision, attempt=self.attempt, application=self.application, outcome=outcome)
                if op == 'report-application':
                    q['observation'] = self.add('application-observation', 'observation-' + str(self.sequence), p)
                else:
                    p['observation'] = self.observation
                    name = 'reconciliation-' + c.digest(self.attempt)
                    revision = str(1 + max([int(r['ref']['revision']) for r in self.records
                        if c.slot(r['ref']) == ('application-reconciliation', name)] or [0]))
                    q['reconciliation'] = self.add('application-reconciliation', name, p, revision)
        q.update(fields)
        return self.sign(dict(database=self.db(), request=q, successor=successor))

    def apply(self, op='close', **fields):
        e = self.envelope(op, **fields)
        r = self.m.apply(e)
        if 'decision' in r:
            self.decision = r['decision']; self.application = self.attempt = self.observation = None
        for name in ('application', 'attempt', 'successor', 'watermark'):
            if name in r:
                setattr(self, {'successor':'head'}.get(name,name), r[name])
        if op == 'report-application': self.observation = e['request']['observation']
        return r

    def commit(self, op='close', **fields):
        r = self.apply(op, **fields)
        assert r['outcome'] == v.POSITIVE[op], r
        self.apply('begin-application')
        return self.apply('report-application')

    def set_policy(self, **changes):
        self.policy = self.advance(self.policy, **changes)
        self.scope_revision = self.advance(self.scope_revision, policy=self.policy)
        self.make_cut()

    def late_evidence(self, kind='correction', **changes):
        p = dict(issuer='protected-accounting-source', scope=self.b.scope, actor=self.b.actor,
            valid_from=0, expires_at=200, scope_revision=self.scope_revision, closure=self.m._head,
            accounting_digest=self.m._accounting, source=ext('late-source'), kind=kind,
            state='new', reason='protected late evidence')
        p.update(changes)
        return self.add('late-evidence', 'late-' + str(self.sequence), p)


class SettlementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, b, e, code=None):
        before = (b.m.snapshot(), b.m.history(), copy.deepcopy(b.m._observed),
                  copy.deepcopy(b.m._replays), b.m._usage.history(), b.m._budget.history())
        with self.assertRaises(v.Rejection) as caught: b.m.apply(e)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual((b.m.snapshot(), b.m.history(), b.m._observed,
                          b.m._replays, b.m._usage.history(), b.m._budget.history()), before)

    def unresolved(self, b, op='close', reason=None, **fields):
        result = b.apply(op, **fields)
        self.assertEqual(result['outcome'], 'unresolved')
        if reason: self.assertIn(reason, result['reasons'])
        self.assertIsNone(b.m._pending_decision)
        return result

    def test_closed_chain_smoke(self):
        b = Builder()
        r = b.commit()
        self.assertEqual(r['application_outcome'], 'applied')
        self.assertEqual(b.m.resolve(r['successor'], 'settlement-successor')['state'], 'closed')
        self.assertEqual(b.m._head, r['successor'])

    def test_original_allowed_unapplied_blocks_closure(self):
        for stage in ('allowed', 'pending', 'unknown'):
            with self.subTest(stage=stage):
                b = Builder(stage)
                r = self.unresolved(b, reason='usage-original-unapplied')
                self.assertIsNone(b.m._head)
                self.assertIn('usage-application-unresolved', r['reasons']) if stage != 'allowed' else None

    def test_actual_adjustment_allowed_unapplied_blocks_closure(self):
        aj = t19.Builder('applied'); self.assertEqual(aj.apply('adjust')['outcome'], 'allowed')
        b = Builder(adjustment=aj.m.history())
        self.unresolved(b, reason='usage-adjustment-unapplied')

    def test_actual_budget_reservation_blocks_closure(self):
        budget = t20.Builder(); budget.apply('authorize'); applied = budget.commit('transition')
        self.assertEqual(applied['application_outcome'], 'applied')
        b = Builder(budget=budget.m.history())
        self.unresolved(b, reason='budget-open-reservation')
        self.assertEqual(len(b.m._budget._reservations), 1)

    def test_protected_closure_cut_blockers(self):
        cases = [
            (dict(operation_state='possibly-dispatched'), 'operation-not-closed'),
            (dict(dispatch_state='unknown'), 'dispatch-not-closed'),
            (dict(source_states=[dict(source_class='runtime', state='missing')]), 'required-source-missing'),
            (dict(reconciliation='duplicate'), 'reconciliation-duplicate'),
            (dict(waiting='waiting'), 'waiting-window'),
            (dict(outstanding=['protected-gap']), 'protected-gap'),
        ]
        for changes, reason in cases:
            with self.subTest(reason=reason):
                b = Builder(); b.make_cut(**changes)
                self.unresolved(b, reason=reason)

    def test_waiting_expiry_never_fabricates_missing_source(self):
        b = Builder(); b.make_cut(waiting='expired', source_states=[dict(source_class='runtime', state='missing')])
        self.unresolved(b, reason='required-source-missing')

    def test_precise_cut_watermarks_and_observations(self):
        for field in ('usage_watermarks', 'observations'):
            with self.subTest(field=field):
                b = Builder(); b.make_cut(**{field: []})
                self.unresolved(b, reason='cut-' + field)

    def test_no_usage_requires_closed_protected_absence(self):
        b = Builder('registered')
        closed = b.commit('close')
        self.assertEqual(b.m.resolve(closed['successor'], 'settlement-successor')['state'], 'closed')
        r = b.commit('attest')
        self.assertEqual(b.m.resolve(r['successor'], 'settlement-successor')['attested'], b.decision)
        self.assertNotEqual(r['successor'], closed['successor'])

    def test_no_usage_false_bases_and_actual_entry(self):
        for basis in ('telemetry-absence', 'provider-zero', 'empty-query', 'timeout', 'operator'):
            with self.subTest(basis=basis):
                b = Builder('registered'); b.make_cut(absence_basis=basis); b.commit('close')
                self.unresolved(b, 'attest', 'absence-not-proven')
        b = Builder('applied'); b.commit('close')
        r = b.apply('attest')
        self.assertEqual(r['outcome'], 'denied')
        self.assertIn('usage-present', r['reasons'])

    def test_policy_three_states_and_negative_successor(self):
        for effect, outcome in (('deny','denied'), ('unknown','unresolved')):
            with self.subTest(effect=effect):
                b = Builder(); b.set_policy(closure=effect)
                first = b.apply('close')
                self.assertEqual(first['outcome'], outcome)
                self.assertIsNone(b.m._head)
                stale = b.envelope('close', expected=None)
                self.reject(b, stale, 'decision-cas')
                second = b.apply('close')
                self.assertEqual(b.m.resolve(second['decision'], 'settlement-closure-decision')['previous'], first['decision'])

    def test_positive_hold_and_head_cas_race(self):
        b = Builder(); old = b.envelope('close')
        allowed = b.m.apply(old)
        self.assertEqual(allowed['outcome'], 'closed')
        self.reject(b, b.envelope('close'), 'settlement-decision-held')
        b.decision = allowed['decision']; b.apply('begin-application'); applied = b.apply('report-application')
        stale = b.envelope('close', expected_head=None, expected_watermark=None)
        self.reject(b, stale, 'settlement-head-cas')
        self.assertEqual(b.m._head, applied['successor'])

    def test_finalization_and_attestation_compete_for_head(self):
        b = Builder('registered'); b.commit('close')
        stale_attest = b.envelope('attest')
        finalized = b.commit('finalize')
        self.assertEqual(b.m.resolve(finalized['successor'], 'settlement-successor')['finalized'], b.decision)
        self.reject(b, stale_attest, 'settlement-head-cas')

    def test_replay_is_detached_and_tamper_closed(self):
        b = Builder(); e = b.envelope('close'); result = b.m.apply(e)
        before = (b.m.snapshot(), b.m.history())
        replay = b.m.apply(e)
        self.assertEqual(replay, result); replay['records'].clear()
        self.assertEqual((b.m.snapshot(), b.m.history()), before)
        changed = copy.deepcopy(e); changed['request']['reason'] = 'changed'; changed['payload_digest'] = c.digest(changed['request'])
        self.reject(b, changed, 'idempotency-conflict')
        detached = v.Model(b.source, b.bootstrap, b.original, history=b.m.history(), schemas=SCHEMAS)
        self.assertEqual(detached.apply(e), result)
        self.assertEqual(detached.snapshot(), b.m.snapshot())

    def test_unknown_reconciles_same_attempt_and_holds_head(self):
        b = Builder(); b.apply('close'); b.apply('begin-application')
        unknown = b.apply('report-application', outcome='unknown')
        self.assertEqual(unknown['application_outcome'], 'unknown')
        self.assertIsNone(b.m._head)
        self.assertEqual(b.m._pending_decision, b.decision)
        self.reject(b, b.envelope('begin-application'), 'application-uncertain')
        settled = b.apply('reconcile-application')
        self.assertEqual(settled['application_outcome'], 'applied')
        self.assertEqual(b.m.resolve(settled['application'], 'settlement-application')['attempt'], unknown.get('attempt', b.attempt))
        self.assertIsNone(b.m._pending_decision)

    def test_not_applied_retry_uses_same_decision(self):
        b = Builder(); first = b.apply('close'); b.apply('begin-application')
        no = b.apply('report-application', outcome='not-applied')
        self.assertEqual(no['application_outcome'], 'not-applied')
        self.assertIsNone(b.m._head)
        retried = b.apply('begin-application')
        self.assertNotEqual(retried['attempt'], b.m.resolve(no['application'], 'settlement-application')['attempt'])
        self.assertEqual(b.m.resolve(retried['application'], 'settlement-application')['decision'], first['decision'])
        self.assertEqual(b.apply('report-application')['application_outcome'], 'applied')

    def test_new_attempt_policy_revocation_and_deadline(self):
        for retry in (False, True):
            with self.subTest(retry=retry):
                b = Builder(); b.apply('close')
                if retry:
                    b.apply('begin-application'); b.apply('report-application', outcome='not-applied')
                prior = b.application
                b.policy = b.advance(b.policy, state='revoked')
                result = b.apply('begin-application')
                self.assertEqual((result['application_outcome'], result['reason']),
                                 ('unresolved', 'new-attempt-input-unresolved'))
                self.assertEqual(b.application, prior)
                self.assertEqual(b.m._pending_decision, b.decision)
                self.assertIsNone(b.m._head)
        b = Builder(); b.apply('close'); b.now = b.deadline
        result = b.apply('begin-application')
        self.assertEqual(result['check_code'], 'decision-deadline')
        self.assertNotIn(c.key(b.decision), b.m._apps)

    def test_pending_and_unknown_outcome_can_converge_after_revocation(self):
        for status in ('pending', 'unknown'):
            with self.subTest(status=status):
                b = Builder(); b.apply('close'); b.apply('begin-application')
                if status == 'unknown': b.apply('report-application', outcome='unknown')
                b.policy = b.advance(b.policy, state='revoked')
                b.now = b.deadline
                r = b.apply('reconcile-application' if status == 'unknown' else 'report-application')
                self.assertEqual(r['application_outcome'], 'applied')
                self.assertIsNotNone(b.m._head)

    def test_atomic_late_publication_failure_is_retryable(self):
        b = Builder(); b.apply('close'); b.apply('begin-application')
        envelope = b.envelope('report-application')
        original = c.record
        def fail(kind, *args, **kwargs):
            if kind == 'settlement-publication-intent': raise v.Rejection('synthetic', 'late-publication')
            return original(kind, *args, **kwargs)
        with patch.object(c, 'record', side_effect=fail): self.reject(b, envelope, 'late-publication')
        result = b.m.apply(envelope)
        self.assertEqual(result['application_outcome'], 'applied')
        self.assertEqual(b.m._head, result['successor'])

    def test_applied_historical_begin_returns_original_successor(self):
        b = Builder('registered'); close = b.commit('close')
        old_decision, old_application = b.decision, b.application
        b.commit('finalize')
        historical = b.envelope('begin-application', decision=old_decision,
                                application=old_application, expected_watermark=close['watermark'])
        before = (b.m._head, b.m._watermark, copy.deepcopy(b.m._apps))
        result = b.m.apply(historical)
        self.assertTrue(result['historical'])
        self.assertEqual((result['successor'], result['watermark']), (close['successor'], close['watermark']))
        self.assertEqual((b.m._head, b.m._watermark, b.m._apps), before)
        self.assertEqual(len(b.m.history()), 7)

    def test_closed_scope_forbids_import_and_empty_successor(self):
        b = Builder()
        self.reject(b, b.envelope('advance-accounting'), 'strict-successor-required')
        b.commit('close')
        adjustment = t19.Builder('applied'); adjustment.commit()
        self.assertEqual((adjustment.source, adjustment.bootstrap, adjustment.usage),
                         (b.source, b.bootstrap, b.original))
        successor = dict(usage=b.m._usage_history, adjustment=adjustment.m.history(), budget=[])
        self.reject(b, b.envelope('advance-accounting', successor=successor), 'opened-reopen-required')

    def test_ct18_unknown_original_converges_then_import_allows_closure(self):
        b = Builder('unknown')
        self.unresolved(b, reason='usage-original-unapplied')
        b.usage_builder.apply('reconcile-application')
        successor = dict(usage=b.usage_builder.m.history(), adjustment=[], budget=[])
        imported = b.apply('advance-accounting', successor=successor)
        self.assertEqual(imported['accounting_digest'], b.m._accounting)
        self.assertEqual(b.m._usage_history, successor['usage'])
        b.make_cut()
        self.assertEqual(b.apply('close')['outcome'], 'closed')

    def test_ct19_late_original_supersedes_negative_ct18_head(self):
        for stage in ('denied-original', 'unresolved-original'):
            with self.subTest(stage=stage):
                aj = t19.Builder(stage); aj.opened()
                decision = aj.apply('late-original')
                self.assertEqual(decision['outcome'], 'allowed')
                aj.apply('begin-application'); aj.apply('report-application')
                b = Builder('registered', adjustment=aj.m.history(), original=aj.usage)
                self.assertEqual(b.apply('close')['outcome'], 'closed')

    def test_precise_prefix_import_before_closure(self):
        aj = t19.Builder('applied'); aj.commit()
        b = Builder(); successor = dict(usage=b.m._usage_history, adjustment=aj.m.history(), budget=[])
        first = b.apply('advance-accounting', successor=successor)
        self.assertEqual(first['accounting_digest'], b.m._accounting)
        self.assertEqual(b.m._usage.history(), aj.m.history())
        b.make_cut()
        self.assertEqual(b.commit('close')['application_outcome'], 'applied')
        rewrite = dict(usage=b.m._usage_history, adjustment=[], budget=[])
        self.reject(b, b.envelope('advance-accounting', successor=rewrite), 'opened-reopen-required')

    def test_late_evidence_requires_original_appropriate_to_kind(self):
        b = Builder(); b.commit('close')
        late = b.late_evidence('late-original')
        self.unresolved(b, 'reopen', 'late-original-already-exists', evidence=late)
        empty = Builder('registered'); empty.commit('close')
        late = empty.late_evidence('correction')
        self.unresolved(empty, 'reopen', 'late-adjustment-needs-original', evidence=late)

    def test_reopen_import_reclose_requires_late_resolution_and_new_accounting(self):
        b = Builder(); closed = b.commit('close')
        late = b.late_evidence('correction'); opened = b.commit('reopen', evidence=late)
        body = b.m.resolve(opened['successor'], 'settlement-successor')
        self.assertEqual((body['state'], body['previous']), ('opened', closed['successor']))
        self.unresolved(b, 'close', 'successor-accounting-required')
        aj = t19.Builder('applied'); aj.commit()
        successor = dict(usage=b.m._usage_history, adjustment=aj.m.history(), budget=[])
        b.apply('advance-accounting', successor=successor)
        b.make_cut()
        self.unresolved(b, 'close', 'late-evidence-unreconciled')
        b.make_cut(resolved_late=[late])
        reclosed = b.commit('close')
        self.assertEqual(b.m.resolve(reclosed['successor'], 'settlement-successor')['resolved_late'], [late])
        self.assertEqual(b.m.resolve(reclosed['watermark'], 'settlement-watermark')['previous'], opened['watermark'])

    def test_no_original_late_path_uses_actual_ct19_entry(self):
        b = Builder('registered'); b.commit('close')
        late = b.late_evidence('late-original')
        opened = b.commit('reopen', evidence=late)
        self.assertEqual(b.m.resolve(opened['successor'], 'settlement-successor')['state'], 'opened')
        aj = t19.Builder('registered'); aj.opened(); aj.apply('late-original')
        aj.apply('begin-application'); applied = aj.apply('report-application')
        self.assertEqual(aj.m.resolve(applied['entry'], 'usage-entry')['kind'], 'late-original')
        b.apply('advance-accounting', successor=dict(usage=b.m._usage_history, adjustment=aj.m.history(), budget=[]))
        b.make_cut(resolved_late=[late])
        self.assertEqual(b.apply('close')['outcome'], 'closed')

    def test_observed_late_cannot_be_omitted_from_finalization(self):
        b = Builder(); b.commit('close')
        late = b.late_evidence('correction')
        self.unresolved(b, 'finalize', 'late-evidence-needs-reopen')
        b.records = [row for row in b.records if row['ref'] != late]
        b.current = [ref for ref in b.current if ref != late]
        self.unresolved(b, 'finalize', 'late-evidence-needs-reopen')
        self.assertIn(c.key(late), b.m._known_late)

    def test_late_arriving_during_pending_close_does_not_change_old_decision(self):
        b = Builder(); decision = b.apply('close'); b.apply('begin-application')
        late = b.late_evidence('correction', closure=ext('settlement-successor', 'future'))
        applied = b.apply('report-application')
        self.assertEqual(applied['application_outcome'], 'applied')
        self.assertEqual(b.m.resolve(applied['successor'], 'settlement-successor')['resolved_late'], [])
        self.unresolved(b, 'finalize', 'late-evidence-needs-reopen')
        self.assertEqual(b.m.resolve(decision['decision'], 'settlement-closure-decision')['resolved_late'], [])

    def test_reopen_requires_exact_late_evidence(self):
        b = Builder(); b.commit('close')
        self.unresolved(b, 'reopen', 'late-evidence-required')
        wrong = b.late_evidence('correction', accounting_digest=c.digest('wrong-accounting'))
        self.unresolved(b, 'reopen', 'late-evidence-binding', evidence=wrong)

    def test_application_operation_shape_is_closed(self):
        b = Builder(); b.apply('close')
        bad = b.envelope('begin-application', observation=ext('application-observation'))
        self.reject(b, bad, 'application-input-shape')
        b.apply('begin-application')
        bad = b.envelope('report-application', observation=None)
        self.reject(b, bad, 'application-input-shape')
        other = Builder(); other.apply('close'); other.apply('begin-application')
        other.apply('report-application', outcome='unknown')
        bad = other.envelope('reconcile-application', observation=ext('application-observation'))
        self.reject(other, bad, 'application-input-shape')

    def test_scope_dimensions_and_source_classes_are_exact(self):
        b = Builder(); b.scope_revision = b.advance(b.scope_revision, usage_dimensions=[])
        b.cut = b.advance(b.cut, scope_revision=b.scope_revision)
        self.unresolved(b, reason='scope-dimensions')
        b = Builder(); b.make_cut(source_states=[])
        self.unresolved(b, reason='source-class-set')

    def test_schema_rejects_secret_fields_and_unbounded_revision(self):
        b = Builder(); valid = b.envelope('close'); SCHEMAS.check(valid)
        for alteration in ('request', 'database'):
            with self.subTest(alteration=alteration):
                bad = copy.deepcopy(valid)
                bad[alteration]['secret'] = 'not-in-profile'
                if alteration == 'request': bad = b.sign(bad)
                with self.assertRaises(v.Rejection): SCHEMAS.check(bad)
        bad = copy.deepcopy(valid)
        bad['request']['scope_revision']['revision'] = '1\n'
        bad = b.sign(bad)
        with self.assertRaises(v.Rejection): SCHEMAS.check(bad)

    def test_successor_journal_tamper_and_duplicate_fail_closed(self):
        adjustment = t19.Builder('applied'); adjustment.commit()
        budget = t20.Builder(); budget.apply('authorize')
        b = Builder()
        for owner, history in (('adjustment', adjustment.m.history()), ('budget', budget.m.history())):
            with self.subTest(owner=owner):
                successor = dict(usage=b.m._usage_history, adjustment=[], budget=[])
                successor[owner] = copy.deepcopy(history)
                successor[owner][0]['request']['now'] += 1
                self.reject(b, b.envelope('advance-accounting', successor=successor))
                successor[owner] = copy.deepcopy(history) + [copy.deepcopy(history[0])]
                self.reject(b, b.envelope('advance-accounting', successor=successor))
        self.assertEqual((b.m._usage.history(), b.m._budget.history()), ([], []))

    def test_valid_alternate_history_cannot_rewrite_imported_prefix(self):
        first = t19.Builder('applied'); first.apply('adjust', quantity=dict(coefficient='100', scale=3))
        alternate = t19.Builder('applied'); alternate.apply('adjust', quantity=dict(coefficient='200', scale=3))
        b = Builder(adjustment=first.m.history())
        successor = dict(usage=b.m._usage_history, adjustment=alternate.m.history(), budget=[])
        self.reject(b, b.envelope('advance-accounting', successor=successor), 'accounting-history-rewrite')

    def test_missing_protected_ref_cannot_close(self):
        b = Builder()
        result = self.unresolved(b, cut=ext('settlement-cut', 'missing'))
        self.assertIn('unresolved-reference', result['reasons'])
        self.assertIsNone(b.m._head)


CASES = {
    'closed-chain': 'test_closed_chain_smoke',
    'original-unapplied': 'test_original_allowed_unapplied_blocks_closure',
    'adjustment-unapplied': 'test_actual_adjustment_allowed_unapplied_blocks_closure',
    'budget-open-reservation': 'test_actual_budget_reservation_blocks_closure',
    'protected-cut-blockers': 'test_protected_closure_cut_blockers',
    'no-usage-positive': 'test_no_usage_requires_closed_protected_absence',
    'no-usage-false-bases': 'test_no_usage_false_bases_and_actual_entry',
    'negative-decision-chain': 'test_policy_three_states_and_negative_successor',
    'unknown-application': 'test_unknown_reconciles_same_attempt_and_holds_head',
    'atomic-publication': 'test_atomic_late_publication_failure_is_retryable',
    'detached-replay': 'test_replay_is_detached_and_tamper_closed',
    'ct18-convergence-import': 'test_ct18_unknown_original_converges_then_import_allows_closure',
    'negative-original-successor': 'test_ct19_late_original_supersedes_negative_ct18_head',
    'reopen-reclose': 'test_reopen_import_reclose_requires_late_resolution_and_new_accounting',
    'late-original-after-reopen': 'test_no_original_late_path_uses_actual_ct19_entry',
    'late-evidence-knowledge': 'test_observed_late_cannot_be_omitted_from_finalization',
    'closed-schema': 'test_schema_rejects_secret_fields_and_unbounded_revision',
}


def run_cases():
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == {'cases': CASES}, 'fixture-index')
    suite = unittest.TestSuite(SettlementTests(name) for name in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure: ' + str(result.errors + result.failures))
    return dict(scenarios=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
