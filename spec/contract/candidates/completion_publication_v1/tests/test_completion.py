"""Actual Context source, independent destination publication, no obligation shortcut."""
import ast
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
        bounds = cls.context.facts()['active']['payload']['bounds']
        # Independent BP03 fixture binds the actual producer result; Model still
        # reconstructs the complete source itself rather than accepting this view.
        cls.material = dict(key=cls.context.key(), completion=cls.native_result['completion'],
                            lineage=bounds['lineage'], actor=bounds['actor'], source=c.digest(v.basis(cls.source)))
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
        cls.material = copy.deepcopy(cls.base._material)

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

    def receive(self, owner, entry, **fields):
        return owner.apply(envelope(owner, 'receive', entry=entry, **fields))['native']['attempt']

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
        self.assertEqual(sum(row['ref']['kind'] == 'outbox' for row in rows), 2)
        self.assertEqual(len({row['payload']['ordering_key'][-1] for row in rows if row['ref']['kind'] == 'outbox'}), 2)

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

    def test_no_final_inbox_or_domain_successor_or_obligation_grant(self):
        owner = self.owner()
        native_before = self.context.snapshot()
        entry = self.mapping(owner)
        attempt = self.publish(owner, entry)
        self.ack(owner, attempt)
        inbox = self.receive(owner, entry)
        self.reject(owner, envelope(owner, 'consume', attempt=inbox))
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
        self.receive(owner, entry)
        resource_entry = self.mapping(owner, 'resource')
        self.ack(owner, self.publish(owner, resource_entry))
        self.receive(owner, resource_entry)
        history = owner.history()
        restored = v.Model(self.source, self.config, self.bridge, v.contract_inputs(), history)
        self.assertTrue(p.same_state(owner.snapshot(), restored.snapshot()))
        with self.assertRaises(v.ERRORS):
            v.Model(self.source, self.config, self.bridge, v.contract_inputs(), history+[history[-1]])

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
            v.Model(self.source, self.config, self.bridge, v.contract_inputs(), [None]*19)
        source = copy.deepcopy(self.source)
        source['history'] = [None]*6
        with self.assertRaises(v.ERRORS):
            v.source_bytes(source)
        source = copy.deepcopy(self.source)
        source['history'][0]['unexpected'] = 'x'*65537
        with self.assertRaises(v.ERRORS):
            v.source_bytes(source)
        original = v.launcher.original_publication()
        with self.assertRaises(original.Rejection) as caught:
            original.Model(copy.deepcopy(self.config))
        self.assertEqual(caught.exception.code, 'owner-role')
        owner = self.owner()
        event = envelope(owner)
        event['database']['records'] *= 17
        self.reject(owner, event)
        with self.assertRaises(v.ERRORS):
            owner.prepare('foreign')

    def test_native_specialization_is_one_ast_condition_and_keeps_protocol(self):
        profile = v.launcher.native_profile()
        original = v.launcher.original_publication()
        raw = v.launcher.loader.checked(v.launcher.REPO/profile.BASE_PATH, profile.BASE_SHA)
        tree, proof = profile.specialize(ast.parse(raw))
        before = next(n for n in ast.parse(raw).body if isinstance(n, ast.ClassDef) and n.name == 'Model')
        after = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Model')
        originals = {n.name: n for n in before.body if isinstance(n, ast.FunctionDef)}
        changed = [n.name for n in after.body if isinstance(n, ast.FunctionDef) and
                   ast.dump(n, include_attributes=False) != ast.dump(originals[n.name], include_attributes=False)]
        self.assertEqual(changed, ['__init__'])
        for name in ('_guards', '_outbox', '_knowledge', '_execute', '_integrity', '_accept', 'apply'):
            self.assertEqual(getattr(p.Model, name).__code__.co_code,
                             getattr(original.Model, name).__code__.co_code)
        self.assertEqual(p.ROLE_MAP, original.ROLE_MAP)
        self.assertEqual(p.Schemas().validator.schema, original.Schemas().validator.schema)
        self.assertIs(p.Model._integrity.__globals__['Model'], p.Model)
        self.assertIsNot(p.Model, original.Model)
        self.assertTrue(proof['other_ast_unchanged'])
        self.assertNotEqual(proof['base_ast'], proof['qualified_ast'])

    def test_native_qualification_refuses_raw_hash_and_gate_drift(self):
        profile = v.launcher.native_profile()
        raw = v.launcher.loader.checked(v.launcher.REPO/profile.BASE_PATH, profile.BASE_SHA)
        for bad in (raw+b'\n', raw.replace(b"'owner-role'", b"'other-owner'")):
            with self.assertRaises(RuntimeError):
                profile.build(bad, v.launcher.REPO/profile.BASE_PATH, v.launcher.publication_launcher())
        for replacement in ('True', 'False'):
            changed = ast.parse(raw)
            init = next(n for cl in changed.body if isinstance(cl, ast.ClassDef) and cl.name == 'Model'
                        for n in cl.body if isinstance(n, ast.FunctionDef) and n.name == '__init__')
            call = next(n for n in ast.walk(init) if isinstance(n, ast.Call) and len(n.args) == 2 and
                        isinstance(n.args[1], ast.Constant) and n.args[1].value == 'owner-role')
            call.args[0] = ast.parse(replacement, mode='eval').body
            with self.assertRaises(RuntimeError):
                profile.specialize(changed)
        changed = ast.parse(raw)
        init = next(n for cl in changed.body if isinstance(cl, ast.ClassDef) and cl.name == 'Model'
                    for n in cl.body if isinstance(n, ast.FunctionDef) and n.name == '__init__')
        init.body.append(ast.parse(profile.OWNER_GATE).body[0])
        with self.assertRaises(RuntimeError):
            profile.specialize(changed)

    def test_resource_registration_rejects_role_alias_and_outgoing_routes(self):
        for owner in ('BP03-Authorization', 'BP03R2-DataHandling', p.PUBLICATION, p.INBOX,
                      'BP04-ResourceAlias'):
            cfg = copy.deepcopy(self.config)
            next(row for row in cfg['streams'] if row['id'] == 'resource')['owner'] = owner
            cfg['streams'] = p.ordered(cfg['streams'])
            with self.assertRaises(p.Rejection) as caught:
                p.Model(cfg)
            self.assertEqual(caught.exception.code, 'owner-role')
        for edit in (lambda x: x.update(source='resource'),
                     lambda x: x.update(destination='context'),
                     lambda x: x.update(purpose='other purpose'),
                     lambda x: x.update(external_idempotency=dict(kind='external-idempotency-contract',
                                      id='exemption', revision='1', digest=c.digest(['exemption'])))):
            cfg = copy.deepcopy(self.config)
            edit(cfg['routes'][0]); cfg['routes'] = p.ordered(cfg['routes'])
            with self.assertRaises(p.Rejection) as caught:
                p.Model(cfg)
            self.assertEqual(caught.exception.code, 'owner-role')
        original = v.launcher.original_publication()
        with self.assertRaises(original.Rejection) as caught:
            original.Model(copy.deepcopy(self.config))
        self.assertEqual(caught.exception.code, 'owner-role')

    def test_resource_outbox_binds_actual_completion_and_retained_obligations(self):
        owner = self.owner()
        entry = self.mapping(owner, 'resource')
        out = owner._publication.resolve(entry, 'outbox')
        body = p.common.parse_json(bytes.fromhex(out['content_hex']))
        self.assertEqual(out['consumer'], 'BP04-ResourceLifecycle')
        self.assertEqual(out['source'], 'context')
        self.assertEqual(out['destination'], 'resource')
        self.assertEqual(out['sequence'], 1)
        self.assertEqual(body['completion'], self.native_result['completion']['ref'])
        self.assertEqual(body['consumed'], self.native_result['record']['ref'])
        self.assertEqual(body['intent'], self.native_result['publication']['ref'])
        self.assertEqual(body['allocation'], self.context.facts()['active']['payload']['allocation'])
        self.assertEqual(body['resource_obligation'], self.context.facts()['resource_obligation']['ref'])
        self.assertTrue(body['orphan_obligation'])
        self.ack(owner, self.publish(owner, entry))
        self.assertEqual(owner.knowledge()['routes']['resource']['publication'], 'succeeded')
        self.assertTrue(all(value is False for value in owner.knowledge()['grants'].values()))
        self.assertEqual(owner.knowledge()['obligations'], self.context.facts())

    def test_both_routes_keep_unknown_and_late_receipts_independent(self):
        owner = self.owner()
        execution, resource = self.mapping(owner), self.mapping(owner, 'resource')
        attempt = self.publish(owner, execution)
        self.ack(owner, attempt, 'unknown')
        other = self.publish(owner, resource)
        self.ack(owner, other)
        knowledge = owner.knowledge()['routes']
        self.assertEqual(knowledge['execution']['publication'], 'unknown')
        self.assertEqual(knowledge['resource']['publication'], 'succeeded')
        self.assertNotEqual(knowledge['execution']['attempts'], knowledge['resource']['attempts'])
        self.ack(owner, attempt)
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'succeeded')
        self.assertEqual(owner.knowledge()['routes']['resource']['publication'], 'succeeded')

    def test_partial_fanout_failure_preserves_first_outbox_and_resource_retry(self):
        owner = self.owner()
        execution = self.mapping(owner)
        event = envelope(owner, destination='resource')
        before = owner.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught:
            owner.apply(event, 'before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertTrue(p.same_state(before, owner.snapshot()))
        self.assertEqual(owner.knowledge()['routes']['execution']['mapping']['outbox'], execution)
        self.assertIsNone(owner.knowledge()['routes']['resource']['mapping'])
        with self.assertRaises(v.SimulatedCrash) as caught:
            owner.apply(event, 'after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertTrue(owner.apply(event)['historical'])
        self.assertEqual(len(owner.history()), 2)
        self.assertEqual(len([row for row in owner._publication.records() if row['ref']['kind'] == 'outbox']), 2)
        owner._publication._integrity()  # Uses specialized module-global Model, not original registration.

    def test_cross_route_attempt_observation_and_issuer_cannot_substitute(self):
        owner = self.owner()
        execution, resource = self.mapping(owner), self.mapping(owner, 'resource')
        attempt = self.publish(owner, execution)
        edit = v.launcher.publication_fixtures().observation_fields(entry=resource, destination='resource')
        self.reject(owner, envelope(owner, 'ack', attempt=attempt, observation_edit=edit))
        event = envelope(owner, 'publish', entry=resource, issuer='BP04-ResourceLifecycle')
        self.reject(owner, event)
        event = envelope(owner, destination='resource')
        event['request']['idempotency'] = owner.history()[0]['request']['idempotency']
        event['payload_digest'] = c.digest(event['request'])
        self.reject(owner, event)

    def test_resource_final_consume_denied_in_apply_and_before_source_restore(self):
        owner = self.owner()
        entry = self.mapping(owner, 'resource')
        self.publish(owner, entry)
        attempt = self.receive(owner, entry)
        event = envelope(owner, 'consume', attempt=attempt)
        self.reject(owner, event)
        source = copy.deepcopy(self.source)
        source['history'][-1]['request']['idempotency'] = 'invalid-source-command'
        with self.assertRaises(v.ERRORS) as caught:
            v.Model(source, self.config, self.bridge, v.contract_inputs(), [event])
        self.assertEqual(caught.exception.code, 'completion-operation')
        self.assertEqual(owner._publication.head('resource'), None)
        self.assertEqual(owner._publication._finals, {})
        self.assertEqual(owner._publication.watermark(v.route(self.native_result['completion']['ref'], 'resource')), None)

    def test_00_actual_dual_reception_keeps_real_completion_and_three_obligations(self):
        owner = self.owner()
        before = self.context.snapshot()
        for destination, consumer in v.DESTINATIONS.items():
            entry = self.mapping(owner, destination)
            self.publish(owner, entry)
            attempt = self.receive(owner, entry)
            row = next(row for row in owner._publication.records() if row['ref'] == attempt)
            out = owner._publication.resolve(entry, 'outbox')
            payload = row['payload']
            self.assertEqual(payload['writer'], p.INBOX)
            self.assertEqual(payload['entry'], entry)
            self.assertEqual(payload['message_identity'], entry['id'])
            self.assertEqual(payload['payload_digest'], out['payload_digest'])
            self.assertEqual(payload['consumer'], consumer)
            self.assertEqual(payload['source'], 'context')
            self.assertEqual(payload['destination'], destination)
            delivery = payload['observation']
            self.assertEqual(delivery['ref']['kind'], 'protected-delivery')
            self.assertEqual(delivery['payload']['byte_length'], out['byte_length'])
            body = p.common.parse_json(bytes.fromhex(out['content_hex']))
            self.assertEqual(body['completion'], self.native_result['completion']['ref'])
            route = owner.knowledge()['routes'][destination]
            self.assertEqual(route['publication'], 'unknown')
            self.assertEqual(route['inbox_attempts'], [attempt])
            self.assertIsNone(owner._publication.head(destination))
        self.assertEqual(owner.knowledge()['obligations'], self.context.facts())
        self.assertTrue(p.same_state(before, self.context.snapshot()))
        self.assertTrue(all(value is False for value in owner.knowledge()['grants'].values()))
        self.assertEqual(owner._publication._finals, {})
        self.assertTrue(all(mark is None for mark in owner._publication._watermarks.values()))

    def test_receive_requires_a_known_possibly_dispatched_entry(self):
        owner = self.owner()
        entry = self.mapping(owner)
        self.reject(owner, envelope(owner, 'receive', entry=entry))
        edit = v.launcher.publication_fixtures().observation_fields(disposition='not_dispatched')
        first = self.publish(owner, entry, observation_edit=edit)
        self.reject(owner, envelope(owner, 'receive', entry=entry))
        self.ack(owner, first, 'failed')
        self.publish(owner, entry)
        received = self.receive(owner, entry)
        self.assertEqual(owner.knowledge()['routes']['execution']['inbox_attempts'], [received])
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'unknown')

    def test_delivery_binds_exact_entry_route_consumer_bytes_and_interval(self):
        owner = self.owner()
        entry = self.mapping(owner)
        other = self.mapping(owner, 'resource')
        self.publish(owner, entry)
        out = owner._publication.resolve(entry, 'outbox')
        for changes in ({'entry': other}, {'source': 'foreign'}, {'destination': 'resource'},
                        {'consumer': v.DESTINATIONS['resource']}, {'purpose': 'foreign'},
                        {'payload_digest': c.digest(['foreign'])}, {'byte_length': out['byte_length']+1},
                        {'start': 999}, {'end': 999}):
            with self.subTest(changes=changes):
                edit = v.launcher.publication_fixtures().observation_fields(**changes)
                self.reject(owner, envelope(owner, 'receive', entry=entry, observation_edit=edit))
        self.assertEqual(owner.knowledge()['routes']['execution']['inbox_attempts'], [])

    def test_inbox_destination_guards_writer_and_fencing_are_independent(self):
        for destination in v.DESTINATIONS:
            owner = self.owner()
            entry = self.mapping(owner, destination)
            self.publish(owner, entry)
            for issuer in (p.PUBLICATION, v.DESTINATIONS[destination]):
                self.reject(owner, envelope(owner, 'receive', entry=entry, issuer=issuer))
            source_guards = copy.deepcopy(owner.history()[-1]['database'])
            event = envelope(owner, 'receive', entry=entry)
            event['database'] = source_guards
            self.reject(owner, event)
            for role in p.ROLE_MAP:
                for changes in ({'outcome': 'denied'}, {'state': 'revoked'}, {'expires_at': 1},
                                {'intent': c.digest(['foreign'])}):
                    with self.subTest(destination=destination, role=role, changes=changes):
                        self.reject(owner, envelope(owner, 'receive', entry=entry,
                                                   guard_edits={role: changes}))
            self.receive(owner, entry, guard_edits={'lease': {'generation': 2, 'token': 'destination-token-2'}})
            self.reject(owner, envelope(owner, 'receive', entry=entry))
            self.assertEqual(len(owner.knowledge()['routes'][destination]['inbox_attempts']), 1)

    def test_duplicate_delivery_attempts_are_distinct_bounded_and_exactly_replayed(self):
        owner = self.owner()
        entry = self.mapping(owner)
        self.publish(owner, entry)
        event = envelope(owner, 'receive', entry=entry)
        first = owner.apply(event)['native']['attempt']
        before = owner.snapshot()
        self.assertTrue(owner.apply(copy.deepcopy(event))['historical'])
        self.assertTrue(p.same_state(before, owner.snapshot()))
        second = self.receive(owner, entry)
        self.assertNotEqual(first, second)
        self.reject(owner, envelope(owner, 'receive', entry=entry))
        self.assertTrue(owner.apply(copy.deepcopy(event))['historical'])
        bad = copy.deepcopy(event)
        bad['database']['records'][0]['payload']['outcome'] = 'denied'
        self.reject(owner, bad)
        self.assertEqual(owner.knowledge()['routes']['execution']['inbox_attempts'], [first, second])
        self.assertEqual(owner._publication._finals, {})

    def test_receive_faults_keep_whole_attempt_and_partial_dual_reception(self):
        owner = self.owner()
        first = self.mapping(owner)
        self.publish(owner, first)
        event = envelope(owner, 'receive', entry=first)
        before = owner.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught:
            owner.apply(event, 'before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertTrue(p.same_state(before, owner.snapshot()))
        with self.assertRaises(v.SimulatedCrash) as caught:
            owner.apply(event, 'after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertTrue(owner.apply(event)['historical'])
        received = owner.knowledge()['routes']['execution']['inbox_attempts']
        second = self.mapping(owner, 'resource')
        self.publish(owner, second)
        event = envelope(owner, 'receive', entry=second)
        before = owner.snapshot()
        with self.assertRaises(v.SimulatedCrash):
            owner.apply(event, 'before_commit')
        self.assertTrue(p.same_state(before, owner.snapshot()))
        self.assertEqual(owner.knowledge()['routes']['execution']['inbox_attempts'], received)
        self.assertEqual(owner.knowledge()['routes']['resource']['inbox_attempts'], [])
        self.receive(owner, second)
        self.assertEqual(owner._publication._finals, {})
        self.assertEqual(owner.knowledge()['obligations'], self.context.facts())

    def test_receive_and_late_or_conflicting_ack_keep_separate_knowledge(self):
        owner = self.owner()
        entry = self.mapping(owner)
        attempt = self.publish(owner, entry)
        self.ack(owner, attempt, 'unknown')
        received = self.receive(owner, entry)
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'unknown')
        self.ack(owner, attempt)
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'succeeded')
        self.ack(owner, attempt, 'failed')
        route = owner.knowledge()['routes']['execution']
        self.assertEqual(route['publication'], 'unknown')
        self.assertEqual(route['inbox_attempts'], [received])
        self.assertEqual(owner._publication._finals, {})

    def test_successful_ack_cannot_substitute_for_protected_delivery(self):
        owner = self.owner()
        entry = self.mapping(owner)
        self.ack(owner, self.publish(owner, entry))
        self.assertEqual(owner.knowledge()['routes']['execution']['publication'], 'succeeded')
        self.assertEqual(owner.knowledge()['routes']['execution']['inbox_attempts'], [])
        ack = copy.deepcopy(owner.history()[-1]['request']['observation'])
        self.reject(owner, envelope(owner, 'receive', entry=entry, observation_edit=lambda _: ack))
        self.assertEqual(owner.knowledge()['routes']['execution']['inbox_attempts'], [])
        self.assertTrue(all(value is False for value in owner.knowledge()['grants'].values()))
