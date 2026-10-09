"""Synthetic protected accounting inputs; never live usage or commercial facts."""
import copy
import sys
import unittest
from unittest.mock import patch
import validate_usage as v

c = v.c
sys.modules['validate_authorization'] = v.a
t = v.launcher.load_checked('_ct18_fixture_inputs', v.ROOT.parent / 'authorization_v1/tests/test_authorization_contract.py', '253f69e0e58708ec0932a6e0cf3ef19ae011fc88cc8aba1babdbb1cd897b53f0')
SCHEMAS = v.Schemas()


class Builder:
    def __init__(self, authorization='authorized'):
        self.b, self.auth = t.ready(authorize=authorization == 'authorized')
        if authorization == 'denied':
            r = self.auth.apply(self.b.envelope('authorize', policy_changes={'effect':'deny'}))
            self.b.decision = r['decision']
        self.source, self.bootstrap = self.b.source.history(), self.auth.history()
        self.m = v.Model(self.source, self.bootstrap, schemas=SCHEMAS)
        self.records, self.current, self.sequence = [], [], 0
        self.projection = self.decision = self.application = self.attempt = self.observation = self.watermark = None
        self.sources = []; self.quantity = dict(coefficient='1000', scale=3); self.now = 10
        base = dict(issuer='BP03R1-Usage', scope=self.b.scope, state='active', valid_from=0, expires_at=200)
        self.authority = self.add('accounting-authority', 'authority', dict(base, actor=self.b.actor))
        self.dimension = self.add('usage-dimension', 'dimension', dict(base, name='technical-work'))
        self.unit = self.add('usage-unit', 'unit', dict(base, name='work-unit', dimension=self.dimension, scale=3))
        provider = dict(definition=t.ext('provider-definition'), service=t.ext('external-provider-service'), binding=t.ext('provider-binding'))
        self.context = self.add('accounting-context', 'context', dict(issuer='BP02', subject=self.b.op, scope=self.b.scope,
            actor=self.b.actor, capability=t.caps()[0], provider=provider, purpose='admitted-purpose', attempt=t.ext('dispatch-attempt'),
            source_cut=t.ext('source-cut'), state='active', valid_from=0, expires_at=200))

    def add(self, kind, name, payload, revision='1'):
        row = c.record(kind, name, payload, revision)
        existing = next((r for r in self.records if c.key(r['ref']) == c.key(row['ref'])), None)
        if existing is not None:
            assert existing == row
            return row['ref']
        self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref): return copy.deepcopy(next(r['payload'] for r in self.records if r['ref'] == ref))

    def advance(self, ref, **changes):
        return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes), str(int(ref['revision']) + 1))

    def evidence(self, name='one', **changes):
        payload = dict(issuer='protected-source', projection=self.projection, scope=self.b.scope, source=t.ext('usage-source', name),
            source_class='runtime', collector=t.ext('protected-collector'), observed_cut=t.ext('observation-cut'),
            received_cut=t.ext('received-cut'), source_cut=t.ext('source-cut'), raw_digest=c.digest(['raw', name]),
            dimension=self.dimension, unit=self.unit, quantity=self.quantity, occurrence='occurrence-one',
            provenance=[t.ext('protected-provenance')], duplicate_key='duplicate-one', conflict_key=v.occurrence(self.projection, 'occurrence-one'))
        payload.update(changes)
        return self.add('source-evidence', 'evidence-' + name, payload)

    def db(self): return copy.deepcopy(dict(records=self.records, current=self.current, authorization=self.b.db()))

    def sign(self, e):
        e = copy.deepcopy(e); e['request']['source_base'] = self.m._base
        e['request']['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(e['request']); return e

    def envelope(self, op, **fields):
        self.sequence += 1
        effect = fields.pop('effect', 'allow'); outcome = fields.pop('outcome', 'applied')
        result_changes = fields.pop('result_changes', {})
        q = dict(operation=op, issuer='BP03R1-Usage' if op in ('project', 'register', 'recognize') else 'BP04',
            idempotency='usage-request-' + str(self.sequence), scope=self.b.scope, actor=self.b.actor, now=self.now)
        if op == 'project': q.update(subject=self.b.op, authorization=self.b.decision, context=self.context, expected=None)
        elif op == 'register': q.update(projection=self.projection, evidence=fields.pop('evidence', None) or self.evidence())
        elif op == 'recognize':
            self.commitment = self.add('operation-commitment', 'commitment', dict(issuer='BP04', projection=self.projection,
                scope=self.b.scope, state='committed', source_cut=t.ext('source-cut'), valid_from=0, expires_at=200)) if not hasattr(self, 'commitment') else self.commitment
            self.settlement = self.add('settlement-status', 'settlement', dict(issuer='BP03R1-Settlement', projection=self.projection,
                scope=self.b.scope, state='open', scope_revision=t.ext('settlement-scope'), valid_from=0, expires_at=200)) if not hasattr(self, 'settlement') else self.settlement
            q.update(projection=self.projection, sources=v.a.a.ordered(self.sources), dimension=self.dimension, unit=self.unit,
                quantity=self.quantity, occurrence='occurrence-one', source_cut=t.ext('source-cut'), normalization=None,
                commitment=self.commitment, settlement=self.settlement, expected=self.decision, expected_entry=None)
        elif op == 'begin-application': q.update(decision=self.decision, expected=self.application, expected_watermark=self.watermark)
        else:
            q.update(application=self.application, expected_watermark=self.watermark)
            p = dict(issuer='BP04', decision=self.decision, attempt=self.attempt, application=self.application,
                outcome=outcome, reason='protected accounting outcome', valid_from=0, expires_at=200)
            if op == 'report-application': q['observation'] = self.add('application-observation', 'observation-' + str(self.sequence), p)
            else:
                p['observation'] = self.observation
                p.update(result_changes)
                name = 'reconciliation-' + c.digest(self.attempt)
                revision = str(1 + max([int(r['ref']['revision']) for r in self.records
                    if c.slot(r['ref']) == ('application-reconciliation', name)] or [0]))
                q['reconciliation'] = self.add('application-reconciliation', name, p, revision)
            if op == 'report-application' and result_changes:
                q['observation'] = self.advance(q['observation'], **result_changes)
        q.update(fields)
        if op in ('project', 'register', 'recognize'):
            q.setdefault('authority', self.authority)
            digest = c.digest(v.semantic(q))
            if 'policy' not in q:
                q['policy'] = self.add('accounting-policy', digest, dict(issuer='BP03R1-Usage', authority=q['authority'], scope=q['scope'],
                    actor=q['actor'], request_digest=digest, effect=effect, reason='protected usage policy', valid_from=0, expires_at=200))
        return self.sign(dict(database=self.db(), request=q))

    def apply(self, op, **fields):
        e = self.envelope(op, **fields); r = self.m.apply(e)
        for k in ('projection', 'decision', 'application', 'attempt', 'watermark'):
            if k in r: setattr(self, k, r[k])
        if op == 'register' and r['observation'] not in self.sources: self.sources.append(r['observation'])
        if op == 'report-application': self.observation = e['request']['observation']
        return r


def ready(stage='allowed'):
    b = Builder()
    b.apply('project')
    if stage == 'projected': return b, b.m
    b.apply('register')
    if stage == 'registered': return b, b.m
    b.apply('recognize')
    if stage == 'allowed': return b, b.m
    b.apply('begin-application')
    if stage == 'pending': return b, b.m
    b.apply('report-application', outcome='unknown' if stage == 'unknown' else 'applied')
    return b, b.m


CASES = {
    'exact-recognition-and-application': 'test_positive',
    'unknown-converges-same-decision': 'test_unknown',
    'not-applied-retries-same-decision': 'test_not_applied_retry_keeps_same_decision',
    'atomic-publication-failure': 'test_atomic_failure',
    'current-authorization-required': 'test_missing_authorization_cannot_project',
    'historical-authorization-not-new-execution': 'test_existing_projection_can_recognize_after_execution_authorization_expires',
    'projection-not-usage': 'test_projection_is_not_usage_or_dispatch',
    'exact-source-duplicate': 'test_exact_source_duplicate_reuses_observation',
    'source-version-rebind': 'test_source_version_rebind_rejected',
    'conflicting-sources-preserved': 'test_incomplete_source_set_cannot_select_away_conflict',
    'unknown-commitment': 'test_unknown_commitment_is_unresolved',
    'closed-settlement': 'test_closed_settlement_is_unresolved',
    'zero-not-no-usage': 'test_zero_quantity_remains_accounting_not_no_usage',
    'negative-successor-cas': 'test_negative_recognition_successor_is_expected_current',
    'allowed-repeat-historical': 'test_allowed_semantic_repeat_is_historical',
    'repeated-unknown-same-reconciliation-identity': 'test_repeated_unknown_reconciliation_same_identity_revision',
    'entry-claim-watermark-binding': 'test_entry_claim_watermark_bind_exact_application',
    'late-failure-atomic': 'test_entry_claim_watermark_late_failures_are_atomic',
    'detached-high-water': 'test_detached_recovery_preserves_observed_high_water',
    'numeric-and-reference-tail-newlines': 'test_schema_rejects_terminal_newlines_in_quantity_and_refs',
    'historical-applied-replay-after-lineage-growth': 'test_historical_applied_replay_survives_unrelated_lineage',
    'historical-replay-tamper-closed': 'test_historical_replay_tampering_rejected_after_lineage_growth',
    'new-request-requires-observed-lineage': 'test_new_request_still_rejects_omitted_observed_lineage',
}


class UsageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, m, e):
        before = (m.snapshot(), m.history())
        with self.assertRaises(v.Rejection): m.apply(e)
        self.assertEqual((m.snapshot(), m.history()), before)

    def reject_code(self, m, e, code):
        SCHEMAS.check(e)
        before = (m.snapshot(), m.history())
        with self.assertRaises(v.Rejection) as caught: m.apply(e)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual((m.snapshot(), m.history()), before)

    def unresolved(self, b, **fields):
        r = b.apply('recognize', **fields)
        self.assertEqual(r['outcome'], 'unresolved')
        self.assertEqual(b.m.snapshot()['entries'], [])
        return r

    def recognition_state(self, b, commitment='committed', settlement='open'):
        b.commitment = b.add('operation-commitment', 'commitment', dict(issuer='BP04', projection=b.projection,
            scope=b.b.scope, state=commitment, source_cut=t.ext('source-cut'), valid_from=0, expires_at=200))
        b.settlement = b.add('settlement-status', 'settlement', dict(issuer='BP03R1-Settlement', projection=b.projection,
            scope=b.b.scope, state=settlement, scope_revision=t.ext('settlement-scope'), valid_from=0, expires_at=200))

    def add_unrelated_lineage(self, b):
        lineage = b.b.commercial.lineage
        original = copy.deepcopy(lineage)
        for index, kind in enumerate(t.FIELDS):
            node = dict(kind=kind, identity=t.identity(kind, 'three'))
            if index: node['parent'] = t.identity(t.FIELDS[index - 1], 'three')
            lineage['nodes'].append(node)
        lineage['authenticated_actors'].append(dict(kind='tenant_principal', identity=t.identity('principal', 'three')))
        return original

    def knowledge(self, m):
        lineage = m._auth._commercial._lineage
        return copy.deepcopy((m.snapshot(), m.history(), m._observed, m._bindings, m._replays,
            m._auth._observed, m._auth._commercial._observed, lineage._records, lineage._authenticated))

    def test_positive(self):
        b, m = ready(); self.assertEqual(m.snapshot()['entries'], [])
        b.apply('begin-application'); r = b.apply('report-application')
        self.assertEqual(r['application_outcome'], 'applied')
        entry = m.resolve(r['entry'], 'usage-entry')
        self.assertEqual(entry['quantity'], b.quantity); self.assertEqual(entry['decision'], b.decision)
        self.assertEqual(len(m.snapshot()['entries']), 1); self.assertEqual(len(m.snapshot()['claims']), 1)
        self.assertEqual(len(m.snapshot()['watermarks']), 1)

    def test_unknown(self):
        b, m = ready('unknown'); decision = b.decision
        self.reject(m, b.envelope('begin-application'))
        r = b.apply('reconcile-application'); self.assertEqual(r['application_outcome'], 'applied')
        self.assertEqual(m.resolve(r['entry'], 'usage-entry')['decision'], decision)

    def test_not_applied(self):
        b, m = ready('pending'); b.apply('report-application', outcome='not-applied')
        b.apply('begin-application'); r = b.apply('report-application')
        self.assertEqual(r['application_outcome'], 'applied'); self.assertEqual(len(m.snapshot()['entries']), 1)

    def test_atomic_failure(self):
        b, m = ready('pending'); e = b.envelope('report-application'); original = c.record
        knowledge = (copy.deepcopy(m._observed), copy.deepcopy(m._bindings), copy.deepcopy(m._replays))
        def fail(kind, *args, **kwargs):
            if kind == 'usage-publication-intent': raise v.Rejection('synthetic', 'publication-failure')
            return original(kind, *args, **kwargs)
        with patch.object(c, 'record', side_effect=fail): self.reject(m, e)
        self.assertEqual((m._observed, m._bindings, m._replays), knowledge)
        self.assertEqual(m.snapshot()['entries'], []); self.assertEqual(m.snapshot()['claims'], [])
        self.assertEqual(m.snapshot()['watermarks'], [])
        self.assertEqual(m.apply(e)['application_outcome'], 'applied')
        self.assertEqual(len(m.snapshot()['entries']), 1)

    def test_missing_authorization_cannot_project(self):
        b = Builder(authorization='missing')
        self.reject_code(b.m, b.envelope('project', authorization=t.ext('authorization-decision')), 'unresolved-owned-ref')

    def test_denied_authorization_cannot_project(self):
        b = Builder(authorization='denied')
        self.reject_code(b.m, b.envelope('project'), 'operation-not-authorized')

    def test_expired_authorization_cannot_project(self):
        b = Builder(); b.now = 101
        self.reject(b.m, b.envelope('project'))

    def test_existing_projection_can_recognize_after_execution_authorization_expires(self):
        b, m = ready('registered'); b.now = 101
        r = b.apply('recognize'); self.assertEqual(r['outcome'], 'allowed')
        b.apply('begin-application'); applied = b.apply('report-application')
        self.assertEqual(applied['application_outcome'], 'applied')
        self.assertEqual(len(m.snapshot()['entries']), 1)

    def test_stale_authorization_inputs_cannot_project(self):
        b = Builder(); b.b.advance(b.b.op, purpose='other-purpose')
        self.reject(b.m, b.envelope('project'))

    def test_projection_is_not_usage_or_dispatch(self):
        b, m = ready('projected'); snap = m.snapshot()
        self.assertEqual(len(snap['projections']), 1)
        for key in ('observations', 'decisions', 'applications', 'entries', 'claims', 'watermarks'):
            self.assertEqual(snap[key], [])

    def test_projection_cannot_reset(self):
        b, m = ready('projected')
        self.reject_code(m, b.envelope('project'), 'projection-already-exists')

    def test_context_must_be_active(self):
        b = Builder(); b.context = b.advance(b.context, state='unknown')
        self.reject_code(b.m, b.envelope('project'), 'operation-context-binding')

    def test_provider_context_identity_is_preserved(self):
        b, m = ready('projected')
        self.assertEqual(m.resolve(b.projection, 'technical-operation')['provider'], b.body(b.context)['provider'])

    def test_project_wrong_actor_scope(self):
        b = Builder()
        self.reject_code(b.m, b.envelope('project', scope=t.scope('two')), 'actor-lineage')

    def test_registration_is_only_observation(self):
        b, m = ready('registered'); snap = m.snapshot()
        self.assertEqual(len(snap['observations']), 1)
        self.assertEqual(snap['entries'], []); self.assertEqual(snap['decisions'], [])

    def test_exact_source_duplicate_reuses_observation(self):
        b, m = ready('registered'); original = b.sources[0]
        r = b.apply('register', evidence=b.evidence())
        self.assertEqual(r['observation'], original)
        self.assertEqual(len(m.snapshot()['observations']), 1)

    def test_source_version_rebind_rejected(self):
        b, m = ready('registered')
        e = b.envelope('register', evidence=b.evidence('other', source=t.ext('usage-source','one'), raw_digest=c.digest('changed')))
        self.reject_code(m, e, 'source-version-rebind')

    def test_source_identity_not_recycled_across_versions(self):
        b, m = ready('registered')
        source = dict(t.ext('usage-source','one'), revision='2', digest=c.digest(['source-revision-2']))
        e = b.envelope('register', evidence=b.evidence('other', source=source, source_class='provider'))
        self.reject_code(m, e, 'source-identity-recycle')

    def test_same_duplicate_key_conflicting_version_rejected(self):
        b, m = ready('registered')
        source = dict(t.ext('usage-source','one'), revision='2', digest=c.digest(['source-revision-2']))
        e = b.envelope('register', evidence=b.evidence('other', source=source, raw_digest=c.digest('different')))
        self.reject_code(m, e, 'source-duplicate-conflict')

    def test_source_conflict_key_is_exact(self):
        b, m = ready('projected')
        self.reject_code(m, b.envelope('register', evidence=b.evidence(conflict_key='different')), 'source-conflict-key')

    def test_source_scope_cannot_cross_lineage(self):
        b, m = ready('projected')
        self.reject_code(m, b.envelope('register', evidence=b.evidence(scope=t.scope('two'))), 'source-boundary')

    def test_source_projection_must_match(self):
        b, m = ready('projected')
        self.reject_code(m, b.envelope('register', evidence=b.evidence(projection=t.ext('technical-operation'))), 'source-boundary')

    def test_source_registration_policy_denies(self):
        b, m = ready('projected')
        self.reject_code(m, b.envelope('register', effect='deny'), 'registration-policy')

    def test_source_registration_replay_is_one_observation(self):
        b, m = ready('projected'); e = b.envelope('register'); r = m.apply(e)
        before = m.snapshot(); count = len(m.history())
        self.assertEqual(m.apply(e), r)
        self.assertEqual(m.snapshot(), before); self.assertEqual(len(m.history()), count)

    def test_recognition_denied_creates_no_entry(self):
        b, m = ready('registered'); r = b.apply('recognize', effect='deny')
        self.assertEqual(r['outcome'], 'denied')
        self.assertEqual(m.snapshot()['entries'], []); self.assertEqual(m.snapshot()['watermarks'], [])

    def test_recognition_unknown_policy_is_unresolved(self):
        b, m = ready('registered'); self.unresolved(b, effect='unknown')

    def test_missing_source_set_is_unresolved(self):
        b, m = ready('projected'); self.unresolved(b)

    def test_incomplete_source_set_cannot_select_away_conflict(self):
        b, m = ready('registered'); first = b.sources[0]
        second = b.apply('register', evidence=b.evidence('two', quantity=dict(coefficient='2000', scale=3)))['observation']
        self.assertNotEqual(first, second)
        self.unresolved(b, sources=[first])
        self.unresolved(b)
        self.assertEqual(len(m.snapshot()['observations']), 2)

    def test_wrong_source_quantity_is_unresolved(self):
        b, m = ready('registered'); self.unresolved(b, quantity=dict(coefficient='2000', scale=3))

    def test_wrong_dimension_is_unresolved(self):
        b, m = ready('registered')
        other = b.add('usage-dimension', 'other', dict(b.body(b.dimension), name='other-work'))
        self.unresolved(b, dimension=other)

    def test_wrong_unit_is_unresolved(self):
        b, m = ready('registered')
        other = b.add('usage-unit', 'other', dict(b.body(b.unit), name='other-unit'))
        self.unresolved(b, unit=other)

    def test_unsupported_scale_is_unresolved(self):
        b, m = ready('registered'); self.unresolved(b, quantity=dict(coefficient='1000', scale=2))

    def test_unknown_commitment_is_unresolved(self):
        b, m = ready('registered'); self.recognition_state(b, commitment='unknown')
        self.unresolved(b)

    def test_missing_commitment_is_unresolved(self):
        b, m = ready('registered'); self.unresolved(b, commitment=t.ext('operation-commitment'))

    def test_closed_settlement_is_unresolved(self):
        b, m = ready('registered'); self.recognition_state(b, settlement='closed')
        self.unresolved(b)

    def test_unknown_settlement_is_unresolved(self):
        b, m = ready('registered'); self.recognition_state(b, settlement='unknown')
        self.unresolved(b)

    def test_zero_quantity_remains_accounting_not_no_usage(self):
        b = Builder(); b.quantity = dict(coefficient='0', scale=3)
        b.apply('project'); b.apply('register'); r = b.apply('recognize')
        self.assertEqual(r['outcome'], 'allowed'); self.assertFalse(r['no_usage_attested'])
        b.apply('begin-application'); applied = b.apply('report-application')
        self.assertEqual(b.m.resolve(applied['entry'], 'usage-entry')['quantity'], b.quantity)
        self.assertFalse(applied['no_usage_attested'])

    def test_negative_recognition_successor_is_expected_current(self):
        b, m = ready('registered'); first = b.apply('recognize', effect='deny')['decision']
        policy = m.resolve(first, 'usage-recognition')['binding']['policy']
        allowed = b.apply('recognize', policy=b.advance(policy, effect='allow'))
        self.assertEqual(allowed['outcome'], 'allowed')
        self.assertEqual(m.resolve(allowed['decision'], 'usage-recognition')['previous'], first)

    def test_negative_successor_stale_cas_fails(self):
        b, m = ready('registered'); first = b.apply('recognize', effect='deny')['decision']
        policy = m.resolve(first, 'usage-recognition')['binding']['policy']
        self.reject_code(m, b.envelope('recognize', expected=None, policy=policy), 'recognition-expected-current')
        self.assertEqual(m.resolve(first, 'usage-recognition')['outcome'], 'denied')

    def test_allowed_semantic_repeat_is_historical(self):
        b, m = ready('allowed'); before = len(m.snapshot()['decisions'])
        r = b.apply('recognize')
        self.assertEqual(r['decision'], b.decision); self.assertTrue(r['historical'])
        self.assertEqual(len(m.snapshot()['decisions']), before)

    def test_allowed_decision_cannot_be_replaced_by_quantity(self):
        b, m = ready('allowed')
        self.reject_code(m, b.envelope('recognize', quantity=dict(coefficient='2000', scale=3)), 'original-already-authorized')

    def test_recognition_replay_does_not_reissue(self):
        b, m = ready('registered'); e = b.envelope('recognize'); r = m.apply(e)
        before = m.snapshot(); count = len(m.history())
        self.assertEqual(m.apply(e), r); self.assertEqual(m.snapshot(), before)
        self.assertEqual(len(m.history()), count)

    def test_idempotency_payload_conflict(self):
        b, m = ready('registered'); e = b.envelope('recognize'); m.apply(e)
        conflict = copy.deepcopy(e); conflict['request']['now'] += 1; conflict = b.sign(conflict)
        self.reject_code(m, conflict, 'idempotency-conflict')

    def test_historical_applied_replay_survives_unrelated_lineage(self):
        b, m = ready('pending'); old = b.envelope('report-application')
        applied = m.apply(old)
        self.assertEqual(applied['application_outcome'], 'applied')
        self.add_unrelated_lineage(b)
        registered = m.apply(b.envelope('register', evidence=b.evidence('late')))
        self.assertEqual(registered['observation']['kind'], 'usage-observation')
        before = self.knowledge(m)
        replay = m.apply(old)
        self.assertEqual(replay, applied); self.assertEqual(replay['entry'], applied['entry'])
        self.assertEqual(self.knowledge(m), before)
        replay['records'].clear(); replay['entry']['id'] = 'caller-mutated-copy'
        self.assertEqual(m.apply(old), applied)
        self.assertEqual(self.knowledge(m), before)
        detached = v.Model(b.source, b.bootstrap, m.history(), schemas=SCHEMAS)
        detached_before = self.knowledge(detached)
        self.assertEqual(detached.apply(old), applied)
        self.assertEqual(self.knowledge(detached), detached_before)

    def test_historical_replay_tampering_rejected_after_lineage_growth(self):
        b, m = ready('pending'); old = b.envelope('report-application'); m.apply(old)
        self.add_unrelated_lineage(b)
        m.apply(b.envelope('register', evidence=b.evidence('late')))
        before = self.knowledge(m)
        changed_request = copy.deepcopy(old); changed_request['request']['now'] += 1
        self.reject_code(m, changed_request, 'payload-digest')
        changed_database = copy.deepcopy(old)
        changed_database['database']['authorization']['commercial']['lineage'] = copy.deepcopy(b.b.commercial.lineage)
        self.reject_code(m, changed_database, 'input-binding')
        resigned = copy.deepcopy(old); resigned['request']['now'] += 1; resigned = b.sign(resigned)
        self.reject_code(m, resigned, 'idempotency-conflict')
        self.assertEqual(self.knowledge(m), before)

    def test_new_request_still_rejects_omitted_observed_lineage(self):
        b, m = ready('projected'); original = self.add_unrelated_lineage(b)
        m.apply(b.envelope('register', evidence=b.evidence('after-growth')))
        e = b.envelope('register', evidence=b.evidence('new-request'))
        e['database']['authorization']['commercial']['lineage'] = original
        e = b.sign(e)
        self.reject_code(m, e, 'continuity-unresolved')

    def test_pending_application_cannot_start_with_new_key(self):
        b, m = ready('pending')
        self.reject_code(m, b.envelope('begin-application'), 'application-uncertain-or-already-applied')

    def test_unknown_application_cannot_start_with_new_key(self):
        b, m = ready('unknown')
        self.reject_code(m, b.envelope('begin-application'), 'application-uncertain-or-already-applied')

    def test_unknown_application_rejects_second_report(self):
        b, m = ready('unknown')
        self.reject_code(m, b.envelope('report-application'), 'application-outcome-state')

    def test_repeated_unknown_reconciliation_same_identity_revision(self):
        b, m = ready('unknown')
        first = b.apply('reconcile-application', outcome='unknown')['application']
        first_ref = m.resolve(first, 'usage-application')['reconciliation']
        second = b.apply('reconcile-application', outcome='applied')
        second_ref = m.resolve(second['application'], 'usage-application')['reconciliation']
        self.assertEqual(c.slot(first_ref), c.slot(second_ref))
        self.assertEqual(second_ref['revision'], '2')
        self.assertEqual(second['application_outcome'], 'applied')

    def test_reconciliation_alias_same_attempt_rejected(self):
        b, m = ready('unknown'); b.apply('reconcile-application', outcome='unknown')
        e = b.envelope('reconcile-application', outcome='applied')
        payload = b.body(e['request']['reconciliation'])
        alias = b.add('application-reconciliation', 'different-id', payload)
        e['request']['reconciliation'] = alias; e['database'] = b.db(); e = b.sign(e)
        self.reject_code(m, e, 'current-identity-conflict')

    def test_wrong_bp04_issuer_rejected_by_schema(self):
        b, m = ready('pending'); e = b.envelope('report-application'); SCHEMAS.check(e)
        e['request']['issuer'] = 'BP03R1-Usage'; e = b.sign(e)
        with self.assertRaises(v.Rejection) as caught: m.apply(e)
        self.assertEqual(caught.exception.code, 'schema')

    def test_wrong_application_observation_decision(self):
        b, m = ready('pending')
        e = b.envelope('report-application', result_changes={'decision':t.ext('usage-recognition', 'foreign')})
        self.reject_code(m, e, 'application-outcome-binding')

    def test_wrong_application_observation_attempt(self):
        b, m = ready('pending')
        e = b.envelope('report-application', result_changes={'attempt':t.ext('usage-application-attempt', 'foreign')})
        self.reject_code(m, e, 'application-outcome-binding')

    def test_wrong_application_observation_application(self):
        b, m = ready('pending')
        e = b.envelope('report-application', result_changes={'application':t.ext('usage-application', 'foreign')})
        self.reject_code(m, e, 'application-outcome-binding')

    def test_wrong_reconciliation_observation(self):
        b, m = ready('unknown')
        e = b.envelope('reconcile-application', result_changes={'observation':t.ext('application-observation', 'foreign')})
        self.reject_code(m, e, 'reconciliation-observation')

    def test_not_applied_retry_keeps_same_decision(self):
        b, m = ready('pending'); decision = b.decision
        b.apply('report-application', outcome='not-applied')
        b.apply('begin-application'); r = b.apply('report-application')
        self.assertEqual(m.resolve(r['entry'], 'usage-entry')['decision'], decision)
        self.assertEqual(len(m.snapshot()['entries']), 1)

    def test_applied_retry_returns_historical_entry(self):
        b, m = ready('applied'); prior = m.snapshot(); entry = prior['entries'][0]
        r = b.apply('begin-application')
        self.assertTrue(r['historical']); self.assertEqual(r['entry'], entry)
        self.assertEqual(len(m.snapshot()['entries']), 1)
        self.assertEqual(len(m.snapshot()['claims']), 1)
        self.assertEqual(len(m.snapshot()['watermarks']), 1)

    def test_application_stale_expected_head(self):
        b, m = ready('pending')
        self.reject_code(m, b.envelope('begin-application', expected=None), 'application-cas')

    def test_application_stale_watermark(self):
        b, m = ready('applied')
        self.reject_code(m, b.envelope('begin-application', expected_watermark=None), 'application-cas')

    def test_wrong_application_decision_reference(self):
        b, m = ready('allowed')
        self.reject_code(m, b.envelope('begin-application', decision=t.ext('usage-recognition','foreign')), 'owned-reference')

    def test_entry_claim_watermark_bind_exact_application(self):
        b, m = ready('applied'); snap = m.snapshot()
        entry, claim, mark = (snap[k][0] for k in ('entries','claims','watermarks'))
        application = m.resolve(b.application, 'usage-application')
        decision = m.resolve(b.decision, 'usage-recognition')
        self.assertEqual(application['binding_digest'], c.digest(decision['binding']))
        self.assertEqual((application['entry'], application['claim'], application['watermark']), (entry, claim, mark))
        self.assertEqual(m.resolve(entry, 'usage-entry')['decision'], b.decision)
        self.assertEqual(m.resolve(claim, 'usage-application-claim')['entry'], entry)
        self.assertEqual(m.resolve(mark, 'usage-watermark')['entry'], entry)
        self.assertEqual(m.resolve(mark, 'usage-watermark')['claim'], claim)

    def test_pending_application_has_no_entry_references(self):
        b, m = ready('pending')
        application = m.resolve(b.application, 'usage-application')
        self.assertEqual((application['entry'], application['claim'], application['watermark']), (None, None, None))
        self.assertEqual(m.snapshot()['entries'], [])

    def test_entry_claim_watermark_late_failures_are_atomic(self):
        for failing_kind in ('usage-entry', 'usage-application-claim', 'usage-watermark'):
            with self.subTest(failing_kind=failing_kind):
                b, m = ready('pending'); e = b.envelope('report-application'); before = (m.snapshot(), m.history())
                original = c.record
                def fail(kind, *args, **kwargs):
                    if kind == failing_kind: raise v.Rejection('synthetic', 'late-failure')
                    return original(kind, *args, **kwargs)
                with patch.object(c, 'record', side_effect=fail): self.reject(m, e)
                self.assertEqual((m.snapshot(), m.history()), before)
                self.assertEqual(m.snapshot()['entries'], [])
                self.assertEqual(m.snapshot()['claims'], []); self.assertEqual(m.snapshot()['watermarks'], [])

    def test_detached_unknown_recovery_is_one_entry(self):
        b, m = ready('unknown')
        detached = v.Model(b.source, b.bootstrap, m.history(), schemas=SCHEMAS)
        self.assertEqual(detached.snapshot(), m.snapshot())
        e = b.envelope('reconcile-application', outcome='applied')
        self.assertEqual(detached.apply(e), m.apply(e))
        self.assertEqual(detached.snapshot(), m.snapshot())
        self.assertEqual(len(m.snapshot()['entries']), 1)

    def test_time_rollback_fails(self):
        b, m = ready('registered')
        self.reject_code(m, b.envelope('recognize', now=9), 'time-rollback')

    def test_owned_reference_digest_cannot_rebind(self):
        b, m = ready('projected')
        forged = dict(b.projection, digest=c.digest('forged'))
        self.reject_code(m, b.envelope('register', projection=forged), 'reference-rebind')

    def test_conflicting_current_authority_identity(self):
        b = Builder(); b.add('accounting-authority', 'alias', b.body(b.authority))
        self.reject_code(b.m, b.envelope('project'), 'current-identity-conflict')

    def test_detached_recovery_preserves_observed_high_water(self):
        b, m = ready('registered'); newer = b.advance(b.dimension, state='revoked')
        self.unresolved(b)
        detached = v.Model(b.source, b.bootstrap, m.history(), schemas=SCHEMAS)
        self.assertEqual(detached.snapshot(), m.snapshot())
        b.records = [row for row in b.records if row['ref'] != newer]
        b.current = [ref for ref in b.current if c.slot(ref) != c.slot(newer)] + [b.dimension]
        e = b.envelope('recognize')
        _, _, view, _, _ = detached._prepare(e)
        with self.assertRaises(v.Rejection) as caught: view.current(b.dimension, b.now)
        self.assertEqual(caught.exception.code, 'observed-rollback')
        self.assertEqual(detached.apply(e)['outcome'], 'unresolved')
        self.assertEqual(detached.snapshot()['entries'], [])

    def test_application_scope_and_actor_are_exact(self):
        b, m = ready('allowed')
        self.reject_code(m, b.envelope('begin-application', scope=t.scope('two'), actor=t.actor('two')), 'application-lineage')

    def test_schema_closes_extra_secret_field(self):
        b = Builder(); e = b.envelope('project'); SCHEMAS.check(e)
        e['database']['records'][0]['payload']['secret'] = 'forbidden'; e = b.sign(e)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(e)
        self.assertEqual(caught.exception.code, 'schema')

    def test_row_budget_limits_database(self):
        b = Builder(); e = b.envelope('project'); SCHEMAS.check(e)
        e['database']['records'] *= 20; e = b.sign(e)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(e)
        self.assertEqual(caught.exception.code, 'row-limit')

    def test_schema_rejects_terminal_newlines_in_quantity_and_refs(self):
        b, m = ready('registered')
        for field, replacement in (('coefficient', '1\n'), ('revision', '1\n'), ('digest', b.dimension['digest'] + '\n')):
            with self.subTest(field=field):
                e = b.envelope('recognize'); SCHEMAS.check(e)
                if field == 'coefficient': e['request']['quantity']['coefficient'] = replacement
                else: e['request']['dimension'][field] = replacement
                e = b.sign(e)
                with self.assertRaises(v.Rejection) as caught: m.apply(e)
                self.assertEqual(caught.exception.code, 'schema')


def run_cases():
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == {'cases': list(CASES)}, 'fixture-catalog')
    suite = unittest.TestSuite(UsageTests(name) for name in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure')
    return dict(scenarios=len(CASES), passed=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
