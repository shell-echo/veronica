"""Actual WorkOrder source/publication/consumer and separately governed reconnect."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_workorder_observation as v

old = sys.modules.get('validate_execution_publication')
try:
    sys.modules['validate_execution_publication'] = v.b
    path = 'spec/contract/candidates/execution_publication_v1/tests/fixtures.py'
    base = v.launcher.load('_ct79_fixtures', v.launcher.REPO / path, v.launcher.pins.FILES[path])
finally:
    if old is None: sys.modules.pop('validate_execution_publication', None)
    else: sys.modules['validate_execution_publication'] = old


class Fixture(base.Builder):
    def __init__(self, operation='wo.begin-termination', phase='running', **kwargs):
        super().__init__(operation, phase, **kwargs)
        self.inputs = v.contract_inputs()
        self.m = v.Model(self.execution_input, self.database, self.config, self.inputs)
        self.publication.m = self.m._publication

    def envelope(self, cursor=None, outcomes=None, view=None):
        view = self.m.workorder_view() if view is None else copy.deepcopy(view)
        if cursor is not None: view['request']['cursor'] = copy.deepcopy(cursor)
        db = v.Database(view['database'], v.Schemas()); refs = []
        for role, issuer in v.c.roles(view['request']):
            row = v.c.record('predicate', 'ct79-proof:' + role, dict(role=role, issuer=issuer,
                request_digest=v.c.digest(view['request']), inputs_digest=v.c.digest(db.closure(view['request'])),
                upstream=copy.deepcopy(refs), outcome=(outcomes or {}).get(role, 'permit')))
            view['database']['records'].append(row); view['database']['current'].append(row['ref']); refs.append(row['ref'])
        return v.bind_reconnect(dict(view, proofs=refs), self.m)

    def next(self, operation, **kwargs):
        self.execution.request = base.ct58.normalize(base.ct58.x.request(self.execution.m._machine, operation, **kwargs))
        return self.attempt()

    def close_all(self):
        self.consume(self.entry)
        self.next('run.close')
        result = self.next('wo.close')
        self.final_entry = result['publications'][0]['outbox']
        self.consume(self.final_entry)
        return self

    def recover(self):
        other = self.fork()
        other.m = v.Model(self.execution_input, self.database, self.config, self.inputs, self.m.history())
        other.publication.m = other.m._publication
        return other


class WorkOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = Fixture()
        cls.closing = cls.baseline.fork()
        cls.closing.source = cls.closing.source_event()
        result = cls.closing.attempt()
        cls.closing.entry = result['publications'][0]['outbox']

    def setUp(self): self.b = self.closing.fork()

    def observed(self, b=None):
        b = b or self.b
        before = b.m._state()
        result = b.m.reconnect_workorder(b.envelope())
        self.assertEqual(result['disposition'], 'observed')
        self.assertTrue(result['fixture_workorder_observation_current'])
        self.assertTrue(v.p.same_state(before, b.m._state()))
        state = b.m._execution._machine.snapshot()
        source = state['current']['workorder:work']
        self.assertEqual(result['workorder'], next(row for row in state['history'] if row['ref'] == source))
        self.assertFalse(result['fixture_observation_current'])
        for key in v.p.NO_GRANTS: self.assertFalse(result[key], key)
        return result

    def reject_event(self, event, code=None, b=None):
        b = b or self.b; before = b.m._state()
        with self.assertRaises(v.ERRORS) as caught: b.m.apply(event)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertTrue(v.p.same_state(before, b.m._state()))

    def reject_read(self, envelope, code=None):
        before = self.b.m._state()
        with self.assertRaises(v.ERRORS) as caught: self.b.m.reconnect_workorder(envelope)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertTrue(v.p.same_state(before, self.b.m._state()))

    def test_actual_workorder_lifecycle(self):
        self.assertEqual(self.observed(self.baseline.fork())['workorder']['payload']['fact']['phase'], 'open')
        b = self.b; result = b.consume(b.entry)
        self.assertIsNotNone(result['event']); self.assertEqual(result['event']['payload']['source']['kind'], v.PROGRESS)
        self.assertEqual(self.observed()['workorder']['payload']['fact']['phase'], 'closing')
        b.next('run.close'); final = b.next('wo.close'); b.consume(final['publications'][0]['outbox'])
        result = self.observed(); fact = result['workorder']['payload']['fact']
        self.assertEqual((fact['phase'], fact['outcome']), ('closed', 'succeeded'))
        self.assertEqual(len(b.m._workorder_events), 2)
        self.assertEqual([x['payload']['phase'] for x in b.m._workorder_records], ['open', 'closing', 'closed'])
        self.assertTrue(v.p.same_state(b.recover().m._state(), b.m._state()))

    def test_pending_delivery_requires_current_authorization(self):
        result = self.b.m.reconnect_workorder(self.b.envelope())
        self.assertEqual(result['reason'], 'publication-gap'); self.assertIsNone(result['sources'])
        for role in ('authorization', 'handling', 'privacy', 'stream-reconciliation'):
            for outcome in ('refuse', 'unknown'):
                with self.subTest(role=role, outcome=outcome): self.reject_read(self.b.envelope(outcomes={role: outcome}))
        self.reject_read({})

    def test_workorder_only_successor_is_not_hidden_by_run(self):
        b = self.b; b.consume(b.entry)
        before = b.m.view()['request']
        b.next('wo.record-convergence')
        self.assertEqual(b.m.view()['request'], before)
        result = b.m.reconnect_workorder(b.envelope())
        self.assertEqual(result['reason'], 'publication-gap'); self.assertIsNone(result['sources'])

    def test_full_native_payload_commitments(self):
        b = self.b; observed = b.m._published[v.c.key(b.entry)]; material = observed['material']
        native, projection = material['native'], material['projection']
        self.assertEqual(projection['payload']['source'], native['ref'])
        self.assertEqual(projection['payload']['payload_digest'], v.c.digest(native['payload']))
        self.assertEqual(projection['payload']['payload_bytes'], len(v.c.common.canonical_json(native['payload'])))
        self.assertEqual(projection['payload']['transaction'], native['payload']['idempotency'])
        body = b.m._publication.resolve(b.entry)
        self.assertEqual(body['content_hex'], v.c.common.canonical_json(v.b.publication_content(material)).hex())
        self.assertLessEqual(body['byte_length'], 4096)

    def test_phase_outcome_and_source_cannot_be_substituted(self):
        self.b.consume(self.b.entry)
        for field, value in [('phase', 'closed'), ('outcome', 'failed'), ('root', 'another-root'),
                             ('transaction', 'another-transaction'), ('payload_bytes', 0),
                             ('payload_digest', 'sha256:' + '0' * 64),
                             ('lineage', dict(business='other', client='other', tenant='other', principal='other'))]:
            with self.subTest(field=field):
                view = self.b.m.workorder_view()
                target = next(r['ref'] for r in view['database']['records'] if r['ref']['kind'] == v.PROGRESS)
                substitutions = []
                for index, row in enumerate(view['database']['records']):
                    body = copy.deepcopy(row['payload'])
                    for old, new in substitutions: body = base.ct07.replace(body, old, new)
                    if row['ref'] == target: body[field] = value
                    replacement = v.c.record(row['ref']['kind'], row['ref']['id'], body, row['ref']['revision'])
                    substitutions.append((row['ref'], replacement['ref']))
                    view['database']['records'][index] = replacement
                for old, new in substitutions:
                    view['database']['current'] = base.ct07.replace(view['database']['current'], old, new)
                    view['request'] = base.ct07.replace(view['request'], old, new)
                # Every record, dependent ref and proof is self-consistently sealed.
                # Rejection must still bind the actual source, not merely bad hashing.
                self.reject_read(self.b.envelope(view=view), 'workorder-request-binding')

    def test_run_observation_stays_separate(self):
        b = self.b; entries = [x['entry'] for x in b.m._published.values()]
        for entry in entries: b.consume(entry)
        before = b.m._state()
        run = b.m.reconnect(b.reconnect_event())
        wo = self.observed()
        self.assertTrue(run['fixture_observation_current']); self.assertNotEqual(run['sources'], wo['sources'])
        self.assertEqual(run['sources'][0]['kind'], 'execution'); self.assertEqual(wo['sources'][0]['kind'], v.PROGRESS)
        self.assertTrue(v.p.same_state(before, b.m._state()))

    def test_private_schema_refuses_run_recovery_or_extra_fields(self):
        for mutate in (lambda e:e['request'].update(operation='recover'),
                       lambda e:e.update(extra=True), lambda e:e['request'].update(extra=True),
                       lambda e:e['database']['records'][0]['ref'].update(kind='execution')):
            envelope = self.b.envelope(); mutate(envelope); self.reject_read(envelope)
        self.assertNotEqual(v.Schemas().validator.schema['$id'], v.c.Schemas().validator.schema['$id'])

    def test_exact_request_binding(self):
        self.b.consume(self.b.entry)
        for field, value in [('actor', base.ct07.ext('actor', 'foreign')), ('purpose', 'foreign purpose'),
                             ('events', []), ('snapshot', base.ct07.ext('snapshot', 'foreign'))]:
            with self.subTest(field=field):
                envelope = self.b.envelope(); envelope['request'][field] = value; self.reject_read(envelope)

    def test_stale_view_after_source_or_consume(self):
        old = self.baseline.envelope(); self.reject_read(old)
        old = self.b.envelope(); self.b.consume(self.b.entry); self.reject_read(old)
        self.observed()

    def test_complete_event_order_and_identity(self):
        self.b.close_all(); envelope = self.b.envelope(); events = envelope['request']['events']
        for selected in (events[:1], events[1:], list(reversed(events)), events + events[:1],
                         [base.ct07.ext('event', 'foreign')]):
            with self.subTest(selected=selected):
                bad = copy.deepcopy(envelope); bad['request']['events'] = selected; self.reject_read(bad)

    def test_cursor_gap_and_wrong_stream(self):
        self.b.consume(self.b.entry)
        cursor = self.b.m.workorder_view()['request']['cursor']; cursor['sequence'] = '90'
        result = self.b.m.reconnect_workorder(self.b.envelope(cursor=cursor))
        self.assertTrue(result['gap_detected']); self.assertTrue(result['fixture_workorder_observation_current'])
        cursor['stream'] = base.ct07.ext('stream', 'foreign')
        self.reject_read(self.b.envelope(cursor=cursor), 'cursor-stream')

    def test_each_independent_predicate_still_required(self):
        self.b.consume(self.b.entry)
        for role, _ in v.c.roles(self.b.envelope()['request']):
            for outcome in ('refuse', 'unknown'):
                with self.subTest(role=role, outcome=outcome): self.reject_read(self.b.envelope(outcomes={role: outcome}))

    def test_conflicting_current_predicate_is_not_hidden(self):
        self.b.consume(self.b.entry); envelope = self.b.envelope()
        row = next(r for r in envelope['database']['records'] if r['ref'] == envelope['proofs'][-1])
        refusal = v.c.record('predicate', 'another-authorization', dict(row['payload'], outcome='refuse'))
        records, current = envelope['database']['records'], envelope['database']['current']
        records.insert(next(i for i, r in enumerate(records) if r['ref']['kind'] == 'predicate'), refusal)
        current.insert(next(i for i, r in enumerate(current) if r['kind'] == 'predicate'), refusal['ref'])
        self.reject_read(envelope, 'workorder-predicate-conflict')

    def test_cut_proof_and_current_projection_are_exact(self):
        self.b.consume(self.b.entry)
        envelope = self.b.envelope(); bad = copy.deepcopy(envelope)
        bad['database']['current'] = [r for r in bad['database']['current'] if r['kind'] != v.PROGRESS]
        self.reject_read(bad, 'workorder-source-current')
        bad = copy.deepcopy(envelope); bad['proofs'][-3] = bad['proofs'][-2]; self.reject_read(bad)
        bad = copy.deepcopy(envelope); bad['database']['records'][-1]['payload']['upstream'] = []; self.reject_read(bad)

    def test_denied_native_transition_creates_no_publication(self):
        b = self.baseline.fork(); event = b.execution.transition(); envelope = event['execution']
        proof = next(x for x in envelope['proofs'] if x['role'] == 'handling')
        proof['status'] = 'not-satisfied'; proof['ref']['digest'] = v.b.h.e.digest({k:x for k,x in proof.items() if k != 'ref'})
        envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]; base.ct58.x.seal_decision(envelope)
        result = b.m.apply(dict(kind='transition', event=event, publications=[]))
        self.assertEqual(result['path'], 'B'); self.assertEqual(b.m._workorder_events, [])
        self.assertEqual(len(b.m._workorder_records), 1); self.assertFalse(b.m._published)

    def test_source_before_commit_is_atomic(self):
        b = self.baseline.fork(); event = b.source_event(); before = b.m._state()
        with self.assertRaises(v.p.SimulatedCrash) as caught: b.m.apply(event, fail_at='before_commit')
        self.assertFalse(caught.exception.committed); self.assertTrue(v.p.same_state(before, b.m._state()))

    def test_source_after_commit_loss_reconstructs(self):
        b = self.baseline.fork(); event = b.source_event()
        with self.assertRaises(v.p.SimulatedCrash) as caught: b.m.apply(event, fail_at='after_commit')
        self.assertTrue(caught.exception.committed); before = b.m._state()
        result = b.m.apply(event); self.assertTrue(result['historical_replay']); self.assertFalse(result['fixture_projection_applied'])
        self.assertTrue(v.p.same_state(before, b.m._state())); self.assertTrue(v.p.same_state(before, b.recover().m._state()))

    def consumer_event(self):
        attempt = self.b.receive(self.b.entry); self.b.publication.m = self.b.m._publication
        envelope = self.b.publication.envelope('consume', attempt=attempt, value=self.b.m.consumer_value(self.b.entry), now=10)
        return dict(kind='publication', envelope=envelope)

    def test_consumer_before_commit_preserves_attempt(self):
        event = self.consumer_event(); before = self.b.m._state()
        with self.assertRaises(v.p.SimulatedCrash) as caught: self.b.m.apply(event, fail_at='before_commit')
        self.assertFalse(caught.exception.committed); self.assertTrue(v.p.same_state(before, self.b.m._state()))
        self.assertEqual(self.b.m._workorder_events, [])

    def test_consumer_after_commit_loss_reconstructs_one_event(self):
        event = self.consumer_event()
        with self.assertRaises(v.p.SimulatedCrash) as caught: self.b.m.apply(event, fail_at='after_commit')
        self.assertTrue(caught.exception.committed); before = self.b.m._state()
        result = self.b.m.apply(event); self.assertTrue(result['historical_replay'])
        self.assertFalse(result['fixture_projection_applied']); self.assertTrue(v.p.same_state(before, self.b.m._state()))
        self.assertTrue(v.p.same_state(before, self.b.recover().m._state())); self.observed()

    def test_duplicate_delivery_is_historical_and_changed_plan_conflicts(self):
        first = self.b.m.apply(self.consumer_event()); self.assertTrue(first['fixture_projection_applied'])
        original = self.b.m.history()[-1]['envelope']; attempt = self.b.receive(self.b.entry)
        self.b.publication.m = self.b.m._publication
        envelope = self.b.publication.envelope('consume', attempt=attempt, value=original['request']['value'],
                                              expected=original['request']['expected'], now=10)
        before = self.b.m._state(); result = self.b.m.apply(dict(kind='publication', envelope=envelope))
        self.assertTrue(result['historical_replay']); self.assertEqual(result['receipt'], first['receipt'])
        self.assertTrue(v.p.same_state(before, self.b.m._state())); self.assertEqual(len(self.b.m._workorder_events), 1)
        envelope['request']['value'] = 'different-plan'; envelope['payload_digest'] = v.c.digest(envelope['request'])
        self.reject_event(dict(kind='publication', envelope=envelope), 'message-effect-conflict')

    def test_transport_ack_is_not_workorder_observation(self):
        before = self.b.m._execution.snapshot()
        attempt = self.b.apply_publication('publish', entry=self.b.entry)
        self.assertEqual(self.b.m._publication.knowledge(self.b.entry), 'unknown')
        self.b.apply_publication('ack', attempt=attempt['attempt'])
        self.assertEqual(self.b.m._publication.knowledge(self.b.entry), 'succeeded')
        self.assertEqual(self.b.m._workorder_events, []); self.assertEqual(self.b.m._execution.snapshot(), before)
        self.assertEqual(self.b.m.reconnect_workorder(self.b.envelope())['reason'], 'publication-gap')

    def test_workorder_and_run_routes_are_independent(self):
        self.b.consume(self.b.entry); self.observed()
        result = self.b.m.reconnect(self.b.reconnect_event())
        self.assertEqual(result['reason'], 'publication-gap')
        self.assertEqual(self.b.m._events['root'], [])

    def test_wrong_consumer_plan_and_forward_do_not_mutate(self):
        event = self.consumer_event()
        for field, value in [('value', 'invented'), ('forward', dict(route=v.b.route(dict(kind='run', id='root')), content_hex='7b7d')),
                             ('issuer', v.p.INBOX)]:
            with self.subTest(field=field):
                bad = copy.deepcopy(event); bad['envelope']['request'][field] = value
                bad['envelope']['payload_digest'] = v.c.digest(bad['envelope']['request']); self.reject_event(bad)

    def test_corrupt_atomic_members_reject_without_repair(self):
        self.b.consume(self.b.entry)
        for mutate in (lambda m:m._workorder_events.clear(), lambda m:m._workorder_records.clear(),
                       lambda m:m._workorder_sources.clear(), lambda m:m._workorder_map.clear(),
                       lambda m:m._receipts.clear(), lambda m:m._publication._watermarks.clear(),
                       lambda m:m._observation_inputs.clear(), lambda m:m._published.clear()):
            b = self.b.fork(); mutate(b.m); before = b.m._state()
            with self.assertRaises(v.ERRORS): b.m.workorder_view()
            self.assertTrue(v.p.same_state(before, b.m._state()))

    def test_bootstrap_and_inputs_are_locked(self):
        b = self.b; inputs = copy.deepcopy(b.inputs); inputs['digest'] = 'sha256:' + '0' * 64
        with self.assertRaises(v.ERRORS): v.Model(b.execution_input, b.database, b.config, inputs)
        bad = b.fork(); bad.m._bootstrap['inputs'] = inputs
        with self.assertRaises(v.ERRORS): bad.m.workorder_view()

    def test_complete_recovery_rejects_duplicate_or_tampered_events(self):
        self.b.consume(self.b.entry); history = self.b.m.history()
        for changed in (history + history[:1], history * 65):
            with self.assertRaises(v.ERRORS): v.Model(self.b.execution_input, self.b.database, self.b.config, self.b.inputs, changed)
        changed = copy.deepcopy(history); changed[0]['publications'][0]['request']['value'] = 'tampered'
        with self.assertRaises(v.ERRORS): v.Model(self.b.execution_input, self.b.database, self.b.config, self.b.inputs, changed)

    def test_new_slots_still_refuse(self):
        b = Fixture('run.spawn', 'running', run='child', peer='root'); b.authorize()
        before = b.m._state()
        with self.assertRaises(v.ERRORS) as caught: b.m.preview(b.execution.transition())
        self.assertEqual(caught.exception.code, 'new-slot-profile'); self.assertTrue(v.p.same_state(before, b.m._state()))

    def test_inherited_bounds_and_closed_event_shapes(self):
        b = self.baseline.fork(); event = b.source_event()
        for bad in (dict(event, extra=True), dict(event, publications=event['publications'] * 9),
                    dict(kind='publication', envelope=event['publications'][0])):
            self.reject_event(bad, b=b)
        oversized = copy.deepcopy(event); oversized['publications'][0]['request']['content_hex'] = '00' * 4097
        self.reject_event(oversized, b=b)
        database = self.b.m.workorder_view()['database']; database['records'] *= 129
        with self.assertRaises(v.ERRORS): v.Schemas().check(database, 'database')

    def test_returned_views_and_observation_are_detached(self):
        self.b.consume(self.b.entry); before = self.b.m._state()
        view = self.b.m.workorder_view(); view['database']['records'].clear()
        result = self.observed(); result['workorder']['payload']['fact']['phase'] = 'open'; result['sources'].clear()
        history = self.b.m.history(); history.clear()
        self.assertTrue(v.p.same_state(before, self.b.m._state())); self.observed()

    def test_same_phase_new_workorder_revision_needs_its_own_event(self):
        b = self.b; b.consume(b.entry); before = self.observed()['sources']
        result = b.next('wo.record-convergence'); entry = result['publications'][0]['outbox']
        self.assertEqual(b.m.reconnect_workorder(b.envelope())['disposition'], 'unresolved')
        b.consume(entry); after = self.observed()['sources']
        self.assertNotEqual(before, after); self.assertEqual(len(b.m._workorder_events), 2)
        self.assertEqual([x['payload']['phase'] for x in b.m._workorder_records], ['open', 'closing', 'closing'])
