"""CT32 dispatch knowledge, protected evidence, and actual CT12 consumption."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_dispatch as v


c = v.c
sys.modules['validate_transformation'] = v.t
t = v.launcher.load_checked(
    '_ct32_transformation_fixtures',
    v.ROOT.parent / 'transformation_v1/tests/test_transformation_contract.py',
    '690dd45cc9514efeedd8136a0546b45f8db7fe3fe32b572733d4939c24b0fcf8',
)


def ext(kind, name='fixture'):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


def config(*, operation=None, contract=False, family='capability', payload=None):
    actor = t.a.actor()
    scope = dict(actor, kind='principal')
    result = dict(lineage=t.a.lineage(), scope=scope, actor=actor, family=family,
        operation=operation or ext('capability-invocation', 'operation'),
        capability=ext('port'), profile=ext('profile'),
        provider=ext('provider-binding'), configuration=ext('configuration'),
        purpose='use exact capability', payload=payload or dict(input='hello'), external_idempotency=None)
    if contract:
        value = dict(issuer='protected-provider-contract', operation=result['operation'],
            provider=result['provider'], configuration=result['configuration'],
            payload_digest=c.digest(result['payload']), key='protected-provider-key',
            valid_from=0, expires_at=100)
        result['external_idempotency'] = c.record('external-idempotency-contract', 'contract', value)
    return result


class Builder:
    def __init__(self, cfg=None):
        self.config = copy.deepcopy(cfg if cfg is not None else config())
        self.m = v.Model(self.config)
        self.sequence = 0
        self.guard_revision = {role: 0 for role in v.ROLES}
        self.observation_sequence = 0

    def evidence(self, attempt, source, signal, *, source_identity=None, sequence=None, **changes):
        self.observation_sequence += 1
        number = sequence or str(self.observation_sequence)
        name = source_identity or source + '-one'
        lease = self.m.resolve(attempt, 'attempt')['lease']
        body = dict(issuer=v.SOURCES[source][0], config=self.m.config_digest, attempt=attempt,
            lease=lease, source=source, signal=signal, source_identity=name, sequence=number,
            raw_digest=c.digest(['raw', source, signal, name, number]))
        body.update(changes)
        return c.record('protected-observation', 'evidence-' + str(self.observation_sequence), body)

    def resolution(self, *, disposition='dispatched', outcome='succeeded', safe_action='none', **changes):
        attempt = self.m._attempts[-1]
        body = dict(issuer=v.OWNER, config=self.m.config_digest,
            attempt=attempt, lease=self.m.resolve(attempt, 'attempt')['lease'],
            head=self.m._head, observations=copy.deepcopy(self.m._observations),
            policy=ext('dispatch-reconciliation-policy'), reason='governed complete cut',
            disposition=disposition, outcome=outcome, safe_action=safe_action)
        body.update(changes)
        return c.record('protected-resolution', 'resolution-' + str(self.sequence + 1), body)

    def envelope(self, operation='begin', *, evidence=None, attempt=None, expected=None,
                 idempotency=None, now=10, allowed=None, guard_changes=None):
        self.sequence += 1
        q = dict(operation=operation, idempotency=idempotency or 'ct32-command-' + str(self.sequence),
            now=now, expected=self.m._head if expected is None else expected,
            attempt=attempt if attempt is not None else (self.m._attempts[-1] if operation != 'begin' and self.m._attempts else None),
            evidence=evidence)
        digest = v.command_digest(self.m.config_digest, q)
        guards = []
        for role, issuer in v.ROLES.items():
            self.guard_revision[role] += 1
            body = dict(role=role, issuer=issuer, config=self.m.config_digest, command=digest,
                allowed=True if allowed is None else allowed.get(role, True), valid_from=0, expires_at=100,
                generation=1 if role == 'lease' else None,
                token='fence-one' if role == 'lease' else None)
            body.update((guard_changes or {}).get(role, {}))
            guards.append(c.record('dispatch-guard', v.guard_id(self.m.config_digest, role), body,
                                   str(self.guard_revision[role])))
        return dict(request=q, guards=guards, payload_digest=v.payload_digest(self.m.config_digest, q, guards))

    def apply(self, operation='begin', *, fail_at=None, **fields):
        envelope = self.envelope(operation, **fields)
        return self.m.apply(envelope, fail_at=fail_at)

    def observe(self, source='callback', signal='succeeded', **changes):
        attempt = self.m._attempts[-1]
        return self.apply('observe', evidence=self.evidence(attempt, source, signal, **changes))

    def reconcile(self, **changes):
        return self.apply('reconcile', evidence=self.resolution(**changes))


def transformation_fixture():
    """Use CT12's actual owner revision and provider binding, never a copied ref."""
    owner, model = t.Builder(), v.t.Model(schemas=t.SCHEMAS)
    owner.create(model)
    owner.output()
    binding = next(r['payload'] for r in owner.p.records
                   if r['ref'] == owner.intent['provider'])
    cfg = dict(lineage=t.a.lineage(), scope=t.a.boundary(), actor=t.a.actor(),
        family='capability', operation=owner.revision,
        capability=owner.intent['surface']['port'],
        profile=owner.intent['surface']['profile'],
        provider=owner.intent['provider'], configuration=binding['configurations'][0],
        purpose='use exact capability', payload=copy.deepcopy(owner.intent),
        external_idempotency=None)
    return owner, model, Builder(cfg)


def attach_transport(owner, dispatch):
    projection = dispatch.m.transport()
    owner.records = [r for r in owner.records if r['ref']['kind'] != 'transport'] + projection['records']
    owner.current = [r for r in owner.current if r['kind'] != 'transport'] + projection['current']
    owner.transport = projection['current'][0]


class DispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def raw_state(self, m): return copy.deepcopy(m._view())

    def reject(self, b, envelope, code=None):
        before = self.raw_state(b.m)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.raw_state(b.m), before)

    def test_attempt_starts_unknown_and_grants_nothing(self):
        b = Builder()
        result = b.apply()
        current = b.m.resolve(result['current'], 'bp04-outcome')
        self.assertEqual((current['disposition'], current['outcome']), ('possibly_dispatched', 'unknown'))
        self.assertEqual(len(b.m.history()), 1)
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_callback_success_requires_registered_attempt(self):
        b = Builder()
        b.apply()
        result = b.observe()
        current = b.m.resolve(result['current'], 'bp04-outcome')
        self.assertEqual((current['disposition'], current['outcome']), ('dispatched', 'succeeded'))
        self.assertEqual(current['observations'], b.m._observations)
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_not_sent_allows_fresh_retry_but_unknown_does_not(self):
        b = Builder()
        first = b.apply()['attempt']
        b.observe('transport', 'not_sent')
        next_attempt = b.apply()['attempt']
        self.assertNotEqual(next_attempt, first)
        self.reject(b, b.envelope())

    def test_external_idempotency_allows_guarded_retry(self):
        b = Builder(config(contract=True))
        first = b.apply()['attempt']
        second = b.apply()['attempt']
        self.assertNotEqual(first, second)
        self.assertEqual(b.m.resolve(second, 'attempt')['retry_basis']['kind'], 'bp04-outcome')

    def test_positive_callback_never_allows_retry(self):
        b = Builder(config(contract=True))
        b.apply()
        b.observe()
        self.reject(b, b.envelope(), 'unsafe-retry')

    def test_conflicting_terminal_observations_remain_unknown(self):
        b = Builder()
        b.apply()
        b.observe('callback', 'succeeded')
        current = b.observe('poll', 'failed')['current']
        value = b.m.resolve(current, 'bp04-outcome')
        self.assertEqual(value['outcome'], 'unknown')
        self.assertEqual(value['disposition'], 'possibly_dispatched')

    def test_cancel_and_delivery_signals_do_not_complete(self):
        b = Builder()
        b.apply()
        for source, signal in (('control', 'cancel_requested'), ('delivery', 'delivery_final')):
            current = b.observe(source, signal)['current']
            self.assertEqual(b.m.resolve(current, 'bp04-outcome')['outcome'], 'unknown')
        self.reject(b, b.envelope())

    def test_reconciliation_binds_complete_cut_and_safe_retry(self):
        b = Builder()
        b.apply()
        b.observe('transport', 'response_lost')
        result = b.reconcile(disposition='not_dispatched', outcome='failed', safe_action='retry')
        value = b.m.resolve(result['current'], 'bp04-outcome')
        self.assertEqual((value['disposition'], value['outcome']), ('not_dispatched', 'failed'))
        self.assertEqual(b.m.resolve(value['reconciliation'], 'dispatch-reconciliation')['safe_action'], 'retry')
        self.assertNotEqual(b.apply()['attempt'], result['attempt'])

    def test_wrong_reconciliation_cut_rejected_atomically(self):
        b = Builder()
        b.apply(); b.observe('transport', 'response_lost')
        wrong = b.resolution(observations=[])
        self.reject(b, b.envelope('reconcile', evidence=wrong), 'reconciliation-cut')

    def test_negative_guard_stops_begin_but_observation_is_retained(self):
        b = Builder()
        self.reject(b, b.envelope(allowed={'authorization': False}), 'predicate-denied')
        b.apply()
        attempt = b.m._attempts[-1]
        row = b.evidence(attempt, 'transport', 'accepted')
        result = b.apply('observe', evidence=row, allowed={'authorization': False})
        self.assertEqual(b.m.resolve(result['current'], 'bp04-outcome')['outcome'], 'unknown')

    def test_wrong_operation_provider_and_payload_are_distinct(self):
        for field, value in (('operation', ext('capability-invocation', 'other')),
                             ('provider', ext('provider-binding', 'other')),
                             ('payload', dict(input='different'))):
            with self.subTest(field=field):
                cfg = config(); cfg[field] = value
                b = Builder(cfg); b.apply()
                self.assertEqual(b.m.resolve(b.m._head, 'bp04-outcome')[field if field != 'payload' else 'payload_digest'],
                    value if field != 'payload' else c.digest(value))

    def test_stale_guard_fencing_and_expiry_rejected(self):
        b = Builder(); b.apply()
        old = b.envelope('observe', evidence=b.evidence(b.m._attempts[-1], 'transport', 'accepted'))
        for mode in ('stale', 'fence', 'expired'):
            with self.subTest(mode=mode):
                e = copy.deepcopy(old)
                role = 'lease'
                row = next(x for x in e['guards'] if x['payload']['role'] == role)
                p = dict(row['payload'])
                if mode == 'stale': revision = '1'
                else: revision = row['ref']['revision']
                if mode == 'fence': p['token'] = 'different-token'
                if mode == 'expired': p['expires_at'] = e['request']['now']
                e['guards'][list(v.ROLES).index(role)] = c.record('dispatch-guard', row['ref']['id'], p, revision)
                e['payload_digest'] = v.payload_digest(b.m.config_digest, e['request'], e['guards'])
                self.reject(b, e)

    def test_precommit_and_response_loss_replay(self):
        b = Builder()
        e = b.envelope(); before = self.raw_state(b.m)
        with self.assertRaises(v.SimulatedCrash) as caught: b.m.apply(e, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.raw_state(b.m), before)
        with self.assertRaises(v.SimulatedCrash) as caught: b.m.apply(e, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(b.m.apply(e), b.m._replays[e['request']['idempotency']]['result'])
        self.assertEqual(len(b.m.history()), 1)

    def test_same_identity_different_payload_conflicts(self):
        b = Builder(); e = b.envelope(); b.m.apply(e)
        changed = b.envelope(idempotency=e['request']['idempotency'])
        self.reject(b, changed, 'idempotency-conflict')

    def test_restart_and_typed_state_corruption(self):
        b = Builder(); b.apply(); b.observe()
        recovered = v.Model(b.config, b.m.history())
        self.assertEqual(recovered.snapshot(), b.m.snapshot())
        b.m._attempts = tuple(b.m._attempts)
        with self.assertRaises(v.Rejection) as caught: b.m.knowledge()
        self.assertEqual(caught.exception.code, 'owned-state-integrity')

    def test_recovery_rejects_duplicate_journal_but_live_retry_is_idempotent(self):
        b = Builder()
        event = b.envelope()
        original = copy.deepcopy(event)
        first = b.m.apply(event)
        self.assertEqual(b.m.apply(copy.deepcopy(event)), first)
        self.assertEqual(len(b.m.history()), 1)
        with self.assertRaises(v.Rejection) as caught:
            v.Model(b.config, [event, copy.deepcopy(event)])
        self.assertEqual(caught.exception.code, 'duplicate-history-command')
        self.assertEqual(event, original)
        self.assertEqual(v.Model(b.config, b.m.history()).snapshot(), b.m.snapshot())

    def test_source_identity_reuse_rejected(self):
        b = Builder(); b.apply()
        b.observe('callback', 'succeeded', source_identity='same', sequence='1')
        row = b.evidence(b.m._attempts[-1], 'callback', 'failed', source_identity='same', sequence='1')
        self.reject(b, b.envelope('observe', evidence=row), 'source-rebind')

    def test_platform_family_has_no_transformation_projection(self):
        b = Builder(config(operation=ext('platform-technical-operation'), family='platform'))
        b.apply(); b.observe()
        with self.assertRaises(v.Rejection): b.m.transport()

    def test_expected_head_cas_and_late_observation(self):
        b = Builder()
        first = b.apply()['attempt']
        old_head = b.m._head
        b.observe('transport', 'not_sent')
        second = b.apply()['attempt']
        self.assertNotEqual(first, second)
        self.reject(b, b.envelope('observe', evidence=b.evidence(first, 'callback', 'succeeded'),
                                  attempt=first, expected=old_head), 'expected-current')
        current = b.apply('observe', evidence=b.evidence(first, 'callback', 'succeeded'),
                          attempt=first)['current']
        self.assertEqual(b.m.resolve(current, 'bp04-outcome')['outcome'], 'unknown')

    def test_multiple_attempts_one_unknown_prevents_success(self):
        b = Builder(config(contract=True))
        first = b.apply()['attempt']
        second = b.apply()['attempt']
        b.apply('observe', evidence=b.evidence(second, 'callback', 'succeeded'), attempt=second)
        self.assertEqual(b.m.resolve(b.m._head, 'bp04-outcome')['outcome'], 'unknown')
        b.apply('observe', evidence=b.evidence(first, 'callback', 'succeeded'), attempt=first)
        self.assertEqual(b.m.resolve(b.m._head, 'bp04-outcome')['outcome'], 'succeeded')

    def test_evidence_must_bind_exact_attempt_lease_and_owner(self):
        b = Builder(); b.apply()
        correct = b.evidence(b.m._attempts[-1], 'callback', 'succeeded')
        for change in (dict(attempt=ext('attempt', 'other')), dict(lease={'generation': 9, 'token': 'wrong'}),
                       dict(config=c.digest('other')), dict(issuer='model'), dict(signal='completed')):
            with self.subTest(change=change):
                body = dict(correct['payload'], **change)
                row = c.record('protected-observation', 'changed-' + c.digest(change), body)
                self.reject(b, b.envelope('observe', evidence=row))
        self.assertEqual(b.m.resolve(b.observe()['current'], 'bp04-outcome')['outcome'], 'succeeded')

    def test_evidence_digest_corruption_is_atomic(self):
        b = Builder(); b.apply()
        row = b.evidence(b.m._attempts[-1], 'callback', 'succeeded')
        row['payload']['raw_digest'] = c.digest('substituted')
        self.reject(b, b.envelope('observe', evidence=row), 'evidence-digest')

    def test_guard_order_command_binding_and_issuer(self):
        b = Builder()
        for mutation in ('order', 'command', 'issuer', 'kind'):
            with self.subTest(mutation=mutation):
                e = b.envelope()
                if mutation == 'order': e['guards'].reverse()
                else:
                    row = e['guards'][0]
                    body = copy.deepcopy(row['payload'])
                    if mutation == 'command': body['command'] = c.digest('unrelated-command')
                    if mutation == 'issuer': body['issuer'] = 'Provider'
                    e['guards'][0] = c.record('dispatch-guard' if mutation != 'kind' else 'unrelated',
                                               row['ref']['id'], body, row['ref']['revision'])
                e['payload_digest'] = v.payload_digest(b.m.config_digest, e['request'], e['guards'])
                self.reject(b, e)

    def test_reconciliation_needs_observed_authority_and_valid_pair(self):
        b = Builder(); b.apply()
        self.reject(b, b.envelope('reconcile', evidence=b.resolution()), 'reconciliation-cut')
        b.observe('transport', 'response_lost')
        for pair in (dict(disposition='not_dispatched', outcome='succeeded'),
                     dict(disposition='possibly_dispatched', outcome='failed')):
            with self.subTest(pair=pair):
                self.reject(b, b.envelope('reconcile', evidence=b.resolution(**pair)), 'reconciliation-pair')
        self.assertEqual(b.m.resolve(b.reconcile()['current'], 'bp04-outcome')['outcome'], 'succeeded')

    def test_reconciliation_does_not_override_known_result(self):
        b = Builder(); b.apply(); b.observe()
        self.reject(b, b.envelope('reconcile', evidence=b.resolution()), 'reconciliation-not-unknown')

    def test_observe_response_loss_recovers_single_event(self):
        b = Builder(); b.apply()
        e = b.envelope('observe', evidence=b.evidence(b.m._attempts[-1], 'callback', 'succeeded'))
        with self.assertRaises(v.SimulatedCrash) as caught: b.m.apply(e, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        history = b.m.history()
        self.assertEqual(b.m.apply(e), b.m._replays[e['request']['idempotency']]['result'])
        self.assertEqual(history, b.m.history())
        self.assertEqual(v.Model(b.config, history).knowledge(), b.m.knowledge())

    def test_history_omission_and_index_corruption_rejected(self):
        b = Builder(); b.apply(); b.observe()
        history = b.m.history()
        with self.assertRaises(v.Rejection): v.Model(b.config, history[1:])
        for attribute, bad in (('_head', ext('bp04-outcome', 'forged')),
                               ('_sources', {}), ('_guards', {}), ('_replays', {})):
            with self.subTest(attribute=attribute):
                m = v.Model(b.config, history)
                setattr(m, attribute, bad)
                with self.assertRaises(v.Rejection) as caught: m.knowledge()
                self.assertEqual(caught.exception.code, 'owned-state-integrity')

    def test_schema_and_payload_commitment_reject_atomically(self):
        b = Builder()
        for change in ('digest', 'issuer', 'newline'):
            with self.subTest(change=change):
                e = b.envelope()
                if change == 'digest': e['payload_digest'] = c.digest('wrong')
                if change == 'issuer': e['guards'][0]['payload']['issuer'] = 'forged'
                if change == 'newline': e['request']['idempotency'] += '\n'
                self.reject(b, e)

    def test_actual_ct12_completion_and_consume_with_exact_transport(self):
        owner, model, b = transformation_fixture()
        b.apply(); b.observe('callback', 'succeeded')
        attach_transport(owner, b)
        decide = owner.envelope('decide')
        self.assertTrue(b.m.verify_transport(decide)['transport_source_conformant'])
        result = b.m.transformation(model, decide)
        owner.decision = result['decision']
        self.assertEqual(model.resolve(owner.decision, 'completion')['outcome'], 'completed')
        self.assertTrue(b.m.transformation(model, owner.envelope('consume'))['completion_prerequisites_conformant'])
        self.assertFalse(any(result[k] for k in v.t.NO_GRANTS))
        b.observe('poll', 'failed')
        attach_transport(owner, b)
        before = model.snapshot()
        with self.assertRaises(v.Rejection): b.m.transformation(model, owner.envelope('consume'))
        self.assertEqual(model.snapshot(), before)

    def test_ct12_unknown_cannot_complete_then_successor_can(self):
        owner, model, b = transformation_fixture()
        b.apply(); b.observe('transport', 'response_lost')
        attach_transport(owner, b)
        self.assertEqual(b.m.resolve(b.m._head, 'bp04-outcome')['outcome'], 'unknown')
        with self.assertRaises(v.Rejection) as caught:
            b.m.transformation(model, owner.envelope('decide'))
        self.assertEqual(caught.exception.code, 'transport-unresolved')
        unresolved = b.m.transformation(model, owner.envelope('decide', outcome='unresolved'))
        owner.decision = unresolved['decision']
        with self.assertRaises(v.Rejection) as caught:
            b.m.transformation(model, owner.envelope('consume'))
        self.assertEqual(caught.exception.code, 'not-completed')
        b.observe('callback', 'succeeded')
        attach_transport(owner, b)
        completed = b.m.transformation(model, owner.envelope('decide'))
        owner.decision = completed['decision']
        self.assertEqual(model.resolve(owner.decision, 'completion')['previous'], unresolved['decision'])
        self.assertTrue(b.m.transformation(model, owner.envelope('consume'))['completion_prerequisites_conformant'])

    def test_ct12_forged_decision_or_omitted_transport_history_refused(self):
        owner, model, b = transformation_fixture()
        b.apply(); b.observe('transport', 'response_lost'); b.observe('callback', 'succeeded')
        attach_transport(owner, b)
        baseline = model.snapshot()
        for change in ('source_decision', 'missing_old_row', 'wrong_current'):
            with self.subTest(change=change):
                e = owner.envelope('decide')
                if change == 'source_decision':
                    row = next(r for r in e['facts']['records'] if r['ref']['kind'] == 'transport')
                    p = copy.deepcopy(row['payload']); p['source_decision'] = ext('bp04-outcome', 'forged')
                    e['facts']['records'][e['facts']['records'].index(row)] = c.record('transport', row['ref']['id'], p, row['ref']['revision'])
                elif change == 'missing_old_row':
                    e['facts']['records'] = [r for r in e['facts']['records'] if r['ref']['kind'] != 'transport' or r['ref']['revision'] != '1']
                else:
                    e['facts']['current'] = [r for r in e['facts']['current'] if r['kind'] != 'transport']
                with self.assertRaises(v.Rejection): b.m.transformation(model, e)
                self.assertEqual(model.snapshot(), baseline)
        result = b.m.transformation(model, owner.envelope('decide'))
        self.assertEqual(model.resolve(result['decision'], 'completion')['outcome'], 'completed')

    def test_ct12_current_negative_guard_or_bp03_deny_prevents_completion(self):
        owner, model, b = transformation_fixture()
        b.apply(); b.observe('callback', 'succeeded')
        attach_transport(owner, b)
        baseline = model.snapshot()
        with self.assertRaises(v.Rejection) as caught:
            b.m.transformation(model, owner.envelope('decide', overrides={'authorization': 'refuse'}))
        self.assertEqual(caught.exception.code, 'predicate-not-permit')
        self.assertEqual(model.snapshot(), baseline)
        b.apply('observe', evidence=b.evidence(b.m._attempts[-1], 'delivery', 'delivery_final'),
                allowed={'authorization': False})
        attach_transport(owner, b)
        with self.assertRaises(v.Rejection) as caught:
            b.m.transformation(model, owner.envelope('decide'))
        self.assertEqual(caught.exception.code, 'known-revoked-input')
        self.assertEqual(model.snapshot(), baseline)

    def test_ct12_wrong_owner_intent_and_surface_cannot_be_adopted(self):
        owner, model, b = transformation_fixture()
        b.apply(); b.observe('callback', 'succeeded'); attach_transport(owner, b)
        e = owner.envelope('decide')
        for field, value, code in (
            ('payload', dict(forged='intent'), 'transformation-binding'),
            ('capability', ext('port', 'other'), 'transformation-surface'),
            ('profile', ext('profile', 'other'), 'transformation-surface'),
            ('configuration', ext('configuration', 'other'), 'transformation-configuration')):
            with self.subTest(field=field):
                cfg = copy.deepcopy(b.config); cfg[field] = value
                divergent = Builder(cfg)
                divergent.apply(); divergent.observe('callback', 'succeeded')
                attach_transport(owner, divergent)
                before = model.snapshot()
                with self.assertRaises(v.Rejection) as caught:
                    divergent.m.transformation(model, owner.envelope('decide'))
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(model.snapshot(), before)

    def test_bounded_attempts_and_observations_are_atomic(self):
        b = Builder(config(contract=True))
        for _ in range(4): b.apply()
        self.reject(b, b.envelope(), 'attempt-limit')
        observed = Builder(); observed.apply()
        for number in range(8):
            observed.observe('delivery', 'delivery_final', source_identity='delivery-' + str(number))
        row = observed.evidence(observed.m._attempts[-1], 'delivery', 'delivery_final',
                                source_identity='delivery-ninth')
        self.reject(observed, observed.envelope('observe', evidence=row), 'observation-limit')

    def test_external_idempotency_contract_must_bind_exact_operation_provider_and_payload(self):
        original = config(contract=True)
        row = original['external_idempotency']
        for mutation in (dict(operation=ext('capability-invocation', 'other')),
                         dict(provider=ext('provider-binding', 'other')),
                         dict(configuration=ext('configuration', 'other')),
                         dict(payload_digest=c.digest('other')),
                         dict(expires_at=0)):
            with self.subTest(mutation=mutation):
                altered = copy.deepcopy(original)
                value = dict(row['payload'], **mutation)
                altered['external_idempotency'] = c.record('external-idempotency-contract', 'contract', value)
                with self.assertRaises(v.Rejection): v.Model(altered)

    def test_external_contract_must_cover_first_attempt(self):
        cfg = config(contract=True)
        row = cfg['external_idempotency']
        value = dict(row['payload'], valid_from=20)
        cfg['external_idempotency'] = c.record('external-idempotency-contract', 'contract', value)
        b = Builder(cfg)
        self.reject(b, b.envelope(now=10), 'idempotency-expired')
        b.m.apply(b.envelope(now=20))
        self.assertEqual(len(b.m._attempts), 1)

    def test_generation_and_token_fencing_survive_recovery(self):
        b = Builder(); b.apply()
        attempt = b.m._attempts[-1]
        e = b.envelope('observe', evidence=b.evidence(attempt, 'transport', 'accepted'),
                       guard_changes={'lease': {'generation': 2, 'token': 'fence-two'}})
        b.m.apply(e)
        recovered = v.Model(b.config, b.m.history())
        self.assertEqual(recovered._fence, (2, 'fence-two'))
        stale = b.envelope('observe', evidence=b.evidence(attempt, 'delivery', 'delivery_final'))
        self.reject(b, stale, 'fencing')

    def test_new_protected_observation_reopens_prior_reconciliation(self):
        b = Builder(); b.apply()
        b.observe('callback', 'succeeded')
        b.observe('poll', 'failed')
        self.assertEqual(b.m.resolve(b.m._head, 'bp04-outcome')['outcome'], 'unknown')
        b.reconcile(disposition='dispatched', outcome='succeeded')
        self.assertEqual(b.m.resolve(b.m._head, 'bp04-outcome')['outcome'], 'succeeded')
        b.observe('delivery', 'delivery_final')
        self.assertEqual(b.m.resolve(b.m._head, 'bp04-outcome')['outcome'], 'unknown')

    def test_reconciliation_policy_kind_and_ref_rebinding(self):
        b = Builder(); b.apply(); b.observe('transport', 'response_lost')
        bad = b.resolution(policy=ext('unrelated-policy'))
        self.reject(b, b.envelope('reconcile', evidence=bad), 'reconciliation-policy')
        b.reconcile(disposition='possibly_dispatched', outcome='unknown')
        policy = ext('dispatch-reconciliation-policy')
        rebound = dict(policy, digest=c.digest('different-policy-content'))
        row = b.resolution(policy=rebound)
        self.reject(b, b.envelope('reconcile', evidence=row), 'reference-rebind')

    def test_config_nested_reference_rebind_is_rejected(self):
        cfg = config()
        original = ext('protected-content', 'same-slot')
        cfg['payload'] = {'first': original, 'second': dict(original, digest=c.digest('other'))}
        with self.assertRaises(v.Rejection) as caught: v.Model(cfg)
        self.assertEqual(caught.exception.code, 'reference-rebind')


def run_cases():
    names = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    expected = sorted(name for name in dir(DispatchTests) if name.startswith('test_'))
    assert len(names) == len(set(names)) and sorted(names) == expected
    cases = DispatchTests()
    for name in names: getattr(cases, name)()
    return dict(scenarios=len(names), fixture_conformant=True, **v.NO_GRANTS)
