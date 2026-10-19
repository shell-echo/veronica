"""Actual CT87 result closure through CT30 final receipt and original CT79 read."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_tree_result_observation as v


def fixture(alias, module, family, filename):
    previous = sys.modules.get(alias)
    try:
        sys.modules[alias] = module
        relative = 'spec/contract/candidates/' + family + '/tests/' + filename
        return v.launcher.load('_ct88_fixture_' + family, v.launcher.REPO / relative, v.launcher.pins.FILES[relative])
    finally:
        if previous is None: sys.modules.pop(alias, None)
        else: sys.modules[alias] = previous


rf = fixture('validate_tree_workorder_result', v.r, 'tree_workorder_result_v1', 'test_tree_workorder_result.py')
pf = fixture('validate_publication', v.p, 'publication_v1', 'test_publication_contract.py')


class Fixture:
    def __init__(self, outcome='succeeded'):
        self.f = rf.Fixture(outcome); self.f.observe(self.f.source_command())
        self.source = dict(self.f.args, history=self.f.model.history())
        cfg = self.source['source']['config']; ref = self.f.model.execution()['current']['workorder:work']
        self.config = dict(lineage=self.f.b.config['lineage'], scope=cfg['scope'], actor=cfg['actor'],
            streams=v.p.ordered([dict(id='execution', owner=v.b.SOURCE), dict(id='projection', owner=v.b.CONSUMER)]),
            routes=[dict(id=v.b.route(ref), source='execution', destination='projection', purpose='observe execution', external_idempotency=None)])
        self.inputs = v.contract_inputs(); self.m = v.Model(self.source, self.config, self.inputs)
        self.pub = pf.Builder(self.config)
        self.sync()

    def sync(self):
        self.f.model = self.m._result; self.f.sync(); self.pub.m = self.m._publication

    def fork(self):
        a = self.m._result._authority._authority
        schemas = [self.m._result._source._source.schemas, self.m._result._source._execution.schemas,
                   self.m._result._parent_source.schemas, self.m._result._authority._machine.schemas,
                   a.schemas, a._auth.schemas, a._auth._commercial.schemas,
                   a._auth._commercial._lineage._schemas, self.f.b.artifact_model.schemas, self.m._publication.schemas]
        other = copy.deepcopy(self, {id(x): x for x in schemas}); other.sync(); return other

    def close_event(self, overrides=None, **fields):
        self.sync(); native = self.f.event(overrides, **fields)
        return self.publish_close(native['transition'], native['witness'])

    def publish_close(self, transition, witness):
        materials = self.m.preview_close(transition, witness); publications = []
        shadow = copy.deepcopy(self.m._publication, {id(self.m._publication.schemas): self.m._publication.schemas})
        self.pub.m = shadow
        try:
            for material in materials:
                ref = material['native']['ref']
                publication = self.pub.envelope('commit', issuer=v.b.SOURCE, stream='execution', route=v.b.route(ref),
                    value=v.c.digest(material), content_hex=v.c.common.canonical_json(v.b.publication_content(material)).hex(),
                    idempotency='ct88.source:' + v.c.digest([transition['execution']['request']['idempotency'], ref]))
                shadow.apply(publication); publications.append(publication)
        finally: self.pub.m = self.m._publication
        return dict(kind='close', transition=transition, witness=witness, publications=publications)

    def close(self, overrides=None):
        self.event = self.close_event(overrides)
        result = self.m.apply(self.event)
        if result['publications']: self.entry = result['publications'][0]['outbox']
        self.sync(); return result

    def publication_event(self, operation, **fields):
        self.sync()
        return dict(kind='publication', envelope=self.pub.envelope(operation, **fields))

    def receive(self):
        return self.m.apply(self.publication_event('receive', entry=self.entry))['attempt']

    def consumer_event(self, attempt=None, **fields):
        attempt = self.receive() if attempt is None else attempt
        fields.setdefault('value', self.m.consumer_value(self.entry))
        return self.publication_event('consume', attempt=attempt, **fields)

    def consume(self): return self.m.apply(self.consumer_event())

    def read_envelope(self, outcomes=None, view=None):
        view = copy.deepcopy(view) if view is not None else self.m.workorder_view()
        db = v.w.Database(view['database'], v.w.Schemas()); refs = []
        for role, issuer in v.c.roles(view['request']):
            row = v.c.record('predicate', 'ct88-proof:' + role, dict(role=role, issuer=issuer,
                request_digest=v.c.digest(view['request']), inputs_digest=v.c.digest(db.closure(view['request'])),
                upstream=copy.deepcopy(refs), outcome=(outcomes or {}).get(role, 'permit')))
            view['database']['records'].append(row); view['database']['current'].append(row['ref']); refs.append(row['ref'])
        return v.w.bind_reconnect(dict(view, proofs=refs), self.m)

    def conflict(self):
        self.sync()
        self.f.b.observations.append(self.f.b.semantic('failed', [self.f.output], 'ct88-late-conflict'))
        event = dict(kind='source', envelope=self.f.source_command())
        result = self.m.apply(event); self.sync(); return event, result

    def recover(self):
        other = self.fork()
        other.m = v.Model(copy.deepcopy(self.source), copy.deepcopy(self.config), copy.deepcopy(self.inputs), self.m.history())
        other.sync(); return other


class ObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.base = Fixture(); cls.failed = Fixture('failed')

    def setUp(self): self.f = self.base.fork()

    def reject(self, event, code=None, f=None):
        f = f or self.f; before = f.m.snapshot()
        with self.assertRaises(v.ERRORS) as error: f.m.apply(event)
        if code: self.assertEqual(error.exception.code, code)
        self.assertTrue(v.p.same_state(before, f.m.snapshot()))

    def reject_read(self, envelope, code=None):
        before = self.f.m.snapshot()
        with self.assertRaises(v.ERRORS) as error: self.f.m.reconnect_workorder(envelope)
        if code: self.assertEqual(error.exception.code, code)
        self.assertTrue(v.p.same_state(before, self.f.m.snapshot()))

    def observed(self, f=None):
        f = f or self.f; before = f.m.snapshot()
        result = f.m.reconnect_workorder(f.read_envelope())
        self.assertEqual(result['disposition'], 'observed')
        self.assertTrue(result['fixture_workorder_observation_current'])
        for key in v.p.NO_GRANTS: self.assertFalse(result[key], key)
        self.assertFalse(result['fixture_execution_applied'])
        self.assertTrue(v.p.same_state(before, f.m.snapshot()))
        self.assertNotIn('runs', result);self.assertNotIn('tree', result);self.assertNotIn('content', result)
        state = f.m.execution(); ref = state['current']['workorder:work']
        self.assertEqual(result['workorder'], next(x for x in state['history'] if x['ref'] == ref))
        return result

    def test_actual_chain(self):
        f = self.f; baseline=f.m.execution(); root = baseline['runs']['root']
        self.assertEqual(self.observed()['workorder']['payload']['fact']['phase'], 'closing')
        result = f.close(); material = f.m._published[v.c.key(f.entry)]['material']
        self.assertEqual(result['native']['path'], 'A')
        self.assertEqual(f.m.execution()['runs'], baseline['runs']);self.assertEqual(f.m.execution()['wait_uses'],baseline['wait_uses'])
        self.assertGreater(f.event['witness']['root_result_witness']['content']['content_length'], 0)
        self.assertEqual(f.event['witness']['result'], root['result'])
        self.assertEqual(material['native']['ref'], result['native']['successors'][0])
        self.assertEqual(material['projection']['payload']['source'], material['native']['ref'])
        pending = f.m.reconnect_workorder(f.read_envelope())
        self.assertEqual(pending['reason'], 'publication-gap'); self.assertIsNone(pending['sources'])
        consumed = f.consume()
        self.assertEqual(f.m._publication.resolve(consumed['receipt'])['entry'], f.entry)
        self.assertEqual(f.m._publication.resolve(consumed['watermark'])['sequence'], 1)
        self.assertEqual(len(f.m._workorder_events), 1)
        self.assertEqual(self.observed()['workorder']['payload']['fact']['outcome'], 'succeeded')
        self.assertTrue(v.p.same_state(f.recover().m.snapshot(), f.m.snapshot()))

    def test_original_validators_are_called(self):
        f = self.f; calls = []
        close, publication, reconnect = v.r.Model.apply, v.p.Model.apply, v.w.Model.reconnect_workorder
        def a(model, *args, **kwargs): calls.append('ct87'); return close(model, *args, **kwargs)
        def b(model, envelope, **kwargs): calls.append(envelope['request']['operation']); return publication(model, envelope, **kwargs)
        def c(model, *args): calls.append('ct79'); return reconnect(model, *args)
        with patch.object(v.r.Model, 'apply', a), patch.object(v.p.Model, 'apply', b), patch.object(v.w.Model, 'reconnect_workorder', c):
            f.close(); f.consume(); self.observed()
        for name in ('ct87', 'commit', 'receive', 'consume', 'ct79'): self.assertIn(name, calls)

    def test_bootstrap_requires_post_root_fresh_consume(self):
        source = copy.deepcopy(self.f.source); source['history'].pop()
        with self.assertRaises(v.ERRORS): v.Model(source, self.f.config, self.f.inputs)

    def test_bootstrap_inputs_and_scope(self):
        f = self.f
        bad = copy.deepcopy(f.inputs); bad['revision'] = 'other'
        with self.assertRaises(v.ERRORS): v.Model(f.source, f.config, bad)
        for field in ('scope', 'actor', 'routes', 'streams'):
            with self.subTest(field=field):
                config = copy.deepcopy(f.config); config[field] = []
                with self.assertRaises(v.ERRORS): v.Model(f.source, config, f.inputs)
        source = copy.deepcopy(f.source); source['state'] = f.m.execution()
        with self.assertRaises(v.ERRORS): v.Model(source, f.config, f.inputs)

    def test_close_witness_binding(self):
        event = self.f.close_event()
        for field in ('result', 'root', 'current_consumption', 'current_journal', 'tree_cut', 'actor', 'scope', 'root_result_witness'):
            with self.subTest(field=field):
                bad = copy.deepcopy(event); bad['witness'][field] = None; self.reject(bad)

    def test_independent_close_predicates_preserved(self):
        for role in ('handling', 'effects', 'cleanup', 'source_cuts', 'criteria'):
            with self.subTest(role=role):
                f = self.base.fork(); before = f.m.execution(); result = f.close({role: 'unresolved'})
                self.assertEqual(result['native']['path'], 'B'); self.assertEqual(result['publications'], [])
                self.assertEqual(f.m.execution(), before); self.assertEqual(f.m._publication.records(), [])

    def test_preclose_conflict_retained(self):
        f = self.f; event = f.close_event(); f.conflict(); before = f.m.execution()
        self.reject(event)
        self.assertEqual(f.m.execution(), before)
        self.assertEqual(len(f.m._result._parent_source._observations[v.r.c.key(f.f.b.operation)]), 2)
        self.assertTrue(v.p.same_state(f.recover().m.snapshot(), f.m.snapshot()))

    def test_postclose_conflict_does_not_rewrite_outcome(self):
        f = self.f; f.close(); f.consume(); before = f.m.execution(); old = f.read_envelope()
        original = v.w.Model.reconnect_workorder
        def interleaved(model, envelope):
            result = original(model, envelope)
            f.conflict()  # A real native source update commits during the read.
            return result
        with patch.object(v.w.Model, 'reconnect_workorder', interleaved):
            with self.assertRaises(v.ERRORS) as error: f.m.reconnect_workorder(old)
        self.assertEqual(error.exception.code, 'observation-cut-changed')
        self.assertEqual(f.m.execution(), before)
        self.reject_read(old, 'workorder-cut-proof')
        self.assertEqual(self.observed()['workorder']['payload']['fact']['outcome'], 'succeeded')
        receipt = f.m._result._parent_source._resolve(f.m._result._parent_source._head)['decision']
        self.assertEqual(f.m._result._parent_source._resolve(receipt)['outcome'], 'unresolved')
        self.assertFalse(self.observed()['operation_authorized'])

    def test_failed_root_outcome(self):
        f = self.failed.fork()
        f.close({'criteria': 'unresolved'}); f.consume()
        self.assertEqual(self.observed(f)['workorder']['payload']['fact']['outcome'], 'failed')

    def test_native_compares_whole_three_fact_tree(self):
        for identity in ('work', 'root', 'child', 'missing-child'):
            f = self.base.fork(); f.sync(); native = f.f.event()
            q = native['transition']['execution']['request']
            if identity == 'missing-child':q['expected']=[x for x in q['expected'] if x['id']!='child']
            else:next(x for x in q['expected'] if x['id']==identity)['revision']='999'
            env = rf.auth.x.oracle(q)
            env['proofs']=[v.r.workorder_results_proof(q,native['witness']) if x['role']=='results' else x for x in env['proofs']]
            env['decision']['inputs']=[x['ref'] for x in env['proofs']];rf.auth.x.seal_decision(env)
            native['transition']['execution']=env;event=f.publish_close(native['transition'],native['witness'])
            before=f.m.execution();result=f.m.apply(event)
            self.assertEqual(result['native']['path'],'B');self.assertEqual(result['publications'],[])
            self.assertEqual(f.m.execution()['current'],before['current']);self.assertEqual(f.m._publication.records(),[])

    def test_missing_or_extra_outbox_is_atomic_refusal(self):
        event = self.f.close_event()
        bad = copy.deepcopy(event); bad['publications'] = []; self.reject(bad, 'source-publication-members')
        bad = copy.deepcopy(event); bad['publications'] *= 2; self.reject(bad, 'publication-count')

    def test_outbox_exact_transaction_and_content(self):
        event = self.f.close_event()
        for field, value in [('value', 'forged'), ('content_hex', '7b7d'), ('route', 'foreign'),
                             ('idempotency', 'other'), ('issuer', v.p.PUBLICATION), ('expected', pf.ext('owner-state', 'foreign'))]:
            with self.subTest(field=field):
                bad = copy.deepcopy(event); envelope = bad['publications'][0]
                envelope['request'][field] = value; envelope['payload_digest'] = v.c.digest(envelope['request'])
                self.reject(bad)

    def test_close_target_actor_lineage(self):
        event = self.f.close_event()
        for field, value in [('workorder', 'other'), ('run', 'other'), ('peer', 'child'), ('actor', 'other'), ('lineage', ['a','b','c','d'])]:
            with self.subTest(field=field):
                bad = copy.deepcopy(event); bad['transition']['execution']['request'][field] = value; self.reject(bad)

    def test_source_publication_current_guards(self):
        f = self.f; event = f.close_event(); material = f.m.preview_close(event['transition'], event['witness'])[0]
        for outcome in ('denied', 'unresolved'):
            with self.subTest(outcome=outcome):
                f.sync(); old = event['publications'][0]['request']
                publication = f.pub.envelope('commit', **{k: val for k,val in old.items() if k not in ('operation','config','scope','actor')},
                    guard_edits={'authorization': {'outcome': outcome}})
                self.reject(dict(event, publications=[publication]))
        self.assertEqual(material['native']['ref']['kind'], 'workorder')

    def test_pending_delivery_requires_every_read_predicate(self):
        f = self.f; f.close()
        for role, _ in v.c.roles(f.read_envelope()['request']):
            for outcome in ('refuse', 'unknown'):
                with self.subTest(role=role, outcome=outcome): self.reject_read(f.read_envelope({role: outcome}))

    def test_publish_ack_and_attempt_are_not_final(self):
        f = self.f; f.close()
        published = f.m.apply(f.publication_event('publish', entry=f.entry))
        f.m.apply(f.publication_event('ack', attempt=published['attempt']))
        f.receive()
        self.assertEqual(f.m.reconnect_workorder(f.read_envelope())['reason'], 'publication-gap')
        self.assertEqual(f.m._workorder_events, [])
        self.assertEqual(f.m.execution()['workorder']['phase'], 'closed')

    def test_native_consumer_guards(self):
        f = self.f; f.close(); attempt = f.receive()
        for outcome in ('denied', 'unresolved'):
            with self.subTest(outcome=outcome):
                self.reject(f.consumer_event(attempt, guard_edits={'authorization': {'outcome': outcome}}))

    def test_consumer_exact_value_forward_and_owner(self):
        f = self.f; f.close(); event = f.consumer_event()
        for field, value in [('value', 'invented'), ('forward', dict(route=f.config['routes'][0]['id'], content_hex='7b7d')), ('issuer', v.p.INBOX)]:
            with self.subTest(field=field):
                bad = copy.deepcopy(event); bad['envelope']['request'][field] = value
                bad['envelope']['payload_digest'] = v.c.digest(bad['envelope']['request']); self.reject(bad)

    def test_read_exact_request_and_source_binding(self):
        f = self.f; f.close(); f.consume()
        for field in ('actor', 'purpose', 'events', 'snapshot'):
            with self.subTest(field=field):
                envelope = f.read_envelope()
                if field == 'events': envelope['request'][field] = []
                elif field == 'purpose': envelope['request'][field] = 'other'
                else: envelope['request'][field]['id'] = 'other'
                self.reject_read(envelope)
        envelope = f.read_envelope(); envelope['database']['records'][0]['payload']['root'] = 'other'
        self.reject_read(envelope)

    def test_conflicting_current_read_predicate(self):
        f = self.f; f.close(); f.consume(); envelope = f.read_envelope()
        row = next(x for x in envelope['database']['records'] if x['ref'] == envelope['proofs'][-1])
        conflicting = v.c.record('predicate', 'conflict', dict(row['payload'], outcome='refuse'))
        records, current = envelope['database']['records'], envelope['database']['current']
        records.insert(next(i for i,x in enumerate(records) if x['ref']['kind'] == 'predicate'), conflicting)
        current.insert(next(i for i,x in enumerate(current) if x['kind'] == 'predicate'), conflicting['ref'])
        self.reject_read(envelope, 'workorder-predicate-conflict')

    def test_cursor_gap_and_event_completeness(self):
        f = self.f; f.close(); f.consume(); view = f.m.workorder_view()
        view['request']['cursor']['sequence'] = '99'
        result = f.m.reconnect_workorder(f.read_envelope(view=view))
        self.assertTrue(result['gap_detected']); self.assertTrue(result['fixture_workorder_observation_current'])
        view = f.m.workorder_view(); view['request']['events'] *= 2
        self.reject_read(f.read_envelope(view=view))

    def test_source_failure_windows(self):
        f = self.f; event = f.close_event(); before = f.m.snapshot()
        with self.assertRaises(v.p.SimulatedCrash) as error: f.m.apply(event, fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertTrue(v.p.same_state(before, f.m.snapshot()))
        with self.assertRaises(v.p.SimulatedCrash) as error: f.m.apply(event, fail_at='after_commit')
        self.assertTrue(error.exception.committed)
        self.assertEqual(f.m.execution()['workorder']['phase'], 'closed'); self.assertEqual(len(f.m._published), 1)
        after = f.m.snapshot(); self.assertTrue(f.m.apply(event)['historical_replay'])
        self.assertTrue(v.p.same_state(after, f.m.snapshot()))
        self.assertTrue(v.p.same_state(after, f.recover().m.snapshot()))

    def test_consumer_failure_windows(self):
        f = self.f; f.close(); event = f.consumer_event(); before = f.m.snapshot()
        with self.assertRaises(v.p.SimulatedCrash) as error: f.m.apply(event, fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertTrue(v.p.same_state(before, f.m.snapshot()))
        self.assertEqual(f.m._workorder_events, [])
        with self.assertRaises(v.p.SimulatedCrash) as error: f.m.apply(event, fail_at='after_commit')
        self.assertTrue(error.exception.committed); after = f.m.snapshot()
        self.assertTrue(f.m.apply(event)['historical_replay']); self.assertTrue(v.p.same_state(after, f.m.snapshot()))
        self.assertEqual(len(f.m._workorder_events), 1); self.observed()
        self.assertTrue(v.p.same_state(after, f.recover().m.snapshot()))

    def test_native_duplicate_new_delivery_does_not_add_event(self):
        f = self.f; f.close(); f.consume()
        original = f.m.history()[-1]['envelope']['request']
        attempt = f.receive()
        event = f.consumer_event(attempt, value=original['value'], expected=original['expected'])
        before = f.m.snapshot(); result = f.m.apply(event)
        self.assertTrue(result['historical_replay']); self.assertEqual(len(f.m._workorder_events), 1)
        self.assertFalse(result['fixture_workorder_observation_current'])
        self.assertTrue(v.p.same_state(f.m.snapshot(), before))
        bad = copy.deepcopy(event); bad['envelope']['request']['value'] = 'changed-plan'
        bad['envelope']['payload_digest'] = v.c.digest(bad['envelope']['request'])
        self.reject(bad, 'message-effect-conflict')

    def test_same_id_changed_payload_refused(self):
        f = self.f; f.close(); bad = copy.deepcopy(f.event)
        bad['publications'][0]['database']['records'][0]['payload']['expires_at'] += 1
        self.reject(bad, 'idempotency-conflict')

    def test_complete_recovery_of_native_and_delivery(self):
        f = self.f; f.close(); f.consume(); restored = f.recover()
        self.assertTrue(v.p.same_state(restored.m.snapshot(), f.m.snapshot()))
        self.assertEqual(self.observed(restored), self.observed())
        self.assertEqual(restored.m._result.history(), f.m._result.history())

    def test_corrupt_typed_state_and_bootstrap(self):
        for mutate in (lambda m:m._receipts.update(forged={}), lambda m:m._workorder_anchor.update(id='other'),
                       lambda m:m._bootstrap['inputs'].update(revision='other'),
                       lambda m:m._result._authority._machine._state['workorder'].update(phase='closed')):
            with self.subTest(mutate=mutate):
                f = self.base.fork(); mutate(f.m)
                with self.assertRaises(v.ERRORS): f.m.snapshot()

    def test_corrupt_or_duplicate_history_refused(self):
        f = self.f; f.close(); f.consume(); history = f.m.history()
        for bad in (history + [history[-1]], list(reversed(history))):
            with self.subTest(length=len(bad)):
                with self.assertRaises(v.ERRORS): v.Model(f.source, f.config, f.inputs, bad)
        bad = copy.deepcopy(history); bad[0]['witness']['root'] = None
        with self.assertRaises(v.ERRORS): v.Model(f.source, f.config, f.inputs, bad)

    def test_detached_helpers_and_read(self):
        f = self.f; event = f.close_event(); before = f.m.snapshot()
        materials = f.m.preview_close(event['transition'], event['witness']); materials[0].clear()
        self.assertTrue(v.p.same_state(before, f.m.snapshot()))
        f.close(); f.consume(); before = f.m.snapshot()
        output = self.observed(); output['workorder'].clear(); output['sources'].clear()
        f.m.workorder_view()['database']['records'].clear(); f.m.history().clear(); f.m.snapshot().clear()
        self.assertTrue(v.p.same_state(before, f.m.snapshot()))

    def test_event_and_compact_publication_budgets(self):
        f = self.f; event = f.close_event(); material = f.m.preview_close(event['transition'], event['witness'])[0]
        self.assertLessEqual(len(v.c.common.canonical_json(v.b.publication_content(material))), 4096)
        bad = copy.deepcopy(event); bad['witness']['padding'] = 'x' * (v.r.p.MAX_STRING + 1)
        self.reject(bad, 'composite-string-limit')
        bad = dict(kind='close', transition=event['transition'], witness=[None]*v.r.p.MAX_NODES, publications=event['publications'])
        self.reject(bad, 'composite-structure-limit')

    def test_closed_state_cannot_reopen_or_close_twice(self):
        f = self.f; f.close(); before = f.m.snapshot()
        self.assertTrue(f.m.apply(f.event)['historical_replay'])
        f.sync()
        with self.assertRaises(v.ERRORS): f.m._result.workorder_witness()
        self.assertTrue(v.p.same_state(before, f.m.snapshot()))
        self.assertEqual(f.m.execution()['runs']['root']['phase'], 'closed')
        for bad in (dict(kind='execution',envelope={}),dict(f.event,extra={})):
            self.reject(bad)

    def test_stale_predicates_after_authoritative_delivery_change(self):
        f = self.f; f.close(); old = f.read_envelope(); f.consume()
        self.reject_read(old)
        self.assertEqual(self.observed()['workorder']['payload']['fact']['phase'], 'closed')

    def test_authority_reduction_and_native_b_replay(self):
        f=self.f;f.m.apply(f.f.revoke);f.sync();event=f.close_event({'handling':'unresolved'})
        result=f.m.apply(event);self.assertEqual(result['native']['path'],'B');self.assertEqual(result['publications'],[])
        before=f.m.snapshot();replayed=f.m.apply(event);self.assertTrue(replayed['historical_replay'])
        self.assertTrue(v.p.same_state(before,f.m.snapshot()))
        result=f.close();self.assertEqual(result['native']['path'],'A');f.consume();self.observed()
        bad=copy.deepcopy(f.f.revoke);bad['envelope']['owner']='approval'
        self.reject(bad,'authority-reduction-only')

    def test_fixed_five_segments_and_historical_response_isolation(self):
        f=self.f;state=f.m.snapshot()
        with self.assertRaises(v.ERRORS):v.r.p.bounded(state['result'],v.r.p.MAX_TOTAL_BYTES,owned=True)
        native=dict(source={},authority={},parent_source={})
        for position in ('source','authority','parent_source','inner','outer'):
            view=dict(result=copy.deepcopy(native))
            if position=='inner':view['result']['extra']=[None]*v.r.p.MAX_NODES
            elif position=='outer':view['extra']=[None]*v.r.p.MAX_NODES
            else:view['result'][position]=[None]*v.r.p.MAX_NODES
            with self.assertRaises(v.ERRORS):f.m._bound_state(view)
        segment=['x'*200000]*15
        with self.assertRaises(v.ERRORS):f.m._bound_state(dict(result=dict(source=segment,authority=segment,parent_source=segment)))
        f.close();f.consume();before=f.m.snapshot();other=self.base.m.snapshot()
        for event in f.m.history():
            reply=f.m.apply(event);expected=copy.deepcopy(reply)
            reply['historical_result'].clear();reply.update(dict.fromkeys(v.NO_GRANTS,True))
            self.assertEqual(f.m.apply(event),expected)
        self.assertTrue(v.p.same_state(before,f.m.snapshot()));self.assertTrue(v.p.same_state(other,self.base.m.snapshot()))
        self.assertFalse(any(v.NO_GRANTS.values()))
