"""Synthetic protected sources only. No secret bytes or live resolver calls."""
import copy
import socket
import sys
import unittest
from unittest.mock import patch
import validate_credential as v

c = v.c
sys.modules['validate_approval'] = v.p
t = v.launcher.load_checked('_ct17_fixture_inputs', v.ROOT.parent / 'approval_v1/tests/test_approval_contract.py', 'aefe86102c850803748758019554a8caac5402aa5de9b84ad8ec07d16b1cc172')
SCHEMAS = v.Schemas()


class Builder:
    def __init__(self, approval_required=True, credential_required=True):
        self.up = t.Builder(count=1)
        self.b = self.up.b
        self.b.op = self.b.advance(self.b.op, credential_required=credential_required, approval_required=approval_required)
        self.up.operations = [self.b.op]
        self.source, self.bootstrap = self.up.source, self.up.bootstrap
        self.m = v.Model(self.source, self.bootstrap, schemas=SCHEMAS)
        self.records, self.current, self.sequence = [], [], 0
        self.grant = self.decision = self.watermark = self.reservation = self.attempt = self.observation = None
        ext = t.t.ext
        self.provider = dict(definition=ext('provider-definition'), service=ext('external-provider-service'), binding=ext('provider-binding'))
        self.credential = self.add('credential', 'credential-one', dict(issuer='BP03-Credential', scope=self.b.scope,
            source=ext('protected-credential-source'), name='synthetic-credential', previous=None, integrity=ext('protected-integrity-metadata'),
            purpose='admitted-purpose', resources=[ext('resource')], actions=['read'], capabilities=t.t.caps(), bindings=[self.provider['binding']],
            protocols=['fixture-protocol'], directions=['outbound'], valid_from=0, expires_at=80))
        self.protected_ref = self.add('credential-ref', 'ref-one', dict(issuer='protected-store', scope=self.b.scope, credential=self.credential,
            resolver=ext('protected-resolver'), handle=ext('protected-secret-handle'), valid_from=0, expires_at=80))
        self.state = self.add('credential-state', 'state-one', dict(issuer='BP03-Credential', credential=self.credential,
            state='active', previous=None, valid_from=0, expires_at=80))
        self.context = self.add('credential-context', 'context-one', dict(issuer='BP02', subject=self.b.op, scope=self.b.scope, actor=self.b.actor,
            capability=t.t.caps()[0], provider=self.provider, purpose='admitted-purpose', resource=ext('resource'), action='read', protocol='fixture-protocol',
            direction='outbound', state='active', valid_from=0, expires_at=80))
        self.intent = self.add('credential-intent', 'intent-one', dict(issuer='BP02', subject=self.b.op, scope=self.b.scope, actor=self.b.actor,
            context=self.context, credential=self.credential, protected_ref=self.protected_ref, revocation=self.state,
            resolution_purpose='admitted-purpose', valid_from=0, expires_at=80))

    def add(self, kind, name, payload):
        revision = 1 + max([int(r['ref']['revision']) for r in self.records if v.c.slot(r['ref']) == (kind, name)] or [0])
        row = c.record(kind, name, payload, str(revision)); self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref): return copy.deepcopy(next(r['payload'] for r in self.records if r['ref'] == ref))
    def advance(self, ref, **changes): return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes))
    def db(self): return copy.deepcopy(dict(records=self.records, current=self.current, approval=self.up.db()))
    def sign(self, e):
        e = copy.deepcopy(e); e['request']['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(e['request']); return e

    def envelope(self, operation, **fields):
        self.sequence += 1
        upstream = fields.pop('upstream_operation', None)
        upstream_fields = fields.pop('upstream_fields', {})
        policy_changes = fields.pop('policy_changes', {})
        outcome = fields.pop('outcome', 'released')
        result_changes = fields.pop('result_changes', {})
        q = dict(operation=operation, issuer='BP03-Credential', idempotency='credential-event-'+str(self.sequence),
            scope=self.b.scope, actor=self.b.actor, now=self.b.now, source_base=self.m._base)
        if operation == 'approval':
            self.up.m = self.m._approval
            if upstream == 'authorize':
                auth_changes = dict(credential=self.intent, policy_changes={'approval_mode':'required', 'credential_mode':'required'})
                auth_changes.update(upstream_fields.pop('auth_changes', {})); upstream_fields['auth_changes'] = auth_changes
            q['approval'] = self.up.envelope(upstream, idempotency=q['idempotency'], **upstream_fields)['request']
        elif operation == 'decide':
            q.update(subject=self.b.op, intent=self.intent, authorization=self.b.decision, max_uses=1, valid_from=10, expires_at=60, expected=self.decision)
        elif operation == 'reserve':
            q.update(grant=self.grant, subject=self.b.op, resolution_purpose='admitted-purpose', expected_use=self.watermark)
        elif operation == 'revoke': q.update(grant=self.grant, expected=self.grant)
        else: q.update(reservation=self.reservation, expected_use=self.watermark)
        q.update(fields)
        if operation in ('decide', 'revoke'):
            kind = 'credential-policy' if operation == 'decide' else 'credential-rule'
            key = c.digest(v.semantic(q)); body = dict(issuer='BP03-Credential', request_digest=key, effect='allow', reason='protected fixture rule', valid_from=0, expires_at=80)
            if operation == 'revoke': body.update(scope=q['scope'], actor=q['actor'])
            body.update(policy_changes); q['policy' if operation == 'decide' else 'rule'] = self.add(kind, key, body)
        if operation == 'resolve':
            body = dict(issuer='protected-resolver', resolver=t.t.ext('protected-resolver'), attempt=self.attempt,
                reservation=q['reservation'], outcome=outcome, reason='synthetic governed release result', valid_from=0, expires_at=100)
            body.update(result_changes); q['result'] = self.add('resolver-result', c.digest(self.attempt), body)
        elif operation == 'reconcile':
            body = dict(issuer='BP04', attempt=self.attempt, reservation=q['reservation'], observation=self.observation,
                outcome=outcome, reason='synthetic accepted reconciliation input', valid_from=0, expires_at=100)
            body.update(result_changes); q['reconciliation'] = self.add('credential-reconciliation', c.digest(self.attempt), body)
        return self.sign(dict(database=self.db(), request=q))

    def apply(self, operation, **fields):
        e = self.envelope(operation, **fields); result = self.m.apply(e)
        for field in ('grant', 'decision', 'watermark', 'reservation', 'attempt'):
            if field in result: setattr(self, field, result[field])
        if operation == 'resolve': self.observation = e['request']['result']
        if operation == 'approval':
            r = result['approval']; nested = e['request']['approval']['operation']
            for field in ('request', 'grant', 'watermark', 'reservation'):
                if field in r: setattr(self.up, field, r[field])
            if nested == 'decide': self.up.decision = r['decision']
            if nested == 'authorize': self.b.decision = r['authorization']['decision']
        self.up.m = self.m._approval
        return result

    def authorize(self):
        for op in ('request-approval', 'decide', 'reserve', 'authorize'): self.apply('approval', upstream_operation=op)

    def direct_authorization(self, credential=True, credential_mode='required'):
        """Build a real CT15 request without an Approval reservation or proof."""
        e = self.envelope('approval', upstream_operation='authorize')
        q = e['request']; nested = q['approval']
        fields = dict(idempotency=q['idempotency'], scope=q['scope'], actor=q['actor'], now=q['now'],
                      policy_changes={'approval_mode':'not-required', 'credential_mode':credential_mode})
        if credential: fields['credential'] = self.intent
        nested['authorization'] = self.b.envelope('authorize', **fields)['request']
        nested['expected_use'] = None
        e['database'] = self.db()
        nested['input_cut'] = v.p.input_cut(e['database']['approval'], self.up.m._base)
        return self.sign(e)


def ready(stage='reserved'):
    b = Builder(); b.authorize()
    if stage == 'authorized': return b, b.m
    b.apply('decide')
    if stage == 'granted': return b, b.m
    b.apply('reserve')
    if stage == 'pending': b.apply('begin-release')
    return b, b.m


CASES = {'authorized-grant-material-use': 'test_positive_material_release',
         'unknown-release-blocks-retry': 'test_unknown_then_reconcile',
         'proven-pre-release-failure': 'test_explicit_release_after_failure',
         'consumed-never-restored': 'test_consumed_never_released',
         'authorization-before-credential-grant': 'test_authorization_does_not_issue_grant',
         'nested-consume-needs-owned-proof': 'test_direct_nested_consume_requires_proof',
         'decision-three-outcomes': 'test_policy_denied',
         'grant-does-not-expand-operation': 'test_grant_validity_expansion',
         'rotation-revocation-currentness': 'test_rotated_credential_blocks_grant',
         'last-use-competition': 'test_competing_last_use',
         'idempotent-use-replay': 'test_release_replay_no_second_effect',
         'bp04-unknown-reconciliation': 'test_reconcile_not_released_then_explicit_release',
         'resolver-binding': 'test_wrong_resolver_binding',
         'atomic-publication': 'test_publication_failure_is_atomic',
         'release-publication-rollback': 'test_release_publication_failure_preserves_all_journals',
         'detached-recovery': 'test_detached_recovery',
         'credential-without-approval': 'test_credential_without_approval',
         'policy-requires-credential': 'test_policy_only_credential_requirement',
         'negative-successor-fences-grant': 'test_negative_successor_fences_prior_grant',
         'recovery-preserves-high-water': 'test_detached_recovery_preserves_observed_high_water'}


class CredentialTests(unittest.TestCase):
    def reject(self, m, e):
        before, history = m.snapshot(), m.history()
        with self.assertRaises(v.Rejection): m.apply(e)
        self.assertEqual(m.snapshot(), before); self.assertEqual(m.history(), history)

    def unresolved(self, b, **fields):
        r = b.apply('decide', **fields)
        self.assertEqual(r['outcome'], 'unresolved')
        self.assertNotIn('grant', r)
        self.assertFalse(r['material_released'])
        return r

    def boundary_reject(self, op_changes=None, context_changes=None, intent_changes=None):
        """Exercise exact F03.4 boundary after all references are current and coherent."""
        b = Builder()
        op = dict(b.b.body(b.b.op), **(op_changes or {}))
        b.context = b.advance(b.context, **(context_changes or {}))
        b.intent = b.advance(b.intent, context=b.context, **(intent_changes or {}))
        _, _, view, _, adb, _ = b.m._prepare(b.envelope('approval', upstream_operation='request-approval'))
        with self.assertRaises(v.Rejection) as caught:
            view.intent(b.intent, b.b.op, op, b.b.scope, b.b.actor, b.b.now, adb.lineage)
        self.assertEqual(caught.exception.code, 'credential-boundary-expansion')

    def test_positive_material_release(self):
        b, m = ready(); initial = b.reservation
        self.assertEqual(m.resolve(initial, ('credential-reservation',))['status'], 'reserved')
        self.assertEqual(m._approval._reservation(b.up.reservation)[1]['status'], 'consumed')
        b.apply('begin-release'); r = b.apply('resolve')
        self.assertEqual(r['use_outcome'], 'consumed')
        for key in v.NO_GRANTS: self.assertFalse(r[key])
        self.assertEqual(v.Model(b.source, b.bootstrap, m.history(), schemas=SCHEMAS).snapshot(), m.snapshot())

    def test_unknown_then_reconcile(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        self.reject(m, b.envelope('release')); self.reject(m, b.envelope('begin-release'))
        r = b.apply('reconcile', outcome='released'); self.assertEqual(r['use_outcome'], 'consumed')

    def test_explicit_release_after_failure(self):
        b, m = ready('pending'); b.apply('resolve', outcome='failed-before-release')
        r = b.apply('release'); self.assertEqual(r['use_outcome'], 'released')
        b.apply('reserve'); b.apply('begin-release'); self.assertEqual(b.apply('resolve')['use_outcome'], 'consumed')

    def test_consumed_never_released(self):
        b, m = ready('pending'); b.apply('resolve')
        self.reject(m, b.envelope('release')); self.reject(m, b.envelope('reserve'))

    def test_authorization_does_not_issue_grant(self):
        b, m = ready('authorized')
        self.assertIsNotNone(b.b.decision)
        self.assertEqual(m.snapshot()['grants'], [])
        self.assertEqual(m.snapshot()['uses'], [])
        self.assertEqual(m._approval._reservation(b.up.reservation)[1]['status'], 'consumed')

    def test_direct_nested_consume_requires_proof(self):
        b, m = ready('granted')
        b.up.m = m._approval
        e = b.up.envelope('consume', auth_changes={'decision': b.b.decision})
        before = m.snapshot()
        _, _, view, _, _, _ = m._prepare(b.envelope('reserve'))
        m._approval._credential_view = view
        try:
            with self.assertRaises(v.Rejection) as caught: m._approval.apply(e)
        finally:
            del m._approval._credential_view
        self.assertEqual(caught.exception.code, 'credential-grant-and-reservation-required')
        self.assertEqual(m.snapshot(), before)

    def test_grant_issue_does_not_consume_approval(self):
        b, m = ready('authorized'); before = m._approval.snapshot(); b.apply('decide')
        self.assertEqual(m._approval.snapshot(), before)

    def test_begin_release_keeps_prior_approval_consumed(self):
        b, m = ready(); b.apply('begin-release')
        self.assertEqual(m._approval._reservation(b.up.reservation)[1]['status'], 'consumed')
        self.assertEqual(m.resolve(b.reservation, ('credential-reservation',))['status'], 'pending')

    def test_approval_failure_does_not_start_attempt(self):
        b, m = ready()
        with patch.object(v._Approval, 'apply', side_effect=v.Rejection('synthetic', 'approval-failure')):
            self.reject(m, b.envelope('begin-release'))
        self.assertEqual(m.resolve(b.reservation, ('credential-reservation',))['status'], 'reserved')

    def test_credential_failure_does_not_restore_prior_approval_use(self):
        b, m = ready(); b.advance(b.state, state='revoked', previous=b.state)
        self.reject(m, b.envelope('begin-release'))
        self.assertEqual(m._approval._reservation(b.up.reservation)[1]['status'], 'consumed')

    def test_policy_denied(self):
        b, m = ready('authorized'); r = b.apply('decide', policy_changes={'effect':'deny'})
        self.assertEqual(r['outcome'], 'denied'); self.assertNotIn('grant', r)
        self.assertEqual(m.snapshot()['grants'], [])

    def test_policy_unknown(self):
        b, m = ready('authorized'); self.unresolved(b, policy_changes={'effect':'unknown'})

    def test_missing_policy_is_unresolved(self):
        b, m = ready('authorized'); e = b.envelope('decide'); e['database']['current'].remove(e['request']['policy']); e = b.sign(e)
        self.assertEqual(m.apply(e)['outcome'], 'unresolved')

    def test_required_intent_absent_at_authorization(self):
        b = Builder(approval_required=False, credential_required=False)
        e = b.direct_authorization(credential=False)
        SCHEMAS.check(e)
        r = b.m.apply(e)
        self.assertEqual(r['approval']['authorization']['outcome'], 'unresolved')
        self.assertEqual(b.m.snapshot()['grants'], [])

    def test_credential_without_approval(self):
        b = Builder(approval_required=False)
        e = b.direct_authorization()
        SCHEMAS.check(e)
        r = b.m.apply(e)
        self.assertEqual(r['approval']['authorization']['outcome'], 'authorized')
        self.assertNotIn('reservation', r['approval'])
        b.b.decision = r['approval']['authorization']['decision']
        b.apply('decide'); b.apply('reserve'); b.apply('begin-release')
        self.assertEqual(b.apply('resolve')['use_outcome'], 'consumed')

    def test_policy_only_credential_requirement(self):
        b = Builder(approval_required=False, credential_required=False)
        e = b.direct_authorization()
        SCHEMAS.check(e)
        r = b.m.apply(e)
        self.assertEqual(r['approval']['authorization']['outcome'], 'authorized')
        b.b.decision = r['approval']['authorization']['decision']
        self.assertEqual(b.apply('decide')['outcome'], 'granted')

    def test_unknown_requirement_denies_authorization(self):
        b = Builder()
        for op in ('request-approval','decide','reserve'): b.apply('approval', upstream_operation=op)
        r = b.apply('approval', upstream_operation='authorize', upstream_fields={'auth_changes': {'policy_changes': {'approval_mode':'required','credential_mode':'unknown'}}})
        self.assertEqual(r['approval']['authorization']['outcome'], 'unresolved')
        self.assertFalse(r['material_released'])

    def test_grant_validity_expansion(self):
        b, m = ready('authorized'); self.unresolved(b, expires_at=81)

    def test_grant_use_limit_expansion(self):
        b, m = ready('authorized'); self.unresolved(b, max_uses=2)

    def test_grant_not_valid_yet(self):
        b, m = ready('authorized'); self.unresolved(b, valid_from=11)

    def test_grant_expired(self):
        b, m = ready('authorized'); self.unresolved(b, expires_at=10)

    def test_wrong_credential_purpose(self):
        self.boundary_reject(op_changes={'purpose':'different'}, context_changes={'purpose':'different'},
                             intent_changes={'resolution_purpose':'different'})

    def test_wrong_resource(self):
        other = t.t.ext('resource', 'other')
        self.boundary_reject(op_changes={'target':other}, context_changes={'resource':other})

    def test_wrong_action(self):
        self.boundary_reject(op_changes={'action':'write'}, context_changes={'action':'write'})

    def test_wrong_capability(self):
        other = t.t.caps('other')[0]
        self.boundary_reject(op_changes={'capability':other}, context_changes={'capability':other})

    def test_wrong_provider_binding(self):
        self.boundary_reject(context_changes={'provider':dict(definition=t.t.ext('provider-definition'),
            service=t.t.ext('external-provider-service'), binding=t.t.ext('provider-binding', 'other'))})

    def test_wrong_protocol(self):
        self.boundary_reject(context_changes={'protocol':'other-protocol'})

    def test_wrong_direction(self):
        self.boundary_reject(context_changes={'direction':'inbound'})

    def test_rotated_credential_blocks_grant(self):
        b, m = ready('authorized'); b.advance(b.credential, previous=b.credential)
        self.unresolved(b)

    def test_revoked_credential_blocks_grant(self):
        b, m = ready('authorized'); b.advance(b.state, state='revoked', previous=b.state)
        self.unresolved(b)

    def test_unknown_revocation_blocks_grant(self):
        b, m = ready('authorized'); b.advance(b.state, state='unknown', previous=b.state)
        self.unresolved(b)

    def test_unavailable_context_blocks_grant(self):
        b, m = ready('authorized'); b.advance(b.context, state='unavailable')
        self.unresolved(b)

    def test_omitted_newer_revision_blocks_grant(self):
        b, m = ready('authorized'); b.advance(b.state, state='revoked', previous=b.state)
        self.unresolved(b)
        b.records = [r for r in b.records if r['ref']['kind'] != 'credential-state' or r['ref'] == b.state]
        b.current = [r for r in b.current if v.c.slot(r) != v.c.slot(b.state)] + [b.state]
        self.unresolved(b)

    def test_conflicting_current_identity_blocks_grant(self):
        b, m = ready('authorized')
        b.add('credential-ref', 'conflicting-ref', b.body(b.protected_ref))
        self.unresolved(b)

    def test_competing_last_use(self):
        b, m = ready('granted'); old = b.watermark
        b.apply('reserve')
        self.reject(m, b.envelope('reserve', expected_use=old))
        self.reject(m, b.envelope('reserve'))

    def test_negative_successor_fences_prior_grant(self):
        b, m = ready('granted'); old = b.grant
        r = b.apply('decide', policy_changes={'effect':'deny'})
        self.assertEqual(r['outcome'], 'denied')
        self.reject(m, b.envelope('reserve', grant=old))

    def test_issued_operation_cannot_renew_after_negative_successor(self):
        b, m = ready('granted')
        b.apply('decide', policy_changes={'effect':'deny'})
        self.reject(m, b.envelope('decide'))

    def test_stale_reservation_cas(self):
        b, m = ready(); old = b.watermark
        b.apply('begin-release')
        self.reject(m, b.envelope('resolve', expected_use=old))

    def test_release_replay_no_second_effect(self):
        b, m = ready('pending'); e = b.envelope('resolve'); r = m.apply(e); before = m.snapshot(); count = len(m.history())
        self.assertEqual(m.apply(e), r); self.assertEqual(m.snapshot(), before); self.assertEqual(len(m.history()), count)

    def test_idempotency_payload_conflict(self):
        b, m = ready('pending'); e = b.envelope('resolve'); m.apply(e)
        other = copy.deepcopy(e); other['request']['now'] += 1; other = b.sign(other)
        self.reject(m, other)

    def test_pending_not_releasable(self):
        b, m = ready('pending'); self.reject(m, b.envelope('release'))

    def test_unknown_reconcile_stays_unknown(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        r = b.apply('reconcile', outcome='unknown'); self.assertEqual(r['use_outcome'], 'unknown')
        self.reject(m, b.envelope('begin-release')); self.reject(m, b.envelope('release'))

    def test_unknown_rejects_second_resolver_report(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        e = b.envelope('resolve', outcome='released'); SCHEMAS.check(e)
        self.reject(m, e)

    def test_reconcile_not_released_then_explicit_release(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        r = b.apply('reconcile', outcome='not-released'); self.assertEqual(r['use_outcome'], 'failed')
        self.assertEqual(b.apply('release')['use_outcome'], 'released')

    def test_wrong_reconciliation_source(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        self.reject(m, b.envelope('reconcile', result_changes={'issuer':'BP03-Credential'}))

    def test_wrong_reconciliation_observation(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        self.reject(m, b.envelope('reconcile', result_changes={'observation':t.t.ext('resolver-result')}))

    def test_wrong_resolver_binding(self):
        b, m = ready('pending'); e = b.envelope('resolve', result_changes={'resolver':t.t.ext('protected-resolver', 'other')})
        SCHEMAS.check(e)
        with self.assertRaises(v.Rejection) as caught: m.apply(e)
        self.assertEqual(caught.exception.code, 'resolver-outcome-binding')

    def test_wrong_resolver_source(self):
        b, m = ready('pending'); self.reject(m, b.envelope('resolve', result_changes={'issuer':'BP02'}))

    def test_revoke_blocks_new_release(self):
        b, m = ready(); old = b.grant; b.apply('revoke')
        self.reject(m, b.envelope('begin-release', reservation=b.reservation))
        self.assertEqual(m.resolve(old, ('credential-grant',))['status'], 'active')

    def test_reconcile_after_revoke_records_history_only(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown'); b.apply('revoke')
        r = b.apply('reconcile', outcome='released'); self.assertEqual(r['use_outcome'], 'consumed')
        self.reject(m, b.envelope('begin-release'))

    def test_reconcile_after_expiry_records_history_only(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        r = b.apply('reconcile', outcome='released', now=81); self.assertEqual(r['use_outcome'], 'consumed')
        self.reject(m, b.envelope('begin-release', now=81))

    def test_publication_failure_is_atomic(self):
        b, m = ready(); e = b.envelope('begin-release'); before = m.snapshot()
        original = v.c.record
        def fail(kind, *args, **kwargs):
            if kind == 'credential-publication-intent': raise v.Rejection('synthetic', 'publication-failure')
            return original(kind, *args, **kwargs)
        with patch.object(v.c, 'record', side_effect=fail): self.reject(m, e)
        self.assertEqual(m.snapshot(), before)

    def test_release_publication_failure_preserves_all_journals(self):
        b, m = ready('pending'); e = b.envelope('resolve', outcome='released')
        before = (m.snapshot(), m.history(), m._approval.history(), m._approval._auth.history())
        original = v.c.record
        def fail(kind, *args, **kwargs):
            if kind == 'credential-publication-intent': raise v.Rejection('synthetic', 'publication-failure')
            return original(kind, *args, **kwargs)
        with patch.object(v.c, 'record', side_effect=fail): self.reject(m, e)
        self.assertEqual((m.snapshot(), m.history(), m._approval.history(), m._approval._auth.history()), before)
        self.assertEqual(m.resolve(b.reservation, ('credential-reservation',))['status'], 'pending')
        self.assertEqual(m._approval._reservation(b.up.reservation)[1]['status'], 'consumed')

    def test_detached_recovery(self):
        b, m = ready('pending'); b.apply('resolve', outcome='unknown')
        detached = v.Model(b.source, b.bootstrap, m.history(), schemas=SCHEMAS)
        self.assertEqual(detached.snapshot(), m.snapshot())
        e = b.envelope('reconcile', outcome='released')
        self.assertEqual(detached.apply(e), m.apply(e))
        self.assertEqual(detached.snapshot(), m.snapshot())

    def test_detached_recovery_preserves_observed_high_water(self):
        b, m = ready('authorized')
        newer = b.advance(b.state, state='revoked', previous=b.state)
        self.unresolved(b)
        detached = v.Model(b.source, b.bootstrap, m.history(), schemas=SCHEMAS)
        self.assertEqual(detached.snapshot(), m.snapshot())
        b.records = [r for r in b.records if r['ref'] != newer]
        b.current = [r for r in b.current if c.slot(r) != c.slot(newer)] + [b.state]
        _, _, view, _, _, _ = detached._prepare(b.envelope('decide'))
        with self.assertRaises(v.Rejection) as caught: view.current(b.state, b.b.now)
        self.assertEqual(caught.exception.code, 'observed-rollback')

    def test_schema_rejects_secret_fields(self):
        b, m = ready('authorized'); e = b.envelope('decide'); SCHEMAS.check(e)
        e['database']['records'][0]['payload']['secret'] = 'long-lived-plaintext'; e = b.sign(e)
        self.reject(b.m, e)

    def test_schema_rejects_callback_and_export(self):
        b, m = ready('authorized'); e = b.envelope('decide'); SCHEMAS.check(e)
        e['request']['resolver_callback'] = 'call-me'; e = b.sign(e)
        self.reject(b.m, e)

    def test_row_budget_rejects_oversized_database(self):
        b, m = ready('authorized'); e = b.envelope('decide'); SCHEMAS.check(e)
        e['database']['records'] = e['database']['records'] * 20; e = b.sign(e)
        with self.assertRaises(v.Rejection) as caught: m.apply(e)
        self.assertEqual(caught.exception.code, 'row-limit')

    def test_no_network_for_release(self):
        b, m = ready('pending')
        with patch.object(socket.socket, 'connect', side_effect=AssertionError('network attempted')):
            self.assertEqual(b.apply('resolve')['use_outcome'], 'consumed')


def run_cases():
    fixture = v.common.read_json(v.ROOT / 'fixtures/cases.json')
    v.need(fixture == {'cases': list(CASES)}, 'fixture-catalog')
    suite = unittest.TestSuite(CredentialTests(name) for name in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    if not result.wasSuccessful():
        raise AssertionError(str(result.errors + result.failures))
    return dict(scenarios=result.testsRun, passed=True)
