"""Negative currentness, integrity, delivery and bounded-profile checks."""
import copy
import unittest
import validate_execution_publication as v
import test_publication_consumption as core


class CurrentBoundaries(unittest.TestCase):
    fixtures = core.PublicationConsumption.fixtures
    ready, rejected, started, observed = (core.PublicationConsumption.ready, core.PublicationConsumption.rejected,
                                         core.PublicationConsumption.started, core.PublicationConsumption.observed)

    def test_unknown_transport_and_unsafe_retry_do_not_mutate_execution(self):
        b = self.ready(); _, _, entry = self.started(b); native = b.m._execution.snapshot()
        first = b.apply_publication('publish', entry=entry)
        self.assertEqual(b.m._publication.knowledge(entry), 'unknown')
        b.publication.m = b.m._publication
        retry = b.publication.envelope('publish', entry=entry, now=10)
        self.rejected(b, dict(kind='publication', envelope=retry), 'unsafe-publication-retry')
        b.apply_publication('ack', attempt=first['attempt'])
        self.assertEqual(b.m._publication.knowledge(entry), 'succeeded')
        self.assertEqual(native, b.m._execution.snapshot()); self.assertEqual(b.m._events['root'], [])

    def test_corruption_or_loss_of_atomic_member_stops_all_reads(self):
        b = self.ready(); _, _, entry = self.started(b); b.consume(entry)
        mutations = [lambda m:m._publication._records.pop(v.c.key(entry)),
                     lambda m:m._events['root'].clear(), lambda m:m._receipts.clear(),
                     lambda m:m._publication._watermarks.clear(),
                     lambda m:m._execution._machine._state['publications'].clear(),
                     lambda m:m._published.clear(), lambda m:m._publication._heads.clear(),
                     lambda m:m._replays.clear()]
        for mutate in mutations:
            bad = b.fork(); mutate(bad.m); before = bad.m._state()
            with self.assertRaises(v.ERRORS): bad.m.view()
            self.assertTrue(v.p.same_state(before, bad.m._state()))

    def test_bootstrap_scope_route_and_new_slot_boundaries(self):
        b = self.ready(); config = copy.deepcopy(b.config); config['actor']['principal'][-1] = 'other-principal'
        with self.assertRaises(v.ERRORS): v.Model(b.execution_input, b.database, config)
        config = copy.deepcopy(b.config); config['routes'][0]['purpose'] = 'invented-source'
        with self.assertRaises(v.ERRORS): v.Model(b.execution_input, b.database, config)
        b = self.ready('run.spawn', 'running', run='child', peer='root'); before = b.m._state()
        with self.assertRaises(v.ERRORS) as error: b.m.preview(b.execution.transition())
        self.assertEqual(error.exception.code, 'new-slot-profile')
        self.assertTrue(v.p.same_state(before, b.m._state()))

    def test_conflicting_context_predicate_does_not_hide_behind_selected_positive(self):
        b = self.ready(); _, _, entry = self.started(b); b.consume(entry); envelope = b.reconnect_event()
        ref = envelope['proofs'][-1]
        row = next(r for r in envelope['database']['records'] if r['ref'] == ref)
        refusal = v.c.record('predicate', 'another-authorization', dict(row['payload'], outcome='refuse'))
        rows, current = envelope['database']['records'], envelope['database']['current']
        rows.insert(next(i for i,r in enumerate(rows) if r['ref']['kind'] == 'predicate'), refusal)
        current.insert(next(i for i,r in enumerate(current) if r['kind'] == 'predicate'), refusal['ref'])
        with self.assertRaises(v.ERRORS) as error: b.m.reconnect(envelope)
        self.assertEqual(error.exception.code, 'observation-predicate-conflict')

    def test_incoming_duplicate_uses_old_final_plan_without_new_projection(self):
        b = self.ready(); _, _, entry = self.started(b); attempt = b.receive(entry)
        b.publication.m = b.m._publication
        original = b.publication.envelope('consume', attempt=attempt, value=b.m.consumer_value(entry), now=10)
        result = b.m.apply(dict(kind='publication', envelope=original)); receipt = result['receipt']
        second = b.receive(entry); b.publication.m = b.m._publication
        duplicate = b.publication.envelope('consume', attempt=second, expected=original['request']['expected'],
            value=original['request']['value'], now=10)
        before = b.m._state(); repeated = b.m.apply(dict(kind='publication', envelope=duplicate))
        self.assertTrue(repeated['historical_replay']); self.assertEqual(repeated['receipt'], receipt)
        self.assertFalse(repeated['fixture_projection_applied']); self.assertTrue(v.p.same_state(before, b.m._state()))
        conflict = copy.deepcopy(duplicate); conflict['request']['value'] = 'another-effect'
        conflict['payload_digest'] = v.c.digest(conflict['request'])
        self.rejected(b, dict(kind='publication', envelope=conflict), 'message-effect-conflict')

    def test_guard_rejection_and_stale_projection_leave_no_partial_consumer(self):
        b = self.ready(); _, _, entry = self.started(b); attempt = b.receive(entry)
        b.publication.m = b.m._publication
        envelope = b.publication.envelope('consume', attempt=attempt, value=b.m.consumer_value(entry), now=10,
            guard_edits={'authorization': {'outcome': 'denied'}})
        self.rejected(b, dict(kind='publication', envelope=envelope))
        self.assertEqual(b.m._events['root'], [])
        old = b.reconnect_event(); b.consume(attempt)
        with self.assertRaises(v.ERRORS): b.m.reconnect(old)
        self.observed(b)

    def test_profile_limits_closed_shapes_and_no_raw_commit_backdoor(self):
        b = self.ready(); event = b.source_event()
        for bad in (dict(event, extra=True), dict(event, publications=event['publications'] * 9),
                    dict(kind='unknown'), dict(kind='authority', event=event['event'])):
            self.rejected(b, bad)
        self.rejected(b, dict(kind='publication', envelope=event['publications'][0]), 'publication-entry-only')
        bad = copy.deepcopy(event); bad['publications'][0]['request']['content_hex'] = '00' * 4097
        self.rejected(b, bad)
        with self.assertRaises(v.ERRORS): v.Model(b.execution_input, b.database, b.config, [event] * 65)

    def test_independent_routes_do_not_have_one_global_watermark(self):
        b = self.ready('wo.begin-termination', 'running'); _, result, _ = self.started(b)
        outputs = {ref['kind']: out['outbox'] for ref, out in zip(result['successors'], result['publications'])}
        b.consume(outputs['workorder'])
        self.assertEqual(b.m.reconnect(b.reconnect_event())['reason'], 'publication-gap')
        root_route = v.route(dict(kind='run', id='root')); self.assertIsNone(b.m._publication.watermark(root_route))
        b.consume(outputs['run']); self.observed(b)

    def test_reconnect_source_bytes_cannot_be_mutated(self):
        b = self.ready(); _, _, entry = self.started(b); b.consume(entry); envelope = b.reconnect_event()
        row = next(r for r in envelope['database']['records'] if r['ref']['kind'] == 'execution')
        row['payload']['phase'] = 'closed'
        with self.assertRaises(v.ERRORS): b.m.reconnect(envelope)

    def test_pending_gap_requires_authorization_and_valid_request(self):
        b = self.ready(); _, _, entry = self.started(b)
        with self.assertRaises(v.ERRORS): b.m.reconnect({})
        refused = core.poison(b.reconnect_event(), 'authorization')
        with self.assertRaises(v.ERRORS): b.m.reconnect(refused)
        result = b.m.reconnect(b.reconnect_event()); self.assertEqual(result['reason'], 'publication-gap')
        self.assertIsNone(result['sources'])

    def test_new_workorder_dependency_must_be_delivered_before_current_run_read(self):
        b = self.ready('wo.begin-termination', 'running'); _, result, _ = self.started(b)
        outputs = {ref['kind']: out['outbox'] for ref, out in zip(result['successors'], result['publications'])}
        b.consume(outputs['run'])
        result = b.m.reconnect(b.reconnect_event())
        self.assertEqual(result['reason'], 'causal-source-delivery-gap'); self.assertIsNone(result['sources'])
        b.consume(outputs['workorder']); self.observed(b)
