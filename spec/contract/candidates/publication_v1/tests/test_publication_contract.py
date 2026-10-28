"""CT30 finite source, publication, Inbox and consuming-owner transactions."""
import copy
import hashlib
import unittest

import validate_publication as v


c = v.c
SCHEMAS = v.Schemas()


def identity(kind, name):
    return ['ct02.fixture.' + kind, 'fixture.owner', name]


def lineage():
    kinds = ('business_application', 'client_application', 'tenant', 'principal')
    names = ('business-one', 'client-one', 'tenant-one', 'principal-one')
    nodes = []
    previous = None
    for kind, name in zip(kinds, names):
        node = dict(kind=kind, identity=identity(kind, name))
        if previous is not None: node['parent'] = previous
        nodes.append(node)
        previous = node['identity']
    all_kinds = (*kinds, 'client_application_service_principal', 'veronica_service_actor')
    return dict(namespace_owners={k: ['fixture.owner'] for k in all_kinds}, nodes=nodes,
                governed_services=[], authenticated_actors=[dict(kind='tenant_principal',
                    identity=identity('principal', 'principal-one'))], retired=[])


def scope():
    return dict(kind='principal', business_application=identity('business_application', 'business-one'),
                client_application=identity('client_application', 'client-one'),
                tenant=identity('tenant', 'tenant-one'), principal=identity('principal', 'principal-one'))


def actor():
    return dict(scope(), kind='tenant_principal')


def ext(kind, name='fixture'):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


def canonical_hex(value):
    return v.common.canonical_json(value).hex()


def observation_fields(**changes):
    def edit(row):
        payload = copy.deepcopy(row['payload'])
        payload.update(copy.deepcopy(changes))
        return c.record(row['ref']['kind'], row['ref']['id'], payload, row['ref']['revision'])
    return edit


def config():
    streams = [dict(id='source', owner='SourceOwner'),
               dict(id='consumer', owner='ConsumerOwner'),
               dict(id='tertiary', owner='TertiaryOwner')]
    routes = [dict(id='route-one', source='source', destination='consumer',
                   purpose='deliver source fact', external_idempotency=None),
              dict(id='route-two', source='consumer', destination='tertiary',
                   purpose='forward accepted fact', external_idempotency=None),
              dict(id='route-three', source='source', destination='tertiary',
                   purpose='independent stream',
                   external_idempotency=ext('external-idempotency-contract', 'route-three'))]
    return dict(lineage=lineage(), scope=scope(), actor=actor(),
                streams=v.ordered(streams), routes=v.ordered(routes))


class Builder:
    def __init__(self, cfg=None):
        self.config = copy.deepcopy(cfg or config())
        self.m = v.Model(self.config, schemas=SCHEMAS)
        self.sequence = 0

    def observation(self, q, kind, entry, **extra):
        out = self.m.resolve(entry, 'outbox')
        payload = dict(issuer='protected-delivery' if kind == 'protected-delivery' else 'protected-transport',
                       entry=entry, source=out['source'], destination=out['destination'],
                       purpose=out['purpose'], payload_digest=out['payload_digest'],
                       byte_length=out['byte_length'], start=q['now'] - 1, end=q['now'], **extra)
        return c.record(kind, 'observation-' + q['idempotency'], payload)

    def stream_for(self, operation, q):
        if operation == 'commit': return q['stream']
        if operation in ('ack', 'consume'):
            attempt = self.m.resolve(q['attempt'], 'publication-attempt' if operation == 'ack' else 'inbox-attempt')
            entry = attempt['entry']
        else: entry = q['entry']
        out = self.m.resolve(entry, 'outbox')
        return out['source'] if operation in ('publish', 'ack') else out['destination']

    def envelope(self, operation='commit', guard_edits=None, observation_edit=None, **fields):
        self.sequence += 1
        q = dict(operation=operation, idempotency='request-' + str(self.sequence),
                 now=100 + self.sequence, config=self.m.config_digest,
                 scope=self.config['scope'], actor=self.config['actor'])
        if operation == 'commit':
            q.update(stream='source', expected=self.m.head('source'), value='source-state-' + str(self.sequence),
                     route='route-one', content_hex=canonical_hex(dict(message=self.sequence)))
        elif operation == 'publish':
            q.update(entry=fields.pop('entry'))
        elif operation == 'ack':
            q.update(attempt=fields.pop('attempt'))
        elif operation == 'receive':
            q.update(entry=fields.pop('entry'))
        elif operation == 'consume':
            q.update(attempt=fields.pop('attempt'), expected=None,
                     value='consumer-state-' + str(self.sequence), forward=None)
        else:
            raise ValueError(operation)
        q.update(copy.deepcopy(fields))
        stream = self.stream_for(operation, q)
        if operation == 'consume' and 'expected' not in fields: q['expected'] = self.m.head(stream)
        if operation == 'commit' and 'stream' in fields and 'expected' not in fields:
            q['expected'] = self.m.head(fields['stream'])
        q.setdefault('issuer', v.PUBLICATION if operation in ('publish', 'ack') else
                     v.INBOX if operation == 'receive' else self.m._streams[stream]['owner'])
        if operation in ('publish', 'receive'):
            kind = 'protected-transport' if operation == 'publish' else 'protected-delivery'
            extra = (dict(disposition='dispatched', generation=1, token='lease-' + stream + '-1')
                     if operation == 'publish' else dict(consumer=self.m._streams[stream]['owner']))
            q['observation'] = self.observation(q, kind, q['entry'], **extra)
        elif operation == 'ack':
            attempt = self.m.resolve(q['attempt'], 'publication-attempt')
            q['observation'] = self.observation(q, 'protected-ack', attempt['entry'],
                                                attempt=q['attempt'], result='succeeded')
        if observation_edit is not None: q['observation'] = observation_edit(copy.deepcopy(q['observation']))
        intent = c.digest(q)
        guards = []
        for role, (issuer, outcome) in v.ROLE_MAP.items():
            payload = dict(role=role, issuer=issuer, intent=intent,
                           scope=self.config['scope'], actor=self.config['actor'],
                           state='active', outcome=outcome, valid_from=0, expires_at=1000,
                           generation=1 if role == 'lease' else None,
                           token='lease-' + stream + '-1' if role == 'lease' else None)
            if guard_edits and role in guard_edits: payload.update(copy.deepcopy(guard_edits[role]))
            guards.append(c.record('guard', v.guard_id(self.m.config_digest, stream, role), payload,
                                   str(self.sequence)))
        database = dict(records=guards, current=v.ordered([row['ref'] for row in guards]))
        return dict(request=q, database=database, payload_digest=intent)

    def apply(self, operation='commit', **fields):
        return self.m.apply(self.envelope(operation, **fields))

    def source(self, **fields):
        return self.apply('commit', **fields)['outbox']

    def receive(self, entry, **fields):
        return self.apply('receive', entry=entry, **fields)['attempt']


class PublicationTests(unittest.TestCase):
    def state(self, b):
        m = b.m
        return copy.deepcopy((m.records(), m.history(), m._heads, m._replays, m._finals,
            m._sequences, m._watermarks, m._bindings, m._observed, m._fences, m._bytes))

    def reject(self, b, envelope, code=None):
        before, supplied = self.state(b), copy.deepcopy(envelope)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.state(b), before)
        self.assertEqual(envelope, supplied)

    def test_source_successor_and_outbox_are_atomic_and_unpublished(self):
        b = Builder()
        out = b.apply()
        state = b.m.resolve(out['state'], 'owner-state')
        box = b.m.resolve(out['outbox'], 'outbox')
        self.assertEqual(state['stream'], 'source')
        self.assertEqual(box['source_fact'], out['state'])
        self.assertEqual(box['source_transaction'], state['transaction'])
        self.assertEqual(state['idempotency'], box['idempotency'])
        self.assertEqual(state['config'], b.m.config_digest)
        self.assertEqual(state['authorization'], box['authorization'])
        self.assertEqual(state['handling'], box['handling'])
        self.assertEqual(state['resource']['kind'], 'guard')
        self.assertEqual(box['byte_length'], len(bytes.fromhex(box['content_hex'])))
        self.assertEqual(box['payload_digest'], 'sha256:' + hashlib.sha256(bytes.fromhex(box['content_hex'])).hexdigest())
        self.assertNotIn('published', box)
        self.assertEqual(b.m.knowledge(out['outbox']), 'unknown')
        self.assertTrue(all(out[key] is False for key in v.NO_GRANTS))

    def test_publication_attempt_receipt_and_inbox_are_separate(self):
        b = Builder()
        entry = b.source()
        publication = b.apply('publish', entry=entry)
        self.assertEqual(b.m.resolve(publication['attempt'], 'publication-attempt')['entry'], entry)
        self.assertEqual(b.m.knowledge(entry), 'unknown')
        ack = b.apply('ack', attempt=publication['attempt'])
        self.assertEqual(ack['knowledge'], 'succeeded')
        inbox = b.receive(entry)
        self.assertEqual(b.m.resolve(inbox, 'inbox-attempt')['entry'], entry)
        self.assertIsNone(b.m.watermark('route-one'))
        self.assertIsNone(b.m.head('consumer'))

    def test_consumer_commit_receipt_successor_watermark_and_forward_together(self):
        b = Builder()
        entry = b.source()
        attempt = b.receive(entry)
        result = b.apply('consume', attempt=attempt,
                         forward=dict(route='route-two', content_hex=canonical_hex(dict(forward=1))))
        receipt = b.m.resolve(result['receipt'], 'inbox-receipt')
        self.assertEqual(receipt['successor'], result['state'])
        self.assertEqual(receipt['watermark'], result['watermark'])
        self.assertEqual(receipt['outbox'], result['outbox'])
        self.assertEqual(b.m.head('consumer'), result['state'])
        self.assertEqual(b.m.watermark('route-one'), result['watermark'])
        self.assertEqual(b.m.resolve(result['outbox'], 'outbox')['source_fact'], result['state'])
        self.assertTrue(all(result[key] is False for key in v.NO_GRANTS))

    def test_same_idempotency_replays_exact_fact_and_changed_payload_conflicts(self):
        b = Builder()
        e = b.envelope()
        first = b.m.apply(e)
        before = self.state(b)
        self.assertEqual(b.m.apply(e), first)
        self.assertEqual(self.state(b), before)
        changed = copy.deepcopy(e)
        changed['request']['value'] = 'different source fact'
        changed['payload_digest'] = c.digest(changed['request'])
        self.reject(b, changed, 'idempotency-conflict')

    def test_initial_and_successor_source_cas(self):
        b = Builder()
        self.reject(b, b.envelope(expected=ext('owner-state', 'fiction')), 'state-cas')
        first = b.apply()
        self.assertEqual(b.m.resolve(first['state'], 'owner-state')['previous'], None)
        self.reject(b, b.envelope(expected=None), 'state-cas')
        second = b.apply()
        self.assertEqual(b.m.resolve(second['state'], 'owner-state')['previous'], first['state'])
        self.assertEqual(second['state']['revision'], '2')

    def test_source_transaction_before_commit_crash_leaves_nothing(self):
        b = Builder()
        e = b.envelope()
        before = self.state(b)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(e, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.state(b), before)
        self.assertIsNone(b.m.head('source'))
        self.assertEqual(b.m.records(), [])
        self.assertEqual(b.m.apply(e)['outbox']['kind'], 'outbox')

    def test_source_commit_response_loss_resolves_without_second_commit(self):
        b = Builder()
        e = b.envelope()
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(e, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        before = self.state(b)
        receipt = b.m.apply(e)
        self.assertEqual(self.state(b), before)
        self.assertEqual(receipt['state'], b.m.head('source'))
        self.assertEqual(len([r for r in b.m.records() if r['ref']['kind'] == 'outbox']), 1)

    def test_publish_response_loss_stays_unknown_and_blocks_blind_retry(self):
        b = Builder()
        entry = b.source()
        e = b.envelope('publish', entry=entry)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(e, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(b.m.knowledge(entry), 'unknown')
        before = self.state(b)
        self.assertEqual(b.m.apply(e)['attempt']['kind'], 'publication-attempt')
        self.assertEqual(self.state(b), before)
        self.reject(b, b.envelope('publish', entry=entry), 'unsafe-publication-retry')

    def test_not_dispatched_retry_is_safe_without_external_contract(self):
        b = Builder()
        entry = b.source()
        no_dispatch = observation_fields(disposition='not_dispatched')
        first = b.apply('publish', entry=entry, observation_edit=no_dispatch)
        self.assertEqual(b.m.resolve(first['attempt'], 'publication-attempt')['observation']['payload']['disposition'],
                         'not_dispatched')
        second = b.apply('publish', entry=entry)
        self.assertNotEqual(second['attempt'], first['attempt'])

    def test_external_idempotency_contract_allows_exact_entry_retry(self):
        b = Builder()
        entry = b.source(route='route-three')
        first = b.apply('publish', entry=entry)
        second = b.apply('publish', entry=entry)
        self.assertNotEqual(first['attempt'], second['attempt'])
        out = b.m.resolve(entry, 'outbox')
        self.assertEqual(out['route'], 'route-three')
        self.assertEqual(b.m.resolve(second['attempt'], 'publication-attempt')['external_idempotency'],
                         b.m._routes['route-three']['external_idempotency'])

    def test_contradictory_ack_and_exact_observation_bindings_reject(self):
        b = Builder()
        entry = b.source()
        attempt = b.apply('publish', entry=entry,
                          observation_edit=observation_fields(disposition='not_dispatched'))['attempt']
        self.reject(b, b.envelope('ack', attempt=attempt), 'contradictory-ack')
        for field, replacement in (('source', 'other'), ('destination', 'other'),
                                   ('purpose', 'other'), ('payload_digest', c.digest('other')),
                                   ('byte_length', 999)):
            with self.subTest(field=field):
                self.reject(b, b.envelope('publish', entry=entry,
                    observation_edit=observation_fields(**{field: replacement})),
                    'observation-binding')

    def test_ack_attempt_and_interval_binding(self):
        b = Builder()
        entry = b.source()
        attempt = b.apply('publish', entry=entry)['attempt']
        self.reject(b, b.envelope('ack', attempt=attempt,
                    observation_edit=observation_fields(attempt=ext('publication-attempt','other'))),
                    'observation-binding')
        self.reject(b, b.envelope('ack', attempt=attempt,
                    observation_edit=observation_fields(start=0, end=0)), 'ack-before-attempt')

    def test_known_receipt_and_unknown_ack_resolution(self):
        b = Builder()
        entry = b.source()
        attempt = b.apply('publish', entry=entry)['attempt']
        self.assertEqual(b.apply('ack', attempt=attempt,
            observation_edit=observation_fields(result='unknown'))['knowledge'], 'unknown')
        self.assertEqual(b.apply('ack', attempt=attempt)['knowledge'], 'succeeded')

    def test_one_known_and_one_unresolved_publication_attempt_stays_unknown(self):
        b = Builder()
        entry = b.source(route='route-three')
        first = b.apply('publish', entry=entry)['attempt']
        self.assertEqual(b.apply('ack', attempt=first)['knowledge'], 'succeeded')
        b.apply('publish', entry=entry)
        self.assertEqual(b.m.knowledge(entry), 'unknown')

    def test_conflicting_known_receipts_remain_unknown(self):
        b = Builder()
        entry = b.source(route='route-three')
        first = b.apply('publish', entry=entry)['attempt']
        self.assertEqual(b.apply('ack', attempt=first)['knowledge'], 'succeeded')
        second = b.apply('publish', entry=entry)['attempt']
        self.assertEqual(b.apply('ack', attempt=second,
            observation_edit=observation_fields(result='failed'))['knowledge'], 'unknown')
        other = Builder()
        entry = other.source()
        attempt = other.apply('publish', entry=entry)['attempt']
        other.apply('ack', attempt=attempt)
        self.assertEqual(other.apply('ack', attempt=attempt,
            observation_edit=observation_fields(result='failed'))['knowledge'], 'unknown')

    def test_inbox_attempt_crash_before_consumer_commit_can_retry(self):
        b = Builder()
        entry = b.source()
        attempt = b.receive(entry)
        e = b.envelope('consume', attempt=attempt)
        before = self.state(b)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(e, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.state(b), before)
        self.assertIsNone(b.m.head('consumer'))
        self.assertIsNone(b.m.watermark('route-one'))
        self.assertEqual(b.m.apply(e)['receipt']['kind'], 'inbox-receipt')

    def test_consumer_commit_response_loss_uses_final_receipt(self):
        b = Builder()
        entry = b.source()
        attempt = b.receive(entry)
        e = b.envelope('consume', attempt=attempt)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(e, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        before = self.state(b)
        original = b.m.apply(e)
        self.assertEqual(self.state(b), before)
        self.assertEqual(original['state'], b.m.head('consumer'))
        self.assertEqual(len([r for r in b.m.records() if r['ref']['kind'] == 'inbox-receipt']), 1)

    def test_second_inbox_attempt_same_plan_returns_historical_final(self):
        b = Builder()
        entry = b.source()
        first = b.receive(entry)
        e = b.envelope('consume', attempt=first, value='same-plan')
        committed = b.m.apply(e)
        second = b.receive(entry)
        before = (b.m.records(), b.m.head('consumer'), b.m.watermark('route-one'))
        historical = b.m.apply(b.envelope('consume', attempt=second, expected=e['request']['expected'],
                                          value='same-plan'))
        self.assertTrue(historical['historical'])
        self.assertEqual(historical['receipt'], committed['receipt'])
        self.assertEqual((b.m.records(), b.m.head('consumer'), b.m.watermark('route-one')), before)

    def test_changed_semantic_plan_conflicts_after_final_receipt(self):
        b = Builder()
        entry = b.source()
        first = b.receive(entry)
        e = b.envelope('consume', attempt=first, value='original')
        b.m.apply(e)
        second = b.receive(entry)
        self.reject(b, b.envelope('consume', attempt=second, expected=e['request']['expected'],
                    value='different'), 'message-effect-conflict')

    def test_scoped_gap_then_contiguous_delivery(self):
        b = Builder()
        first, second = b.source(), b.source()
        self.assertEqual(b.m.resolve(second, 'outbox')['sequence'], 2)
        late = b.receive(second)
        self.reject(b, b.envelope('consume', attempt=late), 'stream-gap-or-stale')
        early = b.receive(first)
        b.apply('consume', attempt=early)
        result = b.apply('consume', attempt=late)
        self.assertEqual(b.m.resolve(result['watermark'], 'source-watermark')['sequence'], 2)

    def test_independent_routes_have_independent_watermarks(self):
        b = Builder()
        first = b.source(route='route-one')
        other = b.source(route='route-three')
        attempt = b.receive(other)
        b.apply('consume', attempt=attempt)
        self.assertIsNone(b.m.watermark('route-one'))
        self.assertEqual(b.m.resolve(b.m.watermark('route-three'), 'source-watermark')['sequence'], 1)
        self.assertEqual(b.m.resolve(first, 'outbox')['sequence'], 1)

    def test_consumer_state_cas_is_distinct_from_route_watermark(self):
        b = Builder()
        entry = b.source()
        attempt = b.receive(entry)
        self.reject(b, b.envelope('consume', attempt=attempt,
                    expected=ext('owner-state', 'fiction')), 'state-cas')
        self.assertIsNone(b.m.watermark('route-one'))
        b.apply('consume', attempt=attempt)

    def test_wrong_forward_route_rolls_back_final_application(self):
        b = Builder()
        entry = b.source()
        attempt = b.receive(entry)
        self.reject(b, b.envelope('consume', attempt=attempt,
                    forward=dict(route='route-three', content_hex=canonical_hex(dict(bad=True)))),
                    'forward-route')
        self.assertIsNone(b.m.watermark('route-one'))
        self.assertIsNone(b.m.head('consumer'))

    def test_consumer_forward_transaction_before_commit_failure_rolls_back_all(self):
        b = Builder()
        entry = b.source()
        attempt = b.receive(entry)
        e = b.envelope('consume', attempt=attempt,
                       forward=dict(route='route-two', content_hex=canonical_hex(dict(next=1))))
        before = self.state(b)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(e, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.state(b), before)
        self.assertFalse(any(r['ref']['kind'] in ('inbox-receipt', 'source-watermark')
                             for r in b.m.records()))
        self.assertIsNotNone(b.m.apply(e)['outbox'])

    def test_writer_boundaries_reject_wrong_issuer(self):
        b = Builder()
        self.reject(b, b.envelope(issuer=v.PUBLICATION), 'writer-authority')
        entry = b.source()
        self.reject(b, b.envelope('publish', entry=entry, issuer='SourceOwner'), 'writer-authority')
        self.reject(b, b.envelope('receive', entry=entry, issuer='ConsumerOwner'), 'writer-authority')
        attempt = b.receive(entry)
        self.reject(b, b.envelope('consume', attempt=attempt, issuer=v.INBOX), 'writer-authority')

    def test_request_config_scope_and_actor_are_bound_before_guards(self):
        b = Builder()
        self.reject(b, b.envelope(config=c.digest('another-config')), 'request-binding')
        wrong_scope = copy.deepcopy(b.config['scope'])
        wrong_scope['principal'] = identity('principal', 'unknown')
        self.reject(b, b.envelope(scope=wrong_scope), 'request-binding')
        wrong_actor = copy.deepcopy(b.config['actor'])
        wrong_actor['principal'] = identity('principal', 'unknown')
        self.reject(b, b.envelope(actor=wrong_actor), 'request-binding')

    def test_config_enforces_same_principal_profile_and_owner_separation(self):
        cfg = config()
        cfg['scope'] = {k: x for k, x in cfg['scope'].items() if k != 'principal'}
        cfg['scope']['kind'] = 'tenant'
        with self.assertRaises(v.Rejection) as caught: v.Model(cfg, schemas=SCHEMAS)
        self.assertEqual(caught.exception.code, 'same-principal-profile')
        cfg = config()
        cfg['streams'][0]['owner'] = v.PUBLICATION
        with self.assertRaises(v.Rejection) as caught: v.Model(cfg, schemas=SCHEMAS)
        self.assertEqual(caught.exception.code, 'owner-role')

    def test_config_route_bindings_and_canonical_unique_sets(self):
        cfg = config()
        cfg['routes'][0]['source'] = 'missing'
        cfg['routes'] = v.ordered(cfg['routes'])
        with self.assertRaises(v.Rejection) as caught: v.Model(cfg, schemas=SCHEMAS)
        self.assertEqual(caught.exception.code, 'route-binding')
        cfg = config()
        cfg['streams'] = list(reversed(cfg['streams']))
        with self.assertRaises(v.Rejection) as caught: v.Model(cfg, schemas=SCHEMAS)
        self.assertEqual(caught.exception.code, 'profile-order')
        cfg = config()
        cfg['streams'].append(copy.deepcopy(cfg['streams'][0]))
        cfg['streams'] = v.ordered(cfg['streams'])
        with self.assertRaises(v.Rejection) as caught: v.Model(cfg, schemas=SCHEMAS)
        self.assertEqual(caught.exception.code, 'profile-duplicate')

    def test_guard_negative_revoked_expired_and_wrong_issuer(self):
        for role, change, code in (
            ('authorization', dict(outcome='denied'), 'guard-negative-or-unbound'),
            ('handling', dict(state='revoked'), 'guard-negative-or-unbound'),
            ('lease', dict(outcome='unknown'), 'guard-negative-or-unbound'),
            ('authorization', dict(expires_at=101), 'guard-expired'),
            ('handling', dict(issuer='BP03-Authorization'), 'guard-owner')):
            with self.subTest(role=role, change=change):
                b = Builder()
                self.reject(b, b.envelope(guard_edits={role: change}), code)

    def test_guard_intent_lineage_and_current_pointer_are_exact(self):
        b = Builder()
        self.reject(b, b.envelope(guard_edits={'authorization': dict(intent=c.digest('other'))}),
                    'guard-negative-or-unbound')
        wrong_scope = copy.deepcopy(b.config['scope'])
        wrong_scope['principal'] = identity('principal', 'other')
        self.reject(b, b.envelope(guard_edits={'handling': dict(scope=wrong_scope)}), 'guard-lineage')
        e = b.envelope()
        e['database']['current'] = [r for r in e['database']['current']
                                   if r['id'] != v.guard_id(b.m.config_digest, 'source', 'handling')]
        self.reject(b, e, 'guard-stale')

    def test_guard_observed_high_water_cannot_be_hidden_by_older_cut(self):
        b = Builder()
        first = b.envelope()
        b.m.apply(first)
        b.apply()
        stale = b.envelope()
        stale['database'] = copy.deepcopy(first['database'])
        self.reject(b, stale, 'guard-stale')

    def test_included_higher_guard_row_rejects_lower_current_pointer(self):
        b = Builder()
        e = b.envelope()
        old = e['database']['records'][0]
        newer = c.record('guard', old['ref']['id'], old['payload'], '2')
        e['database']['records'].append(newer)
        self.reject(b, e, 'guard-stale')
        self.assertIsNotNone(b.m.apply(b.envelope())['outbox'])

    def test_fencing_token_binding_and_generation_high_water(self):
        b = Builder()
        b.apply()
        self.reject(b, b.envelope(guard_edits={'lease': dict(token='other-token')}),
                    'fence-rebind')
        b.apply(guard_edits={'lease': dict(generation=2, token='lease-source-2')})
        self.reject(b, b.envelope(), 'stale-fencing')

    def test_nonlease_guard_cannot_claim_fencing_fields(self):
        b = Builder()
        self.reject(b, b.envelope(guard_edits={'authorization':
                    dict(generation=1, token='forged')}), 'guard-fields')

    def test_observation_interval_and_delivery_consumer_binding(self):
        b = Builder()
        entry = b.source()
        self.reject(b, b.envelope('publish', entry=entry,
                    observation_edit=observation_fields(start=103, end=102)),
                    'observation-interval')
        self.reject(b, b.envelope('receive', entry=entry,
                    observation_edit=observation_fields(consumer='OtherOwner')),
                    'observation-binding')

    def test_noncanonical_or_duplicate_key_payload_is_atomic(self):
        for raw in (b'{"z":1,"a":2}', b'{"a":1,"a":2}'):
            with self.subTest(raw=raw):
                b = Builder()
                self.reject(b, b.envelope(content_hex=raw.hex()))
                self.assertEqual(b.m.records(), [])

    def test_utf8_payload_length_is_bytes_and_empty_owner_value_is_valid(self):
        b = Builder()
        out = b.apply(value='', content_hex=canonical_hex(dict(word='雪')))
        box = b.m.resolve(out['outbox'], 'outbox')
        self.assertEqual(box['byte_length'], len(bytes.fromhex(box['content_hex'])))
        self.assertGreater(box['byte_length'], len('雪'))
        self.assertEqual(b.m.resolve(out['state'], 'owner-state')['value'], '')

    def test_exact_message_reference_digest_cannot_be_rebound(self):
        b = Builder()
        entry = b.source()
        forged = copy.deepcopy(entry)
        forged['digest'] = c.digest('different-payload')
        before = self.state(b)
        with self.assertRaises(v.Rejection) as caught:
            b.m.resolve(forged, 'outbox')
        self.assertEqual(caught.exception.code, 'owned-reference')
        self.assertEqual(self.state(b), before)

    def test_observation_identity_cannot_rebind_to_another_attempt(self):
        b = Builder()
        entry = b.source(route='route-three')
        first = b.apply('publish', entry=entry)['attempt']
        prior = b.m.resolve(first, 'publication-attempt')['observation']['ref']
        def reuse(row):
            return c.record('protected-transport', prior['id'], row['payload'])
        self.reject(b, b.envelope('publish', entry=entry, observation_edit=reuse),
                    'reference-rebind')

    def test_guard_identity_cannot_rebind_same_revision(self):
        b = Builder()
        b.apply()
        e = b.envelope()
        for row in e['database']['records']:
            if row['payload']['role'] == 'authorization':
                row['ref'] = c.record('guard', row['ref']['id'], row['payload'], '1')['ref']
                break
        e['database']['current'] = v.ordered([r['ref'] for r in e['database']['records']])
        self.reject(b, e, 'reference-rebind')

    def test_commit_route_cannot_claim_another_source_stream(self):
        b = Builder()
        self.reject(b, b.envelope(stream='consumer', route='route-one', value='invented'),
                    'source-route')

    def test_damaged_owned_source_head_stops_successor(self):
        b = Builder()
        b.source()
        head = b.m.head('source')
        b.m._records[c.key(head)]['payload']['value'] = 'damaged'
        self.reject(b, b.envelope(), 'owned-state-integrity')

    def test_history_recovery_reconstructs_dedup_heads_and_watermarks(self):
        b = Builder()
        entry = b.source()
        attempt = b.receive(entry)
        b.apply('consume', attempt=attempt)
        restored = v.Model(b.config, history=b.m.history(), schemas=SCHEMAS)
        self.assertEqual(restored.records(), b.m.records())
        self.assertEqual(restored.head('source'), b.m.head('source'))
        self.assertEqual(restored.head('consumer'), b.m.head('consumer'))
        self.assertEqual(restored.watermark('route-one'), b.m.watermark('route-one'))
        self.assertEqual(restored.history(), b.m.history())
        corrupted = b.m.history()
        corrupted[0]['request']['value'] = 'corrupt'
        with self.assertRaises(v.Rejection): v.Model(b.config, history=corrupted, schemas=SCHEMAS)

    def test_schema_bounds_and_unknown_fields_reject_without_writes(self):
        b = Builder()
        e = b.envelope()
        e['database']['records'] *= 17
        self.reject(b, e, 'record-count')
        e = b.envelope()
        e['request']['extra'] = True
        self.reject(b, e, 'schema')

    def test_wall_time_is_observation_not_global_cas(self):
        b = Builder()
        b.apply()
        e = b.envelope(now=1)
        for row in e['database']['records']:
            row['payload']['valid_from'] = 0
            row['ref'] = c.record('guard', row['ref']['id'], row['payload'], row['ref']['revision'])['ref']
        e['database']['current'] = v.ordered([r['ref'] for r in e['database']['records']])
        self.assertEqual(b.m.apply(e)['state']['revision'], '2')

    def test_shared_consumer_keeps_route_order_separate_from_own_state_cas(self):
        cfg = config()
        for route in cfg['routes']:
            if route['id'] == 'route-three': route['destination'] = 'consumer'
        cfg['routes'] = v.ordered(cfg['routes'])
        b = Builder(cfg)
        one, three = b.source(), b.source(route='route-three')
        other = b.receive(three)
        applied = b.apply('consume', attempt=other)
        self.assertIsNone(b.m.watermark('route-one'))
        first = b.receive(one)
        result = b.apply('consume', attempt=first)
        self.assertEqual(b.m.resolve(result['state'])['previous'], applied['state'])
        for route in ('route-one', 'route-three'):
            self.assertEqual(b.m.resolve(b.m.watermark(route))['sequence'], 1)

    def test_message_digest_conflict_rejects_at_application_boundary(self):
        b = Builder()
        e = b.envelope('receive', entry=b.source())
        e['request']['entry']['digest'] = c.digest('another message body')
        e['payload_digest'] = c.digest(e['request'])
        self.reject(b, e, 'owned-reference')

    def test_receipt_replay_after_revocation_does_not_revive_effects(self):
        b = Builder()
        e = b.envelope()
        original = b.m.apply(e)
        replay = copy.deepcopy(e)
        for row in replay['database']['records']:
            row['payload']['state'] = 'revoked'
            row['ref'] = c.record('guard', row['ref']['id'], row['payload'], '2')['ref']
        replay['database']['current'] = [r['ref'] for r in replay['database']['records']]
        before = self.state(b)
        self.assertEqual(b.m.apply(replay), original)
        self.assertEqual(self.state(b), before)
        self.assertTrue(all(original[name] is False for name in v.NO_GRANTS))

    def test_authority_catalog_and_history_limit(self):
        v.check_source()
        b = Builder()
        for _ in range(64): b.apply()
        self.reject(b, b.envelope(), 'history-limit')

    def test_historical_receipt_requires_complete_atomic_transaction_and_indexes(self):
        for damage in ('state', 'missing-state', 'missing-watermark', 'missing-outbox',
                       'head', 'watermark', 'final-index', 'sequence', 'history', 'typed-counter', 'typed-fact'):
            with self.subTest(damage=damage):
                b = Builder()
                entry = b.source()
                attempt = b.receive(entry)
                proposal = b.envelope('consume', attempt=attempt, value='accepted',
                    forward=dict(route='route-two', content_hex=canonical_hex(dict(next=1))))
                result = b.m.apply(proposal)
                retry = b.envelope('consume', attempt=b.receive(entry), expected=None,
                    value='accepted', forward=proposal['request']['forward'])
                if damage == 'state': b.m._records[c.key(result['state'])]['payload']['value'] = 'damaged'
                elif damage.startswith('missing-'):
                    del b.m._records[c.key(result[damage[8:]])]
                elif damage == 'head': b.m._heads['consumer'] = None
                elif damage == 'watermark': b.m._watermarks['route-one'] = None
                elif damage == 'final-index': b.m._finals.clear()
                elif damage == 'sequence': b.m._sequences['route-two'] = 0
                elif damage == 'typed-counter': b.m._sequences['route-two'] = True
                elif damage == 'typed-fact': b.m._records[c.key(result['outbox'])]['payload']['sequence'] = True
                else: b.m._history.pop()
                self.reject(b, retry, 'owned-state-integrity')

    def test_corrupt_publication_attempt_cannot_turn_into_safe_retry(self):
        b = Builder()
        entry = b.source()
        attempt = b.apply('publish', entry=entry)['attempt']
        retry = b.envelope('publish', entry=entry)
        b.m._records[c.key(attempt)]['payload']['observation']['payload']['disposition'] = 'not_dispatched'
        self.reject(b, retry, 'owned-state-integrity')

    def test_corrupt_receipt_cannot_change_publication_knowledge(self):
        b = Builder()
        entry = b.source()
        attempt = b.apply('publish', entry=entry)['attempt']
        receipt = b.apply('ack', attempt=attempt)['receipt']
        b.m._records[c.key(receipt)]['payload']['result'] = 'failed'
        before = self.state(b)
        with self.assertRaises(v.Rejection) as caught: b.m.knowledge(entry)
        self.assertEqual(caught.exception.code, 'owned-state-integrity')
        self.assertEqual(self.state(b), before)

    def test_cached_replay_cannot_mask_missing_outbox_or_forged_cache(self):
        for damage in ('outbox', 'cache'):
            with self.subTest(damage=damage):
                b = Builder()
                e = b.envelope()
                result = b.m.apply(e)
                if damage == 'outbox': del b.m._records[c.key(result['outbox'])]
                else: b.m._replays[('SourceOwner', e['request']['idempotency'])][1]['fixture_conformant'] = False
                self.reject(b, e, 'owned-state-integrity')

    def test_old_final_receipt_remains_valid_after_legitimate_heads_advance(self):
        b = Builder()
        first, second = b.source(), b.source()
        initial = b.envelope('consume', attempt=b.receive(first), value='first')
        original = b.m.apply(initial)
        later = b.apply('consume', attempt=b.receive(second), value='later')
        retry = b.envelope('consume', attempt=b.receive(first), expected=None, value='first')
        historical = b.m.apply(retry)
        self.assertEqual(historical['receipt'], original['receipt'])
        self.assertTrue(historical['historical'])
        self.assertEqual(b.m.head('consumer'), later['state'])
        self.assertEqual(b.m.watermark('route-one'), later['watermark'])


def run_cases():
    cases = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    expected = sorted(name for name in dir(PublicationTests) if name.startswith('test_'))
    assert len(cases) == len(set(cases)) and sorted(cases) == expected
    tests = PublicationTests()
    for name in cases: getattr(tests, name)()
    return dict(scenarios=len(cases), fixture_conformant=True, **v.NO_GRANTS)
