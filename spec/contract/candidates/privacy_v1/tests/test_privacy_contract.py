"""Finite CT23 consent, privacy and directed CT22 consumption regressions."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_privacy as v

c = v.c
sys.modules['validate_data_handling'] = v.d
t = v.launcher.load_checked('_ct23_fixture_data', v.ROOT.parent / 'data_handling_v1/tests/test_data_handling_contract.py',
    '2bdbf595eac085c4045809c99bc505071f9942b029ccb0ccfeb6829554301916')
SCHEMAS = v.Schemas()


class Builder:
    def __init__(self, family='conversation', action='read', consent='granted'):
        self.d = t.ready('classified')
        self.source, self.bootstrap = self.d.source, self.d.bootstrap
        self.m = v.Model(self.source, self.bootstrap, self.d.m.history(), schemas=SCHEMAS)
        self.records, self.current, self.sequence = [], [], 0
        self.now = 10
        self.owner_scope, self.owner_actor = self.d.b.scope, self.d.b.actor
        self.actor_scope, self.actor = self.owner_scope, self.owner_actor
        self.authority = t.t.ext('source-authority')
        data = self.d.body(self.d.context)
        self.context = self.add('privacy-context', 'privacy-context', dict(
            issuer='BP01', scope=self.owner_scope, actor=self.owner_actor, valid_from=0, expires_at=100,
            asset=t.t.ext('conversation' if family == 'conversation' else 'memory'), family=family,
            purpose=data['purpose'], action=action, source_cut=data['source_cut'],
            sources=v.ordered(self.d.subjects), representation=data['representation'],
            destination_scope=self.owner_scope, destination=data['destination'], environment=data['environment'],
            operation=self.d.b.op, operation_action='read' if action in ('read', 'retrieve', 'reuse', 'export') else 'write',
            state='active'))
        self.profile = self.add('privacy-profile', 'privacy-profile', dict(
            issuer='protected-privacy-governance', scope=v.tenant(self.owner_scope), actor=self.owner_actor,
            valid_from=0, expires_at=100, context=self.context, state='accepted', actors=[self.actor],
            classes=[t.CLASS_INTERNAL], mappings=[dict(kind='consent', authority=self.authority, projection='consent')]))
        self.source_ref = self.add('consent-source', 'consent-source', self.source_payload(consent))
        self.cut = self.add('consent-cut', 'consent-cut', dict(issuer=self.owner_scope['business_application'],
            scope=self.owner_scope, actor=self.owner_actor, valid_from=0, expires_at=100,
            context=self.context, heads=[self.source_ref]))
        self.verification = self.add('consent-verification', 'consent-verification', dict(
            issuer='protected-consent-verifier', scope=self.owner_scope, actor=self.owner_actor, valid_from=0, expires_at=100,
            context=self.context, cut=self.cut, sources=[self.source_ref],
            verified_issuer=self.owner_scope['business_application'], result='verified'))
        self.snapshot = self.policy = self.basis = self.access = None

    def source_payload(self, status='granted', previous=None):
        p = self.body(self.context)
        return dict(issuer=self.owner_scope['business_application'], scope=self.owner_scope, actor=self.owner_actor,
            valid_from=0, expires_at=100, authority=self.authority, subject=p['asset'], purpose=p['purpose'],
            action=p['action'], source_cut=p['source_cut'], sources=p['sources'], status=status,
            previous=previous, idempotency='consent-source-' + str(1 if previous is None else int(previous['revision']) + 1))

    def add(self, kind, name, payload):
        revision = str(1 + max([int(r['ref']['revision']) for r in self.records
            if c.slot(r['ref']) == (kind, name)] or [0]))
        row = c.record(kind, name, payload, revision)
        self.records.append(row)
        self.current = [x for x in self.current if c.slot(x) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref):
        for row in self.records + self.d.records:
            if row['ref'] == ref: return copy.deepcopy(row['payload'])
        raise KeyError(ref)

    def advance(self, ref, **changes):
        return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes))

    def db(self):
        return copy.deepcopy(dict(records=self.d.records + self.records,
            current=self.d.current + self.current, authorization=self.d.b.db()))

    def sign(self, e):
        e = copy.deepcopy(e)
        e['request']['source_base'] = self.m._base
        e['request']['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(e['request'])
        return e

    def envelope(self, op='project-consent', **fields):
        self.sequence += 1
        q = dict(operation=op, issuer={'project-consent':'BP03R2-ConsentProjection',
            'policy':'BP03R2-Privacy', 'basis':'BP03R2-Privacy', 'access':'BP03R2-Privacy',
            'consume-privacy':'BP04', 'data':'CT23-Adapter'}[op],
            idempotency='ct23-request-' + str(self.sequence), scope=self.actor_scope,
            actor=self.actor, now=self.now, context=self.context)
        if op == 'project-consent':
            q.update(scope=self.owner_scope, actor=self.owner_actor, cut=self.cut,
                verification=self.verification, expected=self.m._consents.get(c.slot(self.context)))
        elif op == 'policy':
            q.update(scope=self.owner_scope, actor=self.owner_actor, profile=self.profile, effect='allow',
                expected=self.m._policies.get(c.slot(self.context)))
        elif op == 'basis':
            q.update(policy=self.policy, kind='consent', projection=self.snapshot,
                expected=self.m._bases.get(self.m._basis_key(dict(context=self.context, actor=self.actor,
                    kind=fields.get('kind', 'consent')))))
        elif op == 'access':
            q.update(policy=self.policy, basis=self.basis,
                classifications=v.ordered([dict(decision=ref,
                    outputs=self.m._data.resolve(ref, 'data-classification-decision')['outputs'])
                    for ref in self.d.classifications.values()]),
                expected=self.m._accesses.get(self.m._access_key(self.body(self.context))))
        elif op == 'consume-privacy': q.update(privacy=self.access)
        else:
            data_op = fields.pop('data_op', 'handle')
            inner = self.d.envelope(data_op)
            q.update(data_request=inner['request'], privacy=self.access)
        q.update(fields)
        e = self.sign(dict(database=self.db(), request=q))
        validator = SCHEMAS.validator.evolve(schema={'$ref': SCHEMAS.validator.schema['$id'] + '#/$defs/envelope'})
        error = next(validator.iter_errors(e), None)
        if error is not None: raise AssertionError('Builder schema: ' + '/'.join(map(str, error.path)) + ': ' + error.message)
        return e

    def apply(self, op='project-consent', **fields):
        e = self.envelope(op, **fields); result = self.m.apply(e)
        if op == 'project-consent': self.snapshot = result['decision']
        elif op == 'policy': self.policy = result['decision']
        elif op == 'basis': self.basis = result['decision']
        elif op == 'access': self.access = result['decision']
        elif op == 'data':
            inner = result['data_result']
            if e['request']['data_request']['operation'] == 'handle': self.d.handling = inner['decision']
            if e['request']['data_request']['operation'] == 'authorize':
                self.d.authorization = inner['authorization']; self.d.b.decision = inner['authorization']
        return result

    def withdraw(self, status='withdrawn'):
        self.source_ref = self.add('consent-source', 'consent-source', self.source_payload(status, self.source_ref))
        self.cut = self.advance(self.cut, heads=[self.source_ref])
        self.verification = self.advance(self.verification, cut=self.cut, sources=[self.source_ref])


def ready(stage='access', **kwargs):
    b = Builder(**kwargs)
    if stage == 'empty': return b
    for op in ('project-consent', 'policy', 'basis', 'access'):
        result = b.apply(op)
        if op == 'project-consent': assert result['outcome'] == 'verified', result
        elif op == 'policy': assert result['outcome'] == 'active', result
        elif op == 'basis': assert result['outcome'] == 'applicable', result
        else: assert result['outcome'] == 'allowed', result
        if stage == op: break
    return b


class PrivacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, b, e, code=None):
        before = b.m.snapshot(); history = b.m.history()
        with self.assertRaises(v.Rejection) as raised: b.m.apply(e)
        if code: self.assertEqual(raised.exception.code, code)
        self.assertEqual(b.m.snapshot(), before)
        self.assertEqual(b.m.history(), history)

    def test_00_consent_access_smoke(self):
        b = ready()
        self.assertEqual(b.m.resolve(b.access, 'conversation-privacy-access')['outcome'], 'allowed')
        self.assertTrue(b.apply('consume-privacy')['fixture_privacy_consumable'])

    def test_all_actions_issue_correct_family(self):
        for family, actions in v.ACTIONS.items():
            for action in actions:
                with self.subTest(family=family, action=action):
                    b = ready(family=family, action=action)
                    kind = 'conversation-privacy-access' if family == 'conversation' else 'memory-privacy-use'
                    self.assertEqual(b.m.resolve(b.access, kind)['outcome'], 'allowed')

    def test_unknown_and_withdrawn_consent_do_not_allow(self):
        for state, outcome in (('unknown', 'unresolved'), ('withdrawn', 'denied')):
            with self.subTest(state=state):
                b = Builder(consent=state)
                self.assertEqual(b.apply('project-consent')['outcome'], 'verified')
                b.apply('policy')
                self.assertEqual(b.apply('basis')['outcome'], outcome)
                self.assertEqual(b.apply('access')['outcome'], outcome)
                self.assertFalse(b.m.resolve(b.access, 'conversation-privacy-access')['outcome'] == 'allowed')

    def test_withdrawal_narrows_future_use_and_creates_obligation(self):
        b = ready(); old = b.access
        b.withdraw()
        projected = b.apply('project-consent')
        self.assertEqual(projected['outcome'], 'verified')
        self.assertTrue(any(r['ref']['kind'] == 'privacy-lifecycle-obligation' for r in projected['records']))
        self.reject(b, b.envelope('consume-privacy', privacy=old), 'consent-snapshot-current')
        self.assertEqual(b.apply('basis')['outcome'], 'denied')
        self.assertEqual(b.apply('access')['outcome'], 'denied')

    def test_consent_cut_ambiguity_and_unverified_are_unresolved(self):
        for change in ('heads', 'verifier'):
            with self.subTest(change=change):
                b = Builder()
                if change == 'heads': b.cut = b.advance(b.cut, heads=[b.source_ref, b.source_ref])
                else: b.verification = b.advance(b.verification, result='unresolved')
                self.assertEqual(b.apply('project-consent')['outcome'], 'unresolved')

    def test_original_source_issuer_and_predecessor_are_bound(self):
        for change in ('issuer', 'previous'):
            with self.subTest(change=change):
                b = Builder()
                b.source_ref = b.advance(b.source_ref, **({change: ['wrong', 'issuer', 'x']}
                    if change == 'issuer' else {change: t.t.ext('consent-source')}))
                b.cut = b.advance(b.cut, heads=[b.source_ref])
                b.verification = b.advance(b.verification, cut=b.cut, sources=[b.source_ref])
                if change == 'issuer': self.reject(b, b.envelope('project-consent'), 'privacy-identity-recycle')
                else: self.assertEqual(b.apply('project-consent')['outcome'], 'unresolved')

    def test_original_source_idempotency_conflict_is_unresolved(self):
        b = ready('project-consent')
        b.source_ref = b.advance(b.source_ref, status='withdrawn')  # Same original key, different bytes.
        b.cut = b.advance(b.cut, heads=[b.source_ref])
        b.verification = b.advance(b.verification, cut=b.cut, sources=[b.source_ref])
        self.assertEqual(b.apply('project-consent')['outcome'], 'unresolved')

    def test_policy_and_basis_negative_successors(self):
        b = ready(); old = b.access
        self.assertEqual(b.apply('policy', effect='deny')['outcome'], 'active')
        self.assertEqual(b.apply('basis')['outcome'], 'denied')
        self.assertEqual(b.apply('access')['outcome'], 'denied')
        self.reject(b, b.envelope('consume-privacy', privacy=old), 'privacy-access-current')

    def test_access_requires_complete_classification_sequence(self):
        b = ready('basis')
        self.assertEqual(b.apply('access', classifications=[])['outcome'], 'unresolved')

    def test_access_output_tamper_is_unresolved(self):
        b = ready('basis')
        entries = b.envelope('access')['request']['classifications']
        entries[0]['outputs'] = [t.CLASS_PRIVATE]
        self.assertEqual(b.apply('access', classifications=entries)['outcome'], 'unresolved')

    def test_cas_and_replay(self):
        b = ready('policy')
        e = b.envelope('basis'); result = b.m.apply(e)
        before = b.m.snapshot(); history = b.m.history()
        self.assertEqual(b.m.apply(e), result)
        self.assertEqual((b.m.snapshot(), b.m.history()), (before, history))
        self.reject(b, b.envelope('basis', expected=None), 'privacy-expected-current')

    def test_recovery_and_payload_conflict(self):
        b = ready('policy'); e = b.envelope('basis'); result = b.m.apply(e)
        recovered = v.Model(b.source, b.bootstrap, b.d.m.history(), b.m.history(), schemas=SCHEMAS)
        self.assertEqual(recovered.apply(e), result)
        altered = copy.deepcopy(e); altered['request']['kind'] = 'other'
        altered['payload_digest'] = c.digest(altered['request'])
        with self.assertRaises(v.Rejection): recovered.apply(altered)

    def test_highwater_omission_cannot_restore_old_cut(self):
        b = ready('project-consent')
        old_records, old_current = copy.deepcopy(b.records), copy.deepcopy(b.current)
        old_source, old_cut, old_verification = b.source_ref, b.cut, b.verification
        b.withdraw(); b.apply('project-consent')
        history = b.m.history()
        b.records, b.current = old_records, old_current
        b.source_ref, b.cut, b.verification = old_source, old_cut, old_verification
        e = b.envelope('project-consent')
        self.assertEqual(b.m.apply(e)['outcome'], 'unresolved')
        recovered = v.Model(b.source, b.bootstrap, b.d.m.history(), history, schemas=SCHEMAS)
        self.assertEqual(recovered.apply(e)['outcome'], 'unresolved')

    def test_schema_unknown_and_digest_tamper_are_atomic(self):
        b = ready('policy')
        e = b.envelope('basis'); e['request']['extra'] = True
        self.reject(b, e, 'schema')
        e = b.envelope('basis'); e['payload_digest'] = c.digest('wrong')
        self.reject(b, e)

    def test_late_publication_failure_is_atomic_and_retryable(self):
        b = ready('policy'); e = b.envelope('basis'); before = b.m.snapshot()
        real = v.bounded
        def fail(value, definition):
            if definition == 'record' and value['ref']['kind'] == 'privacy-publication-intent':
                raise v.Rejection('semantic', 'injected-publication')
            return real(value, definition)
        with patch.object(v, 'bounded', side_effect=fail): self.reject(b, e, 'injected-publication')
        self.assertEqual(b.m.snapshot(), before)
        self.assertEqual(b.m.apply(e)['outcome'], 'applicable')
        for data_op in ('handle', 'consume'):
            with self.subTest(data_op=data_op):
                b = ready()
                if data_op == 'consume':
                    b.apply('data', data_op='handle'); b.apply('data', data_op='authorize')
                e = b.envelope('data', data_op=data_op)
                root, data, auth = b.m.snapshot(), b.m._data.snapshot(), b.m._auth.history()
                with patch.object(v, 'bounded', side_effect=fail): self.reject(b, e, 'injected-publication')
                self.assertEqual((b.m.snapshot(), b.m._data.snapshot(), b.m._auth.history()), (root, data, auth))
                retried = b.m.apply(e)['data_result']
                if data_op == 'consume': self.assertTrue(retried['fixture_action_consumable'])
                else: self.assertEqual(retried['outcome'], 'allowed')

    def test_privacy_decisions_are_not_grants(self):
        b = ready()
        result = b.apply('consume-privacy')
        for field in ('data_access', 'privacy', 'export', 'dispatch', 'lifecycle'):
            self.assertFalse(result[field])

    def test_nonconsent_basis_survives_consent_withdrawal(self):
        b = Builder(consent='withdrawn')
        other = t.t.ext('source-authority', 'independent')
        mappings = v.ordered([dict(kind='consent', authority=b.authority, projection='consent'),
            dict(kind='governed', authority=other, projection='governed')])
        b.profile = b.advance(b.profile, mappings=mappings)
        projection = b.add('basis-projection', 'governed-projection', dict(
            issuer='protected-profile-source', scope=b.owner_scope, actor=b.owner_actor,
            valid_from=0, expires_at=100, context=b.context, kind='governed',
            authority=other, verification='verified', outcome='applicable'))
        b.apply('project-consent'); b.apply('policy')
        self.assertEqual(b.apply('basis')['outcome'], 'denied')
        self.assertEqual(b.apply('basis', kind='governed', projection=projection)['outcome'], 'applicable')
        self.assertEqual(b.apply('access')['outcome'], 'allowed')
        b.withdraw(); b.apply('project-consent')
        self.assertTrue(b.apply('consume-privacy')['fixture_privacy_consumable'])

    def test_same_tenant_cross_principal_requires_explicit_profile_and_access(self):
        b = Builder()
        principal = t.t.identity('principal', 'peer')
        b.d.b.commercial.lineage['nodes'].append(dict(kind='principal', identity=principal,
            parent=t.t.identity('tenant', 'one')))
        b.d.b.commercial.lineage['authenticated_actors'].append(dict(kind='tenant_principal', identity=principal))
        peer_scope = dict(b.owner_scope, principal=principal)
        peer_actor = dict(b.owner_actor, principal=principal)
        b.apply('project-consent'); b.apply('policy')
        b.actor_scope, b.actor = peer_scope, peer_actor
        self.assertEqual(b.apply('basis')['outcome'], 'unresolved')
        self.assertEqual(b.apply('access')['outcome'], 'unresolved')
        b.actor_scope, b.actor = b.owner_scope, b.owner_actor
        b.profile = b.advance(b.profile, actors=v.ordered([b.owner_actor, peer_actor]))
        b.apply('policy')
        b.actor_scope, b.actor = peer_scope, peer_actor
        self.assertEqual(b.apply('basis')['outcome'], 'applicable')
        self.assertEqual(b.apply('access')['outcome'], 'allowed')
        self.assertTrue(b.apply('consume-privacy')['fixture_privacy_consumable'])
        # CT22 remains same-Principal only: a privacy predicate cannot grant its action.
        self.reject(b, b.envelope('data'), 'data-request-binding')

    def test_cross_tenant_is_denied_even_with_actor_mapped(self):
        b = Builder()
        other = t.t.actor('two')
        b.profile = b.advance(b.profile, actors=v.ordered([b.owner_actor, other]))
        b.apply('project-consent'); b.apply('policy')
        b.actor_scope, b.actor = t.t.scope('two'), other
        self.assertEqual(b.apply('basis')['outcome'], 'applicable')
        self.assertEqual(b.apply('access')['outcome'], 'denied')

    def test_negative_access_still_validates_basis_and_classes(self):
        missing = t.t.ext('privacy-basis-decision', 'missing')
        b = ready('policy')
        b.apply('policy', effect='deny')
        result = b.apply('access', basis=missing)
        self.assertEqual((result['outcome'], b.m.resolve(result['decision'],
            'conversation-privacy-access')['reason']), ('unresolved', 'owned-reference'))
        self.assertFalse(result['data_access'])

        b = Builder()
        other = t.t.actor('two')
        b.profile = b.advance(b.profile, actors=v.ordered([b.owner_actor, other]))
        b.apply('project-consent'); b.apply('policy')
        b.actor_scope, b.actor = t.t.scope('two'), other
        result = b.apply('access', basis=missing)
        self.assertEqual((result['outcome'], b.m.resolve(result['decision'],
            'conversation-privacy-access')['reason']), ('unresolved', 'owned-reference'))
        b.apply('basis')
        entries = b.envelope('access')['request']['classifications']
        entries[0]['outputs'] = [t.CLASS_PRIVATE]
        result = b.apply('access', classifications=entries)
        self.assertEqual((result['outcome'], b.m.resolve(result['decision'],
            'conversation-privacy-access')['reason']), ('unresolved', 'privacy-classification-output'))
        self.assertFalse(result['data_access'])
        result = b.apply('access')
        self.assertEqual((result['outcome'], b.m.resolve(result['decision'],
            'conversation-privacy-access')['reason']), ('denied', 'exact-current-inputs-denied'))
        self.assertFalse(result['data_access'])

    def test_second_original_identity_and_omission_never_restore_consent(self):
        b = Builder()
        duplicate = b.source_payload(); duplicate['idempotency'] = 'independent-original'
        ref = b.add('consent-source', 'second-source', duplicate)
        self.assertEqual(b.apply('project-consent')['outcome'], 'unresolved')
        b.records = [r for r in b.records if r['ref'] != ref]
        b.current = [r for r in b.current if r != ref]
        self.assertEqual(b.apply('project-consent')['outcome'], 'unresolved')

    def test_real_ct22_handling_authorization_and_consume(self):
        b = ready()
        handled = b.apply('data', data_op='handle')['data_result']
        self.assertEqual(handled['outcome'], 'allowed')
        authorized = b.apply('data', data_op='authorize')['data_result']
        self.assertIsNotNone(authorized['authorization'])
        consumed = b.apply('data', data_op='consume')['data_result']
        self.assertTrue(consumed['fixture_action_consumable'])

    def test_nested_historical_consumption_cannot_become_new_action(self):
        b = ready(); b.apply('data', data_op='handle'); b.apply('data', data_op='authorize')
        e = b.envelope('data', data_op='consume')
        first = b.m.apply(e)
        self.assertEqual(b.m.apply(e), first)
        new_outer = b.envelope('data', data_op='consume', data_request=e['request']['data_request'])
        self.reject(b, new_outer, 'historical-consumption-not-fresh')
        new_outer = b.envelope('data', data_op='consume')
        new_outer['request']['data_request']['authorization_request']['idempotency'] = \
            e['request']['data_request']['authorization_request']['idempotency']
        self.reject(b, b.sign(new_outer), 'historical-consumption-not-fresh')

    def test_share_revoke_common_head_cas_and_lifecycle_obligation(self):
        b = ready(action='share'); share = b.access
        context = b.body(b.context)
        b.context = b.add('privacy-context', 'revoke-context', dict(context, action='revoke', operation_action='write'))
        b.profile = b.add('privacy-profile', 'revoke-profile', dict(b.body(b.profile), context=b.context))
        source = b.source_payload(); source['idempotency'] = 'revoke-original'
        b.source_ref = b.add('consent-source', 'revoke-source', source)
        b.cut = b.add('consent-cut', 'revoke-cut', dict(b.body(b.cut), context=b.context, heads=[b.source_ref]))
        b.verification = b.add('consent-verification', 'revoke-verification', dict(
            b.body(b.verification), context=b.context, cut=b.cut, sources=[b.source_ref]))
        b.apply('project-consent'); b.apply('policy'); b.apply('basis')
        self.reject(b, b.envelope('access', expected=None), 'privacy-expected-current')
        result = b.apply('access')
        self.assertEqual(result['outcome'], 'allowed')
        self.assertEqual(int(b.access['revision']), int(share['revision']) + 1)
        self.assertTrue(any(r['ref']['kind'] == 'privacy-lifecycle-obligation' for r in result['records']))
        self.reject(b, b.envelope('consume-privacy', privacy=share), 'privacy-access-current')

    def test_context_destination_change_blocks_old_access(self):
        for field, value in (('destination', t.t.ext('destination', 'changed')),
                             ('source_cut', t.t.ext('source-cut', 'changed'))):
            with self.subTest(field=field):
                b = ready(); old_context, old_access = b.context, b.access
                b.context = b.advance(b.context, **{field: value})
                self.reject(b, b.envelope('consume-privacy', context=old_context, privacy=old_access))

    def test_profile_mapping_unknown_and_expiry_narrow_basis(self):
        b = ready('policy')
        b.profile = b.advance(b.profile, mappings=[dict(kind='other', authority=b.authority, projection='consent')])
        self.assertEqual(b.apply('basis')['outcome'], 'unresolved')
        b = ready('policy')
        b.profile = b.advance(b.profile, expires_at=11)
        self.assertEqual(b.apply('policy')['outcome'], 'active')
        b.now = 11
        self.assertEqual(b.apply('basis')['outcome'], 'unresolved')

    def test_history_and_idempotency_resource_limits(self):
        b = ready('policy'); e = b.envelope('basis')
        long_key = copy.deepcopy(e); long_key['request']['idempotency'] = 'x' * 129
        self.reject(b, long_key, 'schema')
        too_many = copy.deepcopy(e)
        too_many['database']['records'] = (too_many['database']['records'] * 8)[:65]
        self.assertEqual(len(too_many['database']['records']), 65)
        self.reject(b, too_many, 'row-limit')
        with self.assertRaises(v.Rejection) as raised:
            v.Model(b.source, b.bootstrap, b.d.m.history(), [e] * 65, schemas=SCHEMAS)
        self.assertEqual(raised.exception.code, 'history-limit')


CASES = {
    'consent-access': 'test_00_consent_access_smoke',
    'all-actions': 'test_all_actions_issue_correct_family',
    'negative-consent': 'test_unknown_and_withdrawn_consent_do_not_allow',
    'withdrawal-obligation': 'test_withdrawal_narrows_future_use_and_creates_obligation',
    'nonconsent-independence': 'test_nonconsent_basis_survives_consent_withdrawal',
    'cross-principal': 'test_same_tenant_cross_principal_requires_explicit_profile_and_access',
    'cross-tenant': 'test_cross_tenant_is_denied_even_with_actor_mapped',
    'negative-access-inputs': 'test_negative_access_still_validates_basis_and_classes',
    'source-identity': 'test_second_original_identity_and_omission_never_restore_consent',
    'classification-coverage': 'test_access_requires_complete_classification_sequence',
    'cas-replay': 'test_cas_and_replay',
    'actual-ct22-ct15': 'test_real_ct22_handling_authorization_and_consume',
    'historical-consume': 'test_nested_historical_consumption_cannot_become_new_action',
    'atomic-publication': 'test_late_publication_failure_is_atomic_and_retryable',
    'share-revoke-race': 'test_share_revoke_common_head_cas_and_lifecycle_obligation',
    'context-drift': 'test_context_destination_change_blocks_old_access',
    'profile-currentness': 'test_profile_mapping_unknown_and_expiry_narrow_basis',
    'resource-bounds': 'test_history_and_idempotency_resource_limits',
}


def run_cases():
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == {'cases': CASES}, 'fixture-index')
    suite = unittest.TestSuite(PrivacyTests(name) for name in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure: ' + str(result.errors + result.failures))
    return dict(scenarios=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
