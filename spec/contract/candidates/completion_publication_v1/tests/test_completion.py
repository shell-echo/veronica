"""Actual Context source, independent destination publication, no obligation shortcut."""
import copy
import unittest
import validate_completion as v

c, p, b = v.c, v.p, v.b


def envelope(owner, operation='commit', destination='execution', **fields):
    fixture = v.launcher.publication_fixtures().Builder(owner._publication.config)
    fixture.m = owner._publication
    fixture.sequence = len(owner.history()) + 10
    if operation == 'commit':
        fields = dict(owner.prepare(destination), **fields)
        fields.pop('operation')
    return fixture.envelope(operation, **fields)


class CompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()
        cls.fixtures = v.launcher.boundary_fixtures()
        cls.fixtures.BoundaryTests.setUpClass()
        cls.context = cls.fixtures.BoundaryTests().owner(fenced=True)
        cls.consume = cls.fixtures.boundary_event(cls.context)
        cls.native_result = cls.context.consume(copy.deepcopy(cls.consume))
        cls.source = dict(source=copy.deepcopy(cls.context._boundary_source),
                          inputs=b.contract_inputs(), history=cls.context.history())
        cls.material = v.materialize(cls.source)
        cfg = v.launcher.publication_fixtures().config()
        cfg['streams'] = p.ordered([dict(id='context', owner=v.SOURCE)] +
            [dict(id=name, owner=owner) for name, owner in v.DESTINATIONS.items()])
        cfg['routes'] = p.ordered([dict(id=v.route(cls.material['completion']['ref'], name),
            source='context', destination=name, purpose='publish Context completion to '+name,
            external_idempotency=None) for name in v.DESTINATIONS])
        cls.config = cfg
        cls.bridge = c.record('completion-publication-binding', v.bridge_id(cls.material['key']),
                              v.bridge_payload(cls.material, cfg))
        cls.base = v.Model(cls.source, cfg, cls.bridge, v.contract_inputs())

    def owner(self):
        return v.clone(self.base)

    def mapping(self, owner, destination='execution'):
        return owner.apply(envelope(owner, destination=destination))['native']['outbox']

    def reject(self, owner, event):
        before = owner.snapshot()
        with self.assertRaises(v.ERRORS):
            owner.apply(copy.deepcopy(event))
        self.assertTrue(p.same_state(owner.snapshot(), before))

    def publish(self, owner, entry, **fields):
        return owner.apply(envelope(owner, 'publish', entry=entry, **fields))['native']['attempt']

    def ack(self, owner, attempt, result='succeeded'):
        edit = v.launcher.publication_fixtures().observation_fields(result=result)
        return owner.apply(envelope(owner, 'ack', attempt=attempt, observation_edit=edit))

    def test_actual_completion_binds_the_exact_outbox_payload(self):
        owner = self.owner()
        self.assertEqual(owner.knowledge()['completion'], self.native_result['completion'])
        for name in v.DESTINATIONS:
            entry = self.mapping(owner, name)
            row = owner._publication.resolve(entry, 'outbox')
            raw = bytes.fromhex(row['content_hex'])
            body = p.common.parse_json(raw)
            self.assertEqual(raw, v.content(self.material, self.bridge, name))
            self.assertEqual(row['byte_length'], len(raw))
            self.assertEqual(row['payload_digest'], c.digest(body))
            self.assertEqual(body['completion'], self.native_result['completion']['ref'])
            self.assertEqual(body['work'], self.context.facts()['work']['ref'])
            self.assertEqual(body['use'], self.context.facts()['use']['ref'])
            self.assertEqual(row['destination'], name)
            self.assertEqual(row['consumer'], v.DESTINATIONS[name])
            self.assertLessEqual(len(raw), 4096)
        rows = owner._publication.records()
        self.assertEqual(sum(row['ref']['kind'] == 'outbox' for row in rows), 1)
        self.assertEqual(len({row['payload']['ordering_key'][-1] for row in rows if row['ref']['kind'] == 'outbox'}), 1)

    def test_unknown_and_late_receipts_preserve_attempt_knowledge(self):
        owner = self.owner()
        entry = self.mapping(owner)
        attempt = self.publish(owner, entry)
        self.ack(owner, attempt, 'unknown')
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'unknown')
        self.ack(owner, attempt)
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'succeeded')
        self.ack(owner, attempt, 'unknown')
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'succeeded')
        self.ack(owner, attempt, 'failed')
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'unknown')

    def test_merged_source_without_mappings_still_has_unsent_intent(self):
        owner = self.owner()
        knowledge = owner.knowledge()
        self.assertEqual(knowledge['source_intent']['payload']['state'], 'not-sent')
        self.assertTrue(all(route['mapping'] is None and route['publication'] == 'unknown'
                            for route in knowledge['routes'].values()))
        self.assertEqual(owner.history(), [])
        self.assertEqual(self.context.current(), self.native_result['record']['ref'])

    def test_mapping_fault_windows_and_second_mapping_refusal(self):
        owner = self.owner()
        event = envelope(owner)
        before = owner.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught:
            owner.apply(event, 'before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertTrue(p.same_state(owner.snapshot(), before))
        self.assertIsNone(owner.knowledge()['routes']['execution']['mapping'])
        with self.assertRaises(v.SimulatedCrash) as caught:
            owner.apply(event, 'after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertIsNotNone(owner.knowledge()['routes']['execution']['mapping'])
        history = owner.history()
        self.assertTrue(owner.apply(event)['historical'])
        self.assertEqual(owner.history(), history)
        event = envelope(owner)
        event['request']['idempotency'] = 'another-claim'
        event['payload_digest'] = c.digest(event['request'])
        self.reject(owner, event)

    def test_publish_and_ack_fault_windows_retain_only_whole_transactions(self):
        owner = self.owner()
        entry = self.mapping(owner)
        for operation in ('publish', 'ack'):
            fields = dict(entry=entry) if operation == 'publish' else dict(attempt=attempt)
            event = envelope(owner, operation, **fields)
            before = owner.snapshot()
            with self.assertRaises(v.SimulatedCrash) as caught:
                owner.apply(event, 'before_commit')
            self.assertFalse(caught.exception.committed)
            self.assertTrue(p.same_state(before, owner.snapshot()))
            with self.assertRaises(v.SimulatedCrash) as caught:
                owner.apply(event, 'after_commit')
            self.assertTrue(caught.exception.committed)
            self.assertTrue(owner.apply(event)['historical'])
            if operation == 'publish':
                attempt = owner.knowledge()['routes']['execution']['attempts'][0]
                self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'unknown')
            else:
                self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'succeeded')

    def test_exact_retry_and_changed_request_or_guard_conflict(self):
        owner = self.owner()
        event = envelope(owner)
        owner.apply(event)
        history = owner.history()
        self.assertTrue(owner.apply(copy.deepcopy(event))['historical'])
        self.assertEqual(owner.history(), history)
        bad = copy.deepcopy(event)
        bad['request']['value'] = 'changed'
        bad['payload_digest'] = c.digest(bad['request'])
        self.reject(owner, bad)
        bad = copy.deepcopy(event)
        bad['database']['records'][0]['payload']['outcome'] = 'denied'
        self.reject(owner, bad)

    def test_foreign_destination_payload_and_receipt_bindings_reject(self):
        owner = self.owner()
        event = envelope(owner)
        body = p.common.parse_json(bytes.fromhex(event['request']['content_hex']))
        body.update(destination='resource', consumer='BP04-ResourceLifecycle')
        event['request']['content_hex'] = p.common.canonical_json(body).hex()
        event['payload_digest'] = c.digest(event['request'])
        self.reject(owner, event)
        event = envelope(owner)
        event['request']['route'] = v.route(self.material['completion']['ref'], 'resource')
        event['payload_digest'] = c.digest(event['request'])
        self.reject(owner, event)
        entry = self.mapping(owner)
        attempt = self.publish(owner, entry)
        edit = v.launcher.publication_fixtures().observation_fields(destination='resource')
        self.reject(owner, envelope(owner, 'ack', attempt=attempt, observation_edit=edit))
        edit = v.launcher.publication_fixtures().observation_fields(payload_digest=c.digest(['foreign']))
        self.reject(owner, envelope(owner, 'publish', entry=entry, observation_edit=edit))

    def test_independent_negative_expired_and_unbound_guards_reject(self):
        for role in p.ROLE_MAP:
            for changes in ({'outcome': 'denied'}, {'state': 'revoked'}, {'expires_at': 1},
                            {'intent': c.digest(['foreign'])}):
                with self.subTest(role=role, changes=changes):
                    owner = self.owner()
                    self.reject(owner, envelope(owner, guard_edits={role: changes}))
        owner = self.owner()
        entry = self.mapping(owner)
        edit = v.launcher.publication_fixtures().observation_fields(token='foreign')
        self.reject(owner, envelope(owner, 'publish', entry=entry, observation_edit=edit))
        stale = envelope(owner, 'publish', entry=entry)
        stale['database']['records'] = [c.record(row['ref']['kind'], row['ref']['id'], row['payload'], '1')
                                        for row in stale['database']['records']]
        stale['database']['current'] = p.ordered([row['ref'] for row in stale['database']['records']])
        self.reject(owner, stale)

    def test_unsafe_blind_retry_and_false_success_reject(self):
        owner = self.owner()
        entry = self.mapping(owner)
        self.publish(owner, entry)
        self.reject(owner, envelope(owner, 'publish', entry=entry))
        owner = self.owner()
        entry = self.mapping(owner)
        edit = v.launcher.publication_fixtures().observation_fields(disposition='not_dispatched')
        attempt = self.publish(owner, entry, observation_edit=edit)
        self.reject(owner, envelope(owner, 'ack', attempt=attempt))
        self.ack(owner, attempt, 'failed')
        next_attempt = self.publish(owner, entry)
        self.assertNotEqual(next_attempt, attempt)

    def test_no_inbox_or_domain_successor_or_obligation_grant(self):
        owner = self.owner()
        native_before = self.context.snapshot()
        entry = self.mapping(owner)
        attempt = self.publish(owner, entry)
        self.ack(owner, attempt)
        for operation in ('receive', 'consume'):
            fields = dict(entry=entry) if operation == 'receive' else dict(attempt=attempt)
            if operation == 'consume':
                # Original CT30 resolves this only as inbox-attempt; no such owner operation is exposed.
                event = envelope(owner, 'receive', entry=entry)
                event['request']['operation'] = 'consume'
                event['payload_digest'] = c.digest(event['request'])
            else:
                event = envelope(owner, operation, **fields)
            self.reject(owner, event)
        knowledge = owner.knowledge()
        self.assertTrue(all(value is False for value in knowledge['grants'].values()))
        self.assertTrue(p.same_state(native_before, self.context.snapshot()))
        self.assertEqual(knowledge['obligations']['execution_obligation']['payload']['state'], 'outstanding')
        self.assertEqual(knowledge['obligations']['resource_obligation']['payload']['state'], 'outstanding')
        self.assertIs(knowledge['obligations']['orphan_obligation'], True)
        self.assertEqual(owner._publication._finals, {})
        self.assertTrue(all(mark is None for mark in owner._publication._watermarks.values()))

    def test_full_raw_restore_and_duplicate_journal_refusal(self):
        owner = self.owner()
        entry = self.mapping(owner)
        self.ack(owner, self.publish(owner, entry))
        history = owner.history()
        restored = v.Model(self.source, self.config, self.bridge, v.contract_inputs(), history)
        self.assertTrue(p.same_state(owner.snapshot(), restored.snapshot()))
        with self.assertRaises(v.ERRORS):
            v.Model(self.source, self.config, self.bridge, v.contract_inputs(), history+[history[0]])

    def test_nonconsumed_prefix_and_receipt_seeded_source_reject(self):
        source = copy.deepcopy(self.source)
        source['history'] = source['history'][:-1]
        with self.assertRaises(v.ERRORS):
            v.Model(source, self.config, self.bridge, v.contract_inputs())
        source = dict(self.source, completion=self.native_result['completion'])
        with self.assertRaises(v.ERRORS):
            v.Model(source, self.config, self.bridge, v.contract_inputs())

    def test_bridge_exactness_and_independent_predicates(self):
        for field in (*v.BRIDGE_PREDICATES, 'transport_config', 'actor', 'completion'):
            bridge = copy.deepcopy(self.bridge)
            if field in v.BRIDGE_PREDICATES:
                bridge['payload']['predicates'][field] = False
            else:
                bridge['payload'][field] = 'foreign'
            ref = bridge['ref']
            bridge = c.record(ref['kind'], ref['id'], bridge['payload'])
            with self.assertRaises(v.ERRORS):
                v.check_bridge(self.material, self.config, bridge)
        bridge = copy.deepcopy(self.bridge)
        bridge['payload']['current'] = False
        ref = bridge['ref']
        bridge = c.record(ref['kind'], ref['id'], bridge['payload'])
        with self.assertRaises(v.ERRORS):
            v.Model(self.source, self.config, bridge, v.contract_inputs())

    def test_detached_views_cannot_change_source_or_native_state(self):
        owner = self.owner()
        self.mapping(owner)
        before = owner.snapshot()
        owner.knowledge()['obligations']['orphan_obligation'] = False
        owner.history()[0]['request']['value'] = 'changed'
        snapshot = owner.snapshot()
        snapshot['native']['_sequences'].clear()
        self.assertTrue(p.same_state(before, owner.snapshot()))

    def test_hidden_state_and_boolean_numeric_aliases_fail_closed(self):
        owner = self.owner()
        self.mapping(owner)
        mutations = (lambda x: x._publication._sequences.update({next(iter(x._publication._routes)): True}),
                     lambda x: x._publication._replays.clear(),
                     lambda x: x._material['facts'].update(orphan_obligation=1),
                     lambda x: x._mappings.clear())
        for mutate in mutations:
            target = v.clone(owner)
            mutate(target)
            with self.assertRaises(v.ERRORS):
                target.knowledge()

    def test_source_history_config_and_native_raw_limits_preflight(self):
        with self.assertRaises(v.ERRORS):
            v.Model(self.source, self.config, self.bridge, v.contract_inputs(), [None]*8)
        source = copy.deepcopy(self.source)
        source['history'] = [None]*6
        with self.assertRaises(v.ERRORS):
            v.source_bytes(source)
        source = copy.deepcopy(self.source)
        source['history'][0]['unexpected'] = 'x'*65537
        with self.assertRaises(v.ERRORS):
            v.source_bytes(source)
        config = copy.deepcopy(self.config)
        config['streams'] = p.ordered(config['streams'] + [dict(id='resource', owner='BP04-ResourceLifecycle')])
        with self.assertRaises(p.Rejection) as caught:
            p.Model(config)
        self.assertEqual(caught.exception.code, 'owner-role')
        owner = self.owner()
        event = envelope(owner)
        event['database']['records'] *= 17
        self.reject(owner, event)
        with self.assertRaises(v.ERRORS):
            owner.prepare('foreign')
